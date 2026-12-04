# Transfer exercise — reference answer (hypothetical variant)

> The variant and its line speed below are **hypothetical inputs for the exercise**; the arithmetic follows from them.

New variant: **half-cut mono cells**. Each module has twice as many (smaller) cells; module rate on the line is unchanged. A new
cell supplier's quality agreement is restricted to the `supplier-quality` group.

| Question | Reference answer |
|---|---|
| New takt time per cell | 30 → 60 cells/min (twice the cells at the same module rate) → 60 000 ÷ 60 = **1 000 ms** per cell |
| Does the budget still fit? | Decide + publish p95 ≤ 300 ms; with one reshoot 600 ms < 1 000 ms: yes, but headroom halves. Re-measure p95 at 2× rate on the edge PC; check GPU/CPU load and queue depth limits |
| Gates for the new variant | none validated. Until they are: the validator rejects the variant (`product_variant.unknown`) → NO_VERDICT → person. Never reuse `mono` gates |
| Data and acceptance sample | collect and double-label half-cut images (busbar layout and crack look-alikes differ); split by module/batch/time; acceptance n from `sample_size.py` (e.g. observed 98% needs ≥ 203 held-out images for a lower bound above 95%) |
| Task type | stays image-level classification (ADR-001) unless the busbar-contact rule must be measured automatically |
| Governance | new restricted document for the supplier's limits → `acl_groups = [supplier-quality]`; new matrix rows for its owner; the agent still cannot read it |
| Release path | train with the new variant → gate per variant → shadow on one line producing the variant → canary → production; quality engineer approves each step |
| Failure-table changes | backlog limit and backpressure threshold re-sized for 2× rate; review staffing re-computed (cells/shift × review rate ÷ reviews per hour) |
| ADR to revise | ADR-002 (latency headroom at 2× rate) and ADR-003 (per-variant gates); record the new assumptions and a review date |
