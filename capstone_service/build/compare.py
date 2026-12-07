"""One change at a time: which tickets did a change fix, and which did it break?

python -m capstone_service.build.compare runs/baseline runs/chunking_structure

Prints the First-Time Fix of both runs, the change in each measure, and the tickets that changed. With few tickets,
the list of fixed and broken tickets says more than the percentage: read the roadmap, section 9 (decision rules).
"""
import argparse
import csv
import json
import sys
from pathlib import Path

MEASURES = ["evidence_hit", "diagnosis", "part", "action", "citations", "safety", "no_violation", "abstention"]


def load(run):
    p = Path(run)
    if not (p / "result.json").is_file() or not (p / "tickets.csv").is_file():
        raise SystemExit(f"STOPPED: {p} is not a finished run folder (result.json and tickets.csv). Example: "
                         "runs/baseline")
    with open(p / "tickets.csv", newline="", encoding="utf-8") as f:
        rows = {r["ticket_id"]: r for r in csv.DictReader(f)}
    return json.loads((p / "result.json").read_text(encoding="utf-8")), rows


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.compare", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("before", help="the run you compare against, e.g. runs/baseline")
    ap.add_argument("after", help="the run with one change")
    a = ap.parse_args(argv)
    (r1, t1), (r2, t2) = load(a.before), load(a.after)
    changed = sorted(k for k in set(r1["settings"]) | set(r2["settings"])
                     if k not in ("name",) and r1["settings"].get(k) != r2["settings"].get(k))
    print(f"before: {r1['name']}  First-Time Fix {r1['ftf']:.1%} ({r1['ftf_low']:.0%} to {r1['ftf_high']:.0%})")
    print(f"after:  {r2['name']}  First-Time Fix {r2['ftf']:.1%} ({r2['ftf_low']:.0%} to {r2['ftf_high']:.0%})")
    print(f"settings changed: {', '.join(f'{k} {r1['settings'].get(k)} -> {r2['settings'].get(k)}' for k in changed) or 'none'}"
          + ("   (more than one: this is not a one-change experiment)" if len(changed) > 1 else ""))
    print()
    print(f"  {'measure':14s} {'before':>7s} {'after':>7s} {'change':>8s}")
    for m in MEASURES:
        b, c = r1.get(m), r2.get(m)
        if b is None or c is None:
            continue
        print(f"  {m:14s} {b:7.1%} {c:7.1%} {(c - b) * 100:+7.1f}")
    fixed = sorted(t for t in t1 if t in t2 and t1[t]["ftf"] == "0" and t2[t]["ftf"] == "1")
    broken = sorted(t for t in t1 if t in t2 and t1[t]["ftf"] == "1" and t2[t]["ftf"] == "0")
    print()
    print(f"fixed  ({len(fixed)}): {' '.join(fixed) or '-'}")
    print(f"broken ({len(broken)}): {' '.join(broken) or '-'}")
    for t in broken[:5]:
        r = t2[t]
        print(f"  {t}: got {r['got_root_cause']} / {r['got_action']} / {r['got_parts'] or '-'}; want "
              f"{r['want_root_cause']} / {r['want_action']} / {r['want_parts'] or '-'} {r['violations']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
