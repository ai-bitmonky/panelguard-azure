---
name: d5-m3-gates-wilson
description: Day 5 M3 - choose the two decision gates on validation and compute Wilson intervals
agent: agent
argument-hint: "[path to starter file]"
---
You are helping a team at an industrial AI bootcamp. Work only in `labs/day5/m3_accuracy_engineering/starter/lab_m3.py`.

Goal: complete the two functions marked `TODO(lab)`:
1. `choose_gates(y_val, s_val, max_escape=0.05, min_stop_precision=0.95) -> (low, high)`
   - low: sort the validation DEFECT scores; at most floor(max_escape * number_of_defects) of them may lie below low.
   - high: the lowest score such that, among all validation cells with score >= high, at least min_stop_precision are
     defects. Evaluate only at the end of a run of tied scores (never split ties). If no score qualifies, high = 1.01.
   - return (min(low, high), high). With no defects at all, return (0.0, 1.01).
2. `wilson(k, n, z=1.96) -> (lower, upper)`: the Wilson score interval, clipped to [0, 1]; (0.0, 1.0) when n == 0.

Rules:
- Read `labs/day5/m3_accuracy_engineering/accuracy_definitions.md` and the docstrings first. Change nothing else.
- numpy and math only. No file access, no network. Never use test data in these functions.

Show me the code and explain each step in one line. Do not run any command: we review before we run.
