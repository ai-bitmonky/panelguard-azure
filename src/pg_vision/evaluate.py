"""Evaluation that follows the curriculum's accuracy rules (p.18):

  * accuracy = correctly classified images / ALL evaluated images, with class counts shown
  * show the evaluation population, the class counts and the uncertain / abstained outputs; never drop hard samples
  * per-class precision / recall / F1, confusion matrix, defect miss rate, false-reject rate, AUC
  * Wilson 95 % intervals (and a bootstrap interval) so a small favourable sample is not mistaken for performance
  * per-slice tables (variant, module, batch / shift, image-quality bucket, sure vs ambiguous labels)
  * the three-lane report: automation rate, review rate, accuracy of AUTOMATED decisions, defect escape rate,
    auto-stop precision

Every threshold and gate is chosen on VALIDATION and applied unchanged to TEST.

python -m pg_vision.evaluate --run runs/m2 [--calibration temperature] [--max-escape 0.05] [--min-stop-precision 0.95]
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from collections import defaultdict
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any, Optional

import numpy as np

from pg_common.schemas import Thresholds

from . import calibrate as cal
from .policy import choose_gates, lanes_for

PRED_FIELDS = ("part_id", "split", "label", "label_confidence", "product_variant", "module_id", "batch_id",
               "logit", "score", "contrast")


# ----------------------------------------------------------------------------- intervals
def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for k successes out of n (95 % by default). n = 0 -> (0, 1): we know nothing."""
    if n <= 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = (z / d) * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, mid - half), min(1.0, mid + half))


def bootstrap_ci(values: np.ndarray, stat: Callable[[np.ndarray], float] = np.mean, n_boot: int = 1000,
                 seed: int = 0, alpha: float = 0.05) -> tuple[float, float]:
    """Percentile bootstrap interval of stat(values). values: per-image outcomes (e.g. 1 = correct)."""
    v = np.asarray(values)
    if len(v) == 0:
        return (0.0, 1.0)
    rng = np.random.default_rng(seed)
    b = np.array([stat(v[rng.integers(0, len(v), len(v))]) for _ in range(n_boot)])
    return (float(np.quantile(b, alpha / 2)), float(np.quantile(b, 1 - alpha / 2)))


def _r(x: float, k: int = 4) -> float:
    return round(float(x), k)


