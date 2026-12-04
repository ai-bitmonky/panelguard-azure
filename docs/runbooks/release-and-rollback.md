# Release and rollback (model and application)

Principle: every production change is a **reviewed commit**; rollback is **reverting that commit** (or re-running the same
workflow with the previous version). Nobody changes production by hand in the portal.

## Model releases (edge rings)

| Ring | Where | What changes | Gate to enter | Who approves |
|---|---|---|---|---|
| 0 Registered | Azure ML registry | new version N | `ml-train.yml` green: release gate passed on the frozen test split (accuracy of automated decisions, review rate, defect escape rate with intervals, no regression vs baseline; limits in `ml/release_limits.yaml`) | ML engineer reviews the evaluation report artifact |
| 1 Shadow | canary line `overlays/line-l2`, ConfigMap `pg-model-shadow` | candidate scores the same images; results only to the spool | ring 0 | quality engineer + ML lead (`model-release` environment) |
| 2 Canary line | `overlays/line-l2`, ConfigMap `pg-model` | version N makes decisions on L2 / EL-03 | shadow comparison reviewed: agreement with the current model, review-rate change, no new escapes in audit samples | quality engineer + ML lead |
| 3 All lines | `overlays/line-l1` (and further lines) | version N everywhere | canary stable for the agreed observation window; drift alarms quiet; audit sampling shows no escape increase | quality engineer + production manager |

How: run **ml-release** (Actions → ml-release → Run workflow) with `action` = `shadow` | `canary` | `all-lines`, the
`model_version` and a `reason`. The workflow waits for the `model-release` reviewers, changes one line in one overlay,
writes an audit note (artifact kept 400 days, PR body, Azure ML model tag) and opens a PR. **Merging the PR** is the release:
Flux applies it within its interval (5 min in `flux/kustomizations.yaml`).

Verify on the line: `kubectl -n panelguard get pods`, `curl http://<edge>:8000/v1/model` shows version N, `/readyz` is 200,
the console's model badge shows N.

### Model rollback (target: minutes)

Fastest, at the line, during an incident: the inference service keeps the previous ONNX session in memory —
`POST /v1/admin/model:rollback` (permission `model.rollback` in `pg_common.authz`: quality engineer, ML engineer or admin; audited). This is immediate but **temporary**: the next GitOps
reconcile restores what git says, so follow up with:

1. Actions → **ml-release** → `rollback-canary` or `rollback-all-lines`, `model_version` = the last good version, reason = incident ID.
   Or `git revert <release commit>` in a PR. Approval by the `model-release` reviewers.
2. Merge. Flux re-applies the previous ConfigMap (its name carries a content hash, so the Deployment rolls to pods loading N-1).
3. Confirm `/v1/model` and the console badge; record the incident.

Fail-safe throughout: a pod whose model is missing or fails the golden self-test never becomes ready; the old pod keeps serving
(`maxUnavailable: 0`); if no pod is ready the line integration must treat it as `NO_VERDICT` (manual review), never PASS.

## Cloud scoring (Azure ML managed online endpoint, optional)

Blue/green with mirrored traffic is described in `ml/endpoints/online/` (see `ml/README.md`). Promotion:
`az ml online-endpoint update -n <ep> --mirror-traffic "green=10"` → compare → `--traffic "blue=0 green=100"`.
Rollback: `--traffic "blue=100 green=0"` (blue is kept until the next release).

## Application releases (Container Apps)

* Every merge to `main` that touches `src/`, `docker/` or `requirements/` runs **apps.yml**: images tagged with the commit SHA,
  rolled out through the Bicep deployment (single revision mode: a new revision replaces the old one once healthy).
* Prod: run apps.yml with `environment=prod` (required reviewers).
* **Rollback**: re-run apps.yml from the last good commit (Actions → apps → select the run → *Re-run all jobs*), or set
  `PG_CONTAINER_IMAGES` to the previous tags and run infra.yml. Container Apps also keeps inactive revisions:
  `az containerapp revision list -n pg-rag-api -g <rg> -o table` then
  `az containerapp revision activate --revision <previous> -n pg-rag-api -g <rg>` for an immediate switch (follow up in git).

## Infrastructure releases

* PR → what-if comment → review → merge → `infra.yml` deploys dev → manual run for prod (approval).
* Rollback = revert the PR and run infra.yml. Note: Bicep (incremental mode) does not delete resources that were removed from
  the template; deletions are a separate, reviewed change.

## Who approves what

| Change | Approver(s) | Recorded in |
|---|---|---|
| Model to shadow / canary / all lines / rollback | quality engineering + ML lead (`model-release` environment) | ml-release audit note artifact + PR + AML model tag |
| App release to prod | platform + product owner (`prod` environment) | Actions run log |
| Infra change to prod | platform team (`prod` environment) + CODEOWNERS | PR + what-if comment |
| Emergency at-line model rollback via API | ML or quality engineer on call | inference audit log |
