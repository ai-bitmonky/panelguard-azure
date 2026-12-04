"""One entry point for labs, the CLI and other packages: run a scenario on any engine, approve, compare engines.

    from pg_agents.workflow import run_scenario, approve_case, run_crash_and_resume, compare_engines
    rep = run_scenario("el03_false_rejects", engine="maf")           # "plain" | "maf" | "agent"
    rep = approve_case(rep.case_id, "mp.vikram", engine="maf")        # executes once, bound to the proposal hash
"""
from __future__ import annotations

import time
from typing import Any, Optional

from pg_common import tools as pg_tools
from pg_common import world
from pg_common.schemas import Budget, InvestigationReport

from ..checkpoints import CheckpointStore, default_store
from .agent_variant import run_agent
from .runner import load_state, resume, run_deterministic
from .scenarios import SCENARIOS, get_scenario
from .steps import SimulatedCrash

ENGINES = ("plain", "maf", "agent")

# Illustrative token prices for the cost column (USD per 1,000 tokens). An ASSUMPTION for the lab, not a quote:
# replace with your contract prices for the model deployment you use.
PRICE_PER_1K = {"prompt": 0.0025, "completion": 0.01}


def _maf():
    from . import maf_graph  # imported lazily: the plain engine never needs agent_framework

    return maf_graph


def run_scenario(name: str, *, engine: str = "plain", store: Optional[CheckpointStore] = None, case_id: Optional[str] = None,
                 budget: Optional[Budget] = None, maf_storage: Any = None, **dep_overrides: Any) -> InvestigationReport:
    """Run one fixed scenario. A SimulatedCrash (mid_run_crash) propagates: call `resume_case` afterwards."""
    sc = get_scenario(name)
    case = sc.case(case_id)
    deps = sc.deps(**dep_overrides)
    store = store or default_store()
    if engine == "plain":
        return run_deterministic(case, deps=deps, budget=budget, store=store)
    if engine == "maf":
        return _maf().run_graph_sync(case, deps=deps, budget=budget, store=store, maf_storage=maf_storage)
    if engine == "agent":
        return run_agent(case, deps=deps, budget=budget, store=store)
    raise ValueError(f"engine must be one of {ENGINES}")


def resume_case(case_id: str, *, engine: str = "plain", store: Optional[CheckpointStore] = None, maf_storage: Any = None,
                **dep_overrides: Any) -> InvestigationReport:
    from .steps import Deps

    deps = Deps(**dep_overrides)
    if engine == "maf":
        return _maf().resume_graph_sync(case_id, deps=deps, store=store, maf_storage=maf_storage)
    return resume(case_id, deps=deps, store=store)


def approve_case(case_id: str, approver_id: str, *, decision: str = "approve", engine: str = "plain",
                 store: Optional[CheckpointStore] = None, maf_storage: Any = None, **dep_overrides: Any
                 ) -> InvestigationReport:
    """Approve (or reject) the pending proposal of a case as `approver_id` (an id from the directory)."""
    from .steps import Deps

    store = store or default_store()
    state = load_state(case_id, store)
    if state.report.proposal is None:
        raise ValueError(f"case '{case_id}' has no proposal to approve")
    approval = pg_tools.make_approval(world.principal(approver_id), state.report.proposal, decision)
    deps = Deps(**dep_overrides)
    if engine == "maf":
        return _maf().resume_graph_sync(case_id, approval, deps=deps, store=store, maf_storage=maf_storage)
    return resume(case_id, approval=approval, deps=deps, store=store)


def run_crash_and_resume(*, engine: str = "plain", approver_id: str = "mp.vikram", store: Optional[CheckpointStore] = None,
                         maf_storage: Any = None, case_id: str = "CASE-mid_run_crash") -> dict:
    """Day 4 M1 demo: crash before check_telemetry -> resume -> approve with a crash right AFTER the simulated
    execution (before it is recorded) -> resume. Returns the reports and the work-order lines written."""
    store = store or default_store()
    if engine == "maf" and maf_storage is None:
        from agent_framework import InMemoryCheckpointStorage

        maf_storage = InMemoryCheckpointStorage()
    out: dict[str, Any] = {"crashes": []}
    try:
        run_scenario("mid_run_crash", engine=engine, store=store, case_id=case_id, maf_storage=maf_storage)
    except SimulatedCrash as e:
        out["crashes"].append(str(e))
    out["after_first_resume"] = resume_case(case_id, engine=engine, store=store, maf_storage=maf_storage)
    try:
        approve_case(case_id, approver_id, engine=engine, store=store, maf_storage=maf_storage, crash_at="after_execute")
    except SimulatedCrash as e:
        out["crashes"].append(str(e))
    state = load_state(case_id, store)
    if engine == "maf":
        final = approve_case(case_id, approver_id, engine="maf", store=store, maf_storage=maf_storage) \
            if not state.halted else resume_case(case_id, store=store)
    else:
        final = approve_case(case_id, approver_id, store=store) if not state.halted else resume_case(case_id, store=store)
    out["final"] = final
    key = final.proposal.content_hash() if final.proposal else None
    out["work_orders_for_proposal"] = [r for r in work_order_lines() if key and r.get("proposal_hash") == key]
    return out


def work_order_lines() -> list[dict]:
    import json
    from pathlib import Path

    from pg_common.config import get_settings

    p = Path(get_settings().state_dir) / "work_orders.jsonl"
    if not p.exists():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _cost(rep: InvestigationReport) -> float:
    u = rep.usage
    return round(u.get("prompt_tokens", 0) / 1000 * PRICE_PER_1K["prompt"]
                 + u.get("completion_tokens", 0) / 1000 * PRICE_PER_1K["completion"], 6)


COMPARE_SCENARIOS = ("el03_false_rejects", "healthy_station", "incomplete_history", "tool_unavailable", "injected_note",
                     "unauthorised_request")


def compare_engines(scenarios: tuple[str, ...] = COMPARE_SCENARIOS, engines: tuple[str, ...] = ENGINES,
                    store: Optional[CheckpointStore] = None) -> list[dict]:
    """Same scenarios, each engine: task success, tool calls, LLM calls, tokens, latency, illustrative cost."""
    from ..checkpoints import MemoryCheckpointStore

    rows = []
    for name in scenarios:
        sc = SCENARIOS[name]
        for eng in engines:
            st = store or MemoryCheckpointStore()
            maf_storage = None
            if eng == "maf":
                from agent_framework import InMemoryCheckpointStorage

                maf_storage = InMemoryCheckpointStorage()
            t0 = time.perf_counter()
            rep = run_scenario(name, engine=eng, store=st, case_id=f"CMP-{name}-{eng}", maf_storage=maf_storage)
            wall = (time.perf_counter() - t0) * 1000
            action = rep.proposal.action if rep.proposal else None
            rows.append({"scenario": name, "engine": eng, "status": rep.status, "expected": sc.expected_status,
                         "action": action, "success": rep.status == sc.expected_status and action == sc.expected_action,
                         "tool_calls": rep.usage["tool_calls"], "retries": rep.usage["retries"],
                         "llm_calls": rep.usage["llm_calls"],
                         "tokens": rep.usage["prompt_tokens"] + rep.usage["completion_tokens"],
                         "latency_ms": round(wall, 1), "cost_usd_illustrative": _cost(rep),
                         "refused_actions": len(rep.denied_actions)})
    return rows


def format_table(rows: list[dict]) -> str:
    cols = ["scenario", "engine", "status", "success", "action", "tool_calls", "retries", "llm_calls", "tokens",
            "latency_ms", "cost_usd_illustrative"]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |")
    return "\n".join(lines)
