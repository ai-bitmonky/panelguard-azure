"""The ONE policy decision point. Authorisation is enforced here, in code, never in a prompt.

Every call to require() writes an AuditEvent (allow or deny). Unknown action => deny. Missing principal => deny.
In Azure the Role values are Entra ID app roles and `site` comes from a token claim / group.
"""
from __future__ import annotations

from . import audit
from .schemas import AuditEvent, Principal, Role

R = Role
_READERS = {R.OPERATOR, R.QUALITY_ENGINEER, R.ML_ENGINEER, R.MAINTENANCE_PLANNER, R.AUDITOR, R.ADMIN, R.SERVICE, R.AGENT}

PERMISSIONS: dict[str, set[Role]] = {
    "inspection.submit": {R.SERVICE, R.OPERATOR, R.ADMIN},
    "inspection.read": set(_READERS),
    "review.decide": {R.OPERATOR, R.QUALITY_ENGINEER},
    "criteria.read": set(_READERS),
    "criteria.read_restricted": {R.QUALITY_ENGINEER, R.AUDITOR, R.ADMIN},   # plus document ACL groups (security trimming)
    "history.read": set(_READERS),
    "maintenance.read": {R.OPERATOR, R.QUALITY_ENGINEER, R.ML_ENGINEER, R.MAINTENANCE_PLANNER, R.AUDITOR, R.ADMIN, R.AGENT},
    "telemetry.read": {R.OPERATOR, R.QUALITY_ENGINEER, R.ML_ENGINEER, R.MAINTENANCE_PLANNER, R.AUDITOR, R.ADMIN, R.AGENT, R.SERVICE},
    "workorder.propose": {R.OPERATOR, R.QUALITY_ENGINEER, R.MAINTENANCE_PLANNER, R.AGENT},
    "workorder.approve": {R.MAINTENANCE_PLANNER},
    "workorder.execute": {R.MAINTENANCE_PLANNER, R.SERVICE},
    "model.register": {R.ML_ENGINEER},
    "model.promote": {R.QUALITY_ENGINEER},          # release sign-off (four-eyes: the ML engineer proposes, QE promotes)
    "model.rollback": {R.QUALITY_ENGINEER, R.ML_ENGINEER, R.ADMIN},
    "audit.read": {R.AUDITOR, R.ADMIN},
    "dataset.write": {R.ML_ENGINEER, R.QUALITY_ENGINEER},
}

# An agent identity can never hold more than this, whatever roles it claims.
AGENT_ALLOWED: frozenset[str] = frozenset({
    "inspection.read", "criteria.read", "history.read", "maintenance.read", "telemetry.read", "workorder.propose",
})


def is_allowed(principal: Principal | None, action: str, resource_site: str | None = None) -> tuple[bool, str]:
    """Pure decision, no side effects. Returns (allowed, reason)."""
    if principal is None:
        return False, "no principal"
    if action not in PERMISSIONS:
        return False, f"unknown action '{action}'"
    roles = set(principal.roles)
    if principal.kind == "agent" or Role.AGENT in roles:
        if action not in AGENT_ALLOWED:
            return False, f"agents may not perform '{action}'"
        roles = {Role.AGENT}           # an agent never inherits human roles
    granted = roles & PERMISSIONS[action]
    if not granted:
        return False, f"none of roles {sorted(r.value for r in roles) or '[]'} may perform '{action}'"
    if principal.site and resource_site and principal.site != resource_site:
        return False, f"principal scoped to site {principal.site}, resource is in {resource_site}"
    return True, f"granted by role {sorted(r.value for r in granted)[0]}"


def require(principal: Principal | None, action: str, resource: str = "", resource_site: str | None = None,
            *, trace_id: str | None = None, detail: dict | None = None) -> str:
    """Raise PermissionError unless allowed. Always writes an AuditEvent. Returns the reason when allowed."""
    ok, reason = is_allowed(principal, action, resource_site)
    if trace_id is None:
        try:
            from .tracing import current_trace_id

            trace_id = current_trace_id()
        except Exception:  # pragma: no cover - tracing must never block authorisation
            trace_id = None
    audit.record(AuditEvent(
        actor_id=principal.id if principal else "anonymous",
        actor_kind=principal.kind if principal else "user",
        action=action, resource=resource or (f"site/{resource_site}" if resource_site else ""),
        decision="allow" if ok else "deny", reason=reason, trace_id=trace_id, detail=detail or {},
    ))
    if not ok:
        raise PermissionError(reason)
    return reason


def can_read_doc(principal: Principal | None, acl_groups: list[str]) -> bool:
    """Document-level security trimming: the principal must share at least one group with the document ACL."""
    if principal is None:
        return False
    return bool(set(principal.groups) & set(acl_groups or []))
