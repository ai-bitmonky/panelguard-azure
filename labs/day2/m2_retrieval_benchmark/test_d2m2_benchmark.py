"""Day 2 M2 tests. Default target: solution/. Your work: PG_LAB_TARGET=starter pytest labs/day2/m2_retrieval_benchmark -q"""
from __future__ import annotations

import sys
from pathlib import Path

from pg_common.schemas import DocChunk, Principal, Role
from pg_rag.retrieve import rrf_fuse

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _labload import load  # noqa: E402

lab = load(HERE, "bench_lab")


def _c(cid, groups):
    return DocChunk(chunk_id=cid, doc_id=cid.split(":")[0], title="t", revision="A", text="x", acl_groups=groups)


def test_gap1_rrf_matches_reference():
    lists = [[3, 1, 2], [1, 4], [2, 3, 1]]
    got = lab.rrf(lists)
    assert got == rrf_fuse(lists)
    assert got[0][0] == 1 and abs(got[0][1] - (1 / 62 + 1 / 61 + 1 / 63)) < 1e-12
    assert lab.rrf([[5, 6], [6, 5]]) == [(5, 1 / 61 + 1 / 62), (6, 1 / 61 + 1 / 62)]   # tie: smaller id first
    assert lab.rrf([]) == []


def test_gap2_acl_filter_fails_closed(principals):
    chunks = [_c("IC-EL-001:C:x:1", ["all-employees"]), _c("SQA-PV-007:A:x:1", ["supplier-quality"]), _c("STRAY:A:x:1", [])]
    assert [c.doc_id for c in lab.acl_filter(chunks, principals["op.asha"])] == ["IC-EL-001"]
    assert [c.doc_id for c in lab.acl_filter(chunks, principals["aud.meera"])] == ["IC-EL-001", "SQA-PV-007"]
    assert lab.acl_filter(chunks, Principal(id="x", roles=[Role.OPERATOR], groups=[])) == []
    assert lab.acl_filter(chunks, None) == []


def test_benchmark_selects_on_dev_and_acl_double_check(tmp_path):
    best, reports = lab.run_benchmark()
    names = [r.config_name for r in reports]
    assert {"baseline", "bm25", "dense", "hybrid", "hybrid+rerank", "hybrid-no-filters"} <= set(names)
    assert all(r.split == "dev" for r in reports)
    agg = {r.config_name: r.aggregate for r in reports}
    assert agg[best.name]["accuracy"] == max(a["accuracy"] for a in agg.values())
    assert all(a["leaks"] == 0 for a in agg.values())
    assert lab.acl_double_check(best) == 0
    assert "## Decision" in lab.adr(best, reports)
