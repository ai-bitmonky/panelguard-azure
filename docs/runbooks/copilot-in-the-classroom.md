# Using GitHub Copilot in the classroom

The curriculum asks for one habit in every non-agentic module: **generate a small snippet → explain it → review it → run it →
inspect the result → participants repeat**. This repository is set up so Copilot follows the same rules as the trainer.

## What is already configured

| File | Effect |
|---|---|
| `.github/copilot-instructions.md` | repo-wide rules: contracts in `pg_common.schemas`, fail-safe lanes, authorisation in code, keyless Azure, offline-first, tests first, and the **"Before you run this"** list after every generated snippet |
| `.github/instructions/*.instructions.md` | path-specific rules (`applyTo`): Python, Bicep, tests, workflows, labs |
| `.github/prompts/*.prompt.md` | reusable prompts: `/review-before-run`, `/explain-snippet`, `/write-tests`, `/adr`, `/threat-model`, plus one per lab (`/d1-m1-…`) |
| `.github/agents/reviewer.agent.md`, `infra.agent.md` | custom agents: a read-only reviewer and an infrastructure specialist |
| `.github/skills/` | agent Skills used in Day 4 |
| `.vscode/mcp.json` | the local PanelGuard MCP server (stdio) for Day 3 |
| `.github/workflows/copilot-setup-steps.yml` | toolchain for the Copilot cloud agent (optional) |

**The MCP server's interpreter.** `.vscode/mcp.json` starts the server with `"command": "python"`, which VS Code resolves on
its own PATH, not necessarily the project's `.venv`. Before Day 3, on each participant laptop either start VS Code from a
terminal with the virtual environment active (`source .venv/bin/activate` on macOS/Linux, `.venv\Scripts\Activate.ps1`
on Windows, then `code .`), or set `"command"` to the venv interpreter: `${workspaceFolder}/.venv/bin/python`
(macOS/Linux) or `${workspaceFolder}\\.venv\\Scripts\\python.exe` (Windows; the file is JSON, so no comments and
doubled backslashes). On Windows a `python` that opens the Microsoft Store is the App Execution Alias: use the full path.
Check with `python -c "import mcp, pg_common; print('ok')"` in the VS Code terminal and **MCP: List Servers → Show
Output**. Details: `labs/day3/m1_mcp_tools/README.md`, step 5.

## The loop, per module (non-agentic modules)

1. **Generate small.** Trainer opens the lab's starter file, types the lab prompt (`/dN-mK-…` in Copilot Chat) or a one-line
   request. Ask for one function, not a file.
2. **Explain.** `/explain-snippet` on the result: inputs, outputs, assumptions, what happens on failure.
3. **Review before run.** `/review-before-run` (or ask the `reviewer` agent). Walk the five headings out loud:
   **logic** (can an error become PASS?), **file access**, **network calls**, **dependencies**, **permissions**.
   Fix what it finds — by hand or with a follow-up prompt — before running anything.
4. **Run** the lab test: `python -m pytest labs/dayN/mK_<name> -q` (`PG_LAB_TARGET=starter` for the participant's copy).
5. **Inspect** the output, the audit record and the trace (`.traces/`), not only "tests passed".
6. **Participants repeat** with their own variation (the lab's "One justified change").

Agentic modules (Day 3–4) use agent mode with the MCP server, but the same review step applies to every proposed edit and
every tool call that Copilot asks to run: read the command before you allow it.

## Enterprise policy items to confirm with the client's IT team (pre-flight §10)

| Policy | Why it matters for the course | If it is off |
|---|---|---|
| Copilot plan and seats (Business / Enterprise) for 18 people | everyone needs Chat | pair participants |
| Agent mode enabled in VS Code | Day 3–4 demonstrations | use Chat (ask/edit) + run commands yourself |
| MCP servers in Copilot: allowed? allow-list / registry only? local **stdio** servers allowed? | Day 3 M1 uses `python -m pg_mcp` from `.vscode/mcp.json` | run the MCP lab from the terminal client: `python -m pg_mcp.client …` (see `labs/day3/m1_mcp_tools`) |
| Prompt files, custom instructions, custom agents allowed | the `/…` prompts and the reviewer agent | paste the prompt text from `.github/prompts/` into Chat |
| Which models are enabled for Chat | quality and speed of answers | no file pins a model; use the default |
| Content exclusions | Copilot must not read excluded paths | make sure `labs/` and `src/` are not excluded |
| Public-code matching filter (block suggestions matching public code) | licence hygiene | keep it on; it may hide some suggestions |
| Copilot cloud agent allowed | optional demo of an issue → PR flow | skip the demo |

## Fallback if agent mode or MCP is disabled

* Chat and inline suggestions are enough for Days 1, 2 and 5: every lab is designed as "generate a small snippet, review, run".
* Day 3 MCP: run `python -m pg_mcp.client` in a terminal (it starts `python -m pg_mcp` itself); show the tool list,
  a successful call, a denied call (`python -m pg_mcp.client --as svc.inference --no-list`) and the audit record. The learning goal (contract, identity, denial, audit) is unchanged.
* Day 4 Skills and agents: run the workflow from the command line (`labs/day4/…` READMEs) and use Chat to explain and review
  the code that runs.
