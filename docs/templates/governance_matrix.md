# Governance matrix (add to your design, 20 minutes)

Team: ____________  Architecture version: ____________

One row per actor × resource/action that matters. Include at least: operator, quality engineer, ML engineer, maintenance planner,
auditor, the inference service identity, the investigation agent identity, the CI/CD deploy identity. Resources: images, inspection
records, labels/datasets, model registry, criteria documents (incl. one restricted document), tools, work orders, prompts, audit log.

| Actor | Resource / action | Permission | Enforcement point | Owner | Audit evidence |
|---|---|---|---|---|---|
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |
| | | | | | |

Check before you hand in:
- [ ] Every "Allow" row names an enforcement point that is **not** a prompt.
- [ ] The agent identity can read and propose, never approve or execute.
- [ ] The restricted document is denied to everyone outside its group.
- [ ] Nobody can modify or delete the audit log.
- [ ] Every row has a named owner and a piece of evidence an auditor could ask for.
