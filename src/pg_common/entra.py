"""Who is calling? One identity hook for every HTTP service (inference, console, knowledge API, investigation API).

    resolve_principal(headers, settings=None) -> Principal | None      (None -> the service answers 401)

The mode comes from PG_AUTH_MODE:

    dev-header  DEV ONLY. Header `X-PG-Principal: <id>` looked up in the reference directory (pg_common.world).
                Honoured only when PG_ENV=dev; anyone can type a header, so it is refused in every other environment.
                Easy Auth headers are IGNORED in this mode, so nobody can impersonate a token holder on a laptop.
    easy-auth   PRODUCTION on Azure Container Apps / App Service / Functions. The platform's built-in authentication
                ("Easy Auth") validates the Microsoft Entra ID token (signature, issuer, audience, expiry) at the edge and
                injects `X-MS-CLIENT-PRINCIPAL` (base64 JSON: auth_typ, name_typ, role_typ, claims=[{typ, val}]),
                `X-MS-CLIENT-PRINCIPAL-ID` and `X-MS-CLIENT-PRINCIPAL-NAME`. The dev header is IGNORED in this mode.
                ("entra" is accepted as an older name for this mode.)
    service     Hosts WITHOUT built-in authentication where the network admits only one trusted caller (the edge line
                integration): every request is the service identity named in PG_SERVICE_PRINCIPAL (a directory entry
                of kind "service", e.g. svc.inference). Only as safe as the network controls in front of it.
    none        Nobody is authenticated: every protected call gets 401.

    Default: dev-header when PG_ENV=dev, otherwise easy-auth. Unknown values behave like `none` (fail safe).

TRUST ASSUMPTION (read before deploying). This module does not validate a token. The `X-MS-CLIENT-PRINCIPAL*` headers can
be trusted only because the platform sets them and does not let external requests set them, and only if every request
reaches the container THROUGH the platform's authentication layer. The app must not be reachable by any other route:
no additional exposed TCP ports (Easy Auth protects only the main HTTP ingress port), no second ingress, no public IP on
a VM or node, no port-forward. Anyone who can reach the container directly can forge these headers.

Hosts without built-in authentication (for example the edge Kubernetes cluster, or a plain VM) must NOT use `easy-auth`.
There, either validate the JWT in-process against the tenant's signing keys (JWKS: issuer, audience, signature, expiry)
or put Azure API Management (`validate-azure-ad-token`) in front, and use network controls. The edge `pg-inference`
service runs with PG_AUTH_MODE=service (PG_SERVICE_PRINCIPAL=svc.inference): Kubernetes NetworkPolicy admits only the
line integration (Azure IoT Operations namespace) and the local console, there is no external ingress, and every call
gets only the service role (submit and read inspections; model changes are refused - they go through GitOps). Add mutual
TLS (service mesh) where the site's OT security rules ask for it. See docs/runbooks/identity-and-auth.md.

Claim mapping (Microsoft Entra ID):
    object id   `http://schemas.microsoft.com/identity/claims/objectidentifier` or `oid`; else X-MS-CLIENT-PRINCIPAL-ID
    app roles   claims of type `role_typ` (Entra: `roles`) -> Role enum values; unknown role strings are dropped,
                never guessed. No roles -> a principal with no roles (authz then denies everything)
    groups      `groups` claims (Entra group object ids), mapped with PG_GROUP_MAP (JSON {object id: ACL group name});
                ids without a mapping are kept as they are (they match no document ACL)
    kind        `service` for application (daemon) tokens: `idtyp` = app, or a token with no delegated scope (`scp`)
                and no user claims; `agent` when the app role `agent` is present; otherwise `user`
    site        claim `site`, `pg_site` or a directory extension `extension_<appid>_site` (or the claim named in
                PG_SITE_CLAIM); otherwise PG_DEFAULT_SITE; otherwise none (no site restriction)
Malformed headers (bad base64, bad JSON, wrong shape, too large) give None -> 401, never an exception.
"""
from __future__ import annotations

import base64
import binascii
import json
import os
from collections.abc import Callable, Mapping
from typing import Any, Optional

from .schemas import Principal, Role

