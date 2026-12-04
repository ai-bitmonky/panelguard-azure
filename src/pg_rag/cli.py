"""Command line:  python -m pg_rag <command>

  ask "question" --as op.asha [--product poly] [--revision B] [--config baseline|selected] [--json]
  build-index [--extractor structured|naive] [--chunker parent_child|fixed|section_aware|table_preserving]
  benchmark [--split dev] [--out DIR]           the Day 2 M2 grid on the dev questions + the selected configuration
  experiment --change field=value [--from selected|baseline] [--out DIR]   a one-change experiment on dev
  checklist                                     extraction-quality checklist (naive vs structured, md / html / pdf)
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pg_common import audit
from pg_common.tracing import init_tracing


def _cfg(name: str):
    from .assistant import BASELINE_CONFIG, DEFAULT_CONFIG

    return {"baseline": BASELINE_CONFIG, "selected": DEFAULT_CONFIG}[name]


def _value(raw: str):
    low = raw.lower()
    if low in ("true", "false"):
        return low == "true"
    for cast in (int, float):
        try:
            return cast(raw)
        except ValueError:
            pass
    return raw


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m pg_rag", description="PanelGuard knowledge assistant (Day 2)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ask")
    a.add_argument("question")
    a.add_argument("--as", dest="who", default="op.asha")
    a.add_argument("--product", default=None)
    a.add_argument("--revision", default=None)
    a.add_argument("--config", default="selected", choices=["selected", "baseline"])
    a.add_argument("--json", action="store_true")
    b = sub.add_parser("build-index")
    b.add_argument("--extractor", default="structured")
    b.add_argument("--chunker", default="parent_child")
    b.add_argument("--root", default=None)
    m = sub.add_parser("benchmark")
    m.add_argument("--split", default="dev")
    m.add_argument("--out", default=None)
    e = sub.add_parser("experiment")
    e.add_argument("--change", action="append", required=True, help="field=value, e.g. rerank=true")
    e.add_argument("--from", dest="start", default="selected", choices=["selected", "baseline"])
    e.add_argument("--out", default=None)
    e.add_argument("--allow-multi", action="store_true", help="allow more than one change (not a controlled experiment)")
    sub.add_parser("checklist")
    args = ap.parse_args(argv)

    init_tracing("pg-rag", exporter="jsonl")
    if args.cmd != "ask":
        audit.set_audit_log(audit.InMemoryAuditLog())       # batch runs do not fill the real audit log

    if args.cmd == "ask":
        from pg_common.world import principal

        from .assistant import RagKnowledgeAssistant

        ka = RagKnowledgeAssistant(_cfg(args.config))
        ans = ka.ask(args.question, principal(args.who), product_family=args.product, revision=args.revision)
        if args.json:
            print(ans.model_dump_json(indent=2))
        else:
            print(ans.text)
            for c in ans.citations:
                print(f"  - {c.doc_id} rev {c.revision} | {c.section or '-'} | {c.chunk_id}")
            if ans.abstained:
                print(f"  (abstained: {ans.abstain_reason})")
            print(f"  trace_id={ans.trace_id}")
        return 0
    if args.cmd == "build-index":
        from .chunk import IndexConfig, build_index

        art = build_index(IndexConfig(extractor=args.extractor, chunker=args.chunker), root=args.root)
        print(json.dumps({**art.meta, "path": str(art.path)}, indent=2))
        return 0
    if args.cmd == "checklist":
        from .ingest import compare_extractors

        print("| format | extractor | found | lost | lost checks |\n|---|---|---|---|---|")
        for r in compare_extractors():
            lost = ", ".join(x["id"] for x in r["results"] if not x["found"]) or "-"
            print(f"| {r['format']} | {r['extractor']} | {r['found']} | {r['lost']} | {lost} |")
        return 0
    from .evaluate import candidate_configs, load_split, metrics_table, run_experiment, select_config

    if args.cmd == "benchmark":
        if args.split != "dev":
            print("Benchmarks choose a configuration, so they run on dev only. Use labs/day2/make_results.py for the "
                  "single held-out report.", file=sys.stderr)
            return 2
        best, reps = select_config(candidate_configs(), load_split("dev"))
        print(metrics_table(reps))
        print(f"Selected on dev: {best.name} (fingerprint {best.fingerprint()})")
        if args.out:
            out = Path(args.out)
            out.mkdir(parents=True, exist_ok=True)
            (out / "benchmark.json").write_text(json.dumps([r.to_json() for r in reps], indent=2) + "\n", encoding="utf-8")
            (out / "benchmark.md").write_text(metrics_table(reps), encoding="utf-8")
        return 0
    if args.cmd == "experiment":
        start = _cfg(args.start)
        upd = {}
        for ch in args.change:
            k, _, v = ch.partition("=")
            upd[k.strip()] = _value(v.strip())
        # model_validate on the merged dict (not model_copy) so a wrong setting name raises ValidationError
        # ("Extra inputs are not permitted") instead of being dropped silently.
        changed = type(start).model_validate({**start.model_dump(), **upd,
                                              "name": f"{start.name}+{'+'.join(args.change)}"})
        rep = run_experiment(start, changed, load_split("dev"), out_dir=args.out, strict_one_change=not args.allow_multi)
        print(rep.to_markdown())
        return 0
    return 1
