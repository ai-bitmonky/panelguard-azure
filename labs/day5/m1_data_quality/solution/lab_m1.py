"""Day 5 M1 - image data quality and preprocessing (SYNTHETIC data; numbers say nothing about a real line).

    python labs/day5/m1_data_quality/solution/lab_m1.py [--out labs/day5/m1_data_quality/lab_output]

Steps: generate a small synthetic set WITH planted problems -> audit -> label-noise suspects -> group split (yours) ->
leakage check (yours) -> freeze -> show the leakage optimism of a random split -> transformed samples sheet.
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "src"))

from pg_common.schemas import DatasetManifest  # noqa: E402
from pg_vision import audit as audit_mod  # noqa: E402
from pg_vision import split as split_mod  # noqa: E402
from pg_vision.synth import SynthConfig, save_manifest, write_dataset  # noqa: E402

HERE = Path(__file__).resolve().parents[1]


class LeakageError(AssertionError):
    pass


# ----------------------------------------------------------------------------- the two lab gaps
def group_split(manifest: DatasetManifest, by: str = "module_id", fractions=(0.6, 0.2, 0.2), seed: int = 42) -> dict[str, str]:
    """Return {part_id: "train" | "val" | "test"} so that every group (all cells with the same `by` value) lands in
    exactly ONE split, and the split sizes (in cells) are close to `fractions`. Rows with a missing group value get
    a group of their own. Deterministic for a given seed."""
    # >>> lab gap 1: assign whole groups to splits
    groups: dict[str, list[str]] = defaultdict(list)
    for r in manifest.rows:
        groups[getattr(r, by) or f"__none__{r.part_id}"].append(r.part_id)
    keys = sorted(groups)
    np.random.default_rng(seed).shuffle(keys)
    target = np.array(fractions, dtype=float) / sum(fractions)
    counts = np.zeros(3)
    out: dict[str, str] = {}
    for k in keys:                                   # give each group to the split that is most behind its target
        s = int(np.argmax(target * (counts.sum() + len(groups[k])) - counts))
        counts[s] += len(groups[k])
        for pid in groups[k]:
            out[pid] = ("train", "val", "test")[s]
    return out
    # <<< lab gap 1


def assert_no_leakage(manifest: DatasetManifest, assignment: dict[str, str], by: str = "module_id") -> None:
    """Raise LeakageError naming the offending groups if any group has cells in more than one split."""
    # >>> lab gap 2: the leakage assertion
    seen: dict[str, set[str]] = defaultdict(set)
    for r in manifest.rows:
        if r.part_id in assignment:
            seen[getattr(r, by) or f"__none__{r.part_id}"].add(assignment[r.part_id])
    bad = sorted(g for g, s in seen.items() if len(s) > 1)
    if bad:
        raise LeakageError(f"{len(bad)} {by} group(s) cross splits: {bad[:5]}")
    # <<< lab gap 2


# ----------------------------------------------------------------------------- the rest of the lab (given)
def make_dataset(out: Path, n: int = 360, size: int = 64, seed: int = 11) -> DatasetManifest:
    # 2 modules per shift: the 6 modules come from 3 shifts, so batch_id has 3 values (B-2026-11-20-A/B/C)
    return write_dataset(SynthConfig(n=n, size=size, seed=seed, difficulty="easy", ambiguous_share=0.05,
                                     modules_per_shift=2), out / "data",
                         plant_problems=True)


def label_suspects(man: DatasetManifest, root: Path, k: int = 8) -> list[dict]:
    rows = [r for r in man.rows if r.label is not None and not any(f.startswith(("corrupt", "wrong_size")) for f in r.flags)]
    X = np.stack([audit_mod.handcrafted_features(np.asarray(Image.open(root / r.image_path).convert("L"))) for r in rows])
    y = np.array([r.label for r in rows])
    s = audit_mod.oof_scores(X, y, [r.module_id or r.part_id for r in rows])
    return audit_mod.label_suspects(y, s, [r.part_id for r in rows], k=k)


def transforms_sheet(man: DatasetManifest, root: Path, out_png: Path) -> list[dict]:
    """Apply safe and unsafe transformations to one defective cell; save a labelled sheet; return the notes."""
    row = next(r for r in man.rows if r.label == 1 and "defect_type:crack" in r.flags
               and not any(f.startswith(("corrupt", "wrong_size")) for f in r.flags))
    im = Image.open(root / row.image_path).convert("L").resize((128, 128))
    cut = im.copy()
    cut.paste(Image.new("L", (40, 40), 40), (60, 50))
    tf = [("original", im, "-", ""),
          ("hflip", ImageOps.mirror(im), "safe", "a mirrored crack is still a crack"),
          ("exposure +8%", im.point(lambda v: min(255, int(v * 1.08))), "safe", "within normal EL exposure variation"),
          ("heavy blur r=3", im.filter(ImageFilter.GaussianBlur(3)), "ERASES", "1-3 px cracks disappear"),
          ("crop 50%", im.crop((0, 0, 64, 64)).resize((128, 128)), "ERASES", "the crack may be outside the crop"),
          ("invert", ImageOps.invert(im), "FABRICATES", "bright cracks are not a physical EL look"),
          ("random erase", cut, "FABRICATES", "a dark square looks like a dead area"),
          ("contrast x3", ImageOps.autocontrast(im, cutoff=10), "FABRICATES", "grain edges turn into crack-like lines")]
    sheet = Image.new("L", (4 * 132, 2 * 150), 255)
    d = ImageDraw.Draw(sheet)
    for i, (name, img, verdict, _why) in enumerate(tf):
        x, y = (i % 4) * 132, (i // 4) * 150
        sheet.paste(img, (x + 2, y + 2))
        d.text((x + 4, y + 132), f"{name}: {verdict}", fill=0)
    out_png.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out_png)
    return [{"transform": n, "verdict": v, "why": w} for n, _, v, w in tf[1:]]


def run(out: Path) -> dict:
    out.mkdir(parents=True, exist_ok=True)
    man = make_dataset(out)
    root = out / "data"
    rep, flagged = audit_mod.audit(man, root)
    audit_mod.write_report(rep, out)
    suspects = label_suspects(flagged, root)
    clean = split_mod.exclude_flagged(flagged)
    assign = group_split(clean)
    assert_no_leakage(clean, assign)
    naive = split_mod.random_split(clean)
    try:
        assert_no_leakage(clean, naive)
        naive_leaks = 0
    except LeakageError:
        naive_leaks = len(split_mod.leaking_groups(clean, naive))
    frozen = split_mod.freeze(clean, assign, policy="group:module_id")
    save_manifest(frozen, out / "manifest.frozen.json")
    notes = transforms_sheet(frozen, root, out / "transforms.png")
    (out / "transform_notes.md").write_text("| transform | verdict | why |\n|---|---|---|\n" +
                                            "\n".join(f"| {n['transform']} | {n['verdict']} | {n['why']} |" for n in notes) + "\n")
    p = rep["problems"]
    summary = {
        "rows": rep["n_rows"], "usable_rows": rep["usable_rows"],
        "corrupt": [c["part_id"] for c in p["corrupt"]], "wrong_size": p["wrong_size"],
        "exact_duplicates": p["exact_duplicates"], "near_duplicates": [[x["a"], x["b"]] for x in p["near_duplicates"]],
        "missing_metadata": sorted(p["missing_metadata"]), "label_ambiguity_share": rep["label_ambiguity_share"],
        "label_suspects": [s["part_id"] for s in suspects],
        "naive_random_split_leaking_modules": naive_leaks,
        "frozen_version": frozen.version, "parent_version": frozen.parent_version,
        "split_summary": split_mod.split_summary(frozen),
    }
    (out / "m1_summary.json").write_text(json.dumps(summary, indent=1))
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(HERE / "lab_output"))
    s = run(Path(ap.parse_args().out))
    print(json.dumps(s, indent=1))
    print("SYNTHETIC teaching data: these counts describe the planted problems, not a real line.")
