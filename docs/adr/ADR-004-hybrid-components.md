# ADR-004 Hybrid drawing check: detector + OCR + rules decide, vision LLM advises

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | quality engineer, ML engineer, document control |
| Review trigger | unknown-symbol REVIEW share too high for experts; new drawing standard |

## Context
Module layout drawings must be checked for required symbols, callout values within limits, and the effective revision. Some
suppliers add non-standard symbols. See `docs/architecture/hybrid-architecture.md`.

## Options
1. One image classifier on the whole page.
2. Vision LLM reads the page and decides.
3. Detector + OCR + deterministic rules decide; vision LLM only interprets unfamiliar regions, advisory, must cite regions.

## Decision
Option 3. Each component has its own contract (`DetectedRegion`, `OcrSpan`, `VlmFinding`, `RuleResult`), its own validated gate
and its own evaluation. Confidences are never multiplied. Unknown symbol, unreadable text, low component confidence or revision
mismatch → REVIEW. A VLM statement without a cited region is ignored and flagged. Only passing rules can ACCEPT.

## Rejected alternatives
* Classifier: no location, no text, no revision.
* VLM decides: not reproducible, self-reported confidence is not calibrated, can be steered by text on the drawing.

## Assumptions
* An approved symbol library exists and is versioned.
* Experts can review the expected volume of REVIEW cases.

## Consequences
* Separate evaluation per component plus one end-to-end acceptance test (zero wrong ACCEPTs on the reject set).
* The VLM can be swapped or removed without changing the decision logic.
