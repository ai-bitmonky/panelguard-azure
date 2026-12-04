"""PanelGuard shared contracts (pydantic v2). THE single source of truth for every service, lab and test.

Rules for everyone who builds on this file:
  * Do not rename or remove a field. Add optional fields only, and document the addition.
  * Every service boundary (HTTP, MQTT, MCP tool, agent message) carries one of these models, never a loose dict.
  * Unknown, missing or broken input never becomes PASS. The safe default lane is NO_VERDICT -> a person looks.
"""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=False, protected_namespaces=())


# ----------------------------------------------------------------------------- roles & audit
class Role(str, Enum):
    OPERATOR = "operator"                      # runs the station, clears the review queue
    QUALITY_ENGINEER = "quality_engineer"      # owns criteria, labels, release sign-off
    ML_ENGINEER = "ml_engineer"                # trains, evaluates, proposes releases
    MAINTENANCE_PLANNER = "maintenance_planner"  # approves work orders
    AUDITOR = "auditor"                        # read-only on everything, incl. audit trail
    ADMIN = "admin"
    SERVICE = "service"                        # workload / managed identity
    AGENT = "agent"                            # an AI agent acting with its own scoped identity


class Principal(Strict):
    """Who is asking. In Azure this is built from the validated Entra ID token (oid, app roles, groups)."""
    id: str
    name: str = ""
    roles: list[Role] = Field(default_factory=list)
    groups: list[str] = Field(default_factory=list)      # Entra group ids/names, used for document-level security trimming
    site: Optional[str] = None                           # resource scope, e.g. "PUNE-01"
    kind: Literal["user", "service", "agent"] = "user"


class AuditEvent(Strict):
    ts: datetime = Field(default_factory=utcnow)
    actor_id: str
    actor_kind: Literal["user", "service", "agent"] = "user"
    action: str                                # e.g. "inspection.decide", "model.activate", "tool.get_inspection_history"
    resource: str                              # e.g. "station/EL-03", "model/panelguard-clf/7"
    decision: Literal["allow", "deny", "n/a"] = "n/a"
    reason: str = ""
    trace_id: Optional[str] = None
    detail: dict[str, Any] = Field(default_factory=dict)


# ----------------------------------------------------------------------------- inspection (computer vision)
class Lane(str, Enum):
    PASS = "pass"              # machine decided alone: good
    STOP = "stop"              # machine decided alone: defect
    REVIEW = "review"          # machine is not sure enough: a person decides
    NO_VERDICT = "no_verdict"  # unusable photo / model fault / invalid input: a person decides, never PASS


class Camera(Strict):
    exposure_ms: Optional[float] = None
    gain_db: Optional[float] = None
    width: Optional[int] = None
    height: Optional[int] = None


class InspectionRequest(Strict):
    request_id: str
    site: str = "PUNE-01"
    line: str = "L2"
    station_id: str = "EL-03"
    part_id: str                               # the cell / panel serial
    module_id: Optional[str] = None            # parent assembly: used for leakage-free splits
    batch_id: Optional[str] = None
    product_variant: str = "mono"              # e.g. mono | poly ; thresholds are per variant
    captured_at: datetime = Field(default_factory=utcnow)
    image_b64: Optional[str] = None            # PNG/JPEG bytes, base64 (edge path)
    image_uri: Optional[str] = None            # or a blob URI (cloud path); exactly one of the two must be set
    image_sha256: Optional[str] = None
    attempt: int = 1                           # 1 = first photo, 2 = reshoot ...
    camera: Camera = Field(default_factory=Camera)
    recipe_id: Optional[str] = None


class QualityProblem(str, Enum):
    CORRUPT = "corrupt"
    WRONG_SIZE = "wrong_size"
    TOO_DARK = "too_dark"
    BLANK = "blank"
    LOW_CONTRAST = "low_contrast"
    BLURRED = "blurred"
    OVEREXPOSED = "overexposed"


class QualityCheck(Strict):
    ok: bool
    problems: list[QualityProblem] = Field(default_factory=list)
    stats: dict[str, float] = Field(default_factory=dict)     # mean, std, contrast, sharpness


class Prediction(Strict):
    model_name: str
    model_version: str
    score: float = Field(ge=0.0, le=1.0)       # CALIBRATED probability that the part is defective
    raw_score: Optional[float] = None
    class_scores: dict[str, float] = Field(default_factory=dict)   # optional defect-type scores
    heatmap_uri: Optional[str] = None


class Thresholds(Strict):
    """Two gates per product variant. score < low -> PASS ; score >= high -> STOP ; between -> REVIEW."""
    low: float
    high: float
    variant: str = "*"


