"""Dataset audit: is this data good enough for an accuracy number to mean anything?

python -m pg_vision.audit --manifest data/synth/m1/manifest.json --out reports/m1_audit

Checks: unreadable / corrupt files, wrong size or mode, sha256 mismatch, exact duplicates (sha256), near-duplicates
(thumbnail correlation; perceptual-hash distance reported), class balance per split / variant / module, missing metadata, label-ambiguity share,
per-image quality stats (mean, contrast, sharpness) with robust outliers. Optionally: label-noise suspects from
out-of-fold scores. Writes audit.json + audit.md and returns the manifest with flags added (never deletes rows).
"""
from __future__ import annotations

import argparse
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image
from scipy import ndimage

from pg_common.schemas import DatasetManifest

from .preprocess import image_stats

REQUIRED_META = ("module_id", "batch_id", "captured_at", "product_variant")


def _load(path: Path) -> tuple[Optional[np.ndarray], str, tuple[int, int], str]:
    """-> (grey array or None, mode, (w,h), error)"""
    try:
        with Image.open(path) as im:
            im.load()
            return np.asarray(im.convert("L"), dtype=np.uint8), im.mode, im.size, ""
    except Exception as e:  # corrupt / truncated / not an image
        return None, "", (0, 0), f"{type(e).__name__}: {e}"[:160]


def _phash_bits(g: np.ndarray) -> np.ndarray:
    import imagehash

    return imagehash.phash(Image.fromarray(g), hash_size=8).hash.flatten()


def _robust_outliers(values: dict[str, float], z: float = 3.5) -> list[str]:
    if len(values) < 5:
        return []
    v = np.array(list(values.values()))
    med = np.median(v)
    mad = np.median(np.abs(v - med)) or 1e-9
    return [k for k, x in values.items() if abs(0.6745 * (x - med) / mad) > z]


