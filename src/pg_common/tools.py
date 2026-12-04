"""Shared tool functions: plain, typed Python used by the MCP server, the agents and the skills.

Contract for every tool:
  * validates its inputs (pydantic) -> ToolError("invalid_input")
  * calls authz.require (audited)   -> ToolError("not_authorised")
  * runs inside a tracing span "tool.<name>"
  * never raises: returns ToolResult(ok=False, error=ToolError(...)) instead
  * caps result sizes (limit, windows)
  * accepts `faults=` for deterministic failure injection: "timeout" | "unavailable" | "malformed_output" | "partial"
    (a str applies to this call; a list is consumed one item per call, so retries can be scripted), or use inject_faults().
The reference data (ops.sqlite) is opened read-only. Executed work orders go to $PG_STATE_DIR/work_orders.jsonl.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from . import approvals, audit, authz, world
from .config import get_settings
from .schemas import Approval, AuditEvent, Principal, ToolError, ToolResult, WorkOrderProposal
from .tracing import current_trace_id, span

MAX_LIMIT = 200
MAX_WINDOW_HOURS = 24 * 14
WORK_ORDER_ACTIONS = frozenset({"clean_camera_lens", "recalibrate_exposure", "inspect_stringer", "check_sensor_cooling",
                                "enclosure_light_leak_check"})
FAULT_KINDS = frozenset({"timeout", "unavailable", "malformed_output", "partial"})
EXPOSURE_WINDOW_MS = (20.0, 40.0)

Faults = Union[str, list, None]


class ToolFailure(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code, self.message, self.retryable = code, message, retryable


# ----------------------------------------------------------------------------- fault injection
_FAULT_PLAN: dict[str, list[str | None]] = {}
_fault_lock = threading.Lock()


def inject_faults(tool: str, *kinds: str | None) -> None:
    """Queue faults for the next calls of `tool` (None = a normal call). Used by MCP / agent labs where the caller
    cannot pass `faults=` directly."""
    for k in kinds:
        if k is not None and k not in FAULT_KINDS:
            raise ValueError(f"unknown fault '{k}'")
    with _fault_lock:
        _FAULT_PLAN.setdefault(tool, []).extend(kinds)


def clear_faults() -> None:
    with _fault_lock:
        _FAULT_PLAN.clear()


def _next_fault(tool: str, faults: Faults) -> str | None:
    if isinstance(faults, list):
        f = faults.pop(0) if faults else None
    else:
        f = faults
    if f is None:
        with _fault_lock:
            q = _FAULT_PLAN.get(tool)
            if q:
                f = q.pop(0)
    if f is not None and f not in FAULT_KINDS:
        raise ToolFailure("invalid_input", f"unknown fault '{f}'")
    return f


# ----------------------------------------------------------------------------- input models
class _In(BaseModel):
    model_config = ConfigDict(extra="forbid")


class HistoryIn(_In):
    batch_id: str | None = Field(None, pattern=r"^B-\d{4}-\d{2}-\d{2}-[ABC]$")
    part_id: str | None = Field(None, pattern=r"^C-\d{4}-\d{2}$")
    station_id: str | None = Field(None, pattern=r"^EL-\d{2}$")
    limit: int = Field(50, ge=1)


class StationIn(_In):
    station_id: str = Field(pattern=r"^EL-\d{2}$")


class MaintIn(StationIn):
    since_days: int = Field(30, ge=1, le=365)


class TeleIn(StationIn):
    window_hours: int = Field(72, ge=1)


class FrIn(StationIn):
    days: int = Field(10, ge=1, le=60)


class ProposeIn(StationIn):
    action: str
    justification: str = Field(min_length=10, max_length=2000)
    evidence_refs: list[str] = Field(default_factory=list, max_length=20)
    priority: str = Field("normal", pattern=r"^(low|normal|high)$")


# ----------------------------------------------------------------------------- runner
def _run(tool: str, principal: Principal | None, action: str, faults: Faults, body: Callable[[], Any],
         station_id: str | None = None, check_station: bool = True) -> ToolResult:
    t0 = time.perf_counter()
    with span(f"tool.{tool}", tool=tool, principal=principal.id if principal else "anonymous", station=station_id) as sp:
        tid = current_trace_id()

        def done(ok: bool, data: Any = None, err: ToolError | None = None) -> ToolResult:
            sp.set_attribute("ok", ok)
            if err:
                sp.set_attribute("error.code", err.code)
            return ToolResult(tool=tool, ok=ok, data=data, error=err, latency_ms=round((time.perf_counter() - t0) * 1000, 3),
                              trace_id=tid)

        try:
            site = world.station_site(station_id) if station_id else None
            authz.require(principal, action, f"station/{station_id}" if station_id else tool, site,
                          detail={"tool": tool})
            if check_station and station_id and site is None:
                raise ToolFailure("not_found", f"unknown station '{station_id}'")
            fault = _next_fault(tool, faults)
            if fault == "timeout":
                raise ToolFailure("timeout", f"{tool}: backend did not answer within the time limit", True)
            if fault == "unavailable":
                raise ToolFailure("unavailable", f"{tool}: backend unavailable (HTTP 503)", True)
            data = body()
            if fault == "malformed_output":
                raise ToolFailure("malformed_output", f"{tool}: backend returned output that does not match the schema", True)
            if fault == "partial" and isinstance(data, dict) and isinstance(data.get("rows"), list):
                data["rows"] = data["rows"][: len(data["rows"]) // 2]
                data["count"] = len(data["rows"])
                data["partial"] = True
            return done(True, data)
        except PermissionError as e:
            return done(False, err=ToolError(code="not_authorised", message=str(e)))
        except ValidationError as e:
            return done(False, err=ToolError(code="invalid_input", message=_short_validation(e)))
        except ToolFailure as e:
            return done(False, err=ToolError(code=e.code, message=e.message, retryable=e.retryable))
        except (sqlite3.Error, FileNotFoundError, OSError) as e:
            return done(False, err=ToolError(code="unavailable", message=f"{tool}: data store error: {e}", retryable=True))


def _short_validation(e: ValidationError) -> str:
    return "; ".join(f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()[:5])


def _validate(model: type[_In], **kw: Any) -> Any:
    return model(**kw)


def _invalid(tool: str, principal: Principal | None, e: ValidationError) -> ToolResult:
    with span(f"tool.{tool}", tool=tool, invalid=True):
        return ToolResult(tool=tool, ok=False, error=ToolError(code="invalid_input", message=_short_validation(e)),
                          trace_id=current_trace_id())


def _rows(sql: str, params: tuple) -> list[dict]:
    con = world.ops_db()
    try:
        return [dict(r) for r in con.execute(sql, params).fetchall()]
    finally:
        con.close()


def _now() -> datetime:
    return world.reference_now()


# ----------------------------------------------------------------------------- read tools
def get_inspection_history(principal: Principal, *, batch_id: str | None = None, part_id: str | None = None,
                           station_id: str | None = None, limit: int = 50, faults: Faults = None) -> ToolResult:
    """Recent inspections (newest first) filtered by batch, part and/or station. At least one filter is required."""
    tool = "get_inspection_history"
    try:
        a = _validate(HistoryIn, batch_id=batch_id, part_id=part_id, station_id=station_id, limit=limit)
    except ValidationError as e:
        return _invalid(tool, principal, e)
    if not (a.batch_id or a.part_id or a.station_id):
        with span(f"tool.{tool}"):
            return ToolResult(tool=tool, ok=False, error=ToolError(code="invalid_input",
                              message="give at least one of batch_id, part_id, station_id"), trace_id=current_trace_id())

    def body() -> dict:
        capped = a.limit > MAX_LIMIT
        lim = min(a.limit, MAX_LIMIT)
        where, params = [], []
        for col, val in (("batch_id", a.batch_id), ("part_id", a.part_id), ("station_id", a.station_id)):
            if val:
                where.append(f"{col} = ?")
                params.append(val)
        rows = _rows(f"""SELECT request_id, ts, shift_date, shift, station_id, part_id, module_id, batch_id, product_variant,
                         attempt, exposure_ms, score, lane, reason_codes, quality_problems, model_version, human_decision,
                         defect_type, reviewer_id FROM inspections WHERE {' AND '.join(where)}
                         ORDER BY ts DESC, request_id LIMIT ?""", (*params, lim))
        for r in rows:
            r["reason_codes"] = json.loads(r["reason_codes"])
            r["quality_problems"] = json.loads(r["quality_problems"])
        if not rows:
            raise ToolFailure("not_found", "no inspections match the filters")
        return {"rows": rows, "count": len(rows), "limit": lim, "capped": capped}

    return _run(tool, principal, "history.read", faults, body, station_id=a.station_id)


def get_maintenance_log(principal: Principal, station_id: str, since_days: int = 30, faults: Faults = None) -> ToolResult:
    """Maintenance entries for a station since N days, plus the due/overdue status of each scheduled task."""
    tool = "get_maintenance_log"
    try:
        a = _validate(MaintIn, station_id=station_id, since_days=since_days)
    except ValidationError as e:
        return _invalid(tool, principal, e)

    def body() -> dict:
        now = _now()
        since = (now - timedelta(days=a.since_days)).isoformat()
        rows = _rows("SELECT * FROM maintenance_log WHERE station_id = ? AND ts >= ? ORDER BY ts", (a.station_id, since))
        status = []
        for s in _rows("SELECT activity, interval_days FROM maintenance_schedule WHERE station_id = ? ORDER BY activity",
                       (a.station_id,)):
            last = _rows("""SELECT ts FROM maintenance_log WHERE station_id = ? AND activity = ? AND status = 'done'
                            ORDER BY ts DESC LIMIT 1""", (a.station_id, s["activity"]))
            last_ts = datetime.fromisoformat(last[0]["ts"]) if last else None
            due = (last_ts.date() + timedelta(days=s["interval_days"])) if last_ts else None
            overdue_days = (now.date() - due).days if due else None
            status.append({"activity": s["activity"], "interval_days": s["interval_days"],
                           "last_done": last_ts.date().isoformat() if last_ts else None,
                           "due": due.isoformat() if due else None,
                           "overdue": bool(due is None or overdue_days > 0),
                           "days_overdue": max(0, overdue_days) if overdue_days is not None else None})
        return {"station_id": a.station_id, "as_of": now.isoformat(), "rows": rows, "count": len(rows), "status": status}

    return _run(tool, principal, "maintenance.read", faults, body, station_id=a.station_id)


def get_station_telemetry(principal: Principal, station_id: str, window_hours: int = 72, faults: Faults = None) -> ToolResult:
    """Hourly exposure (ms), sensor temperature (C) and forward current (A) for the last N hours, with a per-shift summary."""
    tool = "get_station_telemetry"
    try:
        a = _validate(TeleIn, station_id=station_id, window_hours=window_hours)
    except ValidationError as e:
        return _invalid(tool, principal, e)

    def body() -> dict:
        capped = a.window_hours > MAX_WINDOW_HOURS
        hours = min(a.window_hours, MAX_WINDOW_HOURS)
        now = _now()
        rows = _rows("SELECT ts, exposure_ms, sensor_temp_c, forward_current_a FROM telemetry WHERE station_id = ? "
                     "AND ts >= ? AND ts < ? ORDER BY ts", (a.station_id, (now - timedelta(hours=hours)).isoformat(),
                                                             now.isoformat()))
        summary: dict[tuple, dict] = {}
        for r in rows:
            t = datetime.fromisoformat(r["ts"])
            sh = "A" if 6 <= t.hour < 14 else ("B" if 14 <= t.hour < 22 else "C")
            sd = (t - timedelta(days=1)).date() if t.hour < 6 else t.date()
            s = summary.setdefault((sd.isoformat(), sh), {"shift_date": sd.isoformat(), "shift": sh, "n": 0, "exp": [], "temp": []})
            s["n"] += 1
            s["exp"].append(r["exposure_ms"])
            s["temp"].append(r["sensor_temp_c"])
        per_shift = [{"shift_date": s["shift_date"], "shift": s["shift"], "hours": s["n"],
                      "exposure_ms_mean": round(sum(s["exp"]) / len(s["exp"]), 2), "exposure_ms_max": max(s["exp"]),
                      "sensor_temp_c_mean": round(sum(s["temp"]) / len(s["temp"]), 2)} for s in summary.values()]
        lo, hi = EXPOSURE_WINDOW_MS
        return {"station_id": a.station_id, "window_hours": hours, "capped": capped, "rows": rows, "count": len(rows),
                "per_shift": per_shift, "exposure_window_ms": [lo, hi],
                "hours_outside_window": sum(1 for r in rows if not lo <= r["exposure_ms"] <= hi)}

    return _run(tool, principal, "telemetry.read", faults, body, station_id=a.station_id)


def false_reject_summary(principal: Principal, station_id: str, days: int = 10, faults: Faults = None) -> ToolResult:
    """Per day x shift x variant: cells inspected, sent to a person, false rejects (machine stop/review, human pass) and rate.
    Also compares the last 3 days with the days before, per shift x variant."""
    tool = "false_reject_summary"
    try:
        a = _validate(FrIn, station_id=station_id, days=days)
    except ValidationError as e:
        return _invalid(tool, principal, e)

    def body() -> dict:
        now = _now()
        first = (now - timedelta(days=a.days)).date().isoformat()
        rows = _rows("""SELECT shift_date, shift, product_variant, COUNT(*) AS inspected,
                          SUM(lane != 'pass') AS to_person, SUM(lane = 'stop') AS stopped, SUM(lane = 'review') AS review,
                          SUM(lane = 'no_verdict') AS no_verdict,
                          SUM(lane IN ('stop','review') AND human_decision = 'pass') AS false_rejects
                        FROM inspections WHERE station_id = ? AND shift_date >= ?
                        GROUP BY shift_date, shift, product_variant ORDER BY shift_date, shift, product_variant""",
                     (a.station_id, first))
        for r in rows:
            r["false_reject_rate"] = round(r["false_rejects"] / r["inspected"], 4) if r["inspected"] else None
        recent_from = (now - timedelta(days=3)).date().isoformat()
        comp: dict[tuple, dict] = {}
        for r in rows:
            c = comp.setdefault((r["shift"], r["product_variant"]), {"shift": r["shift"], "product_variant": r["product_variant"],
                                                                     "before_inspected": 0, "before_false_rejects": 0,
                                                                     "last3_inspected": 0, "last3_false_rejects": 0})
            k = "last3" if r["shift_date"] >= recent_from else "before"
            c[f"{k}_inspected"] += r["inspected"]
            c[f"{k}_false_rejects"] += r["false_rejects"]
        for c in comp.values():
            c["before_rate"] = round(c["before_false_rejects"] / c["before_inspected"], 4) if c["before_inspected"] else None
            c["last3_rate"] = round(c["last3_false_rejects"] / c["last3_inspected"], 4) if c["last3_inspected"] else None
        return {"station_id": a.station_id, "days": a.days, "definition": "false reject = machine lane stop/review, human passed; "
                "rate per inspected cell", "rows": rows, "count": len(rows),
                "comparison_last3_vs_before": sorted(comp.values(), key=lambda c: (c["shift"], c["product_variant"]))}

    return _run(tool, principal, "history.read", faults, body, station_id=a.station_id)


# ----------------------------------------------------------------------------- work orders
def propose_work_order(principal: Principal, station_id: str, action: str, justification: str,
                       evidence_refs: list[str] | None = None, priority: str = "normal", faults: Faults = None) -> ToolResult:
    """Build a WorkOrderProposal (requires approval). Writes nothing. data = proposal fields + "content_hash"."""
    tool = "propose_work_order"
    try:
        a = _validate(ProposeIn, station_id=station_id, action=action, justification=justification,
                      evidence_refs=list(evidence_refs or []), priority=priority)
    except ValidationError as e:
        return _invalid(tool, principal, e)

    def body() -> dict:
        if a.action not in WORK_ORDER_ACTIONS:
            raise ToolFailure("invalid_input", f"unknown action '{a.action}'; allowed: {sorted(WORK_ORDER_ACTIONS)}")
        p = WorkOrderProposal(proposal_id="pending", station_id=a.station_id, action=a.action, justification=a.justification,
                              evidence_refs=a.evidence_refs, priority=a.priority, requires_approval=True,
                              created_by=principal.id)
        h = p.content_hash()
        p.proposal_id = f"WOP-{h[:10]}"
        return {**p.model_dump(mode="json"), "content_hash": h}

    return _run(tool, principal, "workorder.propose", faults, body, station_id=a.station_id)


def _state_file() -> Path:
    p = Path(get_settings().state_dir) / "work_orders.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


_exec_lock = threading.Lock()


def _deny_approval(principal: Principal, proposal: WorkOrderProposal, reason: str) -> None:
    audit.record(AuditEvent(actor_id=principal.id, actor_kind=principal.kind, action="workorder.execute",
                            resource=f"workorder/{proposal.proposal_id}", decision="deny", reason=reason,
                            trace_id=current_trace_id()))
    raise ToolFailure("not_authorised", reason)


def execute_work_order(principal: Principal, proposal: WorkOrderProposal, approval: Approval, faults: Faults = None) -> ToolResult:
    """Simulated execution. Checks permission, approval decision, approver role (against the real directory, or the
    roles recorded when the approval was issued), four-eyes, approval bound to the proposal hash, approval actually
    issued by `pg_common.approvals` (a fabricated Approval is refused), and idempotency (a repeat returns the first result with duplicate=True)."""
    tool = "execute_work_order"
    try:
        proposal = proposal if isinstance(proposal, WorkOrderProposal) else WorkOrderProposal.model_validate(proposal)
        approval = approval if isinstance(approval, Approval) else Approval.model_validate(approval)
    except ValidationError as e:
        return _invalid(tool, principal, e)

    def body() -> dict:
        if approval.decision != "approve":
            _deny_approval(principal, proposal, "approval decision is 'reject'")
        if approval.proposal_id != proposal.proposal_id:
            _deny_approval(principal, proposal, "approval belongs to a different proposal")
        if approval.proposal_hash != proposal.content_hash():
            _deny_approval(principal, proposal, "approval hash does not match the proposal (parameters changed after approval)")
        issued = approvals.issued_record(approval)
        known = approvals.approver_principal(approval)   # directory entry, or the roles recorded at issue time
        if known is None:
            _deny_approval(principal, proposal, f"approver '{approval.approver_id}' is not a known identity")
        ok, why = authz.is_allowed(known, "workorder.approve", world.station_site(proposal.station_id))
        if not ok:
            _deny_approval(principal, proposal, f"approver may not approve work orders: {why}")
        if approval.approver_id == proposal.created_by:
            _deny_approval(principal, proposal, "four-eyes rule: the proposer cannot approve its own proposal")
        if issued is None:
            _deny_approval(principal, proposal, "approval was never issued by the approval service (fabricated or copied "
                                                "approval objects are refused)")
        h = proposal.content_hash()
        key = f"{proposal.proposal_id}:{h}"
        with _exec_lock:
            path = _state_file()
            if path.exists():
                for line in path.read_text(encoding="utf-8").splitlines():
                    if line.strip():
                        rec = json.loads(line)
                        if rec.get("idempotency_key") == key:
                            return {**rec, "duplicate": True}
            rec = {"idempotency_key": key, "work_order_id": f"WO-{hashlib.sha256(key.encode()).hexdigest()[:8].upper()}",
                   "proposal_id": proposal.proposal_id, "proposal_hash": h, "station_id": proposal.station_id,
                   "action": proposal.action, "status": "scheduled", "approved_by": approval.approver_id,
                   "executed_by": principal.id, "executed_at": world.reference_now().isoformat(), "simulated": True}
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(rec) + "\n")
        audit.record(AuditEvent(actor_id=principal.id, actor_kind=principal.kind, action="workorder.executed",
                                resource=f"workorder/{rec['work_order_id']}", decision="allow",
                                reason=f"approved by {approval.approver_id}", trace_id=current_trace_id(),
                                detail={"proposal_id": proposal.proposal_id, "action": proposal.action}))
        return {**rec, "duplicate": False}

    return _run(tool, principal, "workorder.execute", faults, body, station_id=proposal.station_id)


def make_approval(approver: Principal, proposal: WorkOrderProposal, decision: str = "approve", comment: str = "") -> Approval:
    """An Approval bound to the proposal's current content hash, given by `approver` (an AUTHENTICATED principal).

    When the approver may approve this proposal (authz `workorder.approve` at the station's site, four-eyes rule), the
    approval is ISSUED through `pg_common.approvals.issue_approval` (recorded and audited) and `execute_work_order` will
    accept it. Otherwise an un-issued Approval is returned, so callers and labs can watch the gate refuse it; it can
    never execute a work order. Use `approvals.issue_approval` directly when a refusal should raise PermissionError."""
    ok, _why = authz.is_allowed(approver, "workorder.approve", world.station_site(proposal.station_id))
    if ok and approver.id != proposal.created_by:
        return approvals.issue_approval(approver, proposal, decision, comment)
    return Approval(proposal_id=proposal.proposal_id, proposal_hash=proposal.content_hash(), approver_id=approver.id,
                    approver_roles=list(approver.roles), decision=decision, comment=comment)  # type: ignore[arg-type]


def proposal_from_result(res: ToolResult) -> WorkOrderProposal:
    """Turn a successful propose_work_order ToolResult back into a WorkOrderProposal."""
    d = dict(res.data)
    d.pop("content_hash", None)
    return WorkOrderProposal.model_validate(d)


TOOLS: dict[str, Callable[..., ToolResult]] = {
    "get_inspection_history": get_inspection_history,
    "get_maintenance_log": get_maintenance_log,
    "get_station_telemetry": get_station_telemetry,
    "false_reject_summary": false_reject_summary,
    "propose_work_order": propose_work_order,
    "execute_work_order": execute_work_order,
}