DEV_HEADER = "X-PG-Principal"
EASY_AUTH_PRINCIPAL = "X-MS-CLIENT-PRINCIPAL"
EASY_AUTH_PRINCIPAL_ID = "X-MS-CLIENT-PRINCIPAL-ID"
EASY_AUTH_PRINCIPAL_NAME = "X-MS-CLIENT-PRINCIPAL-NAME"
EASY_AUTH_HEADERS = (EASY_AUTH_PRINCIPAL, EASY_AUTH_PRINCIPAL_ID, EASY_AUTH_PRINCIPAL_NAME, "X-MS-CLIENT-PRINCIPAL-IDP")

AUTH_MODES = ("dev-header", "easy-auth", "service", "none")
MAX_HEADER_BYTES = 32_768

OID_CLAIMS = ("http://schemas.microsoft.com/identity/claims/objectidentifier", "oid")
ROLE_CLAIMS = ("roles", "http://schemas.microsoft.com/ws/2008/06/identity/claims/role")
GROUP_CLAIMS = ("groups", "http://schemas.microsoft.com/ws/2008/06/identity/claims/groups")
SCOPE_CLAIMS = ("scp", "http://schemas.microsoft.com/identity/claims/scope")
USER_CLAIMS = ("upn", "preferred_username", "unique_name", "email", "name",
               "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/upn",
               "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/emailaddress")
NAME_CLAIMS = ("name", "preferred_username", "upn", "http://schemas.xmlsoap.org/ws/2005/05/identity/claims/name")
SITE_CLAIMS = ("site", "pg_site")

Directory = Callable[[str], Optional[Principal]]


def auth_mode(settings: Any = None) -> str:
    """The effective PG_AUTH_MODE (see module docstring)."""
    env = (getattr(settings, "env", None) or os.environ.get("PG_ENV") or "dev").lower()
    raw = getattr(settings, "auth_mode", None) or os.environ.get("PG_AUTH_MODE") or ""
    mode = raw.strip().lower() or ("dev-header" if env == "dev" else "easy-auth")
    if mode == "entra":
        mode = "easy-auth"
    return mode if mode in AUTH_MODES else "none"


def _lower(headers: Any) -> dict[str, str]:
    try:
        items = headers.items() if hasattr(headers, "items") else []
        return {str(k).lower(): str(v) for k, v in items}
    except Exception:
        return {}


def _directory_lookup(pid: str) -> Optional[Principal]:
    from . import world

    return world.principals().get(pid)


def _group_map() -> dict[str, str]:
    raw = os.environ.get("PG_GROUP_MAP", "").strip()
    if not raw:
        return {}
    try:
        m = json.loads(raw)
    except ValueError:
        return {}           # a broken map grants nothing extra: unmapped ids match no document ACL
    return {str(k): str(v) for k, v in m.items()} if isinstance(m, dict) else {}


def decode_client_principal(value: str) -> Optional[dict[str, Any]]:
    """Base64 JSON of X-MS-CLIENT-PRINCIPAL -> dict with a `claims` list, or None if anything is wrong."""
    if not value or len(value) > MAX_HEADER_BYTES:
        return None
    try:
        s = value.strip()
        s += "=" * (-len(s) % 4)
        raw = base64.b64decode(s, validate=True) if "-" not in s and "_" not in s else base64.urlsafe_b64decode(s)
        data = json.loads(raw.decode("utf-8"))
    except (binascii.Error, ValueError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("claims"), list):
        return None
    for c in data["claims"]:
        if not isinstance(c, dict) or not isinstance(c.get("typ"), str) or not isinstance(c.get("val"), str):
            return None
    return data


