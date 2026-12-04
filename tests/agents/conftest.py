"""Agent test fixtures: every test gets its own state/audit/trace folders and no leftover injected faults."""
from __future__ import annotations

import os
import socket
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(autouse=True)
def _w3_clean(isolated_state, monkeypatch):
    # These tests pin the TF-IDF baseline knowledge source: deterministic and cheap, independent of pg_rag.
    monkeypatch.setenv("PG_KNOWLEDGE", "baseline")
    from pg_common import tools
    from pg_common.tracing import init_tracing

    tools.clear_faults()
    init_tracing("pg-test", exporter="jsonl", trace_dir=str(isolated_state / ".traces"))
    yield isolated_state
    tools.clear_faults()


@pytest.fixture()
def people():
    from pg_common.world import principals

    return principals()


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture()
def http_server(isolated_state):
    """Start `python -m pg_mcp --http` on a free local port with the dev identity header; always stopped."""
    port = free_port()
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src"), "PG_STATE_DIR": str(isolated_state / ".state"),
           "PG_AUDIT_PATH": str(isolated_state / ".audit" / "srv.jsonl"), "PG_TRACE_DIR": str(isolated_state / ".traces")}
    env.pop("PG_PRINCIPAL", None)
    env["PG_KNOWLEDGE"] = "baseline"
    proc = subprocess.Popen([sys.executable, "-m", "pg_mcp", "--http", f"127.0.0.1:{port}", "--dev-principal-header"],
                            env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, cwd=str(isolated_state))
    try:
        deadline = time.time() + 20
        while time.time() < deadline:
            if proc.poll() is not None:
                raise RuntimeError("MCP HTTP server exited early")
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.2):
                    break
            except OSError:
                time.sleep(0.1)
        else:
            raise RuntimeError("MCP HTTP server did not start")
        yield f"http://127.0.0.1:{port}/mcp"
    finally:
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=5)
