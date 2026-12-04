"""Day 5 M2 - classification model training and testing (SYNTHETIC data; numbers say nothing about a real line).

Smoke run (CPU, about a minute on one thread; no download needed):
    python labs/day5/m2_training/solution/lab_m2.py
Pretrained transfer learning (needs the resnet18d weights file once, see README):
    python labs/day5/m2_training/solution/lab_m2.py --backbone resnet18d --weights <file.pth> --size 96 --epochs 3

Steps: prepare a frozen synthetic split -> train with YOUR class weights and YOUR validation-only model selection ->
evaluate (choose on validation, report on test) -> save the baseline (report + predictions) -> export ONNX.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from pg_vision.evaluate import evaluate, read_predictions, render_markdown, write_report  # noqa: E402
from pg_vision.export import build_bundle  # noqa: E402
from pg_vision.pipeline import prepare  # noqa: E402
from pg_vision.train import TrainConfig, train  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
# gate targets for the baseline's three lanes (chosen on validation): at most 2 % of defects auto-passed,
# auto-stop pile at least 98 % defects. M3 discusses where such targets come from; M4 serves these gates.
GATE_TARGETS = {"max_defect_escape": 0.02, "min_stop_precision": 0.98}


# ----------------------------------------------------------------------------- the two lab gaps
def class_weights(y_train: np.ndarray) -> list[float]:
    """Return [w_good, w_defect] so that both classes contribute EQUALLY to the training loss.
    Example: 3 good + 1 defect -> [4/(2*3), 4/(2*1)] = [0.667, 2.0]. Raise ValueError if a class is missing."""
    # >>> lab gap 1: balanced class weights
    y = np.asarray(y_train).astype(int)
    n, nd = len(y), int(y.sum())
    if nd == 0 or nd == n:
        raise ValueError("both classes are needed in the training split")
    return [n / (2 * (n - nd)), n / (2 * nd)]
    # <<< lab gap 1


def select_best_epoch(history: list[dict], patience: int) -> tuple[int, bool]:
    """history: one dict per finished epoch, e.g. {"epoch": 3, "train_loss": .., "val_auc": ..}. Return
    (index of the best epoch so far, stop?) using VALIDATION AUC only - never any test number, even if present.
    stop = True when the last `patience` epochs did not beat the best. Ties: keep the earlier epoch."""
    # >>> lab gap 2: validation-only model selection with early stopping
    aucs = [h["val_auc"] for h in history]
    best = int(np.argmax(aucs))                   # argmax returns the first maximum: earlier epoch wins ties
    return best, (len(aucs) - 1 - best) >= patience
    # <<< lab gap 2


# ----------------------------------------------------------------------------- the rest of the lab (given)
def run(out: Path, backbone: str = "tinycnn", weights: str | None = None, size: int = 64, epochs: int = 6,
        n: int = 1200, seed: int = 0) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    manifest = prepare(out / "data", n=n, size=size, seed=7, difficulty="medium", ambiguous_share=0.05)
    cfg = TrainConfig(manifest=str(manifest), out=str(out / "run"), backbone=backbone, weights=weights,
                      pretrained=backbone != "tinycnn", size=size, epochs=epochs, lr_head=3e-3, patience=3, seed=seed,
                      threads=int(__import__("os").environ.get("PG_TORCH_THREADS", "1")),   # 1 thread: the README numbers are exact
                      class_weight_fn=class_weights, selection_fn=select_best_epoch)
    res = train(cfg)
    run_dir = out / "run"
    rep = evaluate(read_predictions(run_dir / "predictions_val.csv"), read_predictions(run_dir / "predictions_test.csv"),
                   calibration="temperature", name=f"m2-baseline-{backbone}-{size}px", **GATE_TARGETS)
    write_report(rep, run_dir)
    base = out / "baseline"                       # the saved baseline the next modules compare against
    base.mkdir(exist_ok=True)
    for f in ("evaluation_report.json", "evaluation_report.md", "predictions_val.csv", "predictions_test.csv",
              "model_config.json", "metrics.json"):
        shutil.copy(run_dir / f, base / f)
    rec = build_bundle(run_dir, out / "bundle", version="1")
    return {"train": {k: v for k, v in res.items() if k != "history"}, "history": res["history"],
            "report": rep, "bundle": str(out / "bundle"), "onnx_parity": rec.metrics["onnx_parity_max_abs_diff"]}


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "lab_output"))
    ap.add_argument("--backbone", default="tinycnn", help="tinycnn (no download) or a timm name such as resnet18d")
    ap.add_argument("--weights", default=None, help="local ImageNet weights file for a pretrained backbone")
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--epochs", type=int, default=6)
    a = ap.parse_args()
    r = run(Path(a.out), a.backbone, a.weights, a.size, a.epochs)
    print(json.dumps(r["train"], indent=1))
    print(render_markdown(r["report"]).split("## Slices")[0])
    print(f"ONNX bundle: {r['bundle']} (parity max |diff| {r['onnx_parity']:.1e})")
    print("SYNTHETIC teaching data: these numbers say nothing about a real line.")
