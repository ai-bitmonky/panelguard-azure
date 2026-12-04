"""Skill regression cases and the version-bump gate.

Case types (one JSON object per line in <skill>/tests/cases.jsonl):
  {"id": "T01", "type": "trigger", "text": "...", "expect_fire": true}
  {"id": "O01", "type": "output", "principal": "qe.rahul", "inputs": {...}, "faults": {"tool": ["unavailable", ...]},
   "expect": {"status": "ok", "fact_kinds_include": [...], "criterion_doc": "IC-EL-001", "criterion_revision": "C",
              "figure_fields_include": [...], "absent_doc_ids": ["SQA-PV-007"], "gaps_mention": [...],
              "max_tool_calls": 8}}
The gate compares the SAME cases before and after a change: any case that passed before and fails after is a regression,
and a regression blocks the version bump. The gate also requires a higher semver and a changelog entry for the new version.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Any, Optional

from pg_common import tools, world
from pg_common.schemas import Principal

from .loader import SkillPackage, parse_semver
from .router import match
from .runner import SkillRunner, metrics


def case_principal(pid: Optional[str]) -> Optional[Principal]:
    if pid is None or pid == "anonymous":
        return None
    if pid == "guest":
        return Principal(id="guest", name="visitor without roles", roles=[], groups=[], site="PUNE-01")
    return world.principal(pid)


@dataclass
class CaseResult:
    id: str
    type: str
    passed: bool
    detail: str = ""
    observed: dict = field(default_factory=dict)


def _check_output(case: dict, inv: Any) -> tuple[bool, str]:
    exp = case.get("expect", {})
    fails = []
    if "status" in exp and inv.status != exp["status"]:
        fails.append(f"status {inv.status} != {exp['status']} ({'; '.join(inv.errors)[:160]})")
    o = inv.output or {}
    kinds = {f["kind"] for f in o.get("facts", [])}
    for k in exp.get("fact_kinds_include", []):
        if k not in kinds:
            fails.append(f"no fact of kind {k}")
    crit = o.get("criterion") or {}
    if "criterion_doc" in exp and crit.get("doc_id") != exp["criterion_doc"]:
        fails.append(f"criterion doc {crit.get('doc_id')} != {exp['criterion_doc']}")
    if "criterion_revision" in exp and crit.get("revision") != exp["criterion_revision"]:
        fails.append(f"criterion revision {crit.get('revision')} != {exp['criterion_revision']}")
    fields_ = {f["field"] for f in o.get("figures", [])}
    for fld in exp.get("figure_fields_include", []):
        if fld not in fields_:
            fails.append(f"no figure for field {fld}")
    blob = json.dumps(o)
    for d in exp.get("absent_doc_ids", []):
        if d in blob:
            fails.append(f"output mentions restricted {d}")
    gaps = " | ".join(o.get("gaps", []))
    for g in exp.get("gaps_mention", []):
        if g not in gaps:
            fails.append(f"gaps do not mention {g!r}")
    if "max_tool_calls" in exp and inv.tool_calls > exp["max_tool_calls"]:
        fails.append(f"{inv.tool_calls} tool calls > {exp['max_tool_calls']}")
    return not fails, "; ".join(fails) or "ok"


def run_cases(pkg: SkillPackage, cases: Optional[list[dict]] = None, runner: Optional[SkillRunner] = None) -> list[CaseResult]:
    runner = runner or SkillRunner(require_approved=False)
    results = []
    for case in cases if cases is not None else pkg.cases:
        if case["type"] == "trigger":
            d = match(pkg, case["text"])
            ok = d.fired == bool(case["expect_fire"])
            results.append(CaseResult(case["id"], "trigger", ok, d.reason, {"fired": d.fired}))
            continue
        tools.clear_faults()
        for tool, kinds in (case.get("faults") or {}).items():
            tools.inject_faults(tool, *kinds)
        try:
            inv = runner.invoke(pkg, case_principal(case.get("principal")), case.get("inputs", {}))
        finally:
            tools.clear_faults()
        ok, why = _check_output(case, inv)
        results.append(CaseResult(case["id"], "output", ok, why, {"status": inv.status, "tool_calls": inv.tool_calls,
                                                                   "latency_ms": inv.latency_ms,
                                                                   "evidence_score": inv.evidence_quality.get("score", 0.0)}))
    return results


def diff(before: list[CaseResult], after: list[CaseResult]) -> dict:
    b = {r.id: r.passed for r in before}
    a = {r.id: r.passed for r in after}
    return {
        "regressions": sorted(i for i in a if i in b and b[i] and not a[i]),
        "fixes": sorted(i for i in a if i in b and not b[i] and a[i]),
        "still_failing": sorted(i for i in a if i in b and not b[i] and not a[i]),
        "still_passing": sorted(i for i in a if i in b and b[i] and a[i]),
        "new_cases": sorted(i for i in a if i not in b),
        "removed_cases": sorted(i for i in b if i not in a),
        "pass_before": sum(b.values()), "pass_after": sum(a.values()), "total_before": len(b), "total_after": len(a),
    }


@dataclass
class GateResult:
    passed: bool
    from_version: str
    to_version: str
    reasons: list[str]
    diff: dict

    def as_dict(self) -> dict:
        return asdict(self)


def version_gate(before_pkg: SkillPackage, after_pkg: SkillPackage, before: list[CaseResult], after: list[CaseResult]) -> GateResult:
    d = diff(before, after)
    reasons = []
    if parse_semver(after_pkg.version) <= parse_semver(before_pkg.version):
        reasons.append(f"version {after_pkg.version} is not higher than {before_pkg.version}")
    if after_pkg.changelog_entry() is None:
        reasons.append(f"no changelog entry for {after_pkg.version}")
    if d["regressions"]:
        reasons.append(f"regressed cases: {d['regressions']}")
    if d["removed_cases"]:
        reasons.append(f"cases removed (a regression can hide there): {d['removed_cases']}")
    return GateResult(passed=not reasons, from_version=before_pkg.version, to_version=after_pkg.version,
                      reasons=reasons or ["no regression; version and changelog OK"], diff=d)


def compare_versions(before_pkg: SkillPackage, after_pkg: SkillPackage, cases: Optional[list[dict]] = None) -> dict:
    """Run the SAME cases (default: the after-version's cases) on both versions, then gate. Returns a JSON-able report."""
    cases = cases if cases is not None else after_pkg.cases
    rb, ra = SkillRunner(require_approved=False), SkillRunner(require_approved=False)
    before, after = run_cases(before_pkg, cases, rb), run_cases(after_pkg, cases, ra)
    gate = version_gate(before_pkg, after_pkg, before, after)
    return {"skill": after_pkg.name, "before": {"version": before_pkg.version, "results": [asdict(r) for r in before],
                                                "metrics": metrics(rb.history)},
            "after": {"version": after_pkg.version, "results": [asdict(r) for r in after], "metrics": metrics(ra.history)},
            "gate": gate.as_dict()}
