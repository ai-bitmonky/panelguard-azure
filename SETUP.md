# Setup

Course participants: follow [PARTICIPANT_SETUP.md](PARTICIPANT_SETUP.md) on setup day. It has the step-by-step commands
for Windows PowerShell and macOS / Linux, the setup check (`python scripts/check_setup.py`) and the troubleshooting table.
This file is the reference for package files, the offline package folder and the settings.

## 1 Requirements

* Python 3.11, 3.12 or 3.13 (3.12 recommended). Clean installs were tested on all three on Linux; the exact versions are in `requirements/tested/`. Python 3.10 is too old for the Microsoft Agent Framework.
* Git and VS Code with the GitHub Copilot extension (for the Copilot parts of the labs).
* No internet access is needed after the packages are installed. No Azure subscription is needed for the labs.

## 2 Install (offline classroom)

```bash
python -m venv .venv
source .venv/bin/activate              # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt    # base packages + pytest, ruff, yamllint (dev.txt includes base.txt)
pip install -e . --no-deps             # makes `import pg_common` work from any folder
```

Then add what each day needs (each file includes `base.txt`; install the whole week at once with all four):

| Day | Install | Why |
|---|---|---|
| Day 1 (architecture, governance) | `pip install -r requirements/dev.txt` | `pg_common`, pydantic, Pillow (request validation lab) |
| Day 2 (industrial RAG) | `pip install -r requirements/dev.txt -r requirements/rag.txt` | PDF parsers, `pg_rag` |
| Day 3 (MCP, observability, workflow, approval) | `pip install -r requirements/dev.txt -r requirements/rag.txt -r requirements/agents.txt` | MCP SDK, Microsoft Agent Framework; the observability lab traces `pg_rag` |
| Day 4 (orchestration, skills, agent-to-agent, guardrails) | same as Day 3 | `jsonschema` for skills |
| Day 5 (vision, accuracy, serving, MLOps) | `pip install -r requirements/dev.txt -r requirements/vision.txt` | PyTorch, timm, ONNX Runtime, MLflow (large download: do it before class) |
| Whole week / trainer laptop | `pip install -r requirements/dev.txt -r requirements/rag.txt -r requirements/agents.txt -r requirements/vision.txt` | everything |

| File | Contents |
|---|---|
| `requirements/base.txt` | `pg_common`, the reference-world generator, Pillow, the HTTP stack (FastAPI, uvicorn, httpx), Azure adapters |
| `requirements/rag.txt` | Day 2 RAG labs and the knowledge API |
| `requirements/agents.txt` | Days 3-4 MCP and agent labs |
| `requirements/vision.txt` | Day 5 vision, ONNX and serving labs |
| `requirements/dev.txt` | pytest, pytest-asyncio, ruff, yamllint, httpx |

### Laptops without internet: the offline package folder

`scripts/offline_packages.py` makes an offline package folder for one operating system and one Python version.
It uses only the Python standard library.

Step 1. On a machine with internet and about 1 GB free disk, in the repository folder:

```bash
python scripts/offline_packages.py download --os windows --python 3.12              # or macos-arm, macos-intel, linux
python scripts/offline_packages.py download --os linux --python 3.12 --days 1-4     # leave out Day 5 (PyTorch)
```

The target can differ from the machine you run it on. The folder is `wheelhouse/<os>-py<version>/`.
`MANIFEST.txt` in that folder lists every file with its size and SHA-256, and the exact pip commands.

Step 2. Copy the folder to the laptop. Create and activate the virtual environment (see above).

Step 3. On the laptop: `python scripts/offline_packages.py install --from wheelhouse/windows-py3.12`.
This uses `--no-index`, so pip does not use the network. It skips `vision.txt` when the folder has no PyTorch.

Step 4. `python scripts/offline_packages.py check` prints the Python version and runs `tests/common`.

Measured sizes (3 December 2026, Python 3.12):

| Target | Days 1-4 | All days (with PyTorch) |
|---|---|---|
| Windows (`windows`) | 78 files, 114 MB | 115 files, 298 MB |
| macOS Apple silicon (`macos-arm`, macOS 14 or newer) | 76 files, 81 MB | 113 files, 284 MB |
| macOS Intel (`macos-intel`) | 76 files, 107 MB | not possible: PyTorch has no Intel Mac wheel newer than 2.2.2, the labs need 2.4 or newer |
| Linux (`linux`) | 76 files, 113 MB | not measured (see below) |

Tested here: the Linux Days 1-4 folder installed into a new Python 3.12 environment with no network, and `tests/common`
(79 passed) and the Day 1 M1 lab tests passed. Not tested: installing on Windows and macOS.
Linux with Day 5: the script takes the CPU-only PyTorch from `https://download.pytorch.org/whl/cpu`, because the PyPI
build pulls several GB of NVIDIA packages. That step was not run here, because this machine cannot reach that address.
Apple silicon Macs older than macOS 14: add `--macos-version 12.0`; you get PyTorch 2.11 instead of 2.15 (245 MB, also not tested on a Mac).

