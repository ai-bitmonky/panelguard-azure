# Concept build cards

A card is a small build task: 6 to 12 minutes, 3 to 5 small steps. You write the code yourself, or you ask GitHub
Copilot to write it. The same automatic checks judge both. Then you show that you understand the code that is now in
your file: Copilot cannot do that part for you.

There are 60 cards. They follow one investigation of panel inspection in five parts, and one more part about tools:

1. **One feature**: one feature, one weight and one bias; the full training loop by hand.
2. **Validation fails**: the trained model does not pass the validation gate.
3. **Three features**: three features from the readings, and a frozen test.
4. **Whole surface**: measurements from the whole panel surface, scaled with a declared recipe.
5. **Rare defects**: few defects in the data (class imbalance), class weights, cutoffs and costs.
6. **Tools and agents**: one MCP tool call, from the request to the audit line.

## The parts of a card
| Part | What you do |
|---|---|
| 1. Predict | Answer one question before you write code. You see your answer again at the end, next to the result. |
| 2. Build | Write each step (one function). Choose for each step: type it yourself, or ask Copilot with the ready prompt. Run the checks after each step. |
| 3. Prove | All checks pass. Run the program and read its output. |
| 4. Review | Answer questions about your own code. Then find the planted mistake in `buggy.py`, a version written by an AI assistant. |
| 5. Change | Change one value, run again, and compare the two outputs. |
| 6. Explain | Write one sentence in your own words. Then compare it with a model answer. |

## Work in VS Code
Open the repository folder in VS Code. Each card is one folder, for example `concepts/04_training_record/`.

1. Open the card's `README.md` (right-click, **Open Preview**). It has the whole card: the prediction question, the
   spec of each step, the prompts for Copilot, the hints and the answers (folded).
2. Write your prediction into `starter.py`: `MY_PREDICTION = "..."`.
3. Write each step inside its `# STEP n` ... `# END STEP n` part of `starter.py`.
4. Check your steps. Use one of these two ways:
   - The **Testing** panel (the flask icon on the left). Each step of each card is one test: Step 1, Step 2, ...
     A red test shows the message of the check. It says what is wrong. It does not show the code.
   - A terminal:
     ```bash
     cd concepts/04_training_record
     python checks.py       # checks every step and says what is wrong
     python starter.py      # runs the program; it says which step is not written yet
     ```
5. For the part "Find the bug", open `buggy.py`. Confirm your answer with `python checks.py buggy.py`.
6. For the part "Change", compare the two outputs with `code --diff before.txt after.txt`.

### Ask Copilot
- **The prompt of a step.** Each step in the card's `README.md` has a folded "Prompt for Copilot". Open Copilot Chat
  (Ctrl+Alt+I), paste the prompt, and read the code before you put it into `starter.py`. The prompt works in plain
  Copilot Chat. It asks Copilot to write only this step, to explain each line, and to ask you one question.
- **The Concept Coach.** In Copilot Chat, choose the agent **concept-coach** (file
  `.github/agents/concept-coach.agent.md`). The coach asks for your prediction first, gives a hint before code, writes
  only the step that you ask for, explains each line, never changes `checks.py`, and asks you one question about the
  code. Example request: "Card 04, Step 2".

Good habits with Copilot:
- Predict first. Then read the code before you paste it.
- Answer the question at the end of Copilot's answer before you go on.
- When a check fails, read its message. Fix the code; never change `checks.py`.
- Open `solutions/` only after you finish the card.

## Work in the browser
The page `concepts/cards.html` has all cards. The card list on the left shows the parts, your progress and a search
box. The page opens on the first card that you have not finished. The button at the top left hides the list, so the
code editor gets more room. The page needs the internet: the code editor (Monaco, the editor of VS Code) and Python
(Pyodide) come from the jsDelivr CDN. Without the editor CDN the page uses a plain text box; everything else works the
same. Your work is kept in this browser. Use **Download my file** to go on in VS Code.

Ways to open the page:
- **A double-click** on `concepts/cards.html`. Python then runs on the page itself.
- **A small web server** (Python runs in the background, and the Stop button works). In the repository folder:
  ```bash
  python -m http.server --directory concepts 8000
  ```
  Then open `http://localhost:8000/cards.html`.
