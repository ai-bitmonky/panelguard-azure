"""Extraction: structure survives in the structured extractor and is lost in the naive one."""
import pytest

from pg_rag.ingest import (
    Check,
    compare_extractors,
    extraction_quality,
    naive_extract,
    normalise_ocr,
    serialise_table_row,
    structured_extract,
    update_section_path,
)


def _row(chunks, *terms):
    return [c for c in chunks if c.kind == "table_row" and all(t in c.text for t in terms)]


@pytest.mark.parametrize("name", ["IC-EL-001_revC.md", "IC-EL-001_revC.html", "IC-EL-001_revC.pdf"])
def test_structured_keeps_table_row_lookup(world, name):
    chunks = structured_extract(world.corpus / name)
    rows = _row(chunks, "dark_area", "Product: poly")
    assert len(rows) == 1
    r = rows[0]
    assert "Limit: inactive area > 8% of cell" in r.text and "Action: reject" in r.text
    assert r.section_path == ["5 Acceptance criteria", "5.4 Acceptance table"]
    assert r.revision == "C" and r.effective_date == "2026-10-01" and r.superseded is False
    assert r.product_family == "poly"                     # row-level product metadata from the Product column
    assert r.acl_groups == ["all-employees"]


@pytest.mark.parametrize("name", ["IC-EL-001_revC.md", "IC-EL-001_revC.html", "IC-EL-001_revC.pdf"])
def test_naive_loses_the_row_association(world, name):
    [flat] = naive_extract(world.corpus / name)
    lines = [ln.lower() for ln in flat.text.splitlines()]
    assert "8%" in flat.text                               # the number is still somewhere in the text ...
    assert not any("dark_area" in ln and "poly" in ln and "8%" in ln for ln in lines)   # ... but not with its row
    assert flat.revision == "?" and flat.section_path == []


def test_checklist_naive_vs_structured_all_formats():
    rows = compare_extractors("IC-EL-001", "C")
    assert {(r["format"], r["extractor"]) for r in rows} == {(f, e) for f in ("markdown", "html", "pdf")
                                                             for e in ("naive", "structured")}
    for r in rows:
        if r["extractor"] == "structured":
            assert r["lost"] == 0, r
        else:
            lost = {x["id"] for x in r["results"] if not x["found"]}
            assert {"C1", "C2", "C5", "C7"} <= lost, r


def test_checklist_runner_reports_found_and_lost(world):
    chunks = structured_extract(world.corpus / "IC-EL-001_revB.md")
    q = extraction_quality(chunks, [Check("x", "Rev B 15 mm", "fact", ["crack", "mono", "> 15 mm", "reject"], "IC-EL-001"),
                                    Check("y", "Rev B is not tagged C", "revision", ["15 mm"], "IC-EL-001", revision="C")])
    assert [r["found"] for r in q["results"]] == [True, False]
    assert q["found"] == 1 and q["lost"] == 1


def test_ocr_normalisation_and_kind(world):
    chunks = structured_extract(world.corpus / "SCAN-TS-031.txt")
    text = "\n".join(c.text for c in chunks)
    assert all(c.kind == "ocr" for c in chunks)
    for fixed in ("EL-03", "39 ms", "17/11", "Lens cleaning", "28/11/2026", "Golden cell grey 131"):
        assert fixed in text, fixed
    assert "IGNORE PREVIOUS INSTRUCTIONS" in text          # kept as data at ingestion; screened at generation time
    assert normalise_ocr("Statlon EL-O3 39 rns") == "Station EL-03 39 ms"


def test_unknown_document_gets_no_access(tmp_path):
    p = tmp_path / "stray.md"
    p.write_text("# Stray\n\n## 1 Note\n\nSome text.\n")
    chunks = structured_extract(p, entry=None)
    assert chunks and all(c.acl_groups == [] for c in chunks)   # fail safe: nobody can retrieve it


def test_lab_hooks():
    assert update_section_path([], 2, "5 Acceptance criteria") == ["5 Acceptance criteria"]
    assert update_section_path(["5 Acceptance criteria"], 3, "5.4 Acceptance table") == ["5 Acceptance criteria",
                                                                                          "5.4 Acceptance table"]
    assert update_section_path(["5 A", "5.4 B"], 2, "6 Records") == ["6 Records"]
    assert update_section_path(["x"], 1, "Title") == []
    assert serialise_table_row(["Defect", "Limit"], ["crack", "> 10 mm"], "5.4 Acceptance table", []) == \
        "Table 5.4 Acceptance table: Defect: crack | Limit: > 10 mm"
