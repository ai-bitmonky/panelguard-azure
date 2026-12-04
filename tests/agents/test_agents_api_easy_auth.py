"""Investigation API in production identity mode (PG_AUTH_MODE=easy-auth): Entra callers that are not in the
reference directory can start and approve a case; an operator still cannot approve; the dev header is ignored."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from pg_agents.api import app
from pg_agents.workflow import work_order_lines
from pg_common.entra import EASY_AUTH_PRINCIPAL, encode_client_principal

OID = "http://schemas.microsoft.com/identity/claims/objectidentifier"
CASE = {"case_id": "EA-EL03", "part_id": "C-0078-05", "station_id": "EL-03", "batch_id": "B-2026-11-28-B",
        "product_variant": "poly"}


def ea(oid: str, *roles: str) -> dict:
    claims = [{"typ": OID, "val": oid}, {"typ": "name", "val": oid}, {"typ": "scp", "val": "user_impersonation"},
              {"typ": "site", "val": "PUNE-01"}]
    return {EASY_AUTH_PRINCIPAL: encode_client_principal(claims + [{"typ": "roles", "val": r} for r in roles])}


@pytest.fixture(params=["plain", "maf"])
def client(monkeypatch, request):
    monkeypatch.setenv("PG_ENV", "prod")
    monkeypatch.setenv("PG_AUTH_MODE", "easy-auth")
    monkeypatch.setenv("PG_WORKFLOW_ENGINE", request.param)
    with TestClient(app) as c:
        yield c


def test_easy_auth_start_and_approve_with_authz(client):
    assert client.post("/v1/investigations", json=CASE, headers={"X-PG-Principal": "qe.rahul"}).status_code == 401
    r = client.post("/v1/investigations", json=CASE, headers=ea("oid-qe", "quality_engineer"))
    assert r.status_code == 200, r.text
    assert r.json()["status"] == "awaiting_approval"
    r = client.post("/v1/investigations/EA-EL03:approve", json={"decision": "approve"}, headers=ea("oid-op", "operator"))
    assert r.status_code == 403 and "workorder.approve" in r.json()["detail"]                  # operator cannot approve
    assert not work_order_lines()
    r = client.post("/v1/investigations/EA-EL03:approve", json={"decision": "approve"},
                    headers=ea("oid-planner", "maintenance_planner"))
    assert r.status_code == 200 and r.json()["status"] == "completed", r.text
    assert r.json()["approval"]["approver_id"] == "oid-planner" and len(work_order_lines()) == 1