- **GitHub Pages**, when it is turned on for the repository:
  `https://ai-bitmonky.github.io/panelguard-azure/concepts/cards.html`

## Work in GitHub Codespaces
Codespaces gives you real VS Code with Copilot in the browser, with nothing to install. On GitHub: **Code** →
**Codespaces** → **...** → **New with options**, then choose the dev container configuration
**Concept build cards (Python 3.12, GitHub Copilot)** (`.devcontainer/concepts/devcontainer.json`). Then work as in
"Work in VS Code" above. To use the browser page in Codespaces, run the web server command above; VS Code offers to
open port 8000.

## All cards
<!-- cards:start (generated by concepts/build_cards.py) -->

### One feature

| # | Card | Time | Folder |
|---|---|---|---|
| 1 | One training record: a computed feature and a recorded label, joined by the panel id | 6 to 8 min | [`04_training_record`](04_training_record/README.md) |
| 2 | Split the physical panels, not their photographs | 6 to 8 min | [`05_split_by_panel`](05_split_by_panel/README.md) |
| 3 | The starting weight and bias are declared values: w = 0 still gets a gradient | 6 to 8 min | [`06_declared_start`](06_declared_start/README.md) |
| 4 | Follow one number through the calculation: f, then w * f, then z = w * f + b | 6 to 8 min | [`07_follow_the_score`](07_follow_the_score/README.md) |
| 5 | The sigmoid turns a score into a probability: exact values and worksheet values | 7 to 9 min | [`08_sigmoid_exact_and_worksheet`](08_sigmoid_exact_and_worksheet/README.md) |
| 6 | Turn a probability into a loss: q is the probability of the recorded label, loss = -ln(q) | 6 to 8 min | [`09_probability_to_loss`](09_probability_to_loss/README.md) |
| 7 | One forward pass: the same w and b for all three panels, then the mean loss | 7 to 9 min | [`10_forward_pass_batch`](10_forward_pass_batch/README.md) |
| 8 | Count the four outcomes before you judge inspection quality: recall, precision, accuracy and a gate | 8 to 9 min | [`11_four_outcomes`](11_four_outcomes/README.md) |
| 9 | Separate probability, label and action: the label does not decide | 7 to 9 min | [`12_probability_label_action`](12_probability_label_action/README.md) |
| 10 | How the weight and the bias move the score: change of z = f * change of w + change of b | 7 to 9 min | [`13_weight_and_bias_move_the_score`](13_weight_and_bias_move_the_score/README.md) |
| 11 | A probability describes a label: p for damaged, 1 - p for accepted | 6 to 8 min | [`15_probability_describes_a_label`](15_probability_describes_a_label/README.md) |
| 12 | Does a probability of 0.68 mean what it says? Calibration checks groups of predictions | 7 to 9 min | [`16_calibration_on_groups`](16_calibration_on_groups/README.md) |
| 13 | The recorded label chooses q: two missed defects get the same action but different losses | 7 to 9 min | [`17_same_action_different_loss`](17_same_action_different_loss/README.md) |
| 14 | A small trial shows a useful direction: change b a little, compare the mean loss, read the slope | 6 to 8 min | [`20_small_trial_direction`](20_small_trial_direction/README.md) |
| 15 | Probe the slope before an update: forward and central differences, then reset the weight | 7 to 9 min | [`21_probe_the_slope`](21_probe_the_slope/README.md) |
| 16 | Change only b and shrink the step: the rate approaches the gradient of b | 7 to 9 min | [`22_shrink_the_step`](22_shrink_the_step/README.md) |
| 17 | Change only w: estimate the gradient of the loss with small trials | 6 to 8 min | [`23_change_only_w_gradient`](23_change_only_w_gradient/README.md) |
| 18 | Two local slopes: how p changes the loss, and how the score changes p | 6 to 8 min | [`25_local_slopes_loss_sigmoid`](25_local_slopes_loss_sigmoid/README.md) |
| 19 | Chain rule: multiply the two local slopes to get dL/dz | 6 to 8 min | [`27_chain_rule_multiply`](27_chain_rule_multiply/README.md) |
| 20 | Score gradient of each panel: three local slopes give g_z = p - y | 7 to 9 min | [`28_score_gradient_p_minus_y`](28_score_gradient_p_minus_y/README.md) |
| 21 | Send each score gradient to w and b, then average over the batch | 7 to 9 min | [`30_parameter_gradients_average`](30_parameter_gradients_average/README.md) |
| 22 | Mean reduction: average the batch contributions with the actual record count | 6 to 8 min | [`32_mean_reduction_batches`](32_mean_reduction_batches/README.md) |
| 23 | Two rounding lanes: the same update gives w = 0.286667 or w = 0.28 | 7 to 9 min | [`33_two_rounding_lanes`](33_two_rounding_lanes/README.md) |
| 24 | A new forward pass after the update: the worksheet lane at w = 0.28, b = -1.37 | 7 to 9 min | [`34_new_forward_pass_worksheet`](34_new_forward_pass_worksheet/README.md) |
| 25 | Fresh gradients at State 1, then the update to State 2 | 7 to 9 min | [`35_fresh_gradients_state_2`](35_fresh_gradients_state_2/README.md) |
| 26 | The training loop: forward pass, fresh gradients, update, and again | 7 to 9 min | [`37_training_loop_states`](37_training_loop_states/README.md) |
| 27 | Compare learning rates: every candidate restarts from the same model | 6 to 8 min | [`38_compare_learning_rates`](38_compare_learning_rates/README.md) |
| 28 | One update with learning rate 0.10, then evaluate the new model | 6 to 8 min | [`39_update_and_evaluate_rate_010`](39_update_and_evaluate_rate_010/README.md) |
| 29 | Epochs, batches and updates: one epoch is one complete pass through the training set | 7 to 9 min | [`41_epochs_batches_updates`](41_epochs_batches_updates/README.md) |
| 30 | Count epochs, updates and checkpoints: ceil(N / B) updates in one epoch | 6 to 8 min | [`43_epochs_updates_checkpoints`](43_epochs_updates_checkpoints/README.md) |
| 31 | Batch size changes the number of updates in an epoch | 6 to 8 min | [`44_batch_size_budget`](44_batch_size_budget/README.md) |

