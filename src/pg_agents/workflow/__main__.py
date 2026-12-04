"""CLI: python -m pg_agents.workflow {run,compare,crash,list} ...

    python -m pg_agents.workflow list
    python -m pg_agents.workflow run el03_false_rejects                        # MAF graph (default engine)
    python -m pg_agents.workflow run el03_false_rejects --engine plain          # the plain deterministic sequence
    python -m pg_agents.workflow run el03_false_rejects --agent                 # tool-calling agent variant
    python -m pg_agents.workflow run el03_false_rejects --approve-as mp.vikram  # then deliver an approval
    python -m pg_agents.workflow run el03_false_rejects --approve-as mp.vikram --reject --case-id CASE-reject-1
                                                       # the planner rejects; the decision is recorded with his id
    python -m pg_agents.workflow crash                                         # crash + resume demo (Day 4 M1)
    python -m pg_agents.workflow compare                                       # engine comparison table
State goes to $PG_STATE_DIR (default ./.state), traces to $PG_TRACE_DIR (default ./.traces).
"""
from __future__ import annotations

import argparse
import json
import sys

from pg_common.tracing import init_tracing


def _print_report(rep, verbose: bool = True) -> None:
    print(f"case {rep.case_id}: status = {rep.status}")
    for i, line in enumerate(rep.steps, 1):
        print(f"  {i:2d}. {line}")
    if verbose:
        print("facts:")
        for f in rep.facts:
            print(f"  [{f.id}]{'' if f.trusted else ' (UNTRUSTED)'} {f.summary}")
        print("hypotheses:")
        for h in rep.hypotheses:
            print(f"  ({h.confidence}) {h.text}  <- {', '.join(h.supported_by)}")
        if rep.proposal:
            print(f"proposal: {rep.proposal.action} on {rep.proposal.station_id} ({rep.proposal.proposal_id}, "
                  f"hash {rep.proposal.content_hash()[:12]})")
        for d in rep.denied_actions:
            print(f"denied: {d.actor_id} {d.action} {d.resource}: {d.reason}")
    print("usage:", json.dumps(rep.usage))
    print("trace_id:", rep.trace_id)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pg_agents.workflow")
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("scenario")
    r.add_argument("--engine", choices=["plain", "maf", "agent"], default="maf")
    r.add_argument("--agent", action="store_true", help="shortcut for --engine agent")
    r.add_argument("--approve-as", metavar="PRINCIPAL_ID",
                   help="after the run, decide the pending proposal as this person (a maintenance planner, e.g. mp.vikram)")
    r.add_argument("--reject", action="store_true",
                   help="needs --approve-as: that person rejects instead of approves (e.g. --approve-as mp.vikram --reject)")
    r.add_argument("--case-id")
    r.add_argument("--quiet", action="store_true")
    sub.add_parser("list")
    c = sub.add_parser("crash")
    c.add_argument("--engine", choices=["plain", "maf"], default="plain")
    sub.add_parser("compare")
    a = ap.parse_args(argv)
    if a.cmd == "run" and a.reject and not a.approve_as:
        r.error("--reject needs --approve-as <id>: the person who rejects, for example "
                "--approve-as mp.vikram --reject. The rejection is recorded with that id.")
    init_tracing("pg-agents")

    from .api import approve_case, compare_engines, format_table, run_crash_and_resume, run_scenario
    from .scenarios import SCENARIOS
    from .steps import SimulatedCrash

    if a.cmd == "list":
        for n, s in SCENARIOS.items():
            print(f"{n:22s} expect {s.expected_status:18s} {s.description}")
        return 0
    if a.cmd == "compare":
        print(format_table(compare_engines()))
        return 0
    if a.cmd == "crash":
        out = run_crash_and_resume(engine=a.engine)
        for cr in out["crashes"]:
            print("CRASH:", cr)
        _print_report(out["final"], verbose=False)
        print(f"work orders written for this proposal: {len(out['work_orders_for_proposal'])}")
        return 0
    engine = "agent" if a.agent else a.engine
    case_id = a.case_id or f"CASE-{a.scenario}-{engine}"
    try:
        rep = run_scenario(a.scenario, engine=engine, case_id=case_id)
    except SimulatedCrash as e:
        print(f"CRASH: {e}\nResume with: python -m pg_agents.workflow crash  (or pg_agents.workflow.resume_case)")
        return 2
    _print_report(rep, verbose=not a.quiet)
    if a.approve_as and rep.status == "awaiting_approval":
        print(f"\n--- approval by {a.approve_as} ---")
        rep = approve_case(case_id, a.approve_as, decision="reject" if a.reject else "approve",
                           engine="maf" if engine == "maf" else "plain")
        _print_report(rep, verbose=False)
    elif a.approve_as:
        print(f"\nno approval step: status is {rep.status}, there is no proposal waiting for a decision")
    return 0


if __name__ == "__main__":
    sys.exit(main())
