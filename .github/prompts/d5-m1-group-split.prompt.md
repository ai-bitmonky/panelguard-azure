---
name: d5-m1-group-split
description: Day 5 M1 - leakage-free group split and leakage assertion for the EL cell manifest
agent: agent
argument-hint: "[path to starter file]"
---
You are helping a team at an industrial AI bootcamp. Work only in `labs/day5/m1_data_quality/starter/lab_m1.py`.

Goal: complete the two functions marked `TODO(lab)`:
1. `group_split(manifest, by="module_id", fractions=(0.6, 0.2, 0.2), seed=42) -> dict[part_id, "train"|"val"|"test"]`
2. `assert_no_leakage(manifest, assignment, by="module_id") -> None`

Rules:
- Read `src/pg_common/schemas.py` (`DatasetManifest`, `ManifestRow`) and the docstrings first. Change nothing else.
- Assign WHOLE groups (all cells sharing `by`) to one split. Never split a group.
- Split sizes, counted in cells, should be close to `fractions`. Use `numpy.random.default_rng(seed)`: same seed, same result.
- A row whose group value is missing (None) becomes its own group (do not merge all of them into one "None" group).
- `assert_no_leakage` raises the module's `LeakageError` with the names of the groups found in more than one split.
- numpy and the standard library only. No file access, no network.

Show me the code and explain each step in one line. Do not run any command: we review before we run.
