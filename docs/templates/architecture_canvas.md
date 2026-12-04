# Architecture canvas (one page, 15 minutes)

Team: ____________  Version: v1 / v2 (after M3) / final (after M4)

Draw the boxes on the whiteboard; fill this table so every box has a reason.

| Block | What you chose (service / component) | Why (constraint it answers) | Where it runs (edge / Azure / user) |
|---|---|---|---|
| Sources (camera, PLC, MES, documents) | | | |
| Ingestion (how photos and metadata arrive) | | | |
| Validation (what is rejected at the door) | | | |
| Storage: images | | | |
| Storage: records, labels, metadata | | | |
| Training (where, on what data versions) | | | |
| Model registry + release gate | | | |
| Inference (where, latency) | | | |
| Decision policy (lanes, thresholds) | | | |
| UI: review console | | | |
| Monitoring + drift | | | |
| Feedback (labels back into the next dataset version) | | | |

## Trust boundaries

| Boundary (from → to) | What crosses | Control |
|---|---|---|
| | | |
| | | |
| | | |

## Human vs automated decisions

| Decision | Automated? | Who decides when not | How it is recorded |
|---|---|---|---|
| PASS / STOP for a clear cell | | | |
| Uncertain cell | | | |
| Unusable photo | | | |
| Release a new model | | | |
| Change a label | | | |

## Missing inputs / assumptions to confirm with the client

1. ____________
2. ____________
3. ____________
