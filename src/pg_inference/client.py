"""Tiny client for the inspection service + a 'line replay' that feeds a folder of cell images at N cells/minute.

  python -m pg_inference.client replay --url http://127.0.0.1:8080 --manifest data/synth/m4/manifest.json \
      --rate 600 --limit 100 --out runs/m4/replay.jsonl

The replay writes one InspectionResult per line: the same JSONL format as data/world/recorded_results.jsonl, so the
Day 3-4 investigation labs can run on real service output (see results_from_service in labs/day5/m4_serving_mlops/solution/lab_m4.py).
"""
from __future__ import annotations

import argparse
import base64
import json
import time
import uuid
from collections.abc import Iterable, Iterator
from pathlib import Path
from typing import Optional

from pg_common.schemas import InspectionRequest, InspectionResult


class InspectClient:
    """Works against a URL (httpx) or in-process against an ASGI app (fastapi TestClient) - same code path."""

    def __init__(self, base_url: Optional[str] = None, app=None, principal: str = "svc.inference", timeout: float = 10.0):
        if app is not None:
            from fastapi.testclient import TestClient

            self.http = TestClient(app)
        else:
            import httpx

            self.http = httpx.Client(base_url=base_url or "http://127.0.0.1:8080", timeout=timeout)
        self.headers = {"X-PG-Principal": principal}

    def inspect(self, image: bytes, part_id: str, product_variant: str = "mono", station_id: str = "EL-03",
                line: str = "L2", module_id: Optional[str] = None, batch_id: Optional[str] = None,
                attempt: int = 1, request_id: Optional[str] = None) -> InspectionResult:
        req = InspectionRequest(request_id=request_id or f"R-{uuid.uuid4().hex[:12]}", part_id=part_id,
                                product_variant=product_variant, station_id=station_id, line=line, module_id=module_id,
                                batch_id=batch_id, attempt=attempt, image_b64=base64.b64encode(image).decode())
        r = self.http.post("/v1/inspect", content=req.model_dump_json(), headers={**self.headers,
                                                                                    "Content-Type": "application/json"})
        r.raise_for_status()
        return InspectionResult.model_validate(r.json())

    def get(self, path: str, principal: Optional[str] = None):
        return self.http.get(path, headers={"X-PG-Principal": principal or self.headers["X-PG-Principal"]})

    def post(self, path: str, body: dict, principal: Optional[str] = None):
        return self.http.post(path, json=body, headers={"X-PG-Principal": principal or self.headers["X-PG-Principal"]})


def manifest_items(manifest_path: str | Path, limit: Optional[int] = None, split: Optional[str] = None) -> Iterator[dict]:
    from pg_vision.synth import load_manifest

    mp = Path(manifest_path)
    man = load_manifest(mp)
    n = 0
    for r in man.rows:
        if split and r.split != split:
            continue
        if limit is not None and n >= limit:
            return
        n += 1
        yield {"path": mp.parent / r.image_path, "part_id": r.part_id, "product_variant": r.product_variant,
               "module_id": r.module_id, "batch_id": r.batch_id, "label": r.label}


def line_replay(client: InspectClient, items: Iterable[dict], cells_per_min: float = 0, out: Optional[str | Path] = None,
                station_id: str = "EL-03") -> list[dict]:
    """Send each image like the station would. cells_per_min = 0 -> as fast as possible.
    Returns rows {result, label, wall_ms, late} and optionally writes the InspectionResult JSONL."""
    period = 60.0 / cells_per_min if cells_per_min else 0.0
    rows = []
    fh = open(out, "w") if out else None
    t_next = time.perf_counter()
    try:
        for it in items:
            if period:
                now = time.perf_counter()
                if now < t_next:
                    time.sleep(t_next - now)
                t_next += period
            t0 = time.perf_counter()
            res = client.inspect(Path(it["path"]).read_bytes(), it["part_id"], it.get("product_variant", "mono"),
                                 station_id=station_id, module_id=it.get("module_id"), batch_id=it.get("batch_id"))
            wall = (time.perf_counter() - t0) * 1000
            rows.append({"result": res, "label": it.get("label"), "wall_ms": wall,
                         "late": bool(period and wall > period * 1000)})
            if fh:
                fh.write(res.model_dump_json() + "\n")
    finally:
        if fh:
            fh.close()
    return rows


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="PanelGuard inspection client")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("replay")
    r.add_argument("--url", default="http://127.0.0.1:8080")
    r.add_argument("--manifest", required=True)
    r.add_argument("--rate", type=float, default=0, help="cells per minute (0 = as fast as possible)")
    r.add_argument("--limit", type=int, default=100)
    r.add_argument("--split", default=None)
    r.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    cli = InspectClient(a.url)
    rows = line_replay(cli, manifest_items(a.manifest, a.limit, a.split), a.rate, a.out)
    lanes: dict[str, int] = {}
    for x in rows:
        lanes[x["result"].decision.lane.value] = lanes.get(x["result"].decision.lane.value, 0) + 1
    w = sorted(x["wall_ms"] for x in rows)
    print(json.dumps({"n": len(rows), "lanes": lanes, "p50_ms": round(w[len(w) // 2], 1) if w else None,
                      "p95_ms": round(w[int(0.95 * (len(w) - 1))], 1) if w else None,
                      "late": sum(x["late"] for x in rows)}, indent=1))


if __name__ == "__main__":
    main()
