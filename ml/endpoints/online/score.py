"""Azure ML managed online endpoint scoring script.

It runs the SAME pipeline as the edge service (pg_inference.app: quality gate -> preprocess -> ONNX -> calibration ->
policy) so cloud and edge answers are identical for the same bundle. The pg_* packages come from the serving image
(environments/serve installs the panelguard wheel). Endpoint auth is Entra ID (auth_mode: aad_token); the caller is
mapped to the service principal of the endpoint for the in-code authorisation.
"""
import json
import os
from pathlib import Path

_inspect = None


def _find_bundle(root: Path) -> Path:
    for p in [root, *root.rglob("*")]:
        if p.is_dir() and (p / "record.json").exists() and (p / "model.onnx").exists():
            return p
    raise FileNotFoundError(f"no model bundle (record.json + model.onnx) under {root}")


def init():
    global _inspect
    from pg_inference.app import create_app

    bundle = _find_bundle(Path(os.environ.get("AZUREML_MODEL_DIR", ".")))
    app = create_app(bundle_dir=str(bundle))
    if not app.state.manager.ready():
        # refuse to become ready: the deployment stays unhealthy instead of serving an untested model
        raise RuntimeError(f"model self-test failed: {app.state.manager.last_error}")
    _inspect = app.state.inspect_one


def run(raw_data):
    from pg_common.schemas import InspectionRequest

    body = json.loads(raw_data) if isinstance(raw_data, (str, bytes)) else raw_data
    reqs = body if isinstance(body, list) else [body]
    out = []
    for r in reqs:
        result, _ = _inspect(InspectionRequest.model_validate(r))
        out.append(result.model_dump(mode="json"))
    return out if isinstance(body, list) else out[0]
