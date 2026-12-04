"""Identity hook: Easy Auth headers -> Principal, mode selection, spoofing and malformed input (pg_common.entra)."""
from __future__ import annotations

import base64
import json

import pytest

from pg_common import authz
from pg_common.entra import (
    DEV_HEADER,
    EASY_AUTH_PRINCIPAL,
    auth_mode,
    encode_client_principal,
    principal_from_easy_auth,
    resolve_principal,
)
from pg_common.schemas import Role

OID = "http://schemas.microsoft.com/identity/claims/objectidentifier"
PLANNER_OID = "5f0c2b8e-1d3a-4c55-9e0b-7a1f2c3d4e5f"
QE_GROUP = "8a2f6c1e-0000-4b7d-a111-0c9d8e7f6a5b"


def easy_auth_headers(claims: list[dict], **extra: str) -> dict:
    """Headers as Container Apps built-in authentication injects them for a Microsoft Entra ID caller."""
    return {EASY_AUTH_PRINCIPAL: encode_client_principal(claims), "X-MS-CLIENT-PRINCIPAL-IDP": "aad", **extra}


def user_claims(oid: str, *roles: str, groups: tuple[str, ...] = (), name: str = "Vikram") -> list[dict]:
    c = [{"typ": OID, "val": oid}, {"typ": "name", "val": name},
         {"typ": "http://schemas.microsoft.com/identity/claims/scope", "val": "user_impersonation"},
         {"typ": "aud", "val": "api://panelguard"}]
    c += [{"typ": "roles", "val": r} for r in roles]
    c += [{"typ": "groups", "val": g} for g in groups]
    return c


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for v in ("PG_AUTH_MODE", "PG_GROUP_MAP", "PG_SITE_CLAIM", "PG_DEFAULT_SITE", "PG_SERVICE_PRINCIPAL"):
        monkeypatch.delenv(v, raising=False)
    monkeypatch.setenv("PG_ENV", "prod")


def test_realistic_header_gives_the_right_principal():
    h = easy_auth_headers(user_claims(PLANNER_OID, "maintenance_planner"), **{"X-MS-CLIENT-PRINCIPAL-NAME": "vikram@contoso.com"})
    p = resolve_principal(h)
    assert p is not None and p.id == PLANNER_OID and p.roles == [Role.MAINTENANCE_PLANNER]
    assert p.kind == "user" and p.name == "vikram@contoso.com" and p.site is None
    assert authz.is_allowed(p, "workorder.approve")[0]


def test_header_names_are_case_insensitive_and_principal_id_header_is_a_fallback():
    claims = [{"typ": "roles", "val": "auditor"}, {"typ": "name", "val": "Meera"}]
    h = {EASY_AUTH_PRINCIPAL.lower(): encode_client_principal(claims), "x-ms-client-principal-id": "abc-123"}
    p = principal_from_easy_auth(h)
    assert p is not None and p.id == "abc-123" and p.roles == [Role.AUDITOR]


def test_unknown_roles_are_ignored_never_guessed():
    p = resolve_principal(easy_auth_headers(user_claims("u1", "Maintenance.Planner", "superuser", "operator")))
    assert p is not None and p.roles == [Role.OPERATOR]


def test_no_roles_gives_a_principal_that_authz_denies():
    p = resolve_principal(easy_auth_headers(user_claims("u2")))
    assert p is not None and p.roles == []
    for action in ("inspection.read", "criteria.read", "workorder.approve", "review.decide"):
        assert not authz.is_allowed(p, action)[0]


def test_group_mapping(monkeypatch):
    monkeypatch.setenv("PG_GROUP_MAP", json.dumps({QE_GROUP: "quality-engineering"}))
    p = resolve_principal(easy_auth_headers(user_claims("u3", "quality_engineer", groups=(QE_GROUP, "ffff-unmapped"))))
    assert p.groups == ["quality-engineering", "ffff-unmapped"]
    assert authz.can_read_doc(p, ["quality-engineering"]) and not authz.can_read_doc(p, ["supplier-quality"])
    monkeypatch.setenv("PG_GROUP_MAP", "{not json")          # a broken map grants nothing
    assert resolve_principal(easy_auth_headers(user_claims("u3", groups=(QE_GROUP,)))).groups == [QE_GROUP]


