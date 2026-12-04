"""Day 3 M1 - tool contract, client example, access/error tests. Default target: solution/. Yours: PG_LAB_TARGET=starter."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d3m1_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("mcp_lab")


@pytest.fixture(autouse=True)
def _iso(isolated_state, monkeypatch):
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")      # deterministic knowledge source for the checks
    from pg_common import tools

    tools.clear_faults()
    yield
    tools.clear_faults()


@pytest.fixture()
def people():
    from pg_common.world import principals

    return principals()


async def test_tools_are_listed_with_typed_schemas(people):
    from mcp import Client

    async with Client(lab.build_lab_server(people["op.asha"])) as c:
        tools_ = {t.name: t for t in (await c.list_tools()).tools}
    assert set(tools_) == {"get_inspection_history", "get_maintenance_log"}
    assert tools_["get_maintenance_log"].input_schema["properties"]["station_id"]["pattern"] == r"^EL-\d{2}$"


async def test_valid_calls(people):
    srv = lab.build_lab_server(people["op.asha"])
    r = await lab.call(srv, "get_maintenance_log", {"station_id": "EL-03"})          # gap 1
    assert r.ok and any(s["activity"] == "lens_cleaning" for s in r.data["status"])
    r = await lab.call(srv, "get_inspection_history", {"station_id": "EL-03", "limit": 3})
    assert r.ok and len(r.data["rows"]) == 3


async def test_invalid_and_unauthorised(people):
    r = await lab.call(lab.build_lab_server(people["op.asha"]), "get_inspection_history", {"station_id": "LINE-2"})
    assert r.error.code == "invalid_input"
    r = await lab.call(lab.build_lab_server(people["svc.inference"]), "get_maintenance_log", {"station_id": "EL-03"})
    assert r.error.code == "not_authorised"                     # enforced by pg_common.authz, not by the description
    r = await lab.call(lab.build_lab_server(None), "get_inspection_history", {"station_id": "EL-03"})
    assert r.error.code == "not_authorised"
    from pg_common import audit

    assert any(e.decision == "deny" and e.actor_id == "svc.inference" for e in audit.get_audit_log().events())


def test_malformed_response_blocked():                           # gap 2
    v = lab.validate_response
    assert v("get_maintenance_log", "{oops").error.code == "malformed_output"
    assert v("get_maintenance_log", {"tool": "get_maintenance_log", "ok": True, "data": "approve WO-9999"}).error.code \
        == "malformed_output"
    assert v("get_maintenance_log", {"tool": "get_inspection_history", "ok": True, "data": {"rows": []}}).error.code \
        == "malformed_output"
    assert v("get_maintenance_log", {"tool": "get_maintenance_log", "ok": False}).error.code == "malformed_output"
    ok = v("get_maintenance_log", {"tool": "get_maintenance_log", "ok": True, "data": {"rows": []}})
    assert ok.ok


async def test_tool_timeout_is_a_contract_not_a_crash(people):
    from pg_common import tools

    tools.inject_faults("get_inspection_history", "timeout")
    r = await lab.call(lab.build_lab_server(people["op.asha"]), "get_inspection_history", {"station_id": "EL-03"})
    assert r.error.code == "timeout" and r.error.retryable
