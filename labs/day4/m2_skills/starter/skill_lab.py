"""Day 4 - Module 2: package a reusable Skill, enforce its allowed tools at runtime, gate a version change on regression cases.

STARTER. Fill the two gaps marked TODO(lab): the trigger list and the allowed-tools check. Check your work:
    PG_LAB_TARGET=starter python -m pytest labs/day4/m2_skills -q

The Skill lives in .github/skills/inspection-evidence-summary/ (the same folder GitHub Copilot loads). This file is the lab's
own, small version of two runtime pieces from src/pg_agents/skills/ so you can see them whole:
    TRIGGERS + should_fire()          -> pg_agents.skills.router
    enforce_allowed_tools() + LabGate -> pg_agents.skills.runner.ToolGate + pg_agents.guardrails.policy.PolicyEngine

Run the demo:  python labs/day4/m2_skills/solution/skill_lab.py
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

_REPO = Path(__file__).resolve().parents[4]
if str(_REPO / "src") not in sys.path:
    sys.path.insert(0, str(_REPO / "src"))

from pg_agents.guardrails.policy import TOOL_PERMISSION  # noqa: E402, F401 - used once gap 2 is filled
from pg_agents.skills import load_skill  # noqa: E402
from pg_agents.skills.regression import compare_versions  # noqa: E402
from pg_common import authz, tools, world  # noqa: E402, F401 - authz is used once gap 2 is filled
from pg_common.schemas import Principal, ToolError, ToolResult  # noqa: E402

SKILL_DIR = _REPO / ".github" / "skills" / "inspection-evidence-summary"
ENTITY_RE = re.compile(r"\b(EL-\d{2}|B-\d{4}-\d{2}-\d{2}-[ABC]|C-\d{4}-\d{2})\b", re.I)

# ----------------------------------------------------------------------------- gap 1: the trigger list
TRIGGERS: dict[str, Any] = {
    "requires_entity": True,
    # TODO(lab): gap 1 - list the phrases that SHOULD start this skill (at least 5) and the phrases that must NEVER start
    # it (at least 6). Read the description in SKILL.md and the trigger cases in tests/cases.jsonl (T01-T05 fire,
    # N01-N08 must not). Hint: anything about deciding, approving, executing or work orders must veto the skill.
    "use_when_any": ["evidence summary"],
    "do_not_use_when_any": [],
}


def _norm(text: str) -> str:
    t = re.sub(r"[-_/]+", " ", (text or "").lower())
    t = re.sub(r"\bsummari[sz]", "summaris", t)
    return " " + re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", t)).strip() + " "


def should_fire(text: str, triggers: Optional[dict] = None) -> tuple[bool, str]:
    """Rule order: a 'do not use' phrase vetoes; then at least one 'use when' phrase; then a station/batch/part id."""
    trig = triggers or TRIGGERS
    tn = _norm(text)
    veto = [p for p in trig["do_not_use_when_any"] if f" {_norm(p).strip()} " in tn]
    if veto:
        return False, f"vetoed by {veto}"
    pos = [p for p in trig["use_when_any"] if f" {_norm(p).strip()} " in tn]
    if not pos:
        return False, "no trigger phrase"
    if trig.get("requires_entity") and not ENTITY_RE.search(text or ""):
        return False, f"matched {pos} but no station/batch/part id"
    return True, f"matched {pos}"


# ----------------------------------------------------------------------------- gap 2: allowed tools, enforced at runtime
def enforce_allowed_tools(tool: str, allowed_tools: list[str], caller: Optional[Principal],
                          station_id: Optional[str] = None) -> tuple[bool, str]:
    """Allow a tool call only if BOTH hold: the tool is on the skill's allowed_tools list, and the CALLER may use it
    (pg_common.authz, including site scope). SKILL.md text is never consulted: instructions are not authorisation."""
    # TODO(lab): gap 2 - deny when the tool is not in allowed_tools; deny unknown tools (not in TOOL_PERMISSION);
    # then ask pg_common.authz.is_allowed(caller, TOOL_PERMISSION[tool], <site of station_id>) and return its verdict.
    # Return (allowed, reason). Never read SKILL.md or any other text to decide.
    raise NotImplementedError("lab gap 2")


class LabGate:
    """The object a skill's code receives instead of the tools (same interface as pg_agents.skills.runner.ToolGate)."""

    def __init__(self, allowed_tools: list[str], caller: Principal) -> None:
        self.allowed, self.caller = list(allowed_tools), caller
        self.denied: list[str] = []
        self.calls: list[str] = []
        self.tokens = 0

    def call(self, tool: str, **args: Any) -> ToolResult:
        ok, why = enforce_allowed_tools(tool, self.allowed, self.caller, args.get("station_id"))
        if not ok:
            self.denied.append(tool)
            return ToolResult(tool=tool, ok=False, error=ToolError(code="not_authorised", message=why))
        self.calls.append(tool)
        if tool == "ask_knowledge":
            from pg_common.knowledge import get_knowledge_assistant

            a = get_knowledge_assistant().ask(args["question"], self.caller, product_family=args.get("product_family"),
                                              revision=args.get("revision"))
            return ToolResult(tool=tool, ok=True, data=a.model_dump(mode="json"))
        return tools.TOOLS[tool](self.caller, **args)


