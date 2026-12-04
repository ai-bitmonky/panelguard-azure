# Day 1 — Architecture, production design and security

Theme (curriculum): choose, defend and adapt the architecture and governance for a business use case. Six teaching hours; no
introductory architecture survey. Day 1 is a **design workshop**: teams draw and defend architectures; code is small Python the
trainer generates with GitHub Copilot, the room reviews **before** running, and participants repeat.

## The day at a glance

| Block | Module | Team output | Code (reviewed, then run) |
|---|---|---|---|
| 90 min | [M1 Problem framing and architecture selection](m1_problem_framing/README.md) | problem/metric sheet, first architecture, ADR | `validate_request.py` — input validation |
| 90 min | [M2 Hybrid ML and LLM architecture design](m2_hybrid_design/README.md) | revised hybrid diagram, component contracts, escalation logic | `hybrid_decision.py` — typed contracts + decision |
| 90 min | [M3 Production design and governance boundaries](m3_governance/README.md) | production architecture, access matrix, policy tests | `rbac_decision.py` — role-based access decision |
| 90 min | [M4 Failure scenarios and architecture correction](m4_failure_scenarios/README.md) | final architecture, failure table, revised ADR; **Day 1 review** | `failure_routing.py` — fail-safe routing |

Assignment: [m4_failure_scenarios/day1_assignment.md](m4_failure_scenarios/day1_assignment.md) · Review checklist:
[m4_failure_scenarios/day1_review_checklist.md](m4_failure_scenarios/day1_review_checklist.md) · Individual questions:
[m4_failure_scenarios/individual_questions.md](m4_failure_scenarios/individual_questions.md)

Reference answers (show **after** teams present): [docs/architecture/](../../docs/architecture/README.md),
[docs/adr/](../../docs/adr/README.md), [docs/governance/](../../docs/governance/governance-matrix.md). Blank templates in one place:
[docs/templates/](../../docs/templates/README.md).

## Every lab folder has the same shape

```
mK_<name>/
  README.md        outcome · 90-minute plan · Copilot demo + review checklist · participant steps · expected output ·
                   one justified change · discussion (model answers) · lab output · Azure mapping · if it breaks
  starter/         the code with 3 small gaps: "# TODO(lab)" + NotImplementedError("lab gap N")
  solution/        the complete reference
  test_d1mK_*.py   tests; default target = solution, participants use PG_LAB_TARGET=starter
  *.md             one-page templates (filled references in reference/ or docs/)
```

Copilot prompt files for the demos: `.github/prompts/d1-m1-validate-request.prompt.md`, `d1-m2-hybrid-decision`,
`d1-m3-rbac-decision`, `d1-m4-failure-routing` (type `/` + the name in Copilot Chat).

## Run everything

From the repository root. Set up once with `make setup`. Windows has no `make`: run the two `pip install` lines from
`SETUP.md` instead (`pip install -r requirements/dev.txt`, then `pip install -e . --no-deps`). Without the setup, prefix each
command with `PYTHONPATH=src`.

```bash
python -m pytest labs/day1 labs/capstone -q                         # reference solutions
PG_LAB_TARGET=starter python -m pytest labs/day1/m1_problem_framing -q   # a participant's own work
```

Windows PowerShell:

```powershell
python -m pytest labs/day1 labs/capstone -q
$env:PG_LAB_TARGET="starter"; python -m pytest labs/day1/m1_problem_framing -q
Remove-Item Env:PG_LAB_TARGET    # back to the reference solutions
```

In PowerShell, `$env:PG_LAB_TARGET="starter"` stays set for the whole window. Every later test run then checks the starter, until
you run `Remove-Item Env:PG_LAB_TARGET`. Without the setup, also run `$env:PYTHONPATH="src"` once in the window.

Test counts per module (reference solutions): M1 `57 passed`, M2 `26 passed`, M3 `64 passed`, M4 `35 passed`. A finished
starter gives the same count. M3 gains one test for each check you add to `records.json`.

Everything runs offline: no network, no API key, no Azure subscription. All records and fixtures are synthetic.

## Test results

Captured on the build machine (2 shared CPU cores), reference solutions, 313 tests in total:

```text
first full run:   2 failed, 311 passed in 0.66s
after the fixes:  the 2 failed tests re-run -> passed
```

(The two fixes: missing "Options" headings in ADR-005/ADR-008, and a floating-point edge in the Wilson interval at k = n.)
Expect `313 passed` in well under a minute.

## Trainer preparation (evening before)

1. Run the test command above once; run each `solution/*.py` once to see the tables.
2. Keep a clean copy of `m4_failure_scenarios/scenarios.json` (you will edit it live).
3. Print or share the templates: `docs/templates/`.
4. Open `docs/architecture/inspection-architecture.md` in a Markdown preview with Mermaid support (VS Code built-in preview with
   a Mermaid extension, or GitHub) and check the diagrams render on the projector.
5. Decide the four teams; each needs one laptop with VS Code + GitHub Copilot for the demos.