### Validation fails

| # | Card | Time | Folder |
|---|---|---|---|
| 32 | Different averages can still hide the difference: the collision at f = 3 | 6 to 8 min | [`45_same_mean_collision`](45_same_mean_collision/README.md) |
| 33 | Re-score the saved checkpoints on the revised validation set | 7 to 9 min | [`46_rescore_saved_checkpoints`](46_rescore_saved_checkpoints/README.md) |
| 34 | A low-loss checkpoint must still pass the gate: no cutoff gives recall 100% and FP <= 1 | 7 to 9 min | [`47_gate_no_feasible_cutoff`](47_gate_no_feasible_cutoff/README.md) |

### Three features

| # | Card | Time | Folder |
|---|---|---|---|
| 35 | Contrast h = /s1 - s2/ and direction d = s1 - s2 recover what the mean hides | 6 to 8 min | [`49_contrast_and_direction`](49_contrast_and_direction/README.md) |
| 36 | Teach the model the variation it lacked: train z = w_f f + w_h h + w_d d + b on 12 records | 8 to 9 min | [`50_train_three_features`](50_train_three_features/README.md) |
| 37 | Separate the effect of better features from better training coverage | 8 to 9 min | [`51_features_vs_coverage`](51_features_vs_coverage/README.md) |
| 38 | Three features pass the revised validation gate: choose the cutoff by a declared rule | 7 to 9 min | [`52_three_features_pass_gate`](52_three_features_pass_gate/README.md) |
| 39 | The three-feature model misses defects outside its view: the frozen test fails | 6 to 8 min | [`53_frozen_test_fails`](53_frozen_test_fails/README.md) |
| 40 | A new formula cannot reveal an unobserved defect: identical inputs give identical predictions | 6 to 8 min | [`54_identical_inputs_unseen_defect`](54_identical_inputs_unseen_defect/README.md) |

### Whole surface

