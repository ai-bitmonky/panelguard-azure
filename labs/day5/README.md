# Day 5 — Industrial computer vision and accuracy engineering

Theme: train, evaluate and improve the industrial classifier, then connect it to the reference system and its lifecycle.
All lab images are SYNTHETIC (`pg_vision.synth`); real-data numbers are quoted only from [`docs/evidence/EVIDENCE.md`](../../docs/evidence/EVIDENCE.md).

| module | folder | run (from the repository root, `PYTHONPATH=src`) | time on the course machine | time on the audit machine (2 shared CPU cores) |
|---|---|---|---|---|
| M1 Image data quality and preprocessing | `m1_data_quality/` | `python labs/day5/m1_data_quality/solution/lab_m1.py` | 6 s | 3-5 s |
| M2 Classification model training and testing | `m2_training/` | `python labs/day5/m2_training/solution/lab_m2.py` | 34 s | 31-41 s |
| M3 Engineering improvement beyond 95 % | `m3_accuracy_engineering/` | `python labs/day5/m3_accuracy_engineering/solution/lab_m3.py` | 2 s after M2 | 2-3 s after M2 |
| M4 Inference, MLOps and integrated demo | `m4_serving_mlops/` | `python labs/day5/m4_serving_mlops/solution/lab_m4.py` | 61 s after M2 | 35 s after M2 |

M2 trains with 1 torch thread by default (`PG_TORCH_THREADS`), so the numbers in the READMEs are reproduced exactly.
With more threads the run may be faster, but the numbers differ slightly. M3 and M4 read M2's `lab_output/`.

Windows PowerShell: set the path once per window with `$env:PYTHONPATH="src"`. Where a README shows `VAR=value command`,
the PowerShell form is `$env:VAR="value"; command`.

Tests (solution by default; your work with `PG_LAB_TARGET=starter`): `python -m pytest labs/day5 -q` (25 tests: M1 5,
M2 3, M3 4, M4 13). Windows PowerShell for your work: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5 -q`.
Assignment: `day5_assignment.md`. Accuracy definitions: `m3_accuracy_engineering/accuracy_definitions.md`.
Azure ML assets: `ml/README.md`.

Optional real data: the ELPV image set is licensed CC BY-NC-SA 4.0 (non-commercial use only). Each participant downloads
it to the participant's own machine, only if the licence fits: `python scripts/get_elpv.py --help`, then
`python scripts/get_elpv.py --i-accept-noncommercial-licence`. It goes to `data/elpv/`, which is git-ignored.
Never copy ELPV images into the repository, a container image or a client deployment.
