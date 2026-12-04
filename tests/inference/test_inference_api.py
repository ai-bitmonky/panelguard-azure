"""Inference service: valid request, fail-safe NO_VERDICT paths, role-gated admin, hot swap + rollback, metrics."""
from __future__ import annotations

import base64
import json
import shutil

import numpy as np
import pytest
from fastapi.testclient import TestClient

from pg_common.schemas import InspectionResult, Lane
from pg_inference.app import create_app
from pg_vision import _testkit as tk
from pg_vision.synth import png_bytes, synth_cell

SVC = {"X-PG-Principal": "svc.inference"}


@pytest.fixture(autouse=True)
def _iso(tmp_path, monkeypatch):
    tk.isolate(tmp_path, monkeypatch)


def _req(img: bytes | None = None, **kw) -> dict:
    body = {"request_id": kw.pop("request_id", "R-1"), "part_id": kw.pop("part_id", "C-0001-01"),
            "product_variant": kw.pop("product_variant", "mono")}
    if img is not None:
        body["image_b64"] = base64.b64encode(img).decode()
    body.update(kw)
    return body


def _png(seed=1, size=64, **kw) -> bytes:
    return png_bytes(synth_cell(seed, size, **kw))


def test_valid_request_returns_a_lane_with_prediction_and_timings():
    c = TestClient(create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    assert c.get("/readyz").status_code == 200
    r = c.post("/v1/inspect", json=_req(_png(defect="crack")), headers=SVC)
    assert r.status_code == 200
    res = InspectionResult.model_validate(r.json())
    assert res.decision.lane in (Lane.PASS, Lane.REVIEW, Lane.STOP)
    assert res.prediction is not None and 0 <= res.prediction.score <= 1 and res.prediction.model_version == "1"
    assert {"decode", "quality", "preprocess", "inference", "policy", "total"} <= set(res.timings_ms)
    assert res.quality.ok


@pytest.mark.parametrize("payload, code", [
    (b"\x89PNG\r\n\x1a\n-not-really-a-png", "input:image_undecodable"),
    (png_bytes(np.zeros((64, 64), np.uint8)), "quality:blank"),
    (png_bytes(np.full((64, 64), 255, np.uint8)), "quality:blank"),
    (png_bytes(synth_cell(2, 64)[:, :20]), "quality:wrong_size"),
])
def test_bad_images_become_no_verdict_never_pass(payload, code):
    c = TestClient(create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    res = c.post("/v1/inspect", json=_req(payload), headers=SVC).json()
    assert res["decision"]["lane"] == "no_verdict" and code in res["decision"]["reason_codes"]
    assert res["prediction"] is None


def test_invalid_inputs_are_no_verdict():
    c = TestClient(create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    img = _png()
    for body in (_req(None), {**_req(img), "image_uri": "/etc/hostname"}, {**_req(None), "image_b64": "%%%"},
                 {**_req(img), "image_sha256": "0" * 64}):
        res = c.post("/v1/inspect", json=body, headers=SVC).json()
        assert res["decision"]["lane"] == "no_verdict", body.keys()


def test_model_exception_and_missing_model_are_no_verdict(monkeypatch):
    app = create_app(bundle_dir=str(tk.tiny_bundle("1")))
    c = TestClient(app)

    def boom(_):
        raise RuntimeError("onnx runtime fell over")

    monkeypatch.setattr(app.state.manager.active, "score", boom)
    res = c.post("/v1/inspect", json=_req(_png()), headers=SVC).json()
    assert res["decision"]["lane"] == "no_verdict" and "model_error" in res["decision"]["reason_codes"]
    c2 = TestClient(create_app(bundle_dir=None))
    assert c2.get("/readyz").status_code == 503
    res = c2.post("/v1/inspect", json=_req(_png()), headers=SVC).json()
    assert res["decision"]["lane"] == "no_verdict" and "model_unavailable" in res["decision"]["reason_codes"]


def test_auth_missing_principal_401_and_operator_cannot_change_models(monkeypatch):
    c = TestClient(create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    assert c.post("/v1/inspect", json=_req(_png())).status_code == 401
    assert c.post("/v1/inspect", json=_req(_png()), headers={"X-PG-Principal": "agent.investigator"}).status_code == 403
    r = c.post("/v1/admin/model:activate", json={"bundle_dir": str(tk.tiny_bundle("1"))}, headers={"X-PG-Principal": "op.asha"})
    assert r.status_code == 403
    assert c.post("/v1/admin/model:rollback", json={}, headers={"X-PG-Principal": "op.asha"}).status_code == 403
    monkeypatch.setenv("PG_AUTH_MODE", "entra")          # no token validator configured -> refuse everything
    assert c.post("/v1/inspect", json=_req(_png()), headers=SVC).status_code == 401


def test_hot_swap_self_test_and_rollback(tmp_path):
    v1 = tk.tiny_bundle("1")
    v2 = tmp_path / "v2"
    shutil.copytree(v1, v2)
    rec = json.loads((v2 / "record.json").read_text())
    rec["version"] = "2"
    (v2 / "record.json").write_text(json.dumps(rec))
    bad = tmp_path / "bad"
    shutil.copytree(v1, bad)
    g = dict(np.load(bad / "golden.npz"))
    g["logits"] = g["logits"] + 0.5                       # the bundle no longer reproduces its own golden outputs
    np.savez(bad / "golden.npz", **g)
    rec["version"] = "3"
    (bad / "record.json").write_text(json.dumps(rec))
    c = TestClient(create_app(bundle_dir=str(v1)))
    QE = {"X-PG-Principal": "qe.rahul"}
    r = c.post("/v1/admin/model:activate", json={"bundle_dir": str(v2)}, headers=QE)
    assert r.status_code == 200 and r.json()["active"]["version"] == "2" and r.json()["previous"] == "1"
    r = c.post("/v1/admin/model:activate", json={"bundle_dir": str(bad)}, headers=QE)
    assert r.status_code == 409                           # failed self-test: never activated
    assert c.get("/v1/model").json()["active"]["version"] == "2"
    r = c.post("/v1/admin/model:rollback", json={"reason": "drill"}, headers={"X-PG-Principal": "ml.neha"})
    assert r.status_code == 200 and r.json()["active"]["version"] == "1"
    res = c.post("/v1/inspect", json=_req(_png()), headers=SVC).json()
    assert res["prediction"]["model_version"] == "1"
    m = c.get("/metrics").text
    assert 'pg_model_info{version="1"} 1' in m and "pg_inspect_latency_ms_count 1" in m


def test_review_lanes_reach_the_console_store():
    from pg_console.store import ReviewStore

    store = ReviewStore(":memory:")
    c = TestClient(create_app(bundle_dir=str(tk.tiny_bundle("1")), review_store=store))
    c.post("/v1/inspect", json=_req(png_bytes(np.zeros((64, 64), np.uint8)), request_id="R-blank"), headers=SVC)
    q = store.queue()
    assert len(q) == 1 and q[0]["lane"] == "no_verdict" and q[0]["has_image"]
    assert "pg_review_queue_depth 1" in c.get("/metrics").text
