# ADR-007 RAG store: Azure AI Search with document-level security filters

| Field | Value |
|---|---|
| Status | Accepted (reference design) |
| Deciders | platform owner, quality engineer, information security |
| Review trigger | GA of built-in Entra document-level ACLs in Azure AI Search; corpus size growth |

## Context
Criteria documents have revisions (`IC-EL-001` Rev B superseded, Rev C effective) and one restricted document (`SQA-PV-007`,
group `supplier-quality`). Exact terms (busbar, 10 mm) and paraphrases both matter. Answers need citations.

## Options
1. Azure AI Search: hybrid BM25 + vector, semantic ranker, filterable `acl_groups`, `revision`, `superseded`, `product_family`.
2. Vector-only store.
3. PostgreSQL with pgvector.

## Decision
Option 1. Security trimming with a mandatory OData filter built from the caller's Entra groups (security filters work on any API
version; built-in Entra document-level ACLs are newer - use them once GA in the client's region). Layout extraction of PDFs with
Azure AI Document Intelligence. Keyless access with managed identity.

## Rejected alternatives
* Vector-only: weak on exact terms and numbers; no built-in hybrid ranking.
* pgvector: possible, but we would build hybrid ranking, semantic reranking and security trimming ourselves.

## Assumptions
* Group membership in the token is complete (or fetched via Microsoft Graph for users with many groups).

## Consequences
* The ACL filter is applied before retrieval and cannot be switched off by the caller; tests prove `SQA-PV-007` never reaches
  `op.asha`.
