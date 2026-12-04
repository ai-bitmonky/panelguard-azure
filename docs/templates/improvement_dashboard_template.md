# Improvement dashboard (fill in daily; final version in the capstone)

Team: ____________  Day: ____  Data used: synthetic / ELPV (opt-in) / client  (circle one)

## 1. Versions and the headline comparison

| Item | Baseline | Improved |
|---|---|---|
| Model version | | |
| Retrieval configuration version | | |
| Prompt version | | |
| Dataset version / evaluation-set version | | |
| Headline metric (name it) with n and 95% interval | | |

## 2. Failures and experiments

| Failure category | Count (baseline) | Hypothesis tested | Change made | Result on validation | Helped / regressed / no change |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |
| | | | | | |

## 3. Classification

| Metric | Baseline | Improved | n |
|---|---|---|---|
| Accuracy (correct ÷ all evaluated) | | | |
| Recall per class: defect | | | |
| Recall per class: good | | | |
| False rejects (count and rate) | | | |
| Missed defects (count and escape rate) | | | |
| Uncertain / review rate (REVIEW + NO_VERDICT) | | | |

## 4. RAG

| Metric | Baseline | Improved | n questions |
|---|---|---|---|
| Retrieval quality (e.g. recall@k of expected documents) | | | |
| Grounding / citation correctness | | | |
| No-answer behaviour (correct abstentions on unanswerable questions) | | | |
| Unresolved questions (list ids) | | | |

## 5. Agents

| Metric | Value | Trace reference |
|---|---|---|
| Task success (cases solved / cases run) | | |
| Tool / Skill failures | | |
| Escalations | | |
| Denied unsafe actions | | |

## 6. Cost and speed

| Metric | Value | Hardware / deployment |
|---|---|---|
| End-to-end latency p50 / p95 | | |
| Token cost per answer / per investigation | | |
| Infrastructure cost note | | |
| Trace references for the numbers above | | |