def audit(manifest: DatasetManifest, root: str | Path, near_dup_corr: float = 0.995,
          expected_size: Optional[tuple[int, int]] = None) -> tuple[dict, DatasetManifest]:
    root = Path(root)
    flags: dict[str, list[str]] = defaultdict(list)
    stats: dict[str, dict] = {}
    sizes: Counter = Counter()
    modes: Counter = Counter()
    by_sha: dict[str, list[str]] = defaultdict(list)
    corrupt, missing_file, sha_mismatch = [], [], []
    hashes: dict[str, np.ndarray] = {}
    thumbs: dict[str, np.ndarray] = {}
    by_sha_of: dict[str, str] = {}
    info: dict[str, tuple] = {}
    for r in manifest.rows:
        p = root / r.image_path
        if not p.exists():
            missing_file.append(r.part_id)
            flags[r.part_id].append("missing_file")
            continue
        data = p.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        by_sha[sha].append(r.part_id)
        by_sha_of[r.part_id] = sha
        if sha != r.sha256:
            sha_mismatch.append(r.part_id)
            flags[r.part_id].append("sha256_mismatch")
        g, mode, size, err = _load(p)
        if g is None:
            corrupt.append({"part_id": r.part_id, "error": err})
            flags[r.part_id].append("corrupt")
            continue
        sizes[size] += 1
        modes[mode] += 1
        info[r.part_id] = (mode, size)
        stats[r.part_id] = image_stats(g)
        hashes[r.part_id] = _phash_bits(g)
        t = np.asarray(Image.fromarray(g).resize((32, 32), Image.Resampling.BILINEAR), dtype=np.float32).ravel()
        thumbs[r.part_id] = (t - t.mean()) / (t.std() + 1e-6)
    exp = expected_size or (sizes.most_common(1)[0][0] if sizes else None)
    exp_mode = modes.most_common(1)[0][0] if modes else "L"
    wrong_size = [pid for pid, (m, s) in info.items() if s != exp]
    wrong_mode = [pid for pid, (m, s) in info.items() if m != exp_mode]
    for pid in wrong_size:
        flags[pid].append("wrong_size")
    for pid in wrong_mode:
        flags[pid].append("wrong_mode")
    exact = [ids for ids in by_sha.values() if len(ids) > 1]
    for ids in exact:
        for pid in ids[1:]:
            flags[pid].append(f"exact_duplicate_of:{ids[0]}")
    # near-duplicates: correlation of 32x32 thumbnails (robust to small exposure/noise changes), phash distance reported
    near = []
    exact_pairs = {frozenset((ids[0], x)) for ids in exact for x in ids[1:]}
    pids = [p for p in thumbs if p not in wrong_size]
    if len(pids) > 1:
        T = np.stack([thumbs[p] for p in pids])
        C = T @ T.T / T.shape[1]
        iu, ju = np.nonzero(np.triu(C, 1) >= near_dup_corr)
        for i, j in zip(iu, ju, strict=False):
            a, b = pids[int(i)], pids[int(j)]
            if frozenset((a, b)) in exact_pairs or by_sha_of.get(a) == by_sha_of.get(b):
                continue
            near.append({"a": a, "b": b, "corr": round(float(C[i, j]), 4),
                         "phash_distance": int((hashes[a] != hashes[b]).sum())})
            flags[b].append(f"near_duplicate_of:{a}")
    # metadata, labels, balance
    missing_meta = {r.part_id: [f for f in REQUIRED_META if getattr(r, f) in (None, "")] for r in manifest.rows}
    missing_meta = {k: v for k, v in missing_meta.items() if v}
    for pid, fs in missing_meta.items():
        flags[pid].append("missing_metadata:" + ",".join(fs))
    unlabelled = [r.part_id for r in manifest.rows if r.label is None]
    ambiguous = [r.part_id for r in manifest.rows if r.label_confidence is not None and 0 < r.label_confidence < 1]
    for pid in ambiguous:
        flags[pid].append("label_ambiguous")
    balance: dict[str, dict] = {"by_split": manifest.class_counts(), "by_variant": {}, "by_module": {}}
    for key, attr in (("by_variant", "product_variant"), ("by_module", "module_id")):
        d: dict[str, Counter] = defaultdict(Counter)
        for r in manifest.rows:
            d[str(getattr(r, attr))]["defect" if r.label == 1 else ("good" if r.label == 0 else "unlabelled")] += 1
        balance[key] = {k: dict(v) for k, v in sorted(d.items())}
    # quality outliers
    outliers = {}
    for k in ("mean", "contrast", "sharpness"):
        o = _robust_outliers({p: s[k] for p, s in stats.items()})
        outliers[k] = o
        for pid in o:
            flags[pid].append(f"quality_outlier:{k}")
    qsum = {k: {"p01": round(float(np.percentile(v, 1)), 1), "median": round(float(np.median(v)), 1),
                "p99": round(float(np.percentile(v, 99)), 1)}
            for k in ("mean", "contrast", "sharpness") for v in [[s[k] for s in stats.values()] or [0.0]]}
    n = len(manifest.rows)
    report = {
        "dataset": manifest.name, "version": manifest.version, "n_rows": n,
        "expected_size": list(exp) if exp else None, "expected_mode": exp_mode,
        "problems": {
            "missing_file": missing_file, "corrupt": corrupt, "sha256_mismatch": sha_mismatch,
            "wrong_size": wrong_size, "wrong_mode": wrong_mode, "exact_duplicates": exact, "near_duplicates": near,
            "missing_metadata": missing_meta, "unlabelled": unlabelled,
        },
        "label_ambiguity_share": round(len(ambiguous) / max(1, n), 4),
        "class_balance": balance, "quality_summary": qsum, "quality_outliers": outliers,
        "usable_rows": n - len({*missing_file, *[c["part_id"] for c in corrupt], *wrong_size}),
    }
    rows = []
    for r in manifest.rows:
        add = [f for f in flags.get(r.part_id, []) if f not in r.flags]
        rows.append(r.model_copy(update={"flags": list(r.flags) + add}) if add else r)
    return report, manifest.model_copy(update={"rows": rows})


def render_markdown(rep: dict) -> str:
    p = rep["problems"]
    lines = [f"# Data audit - {rep['dataset']} {rep['version']}", "",
             f"Rows: {rep['n_rows']} | usable: {rep['usable_rows']} | expected size {rep['expected_size']} mode {rep['expected_mode']}", "",
             "| check | count | examples |", "|---|---|---|"]

    def ex(v, k=3):
        if isinstance(v, dict):
            v = list(v)
        return ", ".join(str(x if not isinstance(x, dict) else x.get("part_id", x)) for x in v[:k])

    for k in ("missing_file", "corrupt", "sha256_mismatch", "wrong_size", "wrong_mode", "exact_duplicates",
              "near_duplicates", "missing_metadata", "unlabelled"):
        lines.append(f"| {k} | {len(p[k])} | {ex(p[k])} |")
    lines += ["", f"Label-ambiguity share: {100 * rep['label_ambiguity_share']:.1f}%", "", "## Class balance by split", "",
              "| split | good | defect | unlabelled |", "|---|---|---|---|"]
    for s, c in rep["class_balance"]["by_split"].items():
        lines.append(f"| {s} | {c['good']} | {c['defect']} | {c['unlabelled']} |")
    lines += ["", "## Class balance by variant", "", "| variant | good | defect |", "|---|---|---|"]
    for v, c in rep["class_balance"]["by_variant"].items():
        lines.append(f"| {v} | {c.get('good', 0)} | {c.get('defect', 0)} |")
    lines += ["", "## Image quality (grey levels 0-255; sharpness = Laplacian variance)", "",
              "| stat | p01 | median | p99 | outliers |", "|---|---|---|---|---|"]
    for k, q in rep["quality_summary"].items():
        lines.append(f"| {k} | {q['p01']} | {q['median']} | {q['p99']} | {len(rep['quality_outliers'][k])} |")
    if rep.get("label_suspects"):
        lines += ["", "## Label-noise suspects (high disagreement between label and out-of-fold score)", ""]
        lines += [f"- {s['part_id']}: label {s['label']}, out-of-fold score {s['score']:.2f}" for s in rep["label_suspects"]]
    return "\n".join(lines) + "\n"


