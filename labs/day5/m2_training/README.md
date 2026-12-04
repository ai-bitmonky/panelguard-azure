# Day 5 · Module 2 — Classification model training and testing

The classroom run uses **synthetic** images (64 px, CPU, about half a minute on one thread). Its numbers say nothing about a real line.
Real-data numbers in this README are copied from [`docs/evidence/EVIDENCE.md`](../../../docs/evidence/EVIDENCE.md) (measured on the public ELPV dataset) and are
labelled as such.

## Outcome
Each participant trains a bounded classifier with explicit class weights and validation-only model selection, reads its
evaluation report (accuracy = correct / all images, with class counts and intervals), and saves a baseline: report,
predictions, model artefacts and an ONNX bundle.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | Pretrained backbone vs small CNN; what transfer learning keeps and what it re-learns; why the learning rate of the body is 10x lower than the head's. |
| 10-20 | Trainer | Class imbalance (class weights), seeds, experiment records (MLflow), the validation/test rule. |
| 20-35 | Trainer | Copilot demo: fill the two gaps with the saved prompt, **review before run**, run the smoke config. |
| 35-60 | Participants | Repeat; run the lab; open `run/evaluation_report.md`; find the confusion matrix and the class counts. |
| 60-75 | Teams | One justified change (below), compared on validation only. |
| 75-90 | All | Discussion; trainer shows the real-data evidence table and the Azure ML GPU job. |

## Trainer demo with GitHub Copilot

1. Open `labs/day5/m2_training/starter/lab_m2.py`. Show the gaps: `class_weights` and `select_best_epoch`. Show where
   they plug in: `TrainConfig(class_weight_fn=..., selection_fn=...)` in `src/pg_vision/train.py`.
2. In Copilot Chat run **`/d5-m2-training-gaps`** (`.github/prompts/d5-m2-training-gaps.prompt.md`). Core of it:

   > Complete `class_weights(y_train)` (balanced: w_c = n / (2 n_c), ValueError when a class is missing) and
   > `select_best_epoch(history, patience)` (best epoch by `val_auc` ONLY, earlier epoch wins ties, stop after `patience`
   > epochs without improvement; ignore any other key such as `test_auc`). numpy only. Show the code; do not run anything.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | weights make both classes sum to the same total; selection reads `val_auc` and nothing else; ties keep the earlier epoch |
| File access | none in the two functions; the lab script writes only under `lab_output/` |
| Network calls | none. The pretrained option reads weights from a **local file**; nothing downloads during training |
| Dependencies | numpy only for the gaps; torch / timm already pinned in `requirements/vision.txt` |
| Permissions | training writes a candidate; it cannot register or promote a model (that needs the ML-engineer / QE roles in M4) |
| Failure behaviour | a split with one class raises `ValueError` instead of training a useless model |

4. Run `PG_LAB_TARGET=starter python -m pytest labs/day5/m2_training -q`, then the lab.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m2_training -q`

## Participants repeat

From the repository root (`PYTHONPATH=src` or `make setup`; Windows PowerShell: `$env:PYTHONPATH="src"`):

1. `python labs/day5/m2_training/solution/lab_m2.py` — smoke config: tiny CNN, 64 px, 1,200 synthetic cells, 6 epochs,
   1 torch thread (31 to 41 s measured on the audit machine with 2 shared CPU cores).
2. Fill the gaps in `starter/lab_m2.py` with Copilot; review; `PG_LAB_TARGET=starter python -m pytest labs/day5/m2_training -q`.
   Expected with both gaps filled: `3 passed`.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m2_training -q`
