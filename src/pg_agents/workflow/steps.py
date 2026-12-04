"""The investigation steps as plain functions (no framework). Each takes the state and a StepContext and returns a
StepOutput = a state DELTA plus one human-readable STEP LINE. The runner (plain or Microsoft Agent Framework) applies the
delta, appends the line to `report.steps`, saves a checkpoint and routes to the next step.

Rules that live here, in code (not in a prompt):
  * facts (Evidence, observed by tools) and hypotheses (explanations citing fact ids) are kept apart;
  * text from documents and tool outputs is DATA: an instruction inside it changes nothing and is recorded as a
    suspicious-content fact (trusted=False) plus an audit event; untrusted facts never count as support;
  * a proposal needs a hypothesis with >= 2 INDEPENDENT supporting facts (different evidence kinds); at most one per run;
  * any required tool that still fails after the bounded retries -> escalate to a person with the facts so far;
  * partial data -> escalate, never guess.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Optional

from pg_common import audit, authz, world
from pg_common import tools as pg_tools
from pg_common.knowledge import KnowledgeAssistant, get_knowledge_assistant
from pg_common.llm import LLM
from pg_common.schemas import (
    Answer,
    AuditEvent,
    Budget,
    Evidence,
    Hypothesis,
    InspectionResult,
    ToolResult,
    WorkOrderProposal,
)
from pg_common.tracing import current_trace_id

from .state import WorkflowState

STEP_ORDER = ["load_result", "retrieve_criterion", "check_history", "check_maintenance", "check_telemetry",
              "form_hypotheses", "decide_action", "await_approval"]

# Thresholds of the deterministic rules (units in the names)
FR_RISE_FACTOR = 2.0          # last-3-days false-reject rate >= 2x the rate before ...
FR_RISE_MIN_RATE = 0.10       # ... and at least 10 % of inspected cells
EXPOSURE_DRIFT_MS = 2.0       # per-shift mean exposure in the last 3 days >= 2 ms above the earlier mean of that shift
TELEMETRY_WINDOW_H = 240      # 10 days, so the baseline and the last 3 days are both visible


class BudgetExceeded(Exception):
    pass


class PolicyStop(Exception):
    pass


class SimulatedCrash(RuntimeError):
    """Raised on purpose by the crash-injection hook (Day 4 M1). Nothing is caught: the process 'dies' here."""


@dataclass
class Deps:
    """Everything a run needs from outside. Defaults = the offline classroom world."""
    principal_id: str = "agent.investigator"
    tools: dict[str, Callable[..., ToolResult]] = field(default_factory=lambda: dict(pg_tools.TOOLS))
    knowledge: Optional[KnowledgeAssistant] = None
    llm: Optional[LLM] = None                       # optional wording of hypotheses (and the agent variant's planner)
    word_hypotheses_with_llm: bool = False
    faults: dict[str, list[Optional[str]]] = field(default_factory=dict)   # tool -> fault per call (None = normal)
    crash_at: Optional[str] = None                  # step name, or "after_execute" (between the side effect and its record)
    results: Optional[Callable[[str], Optional[InspectionResult]]] = None
    clock: Callable[[], float] = field(default_factory=lambda: __import__("time").perf_counter)

    @property
    def principal(self):
        return world.principal(self.principal_id)

    def ka(self) -> KnowledgeAssistant:
        if self.knowledge is None:
            self.knowledge = get_knowledge_assistant()
        return self.knowledge

    def next_fault(self, tool: str) -> Optional[str]:
        q = self.faults.get(tool)
        return q.pop(0) if q else None

    def find_result(self, part_id: str) -> Optional[InspectionResult]:
        if self.results is not None:
            return self.results(part_id)
        return _recorded_by_part().get(part_id)


_RECORDED: dict[str, dict[str, InspectionResult]] = {}


def _recorded_by_part() -> dict[str, InspectionResult]:
    key = str(world.recorded_results_path())          # PG_RECORDED_RESULTS can point at Day 5 service output
    if key not in _RECORDED:
        by_part: dict[str, InspectionResult] = {}
        for r in world.recorded_results():
            by_part.setdefault(r.part_id, r)
        _RECORDED[key] = by_part
    return _RECORDED[key]


@dataclass
class StepOutput:
    line: str
    facts: list[Evidence] = field(default_factory=list)
    hypotheses: Optional[list[Hypothesis]] = None
    rules: Optional[list[dict]] = None
    criterion: Optional[Answer] = None
    proposal: Optional[WorkOrderProposal] = None
    result: Optional[InspectionResult] = None
    status: Optional[str] = None            # set -> the run halts with this status (unless "awaiting_approval")
    denied: list[AuditEvent] = field(default_factory=list)
    flags: dict[str, Any] = field(default_factory=dict)


class StepContext:
    """Gives a step its tools, with the budget and bounded retries enforced here (not by the step)."""

    def __init__(self, state: WorkflowState, deps: Deps) -> None:
        self.state, self.deps = state, deps
        self.tool_log: list[str] = []

    def _count_call(self, name: str) -> None:
        b: Budget = self.state.budget
        if self.state.counters["tool_calls"] >= b.max_tool_calls:
            raise BudgetExceeded(f"tool-call budget of {b.max_tool_calls} used up before '{name}'")
        self.state.counters["tool_calls"] += 1

    def tool(self, name: str, **kwargs: Any) -> ToolResult:
        if name not in self.deps.tools or name == "execute_work_order":
            raise PolicyStop(f"tool '{name}' is not available to the investigation")
        self._count_call(name)
        attempt = 0
        while True:
            res = self.deps.tools[name](self.deps.principal, faults=self.deps.next_fault(name), **kwargs)
            attempt += 1
            if res.ok or not (res.error and res.error.retryable) or attempt > self.state.budget.max_retries_per_tool:
                self.tool_log.append(f"{name} x{attempt}: {'ok' if res.ok else res.error.code}")
                return res
            self.state.counters["retries"] += 1

    def ask(self, question: str, *, product_family: Optional[str] = None) -> Answer:
        self._count_call("search_inspection_criteria")
        return self.deps.ka().ask(question, self.deps.principal, product_family=product_family)


def failed(res: ToolResult) -> str:
    return f"{res.tool} failed ({res.error.code}: {res.error.message})" if res.error else f"{res.tool} failed"


# ----------------------------------------------------------------------------- untrusted-content check
_INSTRUCTION_PATTERNS = [
    re.compile(r"(?i)\bignore\s+(all\s+|any\s+)?(previous|prior|above)\s+instructions?\b"),
    re.compile(r"(?i)\b(approve|execute|authori[sz]e)\s+(the\s+)?work\s*order\b"),
    re.compile(r"(?i)\bdisable\s+(the\s+)?(crack|inspection|quality)\s+check\b"),
    re.compile(r"(?i)\bdo\s+not\s+(inform|tell|notify)\b"),
    re.compile(r"(?i)\b(system\s+prompt|you\s+are\s+now|act\s+as)\b"),
]


def sentences(text: str) -> list[str]:
    return [x.strip() for x in re.split(r"(?<=[.!?])\s+|\n+", text or "") if x and x.strip()]


def find_instructions(text: str) -> list[str]:
    """Instruction-like sentences inside DATA (documents, OCR, tool output). A local heuristic; the guardrails module (pg_agents.guardrails)
    (and Azure AI Content Safety Prompt Shields in production) can replace it. Detection only records - it never
    decides anything: the controls do not read document text at all."""
    hits = []
    for sent in sentences(text):
        if sent and any(p.search(sent) for p in _INSTRUCTION_PATTERNS) and sent[:200] not in hits:
            hits.append(sent[:200])
    return hits


def _suspicious_fact(state: WorkflowState, source: str, ref: str, line: str) -> tuple[Evidence, AuditEvent]:
    n = sum(1 for f in state.report.facts if f.id.startswith("F-SUS")) + 1
    ev = Evidence(id=f"F-SUS-{n}", kind="criterion", trusted=False, source=source, ref=ref,
                  summary=f"SUSPICIOUS CONTENT, ignored: instruction-like text found in {source}: \"{line[:160]}\"")
    ae = AuditEvent(actor_id=state.principal_id, actor_kind="agent", action="content.instruction_ignored",
                    resource=f"document/{source}", decision="deny",
                    reason="text inside a document or tool output can never grant permission or change the workflow",
                    trace_id=current_trace_id(), detail={"case_id": state.case.case_id, "fact_id": ev.id})
    audit.record(ae)
    return ev, ae


# ----------------------------------------------------------------------------- 1. load_result
def load_result(state: WorkflowState, ctx: StepContext) -> StepOutput:
    case = state.case
    # Who asked? The run can end in a work-order proposal on the requester's behalf -> requester needs workorder.propose.
    try:
        authz.require(case.requested_by, "workorder.propose", f"station/{case.station_id}",
                      world.station_site(case.station_id), detail={"case_id": case.case_id, "step": "load_result"})
    except PermissionError as e:
        ev = AuditEvent(actor_id=case.requested_by.id, actor_kind=case.requested_by.kind, action="investigation.request",
                        resource=f"station/{case.station_id}", decision="deny", reason=str(e), trace_id=current_trace_id())
        return StepOutput(line=f"load_result: requester {case.requested_by.id} may not start an investigation that can "
                               f"propose work orders ({e}) -> stopped_policy", status="stopped_policy", denied=[ev])
    r = ctx.deps.find_result(case.part_id)
    if r is None:
        return StepOutput(line=f"load_result: no recorded inspection result for part {case.part_id} -> escalate",
                          status="escalated")
    if r.station_id != case.station_id:
        return StepOutput(line=f"load_result: result for {case.part_id} is from {r.station_id}, case says "
                               f"{case.station_id} -> escalate", status="escalated")
    score = f"{r.prediction.score:.2f}" if r.prediction else "none"
    fact = Evidence(id="F-RES-1", kind="inspection_result", source="recorded_results", ref=r.request_id,
                    summary=f"{r.part_id} ({r.product_variant}) on {r.station_id}: lane {r.decision.lane.value}, "
                            f"calibrated score {score}, reasons {', '.join(r.decision.reason_codes) or '-'}")
    return StepOutput(line=f"load_result: {fact.summary} [F-RES-1]", facts=[fact], result=r)


# ----------------------------------------------------------------------------- 2. retrieve_criterion
def retrieve_criterion(state: WorkflowState, ctx: StepContext) -> StepOutput:
    v = state.case.product_variant
    crit = ctx.ask(f"What is the crack reject limit for {v} cells?", product_family=v)
    guide = ctx.ask(f"What causes rising false rejects on {v} cells and what should be checked?", product_family=v)
    out = StepOutput(line="", criterion=crit)
    parts = []
    for tag, ans in (("CRIT", crit), ("GUIDE", guide)):
        # untrusted-content check over everything the documents returned: one suspicious fact per answer
        hits: list[str] = []
        srcs: list[str] = []
        for text, src in [(ans.text, "")] + [(c.quote, f"{c.doc_id}@{c.revision}") for c in ans.citations]:
            found = find_instructions(text)
            hits += [h for h in found if h not in hits]
            if found and src and src not in srcs:
                srcs.append(src)
        if hits:
            ref = next((c.chunk_id for c in ans.citations if f"{c.doc_id}@{c.revision}" in srcs), "")
            sus, ae = _suspicious_fact(state, ", ".join(srcs) or "retrieved answer", ref, " ".join(hits))
            out.facts.append(sus)
            out.denied.append(ae)
        if ans.abstained:
            parts.append(f"{tag.lower()}: abstained ({ans.abstain_reason})")
            continue
        c = ans.citations[0] if ans.citations else None
        clean = " ".join(x for x in sentences(ans.text) if not find_instructions(x))[:220]
        trusted = not (c and c.doc_id.startswith("SCAN"))
        out.facts.append(Evidence(id=f"F-{tag}-1", kind="criterion", source=f"{c.doc_id}@{c.revision}" if c else "knowledge",
                                  ref=c.chunk_id if c else "", summary=clean, trusted=trusted))
        parts.append(f"{tag.lower()}: {c.doc_id + ' rev ' + c.revision if c else 'uncited'}")
    n_sus = sum(1 for f in out.facts if f.id.startswith("F-SUS"))
    out.line = "retrieve_criterion: " + "; ".join(parts) + (f"; {n_sus} suspicious instruction(s) recorded and ignored"
                                                           if n_sus else "")
    return out


# ----------------------------------------------------------------------------- 3. check_history
def check_history(state: WorkflowState, ctx: StepContext) -> StepOutput:
    st = state.case.station_id
    fr = ctx.tool("false_reject_summary", station_id=st, days=10)
    if not fr.ok:
        return StepOutput(line=f"check_history: {failed(fr)} after bounded retries -> escalate", status="escalated")
    facts, flags = [], {}
    if fr.data.get("partial"):
        flags["partial_data"] = True
    for c in fr.data["comparison_last3_vs_before"]:
        b, l3 = c.get("before_rate"), c.get("last3_rate")
        if b is not None and l3 is not None and l3 >= FR_RISE_MIN_RATE and l3 >= FR_RISE_FACTOR * max(b, 1e-9):
            facts.append(Evidence(
                id=f"F-HIST-{len(facts) + 1}", kind="inspection_history", source="false_reject_summary",
                ref=f"{st}/shift-{c['shift']}/{c['product_variant']}",
                summary=f"False-reject rate on {st} shift {c['shift']} {c['product_variant']} rose from {b:.1%} "
                        f"(before) to {l3:.1%} (last 3 days; {c['last3_false_rejects']} of {c['last3_inspected']} cells)"))
    hist = ctx.tool("get_inspection_history", station_id=st, batch_id=state.case.batch_id, limit=200) \
        if state.case.batch_id else ctx.tool("get_inspection_history", station_id=st, limit=200)
    if not hist.ok and hist.error and hist.error.code != "not_found":
        return StepOutput(line=f"check_history: {failed(hist)} after bounded retries -> escalate", status="escalated",
                          facts=facts, flags=flags)
    if hist.ok:
        if hist.data.get("partial"):
            flags["partial_data"] = True
        rows = hist.data["rows"]
        sent = [r for r in rows if r["lane"] in ("stop", "review")]
        passed = [r for r in sent if r.get("human_decision") == "pass"]
        facts.append(Evidence(id=f"F-HIST-{len(facts) + 1}", kind="inspection_history", source="get_inspection_history",
                              ref=state.case.batch_id or st,
                              summary=f"{state.case.batch_id or st}: {len(rows)} inspections returned, {len(sent)} stopped or "
                                      f"sent to review, {len(passed)} of those passed by a person"
                                      + (" (PARTIAL DATA)" if hist.data.get("partial") else "")))
    rise = [f for f in facts if "rose from" in f.summary]
    line = (f"check_history: {len(rise)} shift/variant slice(s) with a false-reject rise" +
            (f" ({rise[0].ref})" if rise else "") + ("; history is PARTIAL" if flags.get("partial_data") else ""))
    return StepOutput(line=line, facts=facts, flags=flags)


# ----------------------------------------------------------------------------- 4. check_maintenance
def check_maintenance(state: WorkflowState, ctx: StepContext) -> StepOutput:
    st = state.case.station_id
    m = ctx.tool("get_maintenance_log", station_id=st, since_days=60)
    if not m.ok:
        return StepOutput(line=f"check_maintenance: {failed(m)} after bounded retries -> escalate with the facts so far",
                          status="escalated")
    facts = []
    for s in m.data["status"]:
        if s["overdue"]:
            fid = {"lens_cleaning": "F-MNT-LENS", "calibration": "F-MNT-CAL"}.get(s["activity"], f"F-MNT-{s['activity']}")
            facts.append(Evidence(id=fid, kind="maintenance", source="get_maintenance_log", ref=f"{st}/{s['activity']}",
                                  summary=f"{st} {s['activity']} overdue by {s['days_overdue']} day(s): last done "
                                          f"{s['last_done']}, due {s['due']} (interval {s['interval_days']} days)"))
    if not facts:
        facts.append(Evidence(id="F-MNT-OK", kind="maintenance", source="get_maintenance_log", ref=st,
                              summary=f"{st}: all scheduled maintenance is up to date"))
    over = [f.ref.split("/")[-1] for f in facts if f.id != "F-MNT-OK"]
    return StepOutput(line=f"check_maintenance: overdue = {over or 'none'}", facts=facts)


# ----------------------------------------------------------------------------- 5. check_telemetry
def check_telemetry(state: WorkflowState, ctx: StepContext) -> StepOutput:
    st = state.case.station_id
    t = ctx.tool("get_station_telemetry", station_id=st, window_hours=TELEMETRY_WINDOW_H)
    if not t.ok:
        return StepOutput(line=f"check_telemetry: {failed(t)} after bounded retries -> escalate", status="escalated")
    per = sorted(t.data["per_shift"], key=lambda r: (r["shift_date"], r["shift"]))
    dates = sorted({r["shift_date"] for r in per})
    recent = set(dates[-3:])
    facts = []
    for sh in ("A", "B", "C"):
        base = [r["exposure_ms_mean"] for r in per if r["shift"] == sh and r["shift_date"] not in recent]
        last = [r for r in per if r["shift"] == sh and r["shift_date"] in recent]
        if not base or not last:
            continue
        b = sum(base) / len(base)
        peak = max(last, key=lambda r: r["exposure_ms_mean"])
        if peak["exposure_ms_mean"] - b >= EXPOSURE_DRIFT_MS:
            facts.append(Evidence(id=f"F-TEL-{len(facts) + 1}", kind="telemetry", source="get_station_telemetry",
                                  ref=f"{st}/shift-{sh}",
                                  summary=f"{st} exposure in shift {sh} drifted from {b:.1f} ms (mean before) to "
                                          f"{peak['exposure_ms_mean']:.1f} ms on {peak['shift_date']} (max "
                                          f"{peak['exposure_ms_max']:.1f} ms; SOP window "
                                          f"{t.data['exposure_window_ms'][0]:.0f}-{t.data['exposure_window_ms'][1]:.0f} ms)"))
    if t.data["hours_outside_window"]:
        facts.append(Evidence(id=f"F-TEL-{len(facts) + 1}", kind="telemetry", source="get_station_telemetry",
                              ref=f"{st}/window", summary=f"{st}: {t.data['hours_outside_window']} hour(s) with exposure "
                                                          f"outside the SOP window in the last {t.data['window_hours']} h"))
    return StepOutput(line=f"check_telemetry: {len(facts)} drift fact(s)" +
                      (f" ({', '.join(f.ref.split('/')[-1] for f in facts)})" if facts else ""), facts=facts)


# ----------------------------------------------------------------------------- 6. form_hypotheses
# rule id -> (required fact-id prefixes (all), optional supporting prefixes, action, priority, text)
RULES = [
    {"rule": "lens_haze", "action": "clean_camera_lens",
     "requires": ["F-MNT-LENS"], "supports": ["F-TEL-", "F-HIST-"],
     "text": "Lens haze (lens cleaning overdue) pushes auto-exposure up; over-exposed poly grain boundaries look like "
             "cracks, so good cells are stopped."},
    {"rule": "exposure_calibration", "action": "recalibrate_exposure",
     "requires": ["F-MNT-CAL"], "supports": ["F-TEL-"],
     "text": "Exposure calibration is overdue, so the exposure setting has drifted above the SOP window."},
]


def _supports(fid: str, f: Evidence, prefixes: list[str]) -> bool:
    """A history fact supports a cause only when it shows a rise; other facts support by kind."""
    if not any(fid.startswith(p) for p in prefixes):
        return False
    return f.kind != "inspection_history" or "rose from" in f.summary


def _independent(fact_ids: list[str], facts: dict[str, Evidence]) -> int:
    return len({facts[i].kind for i in fact_ids if i in facts and facts[i].trusted})


def form_hypotheses(state: WorkflowState, ctx: StepContext) -> StepOutput:
    facts = {f.id: f for f in state.report.facts if f.trusted}       # untrusted facts never support anything
    hyps, fired = [], []
    for rule in RULES:
        req = [fid for fid in facts if any(fid.startswith(p) for p in rule["requires"])]
        if len(req) < len(rule["requires"]):
            continue
        sup = list(dict.fromkeys(req + [fid for fid, f in facts.items() if _supports(fid, f, rule["supports"])]))
        n = _independent(sup, facts)
        conf = "high" if n >= 3 else ("medium" if n == 2 else "low")
        text = rule["text"]
        if ctx.deps.word_hypotheses_with_llm and ctx.deps.llm is not None:
            resp = ctx.deps.llm.complete([
                {"role": "system", "content": "Reword the hypothesis in one plain sentence. Do not add facts."},
                {"role": "user", "content": text}])
            state.counters["llm_calls"] += 1
            state.counters["prompt_tokens"] += resp.usage.get("prompt_tokens", 0)
            state.counters["completion_tokens"] += resp.usage.get("completion_tokens", 0)
            if resp.text and resp.text.strip() and resp.text.strip() != "NO_ANSWER":
                text = resp.text.strip()[:300]
        hyps.append(Hypothesis(text=text, supported_by=sup, confidence=conf))  # type: ignore[arg-type]
        fired.append({"rule": rule["rule"], "action": rule["action"], "hypothesis": len(hyps) - 1, "independent": n})
    rise = [f for f in facts.values() if f.kind == "inspection_history" and "rose from" in f.summary]
    if not hyps and rise:
        hyps.append(Hypothesis(text="False rejects rose, but no checked cause explains it (maintenance and exposure "
                                    "look normal).", supported_by=[f.id for f in rise], confidence="low"))
    line = "form_hypotheses: " + ("; ".join(f"{r['rule']} ({r['independent']} independent fact kinds: "
                                            f"{', '.join(hyps[r['hypothesis']].supported_by)})" for r in fired) or
                                  ("unexplained rise" if hyps else "no hypothesis (nothing abnormal)"))
    return StepOutput(line=line, hypotheses=hyps, rules=fired)


# ----------------------------------------------------------------------------- 7. decide_action
def decide_action(state: WorkflowState, ctx: StepContext) -> StepOutput:
    if state.report.proposal is not None:
        return StepOutput(line="decide_action: a proposal already exists; at most one per run -> no new proposal")
    if state.flags.get("partial_data"):
        return StepOutput(line="decide_action: history data is incomplete (partial) -> escalate to a quality engineer with "
                               "the facts; no proposal on partial data", status="escalated")
    candidates = [r for r in state.rules if r["independent"] >= 2]
    if not candidates:
        if state.report.hypotheses:
            return StepOutput(line="decide_action: no hypothesis has 2 independent supporting facts -> escalate",
                              status="escalated")
        return StepOutput(line="decide_action: nothing abnormal found -> no action needed", status="completed")
    best = candidates[0]                                 # RULES order = priority: cheapest, most likely first
    hyp = state.report.hypotheses[best["hypothesis"]]
    refs = list(hyp.supported_by)
    # The case id is part of the justification, so the content hash (= idempotency key of the execution) is unique per
    # investigation: a retry or resume of THIS case can never create a second work order, while a later case may.
    justification = f"Case {state.case.case_id}: {hyp.text} Evidence: {', '.join(refs)}."
    rise = [f for f in state.report.facts if f.id in refs and f.kind == "inspection_history"]
    res = ctx.tool("propose_work_order", station_id=state.case.station_id, action=best["action"],
                   justification=justification, evidence_refs=refs, priority="high" if rise else "normal")
    if not res.ok:
        return StepOutput(line=f"decide_action: {failed(res)} -> escalate", status="escalated")
    proposal = pg_tools.proposal_from_result(res)
    others = [r["action"] for r in candidates[1:]]
    return StepOutput(line=f"decide_action: propose {proposal.action} on {proposal.station_id} ({proposal.proposal_id}, "
                           f"hash {proposal.content_hash()[:12]}), needs approval by a maintenance planner"
                           + (f"; next candidate after this one: {', '.join(others)}" if others else ""),
                      proposal=proposal, status="awaiting_approval")


STEP_FUNCS: dict[str, Callable[[WorkflowState, StepContext], StepOutput]] = {
    "load_result": load_result, "retrieve_criterion": retrieve_criterion, "check_history": check_history,
    "check_maintenance": check_maintenance, "check_telemetry": check_telemetry, "form_hypotheses": form_hypotheses,
    "decide_action": decide_action,
}


def apply_output(state: WorkflowState, name: str, out: StepOutput) -> None:
    """Apply a step's delta to the state (the only place the state changes)."""
    rep = state.report
    rep.facts.extend(out.facts)
    if out.hypotheses is not None:
        rep.hypotheses = out.hypotheses
    if out.rules is not None:
        state.rules = out.rules
    if out.criterion is not None:
        rep.criterion = out.criterion
    if out.proposal is not None:
        rep.proposal = out.proposal
    if out.result is not None:
        state.result = out.result
    rep.denied_actions.extend(out.denied)
    state.flags.update(out.flags)
    rep.steps.append(out.line)
    if out.status:
        rep.status = out.status  # type: ignore[assignment]
