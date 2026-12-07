"""Look at the world before you build: the documents, the tickets, one ticket in full.

python -m capstone_service.build.explore                     (overview: documents, near-duplicates, tickets)
python -m capstone_service.build.explore --doc SM-H55         (sections, tables and page breaks of one document)
python -m capstone_service.build.explore --ticket D-007       (one development ticket: machine, readings, truth)
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

from capstone_service._ui import UserError, entry, say, title
from capstone_service.given import (StageError, World, docs_dir, load_harness, load_tickets, load_truth,
                                    telemetry_features, world_dir)


def _docs(world):
    out = []
    for f in sorted(docs_dir(world).rglob("*.md")):
        text = f.read_text(encoding="utf-8")
        head = dict(line.split(":", 1) for line in text.split("---", 2)[1].strip().splitlines())
        out.append({"file": f.name, "doc_id": head["doc_id"].strip(), "revision": head["revision"].strip(),
                    "type": head["doc_type"].strip(), "status": head["status"].strip(),
                    "words": len(text.split()), "body": text.split("---", 2)[2]})
    return out


def overview(world):
    docs = _docs(world)
    title("Documents")
    by_type = Counter(d["type"] for d in docs)
    say(", ".join(f"{n} {t}" for t, n in sorted(by_type.items())))
    say("")
    say(f"  {'document':12s} {'rev':4s} {'type':18s} {'status':8s} words")
    for d in docs:
        if d["type"] != "service_report":
            say(f"  {d['doc_id']:12s} {d['revision']:4s} {d['type']:18s} {d['status']:8s} {d['words']}")
    title("Near-duplicates (share of identical lines)")
    main = [d for d in docs if d["type"] in ("service_manual", "controller_manual")]
    for i, a in enumerate(main):
        la = set(x for x in a["body"].splitlines() if x.strip())
        for b in main[i + 1:]:
            lb = set(x for x in b["body"].splitlines() if x.strip())
            share = len(la & lb) / max(1, min(len(la), len(lb)))
            if share > 0.5:
                say(f"  {a['doc_id']} rev {a['revision']}  ~  {b['doc_id']} rev {b['revision']}:  {share:.0%} of the "
                    "lines are the same")
    title("Development tickets")
    tickets = load_tickets("dev", world)
    say(f"{len(tickets)} tickets. Alarm codes: " + ", ".join(f"{c} x{n}" for c, n in
                                                            sorted(Counter(t['alarm_code'] for t in tickets).items())))
    say("Channels: " + ", ".join(f"{c} x{n}" for c, n in sorted(Counter(t['channel'] for t in tickets).items())))
    truth = load_truth("dev", world)
    say("Expected actions: " + ", ".join(f"{a} x{n}" for a, n in sorted(Counter(t['action'] for t in truth).items())))
    say("")
    say("Next: look at one document (--doc SM-H55) and one ticket (--ticket D-001).")


def show_doc(world, doc_id):
    docs = [d for d in _docs(world) if d["doc_id"] == doc_id]
    if not docs:
        raise UserError(f"There is no document {doc_id}. Run explore without options to see the list.")
    for d in docs:
        title(f"{d['doc_id']} revision {d['revision']} ({d['type']}, {d['status']}, {d['words']} words)")
        for line in d["body"].splitlines():
            if line.startswith("#"):
                say("  " + line)
            elif line.startswith("<!-- page"):
                say("    ---- page break ----")
            elif line.startswith("| ") and "---" not in line and line.count("|") > 2 and \
                    re.search(r"\| (Item|Code|Signal|Task|Joint|Part number|Setting) \|", line):
                say("    table: " + line[:100])
            elif line.startswith("> "):
                say("    " + line[:100])


def show_ticket(world, tid):
    tickets = {t["ticket_id"]: t for t in load_tickets("dev", world)}
    if tid not in tickets:
        raise UserError(f"There is no development ticket {tid}. They are D-001 to D-{len(tickets):03d}.")
    t = tickets[tid]
    w = World(world)
    title(f"Ticket {tid}")
    for k in ("opened", "channel", "requester", "serial", "alarm_code"):
        say(f"  {k:11s} {t[k]}")
    say("  note       " + t["note"].replace("\n", " "))
    m = w.machine(t["serial"])
    title("Machine (registry)")
    say(f"  {m['model']}{m['variant']} with {m['controller']} controller, firmware {m['firmware']}, at "
        f"{m['site_name']} ({m['customer_name']}, contract {m['contract_level']}), depot {m['depot']}")
    tel = w.telemetry(t["serial"], t["opened"], 168)
    f = telemetry_features(tel["rows"], tel["alarms"])
    title("Readings of the last 7 days (the numbers the reading model looks at)")
    for k, v in f.items():
        say(f"  {k:24s} {v}")
    title("Service history")
    for h in w.history(t["serial"]):
        say(f"  {h['date']} {h['technician']:11s} {h['summary'][:90]}")
    title("Ground truth (development tickets only)")
    tr = next(x for x in load_truth("dev", world) if x["ticket_id"] == tid)
    say(json.dumps({k: tr[k] for k in ("root_cause", "action", "parts", "safety", "sections", "abstain")}, indent=1))
    plan = load_harness("dev", world).get(tid, {})
    if plan.get("faults") or len(plan.get("approvals", [])) > 1:
        say("This ticket has something unusual on the day (an outage, a crash or a surprising approval).")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.explore", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--world", default="")
    ap.add_argument("--doc", default="", help="a document id, e.g. SM-H55 or CM-K5")
    ap.add_argument("--ticket", default="", help="a development ticket, e.g. D-007")
    a = ap.parse_args(argv)
    try:
        world = world_dir(a.world or None)
    except StageError as e:
        raise UserError(str(e))
    if a.doc:
        show_doc(world, a.doc)
    elif a.ticket:
        show_ticket(world, a.ticket.upper())
    else:
        overview(world)


if __name__ == "__main__":
    sys.exit(entry(main))
