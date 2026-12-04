"""Read ./.traces/*.jsonl (pg_common.tracing JSONL exporter) and explain what happened (Day 3 M2).

    python -m pg_agents.observability.trace_report [--traces .traces] [--out .traces/report]

Produces: a per-trace waterfall (stage timings), roll-ups of tokens / latency / cost by prompt, model and retrieval
version, failure counts by stage, and a static HTML failure dashboard (no external assets) that links each bad
answer to the stage that failed first: extraction -> retrieval -> generation -> integration.
A failure label is a POINTER to evidence, not proof of the root cause.
"""
from __future__ import annotations

import argparse
import html
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Optional

from pg_common.config import get_settings

# Illustrative prices (USD per 1,000 tokens) - an assumption for the lab, replace with your contract prices.
PRICE_PER_1K = {"prompt": 0.0025, "completion": 0.01}
PIPELINE = ["extraction", "retrieval", "generation", "integration"]


def stage_of(name: str) -> str:
    n = name.lower()
    if n.startswith(("extract", "ingest", "parse")):
        return "extraction"
    if n.startswith(("rag.retrieve", "retrieve", "search")):
        return "retrieval"
    if n.startswith(("rag.rerank", "rerank")):
        return "rerank"
    if n.startswith(("rag.generate", "generate", "llm", "knowledge.")):
        return "generation"
    if n.startswith("rag.verify"):
        return "verification"
    if n.startswith(("tool.", "mcp.")):
        return "integration"
    if n.startswith(("workflow.", "investigation.", "agent.")):
        return "orchestration"
    if n.startswith("rag.request"):
        return "request"
    return "other"


def load_spans(trace_dir: Optional[str | Path] = None) -> list[dict]:
    d = Path(trace_dir) if trace_dir else get_settings().trace_dir
    spans = []
    for p in sorted(d.glob("*.jsonl")) if d.exists() else []:
        for line in p.read_text(encoding="utf-8").splitlines():
            if line.strip():
                try:
                    spans.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return spans


def group_traces(spans: list[dict]) -> dict[str, list[dict]]:
    g: dict[str, list[dict]] = defaultdict(list)
    for s in spans:
        g[s["trace_id"]].append(s)
    for v in g.values():
        v.sort(key=lambda s: s.get("start_ns") or 0)
    return dict(g)


def _failed(s: dict) -> bool:
    a = s.get("attributes", {})
    return s.get("status") == "ERROR" or a.get("ok") is False or "error.code" in a


def waterfall(trace: list[dict]) -> list[dict]:
    by_id = {s["span_id"]: s for s in trace}
    t0 = min((s.get("start_ns") or 0) for s in trace) if trace else 0

    def depth(s: dict) -> int:
        d, p = 0, s.get("parent_id")
        while p and p in by_id:
            d, p = d + 1, by_id[p].get("parent_id")
        return d

    return [{"depth": depth(s), "name": s["name"], "stage": stage_of(s["name"]),
             "start_ms": round(((s.get("start_ns") or 0) - t0) / 1e6, 3), "duration_ms": s.get("duration_ms") or 0.0,
             "failed": _failed(s), "error": s.get("attributes", {}).get("error.code")} for s in trace]


def format_waterfall(rows: list[dict], width: int = 40) -> str:
    total = max((r["start_ms"] + r["duration_ms"]) for r in rows) if rows else 1.0
    out = []
    for r in rows:
        a = int(r["start_ms"] / total * width) if total else 0
        b = max(1, int(r["duration_ms"] / total * width)) if total else 1
        bar = " " * a + ("x" if r["failed"] else "#") * b
        out.append(f"{'  ' * r['depth']}{r['name']:<{36 - 2 * r['depth']}} {r['stage']:<13} "
                   f"{r['duration_ms']:9.2f} ms |{bar:<{width}}|" + (f" {r['error']}" if r["error"] else ""))
    return "\n".join(out)


