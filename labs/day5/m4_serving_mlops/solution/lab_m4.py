"""Day 5 M4 - inference, MLOps and the integrated demonstration (SYNTHETIC data; numbers say nothing about a real line).

    python labs/day5/m4_serving_mlops/solution/lab_m4.py [--m2 labs/day5/m2_training/lab_output]

Everything runs IN-PROCESS (FastAPI TestClient): no server is left running. To try the real servers, see README.
Scenario: registry -> service -> line replay + latency vs takt -> review console -> release gate -> shadow -> canary ->
production -> a bad model is activated by mistake -> ROLLBACK -> drift on a hazy-lens batch -> active-learning batch ->
feed the Day 3-4 workflow real service output (PG_RECORDED_RESULTS; the committed stub is never overwritten).
"""
from __future__ import annotations

import argparse
import json
import math
import shutil
import sys
from pathlib import Path
from typing import Optional

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from pg_common.schemas import InspectionResult, Lane, ModelStage, Thresholds  # noqa: E402
from pg_console.store import ReviewStore  # noqa: E402
from pg_inference.auth import known_principals  # noqa: E402
from pg_inference.client import InspectClient, line_replay, manifest_items  # noqa: E402
from pg_vision.registry import LocalFileRegistry  # noqa: E402

HERE = Path(__file__).resolve().parents[1]
MODEL = "panelguard-clf"


# ----------------------------------------------------------------------------- the two lab gaps
def decide(score: Optional[float], variant: str, thresholds: list[Thresholds], quality_ok: bool,
           error: Optional[str] = None) -> Lane:
    """The lane for one cell. FAIL SAFE: an error, a bad photo, a missing / NaN / out-of-range score, no gates for the
    variant (and no '*' gates), or broken gates (low > high) -> Lane.NO_VERDICT. Never Lane.PASS in those cases.
    Otherwise: score >= high -> STOP; score < low -> PASS; else REVIEW. Gates: the variant's own, else the '*' pair."""
    # >>> lab gap 1: the fail-safe decision
    if error or not quality_ok:
        return Lane.NO_VERDICT
    if score is None or not isinstance(score, (int, float)) or not math.isfinite(score) or not 0.0 <= score <= 1.0:
        return Lane.NO_VERDICT
    t = next((x for x in thresholds if x.variant == variant), None) or next((x for x in thresholds if x.variant == "*"), None)
    if t is None or not (math.isfinite(t.low) and math.isfinite(t.high)) or t.low > t.high:
        return Lane.NO_VERDICT
    if score >= t.high:
        return Lane.STOP
    return Lane.PASS if score < t.low else Lane.REVIEW
    # <<< lab gap 1


def rollback(client: InspectClient, registry: Optional[LocalFileRegistry], principal_id: str, reason: str,
             registry_too: bool = False) -> dict:
    """Instant rollback: ask the SERVICE to switch back to its previous model (POST /v1/admin/model:rollback with the
    caller's identity and the reason). If registry_too, also roll the REGISTRY back (previous production model becomes
    production again, the bad one is archived). Return {"service": <response json>, "registry": <version or None>}.
    Raise RuntimeError with the response text if the service refuses."""
    # >>> lab gap 2: the rollback call
    r = client.post("/v1/admin/model:rollback", {"reason": reason}, principal=principal_id)
    if r.status_code != 200:
        raise RuntimeError(f"rollback refused ({r.status_code}): {r.text}")
    reg_version = None
    if registry_too and registry is not None:
        reg_version = registry.rollback(MODEL, known_principals()[principal_id], reason=reason).version
    return {"service": r.json(), "registry": reg_version}
    # <<< lab gap 2


# ----------------------------------------------------------------------------- the rest of the lab (given)
def results_from_service(client: InspectClient, manifest_path: Path, out_jsonl: Path, limit: int = 120,
                         split: Optional[str] = "test", station_id: str = "EL-03") -> Path:
    """Replay cells through the real service and write one InspectionResult per line: the same format as
    data/world/recorded_results.jsonl used by the Day 3-4 labs. Point the Day 3-4 workflow at it with
    PG_RECORDED_RESULTS=<path>; the committed file is never overwritten."""
    out_jsonl.parent.mkdir(parents=True, exist_ok=True)
    line_replay(client, manifest_items(manifest_path, limit, split), 0, out_jsonl, station_id=station_id)
    for line in out_jsonl.read_text().splitlines():          # every line must parse back into the contract model
        InspectionResult.model_validate_json(line)
    return out_jsonl


