"""Tracing: nesting under one trace id, redaction, trace report + dashboard, regression and alert rule."""
from __future__ import annotations

import json

from pg_agents.checkpoints import MemoryCheckpointStore
from pg_agents.observability.demo import three_traces
from pg_agents.observability.regression import alert_rule, compare_runs, run_regression
from pg_agents.observability.trace_report import build_report
from pg_agents.workflow import run_scenario
from pg_common import audit
from pg_common.tracing import init_tracing, memory_spans
from pg_mcp.client import PanelGuardMCPClient
from pg_mcp.server import build_server, fixed_principal_resolver

FAKE_KEY = "sk-THISISAFAKEKEY0123456789abcdef"


def test_workflow_spans_nest_under_one_trace():
    init_tracing("pg-test", exporter="memory")
    rep = run_scenario("el03_false_rejects", store=MemoryCheckpointStore())
    spans = [s for s in memory_spans() if s["trace_id"] == rep.trace_id]
    names = [s["name"] for s in spans]
    root = next(s for s in spans if s["name"] == "investigation.run")
    steps = [s for s in spans if s["name"].startswith("workflow.step.")]
    assert len(steps) == 7 and all(s["parent_id"] == root["span_id"] for s in steps)
    by_id = {s["span_id"]: s for s in spans}
    tool_spans = [s for s in spans if s["name"].startswith("tool.")]
    assert tool_spans and all(by_id[s["parent_id"]]["name"].startswith("workflow.step.") for s in tool_spans)
    assert "tool.propose_work_order" in names
    assert {s["trace_id"] for s in spans} == {rep.trace_id}


async def test_secret_in_tool_argument_never_reaches_trace_or_audit(isolated_state, people):
    async with PanelGuardMCPClient(build_server(fixed_principal_resolver(people["qe.rahul"]))) as c:
        await c.call("search_inspection_criteria", {"question": f"api_key={FAKE_KEY} what is a busbar?"})
        await c.call("get_inspection_history", {"batch_id": f"Bearer {FAKE_KEY}"})
    trace_text = "".join(p.read_text(encoding="utf-8") for p in (isolated_state / ".traces").glob("*.jsonl"))
    assert "mcp.tool_call" in trace_text and "[REDACTED" in trace_text
    assert FAKE_KEY not in trace_text
    audit_text = json.dumps(audit.get_audit_log().records())
    assert FAKE_KEY not in audit_text


def test_three_traces_report_and_dashboard(isolated_state):
    ids = three_traces()
    s = build_report(isolated_state / ".traces", isolated_state / "report")
    stage = {it["trace_id"]: it["failed_stage"] for it in s["items"]}
    assert stage[ids["correct_answer"]] is None
    assert stage[ids["retrieval_miss"]] == "retrieval"
    assert stage[ids["tool_timeout"]] == "integration"
    html = (isolated_state / "report" / "dashboard.html").read_text(encoding="utf-8")
    assert "<script" not in html and "http" not in html.split("<body>")[1]      # static, no external assets
    assert s["rollups"] and all("cost_usd_illustrative" in r for r in s["rollups"])


def test_regression_compare_and_alert():
    qs = [q for q in __import__("pg_common.world", fromlist=["x"]).questions("dev")][:8]
    base = run_regression("baseline-k4", questions=qs)
    cand = run_regression("k2-nofilter", questions=qs)
    diff = compare_runs(base, cand)
    assert diff["base"] == "baseline-k4" and set(diff["by_category"]) == {q["category"] for q in qs}
    al = alert_rule({**diff, "delta_pts": -12.0, "newly_failing": []})
    assert al["alert"] and "not WHY" in al["message"]
    al = alert_rule({**diff, "delta_pts": 0.0, "newly_failing": [{"id": "D12", "category": "permission_denied",
                                                                   "reason": "x", "trace_id": "t"}]})
    assert al["severity"] == "critical"