3. `python labs/day5/m2_training/starter/lab_m2.py --out labs/day5/m2_training/lab_output_mine`.
4. Open `lab_output_mine/run/evaluation_report.md` and `lab_output_mine/run/train_log.jsonl`.
5. Optional, pretrained. It needs one file, `resnet18d_ra2-48a79e06.pth` (46.9 MB, timm `resnet18d.ra2_in1k`,
   Apache-2.0). Download it once, before class, into a folder outside the repository, for example `~/weights/`.
   Nothing downloads during training.
   ```bash
   mkdir -p ~/weights
   curl -L -o ~/weights/resnet18d_ra2-48a79e06.pth https://github.com/huggingface/pytorch-image-models/releases/download/v0.1-weights/resnet18d_ra2-48a79e06.pth
   python labs/day5/m2_training/solution/lab_m2.py --backbone resnet18d --weights ~/weights/resnet18d_ra2-48a79e06.pth --size 96 --epochs 3 --out labs/day5/m2_training/lab_output_mine
   ```
   Windows PowerShell:
   ```powershell
   New-Item -ItemType Directory -Force "$HOME\weights" | Out-Null
   Invoke-WebRequest -Uri https://github.com/huggingface/pytorch-image-models/releases/download/v0.1-weights/resnet18d_ra2-48a79e06.pth -OutFile "$HOME\weights\resnet18d_ra2-48a79e06.pth"
   python labs/day5/m2_training/solution/lab_m2.py --backbone resnet18d --weights "$HOME\weights\resnet18d_ra2-48a79e06.pth" --size 96 --epochs 3 --out labs/day5/m2_training/lab_output_mine
   ```
   Instead of `--weights` you may set the environment variable `PG_PRETRAINED_WEIGHTS` to the file path.
   If you keep the file inside the repository, it is not committed (`*.pth` is in `.gitignore`).
   If the file is missing, the run first prepares the data and then stops with:
   `FileNotFoundError: pretrained weights not found (None). Download once from https://github.com/.../resnet18d_ra2-48a79e06.pth and pass --weights <file>, or use --no-pretrained for a smoke run.`
   (With a wrong path, the message shows that path instead of `None`. In this lab script, the run without download is
   `--backbone tinycnn`, the default; `--no-pretrained` is the option of `python -m pg_vision.train`.)

## Expected output

Smoke config, 1 torch thread (the default of `lab_m2.py`). Captured on the course machine in 34 s; the same numbers
were reproduced on the audit machine (2 shared CPU cores) in 31 s and 41 s. The epoch times differ from machine to machine:

```text
epoch 1/6 loss 0.6477 val AUC 0.7368 (5.6 s)
epoch 2/6 loss 0.4687 val AUC 0.8870 (9.2 s)
epoch 3/6 loss 0.3367 val AUC 0.9526 (11.8 s)
epoch 4/6 loss 0.2577 val AUC 0.9706 (14.0 s)
epoch 5/6 loss 0.2063 val AUC 0.9841 (15.9 s)
epoch 6/6 loss 0.1972 val AUC 0.9836 (18.4 s)
"best_epoch": 5, "best_val_auc": 0.98414, "n_train": 720, "n_val": 240, "n_test": 240

Population: validation 240 images (62 defect / 178 good); test 240 images (83 defect / 157 good).
| accuracy = correct / all images | 93.8 % | 90.0-96.2 % (Wilson) |
| defect recall | 85.5 % | |
| defect miss rate | 14.5 % | 8.5-23.6 % |
| false-reject rate (good cells stopped) | 1.9 % | 0.7-5.5 % |
| AUC (val / test) | 0.9841 / 0.9762 | |
Confusion (test): TP 71, FN 12, FP 3, TN 154.
Gates: *: low 0.068 / high 0.919, mono: low 0.024 / high 0.068, poly: low 0.131 / high 0.922
| automation rate (decided by the machine) | 83.8 % | |
| review rate (sent to a person) | 16.2 % | |
| accuracy of automated decisions | 98.0 % (197/201) | 95.0-99.2 % |
| defect escape rate (defects auto-passed) | 3.6 % (3/83) | 1.2-10.1 % |
Calibration: temperature | ECE test before 0.1118 -> after 0.0482.
ONNX bundle: .../lab_output/bundle (parity max |diff| 1.5e-05)
```

Epoch 5 is kept (best validation AUC); epoch 6 is trained but not used. 93.8 % plain accuracy on synthetic cells still
misses 12 of 83 defects at one cut-off (14.5 %, 95 % CI 8.5-23.6 %); with the two gates (targets: at most 2 % of
validation defects auto-passed, auto-stop pile at least 98 % defects) 16.2 % of cells go to a person and 3 of 83
defects are auto-passed. M3 starts from exactly this.

Pretrained option (`resnet18d`, 96 px, 3 epochs, 1,200 cells, 1 torch thread; 108 s measured on the audit machine):
best validation AUC 0.9334 (epoch 3), test accuracy 86.2 % (81.3-90.0 %), ONNX parity 3.7e-05.
On these tiny synthetic images the small CNN wins. A 3-epoch smoke run at 96 px is **not** a model comparison.

