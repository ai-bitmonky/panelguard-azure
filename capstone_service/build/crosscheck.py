"""Do two pipelines agree? Compare two result.json files made with the same settings on the same tickets.

python -m capstone_service.build.crosscheck runs/baseline path/to/other/baseline/result.json

Same settings and the same world -> two correct pipelines give the same result on every ticket (the offline models
are fully repeatable). Exit code 0 agree, 1 disagree, 2 not comparable.
"""
import argparse
import json
import sys
from pathlib import Path

IGNORE = {"name", "seed"}


def load(path):
    p = Path(path)
    f = p / "result.json" if p.is_dir() else p
    if not f.is_file():
        raise SystemExit(f"STOPPED: {f} not found. Give a run folder (runs/NAME) or its result.json.")
    raw = f.read_bytes()
    # Windows PowerShell 5 writes `git show ... > file` as UTF-16 with a byte order mark; accept it too.
    text = raw.decode("utf-16") if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else raw.decode("utf-8-sig", "replace")
    try:
        r = json.loads(text)
    except ValueError:
        raise SystemExit(f"STOPPED: {f} is not a result.json written by the S7 runner.") from None
    if not {"settings", "ftf", "tickets"} <= set(r):
        raise SystemExit(f"STOPPED: {f} misses settings, ftf or tickets. Is it a result.json of the S7 runner?")
    return r, f


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.crosscheck", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ours", help="our run folder or result.json")
    ap.add_argument("theirs", help="the other run folder or result.json")
    a = ap.parse_args(argv)
    (r1, _f1), (r2, _f2) = load(a.ours), load(a.theirs)
    s1 = {k: v for k, v in r1["settings"].items() if k not in IGNORE}
    s2 = {k: v for k, v in r2["settings"].items() if k not in IGNORE}
    print(f"ours:   {r1.get('name')}  First-Time Fix {r1['ftf']:.1%} on {r1.get('n')} tickets")
    print(f"theirs: {r2.get('name')}  First-Time Fix {r2['ftf']:.1%} on {r2.get('n')} tickets")
    diff = sorted(k for k in set(s1) | set(s2) if s1.get(k) != s2.get(k))
    if diff or set(r1["tickets"]) != set(r2["tickets"]):
        what = ", ".join(f"{k} {s1.get(k)!r} vs {s2.get(k)!r}" for k in diff) or "other tickets"
        print(f"Different settings: {what}")
        print("RESULT: not comparable. Run the same settings on the same tickets and compare again.")
        return 2
    differ = sorted(t for t in r1["tickets"] if bool(r1["tickets"][t]) != bool(r2["tickets"][t]))
    if not differ:
        print("RESULT: the two pipelines agree on every ticket.")
        return 0
    print(f"RESULT: they DISAGREE on {len(differ)} ticket(s): {', '.join(differ[:12])}"
          + (" ..." if len(differ) > 12 else ""))
    print("Look at these tickets in both runs/<name>/tickets.csv (got_ and want_ columns), then run both groups' "
          "stage checks: the first stage whose check fails, or whose output differs, is the cause.")
    return 1


if __name__ == "__main__":
    sys.exit(main())
