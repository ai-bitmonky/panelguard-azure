# Release and rollback owners — PanelGuard reference (filled)

| Decision | Owner | Backup | Evidence | Recorded in | Max time to act |
|---|---|---|---|---|---|
| Register a candidate | ML engineer (`ml.neha`), via pipeline | ML lead | MLflow run, gate report | Azure ML registry, `ModelRecord` | — |
| Candidate → shadow | quality engineer (`qe.rahul`) | quality manager | release gate report (all checks passed) | GitHub environment approval, release event | next working day |
| Shadow → canary (line `L2`) | quality engineer + line owner | quality manager | shadow vs production agreement, review rate, escape estimate | release event | agreed with line owner |
| Canary → production | quality engineer + plant quality manager | — | canary period clean, audit sample of auto-passes | release event + sign-off note | agreed |
| Roll back production | ML on-call or quality engineer (either may act alone) | platform on-call | trigger met (below) | GitOps revert + audit event | target < 5 min (previous model warm) |
| Change gates (thresholds) | quality engineer, proposed by ML engineer | quality manager | validation report per variant | `ModelRecord.thresholds`, policy version | — (normal release path) |
| Change a prompt / retrieval setting | ML engineer, co-approved by quality engineer (CODEOWNERS) | — | Day 2 regression set results | Git PR, prompt version | — |
| Approve a work order | maintenance planner (`mp.vikram`), never the proposer | maintenance manager | evidence ids in the proposal | `Approval` + audit | per maintenance SLA |
| Pause automation (all cells → REVIEW) | shift supervisor or quality engineer | ML on-call | drift alarm, escape sample, incident | console switch + audit | immediately |
| Lock audit retention | client records owner | — | records policy | storage policy state | — |

Rollback triggers (measurable):
1. Audit sample of auto-passed cells shows defects above the agreed escape limit (upper confidence bound).
2. Review rate above the staffing limit for a full shift, or NO_VERDICT rate above its alarm level, after a release.
3. p95 latency above the decision budget at line rate.
4. Any invalid-output or self-test failure on the new model.
