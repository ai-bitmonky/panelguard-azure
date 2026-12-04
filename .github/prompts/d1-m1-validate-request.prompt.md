---
name: d1-m1-validate-request
description: Day 1 M1 - write input validation for an untrusted PanelGuard inspection request
agent: agent
argument-hint: "[path to starter file]"
---
You are helping a team at an industrial AI bootcamp. Work only in `labs/day1/m1_problem_framing/starter/validate_request.py`.

Goal: complete the three functions marked `TODO(lab)` (`check_image_source`, `check_image_uri`, `check_sha256`) so that
`validate_request(raw, image_bytes)` returns `(InspectionRequest, [])` for a valid request and `(None, problems)` otherwise.

Rules:
- Read `src/pg_common/schemas.py` (`InspectionRequest`) and the docstrings in the starter first. Do not change any other function.
- Problem strings use the existing helper `_p(code, message)`; use exactly the codes named in each TODO comment.
- Exactly one image source: `image_b64`, `image_uri` or the separate `image_bytes` argument.
- `image_uri`: accept only `https://<account>.blob.core.windows.net/<container>/<blob>` with `<account>` in
  `limits.allowed_blob_accounts`. Reject other schemes (file://, http://, plain paths), other hosts, credentials or ports in the
  URI, any query string (SAS tokens: access is keyless), and `.` or `..` path segments.
- `image_sha256`: 64 hex characters (upper case allowed), compared with `hashlib.sha256(data).hexdigest()`.
- Never raise on bad input. Standard library only. No network calls. No file access.

Show me the code and explain each check in one line. Do not run any command: we review before we run.
