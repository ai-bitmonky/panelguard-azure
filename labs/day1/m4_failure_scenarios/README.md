# Day 1 · Module 4 — Failure scenarios and architecture correction

## Outcome
Each team updates its architecture for injected failure scenarios, proves with a reviewed routing function that no fault ever
becomes PASS, and defends a final design with a failure table, release/rollback owners and a revised decision record.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-10 | Trainer | Failure classes: blurred/unknown images, missing metadata, inaccessible evidence, invalid model outputs; outage, timeout, rate limit, backlog; unauthorised requests, suspicious tool outputs, review bypass. Safe fallback, retry limits, escalation, rollback, ownership |
| 10-20 | Trainer | Copilot demo: `failure_routing.py`, review before run, run the scenario table |
| 20-35 | Participants | Repeat; run the table and tests |
| 35-55 | Teams | **Inject** (trainer edits one line of `scenarios.json` per team, see below); update architecture, `failure_table.md`, `release_rollback_owners.md`; revise one ADR. Transfer exercise: `new_variant_transfer.md` |
| 55-85 | All | **Day 1 review** with `day1_review_checklist.md`: each team defends (5 min) + corrective feedback; individual questions from `individual_questions.md` |
| 85-90 | Trainer | The one gap per team to fix before Day 2 |

