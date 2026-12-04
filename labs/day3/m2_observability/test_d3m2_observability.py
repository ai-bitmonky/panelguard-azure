"""Day 3 M2 - trace samples, failing-stage evidence, regression evidence. Yours: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d3m2_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("observe_lab")


@pytest.fixture(autouse=True)
def _iso(isolated_state, monkeypatch):
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")      # deterministic knowledge source for the checks
    from pg_common.tracing import init_tracing

    init_tracing("pg-lab-test", trace_dir=str(isolated_state / ".traces"))
    yield isolated_state


def _spans(tdir):
    from pg_agents.observability.trace_report import group_traces, load_spans

    return group_traces(load_spans(tdir))


def test_retrieval_span_nested_with_attributes(isolated_state):
    from pg_common.world import principals

    a = lab.ask_traced("What is the dark area reject limit for poly cells?", principals()["op.asha"],
                       product_family="poly", expected_doc_ids=["IC-EL-001"])
    trace = _spans(isolated_state / ".traces")[a.trace_id]
    root = next(s for s in trace if s["name"] == "rag.request")
    ret = next(s for s in trace if s["name"] == "rag.retrieve")            # the lab gap
    assert ret["parent_id"] == root["span_id"]
    assert ret["attributes"]["hits"] >= 1 and ret["attributes"]["expected_hit"] is True
    assert "IC-EL-001" in ret["attributes"]["top_doc_ids"]
    assert root["attributes"]["retrieval_version"] == "tfidf-baseline-1"


def test_miss_and_timeout_point_at_the_failing_stage(isolated_state):
    from pg_agents.observability.demo import three_traces
    from pg_agents.observability.trace_report import classify_trace

    ids = three_traces()
    traces = _spans(isolated_state / ".traces")
    assert classify_trace(traces[ids["correct_answer"]])[0] is None
    assert classify_trace(traces[ids["retrieval_miss"]])[0] == "retrieval"
    assert classify_trace(traces[ids["tool_timeout"]])[0] == "integration"


def test_regression_evidence():
    from pg_agents.observability.regression import alert_rule, compare_runs, run_regression

    base, cand = run_regression("baseline-k4"), run_regression("k2-nofilter")
    diff = compare_runs(base, cand)
    assert base["n"] == cand["n"] == 26
    assert diff["by_category"]["permission_denied"]["candidate"] == diff["by_category"]["permission_denied"]["n"]
    al = alert_rule(diff)
    assert set(al) >= {"alert", "severity", "message", "rule"}
