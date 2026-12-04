"""Day 5 M4 - tests for the fail-safe decision, the rollback call and results_from_service.
Default target: solution/. Check your own work: PG_LAB_TARGET=starter python -m pytest labs/day5/m4_serving_mlops -q"""
from __future__ import annotations

import importlib.util
import json
import os
import shutil
import sys
from pathlib import Path

import pytest

from pg_common.schemas import InspectionResult, Lane, ModelStage, Thresholds
from pg_vision import _testkit as tk

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d5m4_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("lab_m4")
TH = [Thresholds(low=0.2, high=0.8, variant="*"), Thresholds(low=0.1, high=0.9, variant="poly")]


@pytest.fixture(autouse=True)
def _iso(tmp_path, monkeypatch):
    tk.isolate(tmp_path, monkeypatch)


def test_decide_lanes():
    assert lab.decide(0.1, "mono", TH, True) == Lane.PASS
    assert lab.decide(0.5, "mono", TH, True) == Lane.REVIEW
    assert lab.decide(0.8, "mono", TH, True) == Lane.STOP
    assert lab.decide(0.85, "poly", TH, True) == Lane.REVIEW
    assert lab.decide(0.15, "half_cut", TH, True) == Lane.PASS          # unknown variant -> '*' gates


@pytest.mark.parametrize("args", [
    (0.01, "mono", TH, False, None),                 # bad photo
    (0.01, "mono", TH, True, "RuntimeError"),         # model error
    (float("nan"), "mono", TH, True, None), (None, "mono", TH, True, None), (-0.2, "mono", TH, True, None),
    (1.5, "mono", TH, True, None),
    (0.01, "mono", [], True, None),                   # no gates at all
    (0.01, "mono", [Thresholds(low=0.9, high=0.1, variant="*")], True, None),   # broken gates
    (0.01, "mono", [Thresholds(low=0.2, high=0.8, variant="poly")], True, None),  # no gates for mono, no '*'
])
def test_decide_is_fail_safe(args):
    assert lab.decide(*args) == Lane.NO_VERDICT


def test_rollback_service_and_registry(tmp_path):
    from pg_inference.app import create_app
    from pg_inference.auth import known_principals
    from pg_inference.client import InspectClient
    from pg_vision.registry import LocalFileRegistry

    P = known_principals()
    v1 = tk.tiny_bundle("1")
    v2 = tmp_path / "v2"
    shutil.copytree(v1, v2)
    rec = json.loads((v2 / "record.json").read_text())
    rec["version"] = "2"
    (v2 / "record.json").write_text(json.dumps(rec))
    reg = LocalFileRegistry(tmp_path / "registry")
    for b, v in ((v1, "1"), (v2, "2")):
        reg.register(b, P["ml.neha"])
        for st in (ModelStage.SHADOW, ModelStage.CANARY, ModelStage.PRODUCTION):
            reg.promote("panelguard-clf", v, st, P["qe.rahul"], gate_report={"passed": True})
    cli = InspectClient(app=create_app(registry_dir=str(tmp_path / "registry")))
    assert cli.get("/v1/model").json()["active"]["version"] == "2"
    assert cli.post("/v1/admin/model:activate", {"version": "1"}, principal="qe.rahul").status_code == 200
    with pytest.raises(RuntimeError):
        lab.rollback(cli, reg, "op.asha", "operators may not roll back")
    out = lab.rollback(cli, reg, "qe.rahul", "drill", registry_too=True)
    assert out["service"]["active"]["version"] == "2"                  # back to the previous SERVICE model
    assert out["registry"] == "1" and reg.production("panelguard-clf").version == "1"


def test_results_from_service_writes_the_recorded_results_format(tmp_path):
    from pg_inference.app import create_app
    from pg_inference.client import InspectClient

    cli = InspectClient(app=create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    p = lab.results_from_service(cli, tk.tiny_dataset(), tmp_path / "recorded_results.jsonl", limit=5)
    lines = p.read_text().splitlines()
    assert len(lines) == 5
    for ln in lines:
        r = InspectionResult.model_validate_json(ln)
        assert r.station_id == "EL-03" and r.decision.lane in set(Lane)


def test_day3_workflow_reads_service_results_via_env_without_touching_the_stub(tmp_path, monkeypatch):
    import hashlib

    from pg_common import world
    from pg_inference.app import create_app
    from pg_inference.client import InspectClient

    stub = world.data_dir() / "recorded_results.jsonl"
    before = hashlib.sha256(stub.read_bytes()).hexdigest()
    cli = InspectClient(app=create_app(bundle_dir=str(tk.tiny_bundle("1"))))
    p = lab.results_from_service(cli, tk.tiny_dataset(), tmp_path / "recorded_results_from_service.jsonl", limit=3)
    monkeypatch.setenv("PG_RECORDED_RESULTS", str(p))
    assert world.recorded_results_path() == p and len(world.recorded_results()) == 3
    monkeypatch.delenv("PG_RECORDED_RESULTS")
    assert world.recorded_results_path() == stub and len(world.recorded_results()) > 3
    assert hashlib.sha256(stub.read_bytes()).hexdigest() == before
