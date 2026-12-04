"""Metrics, failure tags, one-change experiments and held-out discipline."""
import json

import pytest

from pg_rag.assistant import BASELINE_CONFIG, DEFAULT_CONFIG
from pg_rag.evaluate import (
    HeldOutGuardError,
    aggregate,
    candidate_configs,
    diff_results,
    evaluate,
    heldout_report,
    load_split,
    run_experiment,
    select_config,
)


def test_selection_on_dev_lands_on_the_default_config():
    best, reports = select_config(candidate_configs(), load_split("dev"))
    assert best.fingerprint() == DEFAULT_CONFIG.fingerprint(), best
    agg = {r.config_name: r.aggregate for r in reports}
    assert agg[best.name]["leaks"] == 0
    assert agg[best.name]["accuracy"] >= agg["baseline"]["accuracy"]


def test_hybrid_recall_at_5_not_worse_than_parts():
    dev = load_split("dev")
    base = DEFAULT_CONFIG.model_copy(update={"k": 5})
    rec = {r: evaluate(base.model_copy(update={"retriever": r, "name": r}), dev).aggregate["context_recall"]
           for r in ("bm25", "dense", "hybrid")}
    assert rec["hybrid"] >= max(rec["bm25"], rec["dense"]) - 0.05, rec


def test_metrics_and_failure_tags_on_dev():
    rep = evaluate(DEFAULT_CONFIG, load_split("dev"))
    a = rep.aggregate
    assert a["n"] == 26 and a["leaks"] == 0
    assert a["no_answer_accuracy"] == 1.0 and a["permission_accuracy"] == 1.0
    for r in rep.results:
        assert (r.failure is None) == r.correct
        assert r.failure is None or r.failure in ("extraction_lost_fact", "retrieval_miss", "wrong_revision", "rerank_dropped",
                                                  "generation_unsupported", "should_have_abstained", "leaked_restricted")


def test_experiment_report_diff(tmp_path):
    changed = BASELINE_CONFIG.model_copy(update={"name": "baseline+structured", "extractor": "structured"})
    rep = run_experiment(BASELINE_CONFIG, changed, load_split("dev"), out_dir=tmp_path)
    assert rep.changed_fields == {"extractor": ("naive", "structured")}
    assert {"D01", "D10", "D11"} <= set(rep.fixed)           # revision-aware answers after structured extraction
    assert rep.baseline.aggregate["failures"].get("wrong_revision", 0) > rep.changed.aggregate["failures"].get("wrong_revision", 0)
    data = json.loads((tmp_path / "experiment.json").read_text())
    assert set(data) >= {"before", "after", "fixed", "regressed", "per_question", "changed_fields"}
    md = (tmp_path / "experiment.md").read_text()
    assert "Fixed (" in md and "Regressed (" in md
    n = len(rep.baseline.results)
    assert len(rep.fixed) + len(rep.regressed) + len(rep.unchanged_correct) + len(rep.unchanged_wrong) == n


def test_diff_results_unit():
    rep = evaluate(DEFAULT_CONFIG, load_split("dev").questions[:3])
    before = rep.results
    after = [type(r)(**{**r.__dict__, "correct": not r.correct}) for r in before]
    d = diff_results(before, after)
    assert len(d["fixed"]) + len(d["regressed"]) == 3 and not d["unchanged_correct"] and not d["unchanged_wrong"]
    assert aggregate(after)["n"] == 3


def test_one_change_rule():
    two = BASELINE_CONFIG.model_copy(update={"extractor": "structured", "rerank": True})
    with pytest.raises(ValueError, match="exactly one setting"):
        run_experiment(BASELINE_CONFIG, two, load_split("dev").questions[:2])


def test_heldout_guards(tmp_path):
    held = load_split("heldout")
    with pytest.raises(HeldOutGuardError):
        select_config([BASELINE_CONFIG, DEFAULT_CONFIG], held)
    with pytest.raises(HeldOutGuardError):
        run_experiment(BASELINE_CONFIG, BASELINE_CONFIG.model_copy(update={"rerank": True}), held.questions)
    disguised = load_split("dev")
    disguised.questions = disguised.questions[:2] + held.questions[:1]
    with pytest.raises(HeldOutGuardError):
        select_config([BASELINE_CONFIG], disguised)
    ledger = tmp_path / "heldout_ledger.json"
    rep = heldout_report(DEFAULT_CONFIG, ledger)
    assert rep.aggregate["n"] == 13
    heldout_report(DEFAULT_CONFIG.model_copy(update={"name": "same settings"}), ledger)     # same fingerprint: fine
    with pytest.raises(HeldOutGuardError):
        heldout_report(DEFAULT_CONFIG.model_copy(update={"rerank": True}), ledger)


def test_w0_baseline_assistant_is_scored_too():
    from pg_common.knowledge import BaselineKnowledgeAssistant

    rep = evaluate(BaselineKnowledgeAssistant(), load_split("dev").questions[:4], name="w0")
    assert rep.aggregate["n"] == 4 and rep.results[0].context_recall is None
