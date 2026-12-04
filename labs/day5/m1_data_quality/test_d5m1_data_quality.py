"""Day 5 M1 - tests for the group split and the leakage assertion. Default target: solution/.
Check your own work: PG_LAB_TARGET=starter python -m pytest labs/day5/m1_data_quality -q"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d5m1_{TARGET}_{name}"
    if modname not in sys.modules:
        spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
        mod = importlib.util.module_from_spec(spec)
        sys.modules[modname] = mod
        spec.loader.exec_module(mod)
    return sys.modules[modname]


lab = _load("lab_m1")


@pytest.fixture(scope="module")
def manifest(tmp_path_factory):
    from pg_vision.synth import SynthConfig, write_dataset

    return write_dataset(SynthConfig(n=600, size=24, seed=4), tmp_path_factory.mktemp("m1"))


def test_group_split_keeps_every_module_in_one_split(manifest):
    a = lab.group_split(manifest)
    assert set(a) == {r.part_id for r in manifest.rows}
    assert set(a.values()) == {"train", "val", "test"}
    lab.assert_no_leakage(manifest, a)                          # must not raise
    from pg_vision.split import assert_no_group_leakage

    assert_no_group_leakage(manifest, assignment=a)             # the reference check agrees


def test_group_split_sizes_follow_the_fractions(manifest):
    a = lab.group_split(manifest, fractions=(0.6, 0.2, 0.2))
    n = len(a)
    share = {s: sum(v == s for v in a.values()) / n for s in ("train", "val", "test")}
    assert share["train"] > 0.45 and share["val"] > 0.1 and share["test"] > 0.1


def test_group_split_is_deterministic(manifest):
    assert lab.group_split(manifest, seed=1) == lab.group_split(manifest, seed=1)


def test_missing_group_values_do_not_crash(manifest):
    rows = list(manifest.rows)
    rows[0] = rows[0].model_copy(update={"module_id": None})
    m = manifest.model_copy(update={"rows": rows})
    lab.assert_no_leakage(m, lab.group_split(m))


def test_leakage_assertion_catches_a_random_split(manifest):
    from pg_vision.split import random_split

    with pytest.raises(AssertionError):
        lab.assert_no_leakage(manifest, random_split(manifest))
