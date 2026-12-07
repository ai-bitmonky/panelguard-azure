# S1 Ingest and chunk

Effort: long. Required. Your file: `capstone_service/build/pipeline/s01_ingest.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.1 (Stage S1 Ingest and chunk). This page is generated from `capstone_service/build/stages.json`.

Read every document of the world (manuals, bulletins, the parts catalogue, 200 service reports) and cut it into chunks that a search can find. Two ways: fixed windows of words (the baseline), and structure-aware chunks that follow the sections, keep tables whole and repair rules that a page break cut in two. Every chunk carries the metadata of its document (id, revision, status, models, variants, controllers, serial range) and the section numbers it covers.

## Contract
```python
def parse_document(path) -> dict
def load_documents(docs_dir) -> list[dict]
def chunk_fixed(doc, size=300, overlap=100) -> list[dict]
def clean_lines(body) -> list[str]
def chunk_structure(doc, max_words=200) -> list[dict]
def chunk_documents(docs, method="fixed") -> list[dict]
def write_chunks(chunks, out_jsonl) -> None
```
A chunk is a dict with the keys `chunk_id, doc_id, revision, title, doc_type, status, models, variants, controllers, serial_from, serial_to, sections, text`.

## Toy example
A document `SM-T1_revB.md` starts with a front matter block:

```text
---
doc_id: SM-T1
revision: B
models: [T1]
serial_from:
---
```
`parse_document` gives `{"doc_id": "SM-T1", "revision": "B", "models": ["T1"], "serial_from": None, ..., "body": "# Service manual T1 ...", "path": "SM-T1_revB.md"}`.

A body of 25 words with `chunk_fixed(doc, size=10, overlap=3)` gives 4 chunks: words 0-9, 7-16, 14-23 and 21-24 (each window starts 7 words after the previous one; the last window reaches the last word). Their ids are `SM-T1@B#000` to `SM-T1@B#003`.

A rule cut by a page break:

```text
On these machines

<!-- page 3 -->
Halden Air. SM-T1 rev B. Service manual T1. Page 3.

use valve element 2222-0009 instead.
```
`clean_lines` removes the marker and the running header line and keeps ONE blank line: `On these machines`, ``, `use valve element 2222-0009 instead.`

## Spec
- `parse_document(path)`: the file starts with a line `---`; the front matter ends at the next `---`. Each front-matter line is `key: value`.
  - `models`, `variants`, `controllers`: `[a, b]` becomes `["a", "b"]`; `[]` becomes `[]`.
  - `serial_from`, `serial_to`: a number becomes an `int`; an empty value becomes `None`.
  - every other value is a string without surrounding spaces.
  - `body` is everything after the second `---`, with the blank lines at its start removed; `path` is the file name.
  - Raise `StageError` (naming the file) when the file does not start with `---`.
- `load_documents(docs_dir)`: every `.md` file under `docs_dir` and its sub-folders (`reports/`), parsed, sorted by `(doc_id, revision)`. Raise `StageError` when the folder does not exist or holds no `.md` file.
- Every chunk copies `doc_id, revision, title, doc_type, status, models, variants, controllers, serial_from, serial_to` from its document, and has `chunk_id = f"{doc_id}@{revision}#{n:03d}"` (n counts the chunks of that document from 0), `sections` and `text`.
- `chunk_fixed(doc, size=300, overlap=100)`: `words = body.split()`. Windows start at 0, then every `size - overlap` words; stop after the first window with `start + size >= len(words)`. `text = " ".join(words[start:start + size])`.
  - A heading is a word `##` or `###` followed by a word like `5` or `5.2` (regex `\d+(\.\d+)?`). `sections` = the number of the last heading that starts BEFORE the window (if any), then the numbers of the headings that start inside the window, without repeating the first one.
- `clean_lines(body)`: the lines of the body; a line `<!-- page N -->` is removed, and so is the next line when it is a running header (`Halden Air. ... Page N.`). The blank lines just before and after a page break are replaced by ONE blank line.
- `chunk_structure(doc, max_words=200)`:
  1. Take `clean_lines(body)`. A section starts at each line that matches `^(##|###) <number> ` (regex `^(#{2,3})\s+(\d+(?:\.\d+)?)\s`); the lines before the first such heading form a section without number.
  2. A section with fewer than 12 words of text (count the words of its lines that do not start with `#`, including lines already carried into it from earlier short sections) is joined to the NEXT section: its lines, a blank line, then the next section's lines. The joined section takes the number of the next one. The last section is never joined.
  3. Split each section into blocks (runs of non-blank lines). Normally the whole section is one chunk.
  4. A table block (starts with `|`) with more than 3 lines and more than `max_words` words is split: the first two lines are the header; the rows are grouped (rows next to each other with the same first cell stay together). Fill a piece with whole groups; when the next group would make header + piece longer than `max_words` words, close the current chunk (the blocks so far plus header + piece) and start a new chunk with the section's last heading line; the header is repeated in every piece.
  5. `text` = the blocks joined with a blank line (`"\n\n"`), the lines of a block joined with `"\n"`. `sections` = `[section number]`, or `[]` for a section without number.
