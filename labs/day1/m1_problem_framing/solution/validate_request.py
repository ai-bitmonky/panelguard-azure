"""Day 1 - Module 1: validate an untrusted inspection request before anything scores it.

Reference solution. The starter version (../starter/validate_request.py) has the same shape with gaps.

What it does
  * takes an untrusted dict (e.g. parsed JSON from MQTT or HTTP) and, optionally, the raw image bytes from the camera;
  * checks every field a production service must check before the model sees the photo;
  * returns (InspectionRequest, []) when everything is fine, or (None, [problems]) when anything is wrong;
  * NEVER raises on bad input. A request that cannot be validated is not scored: the caller routes it to a person.

Problem strings look like "code: human message". Tests and dashboards use the code part; people read the message.

Run the demo:  python labs/day1/m1_problem_framing/solution/validate_request.py
"""
from __future__ import annotations

import base64
import binascii
import hashlib
import io
import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Optional
from urllib.parse import urlsplit

from PIL import Image, UnidentifiedImageError
from pydantic import ValidationError

from pg_common.schemas import InspectionRequest

# ----------------------------------------------------------------------------- limits (one place, reviewable)


@dataclass(frozen=True)
class Limits:
    """Validation limits. Values are workshop defaults: confirm each one with the line owner before production."""

    max_image_bytes: int = 2 * 1024 * 1024            # decoded image size, bytes
    min_side_px: int = 32
    max_side_px: int = 4096
    max_pixels: int = 4096 * 4096                     # guards against decompression bombs
    allowed_formats: frozenset[str] = frozenset({"PNG", "JPEG"})
    allowed_modes: frozenset[str] = frozenset({"L", "I;16"})   # EL images are single-channel (grayscale)
    allowed_variants: frozenset[str] = frozenset({"mono", "poly"})
    allowed_sites: frozenset[str] = frozenset({"PUNE-01"})
    # Only Azure Blob Storage accounts of this application may be referenced. Everything else is rejected.
    allowed_blob_accounts: frozenset[str] = frozenset({"stpanelguarddev", "stpanelguardprod"})  # placeholders: use your accounts
    max_clock_skew_s: float = 5.0                     # how far in the future a camera clock may be
    max_attempt: int = 3                              # SOP-EL-010: max 2 photos then manual review; 3 = hard upper bound
    require_sha256: bool = True


DEFAULT_LIMITS = Limits()

REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,63}$")
PART_ID_RE = re.compile(r"^C-\d{4}-(0[1-9]|[1-5]\d|60)$")         # C-<module 4 digits>-<01..60>
MODULE_ID_RE = re.compile(r"^MOD-\d{4}$")
BATCH_ID_RE = re.compile(r"^B-\d{4}-\d{2}-\d{2}-[ABC]$")            # B-2026-11-<dd>-<A|B|C>
STATION_ID_RE = re.compile(r"^EL-\d{2}$")
LINE_RE = re.compile(r"^L\d{1,2}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
BLOB_HOST_RE = re.compile(r"^([a-z0-9]{3,24})\.blob\.core\.windows\.net$")

ALLOWED_KEYS = set(InspectionRequest.model_fields)


# ----------------------------------------------------------------------------- small helpers


def _p(code: str, message: str) -> str:
    return f"{code}: {message}"


def _str_field(raw: dict, key: str, pattern: re.Pattern, problems: list[str], *, required: bool) -> Optional[str]:
    value = raw.get(key)
    if value is None:
        if required:
            problems.append(_p(f"{key}.missing", f"{key} is required"))
        return None
    if not isinstance(value, str):
        problems.append(_p(f"{key}.type", f"{key} must be a string"))
        return None
    if not pattern.match(value):
        problems.append(_p(f"{key}.pattern", f"{key} {value[:40]!r} does not match {pattern.pattern}"))
        return None
    return value


# ----------------------------------------------------------------------------- the checks


def check_image_source(raw: dict, image_bytes: Optional[bytes]) -> list[str]:
    """Exactly one of: image_b64 in the dict, image_uri in the dict, image bytes passed separately."""
    sources = [name for name, present in (
        ("image_b64", raw.get("image_b64") not in (None, "")),
        ("image_uri", raw.get("image_uri") not in (None, "")),
        ("image_bytes", image_bytes is not None),
    ) if present]
    if len(sources) == 0:
        return [_p("image.missing", "no image: give exactly one of image_b64, image_uri or image bytes")]
    if len(sources) > 1:
        return [_p("image.ambiguous", f"more than one image source given ({', '.join(sources)}); give exactly one")]
    return []


def check_image_uri(uri: Any, limits: Limits = DEFAULT_LIMITS) -> list[str]:
    """Only https:// Azure Blob URIs in an allow-listed account. No SAS tokens, no paths, no other hosts."""
    if not isinstance(uri, str):
        return [_p("image_uri.type", "image_uri must be a string")]
    if len(uri) > 1024:
        return [_p("image_uri.too_long", "image_uri is longer than 1024 characters")]
    try:
        parts = urlsplit(uri)
    except ValueError:
        return [_p("image_uri.invalid", "image_uri is not a valid URI")]
    if parts.scheme != "https":
        return [_p("image_uri.scheme", f"only https:// blob URIs are accepted, got scheme {parts.scheme or '(none)'!r}")]
    if parts.username or parts.password or parts.port:
        return [_p("image_uri.host", "credentials or ports in the URI are not allowed")]
    host = (parts.hostname or "").lower()
    m = BLOB_HOST_RE.match(host)
    if not m:
        return [_p("image_uri.host", f"host {host!r} is not an Azure Blob Storage endpoint")]
    if m.group(1) not in limits.allowed_blob_accounts:
        return [_p("image_uri.account", f"storage account {m.group(1)!r} is not on the allow-list")]
    if parts.query or parts.fragment:
        return [_p("image_uri.query", "query strings (e.g. SAS tokens) are not accepted: access is keyless via managed identity")]
    segments = parts.path.split("/")
    if len(segments) < 3 or not segments[1] or not segments[-1]:
        return [_p("image_uri.path", "URI must be https://<account>.blob.core.windows.net/<container>/<blob>")]
    if any(s in (".", "..") for s in segments) or "\\" in parts.path or "%2e" in parts.path.lower():
        return [_p("image_uri.path", "path traversal segments are not allowed")]
    return []


def decode_b64(text: Any, limits: Limits = DEFAULT_LIMITS) -> tuple[Optional[bytes], list[str]]:
    if not isinstance(text, str):
        return None, [_p("image_b64.type", "image_b64 must be a string")]
    # Base64 is 4/3 of the payload: refuse before decoding anything huge.
    if len(text) > (limits.max_image_bytes * 4) // 3 + 8:
        return None, [_p("image.too_large", f"encoded image is larger than the {limits.max_image_bytes} byte limit")]
    try:
        return base64.b64decode(text, validate=True), []
    except (binascii.Error, ValueError):
        return None, [_p("image_b64.invalid", "image_b64 is not valid base64")]


def check_image_bytes(data: bytes, limits: Limits = DEFAULT_LIMITS) -> tuple[dict, list[str]]:
    """Decode the photo safely and check format, size and channels. Returns (facts, problems)."""
    if len(data) == 0:
        return {}, [_p("image.empty", "image is empty")]
    if len(data) > limits.max_image_bytes:
        return {}, [_p("image.too_large", f"image is {len(data)} bytes, limit {limits.max_image_bytes} bytes")]
    try:
        with Image.open(io.BytesIO(data)) as im:
            fmt, mode, (w, h) = im.format, im.mode, im.size
            if w * h > limits.max_pixels:   # check the header BEFORE decoding pixels
                return {}, [_p("image.too_many_pixels", f"{w}x{h} px exceeds {limits.max_pixels} pixels")]
            im.load()                       # forces a full decode: truncated files fail here
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError) as exc:
        return {}, [_p("image.corrupt", f"image cannot be decoded ({type(exc).__name__})")]
    problems: list[str] = []
    if fmt not in limits.allowed_formats:
        problems.append(_p("image.format", f"format {fmt} not allowed; use {sorted(limits.allowed_formats)}"))
    if mode not in limits.allowed_modes:
        problems.append(_p("image.channels", f"mode {mode} is not single-channel grayscale"))
    if not (limits.min_side_px <= w <= limits.max_side_px and limits.min_side_px <= h <= limits.max_side_px):
        problems.append(_p("image.shape", f"{w}x{h} px is outside {limits.min_side_px}..{limits.max_side_px} px per side"))
    return {"format": fmt, "mode": mode, "width": w, "height": h}, problems


