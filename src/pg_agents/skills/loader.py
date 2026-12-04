"""Discover and validate Skill folders.

A Skill folder follows the open Agent Skills layout (SKILL.md with YAML front matter: `name`, `description`; optional
`license`, `compatibility`, `metadata`, `allowed-tools`), so GitHub Copilot can load the same folder from `.github/skills/`.
PanelGuard adds lifecycle files that Copilot ignores:
    skill.yaml                 version (semver), owner, required_role, allowed_tools, approval_required, triggers, limits,
                               settings, entrypoint, changelog
    schemas/input.schema.json  JSON schema of the input
    schemas/output.schema.json JSON schema of the output
    scripts/run.py             code binding: run(inputs, gate, settings, context) -> dict
    tests/cases.jsonl          regression cases (triggers that must / must not fire, expected output properties)
"""
from __future__ import annotations

import copy
import hashlib
import importlib.util
import json
import re
import sys
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional, Union

import yaml

from pg_common.config import repo_root
from pg_common.schemas import Role

from ..guardrails.policy import ACTION_CLASS, CONSEQUENTIAL

NAME_RE = re.compile(r"^(?!-)(?!.*--)[a-z0-9-]{1,64}(?<!-)$")
SEMVER_RE = r"^(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)$"

META_SCHEMA: dict = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "PanelGuard skill.yaml",
    "type": "object",
    "additionalProperties": False,
    "required": ["name", "version", "owner", "required_role", "allowed_tools", "approval_required", "action_class",
                 "entrypoint", "triggers", "limits", "changelog"],
    "properties": {
        "name": {"type": "string", "pattern": NAME_RE.pattern},
        "version": {"type": "string", "pattern": SEMVER_RE},
        "owner": {"type": "string", "minLength": 1},
        "required_role": {"type": "array", "minItems": 1, "items": {"enum": [r.value for r in Role]}},
        "allowed_tools": {"type": "array", "items": {"enum": sorted(ACTION_CLASS)}, "uniqueItems": True},
        "approval_required": {"type": "boolean"},
        "approver_roles": {"type": "array", "items": {"enum": [r.value for r in Role]}},
        "action_class": {"enum": ["read", "propose", "consequential"]},
        "entrypoint": {"type": "string", "pattern": r"^scripts/[A-Za-z0-9_/]+\.py:[A-Za-z_][A-Za-z0-9_]*$"},
        "triggers": {
            "type": "object", "additionalProperties": False, "required": ["use_when_any", "do_not_use_when_any"],
            "properties": {
                "use_when_any": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 3}},
                "do_not_use_when_any": {"type": "array", "minItems": 1, "items": {"type": "string", "minLength": 3}},
                "requires_entity": {"type": "boolean"},
            },
        },
        "limits": {"type": "object", "additionalProperties": False,
                   "properties": {"max_tool_calls": {"type": "integer", "minimum": 1, "maximum": 20},
                                  "max_latency_ms": {"type": "number", "exclusiveMinimum": 0}}},
        "settings": {"type": "object"},
        "changelog": {"type": "array", "minItems": 1, "items": {
            "type": "object", "additionalProperties": False, "required": ["version", "date", "author", "summary"],
            "properties": {"version": {"type": "string", "pattern": SEMVER_RE}, "date": {"type": "string"},
                           "author": {"type": "string"}, "summary": {"type": "string", "minLength": 5}}}},
    },
}


class SkillValidationError(ValueError):
    def __init__(self, path: Union[str, Path], problems: list[str]) -> None:
        super().__init__(f"skill at {path} is invalid: " + "; ".join(problems))
        self.problems = problems


