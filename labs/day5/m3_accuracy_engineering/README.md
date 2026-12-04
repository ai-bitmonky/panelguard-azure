# Day 5 · Module 3 — Engineering improvement beyond 95 % accuracy

The lab runs on the **synthetic** M2 baseline. Synthetic cells are easier than real ones, so the synthetic numbers
here are high; they say nothing about a real line. Real-data numbers below come from [`docs/evidence/EVIDENCE.md`](../../../docs/evidence/EVIDENCE.md).
Read `accuracy_definitions.md` first.

## Outcome
Each participant inspects the baseline's validation errors, tags them with a failure taxonomy, runs ONE hypothesis-led
experiment compared on validation, records it in an improvement log, and writes one honest held-out report with the
three-lane definition, class counts and intervals.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | `accuracy_definitions.md`: four numbers, always together. Why a normal-heavy test set hides misses. The real-data evidence table. |
| 15-30 | Trainer | Copilot demo: fill `choose_gates` and `wilson` with the saved prompt; **review before run**; run the lab. |
| 30-50 | Participants | Repeat; open `val_errors.png`; read the taxonomy; agree on ONE failure category to attack. |
| 50-70 | Teams | One justified change (below), before/after on validation, entry in the improvement log. |
| 70-80 | Teams | The final held-out evaluation, once. Fill the acceptance statement. |
| 80-90 | All | Discussion: the full path from diagnosis to a validated release (> 95 %). |

## Trainer demo with GitHub Copilot

1. Open `labs/day5/m3_accuracy_engineering/starter/lab_m3.py`; show the gaps `choose_gates` and `wilson`.
2. In Copilot Chat run **`/d5-m3-gates-wilson`** (`.github/prompts/d5-m3-gates-wilson.prompt.md`). Core of it:

   > Complete `choose_gates(y_val, s_val, max_escape, min_stop_precision) -> (low, high)` and `wilson(k, n, z)`.
   > low: at most floor(max_escape x defects) validation defects below it. high: lowest score where the cells at or
   > above it are at least min_stop_precision defects (never split tied scores; 1.01 if none). Return (min(low, high),
   > high). Wilson: the standard score interval, (0, 1) when n = 0. numpy + math only. Do not run anything.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | gates use validation arrays only; `floor` not `round` for the allowed escapes; ties not split; `low <= high`; Wilson clipped to [0, 1] |
| File access | none in the gaps |
| Network calls | none |
| Dependencies | numpy and math only |
| Permissions | the lab writes reports; changing production gates is a release (M4), signed off by quality engineering |
| Failure behaviour | no defects in validation -> nothing auto-passes (0.0) and nothing auto-stops (1.01): fail safe, not a crash |

4. `PG_LAB_TARGET=starter python -m pytest labs/day5/m3_accuracy_engineering -q`, then the lab.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m3_accuracy_engineering -q`

## Participants repeat

From the repository root, with `PYTHONPATH=src` (Windows PowerShell: `$env:PYTHONPATH="src"`):

1. Make sure M2 ran (`labs/day5/m2_training/lab_output/` exists; if not, this lab builds the same baseline itself, about
   30 to 40 s measured on the audit machine with 2 shared CPU cores).
2. `python labs/day5/m3_accuracy_engineering/solution/lab_m3.py` (about 2 s on top of M2, measured on the audit machine).
3. Open `lab_output/val_errors.png`, `lab_output/m3_summary.json`, `lab_output/improvement_log.md`, `lab_output/final_report.md`.
4. Fill the gaps in `starter/lab_m3.py`; `PG_LAB_TARGET=starter python -m pytest labs/day5/m3_accuracy_engineering -q`.
   Expected with both gaps filled: `4 passed`. Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m3_accuracy_engineering -q`
5. Run your experiment (below) with `python labs/day5/m3_accuracy_engineering/starter/lab_m3.py --out labs/day5/m3_accuracy_engineering/lab_output_mine`.

## Expected output

M2 smoke baseline (tiny CNN, 64 px, synthetic, trained with 1 thread, the M2 default). The block below is a short
form of `lab_output/m3_summary.json` and `lab_output/final_report.md`; the script itself prints the JSON.

