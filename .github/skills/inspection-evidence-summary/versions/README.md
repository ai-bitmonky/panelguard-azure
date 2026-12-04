# Version records

| version | status | file | what changed |
|---|---|---|---|
| 1.0.0 | superseded by 1.1.0 | `skill.v1.0.0.yaml` | first version |
| 1.1.0 | current | `../skill.yaml` | adds the false-reject comparison (tool `false_reject_summary`) and two trigger phrases |

Approval status lives in the PanelGuard skill registry (`pg_agents.skills.registry`), not in these files: the owner
(`qe.rahul`) approves a version only after the regression gate passes (`pg_agents.skills.regression.version_gate`).
