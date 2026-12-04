# Day 4 · Module 3 — Agent-to-agent communication

## Outcome
Teams run an investigation agent and a knowledge agent that talk through typed, correlated, deadline-bound messages, make
failures and conflicts explicit, and decide **with evidence** whether delegation earns its overhead compared with the single
workflow.

## 90-minute plan

| Minutes | Who | What |
|---|---|---|
| 0-15 | Trainer | Agent cards (discovery), delegation boundaries, typed messages, correlation ids, deadlines, shared-context limits; tool vs agent; who owns evidence and the decision |
| 15-30 | Trainer | Copilot demo: fill the deadline rule and the conflict rule with `/d4-m3-agent-collaboration`; review before run |
| 30-55 | Participants | Repeat; run the five scenarios; read the interaction record of S3 (deadline) and S2 (conflict) |
| 55-75 | Teams | One justified change (below) and the retain/reject decision for delegation |
| 75-90 | All | Discussion: does delegation improve the task? What must not be shared between agents? A2A mapping (`src/pg_agents/a2a/A2A_PROTOCOL_NOTES.md`) |

## Trainer demo with GitHub Copilot

1. Open `src/pg_agents/a2a/cards.py`: two cards. The investigation agent may call history, maintenance, telemetry and
   `propose_work_order`, and may delegate to `knowledge-agent`. The knowledge agent has one tool (`ask_knowledge`) and no
   operational data. Each card lists what the agent **owns** and its **failure conditions**.
2. Open `src/pg_agents/a2a/bus.py`: the host opens a conversation **for the requester**; the knowledge agent learns who it works
   for from the bus, never from the message. Payloads with tokens, roles, groups, "requester" or transcripts are rejected.
3. Open `starter/collaboration.py`. Copilot Chat, agent mode: **`/d4-m3-agent-collaboration`**:

   > In `labs/day4/m3_agent_to_agent/starter/collaboration.py` fill gap 1 `deadline_rule(reply, attempt, max_attempts)`:
   > return "use" for a result, "retry" only for an error whose payload has `retryable: true` while `attempt < max_attempts`,
   > else "escalate". Fill gap 2 `conflict_rule(result)`: return an escalation reason when `result["conflicts"]` is not empty,
   > or when the result abstained or has no citations; else None. No loops, no sleeps, no new imports. Show the diff only.

4. **Review before run:**

| Check | What to look for |
|---|---|
| Logic | a timeout is retried at most once; a non-retryable error (not_authorised) is never retried; a conflict is never resolved by picking a revision |
| Deadlines | no `sleep`, no unbounded `while`; the bus already stops the knowledge agent at the deadline (simulated clock) |
| Shared context | the delegation payload carries the question and product family only; context is `case:<id>`, not the transcript |
| File access / network | none in the rules; `run_lab()` writes to `out/` only |
| Dependencies | standard library + `pg_agents`; no new package |
| Permissions | the knowledge agent uses the **requester's** document rights; it has no history/maintenance tools |

## Participants repeat

1. `python labs/day4/m3_agent_to_agent/solution/collaboration.py` — comparison table, verdict, S3 interaction record.
2. Fill the gaps in `starter/collaboration.py`; review with the checklist.
3. `PG_LAB_TARGET=starter python -m pytest labs/day4/m3_agent_to_agent -q`
   Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day4/m3_agent_to_agent -q`
4. Open `out/interaction_record.json`: find the correlation id, the deadline error, the retry and the escalation.

## Expected output

Captured from `solution/collaboration.py` (synthetic data, default knowledge source = the Day 2 `pg_rag` assistant;
simulated latency = fixed costs of 0.05 s per tool call, 0.30 s per knowledge call, 0.02 s per message hop):

```text
| style | task success | messages | tool calls | sim latency (s) | tokens |
|---|---|---|---|---|---|
| single_workflow | 5/5 | 0 | 21 | 6.3 | 2178 |
| two_agent | 5/5 | 12 | 21 | 6.54 | 3100 |

**Verdict (computed):** delegation does not improve task success on these scenarios; it adds 12 messages, 42.3% tokens and
3.8% simulated latency. Keep the single workflow for this task; retain the knowledge agent only if it is owned and reused
separately (another team, other workflows), where its card, deadline and permission boundary pay off.

two-agent interaction record, scenario S3 (deadline):
  t= 0.17s task   investigation-agent -> knowledge-agent     delivered ok
  t= 2.19s error      knowledge-agent -> investigation-agent delivered timeout: deadline passed at t=2.17s: work needed 5.00s more
  t= 2.21s task   investigation-agent -> knowledge-agent     delivered ok
  t= 4.23s error      knowledge-agent -> investigation-agent delivered timeout: deadline passed at t=4.21s: work needed 5.00s more
