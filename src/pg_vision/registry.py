"""Model registry: versions, stages, promotion and rollback - with authorisation and an audit record for every change.

Stages: candidate -> shadow -> canary -> production ; a replaced production model -> archived ; rollback makes the
previous production model production again and archives the bad one.

  LocalFileRegistry  ./registry/<name>/<version>/{model.onnx, record.json, golden.npz} + ./registry/<name>/stages.json
  AzureMLRegistry    the same operations on the Azure ML / MLflow model registry (aliases + tags), lazily imported

Authorisation is a callable (principal, action, resource) -> None that raises PermissionError. The default is
pg_common.authz.require: the ML engineer registers, the quality engineer promotes (four-eyes), QE/ML/admin may roll back.
"""
from __future__ import annotations

import json
import os
import shutil
import threading
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional, Protocol

from pg_common.schemas import AuditEvent, ModelRecord, ModelStage, Principal

from ._compat import record_audit, require

ORDER = [ModelStage.CANDIDATE, ModelStage.SHADOW, ModelStage.CANARY, ModelStage.PRODUCTION]
Authorize = Callable[..., Any]


class RegistryError(RuntimeError):
    pass


class ModelRegistry(Protocol):
    def register(self, bundle_dir: str | Path, principal: Optional[Principal]) -> ModelRecord: ...
    def get(self, name: str, version: str) -> ModelRecord: ...
    def list(self, name: str) -> list[ModelRecord]: ...
    def promote(self, name: str, version: str, to: ModelStage, principal: Optional[Principal], reason: str = "") -> ModelRecord: ...
    def rollback(self, name: str, principal: Optional[Principal], reason: str = "") -> ModelRecord: ...
    def production(self, name: str) -> Optional[ModelRecord]: ...


def _audit(principal: Optional[Principal], action: str, resource: str, decision: str, reason: str, detail: dict) -> None:
    record_audit(AuditEvent(actor_id=principal.id if principal else "anonymous",
                            actor_kind=principal.kind if principal else "user", action=action, resource=resource,
                            decision=decision, reason=reason, detail=detail))


def _check_transition(cur: ModelStage, to: ModelStage) -> None:
    if cur in (ModelStage.ARCHIVED, ModelStage.REJECTED):
        raise RegistryError(f"cannot promote a model in stage {cur.value}")
    if to not in ORDER[1:]:
        raise RegistryError(f"promotion target must be shadow, canary or production, not {to.value}")
    if ORDER.index(to) != ORDER.index(cur) + 1:
        raise RegistryError(f"promotion must go one step at a time: {cur.value} -> {ORDER[ORDER.index(cur) + 1].value if cur in ORDER[:-1] else '-'}")


