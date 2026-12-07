# Results: First-Time Fix of our service assistant

Made on {{date}} by `python -m capstone_service.build.results_page`. All numbers are offline mode.

## 1. Baseline

Our baseline `{{baseline_name}}`: First-Time Fix {{baseline_ftf}} (95% interval {{baseline_ci}}) on {{n_dev}}
development tickets.

## 2. Experiments (one change at a time, compared with the first run)

{{runs_table}}

{{ftf_chart}}

All measures:

{{measures_table}}

## 3. What we learned

<For each experiment: what changed, which tickets it fixed or broke, and why. Use the failure list of the roadmap,
section 7.5.>

## 4. The recipe we chose

Best development run: `{{best_name}}` ({{best_ftf}}). Our final recipe and why:

<your reasons; follow the decision rules of the roadmap, section 9>

## 5. The final test (sealed tickets, run once)

First-Time Fix {{final_ftf}} (95% interval {{final_ci}}) on {{n_final}} sealed tickets.
Settings: {{final_settings}}

{{final_measures_table}}

Tickets that were not fixed the first time:

{{final_failures}}

## 6. Limits

<What this result does not show: offline reading model, invented world, the number of tickets.>
