# Problem and metric sheet — PanelGuard reference answer

> Trainer answer key. Numbers come from the measured evidence (docs/evidence/EVIDENCE.md, the browser lab's own data) and the reference architecture (docs/architecture/).
> Limits marked "agree" are business decisions: the point of the exercise is that teams ask for them instead of inventing them.

## 1. The decision

| Question | Reference answer |
|---|---|
| Who uses the result? | Operator `op.asha` at `EL-03` (line `L2`, site `PUNE-01`) acts on lanes; quality engineer `qe.rahul` owns criteria `IC-EL-001` Rev C and release sign-off; auditor reads. |
| What decision? | Per cell: PASS, STOP, REVIEW (person decides) or NO_VERDICT (unusable input or fault; person decides). |
| Missed defect | Cracked cell is laminated into a module: power loss, hot spots, field failure, warranty claim. Cannot be fixed later at low cost. |
| False reject | Good cell scrapped or reworked; review queue grows; operators start to ignore the system. |
| Which is worse? | A miss, usually by a large factor. So the escape-rate limit is the hard limit; false rejects are a cost limit. |
| Task type | Image-level classification first (ADR-001). Location only when the crack-length (> 10 mm) or busbar-contact rule must be measured automatically. |
| LLM needed? | Not for the decision (ADR-005). Yes for questions over criteria and SOPs (RAG), and for wording investigation reports. |

## 2. Classes and data

| Class | Meaning | Count available | Count in test set |
|---|---|---|---|
| defect | any reject-able defect per `IC-EL-001` (types `crack`, `dark_area`, `finger_break`) | lab data: 2 624 cells in total | lab test tray: 164 |
| good | no reject-able defect | (both classes) | lab test tray: 361 |
| REVIEW / NO_VERDICT | not a class: an outcome, always counted and shown | — | — |

Label agreement: the browser lab's labels are expert probabilities from one source (ELPV, CC BY-NC-SA 4.0, non-commercial). For the
client: two independent labellers + adjudication by quality; measure kappa; target ≥ 0.75, aim > 0.90 (the accuracy conditions in docs/evidence/EVIDENCE.md).

## 3. Acceptance metrics

| Metric | Definition | Limit | Measured on |
|---|---|---|---|
| Accuracy | correct ÷ all evaluated, REVIEW / NO_VERDICT shown | > 95%, Wilson 95% lower bound | frozen, leakage-free held-out set; size from `labs/capstone/sample_size.py` (e.g. observed 98% needs n ≥ 203) |
| Accuracy of automated decisions | correct PASS + STOP ÷ (PASS + STOP) | agree with QE | same |
| Defect escape rate | defects in PASS ÷ all defects | agree with QE (hard limit) | same, with interval |
| False-reject rate | good in STOP ÷ all good | agree (cost limit) | same |
| Review rate | (REVIEW + NO_VERDICT) ÷ all | staffing limit | same + production weekly |
| Latency | p95 decide + publish | ≤ 300 ms | client edge hardware, line-rate replay |

Where we start (browser lab, measured, test tray 525 cells / 164 defects, docs/evidence/EVIDENCE.md): the lab blend is 82.1% accurate as a
classifier; at the "catch 95% of defects" cut-off it reaches 94.5% recall but stops 45% of good cells, sends 43% of cells to a person
and auto-passes 5.5% of defects. The client's existing program is at 50-60% accuracy. Lesson: the lab's "95%" is recall bought with
manual review, not accuracy.

## 4. Latency budget

| Step | Value |
|---|---|
| Line speed (reference line) | 30 cells/min |
| Takt per cell | 60 000 ÷ 30 = 2 000 ms |
| Reshoots allowed | `SOP-EL-010`: max 2 photos, then manual review |
| Decision budget p95 | 300 ms (2 decisions = 600 ms, well inside 2 000 ms) |

| Budget split | ms (p95) |
|---|---|
| capture + transfer | 40 |
| decode + quality check | 10 |
| preprocess | 10 |
| inference | ≤ 40 on GPU (CPU: use measured figures, labelled with hardware) |
| calibration + decision | 2 |
| publish | 10 |
| headroom | 188 |
| **total** | **300** |

## 5. Evidence to approve a release

Release gate report on the frozen test set (accuracy with Wilson lower bound, escape and false-reject rates with intervals, review
rate, per-slice recall by variant / station / shift, calibration error, p95 latency on target hardware, no regression vs production),
then shadow comparison on live traffic, then a canary line - each step approved by a named quality engineer (release-lifecycle.md).