class LocalFileRegistry:
    def __init__(self, root: str | Path = "registry", authorize: Optional[Authorize] = None) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.authorize = authorize or require
        self._lock = threading.Lock()

    # ------------------------------------------------------------------ files
    def _dir(self, name: str, version: str) -> Path:
        return self.root / name / str(version)

    def _stages_path(self, name: str) -> Path:
        return self.root / name / "stages.json"

    def _stages(self, name: str) -> dict:
        p = self._stages_path(name)
        return json.loads(p.read_text()) if p.exists() else {"versions": {}, "production_history": [], "events": []}

    def _save_stages(self, name: str, st: dict) -> None:
        p = self._stages_path(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(st, indent=1))
        tmp.replace(p)                                    # atomic on the same file system

    def _write_record(self, rec: ModelRecord) -> None:
        (self._dir(rec.name, rec.version) / "record.json").write_text(rec.model_dump_json(indent=1))

    # ------------------------------------------------------------------ operations
    def register(self, bundle_dir: str | Path, principal: Optional[Principal]) -> ModelRecord:
        bundle = Path(bundle_dir)
        rec = ModelRecord.model_validate_json((bundle / "record.json").read_text())
        res = f"model/{rec.name}/{rec.version}"
        self.authorize(principal, "model.register", res)
        with self._lock:
            d = self._dir(rec.name, rec.version)
            if d.exists():
                raise RegistryError(f"{res} already exists: versions are immutable, register a new version")
            from .export import sha256_file

            if rec.onnx_sha256 and sha256_file(bundle / "model.onnx") != rec.onnx_sha256:
                raise RegistryError("model.onnx does not match the sha256 in record.json")
            shutil.copytree(bundle, d)
            rec = rec.model_copy(update={"stage": ModelStage.CANDIDATE})
            self._write_record(rec)
            st = self._stages(rec.name)
            st["versions"][rec.version] = ModelStage.CANDIDATE.value
            st["events"].append({"at": _now(), "op": "register", "version": rec.version, "by": principal.id if principal else None})
            self._save_stages(rec.name, st)
        _audit(principal, "registry.register", res, "allow", "registered as candidate", {"onnx_sha256": rec.onnx_sha256})
        return rec

    def get(self, name: str, version: str) -> ModelRecord:
        p = self._dir(name, version) / "record.json"
        if not p.exists():
            raise RegistryError(f"model/{name}/{version} not found")
        rec = ModelRecord.model_validate_json(p.read_text())
        stage = self._stages(name)["versions"].get(str(version))
        return rec.model_copy(update={"stage": ModelStage(stage)}) if stage else rec

    def path(self, name: str, version: str) -> Path:
        return self._dir(name, version)

    def list(self, name: str) -> list[ModelRecord]:
        st = self._stages(name)
        return [self.get(name, v) for v in sorted(st["versions"], key=_vkey)]

    def by_stage(self, name: str, stage: ModelStage) -> Optional[ModelRecord]:
        for v, s in self._stages(name)["versions"].items():
            if s == stage.value:
                return self.get(name, v)
        return None

    def production(self, name: str) -> Optional[ModelRecord]:
        return self.by_stage(name, ModelStage.PRODUCTION)

    def promote(self, name: str, version: str, to: ModelStage, principal: Optional[Principal], reason: str = "",
                gate_report: Optional[dict] = None) -> ModelRecord:
        """One step up. Promotion to production needs a PASSED release-gate report (gates.release_gate)."""
        res = f"model/{name}/{version}"
        self.authorize(principal, "model.promote", res, detail={"to": to.value})
        with self._lock:
            st = self._stages(name)
            cur = ModelStage(st["versions"].get(str(version), "missing")) if str(version) in st["versions"] else None
            if cur is None:
                raise RegistryError(f"{res} not found")
            _check_transition(cur, to)
            if to == ModelStage.PRODUCTION and not (gate_report and gate_report.get("passed")):
                _audit(principal, "registry.promote", res, "deny", "no passed release-gate report", {})
                raise RegistryError("promotion to production requires a passed release-gate report")
            for v, s in list(st["versions"].items()):           # one model per stage: the old occupant steps aside
                if s == to.value and v != str(version):
                    st["versions"][v] = ModelStage.ARCHIVED.value
            if to == ModelStage.PRODUCTION:
                st["production_history"].append(str(version))
            st["versions"][str(version)] = to.value
            st["events"].append({"at": _now(), "op": "promote", "version": str(version), "to": to.value,
                                 "by": principal.id if principal else None, "reason": reason})
            self._save_stages(name, st)
            rec = self.get(name, version)
            if to == ModelStage.PRODUCTION:
                rec = rec.model_copy(update={"approved_by": principal.id if principal else None,
                                             "approved_at": datetime.now(timezone.utc)})
                self._write_record(rec)
        _audit(principal, "registry.promote", res, "allow", reason or f"promoted to {to.value}", {"to": to.value})
        return rec

    def rollback(self, name: str, principal: Optional[Principal], reason: str = "") -> ModelRecord:
        """Previous production model becomes production again; the current (bad) one is archived."""
        res = f"model/{name}"
        self.authorize(principal, "model.rollback", res, detail={"reason": reason})
        with self._lock:
            st = self._stages(name)
            hist = st["production_history"]
            if len(hist) < 2:
                raise RegistryError("no previous production model to roll back to")
            bad, prev = hist[-1], hist[-2]
            st["versions"][bad] = ModelStage.ARCHIVED.value
            st["versions"][prev] = ModelStage.PRODUCTION.value
            st["production_history"] = hist[:-1]
            st["events"].append({"at": _now(), "op": "rollback", "from": bad, "to": prev,
                                 "by": principal.id if principal else None, "reason": reason})
            self._save_stages(name, st)
        _audit(principal, "registry.rollback", res, "allow", reason or "rollback", {"from": bad, "to": prev})
        return self.get(name, prev)

    def events(self, name: str) -> list[dict]:
        return self._stages(name)["events"]


