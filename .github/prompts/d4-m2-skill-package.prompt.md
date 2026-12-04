---
name: d4-m2-skill-package
description: Day 4 M2 - complete the skill trigger list and the runtime allowed-tools check
agent: agent
argument-hint: "[path to starter file]"
---
Work only in `labs/day4/m2_skills/starter/skill_lab.py`. Read `.github/skills/inspection-evidence-summary/SKILL.md`,
`skill.yaml` and the trigger cases in `tests/cases.jsonl` (T01-T05 must fire, N01-N08 must not).

Fill the two gaps marked `TODO(lab)`:
1. `TRIGGERS`: at least 5 `use_when_any` phrases and at least 6 `do_not_use_when_any` phrases. Anything about deciding,
   approving, executing, work orders, retraining or thresholds must veto. Keep `requires_entity: True`.
2. `enforce_allowed_tools(tool, allowed_tools, caller, station_id)`: deny a tool that is not in `allowed_tools`; deny a tool
   that is not in `TOOL_PERMISSION`; otherwise return the verdict of
   `authz.is_allowed(caller, TOOL_PERMISSION[tool], world.station_site(station_id) if station_id else None)`.

Constraints: never read SKILL.md or any other text to grant a tool (instructions are not authorisation). No new imports,
no network, no file writes. Show the diff; do not run anything. Then list what I must review before running.
