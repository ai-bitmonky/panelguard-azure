"""The three-lane decision policy: PASS / REVIEW / STOP, plus NO_VERDICT for anything we cannot trust.

  score <  low   -> PASS    (machine decides alone: good)
  score >= high  -> STOP    (machine decides alone: defect)
  otherwise      -> REVIEW  (a person decides)
  bad photo, model error, invalid score, missing gates -> NO_VERDICT (a person decides; NEVER PASS)

Gates are chosen on VALIDATION data only (choose_gates) and applied unchanged to test and to production.
"""
from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from typing import Optional

import numpy as np

from pg_common.schemas import Decision, Lane, QualityCheck, Thresholds

POLICY_VERSION = "policy-1"
NEVER_STOP = 1.01          # a 'high' gate above any probability: nothing is auto-stopped


def _low_gate(y: np.ndarray, s: np.ndarray, max_defect_escape: float) -> float:
    d = np.sort(s[y == 1])
    if len(d) == 0:
        return 0.0                                       # no defects seen: never auto-pass (fail safe)
    k = int(math.floor(max_defect_escape * len(d)))      # at most k validation defects may fall below the gate
    return float(d[min(k, len(d) - 1)])


def _high_gate(y: np.ndarray, s: np.ndarray, min_stop_precision: float) -> float:
    if len(s) == 0 or y.sum() == 0:
        return NEVER_STOP
    order = np.argsort(-s, kind="stable")
    ss = s[order]
    caught = np.cumsum(y[order])
    # evaluate only at the last index of each tie group, so a cut never splits equal scores
    last_of_tie = np.r_[ss[1:] != ss[:-1], True]
    prec = caught / np.arange(1, len(s) + 1)
    ok = np.nonzero(last_of_tie & (prec >= min_stop_precision))[0]
    return float(ss[ok.max()]) if len(ok) else NEVER_STOP


def choose_gates(y_val: Sequence[int], p_val: Sequence[float], max_defect_escape: float = 0.05,
                 min_stop_precision: float = 0.95, variants: Optional[Sequence[str]] = None, per_variant: bool = True,
                 min_defects_per_variant: int = 10) -> list[Thresholds]:
    """Return a global ('*') pair of gates plus one per variant when that variant has enough validation defects.

    max_defect_escape: share of validation defects allowed in the auto-PASS lane (e.g. 0.05 = 5 %).
    min_stop_precision: share of auto-STOPPED validation cells that must really be defects (e.g. 0.95).
    """
    y = np.asarray(y_val, dtype=int)
    s = np.asarray(p_val, dtype=float)
    if len(y) != len(s):
        raise ValueError("y_val and p_val differ in length")

    def pair(yy: np.ndarray, sc: np.ndarray, v: str) -> Thresholds:
        low = _low_gate(yy, sc, max_defect_escape)
        high = _high_gate(yy, sc, min_stop_precision)
        return Thresholds(low=round(min(low, high), 6), high=round(high, 6), variant=v)

    out = [pair(y, s, "*")]
    if per_variant and variants is not None:
        v = np.asarray(variants)
        for name in sorted(set(v.tolist())):
            m = v == name
            if int(y[m].sum()) >= min_defects_per_variant:
                out.append(pair(y[m], s[m], str(name)))
    return out


def pick_thresholds(variant: str, thresholds: Iterable[Thresholds]) -> Optional[Thresholds]:
    th = list(thresholds or [])
    for t in th:
        if t.variant == variant:
            return t
    for t in th:
        if t.variant == "*":
            return t
    return None


def decide(score: Optional[float], variant: str, thresholds: Iterable[Thresholds],
           quality: Optional[QualityCheck] = None, attempt: int = 1, max_attempts: int = 2,
           error: Optional[str] = None) -> Decision:
    """Map a calibrated score to a lane. Fail safe: anything unusual -> NO_VERDICT, never PASS."""
    try:
        if error:
            return Decision(lane=Lane.NO_VERDICT, reason_codes=["model_error", f"error:{error}"[:80]],
                            policy_version=POLICY_VERSION)
        if quality is not None and not quality.ok:
            codes = [f"quality:{p.value}" for p in quality.problems] or ["quality:unknown"]
            codes.append("reshoot_requested" if attempt < max_attempts else "max_attempts")
            return Decision(lane=Lane.NO_VERDICT, reason_codes=codes, policy_version=POLICY_VERSION)
        if score is None or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0.0 <= score <= 1.0:
            return Decision(lane=Lane.NO_VERDICT, reason_codes=["invalid_score"], policy_version=POLICY_VERSION)
        t = pick_thresholds(variant, thresholds)
        if t is None:
            return Decision(lane=Lane.NO_VERDICT, reason_codes=["no_thresholds_for_variant"],
                            policy_version=POLICY_VERSION)
        if not (math.isfinite(t.low) and math.isfinite(t.high)) or t.low > t.high or t.low < 0:
            return Decision(lane=Lane.NO_VERDICT, reason_codes=["invalid_thresholds"], thresholds=t,
                            policy_version=POLICY_VERSION)
        if score >= t.high:
            return Decision(lane=Lane.STOP, reason_codes=["score_at_or_above_high"], thresholds=t,
                            policy_version=POLICY_VERSION)
        if score < t.low:
            return Decision(lane=Lane.PASS, reason_codes=["score_below_low"], thresholds=t,
                            policy_version=POLICY_VERSION)
        return Decision(lane=Lane.REVIEW, reason_codes=["score_between_gates"], thresholds=t,
                        policy_version=POLICY_VERSION)
    except Exception as e:  # pragma: no cover - defensive: the policy itself must never produce PASS on failure
        return Decision(lane=Lane.NO_VERDICT, reason_codes=["policy_error", type(e).__name__],
                        policy_version=POLICY_VERSION)


def lanes_for(scores: Sequence[float], variants: Sequence[str], thresholds: Iterable[Thresholds]) -> np.ndarray:
    """Vectorised helper for evaluation: 0 = PASS, 1 = REVIEW (or NO_VERDICT), 2 = STOP."""
    th = list(thresholds)
    out = np.ones(len(scores), dtype=int)
    for i, (s, v) in enumerate(zip(scores, variants, strict=False)):
        lane = decide(float(s), str(v), th).lane
        out[i] = 0 if lane == Lane.PASS else (2 if lane == Lane.STOP else 1)
    return out
