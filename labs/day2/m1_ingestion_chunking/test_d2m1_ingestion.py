"""Day 2 M1 tests. Default target: solution/. Your work: PG_LAB_TARGET=starter pytest labs/day2/m1_ingestion_chunking -q"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _labload import load  # noqa: E402

lab = load(HERE, "ingest_lab")


def test_gap1_row_serialiser():
    s = lab.serialise_table_row(["Defect", "Product", "Limit", "Action"], ["dark_area", "poly", "inactive area >  8% of cell", "reject"],
                                "5.4 Acceptance table", ["5 Acceptance criteria", "5.4 Acceptance table"])
    assert s == "Table 5.4 Acceptance table: Defect: dark_area | Product: poly | Limit: inactive area > 8% of cell | Action: reject"
    assert lab.serialise_table_row(["A", "B"], ["x", ""], "T", []) == "Table T: A: x"


def test_gap2_section_path():
    p = lab.update_section_path([], 1, "IC-EL-001 EL inspection acceptance criteria")
    assert p == []
    p = lab.update_section_path(p, 2, "5 Acceptance criteria")
    p = lab.update_section_path(p, 3, "5.4 Acceptance table")
    assert p == ["5 Acceptance criteria", "5.4 Acceptance table"]
    assert lab.update_section_path(p, 3, "5.5 Other") == ["5 Acceptance criteria", "5.5 Other"]
    assert lab.update_section_path(p, 2, "6 Records") == ["6 Records"]


def test_checklist_structured_keeps_all_facts_naive_loses_rows():
    rows = lab.checklist()
    assert len(rows) == 6
    for r in rows:
        if r["extractor"].startswith("structured"):
            assert r["lost"] == 0, r
        else:
            assert {"C1", "C2", "C5", "C7"} <= set(r["lost_checks"]), r


def test_chunk_comparison_and_bigger_context():
    table = {r["chunker"]: r for r in lab.chunk_comparison()}
    assert table["naive + fixed"]["table_rows_whole"] == "0/7"
    assert table["structured + parent_child"]["table_rows_whole"] == "7/7"
    demo = lab.bigger_context_demo()
    assert "7 days" not in demo["naive"] and "7 days" in demo["structured"]
