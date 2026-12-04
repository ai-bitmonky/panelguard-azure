"""Transfer learning for the cell classifier (PyTorch + timm), with experiment tracking in MLflow.

Smoke run on a laptop CPU (synthetic data, about a minute):
  python -m pg_vision.train --manifest data/synth/m2/manifest.frozen.json --out runs/m2 --size 64 --epochs 2 \
      --backbone resnet18d --weights ~/weights/resnet18d_ra2-48a79e06.pth
  python -m pg_vision.train ... --backbone tinycnn --no-pretrained          (no download needed at all)

Real run (Azure ML GPU job, see ml/jobs/train.yml): --size 224 --epochs 8, pretrained resnet18d.

Pretrained weights: the classroom may be offline, so weights are loaded from a LOCAL FILE. Pre-download once from
  https://github.com/huggingface/pytorch-image-models/releases/download/v0.1-weights/resnet18d_ra2-48a79e06.pth
(timm resnet18d.ra2_in1k, Apache-2.0) and pass --weights, or set PG_PRETRAINED_WEIGHTS.

Rules this module enforces:
  * the split comes FROZEN from the manifest (train/val/test); training refuses a manifest without one
  * model selection (early stopping, best epoch) uses VALIDATION AUC only; test predictions are written for the
    evaluation step but never looked at here
  * the same Preprocessor is saved with the model and used by the inference service
"""
from __future__ import annotations

import argparse
import json
import os
import time
from collections.abc import Callable, Sequence
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image

from pg_common.schemas import DatasetManifest

from .preprocess import Preprocessor, augment_batch, image_stats

LABEL_MAP = {0: "good", 1: "defect"}
WEIGHTS_URL = {
    "resnet18d": "https://github.com/huggingface/pytorch-image-models/releases/download/v0.1-weights/resnet18d_ra2-48a79e06.pth",
    "efficientnet_b0": "https://github.com/huggingface/pytorch-image-models/releases/download/v0.1-weights/efficientnet_b0_ra-3dd342df.pth",
}
UNUSABLE_FLAGS = ("corrupt", "wrong_size", "missing_file", "exact_duplicate_of", "near_duplicate_of")


@dataclass
class TrainConfig:
    manifest: str
    out: str
    root: Optional[str] = None                  # image folder root (default: the manifest's folder)
    backbone: str = "resnet18d"                 # any timm model name, or "tinycnn" (the browser lab's small CNN)
    weights: Optional[str] = None               # local .pth of ImageNet weights; None + pretrained -> env / error
    pretrained: bool = True
    size: int = 224
    epochs: int = 8
    batch_size: int = 32
    lr_body: Optional[float] = None             # None -> 3e-4 for a pretrained body, = lr_head when training from scratch
    lr_head: float = 3e-3
    weight_decay: float = 1e-4
    class_weights: bool = True
    soft_labels: bool = False                   # train on label_confidence (expert certainty) instead of 0/1
    patience: int = 3                           # early stopping on validation AUC
    seed: int = 0
    threads: int = field(default_factory=lambda: int(os.environ.get("PG_TORCH_THREADS", "2")))
    max_train: Optional[int] = None             # cap for smoke runs
    mlflow: bool = True
    experiment: str = "panelguard-clf"
    golden_n: int = 4
    # hooks (the Day 5 M2 lab plugs its own versions in): y_train -> [w_good, w_defect];  history -> (best, stop)
    class_weight_fn: Optional[Callable[[np.ndarray], Sequence[float]]] = None
    selection_fn: Optional[Callable[[list[dict], int], tuple[int, bool]]] = None


def default_class_weights(y: np.ndarray) -> list[float]:
    """Each class contributes equally to the loss: w_c = n / (2 * n_c). Defects are the minority on a real line."""
    n, nd = len(y), int(np.sum(y))
    return [n / (2 * (n - nd)), n / (2 * nd)]


