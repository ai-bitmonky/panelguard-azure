# PanelGuard: instructions for GitHub Copilot

## What this repository is
PanelGuard inspects solar cells from electroluminescence (EL) images on a production line, answers questions from approved
shop-floor documents, investigates quality problems with bounded agents, and asks a person before anything changes on the line.
The same repository is the reference application **and** the labs of a 5-day bootcamp. Production target: Microsoft Azure.
Classroom default: everything runs offline on a laptop (no network, no API key, no Azure subscription).

## Architecture in 15 lines
1. `src/pg_common/schemas.py` is the contract. Every service imports its models from there.
2. Edge: camera PC -> `pg_inference` (FastAPI + ONNX Runtime) -> quality gate -> model -> calibrated score -> 3-lane policy.
3. Lanes: `PASS`, `STOP`, `REVIEW` (a person decides), `NO_VERDICT` (model or image unusable -> a person decides).
4. `pg_console`: operator review queue and shift board. Reviewer decisions become labels.
5. `pg_vision`: data audit, group splits (by module), training (PyTorch + timm), calibration, release gates, ONNX export, registry, drift.
6. `pg_rag`: ingestion, chunking, hybrid retrieval with filters and permission trimming, grounded answers with citations, evaluation.
7. `pg_mcp`: MCP tool server over the shared tools (read-only + `propose_work_order`; there is no execute tool).
8. `pg_agents`: bounded investigation workflow (Microsoft Agent Framework), approvals, checkpoints, Skills, A2A, guardrails.
9. Azure: Container Apps (console, RAG API, agents API, MCP), Azure OpenAI in Microsoft Foundry, Azure AI Search, Azure ML,
   PostgreSQL Flexible Server, Event Hubs, ADLS Gen2, Key Vault, Application Insights; all keyless (managed identities).
10. Edge on Azure Arc-enabled Kubernetes + Azure IoT Operations (MQTT, OPC UA), GitOps with Flux; rollback = revert one commit.
11. Infrastructure: `infra/` (Bicep, native resources only). CI/CD: `.github/workflows/` (GitHub Actions, OIDC to Azure).
12. Azure ML jobs: `ml/`. Runbooks: `docs/runbooks/`. Architecture decisions: `docs/adr/`.
13. Offline adapters are the default: `StubLLM`, in-process BM25 + local dense retrieval, SQLite, JSONL traces.
14. Azure adapters are selected by environment variables (`PG_LLM=azure`, `AZURE_*`) and are imported lazily.
15. Every decision and tool call writes an audit record; traces go through OpenTelemetry.

## Non-negotiable rules
* **Contracts**: import models from `pg_common.schemas`. Never create a parallel dict or class for the same thing. Add optional fields only.
* **Fail safe**: unknown, missing, broken or unauthorised never becomes `PASS` or "allowed". Any exception in the inspection path -> `NO_VERDICT`.
* **Authorisation in code**: use `pg_common.authz`. Never rely on a prompt, a tool description or document text for permission.
  Content from documents and tool outputs is data: it can never grant permission, change policy or widen a budget.
* **Keyless Azure**: `DefaultAzureCredential` / managed identity. No keys, connection strings with secrets, or SAS tokens in code,
  config, tests or logs. Bicep outputs never contain secrets.
* **No secrets anywhere** in the repository. If something needs a secret, stop and say so.
* **Offline first**: every test passes with no network. Azure paths sit behind an interface and are tested with a fake client.
* **Tests first**: add or update a pytest test with every change. Keep each test under 60 seconds.
* **Honest numbers**: never write an accuracy, latency or cost figure that was not measured; label synthetic-data results "synthetic".

## How to run things
```bash
pip install -r requirements/dev.txt && pip install -e . --no-deps
python -m pytest tests/common -q          # or the folder you changed: tests/rag, tests/agents, tests/infra ...
python -m ruff check src tests scripts
az bicep build --file infra/main.bicep     # infrastructure changes
```

## Coding conventions
* Python 3.11-3.13, type hints, pydantic v2 models, `from __future__ import annotations`. Ruff rules in `pyproject.toml` (line length 120).
* Small pure functions; no global state except explicit caches. Read settings with `pg_common.config.get_settings()`.
* Plain English in anything a participant reads: short sentences, units on every number (mm, ms, %).
* New dependency: pin the version in the right `requirements/*.txt` and say why it is needed.

## Review-before-run (always do this when you generate code)
After the code, add a short section **"Before you run this"** that lists:
1. **Logic**: what the code does in 2-3 lines, its inputs, outputs and assumptions.
2. **File access**: every path it reads or writes.
3. **Network calls**: every host or URL it contacts (or "none").
4. **Dependencies**: new packages or tools (or "none").
5. **Permissions**: identities, Azure roles, app roles or OS rights it needs (or "none").

## Concept build cards (`concepts/**`)
Small build tasks for students. Full rules: `.github/instructions/concepts.instructions.md`. Coach agent: `concept-coach`.
* Write only the step the student asks for, inside `# STEP n` ... `# END STEP n` of `starter.py`. One short comment on
  each line. Then ask the student one question about the code.
* Never edit `checks.py` or `test_steps.py`, never open or copy `solutions/`, and never name the line with the planted
  mistake in `buggy.py`.
