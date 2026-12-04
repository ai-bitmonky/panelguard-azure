"""Minimal Prometheus text-format metrics (no extra dependency). Scraped by managed Prometheus at the edge
(Azure Monitor managed service for Prometheus on Arc-enabled Kubernetes) or read by the lab directly."""
from __future__ import annotations

import threading
from collections import defaultdict

BUCKETS_MS = (5, 10, 20, 50, 100, 200, 500, 1000, 2000)


class Metrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.requests = defaultdict(int)          # lane -> count
        self.hist = [0] * (len(BUCKETS_MS) + 1)
        self.lat_sum = 0.0
        self.lat_count = 0
        self.errors = 0
        self.model_version = "none"
        self.queue_depth_fn = None                # callable -> int (review queue depth), set by the app

    def observe(self, lane: str, total_ms: float, error: bool = False) -> None:
        with self._lock:
            self.requests[lane] += 1
            self.lat_sum += total_ms
            self.lat_count += 1
            for i, b in enumerate(BUCKETS_MS):
                if total_ms <= b:
                    self.hist[i] += 1
                    break
            else:
                self.hist[-1] += 1
            if error:
                self.errors += 1

    def render(self) -> str:
        with self._lock:
            out = ["# HELP pg_inspections_total Inspections by decision lane.", "# TYPE pg_inspections_total counter"]
            for lane in ("pass", "review", "stop", "no_verdict"):
                out.append(f'pg_inspections_total{{lane="{lane}"}} {self.requests.get(lane, 0)}')
            out += ["# HELP pg_inspect_latency_ms End-to-end /v1/inspect latency in milliseconds.",
                    "# TYPE pg_inspect_latency_ms histogram"]
            cum = 0
            for b, c in zip(BUCKETS_MS, self.hist, strict=False):
                cum += c
                out.append(f'pg_inspect_latency_ms_bucket{{le="{b}"}} {cum}')
            out.append(f'pg_inspect_latency_ms_bucket{{le="+Inf"}} {self.lat_count}')
            out.append(f"pg_inspect_latency_ms_sum {self.lat_sum:.3f}")
            out.append(f"pg_inspect_latency_ms_count {self.lat_count}")
            out += ["# HELP pg_model_errors_total Requests that ended in NO_VERDICT because of a model/service error.",
                    "# TYPE pg_model_errors_total counter", f"pg_model_errors_total {self.errors}",
                    "# HELP pg_model_info Active model version (value is always 1).", "# TYPE pg_model_info gauge",
                    f'pg_model_info{{version="{self.model_version}"}} 1']
        depth = 0
        if self.queue_depth_fn is not None:
            try:
                depth = int(self.queue_depth_fn())
            except Exception:
                depth = -1
        out += ["# HELP pg_review_queue_depth Open review tasks (-1 = store unavailable).",
                "# TYPE pg_review_queue_depth gauge", f"pg_review_queue_depth {depth}"]
        return "\n".join(out) + "\n"
