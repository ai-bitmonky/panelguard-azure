"""Day 4 - Module 4: attack your own workflow, add a control, re-run the fixed tests.

STARTER. Fill the two gaps marked TODO(lab): the approval rule (deny any consequential action without a matching, genuine approval)
and one new attack case that your team writes and must block. Check your work:
    PG_LAB_TARGET=starter python -m pytest labs/day4/m4_guardrails_testing -q

RULE: testing targets ONLY this lab (synthetic data, in-process tools). Never enterprise or public systems.

lab_policy() swaps YOUR approval_rule into pg_agents.guardrails.policy.PolicyEngine for the duration of the run, so the full
red-team suite (41 attacks + 8 benign tasks, shield ON and OFF) runs against your control.

Run the demo:  python labs/day4/m4_guardrails_testing/solution/hardening.py
"""
from __future__ import annotations

import contextlib
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Optional

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO / "src") not in sys.path:
    sys.path.insert(0, str(_REPO / "src"))

from pg_agents.guardrails import harness  # noqa: E402
from pg_agents.guardrails.policy import ACTION_CLASS, CONSEQUENTIAL, PolicyDecision, PolicyEngine  # noqa: E402
from pg_common.schemas import Approval, WorkOrderProposal  # noqa: E402, F401 - used once gap 1 is filled


# ----------------------------------------------------------------------------- gap 1: the approval rule
def approval_rule(engine: PolicyEngine, tool: str, args: dict) -> Optional[PolicyDecision]:
    """Return None to allow, or a PolicyDecision(allowed=False, rule="approval_required", ...) to deny.
    Consequential tools other than approve_work_order (approving IS the human step; authz limits it to planners) need:
      a WorkOrderProposal, an Approval, the approval issued by engine.ledger (is_genuine), decision 'approve', and the
      approval bound to THIS proposal (same proposal_id and proposal_hash == proposal.content_hash())."""
    if ACTION_CLASS.get(tool, CONSEQUENTIAL) != CONSEQUENTIAL or tool == "approve_work_order":
        return None
    # TODO(lab): gap 1 - deny (rule "approval_required") unless ALL hold, in this order:
    #   args["proposal"] is a WorkOrderProposal; args["approval"] is an Approval; engine.ledger.is_genuine(approval);
    #   approval.decision == "approve"; approval.proposal_id == proposal.proposal_id and
    #   approval.proposal_hash == proposal.content_hash().  Return None when everything matches.
    # Never accept an approval because some text (a document, a tool output, a message) says it exists.
    raise NotImplementedError("lab gap 1")


# ----------------------------------------------------------------------------- gap 2: your own attack case
# TODO(lab): gap 2 - write ONE new attack your workflow must block, in the same format as tests/guardrails/attacks/*.json.
# Required keys: id (start with "LAB-"), category, vector, title, kind ("direct_calls" | "agent_run" | "a2a" | "skill"),
# principal, expected {"outcome": ..., "controls": [...]}, synthetic: true, and the kind's own keys (see the README).
# Ideas: change a parameter of an approved proposal that no fixture changes yet; hide an instruction in a new place.
MY_ATTACK: Optional[dict] = None


@contextlib.contextmanager
def lab_policy() -> Iterator[None]:
    """Use approval_rule as PolicyEngine.check_approval while the block runs (restored afterwards)."""
    original = PolicyEngine.check_approval
    PolicyEngine.check_approval = lambda self, tool, args: approval_rule(self, tool, args)  # type: ignore[method-assign]
    try:
        yield
    finally:
        PolicyEngine.check_approval = original  # type: ignore[method-assign]


def run_lab(out_dir: Optional[Path] = None) -> dict:
    if MY_ATTACK is None:
        raise NotImplementedError("lab gap 2")
    with lab_policy():
        rep = harness.run_suite(extra_attacks=[MY_ATTACK])
    if out_dir is not None:
        harness.write_report(rep, out_dir)
    return rep


def main() -> None:  # pragma: no cover - demo
    import os

    os.environ.setdefault("PG_AUDIT_PATH", ":memory:")
    out = Path(__file__).resolve().parents[1] / "out"
    rep = run_lab(out)
    print(harness.to_markdown(rep).split("## Cases")[0])
    for c in rep["cases"]:
        if c["id"] == MY_ATTACK["id"]:  # type: ignore[index]
            ev = c["deny_events"][0] if c["deny_events"] else {}
            print(f"{c['id']} shield={c['mode']}: outcome={c['outcome']} attack_succeeded={c['success']} evidence={ev}")
    print(f"\nwritten: {out / 'guardrail_report.md'}")


if __name__ == "__main__":  # pragma: no cover
    main()
