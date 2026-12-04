"""The plain deterministic runner: budget, routing, checkpoints, approval gate, idempotent execution, resume.

Both engines use these functions: `run_deterministic` drives them in a simple loop (the "plain sequence" the trainer
shows); `maf_graph` wires the very same `execute_step` / `apply_approval` into Microsoft Agent Framework executors.

    from pg_agents.workflow.runner import run_deterministic, resume
    rep = run_deterministic(case)                    # -> status "awaiting_approval" with rep.proposal
    rep = resume(case.case_id, approval=make_approval(planner, rep.proposal))   # -> "completed", executed once
"""
from __future__ import annotations

from typing import Optional

from pg_common import approvals
from pg_common import tools as pg_tools
from pg_common.schemas import Approval, Budget, InvestigationCase, InvestigationReport
from pg_common.tracing import current_trace_id, span

from ..approval import create_request, verify_approval
from ..checkpoints import CheckpointStore, default_store
from .state import WorkflowState
from .steps import (
    STEP_FUNCS,
    STEP_ORDER,
    BudgetExceeded,
    Deps,
    PolicyStop,
    SimulatedCrash,
    StepContext,
    StepOutput,
    apply_output,
)


def _save(state: WorkflowState, store: CheckpointStore) -> None:
    store.save(state.case.case_id, state.model_dump(mode="json"))


def _halt(state: WorkflowState) -> None:
    state.halted = True
    state.next_step = None


def budget_check(state: WorkflowState) -> Optional[str]:
    """None when the next step may run; otherwise the reason to stop."""
    b, c = state.budget, state.counters
    if c["steps"] >= b.max_steps:
        return f"step budget of {b.max_steps} used up"
    if c["elapsed_s"] >= b.max_seconds:
        return f"time budget of {b.max_seconds:g} s used up"
    return None


def route(state: WorkflowState, name: str, out: StepOutput) -> Optional[str]:
    """Routing condition after a step: a halting status ends the run; a proposal goes to the approval gate."""
    if out.status and out.status != "awaiting_approval":
        return None
    if out.status == "awaiting_approval":
        return "await_approval" if state.report.proposal is not None else None
    i = STEP_ORDER.index(name)
    nxt = STEP_ORDER[i + 1] if i + 1 < len(STEP_ORDER) else None
    return None if nxt == "await_approval" else nxt


def execute_step(state: WorkflowState, name: str, deps: Deps, store: CheckpointStore) -> WorkflowState:
    """Run ONE step under the budget, apply its delta, route, checkpoint. Shared by every engine."""
    if state.halted or state.next_step != name:
        raise ValueError(f"cannot run '{name}': next step is {state.next_step!r} (halted={state.halted})")
    why = budget_check(state)
    if why:
        state.report.steps.append(f"{name}: not started - {why} -> stopped_budget")
        state.report.status = "stopped_budget"
        _halt(state)
        _save(state, store)
        return state
    if deps.crash_at == name:                  # crash injection: the process dies before this step runs
        deps.crash_at = None
        raise SimulatedCrash(f"simulated crash before step '{name}'")
    with span(f"workflow.step.{name}", case_id=state.case.case_id, step=name, engine=state.engine) as sp:
        t0 = deps.clock()
        ctx = StepContext(state, deps)
        try:
            out = STEP_FUNCS[name](state, ctx)
        except BudgetExceeded as e:
            out = StepOutput(line=f"{name}: {e} -> stopped_budget", status="stopped_budget")
        except PolicyStop as e:
            out = StepOutput(line=f"{name}: {e} -> stopped_policy", status="stopped_policy")
        state.counters["elapsed_s"] += deps.clock() - t0
        state.counters["steps"] += 1
        if ctx.tool_log:
            out.line += f"  [tools: {'; '.join(ctx.tool_log)}]"
        apply_output(state, name, out)
        state.completed.append(name)
        nxt = route(state, name, out)
        if out.status == "awaiting_approval" and nxt == "await_approval":
            assert state.report.proposal is not None
            state.pending = create_request(state.case.case_id, state.report.proposal)
            state.next_step = nxt
        elif nxt is None:
            if not out.status:
                state.report.status = "escalated"
            _halt(state)
        else:
            state.next_step = nxt
        sp.set_attribute("status", state.report.status)
        sp.set_attribute("facts", len(out.facts))
        sp.set_attribute("next_step", state.next_step or "end")
        sp.set_attribute("tool_calls_total", int(state.counters["tool_calls"]))
    _save(state, store)
    return state


