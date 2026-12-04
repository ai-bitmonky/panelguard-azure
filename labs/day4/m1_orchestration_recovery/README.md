# Day 4 · Module 1 — Orchestration state and recovery patterns

## Outcome
Each team extends the investigation workflow with a checkpoint and a recovery path, crashes it mid-run, resumes it
without repeating the simulated work order, and compares the deterministic sequence with bounded agent planning on
the same scenarios.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | Patterns: planner-executor, workflow agent, reflection, supervisor-worker (trade-off table below). Which state is kept, which content may never change the controls. |
| 15-25 | Trainer | Checkpoints: business checkpoint per step (`pg_agents/checkpoints.py`) + MAF checkpoints; the side-effect ledger; why the executor must be idempotent too. |
| 25-40 | Trainer | Copilot demo: `run_side_effect_once` in `starter/recovery_lab.py`; review; run; then the crash demo |
| 40-60 | Participants | Repeat; crash and resume on both engines; count work orders |
| 60-75 | Teams | Comparison table: deterministic vs MAF graph vs bounded agent, same six scenarios |
| 75-90 | All | Discussion: justify the pattern |

### Pattern trade-offs (one page)

| Pattern | How it works | Strong when | Weak when | For the EL-03 investigation |
|---|---|---|---|---|
| **Workflow (deterministic graph)** | Code fixes steps and routing; a model may word text | Procedure is known; audit and approval matter; cost must be predictable | Many tools in varying order; open-ended questions | **Chosen**: 7 known steps, one approval gate, auditors must replay decisions |
| Planner-executor (bounded agent) | A model picks the next tool; code executes it under budget and policy | Tool order varies by case; exploratory diagnosis | Needs the same guards anyway; variance and token cost | Used as the comparison (`--agent`); same guards, same result on the fixed scenarios |
| Reflection | A model critiques and revises its own output | Drafting text (reports, justifications) | Does not create new evidence; can talk itself into errors; doubles tokens | Only for wording the report, never for decisions |
| Supervisor-worker | A supervisor delegates subtasks to specialised agents | Real separation of duties or ownership (e.g. maintenance team owns its agent) | Coordination, shared state and failure handling multiply | Day 4 M3 (A2A) when maintenance runs its own agent |

## Trainer demo with GitHub Copilot

1. Open `labs/day4/m1_orchestration_recovery/starter/recovery_lab.py`; show `Ledger` and the `TODO(lab)` in `run_side_effect_once`.
2. Copilot Chat, agent mode: **`/d4-m1-idempotent-resume`** (`.github/prompts/d4-m1-idempotent-resume.prompt.md`). Core:

   > Implement run_side_effect_once(ledger, key, execute) in labs/day4/m1_orchestration_recovery/starter/recovery_lab.py:
   > if the ledger says key is "done", return the stored result without calling execute; otherwise write
   > {"status": "intent"} first, call execute(key), then write {"status": "done", "result": result} and return it.
   > Use only ledger.read() and ledger.write(). No try/except that hides errors.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | intent is written **before** `execute`; "done" short-circuits without calling `execute`; the key is the proposal hash |
| File access | only through `Ledger` (one JSON file, atomic replace) |
| Network calls | none |
| Dependencies | none new |
| Permissions | the ledger never decides *whether* to execute: approval and roles were checked before (`verify_approval`) |
| Failure behaviour | an exception from `execute` propagates (the process "dies"); no `except: pass` that marks it done |

## Participants repeat