def check_sha256(data: bytes, claimed: Any) -> list[str]:
    if not isinstance(claimed, str) or not SHA256_RE.match(claimed.lower()):
        return [_p("image_sha256.format", "image_sha256 must be 64 hex characters")]
    actual = hashlib.sha256(data).hexdigest()
    if actual != claimed.lower():
        return [_p("image_sha256.mismatch", "image bytes do not match image_sha256 (corrupted or swapped in transit)")]
    return []


def check_timestamp(value: Any, now: datetime, limits: Limits = DEFAULT_LIMITS) -> tuple[Optional[datetime], list[str]]:
    if value is None:
        return None, [_p("captured_at.missing", "captured_at is required (camera time, with time zone)")]
    if isinstance(value, datetime):
        ts = value
    elif isinstance(value, str):
        try:
            ts = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None, [_p("captured_at.format", "captured_at must be ISO 8601, e.g. 2026-11-28T09:15:00+05:30")]
    else:
        return None, [_p("captured_at.type", "captured_at must be an ISO 8601 string")]
    if ts.tzinfo is None:
        return None, [_p("captured_at.timezone", "captured_at has no time zone; send UTC or an offset like +05:30")]
    if ts > now + timedelta(seconds=limits.max_clock_skew_s):
        return None, [_p("captured_at.future", f"captured_at is in the future ({ts.isoformat()}); check the camera clock")]
    return ts, []


def check_attempt(value: Any, limits: Limits = DEFAULT_LIMITS) -> list[str]:
    if value is None:
        return []          # schema default is 1
    if isinstance(value, bool) or not isinstance(value, int):
        return [_p("attempt.type", "attempt must be a whole number")]
    if not 1 <= value <= limits.max_attempt:
        return [_p("attempt.range", f"attempt {value} is outside 1..{limits.max_attempt}")]
    return []


# ----------------------------------------------------------------------------- the entry point


def validate_request(
    raw: Any,
    image_bytes: Optional[bytes] = None,
    *,
    now: Optional[datetime] = None,
    limits: Limits = DEFAULT_LIMITS,
) -> tuple[Optional[InspectionRequest], list[str]]:
    """Validate an untrusted inspection request. Returns (request, []) or (None, problems). Never raises."""
    try:
        return _validate(raw, image_bytes, now or datetime.now(timezone.utc), limits)
    except NotImplementedError:
        raise              # starter only: show the participant which lab gap is still open
    except Exception as exc:  # noqa: BLE001 - last safety net: a validator bug must not crash the line
        return None, [_p("validator.error", f"unexpected {type(exc).__name__}; request not scored")]


