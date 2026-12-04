"""Day 5 M3 - engineering improvement towards >95 % (SYNTHETIC data; numbers say nothing about a real line).

    python labs/day5/m3_accuracy_engineering/solution/lab_m3.py [--m2 labs/day5/m2_training/lab_output]

Steps: baseline errors on VALIDATION -> failure taxonomy -> ONE hypothesis-led experiment compared on validation
(module-grouped cross-fitting, so the gates are never judged on the cells they were fitted on) -> improvement log ->
ONE final held-out test evaluation, reported with the three-lane definition, class counts and intervals.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from pg_common.schemas import Thresholds  # noqa: E402
from pg_vision import calibrate as cal  # noqa: E402
from pg_vision.audit import handcrafted_features  # noqa: E402
from pg_vision.errors import Experiment, ImprovementLog, error_grid, tag_failures, taxonomy_counts, worst_errors  # noqa: E402
from pg_vision.evaluate import evaluate, lane_report, read_predictions, render_markdown  # noqa: E402
from pg_vision.policy import lanes_for  # noqa: E402
from pg_vision.synth import load_manifest  # noqa: E402

HERE = Path(__file__).resolve().parents[1]


# ----------------------------------------------------------------------------- the two lab gaps
def choose_gates(y_val, s_val, max_escape: float = 0.05, min_stop_precision: float = 0.95) -> tuple[float, float]:
    """Two gates from VALIDATION data. low: at most floor(max_escape * n_defects) validation defects score below it
    (they would be auto-passed). high: the lowest score such that, of all cells scoring >= high, at least
    min_stop_precision are defects (if no score qualifies, return 1.01 = nothing is auto-stopped). Return
    (min(low, high), high). With no defects at all return (0.0, 1.01): nothing auto-passes, nothing auto-stops."""
    # >>> lab gap 1: choose the two gates on validation
    y = np.asarray(y_val, dtype=int)
    s = np.asarray(s_val, dtype=float)
    d = np.sort(s[y == 1])
    if len(d) == 0:
        return 0.0, 1.01
    low = float(d[min(int(math.floor(max_escape * len(d))), len(d) - 1)])
    order = np.argsort(-s, kind="stable")
    prec = np.cumsum(y[order]) / np.arange(1, len(s) + 1)
    ss = s[order]
    last_of_tie = np.r_[ss[1:] != ss[:-1], True]
    ok = np.nonzero(last_of_tie & (prec >= min_stop_precision))[0]
    high = float(ss[ok.max()]) if len(ok) else 1.01
    return min(low, high), high
    # <<< lab gap 1


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95 % Wilson score interval for k successes in n trials. n == 0 -> (0.0, 1.0)."""
    # >>> lab gap 2: Wilson interval
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = (z / d) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, mid - half), min(1.0, mid + half))
    # <<< lab gap 2


# ----------------------------------------------------------------------------- the rest of the lab (given)
def ensure_m2(m2: Path) -> Path:
    """Use the M2 output if it exists; otherwise build a small one (tiny CNN, 64 px)."""
    if (m2 / "run" / "predictions_val.csv").exists():
        return m2
    sys.path.insert(0, str(REPO / "labs" / "day5" / "m2_training" / "solution"))
    import lab_m2  # type: ignore

    lab_m2.run(m2)
    return m2


def thresholds_for(rows: list[dict], scores: np.ndarray, per_variant: bool, **kw) -> list[Thresholds]:
    y = np.array([r["label"] for r in rows])
    lo, hi = choose_gates(y, scores, **kw)
    th = [Thresholds(low=lo, high=hi, variant="*")]
    if per_variant:
        v = np.array([r["product_variant"] for r in rows])
        for name in sorted(set(v)):
            m = v == name
            if y[m].sum() >= 10:
                lo, hi = choose_gates(y[m], scores[m], **kw)
                th.append(Thresholds(low=lo, high=hi, variant=str(name)))
    return th