def auc(y: np.ndarray, s: np.ndarray) -> Optional[float]:
    from sklearn.metrics import roc_auc_score

    y = np.asarray(y)
    return _r(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else None


# ----------------------------------------------------------------------------- single cut-off
def binary_report(y: Sequence[int], pred: Sequence[int]) -> dict[str, Any]:
    """Plain classification at one cut-off: accuracy = correct / all, with counts and intervals."""
    y = np.asarray(y, dtype=int)
    pred = np.asarray(pred, dtype=int)
    tp = int(((pred == 1) & (y == 1)).sum())
    fn = int(((pred == 0) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum())
    tn = int(((pred == 0) & (y == 0)).sum())
    n = len(y)

    def prf(tp_, fp_, fn_):
        p = tp_ / (tp_ + fp_) if tp_ + fp_ else 0.0
        r = tp_ / (tp_ + fn_) if tp_ + fn_ else 0.0
        return {"precision": _r(p), "recall": _r(r), "f1": _r(2 * p * r / (p + r) if p + r else 0.0), "support": tp_ + fn_}

    return {
        "n": n, "class_counts": {"good": int((y == 0).sum()), "defect": int((y == 1).sum())},
        "confusion": {"tp": tp, "fn": fn, "fp": fp, "tn": tn,
                      "layout": "rows = truth (defect, good); cols = predicted (defect, good)"},
        "accuracy": _r((tp + tn) / n) if n else 0.0,
        "accuracy_ci95_wilson": [_r(v) for v in wilson(tp + tn, n)],
        "accuracy_ci95_bootstrap": [_r(v) for v in bootstrap_ci((pred == y).astype(float))],
        "per_class": {"defect": prf(tp, fp, fn), "good": prf(tn, fn, fp)},
        "defect_miss_rate": _r(fn / (tp + fn)) if tp + fn else None,
        "defect_miss_ci95": [_r(v) for v in wilson(fn, tp + fn)],
        "false_reject_rate": _r(fp / (fp + tn)) if fp + tn else None,
        "false_reject_ci95": [_r(v) for v in wilson(fp, fp + tn)],
    }


def best_accuracy_cut(y: np.ndarray, s: np.ndarray) -> float:
    cands = np.unique(np.concatenate([s, [0.5]]))
    accs = [((s >= c).astype(int) == y).mean() for c in cands]
    return float(cands[int(np.argmax(accs))])


# ----------------------------------------------------------------------------- three lanes
def lane_report(y: Sequence[int], lane: Sequence[int]) -> dict[str, Any]:
    """lane: 0 PASS, 1 REVIEW / NO_VERDICT (a person), 2 STOP."""
    y = np.asarray(y, dtype=int)
    lane = np.asarray(lane, dtype=int)
    n = len(y)
    nd = int(y.sum())
    auto = lane != 1
    correct_auto = int((((lane == 0) & (y == 0)) | ((lane == 2) & (y == 1))).sum())
    n_auto = int(auto.sum())
    escaped = int(((lane == 0) & (y == 1)).sum())
    stop_n = int((lane == 2).sum())
    stop_def = int(((lane == 2) & (y == 1)).sum())
    good_stopped = int(((lane == 2) & (y == 0)).sum())
    return {
        "n": n, "class_counts": {"good": n - nd, "defect": nd},
        "lane_counts": {"pass": int((lane == 0).sum()), "review": int((lane == 1).sum()), "stop": stop_n},
        "automation_rate": _r(n_auto / n) if n else 0.0,
        "review_rate": _r((lane == 1).mean()) if n else 0.0,
        "auto_decisions": n_auto, "auto_correct": correct_auto,
        "auto_decision_accuracy": _r(correct_auto / n_auto) if n_auto else None,
        "auto_decision_accuracy_ci95": [_r(v) for v in wilson(correct_auto, n_auto)],
        # the contract metric with abstentions shown: machine-correct / ALL images (review counted as 'not decided')
        "machine_correct_over_all": _r(correct_auto / n) if n else 0.0,
        # if the person in the middle lane were always right (an assumption, not a measurement)
        "system_accuracy_if_reviewer_perfect": _r((correct_auto + int((lane == 1).sum())) / n) if n else 0.0,
        "defects_auto_passed": escaped,
        "defect_escape_rate": _r(escaped / nd) if nd else None,
        "defect_escape_ci95": [_r(v) for v in wilson(escaped, nd)],
        "auto_stop_precision": _r(stop_def / stop_n) if stop_n else None,
        "good_auto_stopped": good_stopped,
        "false_reject_rate_auto": _r(good_stopped / (n - nd)) if n - nd else None,
    }


# ----------------------------------------------------------------------------- slices
def quality_bucket(contrast: Optional[float]) -> str:
    if contrast is None or (isinstance(contrast, float) and math.isnan(contrast)):
        return "unknown"
    return "low_contrast" if contrast < 60 else ("normal" if contrast < 160 else "high_contrast")


def slice_keys(row: dict) -> dict[str, str]:
    conf = row.get("label_confidence")
    sure = conf is None or conf in (0.0, 1.0) or conf == "" or float(conf) in (0.0, 1.0)
    batch = row.get("batch_id") or ""
    return {"variant": str(row.get("product_variant") or "?"), "module": str(row.get("module_id") or "?"),
            "shift": batch[-1] if batch else "?", "quality": quality_bucket(_f(row.get("contrast"))),
            "label_certainty": "sure" if sure else "ambiguous"}


def slice_tables(rows: list[dict], y: np.ndarray, pred: np.ndarray, lane: np.ndarray, s: np.ndarray,
                 dims: Sequence[str] = ("variant", "module", "shift", "quality", "label_certainty")) -> dict:
    keys = [slice_keys(r) for r in rows]
    out: dict[str, dict] = {}
    for d in dims:
        groups: dict[str, list[int]] = defaultdict(list)
        for i, k in enumerate(keys):
            groups[k[d]].append(i)
        tab = {}
        for g, idx in sorted(groups.items()):
            idx = np.array(idx)
            yy, pp, ll = y[idx], pred[idx], lane[idx]
            nd = int(yy.sum())
            tab[g] = {"n": len(idx), "defects": nd, "accuracy": _r((pp == yy).mean()),
                      "accuracy_ci95": [_r(v) for v in wilson(int((pp == yy).sum()), len(idx))],
                      "recall": _r(((pp == 1) & (yy == 1)).sum() / nd) if nd else None,
                      "recall_ci95": [_r(v) for v in wilson(int(((pp == 1) & (yy == 1)).sum()), nd)],
                      "false_reject_rate": _r(((pp == 1) & (yy == 0)).sum() / (len(idx) - nd)) if len(idx) - nd else None,
                      "review_rate": _r((ll == 1).mean()),
                      "defects_auto_passed": int(((ll == 0) & (yy == 1)).sum()),
                      "auc": auc(yy, s[idx])}
        out[d] = tab
    return out


# ----------------------------------------------------------------------------- predictions IO
def _f(v) -> Optional[float]:
    if v is None or v == "":
        return None
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def write_predictions(rows: list[dict], path: str | Path) -> None:
    with open(path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(PRED_FIELDS), extrasaction="ignore")
        w.writeheader()
        for r in rows:
            w.writerow({k: ("" if r.get(k) is None else r.get(k)) for k in PRED_FIELDS})


def read_predictions(path: str | Path) -> list[dict]:
    with open(path, newline="") as fh:
        rows = list(csv.DictReader(fh))
    for r in rows:
        r["label"] = int(r["label"]) if r.get("label") not in (None, "") else None
        for k in ("label_confidence", "logit", "score", "contrast"):
            r[k] = _f(r.get(k))
    return rows


# ----------------------------------------------------------------------------- the full report
def evaluate(val_rows: list[dict], test_rows: list[dict], calibration: str = "temperature",
             max_defect_escape: float = 0.05, min_stop_precision: float = 0.95, per_variant: bool = True,
             thresholds: Optional[list[Thresholds]] = None, name: str = "model") -> dict[str, Any]:
    """Choose calibration, the accuracy cut-off and the gates on VALIDATION; report everything on TEST."""
    val_rows = [r for r in val_rows if r.get("label") is not None]
    test_rows = [r for r in test_rows if r.get("label") is not None]
    yv = np.array([r["label"] for r in val_rows], dtype=int)
    yt = np.array([r["label"] for r in test_rows], dtype=int)
    zv = np.array([r["logit"] for r in val_rows], dtype=float)
    zt = np.array([r["logit"] for r in test_rows], dtype=float)
    c = cal.fit(calibration, zv, yv)
    sv, st = c(zv), c(zt)
    cut = best_accuracy_cut(yv, sv)
    vv = [r.get("product_variant") or "*" for r in val_rows]
    vt = [r.get("product_variant") or "*" for r in test_rows]
    th = thresholds or choose_gates(yv, sv, max_defect_escape, min_stop_precision, variants=vv, per_variant=per_variant)
    lv = lanes_for(sv, vv, th)
    lt = lanes_for(st, vt, th)
    pred_t = (st >= cut).astype(int)
    rep = {
        "name": name,
        "rule": "calibration, cut-off and gates chosen on validation; test used once for reporting",
        "population": {"val": {"n": len(yv), "defect": int(yv.sum()), "good": int(len(yv) - yv.sum())},
                       "test": {"n": len(yt), "defect": int(yt.sum()), "good": int(len(yt) - yt.sum())}},
        "auc": {"val": auc(yv, sv), "test": auc(yt, st)},
        "calibration": c.to_dict(),
        "ece": {"val_before": _r(cal.ece(yv, cal.sigmoid(zv))), "val_after": _r(cal.ece(yv, sv)),
                "test_before": _r(cal.ece(yt, cal.sigmoid(zt))) if len(yt) else None,
                "test_after": _r(cal.ece(yt, st)) if len(yt) else None},
        "accuracy_cut_from_val": _r(cut),
        "test_single_cut": binary_report(yt, pred_t),
        "thresholds": [t.model_dump() for t in th],
        "gate_targets": {"max_defect_escape": max_defect_escape, "min_stop_precision": min_stop_precision},
        "val_lanes": lane_report(yv, lv),
        "test_lanes": lane_report(yt, lt),
        "test_slices": slice_tables(test_rows, yt, pred_t, lt, st),
    }
    rep["gate_metrics"] = gate_metrics(rep)
    return rep


def gate_metrics(rep: dict) -> dict[str, Any]:
    """Flat numbers the release gate (gates.py) compares against limits and against the baseline."""
    L = rep["test_lanes"]
    var = rep["test_slices"].get("variant", {})
    recalls = [v["recall"] for v in var.values() if v.get("recall") is not None and v["defects"] >= 5]
    return {
        "n_test": L["n"], "defects": L["class_counts"]["defect"],
        "auto_decisions": L["auto_decisions"], "auto_correct": L["auto_correct"],
        "auto_decision_accuracy": L["auto_decision_accuracy"],
        "defects_auto_passed": L["defects_auto_passed"], "defect_escape_rate": L["defect_escape_rate"],
        "false_reject_rate": rep["test_single_cut"]["false_reject_rate"],
        "review_rate": L["review_rate"], "slice_recall_min": min(recalls) if recalls else None,
        "ece": rep["ece"]["test_after"], "accuracy": rep["test_single_cut"]["accuracy"], "auc": rep["auc"]["test"],
    }


def render_markdown(rep: dict) -> str:
    t = rep["test_single_cut"]
    L = rep["test_lanes"]
    p = rep["population"]
    lines = [f"# Evaluation report - {rep['name']}", "", f"Rule: {rep['rule']}.", "",
             f"Population: validation {p['val']['n']} images ({p['val']['defect']} defect / {p['val']['good']} good); "
             f"test {p['test']['n']} images ({p['test']['defect']} defect / {p['test']['good']} good).", "",
             "## Plain classification on test (one cut-off chosen on validation)", "",
             "| metric | value | 95 % interval |", "|---|---|---|",
             f"| accuracy = correct / all images | {100 * t['accuracy']:.1f} % | {100 * t['accuracy_ci95_wilson'][0]:.1f}-{100 * t['accuracy_ci95_wilson'][1]:.1f} % (Wilson) |",
             f"| defect recall | {100 * t['per_class']['defect']['recall']:.1f} % | |",
             f"| defect miss rate | {_pct(t['defect_miss_rate'])} | {100 * t['defect_miss_ci95'][0]:.1f}-{100 * t['defect_miss_ci95'][1]:.1f} % |",
             f"| false-reject rate (good cells stopped) | {_pct(t['false_reject_rate'])} | {100 * t['false_reject_ci95'][0]:.1f}-{100 * t['false_reject_ci95'][1]:.1f} % |",
             f"| AUC (val / test) | {rep['auc']['val']} / {rep['auc']['test']} | |", "",
             f"Confusion (test): TP {t['confusion']['tp']}, FN {t['confusion']['fn']}, FP {t['confusion']['fp']}, TN {t['confusion']['tn']}.", "",
             "## Three lanes on test (gates chosen on validation)", "",
             "Gates: " + ", ".join("{}: low {:.3f} / high {:.3f}".format(x["variant"], x["low"], x["high"]) for x in rep["thresholds"]), "",
             "| metric | value | 95 % interval |", "|---|---|---|",
             f"| automation rate (decided by the machine) | {_pct(L['automation_rate'])} | |",
             f"| review rate (sent to a person) | {_pct(L['review_rate'])} | |",
             f"| accuracy of automated decisions | {_pct(L['auto_decision_accuracy'])} ({L['auto_correct']}/{L['auto_decisions']}) | {100 * L['auto_decision_accuracy_ci95'][0]:.1f}-{100 * L['auto_decision_accuracy_ci95'][1]:.1f} % |",
             f"| machine-correct / all images | {_pct(L['machine_correct_over_all'])} | |",
             f"| defect escape rate (defects auto-passed) | {_pct(L['defect_escape_rate'])} ({L['defects_auto_passed']}/{L['class_counts']['defect']}) | {100 * L['defect_escape_ci95'][0]:.1f}-{100 * L['defect_escape_ci95'][1]:.1f} % |",
             f"| auto-stop precision | {_pct(L['auto_stop_precision'])} | |", "",
             f"Calibration: {rep['calibration']['method']} | ECE test before {rep['ece']['test_before']} -> after {rep['ece']['test_after']}.", "",
             "## Slices (test)", ""]
    for d, tab in rep["test_slices"].items():
        if d == "module" and len(tab) > 12:
            worst = sorted(tab.items(), key=lambda kv: kv[1]["accuracy"])[:5]
            tab = dict(worst)
            lines.append(f"### {d} (5 worst of {len(rep['test_slices'][d])})")
        else:
            lines.append(f"### {d}")
        lines += ["", "| slice | n | defects | accuracy | recall | false rejects | review rate | defects auto-passed |",
                  "|---|---|---|---|---|---|---|---|"]
        for g, v in tab.items():
            lines.append(f"| {g} | {v['n']} | {v['defects']} | {_pct(v['accuracy'])} | {_pct(v['recall'])} | "
                         f"{_pct(v['false_reject_rate'])} | {_pct(v['review_rate'])} | {v['defects_auto_passed']} |")
        lines.append("")
    return "\n".join(lines)


def _pct(v: Optional[float]) -> str:
    return "n/a" if v is None else f"{100 * v:.1f} %"


def write_report(rep: dict, out_dir: str | Path, stem: str = "evaluation_report") -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    j, m = out / f"{stem}.json", out / f"{stem}.md"
    j.write_text(json.dumps(rep, indent=1))
    m.write_text(render_markdown(rep))
    return j, m


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Evaluate a training run (choose on validation, report on test).")
    ap.add_argument("--run", required=True, help="training output folder with predictions_val.csv / predictions_test.csv")
    ap.add_argument("--calibration", default="temperature", choices=["none", "temperature", "isotonic"])
    ap.add_argument("--max-escape", type=float, default=0.05)
    ap.add_argument("--min-stop-precision", type=float, default=0.95)
    ap.add_argument("--no-per-variant", action="store_true")
    ap.add_argument("--out", default=None, help="report folder (default: the run folder)")
    a = ap.parse_args(argv)
    run = Path(a.run)
    rep = evaluate(read_predictions(run / "predictions_val.csv"), read_predictions(run / "predictions_test.csv"),
                   a.calibration, a.max_escape, a.min_stop_precision, not a.no_per_variant, name=run.name)
    j, m = write_report(rep, a.out or run)
    print(render_markdown(rep))
    print(f"wrote {j} and {m}")


if __name__ == "__main__":
    main()
