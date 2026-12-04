"""Day 3 M2 demo: three traces - a correct answer, a retrieval miss and a tool timeout - then the report.

    python -m pg_agents.observability.demo            # writes spans to $PG_TRACE_DIR (default ./.traces)
"""
from __future__ import annotations

from typing import Optional

from pg_common import tools, world
from pg_common.tracing import current_trace_id, init_tracing, span

from .instrument import CONFIGS, TracedAssistant
from .trace_report import build_report, classify_trace, format_waterfall, group_traces, load_spans, waterfall


def _q(qid: str) -> dict:
    return next(q for q in world.questions("dev") if q["id"] == qid)


def three_traces() -> dict[str, str]:
    """Emit the three traces into the active tracer. Returns {label: trace_id}."""
    people = world.principals()
    out = {}
    q = _q("D01")                                         # dark-area limit, poly: answered correctly by the baseline
    a = TracedAssistant(CONFIGS["baseline-k4"]).ask(q["question"], people[q["principal"]],
                                                    product_family=q["product_family"], expected=q,
                                                    correlation_id="demo:correct")
    out["correct_answer"] = a.trace_id or ""
    q = _q("D04")                                         # lens cleaning interval: k=2 without product filter misses it
    a = TracedAssistant(CONFIGS["k2-nofilter"]).ask(q["question"], people[q["principal"]],
                                                    product_family=q["product_family"], expected=q,
                                                    correlation_id="demo:retrieval-miss")
    out["retrieval_miss"] = a.trace_id or ""
    # a request that needs live data: the telemetry tool times out on every attempt (2 retries)
    with span("rag.request", correlation_id="demo:tool-timeout", principal="qe.rahul",
              question="What is the exposure on EL-03 right now?", config="baseline-k4", prompt_version="answer-v1",
              model="stub-extractive-1", retrieval_version="tfidf-baseline-1") as root:
        attempts = 0
        while True:                                         # 1 call + 2 retries, then give up
            res = tools.get_station_telemetry(people["qe.rahul"], "EL-03", window_hours=24, faults="timeout")
            attempts += 1
            if res.ok or not res.error.retryable or attempts >= 3:
                break
        root.set_attribute("eval.passed", False)
        root.set_attribute("eval.reason", f"tool {res.tool} failed: {res.error.code} after {attempts} attempts")
        out["tool_timeout"] = current_trace_id() or ""
    return out


def main(trace_dir: Optional[str] = None) -> int:
    init_tracing("pg-rag-demo", trace_dir=trace_dir)
    ids = three_traces()
    traces = group_traces(load_spans(trace_dir))
    for label, tid in ids.items():
        t = traces.get(tid, [])
        st, why = classify_trace(t)
        print(f"\n== {label}: trace {tid[:12]} -> failed stage: {st or 'none'} {why}")
        print(format_waterfall(waterfall(t)))
    s = build_report(trace_dir, None)
    print(f"\nall traces in folder: {s['traces']}; failures by stage: {s['failures_by_stage']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
