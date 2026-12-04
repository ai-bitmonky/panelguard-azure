"""HTTP API for the knowledge assistant:  uvicorn pg_rag.api:app --port 8081

  GET  /healthz     process is up
  GET  /readyz      the index can be built/loaded and searched
  POST /v1/ask      {"question": ..., "product_family": null, "revision": null} -> pg_common.schemas.Answer

Who is asking comes from principal_from_request() (the identity hook). ACL trimming happens inside the assistant,
never here, so this layer cannot widen access.
"""
from __future__ import annotations

import os
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from pg_common.schemas import Answer, Principal
from pg_common.tracing import current_trace_id, span

DEV_HEADER = "X-PG-Principal"


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    question: str = Field(min_length=1, max_length=2000)
    product_family: Optional[str] = Field(default=None, pattern=r"^(mono|poly)$")
    revision: Optional[str] = Field(default=None, pattern=r"^[A-Z]$")


def principal_from_request(request: Request) -> Principal:
    """IDENTITY HOOK: `pg_common.entra.resolve_principal` (PG_AUTH_MODE).

    In Azure (PG_AUTH_MODE=easy-auth, the default outside dev): Container Apps built-in authentication validates the
    Microsoft Entra ID token and injects X-MS-CLIENT-PRINCIPAL; the Principal is built from its object id, app roles
    and groups claims. Never trust a role or group sent in the request body.

    Locally (dev only): header `X-PG-Principal: <id>` resolved with pg_common.world.principal(id). The header is ignored
    unless PG_ENV=dev. Missing, unknown or refused identity -> 401.
    """
    from pg_common.entra import resolve_principal

    p = resolve_principal(request.headers)
    if p is None:
        raise HTTPException(status_code=401, detail="no authenticated principal")
    return p


_ASSISTANT = None


def get_assistant():
    """One assistant per process (index cached in memory; nothing written into the container)."""
    global _ASSISTANT
    if _ASSISTANT is None:
        from .assistant import DEFAULT_CONFIG, RagKnowledgeAssistant

        _ASSISTANT = RagKnowledgeAssistant(DEFAULT_CONFIG, write_index=os.environ.get("PG_RAG_WRITE_INDEX") == "1")
    return _ASSISTANT


app = FastAPI(title="PanelGuard knowledge assistant", version="0.1.0")


@app.get("/healthz")
def healthz() -> dict:
    return {"status": "ok"}


@app.get("/readyz")
def readyz(response: Response) -> dict:
    try:
        ka = get_assistant()
        n = len(ka.index.chunks) if ka.index is not None else None
        if n == 0:
            raise RuntimeError("empty index")
        return {"status": "ready", "chunks": n, "config": ka.config.name, "fingerprint": ka.config.fingerprint()}
    except Exception as e:  # noqa: BLE001 - not ready is a state, not a crash
        response.status_code = 503
        return {"status": "not_ready", "error": type(e).__name__}


@app.post("/v1/ask", response_model=Answer)
def ask(body: AskRequest, response: Response, principal: Principal = Depends(principal_from_request)) -> Answer:  # noqa: B008
    with span("api.ask", principal=principal.id, product_family=body.product_family, revision=body.revision):
        ans = get_assistant().ask(body.question, principal, product_family=body.product_family, revision=body.revision)
        tid = ans.trace_id or current_trace_id()
    ans.trace_id = tid
    if tid:
        response.headers["X-Trace-Id"] = tid
    return ans
