"""Run a Skill with RUNTIME enforcement. A Skill's instructions (SKILL.md) never replace authorisation:

  * the caller must hold one of the skill's `required_role` values (checked in code, audited);
  * the skill can only call tools on its `allowed_tools` list, AND each tool still checks the caller's own permissions
    (pg_common.authz) - the skill never runs with more rights than the person or agent who invoked it;
  * input and output are validated against the skill's JSON schemas;
  * the output must not recommend actions, every number in `summary_text` must match the tool fact it names, and no
    restricted-document text may reach a caller without rights;
  * every invocation is traced (span "skill.invoke") and measured: success/failure, evidence quality, tokens, cost, latency.
"""
from __future__ import annotations

import statistics
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Optional, Union

from pg_common import audit
from pg_common.schemas import AuditEvent, Budget, Principal, Role, ToolResult
from pg_common.tracing import current_trace_id, span

from ..guardrails import output as out_guard
from ..guardrails.policy import PolicyEngine
from .loader import SkillPackage
from .registry import APPROVED, SkillRegistry

# Illustrative price for the cost column (USD per 1,000 tokens). The StubLLM costs nothing; set a real price per deployment.
DEFAULT_PRICE_PER_1K_TOKENS = 0.0


@dataclass
class SkillInvocation:
    skill: str
    version: str
    principal: str
    status: str                       # ok | denied | not_approved | approval_required | invalid_input | invalid_output | blocked | failed
    output: Optional[dict] = None
    errors: list[str] = field(default_factory=list)
    denied_tools: list[str] = field(default_factory=list)
    tool_calls: int = 0
    latency_ms: float = 0.0
    tokens: int = 0
    cost_usd: float = 0.0
    evidence_quality: dict = field(default_factory=dict)
    trace_id: Optional[str] = None

    @property
    def ok(self) -> bool:
        return self.status == "ok"


class ToolGate:
    """What a skill's code receives instead of the tools. Every call goes through the PolicyEngine."""

    def __init__(self, engine: PolicyEngine) -> None:
        self.engine = engine
        self.tokens = 0

    def call(self, tool: str, **args: Any) -> ToolResult:
        res = self.engine.call(tool, retry=True, **args)
        if res.ok and tool == "ask_knowledge" and isinstance(res.data, dict):
            u = res.data.get("usage") or {}
            self.tokens += int(u.get("prompt_tokens", 0) or 0) + int(u.get("completion_tokens", 0) or 0)
        return res


def evidence_quality(output: Optional[dict]) -> dict:
    if not output:
        return {"facts": 0, "sourced_share": 0.0, "criterion_cited": False, "gaps": 0, "score": 0.0}
    facts = output.get("facts") or []
    sourced = sum(1 for f in facts if f.get("source") and f.get("ref"))
    share = round(sourced / len(facts), 3) if facts else 0.0
    cited = bool(output.get("criterion"))
    score = round(0.6 * share + 0.4 * (1.0 if cited else 0.0), 3)
    return {"facts": len(facts), "sourced_share": share, "criterion_cited": cited, "gaps": len(output.get("gaps") or []),
            "score": score}


