"""Chunk ids are deterministic and the index build is repeatable and versioned."""
import json
import re

from pg_rag.chunk import IndexConfig, build_index, clear_cache, fixed, load_index, parent_child
from pg_rag.ingest import structured_extract

ID_RE = re.compile(r"^[A-Z0-9-]+:[A-Z?-]:[a-z0-9-]+:\d+(~\d+)?$")


def test_chunk_ids_stable_and_well_formed(tmp_path):
    clear_cache()
    a = build_index(IndexConfig(), root=tmp_path / "a")
    clear_cache()
    b = build_index(IndexConfig(), root=tmp_path / "b")
    assert [c.chunk_id for c in a.chunks] == [c.chunk_id for c in b.chunks]
    assert a.config_hash == b.config_hash
    assert len({c.chunk_id for c in a.chunks}) == len(a.chunks)
    assert all(ID_RE.match(c.chunk_id) for c in a.chunks), [c.chunk_id for c in a.chunks if not ID_RE.match(c.chunk_id)][:3]
    for f in ("chunks.jsonl", "parents.jsonl", "meta.json"):
        assert (a.path / f).read_bytes() == (b.path / f).read_bytes(), f
    meta = json.loads((a.path / "meta.json").read_text())
    assert meta["config"]["chunker"] == "parent_child" and len(meta["corpus_hash"]) == 64
    again = load_index(a.path)
    assert [c.chunk_id for c in again.chunks] == [c.chunk_id for c in a.chunks]


def test_config_change_changes_the_version(tmp_path):
    a = build_index(IndexConfig(chunker="parent_child"), write=False)
    b = build_index(IndexConfig(chunker="fixed", size=80, overlap=10), write=False)
    assert a.config_hash != b.config_hash


def test_parent_child_links(world):
    cs = parent_child(structured_extract(world.corpus / "IC-EL-001_revC.md"))
    assert cs.parents
    for c in cs.chunks:
        assert c.parent_id in cs.parents
        assert c.chunk_id.rsplit(":", 1)[0] == c.parent_id.rsplit(":", 1)[0]
    table_children = [c for c in cs.chunks if c.kind == "table_row" and "5-4" in c.chunk_id]
    assert len(table_children) == 7


def test_fixed_windows_overlap(world):
    cs = fixed(structured_extract(world.corpus / "TS-EL-030.md"), size=40, overlap=10)
    w0, w1 = cs.chunks[0].text.split(), cs.chunks[1].text.split()
    assert len(w0) == 40 and w0[-10:] == w1[:10]
