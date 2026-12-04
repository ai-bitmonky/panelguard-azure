---
name: d3-m3-routing-budget
description: Day 3 M3 - routing condition and budget check of the bounded investigation workflow
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day3/m3_bounded_workflow/starter/workflow_lab.py`. Implement the two functions marked `TODO(lab)`
exactly as their docstrings say:

* `next_step(step, out, has_proposal)`: a status other than `awaiting_approval` ends the run (return None);
  `awaiting_approval` with a proposal goes to `"await_approval"`, without a proposal ends the run; otherwise the next
  name in `STEP_ORDER`, but never `"await_approval"` without a proposal.
* `budget_ok(counters, budget)`: return `(False, reason)` when `counters["steps"] >= budget.max_steps` or
  `counters["elapsed_s"] >= budget.max_seconds`, else `(True, "")`.

Pure functions only: no I/O, no logging, no new imports. Show the code and a 3-line explanation of how each rule keeps
the workflow bounded. Do not run anything; I will run `PG_LAB_TARGET=starter python -m pytest labs/day3/m3_bounded_workflow -q`.
