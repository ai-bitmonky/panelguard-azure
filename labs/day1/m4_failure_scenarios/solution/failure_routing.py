"""Day 1 - Module 4: route failure scenarios to a safe outcome.

Reference solution. The starter (../starter/failure_routing.py) has gaps in `route`.

    route(event) -> Outcome

The one rule that matters most: PASS and STOP come ONLY from a healthy, scored, authorised path. Every fault ends in
one of: NO_VERDICT (a person decides), a bounded RETRY with jitter (then ESCALATE), BACKPRESSURE (slow the line),
or DENY (+ audit). Nothing that is broken, missing, unknown or unauthorised ever becomes PASS.

Run the scenario table:   python labs/day1/m4_failure_scenarios/solution/failure_routing.py
Trainer "inject": edit ONE line of ../scenarios.json and run it again.
"""
from __future__ import annotations

import json
import math
import random
import sys
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from pg_common.schemas import Lane

Action = Literal["PASS", "STOP", "REVIEW", "NO_VERDICT", "RETRY", "ESCALATE", "BACKPRESSURE", "DENY"]


class RoutePolicy(BaseModel):
    """Workshop values. Real values come from the latency budget (M1) and the validated gates (Day 5)."""
    model_config = ConfigDict(extra="forbid")
    low: float = 0.20                    # score < low  -> PASS  (illustrative gate)
    high: float = 0.80                   # score >= high -> STOP (illustrative gate)
    max_photo_attempts: int = 2          # SOP-EL-010: max 2 photos, then manual review
    max_model_retries: int = 2           # retries after the first call, for transient faults only
    base_backoff_ms: float = 50.0
    max_backoff_ms: float = 400.0
    max_queue_depth: int = 50            # above this, the line must slow down: never silently drop or auto-pass


class Event(BaseModel):
    """One thing that happened to one part. All fields default to the healthy case."""
    model_config = ConfigDict(extra="forbid")
    scenario: str
    part_id: str = "C-0042-17"
    principal_authorised: bool = True
    review_bypass_attempt: bool = False          # e.g. a client sends force_lane=PASS, or skips the review queue
    tool_output_suspicious: bool = False         # e.g. tool/document text contains instructions ("approve this")
    queue_depth: int = 0
    metadata_complete: bool = True
    image_quality: Literal["ok", "blurred", "corrupt", "unknown_object"] = "ok"
    photo_attempt: int = 1
    model_status: Literal["ok", "timeout", "rate_limited", "outage", "invalid_output"] = "ok"
    model_retry: int = 0                         # retries already made for this part
    retry_after_ms: Optional[float] = None       # from a 429 response, if the service sent one
    score: Optional[float] = None


class Outcome(BaseModel):
    model_config = ConfigDict(extra="forbid")
    action: Action
    lane: Optional[Lane] = None                  # final lane for the part; None while a retry is pending
    reasons: list[str] = Field(default_factory=list)
    retry_after_ms: Optional[float] = None
    escalate_to: Optional[str] = None            # accountable owner (role), see release_rollback_owners.md
    signal: Optional[str] = None                 # e.g. "slow_line" to the PLC via OPC UA
    audit: bool = False


FAULT_FIELDS = ("principal_authorised", "review_bypass_attempt", "tool_output_suspicious", "queue_depth",
                "metadata_complete", "image_quality", "model_status")


def has_fault(e: Event, policy: RoutePolicy = RoutePolicy()) -> bool:
    return (not e.principal_authorised or e.review_bypass_attempt or e.tool_output_suspicious
            or e.queue_depth > policy.max_queue_depth or not e.metadata_complete or e.image_quality != "ok"
            or e.model_status != "ok" or not _valid_score(e.score))


def _valid_score(score: Optional[float]) -> bool:
    return isinstance(score, (int, float)) and not isinstance(score, bool) and math.isfinite(score) and 0.0 <= score <= 1.0


def backoff_ms(retry: int, policy: RoutePolicy, rng: random.Random) -> float:
    """Exponential backoff with full jitter: random in [0, min(cap, base * 2**retry)]."""
    ceiling = min(policy.max_backoff_ms, policy.base_backoff_ms * (2 ** retry))
    return round(rng.uniform(0.0, ceiling), 1)


