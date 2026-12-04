"""Error analysis: look at the mistakes before changing anything.

  * worst_errors(): the most confident false passes (missed defects) and false rejects
  * error_grid(): a contact sheet PNG of those images with their scores, for the team to look at together
  * tag_failures(): a failure taxonomy per error - label-noise candidate (high loss + neighbours disagree with the
    label), rare class (rare defect type / small slice), low contrast, domain shift (image stats far from training)
  * ImprovementLog: hypothesis -> change -> before/after on VALIDATION -> decision, as JSONL + Markdown

Run on VALIDATION errors when choosing what to change. Test errors are only read at the very end.
"""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageDraw

TAXONOMY = ("label_noise_candidate", "rare_class", "low_contrast", "domain_shift", "class_confusion")


def _bce(y: np.ndarray, p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-6, 1 - 1e-6)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


def worst_errors(rows: list[dict], cut: float, k: int = 8, score_key: str = "score") -> dict[str, list[dict]]:
    """rows: prediction dicts (label, score, part_id, ...). Returns the k most confident errors of each kind."""
    fp = [r for r in rows if r["label"] == 0 and r[score_key] >= cut]
    fn = [r for r in rows if r["label"] == 1 and r[score_key] < cut]
    return {"false_passes_missed_defects": sorted(fn, key=lambda r: r[score_key])[:k],
            "false_rejects": sorted(fp, key=lambda r: -r[score_key])[:k]}


def error_grid(rows: list[dict], images: dict[str, np.ndarray], out_path: str | Path, cols: int = 4,
               tile: int = 128, title_key: str = "score") -> Path:
    """Contact sheet with part id, label and score under each image."""
    n = max(1, len(rows))
    r_ = (n + cols - 1) // cols
    sheet = Image.new("L", (cols * tile, r_ * (tile + 14)), 255)
    d = ImageDraw.Draw(sheet)
    for i, row in enumerate(rows):
        g = images.get(row["part_id"])
        x, y = (i % cols) * tile, (i // cols) * (tile + 14)
        if g is not None:
            sheet.paste(Image.fromarray(g).resize((tile, tile)), (x, y))
        d.text((x + 2, y + tile + 1), f"{row['part_id'][-7:]} y={row['label']} s={row[title_key]:.2f}", fill=0)
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def tag_failures(rows: list[dict], cut: float, features: Optional[np.ndarray] = None,
                 train_features: Optional[np.ndarray] = None, defect_types: Optional[dict[str, str]] = None,
                 k_neighbours: int = 5, score_key: str = "score") -> list[dict]:
    """Tag every error with zero or more taxonomy labels. features: [n, d] aligned with rows (e.g. handcrafted
    features or embeddings); train_features: the training distribution for the domain-shift test."""
    y = np.array([r["label"] for r in rows], dtype=float)
    s = np.array([r[score_key] for r in rows], dtype=float)
    loss = _bce(y, s)
    hi_loss = np.quantile(loss, 0.9) if len(loss) else 0.0
    err = np.nonzero((s >= cut).astype(int) != y.astype(int))[0]
    types = Counter(t for t in (defect_types or {}).values() if t and t != "good")   # frequencies among DEFECTS only
    out = []
    F = None
    if features is not None and len(features):
        mu, sd = features.mean(0), features.std(0) + 1e-6
        F = (features - mu) / sd
    T = None
    if train_features is not None and features is not None and len(train_features):
        mu, sd = train_features.mean(0), train_features.std(0) + 1e-6
        T = (train_features - mu) / sd
        Fs = (features - mu) / sd
        dist_train = np.sqrt(((Fs[:, None, :] - T[None, :200, :]) ** 2).sum(-1)).min(1)
        ref = np.sqrt(((T[:200, None, :] - T[None, :200, :]) ** 2).sum(-1))
        np.fill_diagonal(ref, np.inf)
        shift_cut = np.quantile(ref.min(1), 0.95)
    for i in err:
        r = rows[i]
        tags = []
        if F is not None:
            d = np.sqrt(((F - F[i]) ** 2).sum(1))
            d[i] = np.inf
            nb = np.argsort(d)[:k_neighbours]
            if loss[i] >= hi_loss and (y[nb] != y[i]).mean() >= 0.8:
                tags.append("label_noise_candidate")
        elif loss[i] >= hi_loss:
            tags.append("label_noise_candidate")
        dt = (defect_types or {}).get(r["part_id"])
        if dt and dt != "good" and types and types[dt] / sum(types.values()) < 0.2:
            tags.append("rare_class")
        c = r.get("contrast")
        if c is not None and c < 60:
            tags.append("low_contrast")
        if T is not None and dist_train[i] > shift_cut:
            tags.append("domain_shift")
        if not tags:
            tags.append("class_confusion")
        out.append({"part_id": r["part_id"], "label": int(y[i]), "score": round(float(s[i]), 4),
                    "loss": round(float(loss[i]), 3), "tags": tags, "variant": r.get("product_variant"),
                    "defect_type": dt})
    return out


def taxonomy_counts(tagged: list[dict]) -> dict[str, int]:
    c = Counter(t for e in tagged for t in e["tags"])
    return {k: c.get(k, 0) for k in TAXONOMY}


@dataclass
class Experiment:
    hypothesis: str                        # "Faint cracks are missed because 64 px is too small"
    change: str                            # "Train at 128 px instead of 64 px"
    metric: str                            # "validation defect escape at the chosen gates"
    before: dict                           # numbers on VALIDATION before the change
    after: dict                            # numbers on VALIDATION after the change
    decision: str = ""                     # keep | revert | inconclusive (+ why)
    failure_category: str = ""
    author: str = ""
    dataset_version: str = ""
    model_version: str = ""
    at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat(timespec="seconds"))


class ImprovementLog:
    """Append-only experiment log. One JSON line per experiment + a Markdown view for the review."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def add(self, e: Experiment) -> None:
        if not e.decision:
            raise ValueError("record a decision (keep / revert / inconclusive) - an experiment without one is not done")
        with self.path.open("a") as fh:
            fh.write(json.dumps(asdict(e)) + "\n")

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text().splitlines() if x.strip()]

    def markdown(self) -> str:
        lines = ["# Improvement log", "", "| when | failure category | hypothesis | change | metric | before | after | decision |",
                 "|---|---|---|---|---|---|---|---|"]
        for e in self.entries():
            lines.append(f"| {e['at'][:16]} | {e['failure_category']} | {e['hypothesis']} | {e['change']} | {e['metric']} | "
                         f"{json.dumps(e['before'])} | {json.dumps(e['after'])} | {e['decision']} |")
        return "\n".join(lines) + "\n"
