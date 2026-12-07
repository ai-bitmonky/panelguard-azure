# A probability of 0.68 is checked on a group: calibration compares predictions with observed labels

One panel is damaged or not: it cannot show if 0.68 is right. Calibration takes a group of independent panels with similar probabilities and compares their average predicted probability with the observed fraction of damaged labels. You compute both and build a small calibration table for three score ranges.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Calibration**: the predicted probabilities match the observed frequencies. In a group with an average prediction of 0.68, about 68% of the panels are damaged.
- **Observed fraction**: the number of panels with the label damaged (y = 1), divided by the number of panels in the group. The labels come from the independent inspector.
- **Gap**: observed fraction minus average predicted probability.
- **Ranking**: do damaged panels tend to get higher scores? A different question.
- **Cutoff**: which probabilities trigger a review? Also a different question.
- **Sampling variation**: a group of 100 panels will not have exactly 68 defects. The counts vary.

## 1. Predict (before you write code)
One panel gets p = 0.68 and the inspector finds that it is damaged. Does this one panel prove that the model's 0.68 is calibrated?

- `"yes"`: Yes
- `"no"`: No

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/16_calibration_on_groups
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The average predicted probability of a group
Write `mean_predicted(group)`.
- `group`: a list of `(p, y)` pairs.
- Return the mean of the p values. Do not round.
- Expected for the 100 panels near 0.68: `0.68`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Calibration on groups"). Write only Step 1.

Context: A calibration check for a panel-inspection model. Each prediction is a pair (p, y): p is the model's probability of damaged, y is the label recorded by the independent inspector (1 = damaged, 0 = accepted). The check compares groups of predictions with their labels. Step 1 summarises what the model predicted for a group.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def mean_predicted(group):
    """Return the mean of the p values of the (p, y) pairs."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `mean_predicted(group)`.
- `group`: a list of `(p, y)` pairs.
- Return the mean of the p values. Do not round.
- Expected for the 100 panels near 0.68: `0.68`.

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

Use only the first value of each pair, p, and add these values.
</details>

<details><summary>Hint 2</summary>

Divide by `len(group)`.
</details>

### Step 2. The observed fraction of damaged labels
Write `observed_fraction(group)`.
- `group`: a list of `(p, y)` pairs.
- Return the number of pairs with y = 1, divided by the number of pairs. Use the labels y only: they come from the independent inspector. Do not use p here.
- Expected for the 100 panels near 0.68: 70 damaged, so `0.7`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Calibration on groups"). Write only Step 2.

Context: A calibration check for a panel-inspection model. Each prediction is a pair (p, y): p is the model's probability of damaged, y is the label recorded by the independent inspector (1 = damaged, 0 = accepted). The check compares groups of predictions with their labels. Step 2 counts what the independent inspector actually found in the group.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def observed_fraction(group):
    """Return the fraction of pairs with the label y = 1."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `observed_fraction(group)`.
- `group`: a list of `(p, y)` pairs.
- Return the number of pairs with y = 1, divided by the number of pairs. Use the labels y only: they come from the independent inspector. Do not use p here.
- Expected for the 100 panels near 0.68: 70 damaged, so `0.7`.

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

Each label is 0 or 1, so the sum of the labels is the number of damaged panels.
</details>

<details><summary>Hint 2</summary>

Do not compare p with 0.5: that counts the model's own calls, not the real labels.
</details>

### Step 3. A calibration table for several score ranges
Write `calibration_table(predictions, ranges)`.
- `ranges`: a list of `(lo, hi)` pairs. A prediction belongs to a range when `lo < p <= hi`.
- For each range, in order: take the pairs of that range. Skip a range that has no pairs.
- For each range with pairs, return a dict with the keys `"range"` (the `(lo, hi)` pair), `"count"`, `"predicted"` (Step 1), `"observed"` (Step 2) and `"gap"` = observed - predicted.
- Expected for the range (0.5, 0.8): count `100`, predicted `0.68`, observed `0.7`, gap `0.02`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Calibration on groups"). Write only Step 3.

Context: A calibration check for a panel-inspection model. Each prediction is a pair (p, y): p is the model's probability of damaged, y is the label recorded by the independent inspector (1 = damaged, 0 = accepted). The check compares groups of predictions with their labels. Step 3 checks other score ranges too, not only the group near 0.68.

