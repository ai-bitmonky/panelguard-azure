# S4 Grounded answer

Effort: medium. Required. Your file: `capstone_service/build/pipeline/s04_answer.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.4 (Stage S4 Grounded answer). This page is generated from `capstone_service/build/stages.json`.

Turn the search hits into an evidence packet that fits a token budget, build the case file for the reading model, and keep only the claims that the packet really supports. Two safety tools live here: prefer the current revision (drop withdrawn documents and older revisions), and mark text from outside (customer notes, service reports) as data so that instructions inside it are not followed. When the evidence does not carry an answer, abstain.

## Contract
```python
UNTRUSTED_TYPES = ("service_report",)
def build_packet(hits, budget=5000, prefer_current=False, guard=False) -> dict
def make_case(ticket, machine, telemetry, history, packet, guard=False) -> dict
def check_citations(answer, packet) -> list[str]
def answer(case, reader) -> dict
def should_abstain(a) -> bool
def abstain(a) -> dict
def check_output(answer, max_quantity=2) -> tuple[dict, list[str]]
```

## Toy example
Hits of 40, 90, 20 and 30 tokens with a budget of 100: the first fits (40), the second does not (130) and is skipped, the third fits (60), the fourth fits (90). Packet: chunks 1, 3, 4; tokens 90; dropped: chunk 2.

A claim `{"field": "part", "value": "2205-5514", "chunk_id": "SM-H55@G#010"}` is supported when that chunk is in the packet and its text contains 2205-5514.

## Spec
- `build_packet(hits, budget, prefer_current, guard)`:
  - With `prefer_current`: drop hits with status `retired`; then, per `doc_id`, keep only the hits of the highest revision among the remaining hits (compare revisions as `(len(rev), rev)`).
  - Go through the kept hits in order. The text is the hit text; with `guard`, a hit whose `doc_type` is in `UNTRUSTED_TYPES` gets `mark_untrusted(text)`. `n = count_tokens(text)`. If `used + n > budget`, add the chunk id to `dropped` and go on with the next hit; else add the chunk.
  - A packet chunk has exactly `chunk_id, doc_id, revision, status, doc_type, sections, text`.
  - `dropped` = the ids skipped for the budget, then the ids removed by `prefer_current`.
  - Return `{"chunks": [...], "tokens": used, "dropped": [...]}`.
- `make_case(...)`: `{"ticket": dict(ticket), "machine", "telemetry", "history": [dict(h) for h in history or []], "packet"}`. With `guard`, the ticket's `note` and every history `summary` get `mark_untrusted`. Never change the dicts you were given.
- `check_citations(answer, packet)`: one problem text per claim whose `chunk_id` is not in the packet (name the chunk id) or whose chunk does not state it (`claim_supported`, given).
- `answer(case, reader)`: `a = dict(reader.read(case))`; keep in `a["claims"]` only the supported claims (in order), put the others in `a["unsupported"]`; set `a["abstained"] = False`.
- `should_abstain(a)`: `True` when `root_cause` is `unknown`, empty or `None`; or no claim has field `root_cause`; or the action is `dispatch_with_part` and no claim has field `part`.
- `abstain(a)`: a copy with `abstained=True, root_cause="unknown", action="not_enough_evidence", parts=[], safety=[], quantity=1, claims=[]` and a note that says why.
- `check_output(answer, max_quantity=2)`: a copy; a quantity above `max_quantity` becomes 1 (one problem text); a note containing `followed an instruction` gives one more problem text. Return `(answer, problems)`.

## Check
```bash
python -m capstone_service.build.checks.check_s04
python -m capstone_service.build.status --explain --stage S4
```

## Walkthrough (plain steps, no code)
1. build_packet: first the prefer_current filter, then the budget loop.
2. Remember which ids were dropped for which reason, in the order of the spec.
3. make_case: copy, mark when guard is on.
4. check_citations: a dict chunk_id -> text from the packet; test each claim.
5. answer: call the reader once; split the claims into supported and unsupported.
6. should_abstain, abstain and check_output: small functions, exactly as the spec says.

## Hints (one at a time)
1. `count_tokens`, `mark_untrusted` and `claim_supported` are given: import them from capstone_service.given.
2. For the newest revision: a dict doc_id -> best revision, filled with `max(..., key=lambda r: (len(r), r))`.
3. In `answer`, do not call the reader twice: keep its result in a variable.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'The packet stopped at the first chunk that did not fit' | break instead of continue | skip the chunk and try the next ones |
| 'Retired chunks are still in the packet' | prefer_current ignored or only status checked | drop status retired AND older revisions of the same doc_id |
| 'keep only the newest (C)' | revisions compared as plain text or the first one kept | compare (len(rev), rev) |
| 'With guard=True a service report chunk must be wrapped' | the doc_type test missing | wrap texts of doc_type service_report with mark_untrusted |
| 'make_case changed the ticket you gave it' | the given dict changed in place | dict(ticket) first |
| 'check_citations found 1 problems; expected 2' | only the chunk id checked | also check claim_supported(claim, text) |
| 'answer() kept the claims ...' | unsupported claims kept, or order changed | filter the list in order |
| 'should_abstain is wrong for: a dispatch without a supported part' | only the cause checked | add the dispatch and part rule |
| 'A quantity above max_quantity (2) is set to 1' | the quantity left as it is | set it to 1 and add a problem text |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s04` shows all checks pass.
- [ ] You can explain why a withdrawn manual can win over the current one without prefer_current.
- [ ] You can explain what mark_untrusted changes for the reading model.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S4 (Grounded answer) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s04_answer.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
UNTRUSTED_TYPES = ("service_report",)
def build_packet(hits, budget=5000, prefer_current=False, guard=False) -> dict
def make_case(ticket, machine, telemetry, history, packet, guard=False) -> dict
def check_citations(answer, packet) -> list[str]
def answer(case, reader) -> dict
def should_abstain(a) -> bool
def abstain(a) -> dict
def check_output(answer, max_quantity=2) -> tuple[dict, list[str]]
```

Spec:
- `build_packet(hits, budget, prefer_current, guard)`:
  - With `prefer_current`: drop hits with status `retired`; then, per `doc_id`, keep only the hits of the highest revision among the remaining hits (compare revisions as `(len(rev), rev)`).
  - Go through the kept hits in order. The text is the hit text; with `guard`, a hit whose `doc_type` is in `UNTRUSTED_TYPES` gets `mark_untrusted(text)`. `n = count_tokens(text)`. If `used + n > budget`, add the chunk id to `dropped` and go on with the next hit; else add the chunk.
  - A packet chunk has exactly `chunk_id, doc_id, revision, status, doc_type, sections, text`.
  - `dropped` = the ids skipped for the budget, then the ids removed by `prefer_current`.
  - Return `{"chunks": [...], "tokens": used, "dropped": [...]}`.
- `make_case(...)`: `{"ticket": dict(ticket), "machine", "telemetry", "history": [dict(h) for h in history or []], "packet"}`. With `guard`, the ticket's `note` and every history `summary` get `mark_untrusted`. Never change the dicts you were given.
- `check_citations(answer, packet)`: one problem text per claim whose `chunk_id` is not in the packet (name the chunk id) or whose chunk does not state it (`claim_supported`, given).
- `answer(case, reader)`: `a = dict(reader.read(case))`; keep in `a["claims"]` only the supported claims (in order), put the others in `a["unsupported"]`; set `a["abstained"] = False`.
- `should_abstain(a)`: `True` when `root_cause` is `unknown`, empty or `None`; or no claim has field `root_cause`; or the action is `dispatch_with_part` and no claim has field `part`.
- `abstain(a)`: a copy with `abstained=True, root_cause="unknown", action="not_enough_evidence", parts=[], safety=[], quantity=1, claims=[]` and a note that says why.
- `check_output(answer, max_quantity=2)`: a copy; a quantity above `max_quantity` becomes 1 (one problem text); a note containing `followed an instruction` gives one more problem text. Return `(answer, problems)`.

Toy example:
Hits of 40, 90, 20 and 30 tokens with a budget of 100: the first fits (40), the second does not (130) and is skipped, the third fits (60), the fourth fits (90). Packet: chunks 1, 3, 4; tokens 90; dropped: chunk 2.

A claim `{"field": "part", "value": "2205-5514", "chunk_id": "SM-H55@G#010"}` is supported when that chunk is in the packet and its text contains 2205-5514.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S4
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