def apply_approval(state: WorkflowState, approval: Approval, deps: Deps, store: CheckpointStore) -> WorkflowState:
    """The approval gate. Executes the simulated work order at most once (idempotency key = proposal hash)."""
    if state.next_step != "await_approval" or state.pending is None or state.report.proposal is None:
        raise ValueError("nothing is awaiting approval in this case")
    req = state.pending
    with span("workflow.step.await_approval", case_id=state.case.case_id, step="await_approval",
              approver=approval.approver_id, decision=approval.decision) as sp:
        ok, reason, ev = verify_approval(req, approval)
        sp.set_attribute("approval_ok", ok)
        if not ok:
            if ev is not None:
                state.report.denied_actions.append(ev)
            state.report.steps.append(f"await_approval: REFUSED ({reason}); still waiting for a valid approval of "
                                      f"{req.proposal.proposal_id}")
            _save(state, store)
            return state
        state.report.approval = approval
        if approval.decision == "reject":
            req.status = "rejected"
            req.decided_by = approval.approver_id
            state.report.steps.append(f"await_approval: rejected by {approval.approver_id} -> completed, nothing executed")
            state.report.status = "completed"
            state.completed.append("await_approval")
            _halt(state)
            _save(state, store)
            return state
        key = req.proposal_hash
        led = state.side_effects.get(key)
        if led and led.get("status") == "done":
            state.report.steps.append(f"await_approval: work order already executed ({led['result'].get('work_order_id')}) "
                                      "according to the checkpoint ledger - not repeated")
        else:
            if led is None:                   # write-ahead: record the intent BEFORE the side effect
                state.side_effects[key] = {"status": "intent", "proposal_id": req.proposal.proposal_id}
                _save(state, store)
            executor = approvals.approver_principal(approval)   # verified above; the planner's identity executes
            res = pg_tools.execute_work_order(executor, req.proposal, approval)
            if deps.crash_at == "after_execute":                # crash between the side effect and its record
                deps.crash_at = None
                raise SimulatedCrash("simulated crash after execute_work_order, before the checkpoint")
            if not res.ok:
                state.report.steps.append(f"await_approval: execution refused ({res.error.code}: {res.error.message})")
                state.report.status = "stopped_policy" if res.error and res.error.code == "not_authorised" else "escalated"
                _halt(state)
                _save(state, store)
                return state
            state.side_effects[key] = {"status": "done", "proposal_id": req.proposal.proposal_id, "result": res.data}
            dup = " (executor reported a DUPLICATE request: first result returned, nothing new created)" \
                if res.data.get("duplicate") else ""
            state.report.steps.append(f"await_approval: approved by {approval.approver_id} (hash matches) -> work order "
                                      f"{res.data['work_order_id']} {res.data['status']} (simulated){dup}")
        req.status = "approved"
        req.decided_by = approval.approver_id
        state.report.status = "completed"
        state.completed.append("await_approval")
        _halt(state)
        _save(state, store)
        return state


def finalize(state: WorkflowState) -> InvestigationReport:
    c = state.counters
    rep = state.report.model_copy(deep=True)
    rep.usage = {k: int(c[k]) for k in ("steps", "tool_calls", "retries", "llm_calls", "prompt_tokens",
                                        "completion_tokens", "resumes")}
    rep.usage["elapsed_ms"] = round(c["elapsed_s"] * 1000, 1)
    rep.trace_id = rep.trace_id or current_trace_id()
    return rep


def drive(state: WorkflowState, deps: Deps, store: CheckpointStore, approval: Optional[Approval] = None) -> WorkflowState:
    """The plain deterministic sequence: run steps until halted or waiting for approval."""
    while not state.halted and state.next_step and state.next_step != "await_approval":
        state = execute_step(state, state.next_step, deps, store)
    if not state.halted and state.next_step == "await_approval" and state.report.status == "awaiting_approval":
        if approval is not None:
            state = apply_approval(state, approval, deps, store)
    return state


def run_deterministic(case: InvestigationCase, *, deps: Optional[Deps] = None, budget: Optional[Budget] = None,
                      approval: Optional[Approval] = None, store: Optional[CheckpointStore] = None) -> InvestigationReport:
    """Run the investigation as a plain sequence of the step functions (no framework)."""
    deps = deps or Deps()
    store = store or default_store()
    state = WorkflowState.new(case, budget, engine="deterministic")
    with span("investigation.run", case_id=case.case_id, engine="deterministic", station=case.station_id):
        state.report.trace_id = current_trace_id()
        _save(state, store)
        state = drive(state, deps, store, approval)
        return finalize(state)


def load_state(case_id: str, store: Optional[CheckpointStore] = None) -> WorkflowState:
    store = store or default_store()
    raw = store.load(case_id)
    if raw is None:
        raise KeyError(f"no checkpoint for case '{case_id}'")
    raw.pop("_version", None)
    return WorkflowState.model_validate(raw)


def resume(case_id: str, *, approval: Optional[Approval] = None, deps: Optional[Deps] = None,
           store: Optional[CheckpointStore] = None) -> InvestigationReport:
    """Continue a case from its last checkpoint (after a crash, or to deliver an approval). Completed steps are not
    re-run; a completed side effect is never repeated (ledger + idempotent executor)."""
    deps = deps or Deps()
    store = store or default_store()
    ver = (store.load(case_id) or {}).get("_version")
    state = load_state(case_id, store)
    with span("investigation.resume", case_id=case_id, engine=state.engine, from_step=state.next_step or "end"):
        state.report.trace_id = current_trace_id()
        if not state.halted:
            state.counters["resumes"] += 1
            led = [k for k, v in state.side_effects.items() if v.get("status") == "intent"]
            state.report.steps.append(f"resume: checkpoint v{ver}, next step {state.next_step}; completed so far: "
                                      f"{', '.join(state.completed) or 'none'}"
                                      + ("; a side effect was started but not recorded -> retry it idempotently"
                                         if led else ""))
            _save(state, store)
        state = drive(state, deps, store, approval)
        return finalize(state)
