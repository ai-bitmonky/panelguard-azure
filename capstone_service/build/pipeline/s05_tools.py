"""S5 MCP servers and client: telemetry, registry, parts and work orders as four small MCP servers.

Every tool: typed arguments, a permission check, a time limit, typed errors, one audit line.

python -m capstone_service.build.pipeline.s05_tools --server registry --as desk.nora     (stdio, for VS Code)
"""
# YOUR FILE. Contract and spec: capstone_service/build/stages/05_tools/README.md and the roadmap, section 6.5.
# Check it: python -m capstone_service.build.checks.check_s05
import argparse
import asyncio
import json
import os
import sys
import time
from pathlib import Path
from typing import Annotated, Any

import anyio
from pydantic import Field

from capstone_service.given import BackendUnavailable, StageError, World, proposal_hash

SERVERS = ("telemetry", "registry", "parts", "workorders")
TOOLS = {"telemetry": ["get_telemetry"], "registry": ["get_machine", "get_history", "get_user"],
         "parts": ["get_part"], "workorders": ["create_work_order", "find_work_order"]}
READ_ROLES = ("service_desk", "planner", "supervisor", "technician", "customer", "assistant")
TIMEOUT_S = 2.0
SERIAL = Annotated[str, Field(pattern=r"^H\d\d[FV]-\d{5}$", description="machine serial, e.g. H55V-41230")]
PART = Annotated[str, Field(pattern=r"^\d{4}-\d{4}$", description="part number, e.g. 2906-5502")]


def ok(data) -> dict:
    """A successful tool result."""
    return {"ok": True, "data": data, "error": None}


def err(code, message, retryable=False) -> dict:
    """A failed tool result with a typed error."""
    return {"ok": False, "data": None, "error": {"code": code, "message": message, "retryable": retryable}}


def permitted(world, principal, tool, serial=None) -> tuple[bool, str]:
    """(allowed, reason): may this caller use this tool for this machine?"""
    raise NotImplementedError("S5 permitted")


class Backend:
    """The tool logic without MCP. The servers in build_servers wrap these methods."""

    def __init__(self, world, principal, permissions=True, idempotency=True, audit=None):
        self.world, self.principal = world, principal
        self.permissions, self.idempotency = permissions, idempotency
        self.audit = Path(audit) if audit else None

    def log(self, server, tool, args, res, ms):
        """Append one audit line (JSON) for one call; nothing when self.audit is None."""
        raise NotImplementedError("S5 Backend.log")

    def check(self, tool, serial=None):
        """None when allowed (or permissions are off), else err("not_authorised", reason)."""
        raise NotImplementedError("S5 Backend.check")

    def get_machine(self, serial):
        raise NotImplementedError("S5 Backend.get_machine")

    def get_history(self, serial, limit=10):
        raise NotImplementedError("S5 Backend.get_history")

    def get_user(self, user_id):
        raise NotImplementedError("S5 Backend.get_user")

    def get_telemetry(self, serial, end, hours=168):
        raise NotImplementedError("S5 Backend.get_telemetry")

    def get_part(self, part_number):
        raise NotImplementedError("S5 Backend.get_part")

    def create_work_order(self, proposal, approval, idempotency_key):
        raise NotImplementedError("S5 Backend.create_work_order")

    def find_work_order(self, idempotency_key):
        raise NotImplementedError("S5 Backend.find_work_order")


def build_servers(backend, timeout_s=TIMEOUT_S) -> dict:
    """{"telemetry": MCPServer, "registry": ..., "parts": ..., "workorders": ...} with the tools of TOOLS."""
    raise NotImplementedError("S5 build_servers")


class ToolClient:
    """Calls the MCP servers. A retryable error is tried again, at most `retries` more times."""

    def __init__(self, servers, retries=0, timeout_s=5.0):
        self.servers, self.retries, self.timeout_s = servers, retries, timeout_s
        self.calls = []

    def call(self, server, tool, args) -> dict:
        """One tool call through MCP; returns the tool result dict (ok, data, error)."""
        raise NotImplementedError("S5 ToolClient.call")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.pipeline.s05_tools", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--server", required=True, choices=SERVERS)
    ap.add_argument("--as", dest="principal", default=os.environ.get("CAPSTONE_PRINCIPAL", "desk.nora"))
    ap.add_argument("--world", default="")
    ap.add_argument("--workorders", default="runs/copilot/workorders.jsonl")
    ap.add_argument("--audit", default="runs/copilot/audit.jsonl")
    a = ap.parse_args(argv)
    world = World(a.world or None, workorders=a.workorders)
    servers = build_servers(Backend(world, a.principal, True, True, a.audit))
    servers[a.server].run("stdio")


if __name__ == "__main__":
    sys.exit(main())
