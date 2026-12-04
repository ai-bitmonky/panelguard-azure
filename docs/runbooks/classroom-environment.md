# Classroom environment (17 participants + 1 trainer)

Default: **fully offline**. Every lab and test runs on a laptop with Python; no network, API key or Azure subscription is
needed. Azure is an optional add-on for demonstrations.

## Per participant (18 sessions)

| Item | Requirement | Check |
|---|---|---|
| OS | Windows 10/11, macOS or Linux; local admin **not** required if Python is pre-installed | — |
| Python | 3.11–3.13 (3.12 recommended), with `venv` and `pip` | `python --version` |
| VS Code | current release + extensions from `.vscode/extensions.json` (Python, Pylance, Ruff, GitHub Copilot Chat, Bicep, YAML, Mermaid) | VS Code → Extensions → "Show recommended" |
| GitHub Copilot | a seat in the client's Copilot Business/Enterprise plan; signed in inside VS Code; agent mode enabled by policy | Copilot Chat opens and answers |
| Repository | clone or ZIP of this repository | `pytest tests/common -q` passes |
| Packages | `pip install -r requirements/dev.txt` (+ `rag.txt`, `agents.txt`, `vision.txt` for days 2–5) | `pip check` |
| Disk / RAM | about 0.4 GB for the Days 1-4 environment (measured on Linux); more for PyTorch on the vision day (not measured on Windows or macOS) | — |
| Optional | Dev Container (Docker / Podman) or GitHub Codespaces using `.devcontainer/devcontainer.json` | container builds |

**Locked-down laptops / no PyPI access:** build one offline package folder per operating system on a machine with internet:
`python scripts/offline_packages.py download --os windows|macos-arm|macos-intel|linux --python 3.12 [--days 1-4]`.
On each laptop: `python scripts/offline_packages.py install --from wheelhouse/<os>-py3.12`, then
`python scripts/offline_packages.py check`. Sizes measured on 3 December 2026 (Python 3.12): Windows 298 MB with PyTorch
(114 MB for Days 1-4), macOS Apple silicon 284 MB (81 MB), macOS Intel 107 MB for Days 1-4 only, Linux 113 MB for Days 1-4.
macOS Intel cannot do Day 5 because PyTorch has no Intel Mac wheel newer than 2.2.2. Only the Linux offline install was
tested. Details and limits: `SETUP.md` → "Laptops without internet".
Pretrained model weights for the vision day: download once and place them in the folder the vision lab README names, so
`timm` does not try to reach the internet.

## Optional Azure add-on

| Item | For | Sizing input (no numbers invented: confirm with the client's quota team) |
|---|---|---|
| One Foundry resource + chat and embeddings deployments | Day 2–4 demos with a real model (`PG_LLM=azure`) | tokens-per-minute for 18 concurrent users running the RAG/agent labs; check pre-flight 3.1 |
| Entra group "bootcamp-participants" with **Cognitive Services OpenAI User** on that resource | keyless access from laptops (`az login` + `DefaultAzureCredential`) | — |
| Optional shared GPU (AML compute cluster, min 0 nodes) | Day 5 full-resolution training demo by the trainer | GPU vCPU quota (pre-flight 3.2) |
| Network | laptops must reach `*.openai.azure.com` / `*.services.ai.azure.com` and `login.microsoftonline.com` | proxy allow-list |

Deploy it with `infra/main.parameters.dev.bicepparam` and the toggles in `cost-notes.md` → "Classroom cost". Remove it after
the course.

## Trainer checklist (day before)

The full setup-day list is in [setup-day-checklist.md](setup-day-checklist.md).

1. A clean laptop follows [PARTICIPANT_SETUP.md](../../PARTICIPANT_SETUP.md) end to end and `python scripts/check_setup.py` ends with `RESULT: PASS`; `pytest tests/common -q` and each day's lab test pass offline.
2. Copilot policies confirmed (pre-flight §10): agent mode, prompt files, MCP for local stdio servers. If MCP or agent mode is
   disabled, use the fallback in `copilot-in-the-classroom.md`.
3. If the Azure add-on is used: run one `PG_LLM=azure` lab end to end from a participant laptop on the course network.
4. Wi-Fi failure plan: everything works offline; keep the wheelhouse on a USB stick.
