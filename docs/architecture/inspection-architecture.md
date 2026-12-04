# PanelGuard inspection architecture (reference answer, Day 1 Module 1)

> Trainer: show this **after** the teams have presented their own designs. It is one defensible answer, not the only one.
> Status: designed. Bicep builds and lints; nothing here has been deployed to a client tenant.

## 1. The problem in one paragraph

Every solar cell photographed at an EL (electroluminescence) station gets one of four lanes inside the line's takt time:
**PASS** (machine decides alone: good), **STOP** (machine decides alone: defect), **REVIEW** (the machine is not sure: a person
decides) or **NO_VERDICT** (unusable photo, invalid input or a fault: a person decides, never PASS). Users: the operator at
`EL-03`, the quality engineer who owns the criteria (`IC-EL-001` Rev C), the ML engineer, the maintenance planner and the auditor.
A missed defect ships a weak module; a false reject scraps or reworks a good cell and loads the review queue.

## 2. System context

```mermaid
flowchart LR
    OP["Operator<br/>EL station"]
    QE["Quality engineer"]
    MLE["ML engineer"]
    MP["Maintenance planner"]
    AUD["Auditor"]
    PG(["PanelGuard<br/>inspection platform"])
    CAM["Camera + PLC trigger"]
    MES["MES<br/>part and batch genealogy"]
    CMMS["CMMS<br/>work orders - mock in v1"]
    ENTRA["Microsoft Entra ID"]
    GH["GitHub Enterprise<br/>+ Copilot"]
    DOCS["Controlled documents<br/>SharePoint"]
    CAM --> PG
    PG --> CAM
    PG <--> MES
    PG --> CMMS
    OP --> PG
    QE --> PG
    MLE --> PG
    MP --> PG
    AUD --> PG
    ENTRA -.-> PG
    GH -.-> PG
    DOCS --> PG
```

## 3. Zones: what runs where

The shop floor keeps deciding when the cloud link is down. Azure trains, releases, stores and explains.

```mermaid
flowchart LR
    subgraph EDGE["Zone A - shop floor, per line"]
        CAM["Camera + PLC"] --> INF["pg-inference<br/>ONNX Runtime"]
        INF --> CON["pg-console<br/>review queue"]
        INF --> SYNC["edge-sync<br/>store and forward"]
        CON --> SYNC
    end
    subgraph DATA["Zone B - Azure data and ML"]
        EH["Event Hubs"] --> PGSQL["PostgreSQL<br/>Flexible Server"]
        ADLS["ADLS Gen2<br/>raw-images, datasets,<br/>models, audit"] --> AML["Azure Machine Learning<br/>pipelines + registry"]
    end
    subgraph KNOW["Zone C - knowledge and agents"]
        MCP["pg-mcp<br/>behind API Management"]
        AGT["pg-agents-api"] --> MCP
        RAG["pg-rag-api"] --> SRCH["Azure AI Search"]
        AGT --> FDY["Microsoft Foundry<br/>model deployments"]
        RAG --> FDY
    end
    SYNC -- "events" --> EH
    SYNC -- "images" --> ADLS
    AML -. "approved model<br/>via GitOps" .-> INF
    PGSQL -- "records" --> MCP
```

Platform and governance (Zone D) spans all zones: Microsoft Entra ID (app roles, managed identities, workload identity federation
for GitHub Actions), Key Vault (RBAC mode), VNet + private endpoints + private DNS, Azure Policy, Defender for Cloud, Azure Monitor
/ Application Insights (OpenTelemetry), managed Prometheus + Grafana at the edge, GitHub Enterprise environments with required
reviewers. See [security-governance.md](security-governance.md).

