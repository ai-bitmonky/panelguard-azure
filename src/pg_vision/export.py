"""Export a trained model to ONNX and build a deployable model bundle.

python -m pg_vision.export --run runs/m2 --out bundles/m2 [--version 1]

Bundle = model.onnx + record.json (ModelRecord: preprocessing, calibration, thresholds, metrics, sha256) + golden.npz
(a few images and the logits they must produce: the service's self-test). The parity check compares PyTorch and
ONNX Runtime outputs on the golden images and a random batch; a bundle with a large difference is refused.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import warnings
from pathlib import Path
from typing import Optional

import numpy as np

from pg_common.schemas import ModelRecord, Thresholds

from .preprocess import Preprocessor

PARITY_ATOL = 1e-3


def sha256_file(p: str | Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _code_sha() -> str:
    """Commit id from the CI / Azure ML environment (GITHUB_SHA, PG_CODE_SHA); 'unknown' on a laptop."""
    return (os.environ.get("PG_CODE_SHA") or os.environ.get("GITHUB_SHA") or "unknown")[:12]


def load_trained(run: str | Path):
    import torch

    from .train import build_model

    run = Path(run)
    cfg = json.loads((run / "model_config.json").read_text())
    model, _, _ = build_model(cfg["backbone"], pretrained=False, weights=None)
    model.load_state_dict(torch.load(run / "model.pt", map_location="cpu"))
    return model.eval(), cfg


def to_onnx(model, size: int, path: str | Path, exporter: str = "dynamo") -> str:
    """Export with a dynamic batch axis. Tries the current (dynamo) exporter, falls back to TorchScript."""
    import torch

    x = torch.zeros(2, 3, size, size)
    path = str(path)
    if exporter == "dynamo":
        try:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                batch = torch.export.Dim("batch", min=1, max=1024)
                prog = torch.onnx.export(model, (x,), None, input_names=["input"], output_names=["logit"],
                                         dynamic_shapes=({0: batch},), dynamo=True, verbose=False)
                prog.save(path)
            return "dynamo"
        except Exception as e:  # pragma: no cover - depends on torch version
            print(f"dynamo export failed ({type(e).__name__}); using TorchScript exporter", flush=True)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        torch.onnx.export(model, (x,), path, input_names=["input"], output_names=["logit"],
                          dynamic_axes={"input": {0: "batch"}, "logit": {0: "batch"}}, dynamo=False)
    return "torchscript"


def ort_session(path: str | Path, threads: int = 1):
    import onnxruntime as ort

    so = ort.SessionOptions()
    so.intra_op_num_threads = max(1, threads)
    so.inter_op_num_threads = 1
    so.log_severity_level = 3
    return ort.InferenceSession(str(path), sess_options=so, providers=["CPUExecutionProvider"])


def parity(model, onnx_path: str | Path, x: np.ndarray) -> float:
    """Max absolute difference of logits, PyTorch vs ONNX Runtime, on the same float input."""
    import torch

    with torch.no_grad():
        a = model(torch.from_numpy(x)).numpy()
    s = ort_session(onnx_path)
    b = s.run(None, {s.get_inputs()[0].name: x})[0]
    return float(np.abs(a - b).max())


def build_bundle(run: str | Path, out: str | Path, version: str = "1", name: str = "panelguard-clf",
                 evaluation: Optional[dict] = None, exporter: str = "dynamo") -> ModelRecord:
    """Export + parity check + record. evaluation: the evaluate() report (calibration, thresholds, gate metrics);
    read from <run>/evaluation_report.json when not given."""
    run, out = Path(run), Path(out)
    out.mkdir(parents=True, exist_ok=True)
    model, cfg = load_trained(run)
    pre = Preprocessor.from_dict(cfg["preprocessing"])
    onnx_path = out / "model.onnx"
    used = to_onnx(model, pre.size, onnx_path, exporter)
    g = np.load(run / "golden.npz")
    xg = pre.batch(g["grey"])
    rng = np.random.default_rng(0)
    xr = rng.normal(0, 1, size=(3, 3, pre.size, pre.size)).astype(np.float32)
    diff = max(parity(model, onnx_path, xg), parity(model, onnx_path, xr))
    if diff > PARITY_ATOL:
        raise RuntimeError(f"ONNX parity check failed: max |diff| {diff:.2e} > {PARITY_ATOL}")
    shutil.copy(run / "golden.npz", out / "golden.npz")
    if evaluation is None and (run / "evaluation_report.json").exists():
        evaluation = json.loads((run / "evaluation_report.json").read_text())
    evaluation = evaluation or {}
    thresholds = [Thresholds(**t) for t in evaluation.get("thresholds", [])]
    train_metrics = json.loads((run / "metrics.json").read_text()) if (run / "metrics.json").exists() else {}
    rec = ModelRecord(
        name=name, version=str(version), dataset_version=cfg.get("dataset_version", "unknown"), code_sha=_code_sha(),
        onnx_sha256=sha256_file(onnx_path), input_size=pre.size, preprocessing=pre.to_dict(),
        calibration=evaluation.get("calibration", {"method": "none"}), thresholds=thresholds,
        metrics={"gate_metrics": evaluation.get("gate_metrics", {}), "auc": evaluation.get("auc"),
                 "best_val_auc": train_metrics.get("best_val_auc"),
                 "onnx_parity_max_abs_diff": diff, "onnx_exporter": used, "backbone": cfg.get("backbone"),
                 "label_map": cfg.get("label_map"), "synthetic_data": "synth" in cfg.get("dataset_name", "")},
    )
    (out / "record.json").write_text(rec.model_dump_json(indent=1))
    return rec


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Export a training run to an ONNX model bundle.")
    ap.add_argument("--run", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--version", default="1")
    ap.add_argument("--exporter", default="dynamo", choices=["dynamo", "torchscript"])
    ap.add_argument("--eval", default=None, help="evaluation_report.json (default: <run>/evaluation_report.json)")
    a = ap.parse_args(argv)
    ev = json.loads(Path(a.eval).read_text()) if a.eval else None
    rec = build_bundle(a.run, a.out, a.version, evaluation=ev, exporter=a.exporter)
    print(json.dumps({"version": rec.version, "onnx_sha256": rec.onnx_sha256,
                      "parity_max_abs_diff": rec.metrics["onnx_parity_max_abs_diff"],
                      "thresholds": [t.model_dump() for t in rec.thresholds]}, indent=1))


if __name__ == "__main__":
    main()
