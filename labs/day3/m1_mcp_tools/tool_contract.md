# Tool contract: the two lab tools (reference)

This file is the "Tool contract" lab output of Day 3 Module 1. It describes the two tools in
`solution/mcp_lab.py`. Every value below comes from the code. Use it as the model for your team's
`tool_contract.md` (Day 3 assignment, item 1).

Server: `lab-inspection-history` (in-process). The full server `python -m pg_mcp` exposes the same two tools with
more filters, plus four more tools (`src/pg_mcp/server.py`).

## Tool 1: `get_inspection_history`

| Field | Value |
|---|---|
| Purpose | Recent inspections of one EL station, newest first. Read-only. |
| Input | `station_id`: string, pattern `^EL-\d{2}$` (for example `EL-03`). `limit`: integer, 1 to 200, default 20. |
| Output (`ToolResult.data`) | `rows`: list of inspections (each with `request_id`, `station_id`, `part_id`, `lane`, `score`, ...); `count`: integer |
| Time limit | 5 s (`TOOL_TIMEOUTS_S` in `src/pg_mcp/server.py`) |
| Who may call it | permission `history.read` in `pg_common.authz.PERMISSIONS`: operator, quality engineer, ML engineer, maintenance planner, auditor, admin, service, agent |
| Audit | one event for the permission check (`history.read`) and one for the MCP call (`mcp.get_inspection_history`), allow or deny |

## Tool 2: `get_maintenance_log`

| Field | Value |
|---|---|
| Purpose | Maintenance log of one EL station for the last N days, with the overdue status of each scheduled task. Read-only. |
| Input | `station_id`: string, pattern `^EL-\d{2}$`. `since_days`: integer, 1 to 365, default 30. |
| Output (`ToolResult.data`) | `station_id`; `rows`: list of log entries; `status`: list of `{activity, overdue, days_overdue}` |
| Time limit | 5 s |
| Who may call it | permission `maintenance.read`: operator, quality engineer, ML engineer, maintenance planner, auditor, admin, agent. Not `service` (`svc.inference` is refused). |
| Audit | `maintenance.read` and `mcp.get_maintenance_log`, allow or deny |

## Error codes (both tools)

Every error comes back as `ToolResult(ok=False, error=ToolError(code, message, retryable))`, never as a stack trace.

| Code | Meaning | Retryable | Example in this lab |
|---|---|---|---|
| `invalid_input` | the arguments do not match the input schema | no | `station_id="EL3"` |
| `not_authorised` | the caller has no role with the permission, or no identity | no | `svc.inference` asks for the maintenance log |
| `not_found` | the station or the records do not exist | no | an unknown station id |
| `timeout` | no answer within the time limit | yes | `tools.inject_faults("get_inspection_history", "timeout")` |
| `unavailable` | the backend failed (for example HTTP 503) | yes | `tools.inject_faults("get_maintenance_log", "unavailable")` |
| `malformed_output` | the response did not pass the client check (`validate_response`) | no | `ok=true` but `data.rows` is not a list |

## Rules that are not in the schema

1. Authorisation is checked in `pg_common.authz`, inside each `pg_common.tools` function. The tool description and the
   prompt do not grant anything.
2. The client checks each response before a model sees it. A response for another tool, or with the wrong data shape,
   becomes `malformed_output`.
3. There is no execute tool. A work order needs a human approval bound to the exact proposal (Module 4).

## Your team's decision (fill in)

| Question | Answer |
|---|---|
| Should the client retry `timeout`? How many times? | |
| Should the client retry `unavailable`? How many times? | |
| Time limit you chose for each tool, and why (in seconds) | |
