# Day 4 - Advanced agentic AI: Skills and governance

Theme: build reusable capabilities and controlled collaboration on top of the Day 3 investigation workflow, then test
the workflow under failure and adversarial inputs. All data is synthetic. All testing targets only this lab, never
enterprise or public systems.

| Module | Folder | You fill in | Lab output |
|---|---|---|---|
| M1 Orchestration state and recovery patterns | `m1_orchestration_recovery/` | `run_side_effect_once` (side-effect ledger) | orchestration design, recovery trace, pattern comparison |
| M2 Reusable Skills and lifecycle controls | `m2_skills/` | trigger list, allowed-tools check | Skill package, version record, regression results |
| M3 Agent-to-agent communication | `m3_agent_to_agent/` | deadline rule, conflict rule | two-agent interaction record, retain/reject decision |
| M4 Guardrails, observability and controlled testing | `m4_guardrails_testing/` | approval rule, one attack of your own | hardened workflow, guardrail tests, guardrail report |

Also here: `day4_assignment.md` (Day 4 assignment, rubric and question bank).
The Skill package itself is in `.github/skills/inspection-evidence-summary/` (the folder GitHub Copilot reads).

Everything runs offline: no API key, no Azure subscription. Run all Day 4 tests and the unit tests of the Skills and
guardrails packages (about 7 s):

```
python -m pytest tests/skills tests/guardrails labs/day4 -q
```

Each lab's tests run against `solution/` by default. Point them at your work with `PG_LAB_TARGET=starter`.
Windows PowerShell: `$env:PG_LAB_TARGET="starter"`, then the same `python -m pytest ...` command
(`Remove-Item Env:PG_LAB_TARGET` switches back to the solution).

Each module's demo (run from the repository root):

```
python labs/day4/m1_orchestration_recovery/solution/recovery_lab.py   # crash, resume, comparison table
python -m pg_agents.workflow crash --engine maf                        # crash and resume on the MAF graph
python labs/day4/m2_skills/solution/skill_lab.py                       # triggers, allowed tools, version gate, owner review
python labs/day4/m3_agent_to_agent/solution/collaboration.py           # single workflow vs two agents
python -m pg_agents.guardrails.harness --out .state/guardrails         # 41 attacks + 8 benign tasks, shield ON and OFF
python labs/day4/m4_guardrails_testing/solution/hardening.py           # the same suite with your approval rule + attack
```

Where the results go:

| Module | File | Written by |
|---|---|---|
| M1 | `.state/checkpoints/CASE-mid_run_crash.json` and `.history.jsonl`, `.state/work_orders.jsonl` | `recovery_lab.py`, `python -m pg_agents.workflow crash` |
| M2 | `m2_skills/out/version_record.json`, `m2_skills/out/regression_results.md` | `skill_lab.py` |
| M3 | `m3_agent_to_agent/out/interaction_record.json`, `out/delegation_comparison.md` / `.json` | `collaboration.py` |
| M4 | `m4_guardrails_testing/out/guardrail_report.md` / `.json` (reference copy in `reference/`) | `hardening.py` |

`.state/` paths are relative to the folder you run from (change them with `PG_STATE_DIR`). Traces go to `.traces/`
(`PG_TRACE_DIR`), audit events to `.audit/audit.jsonl` (`PG_AUDIT_PATH`). The `out/` files are rewritten on every run;
only latency values and generated ids change.

The planner in these labs is deterministic (a scripted stub or a worst-case planner), so the counts in the READMEs
repeat exactly. Latency values depend on the machine.
