"""Release gate: may this candidate replace the baseline? Every check is explicit, with value and limit.

python -m pg_vision.gates --candidate runs/m2b/evaluation_report.json --baseline runs/m2/evaluation_report.json \
    --limits ml/release_limits.yaml [--latency-p95-ms 41.2] [--out gate_report.json]

The limits live in ml/release_limits.yaml (owned by quality engineering, versioned, reviewed like code).
Counts are used for intervals, so a small favourable sample cannot pass on a lucky point estimate.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Optional

from pg_common.schemas import GateCheck, ReleaseGateReport

from .evaluate import wilson

DEFAULT_LIMITS: dict[str, Any] = {
    "min_auto_decision_accuracy": 0.95,           # point estimate, accuracy of decisions the machine takes alone
    "min_auto_decision_accuracy_lower95": 0.90,   # Wilson lower bound
    "max_defect_escape_upper95": 0.10,            # Wilson upper bound of defects auto-passed / all defects
    "max_false_reject_rate": 0.15,
    "max_review_rate": 0.40,
    "min_slice_recall": 0.80,                     # weakest variant (slices with >= 5 defects)
    "max_ece": 0.10,
    "max_latency_p95_ms": 200.0,                  # end-to-end service latency budget (takt-driven)
    "max_regression": 0.01,                       # candidate may not be worse than baseline by more than this
    "min_test_defects": 30,                       # fewer -> the test set is too small to decide anything
}


def load_limits(path: Optional[str | Path]) -> dict[str, Any]:
    lim = dict(DEFAULT_LIMITS)
    if path:
        import yaml

        lim.update((yaml.safe_load(Path(path).read_text()) or {}).get("limits", {}))
    return lim


def _check(name: str, value: Optional[float], limit: float, ok_if: str, detail: str = "") -> GateCheck:
    if value is None:
        return GateCheck(name=name, passed=False, value=None, limit=limit, detail="missing value -> fail (fail safe)")
    passed = value >= limit if ok_if == ">=" else value <= limit
    return GateCheck(name=name, passed=bool(passed), value=round(float(value), 4), limit=limit,
                     detail=detail or f"needs {ok_if} {limit}")


def release_gate(candidate_metrics: dict, baseline_metrics: Optional[dict], limits: dict,
                 model_version: str = "candidate", baseline_version: Optional[str] = None,
                 latency_p95_ms: Optional[float] = None) -> ReleaseGateReport:
    """candidate_metrics / baseline_metrics: evaluate.gate_metrics() dicts (or full reports with 'gate_metrics')."""
    c = candidate_metrics.get("gate_metrics", candidate_metrics)
    b = (baseline_metrics or {}).get("gate_metrics", baseline_metrics or {}) if baseline_metrics else None
    L = {**DEFAULT_LIMITS, **(limits or {})}
    checks: list[GateCheck] = []
    n_auto, k_auto = c.get("auto_decisions"), c.get("auto_correct")
    nd, esc = c.get("defects"), c.get("defects_auto_passed")
    checks.append(_check("test_defects_enough", nd, L["min_test_defects"], ">=", "enough defects in test to measure misses"))
    checks.append(_check("auto_decision_accuracy", c.get("auto_decision_accuracy"), L["min_auto_decision_accuracy"], ">="))
    lo = wilson(k_auto, n_auto)[0] if n_auto else None
    checks.append(_check("auto_decision_accuracy_lower95", lo, L["min_auto_decision_accuracy_lower95"], ">=",
                         f"Wilson lower bound of {k_auto}/{n_auto}"))
    hi = wilson(esc, nd)[1] if nd else None
    checks.append(_check("defect_escape_upper95", hi, L["max_defect_escape_upper95"], "<=",
                         f"Wilson upper bound of {esc}/{nd} defects auto-passed"))
    checks.append(_check("false_reject_rate", c.get("false_reject_rate"), L["max_false_reject_rate"], "<="))
    checks.append(_check("review_rate", c.get("review_rate"), L["max_review_rate"], "<="))
    checks.append(_check("slice_recall_min", c.get("slice_recall_min"), L["min_slice_recall"], ">="))
    checks.append(_check("calibration_ece", c.get("ece"), L["max_ece"], "<="))
    lat = latency_p95_ms if latency_p95_ms is not None else c.get("latency_p95_ms")
    checks.append(_check("latency_p95_ms", lat, L["max_latency_p95_ms"], "<="))
    if b:
        for key, worse_if in (("auto_decision_accuracy", "lower"), ("defect_escape_rate", "higher"),
                              ("regression_set_accuracy", "lower")):
            cv, bv = c.get(key), b.get(key)
            if bv is None:
                continue
            delta = None if cv is None else (cv - bv if worse_if == "lower" else bv - cv)
            checks.append(_check(f"no_regression_{key}", delta, -L["max_regression"], ">=",
                                 f"candidate {cv} vs baseline {bv} (allowed worse by {L['max_regression']})"))
    return ReleaseGateReport(model_version=str(model_version), baseline_version=baseline_version,
                             passed=all(ch.passed for ch in checks), checks=checks)


def render(rep: ReleaseGateReport) -> str:
    lines = [f"# Release gate - candidate {rep.model_version} vs baseline {rep.baseline_version}: "
             f"{'PASSED' if rep.passed else 'FAILED'}", "", "| check | value | limit | result | detail |", "|---|---|---|---|---|"]
    for c in rep.checks:
        lines.append(f"| {c.name} | {c.value} | {c.limit} | {'pass' if c.passed else 'FAIL'} | {c.detail} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Run the release gate (exit code 1 when it fails).")
    ap.add_argument("--candidate", required=True)
    ap.add_argument("--baseline", default=None)
    ap.add_argument("--limits", default=None)
    ap.add_argument("--latency-p95-ms", type=float, default=None)
    ap.add_argument("--bench", default=None, help="bench.json from pg_inference.bench (uses client_wall_ms.p95)")
    ap.add_argument("--out", default=None)
    ap.add_argument("--candidate-version", default="candidate")
    ap.add_argument("--baseline-version", default=None)
    a = ap.parse_args(argv)
    cand = json.loads(Path(a.candidate).read_text())
    base = json.loads(Path(a.baseline).read_text()) if a.baseline else None
    lat = a.latency_p95_ms
    if lat is None and a.bench:
        lat = json.loads(Path(a.bench).read_text()).get("client_wall_ms", {}).get("p95")
    rep = release_gate(cand, base, load_limits(a.limits), a.candidate_version, a.baseline_version, lat)
    print(render(rep))
    if a.out:
        Path(a.out).parent.mkdir(parents=True, exist_ok=True)
        Path(a.out).write_text(rep.model_dump_json(indent=1))
    return 0 if rep.passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