| # | Card | Time | Folder |
|---|---|---|---|
| 41 | Write the measurement recipe before comparing models: calibration, patches, candidate rule | 7 to 9 min | [`56_measurement_recipe`](56_measurement_recipe/README.md) |
| 42 | Look across the surface for a connected thin line: crack length L in mm | 8 to 9 min | [`57_crack_length_connected`](57_crack_length_connected/README.md) |
| 43 | Compare the observed edge with the intact outline: missing area A in mm² | 7 to 9 min | [`58_chip_missing_area`](58_chip_missing_area/README.md) |
| 44 | Measure local variation before averaging it away: T = the largest patch texture score | 7 to 9 min | [`59_local_texture_score`](59_local_texture_score/README.md) |
| 45 | Scaling changes the numerical ruler, not the panel: divide by a declared reference | 6 to 8 min | [`60_scaling_declared_recipe`](60_scaling_declared_recipe/README.md) |
| 46 | Calculate the length scale from the training records: standard deviation, dividing by N | 6 to 8 min | [`62_length_scale_std`](62_length_scale_std/README.md) |
| 47 | Standardize a new value with the saved training mean and spread | 6 to 8 min | [`63_standardize_with_saved_scale`](63_standardize_with_saved_scale/README.md) |
| 48 | Six input slots: each feature, divisor and weight in the same position | 7 to 9 min | [`64_six_input_slots`](64_six_input_slots/README.md) |
| 49 | Count the training labels before you discuss imbalance | 6 to 7 min | [`66_count_training_labels`](66_count_training_labels/README.md) |
| 50 | Choose the cutoff on validation, freeze it, then test once | 7 to 9 min | [`67_choose_cutoff_then_test_once`](67_choose_cutoff_then_test_once/README.md) |

### Rare defects

| # | Card | Time | Folder |
|---|---|---|---|
| 51 | Rare defects: a 99% accuracy that catches no defect | 6 to 8 min | [`69_high_accuracy_baseline`](69_high_accuracy_baseline/README.md) |
| 52 | See how the class counts enter the training loss | 6 to 8 min | [`71_class_counts_in_the_loss`](71_class_counts_in_the_loss/README.md) |
| 53 | Calculate balanced class weights instead of guessing them | 7 to 9 min | [`72_balanced_class_weights`](72_balanced_class_weights/README.md) |
| 54 | A class weight changes the gradient and the update | 7 to 9 min | [`74_class_weight_in_the_update`](74_class_weight_in_the_update/README.md) |
| 55 | Moving the cutoff on frozen scores cannot meet every target | 7 to 8 min | [`75_cutoff_on_frozen_scores`](75_cutoff_on_frozen_scores/README.md) |
| 56 | Cost minimization and a hard release gate are different goals | 6 to 7 min | [`76_cost_and_release_gate`](76_cost_and_release_gate/README.md) |
| 57 | Rarer defects make false alarms dominate the review queue | 6 to 7 min | [`77_prevalence_and_precision`](77_prevalence_and_precision/README.md) |
| 58 | Repeat rare records or use fewer common records | 7 to 8 min | [`78_oversample_undersample`](78_oversample_undersample/README.md) |
| 59 | SMOTE makes a synthetic feature vector, not a newly inspected panel | 7 to 9 min | [`79_smote_interpolation`](79_smote_interpolation/README.md) |

### Tools and agents

| # | Card | Time | Folder |
|---|---|---|---|
| 60 | One MCP tool call: the host checks the arguments, the server checks the role | 10 to 12 min | [`90_one_mcp_tool_call`](90_one_mcp_tool_call/README.md) |

<!-- cards:end -->

## For trainers and card authors
- `card.json` in each card folder is the single source of the card text. `python concepts/build_cards.py` writes each
  card's `README.md`, the card table above, and the page `concepts/cards.html`. `python concepts/build_cards.py --check`
  says if they are out of date.
- `card.json` has `"part"` (one of the six parts above) and `"order"` (a number): the card list and the table use them.
- The page template is `concepts/_cards_template.html`.
- A room without internet: put the Pyodide 314.0.8 files into `concepts/pyodide/` and serve the folder over http, as
  above. Python then loads from the local copy, and the editor uses the plain text box.
- Check a card: `python checks.py solutions/solution.py` passes every step; `python checks.py buggy.py` fails exactly
  one step; `python -m pytest tests/concepts` runs these checks for all cards.
- `concepts/_archive/` keeps a retired card. It is not on the page, not in the table and not in the tests.