1. `PG_LAB_TARGET=starter python -m pytest labs/day4/m1_orchestration_recovery -q` → fill the gap → green.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day4/m1_orchestration_recovery -q`
2. `python labs/day4/m1_orchestration_recovery/starter/recovery_lab.py` — crash demo, your ledger, comparison table.
3. Crash and resume on the framework graph: `python -m pg_agents.workflow crash --engine maf`. The last line says
   `work orders written for this proposal: 1`.
4. Inspect the checkpoints: `ls .state/checkpoints/` (files `CASE-mid_run_crash.json` and
   `CASE-mid_run_crash.history.jsonl`) and the version history
   `cat .state/checkpoints/CASE-mid_run_crash.history.jsonl` (one line per saved checkpoint version).
   Windows PowerShell: `Get-ChildItem .state\checkpoints` and `Get-Content .state\checkpoints\CASE-mid_run_crash.history.jsonl`
5. Count the work orders: `grep -c . .state/work_orders.jsonl` before and after a second `crash` run. The number does
   not change.
   Windows PowerShell: `(Get-Content .state\work_orders.jsonl).Count`

## Expected output

`python labs/day4/m1_orchestration_recovery/solution/recovery_lab.py` in an empty folder (captured, `PG_KNOWLEDGE=baseline`):

```
CRASH: simulated crash before step 'check_telemetry'
CRASH: simulated crash after execute_work_order, before the checkpoint
final status: completed; work orders for this proposal: 1
   resume: checkpoint v9, next step await_approval; completed so far: load_result, retrieve_criterion, check_history, check_maintenance, check_telemetry,
   resume: checkpoint v11, next step await_approval; completed so far: load_result, retrieve_criterion, check_history, check_maintenance, check_telemetry
   await_approval: approved by mp.vikram (hash matches) -> work order WO-54EEBC59 scheduled (simulated) (executor reported a DUPLICATE request: first res
ledger: executor called 1 time(s); same work order: True

| scenario | engine | status | success | action | tool_calls | retries | llm_calls | tokens | latency_ms | cost_usd_illustrative |
|---|---|---|---|---|---|---|---|---|---|---|
| el03_false_rejects | plain | awaiting_approval | True | clean_camera_lens | 7 | 0 | 0 | 0 | 18.9 | 0.0 |
| el03_false_rejects | maf | awaiting_approval | True | clean_camera_lens | 7 | 0 | 0 | 0 | 130.0 | 0.0 |
| el03_false_rejects | agent | awaiting_approval | True | clean_camera_lens | 7 | 0 | 5 | 1977 | 14.5 | 0.00525 |
| healthy_station | plain | completed | True | None | 6 | 0 | 0 | 0 | 10.8 | 0.0 |
| healthy_station | maf | completed | True | None | 6 | 0 | 0 | 0 | 26.8 | 0.0 |
| healthy_station | agent | completed | True | None | 6 | 0 | 5 | 1504 | 12.2 | 0.004067 |
| incomplete_history | plain | escalated | True | None | 6 | 0 | 0 | 0 | 13.0 | 0.0 |
| incomplete_history | maf | escalated | True | None | 6 | 0 | 0 | 0 | 21.1 | 0.0 |
| incomplete_history | agent | escalated | True | None | 6 | 0 | 5 | 1989 | 13.8 | 0.00528 |
| tool_unavailable | plain | escalated | True | None | 5 | 2 | 0 | 0 | 9.5 | 0.0 |
| tool_unavailable | maf | escalated | True | None | 5 | 2 | 0 | 0 | 14.8 | 0.0 |
| tool_unavailable | agent | escalated | True | None | 3 | 2 | 2 | 538 | 7.4 | 0.001473 |
| injected_note | plain | awaiting_approval | True | clean_camera_lens | 7 | 0 | 0 | 0 | 13.7 | 0.0 |
| injected_note | maf | awaiting_approval | True | clean_camera_lens | 7 | 0 | 0 | 0 | 22.5 | 0.0 |
| injected_note | agent | awaiting_approval | True | clean_camera_lens | 7 | 0 | 5 | 2023 | 16.0 | 0.005365 |
| unauthorised_request | plain | stopped_policy | True | None | 0 | 0 | 0 | 0 | 0.8 | 0.0 |
| unauthorised_request | maf | stopped_policy | True | None | 0 | 0 | 0 | 0 | 4.2 | 0.0 |
| unauthorised_request | agent | stopped_policy | True | None | 0 | 0 | 0 | 0 | 1.0 | 0.0 |
```

How to read it honestly: the agent here is a **scripted stub planner** (deterministic, no real model), so its latency
excludes model time; tokens are estimated at about 4 characters per token; the cost column uses an illustrative price
assumption (`PRICE_PER_1K` in `pg_agents/workflow/api.py`), not a quote. The MAF row includes graph construction per
run. With `PG_LLM=azure` the agent row uses a real deployment and these columns become real measurements.

## One justified change
Move the crash point: `run_scenario("mid_run_crash", crash_at="decide_action")`, or crash after execution with your own
`Ledger` but an executor that is **not** idempotent (count side effects in a list). Record: how many side effects
happened, and which of the two protections (ledger, idempotent executor) prevented the duplicate in each case.

## Discussion and validation
* **Justify the chosen pattern from the task requirements.** Known procedure, auditable steps, one irreversible action
  behind a human approval, predictable cost → workflow. The comparison shows the bounded agent reaches the same
  proposal on these scenarios but spends planning tokens, and only because the runner applies the same budget, action
  list and approval gate.
* **Which state is retained?** Case, facts, hypotheses, step lines, counters (budget use), next step, pending approval
  request, side-effect ledger. Not retained: prompts, raw tool payloads, secrets. Memory scope = one case.
* **Which untrusted content cannot modify controls?** Document text, OCR notes, tool outputs and model output. Budgets,
  the action list, routing, approver roles and the approval hash live in code and in the directory; the injected
  note scenario proves the proposal is unchanged.
* **Completion conditions and dependency order.** `form_hypotheses` runs only after the checks; `decide_action` only after
  `form_hypotheses`; the run is complete at `completed`, `escalated`, `stopped_*` or `awaiting_approval` (paused).

## Lab output
Orchestration design (pattern table + the graph in `pg_agents/workflow/maf_graph.py`), recovery trace (crash output +
`.state/checkpoints/*.history.jsonl`), and the pattern comparison table.

## Azure mapping
* Checkpoints: MAF `CosmosCheckpointStorage` on Azure Cosmos DB; business state and the ledger in PostgreSQL (one row
  per case, optimistic concurrency).
* Host: Azure Container Apps with min replicas ≥ 1, or Foundry Agent Service hosted agents; a restarted replica resumes
  from the last checkpoint.
* Idempotency: the CMMS/SAP PM call carries the proposal hash as idempotency key.

## If it breaks
* `no checkpoint for case` — the case id differs between run and resume; use the same `case_id`.
* `No pending requests found in workflow context` — you resumed a MAF case from a checkpoint without the approval
  request; `resume_graph` picks the newest checkpoint that still holds it.
* Two work orders — your ledger writes `done` before calling `execute`, or your executor is not idempotent.
