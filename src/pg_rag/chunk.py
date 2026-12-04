"""Chunkers behind one interface + a repeatable, versioned index build.

Chunkers (all take the extracted elements of ONE document and return a ChunkSet):
  fixed(size, overlap)  word windows over the flattened document (the "default" many tutorials use)
  section_aware         one chunk per section (split at element boundaries when the section is long)
  table_preserving      section_aware + every table row as its own self-describing chunk; tables are never split
  parent_child          small child chunks (one paragraph / list item / table row / caption) for retrieval, with
                        parent_id pointing at the whole section, which the context builder can send instead

chunk_id format (deterministic): <doc>:<rev>:<section-slug>:<n>   (n = 0 is reserved for a parent section)

build_index(config) -> IndexArtifact written to <root>/<config-hash>/{chunks.jsonl, parents.jsonl, meta.json}.
The hash covers the corpus content, the extractor, the chunker and its parameters, so the same inputs always give
the same folder and byte-identical files (no timestamps inside).
"""
from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, Union

from pydantic import BaseModel, ConfigDict

from pg_common.schemas import DocChunk
from pg_common.world import corpus_dir as _corpus_dir

from .ingest import corpus_entries, extract_corpus
from .text import slugify

INDEX_FORMAT_VERSION = "pg-rag-index-1"


@dataclass
class ChunkSet:
    chunks: list[DocChunk] = field(default_factory=list)            # what retrieval searches
    parents: dict[str, DocChunk] = field(default_factory=dict)      # parent_id -> section chunk (parent_child only)


def _slug(path: list[str]) -> str:
    return slugify(path[-1]) if path else "front"


def _copy(e: DocChunk, **upd) -> DocChunk:
    return e.model_copy(update=upd, deep=True)


def _groups(elements: list[DocChunk]) -> list[tuple[tuple[str, ...], list[DocChunk]]]:
    """Consecutive elements with the same section path."""
    out: list[tuple[tuple[str, ...], list[DocChunk]]] = []
    for e in elements:
        key = tuple(e.section_path)
        if out and out[-1][0] == key:
            out[-1][1].append(e)
        else:
            out.append((key, [e]))
    return out


def _kind(elements: list[DocChunk]) -> str:
    return "ocr" if any(e.kind == "ocr" for e in elements) else "text"


def fixed(elements: list[DocChunk], size: int = 120, overlap: int = 20) -> ChunkSet:
    """Word windows of `size` words with `overlap` words shared between neighbours. Ignores structure on purpose."""
    if size <= 0 or overlap < 0 or overlap >= size:
        raise ValueError("need size > 0 and 0 <= overlap < size")
    words: list[tuple[str, int]] = []                      # (word, element index)
    for i, e in enumerate(elements):
        if e.kind == "table_row":                          # rows duplicate the table; a plain window never has them
            continue
        words.extend((w, i) for w in e.text.split())
    out = ChunkSet()
    step = size - overlap
    n = 0
    for start in range(0, max(1, len(words)), step):
        window = words[start:start + size]
        if not window:
            break
        first = elements[window[0][1]]
        n += 1
        out.chunks.append(_copy(first, chunk_id=f"{first.doc_id}:{first.revision}:{_slug(first.section_path)}:{n}",
                                text=" ".join(w for w, _ in window), kind=_kind(elements), parent_id=None, page=first.page))
        if start + size >= len(words):
            break
    return out


