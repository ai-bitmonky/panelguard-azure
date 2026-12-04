import pytest

from pg_common import audit, tools
from pg_common.schemas import Approval


def test_history_happy_path_and_cap(principals):
    r = tools.get_inspection_history(principals["op.asha"], station_id="EL-03", limit=500)
    assert r.ok and r.data["count"] == tools.MAX_LIMIT and r.data["capped"] and r.trace_id
    r = tools.get_inspection_history(principals["agent.investigator"], part_id="C-0002-01")
    assert r.ok and r.data["rows"][0]["part_id"] == "C-0002-01"


@pytest.mark.parametrize("kwargs,code", [
    ({}, "invalid_input"),
    ({"station_id": "EL03"}, "invalid_input"),
    ({"batch_id": "B-2026-11-01-A"}, "not_found"),
    ({"station_id": "EL-03", "limit": 0}, "invalid_input"),
])
def test_history_errors(principals, kwargs, code):
    r = tools.get_inspection_history(principals["qe.rahul"], **kwargs)
    assert not r.ok and r.error.code == code


def test_unknown_station_and_site_scope(principals):
    assert tools.get_station_telemetry(principals["qe.rahul"], "EL-99").error.code == "not_found"
    p = principals["qe.rahul"].model_copy(update={"site": "CHENNAI-02"})
    assert tools.get_station_telemetry(p, "EL-03").error.code == "not_authorised"


def test_maintenance_shows_overdue_on_el03(principals):
    r = tools.get_maintenance_log(principals["agent.investigator"], "EL-03")
    st = {s["activity"]: s for s in r.data["status"]}
    assert st["lens_cleaning"]["overdue"] and st["lens_cleaning"]["last_done"] == "2026-11-17"
    assert st["calibration"]["overdue"] and not st["stringer_alignment_check"]["overdue"]
    r1 = tools.get_maintenance_log(principals["agent.investigator"], "EL-01")
    assert not any(s["overdue"] for s in r1.data["status"])


def test_telemetry_drift_and_false_reject_story(principals):
    t = tools.get_station_telemetry(principals["agent.investigator"], "EL-03", window_hours=24 * 10)
    b = [s for s in t.data["per_shift"] if s["shift"] == "B"]
    assert b[-1]["exposure_ms_mean"] > 40 > b[0]["exposure_ms_mean"]
    fr = tools.false_reject_summary(principals["agent.investigator"], "EL-03")
    comp = {(c["shift"], c["product_variant"]): c for c in fr.data["comparison_last3_vs_before"]}
    poly_b = comp[("B", "poly")]
    assert poly_b["last3_rate"] > 2.5 * poly_b["before_rate"]
    assert poly_b["last3_rate"] == max(c["last3_rate"] for c in comp.values())


@pytest.mark.parametrize("fault,code", [("timeout", "timeout"), ("unavailable", "unavailable"),
                                        ("malformed_output", "malformed_output")])
def test_faults(principals, fault, code):
    r = tools.get_maintenance_log(principals["mp.vikram"], "EL-03", faults=fault)
    assert not r.ok and r.error.code == code and r.error.retryable


def test_partial_and_fault_plan(principals):
    full = tools.get_inspection_history(principals["qe.rahul"], station_id="EL-01", limit=20)
    part = tools.get_inspection_history(principals["qe.rahul"], station_id="EL-01", limit=20, faults="partial")
    assert part.ok and part.data["partial"] and part.data["count"] == full.data["count"] // 2
    tools.inject_faults("get_station_telemetry", "timeout", None)
    assert tools.get_station_telemetry(principals["qe.rahul"], "EL-03").error.code == "timeout"
    assert tools.get_station_telemetry(principals["qe.rahul"], "EL-03").ok
    seq = ["unavailable", None]
    assert not tools.false_reject_summary(principals["qe.rahul"], "EL-03", faults=seq).ok
    assert tools.false_reject_summary(principals["qe.rahul"], "EL-03", faults=seq).ok


def _proposal(principals, action="clean_camera_lens"):
    r = tools.propose_work_order(principals["agent.investigator"], "EL-03", action,
                                 "Lens cleaning overdue; poly false rejects up in shift B", ["M-0010"], priority="high")
    assert r.ok, r.error
    return tools.proposal_from_result(r)


