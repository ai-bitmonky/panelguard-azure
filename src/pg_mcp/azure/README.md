# Hosting the PanelGuard MCP server on Azure

The classroom runs `python -m pg_mcp` over stdio (VS Code starts it from `.vscode/mcp.json`) or over local streamable
HTTP (`python -m pg_mcp --http :8765`). Nothing here was deployed; this page describes the target design. Check the
current status of each service on Microsoft Learn before you plan a release - MCP support in Azure moves quickly.

## Where the server runs

| Option | When to use it | Notes |
|---|---|---|
| **Azure Functions (Flex Consumption)** with the MCP extension | Small, bursty tool traffic; scale to zero | The Functions MCP extension (MCP tool trigger) is generally available. Hosting a server built with the MCP SDK itself (this code, as a "self-hosted" server) on Functions was in preview when this was written. |
| **Azure Container Apps** | You want this exact container, long-lived streamable-HTTP sessions, private networking | Build the image from this repo, run `python -m pg_mcp --http 0.0.0.0:8080` (without `--dev-principal-header`). Use workload profiles + VNet integration for private access to PostgreSQL. |

## Identity and authorisation

The HTTP transport does not validate Entra ID tokens itself, so in Azure it must run behind Azure Functions built-in
authentication or API Management, and must never be exposed directly.

1. **Authentication** happens before the request reaches Python: Container Apps / Functions built-in authentication
   (Easy Auth) with Microsoft Entra ID, or API Management `validate-jwt`. The server never accepts
   `X-PG-Dev-Principal` outside a laptop - that header exists only for the local lab and is off by default.
2. **Principal mapping**: the validated token claims (`oid`, `roles` = Entra **app roles** named like `Role` values,
   `groups`) become a `Principal` via `pg_mcp.server.principal_from_claims()`.
3. **Authorisation** stays in code: every tool calls `pg_common.authz` (one policy decision point, audited). A tool
   description or a prompt never grants access. Document security trimming uses the Entra group ids in `groups`.
4. **Downstream access** (PostgreSQL, Storage, Azure AI Search) uses the app's **managed identity** with
   `DefaultAzureCredential` - no keys, no connection-string secrets.
5. **No execute tool** is exposed. Executing a work order goes through the approval path in `pg_agents`
   (approval bound to the proposal hash, approver role checked against the directory, four-eyes rule).

## API Management in front

* One API per MCP server, `validate-jwt` for Entra tokens, per-client rate limits and quotas, request size limits.
* Log the operation, caller and latency to Application Insights; do **not** log tool arguments in full (the server
  already redacts them in its own spans with `pg_common.tracing.redact`).
* Private endpoint + internal VNet mode when the tools read plant data.

## Registration and discovery

* Register the server (endpoint, owner, version, auth method, data classification) in **Azure API Center** so teams
  find approved MCP servers in one inventory instead of copying URLs.
* GitHub Copilot in VS Code: add a `"type": "http"` entry to `.vscode/mcp.json` pointing at the APIM URL; VS Code
  handles the Entra sign-in. The stdio entry in this repo stays for offline work.
* A Foundry agent (Foundry Agent Service) or a Microsoft Agent Framework agent connects with its MCP tool support,
  using the agent's own Entra identity (role `agent`: read + propose only, enforced by `authz.AGENT_ALLOWED`).

## Observability

Spans `mcp.tool_call` and `tool.<name>` go to Application Insights when the server calls
`pg_common.tracing.init_tracing(..., exporter="azure")` (needs `azure-monitor-opentelemetry` and
`APPLICATIONINSIGHTS_CONNECTION_STRING`). Audit events (one per call) go to an append-only store (immutable Blob container or PostgreSQL table).

## Pre-flight checklist (MCP server)

- [ ] Built-in auth or APIM `validate-jwt` enforced; anonymous calls return 401 before Python runs
- [ ] `--dev-principal-header` absent from every deployment manifest
- [ ] App roles defined in the Entra app registration and assigned to groups, not to individuals
- [ ] Managed identity has only the data roles it needs (read on inspections, maintenance, telemetry)
- [ ] Per-tool time limits reviewed (`TOOL_TIMEOUTS_S`) against APIM and client timeouts
- [ ] Server registered in API Center with an owner and a data classification
