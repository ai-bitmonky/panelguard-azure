---
name: d5-m2-training-gaps
description: Day 5 M2 - class weights and validation-only model selection for the cell classifier
agent: agent
argument-hint: "[path to starter file]"
---
You are helping a team at an industrial AI bootcamp. Work only in `labs/day5/m2_training/starter/lab_m2.py`.

Goal: complete the two functions marked `TODO(lab)`:
1. `class_weights(y_train) -> [w_good, w_defect]`: balanced weights, w_c = n / (2 * n_c), so both classes contribute
   the same total weight to the loss. Raise `ValueError` if a class is missing.
2. `select_best_epoch(history, patience) -> (best_index, stop)`: the best epoch by the `val_auc` key ONLY.
   Ignore every other key (a `test_auc` key may be present: never use it). Ties keep the earlier epoch.
   `stop` is True when the last `patience` epochs did not beat the best.

Rules:
- Read `src/pg_vision/train.py` (`TrainConfig.class_weight_fn`, `TrainConfig.selection_fn`, `default_class_weights`,
  `default_selection`) to see how they are called. Change nothing else.
- numpy only. No file access, no network.

Show me the code and explain each line that matters. Do not run any command: we review before we run.