```text
validation errors at a 0.5 cut: 7 missed defects (4 crack, 3 finger_break), 5 false rejects (poly cells)
taxonomy: label_noise_candidate 3, class_confusion 9, rare_class 0, low_contrast 0, domain_shift 0

experiment (validation, cross-fitted by module):
  before  gates escape <= 5 %, stop precision >= 95 %: automation 90.0 %, review 10.0 %, auto-decision accuracy 96.3 %, escape 4.8 %
  after   gates escape <= 2 %, stop precision >= 99 %: automation 76.3 %, review 23.8 %, auto-decision accuracy 97.3 %, escape 4.8 %
  decision: revert / inconclusive: no fewer escapes on validation, or the review rate exceeds 40 %

final held-out test (240 images = 83 defect + 157 good, read once, "before" gates):
  plain accuracy 93.8 %
  accuracy of automated decisions 97.1 % (201/207), 95 % CI 93.8-98.7 %
  review rate 13.8 %
  defect escape rate 3.6 % (3/83), 95 % CI 1.2-10.1 %
```

How to read it:
* Stricter gates more than doubled the review share (10 % -> 23.8 %) and caught **no** extra defect on validation. The
  escaped defects are *confident* misses: in `val_errors.png` the missed faint cracks score 0.02-0.14. Gates cannot
  catch a defect the model scores as clearly good; three of the errors are tagged label-noise candidates (high loss,
  and their nearest neighbours carry the other label). The next iteration is labels (expert re-check) and resolution,
  not gates.
* "97.1 % accurate on automated decisions" and "3.6 % of defects escape, possibly up to 10.1 %" are both true of the
  same model on the same 240 images. Report both, with the review rate.

## Release gate result: this baseline FAILS `ml/release_limits.yaml`
Step 1. Check the final held-out result against the release limits:

```text
python -m pg_vision.gates --candidate labs/day5/m3_accuracy_engineering/lab_output/final_report.json --limits ml/release_limits.yaml
```

Output on the audit machine (exit code 1 = gate failed):

```text
# Release gate - candidate candidate vs baseline None: FAILED
| test_defects_enough | 83.0 | 30.0 | pass |
| auto_decision_accuracy | 0.971 | 0.95 | pass |
| auto_decision_accuracy_lower95 | 0.9382 | 0.9 | pass |
| defect_escape_upper95 | 0.101 | 0.1 | FAIL | Wilson upper bound of 3/83 defects auto-passed |
| false_reject_rate | 0.0191 | 0.15 | pass |
| review_rate | 0.1375 | 0.4 | pass |
| slice_recall_min | 0.8554 | 0.8 | pass |
| calibration_ece | 0.0482 | 0.1 | pass |
| latency_p95_ms | None | 200.0 | FAIL | missing value -> fail (fail safe) |
```

Step 2. Read the verdict. The model is **not releasable**. Two checks fail:
* `defect_escape_upper95`: 3 of 83 test defects were auto-passed. The Wilson 95 % upper bound is 10.1 %. The limit is
  10 %. The upper bound is high because the test set has only 83 defects. With 2 escapes in 83 the bound would be 8.4 %.
* `latency_p95_ms`: M3 measures no latency. M4 measures it (`--bench` or `--latency-p95-ms` in the same command).

Step 3. What you do next. Do not raise the limit and do not choose new gates on the test split to make the gate pass.
The limit belongs to quality engineering. A change chosen on test turns test into validation.
1. Reduce escapes on **validation**: the escaped defects are confident misses, so work on labels and resolution
   (see "One justified change").
2. Get a larger, fresh held-out set with more defects. Then a 3.6 % escape rate can be shown below 10 %.
3. Run the final held-out evaluation and this gate again, once, on the new candidate.

**Real-data evidence** ([`docs/evidence/EVIDENCE.md`](../../../docs/evidence/EVIDENCE.md), ELPV, 525-cell test tray, 164 defects, cell-level split, gates from validation):

| model | accuracy (test) [95 % CI] | person / review share | defects auto-passed | accuracy of automated decisions |
|---|---|---|---|---|
| B1. small CNN, 64 px | 81.0 % [77.4-84.1] | 59 % | 3/164 = 1.8 % | 96.3 % |
| C2. pretrained resnet18d, 224 px | 85.7 % [82.5-88.4] | 40 % | 9/164 = 5.5 % | 96.2 % |
| C2 judged on sure-label cells only (n = 436, 143 defects) | 87.8 % [84.4-90.6] | 34 % | 4.9 % | 96.9 % |

