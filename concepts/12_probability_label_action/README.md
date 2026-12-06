# Separate probability, label and action: the label does not decide

The model path goes from the readings to f, z and p. A cutoff that we choose turns p into an action: REVIEW or NO REVIEW. The decision uses p and the cutoff only. The inspector label joins only after the prediction, to judge the action.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Probability (p)**: a number from 0 to 1 that the model computes from the readings.
- **Cutoff (c)**: the value that we choose. REVIEW if p >= c, otherwise NO REVIEW. Here c = 0.50.
- **Action**: REVIEW or NO REVIEW. It is the decision made from p and c.
- **Label (y)**: the inspector's recorded answer. 1 = damaged, 0 = accepted. The prediction never creates it.
- **Outcome**: TP, FP, TN or FN. It compares the action with the label, after the prediction.

## 1. Predict (before you write code)
Panel P102 has the readings (2, 4). The inspector found no defect on it (label 0). The model uses w = 0.50, b = -1.25 and the cutoff 0.50. Which action will the program give P102?

- `"REVIEW"`
- `"NO REVIEW"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "REVIEW"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/12_probability_label_action
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Action: compare p with the cutoff
Write `decide_action(p, cutoff)`.
- Inputs: the probability `p` and the `cutoff`. Nothing else: the label is not an input.
- Return the text `"REVIEW"` when `p` is at or above the cutoff. A value of `p` equal to the cutoff gives REVIEW. Otherwise return the text `"NO REVIEW"`.
- Use the parameter `cutoff`, not `CUTOFF` from the top of the file.
- Expected with the cutoff 0.50: P101 (p = 0.44) `NO REVIEW`, P102 (p = 0.56) `REVIEW`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probability, label, action"). Write only Step 1.

Context: A small classifier for three panels. The model path turns the readings into f (mean), z = w * f + b and p = 1 / (1 + exp(-z)). A cutoff turns p into an action, REVIEW or NO REVIEW. The inspector label (1 = damaged, 0 = accepted) is used only after the prediction, to judge the action. The file already has feature(readings), score(f, w, b), probability(z) and outcome(action, label) (returns TP, FP, TN or FN). Step 1 turns the probability p into an action with a cutoff. The label is not used.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def decide_action(p, cutoff):
    """Return "REVIEW" when p is at or above the cutoff, else "NO REVIEW"."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `decide_action(p, cutoff)`.
- Inputs: the probability `p` and the `cutoff`. Nothing else: the label is not an input.
- Return the text `"REVIEW"` when `p` is at or above the cutoff. A value of `p` equal to the cutoff gives REVIEW. Otherwise return the text `"NO REVIEW"`.
- Use the parameter `cutoff`, not `CUTOFF` from the top of the file.
- Expected with the cutoff 0.50: P101 (p = 0.44) `NO REVIEW`, P102 (p = 0.56) `REVIEW`.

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

"At or above" means that the comparison includes the equal case.
</details>

<details><summary>Hint 2</summary>

One `if` is enough. Return the exact texts: capital letters, and one space in NO REVIEW.
</details>

### Step 2. The model path: readings -> f, z, p, action
Write `predict(readings, w, b, cutoff)`. It has no label parameter.
- Compute `f = feature(readings)`, `z = score(f, w, b)`, `p = probability(z)` with the given functions, and the action with `decide_action(p, cutoff)` from Step 1.
- Return a dict with exactly the keys `"f"`, `"z"`, `"p"`, `"action"`. Do not round.
- Expected for P101 `(1, 3)` with w = 0.50, b = -1.25, cutoff 0.50: f `2.0`, z `-0.25`, p `0.4378`, action `NO REVIEW`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probability, label, action"). Write only Step 2.

Context: A small classifier for three panels. The model path turns the readings into f (mean), z = w * f + b and p = 1 / (1 + exp(-z)). A cutoff turns p into an action, REVIEW or NO REVIEW. The inspector label (1 = damaged, 0 = accepted) is used only after the prediction, to judge the action. The file already has feature(readings), score(f, w, b), probability(z) and outcome(action, label) (returns TP, FP, TN or FN). Step 2 is the whole model path for one panel. It must work for a new panel that has no label yet.

The file already has these lines (outside Step 2):
```python
def feature(readings): ...   # given: the mean
def score(f, w, b): ...      # given: w * f + b
def probability(z): ...      # given: 1 / (1 + exp(-z))
def decide_action(p, cutoff): ...  # Step 1
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def predict(readings, w, b, cutoff):
    """Return {"f", "z", "p", "action"} for one panel. There is no label here."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `predict(readings, w, b, cutoff)`. It has no label parameter.
- Compute `f = feature(readings)`, `z = score(f, w, b)`, `p = probability(z)` with the given functions, and the action with `decide_action(p, cutoff)` from Step 1.
- Return a dict with exactly the keys `"f"`, `"z"`, `"p"`, `"action"`. Do not round.
- Expected for P101 `(1, 3)` with w = 0.50, b = -1.25, cutoff 0.50: f `2.0`, z `-0.25`, p `0.4378`, action `NO REVIEW`.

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

Four lines, one per value, in the order f, z, p, action.
</details>

<details><summary>Hint 2</summary>

Use the parameters w, b and cutoff, not W, B and CUTOFF.
</details>

### Step 3. Compare only after the prediction
Write `judge_after(panels, w, b, cutoff)`.
- `panels`: a list of dicts with the keys `"id"`, `"readings"` and `"label"`.
- For each panel: first the action, from `predict(readings, w, b, cutoff)` (Step 2). The label is not used for it. Then the outcome, from the given `outcome(action, label)`.
- Return a list of dicts with the keys `"panel"`, `"action"`, `"label"`, `"outcome"`, in the order of `panels`.
- Expected: P101 `NO REVIEW`, label 0, `TN`. P102 `REVIEW`, label 0, `FP`. P103 `REVIEW`, label 1, `TP`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probability, label, action"). Write only Step 3.

Context: A small classifier for three panels. The model path turns the readings into f (mean), z = w * f + b and p = 1 / (1 + exp(-z)). A cutoff turns p into an action, REVIEW or NO REVIEW. The inspector label (1 = damaged, 0 = accepted) is used only after the prediction, to judge the action. The file already has feature(readings), score(f, w, b), probability(z) and outcome(action, label) (returns TP, FP, TN or FN). Step 3 joins the inspector label to the decision, only to measure if the decision was right.

The file already has these lines (outside Step 3):
```python
def predict(readings, w, b, cutoff): ...  # Step 2: returns {"f", "z", "p", "action"}
def outcome(action, label): ...  # given: returns "TP", "FP", "TN" or "FN"
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def judge_after(panels, w, b, cutoff):
    """Return {"panel", "action", "label", "outcome"} per panel: decide first, then compare with the label."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `judge_after(panels, w, b, cutoff)`.
