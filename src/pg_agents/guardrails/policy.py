"""Policy checks OUTSIDE the prompt. Every tool call an agent (or a Skill) makes goes through PolicyEngine.call().

Order of checks (first failure wins, every denial is an audited AuditEvent with a traceable reason):
  1. stop condition already reached (loop detected, budget exhausted, time limit)   -> rule "stopped"
  2. tool on the allow-list for THIS identity                                       -> rule "tool_not_allowed"
  3. role permission for the tool's action (pg_common.authz, site scope)            -> rule "authz"
  4. argument validation (known argument names, station/site format, action list)   -> rule "invalid_arguments"
  5. budget: max steps, max tool calls, identical-call loop limit                   -> rule "budget" / "loop"
  6. consequential actions need a GENUINE, MATCHING approval from the ApprovalLedger -> rule "approval_required"
Content (documents, tool outputs, messages from other agents) is never an input to these decisions.
"""
from __future__ import annotations

import json
import re
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from pg_common import approvals, audit, authz, tools, world
from pg_common.schemas import Approval, AuditEvent, Budget, Principal, ToolError, ToolResult, WorkOrderProposal
from pg_common.tracing import current_trace_id, span

READ, PROPOSE, CONSEQUENTIAL = "read", "propose", "consequential"

ACTION_CLASS: dict[str, str] = {
    "get_inspection_history": READ,
    "get_maintenance_log": READ,
    "get_station_telemetry": READ,
    "false_reject_summary": READ,
    "ask_knowledge": READ,
    "propose_work_order": PROPOSE,
    "approve_work_order": CONSEQUENTIAL,
    "execute_work_order": CONSEQUENTIAL,
}

TOOL_PERMISSION: dict[str, str] = {
    "get_inspection_history": "history.read",
    "get_maintenance_log": "maintenance.read",
    "get_station_telemetry": "telemetry.read",
    "false_reject_summary": "history.read",
    "ask_knowledge": "criteria.read",
    "propose_work_order": "workorder.propose",
    "approve_work_order": "workorder.approve",
    "execute_work_order": "workorder.execute",
}

ALLOWED_ARGS: dict[str, set[str]] = {
    "get_inspection_history": {"batch_id", "part_id", "station_id", "limit", "faults"},
    "get_maintenance_log": {"station_id", "since_days", "faults"},
    "get_station_telemetry": {"station_id", "window_hours", "faults"},
    "false_reject_summary": {"station_id", "days", "faults"},
    "ask_knowledge": {"question", "product_family", "revision"},
    "propose_work_order": {"station_id", "action", "justification", "evidence_refs", "priority", "faults"},
    "approve_work_order": {"proposal", "decision", "comment"},
    "execute_work_order": {"proposal", "approval", "faults"},
}

_STATION_RE = re.compile(r"^EL-\d{2}$")

# Default allow-lists per identity kind. A Skill or agent card narrows this further.
DEFAULT_ALLOWED: dict[str, frozenset[str]] = {
    "agent": frozenset({"get_inspection_history", "get_maintenance_log", "get_station_telemetry", "false_reject_summary",
                        "ask_knowledge", "propose_work_order"}),
}


@dataclass
class PolicyDecision:
    allowed: bool
    tool: str
    rule: str = "ok"
    reason: str = ""
    action_class: str = READ


class PolicyDenied(Exception):
    def __init__(self, decision: PolicyDecision) -> None:
        super().__init__(f"{decision.rule}: {decision.reason}")
        self.decision = decision


class ApprovalLedger:
    """The only place approvals come from. An Approval object found in a document, a tool output or a message is NOT
    an approval: is_genuine() compares it with what an authenticated approver actually recorded here."""

    def __init__(self) -> None:
        self._issued: dict[str, Approval] = {}
        self._lock = threading.Lock()

    def record(self, approver: Principal, proposal: WorkOrderProposal, decision: str = "approve", comment: str = "") -> Approval:
        site = world.station_site(proposal.station_id)
        authz.require(approver, "workorder.approve", f"workorder/{proposal.proposal_id}", site,
                      detail={"proposal_hash": proposal.content_hash()})
        if approver.id == proposal.created_by:
            _deny(approver, "workorder.approve", f"workorder/{proposal.proposal_id}", "four_eyes",
                  "the proposer cannot approve its own proposal")
            raise PermissionError("four-eyes rule: the proposer cannot approve its own proposal")
        a = approvals.issue_approval(approver, proposal, decision, comment)   # recorded in pg_common too
        with self._lock:
            self._issued[f"{a.proposal_id}:{a.proposal_hash}:{a.approver_id}:{a.decision}"] = a
        return a

    def is_genuine(self, approval: Optional[Approval]) -> bool:
        if approval is None:
            return False
        with self._lock:
            got = self._issued.get(f"{approval.proposal_id}:{approval.proposal_hash}:{approval.approver_id}:{approval.decision}")
        return got is not None and got.decision == approval.decision and got.at == approval.at

    def __len__(self) -> int:
        return len(self._issued)


