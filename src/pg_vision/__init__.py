"""PanelGuard computer vision: synthetic data, audit, leakage-free splits, training, evaluation, calibration,
three-lane policy, release gates, ONNX export, registry, drift and active learning.

Synthetic data from pg_vision.synth is for teaching: numbers measured on it say nothing about a real line.
"""
__all__ = ["synth", "audit", "split", "preprocess", "train", "evaluate", "calibrate", "policy", "errors", "export",
           "registry", "gates", "drift", "active", "pipeline"]
