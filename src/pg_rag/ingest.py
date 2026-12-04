"""Document ingestion: two extractors over the same corpus, so the difference can be measured.

naive_extract(path)       flattens a document to plain text. Headings, table rows and revision metadata are lost.
                          (ACL groups are still attached: we never ingest a document without its access list.)
structured_extract(path)  keeps the heading hierarchy (section_path), keeps tables as tables AND as one self-describing
                          record per row ("Defect: crack | Product: mono | Limit: length > 10 mm | Action: reject"),
                          keeps figure captions, reads revision / effective date / product family / ACL from
                          corpus/index.json, reads PDFs with pdfplumber (pypdf fallback) and normalises OCR text.

Both return list[DocChunk] "elements"; chunk.py turns elements into retrieval chunks.
extraction_quality(chunks, checks) is the checklist runner used in Day 2 M1.
"""
from __future__ import annotations

import json
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import lru_cache
from html.parser import HTMLParser
from pathlib import Path
from typing import Optional, Union

from pg_common.schemas import DocChunk
from pg_common.world import corpus_dir as _corpus_dir

from .text import norm_ws, slugify

PathLike = Union[str, Path]
RowSerialiser = Callable[[list[str], list[str], str, list[str]], str]
SectionTracker = Callable[[list[str], int, str], list[str]]


# ----------------------------------------------------------------------------- the two lab hooks (Day 2 M1 gaps)
def serialise_table_row(header: list[str], row: list[str], caption: str, section_path: list[str]) -> str:
    """One table row as a self-describing record. Every value keeps its column name, so the fact survives chunking.

    >>> serialise_table_row(["Defect", "Limit"], ["crack", "> 10 mm"], "5.4 Acceptance table", ["5 Acceptance criteria"])
    'Table 5.4 Acceptance table: Defect: crack | Limit: > 10 mm'
    """
    pairs = [f"{norm_ws(h)}: {norm_ws(v)}" for h, v in zip(header, row, strict=False) if norm_ws(v)]
    return f"Table {norm_ws(caption)}: " + " | ".join(pairs)


def update_section_path(path: list[str], level: int, title: str) -> list[str]:
    """Heading of `level` (1 = document title, 2 = '## 5 ...', 3 = '### 5.4 ...') -> new section path.

    The document title (level 1) is not part of the path. A level-2 heading replaces everything; a level-3 heading
    keeps the level-2 parent. Deeper levels work the same way.
    """
    if level <= 1:
        return []
    return list(path[: level - 2]) + [norm_ws(title)]


# ----------------------------------------------------------------------------- corpus index
@lru_cache(maxsize=8)
def _index_cached(corpus: str) -> tuple:
    entries = json.loads((Path(corpus) / "index.json").read_text(encoding="utf-8"))
    return tuple(json.dumps(e, sort_keys=True) for e in entries)


def corpus_entries(corpus: Optional[PathLike] = None, primary_only: bool = True) -> list[dict]:
    corpus = Path(corpus) if corpus else _corpus_dir()
    entries = [json.loads(s) for s in _index_cached(str(corpus.resolve()))]
    return [e for e in entries if e.get("primary", True)] if primary_only else entries


def entry_for(path: PathLike, corpus: Optional[PathLike] = None) -> Optional[dict]:
    p = Path(path)
    corpus = Path(corpus) if corpus else (p.parent if (p.parent / "index.json").exists() else _corpus_dir())
    for e in corpus_entries(corpus, primary_only=False):
        if Path(e["path"]).name == p.name:
            return e
    return None


def _guess_format(p: Path) -> str:
    return {".md": "markdown", ".html": "html", ".htm": "html", ".pdf": "pdf", ".txt": "text"}.get(p.suffix.lower(), "text")


# ----------------------------------------------------------------------------- block model (shared by md / html / pdf)
@dataclass
class Block:
    kind: str                      # heading | para | li | table | quote | caption
    text: str = ""
    level: int = 0
    rows: list[list[str]] = field(default_factory=list)
    page: Optional[int] = None


