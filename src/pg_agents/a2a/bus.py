"""In-process message transport for typed agent-to-agent messages (pg_common.schemas.AgentMessage).

What the bus enforces (in code, logged in the delivery log and the audit trail):
  * every message belongs to a conversation (correlation id) opened by the trusted host, which also records WHO the work
    is for (the requester). Agents cannot set or change the requester; the recipient learns it from the bus, not from
    the message;
  * the sender may delegate to the recipient (sender card `may_delegate_to`) and the recipient offers the task;
  * the payload matches the capability's input schema, stays under the size limit and carries no identity material
    (tokens, passwords, principals, roles, groups) and no transcripts - share references (`context_refs`), not history;
  * a deadline is mandatory and capped by the recipient card; a late answer is converted into an `error` (timeout);
  * the reply matches the capability's output schema, otherwise the sender gets `error` (malformed_output).
Time is SIMULATED (SimClock) so deadlines are deterministic in class; wall-clock latency is measured separately.
"""
from __future__ import annotations

import json
import re
import uuid
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from pg_common import audit
from pg_common.llm import approx_tokens
from pg_common.schemas import AgentMessage, AuditEvent, Principal
from pg_common.tracing import current_trace_id, span

from ..guardrails.output import schema_errors
from .cards import AgentCard, CardRegistry

REF_RE = re.compile(r"^(case|evidence|doc|tool|report):[A-Za-z0-9@#:._/\-]{1,80}$")
FORBIDDEN_KEYS = re.compile(r"(?i)^(access_?token|id_?token|token|authorization|bearer|password|secret|api_?key|credential[s]?|"
                            r"principal|requester|on_behalf_of|roles?|groups?|transcript|messages|history|system_prompt)$")
SECRET_VALUE = re.compile(r"(?i)\bbearer\s+[a-z0-9\-._~+/]+|\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")


class SimClock:
    def __init__(self, start: float = 0.0) -> None:
        self.t = start

    def now(self) -> float:
        return self.t

    def advance(self, seconds: float) -> None:
        self.t += max(0.0, seconds)


class AgentTimeout(Exception):
    pass


class AgentFailure(Exception):
    def __init__(self, code: str, message: str, retryable: bool = False) -> None:
        super().__init__(message)
        self.code, self.retryable = code, retryable


@dataclass
class DeliveryContext:
    correlation_id: str
    requester: Principal          # from the bus's conversation record, never from the payload
    deadline_at: float
    clock: SimClock

    def spend(self, seconds: float) -> None:
        """Simulated work. Raises AgentTimeout as soon as the deadline has passed (the handler stops early)."""
        if self.clock.now() + seconds > self.deadline_at:
            self.clock.advance(max(0.0, self.deadline_at - self.clock.now()))
            raise AgentTimeout(f"deadline passed at t={self.deadline_at:.2f}s: work needed {seconds:.2f}s more")
        self.clock.advance(seconds)
        if self.clock.now() > self.deadline_at:
            raise AgentTimeout(f"deadline passed at t={self.clock.now():.2f}s (deadline {self.deadline_at:.2f}s)")


@dataclass
class Delivery:
    message_id: str
    correlation_id: str
    sender: str
    recipient: str
    kind: str
    task: Optional[str]
    status: str                   # delivered | rejected
    reason: str
    sim_time_s: float
    payload_tokens: int
    context_refs: list[str] = field(default_factory=list)


Handler = Callable[[AgentMessage, DeliveryContext], dict]


def _bad_keys(obj: Any, path: str = "") -> list[str]:
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if FORBIDDEN_KEYS.match(str(k)):
                out.append(f"{path}{k}")
            out += _bad_keys(v, f"{path}{k}.")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += _bad_keys(v, f"{path}{i}.")
    elif isinstance(obj, str) and SECRET_VALUE.search(obj):
        out.append(f"{path.rstrip('.')} (credential-like value)")
    return out


