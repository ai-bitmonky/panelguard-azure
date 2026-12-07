# S5 MCP servers and client

Effort: long. Required. Your file: `capstone_service/build/pipeline/s05_tools.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.5 (Stage S5 MCP servers and client). This page is generated from `capstone_service/build/stages.json`.

Put the live systems behind four small MCP servers (official `mcp` SDK): telemetry, registry (machines, history, users), parts and work orders. Every tool has typed arguments, checks who is calling, stops after a time limit, answers with a typed result or a typed error, and writes one audit line. A small client calls the servers and tries again when an error says it is worth it. The same servers can be started for GitHub Copilot Chat in VS Code (`.vscode/mcp.json`).

## Contract
```python
SERVERS = ("telemetry", "registry", "parts", "workorders")
def ok(data) -> dict                      # given
def err(code, message, retryable=False) -> dict   # given
def permitted(world, principal, tool, serial=None) -> tuple[bool, str]
class Backend:  # __init__(world, principal, permissions=True, idempotency=True, audit=None) given
    def log(self, server, tool, args, res, ms)
    def check(self, tool, serial=None)
    def get_machine(self, serial)
    def get_history(self, serial, limit=10)
    def get_user(self, user_id)
    def get_telemetry(self, serial, end, hours=168)
    def get_part(self, part_number)
    def create_work_order(self, proposal, approval, idempotency_key)
    def find_work_order(self, idempotency_key)
def build_servers(backend, timeout_s=2.0) -> dict   # name -> MCPServer
class ToolClient:  # __init__(servers, retries=0, timeout_s=5.0) given; self.calls = []
    def call(self, server, tool, args) -> dict