| Zone | Azure service (production) | Runs offline in class as |
|---|---|---|
| A edge runtime | Azure Arc-enabled Kubernetes (K3s or AKS Edge Essentials) + Azure IoT Operations (MQTT broker, OPC UA to PLC). Small sites: Azure IoT Edge modules | `python -m uvicorn pg_inference.app:app` |
| A inference | ONNX Runtime container `pg-inference`, rolled out by GitOps (Flux) | same code, CPU |
| B images, audit | ADLS Gen2, containers `raw-images`, `curated`, `datasets`, `models`, `audit` (time-based retention on `audit`) | local folders |
| B records | Azure Database for PostgreSQL Flexible Server | SQLite |
| B training + registry | Azure Machine Learning (GPU cluster scale-to-zero, pipeline jobs, MLflow, model registry) | local CPU smoke run, MLflow file store |
| B events | Event Hubs `inspection-events` | JSONL |
| C knowledge | Azure AI Search, Azure AI Document Intelligence, Foundry model deployments | BM25 + local dense + `StubLLM` |

## 4. Inline inspection: one cell, end to end

```mermaid
sequenceDiagram
    autonumber
    participant PLC as PLC + camera
    participant INF as pg-inference
    participant CON as pg-console
    participant OP as Operator
    participant SYNC as edge-sync
    PLC->>INF: POST /v1/inspect (InspectionRequest)
    INF->>INF: validate, decode, quality gate
    alt photo unusable and attempt < 2
        INF-->>PLC: reshoot
    else photo unusable at attempt 2, or any fault
        INF->>CON: NO_VERDICT task
    else photo usable
        INF->>INF: preprocess, model, calibrated score, policy
        INF-->>PLC: PASS or STOP via MQTT
        INF->>CON: REVIEW task when score is between gates
    end
    OP->>CON: decide pass or stop
    CON-->>PLC: disposition
    INF->>SYNC: InspectionResult + image
    CON->>SYNC: ReviewTask decision
```

MQTT topic for results: `pg/<site>/<line>/<station>/result`, payload = `InspectionResult` JSON (`pg_common.schemas`).

## 5. The three-lane decision

```mermaid
flowchart LR
    Q{"Photo usable?<br/>input valid?<br/>model healthy?"}
    Q -- "no" --> NV["NO_VERDICT<br/>a person decides"]
    Q -- "yes" --> S{"Calibrated score s<br/>gates low and high<br/>per variant"}
    S -- "s < low" --> P["PASS"]
    S -- "low <= s < high" --> R["REVIEW<br/>a person decides"]
    S -- "s >= high" --> ST["STOP"]
```

Gates are chosen on **validation** data, per product variant (`mono`, `poly`): `low` keeps the defect escape rate under the agreed
limit; `high` keeps the precision of the stop pile above its target. See [ADR-003](../adr/ADR-003-three-lane-policy.md).

## 6. Latency budget (from line speed)

Reference line: **30 cells/min**. Takt per cell = 60 000 ms ÷ 30 = **2 000 ms**. Design budget for decide + publish:
**p95 ≤ 300 ms**, so a reshoot (a second capture and decision) still fits inside the takt time with margin (2 × 300 ms = 600 ms).

| Step | Budget p95 (ms) | Note |
|---|---|---|
| capture + transfer | 40 | camera to edge PC |
| decode + quality gate | 10 | |
| preprocess | 10 | same `Preprocessor` object as training |
| inference | ≤ 40 on GPU | CPU figures: use the measured numbers in [`docs/evidence/EVIDENCE.md`](../evidence/EVIDENCE.md) and the Day 5 M4 latency benchmark (`python -m pg_inference.bench`), labelled with the hardware |
| calibration + policy | 2 | |
| publish (MQTT + record) | 10 | |
| **sum of named steps** | **112** | |
| headroom to 300 | 188 | GC pauses, queue, retries |

Measure on the client's hardware before committing: p50/p95/p99 under line-rate replay, warm-up time after a model swap, CPU/GPU
load at 1× and 3× line speed.

