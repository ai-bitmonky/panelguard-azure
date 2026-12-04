# Optional 3-hour RAG extension (two 90-minute labs)

The curriculum's optional extension restores twelve RAG hours. Both labs reuse the Day 2 code and the dev questions;
the held-out questions stay closed.

## Lab E1 (90 min) - deeper hybrid, reranking and query decomposition

**Outcome:** you can say, with numbers, when fusion, reranking and decomposition help on this corpus and when they do not.

| Minutes | What |
|---|---|
| 0-15 | Trainer: RRF constant `k`, candidate depth, reranker vs semantic ranker, decomposition for multi-hop. |
| 15-60 | Teams run the grid below (one change at a time from `selected`). |
| 60-80 | Inspect multi-hop questions D21-D23 (text, `principal` and `product_family` in `data/world/questions_dev.jsonl`) with `python -m pg_rag ask "..." --as <principal> --json`: which sub-question found which passage? |
| 80-90 | Each team states one rule ("decomposition helps when ...") with its evidence. |

Grid (each is one command; record correct, precision, recall, prompt tokens, fixed/regressed ids):

```
python -m pg_rag experiment --change candidates=40
python -m pg_rag experiment --change rerank=true
python -m pg_rag experiment --change decompose=false
python -m pg_rag experiment --change retriever=bm25
python -m pg_rag experiment --change dense=llm          # hashed bag-of-words vectors from the StubLLM instead of TF-IDF/SVD
python -m pg_rag experiment --change k=3
```

Guided questions:
1. Write a new fusion function (for example weighted RRF) and pass it as `Searcher(index, cfg.search_config(), fuse=my_fuse)`
   (see `labs/day2/m2_retrieval_benchmark/solution/bench_lab.py::assistant_for`). Does it beat plain RRF on dev?
2. Improve `pg_rag.retrieve.decompose()` for "X, and what should Y?" questions. Add a unit test first.
3. Where would the Azure semantic ranker replace the local reranker? What would you measure before paying for it?

## Lab E2 (90 min) - layout / OCR failure analysis and regression hardening

**Outcome:** you can find an extraction or OCR failure, fix it with a test, and keep it fixed with a regression check.

| Minutes | What |
|---|---|
| 0-15 | Trainer: PDF layout (tables, headings by font), OCR confusions (l/1, O/0, rn/m), why OCR text keeps `kind="ocr"`. |
| 15-50 | Teams run the failure analysis below. |
| 50-80 | Teams write one regression test and one fix. |
| 80-90 | Show the test failing before and passing after the fix. |

Failure analysis:
1. `python -m pg_rag checklist` - all formats pass the 8 checks. Add your own `Check` for the SOP camera-settings table
   (`Gain | 0 to 6 | dB`) and run it on `SOP-EL-010.md` with `pg_rag.ingest.extraction_quality`.
2. OCR: compare `data/world/corpus/SCAN-TS-031.txt` with
   `python -c "from pg_rag.ingest import structured_extract as s; [print(c.text) for c in s('data/world/corpus/SCAN-TS-031.txt')]"`.
   Which confusions are fixed (EL-O3, 39 rns, 2B/11/2026)? Which are not? The open dev failures D24 and D25 are both
   on this note: is the cause OCR, retrieval or generation? Use the failure tag and the `--json` output to decide.
3. The scanned note's export header `[OCR export - ...]` is retrieved as if it were content. Should ingestion keep it as
   metadata instead? Make the change, add a test, run the dev benchmark, and report.
4. Prompt injection: the note contains an instruction line. Find where it is removed (`pg_rag.generate.screen_untrusted`)
   and write one more injection phrasing that the screen misses. Add it to a test. Fix the pattern. Re-run
   `python -m pytest tests/rag -q`.

Regression hardening: your new tests go into `tests/rag/` (or your team folder) and run in CI with the rest. A fix is
only accepted when the dev benchmark shows no new regression (`python -m pg_rag benchmark`).
