# ADR-003 Three-lane decision with abstention, and what "accuracy" means in acceptance

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | quality engineer, quality manager, ML engineer |
| Review trigger | any change of escape-rate or review-rate limit; new product variant |

## Context
The contract asks for > 95% accuracy. The browser lab's "95%" is **defect recall bought with manual review**, not classification
accuracy: on its own test tray the lab blend catches 94.5% of defects at the cut-off while stopping 45% of good cells, sending 43%
of cells to a person, and as a classifier it is about 82% accurate ([evidence](../evidence/EVIDENCE.md), measured on 525 test cells, 164 defects).
A single threshold forces every uncertain cell into PASS or STOP.

## Options
1. One threshold: PASS / STOP.
2. Two gates per variant: PASS below `low`, STOP at or above `high`, REVIEW between; NO_VERDICT for unusable input or faults.
3. Two gates + a defect-type head that routes by type.

## Decision
Option 2 (`Lane` enum, `Thresholds(low, high, variant)` in `pg_common.schemas`). Gates are chosen on validation data per variant:
`low` = highest score such that the share of validation defects below it stays within the escape limit; `high` = lowest score such
that the stop pile's precision meets its target. Faults never become PASS.

**Accuracy in acceptance** (curriculum p.18): accuracy = correctly classified images ÷ all evaluated images, with class counts and
uncertain / abstained outputs shown; no silent removal of hard samples. We report, every time, together:
* accuracy of automated decisions (PASS + STOP correct ÷ PASS + STOP), with Wilson 95% interval;
* review rate (REVIEW + NO_VERDICT ÷ all) against the staffing limit;
* defect escape rate (defects in PASS ÷ all defects), with interval;
* false-reject rate (good cells in STOP ÷ all good cells);
* plain accuracy with REVIEW counted as resolved by a person, with the reviewer's measured agreement stated (not assumed perfect).

## Rejected alternatives
* One threshold: hides uncertainty; the only way to raise recall is to stop more good cells.
* Type-routing first: type labels are sparser and less reliable than the binary label.

## Assumptions
* Scores are calibrated (temperature or isotonic on validation) so gates mean the same thing over time.
* Review staffing can absorb the review rate at the chosen gates.
* The test set is frozen, leakage-free (split by module / batch / time) and representative of the line.

## Consequences
* "95%" is a statement about a defined population with a confidence bound, not a single number (see
  `labs/capstone/accuracy_validation_rules.md` for sample sizes).
* Gates are per variant and versioned with the model (`ModelRecord.thresholds`).
* Production keeps an audit sample of auto-passed cells to estimate the real escape rate.