def default_selection(history: list[dict], patience: int) -> tuple[int, bool]:
    """Best epoch by VALIDATION AUC (never test). Stop when the last `patience` epochs did not improve on it."""
    aucs = [h["val_auc"] for h in history]
    best = int(np.argmax(aucs))
    return best, (len(aucs) - 1 - best) >= patience


# ----------------------------------------------------------------------------- data
def load_split(manifest: DatasetManifest, root: Path, pre: Preprocessor) -> dict[str, dict]:
    """Images + labels per split, from a FROZEN manifest. Unusable / duplicate rows are skipped (and counted)."""
    if not any(r.split == "test" for r in manifest.rows) or not any(r.split == "val" for r in manifest.rows):
        raise ValueError("manifest has no frozen train/val/test split: run pg_vision.split first")
    out: dict[str, dict] = {s: {"grey": [], "rows": []} for s in ("train", "val", "test")}
    skipped = 0
    for r in manifest.rows:
        if r.split is None or r.label is None or any(f.startswith(UNUSABLE_FLAGS) for f in r.flags):
            skipped += 1
            continue
        try:
            with Image.open(root / r.image_path) as im:
                g = pre.to_grey(im)
        except Exception:
            skipped += 1
            continue
        out[r.split]["grey"].append(g)
        out[r.split]["rows"].append(r)
    for s in out:
        out[s]["grey"] = np.stack(out[s]["grey"]) if out[s]["grey"] else np.zeros((0, pre.size, pre.size), np.uint8)
    out["skipped"] = skipped  # type: ignore[assignment]
    return out


# ----------------------------------------------------------------------------- models
def build_model(backbone: str, pretrained: bool, weights: Optional[str]):
    import torch
    import torch.nn as nn

    if backbone == "tinycnn":
        def block(i, o):
            return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))

        m = nn.Sequential(block(3, 16), block(16, 32), block(32, 64), block(64, 128), nn.AdaptiveAvgPool2d(1),
                          nn.Flatten(), nn.Dropout(0.3), nn.Linear(128, 1))
        return m, [p for n, p in m.named_parameters() if n.startswith("7.")], \
            [p for n, p in m.named_parameters() if not n.startswith("7.")]
    import timm

    if pretrained:
        w = weights or os.environ.get("PG_PRETRAINED_WEIGHTS")
        if not w or not Path(w).expanduser().exists():
            raise FileNotFoundError(
                f"pretrained weights not found ({w!r}). Download once from {WEIGHTS_URL.get(backbone, 'the timm release page')} "
                "and pass --weights <file>, or use --no-pretrained for a smoke run.")
        m = timm.create_model(backbone, pretrained=False, num_classes=1000)
        m.load_state_dict(torch.load(Path(w).expanduser(), map_location="cpu"))
        m.reset_classifier(1)
    else:
        m = timm.create_model(backbone, pretrained=False, num_classes=1)
    head_names = {n for n, _ in m.get_classifier().named_parameters(prefix=_classifier_prefix(m))}
    head = [p for n, p in m.named_parameters() if n in head_names]
    body = [p for n, p in m.named_parameters() if n not in head_names]
    return m, head, body


def _classifier_prefix(m) -> str:
    cls = m.get_classifier()
    for n, mod in m.named_modules():
        if mod is cls:
            return n
    return "fc"


def _predict_logits(model, X: np.ndarray, pre: Preprocessor, bs: int = 64) -> np.ndarray:
    import torch

    model.eval()
    out = []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            xb = torch.from_numpy(pre.batch(X[i:i + bs]))
            out.append(model(xb).squeeze(1).double().numpy())
    return np.concatenate(out) if out else np.zeros(0)


