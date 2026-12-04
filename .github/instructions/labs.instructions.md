---
applyTo: "labs/**"
description: "Lab format and tone for the PanelGuard bootcamp"
---
# Labs in PanelGuard
* One folder per curriculum module: `labs/dayN/mK_<name>/` with `README.md`, `starter/`, `solution/`, `test_*.py`.
* README sections, in order: Outcome · 90-minute plan · Trainer demo with GitHub Copilot (prompt + review-before-run checklist)
  · Participants repeat · Expected output (real captured output) · One justified change · Discussion and validation ·
  Lab output · Azure mapping · If it breaks.
* Starter gaps are small (10-20 minutes with Copilot): `# TODO(lab): ...` and `raise NotImplementedError("lab gap N")`.
* The lab test passes against `solution/`; participants run it on their work with `PG_LAB_TARGET=starter`.
* Plain English: short sentences, no hype, units on every number. Label synthetic results "synthetic".
* Never bundle ELPV images (CC BY-NC-SA 4.0). Default data is the synthetic generator; ELPV is an opt-in download.
* When helping a participant: produce a small snippet, explain inputs/outputs/assumptions, and list the review-before-run items
  (logic, file access, network calls, dependencies, permissions) before they run it.