def write_report(rep: dict, out_dir: str | Path) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    j, m = out / "audit.json", out / "audit.md"
    j.write_text(json.dumps(rep, indent=1, default=str))
    m.write_text(render_markdown(rep))
    return j, m


# ----------------------------------------------------------------------------- cheap features + label-noise suspects
def handcrafted_features(g: np.ndarray, size: int = 64) -> np.ndarray:
    """Cheap, model-free features (~1 ms per image, no GPU). Thin dark structures (black top-hat) after removing the
    regular busbar / finger pattern (column and row medians), dark-area shares, global spread and 4x4 block means.
    Good enough to find obvious label errors and to demonstrate split leakage; not a production model."""
    a = np.asarray(Image.fromarray(g).resize((size, size), Image.Resampling.BILINEAR), dtype=np.float32)
    a = a / (np.median(a) + 1e-6)
    bth = ndimage.grey_closing(a, size=(5, 5)) - a                   # thin dark lines light up
    bth = bth - np.median(bth, axis=0, keepdims=True)                 # vertical busbars vanish
    bth = bth - np.median(bth, axis=1, keepdims=True)                 # horizontal fingers vanish
    bth = np.clip(bth, 0, None)
    q = np.percentile(bth, [90, 95, 98, 99, 99.5])
    dark = [(a < t).mean() for t in (0.5, 0.65, 0.8)]
    blocks = a.reshape(4, size // 4, 4, size // 4).mean(axis=(1, 3)).ravel()
    return np.concatenate([q, [bth.max(), (bth > 0.15).mean(), (bth > 0.3).mean()], dark, [a.std()], blocks]).astype(np.float32)


def label_suspects(labels: np.ndarray, oof_scores: np.ndarray, part_ids: list[str], k: int = 10,
                   min_disagreement: float = 0.7) -> list[dict]:
    """Rows whose label strongly disagrees with an OUT-OF-FOLD score (high loss). Candidates for expert re-labelling,
    never automatic flips."""
    dis = np.abs(labels.astype(float) - oof_scores)
    order = np.argsort(-dis)
    return [{"part_id": part_ids[i], "label": int(labels[i]), "score": round(float(oof_scores[i]), 4),
             "disagreement": round(float(dis[i]), 4)} for i in order[:k] if dis[i] >= min_disagreement]


def oof_scores(features: np.ndarray, labels: np.ndarray, groups: list[str], folds: int = 5, seed: int = 0) -> np.ndarray:
    """Out-of-fold probabilities from a small logistic regression, folds grouped by module (no leakage)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import GroupKFold
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    out = np.zeros(len(labels))
    gkf = GroupKFold(n_splits=min(folds, len(set(groups))))
    for tr, te in gkf.split(features, labels, groups):
        clf = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, C=1.0, class_weight="balanced"))
        clf.fit(features[tr], labels[tr])
        out[te] = clf.predict_proba(features[te])[:, 1]
    return out


def main(argv: list[str] | None = None) -> None:
    from .synth import load_manifest, save_manifest

    ap = argparse.ArgumentParser(description="Audit an image dataset manifest.")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True, help="folder for audit.json / audit.md")
    ap.add_argument("--write-flags", action="store_true", help="write the flagged manifest next to the report")
    a = ap.parse_args(argv)
    mp = Path(a.manifest)
    man = load_manifest(mp)
    rep, flagged = audit(man, mp.parent)
    j, m = write_report(rep, a.out)
    if a.write_flags:
        save_manifest(flagged, Path(a.out) / "manifest.flagged.json")
    print(render_markdown(rep))
    print(f"wrote {j} and {m}")


if __name__ == "__main__":
    main()
