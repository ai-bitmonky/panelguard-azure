# Which task type? Decision table for the workshop

Pick the **simplest** task type that meets the requirement. Move right only when a requirement forces you.

| Question about your case | Rules (image statistics) | Image-level classification | Anomaly detection | Object detection (YOLO-style) | Segmentation |
|---|---|---|---|---|---|
| Labels you need | none | one label per image | good images only (+ a few defects to validate) | boxes per defect | pixel masks |
| Do you need **where** the defect is? | no | no (heat map explains, does not measure) | rough map | yes, box | yes, exact outline / area |
| Unknown / never-seen defect types? | no | weak: only classes it was trained on | **yes**: flags "different from good" | no | no |
| Data volume needed | very low | hundreds-thousands of labelled images, less with a pretrained backbone | many good images | many boxed examples | many masks (costly) |
| Latency | lowest | low | low-medium | medium | medium-high |
| Explainability | exact | heat map + calibrated score | anomaly map | boxes | masks |
| Typical use in PanelGuard | quality gate: too dark, blank, blurred | **v1 pass/stop** (ADR-001) | rare / new defect types (planned add-on) | measure crack length vs 10 mm, busbar contact (only when required) | area of dark regions (only if a criterion needs area) |

## Is an LLM needed?

| Task | LLM? | Why |
|---|---|---|
| Pass / stop on an image | **No** | needs a calibrated, measurable, fast, reproducible decision |
| Image quality check | **No** | simple statistics are exact |
| Input validation, access control | **No** | code is testable; prompts cannot enforce |
| Answer "what is the crack limit for poly under Rev C?" | Yes | language over documents, with citations (RAG) |
| Summarise an investigation from facts | Yes | wording only; facts come from tools |
| Interpret an unfamiliar drawing symbol | Advisory only | must cite regions; can only send to an expert |

Rule of thumb: if you cannot write down how you would **measure** the LLM's contribution on a fixed test set, it does not belong on
the decision path.