def _md_blocks(text: str) -> list[Block]:
    blocks: list[Block] = []
    lines = text.splitlines()
    i = 0
    para: list[str] = []

    def flush() -> None:
        if para:
            blocks.append(Block("para", " ".join(s.strip() for s in para)))
            para.clear()

    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            flush()
            i += 1
            continue
        m = re.match(r"^(#{1,6})\s+(.*)$", s)
        if m:
            flush()
            blocks.append(Block("heading", m.group(2).strip(), level=len(m.group(1))))
            i += 1
            continue
        if s.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            blocks.append(Block("table", rows=rows))
            continue
        if s.startswith(">"):
            flush()
            blocks.append(Block("quote", s.lstrip("> ").strip()))
            i += 1
            continue
        if re.match(r"^[*-]\s+Figure\s+\d+", s):
            flush()
            blocks.append(Block("caption", re.sub(r"^[*-]\s+", "", s)))
            i += 1
            continue
        if re.match(r"^(\d+\.|[*-])\s+", s):
            flush()
            item = [re.sub(r"^[*-]\s+", "", s)]
            i += 1
            while i < len(lines) and lines[i].startswith((" ", "\t")) and lines[i].strip() \
                    and not re.match(r"^(\d+\.|[*-])\s+", lines[i].strip()):
                item.append(lines[i].strip())
                i += 1
            blocks.append(Block("li", " ".join(item)))
            continue
        para.append(s)
        i += 1
    flush()
    return blocks


class _HtmlBlocks(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.blocks: list[Block] = []
        self._buf: list[str] = []
        self._cur: Optional[str] = None
        self._level = 0
        self._rows: Optional[list[list[str]]] = None
        self._row: Optional[list[str]] = None
        self._cell: Optional[list[str]] = None
        self._li_counter: list[int] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "title", "head"):
            self._skip += 1
        elif re.fullmatch(r"h[1-6]", tag):
            self._cur, self._level, self._buf = "heading", int(tag[1]), []
        elif tag == "p" and self._rows is None:
            self._cur, self._buf = "para", []
        elif tag == "blockquote":
            self._cur, self._buf = "quote", []
        elif tag == "ol":
            self._li_counter.append(0)
        elif tag == "li":
            if self._li_counter:
                self._li_counter[-1] += 1
            self._cur, self._buf = "li", []
        elif tag == "figcaption":
            self._cur, self._buf = "caption", []
        elif tag == "table":
            self._rows = []
        elif tag == "tr" and self._rows is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("style", "script", "title", "head"):
            self._skip = max(0, self._skip - 1)
        elif tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(norm_ws("".join(self._cell)))
            self._cell = None
        elif tag == "tr" and self._row is not None and self._rows is not None:
            self._rows.append(self._row)
            self._row = None
        elif tag == "table" and self._rows is not None:
            self.blocks.append(Block("table", rows=self._rows))
            self._rows = None
        elif tag == "ol" and self._li_counter:
            self._li_counter.pop()
        elif self._cur and (re.fullmatch(r"h[1-6]", tag) or tag in ("p", "li", "blockquote", "figcaption")):
            text = norm_ws("".join(self._buf))
            if text:
                self.blocks.append(Block(self._cur, text, level=self._level))
            self._cur, self._buf = None, []

    def handle_data(self, data):
        if self._skip:
            return
        if self._cell is not None:
            self._cell.append(data)
        elif self._cur:
            self._buf.append(data)


def _html_blocks(text: str) -> list[Block]:
    p = _HtmlBlocks()
    p.feed(text)
    p.close()
    return p.blocks


_PDF_HEADING = re.compile(r"^(\d+(?:\.\d+)*)\s+\S")


