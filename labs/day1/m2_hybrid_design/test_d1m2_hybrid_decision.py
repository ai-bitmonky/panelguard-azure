"""Day 1 M2 - tests for the hybrid decision. Default target: solution/. Check your own work: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")
FIXTURES = sorted((HERE / "fixtures").glob("*.json"))


def _load(name: str):
    modname = f"_d1m2_{TARGET}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


hd = _load("hybrid_decision")


def _case(stem: str) -> dict:
    return hd.load_case(HERE / "fixtures" / f"{stem}.json")


def _decide(c: dict, rules=None, **kw):
    rules = hd.evaluate_rules(c["regions"], c["ocr"], c["spec"]) if rules is None else rules
    return hd.decide(c["regions"], c["ocr"], c["vlm"], rules, known_symbols=c["known_symbols"],
                     revision=c["effective_revision"], drawing=c["drawing"], **kw)


def test_six_fixtures_present():
    assert len(FIXTURES) == 6


@pytest.mark.parametrize("path", FIXTURES, ids=[p.stem for p in FIXTURES])
def test_fixture_expected_outcome(path):
    expected = json.loads(path.read_text(encoding="utf-8"))["expected"]
    d = hd.run_case(path)
    assert d.outcome == expected["outcome"]
    assert set(expected["codes"]) <= set(d.codes())
    assert set(expected["failed_components"]) <= set(d.failed_components)
    for fl in expected.get("flags", []):
        assert fl in d.flags


@pytest.mark.parametrize("path", FIXTURES, ids=[p.stem for p in FIXTURES])
def test_every_reason_has_lineage(path):
    c = hd.load_case(path)
    d = hd.run_case(path)
    for r in d.reasons:
        assert r.doc_id == c["drawing"].doc_id and r.revision == c["drawing"].revision
    known_ids = {x.region_id for x in c["regions"]}
    for r in d.reasons:
        assert set(r.region_ids) <= known_ids | {s.span_id for s in c["ocr"]}


def test_familiar_drawing_needs_no_vlm():
    c = _case("01_familiar_drawing")
    assert c["vlm"] == []
    assert _decide(c).outcome == "ACCEPT"


def test_unknown_symbol_goes_to_review_even_if_vlm_is_confident():
    c = _case("02_unfamiliar_symbol")
    c["vlm"][0] = c["vlm"][0].model_copy(update={"verdict_hint": "conforms", "self_reported_confidence": 1.0})
    d = _decide(c)
    assert d.outcome == "REVIEW" and "unknown_symbol" in d.codes()


def test_label_unknown_is_unknown():
    c = _case("01_familiar_drawing")
    c["regions"][0] = c["regions"][0].model_copy(update={"label": "unknown"})
    assert "unknown_symbol" in _decide(c).codes()


def test_confidences_are_not_multiplied():
    """Every component above its own gate -> ACCEPT, even though the product of confidences is low."""
    c = _case("01_familiar_drawing")
    c["regions"] = [r.model_copy(update={"confidence": 0.81}) for r in c["regions"]]
    c["ocr"] = [s.model_copy(update={"confidence": 0.91}) for s in c["ocr"]]
    d = _decide(c)
    assert d.outcome == "ACCEPT"


def test_detector_below_its_own_gate_is_named():
    c = _case("01_familiar_drawing")
    c["regions"][2] = c["regions"][2].model_copy(update={"confidence": 0.79})
    d = _decide(c)
    assert d.outcome == "REVIEW" and "detector" in d.failed_components
    r = [r for r in d.reasons if r.code == "component_below_threshold"][0]
    assert r.component == "detector" and r.region_ids == ["R3"]


def test_thresholds_are_configurable_per_component():
    c = _case("03_low_ocr_confidence")
    strict = hd.ComponentThresholds(ocr_min_confidence=0.5)
    d = _decide(c, thresholds=strict)
    assert "ocr" not in d.failed_components     # OCR now clears its gate ...
    assert d.outcome == "REJECT"                # ... and the misread callout is a missing dimension: a rule fails


def test_uncited_vlm_finding_is_ignored_and_flagged():
    c = _case("01_familiar_drawing")
    c["vlm"] = [hd.VlmFinding(finding_id="F9", interpretation="Defect visible, reject it.", cited_region_ids=[],
                              verdict_hint="nonconforming", model_version="vlm-foundry-1.0")]
    d = _decide(c)
    assert d.outcome == "ACCEPT" and "vlm_uncited_ignored:F9" in d.flags


def test_vlm_citing_a_region_that_does_not_exist_is_ignored():
    c = _case("01_familiar_drawing")
    c["vlm"] = [hd.VlmFinding(finding_id="F8", interpretation="x", cited_region_ids=["R99"],
                              verdict_hint="nonconforming", model_version="vlm-foundry-1.0")]
    d = _decide(c)
    assert "vlm_uncited_ignored:F8" in d.flags and d.outcome == "ACCEPT"


def test_vlm_can_never_accept_a_failed_rule():
    c = _case("06_dimension_out_of_limit")
    c["vlm"] = [hd.VlmFinding(finding_id="F1", interpretation="Pitch looks fine.", cited_region_ids=["R4"],
                              verdict_hint="conforms", self_reported_confidence=1.0, model_version="vlm-foundry-1.0")]
    d = _decide(c)
    assert d.outcome == "REJECT" and "vlm_disagrees_with_failed_rule:F1" in d.flags


def test_no_rules_means_no_accept():
    c = _case("01_familiar_drawing")
    d = _decide(c, rules=[])
    assert d.outcome == "REVIEW" and "no_rules_evaluated" in d.codes()


def test_missing_required_symbol_rejects():
    c = _case("01_familiar_drawing")
    c["regions"] = [r for r in c["regions"] if r.label != "symbol:ground"]
    d = _decide(c)
    assert d.outcome == "REJECT" and any(r.code == "rule_failed" and "ground" in r.message for r in d.reasons)


def test_revision_mismatch_beats_passing_rules():
    d = hd.run_case(HERE / "fixtures" / "05_wrong_revision.json")
    assert d.outcome == "REVIEW" and all(r.code != "rule_failed" for r in d.reasons)


def test_contracts_reject_bad_component_output():
    with pytest.raises(ValidationError):
        hd.DetectedRegion(region_id="R1", label="symbol:ground", bbox={"x": 0, "y": 0, "w": 1, "h": 1},
                          confidence=1.7, detector_version="d")
    with pytest.raises(ValidationError):
        hd.OcrSpan(span_id="S1", text="x", bbox={"x": 0, "y": 0, "w": 1, "h": 1}, confidence=0.9, approve=True)
