# Participant setup guide

This is the one guide you follow on setup day. It covers a Windows laptop and a macOS or Linux laptop.
Do the sections in order: A, B, C, D, E. Sections F and G explain how to work in the labs.
Section H is optional (Azure). Section I lists known problems and their fixes.

Every lab runs offline on your laptop. You do not need an Azure subscription or an API key for any lab.

Conventions in this guide:

* **PowerShell** means Windows PowerShell or PowerShell 7 on Windows.
* **macOS / Linux** means Terminal (zsh or bash).
* Run every command from the repository folder, unless the step says something else.
* **Expected result** tells you what you should see when the step worked.

Other documents: [README.md](README.md) (what the repository is), [SETUP.md](SETUP.md) (package details, offline
package folder, settings), [docs/runbooks/copilot-in-the-classroom.md](docs/runbooks/copilot-in-the-classroom.md)
(Copilot rules). The trainer's checklist is in [docs/runbooks/setup-day-checklist.md](docs/runbooks/setup-day-checklist.md).

## Contents

* [A. What you need](#a-what-you-need)
* [B. Get the code](#b-get-the-code)
* [C. Create the Python environment](#c-create-the-python-environment)
* [D. Open the repository in VS Code](#d-open-the-repository-in-vs-code)
* [E. Verify the setup with one command](#e-verify-the-setup-with-one-command)
* [F. Run a lab](#f-run-a-lab)
* [G. Use GitHub Copilot in the labs](#g-use-github-copilot-in-the-labs)
* [H. Optional: deploy to Azure](#h-optional-deploy-to-azure)
* [I. Troubleshooting](#i-troubleshooting)

---

## A. What you need

### A.1 Accounts

| Account | Required? | What it is for |
|---|---|---|
| GitHub account with a GitHub Copilot licence | Required | Clone or fork the repository; Copilot Chat in VS Code |
| Azure subscription | Optional | Only for section H (deployment) and for labs with a real model (`PG_LLM=azure`) |

### A.2 Software and versions

| Software | Version | Required? |
|---|---|---|
| Git | 2.40 or newer | Required |
| Python | 3.11, 3.12 or 3.13. **Use 3.12.** Python 3.10 and 3.14 are not supported. | Required |
| Visual Studio Code | current release | Required |
| VS Code extension: Python (`ms-python.python`) | current | Required |
| VS Code extension: Pylance (`ms-python.vscode-pylance`) | current | Required |
| VS Code extension: GitHub Copilot (`github.copilot`) | current | Required |
| VS Code extension: GitHub Copilot Chat (`github.copilot-chat`) | current | Required |
| VS Code extension: Bicep (`ms-azuretools.vscode-bicep`) | current | Azure path only |
| Azure CLI (`az`) with Bicep, Azure Developer CLI (`azd`) | current | Azure path only |

The repository also recommends more extensions (Ruff, YAML, Mermaid preview and others) in `.vscode/extensions.json`.
VS Code offers them when you open the folder. They are useful but not required.

Install the required software. Use the company software portal if you have one. Otherwise:

PowerShell (with `winget`):

```powershell
winget install --id Git.Git -e
winget install --id Python.Python.3.12 -e
winget install --id Microsoft.VisualStudioCode -e
```

macOS (with Homebrew; or use the installers from git-scm.com, python.org and code.visualstudio.com):

```bash
brew install git python@3.12
brew install --cask visual-studio-code
```

Linux (Debian or Ubuntu): `sudo apt install git python3.12 python3.12-venv`. Install VS Code from code.visualstudio.com.

Install the four required extensions from a terminal (close and reopen the terminal after you install VS Code):

```text
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension github.copilot
code --install-extension github.copilot-chat
```

Expected result: `git --version` prints 2.40 or newer. `py -3.12 --version` (PowerShell) or `python3.12 --version`
(macOS / Linux) prints `Python 3.12.x`. `code --list-extensions` lists the four extensions.

### A.3 Disk, memory and network

* Disk: keep at least 3 GB free. The Days 1-4 environment used about 0.4 GB on Linux. Day 5 adds PyTorch.
  The Day 5 size was not measured on Windows or macOS, so 3 GB is a safety margin.
* Memory: 8 GB RAM is enough for every lab. The Day 5 training lab runs on the CPU.
* Network: the laptop needs internet access only during setup (sections B and C) and for Copilot.
  The labs themselves use no network.

These hosts must be reachable over HTTPS (port 443) from the laptop:

| Purpose | Hosts |
|---|---|
| Code (clone, fork, pull) | `github.com`, `api.github.com`, `codeload.github.com`, `*.githubusercontent.com` |
| Python packages | `pypi.org`, `files.pythonhosted.org` |
| PyTorch CPU build (Linux only, Day 5) | `download.pytorch.org` |
| GitHub Copilot | `github.com`, `api.github.com`, `*.githubcopilot.com`, `copilot-proxy.githubusercontent.com`, `origin-tracker.githubusercontent.com`, `collector.github.com`, `copilot-telemetry.githubusercontent.com`, `default.exp-tas.com` |
| VS Code and its extensions | `update.code.visualstudio.com`, `marketplace.visualstudio.com`, `*.gallery.vsassets.io`, `*.gallerycdn.vsassets.io` |
| Azure path only | `login.microsoftonline.com`, `management.azure.com`, `*.openai.azure.com`, `*.services.ai.azure.com` |

The Copilot host list comes from GitHub's "Copilot allowlist reference" page. Your IT team may use the current
version of that page.

If PyPI is blocked on your network, use the offline route in section C.4.

### A.4 Corporate network: proxy and SSL inspection

Ask IT for two values: the proxy address (for example `http://proxy.example.com:8080`) and, if the company inspects
SSL traffic, the company root certificate as a `.pem` file. Then set them for each tool.

**pip** (Python packages):

```text
python -m pip config set global.proxy http://proxy.example.com:8080
python -m pip config set global.cert C:\certs\company-root.pem        (Windows path)
python -m pip config set global.cert /Users/<you>/certs/company-root.pem   (macOS path)
```

**git**:

```text
git config --global http.proxy http://proxy.example.com:8080
git config --global http.sslBackend schannel                       (Windows: git uses the Windows certificate store)
git config --global http.sslCAInfo /Users/<you>/certs/company-root.pem   (macOS / Linux)
```

**Environment variables** for other tools (Azure CLI, `httpx`, `openai`). PowerShell, for the current window:

```powershell
$env:HTTPS_PROXY = "http://proxy.example.com:8080"
$env:REQUESTS_CA_BUNDLE = "C:\certs\company-root.pem"
$env:SSL_CERT_FILE = "C:\certs\company-root.pem"
```

macOS / Linux (add the lines to `~/.zshrc` or `~/.bashrc` to keep them):

```bash
export HTTPS_PROXY=http://proxy.example.com:8080
export REQUESTS_CA_BUNDLE=$HOME/certs/company-root.pem
export SSL_CERT_FILE=$HOME/certs/company-root.pem
```

**VS Code**: VS Code uses the system proxy settings by default. If Copilot cannot connect, open
**File > Preferences > Settings**, search for `http.proxy`, and enter the proxy address. Do not set
`http.proxyStrictSSL` to `false`. Install the company root certificate in the system certificate store instead
(IT does this on managed laptops).

Expected result: `python -m pip download --no-deps -d "$HOME/pipcheck" six` downloads one file without an SSL error.
`git ls-remote https://github.com/ai-bitmonky/panelguard-azure` prints a list of commit ids.

---

## B. Get the code

Choose one of two ways. Fork if you want to push your own work to GitHub. Clone directly if you only work locally.

Keep the path short on Windows, for example `C:\src\panelguard-azure`, because some Windows laptops limit paths to
260 characters (see section I).

### B.1 Fork, then clone your fork

Step 1. Open https://github.com/ai-bitmonky/panelguard-azure and select **Fork**. Keep the default name.

Step 2. Clone your fork. Replace `<your-github-name>` with your GitHub user name.

PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\src | Out-Null
cd C:\src
git clone https://github.com/<your-github-name>/panelguard-azure.git
cd panelguard-azure
git remote add upstream https://github.com/ai-bitmonky/panelguard-azure.git
```

macOS / Linux:

```bash
mkdir -p ~/src && cd ~/src
git clone https://github.com/<your-github-name>/panelguard-azure.git
cd panelguard-azure
git remote add upstream https://github.com/ai-bitmonky/panelguard-azure.git
```

Expected result: `git remote -v` shows `origin` (your fork) and `upstream` (the course repository).

### B.2 Clone the course repository directly

PowerShell:

```powershell
New-Item -ItemType Directory -Force C:\src | Out-Null
cd C:\src
git clone https://github.com/ai-bitmonky/panelguard-azure.git
cd panelguard-azure
```

macOS / Linux:

```bash
mkdir -p ~/src && cd ~/src
git clone https://github.com/ai-bitmonky/panelguard-azure.git
cd panelguard-azure
```

Expected result: the folder contains `README.md`, `PARTICIPANT_SETUP.md`, `labs/` and `src/`.

### B.3 Keep your work on a branch

Work on your own branch. Then a course update does not overwrite your lab work. The commands are the same in
PowerShell and in macOS / Linux:

```text
git switch -c my-work
```

Save your work from time to time:

```text
git add -A
git commit -m "Day 1 M1: my starter"
git push -u origin my-work        (fork only)
```

### B.4 Get updates from the course repository

The trainer may correct files during the week. The commands are the same in PowerShell and in macOS / Linux.
The course branch is `main`.

Fork (B.1):

```text
git switch main
git fetch upstream
git merge upstream/main
git push origin main
git switch my-work
git merge main
```

Direct clone (B.2):

```text
git switch main
git pull
git switch my-work
git merge main
```

Commit your work first (B.3). If git reports a merge conflict in a starter file, keep your version of that file
and ask the trainer.

Expected result: `git log --oneline -1 main` shows the latest commit of the course repository.

---

## C. Create the Python environment

A virtual environment ("venv") is a private Python folder for this repository. The packages go into `.venv/` inside
the repository folder. `.venv/` is never committed.

### C.1 Create and activate the virtual environment

PowerShell:

```powershell
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If PowerShell says "running scripts is disabled on this system", run this line first. It changes the policy for this
window only: `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`.

macOS / Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
```

Expected result: the prompt starts with `(.venv)`. `python --version` prints `Python 3.12.x`.

Activate the environment again in every new terminal window (the second line above). VS Code does it for you in its
own terminal (section D).

### C.2 Install the packages for each course day

Each day adds packages. You can install everything on setup day (recommended), or only what the next day needs.
Every command ends with the same second line, which makes `import pg_common` work from any folder.

| Day | Install command (PowerShell and macOS / Linux) |
|---|---|
| Day 1 | `python -m pip install -r requirements/dev.txt` |
| Day 2 | `python -m pip install -r requirements/dev.txt -r requirements/rag.txt` |
| Days 3 and 4 | `python -m pip install -r requirements/dev.txt -r requirements/rag.txt -r requirements/agents.txt` |
| Day 5 | `python -m pip install -r requirements/dev.txt -r requirements/vision.txt` |
| Whole week (recommended) | `python -m pip install -r requirements/dev.txt -r requirements/rag.txt -r requirements/agents.txt -r requirements/vision.txt` |

Then, once:

```text
python -m pip install -e . --no-deps
```

Day 5 on Linux: PyPI's PyTorch for Linux includes large NVIDIA packages. Install the CPU build first, then the
Day 5 line: `python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu`.
On Windows and macOS, the PyPI build is already the right one.

Expected result: the last line of each install says `Successfully installed ...` (or `Requirement already satisfied`).
`python -m pip check` prints `No broken requirements found.`

### C.3 Reproduce the tested versions (optional)

The requirement files give version ranges. `requirements/tested/` holds the exact versions of a tested install.
Use one as a constraints file if a newer package breaks something:

```text
python -m pip install -r requirements/dev.txt -r requirements/rag.txt -r requirements/agents.txt -c requirements/tested/py312-days1to4.txt
```

### C.4 Offline route: PyPI is blocked

`scripts/offline_packages.py` builds a folder of package files ("wheelhouse") on a machine that has internet.
You copy the folder to the laptop and install from it without network. Full details are in
[SETUP.md](SETUP.md), section "Laptops without internet".

Step 1. On a machine with internet (any operating system), in the repository folder:

```text
python scripts/offline_packages.py download --os windows --python 3.12
python scripts/offline_packages.py download --os macos-arm --python 3.12
```

The `--os` values are `windows`, `macos-arm` (Apple silicon), `macos-intel` and `linux`. Add `--days 1-4` to leave out
PyTorch. The folder is `wheelhouse/<os>-py3.12/`.

Step 2. Copy the folder to the laptop, into the repository folder. Create and activate the venv (C.1).

Step 3. Install. PowerShell:

```powershell
python scripts\offline_packages.py install --from wheelhouse\windows-py3.12
python scripts\offline_packages.py check
```

macOS / Linux:

```bash
python scripts/offline_packages.py install --from wheelhouse/macos-arm-py3.12
python scripts/offline_packages.py check
```

Expected result: `check` prints `Supported version (3.11 to 3.13): yes` and the tests in `tests/common` pass.

Measured sizes (Python 3.12): Windows 298 MB with PyTorch (114 MB for Days 1-4). macOS Apple silicon 284 MB (81 MB).
Only the Linux offline install was tested. The Windows and macOS downloads were tested, but not the install on those
systems.

### C.5 Intel Mac: Day 5 is not possible on the laptop

PyTorch has no Intel Mac package newer than 2.2.2. The Day 5 labs need 2.4 or newer. On an Intel Mac, install Days 1-4
only. For Day 5, work with a partner who has a Windows laptop or an Apple silicon Mac. A second option is the dev
container (`.devcontainer/devcontainer.json`, Linux) in Docker Desktop or GitHub Codespaces. The dev container on an
Intel Mac has not been tested for Day 5.

---

## D. Open the repository in VS Code

### D.1 Open the folder and select the interpreter

PowerShell (with the venv active):

```powershell
code .
```

macOS / Linux (with the venv active):

```bash
code .
```

If `code` is not found: open VS Code, then **File > Open Folder** and choose the repository folder.

Step 1. Press `Ctrl+Shift+P` (macOS: `Cmd+Shift+P`) and run **Python: Select Interpreter**.

Step 2. Choose the interpreter in `.venv`:

* Windows: `.venv\Scripts\python.exe`
* macOS / Linux: `.venv/bin/python`

The workspace settings point to `.venv/bin/python`. On Windows that path does not exist, so select the interpreter
once. VS Code remembers the choice for this folder.

Step 3. Open a new terminal in VS Code (**Terminal > New Terminal**).

Expected result: the status bar shows `3.12.x ('.venv': venv)`. The new terminal prompt starts with `(.venv)`.

### D.2 Workspace settings in the repository

The repository contains these settings. You do not need to change them.

| File | What it does |
|---|---|
| `.vscode/settings.json` | Interpreter path `.venv`; activates the venv in new terminals; pytest enabled; test discovery in `labs` and `tests`; `src` added for Pylance; Copilot instruction files and prompt files turned on |
| `.vscode/extensions.json` | Recommended extensions. VS Code shows them under **Extensions > Recommended** |
| `.vscode/mcp.json` | The local PanelGuard MCP server for Day 3 (see section G) |

Open the **Testing** view (flask icon). VS Code finds the tests in `labs/` and `tests/`. Tests for a day whose packages
are not installed show an import error. That is expected until you install that day's packages.

### D.3 Sign in to GitHub Copilot

Step 1. Select the **Accounts** icon (bottom left) and choose **Sign in with GitHub to use GitHub Copilot**.

Step 2. Sign in with the GitHub account that has the Copilot licence. Use the browser window that opens.

Step 3. Open Copilot Chat: `Ctrl+Alt+I` (macOS: `Ctrl+Cmd+I`), or select the chat icon in the title bar.

Step 4. Type this question and press Enter:

```text
What does the function validate_request in labs/day1/m1_problem_framing/solution/validate_request.py check? Answer in three bullet points.
```

Expected result: Copilot answers with three points about request validation. If Chat says that Copilot is disabled
by your organisation, see section I.

---

## E. Verify the setup with one command

`scripts/check_setup.py` checks the whole setup and prints one line per item: PASS, FAIL, WARN or SKIP.
It ends with exit code 0 only when every required item passed.

PowerShell and macOS / Linux (venv active):

```text
python scripts/check_setup.py
```

What it checks:

| Item | Required? | What it checks |
|---|---|---|
| Python version | Required | 3.11, 3.12 or 3.13 |
| Virtual environment | Warning only | a venv is active |
| Git | Required | `git` is on PATH |
| PanelGuard package | Required | `pg_common` can be imported (`pip install -e . --no-deps` was done) |
| Reference data | Required | the files in `data/world/` exist |
| Day N packages | Required | every package in that day's requirement files is installed, in the right version range |
| Day N imports | Required | the main packages of the day load (this finds broken PyTorch installs) |
| Day N smoke test | Required | one short lab test of that day passes (a few seconds each) |
| Ports 8080, 8081, 8765 | Warning only | no other program uses the ports of the lab servers |
| Windows long paths | Warning only | long paths are enabled, or the repository folder is short |
| VS Code `code` command | Warning only | `code` is on PATH |

Options:

| Option | Effect |
|---|---|
| `--day 1` | check only what Day 1 needs. Also `--day 1-4` or `--day all` (the default) |
| `--no-smoke` | skip the import checks and the lab tests (faster) |
| `--network` | also check that GitHub, PyPI and Copilot hosts can be reached |
| `--azure` | also check `az`, Bicep, `azd` and the Azure sign-in (section H) |

Example output (shortened):

```text
PASS  Python version                  3.12.7
PASS  Virtual environment             C:\src\panelguard-azure\.venv
PASS  Git                             git version 2.47.1.windows.1
PASS  PanelGuard package (pg_common)  C:\src\panelguard-azure\src\pg_common
PASS  Reference data (data/world)     5 files present
PASS  Day 1 packages                  17 packages
PASS  Day 1 imports                   pydantic, PIL, pg_common
PASS  Day 1 smoke test                labs/day1/m1_problem_framing: 57 passed in 0.16s (1 s)
...
PASS  Port 8080 free

RESULT: PASS (all required items passed, 0 warning(s))
```

Expected result: the last line is `RESULT: PASS`. Every FAIL line says what to do. Fix it and run the command again.
On an Intel Mac, run `python scripts/check_setup.py --day 1-4`.

---

## F. Run a lab

### F.1 The pattern for every lab

Each lab folder `labs/dayN/mK_<name>/` has the same parts:

| Part | What it is |
|---|---|
| `README.md` | the outcome, the steps, the expected output, discussion questions |
| `starter/` | your copy. It has two or three gaps marked `TODO(lab)`. A gap raises `NotImplementedError("lab gap N")` |
| `solution/` | the complete reference |
| `test_*.py` | the tests. By default they test `solution/`. With `PG_LAB_TARGET=starter` they test your `starter/` |

Step 1. Open the lab `README.md` (in VS Code: right-click the file and choose **Open Preview**).

Step 2. Run the solution once to see the expected output (the "run" command in the table in F.2).

Step 3. Run the tests against your starter. They fail at the gaps:

PowerShell:

```powershell
$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1/m1_problem_framing -q
```

macOS / Linux:

```bash
PG_LAB_TARGET=starter python -m pytest labs/day1/m1_problem_framing -q
```

Step 4. Fill the gaps in `starter/` (section G shows how to use Copilot for this). Run the tests again until they pass.

Step 5. Compare your code with `solution/`. Run the starter script, for example
`python labs/day1/m1_problem_framing/starter/validate_request.py`.

In PowerShell, `$env:PG_LAB_TARGET="starter"` stays set until you close the window. Every later test run then tests
your starter. To test the solution again, run `Remove-Item Env:PG_LAB_TARGET`.

Where a lab README shows `VAR=value command`, the PowerShell form is `$env:VAR="value"; command`.

Expected result: with all gaps filled, your starter gives the same number of passed tests as the solution (column
"Tests" below).

### F.2 All modules

Run every command from the repository folder. "Run" starts the reference solution. "Test" tests the solution; add
`PG_LAB_TARGET=starter` (F.1) to test your own work. "Tests" is the number of tests that pass.

| Day | Module | Folder | Run | Test | Tests |
|---|---|---|---|---|---|
| 1 | M1 Problem framing and architecture selection | `labs/day1/m1_problem_framing` | `python labs/day1/m1_problem_framing/solution/validate_request.py` | `python -m pytest labs/day1/m1_problem_framing -q` | 57 |
| 1 | M2 Hybrid ML and LLM architecture design | `labs/day1/m2_hybrid_design` | `python labs/day1/m2_hybrid_design/solution/hybrid_decision.py` | `python -m pytest labs/day1/m2_hybrid_design -q` | 26 |
| 1 | M3 Production design and governance boundaries | `labs/day1/m3_governance` | `python labs/day1/m3_governance/solution/rbac_decision.py` | `python -m pytest labs/day1/m3_governance -q` | 64 |
| 1 | M4 Failure scenarios and architecture correction | `labs/day1/m4_failure_scenarios` | `python labs/day1/m4_failure_scenarios/solution/failure_routing.py` | `python -m pytest labs/day1/m4_failure_scenarios -q` | 35 |
| 2 | M1 Document ingestion and context engineering | `labs/day2/m1_ingestion_chunking` | `python labs/day2/m1_ingestion_chunking/solution/ingest_lab.py` | `python -m pytest labs/day2/m1_ingestion_chunking -q` | 4 |
| 2 | M2 Retrieval selection and benchmarking | `labs/day2/m2_retrieval_benchmark` | `python labs/day2/m2_retrieval_benchmark/solution/bench_lab.py --out labs/day2/m2_retrieval_benchmark/my_run` | `python -m pytest labs/day2/m2_retrieval_benchmark -q` | 3 |
| 2 | M3 Grounded generation and answer verification | `labs/day2/m3_grounded_generation` | `python labs/day2/m3_grounded_generation/solution/grounded_lab.py` | `python -m pytest labs/day2/m3_grounded_generation -q` | 3 |
| 2 | M4 RAG evaluation and hypothesis-led improvement | `labs/day2/m4_evaluation_improvement` | `python labs/day2/m4_evaluation_improvement/solution/experiment_lab.py --change extractor=structured --from baseline --out labs/day2/m4_evaluation_improvement/my_runs/structured` | `python -m pytest labs/day2/m4_evaluation_improvement -q` | 4 |
| 3 | M1 MCP and secure integration contracts | `labs/day3/m1_mcp_tools` | `python labs/day3/m1_mcp_tools/solution/mcp_lab.py` | `python -m pytest labs/day3/m1_mcp_tools -q` | 5 |
| 3 | M2 RAG observability and production regression | `labs/day3/m2_observability` | `python -m pg_agents.observability.demo` | `python -m pytest labs/day3/m2_observability -q` | 3 |
| 3 | M3 From RAG to controlled agents | `labs/day3/m3_bounded_workflow` | `python labs/day3/m3_bounded_workflow/solution/workflow_lab.py el03_false_rejects` | `python -m pytest labs/day3/m3_bounded_workflow -q` | 5 |
| 3 | M4 Tool reliability and human approval | `labs/day3/m4_reliability_approval` | `python labs/day3/m4_reliability_approval/solution/reliability_lab.py` | `python -m pytest labs/day3/m4_reliability_approval -q` | 4 |
| 4 | M1 Orchestration state and recovery patterns | `labs/day4/m1_orchestration_recovery` | `python labs/day4/m1_orchestration_recovery/solution/recovery_lab.py` | `python -m pytest labs/day4/m1_orchestration_recovery -q` | 4 |
| 4 | M2 Reusable Skills and lifecycle controls | `labs/day4/m2_skills` | `python labs/day4/m2_skills/solution/skill_lab.py` | `python -m pytest labs/day4/m2_skills -q` | 18 |
| 4 | M3 Agent-to-agent communication | `labs/day4/m3_agent_to_agent` | `python labs/day4/m3_agent_to_agent/solution/collaboration.py` | `python -m pytest labs/day4/m3_agent_to_agent -q` | 4 |
| 4 | M4 Guardrails, observability and controlled testing | `labs/day4/m4_guardrails_testing` | `python labs/day4/m4_guardrails_testing/solution/hardening.py` | `python -m pytest labs/day4/m4_guardrails_testing -q` | 4 |
| 5 | M1 Image data quality and preprocessing | `labs/day5/m1_data_quality` | `python labs/day5/m1_data_quality/solution/lab_m1.py --out labs/day5/m1_data_quality/lab_output` | `python -m pytest labs/day5/m1_data_quality -q` | 5 |
| 5 | M2 Classification model training and testing | `labs/day5/m2_training` | `python labs/day5/m2_training/solution/lab_m2.py` | `python -m pytest labs/day5/m2_training -q` | 3 |
| 5 | M3 Engineering improvement beyond 95 percent accuracy | `labs/day5/m3_accuracy_engineering` | `python labs/day5/m3_accuracy_engineering/solution/lab_m3.py` | `python -m pytest labs/day5/m3_accuracy_engineering -q` | 4 |
| 5 | M4 Inference, MLOps and integrated demonstration | `labs/day5/m4_serving_mlops` | `python labs/day5/m4_serving_mlops/solution/lab_m4.py` | `python -m pytest labs/day5/m4_serving_mlops -q` | 13 |
| - | Capstone: integrated design defence | `labs/capstone` | `python labs/capstone/sample_size.py` | `python -m pytest labs/capstone -q` | 18 |

Notes:

* Day 5 M2 trains a small model on the CPU: about 30 seconds. M3 and M4 read the output of M2; M4 builds it if it
  is missing. M4 takes about 30 to 60 seconds.
* Day 2 M2 and M4, Day 4 M2 to M4 and Day 5 write output files into the lab folder (`my_run/`, `my_runs/`, `out/`,
  `lab_output/`). The `out/` files of Day 4 are rewritten on every run; only latency values and generated ids change.
* Each day's README has the commands for the whole day: [Day 1](labs/day1/README.md), [Day 2](labs/day2/README.md),
  [Day 3](labs/day3/README.md), [Day 4](labs/day4/README.md), [Day 5](labs/day5/README.md),
  [Capstone](labs/capstone/README.md).
* Tests and labs write runtime files to `.audit/`, `.traces/` and `.state/` in the folder you run from. These folders
  are not committed. You can delete them at any time.

---

## G. Use GitHub Copilot in the labs

The full rules are in [docs/runbooks/copilot-in-the-classroom.md](docs/runbooks/copilot-in-the-classroom.md).
The short version:

1. **Ask for one small piece.** Ask for one function in the starter file, not a whole file. Name the file and the gap,
   for example: "Fill gap 1 in `labs/day1/m1_problem_framing/starter/validate_request.py`. Change nothing else."
2. **Use the lab prompt.** Each module has a prompt file. In Copilot Chat type `/` and the name, for example
   `/d1-m1-validate-request`. The prompt files are in `.github/prompts/`.
3. **Ask for an explanation.** Run `/explain-snippet` on the answer: inputs, outputs, assumptions, what happens on
   an error.
4. **Review before you accept.** Run `/review-before-run`. Check five things: logic (can an error become PASS?),
   file access, network calls, new dependencies, permissions. Fix what it finds before you run the code.
5. **Run the lab test.** Accept the change only when the lab test passes and you understand every line.
6. **Read every command before you allow it.** In agent mode, Copilot may ask to run a terminal command or an MCP tool.
   Read the command first. Do not allow commands that delete files, change git history or reach the network.
7. **Do not paste secrets or company data into Chat.** The labs use synthetic data only.

Copilot reads the repository rules automatically: `.github/copilot-instructions.md` and `.github/instructions/`.

Day 3 uses a local MCP server (`.vscode/mcp.json`). It starts with the `python` that VS Code finds on its PATH. That is
often not the venv. Before Day 3, start VS Code from a terminal with the venv active (`code .`), or follow step 5 in
[labs/day3/m1_mcp_tools/README.md](labs/day3/m1_mcp_tools/README.md). If your company does not allow local MCP servers,
use the terminal client: `python -m pg_mcp.client`.

---

## H. Optional: deploy to Azure

You do not need Azure for any lab. Do this section only if the trainer asks you to, and only in a dev or sandbox
subscription.

### H.1 What has and has not been tested

Tested in the build environment: the Bicep files build and lint with 0 errors and 0 warnings. The GitHub workflows,
edge manifests and Dockerfiles lint clean.

**Not tested:** no deployment to Azure was run from this repository. No `what-if`, no `azd up`, no container image
build, no live call to Azure OpenAI or Azure AI Search, and no Entra ID sign-in end to end. `azd up` with a
resource-group scope is a beta feature of `azd`. Read [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md),
section "Infrastructure", before you start.

### H.2 What gets created, and the cost

`infra/main.bicep` with the dev settings creates, in one resource group: Log Analytics and Application Insights,
managed identities, Key Vault, a storage account, a container registry, a Microsoft Foundry (Azure OpenAI) resource,
Azure AI Search (basic tier), Azure Machine Learning with a GPU cluster that scales to zero, PostgreSQL Flexible
Server (burstable), Event Hubs and four Container Apps.

**Cost warning.** Several of these resources cost money every hour from the moment they exist, even when nobody uses
them: Azure AI Search, PostgreSQL, Event Hubs and the container registry. Set a budget alert on the resource group.
For classroom use with a real model, deploy only the Foundry resource (H.5). The cost list is in
[docs/runbooks/cost-notes.md](docs/runbooks/cost-notes.md). Delete everything after the course (H.6).

### H.3 Required tools and roles

Install the tools. PowerShell:

```powershell
winget install --id Microsoft.AzureCLI -e
winget install --id Microsoft.Azd -e
az bicep install
```

macOS:

```bash
brew install azure-cli
brew tap azure/azd && brew install azd
az bicep install
```

Roles on the resource group (or the subscription): **Contributor**, plus **Owner**, **User Access Administrator** or
**Role Based Access Control Administrator**. The second role is needed because the template creates role
assignments. To use a deployed model from your laptop, your Entra identity needs **Cognitive Services OpenAI User**
on the Foundry resource. No API key is used.

Expected result: `python scripts/check_setup.py --azure --no-smoke` shows PASS for Azure CLI, azd and Bicep.

### H.4 Sign in and deploy with `azd`

The commands are the same in PowerShell and in macOS / Linux. Replace the values in `<...>`.

```text
az login
azd auth login
azd env new pg-dev-<your-initials>
azd env set AZURE_LOCATION <region>
azd env set AZURE_RESOURCE_GROUP rg-panelguard-dev-<your-initials>
azd env set PG_TAG_OWNER <your-team>
azd env set PG_TAG_COST_CENTER <cost-centre>
azd up
```

`azd up` deploys `infra/main.bicep` with `infra/main.parameters.json` and builds the four container images in the
container registry (no Docker needed on the laptop). Without model deployments, the apps use the offline stub model.
The full procedure is in [docs/runbooks/deploy-azure.md](docs/runbooks/deploy-azure.md). Check the tenant first with
[docs/runbooks/azure-preflight-checklist.md](docs/runbooks/azure-preflight-checklist.md).

Expected result: `azd up` ends with `SUCCESS` and prints the endpoints of the Container Apps.

### H.5 Deploy with the Azure CLI and Bicep (what-if first)

This path uses `infra/main.parameters.dev.bicepparam`. The environment variables switch parts of the template off.
This example deploys only the Foundry resource and the base resources (no Search, PostgreSQL, Machine Learning,
Event Hubs or Container Apps).

PowerShell:

```powershell
az login
az group create --name rg-panelguard-dev-<your-initials> --location <region>
$env:AZURE_ENV_NAME="dev"; $env:PG_DEPLOY_SEARCH="false"; $env:PG_DEPLOY_POSTGRES="false"
$env:PG_DEPLOY_ML="false"; $env:PG_DEPLOY_EVENTHUBS="false"; $env:PG_DEPLOY_CONTAINER_APPS="false"
az deployment group what-if --resource-group rg-panelguard-dev-<your-initials> --template-file infra/main.bicep --parameters infra/main.parameters.dev.bicepparam
az deployment group create --resource-group rg-panelguard-dev-<your-initials> --template-file infra/main.bicep --parameters infra/main.parameters.dev.bicepparam
```

macOS / Linux:

```bash
az login
az group create --name rg-panelguard-dev-<your-initials> --location <region>
export AZURE_ENV_NAME=dev PG_DEPLOY_SEARCH=false PG_DEPLOY_POSTGRES=false PG_DEPLOY_ML=false \
       PG_DEPLOY_EVENTHUBS=false PG_DEPLOY_CONTAINER_APPS=false
infra/scripts/deploy.sh dev rg-panelguard-dev-<your-initials> what-if
infra/scripts/deploy.sh dev rg-panelguard-dev-<your-initials> deploy
```

To add model deployments, set `PG_CHAT_MODEL_NAME`, `PG_CHAT_MODEL_VERSION`, `PG_EMBED_MODEL_NAME` and
`PG_EMBED_MODEL_VERSION` before the deployment. Choose models that exist in your region and that your quota covers.
Then set `PG_LLM=azure` and the `AZURE_OPENAI_*` variables ([SETUP.md](SETUP.md), section 4) to use the model in the labs.

Expected result: `what-if` lists only `Create` actions in your new resource group. Read the list before you run
`create`.

### H.6 Delete everything after the course

```text
azd down --purge                                            (if you used azd)
az group delete --name rg-panelguard-dev-<your-initials>    (if you used the Azure CLI)
```

Key Vault has purge protection. Its name stays reserved for 90 days after the deletion. App registrations and DNS
zones outside the resource group are not deleted by these commands.

Expected result: `az group exists --name rg-panelguard-dev-<your-initials>` prints `false`.

---

## I. Troubleshooting

| Problem | Cause | Fix |
|---|---|---|
| PowerShell: "running scripts is disabled on this system" when you activate the venv | The execution policy blocks `Activate.ps1` | `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned`, then activate again. It changes only this window. If a company policy blocks this too, use Command Prompt: `.venv\Scripts\activate.bat` |
| `python` opens the Microsoft Store, or `python` is not found | Windows "App execution alias" for Python | Use `py -3.12` to create the venv. After activation, `python` is the venv Python. Or turn off the aliases: **Settings > Apps > Advanced app settings > App execution aliases** |
| `python --version` shows the wrong version | Another Python comes first on PATH | Windows: `py -3.12 -m venv .venv`. macOS / Linux: `python3.12 -m venv .venv`. Then activate the venv |
| `pip install` fails with `SSL: CERTIFICATE_VERIFY_FAILED` | The company network inspects SSL traffic | Set the company root certificate for pip (section A.4). Do not use `--trusted-host` |
| `pip install` fails with `ProxyError` or a timeout | A proxy is needed, or PyPI is blocked | Set the proxy (A.4). If PyPI stays blocked, use the offline route (C.4) |
| `git clone` fails with `SSL certificate problem` | SSL inspection | Windows: `git config --global http.sslBackend schannel`. macOS / Linux: `git config --global http.sslCAInfo <company-root.pem>` |
| `Filename too long`, or a pip error with a long path on Windows | Windows path limit of 260 characters | Move the repository to a short folder such as `C:\src\panelguard-azure`. IT can enable long paths (`LongPathsEnabled`), and `git config --global core.longpaths true` helps git |
| `[Errno 10048]` or `address already in use` when a lab server starts | Another program uses the port (8080, 8081 or 8765) | Stop the other program, or start the server with another port, for example `--port 8091`, and use that port in the next commands |
| Day 5: `torch` install takes very long or fills the disk (Linux) | PyPI's Linux build includes NVIDIA packages | Install the CPU build first: `python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu` |
| Day 5: `OSError: [WinError 126]` or a DLL error when `torch` loads | The Microsoft Visual C++ Redistributable is missing | Install "Microsoft Visual C++ Redistributable for Visual Studio 2015-2022 (x64)" from Microsoft, then run `python scripts/check_setup.py --day 5` |
| Day 5: no `torch` version found on an Intel Mac | PyTorch has no Intel Mac build newer than 2.2.2 | See section C.5 |
| Copilot Chat: "Copilot is disabled by your organisation" or no Chat answer | Company Copilot policy, no licence on this account, or blocked hosts | Check that you signed in with the licensed account. Ask IT about the policy and the hosts in A.3. Until it works, pair with a colleague |
| Copilot agent mode, prompt files or MCP servers are missing | Company Copilot policy turns them off | Use Chat and paste the prompt text from `.github/prompts/`. For Day 3, use `python -m pg_mcp.client` |
| MCP server fails with `ModuleNotFoundError` | VS Code started the server with a Python outside the venv | Start VS Code from a terminal with the venv active, or see step 5 in `labs/day3/m1_mcp_tools/README.md` |
| `ModuleNotFoundError: No module named 'pg_common'` | The package is not installed in the venv | `python -m pip install -e . --no-deps` in the repository folder |
| A test fails with `NotImplementedError: lab gap 1` | `PG_LAB_TARGET=starter` is set and the gap is still open | Expected until you fill the gap. To test the solution: `Remove-Item Env:PG_LAB_TARGET` (PowerShell) or open a new terminal |
| `ops.sqlite not found` | Reference data missing | `python scripts/build_world.py` |

If a problem is not in this table: run `python scripts/check_setup.py` and show the output to the trainer.