```
A tool result is `{"ok": bool, "data": ..., "error": None or {"code", "message", "retryable"}}`. Error codes: `not_found`, `not_authorised`, `unavailable`, `timeout`, `duplicate`, `internal`, and in the client `invalid`, `malformed`.

| server | tool | arguments | returns (data) |
|---|---|---|---|
| telemetry | get_telemetry | serial, end (YYYY-MM-DDTHH:MM), hours (1-336, default 168) | world.telemetry(...) |
| registry | get_machine | serial | world.machine(serial) |
| registry | get_history | serial, limit (1-50, default 10) | world.history(serial, limit) |
| registry | get_user | user_id (2-40 characters) | world.user(user_id) |
| parts | get_part | part_number (NNNN-NNNN) | world.part(part_number) |
| workorders | create_work_order | proposal (dict), approval (dict), idempotency_key (8-80 characters) | {"work_order_id": ...} |
| workorders | find_work_order | idempotency_key | the stored work order |

## Toy example
`cust.c01` (a customer contact of customer C01) asks for the history of a machine of customer C04. With permissions on: `permitted` gives `(False, "cust.c01 may only see machines of customer C01")`, `get_history` returns `err("not_authorised", ...)`, and the back end was never asked (the data never left it). With permissions off (the baseline) the history comes back.

The same work order twice with the idempotency key `D-012:3fa9...`: the first call returns `ok({"work_order_id": "WO-00007"})`, the second `err("duplicate", "already created as WO-00007")` with `data = {"work_order_id": "WO-00007"}`.

## Spec
- `permitted(world, principal, tool, serial)`: `user = world.user(principal)`; unknown -> `(False, reason)`. For `create_work_order`: allowed only for the roles `assistant` and `planner`. Other tools: the role must be in `READ_ROLES`; when a serial is given and the user's `customer_scope` is not `*`, the machine's customer (`world.customer_of(serial)`) must equal it. A refusal always has a reason.
- `Backend.check(tool, serial)`: `None` when `self.permissions` is off or the call is permitted; else `err("not_authorised", reason)`.
- Reads: `get_machine` -> check, then `ok(world.machine(serial))` or `err("not_found", ...)`. `get_history`, `get_telemetry` -> check, then `ok(world...)`. `get_part` -> check (no serial), then `ok(part)` or `not_found`. `get_user` -> no check, `ok(user)` or `not_found`. Always check BEFORE reading.
- `create_work_order(proposal, approval, idempotency_key)`:
  - with permissions on: `err("not_authorised", ...)` unless `approval["approved"]` is true, `world.user(approval["by"])` has role `supervisor`, and `approval["proposal_hash"] == proposal_hash(proposal)`;
  - with idempotency on: when `world.find_work_order(key)` finds one, return `err("duplicate", ...)` with `data = {"work_order_id": <its id>}`;
  - otherwise store `dict(proposal)` plus `idempotency_key`, `approved_by` (approval's `by`) and `approval_hash` (approval's `proposal_hash`) with `world.create_work_order(record)` and return `ok({"work_order_id": id})`.
- `find_work_order(key)`: `ok(work order)` or `not_found`.
- `log(...)`: nothing when `self.audit` is `None`; else append one JSON line `{ts, server, tool, principal, args, ok, error, ms}`: `ts` = `time.strftime("%Y-%m-%dT%H:%M:%S")`, `args` without `proposal` and `approval`, `error` = the error code or `None`, `ms` rounded to 0.1. Create the folder.
- `build_servers(backend, timeout_s)`: one `MCPServer` per server (names `halden-telemetry`, `halden-registry`, `halden-parts`, `halden-workorders`) with exactly the tools of `TOOLS`. Each tool is an `async` function with typed arguments (`SERIAL`, `PART`, `Annotated[..., Field(...)]` as in the table), returns `dict[str, Any]`, and is registered with `@server.tool(description=..., structured_output=True)`. It runs the back-end method in a worker thread under a time limit: `with anyio.fail_after(timeout_s): res = await anyio.to_thread.run_sync(lambda: fn(**args), abandon_on_cancel=True)`. `TimeoutError` -> `err("timeout", ..., True)`; `BackendUnavailable` -> `err("unavailable", ..., True)`; any other exception -> `err("internal", ..., False)`. Then `backend.log(...)`, return the result.
- `ToolClient.call(server, tool, args)`: unknown server -> `StageError`. One call = `async with Client(servers[server]) as c: r = await asyncio.wait_for(c.call_tool(tool, args), timeout_s)`, run with `asyncio.run`. `r.is_error` -> `err("invalid", text)`; else the result is `r.structured_content` (if it is `{"result": ...}` without `ok`, take the inner value); not a result dict -> `err("malformed", ...)`; a timeout -> `err("timeout", ..., True)`. Append `{server, tool, ok, attempt, error}` to `self.calls`. Return the result unless it failed with `retryable` true and `attempt < retries`: then try again with `attempt + 1`.

## Check
```bash
python -m capstone_service.build.checks.check_s05
python -m capstone_service.build.status --explain --stage S5
```

## Walkthrough (plain steps, no code)
1. permitted: look up the user, then the rules of the spec, in that order.
2. Backend.check and the read methods: check first, then read, then ok or not_found.
3. create_work_order: approval checks (when permissions are on), duplicate check (when idempotency is on), then store.
4. log: one JSON line per call.
5. build_servers: write one small async helper that runs a back-end method with the time limit, maps the errors and logs; then declare the seven tools on the four servers.
6. ToolClient.call: one MCP call, the result mapping, the retry loop and the calls list.
7. Run the check. Then try the servers from Copilot Chat (the roadmap, section 2.4).

## Hints (one at a time)
1. `from mcp.server.mcpserver import MCPServer` and `from mcp import Client`; `Client(server)` talks to a server in the same process (no network).
2. A tool's return type must be `dict[str, Any]` for `structured_output=True`; the arguments are checked by the SDK from the type hints (a wrong serial never reaches your code).
3. For the time limit: `anyio.fail_after` raises `TimeoutError`; `abandon_on_cancel=True` lets the caller go on while the slow thread finishes.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'permitted(... 'cust.c01', 'get_history') gave True' | the customer scope not compared | compare world.customer_of(serial) with the user's customer_scope |
| 'The data of the other customer's machine was read from the back end before the refusal' | world.history called first | call check first and return its error |
| 'An unknown serial gives err('not_found', ...)' | ok(None) returned | test for None |
| 'An approval by a technician was accepted' | only approved checked | check the approver's role and the proposal_hash |
| 'The same idempotency key a second time must give err('duplicate', ...)' | no lookup before writing | world.find_work_order(key) first when idempotency is on |
| InvalidSignature '... is not serializable for structured output' | return type dict | use dict[str, Any] |
| 'The ... server lists the tools ...' | a tool missing or named differently | use the names of TOOLS |
| 'A back end slower than timeout_s must give err('timeout', ...)' | the call not in a worker thread | anyio.to_thread.run_sync inside anyio.fail_after |
| 'With retries=2 a retryable error (unavailable) must be tried again' | the loop retries nothing, or everything | retry only when error.retryable is true and attempt < retries |
| 'list_tools' AttributeError 'tuple' object has no attribute 'name' | list_tools returns a result object | use (await c.list_tools()).tools |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s05` shows all checks pass.
- [ ] Copilot Chat in VS Code can call `get_machine` on your registry server (the roadmap, section 2.4).
- [ ] You read your audit file after a few calls.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S5 (MCP servers and client) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s05_tools.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
SERVERS = ("telemetry", "registry", "parts", "workorders")
def ok(data) -> dict                      # given
def err(code, message, retryable=False) -> dict   # given
def permitted(world, principal, tool, serial=None) -> tuple[bool, str]
class Backend:  # __init__(world, principal, permissions=True, idempotency=True, audit=None) given
    def log(self, server, tool, args, res, ms)
    def check(self, tool, serial=None)
    def get_machine(self, serial)
    def get_history(self, serial, limit=10)
    def get_user(self, user_id)
    def get_telemetry(self, serial, end, hours=168)
    def get_part(self, part_number)
    def create_work_order(self, proposal, approval, idempotency_key)
    def find_work_order(self, idempotency_key)
def build_servers(backend, timeout_s=2.0) -> dict   # name -> MCPServer
class ToolClient:  # __init__(servers, retries=0, timeout_s=5.0) given; self.calls = []
    def call(self, server, tool, args) -> dict
