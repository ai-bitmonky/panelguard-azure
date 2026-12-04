"""In-repo Skill registry: name -> versions, each with a status (draft / approved / deprecated), the reviewer and the
fingerprint of what was reviewed. In Azure this role is played by a governed catalogue (for example Azure API Center for
tools/agents, or a reviewed folder in the GitHub repo protected by CODEOWNERS + branch protection).

Lifecycle rules enforced here (in code, audited):
  * a new version must be a higher semantic version than every registered version of the same skill;
  * approve() needs the skill owner or a quality engineer, and never the author of that version (four-eyes);
  * approve() refuses when the folder changed after registration (fingerprint mismatch);
  * a version-bump approval can require a passed regression gate (see regression.version_gate).
"""
from __future__ import annotations

import json
import threading
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Union

from pg_common import audit
from pg_common.schemas import AuditEvent, Principal, Role

from .loader import SkillPackage, parse_semver

DRAFT, APPROVED, DEPRECATED = "draft", "approved", "deprecated"


@dataclass
class SkillVersionRecord:
    name: str
    version: str
    owner: str
    author: str
    fingerprint: str
    path: str
    status: str = DRAFT
    registered_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[str] = None
    gate: Optional[dict] = None
    notes: str = ""


class RegistryError(ValueError):
    pass


class SkillRegistry:
    def __init__(self, path: Union[str, Path, None] = None) -> None:
        self.path = Path(path) if path else None
        self._lock = threading.Lock()
        self._data: dict[str, dict[str, SkillVersionRecord]] = {}
        if self.path and self.path.exists():
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            self._data = {n: {v: SkillVersionRecord(**r) for v, r in vs.items()} for n, vs in raw.items()}

    # ------------------------------------------------------------------ persistence
    def _save(self) -> None:
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self.path.write_text(json.dumps({n: {v: asdict(r) for v, r in vs.items()} for n, vs in self._data.items()},
                                            indent=2, sort_keys=True), encoding="utf-8")

    def _audit(self, actor: Principal, action: str, rec: SkillVersionRecord, decision: str, reason: str) -> None:
        audit.record(AuditEvent(actor_id=actor.id, actor_kind=actor.kind, action=action,
                                resource=f"skill/{rec.name}/{rec.version}", decision=decision, reason=reason,  # type: ignore[arg-type]
                                detail={"fingerprint": rec.fingerprint}))

    # ------------------------------------------------------------------ operations
    def register(self, pkg: SkillPackage, by: Principal) -> SkillVersionRecord:
        with self._lock:
            versions = self._data.setdefault(pkg.name, {})
            if versions and parse_semver(pkg.version) <= max(parse_semver(v) for v in versions):
                raise RegistryError(f"{pkg.name} {pkg.version} is not higher than registered versions {sorted(versions)}")
            entry = pkg.changelog_entry() or {}
            rec = SkillVersionRecord(name=pkg.name, version=pkg.version, owner=pkg.owner, author=entry.get("author", by.id),
                                     fingerprint=pkg.fingerprint(), path=str(pkg.path))
            versions[pkg.version] = rec
            self._save()
        self._audit(by, "skill.register", rec, "allow", f"registered as draft by {by.id}")
        return rec

    def approve(self, name: str, version: str, reviewer: Principal, pkg: Optional[SkillPackage] = None,
                gate: Optional[dict] = None, require_gate: bool = False) -> SkillVersionRecord:
        rec = self.record(name, version)

        def deny(reason: str) -> None:
            self._audit(reviewer, "skill.approve", rec, "deny", reason)
            raise PermissionError(reason)

        if reviewer.id != rec.owner and Role.QUALITY_ENGINEER not in reviewer.roles:
            deny(f"{reviewer.id} is neither the owner ({rec.owner}) nor a quality engineer")
        if reviewer.kind != "user":
            deny("only a person can approve a skill version")
        if reviewer.id == rec.author:
            deny("four-eyes rule: the author of a version cannot approve it")
        if pkg is not None and pkg.fingerprint() != rec.fingerprint:
            deny("the skill folder changed after registration: register a new version")
        if require_gate and not (gate and gate.get("passed")):
            deny("regression gate missing or failed")
        with self._lock:
            rec.status, rec.reviewed_by = APPROVED, reviewer.id
            rec.reviewed_at, rec.gate = datetime.now(timezone.utc).isoformat(), gate
            self._save()
        self._audit(reviewer, "skill.approve", rec, "allow", "owner review passed")
        return rec

    def deprecate(self, name: str, version: str, by: Principal, notes: str = "") -> SkillVersionRecord:
        rec = self.record(name, version)
        if by.id != rec.owner and Role.QUALITY_ENGINEER not in by.roles:
            self._audit(by, "skill.deprecate", rec, "deny", "only the owner or a quality engineer may deprecate")
            raise PermissionError("only the owner or a quality engineer may deprecate")
        with self._lock:
            rec.status, rec.notes = DEPRECATED, notes
            self._save()
        self._audit(by, "skill.deprecate", rec, "allow", notes or "deprecated")
        return rec

    # ------------------------------------------------------------------ queries
    def record(self, name: str, version: str) -> SkillVersionRecord:
        try:
            return self._data[name][version]
        except KeyError:
            raise RegistryError(f"{name} {version} is not registered") from None

    def versions(self, name: str) -> list[SkillVersionRecord]:
        return sorted(self._data.get(name, {}).values(), key=lambda r: parse_semver(r.version))

    def status(self, name: str, version: str) -> Optional[str]:
        r = self._data.get(name, {}).get(version)
        return r.status if r else None

    def latest_approved(self, name: str) -> Optional[SkillVersionRecord]:
        ok = [r for r in self.versions(name) if r.status == APPROVED]
        return ok[-1] if ok else None

    def table(self) -> list[dict]:
        return [asdict(r) for n in sorted(self._data) for r in self.versions(n)]
