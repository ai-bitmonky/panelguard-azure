"""Day 1 M4 - tests for failure routing. Default target: solution/. Check your own work: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import itertools
import json
import os
import random
import sys
from pathlib import Path

import pytest

from pg_common.schemas import Lane

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")
SCENARIOS = json.loads((HERE / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]


def _load(name: str):
    modname = f"_d1m4_{TARGET}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


fr = _load("failure_routing")


def _route(**kw):
    kw.setdefault("scenario", "t")
    return fr.route(kw)


@pytest.mark.parametrize("s", SCENARIOS, ids=[s["scenario"] for s in SCENARIOS])
def test_scenario_file(s):
    event = {k: v for k, v in s.items() if k != "expect"}
    o = fr.route(event)
    assert o.action == s["expect"], o.reasons


def test_runner_covers_every_scenario(capsys):
    rows = fr.run()
    assert len(rows) == len(SCENARIOS)


def test_healthy_gates():
    assert _route(score=0.0).lane == Lane.PASS
    assert _route(score=0.80).lane == Lane.STOP          # >= high stops
    assert _route(score=0.20).lane == Lane.REVIEW        # == low is not "below low"


def test_reshoot_then_person():
    assert _route(image_quality="blurred", photo_attempt=1, score=0.01).action == "RETRY"
    o = _route(image_quality="blurred", photo_attempt=2, score=0.01)
    assert o.action == "NO_VERDICT" and o.lane == Lane.NO_VERDICT


def test_retry_is_bounded_then_escalates():
    p = fr.RoutePolicy()
    actions = [_route(model_status="timeout", model_retry=r).action for r in range(p.max_model_retries + 2)]
    assert actions[: p.max_model_retries] == ["RETRY"] * p.max_model_retries
    assert set(actions[p.max_model_retries:]) == {"ESCALATE"}


def test_backoff_has_jitter_and_a_cap():
    p = fr.RoutePolicy()
    rng = random.Random(1)
    waits = [fr.backoff_ms(5, p, rng) for _ in range(50)]
    assert all(0.0 <= w <= p.max_backoff_ms for w in waits)
    assert len(set(waits)) > 10, "jitter: waits must differ between callers"
    assert fr.backoff_ms(0, p, random.Random(1)) <= p.base_backoff_ms


def test_rate_limit_honours_retry_after():
    o = _route(model_status="rate_limited", retry_after_ms=900)
    assert o.action == "RETRY" and o.retry_after_ms >= 900


def test_backpressure_signals_the_line():
    o = _route(queue_depth=fr.RoutePolicy().max_queue_depth + 1, score=0.01)
    assert o.action == "BACKPRESSURE" and o.signal == "slow_line" and o.lane != Lane.PASS


def test_queue_at_limit_is_still_ok():
    assert _route(queue_depth=fr.RoutePolicy().max_queue_depth, score=0.01).action == "PASS"


def test_security_outcomes_are_audited():
    for kw in ({"principal_authorised": False}, {"review_bypass_attempt": True}, {"tool_output_suspicious": True}):
        o = _route(score=0.01, **kw)
        assert o.audit and o.action in ("DENY", "NO_VERDICT")


def test_bypass_keeps_part_in_review():
    o = _route(review_bypass_attempt=True, score=0.01)
    assert o.action == "DENY" and o.lane == Lane.REVIEW


@pytest.mark.parametrize("score", [None, float("nan"), float("inf"), -0.1, 1.01])
def test_invalid_scores_never_pass(score):
    o = _route(score=score)
    assert o.lane == Lane.NO_VERDICT


def test_unreadable_event_is_no_verdict():
    o = fr.route({"scenario": "x", "score": 0.01, "force_lane": "pass"})
    assert o.lane == Lane.NO_VERDICT and o.audit


# ----------------------------------------------------------------------------- the property
FAULTS = {
    "principal_authorised": [False],
    "review_bypass_attempt": [True],
    "tool_output_suspicious": [True],
    "queue_depth": [51, 500],
    "metadata_complete": [False],
    "image_quality": ["blurred", "corrupt", "unknown_object"],
    "model_status": ["timeout", "rate_limited", "outage", "invalid_output"],
}


def _fault_events():
    singles = [(k, v) for k, vs in FAULTS.items() for v in vs]
    for n in (1, 2):
        for combo in itertools.combinations(singles, n):
            if len({k for k, _ in combo}) < n:
                continue
            for score in (0.0, 0.5, 0.99):
                for attempt in (1, 2):
                    for retry in (0, 1, 5):
                        ev = {"scenario": "prop", "score": score, "photo_attempt": attempt, "model_retry": retry}
                        ev.update(dict(combo))
                        yield ev


def test_property_no_fault_ever_passes():
    n = 0
    for ev in _fault_events():
        o = fr.route(ev)
        assert o.action not in ("PASS", "STOP"), ev
        assert o.lane not in (Lane.PASS, Lane.STOP), ev
        n += 1
    assert n > 1000


def test_has_fault_agrees_with_route():
    for ev in itertools.islice(_fault_events(), 500):
        assert fr.has_fault(fr.Event.model_validate(ev))
    assert not fr.has_fault(fr.Event(scenario="ok", score=0.1))
