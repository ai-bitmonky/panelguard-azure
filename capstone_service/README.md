# Capstone: First-Time Fix - a service assistant for connected compressors

A machine at a customer site raises an alarm. Your service assistant reads the live readings, finds the right
documents for this exact machine, checks the service history and the parts, proposes an action, and, after a
supervisor approves, creates exactly one work order. Your group builds the whole pipeline in 8 stages, measures it
on development tickets, improves it one change at a time, and runs the sealed final tickets once.

Everything is invented: the maker Halden Air, the H-series compressors, the customers and the people. Everything
runs on a CPU laptop, offline, without a cloud account.

| Path | What it is |
|---|---|
| `world/` | the invented world: documents (`docs/`, also as HTML in `docs_rendered/`), live systems (`systems/service.db`), tickets (`tickets/`) |
| `worldgen/` | the generator of the world (`python -m capstone_service.worldgen --check` proves the world is unchanged) |
| `given.py` | parts you use and do not write: the embedding model, the re-ranking model, the reading model, the back ends, the test harness |
| `build/stages/` | one page per stage: contract, toy example, spec, walkthrough, hints, likely errors, Copilot prompt |
| `build/pipeline/` | **your code**: one file per stage, with the names and docstrings; you fill in the bodies |
| `build/checks/` | the acceptance check of every stage |
| `build/check_setup.py` | is the laptop ready |
| `build/explore.py` | look at the documents and the tickets |
| `build/status.py` | which stages pass; `--explain` says which contract item fails and where to read |
| `build/compare.py` | one change at a time: which tickets a change fixed and which it broke |
| `build/crosscheck.py` | do two groups' pipelines agree |
| `build/results_page.py` | fills your results page through your S8 |
| `templates/` | PLAN_TEMPLATE.md, EXPERIMENT_LOG_TEMPLATE.csv, RESULTS_TEMPLATE.md |
| `roadmap/` | the roadmap: `CAPSTONE2_ROADMAP.md` and `.pdf` (start here) |
| `results/` | your plan, experiment log, failure lists, final result and results page |
| `requirements.txt` | the Python packages (pinned) |

The roadmap is `capstone_service/roadmap/CAPSTONE2_ROADMAP.md` (also as PDF, same folder). It has the case, the
ideas, the setup, the steps, every stage in full, the experiments, the decision rules, the final test and the FAQ.
Pointers in this package say "the roadmap, section N". Start there.

## 1. Setup

You need Python 3.10 to 3.13 and about 300 MB of free disk space. Open a terminal **in the repository root** (the
folder that contains `capstone_service/`). In VS Code: Terminal > New Terminal.

**Windows (PowerShell)**
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r capstone_service/requirements.txt
```
If PowerShell refuses to run `Activate.ps1`, run once `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then
activate again.

**macOS / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r capstone_service/requirements.txt
```

Behind a company proxy, set it before `pip install` (PowerShell: `$env:HTTPS_PROXY = "http://proxy:8080"`;
macOS/Linux: `export HTTPS_PROXY=http://proxy:8080`; use the address your browser uses). After the install
nothing needs the network.

Check the laptop (writes nothing):
```bash
python -m capstone_service.build.check_setup
```

## 2. Build your pipeline

```bash
python -m capstone_service.build.status                     # which stages pass; what is next
python -m capstone_service.build.checks.check_s01           # check one stage
python -m capstone_service.build.status --explain --stage S1
```
The commands are the same in PowerShell and bash. Build S1 to S8 in order: S1 Ingest and chunk, S2 Index, S3
Retrieve, S4 Grounded answer, S5 MCP servers and client, S6 LangGraph workflow, S7 Evaluation runner, S8 Final
test and report. X1 Observability, X2 Skill and X3 Agent to agent are optional. A stage is done when its check
passes; the checks compare your results with the expected ones, so a pipeline whose checks pass gives the same
numbers as every other correct pipeline.

## 3. Use your pipeline

```bash
# look at the world
python -m capstone_service.build.explore
python -m capstone_service.build.explore --ticket D-001
# the baseline: no options
python -m capstone_service.build.pipeline.s07_evaluate --name baseline
# one experiment = ONE option changed, a new --name
python -m capstone_service.build.pipeline.s07_evaluate --name chunking_structure --chunking structure
# what did that change fix and break?
python -m capstone_service.build.compare runs/baseline runs/chunking_structure
# do two laptops (or two groups) agree? (same settings)
python -m capstone_service.build.crosscheck runs/baseline path/to/other/baseline/result.json
# once, after your group chose its recipe: the sealed final tickets
python -m capstone_service.build.pipeline.s08_final --from runs/<recipe> --i-understand-this-runs-once
# your results page, filled through your S8
python -m capstone_service.build.results_page --runs runs/baseline runs/chunking_structure runs/FINAL --out capstone_service/results/results.md
```

