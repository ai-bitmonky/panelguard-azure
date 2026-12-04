# Capstone brief — PanelGuard on Azure

The capstone grows across the five days on the shared reference system (this repository). It does not need an existing
participant proof of concept. Proposed: four teams of four or five; every participant still repeats the non-agentic code in their
own workspace. Presentation: about **30 minutes in total** inside Day 5 Module 4 for all teams (concise demos + trainer feedback).
Artefacts are assembled during the preceding modules — not on the last afternoon.

The trainer checks both the team artefacts and individual explanations. Successful copying of code alone does not demonstrate the
ability to choose an architecture or improve an unfamiliar solution.

## Presentation structure (12 points) — checklist

| # | Point (curriculum) | Artefact | Where it comes from in this repo | Done |
|---|---|---|---|---|
| 1 | Problem statement, user, quality decision, business impact | problem/metric sheet | `labs/day1/m1_problem_framing/problem_metric_sheet.md` | [ ] |
| 2 | > 95% classification requirement, baseline definition, validation method | metric sheet + validation plan | M1 sheet; `labs/capstone/accuracy_validation_rules.md`; `sample_size.py` output | [ ] |
| 3 | Inspection architecture and hybrid-case adaptation, selection rationale | two diagrams + ADRs | Day 1 M1/M2/M4 diagrams; team ADRs (`labs/day1/m1_problem_framing/adr_template.md`); compare `docs/architecture/` | [ ] |
| 4 | Data quality, labelling, split strategy, preprocessing, evidence lineage | audit report, split manifest | `labs/day5/m1_data_quality/` (audit + frozen group split) | [ ] |
| 5 | Python classification training, evaluation, inference, improvement experiments | evaluation report, improvement log | `labs/day5/m2_training/`, `labs/day5/m3_accuracy_engineering/` | [ ] |
| 6 | RAG ingestion, retrieval, grounding, citations, regression results | benchmark + regression table | `labs/day2/` (results table) | [ ] |
| 7 | MCP/tool contracts and bounded investigation workflow | tool list + workflow graph + run trace | `labs/day3/m1_mcp_tools/`, `labs/day3/m3_bounded_workflow/` | [ ] |
| 8 | Skill package and justified agent collaboration, if retained | skill folder + justification | `labs/day4/` (skills, A2A), `.github/skills/` | [ ] |
| 9 | Governance matrix, human review, denied-action evidence, audit traces | matrix + denied-action log | `labs/day1/m3_governance/`, `labs/day3/m4_reliability_approval/`, `labs/day4/` guardrails | [ ] |
| 10 | Model/data/prompt versions, serving latency, monitoring, retraining, rollback | version table, latency report, rollback demo | `labs/day5/m4_serving_mlops/`, `docs/governance/versioning-policy.md` | [ ] |
| 11 | Residual failure categories and next experiments for project acceptance | failure taxonomy + next experiments | Day 5 M3 error analysis; `improvement_dashboard_template.md` | [ ] |
| 12 | 30/60/90-day transfer plan and validation owners | plan with named owners | `labs/capstone/transfer_plan_30_60_90.md` | [ ] |

## Timing for a 30-minute block (four teams)

| Minutes | What |
|---|---|
| 0-24 | Each team 6 minutes: points 1-3 (1 min), 4-5 (2 min, with numbers and class counts), 6-10 (2 min, one live trace or denied action), 11-12 (1 min) |
| 24-30 | Trainer feedback; scoring with `scoring_rubric.md` happens afterwards from the hand-over pack |

## Honesty rules for every number shown
* State the data: synthetic (this repository's generator), ELPV (opt-in, non-commercial licence) or client data. Synthetic results
  say nothing about a real line.
* Accuracy = correct ÷ all evaluated images, with class counts and REVIEW/NO_VERDICT shown; never drop hard samples.
* Show intervals and sample counts (`accuracy_validation_rules.md`). A small favourable sample is not production performance.
* Say "builds and lints clean" for infrastructure; nothing was deployed to the client tenant during training.