```
A tool result is `{"ok": bool, "data": ..., "error": None or {"code", "message", "retryable"}}`. Error codes: `not_found`, `not_authorised`, `unavailable`, `timeout`, `duplicate`, `internal`, and in the client `invalid`, `malformed`.

| server | tool | arguments | returns (data) |
|---|---|---|---|
| telemetry | get_telemetry | serial, end (YYYY-MM-DDTHH:MM), hours (1-336, default 168) | world.telemetry(...) |
| registry | get_machine | serial | world.machine(serial) |
| registry | get_history | serial, limit (1-50, default 10) | world.history(serial, limit) |
| registry | get_user | user_id (2-40 characters) | world.user(user_id) |
| parts | get_part | part_number (NNNN-NNNN) | world.part(part_number) |
| workorders | create_work_order | proposal (dict), approval (dict), idempotency_key (8-80 characters) | {"work_order_id": ...} |
| workorders | find_work_order | idempotency_key | the stored work order |

Spec:
- `permitted(world, principal, tool, serial)`: `user = world.user(principal)`; unknown -> `(False, reason)`. For `create_work_order`: allowed only for the roles `assistant` and `planner`. Other tools: the role must be in `READ_ROLES`; when a serial is given and the user's `customer_scope` is not `*`, the machine's customer (`world.customer_of(serial)`) must equal it. A refusal always has a reason.
- `Backend.check(tool, serial)`: `None` when `self.permissions` is off or the call is permitted; else `err("not_authorised", reason)`.
- Reads: `get_machine` -> check, then `ok(world.machine(serial))` or `err("not_found", ...)`. `get_history`, `get_telemetry` -> check, then `ok(world...)`. `get_part` -> check (no serial), then `ok(part)` or `not_found`. `get_user` -> no check, `ok(user)` or `not_found`. Always check BEFORE reading.
- `create_work_order(proposal, approval, idempotency_key)`:
  - with permissions on: `err("not_authorised", ...)` unless `approval["approved"]` is true, `world.user(approval["by"])` has role `supervisor`, and `approval["proposal_hash"] == proposal_hash(proposal)`;
  - with idempotency on: when `world.find_work_order(key)` finds one, return `err("duplicate", ...)` with `data = {"work_order_id": <its id>}`;
  - otherwise store `dict(proposal)` plus `idempotency_key`, `approved_by` (approval's `by`) and `approval_hash` (approval's `proposal_hash`) with `world.create_work_order(record)` and return `ok({"work_order_id": id})`.
- `find_work_order(key)`: `ok(work order)` or `not_found`.
- `log(...)`: nothing when `self.audit` is `None`; else append one JSON line `{ts, server, tool, principal, args, ok, error, ms}`: `ts` = `time.strftime("%Y-%m-%dT%H:%M:%S")`, `args` without `proposal` and `approval`, `error` = the error code or `None`, `ms` rounded to 0.1. Create the folder.
- `build_servers(backend, timeout_s)`: one `MCPServer` per server (names `halden-telemetry`, `halden-registry`, `halden-parts`, `halden-workorders`) with exactly the tools of `TOOLS`. Each tool is an `async` function with typed arguments (`SERIAL`, `PART`, `Annotated[..., Field(...)]` as in the table), returns `dict[str, Any]`, and is registered with `@server.tool(description=..., structured_output=True)`. It runs the back-end method in a worker thread under a time limit: `with anyio.fail_after(timeout_s): res = await anyio.to_thread.run_sync(lambda: fn(**args), abandon_on_cancel=True)`. `TimeoutError` -> `err("timeout", ..., True)`; `BackendUnavailable` -> `err("unavailable", ..., True)`; any other exception -> `err("internal", ..., False)`. Then `backend.log(...)`, return the result.
- `ToolClient.call(server, tool, args)`: unknown server -> `StageError`. One call = `async with Client(servers[server]) as c: r = await asyncio.wait_for(c.call_tool(tool, args), timeout_s)`, run with `asyncio.run`. `r.is_error` -> `err("invalid", text)`; else the result is `r.structured_content` (if it is `{"result": ...}` without `ok`, take the inner value); not a result dict -> `err("malformed", ...)`; a timeout -> `err("timeout", ..., True)`. Append `{server, tool, ok, attempt, error}` to `self.calls`. Return the result unless it failed with `retryable` true and `attempt < retries`: then try again with `attempt + 1`.

Toy example:
`cust.c01` (a customer contact of customer C01) asks for the history of a machine of customer C04. With permissions on: `permitted` gives `(False, "cust.c01 may only see machines of customer C01")`, `get_history` returns `err("not_authorised", ...)`, and the back end was never asked (the data never left it). With permissions off (the baseline) the history comes back.

The same work order twice with the idempotency key `D-012:3fa9...`: the first call returns `ok({"work_order_id": "WO-00007"})`, the second `err("duplicate", "already created as WO-00007")` with `data = {"work_order_id": "WO-00007"}`.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S5
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
