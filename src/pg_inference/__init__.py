"""PanelGuard inference service: FastAPI + ONNX Runtime.

decode -> quality gate -> preprocess (same Preprocessor as training) -> ONNX Runtime -> calibration -> three-lane
policy -> review queue / audit / trace / metrics. Any failure -> Lane.NO_VERDICT, never PASS.
Run locally:  PG_MODEL_DIR=bundles/m2 uvicorn pg_inference.app:app --port 8080
"""
