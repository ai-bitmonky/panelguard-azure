# Results: First-Time Fix of our service assistant

Made on {{date}} by `python -m capstone_service.build.results_page`. All numbers are offline mode.

<The answer in two sentences: the final score with its interval and the run, and the recipe in one line.>

## 1. Baseline

Our baseline `{{baseline_name}}`: First-Time Fix {{baseline_ftf}} (95% interval {{baseline_ci}}) on {{n_dev}}
development tickets.

## 2. Experiments (one change at a time, compared with the first run)

{{runs_table}}

{{ftf_chart}}

<One caption for the chart.>

All measures:

{{measures_table}}

## 3. What we learned

<For each experiment: what changed, which tickets it fixed or broke, and why. Use your failure lists (the roadmap,
section 7.5).>

## 4. The recipe we chose

Best development run: `{{best_name}}` ({{best_ftf}}). Our recipe and how we built it:

<The chain of the roadmap, section 7.6: each addition, its fixed and broken tickets, the decision and the rule
(the roadmap, section 9).>

## 5. The final test (sealed tickets, run once)

First-Time Fix {{final_ftf}} (95% interval {{final_ci}}) on {{n_final}} sealed tickets.
Settings: {{final_settings}}

{{final_measures_table}}

Tickets that were not fixed the first time:

{{final_failures}}

<Our predictions before the run, and one sentence on the difference to the development score.>

## 6. Limits

<What this result does not show: the offline reading model, an invented world, the number of tickets, what we did
not test.>

## 7. Extra

<Copilot Chat with our MCP servers (a screenshot and one refused call). Optional stages X1 to X3, if built.>

## 8. Score

<Our score with the rubric of the roadmap, section 11.4; the other group's score of our work, if exchanged.>
