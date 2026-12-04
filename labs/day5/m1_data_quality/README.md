# Day 5 · Module 1 — Image data quality and preprocessing

All images in this lab are **synthetic** (made by `pg_vision.synth` for teaching). The counts below describe problems we
planted on purpose; they say nothing about a real line.

## Outcome
Each participant builds a dataset manifest, finds the planted data problems with an audit, freezes a leakage-free split
by module, and records which image transformations could erase or fabricate a defect.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | Defect taxonomy (`crack`, `dark_area`, `finger_break`, `good`) and the labelling guideline (IC-EL-001 Rev C). Why a data problem becomes an accuracy problem. |
| 10-25 | Trainer | Run the solution once (`lab_m1.py`); walk through `audit.md`: corrupt file, wrong size, duplicates, missing metadata, ambiguous labels. |
| 25-40 | Trainer | Copilot demo: fill gap 1 (`group_split`) and gap 2 (`assert_no_leakage`) with the saved prompt; **review before run**. |
| 40-65 | Participants | Repeat: fill both gaps, run the tests, run the lab end to end, open `transforms.png`. |
| 65-80 | Teams | Compare the random split with the group split; write the transformation notes; check the label suspects by eye. |
| 80-90 | All | Discussion and validation (below). |

## Trainer demo with GitHub Copilot

1. Open `labs/day5/m1_data_quality/starter/lab_m1.py`. Show the two `TODO(lab)` gaps.
2. In Copilot Chat (agent mode) run **`/d5-m1-group-split`** (file `.github/prompts/d5-m1-group-split.prompt.md`). Core of it:

   > Complete `group_split` and `assert_no_leakage` in `labs/day5/m1_data_quality/starter/lab_m1.py`. Every module_id
   > goes to exactly one of train/val/test; split sizes in cells close to the fractions; rows with a missing group get a
   > group of their own; deterministic for a seed. `assert_no_leakage` raises `LeakageError` naming the groups that
   > cross splits. numpy and the standard library only. Show the code; do not run anything.

3. **Review before run** — read the generated code with the room and tick:

| Check | What to look for |
|---|---|
| Logic | whole groups are assigned (never single cells); a missing `module_id` does not merge all orphans into one group called `None`; seed is used; no split can end empty for 6+ groups |
| File access | none: the functions work on the manifest in memory |
| Network calls | none |
| Dependencies | numpy + standard library only (no new package for something this small) |
| Permissions | the functions do not write the manifest; freezing is a separate, reviewed step |
| Failure behaviour | `assert_no_leakage` raises with the group names; it never silently "fixes" a leaking split |

4. Run `PG_LAB_TARGET=starter python -m pytest labs/day5/m1_data_quality -q`, then the lab script.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m1_data_quality -q`

## Participants repeat

From the repository root (`make setup` once, or prefix with `PYTHONPATH=src`; PowerShell: `$env:PYTHONPATH="src"`):

1. `python labs/day5/m1_data_quality/solution/lab_m1.py --out labs/day5/m1_data_quality/lab_output` (3 to 5 s, measured on
   the audit machine with 2 shared CPU cores).
   Open `lab_output/audit.md`, `lab_output/transforms.png`, `lab_output/m1_summary.json`.
2. Open `starter/lab_m1.py`, use `/d5-m1-group-split` in Copilot Chat, review with the checklist.
3. `PG_LAB_TARGET=starter python -m pytest labs/day5/m1_data_quality -q`. Expected with both gaps filled: `5 passed`.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m1_data_quality -q`
   (afterwards run `$env:PG_LAB_TARGET = $null`, because the variable stays set in that PowerShell window).
4. `python labs/day5/m1_data_quality/starter/lab_m1.py --out labs/day5/m1_data_quality/lab_output_mine` and compare.
5. Look at the label suspects: open `lab_output/data/images/<part_id>.png` for each one. Which labels would you send
   back to an expert? (The answer key is `lab_output/data/planted.json` — trainer only.)

## Expected output

Solution run, captured on the course machine (`m1_summary.json`, shortened):

```text
"rows": 364, "usable_rows": 362,
"corrupt": ["C-0002-36"], "wrong_size": ["C-0006-50"],
"exact_duplicates": [["C-0001-51", "C-0007-02"], ["C-0002-25", "C-0007-01"]],
"near_duplicates": [["C-0001-09", "C-0007-03"], ["C-0002-29", "C-0007-04"]],
"missing_metadata": ["C-0005-13", "C-0006-11"],
"label_ambiguity_share": 0.0275,
"label_suspects": ["C-0003-46", "C-0001-02", "C-0001-05", "C-0005-20", "C-0003-47", "C-0002-14", "C-0003-56", "C-0002-46"],
"naive_random_split_leaking_modules": 6,
"frozen_version": "v1-split-b31ce3fa83", "parent_version": "v1",
"split_summary": train 238 cells (192 good / 46 defect, 4 modules, mono 118 / poly 120)
                 val    59 cells ( 34 good / 25 defect, 1 module,  mono only)
                 test   61 cells ( 25 good / 36 defect, 2 groups,  mono only)
```

