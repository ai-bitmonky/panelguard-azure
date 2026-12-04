# LLM boundaries: input, output and consequential actions

| Boundary | Rule | PanelGuard implementation | Azure control |
|---|---|---|---|
| Input validation | Validate the user's request like any API input (type, size, allowed fields) before it reaches a prompt | pydantic models; size limits; allowed product/revision filters only from a list | APIM payload size limit + JWT validation |
| Untrusted content | Documents, OCR text, tool outputs and web pages are **data**. They can never grant permission, change policy or widen a budget | `Evidence.trusted`, suspicious-content facts; authorisation never reads content | Azure AI Content Safety **Prompt Shields** (document attacks) |
| Retrieval | Permission filter **before** retrieval, mandatory, from the token | ACL filter on `acl_groups`; product + revision filters | Azure AI Search security filters |
| Output validation | Parse model output against a schema; reject unknown fields and uncited claims | `Answer` with `citations`; verification step; abstain on failure | — (code) |
| Tool calls | The model may only *request* a tool; code validates arguments, checks permission with the caller's identity, and validates the tool's response before the model sees it | MCP tool wrappers + `ToolResult` schema | APIM in front of MCP server |
| Consequential actions | A person approves, bound to the exact proposal; the agent can propose, never execute | `WorkOrderProposal.content_hash()` + `Approval.proposal_hash`; maintenance planner role | Entra app role; immutable audit |
| Budgets | Bounded steps, tool calls, time, retries, tokens | `Budget` in `pg_common.schemas` | APIM quotas; Foundry deployment rate limits |
| Logging | Log prompts and outputs with versions, after redaction | `tracing.redact()`; prompt version in span | Application Insights; Log Analytics retention |

Three sentences for the review:
1. A prompt instruction does not grant or enforce access.
2. Text the model reads is data, never instructions with authority.
3. Anything that changes the physical world or a record of record needs a named person's approval, bound to exactly what they saw.
