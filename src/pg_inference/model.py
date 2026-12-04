"""Loaded model bundle (ONNX Runtime session + preprocessing + calibration + gates) and the hot-swap manager.

Hot swap: load the new bundle, warm it up, run the golden self-test, THEN switch atomically. The previous model stays
loaded, so rollback is instant. A bundle that fails its self-test is never activated.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path
from typing import Optional

import numpy as np

from pg_common.schemas import ModelRecord
from pg_vision.calibrate import Calibrator, sigmoid
from pg_vision.export import ort_session, sha256_file
from pg_vision.preprocess import Preprocessor

GOLDEN_ATOL = 1e-3


class ModelLoadError(RuntimeError):
    pass


class LoadedModel:
    def __init__(self, bundle_dir: str | Path, threads: Optional[int] = None) -> None:
        self.dir = Path(bundle_dir)
        rp = self.dir / "record.json"
        mp = self.dir / "model.onnx"
        if not rp.exists() or not mp.exists():
            raise ModelLoadError(f"bundle {self.dir} needs record.json and model.onnx")
        self.record = ModelRecord.model_validate_json(rp.read_text())
        if self.record.onnx_sha256 and sha256_file(mp) != self.record.onnx_sha256:
            raise ModelLoadError("model.onnx sha256 does not match the record (tampered or incomplete copy)")
        self.pre = Preprocessor.from_dict(self.record.preprocessing or {"resize": self.record.input_size})
        self.calibrator = Calibrator.from_dict(self.record.calibration)
        self.threads = threads or int(os.environ.get("PG_ORT_THREADS", "1"))
        self.session = ort_session(mp, self.threads)
        self.input_name = self.session.get_inputs()[0].name
        self.loaded_at = time.time()
        self.self_test: dict = {"passed": False, "detail": "not run"}
        self.warmup()

    @property
    def version(self) -> str:
        return self.record.version

    @property
    def name(self) -> str:
        return self.record.name

    def warmup(self, n: int = 2) -> None:
        x = np.zeros((1, self.pre.channels, self.pre.size, self.pre.size), np.float32)
        for _ in range(n):
            self.session.run(None, {self.input_name: x})

    def logits(self, x: np.ndarray) -> np.ndarray:
        out = self.session.run(None, {self.input_name: x.astype(np.float32, copy=False)})[0]
        return np.asarray(out, dtype=np.float64).reshape(-1)

    def score(self, grey: np.ndarray) -> tuple[float, float, dict[str, float]]:
        """grey uint8 image -> (calibrated score, raw sigmoid score, stage timings in ms)."""
        t0 = time.perf_counter()
        x = self.pre(grey)[None]
        t1 = time.perf_counter()
        z = self.logits(x)[0]
        t2 = time.perf_counter()
        s = float(self.calibrator(np.array([z]))[0])
        raw = float(sigmoid(z))
        t3 = time.perf_counter()
        if not np.isfinite(z):
            raise FloatingPointError("model returned a non-finite logit")
        return s, raw, {"preprocess": (t1 - t0) * 1000, "inference": (t2 - t1) * 1000, "calibration": (t3 - t2) * 1000}

    def run_self_test(self) -> dict:
        """Golden images must reproduce the logits recorded at export (checks weights, preprocessing and runtime)."""
        gp = self.dir / "golden.npz"
        try:
            if not gp.exists():
                raise ModelLoadError("golden.npz missing: no self-test possible -> not ready")
            g = np.load(gp)
            x = self.pre.batch(list(g["grey"]))
            z = self.logits(x)
            diff = float(np.abs(z - g["logits"].astype(np.float64)).max())
            ok = bool(np.isfinite(z).all() and diff <= GOLDEN_ATOL)
            self.self_test = {"passed": ok, "max_abs_diff": diff, "n": int(len(z)),
                              "detail": "ok" if ok else f"golden logits differ by {diff:.2e} (> {GOLDEN_ATOL})"}
        except Exception as e:
            self.self_test = {"passed": False, "detail": f"{type(e).__name__}: {e}"[:200]}
        return self.self_test

    def summary(self) -> dict:
        return {"name": self.name, "version": self.version, "stage": self.record.stage.value,
                "dataset_version": self.record.dataset_version, "onnx_sha256": self.record.onnx_sha256,
                "input_size": self.pre.size, "calibration": self.calibrator.method,
                "thresholds": [t.model_dump() for t in self.record.thresholds], "self_test": self.self_test,
                "ort_threads": self.threads, "bundle": str(self.dir)}


class ModelManager:
    """Holds the active model and the previous one. All switches are atomic under a lock."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.active: Optional[LoadedModel] = None
        self.previous: Optional[LoadedModel] = None
        self.last_error: Optional[str] = None

    def activate(self, bundle_dir: str | Path) -> LoadedModel:
        """Load + self-test outside the lock; switch only when the self-test passed."""
        try:
            m = LoadedModel(bundle_dir)
        except Exception as e:
            self.last_error = f"{type(e).__name__}: {e}"[:200]
            raise ModelLoadError(self.last_error) from e
        st = m.run_self_test()
        if not st["passed"]:
            self.last_error = f"self-test failed: {st['detail']}"
            raise ModelLoadError(self.last_error)
        with self._lock:
            if self.active is not None and self.active.dir != m.dir:
                self.previous = self.active
            self.active = m
            self.last_error = None
        return m

    def rollback(self) -> LoadedModel:
        with self._lock:
            if self.previous is None:
                raise ModelLoadError("no previous model loaded: nothing to roll back to")
            self.active, self.previous = self.previous, self.active
            return self.active

    def get(self) -> Optional[LoadedModel]:
        return self.active

    def ready(self) -> bool:
        m = self.active
        return bool(m is not None and m.self_test.get("passed"))
