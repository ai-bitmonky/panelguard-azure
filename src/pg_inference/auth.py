"""Who is calling? (FastAPI dependency shared by the inference service and the review console.)

The caller is resolved by `pg_common.entra.resolve_principal` (one hook for every PanelGuard HTTP service):

  PG_AUTH_MODE=dev-header (default when PG_ENV=dev):  header  X-PG-Principal: <principal id>  e.g. op.asha
      DEV ONLY - anyone can claim any identity. Refused when PG_ENV is not dev.
  PG_AUTH_MODE=easy-auth (default outside dev; "entra" is an older name): the Microsoft Entra ID token was validated by
      Azure Container Apps built-in authentication, which injects X-MS-CLIENT-PRINCIPAL; the dev header is ignored.
  PG_AUTH_MODE=none: every protected call is refused (401).

A custom resolver (for example in-process JWT validation on a host without built-in authentication) can still be
installed with set_principal_resolver(); it then replaces the mode. See docs/runbooks/identity-and-auth.md.
"""
from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from fastapi import Header, HTTPException, Request

from pg_common.schemas import Principal, Role

DEV_HEADER = "X-PG-Principal"

_FALLBACK = {
    "op.asha": Principal(id="op.asha", name="Asha (operator, EL-03)", roles=[Role.OPERATOR], groups=["all-employees"], site="PUNE-01"),
    "qe.rahul": Principal(id="qe.rahul", name="Rahul (quality engineer)", roles=[Role.QUALITY_ENGINEER],
                          groups=["all-employees", "quality-engineering"], site="PUNE-01"),
    "ml.neha": Principal(id="ml.neha", name="Neha (ML engineer)", roles=[Role.ML_ENGINEER], groups=["all-employees"], site="PUNE-01"),
    "mp.vikram": Principal(id="mp.vikram", name="Vikram (maintenance planner)", roles=[Role.MAINTENANCE_PLANNER],
                           groups=["all-employees", "maintenance"], site="PUNE-01"),
    "aud.meera": Principal(id="aud.meera", name="Meera (auditor)", roles=[Role.AUDITOR], groups=["all-employees"]),
    "svc.inference": Principal(id="svc.inference", name="inference service", roles=[Role.SERVICE], kind="service", site="PUNE-01"),
    "agent.investigator": Principal(id="agent.investigator", name="investigation agent", roles=[Role.AGENT], kind="agent"),
}

Resolver = Callable[[Request], Optional[Principal]]
_resolver: Optional[Resolver] = None


def set_principal_resolver(fn: Optional[Resolver]) -> None:
    """Install the production resolver (validated Entra token -> Principal)."""
    global _resolver
    _resolver = fn


def known_principals() -> dict[str, Principal]:
    try:
        from pg_common.world import principals  # type: ignore

        p = principals()
        if p:
            return dict(p)
    except Exception:
        pass
    return dict(_FALLBACK)


def auth_mode() -> str:
    from pg_common.entra import auth_mode as _mode

    return _mode()


def resolve(request: Request, header_value: Optional[str] = None) -> Optional[Principal]:
    if _resolver is not None:
        return _resolver(request)
    from pg_common.entra import resolve_principal

    return resolve_principal(request.headers, directory=lambda pid: known_principals().get(pid))


def principal_dependency(request: Request, x_pg_principal: Optional[str] = Header(default=None)) -> Principal:
    p = resolve(request, x_pg_principal)
    if p is None:
        raise HTTPException(status_code=401, detail="no valid principal (dev: send header X-PG-Principal)")
    return p


def authorize(principal: Principal, action: str, resource: str) -> None:
    """403 unless pg_common.authz allows the action (writes an audit event either way)."""
    from pg_vision._compat import require

    try:
        require(principal, action, resource)
    except PermissionError as e:
        raise HTTPException(status_code=403, detail=f"{action} denied: {e}") from e