class Decision(Strict):
    lane: Lane
    reason_codes: list[str] = Field(default_factory=list)      # e.g. ["score_below_low"], ["quality:too_dark", "max_attempts"]
    thresholds: Optional[Thresholds] = None
    policy_version: str = "policy-1"


class InspectionResult(Strict):
    request_id: str
    part_id: str
    station_id: str
    product_variant: str
    decision: Decision
    quality: QualityCheck
    prediction: Optional[Prediction] = None    # None when the lane is NO_VERDICT
    timings_ms: dict[str, float] = Field(default_factory=dict)   # decode, quality, preprocess, inference, policy, total
    trace_id: Optional[str] = None
    created_at: datetime = Field(default_factory=utcnow)


class ReviewTask(Strict):
    task_id: str
    request_id: str
    part_id: str
    station_id: str
    lane_reason: str
    score: Optional[float] = None
    status: Literal["open", "done"] = "open"
    human_decision: Optional[Literal["pass", "stop"]] = None
    defect_type: Optional[str] = None
    reviewer_id: Optional[str] = None
    opened_at: datetime = Field(default_factory=utcnow)
    decided_at: Optional[datetime] = None
    seconds_spent: Optional[float] = None


# ----------------------------------------------------------------------------- data & model lifecycle
class ManifestRow(Strict):
    part_id: str
    image_path: str
    sha256: str
    label: Optional[int] = None                # 1 defect, 0 good, None = unlabelled
    label_confidence: Optional[float] = None   # expert certainty, when the source provides it
    product_variant: str = "mono"
    module_id: Optional[str] = None            # the GROUP used for splitting
    batch_id: Optional[str] = None
    captured_at: Optional[datetime] = None
    split: Optional[Literal["train", "val", "test"]] = None
    flags: list[str] = Field(default_factory=list)   # e.g. ["near_duplicate_of:<part_id>", "label_disputed"]


class DatasetManifest(Strict):
    name: str
    version: str
    created_at: datetime = Field(default_factory=utcnow)
    split_policy: str = "group:module_id"
    parent_version: Optional[str] = None
    notes: str = ""
    rows: list[ManifestRow] = Field(default_factory=list)

    def class_counts(self) -> dict[str, dict[str, int]]:
        out: dict[str, dict[str, int]] = {}
        for r in self.rows:
            s = out.setdefault(r.split or "unassigned", {"good": 0, "defect": 0, "unlabelled": 0})
            s["unlabelled" if r.label is None else ("defect" if r.label == 1 else "good")] += 1
        return out


class ModelStage(str, Enum):
    CANDIDATE = "candidate"
    SHADOW = "shadow"          # scores live traffic, decisions are logged but NOT acted on
    CANARY = "canary"          # acts on one line / a small share
    PRODUCTION = "production"
    ARCHIVED = "archived"
    REJECTED = "rejected"


class ModelRecord(Strict):
    name: str = "panelguard-clf"
    version: str
    stage: ModelStage = ModelStage.CANDIDATE
    dataset_version: str
    code_sha: str = "unknown"
    onnx_sha256: Optional[str] = None
    input_size: int = 224
    preprocessing: dict[str, Any] = Field(default_factory=dict)       # mean, std, resize, channels
    calibration: dict[str, Any] = Field(default_factory=dict)        # method + params
    thresholds: list[Thresholds] = Field(default_factory=list)       # per variant
    metrics: dict[str, Any] = Field(default_factory=dict)            # overall + per slice, with intervals
    approved_by: Optional[str] = None
    approved_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utcnow)


class GateCheck(Strict):
    name: str
    passed: bool
    value: Optional[float] = None
    limit: Optional[float] = None
    detail: str = ""


class ReleaseGateReport(Strict):
    model_version: str
    baseline_version: Optional[str] = None
    passed: bool
    checks: list[GateCheck] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=utcnow)


# ----------------------------------------------------------------------------- knowledge (RAG)
class DocChunk(Strict):
    chunk_id: str
    doc_id: str                                # e.g. "IC-EL-001"
    title: str
    product_family: str = "*"                  # "mono" | "poly" | "*"
    revision: str                              # "A", "B", "C"
    effective_date: Optional[str] = None       # ISO date
    superseded: bool = False
    section_path: list[str] = Field(default_factory=list)   # ["4 Acceptance criteria", "4.2 Cracks"]
    page: Optional[int] = None
    kind: Literal["text", "table_row", "table", "figure_caption", "ocr"] = "text"
    text: str
    parent_id: Optional[str] = None            # parent-child chunking: the section this chunk belongs to
    acl_groups: list[str] = Field(default_factory=lambda: ["all-employees"])   # who may retrieve it
    source_path: str = ""


