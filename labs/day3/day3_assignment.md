# Day 3 assignment and review

Hand in one folder per team (`team-<name>/day3/`). Each item lists what to submit and how the trainer checks it.
Every output must come from a command you ran. Paste the command above each output.

## 1. MCP contracts, role-aware retrieval tests and RAG traces

| Submit | Check |
|---|---|
| `tool_contract.md`: for each tool you exposed — name, purpose, input schema (fields, types, limits), output (`ToolResult.data` shape), error codes, time limit, who may call it (action in `pg_common.authz.PERMISSIONS`). Model: `m1_mcp_tools/tool_contract.md` | Every tool is read-only or propose-only; no execute tool; limits are numbers with units |
| Your `labs/day3/m1_mcp_tools/starter/mcp_lab.py` + green `PG_LAB_TARGET=starter python -m pytest labs/day3/m1_mcp_tools -q` output | Valid, invalid, unauthorised, timeout, malformed cases all present |
| A working client call over the real server: output of `python -m pg_mcp.client` (or of Copilot agent mode with `.vscode/mcp.json`) and one denied call (`python -m pg_mcp.client --as svc.inference --no-list`) | 6 tools listed; the denied call shows `not_authorised` and has a `deny` audit event |
| Role-aware retrieval evidence: `python -m pg_agents.observability.regression` output, `permission_denied` line | Restricted questions abstain for people outside `supplier-quality` in both configurations (3/3) |
| Three traces (correct / retrieval miss / tool timeout) from `python -m pg_agents.observability.demo`: trace ids + the failing stage + the evidence line | Each failing stage is backed by a span attribute, not by a guess |

## 2. Initial agent workflow, state definition and tool boundaries

| Submit | Check |
|---|---|
| Your `labs/day3/m3_bounded_workflow/starter/workflow_lab.py` + green tests | Routing ends on every halting status; budget checked before each step |
| `state.md`: the fields of `WorkflowState` (`src/pg_agents/workflow/state.py`) you rely on, which are checkpointed, which are never stored (prompts, raw payloads, secrets) | Facts and hypotheses kept apart; side-effect ledger named |
| `tool_boundaries.md`: the principal the workflow runs as, the tools it may call, the tools it may not call, where that is enforced | `agent.investigator` = read + propose; enforced in `authz.AGENT_ALLOWED` and `StepContext.tool` |

## 3. A blocked unauthorised action and a handled timeout (inside Module 4)

| Submit | Check |
|---|---|
| Output of an unauthorised attempt (for example `python -m pg_agents.workflow run el03_false_rejects --approve-as qe.rahul`, or the `unauthorised_request` scenario) and the matching audit event | The refusal reason names the missing permission; the audit event has `decision=deny` |
| Output of a handled timeout (`call_with_retry` on an injected `timeout`, or `python -m pg_agents.workflow run tool_unavailable --engine plain`) with the attempt count | Bounded: 1 + `max_retries` attempts at most, then escalate |
| The approval path: one approval (`--approve-as mp.vikram`) and one rejection (`--approve-as mp.vikram --reject --case-id CASE-reject-1`) | One simulated work order for the approval; "nothing executed" for the rejection; both name `mp.vikram` |
| One sentence: why the injected note in `injected_note` changed nothing | "Document text is data; permissions and actions are decided in code" or equivalent |

Windows PowerShell: set the test target with `$env:PG_LAB_TARGET="starter"` before `python -m pytest ...`. The other
commands are the same on Windows, macOS and Linux.

## Review questions (10 minutes, in pairs)
1. Which control would have stopped WO-9999 if the detector had missed the note?
2. You change the work-order priority after the planner approved. What happens, and where do you see it?
3. The regression alert did not fire, but one question regressed. Is the alert rule wrong? What would you change?