def _validate(raw: Any, image_bytes: Optional[bytes], now: datetime, limits: Limits):
    if not isinstance(raw, dict):
        return None, [_p("request.type", "request must be a JSON object")]
    problems: list[str] = []

    unknown = sorted(set(raw) - ALLOWED_KEYS)
    if unknown:
        problems.append(_p("request.unknown_fields", f"unknown fields {unknown[:5]}"))

    _str_field(raw, "request_id", REQUEST_ID_RE, problems, required=True)
    _str_field(raw, "part_id", PART_ID_RE, problems, required=True)
    _str_field(raw, "station_id", STATION_ID_RE, problems, required=True)
    _str_field(raw, "line", LINE_RE, problems, required=False)
    _str_field(raw, "module_id", MODULE_ID_RE, problems, required=False)
    _str_field(raw, "batch_id", BATCH_ID_RE, problems, required=False)

    site = raw.get("site", "PUNE-01")
    if site not in limits.allowed_sites:
        problems.append(_p("site.unknown", f"site {str(site)[:20]!r} is not served by this deployment"))
    variant = raw.get("product_variant", "mono")
    if variant not in limits.allowed_variants:
        problems.append(_p("product_variant.unknown", f"variant {str(variant)[:20]!r} has no validated thresholds"))

    # Consistency: the part id carries the module number.
    pid, mid = raw.get("part_id"), raw.get("module_id")
    if isinstance(pid, str) and isinstance(mid, str) and PART_ID_RE.match(pid) and MODULE_ID_RE.match(mid):
        if pid[2:6] != mid[4:8]:
            problems.append(_p("module_id.mismatch", f"part {pid} does not belong to module {mid}"))

    captured_at, ts_problems = check_timestamp(raw.get("captured_at"), now, limits)
    problems += ts_problems
    problems += check_attempt(raw.get("attempt"), limits)

    # ---- the image
    source_problems = check_image_source(raw, image_bytes)
    problems += source_problems
    image_b64: Optional[str] = None
    claimed_sha = raw.get("image_sha256")
    if not source_problems:
        if raw.get("image_uri") not in (None, ""):
            problems += check_image_uri(raw["image_uri"], limits)
            if claimed_sha is not None or limits.require_sha256:
                if not isinstance(claimed_sha, str) or not SHA256_RE.match(claimed_sha.lower()):
                    problems.append(_p("image_sha256.format", "image_sha256 must be 64 hex characters"))
            # The bytes behind a URI are verified against the hash by the component that fetches them.
        else:
            data = image_bytes
            if data is None:
                data, dec_problems = decode_b64(raw.get("image_b64"), limits)
                problems += dec_problems
            elif not isinstance(data, (bytes, bytearray)):
                problems.append(_p("image_bytes.type", "image bytes must be bytes"))
                data = None
            if data is not None:
                data = bytes(data)
                _, img_problems = check_image_bytes(data, limits)
                problems += img_problems
                if claimed_sha is None and limits.require_sha256:
                    problems.append(_p("image_sha256.missing", "image_sha256 is required to prove the photo was not altered"))
                elif claimed_sha is not None:
                    problems += check_sha256(data, claimed_sha)
                image_b64 = base64.b64encode(data).decode("ascii")

    if problems:
        return None, problems

    body = {k: v for k, v in raw.items() if k in ALLOWED_KEYS}
    body["captured_at"] = captured_at
    if image_b64 is not None:
        body["image_b64"] = image_b64
    if isinstance(claimed_sha, str):
        body["image_sha256"] = claimed_sha.lower()
    try:
        return InspectionRequest.model_validate(body), []
    except ValidationError as exc:     # anything the schema still rejects (e.g. a wrong camera field type)
        return None, [_p(f"schema.{'.'.join(map(str, e['loc'])) or 'request'}", e["msg"]) for e in exc.errors()]


# ----------------------------------------------------------------------------- demo


def _demo() -> None:
    import numpy as np

    buf = io.BytesIO()
    Image.fromarray((np.arange(64 * 64, dtype=np.uint32).reshape(64, 64) % 251).astype("uint8"), mode="L").save(buf, "PNG")
    png = buf.getvalue()
    sha = hashlib.sha256(png).hexdigest()
    now = datetime(2026, 11, 28, 9, 0, tzinfo=timezone.utc)
    good = {"request_id": "req-0001", "part_id": "C-0042-17", "module_id": "MOD-0042", "station_id": "EL-03",
            "line": "L2", "batch_id": "B-2026-11-28-A", "product_variant": "poly",
            "captured_at": "2026-11-28T08:59:58+00:00", "image_sha256": sha, "attempt": 1}
    cases = {
        "valid request": (good, png),
        "wrong hash": ({**good, "image_sha256": "0" * 64}, png),
        "two image sources": ({**good, "image_uri": "https://stpanelguarddev.blob.core.windows.net/raw-images/a.png"}, png),
        "path-like URI": ({**good, "image_uri": "file:///etc/passwd"}, None),
        "future timestamp + attempt 7": ({**good, "captured_at": "2026-11-28T10:00:00+00:00", "attempt": 7}, png),
        "corrupt image": (good, png[:40]),
    }
    for name, (raw, data) in cases.items():
        req, problems = validate_request(raw, data, now=now)
        verdict = "ACCEPTED" if req else "REJECTED"
        print(f"{name:32s} {verdict}")
        for p in problems:
            print(f"    - {p}")


if __name__ == "__main__":
    _demo()
