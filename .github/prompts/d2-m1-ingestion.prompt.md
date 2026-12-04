---
name: d2-m1-ingestion
agent: agent
description: Day 2 M1 - write the table-row serialiser and the section-path tracker for structure-preserving extraction
---
You are helping with the PanelGuard Day 2 M1 lab. Open `labs/day2/m1_ingestion_chunking/starter/ingest_lab.py`.

Fill in only the two functions marked `lab gap 1` and `lab gap 2`. Do not change any other code.

1. `serialise_table_row(header, row, caption, section_path)` must return one self-describing record:
   `Table <caption>: <Header 1>: <value 1> | <Header 2>: <value 2> ...`. Skip empty cells. Collapse whitespace with
   `norm_ws` (already imported). Example: `Table 5.4 Acceptance table: Defect: crack | Product: mono | Limit: length > 10 mm | Action: reject`.
2. `update_section_path(path, level, title)` returns the new heading path. Level 1 is the document title and is not part
   of the path (return `[]`). Level 2 starts a new path `[title]`. Level 3 keeps its level-2 parent. Deeper levels work the same way.

Rules: pure Python, no new imports, no file or network access, no new dependencies. Explain each function in two sentences.
Then show the command to test it: `PG_LAB_TARGET=starter python -m pytest labs/day2/m1_ingestion_chunking -q`.
