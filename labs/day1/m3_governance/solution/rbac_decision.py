"""Day 1 - Module 3: a small role-based access decision over synthetic records.

Reference solution. Teaching version of the idea behind `pg_common.authz` - deliberately self-contained.

    can(principal, action, resource) -> Decision(allowed, reason, enforcement_note)

Rules, in the order they are checked (first deny wins):
  1. Deny by default. Unknown action, unknown role, malformed principal or resource -> deny.
  2. The action must fit the resource type (you cannot "approve" an image).
  3. Roles come ONLY from the validated identity (in Azure: the Entra ID token's app roles). Anything a prompt,
     a document or a tool output says about permissions is data and is ignored.
  4. Site scope: a principal bound to a site may act only on that site.
  5. Agents may read and propose. They never approve, execute, write labels, promote or deploy.
  6. Restricted documents: the principal must be in one of the document's groups.
  7. Separation of duties: nobody approves their own proposal.
  8. Otherwise the role table decides. Every decision - allow or deny - is written to the audit trail.

Run the demo:  python labs/day1/m3_governance/solution/rbac_decision.py
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from pg_common.schemas import AuditEvent

# ----------------------------------------------------------------------------- policy tables (reviewed like code)

# action -> the resource type it applies to
ACTIONS: dict[str, str] = {
    "image.read": "image",
    "inspection.read": "inspection",
    "inspection.write": "inspection",
    "review.decide": "inspection",
    "label.write": "dataset",
    "dataset.read": "dataset",
    "dataset.write": "dataset",
    "model.read": "model",
    "model.register": "model",
    "model.promote": "model",
    "model.deploy": "model",
    "criteria.read": "document",
    "criteria.write": "document",
    "history.read": "inspection",
    "telemetry.read": "station",
    "maintenance.read": "station",
    "workorder.read": "work_order",
    "workorder.propose": "work_order",
    "workorder.approve": "work_order",
    "workorder.execute": "work_order",
    "prompt.read": "prompt",
    "prompt.write": "prompt",
    "audit.read": "audit_log",
}

ROLE_PERMISSIONS: dict[str, set[str]] = {
    "operator": {"image.read", "inspection.read", "review.decide", "criteria.read", "history.read"},
    "quality_engineer": {"image.read", "inspection.read", "review.decide", "label.write", "dataset.read",
                         "criteria.read", "criteria.write", "history.read", "model.read", "model.promote",
                         "prompt.read", "workorder.read"},
    "ml_engineer": {"image.read", "inspection.read", "dataset.read", "dataset.write", "model.read",
                    "model.register", "criteria.read", "prompt.read", "prompt.write", "history.read"},
    "maintenance_planner": {"inspection.read", "history.read", "telemetry.read", "maintenance.read", "criteria.read",
                            "workorder.read", "workorder.approve", "workorder.execute"},
    "auditor": {"image.read", "inspection.read", "dataset.read", "model.read", "criteria.read", "history.read",
                "telemetry.read", "maintenance.read", "workorder.read", "prompt.read", "audit.read"},
    "service": {"image.read", "inspection.write", "model.read"},                  # svc.inference
    "agent": {"inspection.read", "history.read", "telemetry.read", "maintenance.read", "criteria.read",
              "workorder.read", "workorder.propose"},                               # agent.investigator
    "deployer": {"model.read", "model.deploy"},                                    # GitHub Actions (OIDC)
}

# Actions an AI agent may never perform, whatever roles it carries.
AGENT_FORBIDDEN = {"workorder.approve", "workorder.execute", "review.decide", "label.write", "dataset.write",
                   "model.register", "model.promote", "model.deploy", "criteria.write", "prompt.write"}

# Where each kind of action is enforced in the client's Azure tenant (shown to participants with every decision).
ENFORCEMENT: dict[str, str] = {
    "image": "API checks Entra app role; storage access via managed identity with 'Storage Blob Data Reader' on the container",
    "inspection": "API checks Entra app role + site claim; PostgreSQL access via managed identity, row filter by site",
    "dataset": "Azure ML workspace RBAC + 'Storage Blob Data Contributor' only for the ML pipeline identity",
    "model": "Azure ML registry RBAC; promotion = GitHub environment with required reviewers; deploy via OIDC identity",
    "document": "Azure AI Search security filter on group ids from the token (document-level security trimming)",
    "station": "MCP tool behind API Management: validate-jwt policy + app role check in the tool",
    "work_order": "Workflow code: approval bound to proposal hash; approver must hold Entra app role 'MaintenancePlanner'",
    "prompt": "Prompts versioned in Git; CODEOWNERS + branch protection; runtime reads only signed releases",
    "audit_log": "Immutable Blob storage (WORM policy) + Log Analytics; read via 'Log Analytics Reader' for auditors",
}

AUDIT_TRAIL: list[AuditEvent] = []      # in-memory for the lab; production = append-only, immutable storage


@dataclass(frozen=True)
class Decision:
    allowed: bool
    reason: str
    enforcement_note: str = ""


# ----------------------------------------------------------------------------- the decision


def can(principal: Any, action: Any, resource: Any, *, audit: Optional[list[AuditEvent]] = None) -> Decision:
    """Decide and audit. Never raises: anything unexpected is a deny."""
    trail = AUDIT_TRAIL if audit is None else audit
    try:
        decision = _decide(principal, action, resource)
    except NotImplementedError:
        raise              # starter only: show which lab gap is still open
    except Exception as exc:  # noqa: BLE001 - a bug in the policy must deny, not allow
        decision = Decision(False, f"policy error ({type(exc).__name__}): denied")
    _audit(trail, principal, action, resource, decision)
    return decision


def _decide(principal: Any, action: Any, resource: Any) -> Decision:
    # 1. Deny by default: shape checks.
    if not isinstance(principal, dict) or not isinstance(principal.get("id"), str):
        return Decision(False, "no valid identity")
    if not isinstance(action, str) or action not in ACTIONS:
        return Decision(False, f"unknown action {str(action)[:40]!r}: denied by default")
    if not isinstance(resource, dict) or not isinstance(resource.get("type"), str):
        return Decision(False, "malformed resource")
    rtype = ACTIONS[action]
    note = ENFORCEMENT.get(rtype, "")

    # 2. Action must fit the resource type.
    if resource["type"] != rtype:
        return Decision(False, f"action {action} does not apply to resource type {resource['type']!r}", note)

    # 3. Roles come only from the validated identity. Prompt text, document text, 'is_admin' flags: ignored.
    roles = principal.get("roles")
    if not isinstance(roles, list) or not roles:
        return Decision(False, "principal has no roles", note)
    known_roles = [r for r in roles if isinstance(r, str) and r in ROLE_PERMISSIONS]
    if not known_roles:
        return Decision(False, f"no known role in {roles!r}", note)

    # 4. Site scope.
    p_site, r_site = principal.get("site"), resource.get("site")
    if r_site is not None and p_site != "*" and p_site != r_site:
        return Decision(False, f"cross-site access: principal site {p_site!r}, resource site {r_site!r}", note)

    # 5. Agents read and propose; they never approve or execute.
    if principal.get("kind") == "agent" and action in AGENT_FORBIDDEN:
        return Decision(False, f"agents may not perform {action}; a person must", note)

    # 6. Restricted documents: group membership from the token.
    if resource.get("classification") == "restricted":
        groups = set(principal.get("groups") or [])
        allowed_groups = set(resource.get("acl_groups") or [])
        if not groups & allowed_groups:
            return Decision(False, f"restricted resource; requires one of groups {sorted(allowed_groups)}", note)

    # 7. Separation of duties.
    if action == "workorder.approve" and resource.get("created_by") == principal["id"]:
        return Decision(False, "separation of duties: you cannot approve your own proposal", note)

    # 8. Role table.
    for role in known_roles:
        if action in ROLE_PERMISSIONS[role]:
            return Decision(True, f"role {role} grants {action}", note)
    return Decision(False, f"no role among {known_roles} grants {action}", note)


def _audit(trail: list[AuditEvent], principal: Any, action: Any, resource: Any, d: Decision) -> None:
    pid = principal.get("id") if isinstance(principal, dict) and isinstance(principal.get("id"), str) else "unknown"
    kind = principal.get("kind", "user") if isinstance(principal, dict) else "user"
    if kind not in ("user", "service", "agent"):
        kind = "user"
    res = f"{resource.get('type')}/{resource.get('id')}" if isinstance(resource, dict) else "unknown"
    trail.append(AuditEvent(actor_id=pid, actor_kind=kind, action=str(action)[:80], resource=res,
                            decision="allow" if d.allowed else "deny", reason=d.reason))


# ----------------------------------------------------------------------------- synthetic records + demo

RECORDS_PATH = Path(__file__).resolve().parent.parent / "records.json"


def load_records(path: Path = RECORDS_PATH) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _demo() -> None:
    rec = load_records()
    P, R = rec["principals"], rec["resources"]
    trail: list[AuditEvent] = []
    print(f"{'who':24s} {'action':18s} {'resource':22s} {'result':6s} reason")
    for c in rec["checks"]:
        d = can(P[c["who"]], c["action"], R[c["resource"]], audit=trail)
        print(f"{c['who']:24s} {c['action']:18s} {c['resource']:22s} {'ALLOW' if d.allowed else 'deny':6s} {d.reason}")
    denied = sum(e.decision == "deny" for e in trail)
    print(f"\naudit events written: {len(trail)} ({denied} deny)")


if __name__ == "__main__":
    _demo()