### Windows PowerShell

* The command is `python`, not `python3`. To pick a version: `py -3.12 -m venv .venv`.
* Activate the environment: `.venv\Scripts\Activate.ps1`
* If PowerShell blocks the activation script, run this first. It changes the policy only for this window:
  `Set-ExecutionPolicy -Scope Process RemoteSigned`
* Set an environment variable for one command: `$env:PG_LLM="stub"; python -m pytest tests/common -q`
  (the variable stays set until you close the window; `Remove-Item Env:PG_LLM` removes it).
* Paths use `\`: `python scripts\offline_packages.py install --from wheelhouse\windows-py3.12`

## 3 Build and check

```bash
make world          # or: python scripts/build_world.py      (deterministic; same files every time)
make test-common    # or: python -m pytest tests/common -q   (about 2 s)
make lint           # or: python -m ruff check src tests scripts
```

## 4 Settings (environment variables)

All settings have safe offline defaults. No setting holds a secret: Azure access is keyless (Entra ID).

| Variable | Default | Meaning |
|---|---|---|
| `PG_ENV` | `dev` | environment name; `dev` enables dev-only shortcuts such as the `X-PG-Principal` header |
| `PG_AUTH_MODE` | `dev-header` when `PG_ENV=dev`, else `easy-auth` | how the HTTP services identify the caller: `dev-header`, `easy-auth`, `service`, `none` ([identity-and-auth](docs/runbooks/identity-and-auth.md)) |
| `PG_RECORDED_RESULTS` | `<data dir>/recorded_results.jsonl` | inspection results the Day 3-4 workflow reads (Day 5 M4 can write its own file and point here) |
| `PG_DATA_DIR` | `<repo>/data/world` | reference world location |
| `PG_LLM` | `stub` | `stub` = offline deterministic model; `azure` = Azure OpenAI |
| `PG_KNOWLEDGE` | `auto` | `baseline` forces the TF-IDF baseline instead of `pg_rag` |
| `PG_STATE_DIR` | `.state` | simulated work orders (`work_orders.jsonl`) and issued approvals (`approvals.jsonl`) |
| `PG_AUDIT_PATH` | `.audit/audit.jsonl` | audit log (`:memory:` keeps it in memory) |
| `PG_TRACE_DIR` | `.traces` | JSONL span files |
| `PG_NOW` | from `ops.sqlite` meta (2026-11-30T06:00+05:30) | "now" inside the reference world |
| `AZURE_OPENAI_ENDPOINT` | - | e.g. `https://<resource>.openai.azure.com` |
| `AZURE_OPENAI_CHAT_DEPLOYMENT` | - | chat model deployment name |
| `AZURE_OPENAI_EMBED_DEPLOYMENT` | - | embedding deployment name |
| `AZURE_OPENAI_API_VERSION` | `2024-10-21` | API version |
| `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_INDEX` | - | Azure AI Search (RAG adapter) |
| `APPLICATIONINSIGHTS_CONNECTION_STRING` | - | Azure Monitor exporter (tracing `exporter="azure"`) |

To try the real model: `az login`, set `PG_LLM=azure` and the `AZURE_OPENAI_*` variables. Your Entra identity needs the
"Cognitive Services OpenAI User" role on the resource. No API key is used.

## 5 Using `pg_common` from your code

```python
from pg_common.world import principals
from pg_common import tools
from pg_common.knowledge import get_knowledge_assistant

asha = principals()["op.asha"]
print(tools.false_reject_summary(asha, "EL-03").data["comparison_last3_vs_before"])
print(get_knowledge_assistant().ask("What is the crack length limit?", asha, revision="C").text)
```

## 6 If it breaks

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: pg_common` | run `pip install -e . --no-deps` in the repo root, or run pytest from the repo root |
| `ops.sqlite not found` | `make world` |
| Tests write files in your folder | expected: `.audit/`, `.traces/`, `.state/` are local runtime folders; delete them any time |

## 7 Optional: Azure and developer tooling

* **Dev container**: open the folder in VS Code → "Reopen in Container" (`.devcontainer/devcontainer.json`: Python 3.12,
  Azure CLI with Bicep, azd, GitHub CLI; runs `pip install -r requirements/dev.txt`). The images and features come from
  `mcr.microsoft.com` and `ghcr.io`: mirror them if your network blocks those registries.
* **VS Code**: install the recommended extensions (`.vscode/extensions.json`). Copilot reads `.github/copilot-instructions.md`,
  `.github/instructions/`, `.github/prompts/` and `.github/agents/` automatically.
* **Check the infrastructure code** (no Azure account needed):
  ```bash
  az bicep install                     # or download the Bicep CLI
  az bicep build --file infra/main.bicep && az bicep lint --file infra/main.bicep
  python -m pytest tests/infra -q      # bicep/kustomize/kubeconform/actionlint/hadolint tests run only if those tools are on PATH
  ```
* **Deploy to a dev subscription**: `azd up` (see `docs/runbooks/deploy-azure.md`). Use the pre-flight checklist first.
