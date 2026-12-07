# X3 Agent to agent

Effort: medium. Optional. Your file: `capstone_service/build/pipeline/x3_agents.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.11 (Stage X3 Agent to agent). This page is generated from `capstone_service/build/stages.json`.

Split the work between two agents: a diagnosis agent (your workflow) and a parts agent that owns the parts server. They talk only through typed messages (pydantic models), so a wrong message is refused at the border. Then compare the pair with the single workflow on the same tickets.

## Contract
```python
class PartsRequest(BaseModel)  # kind "parts_request", ticket_id, serial (pattern), parts,
                               # quantity (1-2), follow_supersession (default True)
class PartStatus(BaseModel)    # part_number, status (current|superseded|unknown), use_instead,
                               # stock_total
class PartsReply(BaseModel)    # kind "parts_reply", ticket_id, ok, parts: list[PartStatus], error
class PartsAgent:  def handle(self, msg: dict) -> dict
class AgentRouter: def call(self, server, tool, args) -> dict   # looks like a ToolClient
def run_pair(settings, n_tickets, out_dir, world=None) -> dict
```

## Toy example
The router gets `call("parts", "get_part", {"part_number": "1625-5510"})`. It sends `{"kind": "parts_request", "ticket_id": "D-001", "serial": "H55V-41230", "parts": ["1625-5510"], "quantity": 1, "follow_supersession": false}`, receives a reply with status `superseded`, and returns a normal parts tool result to the workflow.

## Spec
- The three models as in the contract; `kind` is a `Literal` with that default; `serial` has the pattern `^H\d\d[FV]-\d{5}$`; `quantity` is between 1 and 2.
- `PartsAgent.handle(msg)`: validate with `PartsRequest.model_validate`; invalid -> a `PartsReply` with `ok=False` and the error text (never an exception). For each part: `parts.get_part`; error -> status `unknown`; else the status, `use_instead` = `superseded_by` only when superseded AND `follow_supersession`, `stock_total` = the sum of the stock quantities. Return `reply.model_dump()`.
- `AgentRouter.call(server, tool, args)`: other servers -> straight to the tools. Parts -> build a request for the one part (quantity 1, follow_supersession False), append the request and the reply (dicts) to `self.messages`, validate the reply; not ok or status unknown -> `err("not_found")`-shaped result; superseded -> ask the parts tool once for `superseded_by`; return `{"ok": True, "data": {part_number, status, superseded_by, stock: [{depot: "ALL", qty: stock_total, lead_days: 0}]}, "error": None}`.
- `run_pair`: like S7's run_tickets for the first n development tickets, with `deps["tools"] = AgentRouter(...)`; return `{"scores": {ticket_id: score}, "messages": count}`.

## Check
```bash
python -m capstone_service.build.checks.check_x3
python -m capstone_service.build.status --explain --stage X3
```

## Walkthrough (plain steps, no code)
1. Write the three models.
2. PartsAgent.handle.
3. AgentRouter.call.
4. run_pair; then `python -m capstone_service.build.pipeline.x3_agents --from runs/<name>` and compare with the single workflow.

## Hints (one at a time)
1. `from pydantic import BaseModel, Field` and `from typing import Literal`.
2. `Model.model_validate(dict)` raises `pydantic.ValidationError` for a bad message.
3. The router must give the workflow exactly the result shape of the parts tool, so S6 does not change.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'to do: X3 PartsRequest' | the class still None | write the model |
| 'PartsRequest accepted ...' | no pattern or limits | Field(pattern=...) and Field(ge=1, le=2) |
| 'handle returns a PartsReply dict with one PartStatus per requested part' | a model returned instead of a dict | return reply.model_dump() |
| 'With follow_supersession False, use_instead stays None' | always filled | test the flag |
| 'An invalid request gets a PartsReply with ok False' | the ValidationError escapes | catch it |
| 'A call to another server goes straight to the tools' | every call wrapped in messages | route only parts |
| 'A parts call adds two messages' | messages not recorded | append request and reply |
| 'The router turns the reply back into the parts tool result' | the reply returned as it is | build the parts tool result shape |

## Done when
- [ ] `python -m capstone_service.build.checks.check_x3` shows all checks pass.
- [ ] Your results page compares the pair with the single workflow (same tickets, same settings).
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage X3 (Agent to agent) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/x3_agents.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
class PartsRequest(BaseModel)  # kind "parts_request", ticket_id, serial (pattern), parts,
                               # quantity (1-2), follow_supersession (default True)
class PartStatus(BaseModel)    # part_number, status (current|superseded|unknown), use_instead,
                               # stock_total
class PartsReply(BaseModel)    # kind "parts_reply", ticket_id, ok, parts: list[PartStatus], error
class PartsAgent:  def handle(self, msg: dict) -> dict
class AgentRouter: def call(self, server, tool, args) -> dict   # looks like a ToolClient
def run_pair(settings, n_tickets, out_dir, world=None) -> dict
```

Spec:
- The three models as in the contract; `kind` is a `Literal` with that default; `serial` has the pattern `^H\d\d[FV]-\d{5}$`; `quantity` is between 1 and 2.
- `PartsAgent.handle(msg)`: validate with `PartsRequest.model_validate`; invalid -> a `PartsReply` with `ok=False` and the error text (never an exception). For each part: `parts.get_part`; error -> status `unknown`; else the status, `use_instead` = `superseded_by` only when superseded AND `follow_supersession`, `stock_total` = the sum of the stock quantities. Return `reply.model_dump()`.
- `AgentRouter.call(server, tool, args)`: other servers -> straight to the tools. Parts -> build a request for the one part (quantity 1, follow_supersession False), append the request and the reply (dicts) to `self.messages`, validate the reply; not ok or status unknown -> `err("not_found")`-shaped result; superseded -> ask the parts tool once for `superseded_by`; return `{"ok": True, "data": {part_number, status, superseded_by, stock: [{depot: "ALL", qty: stock_total, lead_days: 0}]}, "error": None}`.
- `run_pair`: like S7's run_tickets for the first n development tickets, with `deps["tools"] = AgentRouter(...)`; return `{"scores": {ticket_id: score}, "messages": count}`.

Toy example:
The router gets `call("parts", "get_part", {"part_number": "1625-5510"})`. It sends `{"kind": "parts_request", "ticket_id": "D-001", "serial": "H55V-41230", "parts": ["1625-5510"], "quantity": 1, "follow_supersession": false}`, receives a reply with status `superseded`, and returns a normal parts tool result to the workflow.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage X3
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