def principal_from_client_principal(data: dict[str, Any], *, principal_id: str = "", principal_name: str = "") -> Optional[Principal]:
    """Map decoded Easy Auth claims to a Principal (see the claim mapping in the module docstring)."""
    claims: list[tuple[str, str]] = [(c["typ"], c["val"]) for c in data.get("claims", [])]

    def values(types: tuple[str, ...]) -> list[str]:
        return [v for t, v in claims if t in types]

    def first(types: tuple[str, ...]) -> str:
        vs = values(types)
        return vs[0] if vs else ""

    oid = first(OID_CLAIMS) or principal_id.strip()
    if not oid:
        return None
    role_types = tuple({*ROLE_CLAIMS, *([data["role_typ"]] if isinstance(data.get("role_typ"), str) and data["role_typ"] else [])})
    roles: list[Role] = []
    for r in values(role_types):
        try:
            role = Role(r)
        except ValueError:
            continue                                  # unknown app role: ignored, never mapped to a guess
        if role not in roles:
            roles.append(role)
    gmap = _group_map()
    groups: list[str] = []
    for g in values(GROUP_CLAIMS):
        name = gmap.get(g, g)
        if name not in groups:
            groups.append(name)
    site_types = SITE_CLAIMS + ((os.environ["PG_SITE_CLAIM"],) if os.environ.get("PG_SITE_CLAIM") else ())
    site = first(site_types) or next((v for t, v in claims if t.startswith("extension_") and t.endswith("_site")), "")
    site = site or os.environ.get("PG_DEFAULT_SITE", "") or None
    app_token = first(("idtyp",)) == "app" or (not values(SCOPE_CLAIMS) and not values(USER_CLAIMS))
    kind = "agent" if Role.AGENT in roles else ("service" if app_token else "user")
    name = principal_name or first(NAME_CLAIMS)
    try:
        return Principal(id=oid, name=name[:200], roles=roles, groups=groups, site=site, kind=kind)  # type: ignore[arg-type]
    except Exception:
        return None


def principal_from_easy_auth(headers: Mapping[str, str] | Any) -> Optional[Principal]:
    """Build the caller from the headers that Azure built-in authentication injects. None if absent or malformed."""
    h = _lower(headers)
    data = decode_client_principal(h.get(EASY_AUTH_PRINCIPAL.lower(), ""))
    if data is None:
        return None
    return principal_from_client_principal(data, principal_id=h.get(EASY_AUTH_PRINCIPAL_ID.lower(), ""),
                                           principal_name=h.get(EASY_AUTH_PRINCIPAL_NAME.lower(), ""))


def principal_from_dev_header(headers: Mapping[str, str] | Any, directory: Optional[Directory] = None) -> Optional[Principal]:
    """DEV ONLY: `X-PG-Principal: <id>` -> the reference principal with that id (None if missing or unknown)."""
    pid = _lower(headers).get(DEV_HEADER.lower(), "").strip()
    if not pid:
        return None
    try:
        return (directory or _directory_lookup)(pid)
    except Exception:
        return None


def service_principal(directory: Optional[Directory] = None) -> Optional[Principal]:
    """`service` mode: the directory entry named in PG_SERVICE_PRINCIPAL, only if it is of kind "service"."""
    pid = os.environ.get("PG_SERVICE_PRINCIPAL", "").strip()
    if not pid:
        return None
    try:
        p = (directory or _directory_lookup)(pid)
    except Exception:
        return None
    return p if p is not None and p.kind == "service" else None


def resolve_principal(headers: Mapping[str, str] | Any, settings: Any = None, *,
                      directory: Optional[Directory] = None) -> Optional[Principal]:
    """The caller according to PG_AUTH_MODE, or None (-> 401). Never raises."""
    try:
        mode = auth_mode(settings)
        env = (getattr(settings, "env", None) or os.environ.get("PG_ENV") or "dev").lower()
        if mode == "easy-auth":
            return principal_from_easy_auth(headers)
        if mode == "dev-header" and env == "dev":
            return principal_from_dev_header(headers, directory)
        if mode == "service":
            return service_principal(directory)
        return None
    except Exception:
        return None


def encode_client_principal(claims: list[dict[str, str]], *, auth_typ: str = "aad", role_typ: str = "roles",
                            name_typ: str = "name") -> str:
    """Build an X-MS-CLIENT-PRINCIPAL value (tests and local experiments only; in Azure the platform sets it)."""
    body = {"auth_typ": auth_typ, "claims": claims, "name_typ": name_typ, "role_typ": role_typ}
    return base64.b64encode(json.dumps(body).encode("utf-8")).decode("ascii")
