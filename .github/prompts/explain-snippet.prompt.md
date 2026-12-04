---
name: explain-snippet
description: Explain a code snippet for a participant - inputs, outputs, assumptions, failure behaviour
agent: ask
argument-hint: "[selection or file]"
---
Explain the selected code to an engineer who knows Python but not this repository.

Use plain English, short sentences, units on every number. Structure:
* **Purpose** (one sentence).
* **Inputs** - name, type, where they come from (link the `pg_common.schemas` model if one is used).
* **Outputs** - what is returned or written, and who uses it next.
* **Assumptions** - what must be true for it to work (data format, environment variables, files present).
* **What happens when it fails** - which exception or lane (`NO_VERDICT`, denied, `ToolError`) and whether that is fail-safe.
* **One question a reviewer should ask** about it.

Do not rewrite the code unless I ask.
