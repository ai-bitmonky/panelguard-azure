# Day 3 · Module 3 — From RAG to controlled agents: the bounded investigation workflow

## Outcome
Each team builds an investigation workflow that reads a recorded defect result, retrieves the relevant criterion,
checks history, maintenance and telemetry, and shows every decision and state transition in a trace.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | RAG answer vs deterministic workflow vs tool-calling workflow vs agent (table below). The use case: rising false rejects on EL-03. Inputs: the recorded CV result (until Day 5), batch history, maintenance log. |
| 15-25 | Trainer | The state (`WorkflowState`), the step functions (`pg_agents/workflow/steps.py`), facts vs hypotheses, the budget. |
| 25-40 | Trainer | Copilot demo: routing condition + budget check in `starter/workflow_lab.py`; review; run |
| 40-65 | Participants | Repeat; run the planted story and two other scenarios; inspect the trace |
| 65-80 | Teams | Same case on the Microsoft Agent Framework graph (`--engine maf`) and the plain sequence: compare |
| 80-90 | All | Discussion |

| Approach | Who decides the next step | Good for | Risk |
|---|---|---|---|
| Single RAG answer | nobody (one shot) | "What is the crack limit for poly?" | Cannot combine history, maintenance and telemetry; no state, no action |
| Deterministic workflow | code (fixed order + routing conditions) | Known investigation procedure, audit | Rigid when the procedure changes |
| Tool-calling workflow / bounded agent | the model picks the next tool; code bounds it | Many tools, varying order | Cost, variance; needs the same budget and policy checks |
| Free agent | the model, unbounded | (not for plant actions) | Unbounded cost, unsafe actions |

## Trainer demo with GitHub Copilot

1. Open `labs/day3/m3_bounded_workflow/starter/workflow_lab.py`. Show `run_lab` and the two `TODO(lab)` functions.
2. Copilot Chat, agent mode: **`/d3-m3-routing-budget`** (`.github/prompts/d3-m3-routing-budget.prompt.md`). Core:

   > Implement next_step(step, out, has_proposal) and budget_ok(counters, budget) in
   > labs/day3/m3_bounded_workflow/starter/workflow_lab.py exactly as their docstrings say. A status other than
   > awaiting_approval ends the run; awaiting_approval with a proposal goes to await_approval; otherwise the next step
   > in STEP_ORDER, never await_approval without a proposal. Budget: steps and elapsed seconds. Pure functions only.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | every status except `awaiting_approval` ends the run; no path reaches `await_approval` without a proposal; `>=` on the budget |
| File access | none (pure functions) |
| Network calls | none |
| Dependencies | none new |
| Permissions | routing never skips `load_result` (it holds the requester authorisation check) and never jumps to execution |
| Failure behaviour | an unknown state ends the run (escalated), it does not loop |

## Participants repeat

1. `PG_LAB_TARGET=starter python -m pytest labs/day3/m3_bounded_workflow -q` → fill the gaps → green.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day3/m3_bounded_workflow -q`
   (`STEP_ORDER` is already imported in the starter; no new imports are needed.)
2. `python labs/day3/m3_bounded_workflow/starter/workflow_lab.py el03_false_rejects` — read every line: step, decision, next.
3. Run `healthy_station` and `tool_unavailable` the same way. Which line ended each run, and why?
4. The same case on the framework graph: `python -m pg_agents.workflow run el03_false_rejects --engine maf`, and as the plain
   sequence: `--engine plain`. Same facts, same proposed action (`clean_camera_lens` on EL-03). The proposal id and
   hash differ because each engine gets its own default case id (`CASE-el03_false_rejects-maf`, `...-plain`). Add
   `--case-id CASE-A` to both commands and the proposal hash is the same too.
5. Open the trace: `python -m pg_agents.observability.trace_report --waterfalls 0` and find the `investigation.run` trace
   in `.traces/report/dashboard.html` (one `workflow.step.*` span per step, tool spans inside).

## Expected output

`python labs/day3/m3_bounded_workflow/solution/workflow_lab.py el03_false_rejects` (captured with
`PG_KNOWLEDGE=baseline`; with the Day 2 pipeline the cited documents in line 2 can differ):

```
status: awaiting_approval   trace: 6b9a37b38d515f4c16f16b0a36def2ee
 1. load_result: C-0078-05 (poly) on EL-03: lane stop, calibrated score 0.90, reasons score_above_high [F-RES-1]   => next: retrieve_criterion
 2. retrieve_criterion: crit: IC-EL-001 rev C; guide: IC-EL-002 rev A   => next: check_history
 3. check_history: 1 shift/variant slice(s) with a false-reject rise (EL-03/shift-B/poly)   => next: check_maintenance
 4. check_maintenance: overdue = ['calibration', 'lens_cleaning']   => next: check_telemetry
 5. check_telemetry: 4 drift fact(s) (shift-A, shift-B, shift-C, window)   => next: form_hypotheses
 6. form_hypotheses: lens_haze (3 independent fact kinds: F-MNT-LENS, F-HIST-1, F-TEL-1, F-TEL-2, F-TEL-3, F-TEL-4); exposure_calibration (2 independent fact kinds: F-MNT-CAL, F-TEL-1, F-TEL-2, F-TEL-3, F-TEL-4)   => next: decide_action
 7. decide_action: propose clean_camera_lens on EL-03 (WOP-2f81bee2c7, hash 2f81bee2c7db), needs approval by a maintenance planner; next candidate after this one: recalibrate_exposure   => next: await_approval (status awaiting_approval)
