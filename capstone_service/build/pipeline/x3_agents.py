"""X3 Agent to agent (optional): a diagnosis agent and a parts agent talk through typed messages.

python -m capstone_service.build.pipeline.x3_agents --from runs/<name> --tickets 64
"""
# YOUR FILE (optional stage). Contract and spec: capstone_service/build/stages/11_agents/README.md and the
# roadmap, section 6.11. Check it: python -m capstone_service.build.checks.check_x3
import argparse
import json
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

# The three message types are pydantic models (see the contract). Replace None with your class.
PartsRequest = None
PartStatus = None
PartsReply = None


class PartsAgent:
    """Owns the parts server. Answers one PartsRequest (a dict) with one PartsReply (a dict)."""

    def __init__(self, tools):
        self.tools = tools

    def handle(self, msg: dict) -> dict:
        raise NotImplementedError("X3 PartsAgent.handle")


class AgentRouter:
    """Looks like a ToolClient to the workflow; parts questions go to the parts agent as typed messages."""

    def __init__(self, tools, parts_agent, ticket_id, serial):
        self.tools, self.agent, self.ticket_id, self.serial = tools, parts_agent, ticket_id, serial
        self.calls = tools.calls
        self.messages = []

    def call(self, server, tool, args):
        raise NotImplementedError("X3 AgentRouter.call")


def run_pair(settings, n_tickets, out_dir, world=None) -> dict:
    """Run the first n development tickets with the agent pair: {"scores": {ticket_id: score}, "messages": n}."""
    raise NotImplementedError("X3 run_pair")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.pipeline.x3_agents")
    ap.add_argument("--from", dest="from_run", required=True, help="a run folder of the single workflow")
    ap.add_argument("--tickets", type=int, default=64)
    ap.add_argument("--runs", default="runs")
    a = ap.parse_args(argv)
    import csv

    settings = json.loads((Path(a.from_run) / "result.json").read_text(encoding="utf-8"))["settings"]
    settings["name"] = "agents"
    pair = run_pair(settings, a.tickets, Path(a.runs) / "agents")
    with open(Path(a.from_run) / "tickets.csv", newline="", encoding="utf-8") as f:
        single = {r["ticket_id"]: r for r in csv.DictReader(f)}
    same = sum(1 for t, sc in pair["scores"].items() if t in single and int(single[t]["ftf"]) == int(sc["ftf"]))
    ftf = sum(sc["ftf"] for sc in pair["scores"].values()) / max(1, len(pair["scores"]))
    print(f"agent pair: First-Time Fix {ftf:.1%} on {len(pair['scores'])} tickets, {pair['messages']} typed "
          f"messages; same result as the single workflow on {same} tickets.")


if __name__ == "__main__":
    main()
