---
name: adr
description: Draft an architecture decision record in the PanelGuard ADR format
agent: agent
argument-hint: "[decision to record, e.g. 'use Azure Container Apps for the RAG API']"
---
Draft an architecture decision record for the decision I describe. Look at the existing files in `docs/adr/` first and use the
same numbering and template (`docs/templates/` if present). Save it as `docs/adr/NNNN-<short-slug>.md`.

Sections: **Status** (Proposed) · **Context** (the forces, with facts from this repository and the client constraints: Azure only,
GitHub Copilot, keyless, private networking option, edge must work offline) · **Options considered** (at least two, with a
table: option, benefits, risks, cost drivers, operational burden) · **Decision** · **Consequences** (good and bad, and what we
must monitor) · **Validation** (how we will know it was right: a test, a metric, a review date).

Do not invent numbers. If a figure is needed and not in the repository, write "to be measured" and say how.
