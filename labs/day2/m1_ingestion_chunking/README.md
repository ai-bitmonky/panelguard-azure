# Day 2 M1 - Document ingestion and context engineering

## Outcome

You can show, with a checklist, which facts survive extraction and chunking of the acceptance criteria, and you have
versioned ingestion code that keeps table rows, section paths, revisions and access lists.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | Why ingestion decides answer quality. Open `IC-EL-001_revC.md`, `.html` and `.pdf` side by side. |
| 10-25 | Trainer | Copilot demo: generate the row serialiser and section tracker, review before run, run the checklist. |
| 25-55 | Participants | Fill lab gaps 1 and 2 in `starter/ingest_lab.py`, run the tests, run the lab script. |
| 55-70 | Teams | One justified change (below). Record the checklist and chunk table before and after. |
| 70-85 | All | Discussion: why a bigger context window does not repair lost evidence. |
| 85-90 | Trainer | Collect lab output, preview M2. |

## Trainer demo with GitHub Copilot

Prompt file: `.github/prompts/d2-m1-ingestion.prompt.md`. In Copilot Chat type `/d2-m1-ingestion`, or paste:

> Open `labs/day2/m1_ingestion_chunking/starter/ingest_lab.py`. Fill in only `serialise_table_row` (one self-describing
> record per row: `Table <caption>: <Header>: <value> | ...`, skip empty cells, collapse whitespace with `norm_ws`) and
> `update_section_path` (level 1 = title, not in the path; level 2 starts a new path; level 3 keeps its level-2 parent).
> Pure Python, no new imports, no file or network access.

**Review before run** (say each point out loud before you press Run):

| Check | What to look for |
|---|---|
| Logic | Does every value keep its column name? Are empty cells skipped? Does a level-2 heading drop the old level-3 entry? |
| File access | The two functions must not open files. Only `extract()` reads the corpus, read-only. |
| Network calls | None. No `requests`, `httpx`, `urllib`. |
| Dependencies | No new imports. `norm_ws` is already imported. |
| Permissions | The access list (`acl_groups`) comes from `corpus/index.json`, never from the document text. An unknown file gets an empty list (nobody can read it). |

## Participants repeat

1. Setup once: `pip install -e . --no-deps` in the repository root.
2. Run the tests against your starter. They fail with `lab gap 1` and `lab gap 2`:
   `PG_LAB_TARGET=starter python -m pytest labs/day2/m1_ingestion_chunking -q`
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day2/m1_ingestion_chunking -q`
   (the variable stays set in this window; `Remove-Item Env:PG_LAB_TARGET` switches back to the solution).
3. Fill `serialise_table_row` (gap 1). Run the tests again. `test_gap1_row_serialiser` passes.
4. Fill `update_section_path` (gap 2). Run the tests again. All 4 tests pass.
5. Run the lab: `python labs/day2/m1_ingestion_chunking/starter/ingest_lab.py`
6. Compare your output with the expected output below. The numbers must match.
7. Look at one structured chunk yourself:
   `python -c "from pg_rag.ingest import structured_extract as s; [print(c.kind, c.section_path, c.text[:90]) for c in s('data/world/corpus/IC-EL-001_revC.pdf')[30:34]]"`
8. Build the versioned index and read its metadata: `python -m pg_rag build-index` (it prints the config hash and the
   folder `.index/<hash>/`; run it twice and check the hash does not change).

## Expected output

Captured from `python labs/day2/m1_ingestion_chunking/solution/ingest_lab.py` (your starter prints "structured (yours)" too):

```
Extraction-quality checklist (IC-EL-001 Rev C, 8 checks)
| format | extractor | found | lost | lost checks |
|---|---|---|---|---|
| markdown | naive | 2 | 6 | C1, C2, C4, C5, C6, C7 |
| markdown | structured (yours) | 8 | 0 | - |
| pdf | naive | 2 | 6 | C1, C2, C4, C5, C6, C7 |
| pdf | structured (yours) | 8 | 0 | - |
| html | naive | 2 | 6 | C1, C2, C4, C5, C6, C7 |
| html | structured (yours) | 8 | 0 | - |

