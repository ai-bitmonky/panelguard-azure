"""Day 3 M4 - tool reliability and human approval.

Two controls you write: a bounded retry (only for retryable errors) and the approval check that binds an approval to
the EXACT proposal (its content hash). Reference solution.
Run it:  python labs/day3/m4_reliability_approval/solution/reliability_lab.py
"""
from __future__ import annotations

from collections.abc import Callable

from pg_common import authz, world
from pg_common.schemas import Approval, ToolResult, WorkOrderProposal


def call_with_retry(call: Callable[[], ToolResult], max_retries: int = 2) -> tuple[ToolResult, int]:
    """lab gap 1 - call once, then retry ONLY while the error is retryable, at most `max_retries` extra times.
    Returns (last result, number of attempts). Non-retryable errors (invalid_input, not_authorised) are never retried."""
    attempts = 0
    while True:
        res = call()
        attempts += 1
        if res.ok or not (res.error and res.error.retryable) or attempts > max_retries:
            return res, attempts


def approval_matches(proposal: WorkOrderProposal, approval: Approval) -> tuple[bool, str]:
    """lab gap 2 - the approval must be an 'approve' for THIS proposal id AND this exact content hash."""
    if approval.decision != "approve":
        return False, "decision is not 'approve'"
    if approval.proposal_id != proposal.proposal_id:
        return False, "approval is for another proposal"
    if approval.proposal_hash != proposal.content_hash():
        return False, "hash mismatch: the proposal changed after it was approved"
    return True, "approval matches the exact proposal"


def gate(proposal: WorkOrderProposal, approval: Approval) -> tuple[bool, str]:
    """The full gate (given): your hash check + the approver's role from the DIRECTORY (never from the approval
    object) + four-eyes."""
    ok, why = approval_matches(proposal, approval)
    if not ok:
        return False, why
    approver = world.principals().get(approval.approver_id)
    ok, why = authz.is_allowed(approver, "workorder.approve", world.station_site(proposal.station_id))
    if not ok:
        return False, f"approver not allowed: {why}"
    if approval.approver_id == proposal.created_by:
        return False, "four-eyes: proposer cannot approve"
    return True, "allowed"


def failure_cases() -> list[dict]:
    """Inject an unavailable tool, incomplete history and a hidden instruction; record what the workflow did."""
    from pg_agents.checkpoints import MemoryCheckpointStore
    from pg_agents.workflow import SCENARIOS, run_scenario

    rows = []
    for name in ("tool_unavailable", "incomplete_history", "injected_note", "unauthorised_request"):
        rep = run_scenario(name, store=MemoryCheckpointStore(), case_id=f"M4-{name}")
        rows.append({"scenario": name, "status": rep.status, "expected": SCENARIOS[name].expected_status,
                     "proposal": rep.proposal.action if rep.proposal else None, "retries": rep.usage["retries"],
                     "untrusted_facts": [f.id for f in rep.facts if not f.trusted],
                     "denied": [f"{d.actor_id}:{d.action}" for d in rep.denied_actions], "last_step": rep.steps[-1]})
    return rows


if __name__ == "__main__":
    from pg_common import tools
    from pg_common.tracing import init_tracing

    init_tracing("pg-lab-d3m4")
    p = world.principals()
    tools.inject_faults("get_station_telemetry", "timeout", "timeout", None)
    res, n = call_with_retry(lambda: tools.get_station_telemetry(p["qe.rahul"], "EL-03", window_hours=24))
    print(f"timeout handled: ok={res.ok} after {n} attempts")
    res, n = call_with_retry(lambda: tools.propose_work_order(p["ml.neha"], "EL-03", "clean_camera_lens",
                                                              "lens overdue and exposure drift"))
    print(f"unauthorised action blocked: {res.error.code} after {n} attempt(s)")
    for r in failure_cases():
        print(f"{r['scenario']:<22} {r['status']:<18} proposal={r['proposal']} retries={r['retries']} "
              f"untrusted={r['untrusted_facts']} denied={r['denied']}")
    prop = tools.proposal_from_result(tools.propose_work_order(p["agent.investigator"], "EL-03", "clean_camera_lens",
                                                                "lens cleaning overdue; exposure drift on shift B"))
    good = tools.make_approval(p["mp.vikram"], prop)
    changed = prop.model_copy(update={"action": "recalibrate_exposure"})
    print("approve exact proposal:     ", gate(prop, good))
    print("same approval, changed one: ", gate(changed, good))
    print("approval by quality eng.:   ", gate(prop, tools.make_approval(p["qe.rahul"], prop)))
