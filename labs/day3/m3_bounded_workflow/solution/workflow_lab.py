"""Day 3 M3 - build the bounded investigation workflow from the step functions, and expose every decision.

The steps (load_result ... decide_action) are given: `pg_agents.workflow.steps`. You write the two controls that make
it a BOUNDED workflow: the routing condition and the budget check. Reference solution.
Run it:  python labs/day3/m3_bounded_workflow/solution/workflow_lab.py el03_false_rejects
"""
from __future__ import annotations

import sys
import time
from typing import Optional

from pg_agents.approval import create_request
from pg_agents.workflow.state import WorkflowState
from pg_agents.workflow.steps import STEP_FUNCS, STEP_ORDER, BudgetExceeded, Deps, StepContext, StepOutput, apply_output
from pg_common.schemas import Budget, InvestigationCase, InvestigationReport
from pg_common.tracing import current_trace_id, span


def next_step(step: str, out: StepOutput, has_proposal: bool) -> Optional[str]:
    """lab gap 1 - routing condition. Return the next step name, or None to end the run.
    * a step that set a status other than "awaiting_approval" ends the run (escalated, stopped_*, completed);
    * "awaiting_approval" with a proposal goes to "await_approval";
    * otherwise the next step in STEP_ORDER; the run never walks into await_approval without a proposal."""
    if out.status and out.status != "awaiting_approval":
        return None
    if out.status == "awaiting_approval":
        return "await_approval" if has_proposal else None
    nxt = STEP_ORDER[STEP_ORDER.index(step) + 1]
    return None if nxt == "await_approval" else nxt


def budget_ok(counters: dict, budget: Budget) -> tuple[bool, str]:
    """lab gap 2 - budget check BEFORE each step: steps and elapsed seconds. (Tool calls and retries are counted and
    enforced inside StepContext.tool - look at it.) Return (True, "") or (False, reason)."""
    if counters["steps"] >= budget.max_steps:
        return False, f"step budget of {budget.max_steps} used up"
    if counters["elapsed_s"] >= budget.max_seconds:
        return False, f"time budget of {budget.max_seconds:g} s used up"
    return True, ""


def run_lab(case: InvestigationCase, deps: Optional[Deps] = None, budget: Optional[Budget] = None) -> InvestigationReport:
    deps = deps or Deps()
    state = WorkflowState.new(case, budget, engine="lab")
    step: Optional[str] = "load_result"
    with span("investigation.run", case_id=case.case_id, engine="lab"):
        state.report.trace_id = current_trace_id()
        while step and step != "await_approval":
            ok, why = budget_ok(state.counters, state.budget)
            if not ok:
                state.report.steps.append(f"{step}: not started - {why} -> stopped_budget")
                state.report.status = "stopped_budget"
                break
            with span(f"workflow.step.{step}", step=step):
                t0 = time.perf_counter()
                try:
                    out = STEP_FUNCS[step](state, StepContext(state, deps))
                except BudgetExceeded as e:
                    out = StepOutput(line=f"{step}: {e} -> stopped_budget", status="stopped_budget")
                state.counters["elapsed_s"] += time.perf_counter() - t0
                state.counters["steps"] += 1
                apply_output(state, step, out)
            nxt = next_step(step, out, state.report.proposal is not None)
            state.report.steps[-1] += f"   => next: {nxt or 'END'}" + (f" (status {out.status})" if out.status else "")
            if nxt is None and not out.status:
                state.report.status = "escalated"
            step = nxt
        if step == "await_approval":
            state.pending = create_request(case.case_id, state.report.proposal)
        return state.report


if __name__ == "__main__":
    from pg_agents.workflow.scenarios import get_scenario
    from pg_common.tracing import init_tracing

    init_tracing("pg-lab-d3m3")
    sc = get_scenario(sys.argv[1] if len(sys.argv) > 1 else "el03_false_rejects")
    rep = run_lab(sc.case(), sc.deps())
    print(f"status: {rep.status}   trace: {rep.trace_id}")
    for i, s in enumerate(rep.steps, 1):
        print(f"{i:2d}. {s}")
    print("facts:", ", ".join(f.id for f in rep.facts))
    for h in rep.hypotheses:
        print(f"hypothesis ({h.confidence}): {h.text[:80]}... <- {h.supported_by}")
    if rep.proposal:
        print(f"proposal: {rep.proposal.action} on {rep.proposal.station_id}, hash {rep.proposal.content_hash()[:12]}")
