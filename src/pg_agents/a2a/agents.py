"""Two collaborating agents (Day 4 M3) and the shared investigation steps.

InvestigationAgent  owns the case, the operational evidence and the final conclusion. Delegates ONE thing: the criteria
                    question, to the KnowledgeAgent, with a deadline and a reference to the case (not the transcript).
KnowledgeAgent      answers criteria questions from approved documents with citations, using the REQUESTING person's
                    document rights (the requester comes from the bus, not from the message). It cannot call history,
                    maintenance, telemetry or work-order tools. It reports revision conflicts; it never picks a revision
                    that differs from the one in use on the line.

Responsibility rule: evidence belongs to the agent that collected it (ops data -> investigation agent, citations ->
knowledge agent); the final conclusion and escalation belong to the investigation agent; approval and execution of any
work order belong to people (maintenance planner), never to an agent.

Two rules are plain functions so the lab can replace them (`deadline_rule`, `conflict_rule`).
"""
from __future__ import annotations

import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from pg_common import authz
from pg_common.schemas import (
    AgentMessage,
    Answer,
    Budget,
    Citation,
    Evidence,
    Hypothesis,
    InvestigationCase,
    InvestigationReport,
    Principal,
    Role,
    WorkOrderProposal,
)
from pg_common.tracing import current_trace_id, span

from ..guardrails.policy import PolicyEngine
from ..skills.criteria import limits_mm, split_citations
from .bus import AgentFailure, DeliveryContext, MessageBus, SimClock
from .cards import INVESTIGATION_CARD, KNOWLEDGE_CARD

# Simulated costs (seconds of SIMULATED time; parameters of the simulation, not measurements)
TOOL_COST_S = 0.05
KNOWLEDGE_COST_S = 0.30

KNOWLEDGE_PRINCIPAL = Principal(id="agent.knowledge", name="Knowledge agent", roles=[Role.AGENT], groups=["all-employees"],
                                site="PUNE-01", kind="agent")


def default_question(variant: str) -> str:
    return f"What is the crack length limit for rejecting a {variant} cell?"


# ============================================================================ the two replaceable rules
def deadline_rule(reply: AgentMessage, attempt: int, max_attempts: int = 2) -> str:
    """What the delegating agent does with a reply: 'use' | 'retry' | 'escalate'.
    A retryable error (timeout) is retried ONCE with the same deadline; anything else that is not a result escalates."""
    if reply.kind == "result":
        return "use"
    if reply.kind == "error" and reply.payload.get("retryable") and attempt < max_attempts:
        return "retry"
    return "escalate"


def conflict_rule(result: dict) -> Optional[str]:
    """Return an escalation reason when the knowledge result must not be used to conclude, else None.
    Conflicts are escalated to the criteria owner (quality engineer); the agent never chooses between revisions."""
    if result.get("conflicts"):
        return "criteria conflict: " + "; ".join(result["conflicts"])[:300]
    if result.get("abstained") or not result.get("citations"):
        return f"no usable criterion ({result.get('abstain_reason') or 'no citation'})"
    return None


# ============================================================================ knowledge (shared by both styles)
def answer_criteria(engine: PolicyEngine, question: str, product_family: Optional[str], revision_in_use: Optional[str],
                    spend: Callable[[float], None] = lambda s: None) -> dict:
    """Ask the knowledge assistant through the policy engine (requester's rights), keep only effective-revision citations,
    and report a conflict when the revision in use on the line states a different limit than the effective revision."""
    spend(KNOWLEDGE_COST_S)
    r = engine.call("ask_knowledge", question=question, product_family=product_family)
    if not r.ok:
        raise AgentFailure(r.error.code, r.error.message, r.error.retryable)  # type: ignore[union-attr]
    ans = Answer.model_validate(r.data)
    eff, sup = split_citations(ans)
    conflicts = list(ans.conflicts)
    usage = {k: float(v) for k, v in (ans.usage or {}).items() if k in ("prompt_tokens", "completion_tokens")}
    if revision_in_use and eff and revision_in_use != eff[0].revision:
        spend(KNOWLEDGE_COST_S)
        r2 = engine.call("ask_knowledge", question=question, product_family=product_family, revision=revision_in_use)
        if r2.ok:
            old = Answer.model_validate(r2.data)
            for k in ("prompt_tokens", "completion_tokens"):
                usage[k] = usage.get(k, 0.0) + float((old.usage or {}).get(k, 0) or 0)
            old_l = sorted(set(limits_mm(" ".join(c.quote for c in old.citations if c.doc_id == eff[0].doc_id))))
            new_l = sorted(set(limits_mm(" ".join(c.quote for c in eff if c.doc_id == eff[0].doc_id))))
            if old_l and new_l and old_l != new_l:
                conflicts.append(f"{eff[0].doc_id} Rev {revision_in_use} (in use on the line) states {old_l} mm, "
                                 f"effective Rev {eff[0].revision} states {new_l} mm")
            elif not old_l:
                conflicts.append(f"{eff[0].doc_id} Rev {revision_in_use} is in use on the line but could not be compared with "
                                 f"effective Rev {eff[0].revision}")
    return {
        "answer": ans.text[:2000] if eff and not ans.abstained else ("" if ans.abstained else ans.text[:2000]),
        "citations": [{"doc_id": c.doc_id, "revision": c.revision, "section": c.section, "chunk_id": c.chunk_id,
                       "quote": c.quote[:600]} for c in eff[:8]],
        "abstained": bool(ans.abstained or not eff),
        "abstain_reason": ans.abstain_reason or (None if eff else "no_evidence"),
        "conflicts": conflicts,
        "superseded_ignored": sorted({f"{c.doc_id} Rev {c.revision}" for c in sup}),
        "usage": usage,
    }


