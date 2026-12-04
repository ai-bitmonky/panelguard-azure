"""Score calibration: make 'score 0.8' mean 'about 8 in 10 such cells are defective'.

Two methods, both fitted on VALIDATION data:
  * temperature scaling: p = sigmoid(logit / T)    (1 parameter, keeps the ranking, hard to overfit)
  * isotonic regression: a monotone step function on the raw probability (more flexible, needs more data)

Calibration does not change AUC (the order of scores); it changes what the numbers mean, so gates, review rates and
the 'cost of a missed defect' discussion use honest probabilities. ECE = expected calibration error.
The fitted calibrator is a small dict stored in ModelRecord.calibration and applied by the inference service.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from scipy.optimize import minimize_scalar


def sigmoid(z: np.ndarray | float) -> np.ndarray:
    z = np.clip(np.asarray(z, dtype=np.float64), -50, 50)
    return 1.0 / (1.0 + np.exp(-z))


def ece(y: np.ndarray, p: np.ndarray, bins: int = 10) -> float:
    """Expected calibration error with equal-width bins (lower is better, 0 = perfect)."""
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    e = 0.0
    for b in range(bins):
        m = idx == b
        if m.any():
            e += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(e)


def reliability_table(y: np.ndarray, p: np.ndarray, bins: int = 10) -> list[dict]:
    y = np.asarray(y, dtype=float)
    p = np.asarray(p, dtype=float)
    edges = np.linspace(0, 1, bins + 1)
    idx = np.clip(np.digitize(p, edges[1:-1]), 0, bins - 1)
    out = []
    for b in range(bins):
        m = idx == b
        out.append({"bin": f"{edges[b]:.1f}-{edges[b + 1]:.1f}", "n": int(m.sum()),
                    "mean_score": round(float(p[m].mean()), 4) if m.any() else None,
                    "defect_share": round(float(y[m].mean()), 4) if m.any() else None})
    return out


@dataclass
class Calibrator:
    method: str = "none"                       # none | temperature | isotonic
    params: dict[str, Any] = field(default_factory=dict)

    def __call__(self, logits) -> np.ndarray:
        z = np.asarray(logits, dtype=np.float64)
        if self.method == "temperature":
            return sigmoid(z / float(self.params["T"]))
        if self.method == "isotonic":
            return np.clip(np.interp(sigmoid(z), self.params["x"], self.params["y"]), 0.0, 1.0)
        if self.method == "none":
            return sigmoid(z)
        raise ValueError(f"unknown calibration method {self.method}")

    def to_dict(self) -> dict[str, Any]:
        return {"method": self.method, **self.params}

    @classmethod
    def from_dict(cls, d: dict[str, Any] | None) -> Calibrator:
        d = dict(d or {})
        m = d.pop("method", "none")
        return cls(method=m, params=d)


def fit_temperature(logits: np.ndarray, y: np.ndarray) -> Calibrator:
    z = np.asarray(logits, dtype=np.float64)
    yy = np.asarray(y, dtype=np.float64)

    def nll(logT: float) -> float:
        p = np.clip(sigmoid(z / np.exp(logT)), 1e-7, 1 - 1e-7)
        return float(-(yy * np.log(p) + (1 - yy) * np.log(1 - p)).mean())

    r = minimize_scalar(nll, bounds=(-3, 3), method="bounded")
    return Calibrator("temperature", {"T": round(float(np.exp(r.x)), 6)})


def fit_isotonic(logits: np.ndarray, y: np.ndarray) -> Calibrator:
    from sklearn.isotonic import IsotonicRegression

    p = sigmoid(logits)
    ir = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(p, np.asarray(y, dtype=float))
    return Calibrator("isotonic", {"x": [round(float(v), 6) for v in ir.X_thresholds_],
                                   "y": [round(float(v), 6) for v in ir.y_thresholds_]})


def fit(method: str, logits: np.ndarray, y: np.ndarray) -> Calibrator:
    if method == "temperature":
        return fit_temperature(logits, y)
    if method == "isotonic":
        return fit_isotonic(logits, y)
    if method == "none":
        return Calibrator()
    raise ValueError(method)


def compare(logits_val, y_val, logits_test=None, y_test=None, methods=("none", "temperature", "isotonic")) -> dict:
    """Fit each method on validation; report ECE before/after (on test too when given)."""
    out = {}
    for m in methods:
        c = fit(m, logits_val, y_val)
        row = {"calibrator": c.to_dict() if m != "isotonic" else {"method": "isotonic", "points": len(c.params["x"])},
               "ece_val": round(ece(y_val, c(logits_val)), 4),
               "reliability_val": reliability_table(y_val, c(logits_val))}
        if logits_test is not None:
            row["ece_test"] = round(ece(y_test, c(logits_test)), 4)
        out[m] = row
    return out
