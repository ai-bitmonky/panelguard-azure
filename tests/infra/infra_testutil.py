"""Helpers shared by the infra tests. Pure Python; external tools are optional and looked up on PATH."""
from __future__ import annotations

import os
import shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
INFRA = ROOT / "infra"
GITHUB = ROOT / ".github"
EDGE = INFRA / "edge"


def tool(name: str) -> str | None:
    """Path of an external CLI: env override <NAME>_PATH, then PATH, then ~/.azure/bin (where `az bicep install` puts bicep)."""
    env = os.environ.get(f"{name.upper()}_PATH")
    if env and Path(env).exists():
        return env
    found = shutil.which(name)
    if found:
        return found
    az_bin = Path.home() / ".azure" / "bin" / name
    return str(az_bin) if az_bin.exists() else None


class _Loader(yaml.SafeLoader):
    """SafeLoader that keeps the GitHub Actions key `on` as the string 'on' (YAML 1.1 would make it True)."""


for ch in "oOyYnN":
    _Loader.yaml_implicit_resolvers[ch] = [
        (tag, rx) for tag, rx in _Loader.yaml_implicit_resolvers.get(ch, []) if tag != "tag:yaml.org,2002:bool"
    ]
_Loader.add_implicit_resolver(
    "tag:yaml.org,2002:bool", __import__("re").compile(r"^(?:true|True|TRUE|false|False|FALSE)$"), list("tTfF")
)


def load_yaml_all(path: Path) -> list:
    with path.open(encoding="utf-8") as f:
        return [d for d in yaml.load_all(f, Loader=_Loader) if d is not None]


def load_yaml(path: Path):
    docs = load_yaml_all(path)
    assert len(docs) == 1, f"{path} should hold one YAML document"
    return docs[0]


def front_matter(path: Path) -> dict:
    """YAML front matter of a Markdown file ('---' ... '---' at the top)."""
    text = path.read_text(encoding="utf-8")
    assert text.startswith("---\n"), f"{path} has no front matter"
    end = text.index("\n---", 4)
    return yaml.safe_load(text[4:end]) or {}
