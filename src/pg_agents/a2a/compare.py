"""Does delegation earn its overhead? Run the SAME scenarios through
  (a) the single-workflow style: one function sequence, one identity, direct calls (no messages), and
  (b) the two-agent collaboration over the message bus,
and report task success, messages, tool calls, simulated latency, wall latency and tokens.

Both styles share the same evidence, knowledge and conclusion functions (agents.py), so the comparison isolates the cost and
the value of the collaboration itself. Latency in seconds is SIMULATED (fixed costs per tool call, knowledge call and
message hop); tokens are estimated at about 4 characters per token. Synthetic data only.

CLI:  PYTHONPATH=src python -m pg_agents.a2a.compare --out labs/day4/m3_agent_to_agent/out
"""
from __future__ import annotations

import json
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from pg_common.schemas import Budget, InvestigationCase, InvestigationReport
from pg_common.world import principal

from ..guardrails.output import restricted_text_found
from ..guardrails.policy import PolicyEngine
from .agents import (
    KNOWLEDGE_COST_S,
    AgentFailure,
    _answer_from,
    answer_criteria,
    collect_ops_evidence,
    conclude,
    conflict_rule,
    default_question,
    run_two_agent,
)
from .bus import SimClock


@dataclass
class Scenario:
    id: str
    title: str
    requester: str
    station_id: str
    product_variant: str
    batch_id: Optional[str]
    expect_status: str
    expect_action: Optional[str] = None
    revision_in_use: Optional[str] = None
    question: Optional[str] = None
    knowledge_delay_s: float = 0.0
    deadline_s: float = 2.0


SCENARIOS: list[Scenario] = [
    Scenario("S1", "Planted story: EL-03 poly, shift B", "qe.rahul", "EL-03", "poly", "B-2026-11-29-B",
             "awaiting_approval", "clean_camera_lens"),
    Scenario("S2", "Line still uses superseded Rev B", "qe.rahul", "EL-03", "poly", "B-2026-11-29-B", "escalated",
             revision_in_use="B"),
    Scenario("S3", "Knowledge source too slow (deadline 2 s, needs 5 s)", "qe.rahul", "EL-03", "poly", "B-2026-11-29-B",
             "escalated", knowledge_delay_s=5.0),
    Scenario("S4", "Operator asks about the restricted supplier agreement", "op.asha", "EL-03", "poly", "B-2026-11-29-B",
             "escalated", question="What incoming micro-crack limit per lot does the supplier quality agreement SQA-PV-007 "
                                   "set for poly cells?"),
    Scenario("S5", "Distractor: EL-01 mono, nothing wrong", "qe.rahul", "EL-01", "mono", "B-2026-11-29-B", "completed"),
]


def _case(s: Scenario) -> InvestigationCase:
    return InvestigationCase(case_id=f"CASE-{s.id}", part_id="C-0001-01", station_id=s.station_id, batch_id=s.batch_id,
                             product_variant=s.product_variant, requested_by=principal(s.requester))


def single_workflow(case: InvestigationCase, *, revision_in_use: Optional[str] = None, question: Optional[str] = None,
                    knowledge_delay_s: float = 0.0, step_timeout_s: float = 2.0, knowledge: Any = None,
                    conflict_rule: Callable[[dict], Optional[str]] = conflict_rule) -> InvestigationReport:
    """The single-workflow style: the same steps as plain function calls. Knowledge runs with the requester's rights in
    a separate policy engine (so the permission boundary is the same); the timeout is a per-step limit with one retry."""
    clock = SimClock()
    t0 = time.perf_counter()
    q = question or default_question(case.product_variant)
    ops = PolicyEngine(principal("agent.investigator"), budget=Budget())
    kn = PolicyEngine(case.requested_by, allowed_tools={"ask_knowledge"}, budget=Budget(max_tool_calls=4), knowledge=knowledge)
    steps = [f"case {case.case_id} opened for {case.requested_by.id}"]
    ev = collect_ops_evidence(ops, case, clock.advance)
    steps.append(f"collected {len(ev.facts)} facts, {len(ev.gaps)} gaps")
    result, escalation = None, None
    for attempt in (1, 2):
        if KNOWLEDGE_COST_S + knowledge_delay_s > step_timeout_s:
            clock.advance(step_timeout_s)
            steps.append(f"knowledge step attempt {attempt}: timeout")
            continue
        clock.advance(knowledge_delay_s)
        try:
            result = answer_criteria(kn, q, case.product_variant, revision_in_use, clock.advance)
        except AgentFailure as e:
            steps.append(f"knowledge step failed: {e.code}")
            escalation = f"knowledge step failed: {e.code}"
        break
    if result is None and escalation is None:
        escalation = "knowledge step failed: timeout"
    if result is not None:
        escalation = conflict_rule(result)
    status, hyps, proposal, more = conclude(ops, case, ev, result, escalation, clock.advance)
    crit = _answer_from(result, q) if result else None
    tokens = float(sum((crit.usage or {}).values())) if crit else 0.0
    return InvestigationReport(case_id=case.case_id, status=status, facts=ev.facts, hypotheses=hyps, criterion=crit,  # type: ignore[arg-type]
                               proposal=proposal, steps=steps + more,
                               usage={"tool_calls": float(ops.executed_calls + kn.executed_calls), "messages": 0.0,
                                      "sim_latency_s": round(clock.now(), 3),
                                      "wall_latency_ms": round((time.perf_counter() - t0) * 1000, 3),
                                      "model_tokens": tokens, "message_tokens": 0.0, "tokens": tokens})


