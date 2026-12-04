# Model release lifecycle: candidate → shadow → canary → production, and rollback

> Code: `src/pg_vision/registry.py`, `src/pg_vision/gates.py`, limits in `ml/release_limits.yaml`. Stages = `ModelStage` in
> `pg_common.schemas`.

## 1. Stages

```mermaid
stateDiagram-v2
    [*] --> candidate: registered by ML pipeline
    candidate --> rejected: release gate fails
    candidate --> shadow: gate passes + QE approval
    shadow --> canary: shadow comparison ok
    shadow --> rejected: worse than production
    canary --> production: canary limits held
    canary --> archived: rollback
    production --> archived: replaced or rolled back
    rejected --> [*]
    archived --> [*]
```

| Stage | What it does on the line | Who moves it on | Evidence needed |
|---|---|---|---|
| candidate | nothing | ML pipeline registers it | `ReleaseGateReport` attached; dataset version + code sha + ONNX sha256 in `ModelRecord` |
| shadow | scores live traffic beside production; decisions logged, **not acted on** | quality engineer approves (GitHub environment `shadow`) | gate report passed |
| canary | acts on one line (e.g. `L2`) | quality engineer + line owner | shadow agreement with production, review-rate and escape estimates within limits |
| production | acts on all lines | quality engineer + manager | canary period clean; audit sample of auto-passed parts checked |
| archived | kept for audit and instant rollback | automatic on replace or rollback | — |

## 2. The release gate (candidate → shadow)

Checks from `gates.py`, all against the frozen test manifest and the current production model as baseline:
accuracy of automated decisions and its Wilson lower bound; defect escape rate (upper bound); false-reject rate; review rate;
per-slice recall floor (variant, station, shift); calibration error (ECE); latency p95 on reference hardware; no regression on the
regression set. Any failed check → `rejected`, with the report kept.

## 3. How a promotion reaches the edge

```mermaid
flowchart LR
    REG["Azure ML registry<br/>model + record"] --> GHA["GitHub Actions job<br/>environment approval"]
    GHA --> GIT["GitOps repo<br/>model version per line"]
    GIT --> FLX["Flux on Arc cluster"]
    FLX --> SYNC["edge-sync downloads,<br/>verifies sha256"]
    SYNC --> ST{"Golden self-test"}
    ST -- "pass" --> ACT["Atomic switch<br/>previous kept warm"]
    ST -- "fail" --> KEEP["Keep current model<br/>alert"]
```

## 4. Rollback

* **Trigger:** escape-rate audit sample over limit, drift alarm with review-rate spike, latency over budget, or an owner's call.
* **Action:** one approved revert of the GitOps model version (or `POST /v1/admin/model:rollback` on the edge for an emergency,
  role `ml_engineer` + audit). The previous production session is still warm: no redeploy, target under 5 minutes.
* **After:** the bad version → `archived` with the reason; incident note; the failing cases join the regression set.

| Decision | Owner | Backup |
|---|---|---|
| Promote to shadow / canary | quality engineer (`qe.rahul`) | quality manager |
| Promote to production | quality engineer + plant quality manager | — |
| Emergency rollback | shift ML on-call (`ml.neha`) or quality engineer | platform on-call |
| Lock audit retention | client records owner | — |

Full owner sheet: `labs/day1/m4_failure_scenarios/reference/release_rollback_owners.md`.
