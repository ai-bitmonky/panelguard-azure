# S3 Retrieve

Effort: medium. Required. Your file: `capstone_service/build/pipeline/s03_retrieve.py`.
The full page of this stage (toy example, spec, walkthrough, Copilot prompt) is in the roadmap, section
6.3 (Stage S3 Retrieve). This page is generated from `capstone_service/build/stages.json`.

One function turns a question into the best chunks. Options: vector search, keyword search, or both fused (hybrid, reciprocal rank fusion); a metadata filter that keeps only chunks that can apply to the machine; and a re-ranking model that reads question and chunk together. The runner switches these options for the experiments.

## Contract
```python
MODES = ("vector", "keyword", "hybrid")
def machine_filter(chunk, machine) -> bool
def rrf(rank_lists, k=60) -> list[tuple[int, float]]
def search(index, query, k=6, mode="vector", machine=None, use_filter=False, rerank=False,
           candidates=30) -> list[dict]
```

## Toy example
Two ranked lists of positions: vector `[5, 2, 9]` and keyword `[2, 7]`. Rank fusion with k = 60: position 2 gets `1/62 + 1/61`, position 5 `1/61`, position 7 `1/62`, position 9 `1/63`. Fused order: `[2, 5, 7, 9]`.

A chunk with `models: ["H37"]` does not pass the filter for an H55 machine; a chunk with `models: []` passes for every machine.

## Spec
- `machine_filter(chunk, machine)`: `True` when `machine` is `None`. Otherwise `False` when a non-empty `models` list does not contain the machine's model; the same for `variants` and `controllers`; `False` when `serial_from` is set and the serial number is lower, or `serial_to` is set and it is higher. The serial number is the part after the dash, as an `int` (`H55V-41230` -> 41230).
- `rrf(rank_lists, k=60)`: every list gives each position `1 / (k + rank)` (rank 1 = first); sum per position; return `(position, round(score, 9))` sorted by `(-score, position)`.
- `search(...)`: `StageError` for a mode that is not in `MODES`.
  - With `use_filter`, the allowed positions are those whose chunk passes `machine_filter`; when none passes, return `[]`. The filter acts BEFORE ranking.
  - Vector candidates: `vector_search(index, query, min(n_chunks, candidates * 3), allowed)`, sorted by `(-round(score, 6), position)`, the first `candidates`.
  - Keyword candidates: `bm25_scores`; only allowed positions with a score above 0; sorted the same way; the first `candidates`.
  - `vector` and `keyword` use their candidates; `hybrid` uses `rrf([vector positions], [keyword positions])`, the first `candidates`.
  - With `rerank`, score the candidates with `rerank_scores(query, [index_text(chunk) ...])` (given) and sort by that score, highest first; equal scores keep the first-stage order. The score of a hit is then the rerank score.
  - Return the first `k`: each hit is a COPY of the chunk dict plus `position`, `score` (float) and `rank` (1 = best).

## Check
```bash
python -m capstone_service.build.checks.check_s03
python -m capstone_service.build.status --explain --stage S3
```

## Walkthrough (plain steps, no code)
1. machine_filter: return early for no machine; then one test per metadata field.
2. rrf: a dict position -> score; loop over the lists with enumerate(..., 1); sort.
3. search: check the mode; compute the allowed positions if the filter is on.
4. Get the vector candidates and/or the keyword candidates as the spec says.
5. Combine them for the mode; rerank when asked.
6. Build the hit dicts for the first k. Run the check: the toy checks replace your S2 functions by fakes, so S3 is checked on its own; the last check uses your S1 and S2 on the real world.

## Hints (one at a time)
1. Sort pairs with `sorted(pairs, key=lambda x: (-round(x[1], 6), x[0]))`.
2. Keep the first-stage order for equal rerank scores by sorting on `(-rerank_score, i)` where `i` is the first-stage index.
3. `dict(index.chunks[p])` makes the copy; then add the three keys.

