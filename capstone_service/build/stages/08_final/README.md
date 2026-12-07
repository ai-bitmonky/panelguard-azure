# S8 Final test and report

Effort: short. Required. Your file: `capstone_service/build/pipeline/s08_final.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.8 (Stage S8 Final test and report). This page is generated from `capstone_service/build/stages.json`.

Run the sealed final tickets once with your chosen settings, and fill the results page. The final test locks itself: a test set that is used twice is no longer a fair test.

## Contract
```python
def final_test(settings, world=None, runs_dir="runs", force=False) -> dict
def fill_results_page(template_md, values, out_md) -> list[str]
```
Command: `python -m capstone_service.build.pipeline.s08_final --from runs/<name> --i-understand-this-runs-once`.

## Toy example
`fill_results_page` with the template `FTF {{final_ftf}} {{unknown}}` and the values `{"final_ftf": "80.0%"}` writes `FTF 80.0% {{unknown}}` and returns `["unknown"]`.

## Spec
- `final_test(settings, world, runs_dir, force)`:
  - `runs_dir/FINAL/LOCK` exists and not `force` -> `StageError` (it ran already).
  - Settings = `check_settings({**settings, "name": "FINAL"})`.
  - Create `runs_dir/FINAL`; remove an old `workorders.jsonl`, `audit.jsonl` and `checkpoints.sqlite` there; write `LOCK` (the time) BEFORE running.
  - `truth, harness = open_sealed(world)`; run `load_tickets("final", world)` with `s07_evaluate.run_tickets`; `write_run`; add `"final": True` to the result and write `result.json` again. Return the result.
- `fill_results_page(template_md, values, out_md)`: replace every `{{key}}` (letters, digits, `_`) with `str(values[key])`; keys not in values stay as they are; create the folder; write the page; return the keys left, in order.

## Check
```bash
python -m capstone_service.build.checks.check_s08
python -m capstone_service.build.status --explain --stage S8
```

## Walkthrough (plain steps, no code)
1. final_test: the lock test, the folder, the LOCK file, the run, the result.
2. fill_results_page: one regular expression with a replacement function.
3. Run the check (it uses five development tickets instead of the sealed ones; your final numbers stay unseen until you run the real final test).

## Hints (one at a time)
1. `re.sub(r"\{\{(\w+)\}\}", fn, text)` with `fn(m)` returning the value or `m.group(0)`.
2. Write LOCK before the run: if the run crashes, the test still counts as used.
3. `open_sealed` and `load_tickets` are imported at the top of the file (the check replaces them).

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'The final test ran a second time' | no LOCK check | test LOCK first and raise StageError |
| 'With force=True start from an empty work-order store' | old workorders.jsonl kept | remove the old files before the run |
| 'result.json of the final test holds final = True' | result written before adding final | write result.json again after adding final |
| 'An unknown placeholder must stay in the page' | replaced by an empty string | return m.group(0) |
| 'fill_results_page returned ...' | nothing returned | return the list of keys left |
| 'The final run is named FINAL' | the name of the chosen run kept | set name FINAL |
| The final test reads the development tickets | load_tickets('dev') | load_tickets('final', world) |
| STOPPED: runs/<name>/result.json not found | --from points to a run that does not exist | use a finished run folder |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s08` shows all checks pass.
- [ ] The final test ran once, after your group chose its recipe (the roadmap, section 10).
- [ ] The results page is filled (`python -m capstone_service.build.results_page`).
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S8 (Final test and report) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s08_final.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
def final_test(settings, world=None, runs_dir="runs", force=False) -> dict
def fill_results_page(template_md, values, out_md) -> list[str]
```
Command: `python -m capstone_service.build.pipeline.s08_final --from runs/<name> --i-understand-this-runs-once`.

Spec:
- `final_test(settings, world, runs_dir, force)`:
  - `runs_dir/FINAL/LOCK` exists and not `force` -> `StageError` (it ran already).
  - Settings = `check_settings({**settings, "name": "FINAL"})`.
  - Create `runs_dir/FINAL`; remove an old `workorders.jsonl`, `audit.jsonl` and `checkpoints.sqlite` there; write `LOCK` (the time) BEFORE running.
  - `truth, harness = open_sealed(world)`; run `load_tickets("final", world)` with `s07_evaluate.run_tickets`; `write_run`; add `"final": True` to the result and write `result.json` again. Return the result.
- `fill_results_page(template_md, values, out_md)`: replace every `{{key}}` (letters, digits, `_`) with `str(values[key])`; keys not in values stay as they are; create the folder; write the page; return the keys left, in order.

Toy example:
`fill_results_page` with the template `FTF {{final_ftf}} {{unknown}}` and the values `{"final_ftf": "80.0%"}` writes `FTF 80.0% {{unknown}}` and returns `["unknown"]`.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S8
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
