# Problem and metric sheet (one page, 15 minutes)

Team: ____________  Use case: ____________  Date: ____________

## 1. The decision

| Question | Your answer |
|---|---|
| Who uses the result? (role, station) | |
| What quality decision does it drive? (e.g. pass / stop / send to review) | |
| What happens when a **defect is missed**? (cost, safety, customer) | |
| What happens on a **false reject**? (scrap, rework, review load) | |
| Which of the two is worse, and by roughly how much? | |
| Task type (classification / detection / segmentation / anomaly / rules) - see `task_type_decision.md` | |
| Is an LLM needed for this decision? Why / why not? | |

## 2. Classes and data

| Class | Meaning (link to the criterion) | Count available | Count in test set |
|---|---|---|---|
| | | | |
| | | | |
| | | | |

Label source and agreement (who labels, how disagreements are settled, measured kappa if known): ____________

## 3. Acceptance metrics (all measurable, all agreed before testing)

| Metric | Definition | Limit | Measured on |
|---|---|---|---|
| Accuracy | correctly classified ÷ **all** evaluated images; REVIEW / NO_VERDICT counts shown, never removed | > 95% (lower bound) | frozen held-out set, n = ____ |
| Accuracy of automated decisions | correct PASS + STOP ÷ (PASS + STOP) | | |
| Defect miss (escape) rate | defects in PASS ÷ all defects | ≤ ____ % | |
| False-reject rate | good in STOP ÷ all good | ≤ ____ % | |
| Review rate | (REVIEW + NO_VERDICT) ÷ all | ≤ ____ % (staffing) | |
| Latency | p95 decide + publish | ≤ ____ ms | target hardware |

## 4. Latency budget from line speed (takt-time arithmetic)

| Step | Value |
|---|---|
| Line speed | ____ cells/min |
| Takt time per cell = 60 000 ms ÷ cells/min | ____ ms |
| Reshoots allowed (SOP) | ____ |
| Decision budget p95 (must leave room for reshoot(s)) | ____ ms |

| Budget split | ms (p95) |
|---|---|
| capture + transfer | |
| decode + quality check | |
| preprocess | |
| inference | |
| calibration + decision | |
| publish (MQTT / record) | |
| headroom | |
| **total = decision budget** | |

## 5. What evidence approves a release?

____________________________________________________________________________
