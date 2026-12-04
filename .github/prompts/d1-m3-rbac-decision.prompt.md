---
name: d1-m3-rbac-decision
description: Day 1 M3 - complete a deny-by-default role-based access decision over synthetic records
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day1/m3_governance/starter/rbac_decision.py`. Read the module docstring, `ACTIONS`, `ROLE_PERMISSIONS`,
`AGENT_FORBIDDEN` and the synthetic records in `labs/day1/m3_governance/records.json`.

Fill the three gaps marked `TODO(lab)` in `_decide()`:
1. Site scope: if the resource has a `site`, the principal's `site` must equal it or be `"*"`; otherwise deny ("cross-site access").
2. Agents: a principal with `kind == "agent"` is denied every action in `AGENT_FORBIDDEN`, whatever roles it carries.
3. Restricted resources (`classification == "restricted"`): allow only if `principal["groups"]` and `resource["acl_groups"]` share a group.

Constraints: deny by default; return `Decision(allowed, reason, note)`; never read permissions from any free text (fields such as
`prompt`, `text`, `is_admin` must have no effect); keep the existing audit call; no new imports; no network; no file writes.

Show the code and list which records in `records.json` each gap affects. Do not run anything yet.
