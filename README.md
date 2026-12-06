# PanelGuard Inspection Platform on Azure

> **Course participants: start with [PARTICIPANT_SETUP.md](PARTICIPANT_SETUP.md).** It is the one guide for setup day
> (Windows, macOS and Linux). Check your laptop with `python scripts/check_setup.py`.

One repository that is both a **reference application** and the **labs** of the 5-day Enterprise AI Engineering Bootcamp.
The application inspects solar cells from electroluminescence (EL) images, answers questions from approved shop-floor documents,
investigates quality problems with bounded agents, and asks a person before anything changes on the line.

Each day's lab is a guided exercise over one part of this application ("one progressive reference build").

* Production target: **Microsoft Azure** (Entra ID, Azure OpenAI in Microsoft Foundry, Azure AI Search, Azure Machine Learning,
  Azure Arc / IoT Operations at the edge, Azure Monitor). Development with **GitHub Copilot** in VS Code.
* Classroom default: **everything runs offline** on a laptop. No network, no API key and no Azure subscription are needed for any
  lab or test. Azure paths are adapters selected by environment variables (`PG_LLM=azure`, `AZURE_*`).

## Quick start (offline)

```bash
python -m venv .venv && source .venv/bin/activate      # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r requirements/dev.txt                    # base packages + test tools (enough for Day 1)
pip install -e . --no-deps
make world            # (re)builds data/world/ - already committed, deterministic (seed 7)
pytest tests/common -q
```

Without `make` (Windows): `python scripts/build_world.py` and `python -m pytest tests/common -q`.
Each later day adds one requirements file (Day 2 `rag.txt`, Days 3-4 `rag.txt` + `agents.txt`, Day 5 `vision.txt`):
the per-day table is in [SETUP.md](SETUP.md).

## Repository map

| Path | What it is |
|---|---|
| `src/pg_common/` | Shared contracts (`schemas.py`), settings, LLM adapters (offline stub + Azure OpenAI), tracing, the one authorisation point, hash-chained audit log, reference-world loaders, shared tools, baseline retriever |
| `src/pg_vision/`, `src/pg_inference/`, `src/pg_console/` | CV data/training/evaluation, ONNX Runtime inference service, operator review console |
| `src/pg_rag/` | Industrial RAG: ingestion, chunking, hybrid retrieval, grounded generation, evaluation, Azure AI Search adapter |
| `src/pg_mcp/`, `src/pg_agents/` | MCP tool servers, bounded investigation workflow, approvals, Skills, agent-to-agent, guardrails |
| `data/world/` | Synthetic reference world: documents, evaluation questions, operational data (see `data/world/README.md`) |
| `labs/day1` ... `labs/day5`, `labs/capstone` | The labs (one folder per curriculum module) |
| `infra/`, `ml/`, `.github/` | Bicep, Azure ML jobs, CI/CD and Copilot set-up |
| [`concepts/`](concepts/README.md) | Concept build cards: 60 small build tasks with step checks, in VS Code or in the browser |
| `docs/` | Architecture decisions, governance, runbooks, measured evidence, known limitations (map below) |

## Lab map