# ----------------------------------------------------------------------------- training
def train(cfg: TrainConfig) -> dict:
    import torch
    import torch.nn as nn
    from sklearn.metrics import roc_auc_score

    from .evaluate import write_predictions
    from .synth import load_manifest

    t_start = time.time()
    torch.manual_seed(cfg.seed)
    np.random.seed(cfg.seed)
    torch.set_num_threads(max(1, cfg.threads))
    out = Path(cfg.out)
    out.mkdir(parents=True, exist_ok=True)
    mpath = Path(cfg.manifest)
    manifest = load_manifest(mpath)
    root = Path(cfg.root) if cfg.root else mpath.parent
    pre = Preprocessor(size=cfg.size)
    data = load_split(manifest, root, pre)
    tr, va, te = data["train"], data["val"], data["test"]
    if cfg.max_train and len(tr["rows"]) > cfg.max_train:
        keep = np.random.default_rng(cfg.seed).choice(len(tr["rows"]), cfg.max_train, replace=False)
        keep.sort()
        tr = {"grey": tr["grey"][keep], "rows": [tr["rows"][i] for i in keep]}
    y_tr = np.array([r.label for r in tr["rows"]], dtype=int)
    y_va = np.array([r.label for r in va["rows"]], dtype=int)
    if y_tr.sum() == 0 or y_tr.sum() == len(y_tr) or y_va.sum() == 0 or y_va.sum() == len(y_va):
        raise ValueError("train and validation splits need both classes")
    target = np.array([(r.label_confidence if (cfg.soft_labels and r.label_confidence is not None) else r.label)
                       for r in tr["rows"]], dtype=np.float32)
    n_def = int(y_tr.sum())
    cw = np.asarray((cfg.class_weight_fn or default_class_weights)(y_tr), dtype=np.float32) if cfg.class_weights \
        else np.ones(2, dtype=np.float32)

    model, head, body = build_model(cfg.backbone, cfg.pretrained, cfg.weights)
    if cfg.lr_body is None:      # a pretrained body is fine-tuned gently; a random one learns at the head's rate
        cfg.lr_body = 3e-4 if (cfg.pretrained and cfg.backbone != "tinycnn") else cfg.lr_head
    opt = torch.optim.AdamW([{"params": body, "lr": cfg.lr_body}, {"params": head, "lr": cfg.lr_head}],
                            weight_decay=cfg.weight_decay)
    steps_per_epoch = (len(y_tr) + cfg.batch_size - 1) // cfg.batch_size
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[cfg.lr_body, cfg.lr_head],
                                                total_steps=max(1, cfg.epochs * steps_per_epoch), pct_start=0.15)
    Xtr = torch.from_numpy(pre.batch(tr["grey"]))
    yt = torch.from_numpy(target)
    wt = torch.from_numpy(cw[y_tr])
    g = torch.Generator().manual_seed(cfg.seed)

    tracker = _Tracker(cfg, out)
    tracker.params({**{k: v for k, v in asdict(cfg).items() if k not in ("manifest", "out", "root") and not k.endswith("_fn")},
                    "dataset_name": manifest.name, "dataset_version": manifest.version,
                    "n_train": len(y_tr), "n_val": len(y_va), "n_test": len(te["rows"]),
                    "train_defects": n_def, "class_weight_good": float(cw[0]), "class_weight_defect": float(cw[1])})
    history = []
    best_auc, best_state, best_epoch = -1.0, None, -1
    for ep in range(cfg.epochs):
        model.train()
        perm = torch.randperm(len(y_tr), generator=g)
        tot = 0.0
        for i in range(0, len(perm), cfg.batch_size):
            b = perm[i:i + cfg.batch_size]
            xb = augment_batch(Xtr[b], generator=g)
            loss = (nn.functional.binary_cross_entropy_with_logits(model(xb).squeeze(1), yt[b], reduction="none")
                    * wt[b]).mean()
            opt.zero_grad()
            loss.backward()
            opt.step()
            sched.step()
            tot += loss.item() * len(b)
        z_va = _predict_logits(model, va["grey"], pre)
        val_auc = float(roc_auc_score(y_va, z_va))
        rec = {"epoch": ep + 1, "train_loss": round(tot / len(y_tr), 5), "val_auc": round(val_auc, 5),
               "seconds": round(time.time() - t_start, 1)}
        history.append(rec)
        tracker.metrics({"train_loss": rec["train_loss"], "val_auc": rec["val_auc"]}, step=ep + 1)
        print(f"epoch {ep + 1}/{cfg.epochs} loss {rec['train_loss']:.4f} val AUC {val_auc:.4f} ({rec['seconds']} s)",
              flush=True)
        best_idx, stop = (cfg.selection_fn or default_selection)(history, cfg.patience)   # VALIDATION only
        if best_idx == len(history) - 1:
            best_auc, best_epoch = val_auc, ep + 1
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        if stop:
            print(f"early stop: no validation improvement for {cfg.patience} epochs", flush=True)
            break
    model.load_state_dict(best_state)
    torch.save(best_state, out / "model.pt")

    # predictions for the evaluation step (test is written, NOT used for any choice here)
    pred_rows = []
    for split, d in (("val", va), ("test", te)):
        z = _predict_logits(model, d["grey"], pre)
        for r, zi, gi in zip(d["rows"], z, d["grey"], strict=False):
            pred_rows.append({"part_id": r.part_id, "split": split, "label": r.label, "label_confidence": r.label_confidence,
                              "product_variant": r.product_variant, "module_id": r.module_id, "batch_id": r.batch_id,
                              "logit": round(float(zi), 6), "score": round(float(1 / (1 + np.exp(-zi))), 6),
                              "contrast": round(image_stats(gi)["contrast"], 2)})
    write_predictions([p for p in pred_rows if p["split"] == "val"], out / "predictions_val.csv")
    write_predictions([p for p in pred_rows if p["split"] == "test"], out / "predictions_test.csv")
    # golden images for the service's self-test: a few validation cells + the PyTorch logits they must reproduce
    k = min(cfg.golden_n, len(va["rows"]))
    gidx = np.r_[np.nonzero(y_va == 1)[0][: k // 2], np.nonzero(y_va == 0)[0][: k - k // 2]].astype(int)
    np.savez_compressed(out / "golden.npz", grey=va["grey"][gidx],
                        logits=_predict_logits(model, va["grey"][gidx], pre).astype(np.float32),
                        part_ids=np.array([va["rows"][i].part_id for i in gidx]))
    config = {"backbone": cfg.backbone, "pretrained": cfg.pretrained, "input_size": cfg.size, "num_outputs": 1,
              "output": "logit (defect)", "label_map": LABEL_MAP, "preprocessing": pre.to_dict(),
              "dataset_name": manifest.name, "dataset_version": manifest.version, "split_policy": manifest.split_policy,
              "seed": cfg.seed, "weights_source": (WEIGHTS_URL.get(cfg.backbone, "local file") if cfg.pretrained else "none")}
    metrics = {"best_epoch": best_epoch, "best_val_auc": round(best_auc, 5), "epochs_run": len(history),
               "train_seconds": round(time.time() - t_start, 1), "n_train": len(y_tr), "n_val": len(y_va),
               "n_test": len(te["rows"]), "skipped_rows": data["skipped"], "history": history}
    (out / "model_config.json").write_text(json.dumps(config, indent=1))
    (out / "metrics.json").write_text(json.dumps(metrics, indent=1))
    (out / "train_config.json").write_text(json.dumps({k: v for k, v in asdict(cfg).items() if not k.endswith("_fn")},
                                                      indent=1, default=str))
    tracker.metrics({"best_val_auc": best_auc, "best_epoch": best_epoch})
    tracker.artifacts(out, ("model_config.json", "metrics.json", "predictions_val.csv"))
    tracker.end()
    return {"out": str(out), **metrics, "mlflow_run_id": tracker.run_id}


class _Tracker:
    """MLflow when available (file store ./mlruns locally; Azure ML sets MLFLOW_TRACKING_URI for you), else JSONL."""

    def __init__(self, cfg: TrainConfig, out: Path) -> None:
        self.run_id: Optional[str] = None
        self.ml = None
        self.log = out / "train_log.jsonl"
        self.log.write_text("")
        if not cfg.mlflow:
            return
        try:
            os.environ.setdefault("MLFLOW_DISABLE_AGENT_HINT", "1")
            import mlflow

            if not os.environ.get("MLFLOW_TRACKING_URI"):
                os.environ.setdefault("MLFLOW_ALLOW_FILE_STORE", "true")   # local file store ./mlruns (offline classroom)
                mlflow.set_tracking_uri((Path.cwd() / "mlruns").resolve().as_uri())
            mlflow.set_experiment(cfg.experiment)
            self.run_id = mlflow.start_run(run_name=Path(cfg.out).name).info.run_id
            self.ml = mlflow
        except Exception as e:  # tracking must never break a training run
            print(f"MLflow unavailable ({type(e).__name__}: {e}); logging to {self.log}", flush=True)
            self.ml = None

    def _jsonl(self, kind: str, d: dict, step=None) -> None:
        with self.log.open("a") as fh:
            fh.write(json.dumps({"kind": kind, "step": step, **{k: (v if isinstance(v, (int, float, str, bool)) or v is None
                                                                    else str(v)) for k, v in d.items()}}) + "\n")

    def params(self, d: dict) -> None:
        self._jsonl("params", d)
        if self.ml:
            self.ml.log_params({k: str(v)[:250] for k, v in d.items()})

    def metrics(self, d: dict, step: Optional[int] = None) -> None:
        self._jsonl("metrics", d, step)
        if self.ml:
            self.ml.log_metrics({k: float(v) for k, v in d.items()}, step=step)

    def artifacts(self, folder: Path, names) -> None:
        if self.ml:
            for n in names:
                try:
                    self.ml.log_artifact(str(folder / n))
                except Exception:
                    pass

    def end(self) -> None:
        if self.ml:
            self.ml.end_run()


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description="Fine-tune a pretrained classifier on a FROZEN manifest split.")
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--root", default=None)
    ap.add_argument("--backbone", default="resnet18d")
    ap.add_argument("--weights", default=None, help="local ImageNet weights file (.pth)")
    ap.add_argument("--no-pretrained", action="store_true", help="random init (smoke runs only)")
    ap.add_argument("--size", type=int, default=224)
    ap.add_argument("--epochs", type=int, default=8)
    ap.add_argument("--batch-size", type=int, default=32)
    ap.add_argument("--lr-body", type=float, default=None)
    ap.add_argument("--lr-head", type=float, default=3e-3)
    ap.add_argument("--no-class-weights", action="store_true")
    ap.add_argument("--soft-labels", action="store_true")
    ap.add_argument("--patience", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--threads", type=int, default=int(os.environ.get("PG_TORCH_THREADS", "2")))
    ap.add_argument("--max-train", type=int, default=None)
    ap.add_argument("--no-mlflow", action="store_true")
    a = ap.parse_args(argv)
    cfg = TrainConfig(manifest=a.manifest, out=a.out, root=a.root, backbone=a.backbone, weights=a.weights,
                      pretrained=not a.no_pretrained, size=a.size, epochs=a.epochs, batch_size=a.batch_size,
                      lr_body=a.lr_body, lr_head=a.lr_head, class_weights=not a.no_class_weights,
                      soft_labels=a.soft_labels, patience=a.patience, seed=a.seed, threads=a.threads,
                      max_train=a.max_train, mlflow=not a.no_mlflow)
    res = train(cfg)
    print(json.dumps({k: v for k, v in res.items() if k != "history"}, indent=1))


if __name__ == "__main__":
    main()
