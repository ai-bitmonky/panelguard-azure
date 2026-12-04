# Reference architecture (trainer answer key)

Show these **after** teams present. Each page has small Mermaid diagrams sized for a projector.

| Page | Day / module | What it answers |
|---|---|---|
| [inspection-architecture.md](inspection-architecture.md) | Day 1 M1, M3, M4 | context, edge + Azure zones, inline flow, three lanes, latency budget, trust boundaries, training vs inference |
| [hybrid-architecture.md](hybrid-architecture.md) | Day 1 M2 | detector + OCR + rules + vision LLM for drawings with unfamiliar symbols; contracts; escalation; evaluation |
| [security-governance.md](security-governance.md) | Day 1 M3 | controls by layer, identities, app checks vs infra controls, AI threat model |
| [release-lifecycle.md](release-lifecycle.md) | Day 1 M4, Day 5 M4 | candidate → shadow → canary → production, gates, rollback, owners |
| [knowledge-and-agents.md](knowledge-and-agents.md) | Day 2-4 (boundaries set on Day 1) | RAG with ACL filter first, MCP tools, bounded workflow, approval bound to the proposal |

Decisions: [../adr/README.md](../adr/README.md). Governance: [../governance/](../governance/). Blank templates: [../templates/](../templates/).

Status of everything here: **designed**. Infrastructure code builds and lints; nothing has been deployed to a client tenant.
