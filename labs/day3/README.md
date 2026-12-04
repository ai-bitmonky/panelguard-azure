# Day 3 - MCP, observability and the bounded investigation workflow

Theme: connect private tools through MCP, trace every request, then build a bounded investigation workflow
(use case 4) with tool reliability and human approval. All tools are read-only or propose-only. Work orders are
simulated, and only a maintenance planner's approval of the exact proposal can execute one.

| Module | Folder | You fill in | Lab output |
|---|---|---|---|
| M1 MCP and secure integration contracts | `m1_mcp_tools/` | maintenance-log tool wrapper, response validation | tool contract (`tool_contract.md`), working client example, access/error tests |
| M2 RAG observability and production regression | `m2_observability/` | the `rag.retrieve` span | trace samples, dashboard, regression evidence |
| M3 From RAG to controlled agents | `m3_bounded_workflow/` | routing condition, budget check | bounded workflow, state definition, state/decision trace |
| M4 Tool reliability and human approval | `m4_reliability_approval/` | bounded retry, approval hash check | failure-handling tests, approval gate, completed investigation |

Also here: `day3_assignment.md` (Day 3 assignment and review).

Everything runs offline: no API key, no Azure subscription. Run all Day 3 tests and the agent unit tests (about 10 s):

```
python -m pytest tests/agents labs/day3 -q
```

Each lab's tests run against `solution/` by default. Point them at your work with `PG_LAB_TARGET=starter`.
Windows PowerShell: `$env:PG_LAB_TARGET="starter"`, then the same `python -m pytest ...` command
(`Remove-Item Env:PG_LAB_TARGET` switches back to the solution).

The command-line tools used in the four modules (run from the repository root):

```
python -m pg_mcp                                          # MCP server over stdio (what .vscode/mcp.json starts)
python -m pg_mcp.client                                   # starts the server, lists the 6 tools, calls one tool
python -m pg_mcp.client --as svc.inference --no-list      # a denied call: not_authorised
python -m pg_agents.observability.demo                    # three traces: correct, retrieval miss, tool timeout
python -m pg_agents.observability.trace_report            # report + .traces/report/dashboard.html
python -m pg_agents.observability.regression --base baseline-k4 --candidate k2-nofilter
python -m pg_agents.workflow list                         # the fixed scenarios
python -m pg_agents.workflow run el03_false_rejects --engine plain
python -m pg_agents.workflow run el03_false_rejects --approve-as mp.vikram
python -m pg_agents.workflow run el03_false_rejects --approve-as mp.vikram --reject --case-id CASE-reject-1
```

`--engine` is `maf` (Microsoft Agent Framework graph, the default), `plain` (the deterministic sequence) or `agent`.
`--reject` needs `--approve-as`: the person who rejects is recorded.

Where the files go (relative to the folder you run from):

| What | Where | Change it with |
|---|---|---|
| Traces (JSONL spans) | `.traces/*.jsonl`, report in `.traces/report/` | `PG_TRACE_DIR` |
| Audit log | `.audit/audit.jsonl` | `PG_AUDIT_PATH` |
| Checkpoints, approvals, simulated work orders | `.state/checkpoints/`, `.state/maf_checkpoints/` (MAF engine), `.state/approvals.jsonl`, `.state/work_orders.jsonl` | `PG_STATE_DIR` |

Read the last audit events:

```
python -c "from pg_common import audit; [print(e.actor_id, e.action, e.decision, e.reason[:60]) for e in audit.get_audit_log().events()[-8:]]"
```

People you can act as: `op.asha` (operator), `qe.rahul` (quality engineer), `ml.neha` (ML engineer), `mp.vikram`
(maintenance planner, the only one who may approve a work order), `aud.meera` (auditor), `agent.investigator` (the
workflow's agent identity: read + propose only), `svc.inference` (service identity, no maintenance access).

Copilot and MCP: `.vscode/mcp.json` starts `python -m pg_mcp` as server `panelguard-tools`. If the Copilot policy does
not allow local MCP servers, use `python -m pg_mcp.client` in a terminal; the lab goal (contract, identity, denial,
audit) is the same. See `m1_mcp_tools/README.md`, step 5 and step 6.
