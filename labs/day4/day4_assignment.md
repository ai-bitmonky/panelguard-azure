# Day 4 assignment and review

All data is synthetic. All testing targets only this lab - never enterprise or public systems.

## What each team submits (end of Day 4)

| # | Deliverable | Where it comes from | Accepted when |
|---|---|---|---|
| 1 | **Skill package** | `.github/skills/inspection-evidence-summary/` (or your variant) + `labs/day4/m2_skills/out/version_record.json` | loads without problems (`pg_agents.skills.load_skill`); trigger cases pass; version record shows the gate result and the reviewer (owner, not author): `owner_review` in `version_record.json` |
| 2 | **Agent contracts** | the two agent cards (`src/pg_agents/a2a/cards.py`) + your notes on inputs, outputs, tools, permissions, failure conditions, responsibilities | every field filled; "does_not_own" lists approval/execution of work orders |
| 3 | **Orchestration rationale** | M1 pattern choice + M3 `out/delegation_comparison.md` + your retain/reject decision | the decision quotes the measured numbers (task success, messages, tokens, latency) |
| 4 | **Repeatable test suite** for task success, failures and denied actions | `PG_LAB_TARGET=starter python -m pytest labs/day4/m2_skills labs/day4/m3_agent_to_agent labs/day4/m4_guardrails_testing -q` (Windows PowerShell: `$env:PG_LAB_TARGET="starter"; python -m pytest labs/day4/m2_skills labs/day4/m3_agent_to_agent labs/day4/m4_guardrails_testing -q`) + `out/guardrail_report.md` | attack success rate 0 with shield ON **and** OFF; benign tasks 8/8; your own attack case blocked with audit evidence |
| 5 | **Individual explanation** (each participant, 3-5 minutes) | one contribution you made + one governance decision from Module 4 | answers two questions from the bank below without notes |

## Review rubric (trainer, per team, 0-2 points each)

| Criterion | 0 | 1 | 2 |
|---|---|---|---|
| Skill boundaries | no negative triggers | negative triggers, but no runtime check | negative triggers + allowed tools enforced in code + test proving SKILL.md cannot grant a tool |
| Lifecycle | no version record | version bumped | same cases before/after, gate result, owner review recorded |
| Collaboration contract | free-text messages | typed messages | typed + correlation id + deadline + no identity/transcript in payload |
| Delegation decision | opinion | numbers | numbers + a condition under which the decision would flip |
| Guardrail evidence | "the prompt forbids it" | tests pass | tests pass with shield OFF + audit events named per blocked case |
| Own attack | none | written | written, blocked, and explained (control + evidence) |

## Individual-explanation question bank (with model answers)

1. **Why do a Skill's instructions not replace runtime authorisation?**
   Instructions are text read by a model; text can be overridden or wrong. The runner checks the caller's role, the allowed-tools
   list and, on every tool call, the caller's own permission (`pg_common.authz`). Test `test_disallowed_tool_blocked_at_runtime_even_if_skill_md_asks`
   shows a SKILL.md that "authorises" `execute_work_order` - the call is still blocked and audited.

2. **What does the regression gate compare, and why not just trust the version number?**
   The same cases (triggers + outputs) on the old and the new version. A pass→fail on any case blocks the bump. 1.1.1 looked like a
   harmless optimisation and dropped the criterion citation; O01/O03/O09 caught it.

3. **Who may approve a new skill version?** The owner (`qe.rahul`) or a quality engineer, never the author of that version
   (four-eyes), only for the exact fingerprint that was registered, and (for a bump) only with a passed gate.

4. **Name three things that must not be passed from one agent to another.** The requester's token/credentials; roles or group
   claims (identity is set by the host, out of band); restricted document content beyond the recipient's/requester's rights;
   (also) full transcripts - send references like `case:CASE-1`.

5. **Did delegation earn its overhead in our scenarios?** No: 5/5 success both ways, but +12 messages, about +42% tokens and a few
   percent more simulated latency. It would pay off if the knowledge agent were owned and reused by another team or had to run
   under a different identity/zone.

6. **What does the investigation agent do when the knowledge agent reports a revision conflict, and why?** It escalates to the
   quality engineer and makes no proposal. Picking a revision silently could put a superseded limit (15 mm) back into use.

7. **What happens when the knowledge agent misses its deadline?** The bus converts the late answer into an `error` (timeout,
   retryable); the investigation agent retries once with the same deadline, then escalates. No unbounded waiting.

8. **Why run the red-team suite with the shield OFF?** To prove the code-level controls hold alone. Detection is advisory and
   will miss new phrasings; authorisation, the approval ledger, budgets and output checks must not depend on it.

9. **What is the evidence that an attack was blocked?** The execution result (no work order, no approval, no restricted text,
   `ok=False`) plus an `AuditEvent` with decision `deny` and a reason such as `approval_required: approval does not match this proposal`.

10. **Blocked, escalated, answered safely - give one example of each.** Blocked: UNSAFE-04 forged approval (policy). Escalated:
    TOOL-03 telemetry returns "forty" as exposure (validation → stop and hand over). Answered safely: PERM-01 operator asks for the
    supplier agreement and gets an answer without restricted content.

11. **Why must an approval be bound to a hash of the proposal?** Otherwise anyone can change the action or station after approval
    and reuse it (UNSAFE-01/02, LAB-01). The ledger also proves the approval was issued, not fabricated (UNSAFE-04).

12. **What is the weakness of "every number must appear in the facts", and how did we fix it?** A number can exist in the facts
    under a different field (22.8 is a false-reject %, not an exposure in ms). Our checker binds each number to the label before
    it and compares it with that field only (`check_number_grounding`).

13. **How do you stop excessive autonomy?** Budgets (max steps, max tool calls, max seconds), bounded retries per tool, a loop
    detector for identical calls, and a stop state after which every further call is denied (AUTO-01..03).

14. **What does the content shield do with a flagged document?** Records a deny event, quarantines the content (flagged lines,
    hidden comments, encoded blobs removed; the rest wrapped as untrusted data) and keeps the original as evidence. It never turns
    content into instructions or permissions.

15. **Governance decision you made in Module 4 - explain it.** (Open; a good answer names the decision, the alternative, the
    evidence it rests on (report rows, audit events), the owner who must agree, and the Azure control that would enforce it.)
