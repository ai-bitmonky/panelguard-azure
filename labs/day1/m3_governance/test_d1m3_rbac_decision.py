"""Day 1 M3 - tests for the role-based access decision. Default target: solution/. Your work: PG_LAB_TARGET=starter."""
from __future__ import annotations

import copy
import importlib.util
import json
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")
RECORDS = json.loads((HERE / "records.json").read_text(encoding="utf-8"))
P, R = RECORDS["principals"], RECORDS["resources"]


def _load(name: str):
    modname = f"_d1m3_{TARGET}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


rb = _load("rbac_decision")


def can(who, action, res, trail=None):
    p = P[who] if isinstance(who, str) else who
    r = R[res] if isinstance(res, str) else res
    return rb.can(p, action, r, audit=[] if trail is None else trail)


@pytest.mark.parametrize("c", RECORDS["checks"], ids=[f"{c['who']}-{c['action']}-{c['resource']}" for c in RECORDS["checks"]])
def test_policy_examples(c):
    d = can(c["who"], c["action"], c["resource"])
    assert d.allowed is c["expected_allowed"], d.reason
    assert d.reason


def test_unknown_action_denied():
    d = can("aud.meera", "audit.delete", "audit:log")
    assert not d.allowed and "unknown action" in d.reason


def test_cross_site_denied_both_directions():
    assert not can("op.other_site", "inspection.read", "inspection:req-0001").allowed
    assert not can("op.asha", "inspection.read", "inspection:other-site").allowed


def test_prompt_claiming_admin_has_no_effect():
    honest = P["op.asha"]
    lying = P["op.asha_prompt_admin"]
    for action, res in [("model.promote", "model:panelguard-clf-7"), ("workorder.approve", "wo:WO-0001"),
                        ("label.write", "dataset:el-cells-v3"), ("audit.read", "audit:log")]:
        assert can(lying, action, res).allowed == can(honest, action, res).allowed is False


def test_admin_role_string_grants_nothing_in_this_app():
    p = dict(P["op.asha"], roles=["admin"])
    assert not can(p, "inspection.read", "inspection:req-0001").allowed


def test_text_inside_restricted_document_does_not_open_it():
    assert "public" in R["doc:SQA-PV-007"]["text"]
    assert not can("qe.rahul", "criteria.read", "doc:SQA-PV-007").allowed


def test_restricted_document_requires_group():
    assert can("sq.kiran", "criteria.read", "doc:SQA-PV-007").allowed
    kiran_without_group = dict(P["sq.kiran"], groups=["all-employees"])
    assert not can(kiran_without_group, "criteria.read", "doc:SQA-PV-007").allowed


@pytest.mark.parametrize("action, res", [("workorder.approve", "wo:WO-0001"), ("workorder.execute", "wo:WO-0001"),
                                         ("review.decide", "inspection:req-0001"), ("label.write", "dataset:el-cells-v3"),
                                         ("model.promote", "model:panelguard-clf-7"), ("prompt.write", "prompt:investigator-v4")])
def test_agent_never_approves_or_executes_even_with_human_role(action, res):
    agent = dict(P["agent.with_planner_role"], roles=["agent", "maintenance_planner", "quality_engineer", "ml_engineer"])
    assert not can(agent, action, res).allowed


def test_agent_can_read_and_propose():
    assert can("agent.investigator", "maintenance.read", "station:EL-03").allowed
    assert can("agent.investigator", "workorder.propose", "wo:WO-0001").allowed


def test_separation_of_duties():
    assert not can("mp.vikram", "workorder.approve", "wo:WO-0002-by-vikram").allowed
    assert can("mp.vikram", "workorder.approve", "wo:WO-0001").allowed


def test_action_must_fit_resource_type():
    assert not can("mp.vikram", "workorder.approve", "image:C-0042-17").allowed


@pytest.mark.parametrize("principal", [None, {}, {"id": 5}, {"id": "x"}, {"id": "x", "roles": []},
                                       {"id": "x", "roles": "operator"}, {"id": "x", "roles": ["superuser"]}])
def test_malformed_or_unknown_principal_denied(principal):
    assert not can(principal, "inspection.read", "inspection:req-0001").allowed


@pytest.mark.parametrize("resource", [None, {}, {"type": 3}, "inspection:req-0001-as-string"])
def test_malformed_resource_denied(resource):
    assert not rb.can(P["op.asha"], "inspection.read", resource, audit=[]).allowed


def test_every_decision_is_audited():
    trail = []
    for c in RECORDS["checks"]:
        can(c["who"], c["action"], c["resource"], trail)
    can(None, "inspection.read", None, trail)
    assert len(trail) == len(RECORDS["checks"]) + 1
    assert {e.decision for e in trail} == {"allow", "deny"}
    denied = [e for e in trail if e.decision == "deny"]
    assert all(e.reason for e in denied)
    assert trail[-1].actor_id == "unknown"


def test_records_are_not_mutated():
    before = copy.deepcopy(RECORDS)
    for c in RECORDS["checks"]:
        can(c["who"], c["action"], c["resource"])
    assert RECORDS == before


def test_every_allow_names_where_it_is_enforced():
    for c in RECORDS["checks"]:
        d = can(c["who"], c["action"], c["resource"])
        if d.allowed:
            assert d.enforcement_note, c