def lanes_vs_truth(rows: list[dict]) -> dict:
    lanes = {"pass": 0, "review": 0, "stop": 0, "no_verdict": 0}
    escaped = defects = 0
    for x in rows:
        lane = x["result"].decision.lane.value
        lanes[lane] += 1
        if x.get("label") == 1:
            defects += 1
            escaped += lane == "pass"
    return {"lanes": lanes, "defects": defects, "defects_auto_passed": escaped}


def ensure_bundles(m2: Path, work: Path) -> tuple[Path, Path, Path, Path, Path]:
    """v1 = the M2 baseline, v2 = a retrain with another seed + 2 more epochs, v3 = v2 with a broken gate config
    (the self-test cannot see it), v4 = v2 with broken preprocessing (the self-test catches it)."""
    from pg_vision.evaluate import evaluate, read_predictions, write_report
    from pg_vision.export import build_bundle
    from pg_vision.train import TrainConfig, train

    if not (m2 / "bundle" / "record.json").exists():
        sys.path.insert(0, str(REPO / "labs" / "day5" / "m2_training" / "solution"))
        import lab_m2  # type: ignore

        lab_m2.run(m2)
    manifest = m2 / "data" / "manifest.frozen.json"
    v1 = work / "bundles" / "v1"
    if not v1.exists():
        shutil.copytree(m2 / "bundle", v1)
    v2 = work / "bundles" / "v2"
    if not v2.exists():
        run2 = work / "run_v2"
        train(TrainConfig(manifest=str(manifest), out=str(run2), backbone="tinycnn", pretrained=False, size=64,
                          epochs=8, lr_head=3e-3, patience=3, seed=1, threads=1, mlflow=False))
        write_report(evaluate(read_predictions(run2 / "predictions_val.csv"),
                              read_predictions(run2 / "predictions_test.csv"), name="v2",
                              max_defect_escape=0.02, min_stop_precision=0.98), run2)
        build_bundle(run2, v2, version="2")
    v3 = work / "bundles" / "v3"
    if not v3.exists():
        shutil.copytree(v2, v3)
        rec = json.loads((v3 / "record.json").read_text())
        rec["version"] = "3"
        rec["thresholds"] = [{"low": 1.0, "high": 1.01, "variant": "*"}]   # the "config error": high 1.01 = never stop
        (v3 / "record.json").write_text(json.dumps(rec, indent=1))
    v4 = work / "bundles" / "v4"
    if not v4.exists():
        shutil.copytree(v2, v4)
        rec = json.loads((v4 / "record.json").read_text())
        rec["version"] = "4"
        rec["preprocessing"]["mean"], rec["preprocessing"]["std"] = rec["preprocessing"]["std"], rec["preprocessing"]["mean"]
        (v4 / "record.json").write_text(json.dumps(rec, indent=1))
    return manifest, v1, v2, v3, v4