- `chunk_documents(docs, method)`: all chunks of all documents with `chunk_fixed` (`fixed`) or `chunk_structure` (`structure`), with their default sizes, sorted by `chunk_id`. Another method: `StageError`.
- `write_chunks(chunks, out_jsonl)`: one `json.dumps(chunk, sort_keys=True)` per line; create the folder.

## Check
```bash
python -m capstone_service.build.checks.check_s01
python -m capstone_service.build.status --explain --stage S1
```

## Walkthrough (plain steps, no code)
1. parse_document: read the file as UTF-8. If it does not start with ---, raise StageError with the file name.
2. Split the text into three parts at the first two --- marks: before, front matter, body.
3. For each front-matter line, split at the first colon into key and value and strip both. Convert lists and serial numbers as the spec says. Add body (without its leading blank lines) and path.
4. load_documents: check the folder, collect every .md file with rglob, parse each one, sort by (doc_id, revision).
5. chunk_fixed: split the body into words. Find the headings once (position and number). Make the windows and, for each, the sections list and the chunk dict.
6. clean_lines: walk through the lines; at a page marker skip it and its header line, drop the blank lines around the break and put back exactly one blank line.
7. chunk_structure: cut the cleaned lines into sections at the headings; join the short sections forward.
8. For each section, cut it into blocks; split only long tables (by row groups, header repeated); join blocks into chunk text.
9. Number the chunks of the document from 0 and add the metadata.
10. chunk_documents and write_chunks; then run the check. The last two checks compare your chunks of the real world with the expected ones, chunk by chunk.

## Hints (one at a time)
1. `text.split("---", 2)` gives the three parts of a document; `Path(docs_dir).rglob("*.md")` finds the files in sub-folders too.
2. For the fixed windows, a `while True` loop with `start += size - overlap` and a `break` when `start + size >= len(words)` gives exactly the windows of the spec.
3. For the structure chunks, first write a small helper that turns a list of lines into blocks, and one that groups table rows by their first cell (`row.strip("|").split("|")[0].strip()`).

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'serial_from is '51234'; it must be the number 51234' | values kept as text | convert serial_from and serial_to with int(), empty to None |
| 'models/variants must be lists' | the text '[T1]' kept as it is | strip the brackets, split at commas, strip each item, drop empty items |
| 'The report in the sub-folder reports/ is missing' | glob('*.md') only looks in the top folder | use rglob('*.md') |
| 'The last words are missing' | the loop stops when the next window would pass the end | make windows until one reaches the last word (start + size >= number of words) |
| 'One window too many' | the loop makes another window after the last word was reached | break right after the window with start + size >= number of words |
| 'sections of the second chunk is []' | only headings inside the window are listed | start the list with the last heading before the window |
| 'The running header line ... is still in the text' | only the page marker was removed | also skip the line after the marker when it is a 'Halden Air. ... Page N.' line |
| 'A section with fewer than 12 words ... is joined to the NEXT section' | short sections kept alone, or joined to the previous one | carry the short section's lines forward into the next section |
| 'The two rows of E-100 were split apart' | the table was split row by row | group the rows by their first cell before you fill the pieces |
| 'fixed: chunk SM-H55@G#003 differs from the expected chunk' | a small difference in the rules (step, join, blank lines) | run your chunker on that document and compare its text with the spec, rule by rule |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s01` shows all checks pass.
- [ ] You looked at the chunks of one manual in both methods (write_chunks to a file and open it).
- [ ] You can explain why a rule cut by a page break cannot be read in a fixed chunk.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S1 (Ingest and chunk) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s01_ingest.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
def parse_document(path) -> dict
def load_documents(docs_dir) -> list[dict]
def chunk_fixed(doc, size=300, overlap=100) -> list[dict]
def clean_lines(body) -> list[str]
def chunk_structure(doc, max_words=200) -> list[dict]
def chunk_documents(docs, method="fixed") -> list[dict]
def write_chunks(chunks, out_jsonl) -> None
```
A chunk is a dict with the keys `chunk_id, doc_id, revision, title, doc_type, status, models, variants, controllers, serial_from, serial_to, sections, text`.

