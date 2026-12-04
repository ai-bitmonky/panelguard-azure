import json

import pytest

from pg_common import audit, authz
from pg_common.schemas import AuditEvent, Principal, Role


@pytest.mark.parametrize("pid,action,allowed", [
    ("op.asha", "review.decide", True),
    ("op.asha", "workorder.approve", False),
    ("op.asha", "criteria.read_restricted", False),
    ("qe.rahul", "model.promote", True),
    ("ml.neha", "model.register", True),
    ("ml.neha", "model.promote", False),
    ("mp.vikram", "workorder.approve", True),
    ("mp.vikram", "workorder.execute", True),
    ("aud.meera", "audit.read", True),
    ("aud.meera", "review.decide", False),
    ("svc.inference", "inspection.submit", True),
    ("svc.inference", "workorder.approve", False),
    ("agent.investigator", "history.read", True),
    ("agent.investigator", "workorder.propose", True),
    ("agent.investigator", "workorder.approve", False),
    ("agent.investigator", "workorder.execute", False),
    ("agent.investigator", "audit.read", False),
])
def test_permission_matrix(principals, pid, action, allowed):
    assert authz.is_allowed(principals[pid], action)[0] is allowed


def test_every_required_action_is_defined():
    required = {"inspection.submit", "inspection.read", "review.decide", "criteria.read", "criteria.read_restricted",
                "history.read", "maintenance.read", "telemetry.read", "workorder.propose", "workorder.approve",
                "workorder.execute", "model.register", "model.promote", "model.rollback", "audit.read", "dataset.write"}
    assert required <= set(authz.PERMISSIONS)


def test_unknown_action_missing_principal_and_site_scope(principals):
    assert authz.is_allowed(principals["qe.rahul"], "plant.self_destruct")[0] is False
    assert authz.is_allowed(None, "inspection.read")[0] is False
    assert authz.is_allowed(principals["op.asha"], "inspection.read", "PUNE-01")[0] is True
    ok, why = authz.is_allowed(principals["op.asha"], "inspection.read", "CHENNAI-02")
    assert not ok and "site" in why
    assert authz.is_allowed(principals["aud.meera"], "audit.read", "CHENNAI-02")[0] is True   # no site scope


def test_agent_cannot_inherit_human_roles():
    sneaky = Principal(id="agent.x", roles=[Role.AGENT, Role.MAINTENANCE_PLANNER], kind="agent")
    assert authz.is_allowed(sneaky, "workorder.approve")[0] is False
    assert authz.is_allowed(sneaky, "workorder.propose")[0] is True


def test_require_always_audits(principals):
    log = audit.InMemoryAuditLog()
    audit.set_audit_log(log)
    authz.require(principals["mp.vikram"], "workorder.approve", "workorder/1")
    with pytest.raises(PermissionError):
        authz.require(principals["agent.investigator"], "workorder.approve", "workorder/1")
    ev = log.events()
    assert [e.decision for e in ev] == ["allow", "deny"]
    assert ev[1].actor_kind == "agent"


def test_audit_chain_detects_tampering(tmp_path):
    p = tmp_path / "a.jsonl"
    log = audit.AuditLog(p)
    for i in range(4):
        log.append(AuditEvent(actor_id="u", action="x", resource=str(i), decision="allow"))
    assert log.verify() == (True, None)
    assert audit.AuditLog(p).verify() == (True, None)          # reopen keeps chain
    lines = p.read_text().splitlines()
    rec = json.loads(lines[2])
    rec["event"]["decision"] = "deny"
    lines[2] = json.dumps(rec)
    p.write_text("\n".join(lines) + "\n")
    assert log.verify() == (False, 2)
    p.write_text("\n".join(lines[:1] + lines[2:]) + "\n")      # deletion
    assert log.verify()[0] is False
