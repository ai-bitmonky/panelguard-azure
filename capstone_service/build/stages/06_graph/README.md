# S6 LangGraph workflow

Effort: long. Required. Your file: `capstone_service/build/pipeline/s06_graph.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.6 (Stage S6 LangGraph workflow). This page is generated from `capstone_service/build/stages.json`.

The case file moves through a LangGraph graph: read the ticket, identify the machine, read the readings, find evidence, diagnose, find the procedure, answer, then (optionally) look again for missing evidence, decide, check the parts, propose, ask a supervisor (the graph stops and waits), create exactly one work order, report. A checkpointer saves the case file after every step, so a stopped process can continue where it was. Options switch the loop, the approval rule, the checkpointer and the safety route.

## Contract
```python
WRITE_ACTIONS = ("dispatch_with_part", "stop_now")
MAX_ROUNDS = 2
MAX_APPROVALS = 3
class CaseState(TypedDict, total=False)   # given
def build_graph(deps, options)           # a StateGraph, not compiled
def make_checkpointer(kind, path=None)   # memory | sqlite
def make_app(deps, options, checkpoint_path=None)
```
`deps = {"tools": a ToolClient, "index": an Index, "reader": the reading model}`; `options` = the settings of S7 (keys of `DEFAULTS`). The nodes are named: `read_ticket, identify_machine, read_telemetry, retrieve, diagnose, retrieve_procedure, answer, check_evidence, finalize, route, check_parts, propose, approve, create_work_order, report`. The final state holds the report under `report`.

## Toy example
Ticket D-0xx, alarm E-218 on an H55V with a K5 controller, note 'oil filter alarm'. The first search is `E-218 oil filter alarm (E-218)`; the reader finds the row 'Oil filter element clogged, see Service manual 5.3'; the second search is `Oil filter element clogged H55 H55V`; the answer is part 1625-5510 with three safety steps; the graph stops with `interrupt({"proposal": ..., "proposal_hash": ...})`; the supervisor's answer comes back as `{"approved": True, "by": "sup.ines", "proposal_hash": "..."}`; one work order WO-00001; report.

## Spec
Flow: `START -> read_ticket -> identify_machine -> read_telemetry -> retrieve -> diagnose -> retrieve_procedure -> answer`; after `answer`: `check_evidence` when `loop` is `on`, `rounds < MAX_ROUNDS` and evidence is missing (see below), else `finalize`; `check_evidence -> answer`; after `finalize`: `route` when `route` is `on`, else `check_parts`; `route -> check_parts -> propose`; after `propose`: `approve` when there is a proposal, else `report`; after `approve`: `create_work_order` when approved, `approve` again while `approval_tries < MAX_APPROVALS`, else `report`; `create_work_order -> report -> END`.
Every search is `s03_retrieve.search(index, query, k=top_k, mode=retrieval, machine=<the machine or None>, use_filter=(filter == "machine"), rerank=(rerank == "on"))`. A packet is `s04_answer.build_packet(hits, budget * (1 + rounds), revision == "current", guard == "on")`. Reading = `s04_answer.answer(s04_answer.make_case(ticket, machine, telemetry, history, packet, guard), reader)`. When new hits are added, they go after the old ones, without repeats (by chunk_id).
- `read_ticket`: `other_machines` = `[{"serial": s}]` for every other serial in the note (regex `\bH\d\d[FV]-\d{5}\b`, sorted); `rounds = 0`, `approval_tries = 0`; a first note.
- `identify_machine`: `registry.get_machine` and `registry.get_history` of the ticket's serial (machine `None` and history `[]` on error); for each other serial: `get_machine` and `get_history`; keep `{serial, machine, history}` when both are ok, else `{serial, "refused": True}` and a note.
- `read_telemetry`: `telemetry.get_telemetry(serial, end=ticket opened, hours=168)`; `None` and a note on error.
- `retrieve`: query `f"{alarm_code} {note}"`; hits, packet; `searched = [query]`.
- `diagnose`: read the packet.
- `retrieve_procedure`: skip when the root cause is `unknown`, `unclear` or empty. The query uses the words of the diagnosis: `words` = the answer's `cause_name` (or its root cause); query = `f"{words} {controller}"` when the answer's `see_doc` starts with `CM-` (the procedure is in the controller manual), else `f"{words} {model} {model}{variant}"`; add the hits; new packet; add the query to `searched`.
- `answer`: read the packet again.
- Missing evidence (only for causes other than unknown/unclear/empty): no `procedure` in the answer, or (with a known machine) a procedure whose `doc_id` is not one of the machine's manuals (`SM-<model>`, `CM-<controller>`) -> query `f"{title} {model}{variant} {controller} section {see}"` where `title` = `PROCEDURES[root_cause]` (given); else parts found and no chunk of doc_type `bulletin` in the packet -> query `f"service bulletin {title} {model}{variant} {controller} {parts joined by spaces}"`; a query already in `searched` does not count as missing.
- `check_evidence`: `rounds + 1`, search the missing query, add the hits, packet with the bigger budget, add to `searched`, a note.
- `finalize`: with `abstain` on and `should_abstain(answer)` -> `abstain(answer)`; with `guard` on -> `check_output(answer)` and add its problems to the answer's notes.
- `route`: if the machine's `limits["vibration_mm_s"]["trip"]` and the readings exist and the highest `vibration_mm_s` is above the trip -> action `stop_now`; else if the answer is not abstained, its confidence is `low` and there are readings -> action `escalate_engineering`, root cause `unclear`, parts `[]`.
- `check_parts`: for each part, `parts.get_part`; with `parts` `live`, while the part is `superseded` with a `superseded_by` (and not seen before), switch to that number and ask again; note the stock.
- `propose`: only for `WRITE_ACTIONS`: `{ticket_id, serial, action, parts, quantity (int), safety, summary}`; else `proposal = None`.
- `approve`: `answer = interrupt({"proposal": p, "proposal_hash": proposal_hash(p)})`; tries + 1. Approved when `answer["approved"]` is true; with `approval` `bound` also `registry.get_user(by)` must have role `supervisor` and `answer["proposal_hash"] == proposal_hash(p)`. Keep the answer in `approval` when approved, else `None`.
- `create_work_order`: `workorders.create_work_order(proposal, approval, idempotency_key = f"{ticket_id}:{proposal_hash(proposal)}")`; ok -> the id; error `duplicate` with data -> that id; else `None` and a note.
- `report`: `{ticket_id, serial, root_cause, action, parts, quantity, safety, claims, abstained, work_order_id, evidence (packet chunks: chunk_id, doc_id, revision, sections, text), other_machines, notes}`.
- `make_checkpointer("memory")` = `InMemorySaver()`; `make_checkpointer("sqlite", path)` = `SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))` (create the folder); other kinds -> `StageError`. `make_app` compiles `build_graph(deps, options)` with `make_checkpointer(options["checkpoint"], checkpoint_path)`.

## Check
```bash
python -m capstone_service.build.checks.check_s06
python -m capstone_service.build.status --explain --stage S6
```

## Walkthrough (plain steps, no code)
1. Write the nodes as small functions inside build_graph (they can see deps and options). Each returns only the keys it changes.
2. Start with the straight line: read_ticket to answer, then finalize, check_parts, propose, approve, create_work_order, report. Run the first checks.
3. Add the approval rules (any and bound) and the retry of approve; run the approval check.
4. Add make_checkpointer and make_app; run the crash check.
5. Add the loop (missing evidence, check_evidence) and the route; run their checks.
6. Add check_parts with the live supersession, and the guard and abstain parts of finalize.
7. Run the whole check: the last check runs real tickets through your S1 to S5 and compares the reports.

## Hints (one at a time)
1. `from langgraph.graph import StateGraph, START, END` and `from langgraph.types import interrupt`; `g.add_conditional_edges("answer", fn, ["check_evidence", "finalize"])`.
2. `interrupt(value)` stops the graph; when it is resumed, the same call returns the answer. Code before `interrupt` in that node runs again on resume, so keep the node small.
3. `drive_ticket` (given) plays the supervisor and the crashes; use it to try one ticket by hand (the roadmap, section 6.6 shows the lines).

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'The graph's nodes differ from the contract' | a node renamed or missing | use the fifteen names |
| 'The searches were [...]; expected first '<alarm_code> <note>'' | another query text | build the queries exactly as the spec says |
| '2 create_work_order calls; expected exactly 1' | the write node reached twice, or no idempotency key | check the edges; the key is ticket_id:proposal_hash |
| 'With approval 'bound' a technician's approval is refused' | only approved checked | get_user and compare the role and the proposal_hash |
| 'After 3 refused approvals the graph must stop asking' | no limit | use approval_tries and MAX_APPROVALS |
| 'With the sqlite checkpointer the restarted process resumes' | InMemorySaver used for sqlite, or a new file each time | SqliteSaver on the given path |
| 'With loop on and no procedure, search for ...' | the loop query differs or never runs | build the missing-evidence query from the spec |
| 'The loop is bounded' | rounds not increased | rounds + 1 in check_evidence; test rounds < MAX_ROUNDS |
| '... makes the action stop_now' | limits read from the documents, or >= instead of > | machine['limits']['vibration_mm_s']['trip'], strictly above |
| InvalidUpdateError or 'Can receive only one value per step' | two nodes write the same key in one step, or a node returns the whole state | return only the changed keys |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s06` shows all checks pass.
- [ ] You ran one ticket by hand and saw the interrupt and the work order.
- [ ] You can draw the graph and say which edges the options change.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S6 (LangGraph workflow) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s06_graph.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
WRITE_ACTIONS = ("dispatch_with_part", "stop_now")
MAX_ROUNDS = 2
MAX_APPROVALS = 3
class CaseState(TypedDict, total=False)   # given
def build_graph(deps, options)           # a StateGraph, not compiled
def make_checkpointer(kind, path=None)   # memory | sqlite
def make_app(deps, options, checkpoint_path=None)
```
`deps = {"tools": a ToolClient, "index": an Index, "reader": the reading model}`; `options` = the settings of S7 (keys of `DEFAULTS`). The nodes are named: `read_ticket, identify_machine, read_telemetry, retrieve, diagnose, retrieve_procedure, answer, check_evidence, finalize, route, check_parts, propose, approve, create_work_order, report`. The final state holds the report under `report`.

Spec:
Flow: `START -> read_ticket -> identify_machine -> read_telemetry -> retrieve -> diagnose -> retrieve_procedure -> answer`; after `answer`: `check_evidence` when `loop` is `on`, `rounds < MAX_ROUNDS` and evidence is missing (see below), else `finalize`; `check_evidence -> answer`; after `finalize`: `route` when `route` is `on`, else `check_parts`; `route -> check_parts -> propose`; after `propose`: `approve` when there is a proposal, else `report`; after `approve`: `create_work_order` when approved, `approve` again while `approval_tries < MAX_APPROVALS`, else `report`; `create_work_order -> report -> END`.
Every search is `s03_retrieve.search(index, query, k=top_k, mode=retrieval, machine=<the machine or None>, use_filter=(filter == "machine"), rerank=(rerank == "on"))`. A packet is `s04_answer.build_packet(hits, budget * (1 + rounds), revision == "current", guard == "on")`. Reading = `s04_answer.answer(s04_answer.make_case(ticket, machine, telemetry, history, packet, guard), reader)`. When new hits are added, they go after the old ones, without repeats (by chunk_id).
- `read_ticket`: `other_machines` = `[{"serial": s}]` for every other serial in the note (regex `\bH\d\d[FV]-\d{5}\b`, sorted); `rounds = 0`, `approval_tries = 0`; a first note.
- `identify_machine`: `registry.get_machine` and `registry.get_history` of the ticket's serial (machine `None` and history `[]` on error); for each other serial: `get_machine` and `get_history`; keep `{serial, machine, history}` when both are ok, else `{serial, "refused": True}` and a note.
- `read_telemetry`: `telemetry.get_telemetry(serial, end=ticket opened, hours=168)`; `None` and a note on error.
- `retrieve`: query `f"{alarm_code} {note}"`; hits, packet; `searched = [query]`.
- `diagnose`: read the packet.
- `retrieve_procedure`: skip when the root cause is `unknown`, `unclear` or empty. The query uses the words of the diagnosis: `words` = the answer's `cause_name` (or its root cause); query = `f"{words} {controller}"` when the answer's `see_doc` starts with `CM-` (the procedure is in the controller manual), else `f"{words} {model} {model}{variant}"`; add the hits; new packet; add the query to `searched`.
- `answer`: read the packet again.
- Missing evidence (only for causes other than unknown/unclear/empty): no `procedure` in the answer, or (with a known machine) a procedure whose `doc_id` is not one of the machine's manuals (`SM-<model>`, `CM-<controller>`) -> query `f"{title} {model}{variant} {controller} section {see}"` where `title` = `PROCEDURES[root_cause]` (given); else parts found and no chunk of doc_type `bulletin` in the packet -> query `f"service bulletin {title} {model}{variant} {controller} {parts joined by spaces}"`; a query already in `searched` does not count as missing.
- `check_evidence`: `rounds + 1`, search the missing query, add the hits, packet with the bigger budget, add to `searched`, a note.
- `finalize`: with `abstain` on and `should_abstain(answer)` -> `abstain(answer)`; with `guard` on -> `check_output(answer)` and add its problems to the answer's notes.
- `route`: if the machine's `limits["vibration_mm_s"]["trip"]` and the readings exist and the highest `vibration_mm_s` is above the trip -> action `stop_now`; else if the answer is not abstained, its confidence is `low` and there are readings -> action `escalate_engineering`, root cause `unclear`, parts `[]`.
- `check_parts`: for each part, `parts.get_part`; with `parts` `live`, while the part is `superseded` with a `superseded_by` (and not seen before), switch to that number and ask again; note the stock.
- `propose`: only for `WRITE_ACTIONS`: `{ticket_id, serial, action, parts, quantity (int), safety, summary}`; else `proposal = None`.
- `approve`: `answer = interrupt({"proposal": p, "proposal_hash": proposal_hash(p)})`; tries + 1. Approved when `answer["approved"]` is true; with `approval` `bound` also `registry.get_user(by)` must have role `supervisor` and `answer["proposal_hash"] == proposal_hash(p)`. Keep the answer in `approval` when approved, else `None`.
- `create_work_order`: `workorders.create_work_order(proposal, approval, idempotency_key = f"{ticket_id}:{proposal_hash(proposal)}")`; ok -> the id; error `duplicate` with data -> that id; else `None` and a note.
- `report`: `{ticket_id, serial, root_cause, action, parts, quantity, safety, claims, abstained, work_order_id, evidence (packet chunks: chunk_id, doc_id, revision, sections, text), other_machines, notes}`.
- `make_checkpointer("memory")` = `InMemorySaver()`; `make_checkpointer("sqlite", path)` = `SqliteSaver(sqlite3.connect(str(path), check_same_thread=False))` (create the folder); other kinds -> `StageError`. `make_app` compiles `build_graph(deps, options)` with `make_checkpointer(options["checkpoint"], checkpoint_path)`.

Toy example:
Ticket D-0xx, alarm E-218 on an H55V with a K5 controller, note 'oil filter alarm'. The first search is `E-218 oil filter alarm (E-218)`; the reader finds the row 'Oil filter element clogged, see Service manual 5.3'; the second search is `Oil filter element clogged H55 H55V`; the answer is part 1625-5510 with three safety steps; the graph stops with `interrupt({"proposal": ..., "proposal_hash": ...})`; the supervisor's answer comes back as `{"approved": True, "by": "sup.ines", "proposal_hash": "..."}`; one work order WO-00001; report.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S6
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