| Day | Module | Folder |
|---|---|---|
| 1 Architecture, production design and security | M1 Problem framing and architecture selection | `labs/day1/m1_problem_framing` |
| | M2 Hybrid ML and LLM architecture design | `labs/day1/m2_hybrid_design` |
| | M3 Production design and governance boundaries | `labs/day1/m3_governance` |
| | M4 Failure scenarios and architecture correction | `labs/day1/m4_failure_scenarios` |
| 2 Industrial RAG engineering | M1 Document ingestion and context engineering | `labs/day2/m1_ingestion_chunking` |
| | M2 Retrieval selection and benchmarking | `labs/day2/m2_retrieval_benchmark` |
| | M3 Grounded generation and answer verification | `labs/day2/m3_grounded_generation` |
| | M4 RAG evaluation and hypothesis-led improvement | `labs/day2/m4_evaluation_improvement` |
| 3 RAG production engineering and agentic transition | M1 MCP and secure integration contracts | `labs/day3/m1_mcp_tools` |
| | M2 RAG observability and production regression | `labs/day3/m2_observability` |
| | M3 From RAG to controlled agents | `labs/day3/m3_bounded_workflow` |
| | M4 Tool reliability and human approval | `labs/day3/m4_reliability_approval` |
| 4 Advanced agentic AI, Skills and governance | M1 Orchestration state and recovery patterns | `labs/day4/m1_orchestration_recovery` |
| | M2 Reusable Skills and lifecycle controls | `labs/day4/m2_skills` |
| | M3 Agent-to-agent communication | `labs/day4/m3_agent_to_agent` |
| | M4 Guardrails, observability and controlled testing | `labs/day4/m4_guardrails_testing` |
| 5 Industrial computer vision and accuracy engineering | M1 Image data quality and preprocessing | `labs/day5/m1_data_quality` |
| | M2 Classification model training and testing | `labs/day5/m2_training` |
| | M3 Engineering improvement beyond 95 percent accuracy | `labs/day5/m3_accuracy_engineering` |
| | M4 Inference, MLOps and integrated demonstration | `labs/day5/m4_serving_mlops` |
| Capstone | Integrated design defence | `labs/capstone` |

Each lab folder has `README.md`, `starter/` (gaps marked `TODO(lab)`), `solution/` and a `test_*.py`.
Run a lab test against your own work with `PG_LAB_TARGET=starter pytest labs/dayN/mK_<name>`.

## Documentation map

| Path | What it is |
|---|---|
| [docs/architecture/](docs/architecture/README.md) | Reference architecture with Mermaid diagrams: inspection path, hybrid design, knowledge and agents, security and governance, release lifecycle |
| [docs/adr/](docs/adr/README.md) | Architecture decision records ADR-001 to ADR-008 |
| [docs/governance/](docs/governance/governance-matrix.md) | Governance matrix (who may do what, enforced where), data classification and retention, versioning policy |
| [docs/runbooks/](docs/runbooks/) | [Setup-day checklist](docs/runbooks/setup-day-checklist.md), Azure pre-flight checklist, deployment, [identity and authentication](docs/runbooks/identity-and-auth.md), GitHub OIDC, release and rollback, incidents, cost, classroom environment, Copilot in the classroom |
| [docs/evidence/](docs/evidence/README.md) | Measured results on the public ELPV dataset (`EVIDENCE.md`), with the scripts and raw result files |
| [docs/templates/](docs/templates/README.md) | Blank templates used in the labs and the capstone |
| [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md) | What is unfinished or uncertain, and what to do about each item |

## PDF copies of the documents

Every Markdown document has a PDF copy next to it with the same name (`README.md` and `README.pdf`). The PDFs are
committed, so you can read and print them without tools. Exceptions: the synthetic lab documents in
`data/world/corpus/` and `scripts/world_src/` (lab input data) and the generated lab outputs in `labs/day4/*/out/`.

Maintainers rebuild the PDFs after a Markdown change with `python scripts/build_pdfs.py` (only changed files are
rebuilt; `--all` rebuilds everything; `--check` reports PDFs that are out of date). The script needs
`pip install markdown-it-py pygments playwright pypdf` and Google Chrome or Chromium. For Mermaid diagrams, run
`npm install mermaid` in `scripts/` or set `PG_MERMAID_JS` to the path of `mermaid.min.js`. Details are at the top of
`scripts/build_pdfs.py`.

## What is and is not verified

Verified in the build environment (offline, CPU only):

* The automated tests pass offline: `pytest tests labs` with no network, no API key and no Azure subscription.
* The Bicep (`infra/main.bicep` and both `.bicepparam` files) builds and lints with 0 errors and 0 warnings.
* The GitHub workflows (actionlint, yamllint), the edge Kubernetes manifests (kustomize + kubeconform) and the
  Dockerfiles (hadolint) lint clean.

Not done, so not verified:

* Any deployment to Azure (no `what-if`, no `azd up`, no Azure Policy check in a real tenant).
* Container image builds (`docker build`, `az acr build`).
* Live calls to Azure OpenAI, Azure AI Search or Azure AI Content Safety Prompt Shields: only fake clients in unit tests.
* Azure Machine Learning job or pipeline runs, managed online endpoints, Azure Arc / IoT Operations / Flux reconciliation.
* Microsoft Entra ID sign-in end to end: the Easy Auth header mapping is unit-tested with realistic headers, not against a
  real tenant.

