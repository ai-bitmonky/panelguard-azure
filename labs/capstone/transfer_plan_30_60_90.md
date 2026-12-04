# 30 / 60 / 90-day project application plan

A suggested application sequence, not a promise that every project is production-ready on a date. The required capability remains
the ability to create and improve solutions exceeding 95% accuracy. Fill one per real project; name owners.

Project: ____________  Employee: ____________  Manager: ____________  Quality owner: ____________

| Period | Employee and manager actions (curriculum) | PanelGuard-style tasks | Evidence | Owner | Due | Status |
|---|---|---|---|---|---|---|
| First 30 days | Select the real inspection application; confirm labels and representative data, baseline metrics, latency, architecture and governance; prioritise improvement hypotheses | fill the problem/metric sheet with real figures; label agreement study (two labellers + adjudication, kappa); data audit; group split frozen; baseline evaluation with intervals; architecture canvas + ADR-001/002/003 on client constraints; governance matrix with real roles | accepted data/metric definition, baseline report, architecture decision record | | | |
| Days 31-60 | Implement and evaluate improvements on validation data; add serving, review, monitoring and regression controls; resolve weak defect classes | pretrained backbone at adequate resolution; calibration + per-variant gates; error analysis → one hypothesis per iteration; edge service + review console in a test cell; release gate + regression set; drift and audit-sampling design | versioned comparisons, failure reduction, release-candidate evidence | | | |
| Days 61-90 | Validate > 95% accuracy and operational limits on held-out project data; obtain quality/security approval for the next deployment stage; monitor and revalidate changes | held-out evaluation sized with `sample_size.py`; shadow run on one line; latency at line rate on target hardware; security review (identities, private endpoints, threat model); go/no-go for canary | manager-reviewed accuracy/latency report and production-readiness decision | | | |

Validation owners (names): accuracy/latency report ____________ · data and labels ____________ · security approval ____________
· production-readiness decision ____________
