# Data classification and retention

> Retention periods are a **client records-management decision**: this table lists what drives each one and where it is enforced.
> Fill the "Retention (client to set)" column with the client's records owner. Do not invent periods.

Classification levels used here: **public**, **internal** (all employees), **confidential** (need to know within the project),
**restricted** (named group only).

| Data | Example | Store (Azure) | Classification | Retention driver | Retention (client to set) | Enforced by | Delete / export |
|---|---|---|---|---|---|---|---|
| Raw EL images | `raw-images/PUNE-01/L2/EL-03/2026/11/28/C-0042-17_1.png` | ADLS Gen2 `raw-images` | confidential | product traceability and warranty claims; training value | | lifecycle management policy (cool → archive tiers); soft delete (14 days default in `infra/modules/storage.bicep`) | records owner approves deletions |
| Curated / dataset images | dataset version `el-cells/3` | ADLS `curated`, `datasets` | confidential | reproducibility of every released model | at least as long as any model trained on it is in use or under audit | manifest references; no delete while a `ModelRecord` points to it | ML lead + records owner |
| Inspection records | `InspectionResult` rows | PostgreSQL Flexible Server | confidential | traceability, quality records | | backup retention + archive export | records owner |
| Review decisions and labels | `ReviewTask`, label rows | PostgreSQL | confidential | quality records; label lineage | | same | records owner |
| Models and records | `models/panelguard-clf/7/model.onnx`, `record.json` | ADLS `models`, Azure ML registry | confidential | which model made which decision | as long as any decision it made is retained | registry stage `archived`, never deleted while referenced | ML lead |
| Audit events | `AuditEvent` JSONL with hash chain | ADLS `audit` (time-based retention, created unlocked) + Log Analytics | confidential | compliance, investigations | longest of the above | immutability policy (locking is irreversible: records owner decides) | not deletable during retention |
| Criteria documents | `IC-EL-001` Rev B/C, `SOP-EL-010` | source system (SharePoint) + Azure AI Search index | internal | document control | follows the source | index rebuilt from source; superseded revisions flagged | document control |
| Restricted supplier agreement | `SQA-PV-007` | source system + index with `acl_groups = [supplier-quality]` | restricted | contract | follows the contract | security filter; group membership in Entra ID | supplier quality manager |
| Traces and logs | OpenTelemetry spans | Application Insights / Log Analytics | internal (redacted) | troubleshooting | workspace retention setting | `redact()` before export; workspace retention | platform owner |
| Prompts | `investigator/4` | Git (versioned) | internal | reproducibility of LLM outputs | life of the repository | branch protection, CODEOWNERS | — |
| Telemetry and maintenance log | exposure_ms, lens cleaning dates | PostgreSQL / Event Hubs | internal | maintenance history | | | maintenance manager |

Rules that apply to every row:
* Encryption at rest (platform-managed keys by default; customer-managed keys if the client requires) and TLS 1.2+ in transit.
* No personal data in images. People appear only as Entra object ids / user ids in records.
* Classroom: only synthetic data from this repository. ELPV images are CC BY-NC-SA 4.0 (non-commercial) and are never committed.