def _pdf_blocks(path: Path) -> list[Block]:
    """pdfplumber: tables via find_tables(), text lines outside table areas, headings from bold fonts."""
    try:
        import pdfplumber
    except ImportError:  # pragma: no cover - pdfplumber is in requirements/rag.txt
        return _pdf_blocks_pypdf(path)
    blocks: list[Block] = []
    try:
        with pdfplumber.open(str(path)) as pdf:
            for pno, page in enumerate(pdf.pages, start=1):
                tables = page.find_tables()
                bboxes = [t.bbox for t in tables]

                def outside(obj, _b=bboxes):
                    x = (obj.get("x0", 0) + obj.get("x1", 0)) / 2
                    y = (obj.get("top", 0) + obj.get("bottom", 0)) / 2
                    return not any(b[0] <= x <= b[2] and b[1] <= y <= b[3] for b in _b)

                items: list[tuple[float, Block]] = []
                for t in tables:
                    rows = [[norm_ws(c or "") for c in r] for r in t.extract()]
                    items.append((t.bbox[1], Block("table", rows=rows, page=pno)))
                for ln in page.filter(outside).extract_text_lines():
                    ch = ln["chars"][0]
                    bold = "Bold" in ch.get("fontname", "")
                    txt = norm_ws(ln["text"])
                    if bold:
                        m = _PDF_HEADING.match(txt)
                        level = 1 if ch.get("size", 0) >= 16 else (m.group(1).count(".") + 2 if m else 2)
                        items.append((ln["top"], Block("heading", txt, level=level, page=pno)))
                    elif re.match(r"^\d+\s+\S", txt) and ch.get("size", 0) > 10.5:
                        items.append((ln["top"], Block("li", re.sub(r"^\d+\s+", "", txt), page=pno)))
                    else:
                        items.append((ln["top"], Block("cont", txt, page=pno)))
                items.sort(key=lambda it: it[0])
                for _, b in items:
                    prev = blocks[-1] if blocks else None
                    if b.kind == "cont":
                        if prev is not None and prev.kind in ("li", "para") and not prev.text.endswith((".", ":")):
                            prev.text = f"{prev.text} {b.text}"
                        elif prev is not None and prev.kind == "para":
                            prev.text = f"{prev.text} {b.text}"
                        else:
                            blocks.append(Block("para", b.text, page=b.page))
                    else:
                        blocks.append(b)
    except Exception:  # noqa: BLE001 - a broken PDF falls back to the simpler reader
        return _pdf_blocks_pypdf(path)
    return blocks


def _pdf_blocks_pypdf(path: Path) -> list[Block]:
    from pypdf import PdfReader

    blocks: list[Block] = []
    for pno, page in enumerate(PdfReader(str(path)).pages, start=1):
        for ln in (page.extract_text() or "").splitlines():
            t = norm_ws(ln)
            if not t:
                continue
            m = _PDF_HEADING.match(t)
            if m and not t.endswith(".") and len(t) < 60 and "." in m.group(1) + "." and t.split()[1][:1].isupper():
                blocks.append(Block("heading", t, level=m.group(1).count(".") + 2, page=pno))
            else:
                blocks.append(Block("para", t, page=pno))
    return blocks


# ----------------------------------------------------------------------------- OCR normalisation
_OCR_UNITS = {"rns": "ms", "rnm": "mm", "nnm": "mm"}


@lru_cache(maxsize=4)
def _vocabulary(corpus: str) -> frozenset[str]:
    """Words of the clean (non-OCR) documents: the reference list for fixing OCR letter confusions."""
    words: set[str] = set()
    for e in corpus_entries(corpus, primary_only=True):
        if e.get("kind") == "ocr":
            continue
        p = Path(corpus).parent / e["path"]
        if p.exists():
            words.update(re.findall(r"[a-z]+", p.read_text(encoding="utf-8").lower()))
    return frozenset(words | _COMMON_WORDS)


# A few everyday words that a shift note uses but the manuals may not.
_COMMON_WORDS = frozenset("again lines line today yesterday tomorrow says look looks long queue many most".split())


def _fix_token(tok: str, vocab: frozenset[str]) -> str:
    core = re.match(r"^([^A-Za-z0-9]*)(.*?)([^A-Za-z0-9]*)$", tok)
    pre, word, post = core.groups() if core else ("", tok, "")
    if not word:
        return tok
    if "-" in word and not word.startswith("-"):
        return pre + "-".join(_fix_token(part, vocab) for part in word.split("-")) + post
    if "/" in word:
        return pre + "/".join(_fix_token(part, vocab) for part in word.split("/")) + post
    letters = sum(c.isalpha() for c in word)
    digits = sum(c.isdigit() for c in word)
    if word.lower() in _OCR_UNITS:
        return pre + _OCR_UNITS[word.lower()] + post
    if digits and letters and digits >= letters:                  # '1O' -> '10', '2B' -> '28', '0l' -> '01'
        return pre + word.translate(str.maketrans({"O": "0", "o": "0", "l": "1", "I": "1", "B": "8", "S": "5"})) + post
    if letters and word.lower() not in vocab and len(word) > 2:
        swaps = [("1", "l"), ("1", "i"), ("l", "i"), ("0", "o"), ("rn", "m"), ("I", "l")]
        for a, b in swaps:
            cand = word.replace(a, b)
            if cand != word and cand.lower() in vocab:
                return pre + cand + post
            for i in range(len(word)):                     # one position at a time: 'llnes' -> 'lines'
                if word.startswith(a, i):
                    cand = word[:i] + b + word[i + len(a):]
                    if cand.lower() in vocab:
                        return pre + cand + post
    if digits and letters and word.upper() == word and len(word) <= 3:  # 'O3' style ids handled above; keep others
        return tok
    return tok


