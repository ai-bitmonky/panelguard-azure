# Capstone and daily scoring rubric

This rubric is a **training capability assessment; its percentage is not model accuracy.** Use the applicable areas for daily
feedback and all areas for the final portfolio. Machine-readable copy: `scoring_rubric.csv`. Calculator: `rubric_score.py`.

**Formula:** total % = Σ over the 10 areas of weight % × (score ÷ 4). Scores are whole numbers 0-4.

| Score | Meaning |
|---|---|
| 0 | missing |
| 1 | present but wrong or not usable |
| 2 | partly meets the evidence |
| 3 | meets the evidence |
| 4 | meets it and the team can defend every choice individually |

| ID | Evaluation area | Weight | Evidence | 0 looks like | 2 looks like | 4 looks like |
|---|---|---|---|---|---|---|
| A1 | Problem clarity | 10% | User, decision and business consequence are explicit. | user or decision missing | user and decision named; consequence vague | user, decision, cost of a miss and of a false reject stated and agreed |
| A2 | Metric definition | 10% | Accuracy, class support, defect misses and latency are measurable. | single % with no definition | accuracy defined; class counts or latency missing | correct ÷ all evaluated, class counts, abstentions, miss / false-reject / review / latency limits |
| A3 | Hypothesis and validation | 10% | A reasoned experiment with a valid comparison and honest result. | no experiment, or tuned on the test set | one experiment, weak comparison | hypothesis first, one change, same validation split, honest result (even negative), test set touched once |
| A4 | Architecture rationale | 15% | Selected design and alternatives respond to actual constraints. | diagram only | choice explained; alternatives thin | ADRs with options, rejected alternatives, assumptions, latency and governance constraints |
| A5 | Data strategy | 12% | Quality, labels, splits and lineage support valid evaluation. | random split, no audit | audit or group split, not both | audit, frozen leakage-free group split, label agreement, dataset version traced to every metric |
| A6 | Model RAG and CV design | 13% | Component choices and outputs are technically justified. | components chosen by fashion | plausible; no per-component evaluation | each component justified and evaluated on its own metric + one end-to-end test |
| A7 | MCP Skills and integration | 8% | Contracts, state and permissions are clear and testable. | untyped tools | typed tools; permissions implicit | typed MCP contracts, bounded states, approval bound to proposal, denied-action tests |
| A8 | Observability | 8% | Failures can be traced and compared by version. | no traces | traces without versions | every decision traceable to model, data, prompt and policy version |
| A9 | Security and guardrails | 7% | Controls and human-review boundaries are demonstrated. | controls only in prompts | some code checks, no tests | matrix with code + Azure enforcement, denied-action evidence, injection tests passing |
| A10 | Implementation quality | 7% | Code is explainable, reproducible and handles errors. | does not run | runs; partial tests | clean checkout runs, tests green, fail-safe errors, any member can explain any file |

Example (captured): `python labs/capstone/rubric_score.py A1=3 A2=4 A3=2 A4=3 A5=3 A6=2 A7=3 A8=2 A9=3 A10=3` → `TOTAL 69.75 %`.

Daily feedback uses only the applicable areas. Give only those areas; missing areas count as 0 in `TOTAL`, so read the
`APPLICABLE` line instead. Example (captured): `python labs/capstone/rubric_score.py A1=3 A2=4 A4=2` →
`TOTAL 25.00 %` and `APPLICABLE 71.43 %  over the 3 areas given (35% of the weight)`.
