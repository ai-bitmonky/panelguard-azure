"""Minimal async MCP client for PanelGuard tools: list_tools, call (timeout, bounded retry, response validation).

The rule this file exists for: a tool response is checked against the contract BEFORE it can reach an LLM or a workflow.
Anything that does not parse as a `ToolResult` for the tool that was called - or whose `data` does not match that tool's
output shape - becomes `ToolError(code="malformed_output")`. Only errors marked `retryable` are retried, at most
`max_retries` times.

    async with PanelGuardMCPClient.stdio(principal="agent.investigator") as c:
        print(await c.list_tools())
        res = await c.call("get_maintenance_log", {"station_id": "EL-03"})

Targets: an in-process `MCPServer` (tests), `PanelGuardMCPClient.stdio(...)` (spawns `python -m pg_mcp`), or
`PanelGuardMCPClient.http(url, dev_principal=...)` (streamable HTTP).

Command line (a terminal client when Copilot cannot start MCP servers; read-only by default):
    python -m pg_mcp.client                                    # as agent.investigator: list tools, call get_maintenance_log EL-03
    python -m pg_mcp.client --as op.asha --tool get_inspection_history --arg station_id=EL-03 --arg limit=3
    python -m pg_mcp.client --as svc.inference                  # denied: the result shows not_authorised
    python -m pg_mcp.client --http http://127.0.0.1:8765/mcp --as op.asha   # server started with --dev-principal-header
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, Optional

from mcp import Client
from mcp.client.stdio import StdioServerParameters
from pydantic import BaseModel, ConfigDict, ValidationError

from pg_common.schemas import Answer, ToolError, ToolResult
from pg_common.tracing import redact, span

from .server import DEV_PRINCIPAL_HEADER


# ----------------------------------------------------------------------------- per-tool output shapes (data field)
class _Loose(BaseModel):
    model_config = ConfigDict(extra="allow")


class HistoryRow(_Loose):
    request_id: str
    station_id: str
    part_id: str
    lane: str
    score: Optional[float] = None


class HistoryData(_Loose):
    rows: list[HistoryRow]
    count: int


class MaintStatus(_Loose):
    activity: str
    overdue: bool
    days_overdue: Optional[int] = None


class MaintData(_Loose):
    station_id: str
    rows: list[dict]
    status: list[MaintStatus]


class TelemetryData(_Loose):
    station_id: str
    rows: list[dict]
    per_shift: list[dict]
    hours_outside_window: int


class FrComparison(_Loose):
    shift: str
    product_variant: str
    before_rate: Optional[float] = None
    last3_rate: Optional[float] = None


class FrData(_Loose):
    station_id: str
    rows: list[dict]
    comparison_last3_vs_before: list[FrComparison]


class ProposalData(_Loose):
    proposal_id: str
    station_id: str
    action: str
    justification: str
    evidence_refs: list[str]
    requires_approval: bool
    content_hash: str


OUTPUT_MODELS: dict[str, type[BaseModel]] = {
    "get_inspection_history": HistoryData,
    "get_maintenance_log": MaintData,
    "get_station_telemetry": TelemetryData,
    "false_reject_summary": FrData,
    "search_inspection_criteria": Answer,
    "propose_work_order": ProposalData,
}


def validate_tool_response(tool: str, payload: Any) -> ToolResult:
    """Turn whatever came back over the wire into a trusted-shape ToolResult, or a malformed_output error.
    Pure function: also used by the workflow and the labs."""
    try:
        if isinstance(payload, (str, bytes)):
            payload = json.loads(payload)
        res = ToolResult.model_validate(payload)
        if res.tool != tool:
            raise ValueError(f"response is for tool '{res.tool}', expected '{tool}'")
        if res.ok:
            if res.error is not None:
                raise ValueError("ok=true but an error is present")
            model = OUTPUT_MODELS.get(tool)
            if model is not None:
                model.model_validate(res.data)
        elif res.error is None:
            raise ValueError("ok=false without an error")
        return res
    except (ValidationError, ValueError, TypeError) as e:
        msg = str(e).splitlines()[0][:200]
        return ToolResult(tool=tool, ok=False, error=ToolError(code="malformed_output",
                                                               message=redact(f"tool response failed validation: {msg}")))


def _payload_from(result: Any) -> Any:
    sc = getattr(result, "structured_content", None)
    if sc is not None:
        return sc
    for c in getattr(result, "content", None) or []:
        text = getattr(c, "text", None)
        if text is not None:
            return text
    return None


class PanelGuardMCPClient:
    """Thin wrapper over `mcp.Client` with the PanelGuard error contract."""

    def __init__(self, target: Any, *, timeout_s: float = 10.0, max_retries: int = 2, backoff_s: float = 0.05) -> None:
        self.target = target
        self.timeout_s = timeout_s
        self.max_retries = max_retries
        self.backoff_s = backoff_s
        self.attempts: list[dict] = []          # every wire call, for labs and tests
        self._client: Optional[Client] = None

    # ------------------------------------------------------------------ constructors
    @classmethod
    def stdio(cls, principal: str = "agent.investigator", *, extra_env: Optional[dict[str, str]] = None,
              python: Optional[str] = None, **kw: Any) -> PanelGuardMCPClient:
        src = str(Path(__file__).resolve().parents[1])
        env = {"PG_PRINCIPAL": principal, "PYTHONPATH": src + os.pathsep + os.environ.get("PYTHONPATH", "")}
        for k in ("PG_DATA_DIR", "PG_STATE_DIR", "PG_AUDIT_PATH", "PG_TRACE_DIR", "PG_NOW", "PG_KNOWLEDGE", "PG_LLM"):
            if os.environ.get(k):
                env[k] = os.environ[k]
        env.update(extra_env or {})
        params = StdioServerParameters(command=python or sys.executable, args=["-m", "pg_mcp"], env=env)
        return cls(params, **kw)

    @classmethod
    def http(cls, url: str, *, dev_principal: Optional[str] = None, **kw: Any) -> PanelGuardMCPClient:
        """Streamable HTTP. `dev_principal` sets the DEV-ONLY identity header; in Azure send an Entra bearer token instead."""
        from mcp.client.streamable_http import streamable_http_client
        from mcp.shared._httpx_utils import create_mcp_http_client

        headers = {DEV_PRINCIPAL_HEADER: dev_principal} if dev_principal else None
        return cls(streamable_http_client(url, http_client=create_mcp_http_client(headers=headers)), **kw)

    # ------------------------------------------------------------------ lifecycle
    async def __aenter__(self) -> PanelGuardMCPClient:
        self._client = Client(self.target, read_timeout_seconds=self.timeout_s)
        await self._client.__aenter__()
        return self

    async def __aexit__(self, *exc: Any) -> None:
        if self._client is not None:
            await self._client.__aexit__(*exc)
            self._client = None

    # ------------------------------------------------------------------ API
    async def list_tools(self) -> list[dict]:
        assert self._client is not None, "use `async with`"
        res = await self._client.list_tools()
        return [{"name": t.name, "description": t.description, "input_schema": t.input_schema} for t in res.tools]

    async def _once(self, name: str, args: dict) -> ToolResult:
        assert self._client is not None, "use `async with`"
        t0 = time.perf_counter()
        try:
            raw = await asyncio.wait_for(self._client.call_tool(name, args), timeout=self.timeout_s)
        except (asyncio.TimeoutError, TimeoutError):
            return ToolResult(tool=name, ok=False, error=ToolError(code="timeout", retryable=True,
                                                                  message=f"{name}: no response within {self.timeout_s:g} s"))
        except Exception as e:   # transport failure: the server is gone or unreachable
            return ToolResult(tool=name, ok=False, error=ToolError(code="unavailable", retryable=True,
                                                                  message=redact(f"{name}: {type(e).__name__}: {e}")[:300]))
        if getattr(raw, "is_error", False):
            # The SDK rejected the arguments against the tool's input schema (or the tool is unknown)
            text = str(_payload_from(raw) or "")
            code = "not_found" if "unknown tool" in text.lower() or "not found" in text.lower() else "invalid_input"
            return ToolResult(tool=name, ok=False, error=ToolError(code=code, message=redact(text)[:300]),
                              latency_ms=round((time.perf_counter() - t0) * 1000, 3))
        return validate_tool_response(name, _payload_from(raw))

    async def call(self, name: str, args: Optional[dict] = None) -> ToolResult:
        """One logical tool call: bounded retry for retryable errors only; the result is always schema-valid."""
        args = dict(args or {})
        with span("mcp.client_call", tool=name, arguments=redact(json.dumps(args, default=str))) as sp:
            res = None
            for attempt in range(self.max_retries + 1):
                res = await self._once(name, args)
                self.attempts.append({"tool": name, "attempt": attempt + 1, "ok": res.ok,
                                      "error": res.error.code if res.error else None})
                if res.ok or not (res.error and res.error.retryable) or attempt == self.max_retries:
                    break
                await asyncio.sleep(self.backoff_s * (2 ** attempt))
            sp.set_attribute("attempts", attempt + 1)
            sp.set_attribute("ok", res.ok)
            if res.error:
                sp.set_attribute("error.code", res.error.code)
            return res

    async def read_resource(self, uri: str) -> str:
        assert self._client is not None
        r = await self._client.read_resource(uri)
        return "".join(getattr(c, "text", "") or "" for c in r.contents)

    async def get_prompt(self, name: str, args: Optional[dict] = None) -> str:
        assert self._client is not None
        r = await self._client.get_prompt(name, args or {})
        return "\n".join(getattr(m.content, "text", "") for m in r.messages)


def call_tool_sync(target: Any, name: str, args: Optional[dict] = None, **kw: Any) -> ToolResult:
    """Convenience for scripts and notebooks: open, call once, close."""
    async def _go() -> ToolResult:
        async with PanelGuardMCPClient(target, **kw) as c:
            return await c.call(name, args)

    return asyncio.run(_go())


# ----------------------------------------------------------------------------- command line
def _parse_arg(item: str) -> tuple[str, Any]:
    key, sep, value = item.partition("=")
    if not sep or not key.strip():
        raise SystemExit(f"--arg needs key=value, got {item!r}")
    try:
        return key.strip(), json.loads(value)      # numbers, true/false, null, lists
    except json.JSONDecodeError:
        return key.strip(), value                  # plain text, for example EL-03


def main(argv: Optional[list[str]] = None) -> int:
    """List the server's tools and make one tool call. Exit code 0 when the call returned ok=True, else 1."""
    import argparse

    ap = argparse.ArgumentParser(prog="python -m pg_mcp.client",
                                 description="Connect to the PanelGuard MCP server, list its tools and call one tool.")
    ap.add_argument("--as", dest="principal", default="agent.investigator",
                    help="identity to call as (stdio: PG_PRINCIPAL of the spawned server; HTTP: the dev header)")
    ap.add_argument("--tool", default="get_maintenance_log", help="tool to call (default: get_maintenance_log)")
    ap.add_argument("--arg", action="append", default=[], metavar="KEY=VALUE",
                    help="tool argument, repeatable (default for the default tool: station_id=EL-03)")
    ap.add_argument("--http", metavar="URL", help="connect over streamable HTTP instead of starting `python -m pg_mcp`")
    ap.add_argument("--no-list", action="store_true", help="skip the tool list")
    ap.add_argument("--timeout", type=float, default=20.0, help="seconds per call (default 20)")
    a = ap.parse_args(argv)

    args = dict(_parse_arg(x) for x in a.arg)
    if not a.arg and a.tool == "get_maintenance_log":
        args = {"station_id": "EL-03"}
    if a.http:
        client = PanelGuardMCPClient.http(a.http, dev_principal=a.principal, timeout_s=a.timeout)
        where = a.http
    else:
        client = PanelGuardMCPClient.stdio(a.principal, timeout_s=a.timeout)
        where = "stdio: python -m pg_mcp"

    async def _go() -> ToolResult:
        async with client as c:
            print(f"server: {where}   caller: {a.principal}")
            if not a.no_list:
                listed = await c.list_tools()
                print(f"tools ({len(listed)}):")
                for t in listed:
                    print(f"  {t['name']:<28} {(t['description'] or '').split('. ')[0][:80]}")
            print(f"call: {a.tool} {json.dumps(args)}")
            return await c.call(a.tool, args)

    res = asyncio.run(_go())
    if res.ok:
        data = res.data if isinstance(res.data, dict) else {}
        rows = data.get("rows")
        size = f"{len(rows)} rows" if isinstance(rows, list) else "data"
        print(f"result: ok=True  {size}")
        print(json.dumps(res.data, default=str, ensure_ascii=False)[:600])
        return 0
    err = res.error
    print(f"result: ok=False  {err.code if err else '?'}: {err.message if err else ''}"
          f"  retryable={err.retryable if err else False}")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
