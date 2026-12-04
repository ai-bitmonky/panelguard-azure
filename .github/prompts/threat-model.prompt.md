---
name: threat-model
description: STRIDE threat model of a PanelGuard component or data flow, with mitigations mapped to code and Azure controls
agent: ask
argument-hint: "[component or flow, e.g. 'MCP server called by the investigation agent']"
---
Build a short threat model for the component or data flow I name.

1. Draw the flow as a Mermaid `flowchart LR` with trust boundaries (edge / OT network, Azure tenant, user browser, LLM).
2. STRIDE table: threat, where, likelihood (low/med/high with one-line reason), impact, **existing control** (file + function
   in this repo, or Azure resource + setting in `infra/`), gap.
3. Always consider: prompt injection through documents or OCR text, tool-output injection, over-broad tool permissions,
   token/identity misuse, data exfiltration through the LLM, tampering with model files or thresholds, audit-log integrity,
   denial of service on the inspection path (must fall back to `NO_VERDICT`), supply chain (base images, PyPI).
4. Top 5 mitigations to add, each with the test that would prove it.

Do not claim a control exists unless you found it in the repository; cite the path.
