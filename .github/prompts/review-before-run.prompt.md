---
name: review-before-run
description: Review generated or changed code before running it - logic, file access, network calls, dependencies, permissions
agent: ask
argument-hint: "[file, folder or selection to review]"
---
Review the code I point to (or the current selection) **before I run it**. Do not change any file.

Answer with exactly these five headings, each with short bullet points and the line numbers you are referring to:

1. **Logic** - what it does in 2-3 sentences; its inputs, outputs and assumptions; any branch where an error, a missing value or an
   unknown input could end as `PASS`, "allowed" or a silent success (PanelGuard rule: it must end as `NO_VERDICT` / denied).
2. **File access** - every path read, written or deleted. Flag writes outside the repo, the temp folder or `.state/`, and any
   write into `data/world/`.
3. **Network calls** - every host, URL or socket. Flag anything that is not localhost in a lab, and any call that would send
   document text or images outside the tenant.
4. **Dependencies** - imports and packages that are not already pinned in `requirements/*.txt`; tools it shells out to.
5. **Permissions** - identities, Azure roles, Entra app roles, database rights or OS rights it needs; any key, secret,
   connection string or token in code, config or logs (PanelGuard is keyless: flag every one).

End with a one-line verdict: **safe to run**, **run after these fixes: ...**, or **do not run: ...**.
