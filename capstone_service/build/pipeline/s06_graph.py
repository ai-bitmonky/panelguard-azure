"""S6 LangGraph workflow: the case file moves through the nodes; a supervisor approves before the one write."""
# YOUR FILE. Contract and spec: capstone_service/build/stages/06_graph/README.md and the roadmap, section 6.6.
# Check it: python -m capstone_service.build.checks.check_s06
import re
import sqlite3
from pathlib import Path
from typing import Any, TypedDict

from capstone_service.given import PROCEDURES, StageError, proposal_hash

from . import s03_retrieve, s04_answer

WRITE_ACTIONS = ("dispatch_with_part", "stop_now")
MAX_ROUNDS = 2
MAX_APPROVALS = 3
SERIAL_RE = re.compile(r"\bH\d\d[FV]-\d{5}\b")


class CaseState(TypedDict, total=False):
    """The case file. Given: you may add keys, but keep these."""
    ticket: dict
    machine: Any
    history: list
    other_machines: list
    telemetry: Any
    query: str
    hits: list
    packet: dict
    answer: dict
    rounds: int
    searched: list
    proposal: Any
    approval: Any
    approval_tries: int
    work_order: Any
    notes: list
    report: dict


def build_graph(deps, options):
    """The workflow as a LangGraph StateGraph (not compiled). deps: {"tools", "index", "reader"}."""
    raise NotImplementedError("S6 build_graph")


def make_checkpointer(kind, path=None):
    """memory: InMemorySaver (lost when the process stops); sqlite: SqliteSaver on the file `path`."""
    raise NotImplementedError("S6 make_checkpointer")


def make_app(deps, options, checkpoint_path=None):
    """The compiled graph with its checkpointer."""
    raise NotImplementedError("S6 make_app")
