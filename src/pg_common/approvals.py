"""Issued approvals: the only source of a work-order approval that `tools.execute_work_order` accepts.

An `Approval` is a plain data object; anything (a model, a document, a tool output, a test) can build one with the right
proposal hash and a real planner's id. So an Approval object proves nothing by itself. An approval counts only if the
approval service ISSUED it here, after checking the approver's right (`workorder.approve`, audited) and the four-eyes rule:

    issue_approval(approver, proposal, decision="approve", comment="") -> Approval   # PermissionError if not allowed
    is_issued(approval) -> bool
    issued_record(approval) -> dict | None

Records go to an append-only JSON Lines file `<PG_STATE_DIR>/approvals.jsonl` (id, proposal id + hash, approver id,
roles and site at issue time, decision, time). In Azure this record belongs in the operational database
(PostgreSQL) with write access only for the approval service's identity; the file is the classroom stand-in. Whoever can
write that store can issue approvals, so protect it like the audit log.

`issue_approval` must only ever be called with an AUTHENTICATED approver (the caller resolved by
`pg_common.entra.resolve_principal` in the investigation API, or a person at the console), never with an identity
named in model output or document text.
"""
from __future__ import annotations

import hashlib
import json
import threading
from pathlib import Path
from typing import Any, Optional

from . import audit, authz, world
from .config import get_settings
from .schemas import Approval, AuditEvent, Principal, WorkOrderProposal

_lock = threading.Lock()


def _store() -> Path:
    p = Path(get_settings().state_dir) / "approvals.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def approval_fingerprint(approval: Approval) -> str:
    """Stable id of one approval: proposal id + hash, approver, decision and the time it was given."""
    d = approval.model_dump(mode="json")
    body = {k: d[k] for k in ("proposal_id", "proposal_hash", "approver_id", "decision", "at")}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


def _trace_id() -> Optional[str]:
    try:
        from .tracing import current_trace_id

        return current_trace_id()
    except Exception:  # pragma: no cover
        return None


def issue_approval(approver: Principal, proposal: WorkOrderProposal, decision: str = "approve",
                   comment: str = "") -> Approval:
    """Check the approver (authz `workorder.approve` at the station's site, audited; four-eyes) and record the approval.
    Raises PermissionError when the approver may not decide this proposal."""
    site = world.station_site(proposal.station_id)
    resource = f"workorder/{proposal.proposal_id}"
    authz.require(approver, "workorder.approve", resource, site, detail={"proposal_hash": proposal.content_hash()})
    if approver.id == proposal.created_by:
        audit.record(AuditEvent(actor_id=approver.id, actor_kind=approver.kind, action="workorder.approve", resource=resource,
                                decision="deny", reason="four-eyes rule: the proposer cannot approve its own proposal",
                                trace_id=_trace_id()))
        raise PermissionError("four-eyes rule: the proposer cannot approve its own proposal")
    a = Approval(proposal_id=proposal.proposal_id, proposal_hash=proposal.content_hash(), approver_id=approver.id,
                 approver_roles=list(approver.roles), decision=decision, comment=comment)  # type: ignore[arg-type]
    fp = approval_fingerprint(a)
    rec = {"approval_id": f"APR-{fp[:16]}", "fingerprint": fp, "proposal_id": a.proposal_id, "proposal_hash": a.proposal_hash,
           "approver_id": approver.id, "approver_kind": approver.kind, "approver_roles": [r.value for r in approver.roles],
           "approver_site": approver.site, "decision": a.decision, "at": a.model_dump(mode="json")["at"]}
    with _lock, _store().open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec) + "\n")
    audit.record(AuditEvent(actor_id=approver.id, actor_kind=approver.kind, action="workorder.approval_issued",
                            resource=resource, decision="allow", reason=f"decision={a.decision}", trace_id=_trace_id(),
                            detail={"approval_id": rec["approval_id"], "proposal_hash": a.proposal_hash}))
    return a


def issued_record(approval: Any) -> Optional[dict]:
    """The issue record of this exact approval, or None if it was never issued (or the object is not an Approval)."""
    try:
        a = approval if isinstance(approval, Approval) else Approval.model_validate(approval)
        fp = approval_fingerprint(a)
    except Exception:
        return None
    p = _store()
    if not p.exists():
        return None
    with _lock:
        lines = p.read_text(encoding="utf-8").splitlines()
    for line in lines:
        if not line.strip():
            continue
        try:
            rec = json.loads(line)
        except ValueError:
            continue
        if rec.get("fingerprint") == fp and rec.get("approver_id") == a.approver_id and rec.get("decision") == a.decision:
            return rec
    return None


def is_issued(approval: Any) -> bool:
    return issued_record(approval) is not None


def approver_principal(approval: Any) -> Optional[Principal]:
    """Who gave this approval: the reference-directory entry when there is one, otherwise (an Entra identity) the
    roles and site that were checked and recorded when the approval was issued. None when neither exists. The roles
    written inside the Approval object itself are never used."""
    try:
        a = approval if isinstance(approval, Approval) else Approval.model_validate(approval)
    except Exception:
        return None
    known = world.principals().get(a.approver_id)
    if known is not None:
        return known
    rec = issued_record(a)
    if rec is None:
        return None
    try:
        return Principal(id=rec["approver_id"], roles=rec.get("approver_roles", []), site=rec.get("approver_site"),
                         kind=rec.get("approver_kind", "user"))
    except Exception:
        return None
