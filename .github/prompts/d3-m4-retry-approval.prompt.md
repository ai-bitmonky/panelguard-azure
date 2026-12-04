---
name: d3-m4-retry-approval
description: Day 3 M4 - bounded retry for retryable tool errors and an approval check bound to the proposal hash
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day3/m4_reliability_approval/starter/reliability_lab.py`.

1. `call_with_retry(call, max_retries=2)`: call once; retry only while `result.error.retryable` is true; at most
   `max_retries` extra attempts; return `(last_result, attempts)`. Errors like `not_authorised` and `invalid_input` are
   never retried. No sleeping longer than 0.1 s.
2. `approval_matches(proposal, approval)`: return `(False, reason)` unless `approval.decision == "approve"`, the
   proposal ids match, and `approval.proposal_hash == proposal.content_hash()` (computed now, not cached). Else
   `(True, reason)`. Do NOT use `approval.approver_roles`: roles are checked from the directory in `gate`.

No new imports, no file or network access. Show the code; do not run it. I will review it and then run
`PG_LAB_TARGET=starter python -m pytest labs/day3/m4_reliability_approval -q`.
