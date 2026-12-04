# Day 1 review checklist (trainer, inside Module 4)

A design passes when failure behaviour, permissions and recovery are **explicit**, not because its diagram has many components.

| # | Check | Pass when | Team A | Team B | Team C | Team D |
|---|---|---|---|---|---|---|
| 1 | Decision and users | user, decision and cost of miss vs false reject stated | | | | |
| 2 | Accuracy definition | correct ÷ all evaluated; REVIEW/NO_VERDICT shown; class counts | | | | |
| 3 | Limits | escape, false-reject, review-rate and latency limits named (values or "to agree with ___") | | | | |
| 4 | Latency budget | takt arithmetic correct; split adds up; reshoot fits | | | | |
| 5 | Task type | choice matches labels and need for location; LLM role justified or excluded | | | | |
| 6 | Edge vs cloud | line keeps deciding when the cloud is down | | | | |
| 7 | Trust boundaries | OT/edge/Azure/users + untrusted content marked | | | | |
| 8 | Training vs inference | separate compute, identity and release path; frozen test set | | | | |
| 9 | Hybrid components | each component tied to a requirement; per-component gates; no multiplied confidences | | | | |
| 10 | Evidence lineage | doc id + revision + region ids on every claim | | | | |
| 11 | Governance matrix | all eight actors; enforcement points are code + Azure, never prompts | | | | |
| 12 | Agent boundary | read + propose only; approval bound to proposal | | | | |
| 13 | Failure table | covers the M4 scenarios; no fault path to PASS; bounded retries | | | | |
| 14 | Backpressure | slow-the-line signal; no drops, no auto-PASS | | | | |
| 15 | Release / rollback | stages, owners, measurable triggers, rollback time | | | | |
| 16 | ADR revised | M4 change reflected in a revised ADR with assumptions | | | | |
| 17 | Code | starters pass tests; reviewed before run (ask: "what did you reject from Copilot?") | | | | |

Corrective feedback: write the **one** most important gap per team on the whiteboard before Day 2 starts.