def crossfit(val: list[dict], calibration: str, per_variant: bool, **kw) -> dict:
    """Fit calibration + gates on one half of the validation MODULES, measure lanes on the other half, and swap."""
    mods = sorted({r["module_id"] for r in val})
    halves = [set(mods[0::2]), set(mods[1::2])]
    ys, lanes = [], []
    for a, b in ((0, 1), (1, 0)):
        fit = [r for r in val if r["module_id"] in halves[a]]
        ev = [r for r in val if r["module_id"] in halves[b]]
        if not fit or not ev or sum(r["label"] for r in fit) == 0:
            continue
        zf = np.array([r["logit"] for r in fit])
        c = cal.fit(calibration, zf, np.array([r["label"] for r in fit]))
        th = thresholds_for(fit, c(zf), per_variant, **kw)
        se = c(np.array([r["logit"] for r in ev]))
        lanes += list(lanes_for(se, [r["product_variant"] for r in ev], th))
        ys += [r["label"] for r in ev]
    rep = lane_report(ys, lanes)
    lo, hi = wilson(rep["auto_correct"], rep["auto_decisions"])
    rep["auto_decision_accuracy_ci95_lab"] = [round(lo, 4), round(hi, 4)]
    return rep


def run(out: Path, m2: Path, max_escape: float = 0.05, min_stop_precision: float = 0.95,
        run_dir: Path | None = None) -> dict:
    """run_dir: the training run to analyse (default <m2>/run). The images and the frozen manifest come from <m2>/data."""
    out.mkdir(parents=True, exist_ok=True)
    m2 = ensure_m2(m2)
    run_dir = Path(run_dir) if run_dir else m2 / "run"
    val = read_predictions(run_dir / "predictions_val.csv")
    test = read_predictions(run_dir / "predictions_test.csv")
    man = load_manifest(m2 / "data" / "manifest.frozen.json")
    root = m2 / "data"
    by_id = {r.part_id: r for r in man.rows}
    grey = {pid: np.asarray(Image.open(root / by_id[pid].image_path).convert("L")) for pid in [r["part_id"] for r in val]}
    # 1. errors on VALIDATION (cut = 0.5 on the calibrated score of the baseline)
    c0 = cal.fit("temperature", np.array([r["logit"] for r in val]), np.array([r["label"] for r in val]))
    for r in val:
        r["cal"] = float(c0(np.array([r["logit"]]))[0])
    worst = worst_errors(val, cut=0.5, k=8, score_key="cal")
    error_grid(worst["false_passes_missed_defects"] + worst["false_rejects"], grey, out / "val_errors.png", title_key="cal")
    train_ids = [r.part_id for r in man.rows if r.split == "train"][:200]
    Ftr = np.stack([handcrafted_features(np.asarray(Image.open(root / by_id[p].image_path).convert("L"))) for p in train_ids])
    Fv = np.stack([handcrafted_features(grey[r["part_id"]]) for r in val])
    dtypes = {r.part_id: next((f.split(":", 1)[1] for f in r.flags if f.startswith("defect_type:")), "good") for r in man.rows}
    tagged = tag_failures(val, cut=0.5, features=Fv, train_features=Ftr, defect_types=dtypes, score_key="cal")
    taxonomy = taxonomy_counts(tagged)
    by_type: dict[str, int] = {}
    for e in tagged:
        by_type[e["defect_type"] or "good"] = by_type.get(e["defect_type"] or "good", 0) + 1
    # 2. one hypothesis-led experiment, compared on validation (cross-fitted by module): ONE change at a time
    configs = {"before: escape <= 5 %, stop precision >= 95 %": {"max_escape": max_escape, "min_stop_precision": min_stop_precision},
               "after: escape <= 2 %, stop precision >= 99 %": {"max_escape": 0.02, "min_stop_precision": 0.99}}
    results = {name: crossfit(val, "temperature", False, **kw) for name, kw in configs.items()}
    keys = ("automation_rate", "review_rate", "auto_decision_accuracy", "defect_escape_rate", "auto_stop_precision")
    before, after = [{k: results[n][k] for k in keys} for n in configs]
    better = (after["defect_escape_rate"] or 0) < (before["defect_escape_rate"] or 0) and after["review_rate"] <= 0.40
    decision = ("keep: fewer defects auto-passed on validation, review rate within the 40 % staffing limit" if better else
                "revert / inconclusive: no fewer escapes on validation, or the review rate exceeds 40 %")
    log = ImprovementLog(out / "improvement_log.jsonl")
    log.add(Experiment(
        hypothesis="Defects escape because the gates collapse into one cut-off (no review lane); stricter gate targets "
                   "open a review lane that catches the uncertain defects",
        change="gate targets: max defect escape 5 % -> 2 %, min auto-stop precision 95 % -> 99 % (calibration unchanged)",
        metric="validation, module-cross-fitted: defect escape rate and review rate",
        before=before, after=after, decision=decision, failure_category="missed defects near the cut-off",
        dataset_version=man.version, model_version="m2-baseline"))
    (out / "improvement_log.md").write_text(log.markdown())
    # 3. ONE final held-out evaluation with the chosen configuration
    chosen = configs[list(configs)[1]] if better else configs[list(configs)[0]]
    zv = np.array([r["logit"] for r in val])
    cv = cal.fit("temperature", zv, np.array([r["label"] for r in val]))
    th = thresholds_for(val, cv(zv), False, **chosen)
    final = evaluate(val, test, calibration="temperature", thresholds=th, name="m3-final-heldout")
    L = final["test_lanes"]
    lo, hi = wilson(L["auto_correct"], L["auto_decisions"])
    elo, ehi = wilson(L["defects_auto_passed"], L["class_counts"]["defect"])
    md = ["# Final held-out evaluation (SYNTHETIC teaching data)", "",
          f"Evaluated population: {L['n']} test images = {L['class_counts']['defect']} defect + {L['class_counts']['good']} good. "
          "Nothing removed. The test split was read once, after every choice was fixed on validation.", "",
          "| definition | value |", "|---|---|",
          f"| plain accuracy = correct / all images (one cut-off) | {100 * final['test_single_cut']['accuracy']:.1f} % |",
          f"| accuracy of automated decisions (machine decided alone) | {100 * (L['auto_decision_accuracy'] or 0):.1f} % "
          f"({L['auto_correct']}/{L['auto_decisions']}), 95 % CI {100 * lo:.1f}-{100 * hi:.1f} % |",
          f"| review rate (sent to a person) | {100 * L['review_rate']:.1f} % |",
          f"| defect escape rate (defects auto-passed / all defects) | {100 * (L['defect_escape_rate'] or 0):.1f} % "
          f"({L['defects_auto_passed']}/{L['class_counts']['defect']}), 95 % CI {100 * elo:.1f}-{100 * ehi:.1f} % |",
          f"| machine-correct / all images (review counted as not decided) | {100 * L['machine_correct_over_all']:.1f} % |", "",
          "Residual failure slices (test): see the slice tables below.", "", render_markdown(final).split("## Slices (test)")[1]]
    (out / "final_report.md").write_text("\n".join(md))
    (out / "final_report.json").write_text(json.dumps(final, indent=1))
    summary = {"validation_errors": {"missed_defects": len([e for e in tagged if e["label"] == 1]),
                                     "false_rejects": len([e for e in tagged if e["label"] == 0]),
                                     "by_true_type": by_type, "taxonomy": taxonomy},
               "experiment": {"before": before, "after": after, "decision": decision, "chosen_gate_targets": chosen},
               "final_test": {"n": L["n"], "defects": L["class_counts"]["defect"], "good": L["class_counts"]["good"],
                              "plain_accuracy": final["test_single_cut"]["accuracy"],
                              "auto_decision_accuracy": L["auto_decision_accuracy"], "auto_ci95": [round(lo, 4), round(hi, 4)],
                              "review_rate": L["review_rate"], "defect_escape_rate": L["defect_escape_rate"],
                              "escape_ci95": [round(elo, 4), round(ehi, 4)],
                              "thresholds": [t.model_dump() for t in th]}}
    (out / "m3_summary.json").write_text(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "lab_output"))
    ap.add_argument("--m2", default=str(REPO / "labs" / "day5" / "m2_training" / "lab_output"))
    ap.add_argument("--run", default=None, help="another training run folder on the same M2 data (default <m2>/run)")
    a = ap.parse_args()
    print(json.dumps(run(Path(a.out), Path(a.m2), run_dir=a.run), indent=1))
    print("SYNTHETIC teaching data: these numbers say nothing about a real line.")
