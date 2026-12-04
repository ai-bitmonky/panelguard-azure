"""HTTP API: start, read, approve (idempotent), refuse non-planners, 401 without identity."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from pg_agents.api import app
from pg_agents.workflow import work_order_lines

EL03 = {"case_id": "API-EL03", "part_id": "C-0078-05", "station_id": "EL-03", "batch_id": "B-2026-11-28-B",
        "product_variant": "poly"}


def H(pid: str) -> dict:
    return {"X-PG-Principal": pid}


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def test_health(client):
    assert client.get("/healthz").json()["status"] == "ok"
    assert client.get("/readyz").status_code == 200


def test_401_without_or_unknown_principal(client):
    assert client.post("/v1/investigations", json=EL03).status_code == 401
    assert client.post("/v1/investigations", json=EL03, headers=H("nobody")).status_code == 401


def test_start_approve_once(client):
    r = client.post("/v1/investigations", json=EL03, headers=H("qe.rahul"))
    assert r.status_code == 200, r.text
    rep = r.json()
    assert rep["status"] == "awaiting_approval" and rep["proposal"]["action"] == "clean_camera_lens"
    assert r.headers["X-Trace-Id"]
    assert client.get("/v1/investigations/API-EL03", headers=H("aud.meera")).json()["status"] == "awaiting_approval"

    for pid in ("op.asha", "agent.investigator"):          # not planners -> 403 from authz, nothing executed
        r = client.post("/v1/investigations/API-EL03:approve", json={"decision": "approve"}, headers=H(pid))
        assert r.status_code == 403 and "workorder.approve" in r.json()["detail"]
    assert not work_order_lines()

    r = client.post("/v1/investigations/API-EL03:approve", json={"decision": "approve", "comment": "ok"},
                    headers=H("mp.vikram"))
    assert r.status_code == 200 and r.json()["status"] == "completed"
    assert r.json()["approval"]["approver_id"] == "mp.vikram" and len(work_order_lines()) == 1

    again = client.post("/v1/investigations/API-EL03:approve", json={"decision": "approve"}, headers=H("mp.vikram"))
    assert again.status_code == 200 and again.json()["status"] == "completed"
    assert len(work_order_lines()) == 1                    # no duplicate
    assert client.post("/v1/investigations", json=EL03, headers=H("qe.rahul")).status_code == 409


def test_requester_without_rights_gets_403(client):
    r = client.post("/v1/investigations", json={**EL03, "case_id": "API-NEHA"}, headers=H("ml.neha"))
    assert r.status_code == 403 and "workorder.propose" in r.json()["detail"]
