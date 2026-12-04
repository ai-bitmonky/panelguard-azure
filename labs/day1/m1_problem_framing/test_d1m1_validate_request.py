"""Day 1 M1 - tests for validate_request. Default target: solution/. Check your own work: PG_LAB_TARGET=starter."""
from __future__ import annotations

import base64
import hashlib
import importlib.util
import io
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np
import pytest
from PIL import Image

HERE = Path(__file__).resolve().parent
TARGET = os.environ.get("PG_LAB_TARGET", "solution")


def _load(name: str):
    modname = f"_d1m1_{TARGET}_{name}"
    if modname in sys.modules:
        return sys.modules[modname]
    spec = importlib.util.spec_from_file_location(modname, HERE / TARGET / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[modname] = mod
    spec.loader.exec_module(mod)
    return mod


vr = _load("validate_request")
NOW = datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc)


def _png(w=64, h=64, mode="L") -> bytes:
    arr = (np.arange(w * h).reshape(h, w) % 251).astype("uint8")
    im = Image.fromarray(arr, mode="L")
    if mode != "L":
        im = im.convert(mode)
    buf = io.BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


PNG = _png()
SHA = hashlib.sha256(PNG).hexdigest()


def _raw(**over):
    base = {"request_id": "req-0001", "part_id": "C-0042-17", "module_id": "MOD-0042", "station_id": "EL-03",
            "line": "L2", "batch_id": "B-2026-11-28-A", "product_variant": "poly",
            "captured_at": "2026-11-28T08:59:58+00:00", "image_sha256": SHA, "attempt": 1}
    base.update(over)
    return {k: v for k, v in base.items() if v is not ...}


def _codes(problems):
    return {p.split(":", 1)[0] for p in problems}


def check(raw, data=PNG, **kw):
    req, problems = vr.validate_request(raw, data, now=NOW, **kw)
    assert (req is None) == bool(problems), "either a request or problems, never both"
    return req, problems


# ----------------------------------------------------------------------------- valid paths
def test_valid_with_image_bytes():
    req, problems = check(_raw())
    assert problems == []
    assert req.part_id == "C-0042-17" and req.product_variant == "poly"
    assert base64.b64decode(req.image_b64) == PNG
    assert req.captured_at.tzinfo is not None


def test_valid_with_image_b64():
    req, problems = check(_raw(image_b64=base64.b64encode(PNG).decode()), data=None)
    assert problems == [] and req.image_sha256 == SHA


def test_valid_with_allowlisted_blob_uri():
    req, problems = check(_raw(image_uri="https://stpanelguarddev.blob.core.windows.net/raw-images/EL-03/C-0042-17.png"), data=None)
    assert problems == [] and req.image_uri.startswith("https://")


def test_uppercase_hash_accepted():
    _, problems = check(_raw(image_sha256=SHA.upper()))
    assert problems == []


# ----------------------------------------------------------------------------- image source
def test_no_image_source():
    _, problems = check(_raw(), data=None)
    assert "image.missing" in _codes(problems)


def test_two_image_sources():
    _, problems = check(_raw(image_uri="https://stpanelguarddev.blob.core.windows.net/raw-images/a.png"))
    assert "image.ambiguous" in _codes(problems)


# ----------------------------------------------------------------------------- image content
def test_corrupt_image():
    _, problems = check(_raw(image_sha256=hashlib.sha256(PNG[:40]).hexdigest()), data=PNG[:40])
    assert "image.corrupt" in _codes(problems)


def test_not_an_image():
    data = b"this is a text file, not a photo"
    _, problems = check(_raw(image_sha256=hashlib.sha256(data).hexdigest()), data=data)
    assert "image.corrupt" in _codes(problems)


def test_empty_image():
    _, problems = check(_raw(image_sha256=hashlib.sha256(b"").hexdigest()), data=b"")
    assert "image.empty" in _codes(problems)


def test_oversized_payload_bytes():
    small = vr.Limits(max_image_bytes=100)
    _, problems = check(_raw(), limits=small)
    assert "image.too_large" in _codes(problems)


def test_oversized_payload_b64_refused_before_decoding():
    huge = "A" * (3 * 1024 * 1024)
    _, problems = check(_raw(image_b64=huge), data=None)
    assert "image.too_large" in _codes(problems)


def test_invalid_base64():
    _, problems = check(_raw(image_b64="not base64 !!!"), data=None)
    assert "image_b64.invalid" in _codes(problems)


def test_color_image_rejected():
    rgb = _png(mode="RGB")
    _, problems = check(_raw(image_sha256=hashlib.sha256(rgb).hexdigest()), data=rgb)
    assert "image.channels" in _codes(problems)


