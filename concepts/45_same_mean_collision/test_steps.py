"""Each step of this card as one test, for the Testing panel of VS Code (or: python -m pytest concepts/45_same_mean_collision).

It runs the same checks as "python checks.py". By default it checks starter.py. To check another file:
    CARD_FILE=buggy.py python -m pytest concepts/45_same_mean_collision
In Windows PowerShell:
    $env:CARD_FILE = "buggy.py"; py -m pytest concepts/45_same_mean_collision; Remove-Item Env:CARD_FILE
(concepts/README.md shows both forms.)
"""
import importlib.util
import os
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location("checks_45_same_mean_collision", HERE / "checks.py")
checks = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(checks)
TARGET = HERE / os.environ.get("CARD_FILE", "starter.py")
_results = {}


def _check(step):
    if not _results:
        _results.update({r["step"]: r for r in checks.run_checks(TARGET)})
    result = _results[step]
    if result["status"] == "todo":
        pytest.fail(f"Step {step} is not written yet (it still raises NotImplementedError).", pytrace=False)
    if result["status"] == "fail":
        pytest.fail(result["message"], pytrace=False)


def test_step_1_group_by_feature():
    _check(1)

def test_step_2_label_counts():
    _check(2)

def test_step_3_colliding_features():
    _check(3)
