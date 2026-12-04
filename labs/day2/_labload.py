"""Load a lab module from solution/ (default) or starter/ (PG_LAB_TARGET=starter)."""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path


def load(lab_dir: Path, name: str):
    target = os.environ.get("PG_LAB_TARGET", "solution")
    modname = f"_d2_{lab_dir.name}_{target}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, lab_dir / target / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod
