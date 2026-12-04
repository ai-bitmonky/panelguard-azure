"""Synthetic generator, audit, leakage-free splits, preprocessing parity. All SYNTHETIC, 64 px, a few seconds."""
from __future__ import annotations

import json
import re

import numpy as np
import pytest

from pg_vision import split as sp
from pg_vision.audit import audit, handcrafted_features
from pg_vision.preprocess import Preprocessor, image_stats
from pg_vision.synth import SynthConfig, generate, png_bytes, synth_cell, write_dataset


def test_generator_is_deterministic_and_ids_follow_the_world():
    a, ma = generate(SynthConfig(n=70, size=64, seed=5))
    b, mb = generate(SynthConfig(n=70, size=64, seed=5))
    c, _ = generate(SynthConfig(n=70, size=64, seed=6))
    assert np.array_equal(a, b) and ma == mb
    assert not np.array_equal(a, c)
    assert ma[0]["part_id"] == "C-0001-01" and ma[59]["part_id"] == "C-0001-60" and ma[60]["module_id"] == "MOD-0002"
    assert all(re.fullmatch(r"B-2026-11-\d\d-[ABC]", m["batch_id"]) for m in ma)


def test_module_traits_are_shared_so_leakage_is_real():
    _, meta = generate(SynthConfig(n=240, size=64, seed=2))
    for mod in {m["module_id"] for m in meta}:
        assert len({m["product_variant"] for m in meta if m["module_id"] == mod}) == 1
    rates = [np.mean([m["true_label"] for m in meta if m["module_id"] == mod]) for mod in sorted({m["module_id"] for m in meta})]
    assert max(rates) - min(rates) > 0.1          # modules differ in defect rate


def test_shift_presets_move_image_statistics():
    base = [image_stats(synth_cell(i, 64, "mono")) for i in range(6)]
    haze = [image_stats(synth_cell(i, 64, "mono", shift="lens_haze")) for i in range(6)]
    over = [image_stats(synth_cell(i, 64, "mono", shift="overexposed")) for i in range(6)]
    assert np.median([h["sharpness"] for h in haze]) < 0.5 * np.median([b["sharpness"] for b in base])
    assert np.median([o["mean"] for o in over]) > np.median([b["mean"] for b in base]) + 20


def test_ambiguous_and_label_noise_knobs():
    _, meta = generate(SynthConfig(n=300, size=32, seed=1, defect_rate=0.5, ambiguous_share=0.5, label_noise=0.1))
    assert {m["label_confidence"] for m in meta if m["ambiguous"]} <= {0.33, 0.67}
    assert 0.03 < np.mean([m["label_flipped"] for m in meta]) < 0.2


def test_audit_finds_every_planted_problem(tmp_path):
    man = write_dataset(SynthConfig(n=180, size=64, seed=11, difficulty="easy"), tmp_path, plant_problems=True)
    key = json.loads((tmp_path / "planted.json").read_text())
    rep, flagged = audit(man, tmp_path)
    p = rep["problems"]
    assert {c["part_id"] for c in p["corrupt"]} == set(key["corrupt"])
    assert set(p["wrong_size"]) == set(key["wrong_size"])
    assert {frozenset(x) for x in p["exact_duplicates"]} == {frozenset(x) for x in key["exact_duplicates"]}
    assert {frozenset((x["a"], x["b"])) for x in p["near_duplicates"]} >= {frozenset(x) for x in key["near_duplicates"]}
    assert set(p["missing_metadata"]) == set(key["missing_metadata"])
    assert any(f.startswith("exact_duplicate_of:") for r in flagged.rows for f in r.flags)


def test_group_split_has_no_leakage_and_random_split_does(tmp_path):
    man = write_dataset(SynthConfig(n=600, size=32, seed=4), tmp_path)
    g = sp.group_split(man)
    sp.assert_no_group_leakage(man, assignment=g)
    assert set(g.values()) == {"train", "val", "test"}
    with pytest.raises(sp.LeakageError):
        sp.assert_no_group_leakage(man, assignment=sp.random_split(man))
    frozen = sp.freeze(man, g, "group:module_id")
    assert frozen.parent_version == man.version and frozen.version != man.version
    assert sp.freeze(man, g, "group:module_id").version == frozen.version      # same split -> same version id
    t = sp.time_split(man)
    newest = max(r.captured_at for r in man.rows if t[r.part_id] == "train")
    assert all(r.captured_at >= newest for r in man.rows if t[r.part_id] == "test")


def test_batch_split_works_with_few_batches(tmp_path):
    # Day 5 M1 data: 6 modules, 2 per shift -> 3 batches. Every split gets one whole batch; none stays empty.
    man = write_dataset(SynthConfig(n=360, size=16, seed=11, modules_per_shift=2), tmp_path)
    assert len({r.batch_id for r in man.rows}) == 3
    g = sp.group_split(man, by="batch_id")
    sp.assert_no_group_leakage(man, by="batch_id", assignment=g)
    assert set(g.values()) == {"train", "val", "test"}
    # the default (6 modules per shift) keeps one batch for 6 modules, as before
    _, meta = generate(SynthConfig(n=360, size=16, seed=11))
    assert {m["batch_id"] for m in meta} == {"B-2026-11-20-A"}


def test_leakage_demo_shows_optimism(tmp_path):
    from sklearn.linear_model import LogisticRegression

    man = write_dataset(SynthConfig(n=480, size=48, seed=8, difficulty="hard"), tmp_path)
    from PIL import Image
    X = np.stack([handcrafted_features(np.asarray(Image.open(tmp_path / r.image_path))) for r in man.rows])

    def fit_score(a, b, c):
        return LogisticRegression(max_iter=3000).fit((a - a.mean(0)) / (a.std(0) + 1e-6), b).predict_proba(
            (c - a.mean(0)) / (a.std(0) + 1e-6))[:, 1]

    out = sp.leakage_demo(man, X, fit_score)
    assert out["random_cell_split"]["leaking_modules"] > 0 and out["group_module_split"]["leaking_modules"] == 0


def test_preprocessing_is_identical_for_training_and_inference():
    g = synth_cell(3, 80, "poly", "crack")
    pre_train = Preprocessor(size=64)
    pre_serve = Preprocessor.from_dict(pre_train.to_dict())          # what the service rebuilds from ModelRecord
    x_train = pre_train.batch([g])[0]
    x_serve = pre_serve(pre_serve.decode(png_bytes(g)))               # service: PNG bytes -> decode -> same transform
    assert x_train.shape == (3, 64, 64) and x_train.dtype == np.float32
    assert np.array_equal(x_train, x_serve)
