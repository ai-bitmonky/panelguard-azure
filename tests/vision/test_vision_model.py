"""Training, evaluation maths, calibration, policy, ONNX parity, registry, release gates, drift, active learning."""
from __future__ import annotations

import json
import math

import numpy as np
import pytest

from pg_common.schemas import Lane, ModelStage, QualityCheck, QualityProblem, Thresholds
from pg_vision import _testkit as tk
from pg_vision.calibrate import ece, fit_isotonic, fit_temperature, sigmoid
from pg_vision.evaluate import binary_report, lane_report, wilson
from pg_vision.policy import choose_gates, decide


@pytest.fixture(autouse=True)
def _iso(tmp_path, monkeypatch):
    tk.isolate(tmp_path, monkeypatch)


# ----------------------------------------------------------------------------- training
def test_tiny_training_run_beats_chance():
    run = tk.tiny_run()
    m = json.loads((run / "metrics.json").read_text())
    rep = tk.eval_report()
    assert m["best_val_auc"] > 0.7
    assert rep["auc"]["test"] > 0.6
    cfg = json.loads((run / "model_config.json").read_text())
    assert cfg["label_map"] == {"0": "good", "1": "defect"} and cfg["preprocessing"]["resize"] == 64
    assert rep["rule"].startswith("calibration, cut-off and gates chosen on validation")


def test_training_refuses_an_unsplit_manifest(tmp_path):
    from pg_vision.synth import SynthConfig, write_dataset
    from pg_vision.train import TrainConfig, train

    write_dataset(SynthConfig(n=60, size=32, seed=1), tmp_path)
    with pytest.raises(ValueError, match="frozen"):
        train(TrainConfig(manifest=str(tmp_path / "manifest.json"), out=str(tmp_path / "r"), backbone="tinycnn",
                          pretrained=False, size=32, epochs=1, mlflow=False))


# ----------------------------------------------------------------------------- evaluation maths
def test_wilson_matches_hand_calculation():
    lo, hi = wilson(8, 10)
    assert lo == pytest.approx(0.4902, abs=1e-3) and hi == pytest.approx(0.9433, abs=1e-3)
    assert wilson(0, 0) == (0.0, 1.0)
    lo, hi = wilson(0, 30)
    assert lo == 0.0 and hi == pytest.approx(0.1135, abs=1e-3)       # 0 misses in 30 defects is NOT "0 % misses"


def test_binary_report_hand_example():
    y = [1, 1, 1, 0, 0, 0, 0, 0, 0, 0]
    p = [1, 1, 0, 1, 0, 0, 0, 0, 0, 0]
    r = binary_report(y, p)
    assert r["accuracy"] == 0.8 and r["confusion"] == {**r["confusion"], "tp": 2, "fn": 1, "fp": 1, "tn": 6}
    assert r["class_counts"] == {"good": 7, "defect": 3}
    assert r["per_class"]["defect"]["recall"] == pytest.approx(2 / 3, abs=1e-4)
    assert r["defect_miss_rate"] == pytest.approx(1 / 3, abs=1e-4) and r["false_reject_rate"] == pytest.approx(1 / 7, abs=1e-4)


def test_lane_report_hand_example():
    y = [1, 1, 1, 1, 0, 0, 0, 0, 0, 0]
    lane = [2, 2, 1, 0, 0, 0, 0, 1, 1, 2]           # 0 pass, 1 review, 2 stop
    r = lane_report(y, lane)
    assert r["automation_rate"] == 0.7 and r["review_rate"] == 0.3
    assert r["auto_correct"] == 5 and r["auto_decisions"] == 7 and r["auto_decision_accuracy"] == pytest.approx(5 / 7, abs=1e-4)
    assert r["defects_auto_passed"] == 1 and r["defect_escape_rate"] == 0.25
    assert r["auto_stop_precision"] == pytest.approx(2 / 3, abs=1e-4)
    assert r["machine_correct_over_all"] == 0.5 and r["system_accuracy_if_reviewer_perfect"] == 0.8


def test_calibration_lowers_ece_on_an_overconfident_toy():
    rng = np.random.default_rng(0)
    z_true = rng.normal(0, 1.5, 3000)
    y = (rng.uniform(size=3000) < sigmoid(z_true)).astype(int)
    z_model = 4 * z_true                                    # overconfident model
    before = ece(y, sigmoid(z_model))
    t = fit_temperature(z_model, y)
    assert t.params["T"] == pytest.approx(4, rel=0.2)
    assert ece(y, t(z_model)) < before / 3
    assert ece(y, fit_isotonic(z_model, y)(z_model)) < before / 3


# ----------------------------------------------------------------------------- policy
TH = [Thresholds(low=0.2, high=0.8, variant="*"), Thresholds(low=0.1, high=0.9, variant="poly")]


def test_policy_lanes_and_per_variant_gates():
    assert decide(0.05, "mono", TH).lane == Lane.PASS
    assert decide(0.5, "mono", TH).lane == Lane.REVIEW
    assert decide(0.85, "mono", TH).lane == Lane.STOP
    assert decide(0.85, "poly", TH).lane == Lane.REVIEW           # poly uses its own gates
    assert decide(0.15, "new_variant", TH).lane == Lane.PASS       # unknown variant falls back to '*'


