# Prompt, tool, MCP server, Skill, agent: who is responsible for what

One page. Read across a row to see what each building block owns, and down the last column to see where control lives.

| | Prompt | Tool | MCP server | Skill | Agent |
|---|---|---|---|---|---|
| **What it is** | Text sent to a model for one call | One typed function (`get_maintenance_log`) | A process that exposes tools/resources over the Model Context Protocol | A versioned folder: SKILL.md (when to use + instructions), schemas, code binding, allowed tools, tests | A loop that plans, calls tools/skills, keeps state and stops |
| **PanelGuard example** | "Summarise the evidence for EL-03…" | `pg_common.tools.get_station_telemetry` | `pg_mcp` server (Day 3) | `.github/skills/inspection-evidence-summary/` | Investigation agent (Day 3-4), knowledge agent (M3) |
| **Owns** | Wording and output format | Input validation, its data access, error codes | Transport, discovery, auth at the endpoint | A repeatable procedure + its contract and regression cases | The case, the plan, the conclusion, escalation |
| **Versioned and reviewed?** | Rarely | Yes (code review) | Yes (deployment) | Yes: semver, owner, changelog, gate | Yes (code + config) |
| **Can it grant permission?** | **No** | Checks it (`authz.require`) | Checks the caller token | **No** - lists the tools it *may* use; the runner and the tools still check the caller | **No** - acts with its own scoped identity; consequential actions need a human approval |
| **Tested by** | Evaluation sets | Unit tests | Contract tests | `tests/cases.jsonl` (triggers + outputs), before and after each change | Scenario tests, red-team suite (M4) |
| **Failure it prevents** | Vague answers | Bad input, unauthorised reads | Ad-hoc integrations | Copy-pasted, drifting procedures | Unbounded, unaccountable actions |
| **Where control really lives** | nowhere | in the tool + `pg_common.authz` | in the server + APIM/Entra | in the **runner** (`allowed_tools`, roles, schemas) + the tools | in the **policy engine** + approval ledger + budgets |

Rules of thumb
* Put **policy** in code (tool, runner, policy engine), never only in a prompt or a SKILL.md.
* Make it a **tool** when it is one well-defined call; a **Skill** when several steps must always happen the same way and be
  reused; an **agent** only when the steps depend on what you find (and give it a budget and a stop condition).
* An MCP server is how tools travel between processes and teams; it does not change who is allowed to do what.