facts: F-RES-1, F-CRIT-1, F-GUIDE-1, F-HIST-1, F-HIST-2, F-MNT-CAL, F-MNT-LENS, F-TEL-1, F-TEL-2, F-TEL-3, F-TEL-4
hypothesis (high): Lens haze (lens cleaning overdue) pushes auto-exposure up; over-exposed poly gra... <- ['F-MNT-LENS', 'F-HIST-1', 'F-TEL-1', 'F-TEL-2', 'F-TEL-3', 'F-TEL-4']
hypothesis (medium): Exposure calibration is overdue, so the exposure setting has drifted above the S... <- ['F-MNT-CAL', 'F-TEL-1', 'F-TEL-2', 'F-TEL-3', 'F-TEL-4']
proposal: clean_camera_lens on EL-03, hash 2f81bee2c7db
```

The facts behind it (from `python -m pg_agents.workflow run el03_false_rejects`, synthetic world):
`F-HIST-1` false-reject rate on EL-03 shift B poly 6.7% before → 22.8% in the last 3 days (41 of 180 cells);
`F-MNT-LENS` lens cleaning overdue 6 days; `F-MNT-CAL` calibration overdue 9 days; `F-TEL-2` shift-B exposure
35.5 ms → 40.6 ms (SOP window 20-40 ms).

## One justified change
Change one rule threshold in a copy of the rules (for example `FR_RISE_FACTOR = 2.0` → `3.0`, or
`EXPOSURE_DRIFT_MS = 2.0` → `5.0`) and rerun the planted story and `healthy_station`. Record: which facts disappear,
whether the proposal survives, and whether a false alarm on EL-01 becomes more or less likely.

## Discussion and validation
* **Which limitation of a single RAG answer justifies orchestration?** A RAG answer can quote the crack limit, but the
  question "why are good poly cells being stopped on EL-03?" needs facts from three live sources (false-reject history,
  maintenance log, telemetry) combined with the documents, kept in state, checked for agreement (≥ 2 independent fact
  kinds), and possibly turned into an action that needs approval. One prompt cannot hold that state or those controls.
* **Use supplied CV outputs until Day 5.** `load_result` reads `data/world/recorded_results.jsonl` (or the file named in `PG_RECORDED_RESULTS`); on Day 5 the same
  `InspectionResult` comes from `pg_inference`.
* **When is one workflow better than several agents?** When the procedure is known, the tools are few and an auditor must
  follow every decision. Add agents only for a real separation of duties or ownership (Day 4).

### How the Microsoft Agent Framework graph maps to the plain sequence

| Plain sequence (`runner.py`) | MAF graph (`maf_graph.py`) |
|---|---|
| `for step in STEP_ORDER` loop | one `Executor` per step, edges via `WorkflowBuilder` |
| `route(...)` | `add_switch_case_edge_group(step, [Case(condition=next_step == X), Default(finish)])` |
| state passed in memory | `WorkflowState` JSON as the message between executors |
| our checkpoint per step | the same, plus MAF `FileCheckpointStorage` (engine state, pending requests) |
| `approval=None` → stop at `awaiting_approval` | `ctx.request_info(...)` → `IDLE_WITH_PENDING_REQUESTS`; resume with `run(checkpoint_id=..., responses=...)` |

Both call the same `execute_step` / `apply_approval`, so budget, policy and approval checks are identical.

## Lab output
The initial bounded workflow (`workflow_lab.py`), the state definition (`pg_agents/workflow/state.py`), the tool
boundaries (read tools + propose only; principal `agent.investigator`), and the state/decision trace above.

## Azure mapping
* Workflow host: Azure Container Apps (or Foundry Agent Service hosted agents) running the MAF graph.
* Checkpoints: MAF `CosmosCheckpointStorage` (Azure Cosmos DB) instead of files; business state in PostgreSQL.
* Tools through the MCP server behind API Management; the workflow's managed identity has the `agent` app role.
* Traces to Application Insights / Foundry tracing.

## If it breaks
* `NotImplementedError: lab gap 1` — you are running the starter before filling the gap.
* `stopped_budget` on the planted story — your budget check uses `>` vs `>=` the wrong way round, or you count steps twice.
* Different documents in line 2 — another knowledge source is active (`PG_KNOWLEDGE`); the proposal must stay the same.
