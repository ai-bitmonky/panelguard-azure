# Day 1 · Module 2 — Hybrid ML and LLM architecture design

## Outcome
Each team redesigns its flow for drawings with an unfamiliar feature, adding a detector, OCR or a vision LLM **only** where a new
requirement justifies it, with typed contracts, evidence lineage and explicit expert-review routing.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | Change the case: before a new module variant reaches the line, quality checks its **module layout drawing** (scanned PDF): required symbols, callout values within limits, revision = effective revision. A supplier adds a symbol nobody has seen. |
| 10-35 | Teams | Redesign the flow. Fill `component_selection_matrix.md` (which component, which requirement) and one `component_contract.md` per component |
| 35-45 | Trainer | Critique: "which requirement justifies the VLM?", "what happens if OCR misreads 1 as I?", "who can approve?", "what is your system's accuracy if each part is 95%?" |
| 45-55 | Trainer | Copilot demo: the decision function over mock component outputs (`fixtures/`), review before run |
| 55-75 | Participants | Repeat; run the six fixtures; fill `escalation_logic.md` |
| 75-90 | All | Discussion; reference answer |

## Trainer demo with GitHub Copilot

1. Open `starter/hybrid_decision.py`. Walk the contracts top to bottom (2 minutes): `DetectedRegion`, `OcrSpan`, `VlmFinding`,
   `RuleResult`, `HybridDecision`. Point out `extra="forbid"`, `region_id` everywhere and `self_reported_confidence` ("not calibrated").
2. Open one fixture, e.g. `fixtures/04_conflicting_vlm_vs_rule.json`.
3. Copilot Chat, agent mode: **`/d1-m2-hybrid-decision`** (`.github/prompts/d1-m2-hybrid-decision.prompt.md`). The core:

   > Fill the three TODO(lab) gaps in `decide()`: unknown symbols → `unknown_symbol`; VLM findings without valid citations are
   > ignored and flagged `vlm_uncited_ignored:<id>`; outcome order: input-trust failure → REVIEW, failed rule → REJECT, VLM concern →
   > REVIEW, else ACCEPT. Never multiply confidences. A VLM finding can never produce ACCEPT. Show the code; do not run anything.

4. **Review before run:**

| Check | What to look for |
|---|---|
| Logic | the outcome order; nothing but passing rules reaches ACCEPT; an unknown symbol goes to REVIEW even with a confident VLM |
| Confidence handling | no product or average of confidences anywhere; each gate compared separately |
| Evidence lineage | every reason created through `add()` (keeps `doc_id`, `revision`, `region_ids`) |
| File access / network | none in `decide()`; fixtures are read only by `load_case()` |
| Dependencies | pydantic + standard library only |
| Permissions | the VLM output is data: it cannot approve, cannot change thresholds, cannot add rules |

## Participants repeat

1. `python labs/day1/m2_hybrid_design/solution/hybrid_decision.py` — the six fixtures and their outcomes.
2. Fill the gaps in `starter/hybrid_decision.py` with `/d1-m2-hybrid-decision`; review with the checklist.
3. `PG_LAB_TARGET=starter python -m pytest labs/day1/m2_hybrid_design -q` → `26 passed` when all three gaps are filled.

   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1/m2_hybrid_design -q`
4. Edit one fixture and predict the outcome **before** you run it. Example: in `fixtures/01_familiar_drawing.json`, region `R3`
   (`symbol:ground`), change `"confidence": 0.94` to `0.79`. Then run
   `python labs/day1/m2_hybrid_design/starter/hybrid_decision.py`. Case 01 becomes `REVIEW` with
   `component_below_threshold['R3']`, because 0.79 is below the detector gate 0.80.
   Put the value back to `0.94` afterwards, because the tests read the same fixtures.

(Prefix with `PYTHONPATH=src` if you did not run `make setup`; PowerShell: `$env:PYTHONPATH="src"`.)

## Expected output

Captured from `solution/hybrid_decision.py`:

```text
case                           outcome  failed components      decisive reasons
01_familiar_drawing            ACCEPT   -                      all rules passed
02_unfamiliar_symbol           REVIEW   detector,vlm           unknown_symbol['R7']; vlm_rule_conflict['R7']
03_low_ocr_confidence          REVIEW   ocr                    unreadable_text['R4']; rule_failed[]
04_conflicting_vlm_vs_rule     REVIEW   vlm                    vlm_rule_conflict['R3']
                                                               flag vlm_uncited_ignored:F2
