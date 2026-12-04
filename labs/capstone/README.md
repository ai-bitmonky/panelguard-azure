# Capstone pack

| File | Use |
|---|---|
| [capstone_brief.md](capstone_brief.md) | the 12-point presentation structure as a checklist, with where each artefact comes from in this repo |
| [scoring_rubric.md](scoring_rubric.md) / [scoring_rubric.csv](scoring_rubric.csv) / `rubric_score.py` | 10 weighted areas, 0-4 scale, formula and calculator (training assessment, not model accuracy) |
| [improvement_dashboard_template.md](improvement_dashboard_template.md) | daily and final improvement dashboard (the six groups of curriculum p.18) |
| [accuracy_validation_rules.md](accuracy_validation_rules.md) / `sample_size.py` | p.18 rules + computed sample-size tables (Wilson lower bound, zero-failure rule) |
| [transfer_plan_30_60_90.md](transfer_plan_30_60_90.md) | 30/60/90-day application plan with owners |
| [handover_pack_checklist.md](handover_pack_checklist.md) | participant hand-over pack |

Run the helpers (pure Python, no extra packages):

```bash
python labs/capstone/sample_size.py
python labs/capstone/rubric_score.py A1=3 A2=4 A3=2 A4=3 A5=3 A6=2 A7=3 A8=2 A9=3 A10=3
python -m pytest labs/capstone -q
```
