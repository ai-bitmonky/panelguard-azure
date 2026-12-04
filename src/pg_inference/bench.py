"""Latency benchmark for the report: p50 / p95 / p99 and images per second, end to end through the HTTP API
(in-process ASGI by default, so it needs no running server) plus the per-stage breakdown from timings_ms.

  python -m pg_inference.bench --bundle bundles/m2 --n 200 [--size 224] [--url http://127.0.0.1:8080]

Compare p95 with the takt budget: at 1 cell every 1.2 s per station the budget is far above model time; the photo,
the network hop and the PLC handshake usually dominate. Always state the hardware with the numbers.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import time
from typing import Optional

import numpy as np


def percentiles(ms: list[float]) -> dict[str, float]:
    a = np.asarray(ms, dtype=float)
    if not len(a):
        return {}
    return {"p50": round(float(np.percentile(a, 50)), 2), "p95": round(float(np.percentile(a, 95)), 2),
            "p99": round(float(np.percentile(a, 99)), 2), "mean": round(float(a.mean()), 2), "max": round(float(a.max()), 2)}


def run(bundle: Optional[str] = None, n: int = 100, size: Optional[int] = None, url: Optional[str] = None,
        warmup: int = 5, takt_ms: float = 1200.0) -> dict:
    from pg_vision.synth import png_bytes, synth_cell

    from .client import InspectClient

    if url:
        client = InspectClient(url)
        sz = size or 224
    else:
        from .app import create_app

        app = create_app(bundle_dir=bundle)
        m = app.state.manager.get()
        if m is None:
            raise RuntimeError(f"model bundle {bundle} did not load: {app.state.manager.last_error}")
        sz = size or m.pre.size
        client = InspectClient(app=app)
    imgs = [png_bytes(synth_cell(seed=i, size=sz, variant="mono" if i % 2 else "poly",
                                 defect=("crack" if i % 3 == 0 else None))) for i in range(min(n, 32))]
    for i in range(warmup):
        client.inspect(imgs[i % len(imgs)], f"WARM-{i}")
    wall, stages = [], {}
    lanes: dict[str, int] = {}
    t0 = time.perf_counter()
    for i in range(n):
        t = time.perf_counter()
        r = client.inspect(imgs[i % len(imgs)], f"C-9999-{i % 60 + 1:02d}", "mono" if i % 2 else "poly")
        wall.append((time.perf_counter() - t) * 1000)
        lanes[r.decision.lane.value] = lanes.get(r.decision.lane.value, 0) + 1
        for k, v in r.timings_ms.items():
            stages.setdefault(k, []).append(v)
    elapsed = time.perf_counter() - t0
    p = percentiles(wall)
    return {"n": n, "image_px": sz, "client_wall_ms": p, "service_stage_ms": {k: percentiles(v) for k, v in stages.items()},
            "images_per_s_sequential": round(n / elapsed, 1), "lanes": lanes,
            "takt_ms": takt_ms, "p95_within_takt": bool(p.get("p95", 1e9) <= takt_ms),
            "hardware": {"cpu_count_visible": os.cpu_count(), "machine": platform.machine(),
                         "ort_threads": int(os.environ.get("PG_ORT_THREADS", "1")), "gpu": "none"},
            "mode": "http" if url else "in-process ASGI (HTTP stack without network)"}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Inference latency benchmark")
    ap.add_argument("--bundle", default=os.environ.get("PG_MODEL_DIR"))
    ap.add_argument("--url", default=None)
    ap.add_argument("--n", type=int, default=100)
    ap.add_argument("--size", type=int, default=None)
    ap.add_argument("--takt-ms", type=float, default=1200.0)
    ap.add_argument("--out", default=None, help="also write the result JSON here")
    a = ap.parse_args(argv)
    res = run(a.bundle, a.n, a.size, a.url, takt_ms=a.takt_ms)
    print(json.dumps(res, indent=1))
    if a.out:
        from pathlib import Path

        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