- `panels`: a list of dicts with the keys `"id"`, `"readings"` and `"label"`.
- For each panel: first the action, from `predict(readings, w, b, cutoff)` (Step 2). The label is not used for it. Then the outcome, from the given `outcome(action, label)`.
- Return a list of dicts with the keys `"panel"`, `"action"`, `"label"`, `"outcome"`, in the order of `panels`.
- Expected: P101 `NO REVIEW`, label 0, `TN`. P102 `REVIEW`, label 0, `FP`. P103 `REVIEW`, label 1, `TP`.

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

`predict(...)["action"]` gives the action. Only after that, read `panel["label"]`.
</details>

<details><summary>Hint 2</summary>

If you change a label, the action of that panel must stay the same. Only the outcome may change.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Probability, label, action
w = 0.50   b = -1.25   cutoff = 0.50
Rule: REVIEW if p >= cutoff. Example: p = 0.44 -> NO REVIEW

Part 1. The model decides. The label is not used here.
panel  readings      f      z      p  action
P101   (1, 3)     2.00  -0.25   0.44  NO REVIEW
P102   (2, 4)     3.00   0.25   0.56  REVIEW
P103   (3, 5)     4.00   0.75   0.68  REVIEW

Part 2. Now open the inspector labels and judge each action.
panel  action     label  outcome
P101   NO REVIEW  0      TN
P102   REVIEW     0      FP
P103   REVIEW     1      TP

Outcomes: TP 1   FP 1   TN 1   FN 0

Your prediction for P102: (not written)
Result for P102: REVIEW (p = 0.56, cutoff = 0.50, label = 0)
```
Read Part 1 and Part 2 of the output. Part 1 has no label column: the model decides from the readings only. P101: 0.44 < 0.50, so NO REVIEW; compared with its label 0 after the prediction, this is a true negative (TN). P102 gets REVIEW although its label is 0: Part 2 shows this action as FP, a false alarm.

Your prediction and the result: The program gives P102 the action REVIEW: f = 3.0, z = 0.25, p = 0.56, and 0.56 is at or above the cutoff 0.50. The label 0 does not change this, because the label is not used to decide. Judged against the label, the action is a false alarm (FP).

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that turns the probability into an action. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. This comparison is the only place where a probability becomes an action. The cutoff is a choice: change it, and the actions change, but p stays the same.
   </details>

2. Which of your three functions use the inspector label?
   - a) decide_action
   - b) predict
   - c) judge_after only
   - d) all three

   <details><summary>Answer</summary>

   c) decide_action and predict have no label parameter. Only judge_after reads the label, after the action is fixed. This is why predict can decide for a new panel that has no label yet.
   </details>

3. The inspector changes the label of P101 from 0 to 1. What changes in the output of your program?
   - a) The action of P101.
   - b) p of P101.
   - c) Only the outcome of P101: TN becomes FN.
   - d) Nothing.

   <details><summary>Answer</summary>

   c) The prediction never uses the label, so f, z, p and the action stay the same. The judgement changes: NO REVIEW for a damaged panel is a missed defect (FN).
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and prints the same table for the three panels. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) P101 gets the wrong action.
   - b) A panel with p exactly equal to the cutoff gets NO REVIEW instead of REVIEW.
   - c) The probability can be above 1.
   - d) The label is used to choose the action.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 53: `if p > cutoff:`. b) The docstring and the rule say: REVIEW if p >= c. `>` leaves out the equal case. The three panels do not show it, because none of them has p = 0.50. A panel with z = 0 has p = 0.50 and would get NO REVIEW. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Change the cutoff from 0.50 to 0.40: in the given numbers, set `CUTOFF = 0.40`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) f, z and p of every panel.
- b) Only the action of P101, and so its outcome: TN becomes FP.
- c) The action of every panel.
- d) Nothing, because the cutoff is not used.

<details><summary>Answer</summary>

b) p of P101 is 0.44. It is below 0.50 but above 0.40, so its action becomes REVIEW. f, z and p do not change, because only the action uses the cutoff. Now there are 2 false alarms (FP 2). A lower cutoff sends more panels to review.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is a probability not a label? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A probability is a number from 0 to 1 that the model computes from the readings, a label is the answer that the inspector recorded, and the action comes from the probability and a cutoff that we choose, while the label is used only afterwards to judge the action.

- [ ] I said that the model computes the probability from the readings.
- [ ] I said that the label is the inspector's answer, not a model output.
- [ ] I said that a cutoff turns the probability into an action, and the label only judges that action.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