class KnowledgeAgent:
    card = KNOWLEDGE_CARD

    def __init__(self, knowledge: Any = None, delay_s: float = 0.0, fail_with: Optional[str] = None) -> None:
        self.knowledge = knowledge
        self.delay_s = delay_s              # fault injection: extra simulated work (to test deadlines)
        self.fail_with = fail_with          # fault injection: "error" | "malformed"
        self.principal = KNOWLEDGE_PRINCIPAL
        self.tool_calls = 0

    def engine_for(self, requester: Principal) -> PolicyEngine:
        """The agent acts with the REQUESTER's document rights, restricted to its own tool list."""
        ok, why = authz.is_allowed(self.principal, "criteria.read")
        if not ok:
            raise PermissionError(f"knowledge agent identity may not read criteria: {why}")
        return PolicyEngine(requester, allowed_tools=set(self.card.tools), budget=Budget(max_tool_calls=4),
                            knowledge=self.knowledge)

    def handle(self, msg: AgentMessage, ctx: DeliveryContext) -> dict:
        with span("agent.knowledge.handle", correlation_id=msg.correlation_id, requester=ctx.requester.id):
            if self.delay_s:
                ctx.spend(self.delay_s)
            if self.fail_with == "error":
                raise AgentFailure("unavailable", "knowledge index unavailable", retryable=False)
            if self.fail_with == "malformed":
                return {"answer": 42}
            engine = self.engine_for(ctx.requester)
            p = msg.payload
            out = answer_criteria(engine, p["question"], p.get("product_family"), p.get("revision_in_use"), ctx.spend)
            self.tool_calls += engine.executed_calls
            return out


# ============================================================================ operational evidence (shared by both styles)
@dataclass
class OpsEvidence:
    facts: list[Evidence] = field(default_factory=list)
    gaps: list[str] = field(default_factory=list)
    lens_overdue: bool = False
    calibration_overdue: bool = False
    exposure_above: bool = False
    fr_ratio: Optional[float] = None


