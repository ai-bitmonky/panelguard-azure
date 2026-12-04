"""HTTP API: identity hook, ask, no leak, health/readiness."""
from fastapi.testclient import TestClient

from pg_rag import api

client = TestClient(api.app)
H = api.DEV_HEADER


def test_health_and_ready():
    assert client.get("/healthz").json() == {"status": "ok"}
    r = client.get("/readyz")
    assert r.status_code == 200 and r.json()["status"] == "ready" and r.json()["chunks"] > 0


def test_ask_as_operator():
    r = client.post("/v1/ask", headers={H: "op.asha"},
                    json={"question": "What is the dark area reject limit for poly cells?", "product_family": "poly"})
    assert r.status_code == 200
    ans = r.json()
    assert "8%" in ans["text"] and not ans["abstained"]
    assert any(c["doc_id"] == "IC-EL-001" and c["revision"] == "C" for c in ans["citations"])
    assert ans["trace_id"] and r.headers["X-Trace-Id"] == ans["trace_id"]


def test_restricted_document_does_not_leak():
    q = {"question": "What micro-crack incidence per lot does the supplier quality agreement allow?", "product_family": "poly"}
    asha = client.post("/v1/ask", headers={H: "op.asha"}, json=q).json()
    assert asha["abstained"] and not asha["citations"] and "0.5%" not in asha["text"]
    assert "SQA-PV-007" not in str(asha)
    meera = client.post("/v1/ask", headers={H: "aud.meera"}, json=q).json()
    assert "0.5%" in meera["text"]


def test_401_without_or_with_unknown_principal(monkeypatch):
    q = {"question": "What is a busbar?"}
    assert client.post("/v1/ask", json=q).status_code == 401
    assert client.post("/v1/ask", headers={H: "admin.root"}, json=q).status_code == 401
    monkeypatch.setenv("PG_ENV", "prod")                       # dev header is refused in production
    assert client.post("/v1/ask", headers={H: "op.asha"}, json=q).status_code == 401


def test_body_cannot_carry_identity_or_bad_filters():
    r = client.post("/v1/ask", headers={H: "op.asha"}, json={"question": "x", "groups": ["supplier-quality"]})
    assert r.status_code == 422
    assert client.post("/v1/ask", headers={H: "op.asha"}, json={"question": "x", "revision": "B or 1=1"}).status_code == 422
