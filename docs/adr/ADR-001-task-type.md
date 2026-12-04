# ADR-001 Task type: image-level classification first

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | quality engineer, ML engineer, line owner |
| Review trigger | first 30 days on client data, or a requirement for defect location / unknown defects |

## Context
Each EL cell image needs a pass/stop decision at line speed. Labels that exist today are **image-level** (defective or not, with
an optional type: `crack`, `dark_area`, `finger_break`). There are no boxes or masks. The decision the line needs is binary; the
operator benefits from a heat map but does not need a measured defect outline to act. The acceptance criteria (`IC-EL-001` Rev C)
include a crack **length** limit (> 10 mm) and "any crack touching a busbar", which are location-dependent.

## Options
1. Image-level classification (pretrained backbone, fine-tuned) + calibrated score + three-lane policy.
2. Object detection (YOLO-style) of defects.
3. Semantic segmentation of defects.
4. Anomaly detection trained on good cells only (PatchCore / EfficientAD family via Anomalib).
5. Hand-written image rules (thresholds on brightness, edges).

## Decision
Option 1 for v1. Add option 4 as a parallel signal for rare and unseen defect types once a good-only training set is curated.
Add 2 or 3 **only** when a requirement needs location: measuring crack length against the 10 mm limit, the busbar-contact rule,
or rework guidance. Rules (5) stay for image *quality* checks (too dark, blank, blurred), not for defect decisions.

## Rejected alternatives
* Detection / segmentation first: needs box or mask labels we do not have; months of annotation before any baseline.
* Anomaly only: good at "different", weak at "different in a way that matters"; poor at the accept/reject boundary on its own.
* Rules for defects: brittle against poly grain texture, which looks like cracks (`IC-EL-002` look-alikes).

## Assumptions
* Image-level labels can reach expert agreement (kappa ≥ 0.75, target > 0.90) after an adjudication round.
* The smallest reject-able defect spans enough pixels at the chosen input resolution.
* Location-dependent criteria can be handled by REVIEW until a localisation model is justified.

## Consequences
* Fastest path to a measurable baseline and to the three-lane policy.
* Heat maps are explanations, not measurements: do not use them to measure crack length.
* The location-dependent parts of Rev C become a named gap in the 60-day plan.