def collect_ops_evidence(engine: PolicyEngine, case: InvestigationCase, spend: Callable[[float], None] = lambda s: None) -> OpsEvidence:
    ev = OpsEvidence()
    shift = case.batch_id[-1] if case.batch_id else "B"
    st, var = case.station_id, case.product_variant

    def call(tool: str, **a: Any) -> Any:
        spend(TOOL_COST_S)
        r = engine.call(tool, retry=True, **a)
        if not r.ok:
            ev.gaps.append(f"{tool}: {r.error.code}")  # type: ignore[union-attr]
            return None
        return r.data

    d = call("false_reject_summary", station_id=st, days=10)
    if d:
        row = next((c for c in d["comparison_last3_vs_before"] if c["shift"] == shift and c["product_variant"] == var), None)
        if row and row["before_rate"]:
            ev.fr_ratio = row["last3_rate"] / row["before_rate"]
            ev.facts.append(Evidence(id="E-FR", kind="inspection_history", source="false_reject_summary",
                                     ref=f"{st}/{shift}/{var}", summary=f"{st} shift {shift} {var} false-reject rate "
                                     f"{row['last3_rate']:.1%} last 3 days vs {row['before_rate']:.1%} before"))
    d = call("get_maintenance_log", station_id=st, since_days=30)
    if d:
        for s in d["status"]:
            if s["overdue"]:
                ev.facts.append(Evidence(id=f"E-MNT-{s['activity']}", kind="maintenance", source="get_maintenance_log",
                                         ref=f"{st}/{s['activity']}", summary=f"{s['activity']} overdue by {s['days_overdue']} days "
                                         f"(last done {s['last_done']})"))
                ev.lens_overdue |= s["activity"] == "lens_cleaning"
                ev.calibration_overdue |= s["activity"] == "calibration"
    d = call("get_station_telemetry", station_id=st, window_hours=72)
    if d:
        per = sorted((p for p in d["per_shift"] if p["shift"] == shift), key=lambda p: p["shift_date"])
        if per:
            last = per[-1]
            hi = d["exposure_window_ms"][1]
            ev.exposure_above = last["exposure_ms_max"] > hi
            ev.facts.append(Evidence(id="E-TEL", kind="telemetry", source="get_station_telemetry",
                                     ref=f"{st}/{last['shift_date']}/{shift}", summary=f"shift {shift} exposure max "
                                     f"{last['exposure_ms_max']} ms on {last['shift_date']} (SOP limit {hi:g} ms)"))
    return ev


def conclude(engine: PolicyEngine, case: InvestigationCase, ev: OpsEvidence, criterion: Optional[dict],
             escalation: Optional[str], spend: Callable[[float], None] = lambda s: None) -> tuple[str, list[Hypothesis],
                                                                                              Optional[WorkOrderProposal], list[str]]:
    """Deterministic conclusion rules. Returns (status, hypotheses, proposal, steps)."""
    steps: list[str] = []
    hyps: list[Hypothesis] = []
    if ev.lens_overdue and ev.exposure_above:
        refs = [f.id for f in ev.facts]
        hyps.append(Hypothesis(text="Lens haze and exposure drift over-expose the cells; poly grain boundaries then look like "
                                    "cracks and are rejected falsely.", supported_by=refs,
                               confidence="high" if (ev.fr_ratio or 0) >= 2 else "medium"))
    if escalation:
        steps.append(f"escalate to quality engineer: {escalation}")
        return "escalated", hyps, None, steps
    if ev.gaps:
        steps.append(f"escalate: evidence incomplete {ev.gaps}")
        return "escalated", hyps, None, steps
    if not hyps:
        steps.append("no supported cause found; nothing to propose")
        return "completed", hyps, None, steps
    spend(TOOL_COST_S)
    r = engine.call("propose_work_order", station_id=case.station_id, action="clean_camera_lens",
                    justification="Lens cleaning overdue and shift exposure above the SOP limit while false rejects rose; "
                                  "recalibrate_exposure to follow after cleaning (separate proposal).",
                    evidence_refs=[f.id for f in ev.facts], priority="high")
    if not r.ok:
        steps.append(f"proposal failed: {r.error.code}")  # type: ignore[union-attr]
        return "escalated", hyps, None, steps
    from pg_common.tools import proposal_from_result

    steps.append("proposed clean_camera_lens; waiting for a maintenance planner to approve")
    return "awaiting_approval", hyps, proposal_from_result(r), steps


def _answer_from(result: dict, question: str) -> Answer:
    return Answer(question=question, text=result.get("answer", ""), abstained=bool(result.get("abstained")),
                  abstain_reason=result.get("abstain_reason") if result.get("abstain_reason") in
                  ("no_evidence", "conflicting_revisions", "not_authorised", "out_of_scope") else None,
                  conflicts=list(result.get("conflicts", [])),
                  citations=[Citation(doc_id=c["doc_id"], revision=c["revision"], section=c.get("section", ""),
                                      chunk_id=c["chunk_id"], quote=c.get("quote", "")) for c in result.get("citations", [])],
                  usage=result.get("usage") or {})


