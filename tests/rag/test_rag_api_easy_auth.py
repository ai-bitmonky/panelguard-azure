"""Knowledge API in production identity mode (PG_AUTH_MODE=easy-auth): Easy Auth caller accepted, dev header
ignored, and document security trimming still follows the caller's (mapped) groups."""
from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

from pg_common.entra import EASY_AUTH_PRINCIPAL, encode_client_principal
from pg_rag import api

OID = "http://schemas.microsoft.com/identity/claims/objectidentifier"
ALL, SQ = "11111111-aaaa-4bbb-8ccc-000000000001", "11111111-aaaa-4bbb-8ccc-000000000002"
client = TestClient(api.app)
Q = {"question": "What micro-crack incidence per lot does the supplier quality agreement allow?", "product_family": "poly"}


def ea(oid: str, roles: list[str], groups: list[str]) -> dict:
    claims = [{"typ": OID, "val": oid}, {"typ": "name", "val": oid}, {"typ": "scp", "val": "user_impersonation"}]
    claims += [{"typ": "roles", "val": r} for r in roles] + [{"typ": "groups", "val": g} for g in groups]
    return {EASY_AUTH_PRINCIPAL: encode_client_principal(claims)}


@pytest.fixture(autouse=True)
def _prod(monkeypatch):
    monkeypatch.setenv("PG_ENV", "prod")
    monkeypatch.setenv("PG_AUTH_MODE", "easy-auth")
    monkeypatch.setenv("PG_GROUP_MAP", json.dumps({ALL: "all-employees", SQ: "supplier-quality"}))


def test_easy_auth_caller_and_trimming():
    assert client.post("/v1/ask", headers={api.DEV_HEADER: "aud.meera"}, json=Q).status_code == 401   # dev header ignored
    op = client.post("/v1/ask", headers=ea("oid-op", ["operator"], [ALL]), json=Q)
    assert op.status_code == 200 and op.json()["abstained"] and "SQA-PV-007" not in op.text
    aud = client.post("/v1/ask", headers=ea("oid-aud", ["auditor"], [ALL, SQ]), json=Q)
    assert aud.status_code == 200 and "0.5%" in aud.json()["text"]
    none = client.post("/v1/ask", headers=ea("oid-none", [], [ALL, SQ]), json=Q)    # groups but no app role
    assert none.status_code in (200, 403) and "0.5%" not in none.text
