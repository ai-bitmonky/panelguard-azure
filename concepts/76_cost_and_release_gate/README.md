# Cost minimization and a hard release gate are different goals

Choose the class weight and the cutoff as one procedure on validation. Two possible outcomes: A has 1 miss and 4 false alarms, B has 0 misses and 7 false alarms. With a miss cost of 5 and a false-alarm cost of 1, B is cheaper (7 against 9), but both fail the gate 'no miss AND at most 1 false alarm'. You write the cost, the gate, and a selection that puts the gate first.

Time: 6 to 7 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Outcome**: the counts of one candidate procedure on validation, here misses (FN) and false alarms (FP).
- **Cost rule**: a fixed cost per error type. Here a miss costs 5 and a false alarm costs 1.
- **Release gate**: hard limits that must all hold. Here 0 misses AND at most 1 false alarm.
- **INVESTIGATE**: the decision when no candidate passes. Improve the evidence or the model; do not pick a failing candidate.

## 1. Predict (before you write code)
Outcome A: 1 miss and 4 false alarms. Outcome B: 0 misses and 7 false alarms. A miss costs 5, a false alarm costs 1. The release gate is: 0 misses AND at most 1 false alarm. Which outcome may be released?

- `"A"`
- `"B"`: B, because it is cheaper
- `"neither"`: Neither