def normalise_ocr(text: str, corpus: Optional[PathLike] = None) -> str:
    """Fix typical OCR confusions using the vocabulary of the clean documents. Line structure is kept."""
    vocab = _vocabulary(str(Path(corpus).resolve()) if corpus else str(_corpus_dir().resolve()))
    out_lines = []
    for ln in text.splitlines():
        out_lines.append(" ".join(_fix_token(t, vocab) for t in ln.split(" ")))
    return "\n".join(out_lines)


def _ocr_blocks(text: str) -> list[Block]:
    """Shift notes: header line, numbered items and free lines. Each item / line is one block."""
    blocks: list[Block] = []
    cur: Optional[Block] = None
    for ln in text.splitlines():
        s = ln.strip()
        if not s:
            cur = None
            continue
        if re.match(r"^\d+\.\s+", s):
            cur = Block("li", s)
            blocks.append(cur)
        elif ln.startswith((" ", "\t")) and cur is not None:
            cur.text = f"{cur.text} {s}"
        else:
            cur = Block("para", s)
            blocks.append(cur)
    return blocks


# ----------------------------------------------------------------------------- element emission
def _meta(entry: Optional[dict], path: Path) -> dict:
    """Metadata from corpus/index.json. Unknown document -> fail safe: no ACL group (nobody can retrieve it)."""
    if entry is None:
        return {"doc_id": path.stem, "title": path.stem, "product_family": "*", "revision": "?", "effective_date": None,
                "superseded": False, "acl_groups": [], "kind": "text", "source_path": str(path)}
    return {"doc_id": entry["doc_id"], "title": entry["title"], "product_family": entry.get("product_family", "*"),
            "revision": entry.get("revision", "?"), "effective_date": entry.get("effective_date"),
            "superseded": bool(entry.get("superseded")), "acl_groups": list(entry.get("acl_groups") or []),
            "kind": entry.get("kind", "text"), "source_path": entry["path"]}