Accuracy numbers from the synthetic data say nothing about a real line. Real-data numbers come only from
[docs/evidence/EVIDENCE.md](docs/evidence/EVIDENCE.md). The full list of open items: [docs/KNOWN_LIMITATIONS.md](docs/KNOWN_LIMITATIONS.md).

## The reference world in one paragraph

Site `PUNE-01` has two EL stations: `EL-01` on line `L1` (mono cells) and `EL-03` on line `L2` (mono and poly cells).
Ten production days (2026-11-20 to 2026-11-29), three shifts per day, 5,400 inspected cells, review decisions, a maintenance log
and hourly camera telemetry. Eight approved documents (acceptance criteria in two revisions, defect catalogue, SOP, maintenance,
troubleshooting, a restricted supplier agreement, glossary and an OCR-scanned shift note). People: `op.asha`, `qe.rahul`,
`ml.neha`, `mp.vikram`, `aud.meera`, plus the service identity `svc.inference` and the agent identity `agent.investigator`.
All of it is synthetic. Details: `data/world/README.md` (the last section is a trainer-only spoiler).

## Data licence

* Default data is **synthetic** and generated by this repository. It contains no real company data.
* The public ELPV dataset (solar-cell EL images) is licensed **CC BY-NC-SA 4.0** (non-commercial, share-alike). It is **not bundled**.
  Participants may download it themselves with the opt-in script `scripts/get_elpv.py`; it lands in `data/elpv/`,
  which is never committed.
* Any accuracy number from synthetic data is a synthetic-data result. It says nothing about a real line.

## Safety rules built into the code

* One authorisation point (`pg_common.authz`); every allow and deny is written to a hash-chained audit log.
* One identity hook for every HTTP service (`pg_common.entra`): Azure built-in authentication in production, a dev-only
  header on a laptop, never both ([identity and authentication](docs/runbooks/identity-and-auth.md)).
* A work order executes only with an approval that the approval service issued to an authorised planner
  (`pg_common.approvals`); an Approval object built anywhere else is refused.
* Agents act with their own identity and can only read and *propose*. Approving and executing need a person with the right role.
* Text from documents and tool outputs is data. It can never grant a permission or change a policy.
* Unknown, missing or broken input never becomes PASS.

## Deploying to Azure and working with GitHub Copilot

Status: the Bicep **builds and lints clean** (0 errors, 0 warnings), the workflows and edge manifests **lint clean**, and
`pytest tests/infra` checks the invariants. Nothing has been deployed from this repository's build environment: start with
`what-if` in a dev subscription.

| You want to… | Go to |
|---|---|
| Check a tenant before deploying (regions, models, quotas, policies, DNS, GitHub, Copilot, edge, licences) | [docs/runbooks/azure-preflight-checklist.md](docs/runbooks/azure-preflight-checklist.md) |
| Deploy: `azd up` for dev, GitHub Actions with OIDC for test/prod | [docs/runbooks/deploy-azure.md](docs/runbooks/deploy-azure.md) |
| Understand the infrastructure, parameters, toggles, policy collisions | [infra/README.md](infra/README.md) |
| Run inspection at the line (Arc-enabled Kubernetes + Azure IoT Operations, or IoT Edge) | [infra/edge/README.md](infra/edge/README.md) |
| Release or roll back a model or an app; incidents; cost | [docs/runbooks/](docs/runbooks/) |
| Set up GitHub OIDC (exact federated-credential subjects) | [docs/runbooks/github-oidc-setup.md](docs/runbooks/github-oidc-setup.md) |
| Use Copilot in the classroom (instructions, prompts, agents, policy items, fallbacks) | [docs/runbooks/copilot-in-the-classroom.md](docs/runbooks/copilot-in-the-classroom.md) |

Key properties: resource-group-scoped Bicep with native resources only (builds offline); keyless everywhere (managed
identities, local/shared-key auth disabled, no secrets in outputs); private-endpoint option with hub-owned DNS zones;
model names, versions and capacities are parameters; images built in ACR from an importable Microsoft base image.