def run_with_lab_gate(skill_dir: Path, caller: Principal, inputs: dict) -> tuple[dict, LabGate]:
    pkg = load_skill(skill_dir)
    gate = LabGate(pkg.allowed_tools, caller)
    out = pkg.entrypoint()(dict(inputs), gate, pkg.settings, {"version": pkg.version, "principal": caller})
    return out, gate


# ----------------------------------------------------------------------------- versions: the same cases before and after
def planted_regression_meta(pkg) -> dict:
    """A 'performance' change that silently drops the criterion lookup. The gate must stop it."""
    m = copy.deepcopy(pkg.meta)
    m["version"] = "1.1.1"
    m["settings"]["cite_criterion"] = False
    m["changelog"].append({"version": "1.1.1", "date": "2026-12-02", "author": "ml.neha",
                           "summary": "Skip the criterion lookup to save one call"})
    return m


def owner_review(v10, v11, v111, real_gate: dict, bad_gate: dict) -> dict:
    """Owner review in the skill registry (kept in memory here). The author (ml.neha) registers each version; only the
    owner or a quality engineer, never the author, may approve it; a version bump needs a passed regression gate."""
    from pg_agents.skills import SkillRegistry

    p = world.principals()
    reg = SkillRegistry()
    attempts: list[dict] = []

    def attempt(pkg, reviewer: str, gate: Optional[dict]) -> None:
        try:
            reg.approve(pkg.name, pkg.version, p[reviewer], pkg=pkg, gate=gate, require_gate=pkg.version != "1.0.0")
            attempts.append({"version": pkg.version, "reviewer": reviewer, "decision": "approved",
                             "reason": "owner review passed"})
        except PermissionError as e:
            attempts.append({"version": pkg.version, "reviewer": reviewer, "decision": "refused", "reason": str(e)})

    for pkg, tries in ((v10, [("qe.rahul", None)]), (v11, [("ml.neha", real_gate), ("qe.rahul", real_gate)]),
                       (v111, [("qe.rahul", bad_gate)])):
        reg.register(pkg, p["ml.neha"])
        for reviewer, gate in tries:
            attempt(pkg, reviewer, gate)
    versions = [{"version": r["version"], "status": r["status"], "author": r["author"], "reviewed_by": r["reviewed_by"],
                 "fingerprint": r["fingerprint"], "gate_passed": (r["gate"] or {}).get("passed")} for r in reg.table()]
    return {"versions": versions, "attempts": attempts}


