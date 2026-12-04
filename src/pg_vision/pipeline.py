"""Small pipeline steps that chain the modules (used by the labs, the tests and the Azure ML pipeline components).

  python -m pg_vision.pipeline prepare --out data/synth/m2 --n 600 --size 64 --seed 7
      -> synthetic images, audit report, flagged rows excluded, frozen group split: manifest.frozen.json
  python -m pg_vision.pipeline split --manifest <m.json> --out <frozen.json> [--by module_id|batch_id|time]
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

from pg_common.schemas import DatasetManifest

from . import audit as audit_mod
from . import split as split_mod
from .synth import SynthConfig, load_manifest, save_manifest, write_dataset


def split_frozen(manifest: DatasetManifest, by: str = "module_id", seed: int = 42,
                 fractions=(0.6, 0.2, 0.2)) -> DatasetManifest:
    clean = split_mod.exclude_flagged(manifest)
    if by == "time":
        assign = split_mod.time_split(clean, fractions)
        return split_mod.freeze(clean, assign, policy="time:captured_at", by=None)
    assign = split_mod.group_split(clean, by=by, fractions=fractions, seed=seed)
    return split_mod.freeze(clean, assign, policy=f"group:{by}", by=by)


def prepare(out: str | Path, n: int = 600, size: int = 64, seed: int = 7, difficulty: str = "medium",
            plant_problems: bool = False, ambiguous_share: float = 0.05, label_noise: float = 0.0,
            shift: Optional[str] = None, by: str = "module_id") -> Path:
    """Generate -> audit -> exclude unusable/duplicate rows -> frozen split. Returns the frozen manifest path."""
    out = Path(out)
    cfg = SynthConfig(n=n, size=size, seed=seed, difficulty=difficulty, ambiguous_share=ambiguous_share,
                      label_noise=label_noise, shift=shift)
    man = write_dataset(cfg, out, plant_problems=plant_problems)
    rep, flagged = audit_mod.audit(man, out)
    audit_mod.write_report(rep, out / "audit")
    frozen = split_frozen(flagged, by=by, seed=seed)
    p = out / "manifest.frozen.json"
    save_manifest(frozen, p)
    (out / "split_summary.json").write_text(json.dumps(split_mod.split_summary(frozen), indent=1))
    return p


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="PanelGuard vision pipeline steps")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prepare")
    p.add_argument("--out", required=True)
    p.add_argument("--n", type=int, default=600)
    p.add_argument("--size", type=int, default=64)
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--difficulty", default="medium")
    p.add_argument("--plant-problems", action="store_true")
    p.add_argument("--by", default="module_id", choices=["module_id", "batch_id", "time"])
    s = sub.add_parser("split")
    s.add_argument("--manifest", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--by", default="module_id", choices=["module_id", "batch_id", "time"])
    s.add_argument("--seed", type=int, default=42)
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        path = prepare(a.out, a.n, a.size, a.seed, a.difficulty, a.plant_problems, by=a.by)
        print(f"frozen manifest: {path}")
        print(json.dumps(split_mod.split_summary(load_manifest(path)), indent=1))
    else:
        man = load_manifest(a.manifest)
        fr = split_frozen(man, by=a.by, seed=a.seed)
        save_manifest(fr, a.out)
        print(f"wrote {a.out} version {fr.version} (parent {fr.parent_version})")
        print(json.dumps(split_mod.split_summary(fr), indent=1))


if __name__ == "__main__":
    main()