def run(out: Path, m2: Path, takt_ms: float = 1200.0) -> dict:
    from fastapi.testclient import TestClient

    from pg_console.app import create_app as console_app
    from pg_inference.app import create_app as service_app
    from pg_inference.bench import run as bench
    from pg_inference.model import LoadedModel
    from pg_vision.active import frozen_test_ids, select_for_labelling, write_batch
    from pg_vision.drift import drift_report, stats_table
    from pg_vision.gates import load_limits, release_gate, render
    from pg_vision.policy import decide as policy_decide
    from pg_vision.synth import SynthConfig, generate, load_manifest, png_bytes

    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    P = known_principals()
    manifest, v1, v2, v3, v4 = ensure_bundles(m2, out.parent / (out.name + "_work"))
    S: dict = {}
    # 1. registry: the ML engineer registers, quality engineering promotes (four-eyes)
    reg = LocalFileRegistry(out / "registry")
    for b in (v1, v2, v3):
        reg.register(b, P["ml.neha"])
    lab_limits = load_limits(HERE / "lab_limits.yaml")
    real_limits = load_limits(REPO / "ml" / "release_limits.yaml")
    lat1 = bench(str(v1), n=100, takt_ms=takt_ms)
    S["latency_v1"] = {"p50_ms": lat1["client_wall_ms"]["p50"], "p95_ms": lat1["client_wall_ms"]["p95"],
                       "takt_ms": takt_ms, "p95_within_takt": lat1["p95_within_takt"], "hardware": lat1["hardware"]}
    rec1 = reg.get(MODEL, "1")
    g1 = release_gate(rec1.metrics["gate_metrics"], None, lab_limits, "1", latency_p95_ms=lat1["client_wall_ms"]["p95"])
    g1_real = release_gate(rec1.metrics["gate_metrics"], None, real_limits, "1", latency_p95_ms=lat1["client_wall_ms"]["p95"])
    (out / "gate_v1_lab_limits.md").write_text(render(g1))
    (out / "gate_v1_release_limits.md").write_text(render(g1_real))
    S["gate_v1"] = {"lab_limits_passed": g1.passed, "release_limits_passed": g1_real.passed,
                    "release_limits_failed_checks": [c.name for c in g1_real.checks if not c.passed]}
    for st in (ModelStage.SHADOW, ModelStage.CANARY, ModelStage.PRODUCTION):
        reg.promote(MODEL, "1", st, P["qe.rahul"], reason="initial release (classroom limits)", gate_report=g1.model_dump())
    # 2. the service loads the production model from the registry; the console shares its review store
    store = ReviewStore(out / "review.sqlite", out / "labels.jsonl")
    svc = service_app(registry_dir=str(out / "registry"), review_store=store)
    cli = InspectClient(app=svc)
    con = TestClient(console_app(store))
    S["readyz"] = cli.get("/readyz").json()["ready"]
    # 3. line replay of 120 test cells (the console gets the REVIEW / NO_VERDICT ones)
    rows = line_replay(cli, manifest_items(manifest, 120, "test"), 0)
    S["replay_v1"] = lanes_vs_truth(rows)
    # 4. an operator clears 5 reviews (here the true label plays the expert)
    truth = {r.part_id: r.label for r in load_manifest(manifest).rows}
    q = con.get("/v1/review/queue?limit=5", headers={"X-PG-Principal": "op.asha"}).json()["items"]
    for it in q:
        t = it["task"]
        d = "stop" if truth.get(t["part_id"]) == 1 else "pass"
        con.post(f"/v1/review/{t['task_id']}:decide", json={"decision": d, "defect_type": "crack" if d == "stop" else None,
                                                             "seconds_spent": 6.0}, headers={"X-PG-Principal": "op.asha"})
    S["console"] = {"cleared": len(q), "labels_written": len(store.labels()),
                    "summary": con.get("/v1/shift/summary", headers={"X-PG-Principal": "op.asha"}).json()["lanes"]}
    # 5. candidate v2: release gate vs v1, then shadow (offline lane agreement), canary, production
    rec2 = reg.get(MODEL, "2")
    lat2 = bench(str(v2), n=60, takt_ms=takt_ms)
    g2 = release_gate(rec2.metrics["gate_metrics"], rec1.metrics["gate_metrics"], lab_limits, "2", "1",
                      latency_p95_ms=lat2["client_wall_ms"]["p95"])
    (out / "gate_v2_vs_v1.md").write_text(render(g2))
    S["gate_v2_vs_v1"] = {"passed": g2.passed, "failed": [c.name for c in g2.checks if not c.passed]}
    reg.promote(MODEL, "2", ModelStage.SHADOW, P["qe.rahul"], reason="shadow on EL-03")
    shadow = LoadedModel(v2)
    agree = 0
    for x in rows:
        if x["result"].prediction is None:
            continue
        gpath = Path(next(it["path"] for it in manifest_items(manifest, 120, "test") if it["part_id"] == x["result"].part_id))
        from PIL import Image

        s2, _, _ = shadow.score(np.asarray(Image.open(gpath).convert("L")))
        agree += policy_decide(s2, x["result"].product_variant, shadow.record.thresholds).lane == x["result"].decision.lane
    n_pred = sum(x["result"].prediction is not None for x in rows)
    S["shadow_v2"] = {"lane_agreement_with_v1": round(agree / max(1, n_pred), 4), "n": n_pred}
    if g2.passed:
        reg.promote(MODEL, "2", ModelStage.CANARY, P["qe.rahul"], reason="canary on L2 only")
        r = cli.post("/v1/admin/model:activate", {"version": "2", "reason": "canary"}, principal="qe.rahul")
        S["canary_activate"] = r.status_code
        S["replay_v2_canary"] = lanes_vs_truth(line_replay(cli, manifest_items(manifest, 60, "test"), 0))
        reg.promote(MODEL, "2", ModelStage.PRODUCTION, P["qe.rahul"], reason="canary clean", gate_report=g2.model_dump())
    # 6a. a bundle with broken preprocessing: its golden self-test fails, so the service refuses it (409)
    r = cli.post("/v1/admin/model:activate", {"bundle_dir": str(v4), "reason": "try v4"}, principal="qe.rahul")
    S["broken_preprocessing_activate"] = {"status": r.status_code, "detail": r.json().get("detail", "")[:120],
                                          "still_serving": cli.get("/v1/model").json()["active"]["version"]}
    # 6b. a BAD gate config is activated by mistake (dev shortcut, bypassing the registry): the self-test cannot see it
    r = cli.post("/v1/admin/model:activate", {"bundle_dir": str(v3), "reason": "hotfix (mistake)"}, principal="qe.rahul")
    S["bad_activate_status"] = r.status_code
    S["replay_bad_v3"] = lanes_vs_truth(line_replay(cli, manifest_items(manifest, 60, "test"), 0))
    # ... the escape count jumps -> ROLLBACK (service instantly; the registry stays on its production model)
    rb = rollback(cli, reg, "qe.rahul", reason="defects auto-passed after v3 activation", registry_too=False)
    S["rollback"] = {"service_now": rb["service"]["active"]["version"], "registry_production": reg.production(MODEL).version}
    S["replay_after_rollback"] = lanes_vs_truth(line_replay(cli, manifest_items(manifest, 60, "test"), 0))
    # 7. drift: reference = training images; current = a batch shot through a hazy lens
    man = load_manifest(manifest)
    from PIL import Image

    # windows must span many modules (cells of one module share brightness and vignetting)
    ref_imgs = [np.asarray(Image.open(manifest.parent / r.image_path).convert("L")) for r in man.rows if r.split == "train"]
    hazy, hmeta = generate(SynthConfig(n=240, size=64, seed=99, shift="lens_haze", first_module=301))
    same, _ = generate(SynthConfig(n=600, size=64, seed=98, first_module=401))
    S["drift_same_line"] = drift_report(stats_table(ref_imgs), stats_table(same))
    S["drift_hazy_lens"] = drift_report(stats_table(ref_imgs), stats_table(hazy))
    # 8. active learning on a NEW production batch (never from the frozen test split)
    cands = []
    for img, m in zip(hazy[:60], hmeta[:60]):
        res = cli.inspect(png_bytes(img), m["part_id"], m["product_variant"], batch_id=m["batch_id"])
        cands.append({"part_id": m["part_id"], "score": res.prediction.score if res.prediction else None,
                      "product_variant": m["product_variant"], "slice": f"EL-03/{m['batch_id'][-1]}/{m['product_variant']}"})
    picks = select_for_labelling(cands, reg.production(MODEL).thresholds, budget=12, test_ids=frozen_test_ids(man),
                                 drifted_slices={c["slice"] for c in cands})
    write_batch(picks, out / "labelling_batch.jsonl", "LB-2026-12-02-01")
    S["active_learning"] = {"picked": len(picks), "first": picks[:3]}
    # 9. replace the Day 3-4 stub with real service output
    p = results_from_service(cli, manifest, out / "recorded_results_from_service.jsonl", limit=60)
    S["recorded_results"] = {"path": str(p), "lines": len(p.read_text().splitlines())}
    S["metrics_sample"] = [ln for ln in cli.get("/metrics").text.splitlines() if ln.startswith("pg_inspections_total")]
    S["registry_events"] = [(e["op"], e.get("version") or e.get("to"), e.get("by")) for e in reg.events(MODEL)]
    (out / "m4_summary.json").write_text(json.dumps(S, indent=1, default=str))
    return S


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "lab_output"))
    ap.add_argument("--m2", default=str(REPO / "labs" / "day5" / "m2_training" / "lab_output"))
    ap.add_argument("--takt-ms", type=float, default=1200.0)
    a = ap.parse_args()
    print(json.dumps(run(Path(a.out), Path(a.m2), a.takt_ms), indent=1, default=str))
    print("SYNTHETIC teaching data: these numbers say nothing about a real line.")
