# Component selection matrix

Tick the components your design uses and write the requirement that justifies each. A component without a requirement is removed.

| Component | Justified when | Relative cost | Relative latency | Typical failure mode | Evaluation metric | Used? Requirement |
|---|---|---|---|---|---|---|
| Image classifier | one decision per image; image-level labels exist | low | low | look-alikes (poly grain vs crack); silent on unseen types | accuracy with class counts, recall per class, calibration error | |
| YOLO-style detector | you need **where** (symbols, defects, callouts) | medium (box labels) | low-medium | misses small objects; unknown class gets a wrong known label | per-class precision/recall, mAP@0.5, recall on "unknown" | |
| Segmentation | a criterion needs exact area or outline | high (mask labels) | medium-high | boundary errors on faint regions | IoU / Dice per class; area error | |
| OCR / layout (e.g. Azure AI Document Intelligence) | values or text must be read (callouts, revision) | low-medium per page | medium | misread characters (1 vs I); low contrast scans | character error rate; exact-match on numbers and revision | |
| Deterministic rules | the requirement can be written as a check | very low | very low | wrong or outdated rule; bad inputs | unit tests per rule and boundary | |
| Vision LLM | interpret something no other component has a class for; advisory only | high per call | high | confident but uncited claims; steered by text in the image | expert agreement; citation validity rate | |
| Anomaly detection | unseen defect types matter; many good samples | medium | low-medium | flags harmless variation | recall on held-out anomalies at fixed false-alarm rate | |

PanelGuard drawing case, reference: detector + OCR + rules decide; vision LLM only for unknown symbols, must cite regions
(`docs/adr/ADR-004-hybrid-components.md`).
