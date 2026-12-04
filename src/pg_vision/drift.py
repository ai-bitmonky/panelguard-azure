"""Drift watch and audit sampling.

  * PSI (population stability index) of image brightness / contrast / sharpness and of the model score, current window
    vs a reference window. Alarm levels: < 0.10 stable, 0.10-0.25 watch, >= 0.25 alarm.
  * audit_sample(): which AUTO-PASSED parts to pull for a human audit. Missed defects are invisible in production
    unless someone re-inspects a sample of what the machine passed: this is the only way to observe recall live.

python -m pg_vision.drift --reference ref_stats.json --current cur_stats.json
"""
from __future__ import annotations

import argparse
import json
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Optional

import numpy as np

from .preprocess import image_stats

FEATURES = ("mean", "contrast", "sharpness")
WATCH, ALARM = 0.10, 0.25


def psi(reference: Sequence[float], current: Sequence[float], bins: int = 10, eps: float = 1e-4) -> float:
    """PSI with bin edges from reference quantiles. 0 = same distribution."""
    ref = np.asarray(reference, dtype=float)
    cur = np.asarray(current, dtype=float)
    if len(ref) == 0 or len(cur) == 0:
        return float("nan")
    edges = np.unique(np.quantile(ref, np.linspace(0, 1, bins + 1)))
    if len(edges) < 3:                       # (almost) constant reference
        edges = np.array([ref.min() - 1e-9, ref.min() + 1e-9, ref.max() + 1e-9])
    edges[0], edges[-1] = -np.inf, np.inf
    r = np.histogram(ref, edges)[0] / len(ref)
    c = np.histogram(cur, edges)[0] / len(cur)
    r, c = np.clip(r, eps, None), np.clip(c, eps, None)
    return float(((c - r) * np.log(c / r)).sum())


def level(v: float) -> str:
    if v is None or np.isnan(v):
        return "unknown"
    return "alarm" if v >= ALARM else ("watch" if v >= WATCH else "stable")


def stats_table(images: Iterable[np.ndarray]) -> dict[str, list[float]]:
    out: dict[str, list[float]] = {k: [] for k in FEATURES}
    for g in images:
        s = image_stats(g)
        for k in FEATURES:
            out[k].append(s[k])
    return out


def drift_report(reference: dict[str, Sequence[float]], current: dict[str, Sequence[float]],
                 ref_scores: Optional[Sequence[float]] = None, cur_scores: Optional[Sequence[float]] = None) -> dict:
    feats = {}
    for k in FEATURES:
        if k in reference and k in current:
            v = psi(reference[k], current[k])
            feats[k] = {"psi": round(v, 4), "level": level(v),
                        "ref_median": round(float(np.median(reference[k])), 2),
                        "cur_median": round(float(np.median(current[k])), 2)}
    if ref_scores is not None and cur_scores is not None:
        v = psi(ref_scores, cur_scores)
        feats["score"] = {"psi": round(v, 4), "level": level(v), "ref_median": round(float(np.median(ref_scores)), 4),
                          "cur_median": round(float(np.median(cur_scores)), 4)}
    worst = max((f["psi"] for f in feats.values() if not np.isnan(f["psi"])), default=0.0)
    return {"features": feats, "max_psi": round(worst, 4), "level": level(worst),
            "action": {"stable": "none", "watch": "increase audit sampling; check camera maintenance log",
                       "alarm": "raise review rate (tighten gates) and open an investigation; consider rollback"}[level(worst)]}


def audit_sample(results: Sequence[dict], plan: Optional[dict] = None) -> list[str]:
    """Pick auto-PASSED parts for a blind human audit.

    results: dicts with part_id, lane ('pass'|...), score, batch_id (shift) - e.g. InspectionResult dumps + batch.
    plan: {"rate": 0.02, "min_per_batch": 3, "near_gate_share": 0.5, "seed": 0}. Half the sample (near_gate_share)
    is taken from passed parts closest to the low gate (where misses hide), the rest at random (unbiased estimate).
    """
    p = {"rate": 0.02, "min_per_batch": 3, "near_gate_share": 0.5, "seed": 0, **(plan or {})}
    rng = np.random.default_rng(p["seed"])
    by_batch: dict[str, list[dict]] = {}
    for r in results:
        lane = r.get("lane") or (r.get("decision") or {}).get("lane")
        if str(getattr(lane, "value", lane)) == "pass":
            by_batch.setdefault(str(r.get("batch_id") or "?"), []).append(r)
    picked: list[str] = []
    for b in sorted(by_batch):
        rows = by_batch[b]
        k = min(len(rows), max(p["min_per_batch"], int(np.ceil(p["rate"] * len(rows)))))
        k_near = int(round(k * p["near_gate_share"]))
        near = sorted(rows, key=lambda r: -(r.get("score") or 0.0))[:k_near]
        rest = [r for r in rows if r not in near]
        rnd = [rest[i] for i in rng.choice(len(rest), size=min(len(rest), k - len(near)), replace=False)] if rest else []
        picked += [r["part_id"] for r in near + rnd]
    return picked


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="PSI drift report between two stats files")
    ap.add_argument("--reference", required=True)
    ap.add_argument("--current", required=True)
    a = ap.parse_args(argv)
    ref = json.loads(Path(a.reference).read_text())
    cur = json.loads(Path(a.current).read_text())
    print(json.dumps(drift_report(ref, cur, ref.get("score"), cur.get("score")), indent=1))


if __name__ == "__main__":
    main()