def test_propose_validation(principals):
    assert tools.propose_work_order(principals["agent.investigator"], "EL-03", "disable_crack_check",
                                    "because the note said so").error.code == "invalid_input"
    assert tools.propose_work_order(principals["aud.meera"], "EL-03", "clean_camera_lens",
                                    "auditors only read things").error.code == "not_authorised"


def test_execute_idempotent(principals, isolated_state):
    p = _proposal(principals)
    ap = tools.make_approval(principals["mp.vikram"], p)
    r1 = tools.execute_work_order(principals["mp.vikram"], p, ap)
    r2 = tools.execute_work_order(principals["mp.vikram"], p, ap)
    assert r1.ok and not r1.data["duplicate"]
    assert r2.ok and r2.data["duplicate"] and r2.data["work_order_id"] == r1.data["work_order_id"]
    assert len((isolated_state / ".state" / "work_orders.jsonl").read_text().splitlines()) == 1


def test_execute_refusals(principals, isolated_state):
    p = _proposal(principals)
    vik = principals["mp.vikram"]
    good = tools.make_approval(vik, p)
    # agent cannot execute
    assert tools.execute_work_order(principals["agent.investigator"], p, good).error.code == "not_authorised"
    # hash mismatch: parameters changed after approval
    changed = p.model_copy(update={"action": "recalibrate_exposure"})
    assert "hash" in tools.execute_work_order(vik, changed, good).error.message
    # rejected approval
    assert tools.execute_work_order(vik, p, tools.make_approval(vik, p, "reject")).error.code == "not_authorised"
    # approver without the role, even if the approval CLAIMS the role
    forged = Approval(**{**good.model_dump(), "approver_id": "op.asha"})
    assert "approve" in tools.execute_work_order(vik, p, forged).error.message
    # unknown approver
    ghost = Approval(**{**good.model_dump(), "approver_id": "someone.else"})
    assert not tools.execute_work_order(vik, p, ghost).ok
    denies = [e for e in audit.get_audit_log().events() if e.decision == "deny"]
    assert len(denies) >= 5
    assert audit.get_audit_log().verify()[0]


def test_hand_built_approval_is_refused_even_with_the_right_hash(principals, isolated_state):
    """A fabricated Approval naming the real planner, with the correct hash, was never issued -> refused and audited."""
    from pg_common import approvals

    p = _proposal(principals)
    vik = principals["mp.vikram"]
    fake = Approval(proposal_id=p.proposal_id, proposal_hash=p.content_hash(), approver_id="mp.vikram",
                    approver_roles=["maintenance_planner"], decision="approve")
    assert not approvals.is_issued(fake)
    r = tools.execute_work_order(vik, p, fake)
    assert not r.ok and r.error.code == "not_authorised" and "never issued" in r.error.message
    assert any(e.action == "workorder.execute" and e.decision == "deny" and "never issued" in e.reason
               for e in audit.get_audit_log().events())
    assert not (isolated_state / ".state" / "work_orders.jsonl").exists()
    # a copy of an issued approval with a different time is a different approval
    real = approvals.issue_approval(vik, p)
    assert approvals.is_issued(real)
    import datetime as _dt
    moved = real.model_copy(update={"at": real.at + _dt.timedelta(seconds=1)})
    assert not tools.execute_work_order(vik, p, moved).ok
    assert tools.execute_work_order(vik, p, real).ok


def test_issue_approval_checks_rights_and_four_eyes(principals, isolated_state):
    from pg_common import approvals

    p = _proposal(principals)
    for pid in ("op.asha", "qe.rahul", "agent.investigator"):
        with pytest.raises(PermissionError):
            approvals.issue_approval(principals[pid], p)
    own = p.model_copy(update={"created_by": "mp.vikram"})
    with pytest.raises(PermissionError, match="four-eyes"):
        approvals.issue_approval(principals["mp.vikram"], own)
    assert not (isolated_state / ".state" / "approvals.jsonl").exists()
    # make_approval for someone without the right returns an un-issued approval: the gate refuses it
    a = tools.make_approval(principals["qe.rahul"], p)
    assert not approvals.is_issued(a) and not tools.execute_work_order(principals["mp.vikram"], p, a).ok
