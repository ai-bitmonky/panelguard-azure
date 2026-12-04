# ADR-002 Inference location: edge for the line, cloud for everything else

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | platform owner, line owner, ML engineer |
| Review trigger | measured latency on client hardware; a site with very reliable WAN; GPU cost review |

## Context
Reference line: 30 cells/min → 2 000 ms per cell. Design budget for decide + publish: p95 ≤ 300 ms so that one reshoot fits.
The line must keep running if the cloud link is down. The PLC talks OPC UA / MQTT on the OT network. Images are large and
confidential.

## Options
1. Edge: ONNX Runtime container on Azure Arc-enabled Kubernetes (K3s or AKS Edge Essentials) with Azure IoT Operations
   (MQTT broker, OPC UA connector); simpler sites: Azure IoT Edge module.
2. Cloud: Azure Machine Learning managed online endpoint called per cell.
3. Hybrid per decision: edge first, cloud second opinion for REVIEW-band cells.

## Decision
Option 1 for every inline decision. Use the cloud endpoint (option 2) for shadow tests of candidates on mirrored traffic, batch
re-scoring and non-line uses. Option 3 stays a later experiment, never on the critical path.

## Rejected alternatives
* Cloud per cell: WAN round trip and outages sit inside the takt time; a link failure would stop the line or force blind passes.
* Hybrid on the critical path: two failure domains for one decision.

## Assumptions
* An industrial PC with a GPU (or a CPU with enough measured headroom) per line is acceptable to OT.
* GitOps (Flux) via Azure Arc is allowed by client IT for rollouts.
* Store-and-forward capacity covers the longest expected link outage.

## Consequences
* Releases go through GitOps rings (see `docs/architecture/release-lifecycle.md`).
* Edge must run the golden self-test and keep the previous model warm for rollback.
* Monitoring needs an edge path: managed Prometheus + Grafana, plus OpenTelemetry to Azure Monitor when online.