```

Scenarios: S1 planted story (EL-03 poly shift B) → `awaiting_approval` with a `clean_camera_lens` **proposal**; S2 the line still
uses superseded Rev B → **escalated** ("IC-EL-001 Rev B (in use on the line) states [..15..] mm, effective Rev C states [10.0] mm");
S3 knowledge source needs 5 s, deadline 2 s → two timeouts → **escalated**; S4 operator asks about the restricted supplier
agreement → no usable criterion → **escalated**, no restricted text in the report; S5 EL-01 mono distractor → **completed**, no
proposal. Token counts differ slightly with `PG_KNOWLEDGE=baseline` (tests use it); the success counts do not.

## One justified change
Pick one and measure it with `run_lab()` before and after:

(a) No retry: set `MAX_ATTEMPTS = 1` in your `collaboration.py` and run it again. S3 still ends `escalated`, after one
timeout instead of two: two-agent S3 simulated latency 4.23 s → 2.19 s, messages 12 → 10 in total.

(b) A longer deadline for S3. The knowledge agent needs 5.3 s for S3 (5 s delay + 0.3 s per knowledge call). Its card
allows at most 5 s (`max_deadline_s: 5.0` in `src/pg_agents/a2a/cards.py`). This limit is part of the agent contract, so
the bus refuses a longer deadline. Run S3 alone with 6 s:

```python
import dataclasses
from pg_agents.a2a.compare import SCENARIOS, compare
s3 = dataclasses.replace(SCENARIOS[2], deadline_s=6.0)
for r in compare([s3])["rows"]:
    print(r["style"], r["status"], r["sim_latency_s"], r["steps"][-1][:120])
```

Result: `single_workflow` finishes (`awaiting_approval`, 5.5 s simulated). `two_agent` is refused at once:
`invalid_input: deadline 6.0s above the recipient limit 5.0s` → `escalated`. With 5 s (the maximum) S3 still times out
twice, because 5 s is less than the 5.3 s of work. To let S3 finish with two agents, the knowledge agent's owner must
raise `max_deadline_s` on the card; that is a contract change, not a setting of the caller. Discuss: what does a 6 s wait
cost on the line, and who must agree to it? Note: the `success` column compares with S3's expected status `escalated`,
so a run that finishes shows `success False`. Read the `status` column.

(c) Give the knowledge agent a second capability that the single workflow lacks (for example answering for several
product families in one call) and see whether the verdict changes.

Record: the change, the table before/after, and your retain/reject decision with the numbers.

## Discussion and validation (model answers for the trainer)

**Does delegation improve this task?** Not on these five scenarios: same task success (5/5), more messages (12), more tokens
(+42%), slightly more simulated latency. It earns its overhead when the knowledge agent is **owned and reused separately** (a
documentation team runs it for several workflows), when it must run under a different identity or network zone, or when its
card lets other teams discover it. Otherwise, keep a tool call inside one workflow.

**Tool vs agent.** `ask_knowledge` is a tool: one call, one answer. The knowledge agent adds its own identity, card, deadline,
conflict reporting and refusal rules. If none of those matter, it should stay a tool.

**Who owns what?** The knowledge agent owns the criteria evidence (citations, revision status). The investigation agent owns
operational evidence, the conclusion and the escalation. People own approval and execution of work orders.

**What must not be shared between agents?** The requester's token or credentials (identity travels out of band, set by the host);
roles/groups claims; documents beyond the recipient's (and the requester's) rights; full transcripts - share `case:`/`evidence:`
references instead. The bus enforces all four (test `test_bus_rejects_identity_transcripts_and_bad_routes`).

**Conflicting findings.** When the line still runs Rev B and the effective revision is C with a different limit, the agent does
not choose: it escalates to the criteria owner (quality engineer). Choosing silently is how a superseded limit reaches production.

**Interoperability.** Our card/message/result/error map onto A2A Agent Card, Message, Task/Artifact and task states (see
`A2A_PROTOCOL_NOTES.md`). The simulation is in-process on purpose: same contracts, no network.

## Lab output
* Two-agent interaction record: `out/interaction_record.json` (all messages, correlation ids, simulated times)
* Comparison and decision: `out/delegation_comparison.md` / `.json` + your written retain/reject justification

## Azure mapping
* Each agent: its own **Entra agent identity** or managed identity; hosted on **Foundry Agent Service** or Azure Container Apps
  with **Microsoft Agent Framework** (`agent-framework-a2a`, prerelease package, for A2A client/server).
* Calling another agent: Foundry **A2A tool** (`a2a`, protocol 1.0, GA; `a2a_preview` 0.3 is preview); exposing an agent:
  Foundry A2A endpoint (Entra ID only, Foundry Agent Consumer role).
* Requester rights: on-behalf-of token to **Azure AI Search** with security trimming; never a token inside a message.
* Delivery log → **Foundry tracing / Application Insights**; denials → audit store.

## If it breaks
* S3 loops or hangs → your deadline rule retries forever; check `attempt < max_attempts`.
* S2 ends `awaiting_approval` → the conflict rule ignores `result["conflicts"]`.
* S4 shows supplier text → you bypassed `PolicyEngine`/`filter_answer_for`; the requester (operator) may not read SQA-PV-007.
* `unknown_conversation` → you sent a message without `bus.open_conversation(requester)` (host step).
* `NotImplementedError: lab gap N` → that gap is still open (expected in the starter).
