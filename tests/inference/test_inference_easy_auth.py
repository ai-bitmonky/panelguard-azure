"""Production identity (PG_AUTH_MODE=easy-auth) on the inference service and the review console: the caller comes
from the Easy Auth header, the dev header is ignored, and authorisation still applies."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from pg_common.entra import EASY_AUTH_PRINCIPAL, encode_client_principal
from pg_vision import _testkit as tk

OID = "http://schemas.microsoft.com/identity/claims/objectidentifier"


def ea(oid: str, *roles: str) -> dict:
    claims = [{"typ": OID, "val": oid}, {"typ": "name", "val": oid},
              {"typ": "http://schemas.microsoft.com/identity/claims/scope", "val": "user_impersonation"}]
    return {EASY_AUTH_PRINCIPAL: encode_client_principal(claims + [{"typ": "roles", "val": r} for r in roles])}


@pytest.fixture(autouse=True)
def _iso(tmp_path, monkeypatch):
    tk.isolate(tmp_path, monkeypatch)
    monkeypatch.setenv("PG_ENV", "prod")
    monkeypatch.setenv("PG_AUTH_MODE", "easy-auth")


def test_inference_accepts_easy_auth_and_still_enforces_roles():
    import base64

    from pg_inference.app import create_app
    from pg_vision.synth import png_bytes, synth_cell

    c = TestClient(create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    body = {"request_id": "R-1", "part_id": "C-0001-01", "product_variant": "mono",
            "image_b64": base64.b64encode(png_bytes(synth_cell(1, 64))).decode()}
    svc = {EASY_AUTH_PRINCIPAL: encode_client_principal([{"typ": OID, "val": "oid-svc"}, {"typ": "roles", "val": "service"},
                                                        {"typ": "idtyp", "val": "app"}])}
    assert c.post("/v1/inspect", json=body, headers={"X-PG-Principal": "svc.inference"}).status_code == 401  # dev header ignored
    r = c.post("/v1/inspect", json=body, headers=svc)
    assert r.status_code == 200 and r.json()["decision"]["lane"] in {"pass", "review", "stop", "no_verdict"}
    assert c.post("/v1/inspect", json=body, headers=ea("oid-norole")).status_code == 403                  # no roles -> denied
    op = ea("oid-op", "operator")
    assert c.post("/v1/admin/model:rollback", json={}, headers=op).status_code == 403          # operator: no model changes
    assert c.post("/v1/admin/model:activate", json={"version": "1"}, headers=op).status_code == 403


def test_console_accepts_easy_auth_and_still_enforces_roles(tmp_path):
    from pg_common.schemas import Decision, InspectionResult, Lane, Prediction, QualityCheck
    from pg_console.app import create_app
    from pg_console.store import ReviewStore

    store = ReviewStore(tmp_path / "review.sqlite", tmp_path / "labels.jsonl")
    store.record(InspectionResult(request_id="R-1", part_id="C-0001-01", station_id="EL-03", product_variant="poly",
                                  decision=Decision(lane=Lane.REVIEW, reason_codes=["score_between_gates"]),
                                  quality=QualityCheck(ok=True),
                                  prediction=Prediction(model_name="m", model_version="1", score=0.5)),
                 image=b"\x89PNG-fake", batch_id="B-2026-11-29-B")
    c = TestClient(create_app(store))
    assert c.get("/v1/review/queue", headers={"X-PG-Principal": "op.asha"}).status_code == 401
    q = c.get("/v1/review/queue", headers=ea("oid-aud", "auditor"))
    assert q.status_code == 200
    tid = q.json()["items"][0]["task"]["task_id"]
    r = c.post(f"/v1/review/{tid}:decide", json={"decision": "pass"}, headers=ea("oid-aud", "auditor"))
    assert r.status_code == 403                                                                 # auditors read only
    r = c.post(f"/v1/review/{tid}:decide", json={"decision": "pass"}, headers=ea("oid-op", "operator"))
    assert r.status_code == 200 and r.json()["reviewer_id"] == "oid-op"