def _sections(elements: list[DocChunk], max_words: int, with_rows: bool) -> list[DocChunk]:
    out: list[DocChunk] = []
    for key, els in _groups(elements):
        body = [e for e in els if e.kind != "table_row"]
        parts: list[list[DocChunk]] = [[]]
        count = 0
        for e in body:
            n = len(e.text.split())
            if parts[-1] and count + n > max_words and e.kind != "table":
                parts.append([])
                count = 0
            parts[-1].append(e)
            count += n
        slug = _slug(list(key))
        for j, part in enumerate(p for p in parts if p):
            first = part[0]
            kind = "table" if all(e.kind == "table" for e in part) else _kind(part)
            out.append(_copy(first, chunk_id=f"{first.doc_id}:{first.revision}:{slug}:{j + 1}",
                             text="\n".join(e.text for e in part), kind=kind, parent_id=None))
        if with_rows:
            rows = [e for e in els if e.kind == "table_row"]
            for j, r in enumerate(rows, start=len(parts) + 1):
                out.append(_copy(r, chunk_id=f"{r.doc_id}:{r.revision}:{slug}:{j}"))
    return out


def section_aware(elements: list[DocChunk], max_words: int = 350) -> ChunkSet:
    return ChunkSet(chunks=_sections(elements, max_words, with_rows=False))


def table_preserving(elements: list[DocChunk], max_words: int = 350) -> ChunkSet:
    return ChunkSet(chunks=_sections(elements, max_words, with_rows=True))


def parent_child(elements: list[DocChunk], max_words: int = 350) -> ChunkSet:
    out = ChunkSet()
    for key, els in _groups(elements):
        slug = _slug(list(key))
        first = els[0]
        pid = f"{first.doc_id}:{first.revision}:{slug}:0"
        parent_text = "\n".join(e.text for e in els if e.kind != "table_row")
        out.parents[pid] = _copy(first, chunk_id=pid, text=parent_text, kind=_kind(els), parent_id=None)
        for j, e in enumerate((e for e in els if e.kind != "table"), start=1):
            out.chunks.append(_copy(e, chunk_id=f"{e.doc_id}:{e.revision}:{slug}:{j}", parent_id=pid))
    return out


CHUNKERS: dict[str, Callable[..., ChunkSet]] = {
    "fixed": fixed, "section_aware": section_aware, "table_preserving": table_preserving, "parent_child": parent_child,
}