@pytest.mark.parametrize("kwargs", [
    {"score": 0.01, "quality": QualityCheck(ok=False, problems=[QualityProblem.BLURRED])},
    {"score": 0.01, "error": "RuntimeError"},
    {"score": float("nan")}, {"score": None}, {"score": -0.1}, {"score": 1.7},
    {"score": 0.01, "thresholds": []},
    {"score": 0.01, "thresholds": [Thresholds(low=0.9, high=0.1)]},
])
def test_policy_never_passes_on_bad_input(kwargs):
    th = kwargs.pop("thresholds", TH)
    d = decide(kwargs.pop("score"), "mono", th, **kwargs)
    assert d.lane == Lane.NO_VERDICT and d.lane != Lane.PASS


def test_quality_failure_requests_a_reshoot_then_a_person():
    q = QualityCheck(ok=False, problems=[QualityProblem.TOO_DARK])
    assert "reshoot_requested" in decide(0.1, "mono", TH, quality=q, attempt=1).reason_codes
    assert "max_attempts" in decide(0.1, "mono", TH, quality=q, attempt=2).reason_codes


def test_choose_gates_respects_targets_on_validation():
    rng = np.random.default_rng(1)
    y = (rng.uniform(size=800) < 0.25).astype(int)
    s = np.clip(np.where(y == 1, rng.beta(5, 2, 800), rng.beta(2, 5, 800)), 0, 1)
    v = np.where(rng.uniform(size=800) < 0.5, "mono", "poly")
    th = choose_gates(y, s, max_defect_escape=0.05, min_stop_precision=0.95, variants=v)
    assert {t.variant for t in th} == {"*", "mono", "poly"}
    g = th[0]
    assert ((s < g.low) & (y == 1)).sum() <= math.floor(0.05 * y.sum())
    assert y[s >= g.high].mean() >= 0.95 and g.low <= g.high


# ----------------------------------------------------------------------------- export, registry, gates
def test_onnx_export_matches_pytorch():
    from pg_vision.export import load_trained, parity

    b = tk.tiny_bundle("1")
    rec = json.loads((b / "record.json").read_text())
    assert rec["metrics"]["onnx_parity_max_abs_diff"] < 1e-3 and len(rec["onnx_sha256"]) == 64
    model, _ = load_trained(tk.tiny_run())
    x = np.random.default_rng(2).normal(size=(5, 3, 64, 64)).astype(np.float32)
    assert parity(model, b / "model.onnx", x) < 1e-3                     # dynamic batch axis works too


def test_registry_promote_and_rollback_with_roles(tmp_path):
    import shutil

    from pg_inference.auth import known_principals
    from pg_vision.registry import LocalFileRegistry, RegistryError

    P = known_principals()
    reg = LocalFileRegistry(tmp_path / "registry")
    v1 = tk.tiny_bundle("1")
    v2 = tmp_path / "v2"
    shutil.copytree(v1, v2)
    rec = json.loads((v2 / "record.json").read_text())
    rec["version"] = "2"
    (v2 / "record.json").write_text(json.dumps(rec))
    with pytest.raises(PermissionError):
        reg.register(v1, P["op.asha"])                                   # operators cannot register models
    reg.register(v1, P["ml.neha"])
    reg.register(v2, P["ml.neha"])
    with pytest.raises(PermissionError):
        reg.promote("panelguard-clf", "1", ModelStage.SHADOW, P["ml.neha"])   # four-eyes: QE promotes
    with pytest.raises(RegistryError):
        reg.promote("panelguard-clf", "1", ModelStage.PRODUCTION, P["qe.rahul"])  # no skipping stages
    ok = {"passed": True}
    for v in ("1", "2"):
        reg.promote("panelguard-clf", v, ModelStage.SHADOW, P["qe.rahul"])
        reg.promote("panelguard-clf", v, ModelStage.CANARY, P["qe.rahul"])
        with pytest.raises(RegistryError):
            reg.promote("panelguard-clf", v, ModelStage.PRODUCTION, P["qe.rahul"], gate_report={"passed": False})
        reg.promote("panelguard-clf", v, ModelStage.PRODUCTION, P["qe.rahul"], gate_report=ok)
    assert reg.production("panelguard-clf").version == "2" and reg.get("panelguard-clf", "1").stage == ModelStage.ARCHIVED
    back = reg.rollback("panelguard-clf", P["ml.neha"], reason="escape rate up on canary line")
    assert back.version == "1" and reg.get("panelguard-clf", "2").stage == ModelStage.ARCHIVED
    acts = [(e.action, e.decision) for e in tk.audit_events()]
    assert ("model.register", "deny") in acts and ("registry.rollback", "allow") in acts


