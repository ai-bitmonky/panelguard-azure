# Hybrid ML + LLM architecture for drawings with non-standard features (reference answer, Day 1 Module 2)

> Trainer: show after teams present their revised hybrid diagrams. Code: `labs/day1/m2_hybrid_design/solution/hybrid_decision.py`.

## 1. The changed case

Before a new module variant reaches the line, quality checks its **module layout drawing** (a scanned PDF page): required symbols
present (polarity +, polarity −, ground), callout values inside the drawing's limits, and the drawing revision equal to the
revision that is effective today. Most symbols are standard. Some suppliers add symbols we have never seen.

A single image classifier cannot do this: it gives one label per image, cannot read a number, cannot say *where* a symbol is and
has no notion of revision. Each component below is added because one new requirement needs it - and only then.

| New requirement | Component it justifies | Why not a simpler one |
|---|---|---|
| Find symbols and callouts and say where they are | YOLO-style **object detector** | image-level classifier gives no location |
| Read callout values and the title block | **OCR / layout model** (Azure AI Document Intelligence, layout) | detector sees shapes, not digits |
| Check values against limits, required symbols, revision | **deterministic rules** (plain code) | rules are exact, testable and auditable |
| Say something useful about an **unfamiliar** symbol for the expert | **vision LLM** (Foundry model deployment), advisory only | rules and detector have no class for "never seen" |

## 2. The flow

```mermaid
flowchart LR
    IMG["Drawing page<br/>doc id + revision"] --> DET["Detector<br/>DetectedRegion"]
    IMG --> OCR["OCR / layout<br/>OcrSpan"]
    DET --> RUL["Deterministic rules<br/>RuleResult"]
    OCR --> RUL
    DET -- "unknown symbol only" --> VLM["Vision LLM<br/>VlmFinding, advisory"]
    RUL --> DEC{"decide()"}
    DET --> DEC
    OCR --> DEC
    VLM --> DEC
    DEC -- "all inputs trusted,<br/>rules pass" --> ACC["ACCEPT"]
    DEC -- "trusted inputs,<br/>a rule fails" --> REJ["REJECT"]
    DEC -- "unknown, unreadable,<br/>low confidence, wrong revision,<br/>VLM doubt" --> REV["REVIEW<br/>expert"]
```

## 3. Typed contracts (from the lab code)

| Contract | Fields | Produced by |
|---|---|---|
| `DetectedRegion` | `region_id`, `label` (`symbol:<name>`, `callout:dimension`, `title_block`, `unknown`), `bbox`, `confidence`, `detector_version` | detector |
| `OcrSpan` | `span_id`, `text`, `bbox`, `confidence`, `region_id`, `ocr_version` | OCR |
| `VlmFinding` | `finding_id`, `region_ref`, `interpretation`, `cited_region_ids`, `verdict_hint`, `self_reported_confidence`, `model_version` | vision LLM |
| `RuleResult` | `rule_id`, `passed`, `inputs`, `message`, `region_ids` | rules |
| `HybridDecision` | `outcome` ACCEPT / REJECT / REVIEW, `reasons[]` (each with `doc_id`, `revision`, `region_ids`), `failed_components`, `flags`, `policy_version` | `decide()` |

Every contract forbids unknown fields (`extra="forbid"`): a component that starts sending something new fails loudly.

## 4. Escalation logic (the order matters)

1. Drawing revision ≠ effective revision → REVIEW (`revision_mismatch`).
2. Any detector box below the **detector's own** validated gate → REVIEW, naming the regions.
3. Any symbol not in the approved symbol library → REVIEW (`unknown_symbol`), even if the vision LLM is confident.
4. Any OCR span below the **OCR's own** gate or empty → REVIEW (`unreadable_text`).
5. A VLM finding that cites no existing region → **ignored** and flagged (`vlm_uncited_ignored`).
6. No rule evaluated → REVIEW. Nothing but passing rules may produce ACCEPT.
7. Inputs trusted and a rule fails → REJECT. A VLM saying "conforms" cannot overturn it (flagged).
8. Inputs trusted, rules pass, a cited VLM finding says "nonconforming" or "unsure" → REVIEW (`vlm_rule_conflict`).
9. Otherwise ACCEPT.

**Component confidence is not system correctness.** The decision never multiplies confidences (0.95 × 0.95 × 0.95 ≈ 0.86 tells
you nothing about whether the system is right). Each component must clear its own threshold, set from its own validation report,
and the decision says which one failed.

## 5. Evaluate components separately, then once end to end

| Component | Metric | Evaluation set |
|---|---|---|
| Detector | per-class recall and precision at the chosen gate, mAP@0.5 for comparison; recall on the "unknown" class | labelled drawing pages, split by supplier and drawing family |
| OCR | character error rate on callouts; exact-match rate on numeric values and revision letters | callout crops with typed ground truth |
| Rules | unit tests: one test per rule and per boundary value | synthetic inputs |
| Vision LLM | agreement with experts on unfamiliar symbols; citation validity rate (every claim cites a real region) | expert-annotated unfamiliar symbols |
| **End-to-end acceptance test** | outcome agreement with expert decision; **zero** wrong ACCEPTs on the reject set; REVIEW rate | frozen set of complete drawings, including each fixture type in `labs/day1/m2_hybrid_design/fixtures/` |

The end-to-end test is the release gate. A component improvement that worsens the end-to-end result is not released.

## 6. Azure mapping

* Detector: trained in Azure Machine Learning, served from the same ONNX Runtime container pattern as `pg-inference`.
* OCR: Azure AI Document Intelligence (layout model) inside a private endpoint; results stored with the page and revision.
* Vision LLM: a Foundry model deployment called with a managed identity; prompt + model version logged; Prompt Shields on any
  text read from the drawing (drawing text is untrusted data).
* Rules + `decide()`: plain Python in the application, versioned in Git, owned by quality engineering via CODEOWNERS.
* Expert REVIEW: the same review console as inline inspection, with the cited regions highlighted.

Related: [ADR-004 hybrid components](../adr/ADR-004-hybrid-components.md) · [ADR-005 where an LLM is used](../adr/ADR-005-where-llm-is-used.md)
