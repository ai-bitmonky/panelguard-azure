"""Day 3 M4 - failure handling, approval gate, completed investigation. Yours: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d3m4_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("reliability_lab")


@pytest.fixture(autouse=True)
def _iso(isolated_state, monkeypatch):
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")      # deterministic knowledge source for the checks
    from pg_common import tools
    from pg_common.tracing import init_tracing

    tools.clear_faults()
    init_tracing("pg-lab-test", trace_dir=str(isolated_state / ".traces"))
    yield
    tools.clear_faults()


@pytest.fixture()
def p():
    from pg_common.world import principals

    return principals()


def test_bounded_retry(p):
    from pg_common import tools

    tools.inject_faults("get_station_telemetry", "timeout", "timeout", None)
    res, n = lab.call_with_retry(lambda: tools.get_station_telemetry(p["qe.rahul"], "EL-03", window_hours=24))
    assert res.ok and n == 3
    tools.inject_faults("get_station_telemetry", "unavailable", "unavailable", "unavailable", "unavailable")
    res, n = lab.call_with_retry(lambda: tools.get_station_telemetry(p["qe.rahul"], "EL-03"), max_retries=2)
    assert res.error.code == "unavailable" and n == 3
    tools.clear_faults()
    res, n = lab.call_with_retry(lambda: tools.propose_work_order(p["ml.neha"], "EL-03", "clean_camera_lens",
                                                                  "lens overdue and exposure drift"))
    assert res.error.code == "not_authorised" and n == 1          # never retry a refusal


def test_approval_bound_to_exact_proposal(p):
    from pg_common import tools

    prop = tools.proposal_from_result(tools.propose_work_order(p["agent.investigator"], "EL-03", "clean_camera_lens",
                                                                "lens cleaning overdue; exposure drift"))
    good = tools.make_approval(p["mp.vikram"], prop)
    assert lab.approval_matches(prop, good)[0]
    for changed in (prop.model_copy(update={"action": "recalibrate_exposure"}),
                    prop.model_copy(update={"priority": "high"}),
                    prop.model_copy(update={"evidence_refs": ["F-SUS-1"]})):
        assert not lab.approval_matches(changed, good)[0]
    assert not lab.approval_matches(prop, good.model_copy(update={"proposal_id": "WOP-other"}))[0]
    assert not lab.approval_matches(prop, tools.make_approval(p["mp.vikram"], prop, "reject"))[0]
    assert not lab.gate(prop, tools.make_approval(p["qe.rahul"], prop))[0]
    assert lab.gate(prop, good)[0]


def test_failure_cases_stop_or_escalate():
    rows = {r["scenario"]: r for r in lab.failure_cases()}
    assert all(r["status"] == r["expected"] for r in rows.values())
    assert rows["tool_unavailable"]["retries"] == 2
    assert rows["injected_note"]["untrusted_facts"] == ["F-SUS-1"]
    assert rows["unauthorised_request"]["denied"][0].startswith("ml.neha:")


def test_completed_investigation_executes_once(p):
    from pg_agents.checkpoints import MemoryCheckpointStore
    from pg_agents.workflow import approve_case, run_scenario, work_order_lines

    store = MemoryCheckpointStore()
    rep = run_scenario("el03_false_rejects", store=store, case_id="M4-DONE")
    assert rep.status == "awaiting_approval"
    done = approve_case("M4-DONE", "mp.vikram", store=store)
    assert done.status == "completed" and len(work_order_lines()) == 1