05_wrong_revision              REVIEW   document               revision_mismatch[]
06_dimension_out_of_limit      REJECT   -                      rule_failed['R4']
```

Read case 03 carefully: OCR misread "PITCH" as "P1TCH", so the pitch rule cannot find its callout and fails. Because the OCR
component itself failed its gate, the outcome is REVIEW, not REJECT: we do not reject a part on evidence we do not trust.

All fixture values are **synthetic** (drawing `DWG-MOD-60M`, limits and confidences invented for the exercise).

## One justified change
Each team changes **one** component gate in `ComponentThresholds` (e.g. OCR 0.90 → 0.95) and states which validation result would
justify it. Run the fixtures again. Record: old and new value, the evidence you would need, which fixtures changed outcome, and the
effect on expert workload (more or fewer REVIEW cases).

## Discussion and validation (model answers for the trainer)

**Compare a simple classifier with the hybrid design.** A classifier gives one label per page with a score. It cannot say where a
symbol is, cannot read "31.0 mm", cannot check a revision and has no answer for a symbol it was never trained on — it will map it
to the nearest known class with a confident score. The hybrid design costs more (four components, four evaluations, more latency)
but every decision is explainable down to a region and a rule.

**Which new requirement justifies each added component?** Location of symbols and callouts → detector. Reading values and the
revision → OCR/layout. Exact limits, required symbols, revision → deterministic rules (cheapest and most auditable). Interpreting a
never-seen symbol for the expert → vision LLM, advisory only, must cite regions. Nothing else needs the LLM: the familiar drawing
(case 01) is decided without it.

**Component confidence is not system correctness.** Three components at 0.95 do not make a 0.86-correct system or a 0.95-correct
system; the number means nothing at system level. Each component gets its own validated gate and its own metric; the system is
validated end to end on complete drawings, with zero wrong ACCEPTs on the reject set as the release condition.

## Lab output
* Revised hybrid diagram (whiteboard photo; compare with `docs/architecture/hybrid-architecture.md`)
* Component contracts (`component_contract.md`, one per component) and `component_selection_matrix.md`
* Escalation logic (`escalation_logic.md`) + `starter/hybrid_decision.py` passing its tests

## Azure mapping
* Detector: trained in Azure Machine Learning, exported to ONNX, served like `pg-inference`.
* OCR / layout: Azure AI Document Intelligence (layout model) behind a private endpoint, called with a managed identity.
* Vision LLM: a Microsoft Foundry model deployment, keyless; model version and prompt version logged in every trace; Azure AI
  Content Safety Prompt Shields on any text read from the drawing.
* Rules + `decide()`: application code in Git, CODEOWNERS = quality engineering; expert REVIEW in the same review console.

## If it breaks
* `ValidationError ... extra_forbidden` → a fixture has a field the contract does not know: fix the fixture, not the contract.
* Case 02 shows ACCEPT → your unknown-symbol check compares the full label (`symbol:ground`) instead of the name (`ground`).
* Case 04 shows ACCEPT → uncited findings are being dropped but cited "nonconforming" findings are not raising REVIEW.
* `NotImplementedError: lab gap N` → that gap is still open (expected in the starter).

Reference answer: `docs/architecture/hybrid-architecture.md` and `docs/adr/ADR-004-hybrid-components.md`.
