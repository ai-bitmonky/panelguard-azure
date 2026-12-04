# Day 5 assignment and review

Due at the start of the capstone (Module 4). Everything below can be produced offline on a laptop. All lab data is
SYNTHETIC: say so on every slide or page that shows a number from it.

## 1. Submit classification code, model / configuration, evaluation and improvement records

| item | where it comes from | check |
|---|---|---|
| Your completed lab code | `labs/day5/m1..m4/starter/*.py` with every `TODO(lab)` filled | `PG_LAB_TARGET=starter python -m pytest labs/day5 -q` is green (`25 passed`); Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5 -q` |
| Frozen dataset manifest + audit | M1 `lab_output/manifest.frozen.json`, `audit.md` | version + parent version recorded |
| Model + configuration | M2 `lab_output/run/model_config.json`, `train_config.json`, `bundle/record.json` | preprocessing, label map, calibration, gates, dataset version present |
| Evaluation report | M2 `lab_output/run/evaluation_report.md` | population and class counts shown; intervals on every rate |
| Improvement log | M3 `lab_output/improvement_log.md` | every experiment has hypothesis, validation before/after, decision |
| Final held-out report | M3 `lab_output/final_report.md` | test read once; the four numbers of `accuracy_definitions.md` |
| Serving + lifecycle evidence | M4 `lab_output/m4_summary.json`, `gate_*.md`, `registry/` | rollback demonstrated; drift and active-learning batch present |

## 2. Present the integrated architecture and the reference-system capstone (during Module 4)

About 30 minutes in total for all teams: with four teams that is about 6 minutes per team, then about 6 minutes of
trainer feedback (timing table in the capstone brief). Keep it to evidence, not slides. Use the capstone brief: [`labs/capstone/capstone_brief.md`](../capstone/capstone_brief.md) and the
rubric [`labs/capstone/scoring_rubric.md`](../capstone/scoring_rubric.md). Show, with evidence from the labs:
one PASS / STOP / REVIEW / NO_VERDICT example; one evidence-backed investigation (Day 3-4 flow on your
`recorded_results_from_service.jsonl`, via `PG_RECORDED_RESULTS`); the rollback; your release-gate report; your latency p95 against the takt budget with the
hardware named.

## 3. Project validation and 30/60/90-day action plan

Use [`labs/capstone/transfer_plan_30_60_90.md`](../capstone/transfer_plan_30_60_90.md) and
[`labs/capstone/accuracy_validation_rules.md`](../capstone/accuracy_validation_rules.md). Your plan must state:
* the accuracy definition the client will sign (automated-decision accuracy + review rate + defect escape rate);
* the held-out set: size, number of defects, split by module / batch / time, who labels it and the label agreement target;
* the latency limit and the hardware it will be measured on;
* the release path: gate limits, shadow duration, canary scope, the written rollback rule, audit sampling rate;
* the first three data-quality actions (from your M1 audit) and the first accuracy experiment (from your M3 taxonomy).

Real-data reference points you may quote: only the numbers in [`docs/evidence/EVIDENCE.md`](../../docs/evidence/EVIDENCE.md) (public ELPV dataset), with its caveats.
