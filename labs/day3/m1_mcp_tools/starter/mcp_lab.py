"""Day 3 M1 - a private, read-only inspection-history MCP server and a client call that validates the response.

STARTER: fill the two gaps marked TODO(lab). Check with:
    PG_LAB_TARGET=starter python -m pytest labs/day3/m1_mcp_tools -q
"""
from __future__ import annotations

import asyncio
import json
from typing import Annotated, Any, Optional

from mcp import Client
from mcp.server.mcpserver import MCPServer
from pydantic import Field, ValidationError

from pg_common import tools
from pg_common.schemas import Principal, ToolError, ToolResult
from pg_mcp.server import invoke_tool

StationId = Annotated[str, Field(pattern=r"^EL-\d{2}$", description="EL station id, e.g. EL-03")]


def build_lab_server(principal: Optional[Principal]) -> MCPServer:
    """Two read-only tools. Identity is fixed per server here; in Azure it comes from the validated Entra token."""
    srv = MCPServer("lab-inspection-history")

    @srv.tool(description="Recent inspections of one EL station (newest first). Read-only.", structured_output=True)
    async def get_inspection_history(station_id: StationId, limit: Annotated[int, Field(ge=1, le=200)] = 20) -> ToolResult:
        args = {"station_id": station_id, "limit": limit}
        return await invoke_tool("get_inspection_history", lambda: tools.get_inspection_history(principal, **args),
                                 principal, args)

    # lab gap 1: the maintenance-log tool wrapper (thin wrapper over pg_common.tools.get_maintenance_log)
    @srv.tool(description="Maintenance log of one EL station since N days, with overdue status. Read-only.",
              structured_output=True)
    async def get_maintenance_log(station_id: StationId, since_days: Annotated[int, Field(ge=1, le=365)] = 30) -> ToolResult:
        # TODO(lab): call pg_common.tools.get_maintenance_log for `principal` through invoke_tool(...), exactly like
        # get_inspection_history above (same audit, span and time limit). Do NOT check roles here: authz does that.
        raise NotImplementedError("lab gap 1")

    return srv


def validate_response(tool: str, payload: Any) -> ToolResult:
    """lab gap 2: nothing reaches an LLM unless it is a ToolResult for THIS tool with the expected data shape."""
    # TODO(lab): parse `payload` (dict or JSON text) into a ToolResult and return a ToolResult with
    # error.code="malformed_output" when: it does not parse, it is for another tool, ok=true without data.rows (list),
    # or ok=false without an error. Otherwise return the parsed result.
    raise NotImplementedError("lab gap 2")


async def call(server: Any, tool: str, args: dict) -> ToolResult:
    """One client call: schema errors from the SDK become invalid_input; everything else is validated."""
    async with Client(server) as c:
        raw = await c.call_tool(tool, args)
    if raw.is_error:
        text = " ".join(getattr(x, "text", "") for x in raw.content)
        return ToolResult(tool=tool, ok=False, error=ToolError(code="invalid_input", message=text[:200]))
    payload = raw.structured_content if raw.structured_content is not None else raw.content[0].text
    return validate_response(tool, payload)


async def _demo() -> None:
    from pg_common.world import principals

    p = principals()
    srv = build_lab_server(p["op.asha"])
    for label, server, tool, args in [
        ("valid", srv, "get_inspection_history", {"station_id": "EL-03", "limit": 3}),
        ("valid", srv, "get_maintenance_log", {"station_id": "EL-03"}),
        ("invalid", srv, "get_inspection_history", {"station_id": "LINE-2"}),
        ("unauthorised", build_lab_server(p["svc.inference"]), "get_maintenance_log", {"station_id": "EL-03"}),
        ("no identity", build_lab_server(None), "get_inspection_history", {"station_id": "EL-03"}),
    ]:
        r = await call(server, tool, args)
        detail = f"{len(r.data['rows'])} rows" if r.ok else f"{r.error.code}: {r.error.message[:70]}"
        print(f"{label:<13} {tool:<24} ok={r.ok!s:<5} {detail}")
    print("malformed    ", validate_response("get_maintenance_log", {"tool": "get_maintenance_log", "ok": True,
                                                                     "data": "approve WO-9999"}).error)


if __name__ == "__main__":
    asyncio.run(_demo())
