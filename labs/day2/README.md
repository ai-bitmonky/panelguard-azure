# Day 2 - Industrial RAG engineering

Theme: build an inspection-criteria assistant and explain which ingestion, retrieval and grounding decisions improve
quality. The assistant (`pg_rag`, use case 3) **assists** inspection decisions. It never overrides the classifier or
the quality engineer.

| Module | Folder | You fill in | Lab output |
|---|---|---|---|
| M1 Ingestion and context engineering | `m1_ingestion_chunking/` | table-row serialiser, section-path tracker | ingestion/chunking code + extraction-quality checklist |
| M2 Retrieval selection and benchmarking | `m2_retrieval_benchmark/` | reciprocal rank fusion, ACL filter | benchmark table + ADR |
| M3 Grounded generation and verification | `m3_grounded_generation/` | citation verification, abstain rule | answer function, citation checks, no-answer cases |
| M4 Evaluation and improvement | `m4_evaluation_improvement/` | faithfulness metric, before/after diff | before/after report, failure taxonomy, next experiment |

Also here: `RESULTS.md` (all numbers, computed by `make_results.py`), `day2_assignment.md`, `extension_3h/` (optional
3-hour RAG extension), `heldout_ledger.json` (which configuration the held-out questions were reported for).

Everything runs offline: no API key, no Azure subscription. Run all Day 2 tests (about 10 s):

```
python -m pytest tests/rag labs/day2 -q
```

Each lab's tests run against `solution/` by default. Point them at your work with `PG_LAB_TARGET=starter`.
Windows PowerShell: `$env:PG_LAB_TARGET="starter"` sets it for this window; `Remove-Item Env:PG_LAB_TARGET` switches
back to the solution.

The command-line tool used in all four modules:

```
python -m pg_rag ask "What is the dark area reject limit for poly cells?" --as op.asha --product poly
python -m pg_rag checklist
python -m pg_rag benchmark
python -m pg_rag experiment --change rerank=true
python -m pg_rag build-index
```

People you can ask as: `op.asha` (operator), `qe.rahul` (quality engineer), `ml.neha`, `mp.vikram` (maintenance),
`aud.meera` (auditor, the only one in `supplier-quality`), `agent.investigator` (agent identity).

## API (the same assistant over HTTP)

Start the server in one terminal. Send the requests from a second terminal.

```
python -m uvicorn pg_rag.api:app --port 8081
curl -s localhost:8081/healthz
curl -s localhost:8081/readyz
curl -s -X POST localhost:8081/v1/ask -H "X-PG-Principal: op.asha" -H "Content-Type: application/json" \
     -d '{"question": "What is the dark area reject limit for poly cells?", "product_family": "poly"}'
```


Windows PowerShell (the server command is the same):

```
Invoke-RestMethod http://localhost:8081/healthz
Invoke-RestMethod http://localhost:8081/readyz
Invoke-RestMethod -Method Post -Uri http://localhost:8081/v1/ask -Headers @{"X-PG-Principal"="op.asha"} -ContentType "application/json" -Body '{"question": "What is the dark area reject limit for poly cells?", "product_family": "poly"}'
```

`curl.exe` also exists on Windows 10/11. Use it for the two GET requests (`curl.exe -s localhost:8081/healthz`).
Use `Invoke-RestMethod` for the POST, because Windows PowerShell 5.1 removes the double quotes inside the JSON
when it passes the JSON to `curl.exe`.

Expected: `{"status":"ok"}`, then `{"status":"ready","chunks":197,"config":"selected","fingerprint":"48d99e3d26f9"}`,
then an answer with "8%" and two citations (IC-EL-001 rev C, sections 5.2 and 5.4).

`X-PG-Principal` is a dev-only header (ignored unless `PG_ENV=dev`; `dev` is the default when `PG_ENV` is not set). In Azure the principal comes from the Entra ID
token that Container Apps built-in authentication validated (`pg_common.entra`, see
`docs/runbooks/identity-and-auth.md`). No or unknown principal gives 401. Access trimming
still happens inside the assistant, so the API cannot show `op.asha` the supplier agreement. The answer carries
`trace_id`, also sent as the `X-Trace-Id` header. Stop the server with Ctrl+C when you are done.
