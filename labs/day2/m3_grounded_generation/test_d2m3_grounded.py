"""Day 2 M3 tests. Default target: solution/. Your work: PG_LAB_TARGET=starter pytest labs/day2/m3_grounded_generation -q"""
from __future__ import annotations

import sys
from pathlib import Path

from pg_common.schemas import DocChunk, RetrievalHit

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _labload import load  # noqa: E402

lab = load(HERE, "grounded_lab")
EV = {"MNT:A:1-intervals:2": "Task: Lens cleaning | Interval: every 7 days"}


def _hit(score):
    return RetrievalHit(chunk=DocChunk(chunk_id="MNT:A:1-intervals:2", doc_id="MNT", title="t", revision="A", text="x"),
                        score=score, retriever="hybrid", rank=1)


def test_gap1_citation_verification():
    kept, removed = lab.verify_citations([
        ("Clean the lens every 7 days.", ["MNT:A:1-intervals:2"]),
        ("Clean the lens every 14 days.", ["MNT:A:1-intervals:2"]),
        ("Clean the lens weekly.", []),
        ("Clean the lens every 7 days.", ["MNT:A:9-made-up:1"]),
    ], EV)
    assert kept == [("Clean the lens every 7 days.", ["MNT:A:1-intervals:2"])]
    reasons = [r[2] for r in removed]
    assert reasons[0].startswith("number not in evidence") and reasons[1] == "no citation"
    assert reasons[2].startswith("unknown id")


def test_gap2_abstain_rule():
    ok = [("Clean the lens every 7 days.", ["MNT:A:1-intervals:2"])]
    assert lab.should_abstain([], ok) == (True, "no_evidence")
    assert lab.should_abstain([_hit(0.1)], ok, cutoff=0.3) == (True, "no_evidence")
    assert lab.should_abstain([_hit(0.9)], [], cutoff=0.3) == (True, "no_evidence")
    assert lab.should_abstain([_hit(0.9)], ok, cutoff=0.3) == (False, None)


def test_three_cases_and_fluent_fake():
    a = lab.answer("What is the dark area reject limit for poly cells?", "op.asha", product_family="poly")
    assert not a["abstained"] and "8%" in a["text"] and ("IC-EL-001", "C") in {c[:2] for c in a["citations"]}
    u = lab.answer("What torque should be used on the junction box screws?", "mp.vikram")
    assert u["abstained"] and u["citations"] == []
    c = lab.answer("What was the crack length limit in Revision B, before October 2026?", "aud.meera")
    assert "15 mm" in c["text"] and {"B", "C"} <= {x[1] for x in c["citations"]}
    assert c["revision_notes"] and "Revision C is effective" in c["revision_notes"][0]
    f = lab.fluent_but_unsupported()
    assert f["abstained"] and f["removed"] and "12%" in f["removed"][0][0]
