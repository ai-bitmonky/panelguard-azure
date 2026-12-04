# Day 5 · Module 4 — Inference, MLOps and the integrated demonstration

Models and images here are **synthetic** smoke models (tiny CNN, 64 px). Latency numbers were measured on the course
machine: **2 CPU cores shared with other jobs, no GPU**. Neither says anything about a real line or the client's hardware.

## Outcome
Each participant serves the exported ONNX model behind the inspection API, replays a line and reads p95 latency
against the takt budget, clears reviews in the console, takes a candidate through release gate -> shadow -> canary ->
production, recovers from a bad model with a rollback, detects drift, picks an active-learning batch, and replaces the
Day 3-4 `recorded_results.jsonl` stub with real service output (via `PG_RECORDED_RESULTS`, without overwriting the stub).

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | The serving path: decode -> quality gate -> same preprocessing -> ONNX Runtime -> calibration -> policy -> review queue / audit / trace / metrics. Edge vs cloud. |
| 10-25 | Trainer | Start the service and the console (commands below); show `/readyz`, `/v1/model`, `/metrics`; one PASS, one STOP, one REVIEW, one NO_VERDICT (black image). |
| 25-35 | Trainer | Copilot demo: fill gap 1 (fail-safe `decide`) and gap 2 (`rollback`) with the saved prompt; **review before run**. |
| 35-65 | Participants | Repeat; run the scripted scenario; read `m4_summary.json` step by step. |
| 65-80 | Teams | One justified change (below); integrate with the investigation flow from Days 3-4 using your `recorded_results_from_service.jsonl` (`PG_RECORDED_RESULTS`). |
| 80-90 | All | Discussion: how will you validate > 95 % and the agreed latency before a production release? |

## Trainer demo with GitHub Copilot

