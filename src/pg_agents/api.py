"""HTTP API for the bounded investigation workflow (container entry point: `uvicorn pg_agents.api:app`).

    GET  /healthz                                  liveness
    GET  /readyz                                   readiness (reference data + checkpoint folder reachable)
    POST /v1/investigations                        start a case as the caller; runs until completed or paused for approval
    GET  /v1/investigations/{case_id}              current report from the checkpoint store
    POST /v1/investigations/{case_id}:approve      approve | reject the stored proposal as the caller (simulated, idempotent)

Identity: `principal_from_request` -> `pg_common.entra.resolve_principal` (Easy Auth headers in Azure; in dev only, the
header `X-PG-Principal: <id>`).
No / unknown identity -> 401. Authorisation stays in `pg_common.authz` (audited) and in the workflow's approval gate.
Engine: PG_WORKFLOW_ENGINE=maf (default, Microsoft Agent Framework graph) | plain.
"""
from __future__ import annotations

import os
import uuid
from typing import Annotated, Literal, Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from pg_common import approvals, authz, world
from pg_common.schemas import InvestigationCase, InvestigationReport, Principal
from pg_common.tracing import current_trace_id, span

from .checkpoints import default_store
from .workflow.runner import finalize, load_state, resume, run_deterministic
from .workflow.steps import Deps

DEV_HEADER = "X-PG-Principal"
app = FastAPI(title="PanelGuard investigation API", version="0.1.0")


def principal_from_request(request: Request) -> Optional[Principal]:
    """IDENTITY HOOK: `pg_common.entra.resolve_principal` (PG_AUTH_MODE). In Azure (easy-auth, the default outside dev)
    the caller comes from the Microsoft Entra ID token that Container Apps built-in authentication validated and passed
    on as X-MS-CLIENT-PRINCIPAL. This service does not validate tokens itself, so it must only be reachable through that
    front door. Dev only (PG_ENV=dev): header `X-PG-Principal: <id>`."""
    from pg_common.entra import resolve_principal

    return resolve_principal(request.headers)


def current_principal(request: Request) -> Principal:
    p = principal_from_request(request)
    if p is None:
        raise HTTPException(status_code=401, detail="no valid caller identity")
    return p


Caller = Annotated[Principal, Depends(current_principal)]


class CaseIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: Optional[str] = Field(None, pattern=r"^[A-Za-z0-9_.-]{1,64}$")
    part_id: str = Field(pattern=r"^C-\d{4}-\d{2}$")
    station_id: str = Field(pattern=r"^EL-\d{2}$")
    batch_id: Optional[str] = Field(None, pattern=r"^B-\d{4}-\d{2}-\d{2}-[ABC]$")
    product_variant: str = Field("mono", pattern=r"^(mono|poly)$")
    question: str = Field("Why was this part stopped, and what should we check?", max_length=500)


class DecisionIn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    decision: Literal["approve", "reject"]
    comment: str = Field("", max_length=1000)


def _engine() -> str:
    return os.environ.get("PG_WORKFLOW_ENGINE", "maf").lower()


def _out(rep: InvestigationReport, response: Response) -> InvestigationReport:
    response.headers["X-Trace-Id"] = current_trace_id() or rep.trace_id or ""
    return rep


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz() -> dict:
    ok = world.ops_db_path().exists()
    if not ok:
        raise HTTPException(status_code=503, detail="reference data not available")
    return {"status": "ready", "engine": _engine()}


@app.post("/v1/investigations", response_model=InvestigationReport)
async def start(body: CaseIn, response: Response, caller: Caller) -> InvestigationReport:
    store = default_store()
    case_id = body.case_id or f"CASE-{uuid.uuid4().hex[:10]}"
    if store.load(case_id) is not None:
        raise HTTPException(status_code=409, detail=f"case '{case_id}' already exists")
    case = InvestigationCase(case_id=case_id, requested_by=caller, **body.model_dump(exclude={"case_id"}))
    with span("api.investigations.start", case_id=case_id, caller=caller.id, engine=_engine()):
        if _engine() == "plain":
            rep = run_deterministic(case, deps=Deps(), store=store)
        else:
            from .workflow.maf_graph import run_graph

            rep = await run_graph(case, deps=Deps(), store=store)
        if rep.status == "stopped_policy" and rep.usage.get("tool_calls", 0) == 0 and rep.denied_actions:
            raise HTTPException(status_code=403, detail=rep.denied_actions[0].reason)
        return _out(rep, response)


@app.get("/v1/investigations/{case_id}", response_model=InvestigationReport)
def get_case(case_id: str, response: Response, caller: Caller) -> InvestigationReport:
    with span("api.investigations.get", case_id=case_id, caller=caller.id):
        try:
            authz.require(caller, "history.read", f"investigation/{case_id}")
        except PermissionError as e:
            raise HTTPException(status_code=403, detail=str(e)) from None
        try:
            return _out(finalize(load_state(case_id, default_store())), response)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"no case '{case_id}'") from None


@app.post("/v1/investigations/{case_id}:approve", response_model=InvestigationReport)
async def decide(case_id: str, body: DecisionIn, response: Response,
                 caller: Caller) -> InvestigationReport:
    store = default_store()
    with span("api.investigations.approve", case_id=case_id, caller=caller.id, decision=body.decision):
        try:
            state = load_state(case_id, store)
        except KeyError:
            raise HTTPException(status_code=404, detail=f"no case '{case_id}'") from None
        if state.report.proposal is None:
            raise HTTPException(status_code=409, detail="this case has no proposal to decide")
        try:   # who may approve is decided by authz (audited); an agent identity can never hold workorder.approve
            authz.require(caller, "workorder.approve", f"workorder/{state.report.proposal.proposal_id}",
                          world.station_site(state.report.proposal.station_id))
        except PermissionError as e:
            raise HTTPException(status_code=403, detail=str(e)) from None
        if state.halted:                         # already decided: return the recorded outcome, never execute again
            return _out(finalize(state), response)
        try:   # issued (recorded + audited) for the authenticated caller; execute_work_order refuses anything else
            approval = approvals.issue_approval(caller, state.report.proposal, body.decision, body.comment)
        except PermissionError as e:
            raise HTTPException(status_code=403, detail=str(e)) from None
        if state.engine == "maf":
            from .workflow.maf_graph import resume_graph

            rep = await resume_graph(case_id, approval, deps=Deps(), store=store)
        else:
            rep = resume(case_id, approval=approval, deps=Deps(), store=store)
        if rep.status == "awaiting_approval":    # refused by the gate (hash, four-eyes, expiry ...)
            raise HTTPException(status_code=403, detail=rep.steps[-1])
        return _out(rep, response)