Spec:
- `parse_document(path)`: the file starts with a line `---`; the front matter ends at the next `---`. Each front-matter line is `key: value`.
  - `models`, `variants`, `controllers`: `[a, b]` becomes `["a", "b"]`; `[]` becomes `[]`.
  - `serial_from`, `serial_to`: a number becomes an `int`; an empty value becomes `None`.
  - every other value is a string without surrounding spaces.
  - `body` is everything after the second `---`, with the blank lines at its start removed; `path` is the file name.
  - Raise `StageError` (naming the file) when the file does not start with `---`.
- `load_documents(docs_dir)`: every `.md` file under `docs_dir` and its sub-folders (`reports/`), parsed, sorted by `(doc_id, revision)`. Raise `StageError` when the folder does not exist or holds no `.md` file.
- Every chunk copies `doc_id, revision, title, doc_type, status, models, variants, controllers, serial_from, serial_to` from its document, and has `chunk_id = f"{doc_id}@{revision}#{n:03d}"` (n counts the chunks of that document from 0), `sections` and `text`.
- `chunk_fixed(doc, size=300, overlap=100)`: `words = body.split()`. Windows start at 0, then every `size - overlap` words; stop after the first window with `start + size >= len(words)`. `text = " ".join(words[start:start + size])`.
  - A heading is a word `##` or `###` followed by a word like `5` or `5.2` (regex `\d+(\.\d+)?`). `sections` = the number of the last heading that starts BEFORE the window (if any), then the numbers of the headings that start inside the window, without repeating the first one.
- `clean_lines(body)`: the lines of the body; a line `<!-- page N -->` is removed, and so is the next line when it is a running header (`Halden Air. ... Page N.`). The blank lines just before and after a page break are replaced by ONE blank line.
- `chunk_structure(doc, max_words=200)`:
  1. Take `clean_lines(body)`. A section starts at each line that matches `^(##|###) <number> ` (regex `^(#{2,3})\s+(\d+(?:\.\d+)?)\s`); the lines before the first such heading form a section without number.
  2. A section with fewer than 12 words of text (count the words of its lines that do not start with `#`, including lines already carried into it from earlier short sections) is joined to the NEXT section: its lines, a blank line, then the next section's lines. The joined section takes the number of the next one. The last section is never joined.
  3. Split each section into blocks (runs of non-blank lines). Normally the whole section is one chunk.
  4. A table block (starts with `|`) with more than 3 lines and more than `max_words` words is split: the first two lines are the header; the rows are grouped (rows next to each other with the same first cell stay together). Fill a piece with whole groups; when the next group would make header + piece longer than `max_words` words, close the current chunk (the blocks so far plus header + piece) and start a new chunk with the section's last heading line; the header is repeated in every piece.
  5. `text` = the blocks joined with a blank line (`"\n\n"`), the lines of a block joined with `"\n"`. `sections` = `[section number]`, or `[]` for a section without number.
- `chunk_documents(docs, method)`: all chunks of all documents with `chunk_fixed` (`fixed`) or `chunk_structure` (`structure`), with their default sizes, sorted by `chunk_id`. Another method: `StageError`.
- `write_chunks(chunks, out_jsonl)`: one `json.dumps(chunk, sort_keys=True)` per line; create the folder.

Toy example:
A document `SM-T1_revB.md` starts with a front matter block:

```text
---
doc_id: SM-T1
revision: B
models: [T1]
serial_from:
---
```
`parse_document` gives `{"doc_id": "SM-T1", "revision": "B", "models": ["T1"], "serial_from": None, ..., "body": "# Service manual T1 ...", "path": "SM-T1_revB.md"}`.

A body of 25 words with `chunk_fixed(doc, size=10, overlap=3)` gives 4 chunks: words 0-9, 7-16, 14-23 and 21-24 (each window starts 7 words after the previous one; the last window reaches the last word). Their ids are `SM-T1@B#000` to `SM-T1@B#003`.

A rule cut by a page break:

```text
On these machines

<!-- page 3 -->
Halden Air. SM-T1 rev B. Service manual T1. Page 3.

use valve element 2222-0009 instead.
```
`clean_lines` removes the marker and the running header line and keeps ONE blank line: `On these machines`, ``, `use valve element 2222-0009 instead.`

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S1
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