def classify_trace(trace: list[dict]) -> tuple[Optional[str], str]:
    """First failing stage in pipeline order, with the evidence. (None, "") when nothing failed."""
    found: dict[str, str] = {}
    for s in trace:
        a, st = s.get("attributes", {}), stage_of(s["name"])
        if st == "extraction" and (a.get("ok") is False or a.get("extraction_ok") is False):
            found.setdefault("extraction", f"{s['name']}: extraction failed")
        elif st == "retrieval" and (a.get("hits") == 0 or a.get("expected_hit") is False):
            found.setdefault("retrieval", f"{s['name']}: hits={a.get('hits')}, expected_hit={a.get('expected_hit')}, "
                                          f"top={a.get('top_doc_ids')}")
        elif st in ("generation", "verification") and (a.get("grounded") is False or (
                a.get("abstained") is True and a.get("expected_answerable") is True)):
            found.setdefault("generation", f"{s['name']}: grounded={a.get('grounded')}, abstained={a.get('abstained')}")
        elif st == "integration" and _failed(s):
            found.setdefault("integration", f"{s['name']}: {a.get('error.code', s.get('status'))}")
    for st in PIPELINE:
        if st in found:
            return st, found[st]
    root = _root(trace) if trace else {}
    ra = root.get("attributes", {})
    if ra.get("eval.passed") is False:       # a wrong answer with no failing span: the generation step produced it
        why = str(ra.get("eval.reason", ""))
        st = "retrieval" if "restricted" in why else "generation"
        return st, f"{root['name']}: eval failed ({why}); retrieval found the expected document"
    return None, ""


def _root(trace: list[dict]) -> dict:
    ids = {s["span_id"] for s in trace}
    roots = [s for s in trace if not s.get("parent_id") or s["parent_id"] not in ids]
    return roots[0] if roots else trace[0]