def test_azureml_registry_adapter_with_a_fake_client(tmp_path):
    from types import SimpleNamespace

    from pg_inference.auth import known_principals
    from pg_vision.registry import AzureMLRegistry

    class Fake:
        def __init__(self):
            self.versions, self.aliases = {}, {}

        def get_registered_model(self, name):
            raise KeyError(name)

        def create_registered_model(self, name):
            pass

        def create_model_version(self, name, source, tags=None):
            v = str(len(self.versions) + 1)
            self.versions[v] = SimpleNamespace(version=v, tags=dict(tags or {}))
            return self.versions[v]

        def get_model_version(self, name, v):
            return self.versions[str(v)]

        def set_model_version_tag(self, name, v, k, val):
            self.versions[str(v)].tags[k] = val

        def set_registered_model_alias(self, name, alias, v):
            self.aliases[alias] = str(v)

        def get_model_version_by_alias(self, name, alias):
            return self.versions[self.aliases[alias]]

    P = known_principals()
    reg = AzureMLRegistry(client=Fake())
    b = tk.tiny_bundle("1")
    v1 = reg.register(b, P["ml.neha"]).version
    v2 = reg.register(b, P["ml.neha"]).version
    for v in (v1, v2):
        for st in (ModelStage.SHADOW, ModelStage.CANARY, ModelStage.PRODUCTION):
            reg.promote("panelguard-clf", v, st, P["qe.rahul"], gate_report={"passed": True})
    assert reg.production("panelguard-clf").version == v2
    assert reg.rollback("panelguard-clf", P["qe.rahul"]).version == v1


def test_release_gate_pass_and_fail():
    from pg_vision.gates import DEFAULT_LIMITS, release_gate

    good = {"defects": 120, "auto_decisions": 700, "auto_correct": 690, "auto_decision_accuracy": 690 / 700,
            "defects_auto_passed": 2, "defect_escape_rate": 2 / 120, "false_reject_rate": 0.05, "review_rate": 0.2,
            "slice_recall_min": 0.92, "ece": 0.03}
    rep = release_gate(good, None, DEFAULT_LIMITS, latency_p95_ms=40)
    assert rep.passed, [c for c in rep.checks if not c.passed]
    small = {**good, "defects": 12, "auto_decisions": 40, "auto_correct": 40, "auto_decision_accuracy": 1.0,
             "defects_auto_passed": 0, "defect_escape_rate": 0.0}
    rep = release_gate(small, None, DEFAULT_LIMITS, latency_p95_ms=40)    # perfect but tiny sample -> FAIL
    failed = {c.name for c in rep.checks if not c.passed}
    assert not rep.passed and {"test_defects_enough", "defect_escape_upper95"} <= failed
    worse = {**good, "auto_correct": 670, "auto_decision_accuracy": 670 / 700}
    rep = release_gate(worse, good, DEFAULT_LIMITS, latency_p95_ms=40)
    assert not rep.passed and any(c.name == "no_regression_auto_decision_accuracy" and not c.passed for c in rep.checks)
    assert not release_gate(good, None, DEFAULT_LIMITS).passed            # latency unknown -> fail safe


# ----------------------------------------------------------------------------- drift, audit sampling, active learning
def test_drift_psi_stable_vs_shifted():
    from pg_vision.drift import drift_report, psi, stats_table
    from pg_vision.synth import SynthConfig, generate

    # windows must span many modules (cells of one module share brightness / vignetting): 20 modules each here
    ref, _ = generate(SynthConfig(n=1200, size=32, seed=1))
    same, _ = generate(SynthConfig(n=1200, size=32, seed=2, first_module=101))
    haze, _ = generate(SynthConfig(n=240, size=32, seed=3, shift="lens_haze"))
    R, S, H = stats_table(ref), stats_table(same), stats_table(haze)
    assert psi(R["contrast"], R["contrast"]) < 1e-6
    assert drift_report(R, S)["max_psi"] < 0.25
    rep = drift_report(R, H)
    assert rep["features"]["sharpness"]["psi"] > 0.25 and rep["level"] == "alarm"


def test_audit_sample_takes_only_auto_passed_parts():
    from pg_vision.drift import audit_sample

    res = [{"part_id": f"P{i}", "lane": "pass" if i % 3 else "stop", "score": i / 100, "batch_id": "B-1-A"} for i in range(90)]
    picked = audit_sample(res, {"rate": 0.1, "min_per_batch": 3})
    assert len(picked) == 6 and all(int(p[1:]) % 3 for p in picked)


def test_active_learning_never_selects_frozen_test_images():
    from pg_vision.active import select_for_labelling, write_batch

    cands = [{"part_id": f"P{i}", "score": 0.5, "product_variant": "mono", "human_decision": "pass",
              "split": "test" if i < 5 else None} for i in range(20)]
    picks = select_for_labelling(cands, TH, budget=50, test_ids={"P5"})
    ids = {p["part_id"] for p in picks}
    assert not ids & {"P0", "P1", "P2", "P3", "P4", "P5"} and len(ids) == 14
    assert picks[0]["reasons"]
    assert write_batch(picks, tk.base_dir() / "batch.jsonl", "LB-1").exists()