class RetrievalHit(Strict):
    chunk: DocChunk
    score: float
    retriever: str                             # "bm25" | "dense" | "hybrid" | "rerank"
    rank: int


class Citation(Strict):
    doc_id: str
    revision: str
    section: str = ""
    chunk_id: str
    quote: str = ""                            # the exact supporting words taken from the chunk


class Answer(Strict):
    question: str
    text: str
    citations: list[Citation] = Field(default_factory=list)
    abstained: bool = False                    # True = "I cannot answer from the approved documents"
    abstain_reason: Optional[Literal["no_evidence", "conflicting_revisions", "not_authorised", "out_of_scope"]] = None
    conflicts: list[str] = Field(default_factory=list)
    used_filters: dict[str, Any] = Field(default_factory=dict)
    trace_id: Optional[str] = None
    usage: dict[str, float] = Field(default_factory=dict)     # prompt_tokens, completion_tokens, latency_ms, cost_usd


# ----------------------------------------------------------------------------- tools, agents, approvals
class ToolError(Strict):
    code: Literal["invalid_input", "not_authorised", "not_found", "timeout", "unavailable", "malformed_output", "budget_exceeded"]
    message: str
    retryable: bool = False


class ToolResult(Strict):
    tool: str
    ok: bool
    data: Any = None
    error: Optional[ToolError] = None
    latency_ms: float = 0.0
    trace_id: Optional[str] = None


class Evidence(Strict):
    """A FACT the workflow observed, with where it came from. Hypotheses are kept separately."""
    id: str
    kind: Literal["inspection_result", "criterion", "inspection_history", "maintenance", "telemetry"]
    summary: str
    source: str                                # tool name or document citation
    ref: str = ""                              # record id / chunk id
    trusted: bool = True                       # content of documents and tool outputs is DATA: it can never grant permission


class Hypothesis(Strict):
    text: str
    supported_by: list[str] = Field(default_factory=list)    # Evidence ids
    confidence: Literal["low", "medium", "high"] = "low"


class WorkOrderProposal(Strict):
    proposal_id: str
    station_id: str
    action: str                                # e.g. "clean_camera_lens", "recalibrate_exposure", "inspect_stringer"
    justification: str
    evidence_refs: list[str] = Field(default_factory=list)
    priority: Literal["low", "normal", "high"] = "normal"
    requires_approval: bool = True
    created_by: str = "investigation-agent"

    def content_hash(self) -> str:
        """An approval is bound to THIS hash: change any parameter and the approval no longer matches."""
        body = self.model_dump(mode="json", exclude={"proposal_id"})
        return hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()


class Approval(Strict):
    proposal_id: str
    proposal_hash: str
    approver_id: str
    approver_roles: list[Role]
    decision: Literal["approve", "reject"]
    at: datetime = Field(default_factory=utcnow)
    comment: str = ""


class Budget(Strict):
    max_steps: int = 12
    max_tool_calls: int = 8
    max_seconds: float = 60.0
    max_retries_per_tool: int = 2


class InvestigationCase(Strict):
    case_id: str
    part_id: str
    station_id: str
    batch_id: Optional[str] = None
    product_variant: str = "mono"
    question: str = "Why was this part stopped, and what should we check?"
    requested_by: Principal


class InvestigationReport(Strict):
    case_id: str
    status: Literal["completed", "escalated", "stopped_budget", "stopped_policy", "awaiting_approval", "failed"]
    facts: list[Evidence] = Field(default_factory=list)
    hypotheses: list[Hypothesis] = Field(default_factory=list)
    criterion: Optional[Answer] = None
    proposal: Optional[WorkOrderProposal] = None
    approval: Optional[Approval] = None
    denied_actions: list[AuditEvent] = Field(default_factory=list)
    steps: list[str] = Field(default_factory=list)            # the decision / state-transition trace
    usage: dict[str, float] = Field(default_factory=dict)
    trace_id: Optional[str] = None


class AgentMessage(Strict):
    """Typed agent-to-agent message (Day 4). Mirrors the A2A ideas: task, correlation, deadline, bounded context."""
    message_id: str
    correlation_id: str
    sender: str
    recipient: str
    kind: Literal["task", "result", "error", "cancel"]
    task: Optional[str] = None
    payload: dict[str, Any] = Field(default_factory=dict)
    deadline_s: Optional[float] = None
    context_refs: list[str] = Field(default_factory=list)     # share references, not whole transcripts
    created_at: datetime = Field(default_factory=utcnow)
