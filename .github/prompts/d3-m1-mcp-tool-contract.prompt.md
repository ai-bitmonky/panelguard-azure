---
name: d3-m1-mcp-tool-contract
description: Day 3 M1 - add a read-only MCP tool wrapper and validate tool responses before they reach a model
agent: agent
argument-hint: "[path to starter file]"
---
You are helping a team at an industrial AI bootcamp. Work only in `labs/day3/m1_mcp_tools/starter/mcp_lab.py`.

Fill the two gaps marked `TODO(lab)`:
1. `get_maintenance_log` tool: a thin wrapper that calls `pg_common.tools.get_maintenance_log(principal, **args)` through
   `invoke_tool("get_maintenance_log", ..., principal, args)`, exactly like `get_inspection_history` above it.
   Do NOT check roles in the tool: authorisation is enforced in `pg_common.authz` inside the tool function.
2. `validate_response(tool, payload)`: parse `payload` (dict or JSON text) into `ToolResult`; return a `ToolResult` with
   `error.code="malformed_output"` when it does not parse, is for another tool, has `ok=true` without `data.rows` as a
   list, or `ok=false` without an error. Otherwise return the parsed result.

Rules: no new dependencies, no network, no file access, no execute or approve tool. Show the code and explain each
check in one line. Do not run anything; I will review it first, then run
`PG_LAB_TARGET=starter python -m pytest labs/day3/m1_mcp_tools -q`.
