## What and why
<!-- One or two sentences. Link the issue / ADR. -->

## Review before run (required for generated code)
- [ ] **Logic**: inputs, outputs and assumptions are stated; no error path can end as `PASS` / "allowed"
- [ ] **File access**: every path read or written is listed; nothing writes into `data/world/`
- [ ] **Network calls**: every new host/URL is listed (or "none")
- [ ] **Dependencies**: new packages pinned in `requirements/*.txt` (or "none")
- [ ] **Permissions**: identities, Azure roles, app roles needed are listed; no secrets, keys or connection strings added

## Tests
- [ ] Tests added or updated; command and result pasted below
```
python -m pytest <folder> -q
```

## Infrastructure (only if `infra/`, `docker/` or `.github/workflows/` changed)
- [ ] `az bicep build` + `az bicep lint` clean; what-if comment reviewed
- [ ] No public network access enabled for prod; no secrets in outputs
- [ ] Runbook updated (`docs/runbooks/`)