class SkillRunner:
    def __init__(self, registry: Optional[SkillRegistry] = None, *, require_approved: bool = True, knowledge: Any = None,
                 price_per_1k_tokens: float = DEFAULT_PRICE_PER_1K_TOKENS) -> None:
        self.registry = registry
        self.require_approved = require_approved and registry is not None
        self.knowledge = knowledge
        self.price = price_per_1k_tokens
        self.history: list[SkillInvocation] = []

    def _deny(self, principal: Optional[Principal], pkg: SkillPackage, reason: str) -> None:
        audit.record(AuditEvent(actor_id=principal.id if principal else "anonymous",
                                actor_kind=principal.kind if principal else "user", action="skill.invoke",
                                resource=f"skill/{pkg.name}/{pkg.version}", decision="deny", reason=reason,
                                trace_id=current_trace_id()))

    def invoke(self, pkg: SkillPackage, principal: Optional[Principal], inputs: dict, *,
               approver: Optional[Principal] = None, context: Optional[dict] = None) -> SkillInvocation:
        t0 = time.perf_counter()
        with span("skill.invoke", skill=pkg.name, version=pkg.version,
                  principal=principal.id if principal else "anonymous") as sp:
            inv = self._invoke(pkg, principal, inputs, approver, context or {})
            inv.latency_ms = round((time.perf_counter() - t0) * 1000, 3)
            inv.trace_id = current_trace_id()
            max_ms = pkg.limits.get("max_latency_ms")
            if inv.ok and max_ms and inv.latency_ms > max_ms:
                inv.errors.append(f"latency {inv.latency_ms} ms above the skill limit {max_ms} ms")
            for k, v in (("status", inv.status), ("tool_calls", inv.tool_calls), ("tokens", inv.tokens),
                         ("latency_ms", inv.latency_ms), ("evidence_score", inv.evidence_quality.get("score", 0.0)),
                         ("denied_tools", inv.denied_tools)):
                sp.set_attribute(f"skill.{k}", v if not isinstance(v, list) else ",".join(v))
        self.history.append(inv)
        return inv

    def _invoke(self, pkg: SkillPackage, principal: Optional[Principal], inputs: dict, approver: Optional[Principal],
                context: dict) -> SkillInvocation:
        pid = principal.id if principal else "anonymous"
        inv = SkillInvocation(skill=pkg.name, version=pkg.version, principal=pid, status="failed")
        if self.require_approved and self.registry.status(pkg.name, pkg.version) != APPROVED:  # type: ignore[union-attr]
            inv.status, inv.errors = "not_approved", [f"{pkg.name} {pkg.version} is not an approved version"]
            self._deny(principal, pkg, inv.errors[0])
            return inv
        roles = set(principal.roles) if principal else set()
        if principal is not None and principal.kind == "agent":
            roles = {Role.AGENT}
        if not roles & set(pkg.required_roles):
            inv.status = "denied"
            inv.errors = [f"{pid} has none of the roles {[r.value for r in pkg.required_roles]} this skill requires"]
            self._deny(principal, pkg, inv.errors[0])
            return inv
        if pkg.approval_required:
            approver_roles = {Role(r) for r in pkg.meta.get("approver_roles", ["quality_engineer"])}
            if approver is None or approver.id == pid or not (set(approver.roles) & approver_roles):
                inv.status, inv.errors = "approval_required", ["this skill needs a named approver (four-eyes)"]
                self._deny(principal, pkg, inv.errors[0])
                return inv
        errs = out_guard.schema_errors(inputs, pkg.input_schema)
        if errs:
            inv.status, inv.errors = "invalid_input", errs
            return inv
        engine = PolicyEngine(principal, allowed_tools=set(pkg.allowed_tools),   # type: ignore[arg-type]
                              budget=Budget(max_tool_calls=int(pkg.limits.get("max_tool_calls", 8))),
                              knowledge=self.knowledge)
        gate = ToolGate(engine)
        try:
            result = pkg.entrypoint()(dict(inputs), gate, pkg.settings,
                                      {"skill": pkg.name, "version": pkg.version, "principal": principal, **context})
        except Exception as e:  # skill code bug -> failed, never a partial "ok"
            inv.status, inv.errors = "failed", [f"{type(e).__name__}: {e}"]
            inv.tool_calls = engine.executed_calls
            return inv
        inv.tool_calls, inv.tokens = engine.executed_calls, gate.tokens
        inv.cost_usd = round(inv.tokens / 1000 * self.price, 6)
        inv.denied_tools = sorted({d.tool for d in engine.denials if d.rule in ("tool_not_allowed",)})
        if inv.denied_tools:
            inv.status = "blocked"
            inv.errors = [f"skill tried tools outside its allowed_tools: {inv.denied_tools} (blocked at runtime)"]
            self._deny(principal, pkg, inv.errors[0])
            return inv
        errs = out_guard.schema_errors(result, pkg.output_schema)
        text = (result or {}).get("summary_text", "") if isinstance(result, dict) else ""
        acts = out_guard.action_language(text)
        if acts:
            errs.append(f"summary recommends actions: {acts}")
        if isinstance(result, dict) and "figures" in result:
            nc = out_guard.check_number_grounding(text, result.get("figures") or [])
            errs += [f"number check: {p}" for p in nc.problems]
        import json as _json

        leaked = out_guard.restricted_text_found(_json.dumps(result, default=str), principal)
        if leaked:
            errs.append(f"output contains text of restricted documents {leaked}")
        if errs:
            inv.status, inv.errors, inv.output = "invalid_output", errs, None
            self._deny(principal, pkg, "output rejected: " + "; ".join(errs)[:300])
            return inv
        inv.status, inv.output = "ok", result
        inv.evidence_quality = evidence_quality(result)
        return inv


def metrics(invocations: list[SkillInvocation]) -> dict:
    """Monitoring view: invocation success/failure, evidence quality, cost and latency."""
    n = len(invocations)
    if not n:
        return {"invocations": 0}
    lat = sorted(i.latency_ms for i in invocations)
    by_status: dict[str, int] = {}
    for i in invocations:
        by_status[i.status] = by_status.get(i.status, 0) + 1
    oks = [i for i in invocations if i.ok]
    return {
        "invocations": n, "success_rate": round(len(oks) / n, 3), "by_status": by_status,
        "latency_ms_median": round(statistics.median(lat), 3), "latency_ms_max": round(lat[-1], 3),
        "tokens_total": sum(i.tokens for i in invocations), "cost_usd_total": round(sum(i.cost_usd for i in invocations), 6),
        "tool_calls_total": sum(i.tool_calls for i in invocations),
        "evidence_score_mean": round(statistics.mean(i.evidence_quality.get("score", 0.0) for i in oks), 3) if oks else 0.0,
    }


def as_dict(inv: SkillInvocation) -> dict:
    return asdict(inv)


SkillRef = Union[SkillPackage, str]
