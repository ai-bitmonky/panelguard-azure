"""Operator review console + shift board (FastAPI + one static page, no build step).

  GET  /                              the console page (review queue, PASS / STOP buttons, keyboard P / S, shift board)
  GET  /v1/review/queue               open tasks (NO_VERDICT first, then oldest)
  GET  /v1/review/{task_id}/image     the photo of a task
  POST /v1/review/{task_id}:decide    {"decision": "pass"|"stop", "defect_type": "crack", "seconds_spent": 6.5}
  GET  /v1/shift/summary              lanes per hour block, review outcomes, model versions
  GET  /healthz                       process alive (liveness probe)
  GET  /readyz                        review store reachable (readiness probe; 503 otherwise)

Run:  PG_REVIEW_DB=.state/review.sqlite uvicorn pg_console.app:app --port 8081
Shares PG_REVIEW_DB with the inference service, which writes REVIEW / NO_VERDICT results into it.
Every reviewer decision is also written as a LABEL (PG_LABELS_PATH, JSONL) for the active-learning loop.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Annotated, Literal, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, Response
from pydantic import BaseModel

from pg_common.schemas import AuditEvent, Principal, ReviewTask
from pg_inference.auth import authorize, principal_dependency
from pg_vision._compat import record_audit

from .store import ReviewStore

STATIC = Path(__file__).parent / "static"
DEFECT_TYPES = ("crack", "dark_area", "finger_break", "other")
PrincipalDep = Annotated[Principal, Depends(principal_dependency)]


class DecideBody(BaseModel):
    decision: Literal["pass", "stop"]
    defect_type: Optional[str] = None
    seconds_spent: Optional[float] = None


def create_app(store: Optional[ReviewStore] = None, model_version_fn=None) -> FastAPI:
    app = FastAPI(title="PanelGuard review console", version="1.0")
    store = store or ReviewStore(os.environ.get("PG_REVIEW_DB", ".state/review.sqlite"), os.environ.get("PG_LABELS_PATH"))
    app.state.store = store

    @app.get("/healthz")
    def healthz() -> dict:
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz():
        ok = store.ping()
        return JSONResponse({"ready": ok, "review_store": "reachable" if ok else "unreachable"},
                            status_code=200 if ok else 503)

    @app.get("/", response_class=HTMLResponse)
    def page() -> str:
        return (STATIC / "index.html").read_text(encoding="utf-8")

    @app.get("/v1/review/queue")
    def queue(principal: PrincipalDep, limit: int = 50, station_id: Optional[str] = None) -> dict:
        authorize(principal, "inspection.read", f"station/{station_id or '*'}")
        items = store.queue(min(max(1, limit), 500), station_id)
        return {"open": store.open_count(), "items": items}

    @app.get("/v1/review/{task_id}/image")
    def image(task_id: str, principal: PrincipalDep) -> Response:
        authorize(principal, "inspection.read", f"task/{task_id}")
        data = store.image(task_id)
        if not data:
            raise HTTPException(404, "no image for this task")
        return Response(content=data, media_type="image/png")

    @app.post("/v1/review/{task_id}:decide", response_model=ReviewTask)
    def decide(task_id: str, body: DecideBody, principal: PrincipalDep) -> ReviewTask:
        authorize(principal, "review.decide", f"task/{task_id}")
        if body.decision == "stop" and body.defect_type and body.defect_type not in DEFECT_TYPES:
            raise HTTPException(422, f"defect_type must be one of {DEFECT_TYPES}")
        try:
            t = store.decide(task_id, body.decision, principal.id, body.defect_type if body.decision == "stop" else None,
                             body.seconds_spent)
        except KeyError:
            raise HTTPException(404, "task not found") from None
        except ValueError as e:
            raise HTTPException(409, str(e)) from e
        record_audit(AuditEvent(actor_id=principal.id, action="review.decided", resource=f"task/{task_id}",
                                decision="n/a", reason=body.decision, detail={"part_id": t.part_id,
                                                                              "defect_type": t.defect_type}))
        return t

    @app.get("/v1/shift/summary")
    def summary(principal: PrincipalDep, station_id: Optional[str] = None) -> dict:
        authorize(principal, "inspection.read", f"station/{station_id or '*'}")
        out = store.summary(station_id)
        if model_version_fn:
            out["active_model_version"] = model_version_fn()
        return out

    return app


class _LazyApp:
    _app: Optional[FastAPI] = None

    async def __call__(self, scope, receive, send):
        if _LazyApp._app is None:
            _LazyApp._app = create_app()
        await _LazyApp._app(scope, receive, send)


app = _LazyApp()