@dataclass
class SkillPackage:
    path: Path
    front_matter: dict
    body: str
    meta: dict
    input_schema: dict
    output_schema: dict
    cases: list[dict] = field(default_factory=list)

    name = property(lambda self: self.meta["name"])
    version = property(lambda self: self.meta["version"])
    owner = property(lambda self: self.meta["owner"])
    description = property(lambda self: self.front_matter.get("description", ""))
    allowed_tools = property(lambda self: list(self.meta.get("allowed_tools", [])))
    required_roles = property(lambda self: [Role(r) for r in self.meta.get("required_role", [])])
    approval_required = property(lambda self: bool(self.meta.get("approval_required")))
    triggers = property(lambda self: self.meta.get("triggers", {}))
    settings = property(lambda self: dict(self.meta.get("settings") or {}))
    limits = property(lambda self: dict(self.meta.get("limits") or {}))

    def changelog_entry(self, version: Optional[str] = None) -> Optional[dict]:
        v = version or self.version
        return next((c for c in self.meta.get("changelog", []) if c["version"] == v), None)

    def fingerprint(self) -> str:
        """Content hash of what defines behaviour (metadata + schemas + SKILL.md + code)."""
        h = hashlib.sha256()
        h.update(json.dumps(self.meta, sort_keys=True).encode())
        h.update(json.dumps([self.input_schema, self.output_schema], sort_keys=True).encode())
        h.update(self.body.encode())
        script = self.path / self.meta["entrypoint"].split(":")[0]
        if script.exists():
            h.update(script.read_bytes())
        return h.hexdigest()[:16]

    def entrypoint(self) -> Callable[..., dict]:
        rel, fn = self.meta["entrypoint"].split(":")
        file = (self.path / rel).resolve()
        if self.path.resolve() not in file.parents:
            raise SkillValidationError(self.path, ["entrypoint must live inside the skill folder"])
        modname = f"_pg_skill_{self.name.replace('-', '_')}_{hashlib.md5(str(file).encode()).hexdigest()[:8]}"
        mod = sys.modules.get(modname)
        if mod is None:
            spec = importlib.util.spec_from_file_location(modname, file)
            mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
            sys.modules[modname] = mod
            spec.loader.exec_module(mod)  # type: ignore[union-attr]
        return getattr(mod, fn)


def parse_front_matter(text: str) -> tuple[dict, str]:
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if not m:
        raise ValueError("SKILL.md must start with YAML front matter between '---' lines")
    fm = yaml.safe_load(m.group(1)) or {}
    if not isinstance(fm, dict):
        raise ValueError("front matter must be a YAML mapping")
    return fm, m.group(2)


def front_matter_problems(fm: dict, folder_name: str) -> list[str]:
    """Agent Skills spec (agentskills.io/specification, checked 2026-12-02) + PanelGuard house rules."""
    p = []
    name, desc = fm.get("name"), fm.get("description")
    if not isinstance(name, str) or not NAME_RE.match(name):
        p.append("front matter 'name' must be 1-64 chars: a-z, 0-9, single hyphens, not at the start or end")
    elif name != folder_name:
        p.append(f"front matter name '{name}' must match the folder name '{folder_name}'")
    if not isinstance(desc, str) or not 1 <= len(desc) <= 1024:
        p.append("front matter 'description' must be 1-1024 characters")
    else:
        low = desc.lower()
        if "use when" not in low and "use this when" not in low:
            p.append("description must say when to use the skill ('Use when ...')")
        if "do not use" not in low and "don't use" not in low:
            p.append("description must say when NOT to use the skill ('Do not use ...')")
    allowed = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
    extra = set(fm) - allowed
    if extra:
        p.append(f"unknown front matter keys {sorted(extra)} (put lifecycle data in skill.yaml)")
    if "compatibility" in fm and not (isinstance(fm["compatibility"], str) and 1 <= len(fm["compatibility"]) <= 500):
        p.append("'compatibility' must be 1-500 characters")
    if "metadata" in fm and not (isinstance(fm["metadata"], dict) and all(isinstance(v, str) for v in fm["metadata"].values())):
        p.append("'metadata' must map strings to strings")
    return p


def meta_problems(meta: dict) -> list[str]:
    from jsonschema import Draft202012Validator

    p = [f"skill.yaml {'/'.join(str(x) for x in e.absolute_path) or '<root>'}: {e.message}"
         for e in Draft202012Validator(META_SCHEMA).iter_errors(meta)]
    if p:
        return p
    if not any(c["version"] == meta["version"] for c in meta["changelog"]):
        p.append(f"changelog has no entry for version {meta['version']}")
    risky = [t for t in meta["allowed_tools"] if ACTION_CLASS[t] == CONSEQUENTIAL]
    if risky and not meta["approval_required"]:
        p.append(f"tools {risky} are consequential: approval_required must be true")
    if meta["action_class"] == "read" and any(ACTION_CLASS[t] != "read" for t in meta["allowed_tools"]):
        p.append("action_class 'read' but allowed_tools include non-read tools")
    return p