Two of the three planted mislabels (`C-0001-02`, `C-0001-05`) are in the top-8 suspects; the third is not. A cheap
model-free feature set finds some label errors, not all. Note also that this small split put **no poly cells in
validation or test**: that is the discussion point below.

## One justified change
Choose one and record *what changed, why, and the before/after split summary*.
The lab data has 6 modules from 3 shifts on 2026-11-20. Each shift is one `batch_id`: `B-2026-11-20-A`
(MOD-0001, MOD-0002), `B-2026-11-20-B` (MOD-0003, MOD-0004) and `B-2026-11-20-C` (MOD-0005, MOD-0006).
Each command below reads the frozen manifest from step 1 and writes a new manifest version. Its parent is
`v1-split-b31ce3fa83`.

* Split by `batch_id` (shift) instead of `module_id`:
  `python -m pg_vision.pipeline split --manifest labs/day5/m1_data_quality/lab_output/manifest.frozen.json --out labs/day5/m1_data_quality/lab_output/manifest.by_batch.json --by batch_id`
  Result on the audit machine: train = batch B (120 cells, poly only), val = batch A (119 cells, mono only),
  test = batch C (119 cells, mono only). With 3 batches each split gets one batch, so the sizes are 1/3 each, not
  60/20/20. No batch crosses splits.
* Split by time (`--by time`, same command with `--out .../manifest.by_time.json`): train on the oldest cells, test
  on the newest. The cut is by cell count, so one module can have cells on both sides of a cut. The summary shows
  this: the module counts per split add up to more than 6.
* Stratify by variant so validation and test contain poly cells (hint: `pg_vision.split.group_split(stratify=True)`
  balances defect share only; extend it to variant).

Record: the new split summary per split (good/defect per variant), the number of modules (or batches) per split, and
why your choice better matches how the model will meet new data on the line. Note: in the split summary, a cell with
a missing `module_id` counts as one extra module (`?`).

## Discussion and validation
*Why do dataset quality and representative partitions decide whether an accuracy result means anything?*

* **Duplicates across splits** — a re-shot cell in train and its twin in test is memorised, not recognised. Model
  answer: audit first, remove or group duplicates *before* splitting.
* **Leakage by module** — cells of one module share look and defect rate. A random split put 6 modules in more than one
  split. The model can learn "this module is bad" instead of "this crack is bad"; the test score goes up for the wrong
  reason. Model answer: group split by module (or batch / time); assert it in code.
* **Representative test set** — here test and validation are mono-only. Any accuracy number is silent about poly, the
  harder variant. Model answer: report class counts per variant; if a slice has too few cells, say so and collect more.
* **Ambiguous labels** — 2.75 % of the cells have expert confidence 0.33 or 0.67. Model answer: keep them, report them as a
  separate slice; never silently drop hard samples (curriculum p.18).
* **Transformations** — flips and small exposure changes keep a defect's meaning; heavy blur and large crops erase cracks;
  inversion, random erasing and strong contrast stretch fabricate defect-like patterns (see `transforms.png`).

## Lab output
* Dataset manifest: `lab_output/manifest.frozen.json` (version + parent version, split frozen per row).
* Quality report: `lab_output/audit.md` and `audit.json`.
* Reproducible preprocessing / splits: `pg_vision.preprocess.Preprocessor` (saved with every model) + the frozen manifest
  + `lab_output/transform_notes.md`.

## Azure mapping
* Images land in **ADLS Gen2** (immutable container); the manifest is a versioned **Azure ML data asset**
  (`ml/data/dataset.yml`).
* The audit and the split are the first two steps of the **Azure ML pipeline** `ml/pipelines/train_eval_register.yml`.
* Labelling guidelines and disputed labels go through **Azure ML data labeling** or the review console; the expert's
  decision is the label of record.
* The frozen manifest version is stored in every `ModelRecord.dataset_version` for lineage.

## If it breaks
* `ModuleNotFoundError: pg_vision` — run from the repository root with `PYTHONPATH=src` (or `make setup`).
* `NotImplementedError: lab gap 1` — you ran the starter before filling the gaps; that is expected.
* `LeakageError` in your own run — good: your split leaks. Print the group names in the message and fix the assignment.
* Different part ids in your output — you changed `--seed` or `n`; the planted answer key is always in `planted.json` next to the generated `manifest.json`.
