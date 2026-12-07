"""S1 Ingest and chunk: read the documents, cut them into chunks, keep tables and conditions whole, attach metadata.

python -c "from capstone_service.build.pipeline import s01_ingest"   (used by S2 and the runner)
"""
# YOUR FILE. Contract and spec: capstone_service/build/stages/01_ingest/README.md and the roadmap, section 6.1.
# Check it: python -m capstone_service.build.checks.check_s01
import json
import re
from pathlib import Path

from capstone_service.given import StageError

LIST_KEYS = ("models", "variants", "controllers")
INT_KEYS = ("serial_from", "serial_to")


def parse_document(path) -> dict:
    """One document: the front-matter fields (lists and numbers converted), plus "body" and "path"."""
    raise NotImplementedError("S1 parse_document")


def load_documents(docs_dir) -> list[dict]:
    """Every .md document under docs_dir (sub-folders included), sorted by (doc_id, revision)."""
    raise NotImplementedError("S1 load_documents")


def chunk_fixed(doc, size=300, overlap=100) -> list[dict]:
    """Windows of `size` words that overlap by `overlap` words, joined with single spaces."""
    raise NotImplementedError("S1 chunk_fixed")


def clean_lines(body) -> list[str]:
    """The lines of the body without page-break markers and the running header line after each of them."""
    raise NotImplementedError("S1 clean_lines")


def chunk_structure(doc, max_words=200) -> list[dict]:
    """One chunk per numbered section; short sections joined to the next; long tables split between row groups."""
    raise NotImplementedError("S1 chunk_structure")


def chunk_documents(docs, method="fixed") -> list[dict]:
    """All chunks of all documents with one method (fixed or structure), sorted by chunk_id."""
    raise NotImplementedError("S1 chunk_documents")


def write_chunks(chunks, out_jsonl) -> None:
    """One JSON object per line; create the folder."""
    raise NotImplementedError("S1 write_chunks")