**Real-data evidence** (from [`docs/evidence/EVIDENCE.md`](../../../docs/evidence/EVIDENCE.md): public ELPV dataset, 525-cell test tray with 164 defects, the browser
lab's cell-level split, every threshold chosen on validation):

| model | AUC (test) | accuracy (test) [95 % CI] |
|---|---|---|
| B1. small CNN from scratch, 64 px | 0.872 | 81.0 % [77.4-84.1] |
| C2. pretrained resnet18d fine-tuned at 224 px (8 epochs, CPU) | 0.922 | 85.7 % [82.5-88.4] |

The pretrained model at full resolution is the better starting point on real images. Both are far from 95 % accuracy;
M3 is about what it takes to get there.

The real configuration for the client: `ml/jobs/train.yml` (Azure ML GPU job: resnet18d, 224 px, 8 epochs,
batch 32, pretrained weights from a registered data asset, MLflow tracking to the workspace).

## One justified change
Pick one, write the hypothesis first, compare **on validation only** (`best_val_auc` and the validation lanes in
`evaluation_report.json` → `val_lanes`):
* class weights off (`--no-class-weights` in `python -m pg_vision.train`) — does recall on defects drop?
* image size 64 → 96 px — do faint cracks survive the resize?
* soft labels (`--soft-labels`) — does training on expert confidence help the ambiguous slice?
* a different seed — how much do the numbers move with nothing else changed? (This is your noise floor.)

Record: hypothesis, change, validation numbers before/after, decision. Do **not** look at test numbers to decide.

## Discussion and validation
*Explain the classifier output and the loss/optimisation choices at the level needed to justify the experiment.*
* **Output**: one logit per cell; sigmoid gives a raw score; temperature scaling (fitted on validation) makes it a
  calibrated probability. The gates in M3 work on that probability.
* **Loss**: binary cross-entropy, weighted so defects and good cells count equally. Without weights the model can
  look 70 % accurate by calling everything good.
* **Optimiser**: AdamW, one-cycle schedule, pretrained body at a 10x lower learning rate than the new head, so the
  ImageNet features are adjusted, not destroyed.
* **Selection**: the best epoch by validation AUC; the test split is read once, at the end. Choosing epochs, thresholds
  or seeds on test makes the test number optimistic and useless as evidence.
* **Saved together**: weights, label map (`0 good / 1 defect`), preprocessing (size, mean, std), calibration, gates,
  dataset version. The service rebuilds exactly this (M4).

## Lab output
* Executable training / evaluation modules: `src/pg_vision/train.py`, `src/pg_vision/evaluate.py`, your `lab_m2.py`.
* Saved baseline: `lab_output/baseline/` (evaluation report JSON + MD, validation and test predictions, model config).
* Predictions: `lab_output/run/predictions_{val,test}.csv`; model: `lab_output/run/model.pt`, ONNX bundle `lab_output/bundle/`.
* Experiment record: `mlruns/` (MLflow) and `lab_output/run/train_log.jsonl`.

## Azure mapping
* The same `python -m pg_vision.train` runs as an **Azure ML command job** on a GPU cluster that scales to zero
  (`ml/jobs/train.yml`, `ml/compute/gpu-cluster.yml`).
* MLflow logs go to the workspace automatically (Azure ML sets `MLFLOW_TRACKING_URI`).
* Pretrained weights are a registered **data asset** (`ml/data/weights.yml`): no internet access inside jobs.
* GPU quota (T4 family) must be requested in the client subscription before Day 5 of a real project.

## If it breaks
* `FileNotFoundError: pretrained weights not found` — pass `--weights <file>` or use the default `tinycnn`.
* `ValueError: manifest has no frozen train/val/test split` — run M1 or `python -m pg_vision.pipeline prepare ...` first.
* `MLflow unavailable (...)` — training continues and logs to `train_log.jsonl`; check the `mlruns` folder permissions.
* Very slow — set `PG_TORCH_THREADS` to your core count (Windows PowerShell: `$env:PG_TORCH_THREADS="4"`); close other
  heavy programs. With more than 1 thread the numbers differ slightly from the expected output (on the audit machine,
  2 threads gave best epoch 6, val AUC 0.9817, test accuracy 94.2 %). M3 and M4 then also differ.
