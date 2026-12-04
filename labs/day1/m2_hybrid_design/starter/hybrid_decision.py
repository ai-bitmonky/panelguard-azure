"""Day 1 - Module 2: hybrid ML + LLM decision for a drawing check, with typed contracts and evidence lineage.

STARTER. The contracts and rules are complete. Fill the three gaps in `decide` marked TODO(lab).
Check your work:  PG_LAB_TARGET=starter pytest labs/day1/m2_hybrid_design -q

The case
  Before a new module variant goes to the line, quality checks its module layout drawing (a scanned PDF page):
  required symbols present (polarity, ground, busbar marker), callout values inside the drawing's limits, and the
  drawing revision equal to the revision that is effective today. Most symbols are standard. Some suppliers add
  symbols we have never seen. Four components produce evidence; deterministic code decides.

    detector  -> DetectedRegion  (where the symbols and callouts are)
    OCR       -> OcrSpan         (the text inside callouts)
    vision LLM-> VlmFinding      (an interpretation of a region; it may only RAISE doubt, never approve)
    rules     -> RuleResult      (deterministic engineering checks over detector + OCR output)

Design rules this code enforces
  1. Deterministic rules decide ACCEPT / REJECT. Nothing else can approve.
  2. Each component must clear ITS OWN validated threshold. Confidences are never multiplied into one number:
     0.95 x 0.95 x 0.95 = 0.86 says nothing about whether the system is right. The decision names the component that failed.
  3. Unknown symbol, unreadable text, low detector confidence or revision mismatch -> REVIEW (an expert looks).
  4. A VLM statement with no cited region is ignored and flagged. A cited VLM concern that contradicts passing rules -> REVIEW.
  5. Every reason carries its lineage: document id + revision + region ids.

Run the demo:  python labs/day1/m2_hybrid_design/solution/hybrid_decision.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field

POLICY_VERSION = "hybrid-policy-1"


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", protected_namespaces=())


# ----------------------------------------------------------------------------- component contracts


class BBox(_Strict):
    """Pixel box on the drawing page: top-left corner, width, height."""
    x: int = Field(ge=0)
    y: int = Field(ge=0)
    w: int = Field(gt=0)
    h: int = Field(gt=0)


class DetectedRegion(_Strict):
    region_id: str
    label: str                                  # "symbol:<name>", "callout:dimension", "title_block", "unknown"
    bbox: BBox
    confidence: float = Field(ge=0.0, le=1.0)   # detector score for this box (validated per class offline)
    detector_version: str


class OcrSpan(_Strict):
    span_id: str
    text: str
    bbox: BBox
    confidence: float = Field(ge=0.0, le=1.0)
    region_id: Optional[str] = None             # the detected region this text was read from
    ocr_version: str = "ocr-unknown"


class VlmFinding(_Strict):
    finding_id: str
    region_ref: Optional[str] = None            # the region the model was asked about
    interpretation: str
    cited_region_ids: list[str] = Field(default_factory=list)
    verdict_hint: Literal["conforms", "nonconforming", "unsure"] = "unsure"
    self_reported_confidence: Optional[float] = Field(default=None, ge=0.0, le=1.0)   # NOT calibrated: never used to accept
    model_version: str


class RuleResult(_Strict):
    rule_id: str
    passed: bool
    inputs: dict[str, Any] = Field(default_factory=dict)
    message: str
    region_ids: list[str] = Field(default_factory=list)


class DocumentRef(_Strict):
    doc_id: str
    revision: str


class ComponentThresholds(_Strict):
    """Per-component gates. In production each value comes from that component's own validation report.
    The defaults below are workshop placeholders, not measured values."""
    detector_min_confidence: float = 0.80
    ocr_min_confidence: float = 0.90


class Reason(_Strict):
    code: str                                   # e.g. "rule_failed", "unknown_symbol", "component_below_threshold"
    component: Literal["detector", "ocr", "vlm", "rules", "document", "policy"]
    message: str
    doc_id: str
    revision: str
    region_ids: list[str] = Field(default_factory=list)


class HybridDecision(_Strict):
    outcome: Literal["ACCEPT", "REJECT", "REVIEW"]
    reasons: list[Reason] = Field(default_factory=list)
    failed_components: list[str] = Field(default_factory=list)
    flags: list[str] = Field(default_factory=list)              # e.g. "vlm_uncited_ignored:F2"
    policy_version: str = POLICY_VERSION

    def codes(self) -> list[str]:
        return [r.code for r in self.reasons]


# ----------------------------------------------------------------------------- deterministic rules

DIM_RE = re.compile(r"^\s*([A-Z][A-Z ]*?)\s+(-?\d+(?:\.\d+)?)\s*MM\s*$", re.IGNORECASE)


def evaluate_rules(regions: list[DetectedRegion], ocr: list[OcrSpan], spec: dict) -> list[RuleResult]:
    """Engineering rules as plain code. `spec` = {"required_symbols": [...], "dimensions": {"NAME": {"min": a, "max": b}}}."""
    results: list[RuleResult] = []
    present = {r.label.split(":", 1)[1]: r.region_id for r in regions if r.label.startswith("symbol:")}
    for sym in spec.get("required_symbols", []):
        ok = sym in present
        results.append(RuleResult(
            rule_id=f"R-SYM-{sym}", passed=ok, inputs={"symbol": sym},
            message=f"required symbol '{sym}' {'present' if ok else 'missing'}",
            region_ids=[present[sym]] if ok else []))
    readings: dict[str, tuple[float, OcrSpan]] = {}
    for span in ocr:
        m = DIM_RE.match(span.text)
        if m:
            readings[m.group(1).strip().upper()] = (float(m.group(2)), span)
    for name, lim in spec.get("dimensions", {}).items():
        key = name.upper()
        if key not in readings:
            results.append(RuleResult(rule_id=f"R-DIM-{key.replace(' ', '_')}", passed=False, inputs={"dimension": key},
                                      message=f"callout '{key}' not found on the drawing"))
            continue
        value, span = readings[key]
        ok = lim["min"] <= value <= lim["max"]
        results.append(RuleResult(
            rule_id=f"R-DIM-{key.replace(' ', '_')}", passed=ok,
            inputs={"dimension": key, "value_mm": value, "min_mm": lim["min"], "max_mm": lim["max"], "span_id": span.span_id},
            message=f"{key} = {value} mm, allowed {lim['min']}..{lim['max']} mm -> {'ok' if ok else 'OUT OF LIMIT'}",
            region_ids=[span.region_id] if span.region_id else []))
    return results


# ----------------------------------------------------------------------------- the decision


def decide(
    regions: list[DetectedRegion],
    ocr: list[OcrSpan],
    vlm: list[VlmFinding],
    rules: list[RuleResult],
    *,
    known_symbols: set[str] | list[str],
    revision: str,
    drawing: DocumentRef,
    thresholds: ComponentThresholds | None = None,
) -> HybridDecision:
    """Combine component outputs into ACCEPT / REJECT / REVIEW. `revision` is the revision effective today."""
    th = thresholds or ComponentThresholds()
    known = set(known_symbols)
    reasons: list[Reason] = []
    failed: list[str] = []
    flags: list[str] = []

    def add(code: str, component: str, message: str, region_ids: list[str] | None = None) -> None:
        reasons.append(Reason(code=code, component=component, message=message, doc_id=drawing.doc_id,
                              revision=drawing.revision, region_ids=sorted(set(region_ids or []))))

    def fail(component: str) -> None:
        if component not in failed:
            failed.append(component)

    # 1. Document: are we checking against the right revision?
    if drawing.revision != revision:
        add("revision_mismatch", "document",
            f"drawing {drawing.doc_id} is revision {drawing.revision}, effective revision is {revision}")
        fail("document")

    # 2. Detector: each box must clear the detector's own gate. Unknown symbols always go to an expert.
    low_det = [r.region_id for r in regions if r.confidence < th.detector_min_confidence]
    if low_det:
        add("component_below_threshold", "detector",
            f"detector confidence below {th.detector_min_confidence} on {len(low_det)} region(s)", low_det)
        fail("detector")
    # TODO(lab): gap 1 - unknown symbols. A region is unknown if its label is "unknown", or it is "symbol:<name>" and
    #   <name> is not in `known`. If any: add("unknown_symbol", "detector", <message>, <their region ids>) and fail("detector").
    raise NotImplementedError("lab gap 1")

    # 3. OCR: unreadable or low-confidence text is not evidence.
    low_ocr = [s for s in ocr if s.confidence < th.ocr_min_confidence or not s.text.strip()]
    if low_ocr:
        add("unreadable_text", "ocr", f"OCR confidence below {th.ocr_min_confidence} on {len(low_ocr)} span(s)",
            [s.region_id or s.span_id for s in low_ocr])
        fail("ocr")

    # 4. VLM: only cited findings count, and they can only add doubt.
    region_ids = {r.region_id for r in regions}
    cited: list[VlmFinding] = []
    # TODO(lab): gap 2 - a finding with no cited_region_ids, or citing a region that does not exist, is IGNORED:
    #   append f"vlm_uncited_ignored:{f.finding_id}" to flags. Otherwise append the finding to `cited`.
    raise NotImplementedError("lab gap 2")

    # 5. Rules decide.
    if not rules:
        add("no_rules_evaluated", "rules", "no deterministic rule was evaluated: cannot accept")
        fail("rules")
    failed_rules = [r for r in rules if not r.passed]
    for r in failed_rules:
        add("rule_failed", "rules", f"{r.rule_id}: {r.message}", r.region_ids)
    for r in rules:
        if r.passed:
            add("rule_passed", "rules", f"{r.rule_id}: {r.message}", r.region_ids)

    concerns = [f for f in cited if f.verdict_hint in ("nonconforming", "unsure")]
    if concerns and not failed_rules:
        for f in concerns:
            add("vlm_rule_conflict", "vlm",
                f"vision model ({f.model_version}) says '{f.verdict_hint}': {f.interpretation} - rules passed; expert decides",
                f.cited_region_ids)
        fail("vlm")
    for f in cited:
        if f.verdict_hint == "conforms" and failed_rules:
            flags.append(f"vlm_disagrees_with_failed_rule:{f.finding_id}")   # rules still win

    # Outcome: input-trust problems -> REVIEW; else failed rule -> REJECT; else VLM doubt -> REVIEW; else ACCEPT.
    # TODO(lab): gap 3 - choose `outcome`. Order matters:
    #   any of "document", "detector", "ocr", "rules" in `failed` -> "REVIEW" (we cannot trust the inputs)
    #   else any failed rule -> "REJECT";  else "vlm" in failed -> "REVIEW";  else "ACCEPT".
    #   Never multiply confidences. Nothing but passing rules may produce ACCEPT.
    raise NotImplementedError("lab gap 3")
    return HybridDecision(outcome=outcome, reasons=reasons, failed_components=failed, flags=flags)


# ----------------------------------------------------------------------------- fixtures


def load_case(path: str | Path) -> dict:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    data["regions"] = [DetectedRegion.model_validate(r) for r in data.get("regions", [])]
    data["ocr"] = [OcrSpan.model_validate(s) for s in data.get("ocr", [])]
    data["vlm"] = [VlmFinding.model_validate(f) for f in data.get("vlm", [])]
    data["drawing"] = DocumentRef.model_validate(data["drawing"])
    return data


def run_case(path: str | Path, thresholds: ComponentThresholds | None = None) -> HybridDecision:
    c = load_case(path)
    rules = evaluate_rules(c["regions"], c["ocr"], c["spec"])
    return decide(c["regions"], c["ocr"], c["vlm"], rules, known_symbols=c["known_symbols"],
                  revision=c["effective_revision"], drawing=c["drawing"], thresholds=thresholds)


def _demo() -> None:
    folder = Path(__file__).resolve().parent.parent / "fixtures"
    print(f"{'case':30s} {'outcome':8s} {'failed components':22s} decisive reasons")
    for p in sorted(folder.glob("*.json")):
        d = run_case(p)
        key = [f"{r.code}{r.region_ids}" for r in d.reasons if r.code != "rule_passed"] or ["all rules passed"]
        print(f"{p.stem:30s} {d.outcome:8s} {','.join(d.failed_components) or '-':22s} {'; '.join(key)}")
        for fl in d.flags:
            print(f"{'':62s} flag {fl}")


if __name__ == "__main__":
    _demo()
