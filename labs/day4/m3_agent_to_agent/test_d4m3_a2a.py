"""Day 4 M3 - tests for collaboration.py. Default target: solution/. Check your own work: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

from pg_agents.a2a import run_two_agent
from pg_common.schemas import AgentMessage, InvestigationCase

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d4m3_{TARGET}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


lab = _load("collaboration")
RULES = {"deadline_rule": lab.deadline_rule, "conflict_rule": lab.conflict_rule}


def _msg(kind, **payload):
    return AgentMessage(message_id="m", correlation_id="c", sender="knowledge-agent", recipient="investigation-agent",
                        kind=kind, payload=payload)


def _case(principals):
    return InvestigationCase(case_id="CASE-LAB", part_id="C-0001-01", station_id="EL-03", batch_id="B-2026-11-29-B",
                             product_variant="poly", requested_by=principals["qe.rahul"])


def test_deadline_rule():
    assert lab.deadline_rule(_msg("result", answer="x"), 1) == "use"
    assert lab.deadline_rule(_msg("error", code="timeout", retryable=True), 1) == "retry"
    assert lab.deadline_rule(_msg("error", code="timeout", retryable=True), 2) == "escalate"
    assert lab.deadline_rule(_msg("error", code="not_authorised", retryable=False), 1) == "escalate"
    assert lab.deadline_rule(_msg("cancel"), 1) == "escalate"


def test_conflict_rule():
    ok = {"citations": [{"doc_id": "IC-EL-001"}], "abstained": False, "conflicts": []}
    assert lab.conflict_rule(ok) is None
    assert "conflict" in lab.conflict_rule({**ok, "conflicts": ["Rev B 15 mm vs Rev C 10 mm"]})
    assert lab.conflict_rule({**ok, "abstained": True, "abstain_reason": "not_authorised"})
    assert lab.conflict_rule({**ok, "citations": []})


def test_collaboration_with_your_rules(principals):
    rep, _ = run_two_agent(_case(principals), **RULES)
    assert rep.status == "awaiting_approval" and rep.proposal.action == "clean_camera_lens"
    rep, c = run_two_agent(_case(principals), revision_in_use="B", **RULES)
    assert rep.status == "escalated" and rep.proposal is None
    rep, c = run_two_agent(_case(principals), knowledge_delay_s=5.0, **RULES)
    assert [m.kind for m in c.bus.messages] == ["task", "error", "task", "error"] and rep.status == "escalated"


def test_lab_report(tmp_path):
    rep = lab.run_lab(tmp_path)
    assert rep["summary"]["two_agent"]["success_rate"] == 1.0 and rep["summary"]["single_workflow"]["success_rate"] == 1.0
    assert (tmp_path / "interaction_record.json").exists() and "Verdict" in (tmp_path / "delegation_comparison.md").read_text(encoding="utf-8")