def _emit(blocks: list[Block], meta: dict, *, row_serialiser: RowSerialiser, section_tracker: SectionTracker) -> list[DocChunk]:
    out: list[DocChunk] = []
    path: list[str] = []
    counters: dict[str, int] = {}
    ocr = meta["kind"] == "ocr"

    def add(kind: str, text: str, *, page: Optional[int] = None, product: Optional[str] = None) -> None:
        text = text.strip()
        if not text:
            return
        slug = slugify(path[-1]) if path else "front"
        n = counters.get(slug, 0) + 1
        counters[slug] = n
        out.append(DocChunk(
            chunk_id=f"{meta['doc_id']}:{meta['revision']}:{slug}:e{n}", doc_id=meta["doc_id"], title=meta["title"],
            product_family=product or meta["product_family"], revision=meta["revision"], effective_date=meta["effective_date"],
            superseded=meta["superseded"], section_path=list(path), page=page, kind="ocr" if ocr else kind, text=text,
            acl_groups=list(meta["acl_groups"]), source_path=meta["source_path"],
        ))

    for b in blocks:
        if b.kind == "heading":
            path = section_tracker(path, b.level, b.text)
            continue
        if b.kind == "table":
            if not b.rows:
                continue
            header, body = b.rows[0], b.rows[1:]
            caption = path[-1] if path else "Document control"
            md = [f"Table {caption}", "| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
            md += ["| " + " | ".join(r) + " |" for r in body]
            add("table", "\n".join(md), page=b.page)
            pcol = next((i for i, h in enumerate(header) if h.strip().lower() == "product"), None)
            for r in body:
                product = None
                if pcol is not None and pcol < len(r) and r[pcol].strip().lower() in ("mono", "poly"):
                    product = r[pcol].strip().lower()       # row-level product family metadata
                add("table_row", row_serialiser(header, r, caption, list(path)), page=b.page, product=product)
            continue
        kind = {"caption": "figure_caption"}.get(b.kind, "text")
        add(kind, b.text, page=b.page)
    return out


def structured_extract(path: PathLike, *, entry: Optional[dict] = None, row_serialiser: RowSerialiser = serialise_table_row,
                       section_tracker: SectionTracker = update_section_path) -> list[DocChunk]:
    """Structure-preserving extraction (Markdown, HTML, PDF, OCR text) -> list[DocChunk] elements."""
    p = Path(path)
    entry = entry if entry is not None else entry_for(p)
    meta = _meta(entry, p)
    fmt = (entry or {}).get("format") or _guess_format(p)
    if fmt == "pdf":
        blocks = _pdf_blocks(p)
    else:
        raw = p.read_text(encoding="utf-8")
        if meta["kind"] == "ocr":
            blocks = _ocr_blocks(normalise_ocr(raw, p.parent))
        elif fmt == "html":
            blocks = _html_blocks(raw)
        elif fmt == "markdown":
            blocks = _md_blocks(raw)
        else:
            blocks = [Block("para", norm_ws(par)) for par in re.split(r"\n\s*\n", raw) if par.strip()]
    return _emit(blocks, meta, row_serialiser=row_serialiser, section_tracker=section_tracker)


# ----------------------------------------------------------------------------- naive extractor
class _TextDump(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in ("style", "script", "title", "head"):
            self._skip += 1

    def handle_endtag(self, tag):
        if tag in ("style", "script", "title", "head"):
            self._skip = max(0, self._skip - 1)
        else:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self._skip and data.strip():
            self.parts.append(data.strip())


def naive_text(path: PathLike) -> str:
    """'Save as plain text': every table cell and heading becomes a loose line; no structure is kept."""
    p = Path(path)
    fmt = _guess_format(p)
    if fmt == "pdf":
        from pypdf import PdfReader

        return "\n".join(pg.extract_text() or "" for pg in PdfReader(str(p)).pages)
    raw = p.read_text(encoding="utf-8")
    if fmt == "html":
        d = _TextDump()
        d.feed(raw)
        return re.sub(r"\n\s*\n+", "\n", "".join(x if x == "\n" else x + " " for x in d.parts))
    if fmt == "markdown":
        lines = []
        for ln in raw.splitlines():
            s = ln.strip()
            if s.startswith("|"):
                cells = [c.strip() for c in s.strip("|").split("|")]
                if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    continue
                lines.extend(c for c in cells if c)        # each cell on its own line: the row association is gone
            else:
                lines.append(re.sub(r"^#+\s*|^>\s*|^[*-]\s+", "", s))
        return "\n".join(lines)
    return raw


def naive_extract(path: PathLike, *, entry: Optional[dict] = None) -> list[DocChunk]:
    """Flatten to text. One element per document. Revision, section path and row structure are NOT kept."""
    p = Path(path)
    entry = entry if entry is not None else entry_for(p)
    meta = _meta(entry, p)
    return [DocChunk(
        chunk_id=f"{meta['doc_id']}:?:flat:e1", doc_id=meta["doc_id"], title=meta["doc_id"], product_family="*",
        revision="?", effective_date=None, superseded=False, section_path=[], kind="text", text=naive_text(p),
        acl_groups=list(meta["acl_groups"]), source_path=meta["source_path"],
    )]


EXTRACTORS: dict[str, Callable[..., list[DocChunk]]] = {"naive": naive_extract, "structured": structured_extract}


def extract_corpus(extractor: str = "structured", corpus: Optional[PathLike] = None,
                   include_renditions: bool = False) -> list[DocChunk]:
    """Run one extractor over every primary document (plus the PDF/HTML renditions when asked)."""
    corpus = Path(corpus) if corpus else _corpus_dir()
    fn = EXTRACTORS[extractor]
    out: list[DocChunk] = []
    for e in corpus_entries(corpus, primary_only=not include_renditions):
        out.extend(fn(corpus.parent / e["path"], entry=e))
    return out


# ----------------------------------------------------------------------------- extraction-quality checklist
@dataclass
class Check:
    """A fact that must survive extraction.

    kind = "fact"      all `terms` appear together in ONE line of one chunk (a table row read as a unit)
           "section"   a chunk holding all `terms` has a section_path entry starting with `section`
           "revision"  a chunk holding all `terms` carries revision == `revision` (and the effective date, if given)
           "acl"       every chunk of `doc_id` carries `acl_groups`
    """
    id: str
    description: str
    kind: str
    terms: list[str] = field(default_factory=list)
    doc_id: Optional[str] = None
    section: Optional[str] = None
    revision: Optional[str] = None
    effective_date: Optional[str] = None
    acl_groups: Optional[list[str]] = None


def default_checks() -> list[Check]:
    """The IC-EL-001 Rev C checklist used in Day 2 M1."""
    return [
        Check("C1", "Rev C crack limit: crack + mono + > 10 mm + reject in one record", "fact",
              ["crack", "mono", "> 10 mm", "reject"], "IC-EL-001"),
        Check("C2", "Table lookup: dark_area + poly + 8% + reject in one record", "fact",
              ["dark_area", "poly", "8%", "reject"], "IC-EL-001"),
        Check("C3", "Table lookup: a crack touching a busbar is a reject", "fact",
              ["any crack touching a busbar", "reject"], "IC-EL-001"),
        Check("C4", "Table lookup: finger_break + more than 3 interrupted fingers + manual review", "fact",
              ["finger_break", "more than 3 interrupted fingers", "manual review"], "IC-EL-001"),
        Check("C5", "Section reference: the 10 mm reject rule sits in section 5.1", "section",
              ["reject if crack length > 10 mm"], "IC-EL-001", section="5.1"),
        Check("C6", "Section reference: the acceptance table sits in section 5.4", "section",
              ["dark_area", "8%"], "IC-EL-001", section="5.4"),
        Check("C7", "Revision tag: the 10 mm rule is tagged Rev C, effective 2026-10-01", "revision",
              ["10 mm"], "IC-EL-001", revision="C", effective_date="2026-10-01"),
        Check("C8", "Access list: every IC-EL-001 chunk carries all-employees", "acl", [], "IC-EL-001",
              acl_groups=["all-employees"]),
    ]


def _lines(c: DocChunk) -> list[str]:
    return [norm_ws(x).lower() for x in c.text.splitlines() if x.strip()]


def run_check(chunks: list[DocChunk], chk: Check) -> tuple[bool, str]:
    pool = [c for c in chunks if chk.doc_id is None or c.doc_id == chk.doc_id]
    terms = [t.lower() for t in chk.terms]
    holding = [c for c in pool if all(t in norm_ws(c.text).lower() for t in terms)]
    if chk.kind == "fact":
        for c in pool:
            for ln in _lines(c):
                if all(t in ln for t in terms):
                    return True, f"found in {c.chunk_id}: {ln[:90]}"
        return False, "no single line/record holds all terms" if holding else "terms not found together in any chunk"
    if chk.kind == "section":
        for c in holding:
            if any(s.startswith(chk.section or "") for s in c.section_path):
                return True, f"{c.chunk_id} section {' > '.join(c.section_path)}"
        return False, "no section path" if holding else "text not found"
    if chk.kind == "revision":
        for c in holding:
            if c.revision == chk.revision and (chk.effective_date is None or c.effective_date == chk.effective_date):
                return True, f"{c.chunk_id} rev {c.revision} effective {c.effective_date}"
        return False, (f"revision tag is '{holding[0].revision}'" if holding else "text not found")
    if chk.kind == "acl":
        ok = bool(pool) and all(sorted(c.acl_groups) == sorted(chk.acl_groups or []) for c in pool)
        return ok, ("all chunks carry the ACL" if ok else "missing or wrong ACL on some chunks")
    return False, f"unknown check kind '{chk.kind}'"


def extraction_quality(chunks: list[DocChunk], checks: Optional[list[Check]] = None) -> dict:
    """Checklist runner: {"found": n, "lost": n, "results": [{id, description, found, detail}]}."""
    checks = checks if checks is not None else default_checks()
    results = []
    for chk in checks:
        ok, detail = run_check(chunks, chk)
        results.append({"id": chk.id, "description": chk.description, "found": ok, "detail": detail})
    found = sum(r["found"] for r in results)
    return {"found": found, "lost": len(results) - found, "results": results}


def compare_extractors(doc_id: str = "IC-EL-001", revision: str = "C", corpus: Optional[PathLike] = None,
                       checks: Optional[list[Check]] = None) -> list[dict]:
    """Checklist for naive vs structured extraction on every rendition (md / html / pdf) of one document revision."""
    corpus = Path(corpus) if corpus else _corpus_dir()
    rows = []
    for e in corpus_entries(corpus, primary_only=False):
        if e["doc_id"] != doc_id or e["revision"] != revision:
            continue
        for name, fn in EXTRACTORS.items():
            q = extraction_quality(fn(corpus.parent / e["path"], entry=e), checks)
            rows.append({"format": e["format"], "extractor": name, "found": q["found"], "lost": q["lost"],
                         "results": q["results"]})
    return rows
