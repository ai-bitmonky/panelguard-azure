"""Thin, fail-safe bridges to pg_common.authz / audit / tracing (the shared core package).

Imported lazily so pg_vision works while pg_common is being built. Rules:
  * authorisation: if pg_common.authz is missing we fall back to a LOCAL deny-by-default role table that mirrors
    the documented permissions. We never fall back to "allow everything".
  * audit and tracing: if missing, events go to an in-process list / a no-op span. They never block the caller.
"""
from __future__ import annotations

import contextlib
from collections.abc import Callable, Iterator
from typing import Any, Optional

from pg_common.schemas import AuditEvent, Principal, Role

_FALLBACK_PERMISSIONS: dict[str, set[Role]] = {
    "inspection.submit": {Role.SERVICE, Role.OPERATOR, Role.ADMIN},
    "review.decide": {Role.OPERATOR, Role.QUALITY_ENGINEER},
    "model.register": {Role.ML_ENGINEER},
    "model.promote": {Role.QUALITY_ENGINEER},
    "model.rollback": {Role.QUALITY_ENGINEER, Role.ML_ENGINEER, Role.ADMIN},
    "dataset.write": {Role.ML_ENGINEER, Role.QUALITY_ENGINEER},
}
FALLBACK_AUDIT: list[AuditEvent] = []

Authorizer = Callable[..., Any]


def record_audit(event: AuditEvent) -> None:
    try:
        from pg_common import audit  # type: ignore

        audit.record(event)
    except Exception:  # audit must never block the caller; keep it in memory instead
        FALLBACK_AUDIT.append(event)


def require(principal: Optional[Principal], action: str, resource: str = "", **kw: Any) -> str:
    """Raise PermissionError unless allowed. Uses pg_common.authz.require when present."""
    try:
        from pg_common import authz  # type: ignore
    except Exception:
        authz = None
    if authz is not None and hasattr(authz, "require"):
        return authz.require(principal, action, resource, **kw)
    allowed = principal is not None and bool(set(principal.roles) & _FALLBACK_PERMISSIONS.get(action, set()))
    if principal is not None and principal.kind == "agent":
        allowed = False
    reason = "fallback role table: " + ("allowed" if allowed else "denied")
    record_audit(AuditEvent(actor_id=principal.id if principal else "anonymous", action=action, resource=resource,
                            decision="allow" if allowed else "deny", reason=reason))
    if not allowed:
        raise PermissionError(f"{action} denied")
    return reason


@contextlib.contextmanager
def span(name: str, **attrs: Any) -> Iterator[Any]:
    try:
        from pg_common import tracing  # type: ignore

        cm = tracing.span(name, **attrs)
    except Exception:
        cm = None
    if cm is None:
        yield None
        return
    with cm as sp:
        yield sp


def current_trace_id() -> Optional[str]:
    try:
        from pg_common import tracing  # type: ignore

        return tracing.current_trace_id()
    except Exception:
        return None
