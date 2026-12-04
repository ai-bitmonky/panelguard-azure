"""Review console API: queue order, decisions become labels, roles, shift summary, the page itself."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from pg_common.schemas import Decision, InspectionResult, Lane, Prediction, QualityCheck
from pg_console.app import create_app
from pg_console.store import ReviewStore
from pg_vision import _testkit as tk

OP = {"X-PG-Principal": "op.asha"}


@pytest.fixture(autouse=True)
def _iso(tmp_path, monkeypatch):
    tk.isolate(tmp_path, monkeypatch)


def _res(i: int, lane: Lane, score=0.5) -> InspectionResult:
    return InspectionResult(request_id=f"R-{i}", part_id=f"C-0001-{i:02d}", station_id="EL-03", product_variant="poly",
                            decision=Decision(lane=lane, reason_codes=["score_between_gates" if lane == Lane.REVIEW else "x"]),
                            quality=QualityCheck(ok=lane != Lane.NO_VERDICT),
                            prediction=None if lane == Lane.NO_VERDICT else Prediction(model_name="m", model_version="1", score=score),
                            timings_ms={"total": 5.0})


@pytest.fixture()
def client(tmp_path):
    store = ReviewStore(tmp_path / "review.sqlite", tmp_path / "labels.jsonl")
    for i, lane in enumerate([Lane.PASS, Lane.REVIEW, Lane.STOP, Lane.REVIEW, Lane.NO_VERDICT], start=1):
        store.record(_res(i, lane), image=b"\x89PNG-fake" if lane != Lane.PASS else None, batch_id="B-2026-11-29-B")
    return TestClient(create_app(store)), store, tmp_path


def test_queue_puts_no_verdict_first(client):
    c, _, _ = client
    q = c.get("/v1/review/queue", headers=OP).json()
    assert q["open"] == 3 and [it["lane"] for it in q["items"]] == ["no_verdict", "review", "review"]
    assert c.get("/v1/review/queue").status_code == 401


def test_decision_is_saved_as_a_label_and_cannot_be_repeated(client):
    c, store, tmp = client
    tid = c.get("/v1/review/queue", headers=OP).json()["items"][1]["task"]["task_id"]
    r = c.post(f"/v1/review/{tid}:decide", json={"decision": "stop", "defect_type": "crack", "seconds_spent": 4.2}, headers=OP)
    assert r.status_code == 200 and r.json()["status"] == "done" and r.json()["reviewer_id"] == "op.asha"
    assert store.labels()[0]["label"] == 1 and (tmp / "labels.jsonl").read_text().count("\n") == 1
    assert c.post(f"/v1/review/{tid}:decide", json={"decision": "pass"}, headers=OP).status_code == 409
    assert c.post("/v1/review/T-nope:decide", json={"decision": "pass"}, headers=OP).status_code == 404
    assert c.post(f"/v1/review/{tid}:decide", json={"decision": "maybe"}, headers=OP).status_code == 422


def test_auditor_can_read_but_not_decide(client):
    c, _, _ = client
    aud = {"X-PG-Principal": "aud.meera"}
    tid = c.get("/v1/review/queue", headers=aud).json()["items"][0]["task"]["task_id"]
    assert c.post(f"/v1/review/{tid}:decide", json={"decision": "pass"}, headers=aud).status_code == 403
    assert c.get(f"/v1/review/{tid}/image", headers=aud).content == b"\x89PNG-fake"


def test_shift_summary_and_page(client):
    c, _, _ = client
    s = c.get("/v1/shift/summary", headers=OP).json()
    assert s["inspections"] == 5 and s["lanes"] == {"pass": 1, "review": 2, "stop": 1, "no_verdict": 1}
    assert s["reviews"]["open"] == 3 and s["blocks"] and "shift" in s["blocks"][0]["block"]
    page = c.get("/").text
    assert "PanelGuard" in page and "/v1/review/queue" in page


def test_healthz_is_always_ok(client):
    c, _, _ = client
    assert c.get("/healthz").json() == {"status": "ok"}


def test_readyz_follows_the_review_store(client):
    c, store, _ = client
    assert c.get("/readyz").status_code == 200
    store._db.close()                                   # the database goes away
    r = c.get("/readyz")
    assert r.status_code == 503 and r.json()["ready"] is False
