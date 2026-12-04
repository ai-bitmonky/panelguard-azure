"""The investigation workflow as a Microsoft Agent Framework (MAF 1.x, `agent-framework-core`) graph.

Thin wiring only - every decision is made by the framework-free functions in `steps.py` / `runner.py`:

    load_result -> retrieve_criterion -> check_history -> check_maintenance -> check_telemetry
                -> form_hypotheses -> decide_action --(proposal)--> await_approval --> finish
    every step  --(halted: escalated / stopped_* / completed)----------------------> finish

* One `Executor` per step. Messages between executors are the JSON form of `WorkflowState` (plain dicts, so MAF's
  checkpoint encoder accepts them without extra allow-listed types).
* Conditional routing = `add_switch_case_edge_group` with `Case(condition=...)` on `state["next_step"]` and a
  `Default` to `finish`.
* Checkpoints: MAF `FileCheckpointStorage` (engine state: pending messages, pending requests, shared state) under
  $PG_STATE_DIR/maf_checkpoints/, and our own business checkpoint after every step (`pg_agents.checkpoints`).
* Human in the loop: `await_approval` calls `ctx.request_info(<approval request>, dict)`; the run ends with
  state IDLE_WITH_PENDING_REQUESTS. `resume_graph(case_id, approval)` rebuilds the graph, restores the latest MAF
  checkpoint and delivers the approval with `workflow.run(checkpoint_id=..., responses={request_id: approval})`.
  A refused approval re-issues the request (the graph stays paused); the hash check is in `apply_approval`.

    from pg_agents.workflow.maf_graph import run_graph_sync, resume_graph_sync
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any, Optional

from agent_framework import (
    Case,
    Default,
    Executor,
    FileCheckpointStorage,
    WorkflowBuilder,
    WorkflowContext,
    handler,
    response_handler,
)

from pg_common.config import get_settings
from pg_common.schemas import Approval, Budget, InvestigationCase, InvestigationReport
from pg_common.tracing import current_trace_id, span

from ..checkpoints import CheckpointStore, default_store
from .runner import apply_approval, execute_step, finalize, load_state
from .state import WorkflowState
from .steps import STEP_ORDER, Deps

FINISH = "finish"
GATE = "await_approval"


def workflow_name(case_id: str) -> str:
    return f"pg-investigation-{case_id}"


def _current(msg: dict, step: str, store: CheckpointStore) -> WorkflowState:
    """The business checkpoint is the source of truth; the MAF message is used when it is the same or newer."""
    state = WorkflowState.model_validate(msg)
    try:
        stored = load_state(state.case.case_id, store)
    except KeyError:
        return state
    if stored.next_step == step and not stored.halted and len(stored.report.steps) >= len(state.report.steps):
        return stored
    return state


class StepExecutor(Executor):
    """Runs one framework-free step through the shared runner (budget, delta, checkpoint)."""

    def __init__(self, step: str, deps: Deps, store: CheckpointStore) -> None:
        super().__init__(id=step)
        self.step, self.deps, self.store = step, deps, store

    @handler
    async def run(self, msg: dict, ctx: WorkflowContext[dict]) -> None:
        state = _current(msg, self.step, self.store)
        state = execute_step(state, self.step, self.deps, self.store)
        await ctx.send_message(state.model_dump(mode="json"))


class ApprovalGateExecutor(Executor):
    """Pauses the graph until a person answers. The approval itself is checked in code (`apply_approval`)."""

    def __init__(self, deps: Deps, store: CheckpointStore) -> None:
        super().__init__(id=GATE)
        self.deps, self.store = deps, store

    async def _ask(self, state: WorkflowState, ctx: WorkflowContext[dict]) -> None:
        assert state.pending is not None
        ctx.set_state("pg_state", state.model_dump(mode="json"))
        await ctx.request_info({"request_id": state.pending.request_id, "case_id": state.case.case_id,
                                "proposal": state.pending.proposal.model_dump(mode="json"),
                                "proposal_hash": state.pending.proposal_hash,
                                "expires_at": state.pending.expires_at.isoformat()},
                               dict, request_id=state.pending.request_id)

    @handler
    async def run(self, msg: dict, ctx: WorkflowContext[dict]) -> None:
        await self._ask(WorkflowState.model_validate(msg), ctx)

    @response_handler
    async def on_approval(self, original_request: dict, response: dict, ctx: WorkflowContext[dict]) -> None:
        state = _current(ctx.get_state("pg_state"), GATE, self.store)
        try:
            approval = Approval.model_validate(response)
        except Exception as e:  # malformed answer from the approval UI: refuse, keep waiting
            state.report.steps.append(f"await_approval: malformed approval ignored ({type(e).__name__})")
            await self._ask(state, ctx)
            return
        state = apply_approval(state, approval, self.deps, self.store)
        if state.halted:
            await ctx.send_message(state.model_dump(mode="json"))
        else:                    # refused (wrong hash, wrong role, expired ...): still waiting for a valid approval
            await self._ask(state, ctx)


class FinishExecutor(Executor):
    def __init__(self) -> None:
        super().__init__(id=FINISH)

    @handler
    async def run(self, msg: dict, ctx: WorkflowContext[Any, dict]) -> None:
        await ctx.yield_output(msg)


def _successors(step: str) -> list[str]:
    if step == "decide_action":
        return [GATE]
    i = STEP_ORDER.index(step)
    nxt = STEP_ORDER[i + 1] if i + 1 < len(STEP_ORDER) else None
    return [nxt] if nxt and nxt != GATE else []


def build_workflow(case_id: str, deps: Deps, store: CheckpointStore, maf_storage: Optional[Any] = None):
    """Build the MAF graph for one case. Same topology and executor ids every time (required for restore)."""
    steps = {s: StepExecutor(s, deps, store) for s in STEP_ORDER if s != GATE}
    gate, finish = ApprovalGateExecutor(deps, store), FinishExecutor()
    nodes: dict[str, Executor] = {**steps, GATE: gate, FINISH: finish}
    b = WorkflowBuilder(name=workflow_name(case_id), description="PanelGuard bounded investigation",
                        start_executor=steps["load_result"], checkpoint_storage=maf_storage, max_iterations=40)
    for s, ex in steps.items():
        cases = [Case(condition=(lambda m, n=n: isinstance(m, dict) and m.get("next_step") == n and not m.get("halted")),
                      target=nodes[n]) for n in _successors(s)]
        b.add_switch_case_edge_group(ex, [*cases, Default(target=finish)])
    b.add_edge(gate, finish)
    return b.build()


def default_maf_storage() -> FileCheckpointStorage:
    return FileCheckpointStorage(Path(get_settings().state_dir) / "maf_checkpoints")


def _report_from(result: Any, case_id: str, store: CheckpointStore) -> InvestigationReport:
    outs = result.get_outputs() if result is not None else []
    if outs:
        state = WorkflowState.model_validate(outs[-1])
    else:                                   # paused at the approval gate: the business checkpoint has the state
        state = load_state(case_id, store)
    return finalize(state)


async def run_graph(case: InvestigationCase, *, deps: Optional[Deps] = None, budget: Optional[Budget] = None,
                    store: Optional[CheckpointStore] = None, maf_storage: Optional[Any] = None) -> InvestigationReport:
    """Start a case on the MAF graph. Returns the report (status awaiting_approval when paused at the gate)."""
    deps = deps or Deps()
    store = store or default_store()
    maf_storage = maf_storage or default_maf_storage()
    state = WorkflowState.new(case, budget, engine="maf")
    with span("investigation.run", case_id=case.case_id, engine="maf", station=case.station_id):
        state.report.trace_id = current_trace_id()
        store.save(case.case_id, state.model_dump(mode="json"))
        wf = build_workflow(case.case_id, deps, store, maf_storage)
        result = await wf.run(state.model_dump(mode="json"))
        return _report_from(result, case.case_id, store)


async def _checkpoint_for(maf_storage: Any, case_id: str, request_id: Optional[str]) -> Any:
    """Newest checkpoint of the case; when delivering an approval, the newest one that still holds that pending
    request (a crash while the response was being handled leaves a newer 'response-entry' checkpoint without it)."""
    cps = await maf_storage.list_checkpoints(workflow_name=workflow_name(case_id))
    cps = sorted(cps, key=lambda c: c.timestamp, reverse=True)
    for cp in cps:
        if request_id is None or request_id in (cp.pending_request_info_events or {}):
            return cp
    raise KeyError(f"no MAF checkpoint for case '{case_id}'" + (f" with pending request {request_id}" if request_id else ""))


async def resume_graph(case_id: str, approval: Optional[Approval] = None, *, deps: Optional[Deps] = None,
                       store: Optional[CheckpointStore] = None, maf_storage: Optional[Any] = None) -> InvestigationReport:
    """Restore the latest MAF checkpoint of the case in a NEW graph instance and continue: deliver an approval
    (responses=...) or, after a crash, just re-run from the checkpoint."""
    deps = deps or Deps()
    store = store or default_store()
    maf_storage = maf_storage or default_maf_storage()
    pending = load_state(case_id, store)
    want = pending.pending.request_id if (approval is not None and pending.pending is not None) else None
    latest = await _checkpoint_for(maf_storage, case_id, want)
    with span("investigation.resume", case_id=case_id, engine="maf", checkpoint=latest.checkpoint_id):
        wf = build_workflow(case_id, deps, store, maf_storage)
        if approval is not None:
            if pending.pending is None:
                raise ValueError("this case is not waiting for an approval")
            result = await wf.run(checkpoint_id=latest.checkpoint_id, checkpoint_storage=maf_storage,
                                  responses={pending.pending.request_id: approval.model_dump(mode="json")})
        else:
            pending.counters["resumes"] += 1
            pending.report.steps.append(f"resume: MAF checkpoint {latest.checkpoint_id[:8]} (iteration "
                                        f"{getattr(latest, 'iteration_count', '?')}), next step {pending.next_step}")
            store.save(case_id, pending.model_dump(mode="json"))
            result = await wf.run(checkpoint_id=latest.checkpoint_id, checkpoint_storage=maf_storage)
        return _report_from(result, case_id, store)


def run_graph_sync(case: InvestigationCase, **kw: Any) -> InvestigationReport:
    return asyncio.run(run_graph(case, **kw))


def resume_graph_sync(case_id: str, approval: Optional[Approval] = None, **kw: Any) -> InvestigationReport:
    return asyncio.run(resume_graph(case_id, approval, **kw))