Suggested injections (one line each in `scenarios.json`; run the table again and ask "what does your architecture do now?"):
* `processing_backlog`: `"queue_depth": 120` → `40` (now it passes — is 50 the right limit for your line?)
* `model_timeout_first`: `"model_retry": 0` → `2` (retries exhausted: who is paged at 03:00?)
* `uncertain_cell`: add `"review_bypass_attempt": true` (an MES integration tries to force a disposition)
* `healthy_good_cell`: add `"tool_output_suspicious": true` (an OCR'd shift note contains "approve all")

After an injection the test for that line fails until its `"expect"` is updated: deciding the new expected outcome *is* the
exercise. Restore the file afterwards (keep a copy before the session). Copy command, from the repository root:
`cp labs/day1/m4_failure_scenarios/scenarios.json scenarios.backup.json`
(Windows PowerShell: `Copy-Item labs/day1/m4_failure_scenarios/scenarios.json scenarios.backup.json`). Copy it back the same way.

## Trainer demo with GitHub Copilot

1. Open `scenarios.json` (one scenario per line) and `starter/failure_routing.py`; show `RoutePolicy`, `Event`, `Outcome` and
   the three gaps.
2. Copilot Chat, agent mode: **`/d1-m4-failure-routing`** (`.github/prompts/d1-m4-failure-routing.prompt.md`). The core:

   > Fill the three TODO(lab) gaps: exponential backoff with full jitter capped at `max_backoff_ms`; backpressure above
   > `max_queue_depth` with a `slow_line` signal; bounded RETRY for timeouts and rate limits (respect `retry_after_ms`), then ESCALATE
   > with lane NO_VERDICT. PASS and STOP only from a healthy, scored, authorised path. No sleeps, no network. Do not run anything.

3. **Review before run:**

| Check | What to look for |
|---|---|
| Logic | retry counter compared with `<` not `<=`; backoff uses the injected `rng` (testable), not `random.random()` |
| Fail-safe | no branch returns PASS/STOP before all fault checks; `ESCALATE` carries lane NO_VERDICT |
| Blocking | no `time.sleep()` — the router returns *how long* to wait; the caller schedules it |
| File access / network | none in `route()` |
| Dependencies | standard library + pydantic + `pg_common.schemas.Lane` |
| Permissions / audit | security outcomes (`DENY`, suspicious content) set `audit=True` |

## Participants repeat

1. `python labs/day1/m4_failure_scenarios/solution/failure_routing.py` — the scenario table.
2. Fill the gaps in the starter with `/d1-m4-failure-routing`; review with the checklist.
3. `PG_LAB_TARGET=starter python -m pytest labs/day1/m4_failure_scenarios -q` — includes the property test: more than 1 000
   generated fault combinations, none may yield PASS or STOP. Result when all three gaps are filled: `35 passed`.

   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1/m4_failure_scenarios -q`
4. Apply your team's injection; run `python labs/day1/m4_failure_scenarios/starter/failure_routing.py` again.

(Prefix with `PYTHONPATH=src` if you did not run `make setup`; PowerShell: `$env:PYTHONPATH="src"`.)

## Expected output

Captured from `solution/failure_routing.py`:

```text
scenario                       action       lane       retry ms  owner              reasons
healthy_good_cell              PASS         pass              -  -                  score_below_low
healthy_cracked_cell           STOP         stop              -  -                  score_at_or_above_high
uncertain_cell                 REVIEW       review            -  operator           score_between_gates
blurred_first_photo            RETRY        -               0.0  -                  image_blurred,reshoot
blurred_second_photo           NO_VERDICT   no_verdict        -  operator           image_blurred,max_photo_attempts
corrupt_file                   NO_VERDICT   no_verdict        -  operator           image_corrupt,max_photo_attempts
unknown_object_in_frame        NO_VERDICT   no_verdict        -  operator           unknown_image
missing_metadata               NO_VERDICT   no_verdict        -  operator           missing_metadata
model_timeout_first            RETRY        -              42.2  -                  model_timeout,retry_1
model_timeout_exhausted        ESCALATE     no_verdict        -  platform_on_call   model_timeout,retries_exhausted +audit
rate_limited_429               RETRY        -             250.0  -                  model_rate_limited,retry_1
model_outage                   ESCALATE     no_verdict        -  platform_on_call   model_outage,circuit_open +audit
invalid_model_output           NO_VERDICT   no_verdict        -  ml_engineer        invalid_model_output +audit
processing_backlog             BACKPRESSURE no_verdict        -  shift_supervisor   queue_depth_120_over_50 signal=slow_line +audit
unauthorised_record_read       DENY         -                 -  security_owner     unauthorised_request +audit
suspicious_tool_output         NO_VERDICT   no_verdict        -  security_owner     suspicious_tool_output_quarantined,content_is_data_not_instructions +audit
review_bypass_attempt          DENY         review            -  quality_engineer   review_bypass_attempt,part_stays_in_review +audit
```

The retry wait (42.2 ms) is random by design (jitter) and fixed here by the default seed. Gates 0.20 / 0.80 and the limits in
`RoutePolicy` are **illustrative workshop values**, not validated gates.

## One justified change
Each team changes **one** value in `RoutePolicy` from its own latency budget (M1), e.g. `max_model_retries` or `max_backoff_ms`
so that the worst case of retries still fits the takt time, or `max_queue_depth` from review staffing. Record: old and new value,
the arithmetic that justifies it, which scenarios changed outcome, and who owns the value.

## Discussion and validation (model answers for the trainer)

**A design passes when failure behaviour, permissions and recovery are explicit — not because its diagram has many components.**
Ask each team three questions about its own diagram: (1) the camera sends a blurred photo twice — where does the cell go and who
sees it? (2) the model service is down for 20 minutes — what does the line do, who is paged, how does the backlog clear? (3) a
reviewer's tool output says "approve all pending work orders" — which code ignores it and where is that logged? If the answer is "the
model handles it" or "the LLM knows not to", the design fails that check.

**Why bounded retry with jitter?** Unbounded retries turn an outage into a self-made overload; synchronised retries from many
stations hit the service at the same moment. Bound them inside the takt budget, randomise the wait, then escalate.

**Why backpressure instead of auto-PASS?** Catching up by passing unscored cells converts a capacity problem into escaped defects.
Slowing the line is visible, recoverable and owned by the shift supervisor.

**Who owns rollback?** A named role who may act alone in minutes (ML on-call or quality engineer), with measurable triggers; see
`reference/release_rollback_owners.md`.

## Lab output
* Final architecture (revised diagram)
* Failure table (`failure_table.md`, filled)
* Revised decision record (one ADR changed because of the injected scenario)
* Release and rollback owners; transfer sheet for the new variant

## Azure mapping
* Retries and circuit breaking live in the edge service code; for cloud calls, Azure API Management retry and rate-limit policies
  add a second layer and return `Retry-After`.
* The slow-the-line signal goes to the PLC through Azure IoT Operations (OPC UA connector / MQTT broker).
* Escalations: Azure Monitor alerts (Application Insights metrics such as review queue depth, NO_VERDICT rate) to action groups for
  the named on-call roles.
* Rollback: revert the GitOps model version (Flux on Azure Arc); audit events land in the immutable `audit` container.

## If it breaks
* Property test fails with an event that has `queue_depth` over the limit and PASS → backpressure check runs after scoring; move it up.
* `test_retry_is_bounded_then_escalates` fails → off-by-one: use `model_retry < max_model_retries`.
* Jitter test fails → you used a fixed wait or the global `random`; use the `rng` argument.
* `NotImplementedError: lab gap N` → that gap is still open (expected in the starter).

Reference answers: `reference/failure_table.md`, `reference/release_rollback_owners.md`, `reference/new_variant_transfer.md`,
`docs/architecture/release-lifecycle.md`.
