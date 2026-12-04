# Day 3 · Module 1 — MCP and secure integration contracts

## Outcome
Each team has a private, read-only inspection-history MCP server, a client call that validates every response before
it can reach a model, and tests for valid, invalid, unauthorised, timed-out and malformed calls.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | MCP roles: **host** (VS Code / an agent), **client** (one connection), **server** (our tools). Tools vs resources vs prompts. Show `python -m pg_mcp` and `.vscode/mcp.json`. |
| 15-25 | Trainer | MCP vs a direct API call: decision table below. Where authorisation lives (`pg_common.authz`, audited), never in a tool description. |
| 25-40 | Trainer | Copilot demo: fill the two gaps in `starter/mcp_lab.py`, review before run, run the tests |
| 40-70 | Participants | Repeat (below). Call with valid, invalid and unauthorised inputs; read the audit log |
| 70-80 | Teams | One justified change (below) |
| 80-90 | All | Discussion and validation |

### MCP vs direct API — pick the simplest contract

| Situation | Choose | Why |
|---|---|---|
| One service calls one backend it owns, fixed call pattern | Direct API (typed function / REST) | Fewer moving parts; MCP adds a protocol you do not need |
| Several hosts (Copilot, a Foundry agent, our workflow) should discover and call the same tools | MCP server | One contract, listed tools with JSON schemas, one place for auth and audit |
| A model chooses which tool to call | MCP (or the framework's tool interface) | The schema and description are what the model sees; the server still enforces authz |
| High-rate machine-to-machine data (PLC, MQTT) | Neither: OPC UA / MQTT / Event Hubs | MCP is for tool calls, not telemetry streams |

Tools = actions with typed inputs (`get_maintenance_log`). Resources = read-only context the host can attach
(`world://stations`, `world://glossary`). Prompts = reusable, parameterised instructions (`investigate_false_rejects`).

## Trainer demo with GitHub Copilot

1. Open `labs/day3/m1_mcp_tools/starter/mcp_lab.py`. Show `get_inspection_history` (complete) and the two `TODO(lab)` gaps.
2. Copilot Chat, agent mode: run **`/d3-m1-mcp-tool-contract`** (`.github/prompts/d3-m1-mcp-tool-contract.prompt.md`). Core:

   > Fill the two TODO(lab) gaps in labs/day3/m1_mcp_tools/starter/mcp_lab.py. Gap 1: add the get_maintenance_log tool as a
   > thin wrapper that calls pg_common.tools.get_maintenance_log through invoke_tool, exactly like get_inspection_history.
   > Do not check roles in the tool. Gap 2: validate_response must return ToolError(code="malformed_output") unless the
   > payload is a ToolResult for this tool with data.rows as a list. No new dependencies, no network, no file access.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | the wrapper passes `principal` and the typed args unchanged; `validate_response` checks tool name, `ok`/`error` consistency and `data.rows` |
| File access | none in the lab file (the tools open `ops.sqlite` read-only themselves) |
| Network calls | none: `Client(server)` connects in-process |
| Dependencies | `mcp`, `pydantic`, `pg_common`, `pg_mcp` only |
| Permissions | no `if principal.roles ...` in the tool; authorisation stays in `pg_common.authz`; no execute/approve tool added |
| Failure behaviour | errors come back as `ToolResult(ok=False, error=ToolError(...))`, never as a stack trace |

4. Run the tests against the starter: `PG_LAB_TARGET=starter python -m pytest labs/day3/m1_mcp_tools -q`.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day3/m1_mcp_tools -q`
   (the variable stays set in this PowerShell window; `Remove-Item Env:PG_LAB_TARGET` tests the solution again).

## Participants repeat

1. `python labs/day3/m1_mcp_tools/solution/mcp_lab.py` — see five calls and one malformed payload.
2. Fill the gaps in `starter/mcp_lab.py` with Copilot (prompt above). Review before run.
3. `PG_LAB_TARGET=starter python -m pytest labs/day3/m1_mcp_tools -q` until green.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day3/m1_mcp_tools -q`
4. Read the audit trail: `python -c "from pg_common import audit; [print(e.actor_id, e.action, e.decision, e.reason) for e in audit.get_audit_log().events()[-6:]]"`.
5. Optional: start the real server for Copilot. Open `.vscode/mcp.json`, click **Start** above `panelguard-tools`, pick an
   identity (for example `op.asha`), then ask Copilot agent mode: *"Use panelguard-tools to show the maintenance status of EL-03."*
   Pick `ml.neha` and ask it to propose a work order: the server refuses (`not_authorised`).
   **Which Python starts the server?** `.vscode/mcp.json` says `"command": "python"`, so VS Code runs the first `python`
   on its own PATH, which is often not the project's virtual environment. Pick one way and check it once:
   * Start VS Code from a terminal where the virtual environment is active (`source .venv/bin/activate` on macOS/Linux,
     `.venv\Scripts\Activate.ps1` on Windows PowerShell, then `code .`).
   * Or change `"command"` in `.vscode/mcp.json` to the interpreter itself: `${workspaceFolder}/.venv/bin/python` on
     macOS/Linux, `${workspaceFolder}\\.venv\\Scripts\\python.exe` on Windows (keep the file valid JSON: no comments, and
     backslashes doubled).
   * Windows: if `python` opens the Microsoft Store, that is the App Execution Alias; use the full path above.
   Check: in the VS Code terminal, `python -c "import mcp, pg_common; print('ok')"` must print `ok`, and **MCP: List
   Servers → panelguard-tools → Show Output** must show the server starting without `ModuleNotFoundError`.
6. Terminal client (no Copilot needed): `python -m pg_mcp.client`. It starts the server with `python -m pg_mcp` over
   stdio as `agent.investigator`, lists the 6 tools and calls `get_maintenance_log` for EL-03 (read-only).
   Other calls: `python -m pg_mcp.client --as svc.inference --no-list` (denied: `not_authorised`, exit code 1) and
   `python -m pg_mcp.client --as op.asha --tool get_inspection_history --arg station_id=EL-03 --arg limit=3`.
   Use this when the Copilot policy does not allow local MCP servers. Then read the audit trail again (step 4).
7. Optional HTTP: `python -m pg_mcp --http :8765 --dev-principal-header` (local only; the header is a dev shortcut for an Entra token).
   In a second terminal: `python -m pg_mcp.client --http http://127.0.0.1:8765/mcp --as op.asha`. Stop the server with Ctrl+C.

## Expected output

`python labs/day3/m1_mcp_tools/solution/mcp_lab.py` (captured):

```
valid         get_inspection_history   ok=True  3 rows
valid         get_maintenance_log      ok=True  5 rows
invalid       get_inspection_history   ok=False invalid_input: Error executing tool get_inspection_history: 1 validation error for ge
unauthorised  get_maintenance_log      ok=False not_authorised: none of roles ['service'] may perform 'maintenance.read'
no identity   get_inspection_history   ok=False not_authorised: no principal
malformed     code='malformed_output' message='ok=true but data.rows is not a list' retryable=False
```

The MCP SDK also writes one log line to stderr for the invalid call: `Tool 'get_inspection_history' rejected arguments:
['station_id']`. That line is expected.

`python -m pg_mcp.client` (captured, descriptions shortened by the client):

```
server: stdio: python -m pg_mcp   caller: agent.investigator
tools (6):
  get_inspection_history       Recent EL inspections (newest first) for a batch, part and/or station
  get_maintenance_log          Maintenance log of one EL station since N days, with due/overdue status per sche
  get_station_telemetry        Hourly exposure (ms), sensor temperature (C) and current (A) of one EL station f
  false_reject_summary         False rejects (machine stop/review, human pass) per day x shift x variant for on
  search_inspection_criteria   Ask the approved inspection documents (criteria, SOPs, troubleshooting)
  propose_work_order           Prepare a work-order PROPOSAL for a station (writes nothing, executes nothing)
call: get_maintenance_log {"station_id": "EL-03"}
result: ok=True  5 rows
{"station_id": "EL-03", "as_of": "2026-11-30T06:00:00+05:30", "rows": [ ...
```

`python -m pg_mcp.client --as svc.inference --no-list` ends with
`result: ok=False  not_authorised: none of roles ['service'] may perform 'maintenance.read'  retryable=False`.

The tests: `python -m pytest labs/day3/m1_mcp_tools -q` → `5 passed`.

## One justified change
Lower the time limit of one tool (`invoke_tool(..., timeout_s=0.001)` in your copy) or queue a fault
(`tools.inject_faults("get_inspection_history", "timeout")`) and call it. Record: the error code, `retryable`, the
latency, and the audit record. Decide as a team: should the **client** retry it, and how many times? Write the answer
next to your tool contract.

## Discussion and validation
* **Where is authorisation enforced?** In `pg_common.authz.require`, called inside each `pg_common.tools` function, with
  an audit event for allow and deny. Not in the MCP tool description, not in the prompt, not in the client. In Azure the
  identity comes from the validated Entra token (`principal_from_claims`); the lab's fixed principal stands in for it.
* **How is a malformed tool response handled before it reaches an LLM?** The client parses it into `ToolResult`, checks
  it belongs to the called tool and matches that tool's data shape (`pg_mcp.client.validate_tool_response`). Anything
  else becomes `ToolError(malformed_output)`: the model sees an error, never the raw payload. Not retried by default.
* **Why no execute tool?** Execution needs a human approval bound to the exact proposal (Module 4). A tool a model can
  call is the wrong place for an irreversible action.

## Lab output
Tool contract (`tool_contract.md`: the two tool schemas, time limits, permissions and the error codes `invalid_input`,
`not_authorised`, `not_found`, `timeout`, `unavailable`, `malformed_output`), the working client example (`mcp_lab.py`, and `python -m pg_mcp.client` over
stdio), and the access/error tests
(`test_d3m1_mcp_tools.py`).

## Azure mapping
* Server: Azure Container Apps (this container, streamable HTTP) or Azure Functions with the MCP extension.
* Identity: built-in auth / API Management `validate-jwt` with Microsoft Entra ID; app roles = `Role` values.
* Front door: API Management (rate limits, logging), registration in Azure API Center.
* Data access: managed identity + `DefaultAzureCredential`, no keys. Details: `src/pg_mcp/azure/README.md`.

## If it breaks
* `ModuleNotFoundError: mcp.server.fastmcp` — this repo uses the `mcp` 2.x SDK, where `FastMCP` is `MCPServer`
  (`from mcp.server.mcpserver import MCPServer`).
* `ModuleNotFoundError: pg_common` — run from the repo root with `PYTHONPATH=src` (or `pip install -e . --no-deps`).
  Windows PowerShell: `$env:PYTHONPATH="src"`, then run the command again in the same window.
* Copilot does not list the tools — check `python -m pg_mcp` starts in a terminal (it waits silently on stdin: that is
  correct; stop it with Ctrl+C), or run `python -m pg_mcp.client`, which starts the server and lists the 6 tools.
  Check that the `python` in `.vscode/mcp.json` is the one with the requirements installed (see step 5:
  "Which Python starts the server?").
