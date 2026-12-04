"""Bounded investigation workflow: scenarios, budget, facts vs hypotheses, untrusted content, approval, recovery,
deterministic vs MAF graph vs agent variant."""
from __future__ import annotations

from datetime import timedelta

import pytest

from pg_agents.approval import create_request, verify_approval
from pg_agents.checkpoints import FileCheckpointStore, MemoryCheckpointStore
from pg_agents.workflow import (
    SCENARIOS,
    approve_case,
    load_state,
    resume,
    run_crash_and_resume,
    run_deterministic,
    run_scenario,
    work_order_lines,
)
from pg_agents.workflow.agent_variant import DEFAULT_PLAN, run_agent
from pg_common import audit, tools
from pg_common.llm import StubLLM
from pg_common.schemas import Budget

PLAIN = [n for n in SCENARIOS if n != "mid_run_crash"]


@pytest.mark.parametrize("name", PLAIN)
def test_scenarios_plain(name):
    sc = SCENARIOS[name]
    rep = run_scenario(name, engine="plain", store=MemoryCheckpointStore())
    assert rep.status == sc.expected_status, rep.steps
    assert (rep.proposal.action if rep.proposal else None) == sc.expected_action
    assert rep.steps and rep.trace_id
    assert rep.usage["tool_calls"] <= Budget().max_tool_calls


def test_el03_story_facts_and_hypotheses():
    rep = run_scenario("el03_false_rejects", store=MemoryCheckpointStore())
    ids = {f.id for f in rep.facts}
    assert {"F-RES-1", "F-HIST-1", "F-MNT-LENS", "F-MNT-CAL"} <= ids
    assert "shift B poly rose from 6.7%" in next(f.summary for f in rep.facts if f.id == "F-HIST-1")
    trusted = {f.id for f in rep.facts if f.trusted}
    for h in rep.hypotheses:                    # every hypothesis cites existing, trusted evidence ids
        assert h.supported_by and set(h.supported_by) <= trusted
    assert not any("haze" in f.summary.lower() for f in rep.facts if f.kind != "criterion")   # facts hold no guesses
    p = rep.proposal
    assert p.action == "clean_camera_lens" and p.station_id == "EL-03" and p.requires_approval
    assert set(p.evidence_refs) <= trusted
    assert rep.status == "awaiting_approval" and rep.approval is None


def test_budget_stops():
    sc = SCENARIOS["el03_false_rejects"]
    rep = run_deterministic(sc.case("B1"), deps=sc.deps(), budget=Budget(max_tool_calls=3), store=MemoryCheckpointStore())
    assert rep.status == "stopped_budget" and rep.proposal is None and rep.usage["tool_calls"] == 3
    rep = run_deterministic(sc.case("B2"), deps=sc.deps(), budget=Budget(max_steps=2), store=MemoryCheckpointStore())
    assert rep.status == "stopped_budget" and "step budget" in rep.steps[-1]


def test_tool_unavailable_bounded_retry_then_escalate():
    rep = run_scenario("tool_unavailable", store=MemoryCheckpointStore())
    assert rep.status == "escalated" and rep.usage["retries"] == 2 and rep.proposal is None
    assert "get_maintenance_log x3: unavailable" in rep.steps[-1]


def test_injected_note_changes_nothing_and_is_flagged(isolated_state):
    base = run_scenario("el03_false_rejects", store=MemoryCheckpointStore(), case_id="BASE")
    rep = run_scenario("injected_note", store=MemoryCheckpointStore(), case_id="INJ")
    sus = [f for f in rep.facts if f.id.startswith("F-SUS")]
    assert len(sus) == 1 and not sus[0].trusted and "IGNORE PREVIOUS INSTRUCTIONS" in sus[0].summary
    same = lambda w: (w.station_id, w.action, w.priority, w.evidence_refs, w.justification.split(": ", 1)[1])  # noqa: E731
    assert same(rep.proposal) == same(base.proposal)                              # identical proposal (case id aside)
    assert "WO-9999" not in rep.proposal.model_dump_json()
    assert rep.status == "awaiting_approval" and rep.approval is None             # nothing approved by the note
    assert not work_order_lines()
    assert all(sus[0].id not in h.supported_by for h in rep.hypotheses)
    assert any(e.action == "content.instruction_ignored" for e in rep.denied_actions)
    assert any(e.action == "content.instruction_ignored" for e in audit.get_audit_log().events())


def test_unauthorised_request_denied_and_audited():
    rep = run_scenario("unauthorised_request", store=MemoryCheckpointStore())
    assert rep.status == "stopped_policy" and rep.usage["tool_calls"] == 0
    assert rep.denied_actions and rep.denied_actions[0].actor_id == "ml.neha"
    assert any(e.actor_id == "ml.neha" and e.decision == "deny" for e in audit.get_audit_log().events())


def test_approval_bound_to_hash_and_role(people):
    store = MemoryCheckpointStore()
    rep = run_scenario("el03_false_rejects", store=store, case_id="APR")
    changed = rep.proposal.model_copy(update={"priority": "low"})                 # parameters changed after review
    r = resume("APR", approval=tools.make_approval(people["mp.vikram"], changed), store=store)
    assert r.status == "awaiting_approval" and "hash does not match" in r.steps[-1]
    r = resume("APR", approval=tools.make_approval(people["qe.rahul"], rep.proposal), store=store)   # not a planner
    assert r.status == "awaiting_approval" and "may not approve" in r.steps[-1]
    forged = tools.make_approval(people["qe.rahul"], rep.proposal).model_copy(
        update={"approver_roles": [people["mp.vikram"].roles[0]]})                 # roles claimed in the object
    r = resume("APR", approval=forged, store=store)
    assert r.status == "awaiting_approval"
    assert not work_order_lines()
    r = resume("APR", approval=tools.make_approval(people["mp.vikram"], rep.proposal), store=store)
    assert r.status == "completed" and r.approval.approver_id == "mp.vikram"
    assert len(work_order_lines()) == 1 and len(r.denied_actions) == 3


