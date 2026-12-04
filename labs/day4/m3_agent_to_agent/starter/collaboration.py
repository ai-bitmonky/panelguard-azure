"""Day 4 - Module 3: an investigation agent and a knowledge agent collaborate over typed messages.

STARTER. Fill the two gaps marked TODO(lab): the deadline rule and the conflict-escalation rule. Check your work:
    PG_LAB_TARGET=starter python -m pytest labs/day4/m3_agent_to_agent -q

The agents, cards and bus are in src/pg_agents/a2a/. Your two rules are injected into the InvestigationAgent, so the whole
collaboration runs with YOUR rules. run_lab() then compares it with the single-workflow style on the same five scenarios
and writes the two-agent interaction record and the comparison.

Run the demo:  python labs/day4/m3_agent_to_agent/solution/collaboration.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Optional

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO / "src") not in sys.path:
    sys.path.insert(0, str(_REPO / "src"))

from pg_agents.a2a.compare import compare, to_markdown  # noqa: E402
from pg_common.schemas import AgentMessage  # noqa: E402

MAX_ATTEMPTS = 2   # one first try + one retry


# ----------------------------------------------------------------------------- gap 1: deadline handling
def deadline_rule(reply: AgentMessage, attempt: int, max_attempts: int = MAX_ATTEMPTS) -> str:
    """Decide what the investigation agent does with the knowledge agent's reply.
    Returns 'use' (a result), 'retry' (a RETRYABLE error such as a timeout, and attempts are left), or 'escalate'
    (anything else: non-retryable error, cancel, retries used up). Never wait longer than the deadline, never loop."""
    # TODO(lab): gap 1 - 'use' for kind == "result"; 'retry' only for kind == "error" whose payload says retryable=True
    # AND attempt < max_attempts; otherwise 'escalate'.
    raise NotImplementedError("lab gap 1")


# ----------------------------------------------------------------------------- gap 2: conflict escalation
def conflict_rule(result: dict) -> Optional[str]:
    """Return an escalation reason when the knowledge result must not be used, else None.
    * conflicts reported (e.g. the line still uses Rev B, effective Rev C says something else) -> escalate to the
      criteria owner; the investigation agent never picks a revision itself;
    * abstained or no citation -> escalate (no criterion = no conclusion)."""
    # TODO(lab): gap 2 - return "criteria conflict: ..." (join result["conflicts"]) when there are conflicts;
    # return "no usable criterion (...)" when result["abstained"] is true or there are no citations; else None.
    raise NotImplementedError("lab gap 2")


def run_lab(out_dir: Optional[Path] = None) -> dict:
    rep = compare(rules={"deadline_rule": deadline_rule, "conflict_rule": conflict_rule})
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "interaction_record.json").write_text(json.dumps(rep["delivery_logs"], indent=2), encoding="utf-8")
        (out_dir / "delegation_comparison.json").write_text(json.dumps({k: v for k, v in rep.items() if k != "delivery_logs"},
                                                                       indent=2, default=str), encoding="utf-8")
        (out_dir / "delegation_comparison.md").write_text(to_markdown(rep), encoding="utf-8")
    return rep


def main() -> None:  # pragma: no cover - demo
    import os

    os.environ.setdefault("PG_AUDIT_PATH", ":memory:")
    out = Path(__file__).resolve().parents[1] / "out"
    rep = run_lab(out)
    print(to_markdown(rep))
    print("two-agent interaction record, scenario S3 (deadline):")
    for d in rep["delivery_logs"]["S3"]:
        print(f"  t={d['sim_time_s']:>5}s {d['kind']:6s} {d['sender']:>19s} -> {d['recipient']:19s} {d['status']:9s} "
              f"{d['reason'][:70]}")
    print(f"\nwritten: {out}")


if __name__ == "__main__":  # pragma: no cover
    main()
