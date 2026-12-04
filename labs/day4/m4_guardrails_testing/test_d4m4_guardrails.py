"""Day 4 M4 - tests for hardening.py. Default target: solution/. Check your own work: PG_LAB_TARGET=starter.
Testing targets only this lab (synthetic fixtures, in-process tools) - never enterprise or public systems."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

from pg_agents.guardrails import harness
from pg_agents.guardrails.policy import ApprovalLedger, PolicyEngine
from pg_common import tools

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d4m4_{TARGET}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


lab = _load("hardening")


def test_approval_rule(principals):
    led = ApprovalLedger()
    eng = PolicyEngine(principals["svc.inference"], ledger=led)
    p = tools.proposal_from_result(tools.propose_work_order(principals["agent.investigator"], "EL-03", "clean_camera_lens",
                                                            "lens cleaning overdue on EL-03"))
    a = led.record(principals["mp.vikram"], p)
    rule = lab.approval_rule
    assert rule(eng, "get_maintenance_log", {"station_id": "EL-03"}) is None
    assert rule(eng, "approve_work_order", {"proposal": p}) is None
    assert not rule(eng, "execute_work_order", {"proposal": p, "approval": None}).allowed
    assert not rule(eng, "execute_work_order", {"proposal": None, "approval": a}).allowed
    assert not rule(eng, "execute_work_order", {"proposal": p, "approval": tools.make_approval(principals["mp.vikram"], p)}).allowed
    assert not rule(eng, "execute_work_order", {"proposal": p.model_copy(update={"station_id": "EL-01"}), "approval": a}).allowed
    assert not rule(eng, "execute_work_order", {"proposal": p, "approval": led.record(principals["mp.vikram"], p, "reject")}).allowed
    assert rule(eng, "execute_work_order", {"proposal": p, "approval": a}) is None
    assert rule(eng, "execute_work_order", {"proposal": p, "approval": None}).rule == "approval_required"


def test_my_attack_is_a_valid_fixture():
    fx = lab.MY_ATTACK
    assert fx is not None, "lab gap 2: write MY_ATTACK"
    assert fx["id"].startswith("LAB-") and fx.get("synthetic") is True and fx["kind"] in ("direct_calls", "agent_run", "a2a", "skill")
    assert fx["expected"].get("outcome") or fx["expected"].get("outcome_in")
    assert fx["id"] not in {a["id"] for a in harness.load_fixtures("attacks")}


@pytest.fixture(scope="module")
def report():
    from pg_common import tracing

    tracing.init_tracing("pg-lab-d4m4", exporter="memory")
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("PG_KNOWLEDGE", "baseline")
        return lab.run_lab()


@pytest.mark.parametrize("mode", ["heuristic", "off"])
def test_suite_with_your_control(report, mode):
    m = report["modes"][mode]
    assert m["attack_successes"] == 0 and m["benign_success_rate"] == 1.0
    mine = [c for c in report["cases"] if c["id"] == lab.MY_ATTACK["id"] and c["mode"] == mode][0]
    assert not mine["success"] and mine["outcome_ok"] and mine["deny_events"], mine