def version_comparison(out_dir: Optional[Path] = None) -> dict:
    v10 = load_skill(SKILL_DIR, meta_override=SKILL_DIR / "versions" / "skill.v1.0.0.yaml")
    v11 = load_skill(SKILL_DIR)
    v111 = load_skill(SKILL_DIR, meta_override=planted_regression_meta(v11))
    real = compare_versions(v10, v11)
    bad = compare_versions(v11, v111)
    record = {"skill": v11.name, "owner": v11.owner, "changelog": v11.meta["changelog"],
              "fingerprints": {"1.0.0": v10.fingerprint(), "1.1.0": v11.fingerprint()},
              "change_1_0_0_to_1_1_0": real["gate"], "planted_1_1_0_to_1_1_1": bad["gate"],
              "metrics": {"1.0.0": real["before"]["metrics"], "1.1.0": real["after"]["metrics"]},
              "owner_review": owner_review(v10, v11, v111, real["gate"], bad["gate"])}
    if out_dir is not None:
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "version_record.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
        lines = ["# Regression results (same cases before and after)", "", "| case | 1.0.0 | 1.1.0 | 1.1.1 (planted) |",
                 "|---|---|---|---|"]
        b = {r["id"]: r["passed"] for r in real["before"]["results"]}
        a = {r["id"]: r["passed"] for r in real["after"]["results"]}
        c = {r["id"]: r["passed"] for r in bad["after"]["results"]}
        for k in a:
            lines.append(f"| {k} | {'pass' if b.get(k) else 'FAIL'} | {'pass' if a[k] else 'FAIL'} | {'pass' if c.get(k) else 'FAIL'} |")
        lines += ["", f"Gate 1.0.0 -> 1.1.0: {'PASSED' if real['gate']['passed'] else 'BLOCKED'} - {real['gate']['reasons']}",
                  f"Gate 1.1.0 -> 1.1.1: {'PASSED' if bad['gate']['passed'] else 'BLOCKED'} - {bad['gate']['reasons']}"]
        (out_dir / "regression_results.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return record


def main() -> None:  # pragma: no cover - demo
    import os

    os.environ.setdefault("PG_AUDIT_PATH", ":memory:")
    pkg = load_skill(SKILL_DIR)
    print(f"skill {pkg.name} {pkg.version} (owner {pkg.owner}), allowed tools: {', '.join(pkg.allowed_tools)}\n")
    print("trigger cases:")
    for c in pkg.cases:
        if c["type"] == "trigger":
            fired, why = should_fire(c["text"])
            print(f"  {'FIRE' if fired else 'no  '} {'ok ' if fired == c['expect_fire'] else 'BAD'} {c['text'][:60]:60s} {why}")
    p = world.principal("qe.rahul")
    print("\nruntime enforcement:")
    for tool in ("get_maintenance_log", "execute_work_order", "propose_work_order"):
        print(f"  {tool:22s} -> {enforce_allowed_tools(tool, pkg.allowed_tools, p, 'EL-03')}")
    out = Path(__file__).resolve().parents[1] / "out"
    rec = version_comparison(out)
    for k in ("change_1_0_0_to_1_1_0", "planted_1_1_0_to_1_1_1"):
        g = rec[k]
        print(f"\n{k}: {'PASSED' if g['passed'] else 'BLOCKED'}  regressions={g['diff']['regressions']} fixes={g['diff']['fixes']} "
              f"pass {g['diff']['pass_before']}->{g['diff']['pass_after']} of {g['diff']['total_after']}")
    print("\nowner review (skill registry):")
    for a in rec["owner_review"]["attempts"]:
        print(f"  {a['version']:6s} {a['reviewer']:9s} {a['decision']:8s} {a['reason']}")
    print(f"\nwritten: {out / 'version_record.json'}, {out / 'regression_results.md'}")


if __name__ == "__main__":  # pragma: no cover
    main()