class IndexConfig(BaseModel):
    """Everything that changes what is in the index. Its hash names the index folder."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    extractor: str = "structured"          # structured | naive
    chunker: str = "parent_child"          # fixed | section_aware | table_preserving | parent_child
    size: int = 120                        # fixed: words per window
    overlap: int = 20                      # fixed: words shared by neighbours
    max_section_words: int = 350           # section chunkers: split long sections at element boundaries
    include_renditions: bool = False       # also index the PDF / HTML renditions of IC-EL-001 Rev C


def chunk_document(elements: list[DocChunk], cfg: IndexConfig) -> ChunkSet:
    if cfg.chunker not in CHUNKERS:
        raise ValueError(f"unknown chunker '{cfg.chunker}' (choose from {sorted(CHUNKERS)})")
    if cfg.chunker == "fixed":
        return fixed(elements, cfg.size, cfg.overlap)
    return CHUNKERS[cfg.chunker](elements, cfg.max_section_words)


def corpus_hash(corpus: Optional[Union[str, Path]] = None) -> str:
    corpus = Path(corpus) if corpus else _corpus_dir()
    h = hashlib.sha256()
    for e in corpus_entries(corpus, primary_only=False):
        h.update(json.dumps(e, sort_keys=True).encode())
        p = corpus.parent / e["path"]
        h.update(p.read_bytes() if p.exists() else b"<missing>")
    return h.hexdigest()


@dataclass
class IndexArtifact:
    config: IndexConfig
    config_hash: str
    corpus_hash: str
    chunks: list[DocChunk]
    parents: dict[str, DocChunk]
    path: Optional[Path] = None

    @property
    def meta(self) -> dict:
        kinds: dict[str, int] = {}
        for c in self.chunks:
            kinds[c.kind] = kinds.get(c.kind, 0) + 1
        return {"format": INDEX_FORMAT_VERSION, "config_hash": self.config_hash, "corpus_hash": self.corpus_hash,
                "config": self.config.model_dump(), "n_chunks": len(self.chunks), "n_parents": len(self.parents),
                "chunk_kinds": dict(sorted(kinds.items())), "doc_ids": sorted({c.doc_id for c in self.chunks})}

    def by_id(self) -> dict[str, DocChunk]:
        d = {c.chunk_id: c for c in self.chunks}
        d.update(self.parents)
        return d


def config_hash(cfg: IndexConfig, chash: str) -> str:
    body = json.dumps({"v": INDEX_FORMAT_VERSION, "cfg": cfg.model_dump(), "corpus": chash}, sort_keys=True)
    return hashlib.sha256(body.encode()).hexdigest()[:12]


def default_index_root() -> Path:
    return Path(os.environ.get("PG_RAG_INDEX_DIR", ".index"))


_CACHE: dict[str, IndexArtifact] = {}


def build_index(config: Optional[IndexConfig] = None, *, corpus: Optional[Union[str, Path]] = None,
                root: Optional[Union[str, Path]] = None, write: bool = True) -> IndexArtifact:
    """Extract + chunk the corpus. Same config + same corpus -> same hash -> same files. Cached per process."""
    cfg = config or IndexConfig()
    corpus = Path(corpus) if corpus else _corpus_dir()
    chash = corpus_hash(corpus)
    h = config_hash(cfg, chash)
    key = f"{corpus.resolve()}|{h}"
    art = _CACHE.get(key)
    if art is None:
        elements = extract_corpus(cfg.extractor, corpus, include_renditions=cfg.include_renditions)
        by_doc: dict[tuple[str, str, str], list[DocChunk]] = {}
        for e in elements:
            by_doc.setdefault((e.doc_id, e.revision, e.source_path), []).append(e)
        cs = ChunkSet()
        for els in by_doc.values():
            part = chunk_document(els, cfg)
            cs.chunks.extend(part.chunks)
            cs.parents.update(part.parents)
        _dedupe_ids(cs)
        art = IndexArtifact(config=cfg, config_hash=h, corpus_hash=chash, chunks=cs.chunks, parents=cs.parents)
        _CACHE[key] = art
    if write and art.path is None:
        art.path = _write(art, Path(root) if root else default_index_root())
    return art


def _dedupe_ids(cs: ChunkSet) -> None:
    """Renditions of the same revision share doc/rev/section: suffix the duplicates so every id stays unique."""
    seen: dict[str, int] = {}
    for c in cs.chunks:
        if c.chunk_id in seen:
            seen[c.chunk_id] += 1
            c.chunk_id = f"{c.chunk_id}~{seen[c.chunk_id]}"
        else:
            seen[c.chunk_id] = 0


def _write(art: IndexArtifact, root: Path) -> Optional[Path]:
    d = root / art.config_hash
    try:
        d.mkdir(parents=True, exist_ok=True)
        (d / "chunks.jsonl").write_text("".join(c.model_dump_json() + "\n" for c in art.chunks), encoding="utf-8")
        (d / "parents.jsonl").write_text("".join(p.model_dump_json() + "\n" for p in art.parents.values()), encoding="utf-8")
        (d / "meta.json").write_text(json.dumps(art.meta, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    except OSError:
        return None                                  # read-only checkout: keep the index in memory
    return d


def load_index(path: Union[str, Path]) -> IndexArtifact:
    d = Path(path)
    meta = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    chunks = [DocChunk.model_validate_json(x) for x in (d / "chunks.jsonl").read_text(encoding="utf-8").splitlines() if x]
    parents = [DocChunk.model_validate_json(x) for x in (d / "parents.jsonl").read_text(encoding="utf-8").splitlines() if x]
    return IndexArtifact(config=IndexConfig(**meta["config"]), config_hash=meta["config_hash"], corpus_hash=meta["corpus_hash"],
                         chunks=chunks, parents={p.chunk_id: p for p in parents}, path=d)


def clear_cache() -> None:
    """Forget built indexes (tests use this to prove a rebuild gives identical files)."""
    _CACHE.clear()
