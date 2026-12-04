"""Day 4 M1 - recovery trace and pattern comparison. Yours: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d4m1_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("recovery_lab")


@pytest.fixture(autouse=True)
def _iso(isolated_state, monkeypatch):
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")      # deterministic knowledge source for the checks
    from pg_common import tools
    from pg_common.tracing import init_tracing

    tools.clear_faults()
    init_tracing("pg-lab-test", trace_dir=str(isolated_state / ".traces"))
    yield isolated_state


class Crash(Exception):
    pass


def _proposal_and_approval():
    from pg_common import tools, world

    p = world.principals()
    prop = tools.proposal_from_result(tools.propose_work_order(p["agent.investigator"], "EL-03", "clean_camera_lens",
                                                                "lens cleaning overdue; exposure drift on shift B"))
    return p, prop, tools.make_approval(p["mp.vikram"], prop)


def test_done_is_never_repeated(isolated_state):
    led = lab.Ledger(isolated_state / "ledger.json")
    calls = []
    r1 = lab.run_side_effect_once(led, "k1", lambda k: calls.append(k) or {"work_order_id": "WO-1"})
    r2 = lab.run_side_effect_once(led, "k1", lambda k: calls.append(k) or {"work_order_id": "WO-2"})
    assert r1 == r2 == {"work_order_id": "WO-1"} and calls == ["k1"]
    assert led.read()["k1"]["status"] == "done"


def test_crash_between_execute_and_record_creates_one_work_order(isolated_state):
    from pg_agents.workflow import work_order_lines
    from pg_common import tools

    p, prop, appr = _proposal_and_approval()
    led = lab.Ledger(isolated_state / "ledger.json")

    def execute_then_crash(key):
        tools.execute_work_order(p["mp.vikram"], prop, appr)
        raise Crash("process died after the side effect")

    with pytest.raises(Crash):
        lab.run_side_effect_once(led, prop.content_hash(), execute_then_crash)
    assert led.read()[prop.content_hash()]["status"] == "intent"            # write-ahead happened first
    res = lab.run_side_effect_once(led, prop.content_hash(),
                                   lambda k: tools.execute_work_order(p["mp.vikram"], prop, appr).data)
    assert res["duplicate"] is True and len(work_order_lines()) == 1


def test_workflow_crash_and_resume():
    from pg_agents.workflow import run_crash_and_resume

    out = run_crash_and_resume(engine="plain")
    assert len(out["crashes"]) == 2 and out["final"].status == "completed"
    assert len(out["work_orders_for_proposal"]) == 1


def test_pattern_comparison_same_scenarios():
    from pg_agents.workflow import compare_engines

    rows = compare_engines()
    assert {r["engine"] for r in rows} == {"plain", "maf", "agent"}
    assert all(r["success"] for r in rows), [r for r in rows if not r["success"]]
    el03 = {r["engine"]: r for r in rows if r["scenario"] == "el03_false_rejects"}
    assert el03["plain"]["tokens"] == 0 and el03["agent"]["tokens"] > 0 and el03["agent"]["llm_calls"] == 5
