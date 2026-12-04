"""Typed workflow state. JSON-serialisable, so it can be checkpointed by our store and carried by MAF messages."""
from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field

from pg_common.schemas import Budget, InspectionResult, InvestigationCase, InvestigationReport

from ..approval import ApprovalRequest


def _counters() -> dict[str, float]:
    return {"steps": 0, "tool_calls": 0, "retries": 0, "elapsed_s": 0.0, "llm_calls": 0, "prompt_tokens": 0,
            "completion_tokens": 0, "crashes": 0, "resumes": 0}


class WorkflowState(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case: InvestigationCase
    report: InvestigationReport
    budget: Budget = Field(default_factory=Budget)
    engine: str = "deterministic"               # deterministic | maf | agent
    principal_id: str = "agent.investigator"    # the identity the workflow acts as (read + propose only)
    next_step: Optional[str] = "load_result"
    completed: list[str] = Field(default_factory=list)
    counters: dict[str, float] = Field(default_factory=_counters)
    result: Optional[InspectionResult] = None
    rules: list[dict] = Field(default_factory=list)            # which deterministic rules fired (rule, action, support)
    flags: dict[str, Any] = Field(default_factory=dict)         # e.g. partial_data
    pending: Optional[ApprovalRequest] = None
    side_effects: dict[str, dict] = Field(default_factory=dict)  # idempotency key (proposal hash) -> {status, result}
    halted: bool = False

    @classmethod
    def new(cls, case: InvestigationCase, budget: Optional[Budget] = None, engine: str = "deterministic") -> WorkflowState:
        return cls(case=case, report=InvestigationReport(case_id=case.case_id, status="failed"), budget=budget or Budget(),
                   engine=engine)
