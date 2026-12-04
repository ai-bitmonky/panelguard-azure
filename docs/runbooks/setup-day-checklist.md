# Setup-day checklist (trainer)

One page for the trainer on setup day. The participants follow [PARTICIPANT_SETUP.md](../../PARTICIPANT_SETUP.md).
The environment requirements are in [classroom-environment.md](classroom-environment.md).

## Before setup day (one week or more)

1. Send the participants the link to the repository and to `PARTICIPANT_SETUP.md`, sections A to E.
2. Ask the client's IT team to confirm: a GitHub Copilot licence and sign-in for every participant; the hosts in
   `PARTICIPANT_SETUP.md`, section A.3; the proxy address and company root certificate; the Copilot policy items in
   [copilot-in-the-classroom.md](copilot-in-the-classroom.md) (agent mode, prompt files, local MCP servers).
3. Ask which participants have an Intel Mac. They cannot run Day 5 on the laptop. Plan a partner for them.
4. If PyPI is blocked: build one offline package folder per operating system with
   `python scripts/offline_packages.py download --os <os> --python 3.12`. Copy the folders to a USB stick.
5. If the Azure path is used: run [azure-preflight-checklist.md](azure-preflight-checklist.md) with the client.

## The day before

1. On a clean laptop, follow `PARTICIPANT_SETUP.md` from section B to section E.
2. Run `python scripts/check_setup.py --network`. The last line must be `RESULT: PASS`.
3. Run each day's tests once: `python -m pytest labs -q`.
4. Download the optional Day 5 pretrained weights file (see `labs/day5/m2_training/README.md`, step 5).

## On setup day: per participant

| # | Item | How to check | Done |
|---|---|---|---|
| 1 | Python 3.11 to 3.13 (3.12 recommended) | `python --version` in the venv | ☐ |
| 2 | Repository cloned or forked into a short path | `git remote -v` | ☐ |
| 3 | Virtual environment active | the prompt starts with `(.venv)` | ☐ |
| 4 | All packages installed | `python -m pip check` prints `No broken requirements found.` | ☐ |
| 5 | Setup check passes | `python scripts/check_setup.py` ends with `RESULT: PASS` (Intel Mac: `--day 1-4`) | ☐ |
| 6 | VS Code uses the venv interpreter | the status bar shows `('.venv': venv)` | ☐ |
| 7 | Copilot Chat answers | the test question in `PARTICIPANT_SETUP.md`, section D.3 | ☐ |
| 8 | One lab runs with the starter | `PG_LAB_TARGET=starter python -m pytest labs/day1/m1_problem_framing -q` fails at `lab gap 1` (expected) | ☐ |
| 9 | Participant knows how to get updates | `git fetch upstream` (fork) or `git pull` (clone) | ☐ |

Fixes for common failures: `PARTICIPANT_SETUP.md`, section I (troubleshooting table).

## End of setup day

Write down who has no `RESULT: PASS` and the failing items; send them to IT the same day. Tell everyone: activate the
venv every morning, and get the updates at the start of each day (`PARTICIPANT_SETUP.md`, section B.4).
