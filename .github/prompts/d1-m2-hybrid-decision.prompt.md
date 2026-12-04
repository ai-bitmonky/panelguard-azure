---
name: d1-m2-hybrid-decision
description: Day 1 M2 - complete the hybrid detector + OCR + rules + vision-LLM decision function
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day1/m2_hybrid_design/starter/hybrid_decision.py`. Read the module docstring, the contracts
(`DetectedRegion`, `OcrSpan`, `VlmFinding`, `RuleResult`, `HybridDecision`) and the fixtures in `labs/day1/m2_hybrid_design/fixtures/`.

Fill the three gaps marked `TODO(lab)` in `decide()`:
1. Unknown symbols: label `unknown`, or `symbol:<name>` with `<name>` not in `known_symbols` -> reason `unknown_symbol`
   (component `detector`), and mark the detector as failed.
2. VLM findings with no `cited_region_ids`, or citing a region id that does not exist, are ignored and flagged as
   `vlm_uncited_ignored:<finding_id>`. Others go into `cited`.
3. The outcome: any of document / detector / ocr / rules failed -> REVIEW; else a failed rule -> REJECT; else a VLM concern ->
   REVIEW; else ACCEPT.

Constraints: never multiply confidences; a vision-LLM finding can never produce ACCEPT; every reason keeps `doc_id`, `revision`
and `region_ids` (use the existing `add()` helper). No new imports, no network, no file writes.

Show the code and a short table: fixture -> expected outcome -> why. Do not run anything yet.
