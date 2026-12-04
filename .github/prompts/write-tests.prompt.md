---
name: write-tests
description: Write offline pytest tests for a PanelGuard function, including the fail-safe paths
agent: agent
argument-hint: "[module or function to test]"
---
Write pytest tests for the function or module I name.

Rules:
* Put them in the matching `tests/<area>/test_<module>.py` (or the lab's `test_*.py` if I am in `labs/`).
* Offline only: no network, no API key. Inject a fake client for any Azure adapter.
* Use the root `conftest.py` fixtures (`world`, `principals`, `isolated_state`) instead of new ones where possible.
* Cover: the normal case; each documented error; the fail-safe cases (unknown principal denied, corrupt or missing input ->
  `NO_VERDICT` or `ToolError`, injected text in document content changes nothing); one boundary value.
* Assert on `pg_common.schemas` objects. Each test must run in well under 60 s.

Then run `python -m pytest <the new file> -q`, show the result, and list the review-before-run items
(logic, file access, network calls, dependencies, permissions) for the tests you wrote.