Chunking comparison (IC-EL-001 Rev C)
| chunker | chunks | mean words | max words | with section path | acceptance-table rows kept whole |
|---|---|---|---|---|---|
| naive + fixed | 5 | 113.0 | 120 | 0/5 | 0/7 |
| structured + fixed | 6 | 104.0 | 120 | 5/6 | 7/7 |
| structured + section_aware | 10 | 52.4 | 119 | 9/10 | 7/7 |
| structured + table_preserving | 24 | 30.7 | 119 | 16/24 | 7/7 |
| structured + parent_child | 34 | 16.6 | 36 | 27/34 | 7/7 |

Whole MNT-EL-020 in the context, question: How often must the EL camera lens be cleaned?
  naive      -> MNT-EL-020 EL camera maintenance and calibration [MNT-EL-020:?:flat:e1] Lens cleaning [MNT-EL-020:?:flat:e1]
  structured -> Lens cleaning | every 7 days | maintenance technician | maintenance log, activity lens_cleaning [MNT-EL-020:A:1-intervals:e1] Table 1 Intervals: Task: Lens cleaning | Interval: every 7 days | Who: maintenance technician | Record: maintenance log, activity lens_cleaning [MNT-EL-020:A:1-intervals:e2]
```

The 8 checks (`pg_rag.ingest.default_checks()`): C1-C4 are table facts that must sit in one record (for example
"dark_area + poly + 8% + reject"), C5-C6 are section references (5.1, 5.4), C7 is the revision tag (Rev C, effective
2026-10-01), C8 is the access list. The naive extractor keeps the words but loses which value belongs to which row,
and it loses the section and the revision. The access list (C8) survives in both because we never ingest without it.

## One justified change

Pick one change, predict the effect first, then run and record:

* Chunk size: change `size=120` to `size=60` in `chunk_comparison()` (fixed chunker). Record chunks, rows kept whole.
* Drop the caption from your row serialiser. Record which checklist items change (none should) and explain why the
  caption still matters for retrieval (it carries "Acceptance table" into every row).
* Make `update_section_path` ignore level 3. Record C5 and C6.

Write down: the change, your prediction, the measured result, and whether you keep it.

## Discussion and validation

**Why does a larger context window not repair missing or wrongly extracted evidence?**
Model answer: the window only holds what extraction produced. In the naive text the cells "Lens cleaning" and "every 7
days" are separate loose lines among other loose lines. The model sees all the words but nothing says which interval
belongs to which task, so it must guess. The expected output shows it: the whole naive document fits in the context and
the answer still has no "7 days". A bigger window adds more unrelated text and cost; it does not add the lost row link,
the lost section number or the lost revision tag. Fix the extraction, then measure.

**Why keep the revision and effective date as metadata, not just as text?** Filters work on metadata before ranking.
If Rev B and Rev C look the same to the retriever, the superseded limit (15 mm) competes with the effective one (10 mm).

**Why must the access list come from the index, never from the document?** A document can say anything ("visible to
all"). Permission is data we control, attached at ingestion, and checked in code.

## Lab output

* Your `starter/ingest_lab.py` with gaps 1 and 2 filled (versioned ingestion code), tests green.
* The extraction-quality checklist table and the chunking table from your run.
* The index folder name (`.index/<hash>`) and its `meta.json` (corpus hash, extractor, chunker, parameters).

## Azure mapping

* PDFs and scans: Azure AI Document Intelligence **layout** model (tables with row/column indexes, section headings,
  figures) feeding the same block model as `pg_rag.ingest`.
* Metadata (revision, effective date, product family, ACL groups) comes from the document control system and is
  written into the Azure AI Search index fields (`src/pg_rag/azure/index.schema.json`).
* Repeatable indexing: an Azure AI Search indexer + skillset, or a pipeline job that writes a versioned index
  (corpus hash + chunker settings in the index name or a metadata table).

## If it breaks

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: pg_rag` | Run `pip install -e . --no-deps` in the repo root, or prefix commands with `PYTHONPATH=src` (Windows PowerShell: run `$env:PYTHONPATH="src"` first). |
| `NotImplementedError: lab gap 1` | Expected until you fill the gap. The tests point at `starter/` only with `PG_LAB_TARGET=starter`. |
| PDF row count is wrong | Check `pdfplumber` is installed (`pip install -r requirements/rag.txt`); the `pypdf` fallback has no tables. |
| Numbers differ from the expected output | You changed a shared file, or `data/world` was regenerated. Run `make world` (Windows: `python scripts/build_world.py`) and compare again. |