Write your answer into `starter.py`, for example `MY_PREDICTION = "A"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/76_cost_and_release_gate
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The cost of one outcome
Write `outcome_cost(misses, false_alarms, miss_cost, false_alarm_cost)`.
- Return `misses * miss_cost + false_alarms * false_alarm_cost`.
- Use the parameters, not MISS_COST and FALSE_ALARM_COST from the top of the file.
- Expected with a miss cost of 5 and a false-alarm cost of 1: A (1 miss, 4 false alarms) gives `9`; B (0 misses, 7 false alarms) gives `7`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Cost and the release gate"). Write only Step 1.

Context: Candidate inspection procedures (model, class weight, cutoff) were counted on validation. Each outcome is a dict with the keys name, misses (missed cracks, FN) and false_alarms (FP). A cost rule gives each error type a cost. A release gate sets hard limits: max_misses and max_false_alarms. Step 1 computes the cost of one validation outcome from a cost rule.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def outcome_cost(misses, false_alarms, miss_cost, false_alarm_cost):
    """Return misses * miss_cost + false_alarms * false_alarm_cost."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `outcome_cost(misses, false_alarms, miss_cost, false_alarm_cost)`.
- Return `misses * miss_cost + false_alarms * false_alarm_cost`.
- Use the parameters, not MISS_COST and FALSE_ALARM_COST from the top of the file.
- Expected with a miss cost of 5 and a false-alarm cost of 1: A (1 miss, 4 false alarms) gives `9`; B (0 misses, 7 false alarms) gives `7`.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

Two products and one sum.
</details>

<details><summary>Hint 2</summary>

Keep each error type with its own cost: misses with miss_cost.
</details>

### Step 2. The release gate: every limit must hold
Write `passes_release_gate(outcome, gate)`.
- `outcome` is a dict with the keys `misses` and `false_alarms`. `gate` is a dict with the keys `max_misses` and `max_false_alarms`.
- Return `True` only when misses <= max_misses AND false_alarms <= max_false_alarms. Else `False`.
- Use the limits from `gate`, not fixed numbers.
- Expected with the gate 0 misses, at most 1 false alarm: A gives `False`, B gives `False`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Cost and the release gate"). Write only Step 2.

Context: Candidate inspection procedures (model, class weight, cutoff) were counted on validation. Each outcome is a dict with the keys name, misses (missed cracks, FN) and false_alarms (FP). A cost rule gives each error type a cost. A release gate sets hard limits: max_misses and max_false_alarms. Step 2 is the hard release gate: 100% recall (0 misses) and at most 1 false alarm.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def passes_release_gate(outcome, gate):
    """True when misses <= gate["max_misses"] AND false_alarms <= gate["max_false_alarms"]."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `passes_release_gate(outcome, gate)`.
- `outcome` is a dict with the keys `misses` and `false_alarms`. `gate` is a dict with the keys `max_misses` and `max_false_alarms`.
- Return `True` only when misses <= max_misses AND false_alarms <= max_false_alarms. Else `False`.
- Use the limits from `gate`, not fixed numbers.
- Expected with the gate 0 misses, at most 1 false alarm: A gives `False`, B gives `False`.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

One line with `and`.
</details>

<details><summary>Hint 2</summary>

A limit includes its value: 1 false alarm passes 'at most 1'.
</details>

### Step 3. Gate first, then cost
Write `select_outcome(outcomes, gate, miss_cost, false_alarm_cost)`.
- `outcomes` is a list of dicts with the keys `name`, `misses`, `false_alarms`.
- First keep only the outcomes that pass the gate (Step 2).
- If none passes, return the text `"INVESTIGATE"`.
- Else return the `name` of the passing outcome with the lowest cost (Step 1). On a tie, the first.
- Expected for A and B: `"INVESTIGATE"`. B is cheaper (7 < 9), but both fail the gate.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Cost and the release gate"). Write only Step 3.

Context: Candidate inspection procedures (model, class weight, cutoff) were counted on validation. Each outcome is a dict with the keys name, misses (missed cracks, FN) and false_alarms (FP). A cost rule gives each error type a cost. A release gate sets hard limits: max_misses and max_false_alarms. Step 3 selects the outcome to release: the gate decides first, the cost only among passing outcomes.

The file already has these lines (outside Step 3):
```python
def outcome_cost(misses, false_alarms, miss_cost, false_alarm_cost): ...  # Step 1
def passes_release_gate(outcome, gate): ...  # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def select_outcome(outcomes, gate, miss_cost, false_alarm_cost):
    """Return the name of the cheapest outcome that passes the gate, or "INVESTIGATE" if none passes."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `select_outcome(outcomes, gate, miss_cost, false_alarm_cost)`.
- `outcomes` is a list of dicts with the keys `name`, `misses`, `false_alarms`.
- First keep only the outcomes that pass the gate (Step 2).
- If none passes, return the text `"INVESTIGATE"`.
- Else return the `name` of the passing outcome with the lowest cost (Step 1). On a tie, the first.
- Expected for A and B: `"INVESTIGATE"`. B is cheaper (7 < 9), but both fail the gate.

Rules:
- Use only the Python standard library.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

A list comprehension with passes_release_gate keeps the passing outcomes.
</details>

<details><summary>Hint 2</summary>

Among the passing outcomes, find the one with the lowest outcome_cost (Step 1). Return its name, not the dict.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Cost rule: a miss costs 5, a false alarm costs 1
Release gate: misses <= 0 AND false alarms <= 1

outcome  misses  false alarms  cost  gate
   A       1          4          9   FAIL
   B       0          7          7   FAIL

Cheapest by cost alone: B
Decision (gate first, then cost): INVESTIGATE

Your prediction: (not written)
Result: neither (INVESTIGATE)
```
Read the table: A costs 9 and fails the gate; B costs 7 and fails the gate. Cost alone would choose B. The decision with the gate first is INVESTIGATE.

Your prediction and the result: Neither. A costs 5 x 1 + 1 x 4 = 9 and B costs 5 x 0 + 1 x 7 = 7, so B is cheaper under this cost rule. But A misses a crack and B has 7 false alarms: both fail the gate. The decision is INVESTIGATE.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 3 that keeps only the outcomes that pass the gate. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. This line runs before any cost is compared. A cheap outcome that fails the gate never competes.
   </details>

2. If you change only the cutoff, do you retrain the model? If you change the training class weight?
   - a) Retrain for both.
   - b) Cutoff: no retraining. Class weight: yes, refit the model, because the weight changes the training objective.
   - c) Retrain for neither.
   - d) Cutoff: retrain. Class weight: no.

   <details><summary>Answer</summary>

   b) The cutoff acts on the scores of a fitted model. The class weight acts during fitting. So each candidate weight is a separately trained candidate, and for each one you sweep the cutoffs on validation.
   </details>

3. May the final test choose the winner among the candidates?
   - a) Yes, the test is the most reliable set.
   - b) No. Validation selects the (model, weight, cutoff). Then everything is frozen and the fresh test is used once.
   - c) Yes, if the validation results are tied.
   - d) No, the training set chooses.

   <details><summary>Answer</summary>

   b) If the test chooses, its result is no longer fresh evidence about the frozen procedure.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The costs are computed wrongly.
   - b) The cheapest outcome is taken from ALL outcomes, so B is released although it fails the gate.
   - c) The gate rejects outcome A wrongly.
   - d) INVESTIGATE is returned too often.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 47: `best = min(outcomes, key=lambda o: outcome_cost(o["misses"], o["false_alarms"], miss_cost, false_alarm_cost))`. b) The function never applies the gate: it picks the cheapest of all outcomes. B wins on cost and is released with 7 false alarms. A cost rule cannot replace a hard release gate. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Suppose a better candidate gives outcome B only 1 false alarm: in OUTCOMES, set B to `{"name": "B", "misses": 0, "false_alarms": 1}`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing, B was already the cheapest.
- b) B now costs 1 and passes the gate, so the decision becomes B.
- c) A now passes too.
- d) The decision stays INVESTIGATE.

<details><summary>Answer</summary>

b) With 0 misses and 1 false alarm, B meets both limits. It is the only passing outcome, so it is selected. Its cost, 1, matters only now that it passes.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must the release gate be checked before the cost is compared? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The gate states limits that every released procedure must meet, while the cost only ranks procedures, so a cheaper procedure that fails the gate must not be released, and when none passes the right decision is to investigate.

- [ ] I said that the gate is a hard limit and the cost is a ranking.
- [ ] I said that a cheaper but failing outcome must not be released.
- [ ] I said what to do when nothing passes: investigate.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
