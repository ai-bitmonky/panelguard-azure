"""Settings read from environment variables. No secrets live here: Azure access is keyless (Entra ID)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


def repo_root() -> Path:
    """The repository root (the folder that holds pyproject.toml)."""
    env = os.environ.get("PG_REPO_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for p in here.parents:
        if (p / "pyproject.toml").exists() and (p / "src").is_dir():
            return p
    return here.parents[2]


def _env(name: str, default: str | None = None) -> str | None:
    v = os.environ.get(name)
    return v if v not in (None, "") else default


@dataclass(frozen=True)
class Settings:
    env: str = "dev"
    data_dir: Path = field(default_factory=lambda: repo_root() / "data" / "world")
    llm: str = "stub"                                  # "stub" | "azure"
    knowledge: str = "auto"                            # "auto" | "baseline"
    azure_openai_endpoint: str | None = None
    azure_openai_chat_deployment: str | None = None
    azure_openai_embed_deployment: str | None = None
    azure_openai_api_version: str = "2024-10-21"
    azure_search_endpoint: str | None = None
    azure_search_index: str | None = None
    applicationinsights_connection_string: str | None = None
    state_dir: Path = field(default_factory=lambda: Path(".state"))
    audit_path: Path = field(default_factory=lambda: Path(".audit") / "audit.jsonl")
    trace_dir: Path = field(default_factory=lambda: Path(".traces"))
    auth_mode: str | None = None                       # PG_AUTH_MODE: dev-header | easy-auth | none (see pg_common.entra)

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            env=_env("PG_ENV", "dev"),
            data_dir=Path(_env("PG_DATA_DIR", str(repo_root() / "data" / "world"))),
            llm=(_env("PG_LLM", "stub") or "stub").lower(),
            knowledge=(_env("PG_KNOWLEDGE", "auto") or "auto").lower(),
            azure_openai_endpoint=_env("AZURE_OPENAI_ENDPOINT"),
            azure_openai_chat_deployment=_env("AZURE_OPENAI_CHAT_DEPLOYMENT"),
            azure_openai_embed_deployment=_env("AZURE_OPENAI_EMBED_DEPLOYMENT"),
            azure_openai_api_version=_env("AZURE_OPENAI_API_VERSION", "2024-10-21"),
            azure_search_endpoint=_env("AZURE_SEARCH_ENDPOINT"),
            azure_search_index=_env("AZURE_SEARCH_INDEX"),
            applicationinsights_connection_string=_env("APPLICATIONINSIGHTS_CONNECTION_STRING"),
            state_dir=Path(_env("PG_STATE_DIR", ".state")),
            audit_path=Path(_env("PG_AUDIT_PATH", str(Path(".audit") / "audit.jsonl"))),
            trace_dir=Path(_env("PG_TRACE_DIR", ".traces")),
            auth_mode=_env("PG_AUTH_MODE"),
        )


def get_settings() -> Settings:
    """Fresh settings each call (cheap), so tests can change env vars with monkeypatch."""
    return Settings.from_env()
