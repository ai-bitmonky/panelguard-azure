"""Tiny, cached artefacts for tests and lab smoke checks (SYNTHETIC, 64 px, seconds on one CPU thread).

Cached per process, so the vision tests, the inference tests and the lab tests share one dataset / run / bundle.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path

_CACHE: dict[str, Path] = {}
_BASE: list[Path] = []


def base_dir() -> Path:
    if not _BASE:
        _BASE.append(Path(tempfile.mkdtemp(prefix="pg_testkit_")))
    return _BASE[0]


def tiny_dataset(n: int = 480, seed: int = 3) -> Path:
    key = f"ds-{n}-{seed}"
    if key not in _CACHE:
        from .pipeline import prepare

        _CACHE[key] = prepare(base_dir() / key, n=n, size=64, seed=seed, difficulty="easy", ambiguous_share=0.05)
    return _CACHE[key]


def tiny_run(epochs: int = 5, seed: int = 0, tag: str = "a") -> Path:
    key = f"run-{epochs}-{seed}-{tag}"
    if key not in _CACHE:
        from .evaluate import evaluate, read_predictions, write_report
        from .train import TrainConfig, train

        os.environ.setdefault("PG_TORCH_THREADS", "1")
        out = base_dir() / key
        train(TrainConfig(manifest=str(tiny_dataset()), out=str(out), backbone="tinycnn", pretrained=False, size=64,
                          epochs=epochs, lr_head=3e-3, patience=10, seed=seed, threads=1, mlflow=False))
        rep = evaluate(read_predictions(out / "predictions_val.csv"), read_predictions(out / "predictions_test.csv"),
                       calibration="temperature", name=key)
        write_report(rep, out)
        _CACHE[key] = out
    return _CACHE[key]


def tiny_bundle(version: str = "1", epochs: int = 5, seed: int = 0) -> Path:
    key = f"bundle-{version}-{epochs}-{seed}"
    if key not in _CACHE:
        from .export import build_bundle

        out = base_dir() / key
        build_bundle(tiny_run(epochs, seed), out, version=version)
        _CACHE[key] = out
    return _CACHE[key]


def eval_report(epochs: int = 5, seed: int = 0) -> dict:
    return json.loads((tiny_run(epochs, seed) / "evaluation_report.json").read_text())


def isolate(tmp_path: Path, monkeypatch) -> Path:
    """Send audit records and traces of one test to its temp folder (works with or without pg_common.audit)."""
    monkeypatch.setenv("PG_AUDIT_PATH", str(tmp_path / "audit.jsonl"))
    monkeypatch.setenv("PG_TRACE_DIR", str(tmp_path / "traces"))
    monkeypatch.setenv("PG_ENV", "dev")
    monkeypatch.delenv("PG_AUTH_MODE", raising=False)
    try:
        from pg_common import audit

        audit.reset_audit_log()
    except Exception:
        pass
    try:
        from pg_common import tracing

        tracing.init_tracing("pg-test", exporter="memory")
    except Exception:
        pass
    return tmp_path


def audit_events() -> list:
    """Audit events written so far in this test (real log if pg_common.audit exists, else the fallback list)."""
    try:
        from pg_common import audit

        return audit.get_audit_log().events()
    except Exception:
        from ._compat import FALLBACK_AUDIT

        return list(FALLBACK_AUDIT)