def test_too_small_image_rejected():
    tiny = _png(8, 8)
    _, problems = check(_raw(image_sha256=hashlib.sha256(tiny).hexdigest()), data=tiny)
    assert "image.shape" in _codes(problems)


def test_wrong_hash():
    _, problems = check(_raw(image_sha256="0" * 64))
    assert "image_sha256.mismatch" in _codes(problems)


def test_malformed_hash():
    _, problems = check(_raw(image_sha256="abc"))
    assert "image_sha256.format" in _codes(problems)


def test_missing_hash():
    _, problems = check(_raw(image_sha256=...))
    assert "image_sha256.missing" in _codes(problems)


# ----------------------------------------------------------------------------- URIs
@pytest.mark.parametrize("uri, code", [
    ("file:///etc/passwd", "image_uri.scheme"),
    ("/mnt/share/C-0042-17.png", "image_uri.scheme"),
    ("../../secrets/key.png", "image_uri.scheme"),
    ("http://stpanelguarddev.blob.core.windows.net/raw-images/a.png", "image_uri.scheme"),
    ("https://evil.example.com/raw/a.png", "image_uri.host"),
    ("https://stattacker.blob.core.windows.net/raw-images/a.png", "image_uri.account"),
    ("https://stpanelguarddev.blob.core.windows.net/raw-images/a.png?sv=2024&sig=abc", "image_uri.query"),
    ("https://stpanelguarddev.blob.core.windows.net/raw-images/../audit/log.json", "image_uri.path"),
    ("https://user:pw@stpanelguarddev.blob.core.windows.net/raw-images/a.png", "image_uri.host"),
    ("https://stpanelguarddev.blob.core.windows.net/", "image_uri.path"),
])
def test_bad_uris_rejected(uri, code):
    _, problems = check(_raw(image_uri=uri), data=None)
    assert code in _codes(problems), problems


# ----------------------------------------------------------------------------- identifiers and metadata
@pytest.mark.parametrize("field, value, code", [
    ("part_id", "C-0042-61", "part_id.pattern"),
    ("part_id", "C-42-17", "part_id.pattern"),
    ("part_id", "C-0042-17; DROP TABLE inspections", "part_id.pattern"),
    ("part_id", ..., "part_id.missing"),
    ("station_id", "EL-3", "station_id.pattern"),
    ("station_id", 3, "station_id.type"),
    ("module_id", "MOD-0043", "module_id.mismatch"),
    ("batch_id", "B-2026-11-28-D", "batch_id.pattern"),
    ("product_variant", "bifacial", "product_variant.unknown"),
    ("site", "BERLIN-01", "site.unknown"),
    ("request_id", "", "request_id.pattern"),
])
def test_bad_identifiers(field, value, code):
    _, problems = check(_raw(**{field: value}))
    assert code in _codes(problems), problems


def test_unknown_fields_rejected():
    _, problems = check(_raw(approve="yes"))
    assert "request.unknown_fields" in _codes(problems)


# ----------------------------------------------------------------------------- time and attempts
def test_future_timestamp():
    _, problems = check(_raw(captured_at=(NOW + timedelta(minutes=5)).isoformat()))
    assert "captured_at.future" in _codes(problems)


def test_small_clock_skew_tolerated():
    _, problems = check(_raw(captured_at=(NOW + timedelta(seconds=2)).isoformat()))
    assert problems == []


def test_naive_timestamp():
    _, problems = check(_raw(captured_at="2026-11-28T08:59:58"))
    assert "captured_at.timezone" in _codes(problems)


def test_garbage_timestamp():
    _, problems = check(_raw(captured_at="yesterday"))
    assert "captured_at.format" in _codes(problems)


@pytest.mark.parametrize("attempt, code", [(0, "attempt.range"), (4, "attempt.range"), (True, "attempt.type"), ("2", "attempt.type")])
def test_bad_attempt(attempt, code):
    _, problems = check(_raw(attempt=attempt))
    assert code in _codes(problems)


@pytest.mark.parametrize("attempt", [1, 2, 3])
def test_good_attempts(attempt):
    _, problems = check(_raw(attempt=attempt))
    assert problems == []


# ----------------------------------------------------------------------------- never raises
@pytest.mark.parametrize("raw", [None, [], "a string", 42, {"camera": "not an object"}, {"request_id": {"x": 1}}])
def test_never_raises_on_garbage(raw):
    req, problems = vr.validate_request(raw, PNG, now=NOW)
    assert req is None and problems


def test_multiple_problems_reported_together():
    _, problems = check(_raw(part_id="bad", station_id="bad", attempt=9, image_sha256="0" * 64))
    assert {"part_id.pattern", "station_id.pattern", "attempt.range", "image_sha256.mismatch"} <= _codes(problems)
