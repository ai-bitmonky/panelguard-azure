"""OPT-IN download of the ELPV dataset (real EL cell images) into data/elpv/ and a PanelGuard manifest for it.

    python scripts/get_elpv.py --i-accept-noncommercial-licence [--out data/elpv]

LICENCE - read before running:
  ELPV (Buerhop-Lutz et al. 2018; Deitsch et al. 2019, https://github.com/zae-bayern/elpv-dataset) is published under
  CC BY-NC-SA 4.0: attribution, NON-COMMERCIAL use only, share-alike. You may use it to learn in this bootcamp.
  You may NOT use it to build or ship a commercial product, and you may NOT bundle it into this repository, a container
  image or a client deployment. PanelGuard never ships these images; this script fetches them onto YOUR machine only.

What the manifest contains:
  * label = 1 (defect) when the expert defect probability >= 0.5, else 0; label_confidence keeps the expert score
    (0, 0.33, 0.67, 1), so you can train with soft labels and report sure vs ambiguous slices
  * product_variant = mono | poly (from the dataset)
  * ELPV has NO module ids. module_id is a PROXY: contiguous blocks of 60 cells in file order ("ELPV-BLK-###").
    Cells cut from one module are roughly contiguous in the file list, but this is an assumption, not a fact:
    say so when you report results. The flag "proxy_group" marks every row.
Needs network access to PyPI (or a local mirror) once. Not run by the tests.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))


def fetch(tmp: Path) -> Path:
    """pip download the elpv-dataset package (no install) and unpack it. Returns the unpacked folder."""
    subprocess.run([sys.executable, "-m", "pip", "download", "elpv-dataset", "--no-deps", "-d", str(tmp)], check=True)
    files = sorted(tmp.glob("elpv_dataset-*")) + sorted(tmp.glob("elpv-dataset-*"))
    if not files:
        raise SystemExit("download produced no elpv-dataset file")
    src = files[0]
    out = tmp / "unpacked"
    if src.suffix in (".whl", ".zip"):
        with zipfile.ZipFile(src) as z:
            z.extractall(out)
    else:
        shutil.unpack_archive(str(src), str(out))
    return out


def build(unpacked: Path, out: Path) -> Path:
    from pg_common.schemas import DatasetManifest, ManifestRow
    from pg_vision.synth import save_manifest

    labels = next(unpacked.rglob("labels.csv"), None)
    if labels is None:
        raise SystemExit("labels.csv not found in the package")
    base = labels.parent
    (out / "images").mkdir(parents=True, exist_ok=True)
    rows = []
    with labels.open() as fh:
        lines = [ln.split() for ln in fh if ln.strip()]
    for i, parts in enumerate(lines):
        rel, prob, kind = parts[0], float(parts[1]), parts[2]
        src = base / rel
        if not src.exists():
            continue
        dst = out / "images" / Path(rel).name
        shutil.copyfile(src, dst)
        data = dst.read_bytes()
        rows.append(ManifestRow(part_id=f"ELPV-{i:04d}", image_path=f"images/{dst.name}", sha256=hashlib.sha256(data).hexdigest(),
                                label=int(prob >= 0.5), label_confidence=prob, product_variant=kind,
                                module_id=f"ELPV-BLK-{i // 60:03d}", flags=["elpv", "proxy_group", "licence:CC-BY-NC-SA-4.0"]))
    man = DatasetManifest(name="elpv", version="elpv-1", split_policy="unassigned",
                          notes="ELPV, CC BY-NC-SA 4.0 (non-commercial). module_id = PROXY group of 60 contiguous cells.",
                          rows=rows)
    p = out / "manifest.json"
    save_manifest(man, p)
    (out / "LICENCE-ELPV.txt").write_text(__doc__ or "")
    with (out / "labels_summary.csv").open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["split", "good", "defect"])
        c = man.class_counts()["unassigned"]
        w.writerow(["all", c["good"], c["defect"]])
    return p


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--i-accept-noncommercial-licence", action="store_true",
                    help="confirm you read the CC BY-NC-SA 4.0 terms above and use the data for learning only")
    ap.add_argument("--out", default=str(REPO / "data" / "elpv"))
    a = ap.parse_args(argv)
    if not a.i_accept_noncommercial_licence:
        print(__doc__)
        raise SystemExit("Not downloading. Re-run with --i-accept-noncommercial-licence if the terms fit your use.")
    out = Path(a.out)
    with tempfile.TemporaryDirectory() as t:
        p = build(fetch(Path(t)), out)
    print(f"wrote {p}. Next: python -m pg_vision.pipeline split --manifest {p} --out {out}/manifest.frozen.json")
    print("Remember: data/elpv/ must never be committed (it is in .gitignore) or shipped.")


if __name__ == "__main__":
    main()