def test_application_token_is_a_service_and_agent_role_is_an_agent():
    app = [{"typ": OID, "val": "svc-oid"}, {"typ": "roles", "val": "service"}, {"typ": "idtyp", "val": "app"}]
    assert resolve_principal(easy_auth_headers(app)).kind == "service"
    no_user_claims = [{"typ": "oid", "val": "svc-2"}, {"typ": "roles", "val": "service"}]
    assert resolve_principal(easy_auth_headers(no_user_claims)).kind == "service"
    agent = [{"typ": OID, "val": "agent-oid"}, {"typ": "roles", "val": "agent"}, {"typ": "roles", "val": "maintenance_planner"}]
    a = resolve_principal(easy_auth_headers(agent))
    assert a.kind == "agent" and not authz.is_allowed(a, "workorder.approve")[0]


def test_site_claim_extension_and_default(monkeypatch):
    p = resolve_principal(easy_auth_headers(user_claims("u4", "operator") + [{"typ": "extension_abc123_site", "val": "PUNE-01"}]))
    assert p.site == "PUNE-01"
    monkeypatch.setenv("PG_DEFAULT_SITE", "PUNE-01")
    assert resolve_principal(easy_auth_headers(user_claims("u5", "operator"))).site == "PUNE-01"


def test_spoofed_dev_header_is_ignored_in_easy_auth_mode(monkeypatch):
    monkeypatch.setenv("PG_AUTH_MODE", "easy-auth")
    monkeypatch.setenv("PG_ENV", "dev")
    assert resolve_principal({DEV_HEADER: "mp.vikram"}) is None
    both = {DEV_HEADER: "mp.vikram", **easy_auth_headers(user_claims("u6", "operator"))}
    assert resolve_principal(both).id == "u6"


def test_easy_auth_headers_are_ignored_in_dev_header_mode(monkeypatch):
    monkeypatch.setenv("PG_ENV", "dev")
    assert auth_mode() == "dev-header"
    assert resolve_principal(easy_auth_headers(user_claims("u7", "maintenance_planner"))) is None
    assert resolve_principal({DEV_HEADER: "op.asha"}).id == "op.asha"
    assert resolve_principal({DEV_HEADER: "nobody"}) is None


def test_mode_defaults_and_fail_safe(monkeypatch):
    assert auth_mode() == "easy-auth"                          # PG_ENV=prod
    monkeypatch.setenv("PG_AUTH_MODE", "dev-header")           # explicitly asked for, but not in dev -> refused
    assert resolve_principal({DEV_HEADER: "mp.vikram"}) is None
    monkeypatch.setenv("PG_AUTH_MODE", "none")
    assert resolve_principal(easy_auth_headers(user_claims("u8", "operator"))) is None
    monkeypatch.setenv("PG_AUTH_MODE", "something-else")
    assert auth_mode() == "none"
    monkeypatch.setenv("PG_AUTH_MODE", "entra")                # older name of easy-auth
    assert auth_mode() == "easy-auth"


@pytest.mark.parametrize("value", [
    "", "%%%not-base64%%%", base64.b64encode(b"not json").decode(), base64.b64encode(b"[1, 2]").decode(),
    base64.b64encode(json.dumps({"claims": "x"}).encode()).decode(),
    base64.b64encode(json.dumps({"claims": [{"typ": 1, "val": None}]}).encode()).decode(),
    base64.b64encode(json.dumps({"claims": [{"typ": "roles", "val": "operator"}]}).encode()).decode(),   # no object id
    "A" * 40_000,
])
def test_malformed_header_gives_none_never_an_exception(value):
    assert resolve_principal({EASY_AUTH_PRINCIPAL: value}) is None
    assert resolve_principal(object()) is None


def test_service_mode_for_hosts_without_built_in_auth(monkeypatch):
    monkeypatch.setenv("PG_AUTH_MODE", "service")
    assert resolve_principal({}) is None                                   # no PG_SERVICE_PRINCIPAL -> nobody
    monkeypatch.setenv("PG_SERVICE_PRINCIPAL", "svc.inference")
    p = resolve_principal({DEV_HEADER: "qe.rahul", **easy_auth_headers(user_claims("u9", "quality_engineer"))})
    assert p.id == "svc.inference" and p.kind == "service"                # headers cannot change the identity
    assert authz.is_allowed(p, "inspection.submit")[0] and not authz.is_allowed(p, "model.promote")[0]
    monkeypatch.setenv("PG_SERVICE_PRINCIPAL", "mp.vikram")                # only service identities are accepted
    assert resolve_principal({}) is None
