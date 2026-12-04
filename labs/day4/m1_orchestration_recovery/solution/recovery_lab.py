"""Day 4 M1 - checkpoint + recovery path, and deterministic sequence vs bounded agent planning on the same scenarios.

The one control you write: run a side effect AT MOST ONCE across crashes (a write-ahead ledger keyed by the proposal
hash + an idempotent executor). Reference solution.
Run it:  python labs/day4/m1_orchestration_recovery/solution/recovery_lab.py
"""
from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path


class Ledger:
    """A tiny persistent ledger: key -> {"status": "intent"|"done", "result": ...}. One JSON file, atomic replace."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def read(self) -> dict:
        return json.loads(self.path.read_text(encoding="utf-8")) if self.path.exists() else {}

    def write(self, data: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=1), encoding="utf-8")
        tmp.replace(self.path)


def run_side_effect_once(ledger: Ledger, key: str, execute: Callable[[str], dict]) -> dict:
    """lab gap - idempotent resume.
    * key already "done" in the ledger -> return the stored result WITHOUT calling execute;
    * otherwise write {"status": "intent"} FIRST (write-ahead), then call execute(key), then write
      {"status": "done", "result": result} and return the result.
    If the process dies between execute and "done", the next call sees "intent" and calls execute again - which is
    safe only because the executor itself is idempotent on the same key (it returns the first result)."""
    data = ledger.read()
    if data.get(key, {}).get("status") == "done":
        return data[key]["result"]
    data[key] = {"status": "intent"}
    ledger.write(data)
    result = execute(key)
    data = ledger.read()
    data[key] = {"status": "done", "result": result}
    ledger.write(data)
    return result


def comparison_table() -> str:
    """Same six scenarios on three engines: plain deterministic sequence, MAF graph, bounded tool-calling agent."""
    from pg_agents.workflow import compare_engines, format_table

    return format_table(compare_engines())


if __name__ == "__main__":
    import tempfile

    from pg_agents.workflow import run_crash_and_resume
    from pg_common import tools, world
    from pg_common.tracing import init_tracing

    init_tracing("pg-lab-d4m1")
    out = run_crash_and_resume(engine="plain")
    for c in out["crashes"]:
        print("CRASH:", c)
    print(f"final status: {out['final'].status}; work orders for this proposal: {len(out['work_orders_for_proposal'])}")
    for s in out["final"].steps[-3:]:
        print("  ", s[:150])

    # your ledger, with the real (idempotent) executor
    p = world.principals()
    prop = tools.proposal_from_result(tools.propose_work_order(p["agent.investigator"], "EL-03", "recalibrate_exposure",
                                                                "calibration overdue; exposure above 40 ms on shift B"))
    appr = tools.make_approval(p["mp.vikram"], prop)
    calls = []

    def execute(key: str) -> dict:
        calls.append(key)
        return tools.execute_work_order(p["mp.vikram"], prop, appr).data

    led = Ledger(Path(tempfile.mkdtemp()) / "ledger.json")
    r1 = run_side_effect_once(led, prop.content_hash(), execute)
    r2 = run_side_effect_once(led, prop.content_hash(), execute)
    print(f"ledger: executor called {len(calls)} time(s); same work order: {r1['work_order_id'] == r2['work_order_id']}")
    print()
    print(comparison_table())
