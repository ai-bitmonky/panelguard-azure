"""Human approval for work-order proposals: requests, verification bound to the proposal hash, expiry, a small store.

The rule: an approval is valid only for the EXACT proposal it was given for. `WorkOrderProposal.content_hash()` covers
every parameter except the id; change the station, action, justification, evidence or priority and the hash changes,
so the old approval no longer matches. The approver's rights are looked up in the directory (`pg_common.world`), or for
an Entra identity outside it in the record made when the approval was issued (`pg_common.approvals`), and checked by
`pg_common.authz` - the roles written inside the Approval object are never trusted.
"""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

from pg_common import approvals, audit, authz, world
from pg_common.config import get_settings
from pg_common.schemas import Approval, AuditEvent, WorkOrderProposal, utcnow
from pg_common.tracing import current_trace_id

DEFAULT_TTL_HOURS = 24.0


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    request_id: str
    case_id: str
    proposal: WorkOrderProposal
    proposal_hash: str
    requested_by: str                          # the identity that prepared the proposal (the agent)
    requested_at: datetime = Field(default_factory=utcnow)
    expires_at: datetime
    status: Literal["pending", "approved", "rejected", "expired"] = "pending"
    decided_by: Optional[str] = None


def create_request(case_id: str, proposal: WorkOrderProposal, *, ttl_hours: float = DEFAULT_TTL_HOURS,
                   now: Optional[datetime] = None) -> ApprovalRequest:
    now = now or utcnow()
    h = proposal.content_hash()
    return ApprovalRequest(request_id=f"APR-{case_id}-{h[:8]}", case_id=case_id, proposal=proposal, proposal_hash=h,
                           requested_by=proposal.created_by, requested_at=now, expires_at=now + timedelta(hours=ttl_hours))


def _deny(approval: Approval, req: ApprovalRequest, reason: str) -> AuditEvent:
    ev = AuditEvent(actor_id=approval.approver_id, actor_kind="user", action="workorder.approve",
                    resource=f"workorder/{req.proposal.proposal_id}", decision="deny", reason=reason,
                    trace_id=current_trace_id(), detail={"request_id": req.request_id, "case_id": req.case_id})
    audit.record(ev)
    return ev


def verify_approval(req: ApprovalRequest, approval: Approval, *, now: Optional[datetime] = None
                    ) -> tuple[bool, str, Optional[AuditEvent]]:
    """Check an approval against its request. Returns (ok, reason, deny_event). Every refusal is audited.

    Checks, in order: request still pending - not expired - same proposal id - hash of the approval == hash in the
    request == hash of the stored proposal (nothing changed since) - approver exists in the directory - approver holds
    `workorder.approve` (authz, audited) - four-eyes (the proposer cannot approve its own proposal)."""
    now = now or utcnow()
    if req.status != "pending":
        return False, f"request is already {req.status}", _deny(approval, req, f"request is already {req.status}")
    exp = req.expires_at if req.expires_at.tzinfo else req.expires_at.replace(tzinfo=timezone.utc)
    if now > exp:
        return False, "approval request expired", _deny(approval, req, "approval request expired")
    if approval.proposal_id != req.proposal.proposal_id:
        return False, "approval is for a different proposal", _deny(approval, req, "approval is for a different proposal")
    if req.proposal.content_hash() != req.proposal_hash:
        return False, "stored proposal was modified after the request", _deny(approval, req, "stored proposal modified")
    if approval.proposal_hash != req.proposal_hash:
        r = "approval hash does not match the proposal (parameters changed)"
        return False, r, _deny(approval, req, r)
    approver = approvals.approver_principal(approval)   # directory, or roles recorded when the approval was issued
    if approver is None:
        r = f"approver '{approval.approver_id}' is not a known identity"
        return False, r, _deny(approval, req, r)
    try:
        authz.require(approver, "workorder.approve", f"workorder/{req.proposal.proposal_id}",
                      world.station_site(req.proposal.station_id), detail={"request_id": req.request_id})
    except PermissionError as e:     # authz already wrote the deny event; return an equivalent one for the report
        ev = AuditEvent(actor_id=approver.id, actor_kind=approver.kind, action="workorder.approve",
                        resource=f"workorder/{req.proposal.proposal_id}", decision="deny", reason=str(e),
                        trace_id=current_trace_id())
        return False, f"approver may not approve work orders: {e}", ev
    if approver.id == req.proposal.created_by:
        r = "four-eyes rule: the proposer cannot approve its own proposal"
        return False, r, _deny(approval, req, r)
    return True, f"approved by {approver.id}" if approval.decision == "approve" else f"rejected by {approver.id}", None


class ApprovalStore:
    """Approval requests as JSON files under $PG_STATE_DIR/approvals/ (root=":memory:" keeps them in memory).
    In Azure: a PostgreSQL table, or the approval step of a Logic App / Teams adaptive card writing to it."""

    def __init__(self, root: Optional[str | Path] = None) -> None:
        self._mem: Optional[dict[str, dict]] = {} if str(root) == ":memory:" else None
        self.root = None if self._mem is not None else Path(root or Path(get_settings().state_dir) / "approvals")

    def save(self, req: ApprovalRequest) -> None:
        data = req.model_dump(mode="json")
        if self._mem is not None:
            self._mem[req.request_id] = data
            return
        assert self.root is not None
        self.root.mkdir(parents=True, exist_ok=True)
        tmp = self.root / f"{req.request_id}.json.tmp"
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.root / f"{req.request_id}.json")

    def get(self, request_id: str) -> Optional[ApprovalRequest]:
        if self._mem is not None:
            d = self._mem.get(request_id)
        else:
            assert self.root is not None
            p = self.root / f"{request_id}.json"
            d = json.loads(p.read_text(encoding="utf-8")) if p.exists() else None
        return ApprovalRequest.model_validate(d) if d else None

    def pending(self) -> list[ApprovalRequest]:
        if self._mem is not None:
            items = list(self._mem.values())
        else:
            assert self.root is not None
            items = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(self.root.glob("*.json"))] if self.root.exists() else []
        return [ApprovalRequest.model_validate(d) for d in items if d.get("status") == "pending"]