On real images, about 96 % accuracy of automated decisions was reached only by sending 40-59 % of cells to a person.
That is the gap the client's "> 95 %" must close, and why the definition matters.

## One justified change
Pick ONE failure category from the taxonomy and ONE change. Write the hypothesis first.

| failure category | candidate change | how to run it |
|---|---|---|
| label noise / ambiguous labels | soft labels from expert confidence | Step 1 and Step 2 below |
| missed faint cracks | resolution 64 -> 96 px | M2 with `--size 96 --out labs/day5/m2_training/lab_output_mine`, then M3 with `--m2 labs/day5/m2_training/lab_output_mine` |
| poly vs mono confusion | per-variant gates | `thresholds_for(..., per_variant=True)` in `lab_m3.py` |
| over-confident scores | isotonic instead of temperature calibration | `crossfit(val, "isotonic", ...)` |

Soft labels, as commands (run from the repository root; 20 s for step 1 on the audit machine):

Step 1. Train a second run on the same frozen M2 data, with soft labels:
`python -m pg_vision.train --manifest labs/day5/m2_training/lab_output/data/manifest.frozen.json --out labs/day5/m2_training/lab_output/run_soft --backbone tinycnn --no-pretrained --size 64 --epochs 6 --soft-labels --threads 1 --no-mlflow`

Step 2. Analyse that run with M3. `--run` names the run folder; the images still come from `--m2`:
`python labs/day5/m3_accuracy_engineering/solution/lab_m3.py --run labs/day5/m2_training/lab_output/run_soft --out labs/day5/m3_accuracy_engineering/lab_output_mine`

On the audit machine the validation errors at the 0.5 cut went from 7 missed defects + 5 false rejects to 5 + 3.
Compare the `validation_errors` and `experiment` blocks of the two `m3_summary.json` files. Decide on validation first.

Record in `improvement_log.jsonl` (the lab's `ImprovementLog`): hypothesis, change, metric, before, after (validation),
decision. A change without a decision is not finished. Only then run the final held-out evaluation, once.

## Discussion and validation
*The objective is to build solutions exceeding 95 % accuracy. Do not conceal missed defects with a normal-heavy dataset
or use repeated test-set tuning.*
* **Which 95 %?** Name it: accuracy of automated decisions, with the review rate and the escape rate beside it, each
  with counts and an interval.
* **Normal-heavy data**: with 2 % defects, "call everything good" scores 98 %. The escape rate exposes it.
* **Repeated test-set tuning**: every look at test that changes a choice turns test into validation. Keep a frozen
  test set; read it once per release; add a fresh held-out set when it has been used up.
* **Uncertainty**: 3 misses in 83 defects is a 1.2-10.1 % escape rate (95 % CI). A small favourable sample is not production performance.
* **Cost of a miss vs a false reject**: the gate targets are a business decision (a missed crack in the field vs a good
  cell scrapped or re-inspected). Quality engineering owns them, not the data scientist.
* **The next iteration to exceed 95 %** (model answer): better labels on the ambiguous slice, higher resolution, a
  pretrained model at 224 px, per-variant gates, then a larger, representative, module-split held-out set to prove it.

## Lab output
* Improvement log: `lab_output/improvement_log.jsonl` + `improvement_log.md`.
* Before/after report: the `experiment` block of `lab_output/m3_summary.json`.
* Final held-out report: `lab_output/final_report.md` / `final_report.json`; error sheet `lab_output/val_errors.png`.
* Prioritised accuracy-engineering actions: your team's list, ordered by expected effect on the escape rate. Template:
  `accuracy_actions_template.md`.

## Azure mapping
* Every experiment is an **Azure ML job** with MLflow metrics; compare runs in the workspace's job list.
* The gate targets live in `ml/release_limits.yaml`, changed by pull request with QE approval (CODEOWNERS).
* The held-out test set is a separate, versioned **data asset** that training jobs cannot read.
* Label re-checks go to **Azure ML data labeling** (or the review console) with two experts per image.

## If it breaks
* `FileNotFoundError ... predictions_val.csv` — run M2 first, or let M3 build its own baseline (default).
* `NotImplementedError: lab gap 1` — the starter still has the gaps; fill them or run the solution.
* All lanes `review` — your `choose_gates` returns `high = 1.01` and `low = 0.0`: check you used the validation labels.
* Numbers differ from the expected output — different seed, size or epochs in M2; the reasoning still applies.
