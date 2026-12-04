"""PanelGuard inference service (FastAPI + ONNX Runtime).

  POST /v1/inspect                InspectionRequest -> InspectionResult
  GET  /healthz                   process is alive
  GET  /readyz                    model loaded AND its golden self-test passed (503 otherwise)
  GET  /v1/model                  active model, previous model, self-test
  POST /v1/admin/model:activate   {"version": "3"} from the registry (or {"bundle_dir": ...} in dev)  - role-gated
  POST /v1/admin/model:rollback   switch back to the previous model instantly                          - role-gated
  GET  /metrics                   Prometheus text

Configuration (env): PG_MODEL_DIR (a bundle folder) or PG_REGISTRY_DIR + PG_MODEL_NAME (loads the production model),
PG_REVIEW_DB (SQLite of the review console; REVIEW / NO_VERDICT results become review tasks), PG_ORT_THREADS,
PG_MAX_ATTEMPTS (reshoots before a person decides, default 2), PG_AUTH_MODE (see auth.py).

Run:  PG_MODEL_DIR=bundles/m2 uvicorn pg_inference.app:app --port 8080
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import os
import time
from pathlib import Path
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel

from pg_common.schemas import (
    AuditEvent,
    Decision,
    InspectionRequest,
    InspectionResult,
    Lane,
    Prediction,
    Principal,
    QualityCheck,
)
from pg_vision._compat import current_trace_id, record_audit, span
from pg_vision.policy import POLICY_VERSION, decide
from pg_vision.preprocess import Preprocessor

from .auth import authorize, principal_dependency
from .metrics import Metrics
from .model import ModelLoadError, ModelManager
from .quality import QualityLimits, check_quality, corrupt

MAX_IMAGE_BYTES = 8 * 1024 * 1024
PrincipalDep = Annotated[Principal, Depends(principal_dependency)]


class ActivateBody(BaseModel):
    version: Optional[str] = None
    bundle_dir: Optional[str] = None
    reason: str = ""


class RollbackBody(BaseModel):
    reason: str = ""


def _decode(req: InspectionRequest) -> tuple[Optional[bytes], Optional[str]]:
    """-> (image bytes, error code). Exactly one of image_b64 / image_uri must be set."""
    if bool(req.image_b64) == bool(req.image_uri):
        return None, "exactly_one_image_source_required"
    if req.image_uri:
        uri = req.image_uri
        if uri.startswith("file://"):
            uri = uri[7:]
        if "://" in uri:
            return None, "image_uri_scheme_unsupported_here"   # blob fetch happens in the cloud adapter, not at the edge
        p = Path(uri)
        if not p.is_file():
            return None, "image_uri_not_found"
        data = p.read_bytes()
    else:
        try:
            data = base64.b64decode(req.image_b64 or "", validate=True)
        except (binascii.Error, ValueError):
            return None, "image_b64_invalid"
    if len(data) > MAX_IMAGE_BYTES:
        return None, "image_too_large"
    if req.image_sha256 and hashlib.sha256(data).hexdigest() != req.image_sha256.lower():
        return None, "image_sha256_mismatch"
    return data, None


def create_app(bundle_dir: Optional[str] = None, registry_dir: Optional[str] = None, model_name: Optional[str] = None,
               review_store=None, review_db: Optional[str] = None) -> FastAPI:
    app = FastAPI(title="PanelGuard inference", version="1.0",
                  description="Three-lane EL cell inspection. Any failure -> NO_VERDICT (a person decides), never PASS.")
    manager = ModelManager()
    metrics = Metrics()
    limits = QualityLimits.from_env()
    max_attempts = int(os.environ.get("PG_MAX_ATTEMPTS", "2"))
    registry_dir = registry_dir or os.environ.get("PG_REGISTRY_DIR")
    model_name = model_name or os.environ.get("PG_MODEL_NAME", "panelguard-clf")
    bundle_dir = bundle_dir or os.environ.get("PG_MODEL_DIR")
    review_db = review_db or os.environ.get("PG_REVIEW_DB")
    if review_store is None and review_db:
        from pg_console.store import ReviewStore

        review_store = ReviewStore(review_db, os.environ.get("PG_LABELS_PATH"))
    if review_store is not None:
        metrics.queue_depth_fn = review_store.open_count
    registry = None
    if registry_dir:
        from pg_vision.registry import LocalFileRegistry

        registry = LocalFileRegistry(registry_dir)
    app.state.manager, app.state.metrics, app.state.review_store, app.state.registry = manager, metrics, review_store, registry
    decoder = Preprocessor()

    def _initial_load() -> None:
        try:
            if bundle_dir:
                manager.activate(bundle_dir)
            elif registry is not None:
                prod = registry.production(model_name)
                if prod is not None:
                    manager.activate(registry.path(model_name, prod.version))
        except ModelLoadError:
            pass                                   # not ready: /readyz says 503, /v1/inspect answers NO_VERDICT
        m = manager.get()
        metrics.model_version = m.version if m else "none"

    _initial_load()

    # ------------------------------------------------------------------ inspection
    def inspect_one(req: InspectionRequest) -> tuple[InspectionResult, Optional[bytes]]:
        t0 = time.perf_counter()
        timings: dict[str, float] = {}
        prediction: Optional[Prediction] = None
        data: Optional[bytes] = None
        with span("inspect", part_id=req.part_id, station_id=req.station_id, variant=req.product_variant) as sp:
            try:
                data, err = _decode(req)
                grey = None
                if data is not None:
                    try:
                        grey = decoder.decode(data)
                    except Exception:
                        err = "image_undecodable"
                timings["decode"] = (time.perf_counter() - t0) * 1000
                t1 = time.perf_counter()
                quality = check_quality(grey, limits) if grey is not None else corrupt()
                timings["quality"] = (time.perf_counter() - t1) * 1000
                m = manager.get()
                if err:
                    decision = Decision(lane=Lane.NO_VERDICT, reason_codes=["quality:corrupt", f"input:{err}"],
                                        policy_version=POLICY_VERSION)
                elif not quality.ok:
                    decision = decide(None, req.product_variant, [], quality=quality, attempt=req.attempt,
                                      max_attempts=max_attempts)
                elif m is None or not m.self_test.get("passed"):
                    decision = Decision(lane=Lane.NO_VERDICT, reason_codes=["model_unavailable"],
                                        policy_version=POLICY_VERSION)
                else:
                    score, raw, st = m.score(grey)
                    timings.update(st)
                    prediction = Prediction(model_name=m.name, model_version=m.version, score=min(1.0, max(0.0, score)),
                                            raw_score=raw)
                    t2 = time.perf_counter()
                    decision = decide(prediction.score, req.product_variant, m.record.thresholds, quality=quality,
                                      attempt=req.attempt, max_attempts=max_attempts)
                    timings["policy"] = (time.perf_counter() - t2) * 1000
            except Exception as e:  # fail safe: an exception is never a PASS
                quality = locals().get("quality") or QualityCheck(ok=False, problems=[], stats={})
                decision = Decision(lane=Lane.NO_VERDICT, reason_codes=["model_error", type(e).__name__],
                                    policy_version=POLICY_VERSION)
                prediction = None
            if decision.lane == Lane.NO_VERDICT:
                prediction = None                   # contract: no prediction is reported with NO_VERDICT
            timings["total"] = (time.perf_counter() - t0) * 1000
            if sp is not None:
                try:
                    sp.set_attribute("lane", decision.lane.value)
                    sp.set_attribute("model_version", prediction.model_version if prediction else "none")
                except Exception:
                    pass
            result = InspectionResult(request_id=req.request_id, part_id=req.part_id, station_id=req.station_id,
                                      product_variant=req.product_variant, decision=decision, quality=quality,
                                      prediction=prediction, timings_ms={k: round(v, 3) for k, v in timings.items()},
                                      trace_id=current_trace_id())
        metrics.observe(decision.lane.value, timings["total"], error="model_error" in decision.reason_codes)
        return result, data

    @app.post("/v1/inspect", response_model=InspectionResult)
    def inspect(req: InspectionRequest, principal: PrincipalDep) -> InspectionResult:
        authorize(principal, "inspection.submit", f"station/{req.station_id}")
        result, data = inspect_one(req)
        record_audit(AuditEvent(actor_id=principal.id, actor_kind=principal.kind, action="inspection.decide",
                                resource=f"part/{req.part_id}", decision="n/a", reason=result.decision.lane.value,
                                trace_id=result.trace_id,
                                detail={"lane": result.decision.lane.value, "reasons": result.decision.reason_codes,
                                        "model_version": result.prediction.model_version if result.prediction else None,
                                        "score": result.prediction.score if result.prediction else None}))
        if review_store is not None:
            try:
                review_store.record(result, data, req.batch_id)
            except Exception:
                pass                                # the line must not stop because the console DB is down
        return result

    # ------------------------------------------------------------------ health
    @app.get("/healthz")
    def healthz() -> dict:
        return {"status": "ok"}

    @app.get("/readyz")
    def readyz():
        m = manager.get()
        body = {"ready": manager.ready(), "model_version": m.version if m else None,
                "self_test": m.self_test if m else None, "last_error": manager.last_error}
        return JSONResponse(body, status_code=200 if body["ready"] else 503)

    @app.get("/v1/model")
    def model_info() -> dict:
        m, p = manager.get(), manager.previous
        return {"active": m.summary() if m else None, "previous": p.summary() if p else None,
                "last_error": manager.last_error}

    # ------------------------------------------------------------------ admin (role-gated)
    @app.post("/v1/admin/model:activate")
    def activate(body: ActivateBody, principal: PrincipalDep) -> dict:
        authorize(principal, "model.promote", f"service/inference/model/{body.version or body.bundle_dir}")
        if body.version:
            if registry is None:
                raise HTTPException(400, "no registry configured (PG_REGISTRY_DIR)")
            path = registry.path(model_name, body.version)
        elif body.bundle_dir:
            if os.environ.get("PG_ENV", "dev") != "dev":
                raise HTTPException(400, "activation from a raw folder is dev-only; use a registry version")
            path = Path(body.bundle_dir)
        else:
            raise HTTPException(400, "give version (or bundle_dir in dev)")
        try:
            m = manager.activate(path)
        except ModelLoadError as e:
            record_audit(AuditEvent(actor_id=principal.id, action="service.model_activate", resource=str(path),
                                    decision="deny", reason=str(e)[:200]))
            raise HTTPException(409, f"not activated, previous model still serving: {e}") from e
        metrics.model_version = m.version
        record_audit(AuditEvent(actor_id=principal.id, action="service.model_activate", resource=f"model/{m.name}/{m.version}",
                                decision="allow", reason=body.reason or "activate"))
        return {"active": m.summary(), "previous": manager.previous.version if manager.previous else None}

    @app.post("/v1/admin/model:rollback")
    def rollback(principal: PrincipalDep, body: Optional[RollbackBody] = None) -> dict:
        authorize(principal, "model.rollback", "service/inference/model")
        try:
            m = manager.rollback()
        except ModelLoadError as e:
            raise HTTPException(409, str(e)) from e
        metrics.model_version = m.version
        record_audit(AuditEvent(actor_id=principal.id, action="service.model_rollback", resource=f"model/{m.name}/{m.version}",
                                decision="allow", reason=(body.reason if body else "") or "rollback"))
        return {"active": m.summary(), "previous": manager.previous.version if manager.previous else None}

    @app.get("/metrics", response_class=PlainTextResponse)
    def prom() -> str:
        return metrics.render()

    app.state.inspect_one = inspect_one
    return app


class _LazyApp:
    """`uvicorn pg_inference.app:app` builds the app on first use (so importing this module has no side effects)."""

    _app: Optional[FastAPI] = None

    async def __call__(self, scope, receive, send):
        if _LazyApp._app is None:
            _LazyApp._app = create_app()
        await _LazyApp._app(scope, receive, send)


app = _LazyApp()
