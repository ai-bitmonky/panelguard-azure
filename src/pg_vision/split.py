"""Leakage-resistant, frozen splits.

Cells of one module share traits (same wafer lot, same stringer, same camera session). If cells of one module land in
both train and test, the model can 'recognise the module' instead of the defect, and test accuracy is optimistic.
So the default split is by GROUP (module_id). Alternatives: by batch, or by time (train on older, test on newest).

Every split is frozen into the manifest (row.split, a new version with parent_version) and checked by
assert_no_group_leakage().
"""
from __future__ import annotations

import hashlib
from collections import defaultdict
from collections.abc import Callable
from typing import Optional

import numpy as np

from pg_common.schemas import DatasetManifest, ManifestRow

SPLITS = ("train", "val", "test")


class LeakageError(AssertionError):
    pass


def _group_key(row: ManifestRow, by: str) -> str:
    if by == "module_id":
        return row.module_id or f"__missing_module__{row.part_id}"
    if by == "batch_id":
        return row.batch_id or f"__missing_batch__{row.part_id}"
    raise ValueError(f"unknown group field {by}")


def group_split(manifest: DatasetManifest, by: str = "module_id", fractions=(0.6, 0.2, 0.2), seed: int = 42,
                stratify: bool = True) -> dict[str, str]:
    """part_id -> split, keeping every group in exactly one split.

    Stratified where possible: groups are sorted by their defect share and dealt round-robin (in a seeded random
    order inside each stratum), so each split gets a similar mix of low- and high-defect groups.
    """
    groups: dict[str, list[ManifestRow]] = defaultdict(list)
    for r in manifest.rows:
        groups[_group_key(r, by)].append(r)
    keys = sorted(groups)
    rng = np.random.default_rng(seed)
    rng.shuffle(keys)
    if stratify:
        def share(k: str) -> float:
            lab = [r.label for r in groups[k] if r.label is not None]
            return float(np.mean(lab)) if lab else 0.0
        keys = sorted(keys, key=share)            # stable sort keeps the seeded order inside ties
    # deal groups so each split's cell count approaches its target fraction
    target = np.array(fractions, dtype=float) / sum(fractions)
    counts = np.zeros(3)
    assign: dict[str, str] = {}
    block = int(round(1 / min(target))) if min(target) > 0 else 3
    for i in range(0, len(keys), block):
        chunk = keys[i:i + block]
        rng.shuffle(chunk)
        for k in chunk:
            total = counts.sum() + len(groups[k])
            deficit = target * total - counts
            s = int(np.argmax(deficit))
            assign[k] = SPLITS[s]
            counts[s] += len(groups[k])
    # With few large groups (for example 3 batches) the dealing above can leave a split empty. If there are at least
    # 3 groups, move the smallest group of the split with the most groups into each empty split. This does not change
    # any split where every split already has a group.
    if len(keys) >= 3:
        for s in SPLITS:
            if s not in assign.values():
                donor = max(SPLITS, key=lambda t: sum(v == t for v in assign.values()))
                k = min((g for g, v in assign.items() if v == donor), key=lambda g: (len(groups[g]), g))
                assign[k] = s
    return {r.part_id: assign[_group_key(r, by)] for r in manifest.rows}


def time_split(manifest: DatasetManifest, fractions=(0.6, 0.2, 0.2)) -> dict[str, str]:
    """Train on the oldest cells, validate on the next, test on the NEWEST. Rows without a timestamp go to train
    (they can never be in the frozen test set: we cannot prove when they were made)."""
    dated = sorted([r for r in manifest.rows if r.captured_at is not None], key=lambda r: (r.captured_at, r.part_id))
    n = len(dated)
    a = int(round(fractions[0] / sum(fractions) * n))
    b = int(round((fractions[0] + fractions[1]) / sum(fractions) * n))
    out = {r.part_id: "train" for r in manifest.rows}
    for i, r in enumerate(dated):
        out[r.part_id] = "train" if i < a else ("val" if i < b else "test")
    return out


def random_split(manifest: DatasetManifest, fractions=(0.6, 0.2, 0.2), seed: int = 42) -> dict[str, str]:
    """The NAIVE cell-level split (what the browser lab did). Kept only to demonstrate leakage."""
    rng = np.random.default_rng(seed)
    ids = [r.part_id for r in manifest.rows]
    perm = rng.permutation(len(ids))
    n = len(ids)
    a = int(round(fractions[0] / sum(fractions) * n))
    b = int(round((fractions[0] + fractions[1]) / sum(fractions) * n))
    return {ids[j]: ("train" if i < a else ("val" if i < b else "test")) for i, j in enumerate(perm)}