def _vkey(v: str):
    return (0, int(v)) if str(v).isdigit() else (1, str(v))


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class AzureMLRegistry:
    """Adapter for the Azure ML workspace model registry through MLflow (azureml:// tracking URI).

    Stage = MLflow model-version ALIAS ('shadow', 'canary', 'production') + a 'stage' tag; history in a tag.
    `client` is an mlflow.MlflowClient (created lazily; tests pass a fake with the same methods).
    The ONNX bundle is uploaded as the model version's artifacts by `log_bundle` (needs an active MLflow run).
    """

    def __init__(self, client: Any = None, authorize: Optional[Authorize] = None) -> None:
        self._client = client
        self.authorize = authorize or require

    @property
    def client(self):
        if self._client is None:
            from mlflow import MlflowClient  # lazy: only on Azure ML / when configured

            self._client = MlflowClient()
        return self._client

    def register(self, bundle_dir: str | Path, principal: Optional[Principal], source_uri: Optional[str] = None) -> ModelRecord:
        rec = ModelRecord.model_validate_json((Path(bundle_dir) / "record.json").read_text())
        self.authorize(principal, "model.register", f"model/{rec.name}")
        try:
            self.client.get_registered_model(rec.name)
        except Exception:
            self.client.create_registered_model(rec.name)
        mv = self.client.create_model_version(rec.name, source_uri or str(bundle_dir),
                                              tags={"stage": "candidate", "onnx_sha256": rec.onnx_sha256 or "",
                                                    "dataset_version": rec.dataset_version})
        _audit(principal, "registry.register", f"model/{rec.name}/{mv.version}", "allow", "azureml register", {})
        return rec.model_copy(update={"version": str(mv.version), "stage": ModelStage.CANDIDATE})

    def _stage(self, name: str, version: str) -> ModelStage:
        mv = self.client.get_model_version(name, str(version))
        return ModelStage((getattr(mv, "tags", {}) or {}).get("stage", "candidate"))

    def get(self, name: str, version: str) -> ModelRecord:
        mv = self.client.get_model_version(name, str(version))
        tags = getattr(mv, "tags", {}) or {}
        return ModelRecord(name=name, version=str(version), stage=ModelStage(tags.get("stage", "candidate")),
                           dataset_version=tags.get("dataset_version", "unknown"), onnx_sha256=tags.get("onnx_sha256"))

    def list(self, name: str) -> list[ModelRecord]:
        return [self.get(name, mv.version) for mv in self.client.search_model_versions(f"name='{name}'")]

    def production(self, name: str) -> Optional[ModelRecord]:
        try:
            mv = self.client.get_model_version_by_alias(name, "production")
        except Exception:
            return None
        return self.get(name, mv.version)

    def promote(self, name: str, version: str, to: ModelStage, principal: Optional[Principal], reason: str = "",
                gate_report: Optional[dict] = None) -> ModelRecord:
        self.authorize(principal, "model.promote", f"model/{name}/{version}", detail={"to": to.value})
        _check_transition(self._stage(name, version), to)
        if to == ModelStage.PRODUCTION and not (gate_report and gate_report.get("passed")):
            raise RegistryError("promotion to production requires a passed release-gate report")
        try:
            old = self.client.get_model_version_by_alias(name, to.value)
            if str(old.version) != str(version):
                self.client.set_model_version_tag(name, old.version, "stage", ModelStage.ARCHIVED.value)
                if to == ModelStage.PRODUCTION:
                    self.client.set_model_version_tag(name, version, "previous_production", str(old.version))
        except Exception:
            pass
        self.client.set_registered_model_alias(name, to.value, str(version))
        self.client.set_model_version_tag(name, str(version), "stage", to.value)
        _audit(principal, "registry.promote", f"model/{name}/{version}", "allow", reason or to.value, {"to": to.value})
        return self.get(name, version)

    def rollback(self, name: str, principal: Optional[Principal], reason: str = "") -> ModelRecord:
        self.authorize(principal, "model.rollback", f"model/{name}", detail={"reason": reason})
        cur = self.client.get_model_version_by_alias(name, "production")
        prev = (getattr(cur, "tags", {}) or {}).get("previous_production")
        if not prev:
            raise RegistryError("no previous production model recorded")
        self.client.set_model_version_tag(name, cur.version, "stage", ModelStage.ARCHIVED.value)
        self.client.set_registered_model_alias(name, "production", str(prev))
        self.client.set_model_version_tag(name, str(prev), "stage", ModelStage.PRODUCTION.value)
        _audit(principal, "registry.rollback", f"model/{name}", "allow", reason or "rollback", {"from": cur.version, "to": prev})
        return self.get(name, prev)


def _pipeline_principal() -> Principal:
    """The training pipeline's own identity (Azure: its managed identity holds ONLY the ml_engineer app role:
    it may register candidates, never promote)."""
    from pg_common.schemas import Role

    return Principal(id=os.environ.get("PG_PIPELINE_PRINCIPAL", "svc.training-pipeline"), roles=[Role.ML_ENGINEER],
                     kind="service")


def main(argv: list[str] | None = None) -> None:
    import argparse

    ap = argparse.ArgumentParser(description="Register a model bundle as a CANDIDATE (promotion is a human step).")
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--registry", default="local", help="'local' (./registry) or 'azureml' (MLflow registry of the workspace)")
    ap.add_argument("--root", default="registry")
    ap.add_argument("--gate-report", default=None, help="refuse to register when this gate report did not pass")
    a = ap.parse_args(argv)
    if a.gate_report and not json.loads(Path(a.gate_report).read_text()).get("passed"):
        raise SystemExit("release gate failed: not registering")
    reg = AzureMLRegistry() if a.registry == "azureml" else LocalFileRegistry(a.root)
    rec = reg.register(a.bundle, _pipeline_principal())
    print(json.dumps({"name": rec.name, "version": rec.version, "stage": rec.stage.value}))


if __name__ == "__main__":
    main()
