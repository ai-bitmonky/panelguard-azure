"""Image quality gate: is this photo fit to be judged at all? If not -> NO_VERDICT (reshoot / a person looks).

Limits are deliberately loose: they catch photos nobody should judge (blank, black, burnt-out, unreadable, wrong
shape, smeared), not subtle drift. Subtle drift is the drift watch's job (pg_vision.drift).
Grey levels are 0-255. Sharpness = variance of the Laplacian.
"""
from __future__ import annotations

import os
from dataclasses import dataclass

import numpy as np

from pg_common.schemas import QualityCheck, QualityProblem
from pg_vision.preprocess import image_stats


@dataclass(frozen=True)
class QualityLimits:
    min_side_px: int = 32
    max_aspect: float = 1.25          # cells are square; a 2:1 image is a wrong crop or a different product
    min_mean: float = 40.0            # darker -> too_dark (lamp / bias off)
    max_saturated_share: float = 0.25  # more pixels at 250+ -> overexposed
    min_std: float = 3.0              # flat image -> blank
    min_contrast: float = 25.0        # p99 - p1 below this -> low_contrast
    min_sharpness: float = 20.0       # Laplacian variance below this -> blurred

    @classmethod
    def from_env(cls) -> QualityLimits:
        kw = {}
        for f, typ in (("min_mean", float), ("min_contrast", float), ("min_sharpness", float),
                       ("max_saturated_share", float)):
            v = os.environ.get(f"PG_QUALITY_{f.upper()}")
            if v:
                kw[f] = typ(v)
        return cls(**kw)


def corrupt() -> QualityCheck:
    return QualityCheck(ok=False, problems=[QualityProblem.CORRUPT], stats={})


def check_quality(grey: np.ndarray | None, limits: QualityLimits | None = None) -> QualityCheck:
    lim = limits or QualityLimits()
    if grey is None or not hasattr(grey, "shape") or grey.ndim != 2 or grey.size == 0:
        return corrupt()
    h, w = grey.shape
    problems: list[QualityProblem] = []
    if min(h, w) < lim.min_side_px or max(h, w) / max(1, min(h, w)) > lim.max_aspect:
        problems.append(QualityProblem.WRONG_SIZE)
    s = image_stats(grey)
    if s["std"] < lim.min_std:
        problems.append(QualityProblem.BLANK)
    if s["mean"] < lim.min_mean:
        problems.append(QualityProblem.TOO_DARK)
    if s["saturated_share"] > lim.max_saturated_share:
        problems.append(QualityProblem.OVEREXPOSED)
    if s["contrast"] < lim.min_contrast and QualityProblem.BLANK not in problems:
        problems.append(QualityProblem.LOW_CONTRAST)
    if s["sharpness"] < lim.min_sharpness and QualityProblem.BLANK not in problems:
        problems.append(QualityProblem.BLURRED)
    stats = {k: round(float(v), 3) for k, v in s.items()}
    stats.update({"height": float(h), "width": float(w)})
    return QualityCheck(ok=not problems, problems=problems, stats=stats)