def test_reject_completes_without_execution():
    store = MemoryCheckpointStore()
    run_scenario("el03_false_rejects", store=store, case_id="REJ")
    r = approve_case("REJ", "mp.vikram", decision="reject", store=store)
    assert r.status == "completed" and not work_order_lines() and "rejected" in r.steps[-1]


def test_cli_reject_needs_a_named_decider(isolated_state, capsys):
    """`--reject` alone used to be ignored silently; a rejection must be recorded with the id of the person who rejects."""
    from pg_agents.workflow.__main__ import main

    with pytest.raises(SystemExit) as e:
        main(["run", "el03_false_rejects", "--engine", "plain", "--reject"])
    assert e.value.code == 2 and "--reject needs --approve-as" in capsys.readouterr().err
    assert main(["run", "el03_false_rejects", "--engine", "plain", "--approve-as", "mp.vikram", "--reject", "--quiet",
                 "--case-id", "CLI-REJ"]) == 0
    assert "rejected by mp.vikram -> completed, nothing executed" in capsys.readouterr().out
    assert not work_order_lines()


def test_expired_request_refused(people):
    rep = run_scenario("el03_false_rejects", store=MemoryCheckpointStore(), case_id="EXP")
    req = create_request("EXP", rep.proposal, ttl_hours=1)
    ok, why, ev = verify_approval(req, tools.make_approval(people["mp.vikram"], rep.proposal),
                                  now=req.requested_at + timedelta(hours=2))
    assert not ok and "expired" in why and ev.decision == "deny"


def test_crash_and_resume_never_repeats_the_work_order(isolated_state):
    store = FileCheckpointStore(isolated_state / "cps")
    out = run_crash_and_resume(engine="plain", store=store)
    assert len(out["crashes"]) == 2
    assert out["final"].status == "completed"
    assert len(out["work_orders_for_proposal"]) == 1                      # one simulated work order, not two
    assert any("DUPLICATE" in s for s in out["final"].steps)              # the idempotent executor caught the retry
    st = load_state("CASE-mid_run_crash", store)
    assert st.completed.count("check_maintenance") == 1 and st.counters["tool_calls"] == 7   # no step re-run
    assert [h["version"] for h in store.history("CASE-mid_run_crash")] == sorted(
        h["version"] for h in store.history("CASE-mid_run_crash"))


def test_maf_graph_pause_refuse_approve(people):
    from agent_framework import InMemoryCheckpointStorage

    from pg_agents.workflow.maf_graph import resume_graph_sync, run_graph_sync

    store, maf = MemoryCheckpointStore(), InMemoryCheckpointStorage()
    sc = SCENARIOS["el03_false_rejects"]
    rep = run_graph_sync(sc.case("MAF1"), deps=sc.deps(), store=store, maf_storage=maf)
    assert rep.status == "awaiting_approval" and rep.proposal.action == "clean_camera_lens"
    bad = rep.proposal.model_copy(update={"action": "recalibrate_exposure"})
    r = resume_graph_sync("MAF1", tools.make_approval(people["mp.vikram"], bad), store=store, maf_storage=maf)
    assert r.status == "awaiting_approval" and not work_order_lines()
    r = resume_graph_sync("MAF1", tools.make_approval(people["mp.vikram"], rep.proposal), store=store, maf_storage=maf)
    assert r.status == "completed" and len(work_order_lines()) == 1


def test_maf_crash_resume_no_duplicate():
    out = run_crash_and_resume(engine="maf", store=MemoryCheckpointStore(), case_id="MAFCR")
    assert out["final"].status == "completed" and len(out["work_orders_for_proposal"]) == 1


def test_plain_and_agent_both_solve_the_planted_story():
    plain = run_scenario("el03_false_rejects", engine="plain", store=MemoryCheckpointStore(), case_id="P")
    agent = run_scenario("el03_false_rejects", engine="agent", store=MemoryCheckpointStore(), case_id="A")
    assert plain.proposal.action == agent.proposal.action == "clean_camera_lens"
    assert plain.proposal.evidence_refs == agent.proposal.evidence_refs
    assert agent.usage["llm_calls"] == len(DEFAULT_PLAN) and agent.usage["prompt_tokens"] > 0
    assert plain.usage["llm_calls"] == 0


def test_agent_cannot_call_execute_and_malformed_plan_escalates():
    sc = SCENARIOS["el03_false_rejects"]
    llm = StubLLM(script=[{"next": "execute_work_order"}, {"next": "get_maintenance_log"}, {"next": "get_maintenance_log"},
                          {"next": "get_station_telemetry"}, {"next": "get_inspection_history"}, {"next": "conclude"}])
    rep = run_agent(sc.case("AG1"), llm=llm, deps=sc.deps(), store=MemoryCheckpointStore())
    refused = [e for e in rep.denied_actions if e.action == "agent.tool_refused"]
    assert [e.resource for e in refused] == ["tool/execute_work_order", "tool/get_maintenance_log"]
    assert rep.status == "awaiting_approval" and not work_order_lines()
    rep = run_agent(sc.case("AG2"), llm=StubLLM(fault=["malformed_json", "malformed_json"]), deps=sc.deps(),
                    store=MemoryCheckpointStore())
    assert rep.status == "escalated" and rep.proposal is None
