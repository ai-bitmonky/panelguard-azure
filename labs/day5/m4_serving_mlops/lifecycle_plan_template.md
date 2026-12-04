# Lifecycle plan, one page (Day 5 M4)

Team: ____________  Model version in production: ____________  Dataset version: ____________
Owners of each decision: use [`docs/templates/release_rollback_owners.md`](../../../docs/templates/release_rollback_owners.md).

## 1. Release gate
Limits file and version: `ml/release_limits.yaml`, version ____________ (signed by quality engineering).
Gate report of the current candidate: `lab_output/gate_____.md`. Result: passed / failed. Failed checks: ________

## 2. Shadow, canary, production
| Stage | Scope (line, station, share of cells) | Duration | Signal that ends the stage | Who decides |
|---|---|---|---|---|
| Shadow | | | | |
| Canary | | | | |
| Production | | | | |

## 3. Rollback rule (measurable)
Roll back when: ____________ (for example: defects auto-passed in the audit sample > k per shift).
Command or action: ____________  Maximum time to act: ____ minutes.

## 4. Latency
Takt budget: ____ ms. Measured p95: ____ ms on ____________ (name the hardware). Command: `python -m pg_inference.bench ...`

## 5. Drift and audit sampling
Drift features and window size: ____________ (one window spans many modules, for example one shift per variant).
Alarm level and action: ____________
Audit sample of auto-passed cells: ____ cells per shift, checked by ____________

## 6. Labels and retraining
Uncertain images go to: review console / labelling batch (`lab_output/labelling_batch.jsonl`).
Who approves a label change: ____________  Test split protected: yes / no (how: ____________)
Retraining trigger: ____________  New dataset version recorded in `ModelRecord.dataset_version`: yes / no