def rollups(spans: list[dict]) -> list[dict]:
    """Tokens / latency / cost by (prompt_version, model, retrieval_version), from rag.request traces."""
    traces = group_traces(spans)
    agg: dict[tuple, dict] = {}
    for trace in traces.values():
        root = _root(trace)
        ra = root.get("attributes", {})
        if root["name"] != "rag.request":
            continue
        key = (ra.get("prompt_version", "?"), ra.get("model", "?"), ra.get("retrieval_version", "?"))
        a = agg.setdefault(key, {"prompt_version": key[0], "model": key[1], "retrieval_version": key[2], "requests": 0,
                                 "prompt_tokens": 0, "completion_tokens": 0, "latencies": [], "failures": 0})
        a["requests"] += 1
        a["latencies"].append(root.get("duration_ms") or 0.0)
        for s in trace:
            sa = s.get("attributes", {})
            a["prompt_tokens"] += int(sa.get("prompt_tokens", 0) or 0)
            a["completion_tokens"] += int(sa.get("completion_tokens", 0) or 0)
        if classify_trace(trace)[0]:
            a["failures"] += 1
    out = []
    for a in agg.values():
        lat = sorted(a.pop("latencies"))
        a["latency_ms_p50"] = round(lat[len(lat) // 2], 2) if lat else 0.0
        a["latency_ms_p95"] = round(lat[min(len(lat) - 1, int(0.95 * len(lat)))], 2) if lat else 0.0
        a["cost_usd_illustrative"] = round(a["prompt_tokens"] / 1000 * PRICE_PER_1K["prompt"]
                                           + a["completion_tokens"] / 1000 * PRICE_PER_1K["completion"], 6)
        out.append(a)
    return sorted(out, key=lambda r: (r["retrieval_version"], r["prompt_version"]))


def failures_by_stage(spans: list[dict]) -> dict[str, int]:
    c: Counter = Counter()
    for trace in group_traces(spans).values():
        st, _ = classify_trace(trace)
        if st:
            c[st] += 1
    return {st: c.get(st, 0) for st in PIPELINE}


def build_report(trace_dir: Optional[str | Path] = None, out_dir: Optional[str | Path] = None) -> dict:
    spans = load_spans(trace_dir)
    traces = group_traces(spans)
    items = []
    for tid, trace in traces.items():
        root = _root(trace)
        st, why = classify_trace(trace)
        items.append({"trace_id": tid, "root": root["name"], "duration_ms": root.get("duration_ms"),
                      "correlation_id": root.get("attributes", {}).get("correlation_id", ""),
                      "question": root.get("attributes", {}).get("question", ""), "failed_stage": st, "evidence": why,
                      "spans": len(trace), "waterfall": waterfall(trace)})
    summary = {"traces": len(traces), "spans": len(spans), "failures_by_stage": failures_by_stage(spans),
               "rollups": rollups(spans), "items": items}
    if out_dir:
        o = Path(out_dir)
        o.mkdir(parents=True, exist_ok=True)
        (o / "report.json").write_text(json.dumps({k: v for k, v in summary.items()}, indent=1, default=str),
                                       encoding="utf-8")
        (o / "dashboard.html").write_text(render_dashboard(summary), encoding="utf-8")
    return summary


def render_dashboard(summary: dict) -> str:
    e = html.escape
    fb = summary["failures_by_stage"]
    cards = "".join(f"<div class='card {'bad' if n else ''}'><b>{n}</b><span>{e(st)}</span></div>" for st, n in fb.items())
    roll = "".join(f"<tr><td>{e(str(r['retrieval_version']))}</td><td>{e(str(r['prompt_version']))}</td>"
                   f"<td>{e(str(r['model']))}</td><td>{r['requests']}</td><td>{r['failures']}</td>"
                   f"<td>{r['prompt_tokens'] + r['completion_tokens']}</td><td>{r['latency_ms_p50']}</td>"
                   f"<td>{r['latency_ms_p95']}</td><td>{r['cost_usd_illustrative']}</td></tr>" for r in summary["rollups"])
    rows = []
    for it in sorted(summary["items"], key=lambda i: (i["failed_stage"] is None, i["root"])):
        wf = "".join(f"<div class='wf' style='margin-left:{w['depth'] * 14}px'><span class='{'x' if w['failed'] else ''}'>"
                     f"{e(w['name'])}</span> <i>{e(w['stage'])}</i> {w['duration_ms']:.1f} ms"
                     f"{(' - ' + e(str(w['error']))) if w['error'] else ''}</div>" for w in it["waterfall"])
        rows.append(f"<details class='{'fail' if it['failed_stage'] else 'ok'}'><summary><b>{e(it['failed_stage'] or 'ok')}"
                    f"</b> {e(it['root'])} {e(it['question'] or it['correlation_id'])} "
                    f"<small>{e(it['trace_id'][:12])}</small></summary><p>{e(it['evidence'])}</p>{wf}</details>")
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>PanelGuard failure dashboard</title>
<style>body{{font:14px system-ui,sans-serif;margin:24px;color:#1d2330}}h1{{font-size:20px}}
.cards{{display:flex;gap:12px}}.card{{border:1px solid #cfd6e4;border-radius:8px;padding:12px 18px;min-width:110px}}
.card b{{display:block;font-size:26px}}.card.bad{{border-color:#c0392b;background:#fdf1ef}}
table{{border-collapse:collapse;margin:16px 0}}td,th{{border:1px solid #d9dee8;padding:4px 8px;text-align:left}}
details{{border-left:4px solid #2e8b57;padding:4px 10px;margin:6px 0}}details.fail{{border-color:#c0392b}}
.wf{{font-family:ui-monospace,monospace;font-size:12px}}.x{{color:#c0392b;font-weight:bold}}small{{color:#7a8499}}
p{{margin:4px 0;color:#4a5468}}</style></head><body>
<h1>PanelGuard - RAG and tool failure dashboard</h1>
<p>{summary['traces']} traces, {summary['spans']} spans. A failed stage is where the evidence points first; it is a
quality signal, not proof of the root cause. Costs use an illustrative price assumption.</p>
<div class="cards">{cards}</div>
<h2>Roll-up by retrieval / prompt / model version</h2>
<table><tr><th>retrieval</th><th>prompt</th><th>model</th><th>requests</th><th>failed</th><th>tokens</th>
<th>p50 ms</th><th>p95 ms</th><th>cost USD (illustrative)</th></tr>{roll}</table>
<h2>Traces (failures first)</h2>{''.join(rows)}</body></html>"""


def main(argv: Optional[list[str]] = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pg_agents.observability.trace_report")
    ap.add_argument("--traces", default=None, help="folder with *.jsonl spans (default $PG_TRACE_DIR or ./.traces)")
    ap.add_argument("--out", default=None, help="write report.json + dashboard.html here (default <traces>/report)")
    ap.add_argument("--waterfalls", type=int, default=3, help="print this many waterfalls")
    a = ap.parse_args(argv)
    tdir = Path(a.traces) if a.traces else get_settings().trace_dir
    s = build_report(tdir, a.out or tdir / "report")
    print(f"{s['traces']} traces, {s['spans']} spans; failures by stage: {s['failures_by_stage']}")
    for r in s["rollups"]:
        print(f"  {r['retrieval_version']:<32} {r['prompt_version']:<10} req={r['requests']:<3} failed={r['failures']:<3} "
              f"tokens={r['prompt_tokens'] + r['completion_tokens']:<6} p50={r['latency_ms_p50']} ms")
    for it in [i for i in s["items"] if i["root"] == "rag.request"][: a.waterfalls]:
        print(f"\ntrace {it['trace_id'][:12]}  {it['question'][:70]}  -> {it['failed_stage'] or 'ok'} {it['evidence']}")
        print(format_waterfall(it["waterfall"]))
    print(f"\ndashboard: {(Path(a.out) if a.out else tdir / 'report') / 'dashboard.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
