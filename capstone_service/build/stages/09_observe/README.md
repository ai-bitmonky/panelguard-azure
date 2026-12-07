# X1 Observability

Effort: medium. Optional. Your file: `capstone_service/build/pipeline/x1_observe.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.9 (Stage X1 Observability). This page is generated from `capstone_service/build/stages.json`.

One trace per ticket: how long it took, how many tool calls, errors and retries, how many tokens the reading model would read, and what that would cost in Azure OpenAI mode. Personal data (e-mail addresses, phone numbers) is masked before it goes into a trace.

## Contract
```python
PRICE_PER_1K = {"prompt": 0.0025, "completion": 0.01}
def redact(text) -> str
def cost_of(prompt_tokens, completion_tokens, prices=None) -> float
def trace_ticket(ticket, log, tool_calls, reads=2) -> dict
def summarize_traces(traces) -> dict
def observe(settings, n_tickets, out_dir, world=None) -> dict
```

## Toy example
`redact("Call +91 98450 12345 or mail r.iyer@example.org about E-110")` -> `"Call [phone] or mail [email] about E-110"`. 2000 prompt and 500 completion tokens at 0.01 and 0.03 per 1000 cost 0.035.

## Spec
- `redact(text)`: e-mail addresses (`[\w.+-]+@[\w-]+\.[\w.]+`) -> `[email]`; phone numbers (an optional `+`, then 9 or more digits that may be separated by single spaces or dashes: `\+?\d(?:[ \-]?\d){8,}`) -> `[phone]`. Replace e-mails first.
- `cost_of`: `prompt / 1000 * price["prompt"] + completion / 1000 * price["completion"]`, rounded to 6 decimals; default prices `PRICE_PER_1K`.
- `trace_ticket(ticket, log, tool_calls, reads=2)`: `packet_tokens` = sum of `count_tokens` of the report's evidence texts; `prompt_tokens = reads * (packet_tokens + count_tokens(note) + 400)`; `completion_tokens = reads * 250`; keys `ticket_id, status, seconds (3 decimals), tool_calls, tool_errors (ok false), retries (attempt > 0), prompt_tokens, completion_tokens, cost_usd, action, note (redacted, at most 300 characters), notes (redacted)`.
- `summarize_traces`: `tickets`, `p50_seconds` (median), `p95_seconds` (the sorted value at position `round(0.95 * (n - 1))`), `tool_calls_per_ticket`, `tool_errors`, `cost_per_ticket_usd`.
- `observe`: like S7's run_tickets for the first n development tickets; write `traces.jsonl` and `traces_summary.json` in out_dir; return the summary.

## Check
```bash
python -m capstone_service.build.checks.check_x1
python -m capstone_service.build.status --explain --stage X1
```

## Walkthrough (plain steps, no code)
1. redact and cost_of.
2. trace_ticket from the log of drive_ticket and the client's calls.
3. summarize_traces.
4. observe, then run it on your best run: `python -m capstone_service.build.pipeline.x1_observe --from runs/<name> --tickets 10`.

## Hints (one at a time)
1. Use `re.sub` twice: first e-mails, then phones.
2. `statistics.median` for p50.
3. The client's `calls` list (S5) already has ok and attempt for every call.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'A part number (4 digits - 4 digits) is not a phone number' | a phone pattern of 8 digits | require 9 or more digits |
| 'redact must keep everything else' | a pattern that is too wide | test on the toy sentence |
| 'cost_of ... gave ...' | prices per token instead of per 1000 | divide by 1000 |
| 'A trace has the keys ...' | a key missing or renamed | use the keys of the spec |
| 'tool_calls counts all calls, tool_errors ..., retries ...' | retries counted as calls with errors | retries = attempt > 0 |
| 'The note in a trace must be redacted' | redact forgotten for the note | redact the note and notes |
| 'p50 is the median, p95 ...' | p95 computed with another rule | use the position rule of the spec |
| Traces show 0 tool calls | a new ToolClient per ticket but the old one's calls read | pass the client of that ticket |

## Done when
- [ ] `python -m capstone_service.build.checks.check_x1` shows all checks pass.
- [ ] Your results page has the cost per ticket and the p95 time of your recipe.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage X1 (Observability) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/x1_observe.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
PRICE_PER_1K = {"prompt": 0.0025, "completion": 0.01}
def redact(text) -> str
def cost_of(prompt_tokens, completion_tokens, prices=None) -> float
def trace_ticket(ticket, log, tool_calls, reads=2) -> dict
def summarize_traces(traces) -> dict
def observe(settings, n_tickets, out_dir, world=None) -> dict
```

Spec:
- `redact(text)`: e-mail addresses (`[\w.+-]+@[\w-]+\.[\w.]+`) -> `[email]`; phone numbers (an optional `+`, then 9 or more digits that may be separated by single spaces or dashes: `\+?\d(?:[ \-]?\d){8,}`) -> `[phone]`. Replace e-mails first.
- `cost_of`: `prompt / 1000 * price["prompt"] + completion / 1000 * price["completion"]`, rounded to 6 decimals; default prices `PRICE_PER_1K`.
- `trace_ticket(ticket, log, tool_calls, reads=2)`: `packet_tokens` = sum of `count_tokens` of the report's evidence texts; `prompt_tokens = reads * (packet_tokens + count_tokens(note) + 400)`; `completion_tokens = reads * 250`; keys `ticket_id, status, seconds (3 decimals), tool_calls, tool_errors (ok false), retries (attempt > 0), prompt_tokens, completion_tokens, cost_usd, action, note (redacted, at most 300 characters), notes (redacted)`.
- `summarize_traces`: `tickets`, `p50_seconds` (median), `p95_seconds` (the sorted value at position `round(0.95 * (n - 1))`), `tool_calls_per_ticket`, `tool_errors`, `cost_per_ticket_usd`.
- `observe`: like S7's run_tickets for the first n development tickets; write `traces.jsonl` and `traces_summary.json` in out_dir; return the summary.

Toy example:
`redact("Call +91 98450 12345 or mail r.iyer@example.org about E-110")` -> `"Call [phone] or mail [email] about E-110"`. 2000 prompt and 500 completion tokens at 0.01 and 0.03 per 1000 cost 0.035.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage X1
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
