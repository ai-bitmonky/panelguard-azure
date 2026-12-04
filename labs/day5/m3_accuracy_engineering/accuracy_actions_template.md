# Prioritised accuracy-engineering actions (Day 5 M3)

Team: ____________  Model version: ____________  Dataset version: ____________
Data: synthetic / ELPV (opt-in) / client (circle one)

Baseline on validation (from `lab_output/m3_summary.json`): missed defects ____, false rejects ____,
review rate ____ %, defect escape rate ____ %.
Release gate on the final held-out test (`python -m pg_vision.gates ... --limits ml/release_limits.yaml`):
passed / failed. Failed checks: ____________

Order the actions by the expected effect on the defect escape rate. Fill one row per action.

| Priority | Failure category (from the taxonomy) | Count on validation | Hypothesis ("X escapes because Y") | Change | Metric and target on validation | Cost (time, data, people) | Owner |
|---|---|---|---|---|---|---|---|
| 1 | | | | | | | |
| 2 | | | | | | | |
| 3 | | | | | | | |

Rules:
1. Change one thing per experiment. Compare on validation only.
2. Read the test split once, after every choice is fixed. Then run the release gate once.
3. If the gate fails because the test set has too few defects, the action is "collect more held-out defects".
   It is not "change the limit".
