"""Day 2 M4 tests. Default target: solution/. Your work: PG_LAB_TARGET=starter pytest labs/day2/m4_evaluation_improvement -q"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

from pg_rag.evaluate import HeldOutGuardError, load_split, select_config
from pg_rag.verify import SentenceCheck

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from _labload import load  # noqa: E402

lab = load(HERE, "experiment_lab")


def test_gap1_faithfulness():
    s = lambda ok: SentenceCheck("x", ["a:b:c:1"], ok)  # noqa: E731
    assert lab.faithfulness([]) is None
    assert lab.faithfulness([s(True), s(False), s(True), s(True)]) == 0.75
    assert lab.faithfulness([s(False)]) == 0.0


def test_gap2_diff_runs():
    d = lab.diff_runs({"Q1": False, "Q2": True, "Q3": True, "Q4": False, "Q5": True}, {"Q1": True, "Q2": False, "Q3": True,
                                                                                     "Q4": False})
    assert d == {"fixed": ["Q1"], "regressed": ["Q2"], "unchanged_correct": ["Q3"], "unchanged_wrong": ["Q4"]}


def test_controlled_experiment_matches_pg_rag(tmp_path):
    rep, mine = lab.experiment({"extractor": "structured"}, "baseline", str(tmp_path))
    assert mine["fixed"] == rep.fixed and mine["regressed"] == rep.regressed
    assert rep.fixed and (tmp_path / "experiment.md").exists()
    tax = lab.failure_taxonomy(rep.baseline)
    assert "wrong_revision" in tax
    assert all(v in (None, 1.0) or 0 <= v <= 1 for _, v in lab.faithfulness_sample(rep.changed.config and
                                                                                    lab.RagConfig.model_validate(rep.changed.config), n=3))


def test_heldout_is_not_for_tuning():
    with pytest.raises(HeldOutGuardError):
        select_config([lab.BASELINE_CONFIG, lab.DEFAULT_CONFIG], load_split("heldout"))
    with pytest.raises(HeldOutGuardError):
        lab.run_experiment(lab.BASELINE_CONFIG, lab.BASELINE_CONFIG.model_copy(update={"rerank": True}), load_split("heldout"))
