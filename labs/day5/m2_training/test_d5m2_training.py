"""Day 5 M2 - tests for class weights and validation-only model selection (+ one tiny training run with them).
Default target: solution/. Check your own work: PG_LAB_TARGET=starter python -m pytest labs/day5/m2_training -q"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d5m2_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("lab_m2")


def test_class_weights_balance_the_loss():
    w = lab.class_weights(np.array([0, 0, 0, 1]))
    assert w == pytest.approx([4 / 6, 2.0])
    y = np.array([0] * 90 + [1] * 10)
    wg, wd = lab.class_weights(y)
    assert wg * 90 == pytest.approx(wd * 10)          # each class contributes the same total weight
    with pytest.raises(ValueError):
        lab.class_weights(np.zeros(5))


def test_model_selection_uses_validation_only():
    hist = [{"epoch": 1, "val_auc": 0.70, "test_auc": 0.95},
            {"epoch": 2, "val_auc": 0.80, "test_auc": 0.60},
            {"epoch": 3, "val_auc": 0.78, "test_auc": 0.99}]
    best, stop = lab.select_best_epoch(hist, patience=3)
    assert best == 1 and stop is False                 # epoch 2 by validation, whatever test says
    hist += [{"epoch": 4, "val_auc": 0.79}, {"epoch": 5, "val_auc": 0.80}]
    best, stop = lab.select_best_epoch(hist, patience=3)
    assert best == 1 and stop is True                  # tie at 0.80 keeps the earlier epoch; 3 epochs without gain
    assert lab.select_best_epoch(hist[:1], patience=1) == (0, False)


def test_hooks_drive_a_tiny_training_run(tmp_path):
    from pg_vision import _testkit as tk
    from pg_vision.train import TrainConfig, train

    res = train(TrainConfig(manifest=str(tk.tiny_dataset()), out=str(tmp_path / "run"), backbone="tinycnn",
                            pretrained=False, size=64, epochs=2, threads=1, mlflow=False,
                            class_weight_fn=lab.class_weights, selection_fn=lab.select_best_epoch))
    log = [json.loads(x) for x in (tmp_path / "run" / "train_log.jsonl").read_text().splitlines()]
    params = next(x for x in log if x["kind"] == "params")
    assert params["class_weight_defect"] > params["class_weight_good"]   # defects are the minority here
    assert res["best_epoch"] in (1, 2) and (tmp_path / "run" / "model.pt").exists()
