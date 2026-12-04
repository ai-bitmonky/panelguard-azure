"""Shared evaluation helpers for the PanelGuard evidence experiments.

Rule used everywhere: every threshold / gate is chosen on VALIDATION and then applied unchanged to TEST.
"""
import json
import numpy as np
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split


def lab_split(y, seed=42):
    """The lab's Step 1 split: stratified 60/20/20 by cell (NOT by module)."""
    idx = np.arange(len(y))
    tr, rest = train_test_split(idx, test_size=0.4, stratify=y, random_state=seed)
    va, te = train_test_split(rest, test_size=0.5, stratify=y[rest], random_state=seed)
    return tr, va, te


def wilson(k, n, z=1.96):
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = (z / d) * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return (max(0.0, mid - half), min(1.0, mid + half))


def best_acc_threshold(y, s):
    cands = np.unique(np.concatenate([s, [0.5]]))
    accs = [((s >= c).astype(int) == y).mean() for c in cands]
    return float(cands[int(np.argmax(accs))])


def recall_threshold(y, s, recall=0.95):
    """Highest cut-off that still catches >= `recall` of the defects (the lab's Step 2d rule)."""
    d = np.sort(s[y == 1])
    return float(d[int((1 - recall) * len(d))])


def gates(y, s, share=0.05, pile=0.95):
    """Lab Step 3g: low gate lets <=5% of defects below it; high gate = lowest score where auto-stop pile is >=95% defects."""
    d = np.sort(s[y == 1])
    low = float(d[int(share * len(d))])
    order = np.argsort(-s)
    caught = np.cumsum(y[order])
    ok = np.where(caught / np.arange(1, len(s) + 1) >= pile)[0]
    high = float(s[order[ok.max()]]) if len(ok) else float('inf')
    return low, high


def confusion(y, pred):
    tp = int(((pred == 1) & (y == 1)).sum()); fn = int(((pred == 0) & (y == 1)).sum())
    fp = int(((pred == 1) & (y == 0)).sum()); tn = int(((pred == 0) & (y == 0)).sum())
    return tp, fn, fp, tn


def point(y, s, cut):
    pred = (s >= cut).astype(int)
    tp, fn, fp, tn = confusion(y, pred)
    n = len(y)
    return {
        'cut': round(float(cut), 4), 'n': n, 'tp': tp, 'fn': fn, 'fp': fp, 'tn': tn,
        'accuracy': round((tp + tn) / n, 4),
        'accuracy_ci95': [round(v, 4) for v in wilson(tp + tn, n)],
        'recall': round(tp / max(1, tp + fn), 4),
        'recall_ci95': [round(v, 4) for v in wilson(tp, tp + fn)],
        'false_alarm_rate': round(fp / max(1, fp + tn), 4),
        'precision': round(tp / max(1, tp + fp), 4),
    }


def lanes(y, s, low, high):
    lane = np.where(s < low, 0, np.where(s >= high, 2, 1))     # 0 pass, 1 person, 2 stop
    n = len(y); nd = int(y.sum())
    passed_def = int(((lane == 0) & (y == 1)).sum())
    stop_pile = int((lane == 2).sum()); stop_def = int(((lane == 2) & (y == 1)).sum())
    return {
        'low': round(low, 4), 'high': (round(high, 4) if np.isfinite(high) else None),
        'auto_pass_share': round(float((lane == 0).mean()), 4),
        'person_share': round(float((lane == 1).mean()), 4),
        'auto_stop_share': round(float((lane == 2).mean()), 4),
        'automation_rate': round(float((lane != 1).mean()), 4),
        'defects': nd, 'defects_auto_passed': passed_def,
        'defect_escape_rate_auto': round(passed_def / max(1, nd), 4),
        'escape_ci95': [round(v, 4) for v in wilson(passed_def, nd)],
        'auto_stop_precision': (round(stop_def / stop_pile, 4) if stop_pile else None),
        # accuracy of the AUTOMATED decisions only (cells the machine decided alone)
        'auto_decision_accuracy': round(float((((lane == 0) & (y == 0)) | ((lane == 2) & (y == 1))).sum() / max(1, (lane != 1).sum())), 4),
        # system accuracy if a perfect person answers the middle lane (the lab's assumption)
        'system_accuracy_perfect_person': round(float((((lane == 0) & (y == 0)) | ((lane == 2) & (y == 1)) | (lane == 1)).mean()), 4),
    }


def full_report(name, y_val, s_val, y_test, s_test, extra=None):
    """Choose everything on validation, report on test."""
    cut_acc = best_acc_threshold(y_val, s_val)
    cut_rec = recall_threshold(y_val, s_val, 0.95)
    low, high = gates(y_val, s_val)
    R = {
        'name': name,
        'n_val': int(len(y_val)), 'n_test': int(len(y_test)),
        'defects_val': int(y_val.sum()), 'defects_test': int(y_test.sum()),
        'auc_val': round(float(roc_auc_score(y_val, s_val)), 4),
        'auc_test': round(float(roc_auc_score(y_test, s_test)), 4),
        'test_at_0.5': point(y_test, s_test, 0.5),
        'test_at_best_accuracy_cut(val)': point(y_test, s_test, cut_acc),
        'val_at_95recall_cut': point(y_val, s_val, cut_rec),
        'test_at_95recall_cut(val)': point(y_test, s_test, cut_rec),
        'val_lanes': lanes(y_val, s_val, low, high),
        'test_lanes(val gates)': lanes(y_test, s_test, low, high),
    }
    if extra:
        R.update(extra)
    return R


def show(R):
    t = R['test_at_best_accuracy_cut(val)']; r = R['test_at_95recall_cut(val)']; L = R['test_lanes(val gates)']
    print(f"== {R['name']}")
    print(f"   AUC val {R['auc_val']:.3f} test {R['auc_test']:.3f} | test n={R['n_test']} defects={R['defects_test']}")
    print(f"   ACCURACY (best cut from val): {100*t['accuracy']:.1f}%  CI {100*t['accuracy_ci95'][0]:.1f}-{100*t['accuracy_ci95'][1]:.1f} | recall {100*t['recall']:.1f}% | false alarms {100*t['false_alarm_rate']:.1f}%")
    print(f"   AT 95%-RECALL CUT (from val): test recall {100*r['recall']:.1f}% (CI {100*r['recall_ci95'][0]:.1f}-{100*r['recall_ci95'][1]:.1f}) | good cells stopped {100*r['false_alarm_rate']:.1f}% | accuracy {100*r['accuracy']:.1f}%")
    print(f"   THREE LANES (val gates): auto-pass {100*L['auto_pass_share']:.0f}% | person {100*L['person_share']:.0f}% | auto-stop {100*L['auto_stop_share']:.0f}% | defects auto-passed {L['defects_auto_passed']}/{L['defects']} = {100*L['defect_escape_rate_auto']:.1f}% | auto-decision accuracy {100*L['auto_decision_accuracy']:.1f}% | stop precision {L['auto_stop_precision']}")


def save(R, path):
    with open(path, 'w') as f:
        json.dump(R, f, indent=1)
