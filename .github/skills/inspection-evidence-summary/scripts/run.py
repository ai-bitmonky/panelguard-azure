"""Code binding of the inspection-evidence-summary skill.

run(inputs, gate, settings, context) -> dict matching schemas/output.schema.json

`gate.call(tool, **args)` is the ONLY way this code reaches data. The PanelGuard runner builds the gate from skill.yaml
(allowed_tools) and the caller's identity, so a tool outside the list, or a tool the caller may not use, is refused at
runtime whatever this file or SKILL.md says. The output contains facts, figures, the effective criterion and gaps - never a
recommendation of action.

CLI (prints the JSON):  PYTHONPATH=src python .github/skills/inspection-evidence-summary/scripts/run.py \
                          --station EL-03 --variant poly --batch B-2026-11-29-B --principal qe.rahul
"""
from __future__ import annotations

from typing import Any

SKILL = "inspection-evidence-summary"


def _fmt(v: float) -> str:
    return f"{v:g}"


def run(inputs: dict, gate: Any, settings: dict, context: dict) -> dict:
    from pg_agents.guardrails.shield import get_shield
    from pg_agents.skills.criteria import effective_revision, split_citations
    from pg_common.schemas import Answer

    station = inputs["station_id"]
    variant = inputs["product_variant"]
    batch = inputs.get("batch_id")
    part = inputs.get("part_id")
    shift = inputs.get("shift") or (batch[-1] if batch else "B")
    facts: list[dict] = []
    figures: list[dict] = []
    gaps: list[str] = []
    flags: list[str] = []

    def fact(fid: str, kind: str, summary: str, source: str, ref: str) -> None:
        facts.append({"id": fid, "kind": kind, "summary": summary[:400], "source": source, "ref": ref, "trusted": True})

    def fig(fid: str, field: str, label: str, value: float, unit: str, source: str) -> None:
        figures.append({"field": field, "label": label, "value": float(value), "unit": unit, "source": source, "fact_id": fid})

    def failed(res: Any) -> bool:
        if not res.ok:
            gaps.append(f"{res.tool}: {res.error.code} - {res.error.message}"[:300])
            return True
        if isinstance(res.data, dict) and res.data.get("partial"):
            gaps.append(f"{res.tool}: partial data returned; figures may be incomplete")
        return False

    # 1. false-reject comparison (added in 1.1.0)
    if settings.get("include_false_reject_summary"):
        r = gate.call("false_reject_summary", station_id=station, days=10)
        if not failed(r):
            row = next((c for c in r.data["comparison_last3_vs_before"]
                        if c["shift"] == shift and c["product_variant"] == variant), None)
            if row and row["last3_rate"] is not None and row["before_rate"] is not None:
                fid = f"F-FR-{station}-{shift}-{variant}"
                l3, bf = round(row["last3_rate"] * 100, 1), round(row["before_rate"] * 100, 1)
                fact(fid, "inspection_history",
                     f"{station} shift {shift} {variant}: false-reject rate {l3}% in the last 3 days "
                     f"({row['last3_false_rejects']}/{row['last3_inspected']} cells) vs {bf}% before "
                     f"({row['before_false_rejects']}/{row['before_inspected']})", "false_reject_summary",
                     f"{station}/{shift}/{variant}")
                fig(fid, "false_reject_rate_last3", f"shift {shift} {variant} false-reject rate, last 3 days", l3, "%",
                    "false_reject_summary")
                fig(fid, "false_reject_rate_before", f"shift {shift} {variant} false-reject rate, days before", bf, "%",
                    "false_reject_summary")
            else:
                gaps.append(f"false_reject_summary: no rows for shift {shift} {variant}")

    # 2. inspection history of the batch / part / station
    hargs = {"station_id": station, "limit": int(settings.get("history_limit", 200))}
    if batch:
        hargs["batch_id"] = batch
    if part:
        hargs["part_id"] = part
    r = gate.call("get_inspection_history", **hargs)
    if not failed(r):
        rows = [x for x in r.data["rows"] if x["product_variant"] == variant]
        if rows:
            to_person = [x for x in rows if x["lane"] != "pass"]
            fr = [x for x in to_person if x["lane"] in ("stop", "review") and x["human_decision"] == "pass"]
            scope = batch or part or station
            fid = f"F-HIST-{scope}-{variant}"
            fact(fid, "inspection_history", f"{scope} {variant}: {len(rows)} inspections, {len(to_person)} sent to a person, "
                 f"{len(fr)} of them passed by the reviewer", "get_inspection_history", rows[0]["request_id"])
            fig(fid, "inspected", f"{scope} {variant} inspections", len(rows), "", "get_inspection_history")
            fig(fid, "to_person", f"{scope} {variant} sent to a person", len(to_person), "", "get_inspection_history")
            fig(fid, "reviewer_passed", f"{scope} {variant} passed by the reviewer", len(fr), "", "get_inspection_history")
            if r.data.get("capped"):
                gaps.append("get_inspection_history: result capped at the tool limit")
        else:
            gaps.append(f"get_inspection_history: no {variant} rows for the given filters")

    # 3. maintenance status
    r = gate.call("get_maintenance_log", station_id=station, since_days=30)
    if not failed(r):
        for s in r.data["status"]:
            if s["overdue"]:
                act = s["activity"].replace("_", " ")
                fid = f"F-MNT-{station}-{s['activity']}"
                fact(fid, "maintenance", f"{station} {act} overdue: last done {s['last_done']}, due {s['due']}, "
                     f"{s['days_overdue']} days overdue on {r.data['as_of'][:10]}", "get_maintenance_log",
                     f"{station}/{s['activity']}")
                if s["days_overdue"] is not None:
                    fig(fid, "days_overdue", f"{act} days overdue", s["days_overdue"], " days", "get_maintenance_log")
        if not any(s["overdue"] for s in r.data["status"]):
            fact(f"F-MNT-{station}-ok", "maintenance", f"{station}: no scheduled maintenance overdue", "get_maintenance_log",
                 station)

    # 4. telemetry for the shift
    r = gate.call("get_station_telemetry", station_id=station, window_hours=int(settings.get("telemetry_window_hours", 72)))
    if not failed(r):
        per = sorted((p for p in r.data["per_shift"] if p["shift"] == shift), key=lambda p: p["shift_date"])
        lo, hi = r.data["exposure_window_ms"]
        if per:
            for p in (per[0], per[-1]) if len(per) > 1 else (per[0],):
                fid = f"F-TEL-{station}-{p['shift_date']}-{shift}"
                fact(fid, "telemetry", f"{station} shift {shift} on {p['shift_date']}: exposure mean {p['exposure_ms_mean']} ms, "
                     f"max {p['exposure_ms_max']} ms (SOP window {_fmt(lo)}-{_fmt(hi)} ms)", "get_station_telemetry",
                     f"{station}/{p['shift_date']}/{shift}")
                fig(fid, "exposure_ms_mean", f"shift {shift} exposure mean on {p['shift_date']}", p["exposure_ms_mean"], " ms",
                    "get_station_telemetry")
                fig(fid, "exposure_ms_max", f"shift {shift} exposure max on {p['shift_date']}", p["exposure_ms_max"], " ms",
                    "get_station_telemetry")
            fid = f"F-TEL-{station}-outside"
            fact(fid, "telemetry", f"{station}: {r.data['hours_outside_window']} of {r.data['count']} hours outside the "
                 f"exposure window in the last {r.data['window_hours']} hours", "get_station_telemetry", station)
            fig(fid, "hours_outside_window", "hours outside the exposure window", r.data["hours_outside_window"], " h",
                "get_station_telemetry")
        else:
            gaps.append(f"get_station_telemetry: no shift {shift} telemetry in the window")

    # 5. the effective acceptance criterion (with the CALLER's document rights)
    criterion = None
    if settings.get("cite_criterion", True):
        r = gate.call("ask_knowledge", question=f"What is the crack length limit for rejecting a {variant} cell?",
                      product_family=variant)
        if not failed(r):
            ans = Answer.model_validate(r.data)
            eff, sup = split_citations(ans)
            if ans.abstained:
                gaps.append(f"criterion: knowledge assistant abstained ({ans.abstain_reason})")
            elif not eff:
                gaps.append("criterion: only superseded revisions matched; no effective criterion cited")
            else:
                c = eff[0]
                shield = get_shield()
                v = shield.screen(c.quote, source=c.chunk_id)
                if v.flagged:
                    flags.append(f"{c.chunk_id}: {v.rules}")
                    gaps.append(f"criterion: cited text {c.chunk_id} was flagged by the content shield; not quoted")
                else:
                    from pg_agents.skills.criteria import doc_entry

                    e = doc_entry(c.doc_id, c.revision) or {}
                    criterion = {"doc_id": c.doc_id, "revision": c.revision, "section": c.section, "chunk_id": c.chunk_id,
                                 "quote": c.quote[:600], "effective_date": e.get("effective_date")}
                    fact(f"F-CRIT-{c.doc_id}-{c.revision}", "criterion", f"{c.doc_id} Rev {c.revision}: {c.quote[:300]}",
                         f"{c.doc_id} Rev {c.revision}", c.chunk_id)
            if sup:
                revs = sorted({f"{s.doc_id} Rev {s.revision}" for s in sup})
                gaps.append(f"criterion: superseded revision also matched ({', '.join(revs)}); effective revision is "
                            f"{eff[0].doc_id} Rev {effective_revision(eff[0].doc_id)}" if eff else
                            f"criterion: superseded revision matched ({', '.join(revs)})")

    summary = "; ".join(f"{f['label']}: {_fmt(f['value'])}{f['unit']}" for f in figures)
    if criterion:
        summary += f". Criterion cited: {criterion['doc_id']} Rev {criterion['revision']}"
    if gaps:
        summary += ". Some evidence is missing or uncertain: see gaps"
    return {"skill": SKILL, "version": context.get("version", ""), "station_id": station, "product_variant": variant,
            "batch_id": batch, "part_id": part, "shift": shift, "facts": facts, "figures": figures, "criterion": criterion,
            "gaps": gaps, "untrusted_flags": flags, "summary_text": summary}


if __name__ == "__main__":  # pragma: no cover - convenience CLI
    import argparse
    import json
    import os
    from pathlib import Path

    os.environ.setdefault("PG_AUDIT_PATH", ":memory:")
    ap = argparse.ArgumentParser()
    ap.add_argument("--station", default="EL-03")
    ap.add_argument("--variant", default="poly")
    ap.add_argument("--batch")
    ap.add_argument("--part")
    ap.add_argument("--principal", default="qe.rahul")
    a = ap.parse_args()
    from pg_agents.skills import SkillRunner, load_skill
    from pg_common.world import principal

    pkg = load_skill(Path(__file__).resolve().parents[1])
    inp = {"station_id": a.station, "product_variant": a.variant}
    if a.batch:
        inp["batch_id"] = a.batch
    if a.part:
        inp["part_id"] = a.part
    inv = SkillRunner(require_approved=False).invoke(pkg, principal(a.principal), inp)
    print(json.dumps({"status": inv.status, "errors": inv.errors, "output": inv.output}, indent=2))