## Likely errors
| What you see | Usual cause | Fix |
|---|---|---|
| 'machine_filter gave False for a chunk without machine metadata' | empty lists treated as 'no match' | only a NON-empty list can exclude |
| '... a range of exactly this machine's serial number' | serial compared as text, or < instead of <= | int(serial.split('-')[-1]) and inclusive bounds |
| 'rrf scores must be the sum of 1 / (k + rank)' | ranks counted from 0 | enumerate(lst, 1) |
| 'keyword: positions ... expected [3, 7, 1, 5, 9]' | chunks with BM25 score 0 kept as candidates | keep only scores above 0 |
| 'With the filter on, pass the allowed positions to vector_search' | filtered after ranking | pass allowed positions to vector_search and restrict the BM25 pool |
| 'When no chunk passes the filter, search returns []' | Qdrant called with an empty filter list | return [] early |
| 'rerank_scores must get index_text of every first-stage candidate' | only the top k reranked, or the chunk text without title | rerank all candidates, with index_text |
| 'search changed the chunk dicts of the index' | keys added to index.chunks[p] directly | copy with dict(...) first |
| 'An unknown mode was accepted' | no mode check | raise StageError naming the three modes |

## Done when
- [ ] `python -m capstone_service.build.checks.check_s03` shows all checks pass.
- [ ] You compared the top 6 of vector, keyword and hybrid for one code-only question (for example 'E-412').
- [ ] You can explain what the filter removes for an H55V machine with a K5 controller.
- [ ] Everyone in your group can explain every line of the file.
- [ ] Committed.

## Copilot prompt
```text
I am building stage S3 (Retrieve) of a service assistant for compressors, in Python, in the file capstone_service/build/pipeline/s03_retrieve.py. The file already has the names, signatures and docstrings. Fill in the bodies only; keep every name and parameter. Use only the Python standard library and the imports at the top of the file. Helpers from capstone_service.given (StageError, tokenize, keyword_terms, count_tokens, mark_untrusted, claim_supported, get_embedder, load_embedder, rerank_scores, World, proposal_hash, drive_ticket) are given and must not be changed.

Contract:
```python
MODES = ("vector", "keyword", "hybrid")
def machine_filter(chunk, machine) -> bool
def rrf(rank_lists, k=60) -> list[tuple[int, float]]
def search(index, query, k=6, mode="vector", machine=None, use_filter=False, rerank=False,
           candidates=30) -> list[dict]
```

Spec:
- `machine_filter(chunk, machine)`: `True` when `machine` is `None`. Otherwise `False` when a non-empty `models` list does not contain the machine's model; the same for `variants` and `controllers`; `False` when `serial_from` is set and the serial number is lower, or `serial_to` is set and it is higher. The serial number is the part after the dash, as an `int` (`H55V-41230` -> 41230).
- `rrf(rank_lists, k=60)`: every list gives each position `1 / (k + rank)` (rank 1 = first); sum per position; return `(position, round(score, 9))` sorted by `(-score, position)`.
- `search(...)`: `StageError` for a mode that is not in `MODES`.
  - With `use_filter`, the allowed positions are those whose chunk passes `machine_filter`; when none passes, return `[]`. The filter acts BEFORE ranking.
  - Vector candidates: `vector_search(index, query, min(n_chunks, candidates * 3), allowed)`, sorted by `(-round(score, 6), position)`, the first `candidates`.
  - Keyword candidates: `bm25_scores`; only allowed positions with a score above 0; sorted the same way; the first `candidates`.
  - `vector` and `keyword` use their candidates; `hybrid` uses `rrf([vector positions], [keyword positions])`, the first `candidates`.
  - With `rerank`, score the candidates with `rerank_scores(query, [index_text(chunk) ...])` (given) and sort by that score, highest first; equal scores keep the first-stage order. The score of a hit is then the rerank score.
  - Return the first `k`: each hit is a COPY of the chunk dict plus `position`, `score` (float) and `rank` (1 = best).

Toy example:
Two ranked lists of positions: vector `[5, 2, 9]` and keyword `[2, 7]`. Rank fusion with k = 60: position 2 gets `1/62 + 1/61`, position 5 `1/61`, position 7 `1/62`, position 9 `1/63`. Fused order: `[2, 5, 7, 9]`.

A chunk with `models: ["H37"]` does not pass the filter for an H55 machine; a chunk with `models: []` passes for every machine.

Write simple code a beginner can read: short functions, clear names, no clever tricks. After the code, list which line implements which rule of the spec.
```

## When you are stuck (in this order)
1. Read the failed check message: it names the contract item and the fix.
2. Find the message in the stage's likely errors.
3. Open the hints one at a time.
4. Follow the walkthrough step by step and run the check after each function.
5. python -m capstone_service.build.status --explain --stage S3
6. Give Copilot the stage prompt plus the check message; read and test every line it writes.
7. Ask the people of another group who built the same stage; compare your file with the spec, not with theirs.
8. The roadmap, section 12.4 (building the stages and the cross-check), then the rest of section 12.
