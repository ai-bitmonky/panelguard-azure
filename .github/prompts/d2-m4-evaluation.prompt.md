---
name: d2-m4-evaluation
agent: agent
description: Day 2 M4 - write the faithfulness metric and the before/after diff for a one-change experiment
---
You are helping with the PanelGuard Day 2 M4 lab. Open `labs/day2/m4_evaluation_improvement/starter/experiment_lab.py`.

Fill in only `lab gap 1` and `lab gap 2`. Do not change any other code.

1. `faithfulness(checks)`: share of `SentenceCheck` items with `supported == True`. An empty list returns `None`
   (no sentences is not the same as 0% or 100%).
2. `diff_runs(before, after)`: both map question id -> correct (bool). Return a dict with the keys `fixed`
   (wrong -> right), `regressed` (right -> wrong), `unchanged_correct`, `unchanged_wrong`. Keep the order of `before`.
   Skip ids that are missing from `after`.

Rules: no new imports, no file or network access. Do not read or use `data/world/questions_heldout.jsonl`.
Then show: `PG_LAB_TARGET=starter python -m pytest labs/day2/m4_evaluation_improvement -q`.
