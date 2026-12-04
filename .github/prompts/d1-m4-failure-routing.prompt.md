---
name: d1-m4-failure-routing
description: Day 1 M4 - complete fail-safe routing for failure scenarios (retry with jitter, backpressure, escalation)
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day1/m4_failure_scenarios/starter/failure_routing.py`. Read the module docstring, `RoutePolicy`, `Event`,
`Outcome` and `labs/day1/m4_failure_scenarios/scenarios.json`.

Fill the three gaps marked `TODO(lab)`:
1. `backoff_ms`: exponential backoff with full jitter, capped at `policy.max_backoff_ms`, using the `rng` argument.
2. Backpressure: queue depth over `policy.max_queue_depth` -> `BACKPRESSURE`, lane NO_VERDICT, `signal="slow_line"`,
   `escalate_to="shift_supervisor"`, `audit=True`.
3. Transient model faults (`timeout`, `rate_limited`): bounded RETRY using `backoff_ms` (respect `retry_after_ms` for rate limits),
   then ESCALATE with lane NO_VERDICT to `platform_on_call` with `audit=True`.

The one rule: PASS and STOP come only from a healthy, scored, authorised path. No fault may ever produce PASS or STOP.
No new imports, no sleeps, no network, no file writes.

Show the code, then explain what happens on the line for each of the 17 scenarios in one line each. Do not run anything yet.