1. Open `labs/day5/m4_serving_mlops/starter/lab_m4.py`; show the gaps `decide` and `rollback`.
2. In Copilot Chat run **`/d5-m4-failsafe-rollback`** (`.github/prompts/d5-m4-failsafe-rollback.prompt.md`). Core of it:

   > Complete `decide(score, variant, thresholds, quality_ok, error)`: NO_VERDICT on an error, a bad photo, a missing /
   > NaN / out-of-range score, no usable gates (variant's own, else '*') or low > high; never PASS in those cases.
   > Complete `rollback(client, registry, principal_id, reason, registry_too)`: POST /v1/admin/model:rollback with the
   > caller's identity; raise RuntimeError if refused; optionally roll the registry back too. Do not run anything.

3. **Review before run**:

| Check | What to look for |
|---|---|
| Logic | every unusual input returns NO_VERDICT *before* any comparison with the gates; `score >= high` is STOP, `score < low` is PASS |
| File access | none in `decide`; `rollback` touches the registry folder only through `LocalFileRegistry` |
| Network calls | only the service's own admin endpoint through the given client |
| Dependencies | none new |
| Permissions | the caller's identity is sent; the service (not the lab) decides if that role may roll back; an operator gets 403 |
| Failure behaviour | a refused rollback raises with the reason; nothing is retried silently |

4. `PG_LAB_TARGET=starter python -m pytest labs/day5/m4_serving_mlops -q`, then the scenario.
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m4_serving_mlops -q`

NO_VERDICT demo (with the service from step 2 below running): send a black image. Expected output on the audit
machine: `no_verdict ['quality:blank', 'quality:too_dark', 'reshoot_requested']`. The same command works in bash and
PowerShell:

```text
python -c "import io; from PIL import Image; from pg_inference.client import InspectClient; b = io.BytesIO(); Image.new('L', (64, 64), 0).save(b, 'PNG'); r = InspectClient('http://127.0.0.1:8080').inspect(b.getvalue(), 'C-DEMO-BLACK'); print(r.decision.lane.value, r.decision.reason_codes)"
```

## Participants repeat

From the repository root, with `PYTHONPATH=src` (Windows PowerShell: `$env:PYTHONPATH="src"`).

1. Scripted scenario, all in-process, no server left running (35 s measured on the audit machine with 2 shared CPU
   cores; it trains one extra candidate):
   `python labs/day5/m4_serving_mlops/solution/lab_m4.py` — needs M2's `lab_output` (built automatically if missing).
2. Real servers in two terminals, then a third terminal for the replay (stop the servers with Ctrl+C when done).
   Use `python -m uvicorn`, not `uvicorn`: then the server runs with the same Python as the course packages.
   Set `PYTHONPATH=src` in each new terminal (or run `make setup` once).
   ```bash
   # terminal 1: the inspection service on the M2 bundle, writing review tasks into the console database
   PG_MODEL_DIR=labs/day5/m2_training/lab_output/bundle PG_REVIEW_DB=.state/review.sqlite \
     PG_LABELS_PATH=.state/labels.jsonl python -m uvicorn pg_inference.app:app --port 8080
   # terminal 2: the review console on the same database -> open http://127.0.0.1:8081
   PG_REVIEW_DB=.state/review.sqlite PG_LABELS_PATH=.state/labels.jsonl python -m uvicorn pg_console.app:app --port 8081
   # terminal 3: replay 100 test cells at 600 cells/min, then the latency benchmark
   python -m pg_inference.client replay --manifest labs/day5/m2_training/lab_output/data/manifest.frozen.json \
     --split test --limit 100 --rate 600 --out .state/replay.jsonl
   python -m pg_inference.bench --url http://127.0.0.1:8080 --n 100
   ```
   Windows PowerShell (one line per command; `$env:` variables stay set in that window only):
   ```powershell
   # terminal 1
   $env:PYTHONPATH="src"; $env:PG_MODEL_DIR="labs/day5/m2_training/lab_output/bundle"; $env:PG_REVIEW_DB=".state/review.sqlite"; $env:PG_LABELS_PATH=".state/labels.jsonl"
   python -m uvicorn pg_inference.app:app --port 8080
   # terminal 2
   $env:PYTHONPATH="src"; $env:PG_REVIEW_DB=".state/review.sqlite"; $env:PG_LABELS_PATH=".state/labels.jsonl"
   python -m uvicorn pg_console.app:app --port 8081
   # terminal 3
   $env:PYTHONPATH="src"
   python -m pg_inference.client replay --manifest labs/day5/m2_training/lab_output/data/manifest.frozen.json --split test --limit 100 --rate 600 --out .state/replay.jsonl
   python -m pg_inference.bench --url http://127.0.0.1:8080 --n 100
   ```
   Expected (audit machine, 2 shared CPU cores): the replay takes about 10 s (100 cells at 600 cells/min) and prints
   `"n": 100`, `"late": 0` and the lane counts (pass 52, review 10, stop 38 on the M2 baseline). The bench prints
   `images_per_s_sequential` (101.2 here), the latency of each stage, `"p95_within_takt": true` and the hardware.
   Latency differs per machine. `GET http://127.0.0.1:8080/readyz` returns `"ready":true`.
   In the console pick the reviewer (`op.asha`), clear a few tasks with **P** / **S**; try `aud.meera` (read-only: 403).
   A decision writes one line to `.state/labels.jsonl`.
3. Fill the gaps in `starter/lab_m4.py`; `PG_LAB_TARGET=starter python -m pytest labs/day5/m4_serving_mlops -q`.
   Expected with both gaps filled: `13 passed`. Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day5/m4_serving_mlops -q`
4. Point the Day 3-4 investigation at your own results with an environment variable. The committed
   `data/world/recorded_results.jsonl` is never changed, so there is nothing to restore:
   ```bash
   export PG_RECORDED_RESULTS=labs/day5/m4_serving_mlops/lab_output/recorded_results_from_service.jsonl
   # Windows PowerShell: $env:PG_RECORDED_RESULTS = "labs/day5/m4_serving_mlops/lab_output/recorded_results_from_service.jsonl"
   python -c "from pg_common import world; from pg_common.schemas import InvestigationCase; from pg_agents.workflow import run_deterministic; r = next(r for r in world.recorded_results() if r.decision.lane.value != 'pass'); rep = run_deterministic(InvestigationCase(case_id='D5-' + r.part_id, part_id=r.part_id, station_id=r.station_id, product_variant=r.product_variant, requested_by=world.principal('qe.rahul'))); print(world.recorded_results_path(), rep.status); print(*rep.steps, sep=chr(10))"
   unset PG_RECORDED_RESULTS                  # back to the reference stub (PowerShell: Remove-Item Env:PG_RECORDED_RESULTS)
   ```
   Your file has the same format. Only the `load_result` step changes: it now reads a result from your service (on the
   audit machine `C-0012-01 (poly) on EL-03: lane stop, calibrated score 1.00`). The history, maintenance and telemetry
   steps read the reference world database, which does not change. So on the audit machine the hypotheses
   (`lens_haze`, `exposure_calibration`) and the proposed work order (`clean_camera_lens`, status `awaiting_approval`)
   were the same as with the stub.

## Expected output

Scripted scenario, captured on the course machine (`lab_output/m4_summary.json`, shortened; 61 s in total). On the
audit machine (2 shared CPU cores) the run took 35 s and every line was the same except the latency:
`p50 6.85 ms, p95 9.21 ms`. Latency always differs per machine:

```text
latency_v1        p50 3.36 ms, p95 7.05 ms (in-process HTTP stack, 64 px tiny CNN, ORT 1 thread) | takt 1200 ms -> within
gate_v1           classroom limits: passed | ml/release_limits.yaml: FAILED (defect_escape_upper95)
replay_v1         120 test cells: pass 65, review 14, stop 41, no_verdict 0 | defects 51, auto-passed 2
console           5 reviews cleared by op.asha -> 5 labels written (labels.jsonl)
gate_v2_vs_v1     passed (no regression)            shadow_v2: lane agreement with v1 92.5 % (120 cells)
canary (v2)       60 cells: pass 20, review 8, stop 32 | defects 42, auto-passed 2 -> promoted to production
v4 (broken preprocessing)  activate -> 409 "self-test failed: golden logits differ by 6.15e+00" ; still serving v2
v3 (bad gate config, activated by mistake)  60 cells: pass 57, review 3, stop 0 | defects 42, auto-passed 39
rollback          by qe.rahul -> service on v2 again (instant), registry production stays v2
after rollback    60 cells: pass 20, review 8, stop 32 | auto-passed 2
drift, same line  (600 new cells vs 720 training cells)  max PSI 0.046 -> stable
drift, hazy lens  (240 cells)  PSI contrast 5.44, sharpness 8.28 -> ALARM
active learning   12 cells picked from the hazy batch (near_gate, drifted_slice); none from the frozen test split
recorded_results  60 InspectionResult lines written (same format as data/world/recorded_results.jsonl)
```

What to notice:
* The golden self-test stops a bundle whose **preprocessing** is wrong. It cannot see a wrong **gate config**: v3 passed
  the self-test and auto-passed 39 of 42 defects. Only the release process (registry + gate report + four-eyes) and live
  monitoring of lane shares catch that. Activating from a folder is a dev shortcut and is refused when `PG_ENV` is not `dev`.
* v1 passes the classroom limits but **fails the real release limits**: the Wilson upper bound of its escape rate is above
  10 %. With 83 test defects, a 3.6 % escape cannot be proven below 10 %. More test defects are needed, not a better story.
* Drift windows must span many modules. During development a 120-cell window (2 modules) of an *unchanged* process, compared with a 480-cell reference,
  gave a brightness PSI of 0.89 ("alarm"): cells of one module share brightness. Use shift-sized windows per variant.

Service latency of a realistic model, measured once on the course machine (2 shared CPU cores, no GPU; resnet18d at
224 px exported to ONNX, ORT 1 thread, 150 requests in-process): **p50 34.6 ms, p95 118.7 ms** end to end; model
inference p50 29.1 ms. The machine was also running a training job; on a quiet edge box expect less, and measure on the
target hardware before agreeing a limit.

## One justified change
Pick one and record what changed, why, and the numbers before/after:
* **Takt**: replay at the real line rate (`--rate`); count late answers; change `PG_ORT_THREADS` (1, 2, 4) and compare p95.
* **Canary rule**: write the automatic rollback condition (e.g. "defects auto-passed in audit sample > k per shift" or
  "auto-pass share moves by > 10 points vs shadow") and test it on the v3 replay.
* **Quality gate**: lower `PG_QUALITY_MIN_CONTRAST` / `PG_QUALITY_MIN_SHARPNESS` until hazy-lens cells become NO_VERDICT;
  what does it cost in reshoots on normal cells?
* **Audit sampling**: run `pg_vision.drift.audit_sample` on the replay results; how many auto-passed cells per shift must a
  person re-inspect to see a 2 % escape rate within a week?

## Discussion and validation
*Live plant deployment is outside the lab. How will you validate > 95 % project accuracy and the agreed latency before
a production release?* Model answer:
1. Agree the definition (accuracy of automated decisions + review rate + escape rate, with intervals) and the limits
   (`ml/release_limits.yaml`), signed by quality engineering.
2. A representative held-out set from the client's own line, split by module / batch / time, with enough defects to
   bound the escape rate (the gate refuses fewer than 30; to show "< 2 %" you need hundreds of defects).
3. Expert-agreed labels on that set (kappa reported).
4. Latency measured on the target edge hardware at line rate, p95 and p99, including camera and PLC handshake.
5. Shadow on the line (decisions logged, not acted on) until the agreement and lane shares are stable; then canary on
   one line with a written rollback rule; then production with audit sampling of auto-passed parts and drift watch.
6. Every step leaves evidence: gate report, registry events, audit log (hash chain), traces, MLflow runs.

## Lab output
* Integrated reference demonstration: `lab_output/m4_summary.json`, `lab_output/registry/` (versions + `stages.json`
  events), `lab_output/review.sqlite`, `lab_output/labels.jsonl`, gate reports `lab_output/gate_*.md`.
* Serving code: `src/pg_inference/` (service, quality gate, bench, client), `src/pg_console/` (console).
* Lifecycle plan: your team's one page — release gates, shadow/canary/rollback rules, drift and audit sampling, label
  updates — using the discussion answer above as the skeleton. Template: `lifecycle_plan_template.md`.
* `lab_output/recorded_results_from_service.jsonl` (read by the Day 3-4 workflow when `PG_RECORDED_RESULTS` points at it) and `lab_output/labelling_batch.jsonl`.

## Azure mapping
* **Edge**: the same FastAPI + ONNX Runtime container on **Azure Arc-enabled Kubernetes** (K3s / AKS Edge Essentials)
  with **Azure IoT Operations** (MQTT broker, OPC UA to the PLC); rollout by **GitOps (Flux)**; rollback = revert the
  commit or the admin call shown here.
* **Cloud**: Azure ML **managed online endpoint** with blue/green deployments and **mirrored traffic** for shadow
  (`ml/endpoints/online/`); Entra ID auth, no public network.
* **Registry**: Azure ML model registry via MLflow (`AzureMLRegistry`); promotion needs the QE app role.
* **Monitoring**: `/metrics` scraped by Azure Monitor managed Prometheus; traces to Application Insights; drift and
  audit-sample reports as scheduled Azure ML jobs.
* **Reviews and labels**: PostgreSQL Flexible Server instead of SQLite; images in ADLS Gen2.

## If it breaks
* `/readyz` returns 503 — the bundle did not load or its self-test failed; read `last_error` in `/v1/model`.
* Every answer is `no_verdict` with `model_unavailable` — no model loaded: set `PG_MODEL_DIR` or `PG_REGISTRY_DIR`.
* `401` — send the dev header `X-PG-Principal: svc.inference` (dev only); `403` — that identity lacks the role.
* Port already in use — another uvicorn is still running; stop it (Ctrl+C) or use another `--port`.
* The scenario takes longer than a few minutes — set `PG_TORCH_THREADS` to your core count (it trains one candidate).
* `ModuleNotFoundError: No module named 'fastapi'` when you start `uvicorn` — the `uvicorn` command belongs to another
  Python. Use `python -m uvicorn ...` with the course environment active.