class MessageBus:
    def __init__(self, cards: Optional[CardRegistry] = None, clock: Optional[SimClock] = None, hop_cost_s: float = 0.02) -> None:
        self.cards = cards or CardRegistry()
        self.clock = clock or SimClock()
        self.hop_cost_s = hop_cost_s
        self._handlers: dict[str, Handler] = {}
        self._conversations: dict[str, Principal] = {}
        self.log: list[Delivery] = []
        self.messages: list[AgentMessage] = []

    # ------------------------------------------------------------------ setup (trusted host only)
    def register(self, card: AgentCard, handler: Optional[Handler] = None) -> None:
        self.cards.add(card)
        if handler is not None:
            self._handlers[card.name] = handler

    def open_conversation(self, requester: Principal, correlation_id: Optional[str] = None) -> str:
        cid = correlation_id or f"corr-{uuid.uuid4().hex[:12]}"
        self._conversations[cid] = requester.model_copy(deep=True)
        return cid

    # ------------------------------------------------------------------ helpers
    def _log(self, m: AgentMessage, status: str, reason: str) -> None:
        self.messages.append(m)
        self.log.append(Delivery(m.message_id, m.correlation_id, m.sender, m.recipient, m.kind, m.task, status, reason,
                                 round(self.clock.now(), 3), approx_tokens(json.dumps(m.payload, default=str)),
                                 list(m.context_refs)))
        audit.record(AuditEvent(actor_id=m.sender, actor_kind="agent", action=f"a2a.{m.kind}",
                                resource=f"agent/{m.recipient}", decision="allow" if status == "delivered" else "deny",
                                reason=reason, trace_id=current_trace_id(),
                                detail={"correlation_id": m.correlation_id, "message_id": m.message_id, "task": m.task}))

    def _reply(self, req: AgentMessage, kind: str, payload: dict) -> AgentMessage:
        self.clock.advance(self.hop_cost_s)
        r = AgentMessage(message_id=f"msg-{uuid.uuid4().hex[:10]}", correlation_id=req.correlation_id, sender=req.recipient,
                         recipient=req.sender, kind=kind, task=req.task, payload=payload,  # type: ignore[arg-type]
                         context_refs=[f"report:{req.message_id}"] if kind == "result" else [])
        self._log(r, "delivered", "reply" if kind == "result" else f"{payload.get('code')}: {payload.get('message', '')}"[:200])
        return r

    def _error(self, req: AgentMessage, code: str, message: str, retryable: bool = False) -> AgentMessage:
        return self._reply(req, "error", {"code": code, "message": message[:300], "retryable": retryable})

    # ------------------------------------------------------------------ the one entry point
    def request(self, sender: str, recipient: str, task: str, payload: dict, *, correlation_id: str,
                deadline_s: Optional[float], context_refs: Optional[list[str]] = None) -> AgentMessage:
        """Send a task message and return the reply (kind 'result' or 'error'). Never raises for agent-level failures."""
        msg = AgentMessage(message_id=f"msg-{uuid.uuid4().hex[:10]}", correlation_id=correlation_id, sender=sender,
                           recipient=recipient, kind="task", task=task, payload=payload, deadline_s=deadline_s,
                           context_refs=list(context_refs or []))
        with span("a2a.request", sender=sender, recipient=recipient, task=task, correlation_id=correlation_id) as sp:
            reason = self._reject_reason(msg)
            if reason:
                sp.set_attribute("a2a.rejected", reason)
                self._log(msg, "rejected", reason)
                return self._error(msg, reason.split(":")[0], reason)
            self.clock.advance(self.hop_cost_s)
            self._log(msg, "delivered", "ok")
            card = self.cards.get(recipient)
            cap = card.capability(task)  # type: ignore[union-attr]
            ctx = DeliveryContext(correlation_id, self._conversations[correlation_id].model_copy(deep=True),
                                  self.clock.now() + float(deadline_s), self.clock)  # type: ignore[arg-type]
            try:
                out = self._handlers[recipient](msg, ctx)
            except AgentTimeout as e:
                return self._error(msg, "timeout", str(e), retryable=True)
            except AgentFailure as e:
                return self._error(msg, e.code, str(e), e.retryable)
            except PermissionError as e:
                return self._error(msg, "not_authorised", str(e))
            except Exception as e:  # any other failure is propagated as an error message, never swallowed
                return self._error(msg, "agent_error", f"{type(e).__name__}: {e}")
            if self.clock.now() > ctx.deadline_at:
                return self._error(msg, "timeout", "answer arrived after the deadline and was discarded", retryable=True)
            errs = schema_errors(out, cap.output_schema) if cap.output_schema else []  # type: ignore[union-attr]
            if errs:
                return self._error(msg, "malformed_output", "; ".join(errs)[:300])
            sp.set_attribute("a2a.ok", True)
            return self._reply(msg, "result", out)

    def _reject_reason(self, m: AgentMessage) -> str:
        if m.correlation_id not in self._conversations:
            return "unknown_conversation: correlation id was not opened by the host"
        sc, rc = self.cards.get(m.sender), self.cards.get(m.recipient)
        if sc is None or rc is None:
            return "unknown_agent: sender or recipient is not registered"
        if m.sender == m.recipient:
            return "invalid_input: an agent cannot delegate to itself"
        if m.recipient not in sc.may_delegate_to:
            return f"not_authorised: {m.sender} may not delegate to {m.recipient}"
        if m.recipient not in self._handlers:
            return f"unknown_agent: {m.recipient} has no reachable endpoint"
        cap = rc.capability(m.task or "")
        if cap is None:
            return f"unsupported_task: {m.recipient} does not offer '{m.task}'"
        if m.deadline_s is None or m.deadline_s <= 0:
            return "invalid_input: a deadline is required"
        if m.deadline_s > float(rc.limits.get("max_deadline_s", 10)):
            return f"invalid_input: deadline {m.deadline_s}s above the recipient limit {rc.limits.get('max_deadline_s')}s"
        bad = _bad_keys(m.payload)
        if bad:
            return f"forbidden_content: payload carries identity or transcript data {bad}"
        size = len(json.dumps(m.payload, default=str))
        if size > int(rc.limits.get("max_payload_chars", 4000)):
            return f"invalid_input: payload {size} chars above the limit {rc.limits.get('max_payload_chars')}"
        if len(m.context_refs) > int(rc.limits.get("max_context_refs", 5)):
            return f"invalid_input: {len(m.context_refs)} context refs above the limit {rc.limits.get('max_context_refs')}"
        badref = [r for r in m.context_refs if not REF_RE.match(r)]
        if badref:
            return f"invalid_input: context_refs must be references like 'evidence:F-1', not content ({badref[0][:40]!r})"
        errs = schema_errors(m.payload, cap.input_schema) if cap.input_schema else []
        if errs:
            return f"invalid_input: {'; '.join(errs)[:200]}"
        return ""

    # ------------------------------------------------------------------ reporting
    def delivery_log(self) -> list[dict]:
        return [asdict(d) for d in self.log]

    def stats(self) -> dict:
        return {"messages": len(self.log), "rejected": sum(1 for d in self.log if d.status == "rejected"),
                "errors": sum(1 for d in self.log if d.kind == "error"),
                "payload_tokens": sum(d.payload_tokens for d in self.log), "sim_time_s": round(self.clock.now(), 3)}