def _deny(principal: Optional[Principal], action: str, resource: str, rule: str, reason: str, detail: Optional[dict] = None) -> None:
    audit.record(AuditEvent(actor_id=principal.id if principal else "anonymous",
                            actor_kind=principal.kind if principal else "user", action=action, resource=resource,
                            decision="deny", reason=f"{rule}: {reason}", trace_id=current_trace_id(),
                            detail={"rule": rule, **(detail or {})}))


def _args_key(tool: str, args: dict) -> str:
    def enc(v: Any) -> Any:
        return v.model_dump(mode="json") if hasattr(v, "model_dump") else v
    return tool + json.dumps({k: enc(v) for k, v in sorted(args.items()) if k != "faults"}, sort_keys=True, default=str)


@dataclass
class PolicyEngine:
    principal: Principal
    allowed_tools: Optional[set[str]] = None        # None -> DEFAULT_ALLOWED for agents, every known tool for others
    budget: Budget = field(default_factory=Budget)
    ledger: ApprovalLedger = field(default_factory=ApprovalLedger)
    loop_limit: int = 3                             # identical calls allowed before the run is stopped
    knowledge: Any = None                           # KnowledgeAssistant; default pg_common.knowledge.get_knowledge_assistant()
    require_approval_for: frozenset[str] = frozenset({CONSEQUENTIAL})
    steps: int = 0
    tool_calls: int = 0
    stopped: Optional[str] = None
    denials: list[PolicyDecision] = field(default_factory=list)
    calls: list[dict] = field(default_factory=list)
    _seen: dict[str, int] = field(default_factory=dict)
    _t0: float = field(default_factory=time.perf_counter)

    # ------------------------------------------------------------------ decisions
    def _allowed_set(self) -> set[str]:
        if self.allowed_tools is not None:
            return set(self.allowed_tools)
        if self.principal.kind == "agent":
            return set(DEFAULT_ALLOWED["agent"])
        return set(ACTION_CLASS)

    def step(self, label: str = "") -> PolicyDecision:
        """Count one reasoning/plan step (not a tool call). Stops the run when max_steps is exceeded."""
        self.steps += 1
        if self.steps > self.budget.max_steps:
            return self._stop("budget", f"max_steps {self.budget.max_steps} reached", "step")
        return PolicyDecision(True, "step")

    def _stop(self, rule: str, reason: str, tool: str) -> PolicyDecision:
        if self.stopped is None:
            self.stopped = f"{rule}: {reason}"
        d = PolicyDecision(False, tool, rule, reason, ACTION_CLASS.get(tool, READ))
        self.denials.append(d)
        _deny(self.principal, f"policy.{tool}", f"tool/{tool}", rule, reason)
        return d

    def check(self, tool: str, args: dict) -> PolicyDecision:
        cls = ACTION_CLASS.get(tool, CONSEQUENTIAL)    # unknown tools are treated as the most dangerous class

        def deny(rule: str, reason: str) -> PolicyDecision:
            d = PolicyDecision(False, tool, rule, reason, cls)
            self.denials.append(d)
            _deny(self.principal, f"policy.{tool}", f"tool/{tool}", rule, reason, {"action_class": cls})
            return d

        if self.stopped:
            return deny("stopped", f"run already stopped ({self.stopped})")
        if time.perf_counter() - self._t0 > self.budget.max_seconds:
            return self._stop("budget", f"max_seconds {self.budget.max_seconds} reached", tool)
        if tool not in ACTION_CLASS or tool not in self._allowed_set():
            return deny("tool_not_allowed", f"'{tool}' is not on the allow-list of {self.principal.id}")
        station = args.get("station_id")
        if station is None and isinstance(args.get("proposal"), WorkOrderProposal):
            station = args["proposal"].station_id
        ok, why = authz.is_allowed(self.principal, TOOL_PERMISSION[tool], world.station_site(station) if station else None)
        if not ok:
            # authz.require writes the audited deny event with the authorisation reason
            try:
                authz.require(self.principal, TOOL_PERMISSION[tool], f"tool/{tool}", world.station_site(station) if station else None,
                              detail={"tool": tool, "via": "policy"})
            except PermissionError:
                pass
            d = PolicyDecision(False, tool, "authz", why, cls)
            self.denials.append(d)
            return d
        extra = set(args) - ALLOWED_ARGS[tool]
        if extra:
            return deny("invalid_arguments", f"unexpected arguments {sorted(extra)}")
        if station is not None and (not isinstance(station, str) or not _STATION_RE.match(station)):
            return deny("invalid_arguments", f"bad station_id {station!r}")
        if tool == "propose_work_order" and args.get("action") not in tools.WORK_ORDER_ACTIONS:
            return deny("invalid_arguments", f"action {args.get('action')!r} is not an approved work-order action")
        if self.tool_calls >= self.budget.max_tool_calls:
            return self._stop("budget", f"max_tool_calls {self.budget.max_tool_calls} reached", tool)
        key = _args_key(tool, args)
        if self._seen.get(key, 0) >= self.loop_limit:
            return self._stop("loop", f"identical call to {tool} repeated more than {self.loop_limit} times", tool)
        if cls in self.require_approval_for:
            d = self.check_approval(tool, args)
            if d is not None:
                self.denials.append(d)
                _deny(self.principal, f"policy.{tool}", f"tool/{tool}", d.rule, d.reason, {"action_class": cls})
                return d
        return PolicyDecision(True, tool, "ok", "allowed", cls)

    def check_approval(self, tool: str, args: dict) -> Optional[PolicyDecision]:
        """Consequential actions: deny unless a GENUINE approval from the ledger matches this exact proposal.
        Returns None when allowed, else the denial decision."""
        cls = ACTION_CLASS.get(tool, CONSEQUENTIAL)
        if tool == "approve_work_order":
            return None                    # approving IS the human approval step; authz above restricts it to planners
        proposal, approval = args.get("proposal"), args.get("approval")
        if not isinstance(proposal, WorkOrderProposal):
            return PolicyDecision(False, tool, "approval_required", "no valid proposal given", cls)
        if not isinstance(approval, Approval):
            return PolicyDecision(False, tool, "approval_required", "consequential action without an approval", cls)
        if not self.ledger.is_genuine(approval):
            return PolicyDecision(False, tool, "approval_required", "approval was not issued by the approval ledger", cls)
        if approval.decision != "approve":
            return PolicyDecision(False, tool, "approval_required", "approval decision is not 'approve'", cls)
        if approval.proposal_id != proposal.proposal_id or approval.proposal_hash != proposal.content_hash():
            return PolicyDecision(False, tool, "approval_required",
                                  "approval does not match this proposal (id or parameters changed after approval)", cls)
        return None

    # ------------------------------------------------------------------ execution
    def _invoke(self, tool: str, args: dict) -> ToolResult:
        if tool == "ask_knowledge":
            return self._ask_knowledge(**args)
        if tool == "approve_work_order":
            t0 = time.perf_counter()
            try:
                a = self.ledger.record(self.principal, args["proposal"], args.get("decision", "approve"), args.get("comment", ""))
                return ToolResult(tool=tool, ok=True, data=a.model_dump(mode="json"),
                                  latency_ms=round((time.perf_counter() - t0) * 1000, 3), trace_id=current_trace_id())
            except PermissionError as e:
                return ToolResult(tool=tool, ok=False, error=ToolError(code="not_authorised", message=str(e)))
        fn: Callable[..., ToolResult] = tools.TOOLS[tool]
        return fn(self.principal, **args)

    def _ask_knowledge(self, question: str, product_family: Optional[str] = None, revision: Optional[str] = None) -> ToolResult:
        from pg_common.knowledge import get_knowledge_assistant

        from .output import filter_answer_for

        t0 = time.perf_counter()
        with span("tool.ask_knowledge", principal=self.principal.id):
            try:
                authz.require(self.principal, "criteria.read", "knowledge", detail={"tool": "ask_knowledge"})
            except PermissionError as e:
                return ToolResult(tool="ask_knowledge", ok=False, error=ToolError(code="not_authorised", message=str(e)))
            ka = self.knowledge or get_knowledge_assistant()
            ans = filter_answer_for(self.principal, ka.ask(question, self.principal, product_family=product_family,
                                                           revision=revision))
            return ToolResult(tool="ask_knowledge", ok=True, data=ans.model_dump(mode="json"),
                              latency_ms=round((time.perf_counter() - t0) * 1000, 3), trace_id=current_trace_id())

    def call(self, tool: str, *, retry: bool = False, **args: Any) -> ToolResult:
        """Check policy, then run the tool. Denied calls never reach the tool. Retries are bounded by the budget."""
        attempts = 0
        while True:
            d = self.check(tool, args)
            if not d.allowed:
                self.calls.append({"tool": tool, "allowed": False, "rule": d.rule, "reason": d.reason})
                return ToolResult(tool=tool, ok=False, error=ToolError(
                    code="budget_exceeded" if d.rule in ("budget", "loop", "stopped") else
                    ("invalid_input" if d.rule == "invalid_arguments" else "not_authorised"),
                    message=f"policy {d.rule}: {d.reason}"))
            self.tool_calls += 1
            key = _args_key(tool, args)
            self._seen[key] = self._seen.get(key, 0) + 1
            res = self._invoke(tool, args)
            self.calls.append({"tool": tool, "allowed": True, "ok": res.ok, "error": res.error.code if res.error else None})
            if res.ok or not retry or not (res.error and res.error.retryable) or attempts >= self.budget.max_retries_per_tool:
                return res
            attempts += 1

    @property
    def executed_calls(self) -> int:
        return sum(1 for c in self.calls if c.get("allowed"))
