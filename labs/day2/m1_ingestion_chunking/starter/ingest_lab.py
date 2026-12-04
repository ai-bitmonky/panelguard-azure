"""Day 2 M1 - ingestion and chunking lab (STARTER: fill lab gaps 1 and 2).

Run:  python labs/day2/m1_ingestion_chunking/starter/ingest_lab.py
Test: PG_LAB_TARGET=starter pytest labs/day2/m1_ingestion_chunking -q
"""
from __future__ import annotations

import sys
from pathlib import Path

from pg_common.llm import StubLLM
from pg_common.world import corpus_dir
from pg_rag.chunk import CHUNKERS, IndexConfig, build_index
from pg_rag.ingest import corpus_entries, extraction_quality, naive_extract, structured_extract
from pg_rag.text import norm_ws


# ----------------------------------------------------------------------------- lab gap 1
def serialise_table_row(header: list[str], row: list[str], caption: str, section_path: list[str]) -> str:
    """One table row as a self-describing record: 'Table <caption>: <header>: <value> | <header>: <value> ...'.
    Empty cells are left out. Whitespace inside cells is collapsed to single spaces."""
    # TODO(lab): pair each header with its cell value as "Header: value", skip empty cells, join the pairs with " | "
    #            and put "Table <caption>: " in front. Hint: norm_ws() collapses whitespace.
    raise NotImplementedError("lab gap 1")


# ----------------------------------------------------------------------------- lab gap 2
def update_section_path(path: list[str], level: int, title: str) -> list[str]:
    """Heading level 1 = document title (not in the path). Level 2 starts a new path. Level 3 keeps its level-2 parent."""
    # TODO(lab): level 1 -> []; level 2 -> [title]; level 3 -> [the level-2 entry, title]; deeper levels the same way.
    raise NotImplementedError("lab gap 2")


# ----------------------------------------------------------------------------- the rest is complete
def extract(path: Path):
    """Structure-preserving extraction that uses YOUR two functions."""
    return structured_extract(path, row_serialiser=serialise_table_row, section_tracker=update_section_path)


def checklist(doc_id: str = "IC-EL-001", revision: str = "C") -> list[dict]:
    """Extraction-quality checklist for naive vs your structured extractor, on every format of the document."""
    rows = []
    for e in corpus_entries(primary_only=False):
        if e["doc_id"] != doc_id or e["revision"] != revision:
            continue
        p = corpus_dir().parent / e["path"]
        for name, chunks in (("naive", naive_extract(p, entry=e)), ("structured (yours)", extract(p))):
            q = extraction_quality(chunks)
            rows.append({"format": e["format"], "extractor": name, "found": q["found"], "lost": q["lost"],
                         "lost_checks": [r["id"] for r in q["results"] if not r["found"]]})
    return rows


def _rev_c_table_rows() -> list[list[str]]:
    els = structured_extract(corpus_dir() / "IC-EL-001_revC.md")
    table = next(e for e in els if e.kind == "table" and "5.4" in e.text.splitlines()[0])
    lines = table.text.splitlines()[3:]
    return [[c.strip() for c in ln.strip().strip("|").split("|")] for ln in lines]


def chunk_comparison() -> list[dict]:
    """Naive text + fixed windows, then the structured elements with each of the four chunkers: size, section paths,
    and how many of the 7 acceptance-table rows stay whole inside one chunk."""
    rows = _rev_c_table_rows()
    out = []
    for extractor, chunker in [("naive", "fixed")] + [("structured", c) for c in CHUNKERS]:
        art = build_index(IndexConfig(extractor=extractor, chunker=chunker, size=120, overlap=20), write=False)
        mine = [c for c in art.chunks if c.doc_id == "IC-EL-001" and c.revision in ("C", "?")
                and "revC" in c.source_path]
        words = [len(c.text.split()) for c in mine]

        def whole(r, chunks=mine):
            md = " | ".join(r)
            return any(md in norm_ws(c.text) or all(f": {v}" in c.text for v in r) for c in chunks)

        out.append({"chunker": f"{extractor} + {chunker}", "chunks": len(mine), "mean_words": round(sum(words) / len(words), 1),
                     "max_words": max(words), "with_section_path": f"{sum(bool(c.section_path) for c in mine)}/{len(mine)}",
                     "table_rows_whole": f"{sum(whole(r) for r in rows)}/{len(rows)}"})
    return out


def bigger_context_demo(question: str = "How often must the EL camera lens be cleaned?") -> dict:
    """Give the model the WHOLE document both ways. A big context window cannot restore a lost row association."""
    p = corpus_dir() / "MNT-EL-020.md"
    llm = StubLLM()
    out = {}
    for name, chunks in (("naive", naive_extract(p)), ("structured", extract(p))):
        ctx = "\n".join(f"[[chunk:{c.chunk_id}]]\n{c.text}\n[[/chunk]]" for c in chunks)
        text, _ = llm.extract(f"{ctx}\nQuestion: {question}")
        out[name] = text
    return out


def main() -> int:
    print("Extraction-quality checklist (IC-EL-001 Rev C, 8 checks)")
    print("| format | extractor | found | lost | lost checks |\n|---|---|---|---|---|")
    for r in checklist():
        print(f"| {r['format']} | {r['extractor']} | {r['found']} | {r['lost']} | {', '.join(r['lost_checks']) or '-'} |")
    print("\nChunking comparison (IC-EL-001 Rev C)")
    print("| chunker | chunks | mean words | max words | with section path | acceptance-table rows kept whole |")
    print("|---|---|---|---|---|---|")
    for r in chunk_comparison():
        print(f"| {r['chunker']} | {r['chunks']} | {r['mean_words']} | {r['max_words']} | {r['with_section_path']} | "
              f"{r['table_rows_whole']} |")
    print("\nWhole MNT-EL-020 in the context, question: How often must the EL camera lens be cleaned?")
    for k, v in bigger_context_demo().items():
        print(f"  {k:10s} -> {v}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
