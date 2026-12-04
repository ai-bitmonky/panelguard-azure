# Failure table — PanelGuard reference (filled)

> Trainer answer key. Matches `solution/failure_routing.py` (inline path) and the error-handling matrix of the architecture spec.
> Numeric limits are workshop values from `RoutePolicy` and `SOP-EL-010`; confirm the rest with the client.

| Failure | Detection | Safe behaviour | Retry limit | Escalation | Recovery | Owner |
|---|---|---|---|---|---|---|
| Blurred / dark / blank / corrupt photo | quality gate (mean, contrast, sharpness), decode error | reshoot; then NO_VERDICT → operator | 2 photos (`SOP-EL-010`) | operator; rising rate → maintenance (lens, exposure) | lens cleaned / exposure fixed; NO_VERDICT rate back to normal | operator / maintenance planner |
| Unknown object or unknown variant | validator (`product_variant.unknown`), out-of-distribution check | NO_VERDICT; never scored with another variant's gates | none | quality engineer | variant validated and gates added | quality engineer |
| Missing metadata (part, module, batch) | validator | NO_VERDICT; image kept, record flagged | none | operator → MES owner | MES feed fixed | MES owner |
| Inaccessible evidence (image URI unreadable) | fetch error, hash mismatch | NO_VERDICT; no decision without the bytes | 1 fetch retry | platform on-call | storage / network fixed | platform owner |
| Invalid model output (NaN, out of range, wrong shape) | output schema check | NO_VERDICT + alert | none | ML engineer | model rolled back if repeated | ML engineer |
| Model load failure / corrupt file | readiness probe, golden self-test, sha256 | previous model keeps serving; new one not activated | none | ML engineer | fix artefact, re-release | ML engineer |
| Inference timeout | per-call deadline | bounded retry with jitter, then NO_VERDICT | 2 retries inside the takt budget | platform on-call | capacity or model size fixed | platform owner |
| Rate limit (cloud API, HTTP 429) | status code + `Retry-After` | retry after the larger of backoff and `Retry-After`, then escalate | 2 | platform on-call | quota raised / load spread | platform owner |
| Model / API outage | circuit breaker open | ESCALATE; all cells NO_VERDICT → manual review; line rate per SOP | none (fail fast) | platform on-call + shift supervisor | service restored; backlog cleared | platform owner |
| Edge ↔ cloud link down | sync heartbeat | edge keeps deciding; store-and-forward buffer | continuous | platform owner if buffer passes its alarm level | sync drains; zero lost records checked | platform owner |
| PLC / MQTT broker down | publish failure, broker health | line interlock: no PASS without a delivered result | reconnect loop | shift supervisor | broker restored | OT owner |
| Processing backlog | review queue depth / inference queue depth | BACKPRESSURE: slow-the-line signal; never drop, never auto-PASS | — | shift supervisor | queue under limit | shift supervisor |
| Review console down | health check | cells stay in NO_VERDICT / REVIEW buffer; line slows if buffer full | — | platform on-call | console restored | platform owner |
| Unauthorised record request | `authz` deny | DENY + audit event | none | security owner on repeated denies | — | security owner |
| Suspicious tool output / prompt injection | Prompt Shields, pattern checks, schema validation | content quarantined as data; NO_VERDICT / workflow escalates; no permission change | none | security owner | source document fixed or removed | security owner |
| Attempt to bypass review | API rejects `force_lane` / out-of-band disposition | DENY + audit; part stays in REVIEW | none | quality engineer | — | quality engineer |
| Approval mismatch (proposal changed) | hash comparison | refuse execution; audit | none | maintenance planner | re-approve the new proposal | maintenance planner |
| Drift alarm | PSI on image stats and scores; review-rate guard-rail | widen review band or pause automation (all cells to REVIEW) | — | ML engineer + quality engineer | root cause fixed or model retrained and released | ML engineer |
| Bad release | audit-sample escape rate, latency, review-rate spike | rollback to previous production (warm) | — | quality engineer / ML on-call | incident note; cases added to regression set | quality engineer |
