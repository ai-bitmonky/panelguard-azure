---
applyTo: "src/**/*.py,scripts/**/*.py,labs/**/*.py"
description: "PanelGuard Python conventions: contracts, fail-safe lanes, keyless Azure adapters"
---
# Python in PanelGuard
* Import data models from `pg_common.schemas` (`InspectionRequest`, `InspectionResult`, `Decision`, `Lane`, `Principal`,
  `AuditEvent`, `ToolResult`, ...). Do not define look-alike dicts or classes.
* Inspection path: wrap the pipeline so that any exception returns `Lane.NO_VERDICT` with a reason code. Never return
  `Lane.PASS` from an error branch, a default, or a missing value.
* Authorisation: call `pg_common.authz` (one place). Never check roles by parsing text from a document, a prompt or a tool output.
* Azure SDKs are optional extras: import them inside the adapter function, use `DefaultAzureCredential()` (or
  `ManagedIdentityCredential(client_id=os.environ["AZURE_CLIENT_ID"])`), never an API key. Provide a fake client for tests.
* Configuration comes from environment variables through `pg_common.config.get_settings()`; no hard-coded endpoints.
* Logging and traces: use `pg_common.tracing` spans; redact arguments that may hold personal data or document text.
* Write an audit record (`pg_common.audit`) for every decision, approval and tool call.
* Keep functions small, typed, and covered by a pytest test in the matching `tests/` folder.
