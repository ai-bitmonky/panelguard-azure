"""Day 5 M3 - tests for choose_gates and the Wilson interval (+ the cross-fitted experiment on a tiny run).
Default target: solution/. Check your own work: PG_LAB_TARGET=starter python -m pytest labs/day5/m3_accuracy_engineering -q"""
from __future__ import annotations

import importlib.util
import math
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d5m3_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("lab_m3")


def test_wilson_hand_values():
    assert lab.wilson(8, 10) == pytest.approx((0.4902, 0.9433), abs=1e-3)
    assert lab.wilson(0, 30)[1] == pytest.approx(0.1135, abs=1e-3)   # zero misses in 30 is not "0 % misses"
    assert lab.wilson(0, 0) == (0.0, 1.0)
    lo, hi = lab.wilson(570, 600)
    assert lo > 0.92 and hi < 0.97


def test_choose_gates_meets_its_targets_on_validation():
    rng = np.random.default_rng(3)
    y = (rng.uniform(size=1000) < 0.3).astype(int)
    s = np.where(y == 1, rng.beta(5, 2, 1000), rng.beta(2, 5, 1000))
    low, high = lab.choose_gates(y, s, max_escape=0.05, min_stop_precision=0.95)
    assert low <= high
    assert ((s < low) & (y == 1)).sum() <= math.floor(0.05 * y.sum())
    assert y[s >= high].mean() >= 0.95
    low2, high2 = lab.choose_gates(y, s, max_escape=0.01, min_stop_precision=0.99)
    assert low2 <= low and high2 >= high                              # stricter targets widen the review lane


def test_choose_gates_edge_cases():
    assert lab.choose_gates(np.zeros(10, int), np.linspace(0, 1, 10)) == (0.0, 1.01)
    y = np.array([0, 1, 0, 1])
    s = np.array([0.9, 0.1, 0.8, 0.2])   # a useless model: nothing may auto-stop
    low, high = lab.choose_gates(y, s)
    assert high == 1.01 and low <= 0.1


def test_crossfit_experiment_runs_on_a_tiny_model():
    from pg_vision import _testkit as tk
    from pg_vision.evaluate import read_predictions

    val = read_predictions(tk.tiny_run() / "predictions_val.csv")
    rep = lab.crossfit(val, "temperature", False, max_escape=0.05, min_stop_precision=0.95)
    assert rep["n"] > 0 and 0 <= rep["review_rate"] <= 1
    assert len(rep["auto_decision_accuracy_ci95_lab"]) == 2
