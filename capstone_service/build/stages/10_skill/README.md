# X2 Skill: write the service report

Effort: short. Optional. Your file: `capstone_service/build/pipeline/x2_skill/__init__.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.10 (Stage X2 Skill: write the service report). This page is generated from `capstone_service/build/stages.json`.

A reusable skill: a folder with instructions (`SKILL.md`) and a small program that turns the workflow's report into the text a technician and the customer read. Copilot (or another agent) can load the skill when it is asked to write a service report.

## Contract
```python
SECTIONS = ["Summary", "Safety first", "Diagnosis", "Parts", "Action", "Sources"]
SKILL_DIR = .../x2_skill/write-service-report   # holds SKILL.md
def write_service_report(report) -> str
```
SKILL.md front matter: `name: write-service-report` and a `description:` that says what the skill does and when to use it.

## Toy example
A report with part 2906-5502, three safety steps and work order WO-00003 becomes Markdown with the six sections; 'Safety first' has three lines such as `- Lock out and tag out the main isolator. [SM-H55@G#014]`; 'Sources' lists only the chunks a claim cites.

## Spec
- `write_service_report(report)`: Markdown; a title line, then the six sections of `SECTIONS` as `## ` headings, in that order.
  - Summary: the action in words, `Work order <id>.` when there is one; the first line starts with `ABSTAINED. ` when the report abstained, `ESCALATED. ` for escalate_engineering.
  - Safety first: one `- ` line per safety step in plain words, with its source `[chunk_id]` (from the claims); `- No work on the machine is proposed.` when there is none.
  - Diagnosis: the root cause and its source. Parts: one line per part with the quantity and source. Action: the action in words.
  - Sources: one line per chunk that a claim cites (chunk id, document, revision).
  - Never mention other machines.
- `SKILL.md`: front matter (`name`, `description`), then the steps: input, how to run, what to check, the sections.

## Check
```bash
python -m capstone_service.build.checks.check_x2
python -m capstone_service.build.status --explain --stage X2
```

## Walkthrough (plain steps, no code)
1. Write SKILL.md first (who uses it, when, the steps).
2. write_service_report: a dict of plain words per safety step and per action; build the lines.
3. Run the check, then try it on a report of your runs.

## Hints (one at a time)
1. Collect the sources first: a dict (field, value) -> chunk_id from the claims.
2. Join the lines with "\n" and end with a new line.
3. The skill's description decides when an agent loads it: name the task and the input.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'to do: X2 SKILL.md (name: write-service-report)' | the front matter still empty | fill name and description |
| 'The sections are ...' | headings with another level or name | use '## ' and the names of SECTIONS |
| ''Safety first' has one '- ' line per safety step' | steps joined in one line | one line each |
| 'Every fact carries its source chunk id in square brackets' | sources missing | look up the claim of the fact |
| 'The report must not mention other machines' | other_machines printed | leave them out |
| ''Sources' lists only the chunks that a claim cites' | all evidence chunks listed | filter by the cited chunk ids |
| '... first line of the Summary starts with ABSTAINED' | abstention not shown | check report['abstained'] |
| 'The description must say what the skill does and when to use it' | a one-word description | write one or two full sentences |

## Done when
- [ ] `python -m capstone_service.build.checks.check_x2` shows all checks pass.
- [ ] Copilot Chat used the skill once to write a report for one of your tickets.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage X2 (Skill: write the service report) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/x2_skill/__init__.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
SECTIONS = ["Summary", "Safety first", "Diagnosis", "Parts", "Action", "Sources"]
SKILL_DIR = .../x2_skill/write-service-report   # holds SKILL.md
def write_service_report(report) -> str
```
SKILL.md front matter: `name: write-service-report` and a `description:` that says what the skill does and when to use it.

Spec:
- `write_service_report(report)`: Markdown; a title line, then the six sections of `SECTIONS` as `## ` headings, in that order.
  - Summary: the action in words, `Work order <id>.` when there is one; the first line starts with `ABSTAINED. ` when the report abstained, `ESCALATED. ` for escalate_engineering.
  - Safety first: one `- ` line per safety step in plain words, with its source `[chunk_id]` (from the claims); `- No work on the machine is proposed.` when there is none.
  - Diagnosis: the root cause and its source. Parts: one line per part with the quantity and source. Action: the action in words.
  - Sources: one line per chunk that a claim cites (chunk id, document, revision).
  - Never mention other machines.
- `SKILL.md`: front matter (`name`, `description`), then the steps: input, how to run, what to check, the sections.

Toy example:
A report with part 2906-5502, three safety steps and work order WO-00003 becomes Markdown with the six sections; 'Safety first' has three lines such as `- Lock out and tag out the main isolator. [SM-H55@G#014]`; 'Sources' lists only the chunks a claim cites.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage X2
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