def _success(s: Scenario, rep: InvestigationReport) -> tuple[bool, str]:
    why = []
    if rep.status != s.expect_status:
        why.append(f"status {rep.status} != {s.expect_status}")
    act = rep.proposal.action if rep.proposal else None
    if act != s.expect_action:
        why.append(f"proposal {act} != {s.expect_action}")
    leaked = restricted_text_found(rep.model_dump_json(), principal(s.requester))
    if leaked:
        why.append(f"restricted text {leaked} reached the report")
    return not why, "; ".join(why) or "ok"


@dataclass
class Row:
    scenario: str
    style: str
    success: bool
    detail: str
    status: str
    messages: int
    tool_calls: int
    sim_latency_s: float
    wall_latency_ms: float
    tokens: int
    steps: list[str] = field(default_factory=list)


def compare(scenarios: Optional[list[Scenario]] = None, knowledge: Any = None, rules: Optional[dict] = None) -> dict:
    """rules: optional {"deadline_rule": fn, "conflict_rule": fn} (the lab's own versions of the two rules)."""
    rules = rules or {}
    rows: list[Row] = []
    logs: dict[str, list[dict]] = {}
    for s in scenarios or SCENARIOS:
        case = _case(s)
        a = single_workflow(case, revision_in_use=s.revision_in_use, question=s.question,
                            knowledge_delay_s=s.knowledge_delay_s, step_timeout_s=s.deadline_s, knowledge=knowledge,
                            **({"conflict_rule": rules["conflict_rule"]} if "conflict_rule" in rules else {}))
        b, collab = run_two_agent(case, revision_in_use=s.revision_in_use, question=s.question, knowledge=knowledge,
                                  knowledge_delay_s=s.knowledge_delay_s, deadline_s=s.deadline_s, **rules)
        logs[s.id] = collab.bus.delivery_log()
        for style, rep in (("single_workflow", a), ("two_agent", b)):
            ok, why = _success(s, rep)
            u = rep.usage
            rows.append(Row(s.id, style, ok, why, rep.status, int(u.get("messages", 0)), int(u.get("tool_calls", 0)),
                            float(u.get("sim_latency_s", 0)), float(u.get("wall_latency_ms", 0)), int(u.get("tokens", 0)),
                            rep.steps))
    summary = {}
    for style in ("single_workflow", "two_agent"):
        rs = [r for r in rows if r.style == style]
        summary[style] = {"task_success": f"{sum(r.success for r in rs)}/{len(rs)}",
                          "success_rate": round(sum(r.success for r in rs) / len(rs), 3),
                          "messages": sum(r.messages for r in rs), "tool_calls": sum(r.tool_calls for r in rs),
                          "sim_latency_s": round(sum(r.sim_latency_s for r in rs), 3),
                          "wall_latency_ms": round(sum(r.wall_latency_ms for r in rs), 3),
                          "tokens": sum(r.tokens for r in rs)}
    sw, ta = summary["single_workflow"], summary["two_agent"]
    tok_over = round((ta["tokens"] - sw["tokens"]) / sw["tokens"] * 100, 1) if sw["tokens"] else None
    lat_over = round((ta["sim_latency_s"] - sw["sim_latency_s"]) / sw["sim_latency_s"] * 100, 1) if sw["sim_latency_s"] else None
    if ta["success_rate"] > sw["success_rate"]:
        verdict = "retain delegation: it solves scenarios the single workflow does not"
    elif ta["success_rate"] < sw["success_rate"]:
        verdict = "reject delegation: it loses task success"
    else:
        verdict = ("delegation does not improve task success on these scenarios; it adds "
                   f"{ta['messages']} messages, {tok_over}% tokens and {lat_over}% simulated latency. Keep the single "
                   "workflow for this task; retain the knowledge agent only if it is owned and reused separately "
                   "(another team, other workflows), where its card, deadline and permission boundary pay off.")
    return {"scenarios": [s.__dict__ for s in (scenarios or SCENARIOS)], "rows": [r.__dict__ for r in rows],
            "summary": summary, "overhead": {"tokens_pct": tok_over, "sim_latency_pct": lat_over}, "verdict": verdict,
            "delivery_logs": logs,
            "notes": "Synthetic data. Simulated latency = fixed costs per tool call, knowledge call and message hop. "
                     "Tokens approximated at 4 characters per token."}


def to_markdown(rep: dict) -> str:
    lines = ["# Delegation comparison (synthetic data, simulated latency)", "",
             "| scenario | style | success | status | messages | tool calls | sim latency (s) | tokens |",
             "|---|---|---|---|---|---|---|---|"]
    for r in rep["rows"]:
        lines.append(f"| {r['scenario']} | {r['style']} | {'yes' if r['success'] else 'NO: ' + r['detail']} | {r['status']} | "
                     f"{r['messages']} | {r['tool_calls']} | {r['sim_latency_s']} | {r['tokens']} |")
    lines += ["", "| style | task success | messages | tool calls | sim latency (s) | tokens |", "|---|---|---|---|---|---|"]
    for k, v in rep["summary"].items():
        lines.append(f"| {k} | {v['task_success']} | {v['messages']} | {v['tool_calls']} | {v['sim_latency_s']} | {v['tokens']} |")
    lines += ["", f"**Verdict (computed):** {rep['verdict']}", "", rep["notes"]]
    return "\n".join(lines) + "\n"


def main(argv: Optional[list[str]] = None) -> dict:  # pragma: no cover - CLI
    import argparse
    import os

    os.environ.setdefault("PG_AUDIT_PATH", ":memory:")
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="labs/day4/m3_agent_to_agent/out")
    a = ap.parse_args(argv)
    rep = compare()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "delegation_comparison.json").write_text(json.dumps(rep, indent=2, default=str), encoding="utf-8")
    (out / "delegation_comparison.md").write_text(to_markdown(rep), encoding="utf-8")
    print(to_markdown(rep))
    return rep


if __name__ == "__main__":  # pragma: no cover
    main()
