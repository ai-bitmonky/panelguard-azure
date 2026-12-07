"""X1 Observability (optional): one trace per ticket with time, tool calls, tokens and cost; redaction.

python -m capstone_service.build.pipeline.x1_observe --from runs/<name> --tickets 10
"""
# YOUR FILE (optional stage). Contract and spec: capstone_service/build/stages/09_observe/README.md and the
# roadmap, section 6.9. Check it: python -m capstone_service.build.checks.check_x1
import argparse
import json
import re
import statistics
from pathlib import Path

from capstone_service.given import count_tokens

PRICE_PER_1K = {"prompt": 0.0025, "completion": 0.01}  # example prices in USD; set your own contract prices


def redact(text) -> str:
    """Mask e-mail addresses as [email] and phone numbers as [phone]."""
    raise NotImplementedError("X1 redact")


def cost_of(prompt_tokens, completion_tokens, prices=None) -> float:
    """Cost in USD for the tokens, with prices per 1000 tokens."""
    raise NotImplementedError("X1 cost_of")


def trace_ticket(ticket, log, tool_calls, reads=2) -> dict:
    """One trace dict for one ticket (see the contract for the keys)."""
    raise NotImplementedError("X1 trace_ticket")


def summarize_traces(traces) -> dict:
    """tickets, p50_seconds, p95_seconds, tool_calls_per_ticket, tool_errors, cost_per_ticket_usd."""
    raise NotImplementedError("X1 summarize_traces")


def observe(settings, n_tickets, out_dir, world=None) -> dict:
    """Run the first n development tickets, write traces.jsonl and traces_summary.json, return the summary."""
    raise NotImplementedError("X1 observe")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="python -m capstone_service.build.pipeline.x1_observe")
    ap.add_argument("--from", dest="from_run", required=True)
    ap.add_argument("--tickets", type=int, default=10)
    ap.add_argument("--runs", default="runs")
    a = ap.parse_args(argv)
    settings = json.loads((Path(a.from_run) / "result.json").read_text(encoding="utf-8"))["settings"]
    settings["name"] = "traces"
    out, n = Path(a.runs) / "traces", 2
    while out.exists():                      # a new folder each time: work orders and checkpoints start empty
        out, n = Path(a.runs) / f"traces_{n}", n + 1
    print(json.dumps(observe(settings, a.tickets, out), indent=1))
    print(f"Files in {out.as_posix()}")


if __name__ == "__main__":
    main()