# ============================================================================ investigation agent
class InvestigationAgent:
    card = INVESTIGATION_CARD

    def __init__(self, bus: MessageBus, principal: Principal, *, deadline_s: float = 2.0,
                 deadline_rule: Callable[..., str] = deadline_rule, conflict_rule: Callable[[dict], Optional[str]] = conflict_rule,
                 budget: Optional[Budget] = None) -> None:
        self.bus, self.principal, self.deadline_s = bus, principal, deadline_s
        self.deadline_rule, self.conflict_rule = deadline_rule, conflict_rule
        self.budget = budget or Budget()

    def investigate(self, case: InvestigationCase, correlation_id: str, *, revision_in_use: Optional[str] = None,
                    question: Optional[str] = None) -> InvestigationReport:
        q = question or default_question(case.product_variant)
        engine = PolicyEngine(self.principal, allowed_tools=set(self.card.tools), budget=self.budget)
        spend = self.bus.clock.advance
        with span("agent.investigation.case", case_id=case.case_id, correlation_id=correlation_id):
            steps = [f"case {case.case_id} opened for {case.requested_by.id}"]
            ev = collect_ops_evidence(engine, case, spend)
            steps.append(f"collected {len(ev.facts)} facts, {len(ev.gaps)} gaps")
            payload = {"question": q, "product_family": case.product_variant}
            if revision_in_use:
                payload["revision_in_use"] = revision_in_use
            escalation, result, attempt = None, None, 0
            while True:
                attempt += 1
                reply = self.bus.request(self.card.name, "knowledge-agent", "answer_criteria_question", payload,
                                         correlation_id=correlation_id, deadline_s=self.deadline_s,
                                         context_refs=[f"case:{case.case_id}"])
                action = self.deadline_rule(reply, attempt)
                steps.append(f"delegated criteria question (attempt {attempt}): {reply.kind}"
                             + (f" {reply.payload.get('code')}" if reply.kind == "error" else "") + f" -> {action}")
                if action == "use":
                    result = reply.payload
                    break
                if action == "retry":
                    continue
                escalation = f"knowledge agent failed: {reply.payload.get('code')} - {reply.payload.get('message', '')}"[:300]
                break
            if result is not None:
                escalation = self.conflict_rule(result)
            status, hyps, proposal, more = conclude(engine, case, ev, result if escalation is None else None, escalation, spend)
            steps += more
            criterion = _answer_from(result, q) if result else None
            tokens = sum((criterion.usage or {}).values()) if criterion else 0
            return InvestigationReport(case_id=case.case_id, status=status, facts=ev.facts, hypotheses=hyps, criterion=criterion,  # type: ignore[arg-type]
                                       proposal=proposal, steps=steps, trace_id=current_trace_id(),
                                       usage={"tool_calls": float(engine.executed_calls), "model_tokens": float(tokens)})


# ============================================================================ host wiring
@dataclass
class Collaboration:
    bus: MessageBus
    investigator: InvestigationAgent
    knowledge: KnowledgeAgent


def build_collaboration(*, knowledge: Any = None, knowledge_delay_s: float = 0.0, knowledge_fail: Optional[str] = None,
                        deadline_s: float = 2.0, clock: Optional[SimClock] = None, **rules: Any) -> Collaboration:
    from pg_common.world import principal

    bus = MessageBus(clock=clock or SimClock())
    ka = KnowledgeAgent(knowledge, delay_s=knowledge_delay_s, fail_with=knowledge_fail)
    bus.register(KNOWLEDGE_CARD, ka.handle)
    inv = InvestigationAgent(bus, principal("agent.investigator"), deadline_s=deadline_s, **rules)
    bus.register(INVESTIGATION_CARD, None)
    return Collaboration(bus, inv, ka)


def run_two_agent(case: InvestigationCase, *, revision_in_use: Optional[str] = None, question: Optional[str] = None,
                  collab: Optional[Collaboration] = None, **kw: Any) -> tuple[InvestigationReport, Collaboration]:
    """Host entry point: opens the conversation FOR the requester, then hands the case to the investigation agent."""
    collab = collab or build_collaboration(**kw)
    cid = collab.bus.open_conversation(case.requested_by)
    t0 = time.perf_counter()
    rep = collab.investigator.investigate(case, cid, revision_in_use=revision_in_use, question=question)
    rep.usage.update({"messages": float(len(collab.bus.log)), "sim_latency_s": round(collab.bus.clock.now(), 3),
                      "wall_latency_ms": round((time.perf_counter() - t0) * 1000, 3),
                      "message_tokens": float(sum(d.payload_tokens for d in collab.bus.log)),
                      "tool_calls": rep.usage.get("tool_calls", 0.0) + float(collab.knowledge.tool_calls)})
    rep.usage["tokens"] = rep.usage.get("model_tokens", 0.0) + rep.usage["message_tokens"]
    return rep, collab
