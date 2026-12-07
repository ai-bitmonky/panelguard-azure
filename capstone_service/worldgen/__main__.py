"""Generate the Halden Air world: documents, live systems, tickets.

python -m capstone_service.worldgen                    (writes capstone_service/world/, seed 2026)
python -m capstone_service.worldgen --check            (regenerates in a temporary folder and compares)

The same seed always gives the same world. The world is already in the repository; you only run this to check it
or after you changed the generator.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import shutil
import sqlite3
import sys
import tempfile
import zlib
from pathlib import Path

from . import catalog as C
from . import people as P
from .docs import all_documents
from .tickets import SIGNALS, WorldBuilder

HERE = Path(__file__).resolve().parent
DEFAULT_OUT = HERE.parent / "world"
SEED = 2026
SEAL_HEAD = "SEALED FINAL-TEST FILE. Only the final test opens it, once.\n"


def seal(obj) -> str:
    raw = zlib.compress(json.dumps(obj, sort_keys=True).encode("utf-8"), 9)
    return SEAL_HEAD + base64.b64encode(raw).decode("ascii") + "\n"


def unseal(text: str):
    body = text.split("\n", 1)[1].strip()
    return json.loads(zlib.decompress(base64.b64decode(body)).decode("utf-8"))


def _jsonl(path: Path, rows) -> None:
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, sort_keys=True) + "\n")


def write_db(path: Path, w: WorldBuilder) -> None:
    if path.exists():
        path.unlink()
    con = sqlite3.connect(path)
    cur = con.cursor()
    cur.executescript("""
    CREATE TABLE customers(customer_id TEXT PRIMARY KEY, name TEXT, contract_level TEXT);
    CREATE TABLE sites(site_id TEXT PRIMARY KEY, customer_id TEXT, name TEXT, city TEXT, depot TEXT);
    CREATE TABLE machines(serial TEXT PRIMARY KEY, model TEXT, variant TEXT, controller TEXT, firmware TEXT,
                          site_id TEXT, customer_id TEXT, installed TEXT, running_hours INTEGER);
    CREATE TABLE limits(variant TEXT, signal TEXT, warning REAL, trip REAL);
    CREATE TABLE telemetry(serial TEXT, ts TEXT, ambient_c REAL, discharge_temp_c REAL, oil_temp_c REAL,
                           discharge_bar REAL, oil_filter_dp_bar REAL, separator_dp_bar REAL, vibration_mm_s REAL,
                           motor_current_a REAL, loaded INTEGER, running_hours INTEGER);
    CREATE INDEX tel_serial_ts ON telemetry(serial, ts);
    CREATE TABLE alarms(serial TEXT, ts TEXT, code TEXT, text TEXT);
    CREATE TABLE history(serial TEXT, date TEXT, technician TEXT, summary TEXT, report_id TEXT);
    CREATE TABLE parts(part_number TEXT PRIMARY KEY, description TEXT, status TEXT, superseded_by TEXT);
    CREATE TABLE stock(part_number TEXT, depot TEXT, qty INTEGER, lead_days INTEGER);
    CREATE TABLE users(user_id TEXT PRIMARY KEY, name TEXT, role TEXT, customer_scope TEXT);
    """)
    cur.executemany("INSERT INTO customers VALUES (?,?,?)", P.CUSTOMERS)
    cur.executemany("INSERT INTO sites VALUES (:site_id,:customer_id,:name,:city,:depot)",
                    sorted(w._sites.values(), key=lambda s: s["site_id"]))
    cur.executemany("INSERT INTO machines VALUES (:serial,:model,:variant,:controller,:firmware,:site_id,:customer_id,"
                    ":installed,:running_hours)", sorted(w.machines, key=lambda m: m["serial"]))
    cur.executemany("INSERT INTO limits VALUES (?,?,?,?)",
                    [("F", "discharge_temp_c", 105, 110), ("F", "vibration_mm_s", 4.5, 7.1),
                     ("V", "discharge_temp_c", 103, 108), ("V", "vibration_mm_s", 4.5, 6.3)])
    cols = ["serial", "ts"] + SIGNALS + ["loaded", "running_hours"]
    cur.executemany(f"INSERT INTO telemetry VALUES ({','.join('?' * len(cols))})",
                    [tuple(r[c] for c in cols) for r in w.telemetry])
    cur.executemany("INSERT INTO alarms VALUES (:serial,:ts,:code,:text)", w.alarms)
    cur.executemany("INSERT INTO history VALUES (:serial,:date,:technician,:summary,:report_id)",
                    sorted(w.history, key=lambda h: (h["serial"], h["date"])))
    parts = {}
    for key, by_model in C.PARTS.items():
        for model, by_var in by_model.items():
            for v, pn in by_var.items():
                parts[pn] = C.PART_NAMES[key]
    for pn in C.SENSOR.values():
        parts[pn] = C.PART_NAMES["sensor"]
    for m, pn in C.REINFORCED_SEP.items():
        parts[pn] = "Separator element, reinforced vessel"
    for b in C.BULLETINS:
        for model, (_old, new) in b["replace"].items():
            parts[new] = C.PART_NAMES[C.CAUSES[b["cause"]]["part"]] + " (bulletin " + b["id"] + ")"
    rows = []
    for pn, desc in sorted(parts.items()):
        sup = C.LIVE_SUPERSEDED.get(pn)
        rows.append((pn, desc, "superseded" if sup else "current", sup))
        if sup:
            rows.append((sup, desc, "current", None))
    for old, new in C.CATALOGUE_SUPERSEDED.items():
        rows.append((old, "(old number)", "superseded", new))
    cur.executemany("INSERT OR REPLACE INTO parts VALUES (?,?,?,?)", rows)
    stock = []
    for i, (pn, _d, status, _s) in enumerate(sorted(set(rows))):
        for j, depot in enumerate(["NORTH", "SOUTH", "WEST"]):
            qty = 0 if status == "superseded" else (i * 7 + j * 3) % 9
            stock.append((pn, depot, qty, 2 + (i + j) % 6))
    cur.executemany("INSERT INTO stock VALUES (?,?,?,?)", stock)
    cur.executemany("INSERT INTO users VALUES (?,?,?,?)", P.STAFF + P.contacts())
    con.commit()
    con.close()


def db_digest(path: Path) -> str:
    con = sqlite3.connect(path)
    h = hashlib.sha256()
    for (name,) in con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"):
        for row in con.execute(f"SELECT * FROM {name} ORDER BY 1, 2"):
            h.update(repr(row).encode("utf-8"))
    con.close()
    return h.hexdigest()[:16]


def html_render(md: str, title: str) -> str:
    """A plain HTML rendering of a document (for looking at; the pipeline reads the Markdown)."""
    import html

    body = md.split("---", 2)[2] if md.startswith("---") else md
    out = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>{html.escape(title)}</title></head><body>"]
    in_table = False
    for line in body.splitlines():
        if line.startswith("|"):
            if "---|" in line:
                continue
            if not in_table:
                out.append("<table border='1'>")
                in_table = True
            cells = [c.strip() for c in line.strip("|").split("|")]
            out.append("<tr>" + "".join(f"<td>{html.escape(c)}</td>" for c in cells) + "</tr>")
            continue
        if in_table:
            out.append("</table>")
            in_table = False
        if line.startswith("<!-- page"):
            out.append("<hr>")
        elif line.startswith("#"):
            n = len(line) - len(line.lstrip("#"))
            out.append(f"<h{n}>{html.escape(line[n:].strip())}</h{n}>")
        elif line.startswith("> "):
            out.append(f"<p><b>{html.escape(line[2:])}</b></p>")
        elif line.strip():
            out.append(f"<p>{html.escape(line)}</p>")
    out.append("</body></html>")
    return "\n".join(out) + "\n"


SELECTION = HERE / "selection.json"


def load_selection(path=None):
    p = Path(path) if path else SELECTION
    return json.loads(p.read_text(encoding="utf-8")) if p.is_file() else None


def generate(out: Path, seed: int = SEED, internal: Path | None = None, selection=None) -> dict:
    w = WorldBuilder(seed).build(selection if selection is not None else load_selection())
    out.mkdir(parents=True, exist_ok=True)
    for sub in ("docs", "docs/reports", "docs_rendered", "systems", "tickets"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    docs = all_documents()
    for name, text in docs.items():
        (out / "docs" / f"{name}.md").write_text(text, encoding="utf-8", newline="\n")
        if not name.startswith("SR-"):
            (out / "docs_rendered" / f"{name}.html").write_text(html_render(text, name), encoding="utf-8",
                                                               newline="\n")
    for rid, text in w.reports.items():
        (out / "docs" / "reports" / f"{rid}.md").write_text(text, encoding="utf-8", newline="\n")
    write_db(out / "systems" / "service.db", w)
    _jsonl(out / "tickets" / "dev.jsonl", w.tickets["dev"])
    _jsonl(out / "tickets" / "dev_truth.jsonl", w.truth["dev"])
    (out / "tickets" / "dev_harness.json").write_text(json.dumps(w.harness["dev"], indent=1, sort_keys=True) + "\n",
                                                      encoding="utf-8", newline="\n")
    _jsonl(out / "tickets" / "final.jsonl", w.tickets["final"])
    (out / "tickets" / "final.sealed").write_text(seal({"truth": w.truth["final"], "harness": w.harness["final"]}),
                                                  encoding="utf-8", newline="\n")
    manifest = {"seed": seed, "documents": len(docs), "reports": len(w.reports), "machines": len(w.machines),
                "dev_tickets": len(w.tickets["dev"]), "final_tickets": len(w.tickets["final"]),
                "telemetry_rows": len(w.telemetry), "db_digest": db_digest(out / "systems" / "service.db"),
                "files": {}}
    written = [f"docs/{n}.md" for n in docs] + [f"docs_rendered/{n}.html" for n in docs] + \
        [f"docs/reports/{r}.md" for r in w.reports] + \
        [f"tickets/{n}" for n in ("dev.jsonl", "dev_truth.jsonl", "dev_harness.json", "final.jsonl", "final.sealed")]
    for rel in sorted(written):
        manifest["files"][rel] = hashlib.sha256((out / rel).read_bytes()).hexdigest()[:16]
    (out / "MANIFEST.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                                       newline="\n")
    if internal:
        internal.mkdir(parents=True, exist_ok=True)
        (internal / "ticket_kinds.json").write_text(json.dumps(w.internal, indent=1, sort_keys=True),
                                                    encoding="utf-8")
        (internal / "final_truth.json").write_text(json.dumps(w.truth["final"], indent=1), encoding="utf-8")
    return manifest


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.worldgen", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="where to write the world (default capstone_service/world)")
    ap.add_argument("--seed", type=int, default=SEED)
    ap.add_argument("--check", action="store_true", help="regenerate in a temporary folder and compare")
    ap.add_argument("--internal", default="", help=argparse.SUPPRESS)
    ap.add_argument("--selection", default="", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.check:
        tmp = Path(tempfile.mkdtemp(prefix="world_check_"))
        try:
            new = generate(tmp, a.seed)
            old = json.loads((Path(a.out) / "MANIFEST.json").read_text(encoding="utf-8"))
            diff = sorted(k for k in set(new["files"]) | set(old["files"])
                          if new["files"].get(k) != old["files"].get(k))
            if new["db_digest"] != old["db_digest"]:
                diff.append("systems/service.db")
            if diff:
                print(f"The world differs from a fresh generation in {len(diff)} file(s): {', '.join(diff[:8])}")
                return 1
            print(f"The world matches a fresh generation (seed {a.seed}, {len(new['files'])} files + the database).")
            return 0
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    m = generate(Path(a.out), a.seed, Path(a.internal) if a.internal else None,
                 load_selection(a.selection) if a.selection else None)
    print(f"World written to {a.out}: {m['documents']} documents, {m['reports']} service reports, {m['machines']} "
          f"machines, {m['dev_tickets']} development tickets, {m['final_tickets']} sealed final tickets.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