def load_skill(path: Union[str, Path], meta_override: Union[dict, str, Path, None] = None) -> SkillPackage:
    """Load + validate one skill folder. meta_override replaces skill.yaml (used to load an older version's metadata)."""
    path = Path(path)
    problems: list[str] = []
    try:
        fm, body = parse_front_matter((path / "SKILL.md").read_text(encoding="utf-8"))
    except (OSError, ValueError, yaml.YAMLError) as e:
        raise SkillValidationError(path, [f"SKILL.md: {e}"]) from None
    problems += front_matter_problems(fm, path.name)
    try:
        if meta_override is None:
            meta = yaml.safe_load((path / "skill.yaml").read_text(encoding="utf-8"))
        elif isinstance(meta_override, dict):
            meta = copy.deepcopy(meta_override)
        else:
            meta = yaml.safe_load(Path(meta_override).read_text(encoding="utf-8"))
    except (OSError, yaml.YAMLError) as e:
        raise SkillValidationError(path, problems + [f"skill.yaml: {e}"]) from None
    if not isinstance(meta, dict):
        raise SkillValidationError(path, problems + ["skill.yaml must be a mapping"])
    problems += meta_problems(meta)
    if meta.get("name") != fm.get("name"):
        problems.append("skill.yaml name must equal the SKILL.md name")
    schemas = {}
    for k in ("input", "output"):
        try:
            schemas[k] = json.loads((path / "schemas" / f"{k}.schema.json").read_text(encoding="utf-8"))
            from jsonschema import Draft202012Validator

            Draft202012Validator.check_schema(schemas[k])
        except Exception as e:  # missing file, bad JSON or bad schema
            problems.append(f"schemas/{k}.schema.json: {type(e).__name__}: {str(e)[:120]}")
    if not problems and not (path / meta["entrypoint"].split(":")[0]).exists():
        problems.append(f"entrypoint file {meta['entrypoint'].split(':')[0]} not found")
    cases: list[dict] = []
    cf = path / "tests" / "cases.jsonl"
    if cf.exists():
        for i, line in enumerate(cf.read_text(encoding="utf-8").splitlines(), start=1):
            if line.strip():
                try:
                    cases.append(json.loads(line))
                except json.JSONDecodeError as e:
                    problems.append(f"tests/cases.jsonl line {i}: {e}")
    else:
        problems.append("tests/cases.jsonl is missing (every skill needs regression cases)")
    if problems:
        raise SkillValidationError(path, problems)
    return SkillPackage(path=path, front_matter=fm, body=body, meta=meta, input_schema=schemas["input"],
                        output_schema=schemas["output"], cases=cases)


def validate_skill(path: Union[str, Path]) -> list[str]:
    try:
        load_skill(path)
        return []
    except SkillValidationError as e:
        return e.problems


def skills_root() -> Path:
    return repo_root() / ".github" / "skills"


def discover_skills(root: Union[str, Path, None] = None) -> tuple[list[SkillPackage], dict[str, list[str]]]:
    """All valid skills under root (default .github/skills) and the problems of the invalid ones."""
    root = Path(root) if root else skills_root()
    ok, bad = [], {}
    for d in sorted(p for p in root.iterdir() if p.is_dir() and (p / "SKILL.md").exists()) if root.exists() else []:
        try:
            ok.append(load_skill(d))
        except SkillValidationError as e:
            bad[d.name] = e.problems
    return ok, bad


def parse_semver(v: str) -> tuple[int, int, int]:
    m = re.match(SEMVER_RE, v)
    if not m:
        raise ValueError(f"not a semantic version: {v!r}")
    return int(m.group(1)), int(m.group(2)), int(m.group(3))


def as_dict(pkg: SkillPackage) -> dict[str, Any]:
    return {"name": pkg.name, "version": pkg.version, "owner": pkg.owner, "path": str(pkg.path),
            "fingerprint": pkg.fingerprint(), "allowed_tools": pkg.allowed_tools}
