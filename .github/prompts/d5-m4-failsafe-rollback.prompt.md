---
name: d5-m4-failsafe-rollback
description: Day 5 M4 - fail-safe lane decision and the rollback call for the inspection service
agent: agent
argument-hint: "[path to starter file]"
---
You are helping a team at an industrial AI bootcamp. Work only in `labs/day5/m4_serving_mlops/starter/lab_m4.py`.

Goal: complete the two functions marked `TODO(lab)`:
1. `decide(score, variant, thresholds, quality_ok, error=None) -> Lane`
   - Return `Lane.NO_VERDICT` when: `error` is set; `quality_ok` is False; `score` is None, NaN, infinite or outside
     [0, 1]; there are no gates for the variant and no `"*"` gates; or the chosen gates are broken (low > high).
     NEVER return `Lane.PASS` in any of these cases.
   - Otherwise use the variant's own `Thresholds`, else the `"*"` pair: `score >= high` -> STOP, `score < low` -> PASS,
     else REVIEW.
2. `rollback(client, registry, principal_id, reason, registry_too=False) -> dict`
   - `client.post("/v1/admin/model:rollback", {"reason": reason}, principal=principal_id)`; if the status is not 200,
     raise `RuntimeError` with the status and the response text.
   - If `registry_too`, also call `registry.rollback(MODEL, known_principals()[principal_id], reason=reason)`.
   - Return `{"service": <response json>, "registry": <new production version or None>}`.

Rules:
- Read `src/pg_common/schemas.py` (`Lane`, `Thresholds`), `src/pg_vision/policy.py` and `src/pg_inference/app.py` first.
- Change nothing else. No new dependencies. No retries that hide a refusal.

Show me the code and explain each branch in one line. Do not run any command: we review before we run.
