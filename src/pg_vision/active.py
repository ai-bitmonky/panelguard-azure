"""Active learning: which new images should an expert label next?

Sources, in priority order:
  1. model-vs-human disagreements from the review console (the model said one thing, the reviewer another)
  2. images near the gates (the model is least sure there; labels move the gates most)
  3. novelty: far from the training data in feature/embedding space (new look, new supplier, new variant)
  4. drifted slices (a station / shift / variant flagged by the drift watch)

Hard rule: NEVER select from the frozen test split (that would leak test images into training).
Output: a labelling batch JSONL that the labelling tool / review console imports. Expert-approved labels only.
"""
from __future__ import annotations

import json
from collections.abc import Iterable, Sequence
from pathlib import Path
from typing import Optional

import numpy as np

from pg_common.schemas import DatasetManifest, Thresholds

from .policy import pick_thresholds


def frozen_test_ids(manifest: DatasetManifest) -> set[str]:
    return {r.part_id for r in manifest.rows if r.split == "test"}


def select_for_labelling(candidates: Sequence[dict], thresholds: Iterable[Thresholds], budget: int = 50,
                         test_ids: Optional[set[str]] = None, train_features: Optional[np.ndarray] = None,
                         features: Optional[np.ndarray] = None, drifted_slices: Optional[set[str]] = None,
                         weights=(0.4, 0.3, 0.2, 0.1)) -> list[dict]:
    """candidates: dicts with part_id, score, product_variant and optional human_decision ('pass'|'stop'),
    slice (e.g. 'EL-03/B/poly'). features: [n, d] aligned with candidates for novelty. Returns ranked picks."""
    th = list(thresholds)
    test_ids = test_ids or set()
    nov = np.zeros(len(candidates))
    if features is not None and train_features is not None and len(train_features):
        mu, sd = train_features.mean(0), train_features.std(0) + 1e-6
        T = (train_features[:500] - mu) / sd
        F = (features - mu) / sd
        d = np.sqrt(((F[:, None, :] - T[None]) ** 2).sum(-1)).min(1)
        nov = d / (d.max() + 1e-9)
    picks = []
    for i, c in enumerate(candidates):
        if c["part_id"] in test_ids or c.get("split") == "test":
            continue                                                     # never from the frozen test split
        s = c.get("score")
        t = pick_thresholds(c.get("product_variant", "*"), th)
        near = 0.0
        if s is not None and t is not None:
            mid = (t.low + min(t.high, 1.0)) / 2
            half = max(1e-3, (min(t.high, 1.0) - t.low) / 2)
            near = float(max(0.0, 1 - abs(s - mid) / (half * 2)))
        hd = c.get("human_decision")
        disagree = 0.0
        if hd in ("pass", "stop") and s is not None and t is not None:
            model_says = "stop" if s >= (t.low + t.high) / 2 else "pass"
            disagree = 1.0 if model_says != hd else 0.0
        drift = 1.0 if drifted_slices and c.get("slice") in drifted_slices else 0.0
        prio = weights[0] * disagree + weights[1] * near + weights[2] * float(nov[i]) + weights[3] * drift
        reasons = [n for n, v in (("disagreement", disagree), ("near_gate", near > 0.5), ("novel", nov[i] > 0.7),
                                  ("drifted_slice", drift)) if v]
        picks.append({"part_id": c["part_id"], "priority": round(prio, 4), "reasons": reasons, "score": s,
                      "product_variant": c.get("product_variant"), "human_decision": hd})
    picks.sort(key=lambda p: -p["priority"])
    return picks[:budget]


def write_batch(picks: Sequence[dict], path: str | Path, batch_id: str, instructions: str = "") -> Path:
    """Labelling batch file: one JSON line per image + a header line with instructions."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("w") as fh:
        fh.write(json.dumps({"batch_id": batch_id, "n": len(picks), "instructions": instructions or
                             "Label each cell good / defect (+ type) using IC-EL-001 Rev C. Two experts per image; "
                             "disagreements go to the quality engineer. Do not look at the model score first."}) + "\n")
        for k in picks:
            fh.write(json.dumps(k) + "\n")
    return p