def assert_no_group_leakage(manifest: DatasetManifest, by: str = "module_id",
                            assignment: Optional[dict[str, str]] = None) -> None:
    """Raise LeakageError if any group (module/batch) has cells in more than one split."""
    seen: dict[str, set[str]] = defaultdict(set)
    for r in manifest.rows:
        s = assignment.get(r.part_id) if assignment is not None else r.split
        if s is None:
            continue
        seen[_group_key(r, by)].add(s)
    bad = {g: sorted(s) for g, s in seen.items() if len(s) > 1}
    if bad:
        first = sorted(bad)[:5]
        raise LeakageError(f"{len(bad)} {by} group(s) cross splits, e.g. " + "; ".join(f"{g}: {bad[g]}" for g in first))


def leaking_groups(manifest: DatasetManifest, assignment: dict[str, str], by: str = "module_id") -> list[str]:
    try:
        assert_no_group_leakage(manifest, by, assignment)
        return []
    except LeakageError:
        seen: dict[str, set[str]] = defaultdict(set)
        for r in manifest.rows:
            seen[_group_key(r, by)].add(assignment[r.part_id])
        return sorted(g for g, s in seen.items() if len(s) > 1)


def exclude_flagged(manifest: DatasetManifest, flags_prefixes=("corrupt", "wrong_size", "exact_duplicate_of",
                                                                "near_duplicate_of")) -> DatasetManifest:
    """Drop rows the audit flagged as unusable or duplicate BEFORE splitting (duplicates across splits = leakage)."""
    keep = [r for r in manifest.rows if not any(f.startswith(p) for f in r.flags for p in flags_prefixes)]
    return manifest.model_copy(update={"rows": keep})


def freeze(manifest: DatasetManifest, assignment: dict[str, str], policy: str, version: Optional[str] = None,
           by: Optional[str] = "module_id") -> DatasetManifest:
    """Write the split into the rows and return a NEW manifest version whose parent is the input version.

    The version id is derived from the content (part ids, labels, splits), so the same split always gets the same id.
    """
    rows = [r.model_copy(update={"split": assignment[r.part_id]}) for r in manifest.rows]
    h = hashlib.sha256("|".join(f"{r.part_id}:{r.label}:{r.split}:{r.sha256}" for r in rows).encode()).hexdigest()[:10]
    out = manifest.model_copy(update={"rows": rows, "parent_version": manifest.version,
                                      "version": version or f"{manifest.version}-split-{h}", "split_policy": policy})
    if by:
        assert_no_group_leakage(out, by)
    return out


def split_summary(manifest: DatasetManifest) -> dict:
    """Class counts per split + groups per split: the evidence that every split is representative."""
    out = manifest.class_counts()
    groups: dict[str, set[str]] = defaultdict(set)
    variants: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for r in manifest.rows:
        groups[r.split or "unassigned"].add(r.module_id or "?")
        variants[r.split or "unassigned"][r.product_variant] += 1
    return {s: {**out[s], "modules": len(groups[s]), "variants": dict(variants[s])} for s in out}


def leakage_demo(manifest: DatasetManifest, features: np.ndarray, fit_score: Callable[[np.ndarray, np.ndarray,
                 np.ndarray], np.ndarray], seed: int = 42) -> dict:
    """Show the optimism of a random cell-level split vs the group split, with the SAME model and features.

    features: [n, d] aligned with manifest.rows. fit_score(X_train, y_train, X_test) -> scores for X_test.
    Returns test AUC for both splits. The random split is usually higher: that gap is leakage, not skill.
    """
    from sklearn.metrics import roc_auc_score

    y = np.array([r.label if r.label is not None else -1 for r in manifest.rows])
    ok = y >= 0
    out = {}
    for name, assign in (("random_cell_split", random_split(manifest, seed=seed)),
                         ("group_module_split", group_split(manifest, seed=seed))):
        sp = np.array([assign[r.part_id] for r in manifest.rows])
        tr = ok & (sp == "train")
        te = ok & (sp == "test")
        s = fit_score(features[tr], y[tr], features[te])
        out[name] = {"test_auc": round(float(roc_auc_score(y[te], s)), 4), "n_test": int(te.sum()),
                     "leaking_modules": len(leaking_groups(manifest, assign))}
    out["optimism_auc"] = round(out["random_cell_split"]["test_auc"] - out["group_module_split"]["test_auc"], 4)
    return out
