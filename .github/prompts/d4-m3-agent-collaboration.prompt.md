---
name: d4-m3-agent-collaboration
description: Day 4 M3 - complete the deadline rule and the conflict-escalation rule of the investigation agent
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day4/m3_agent_to_agent/starter/collaboration.py`. Read `src/pg_agents/a2a/agents.py` (how the
InvestigationAgent calls the two rules) and `src/pg_agents/a2a/bus.py` (error message payloads: `code`, `message`, `retryable`).

Fill the two gaps marked `TODO(lab)`:
1. `deadline_rule(reply, attempt, max_attempts)`: "use" for `reply.kind == "result"`; "retry" only when `reply.kind == "error"`,
   `reply.payload["retryable"]` is true and `attempt < max_attempts`; otherwise "escalate".
2. `conflict_rule(result)`: return "criteria conflict: <joined conflicts>" when `result["conflicts"]` is not empty; return
   "no usable criterion (<abstain_reason or 'no citation'>)" when `result["abstained"]` is true or there are no citations;
   otherwise None. The agent must never choose between revisions.

Constraints: no loops, no sleeps, no new imports, no network. Show the diff; do not run anything.