Sizing formulas (fill in with client figures):
* storage per day = cells per day × average image size × number of attempts; retention = classification table in
  [data-classification-retention.md](../governance/data-classification-retention.md).
* review staffing = cells per shift × review rate ÷ reviews one person clears per hour.

## 7. Trust boundaries and the human decision

```mermaid
flowchart LR
    subgraph OT["OT network"]
        PLC["PLC + camera"]
    end
    subgraph EDGEK["Edge cluster"]
        INF["pg-inference"]
        CON["pg-console"]
    end
    subgraph AZ["Azure private network"]
        SVC["Data, ML, knowledge services"]
    end
    subgraph USERS["User devices"]
        BR["Browser<br/>Entra sign-in"]
    end
    PLC -- "OPC UA / MQTT<br/>TB1" --> INF
    INF -- "outbound only, TLS<br/>TB2" --> SVC
    BR -- "Entra token<br/>TB3" --> CON
    BR -- "Entra token<br/>TB3" --> SVC
```

| Boundary | What crosses | Control |
|---|---|---|
| TB1 OT ↔ edge | trigger, photo, lane to PLC | Azure IoT Operations broker with X.509 / service-account auth, Kubernetes NetworkPolicy, request validation (Day 1 M1) |
| TB2 edge ↔ Azure | events, images, model downloads | outbound only, private endpoints / Arc gateway, managed identity, model signature + golden self-test before activation |
| TB3 users ↔ apps | review decisions, questions, approvals | Entra ID sign-in, app roles, Conditional Access, server-side `authz` checks |
| Untrusted content | document text, tool outputs, OCR | treated as data: never grants permission, Prompt Shields + code checks |

**Human vs automated decision.** The machine may decide alone only on a healthy, scored path with the score outside the review
band. Everything else (REVIEW, NO_VERDICT) is a person's decision, captured as a provisional label. Approving a release, a label
change or a work order is always a named person.

## 8. Training is separate from inference

```mermaid
flowchart LR
    A["Images + labels<br/>ADLS Gen2"] --> B["Audit + group split<br/>frozen manifest"]
    B --> C["Train + evaluate<br/>Azure ML GPU cluster"]
    C --> D{"Release gate"}
    D -- "fail" --> X["Rejected<br/>report kept"]
    D -- "pass" --> E["Model registry<br/>candidate"]
    E --> F["Shadow, canary,<br/>production at the edge"]
    F -- "reviews + audit samples" --> A
```

* Different compute (GPU cluster that scales to zero vs edge PC), different identities (`id-ml-*` vs `id-inference-*`), different
  release cadence. A training job can never write into the serving path; only an approved promotion changes what the edge runs.
* The frozen test manifest is never fed back with new labels. Reviewer labels go into the **next** dataset version.
* Release stages: [release-lifecycle.md](release-lifecycle.md).

## 9. Scaling, queues and backpressure

* One `pg-inference` replica per station keeps latency predictable; the review console and edge-sync scale separately.
* Queue depth over the limit → **slow-the-line signal** to the PLC (OPC UA), never silent drops and never auto-PASS to catch up
  (Day 1 M4 `failure_routing.py`).
* Model warm-up at load, golden self-test before switching, previous session kept warm for instant rollback.
* Resource limits per container (CPU/GPU, memory) so that a sync backlog cannot starve inference.

## 10. Where an LLM is and is not used

Not in the PASS/STOP path: that is a calibrated image classifier plus deterministic policy code. LLMs answer knowledge questions
over approved documents (with citations or abstention) and word investigation reports. See
[ADR-005](../adr/ADR-005-where-llm-is-used.md).

Related: [ADR-001 task type](../adr/ADR-001-task-type.md) · [ADR-002 edge vs cloud](../adr/ADR-002-edge-vs-cloud-inference.md)
· [ADR-003 three lanes](../adr/ADR-003-three-lane-policy.md) · [ADR-008 identity + network](../adr/ADR-008-keyless-identity-private-networking.md)