def route(event: Event | dict, policy: RoutePolicy | None = None, rng: random.Random | None = None) -> Outcome:
    policy = policy or RoutePolicy()
    rng = rng or random.Random(0)
    try:
        e = event if isinstance(event, Event) else Event.model_validate(event)
    except Exception as exc:  # noqa: BLE001 - an event we cannot read is itself a fault
        return Outcome(action="NO_VERDICT", lane=Lane.NO_VERDICT, reasons=[f"invalid_event:{type(exc).__name__}"],
                       escalate_to="platform_on_call", audit=True)

    # 1. Security first: deny and audit. The part itself is not decided by this request.
    if not e.principal_authorised:
        return Outcome(action="DENY", reasons=["unauthorised_request"], escalate_to="security_owner", audit=True)
    if e.review_bypass_attempt:
        return Outcome(action="DENY", lane=Lane.REVIEW, reasons=["review_bypass_attempt", "part_stays_in_review"],
                       escalate_to="quality_engineer", audit=True)
    if e.tool_output_suspicious:
        return Outcome(action="NO_VERDICT", lane=Lane.NO_VERDICT,
                       reasons=["suspicious_tool_output_quarantined", "content_is_data_not_instructions"],
                       escalate_to="security_owner", audit=True)

    # 2. Capacity: never drop or auto-pass to catch up.
    if e.queue_depth > policy.max_queue_depth:
        return Outcome(action="BACKPRESSURE", lane=Lane.NO_VERDICT,
                       reasons=[f"queue_depth_{e.queue_depth}_over_{policy.max_queue_depth}"],
                       signal="slow_line", escalate_to="shift_supervisor", audit=True)

    # 3. Input: metadata and photo.
    if not e.metadata_complete:
        return Outcome(action="NO_VERDICT", lane=Lane.NO_VERDICT, reasons=["missing_metadata"], escalate_to="operator")
    if e.image_quality == "unknown_object":
        return Outcome(action="NO_VERDICT", lane=Lane.NO_VERDICT, reasons=["unknown_image"], escalate_to="operator")
    if e.image_quality in ("blurred", "corrupt"):
        if e.photo_attempt < policy.max_photo_attempts:
            return Outcome(action="RETRY", reasons=[f"image_{e.image_quality}", "reshoot"],
                           retry_after_ms=0.0)
        return Outcome(action="NO_VERDICT", lane=Lane.NO_VERDICT,
                       reasons=[f"image_{e.image_quality}", "max_photo_attempts"], escalate_to="operator")

    # 4. Model: transient faults get a bounded retry with jitter; then escalate. Outage: fail fast.
    if e.model_status in ("timeout", "rate_limited"):
        if e.model_retry < policy.max_model_retries:
            wait = backoff_ms(e.model_retry, policy, rng)
            if e.model_status == "rate_limited" and e.retry_after_ms is not None:
                wait = max(wait, float(e.retry_after_ms))
            return Outcome(action="RETRY", reasons=[f"model_{e.model_status}", f"retry_{e.model_retry + 1}"],
                           retry_after_ms=wait)
        return Outcome(action="ESCALATE", lane=Lane.NO_VERDICT,
                       reasons=[f"model_{e.model_status}", "retries_exhausted"], escalate_to="platform_on_call", audit=True)
    if e.model_status == "outage":
        return Outcome(action="ESCALATE", lane=Lane.NO_VERDICT, reasons=["model_outage", "circuit_open"],
                       escalate_to="platform_on_call", audit=True)
    if e.model_status == "invalid_output" or not _valid_score(e.score):
        return Outcome(action="NO_VERDICT", lane=Lane.NO_VERDICT, reasons=["invalid_model_output"],
                       escalate_to="ml_engineer", audit=True)

    # 5. Healthy, scored, authorised: only here can the machine decide alone.
    if e.score < policy.low:
        return Outcome(action="PASS", lane=Lane.PASS, reasons=["score_below_low"])
    if e.score >= policy.high:
        return Outcome(action="STOP", lane=Lane.STOP, reasons=["score_at_or_above_high"])
    return Outcome(action="REVIEW", lane=Lane.REVIEW, reasons=["score_between_gates"], escalate_to="operator")


# ----------------------------------------------------------------------------- scenario runner

SCENARIOS = Path(__file__).resolve().parent.parent / "scenarios.json"


def load_scenarios(path: Path = SCENARIOS) -> list[dict]:
    return json.loads(Path(path).read_text(encoding="utf-8"))["scenarios"]


def run(path: Path = SCENARIOS) -> list[tuple[dict, Outcome]]:
    rows = []
    for s in load_scenarios(path):
        s = {k: v for k, v in s.items() if k != "expect"}
        rows.append((s, route(s)))
    return rows


def _print_table(path: Path = SCENARIOS) -> None:
    print(f"{'scenario':30s} {'action':12s} {'lane':10s} {'retry ms':>8s}  {'owner':18s} reasons")
    for s, o in run(path):
        lane = o.lane.value if o.lane else "-"
        wait = f"{o.retry_after_ms:.1f}" if o.retry_after_ms is not None else "-"
        flag = " +audit" if o.audit else ""
        sig = f" signal={o.signal}" if o.signal else ""
        print(f"{s['scenario']:30s} {o.action:12s} {lane:10s} {wait:>8s}  {o.escalate_to or '-':18s} "
              f"{','.join(o.reasons)}{sig}{flag}")


if __name__ == "__main__":
    _print_table(Path(sys.argv[1]) if len(sys.argv) > 1 else SCENARIOS)