The file already has these lines (outside Step 3):
```python
def mean_predicted(group): ...     # Step 1
def observed_fraction(group): ...  # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def calibration_table(predictions, ranges):
    """Return one dict {"range", "count", "predicted", "observed", "gap"} per range that has pairs."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `calibration_table(predictions, ranges)`.
- `ranges`: a list of `(lo, hi)` pairs. A prediction belongs to a range when `lo < p <= hi`.
- For each range, in order: take the pairs of that range. Skip a range that has no pairs.
- For each range with pairs, return a dict with the keys `"range"` (the `(lo, hi)` pair), `"count"`, `"predicted"` (Step 1), `"observed"` (Step 2) and `"gap"` = observed - predicted.
- Expected for the range (0.5, 0.8): count `100`, predicted `0.68`, observed `0.7`, gap `0.02`.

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

For one range, keep only the pairs whose p is inside it: lo < p <= hi. A list comprehension with an `if` does this.
</details>

<details><summary>Hint 2</summary>

The gap is observed minus predicted. A positive gap: more defects than the model predicted.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Calibration on groups

Part 1. 100 independent panels near 0.68
Average predicted probability = 0.68
Observed: 70 damaged, 30 accepted -> 70 / 100 = 0.70
Gap = 0.70 - 0.68 = +0.02

Part 2. Calibration table: check other score ranges too
range        count  predicted  observed    gap
0.0 - 0.5      30      0.30      0.27  -0.03
0.5 - 0.8     100      0.68      0.70  +0.02
0.8 - 1.0      30      0.90      0.93  +0.03

Your prediction: (not written)
Result: no. One label is 0 or 1; a group shows 0.70.
```
Read Parts 1 and 2 of the output. Part 1 is the worked count: average prediction 0.68, observed 70 / 100 = 0.70, gap 0.02. Part 2 checks three score ranges. These counts explain the check. They are not a new test of the model.

Your prediction and the result: No. One panel is damaged (1) or not (0); it can never show 0.68. Compare groups of predictions with independent labels: 100 panels near 0.68 have 70 damaged, an observed fraction of 0.70. The gap is 0.02: close in this group. Check the other score ranges too.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that uses the inspector labels. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The observed fraction must come from the independent labels. The model's own probabilities are the other side of the comparison.
   </details>

2. A second group of 100 independent panels near 0.68 has 66 damaged. Does this show that the model is badly calibrated?
   - a) Yes, because 66 is not 68.
   - b) No. Counts vary from group to group (sampling). 0.66 is close to 0.68.
   - c) Yes, the model must be retrained.
   - d) No, because calibration does not use labels.

   <details><summary>Answer</summary>

   b) Do not demand exactly 68 defects in every 100 panels. Sampling causes variation. A large gap, or the same direction of gap in many groups, is a reason to check the model.
   </details>

3. Your table has a range with predicted 0.30 and observed 0.27. Which question does this row answer?
   - a) Ranking: do defects get higher scores?
   - b) Calibration: do predicted probabilities match observed frequencies?
   - c) Cutoff: which scores trigger review?
   - d) Accuracy.

   <details><summary>Answer</summary>

   b) Calibration compares the predicted probability with the observed frequency in a group. Ranking and the cutoff are separate questions.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The average prediction is wrong.
   - b) The observed fraction counts the model's own calls (p >= 0.5) instead of the inspector's labels. The model is compared with itself.
   - c) The gap has the wrong sign.
   - d) Ranges with no pairs are not skipped.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 35: `damaged = sum(1 for p, y in group if p >= 0.5)`. b) Calibration compares the predictions with independent labels. This version never reads y: the group near 0.68 gets the observed fraction 1.00, because every p there is above 0.5. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Suppose the inspector had found only 60 damaged panels in the group near 0.68: in the given numbers, set `DAMAGED_PER_20 = 12`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The average prediction falls to 0.60.
- b) Only the observed fraction of that group: 0.60, gap -0.08. The model predicted more defects than the inspector found.
- c) All three ranges change.
- d) Nothing, because the probabilities are the same.

<details><summary>Answer</summary>

b) The model's probabilities did not change, only the labels. A negative gap means that the probabilities in this range are too high: the model is over-confident there.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can one panel not show that a probability of 0.68 is calibrated? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

One panel has the label 0 or 1 and never 0.68, so calibration compares the average predicted probability of a group of independent panels with the observed fraction of damaged labels in that group.

- [ ] I said that one label is only 0 or 1.
- [ ] I said that calibration uses a group of independent panels.
- [ ] I said that it compares the average prediction with the observed fraction.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
