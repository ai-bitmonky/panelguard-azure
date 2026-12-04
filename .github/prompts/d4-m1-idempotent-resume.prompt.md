---
name: d4-m1-idempotent-resume
description: Day 4 M1 - run a simulated side effect at most once across crashes (write-ahead ledger)
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day4/m1_orchestration_recovery/starter/recovery_lab.py`, function `run_side_effect_once`.

Rules, in order:
1. If `ledger.read()[key]["status"] == "done"`, return the stored `"result"` WITHOUT calling `execute`.
2. Otherwise write `{"status": "intent"}` for the key FIRST (write-ahead), using `ledger.write(data)`.
3. Call `result = execute(key)`. Do not catch its exceptions: a crash must leave the "intent" record behind.
4. Re-read the ledger, write `{"status": "done", "result": result}` for the key, and return `result`.

Use only `Ledger.read()` and `Ledger.write()`. No new imports. Explain in two sentences why step 2 must come before
step 3 and why the executor must also be idempotent. Do not run anything; I will run
`PG_LAB_TARGET=starter python -m pytest labs/day4/m1_orchestration_recovery -q`.