Runner options (one per lever; the first value is the baseline):

| Option | Values | What it changes | Roadmap |
|---|---|---|---|
| `--chunking` | `fixed`, `structure` | S1: fixed windows of 300 words, or chunks that follow the sections | 7.2.1 |
| `--retrieval` | `vector`, `keyword`, `hybrid` | S3: vector search, keyword (BM25) search, or both fused | 7.2.2 |
| `--filter` | `off`, `machine` | S3: only chunks that can apply to the machine | 7.2.3 |
| `--rerank` | `off`, `on` | S3: re-rank the candidates | 7.2.4 |
| `--retries` | `0`, `1`, `2`, ... | S5 client: tries again after a retryable error | 7.3.1 |
| `--parts` | `document`, `live` | S6: part numbers from the documents, or from the live parts system | 7.3.2 |
| `--permissions` | `off`, `on` | S5: permission check per tool, approval check on the work-order server | 7.3.3 |
| `--idempotency` | `off`, `on` | S5: the same key never writes a second work order | 7.3.4 |
| `--loop` | `off`, `on` | S6: search again when evidence is missing (at most 2 rounds) | 7.4.1 |
| `--approval` | `any`, `bound` | S6: only a supervisor's approval of exactly this proposal counts | 7.4.2 |
| `--checkpoint` | `memory`, `sqlite` | S6: the case file survives a stopped process | 7.4.3 |
| `--route` | `off`, `on` | S6: stop above the trip limit; escalate when the readings fit no single cause | 7.4.4 |
| `--guard` | `off`, `on` | S4: outside text marked as data; output check | 7.5.2 |
| `--revision` | `any`, `current` | S4: no withdrawn documents, no older revisions | 7.5.3 |
| `--abstain` | `off`, `on` | S6: abstain when the evidence does not carry the answer | 7.5.4 |
| `--top-k`, `--budget`, `--seed` | `6`, `5000`, `0` | chunks per search, token budget of the packet, seed of the interval | 7.2, 7.1 |

Every run writes `runs/<name>/` (`result.json`, `tickets.csv`, `workorders.jsonl`, `audit.jsonl`) and one row in
`runs/experiments.csv`. `runs/` is not committed; publish through your results page.

### How long it takes (measured on a 2-core laptop CPU)

| Command | Time |
|---|---|
| `check_setup` | 2 s |
| `explore` (overview or one ticket) | under 1 s |
| one stage check (S1 to S4, X1 to X3) | under 2 s |
| `check_s05` / `check_s06` / `check_s07` / `check_s08` | 3 s / 5 s / 6 s / 5 s |
| `status` (all checks of a finished pipeline) | 12 s |
| a run of the 64 development tickets: first run of a chunking method (builds the index) | 8 s |
| a run from the cached index, baseline / all options on | 6 s / 10 s |
| the final test (40 sealed tickets) | 7 s |
| `x1_observe --tickets 10` / `x3_agents` (64 tickets) | 4 s / 11 s |
| the test suite `tests/capstone_service` | 4 s |

The index of each chunking method is built once and cached in `runs/cache/`.

## 4. VS Code and GitHub Copilot Chat

`.vscode/mcp.json` (repository root) starts your four MCP servers for Copilot Chat in agent mode: `halden-registry`,
`halden-telemetry`, `halden-parts`, `halden-workorders`. VS Code asks which user the servers act for. Start VS
Code from the terminal where the virtual environment is active (`code .`), so `python` is the right one. Steps and
troubleshooting: the roadmap, section 2.4.

## 5. Azure OpenAI mode (optional)

The default offline models are fully repeatable; all numbers in the roadmap refer to them. To try Azure OpenAI:
`pip install openai azure-identity`, then set `CAPSTONE_MODEL=azure`, `AZURE_OPENAI_ENDPOINT`,
`AZURE_OPENAI_CHAT_DEPLOYMENT`, `AZURE_OPENAI_EMBED_DEPLOYMENT` and either `AZURE_OPENAI_API_KEY` or sign in with
`az login`. The interfaces stay the same. Cost and setup: the roadmap, section 2.5.
