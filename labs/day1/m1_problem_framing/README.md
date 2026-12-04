# Day 1 · Module 1 — Problem framing and architecture selection

## Outcome
Each team leaves with a filled problem/metric sheet, a first architecture with its trust boundaries, one decision record, and a
reviewed Python validator that refuses bad inspection requests before any model sees them.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | The case: EL inspection on `EL-03`, line `L2`, `PUNE-01`. Lanes PASS / STOP / REVIEW / NO_VERDICT. The contract asks for > 95% accuracy. Ask: "95% of what, measured how?" |
| 10-30 | Teams | Fill `problem_metric_sheet.md` (incl. takt-time arithmetic) and pick a task type with `task_type_decision.md` |
| 30-45 | Teams | Draw a first architecture; fill `architecture_canvas.md`; write one ADR with `adr_template.md` |
| 45-55 | Trainer | Challenge: missing inputs (line speed? label agreement? connectivity?) and unrealistic assumptions ("the cloud is always there", "reviewers are perfect") |
| 55-65 | Trainer | Copilot demo: generate the gaps of `validate_request.py`, **review before run**, then run the tests |
| 65-80 | Participants | Repeat the demo individually (below) |
| 80-90 | All | Discussion questions; trainer shows the reference answer |

## Trainer demo with GitHub Copilot

1. Open `labs/day1/m1_problem_framing/starter/validate_request.py` in VS Code. Show the three `TODO(lab)` gaps.
2. In Copilot Chat (agent mode) run the saved prompt **`/d1-m1-validate-request`** (file
   `.github/prompts/d1-m1-validate-request.prompt.md`). The core of it:

   > Complete the three functions marked TODO(lab) (`check_image_source`, `check_image_uri`, `check_sha256`) so that
   > `validate_request(raw, image_bytes)` returns `(InspectionRequest, [])` for a valid request and `(None, problems)` otherwise.
   > Accept only `https://<account>.blob.core.windows.net/<container>/<blob>` from the allow-list; reject other schemes, hosts,
   > credentials, query strings and `..`. Never raise. Standard library only. No network, no file access. Show the code; do not run anything.

3. **Review before run** — read the generated code aloud with the room and tick:

| Check | What to look for |
|---|---|
| Logic | exactly-one rule counts all three sources; `..` and `.` segments rejected; hash compared lower-case; empty string treated as missing |
| File access | no `open()`, no `os.path`, no reading the URI target |
| Network calls | no `requests`, `urllib.request`, `httpx`; `urlsplit` only parses text |
| Dependencies | standard library + Pillow + pydantic only (already in `requirements/base.txt`) |
| Permissions | the validator decides nothing about *who* may submit: that is Module 3; it never turns a bad request into a decision |
| Failure behaviour | every branch returns problems; no bare `except: pass`; the outer function never raises |

4. Run the tests against the starter, then show the reference.

## Participants repeat

From the repository root (run `make setup` once, or on Windows the two `pip install` lines in `SETUP.md`; without setup, prefix
commands with `PYTHONPATH=src`, PowerShell: `$env:PYTHONPATH="src"`):

1. `python labs/day1/m1_problem_framing/solution/validate_request.py` — see what good and bad requests look like.
2. Open the starter, use `/d1-m1-validate-request` in Copilot Chat, **review** with the checklist above.
3. `PG_LAB_TARGET=starter python -m pytest labs/day1/m1_problem_framing -q`

   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1/m1_problem_framing -q`
   (the variable stays set in this window; `Remove-Item Env:PG_LAB_TARGET` switches back to the solution).
4. Fix until green (`57 passed`). Then compare your code with `solution/validate_request.py`.

## Expected output

Demo (`solution/validate_request.py`, captured):

```text
valid request                    ACCEPTED
wrong hash                       REJECTED
    - image_sha256.mismatch: image bytes do not match image_sha256 (corrupted or swapped in transit)
two image sources                REJECTED
    - image.ambiguous: more than one image source given (image_uri, image_bytes); give exactly one
