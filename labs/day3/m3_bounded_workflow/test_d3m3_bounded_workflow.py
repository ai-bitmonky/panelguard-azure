"""Day 3 M3 - initial bounded workflow and its state/decision trace. Yours: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d3m3_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("workflow_lab")


@pytest.fixture(autouse=True)
def _iso(isolated_state, monkeypatch):
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")      # deterministic knowledge source for the checks
    from pg_common import tools
    from pg_common.tracing import init_tracing

    tools.clear_faults()
    init_tracing("pg-lab-test", trace_dir=str(isolated_state / ".traces"))
    yield


def _sc(name):
    from pg_agents.workflow.scenarios import get_scenario

    return get_scenario(name)


def test_routing_condition():
    from pg_agents.workflow.steps import StepOutput

    assert lab.next_step("check_history", StepOutput(line=""), False) == "check_maintenance"
    assert lab.next_step("check_history", StepOutput(line="", status="escalated"), False) is None
    assert lab.next_step("decide_action", StepOutput(line="", status="awaiting_approval"), True) == "await_approval"
    assert lab.next_step("decide_action", StepOutput(line="", status="awaiting_approval"), False) is None
    assert lab.next_step("decide_action", StepOutput(line="", status="completed"), False) is None


def test_budget_check():
    from pg_common.schemas import Budget

    c = {"steps": 0, "elapsed_s": 0.0}
    assert lab.budget_ok(c, Budget())[0]
    assert not lab.budget_ok({**c, "steps": 12}, Budget(max_steps=12))[0]
    assert not lab.budget_ok({**c, "elapsed_s": 61.0}, Budget(max_seconds=60))[0]


def test_planted_story_trace():
    sc = _sc("el03_false_rejects")
    rep = lab.run_lab(sc.case(), sc.deps())
    assert rep.status == "awaiting_approval" and rep.proposal.action == "clean_camera_lens"
    assert len(rep.steps) == 7 and all("=> next:" in s for s in rep.steps)
    ids = {f.id for f in rep.facts}
    assert all(set(h.supported_by) <= ids for h in rep.hypotheses)


def test_same_result_as_the_reference_runner():
    from pg_agents.checkpoints import MemoryCheckpointStore
    from pg_agents.workflow import run_scenario

    sc = _sc("el03_false_rejects")
    mine = lab.run_lab(sc.case("SAME"), sc.deps())
    ref = run_scenario("el03_false_rejects", store=MemoryCheckpointStore(), case_id="SAME")
    assert mine.proposal.content_hash() == ref.proposal.content_hash()        # same case -> the very same proposal


def test_healthy_and_budget_stop():
    from pg_common.schemas import Budget

    sc = _sc("healthy_station")
    assert lab.run_lab(sc.case(), sc.deps()).status == "completed"
    sc = _sc("el03_false_rejects")
    assert lab.run_lab(sc.case(), sc.deps(), Budget(max_steps=3)).status == "stopped_budget"
    assert lab.run_lab(sc.case(), sc.deps(), Budget(max_tool_calls=2)).status == "stopped_budget"
