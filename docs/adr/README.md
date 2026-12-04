# Architecture decision records

Format: [../templates/adr_template.md](../templates/adr_template.md). Status of all: *Accepted (reference design)*. Each ADR names
its review trigger; the 30/60/90-day transfer plan (`labs/capstone/transfer_plan_30_60_90.md`) revisits all of them on client data.

| ADR | Decision |
|---|---|
| [ADR-001](ADR-001-task-type.md) | Image-level classification first; detection / segmentation / anomaly detection only when a requirement justifies them |
| [ADR-002](ADR-002-edge-vs-cloud-inference.md) | Inline inference at the edge (ONNX Runtime on Arc-enabled Kubernetes); cloud endpoint for shadow tests and non-line work |
| [ADR-003](ADR-003-three-lane-policy.md) | Three-lane decision with abstention (PASS / STOP / REVIEW + NO_VERDICT) and what "accuracy" means in acceptance |
| [ADR-004](ADR-004-hybrid-components.md) | Hybrid drawing check: detector + OCR + rules decide; vision LLM advisory only |
| [ADR-005](ADR-005-where-llm-is-used.md) | Where an LLM is used and where it is not |
| [ADR-006](ADR-006-agent-framework.md) | Microsoft Agent Framework for the bounded workflow; LangGraph as portable alternative |
| [ADR-007](ADR-007-rag-store-azure-ai-search.md) | Azure AI Search as the RAG store, with document-level security filters |
| [ADR-008](ADR-008-keyless-identity-private-networking.md) | Keyless identity and private networking |
