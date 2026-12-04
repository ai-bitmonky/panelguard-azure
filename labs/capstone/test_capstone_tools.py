"""Capstone helper tests: sample-size maths and rubric scoring."""
from __future__ import annotations

import importlib.util
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent


def _load(name: str):
    modname = f"_capstone_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


ss = _load("sample_size")
rs = _load("rubric_score")


# ----------------------------------------------------------------------------- sample size
def test_wilson_known_value():
    # 95 of 100 correct: the textbook Wilson 95% interval is about 0.888 .. 0.978
    lo, hi = ss.wilson_interval(95, 100)
    assert lo == pytest.approx(0.8882, abs=1e-3)
    assert hi == pytest.approx(0.9785, abs=1e-3)


def test_wilson_edges():
    assert ss.wilson_interval(0, 10)[0] == 0.0
    assert ss.wilson_interval(10, 10)[1] == 1.0
    with pytest.raises(ValueError):
        ss.wilson_interval(11, 10)


def test_wilson_lower_matches_interval_for_integer_counts():
    for k, n in [(96, 100), (490, 500), (1, 3)]:
        assert ss.wilson_lower(k / n, n) == pytest.approx(ss.wilson_interval(k, n)[0])


@pytest.mark.parametrize("p", [0.96, 0.97, 0.98, 0.99])
def test_min_n_is_minimal(p):
    n = ss.min_n_for_lower_bound(p, 0.95)
    assert ss.wilson_lower(p, n) > 0.95
    assert ss.wilson_lower(p, n - 1) <= 0.95


def test_min_n_decreases_as_accuracy_rises():
    ns = [ss.min_n_for_lower_bound(p) for p in (0.96, 0.97, 0.98, 0.99)]
    assert ns == sorted(ns, reverse=True)


def test_observed_95_can_never_prove_above_95():
    with pytest.raises(ValueError):
        ss.min_n_for_lower_bound(0.95, 0.95)


def test_zero_failure_rule():
    assert ss.zero_failure_n(0.05) == 59
    assert ss.zero_failure_n(0.01) == 299
    n = ss.zero_failure_n(0.02)
    assert (1 - 0.02) ** n <= 0.05 < (1 - 0.02) ** (n - 1)
    assert ss.rule_of_three(300) == pytest.approx(0.01)


def test_tables_print(capsys):
    ss.main()
    out = capsys.readouterr().out
    assert "Table 2" in out and "| 0.99 |" in out


# ----------------------------------------------------------------------------- rubric
def test_rubric_weights_sum_to_100():
    rubric = rs.load_rubric()
    assert len(rubric) == 10
    assert math.isclose(sum(r["weight_pct"] for r in rubric), 100.0)


def test_rubric_matches_curriculum_weights():
    w = {r["evaluation_area"]: r["weight_pct"] for r in rs.load_rubric()}
    assert w == {"Problem clarity": 10, "Metric definition": 10, "Hypothesis and validation": 10,
                 "Architecture rationale": 15, "Data strategy": 12, "Model RAG and CV design": 13,
                 "MCP Skills and integration": 8, "Observability": 8, "Security and guardrails": 7,
                 "Implementation quality": 7}


def test_total_score_formula():
    all4 = {f"A{i}": 4 for i in range(1, 11)}
    assert rs.total_score(all4) == 100.0
    assert rs.total_score({}) == 0.0
    assert rs.total_score({"A4": 2}) == 7.5          # 15% x 2/4


@pytest.mark.parametrize("bad", [{"A1": 5}, {"A1": -1}, {"A99": 1}, {"A1": 2.5}])
def test_total_score_rejects_bad_input(bad):
    with pytest.raises(ValueError):
        rs.total_score(bad)
