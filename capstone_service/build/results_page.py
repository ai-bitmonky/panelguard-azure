"""Fill your results page from your run folders, through your own S8 fill_results_page.

python -m capstone_service.build.results_page --runs runs/baseline runs/chunking_structure runs/FINAL \
    --out capstone_service/results/results.md

The first run is the reference for the comparison (normally runs/baseline). runs/FINAL, when given, fills the
final-test part. Tables and a chart (Mermaid) are computed here; your S8 fill_results_page puts them into
capstone_service/templates/RESULTS_TEMPLATE.md.
"""
from __future__ import annotations

import argparse
import csv
import importlib
import json
import sys
from datetime import date
from pathlib import Path

from capstone_service._ui import UserError, entry, say, show_path

TEMPLATE = Path(__file__).resolve().parents[1] / "templates" / "RESULTS_TEMPLATE.md"
MEASURES = ["evidence_hit", "diagnosis", "part", "action", "citations", "safety", "no_violation", "abstention"]


def _load(run):
    p = Path(run)
    if not (p / "result.json").is_file():
        raise UserError(f"{show_path(p)} has no result.json. Give finished run folders, e.g. runs/baseline.")
    r = json.loads((p / "result.json").read_text(encoding="utf-8"))
    rows = {}
    if (p / "tickets.csv").is_file():
        with open(p / "tickets.csv", newline="", encoding="utf-8") as f:
            rows = {x["ticket_id"]: x for x in csv.DictReader(f)}
    return r, rows


def pct(x):
    return "-" if x is None else f"{x * 100:.1f}%"


def build_values(runs: list[str]) -> dict:
    loaded = [(Path(r), *_load(r)) for r in runs]
    final = [x for x in loaded if x[1].get("final")]
    dev = [x for x in loaded if not x[1].get("final")]
    if not dev:
        raise UserError("Give at least one development run (for example runs/baseline) before runs/FINAL.")
    base_p, base, base_rows = dev[0]
    lines = ["| run | changed vs " + base["name"] + " | First-Time Fix | 95% interval | fixed | broken |",
             "|---|---|---|---|---|---|"]
    for p, r, rows in dev:
        changed = [f"{k} {r['settings'][k]}" for k in r["settings"] if r["settings"].get(k) !=
                   base["settings"].get(k) and k != "name"]
        fixed = sum(1 for t, v in r["tickets"].items() if v and not base["tickets"].get(t))
        broken = sum(1 for t, v in r["tickets"].items() if not v and base["tickets"].get(t))
        lines.append(f"| {r['name']} | {', '.join(changed) or '-'} | {pct(r['ftf'])} | {pct(r['ftf_low'])} to "
                     f"{pct(r['ftf_high'])} | {fixed if r is not base else '-'} | {broken if r is not base else '-'} |")
    mlines = ["| run | " + " | ".join(MEASURES) + " |", "|---|" + "---|" * len(MEASURES)]
    for p, r, rows in dev:
        mlines.append(f"| {r['name']} | " + " | ".join(pct(r.get(m)) for m in MEASURES) + " |")
    names = ", ".join(r["name"].replace(",", " ") for _p, r, _x in dev)
    bars = ", ".join(f"{r['ftf'] * 100:.1f}" for _p, r, _x in dev)
    chart = ("```mermaid\nxychart-beta\n  title \"First-Time Fix per run (development tickets)\"\n"
             f"  x-axis [{names}]\n  y-axis \"First-Time Fix (%)\" 0 --> 100\n  bar [{bars}]\n```")
    best = max(dev, key=lambda x: x[1]["ftf"])[1]
    v = {"date": date.today().isoformat(), "baseline_name": base["name"], "baseline_ftf": pct(base["ftf"]),
         "baseline_ci": f"{pct(base['ftf_low'])} to {pct(base['ftf_high'])}", "n_dev": base["n"],
         "runs_table": "\n".join(lines), "measures_table": "\n".join(mlines), "ftf_chart": chart,
         "best_name": best["name"], "best_ftf": pct(best["ftf"])}
    if final:
        _p, f, rows = final[0]
        fails = [x for x in rows.values() if x["ftf"] == "0"]
        v.update({"final_ftf": pct(f["ftf"]), "final_ci": f"{pct(f['ftf_low'])} to {pct(f['ftf_high'])}",
                  "n_final": f["n"], "final_settings": ", ".join(f"{k} {f['settings'][k]}" for k in f["settings"]
                                                                 if k != "name"),
                  "final_measures_table": "\n".join([mlines[0], mlines[1], f"| FINAL | " +
                                                     " | ".join(pct(f.get(m)) for m in MEASURES) + " |"]),
                  "final_failures": "\n".join(f"- {x['ticket_id']}: got {x['got_root_cause']} / {x['got_action']}, "
                                              f"expected {x['want_root_cause']} / {x['want_action']}"
                                              + (f" ({x['violations']})" if x['violations'] else "")
                                              for x in fails) or "- none"})
    return v


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.results_page", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--runs", nargs="+", required=True, help="run folders; the first is the reference")
    ap.add_argument("--out", default="capstone_service/results/results.md")
    ap.add_argument("--template", default=str(TEMPLATE))
    ap.add_argument("--force", action="store_true", help="replace an existing page (your own text in it is lost)")
    a = ap.parse_args(argv)
    if Path(a.out).exists() and not a.force:
        raise UserError(f"{show_path(a.out)} exists already. Your own text in it would be lost. Copy your text to "
                        "another file, then run this again with --force added (the roadmap, section 11.1).")
    values = build_values(a.runs)
    s8 = importlib.import_module("capstone_service.build.pipeline.s08_final")
    try:
        left = s8.fill_results_page(a.template, values, a.out)
    except NotImplementedError:
        raise UserError("Your S8 fill_results_page is not written yet. Build it first (stage S8), then run this "
                        "again.") from None
    say(f"Wrote {show_path(a.out)}.")
    if left:
        say("Still to fill by hand (they stay as {{...}} in the page): " + ", ".join(left))


if __name__ == "__main__":
    sys.exit(entry(main))