path-like URI                    REJECTED
    - image_uri.scheme: only https:// blob URIs are accepted, got scheme 'file'
future timestamp + attempt 7     REJECTED
    - captured_at.future: captured_at is in the future (2026-11-28T10:00:00+00:00); check the camera clock
    - attempt.range: attempt 7 is outside 1..3
corrupt image                    REJECTED
    - image.corrupt: image cannot be decoded (UnidentifiedImageError)
    - image_sha256.mismatch: image bytes do not match image_sha256 (corrupted or swapped in transit)
```

Tests: `python -m pytest labs/day1/m1_problem_framing -q` → `57 passed`. A finished starter gives the same result.
Against an unfinished starter you will see `NotImplementedError: lab gap N` (unchanged starter: `53 failed, 4 passed`).

## One justified change
Each team changes **one** limit in `Limits` and justifies it from the line, e.g. `max_attempt` from 3 to 2 to match `SOP-EL-010`
("max 2 photos, then manual review"), or `max_clock_skew_s` from the camera's real clock-sync tolerance. Record: the old value,
the new value, the source of the number, which test you changed or added, and what happens on the line when it triggers.

## Discussion and validation (model answers for the trainer)

**Why is an LLM required or not required here?** Not for the pass/stop decision: it must be calibrated, measurable on a fixed test
set, reproducible and fast (inside a 300 ms p95 budget). An image classifier + policy code does that. An LLM is useful next to the
decision: answering "what is the crack limit for poly under Rev C?" from approved documents with citations, and wording
investigation reports from facts. Rule: if you cannot measure the LLM's contribution on a fixed test set, it does not decide.

**Where do errors cause business loss?** A missed defect ships a weak cell into a module: field failure and warranty cost, hard to
recover. A false reject scraps or reworks a good cell and loads reviewers; too many and operators stop trusting the system. Hidden
loss: a validator that accepts a wrong-hash or wrong-part photo puts a correct decision on the wrong part — traceability is gone.

**What evidence is needed to approve a release?** A release-gate report on a frozen, leakage-free test set: accuracy with class counts
and Wilson lower bound, escape and false-reject rates with intervals, review rate, per-variant and per-station recall, calibration
error, p95 latency on the target hardware, no regression vs production. Then shadow on live traffic and a canary line, each approved
by a named quality engineer.

**"95% accuracy" — of what?** The browser lab's 95% is defect *recall* at a cut-off that sends about half the line to review; as a
classifier it is about 82% accurate ([evidence](../../../docs/evidence/EVIDENCE.md)). Acceptance uses accuracy = correct ÷ all evaluated, abstentions shown.

## Lab output
* Problem/metric sheet (`problem_metric_sheet.md`, filled)
* First architecture (whiteboard photo + `architecture_canvas.md`)
* One decision record (`adr_template.md` → `ADR-T<team>-001.md`)
* Reviewed `starter/validate_request.py` passing its tests

## Azure mapping
* The validator runs at the front door of `pg-inference` on the edge (Azure Arc-enabled Kubernetes) and of any cloud API behind
  Azure API Management (which adds payload-size limits and JWT validation before our code runs).
* Blob URIs point to ADLS Gen2 container `raw-images`; the service reads them with its managed identity (`id-inference-*`), so
  SAS tokens are refused by design. Shared-key access is disabled on the account.
* Rejected requests are logged with a `trace_id` to Application Insights and become NO_VERDICT for a person, never PASS.

## If it breaks
* `ModuleNotFoundError: pg_common` → run from the repo root with `PYTHONPATH=src` (PowerShell: `$env:PYTHONPATH="src"`), or
  `make setup` (Windows: `pip install -e . --no-deps`).
* `NotImplementedError: lab gap N` → that gap is still open in the starter (expected).
* `PIL` missing → `pip install -r requirements/base.txt`.
* Copilot wants to call `requests` to "check the URI exists" → reject it in review: validation never fetches anything.

Reference answer for the design part (show **after** teams present): [reference/README.md](reference/README.md).
