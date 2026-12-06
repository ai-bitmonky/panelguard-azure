# Score, probability, action: the label does not decide

You write the five functions of a small classifier for three panels. A feature becomes a score, the score becomes a probability, and a cutoff turns the probability into an action. The inspector label is used only at the end, to judge each action.

Time: 10 to 12 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Feature (f)**: one number made from the readings of a panel. Here it is the mean of the readings.
- **Score (z)**: w * f + b. The weight w and the bias b are the same for every panel.
- **Probability (p)**: a number from 0 to 1 that the model computes from the score.
- **Cutoff**: the value that we choose. p at or above the cutoff gives the action REVIEW.
- **Label**: the inspector's recorded answer. 1 = defect, 0 = no defect.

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
cd concepts/01_score_probability_action
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Feature: the mean of the readings
Write `feature(readings)`.
- Input: `readings`, a tuple of numbers, for example `(1, 3)`.
- Return the mean of all readings, as a float. The mean is the sum of the readings divided by the number of readings.
- It must work for any number of readings: `(2, 4, 9)` gives `5.0`.
- Expected for the three panels: P101 `2.0`, P102 `3.0`, P103 `4.0`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score, probability, action"). Write only Step 1.

Context: A small classifier for three panels. Each panel has a tuple of sensor readings. The program turns the readings into a feature f, the feature into a score z, the score into a probability p, and p into an action (REVIEW or NO REVIEW). The inspector label is used only at the end, to judge each action. Step 1 turns the readings of one panel into one number, the feature f.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def feature(readings):
    """Return the mean of all readings in the tuple, as a float."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `feature(readings)`.
- Input: `readings`, a tuple of numbers, for example `(1, 3)`.
- Return the mean of all readings, as a float. The mean is the sum of the readings divided by the number of readings.
- It must work for any number of readings: `(2, 4, 9)` gives `5.0`.
- Expected for the three panels: P101 `2.0`, P102 `3.0`, P103 `4.0`.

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

Python has `sum()` for the sum of a tuple and `len()` for the number of items in it.
</details>

<details><summary>Hint 2</summary>

Use normal division `/`. Integer division `//` drops the .5: the mean of `(1, 2)` is 1.5, not 1.
</details>

### Step 2. Score: z = w * f + b
Write `score(f, w, b)`.
- Inputs: the feature `f`, the weight `w` and the bias `b`.
- Return the score `z = w * f + b`, as a float. Do not round it.
- Use the parameters `w` and `b`, not `W` and `B` from the top of the file. The checks call the function with other numbers.
- Expected with w = 0.50 and b = -1.25: P101 `-0.25`, P102 `0.25`, P103 `0.75`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score, probability, action"). Write only Step 2.

Context: A small classifier for three panels. Each panel has a tuple of sensor readings. The program turns the readings into a feature f, the feature into a score z, the score into a probability p, and p into an action (REVIEW or NO REVIEW). The inspector label is used only at the end, to judge each action. Step 2 turns the feature f into a score z with a weight w and a bias b. The same w and b are used for every panel.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def score(f, w, b):
    """Return the score z = w * f + b."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `score(f, w, b)`.
- Inputs: the feature `f`, the weight `w` and the bias `b`.
- Return the score `z = w * f + b`, as a float. Do not round it.
- Use the parameters `w` and `b`, not `W` and `B` from the top of the file. The checks call the function with other numbers.
- Expected with w = 0.50 and b = -1.25: P101 `-0.25`, P102 `0.25`, P103 `0.75`.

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

The same w and b are used for every panel. Only f changes from panel to panel.
</details>

<details><summary>Hint 2</summary>

Multiply first, then add: `w * f` is one term, and `b` is added to it. Python does the multiplication first, so you need no brackets.
</details>

### Step 3. Probability: p = 1 / (1 + exp(-z))
Write `probability(z)`.
- Input: the score `z`.
- Return `p = 1 / (1 + exp(-z))`, a float between 0 and 1. This function is called the sigmoid.
- Use `math.exp`. The file already imports `math`.
- Do not round. The program rounds only when it prints.
- Expected: z = 0 gives `0.5`. P101 `0.4378`, P102 `0.5622`, P103 `0.6792` (here rounded to 4 decimals).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score, probability, action"). Write only Step 3.

Context: A small classifier for three panels. Each panel has a tuple of sensor readings. The program turns the readings into a feature f, the feature into a score z, the score into a probability p, and p into an action (REVIEW or NO REVIEW). The inspector label is used only at the end, to judge each action. Step 3 turns the score z into a probability p between 0 and 1.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `probability(z)`.
- Input: the score `z`.
- Return `p = 1 / (1 + exp(-z))`, a float between 0 and 1. This function is called the sigmoid.
- Use `math.exp`. The file already imports `math`.
- Do not round. The program rounds only when it prints.
- Expected: z = 0 gives `0.5`. P101 `0.4378`, P102 `0.5622`, P103 `0.6792` (here rounded to 4 decimals).

Rules:
- Use only the Python standard library. The file already imports math.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

A score of 0 must give exactly 0.5. A higher score must give a higher probability.
</details>

<details><summary>Hint 2</summary>

1 is divided by the whole sum `(1 + math.exp(-z))`, so the sum needs its own brackets. Note the minus sign before z.
</details>

### Step 4. Action: compare p with the cutoff
Write `decide_action(p, cutoff)`.
- Inputs: the probability `p` and the `cutoff`. Nothing else: the label is not an input.
- Return the text `"REVIEW"` when `p` is at or above the cutoff. A value of `p` equal to the cutoff gives REVIEW. Otherwise return the text `"NO REVIEW"`.
- Use the parameter `cutoff`, not `CUTOFF` from the top of the file.
- Expected with the cutoff 0.50: P101 `NO REVIEW`, P102 `REVIEW`, P103 `REVIEW`.

<details><summary>Prompt for Copilot (Step 4)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score, probability, action"). Write only Step 4.

Context: A small classifier for three panels. Each panel has a tuple of sensor readings. The program turns the readings into a feature f, the feature into a score z, the score into a probability p, and p into an action (REVIEW or NO REVIEW). The inspector label is used only at the end, to judge each action. Step 4 turns the probability p into an action with a cutoff. The label is not used.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def decide_action(p, cutoff):
    """Return "REVIEW" when p is at or above the cutoff, else "NO REVIEW"."""
    raise NotImplementedError("Step 4")
```

Spec for Step 4:
Write `decide_action(p, cutoff)`.
- Inputs: the probability `p` and the `cutoff`. Nothing else: the label is not an input.
- Return the text `"REVIEW"` when `p` is at or above the cutoff. A value of `p` equal to the cutoff gives REVIEW. Otherwise return the text `"NO REVIEW"`.
- Use the parameter `cutoff`, not `CUTOFF` from the top of the file.
- Expected with the cutoff 0.50: P101 `NO REVIEW`, P102 `REVIEW`, P103 `REVIEW`.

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

### Step 5. Judge each action against the label
Write `judge(action, label)`. Now, and only now, the inspector label is used.
- Inputs: the action (`"REVIEW"` or `"NO REVIEW"`) and the label (1 = defect, 0 = no defect).
- Return `"TP"` (true positive) for REVIEW and label 1.
- Return `"FP"` (false positive, a false alarm) for REVIEW and label 0.
- Return `"TN"` (true negative) for NO REVIEW and label 0.
- Return `"FN"` (false negative, a missed defect) for NO REVIEW and label 1.
- Expected: P101 `TN`, P102 `FP`, P103 `TP`.

<details><summary>Prompt for Copilot (Step 5)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score, probability, action"). Write only Step 5.

Context: A small classifier for three panels. Each panel has a tuple of sensor readings. The program turns the readings into a feature f, the feature into a score z, the score into a probability p, and p into an action (REVIEW or NO REVIEW). The inspector label is used only at the end, to judge each action. Step 5 compares each action with the inspector label after the action is fixed.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def judge(action, label):
    """Return "TP", "FP", "TN" or "FN" for one action and its inspector label."""
    raise NotImplementedError("Step 5")
```

Spec for Step 5:
Write `judge(action, label)`. Now, and only now, the inspector label is used.
- Inputs: the action (`"REVIEW"` or `"NO REVIEW"`) and the label (1 = defect, 0 = no defect).
- Return `"TP"` (true positive) for REVIEW and label 1.
- Return `"FP"` (false positive, a false alarm) for REVIEW and label 0.
- Return `"TN"` (true negative) for NO REVIEW and label 0.
- Return `"FN"` (false negative, a missed defect) for NO REVIEW and label 1.
- Expected: P101 `TN`, P102 `FP`, P103 `TP`.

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

The second letter is the action: P for REVIEW, N for NO REVIEW. The first letter says if the action was right (T) or wrong (F).
</details>

<details><summary>Hint 2</summary>

Test the action first. Inside each case, the label decides between the two texts.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Score, probability, action
w = 0.50   b = -1.25   cutoff = 0.50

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
Read Part 1 and Part 2 of the output. Part 1 has no label column: the model decides from the readings only. P102 gets REVIEW although its label is 0. Part 2 shows this action as FP, a false alarm.

Your prediction and the result: The program gives P102 the action REVIEW: f = 3.0, z = 0.25, p = 0.56, and 0.56 is at or above the cutoff 0.50. The label 0 does not change this, because the label is not used to decide. Judged against the label, the action is a false alarm (FP).

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that turns the probability into an action. Write down its line number.

   <details><summary>Answer</summary>

   In Step 4. This comparison is the only place where a probability becomes an action. The cutoff is a choice: change it, and the actions change, but p stays the same.
   </details>

2. Your probability function gets the score z = 0. What does it return, and why?
   - a) 0, because the score is 0.
   - b) 0.5, because exp(0) = 1, so p = 1 / (1 + 1).
   - c) 1, because exp(0) = 1.
   - d) It depends on the cutoff.

   <details><summary>Answer</summary>

   b) exp(0) = 1, so p = 1 / 2 = 0.5. A score above 0 gives p above 0.5. A score below 0 gives p below 0.5. With the cutoff 0.50, the action changes exactly where the score is 0.
   </details>

3. Which of your functions use the inspector label?
   - a) feature and score
   - b) decide_action
   - c) judge only
   - d) all five

   <details><summary>Answer</summary>

   c) Only judge has the label as an input. Steps 1 to 4 never see it. This is why the same code can decide for a new panel that has no label yet.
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

Line 54: `if p > cutoff:`. b) The docstring and the spec say: REVIEW when p is at or above the cutoff. `>` leaves out the equal case. The three panels do not show it, because none of them has p = 0.50. A panel with z = 0 has p = 0.50 and would get NO REVIEW. The check of Step 4 finds it.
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

b) p of P101 is 0.44. It is below 0.50 but above 0.40, so its action becomes REVIEW. f, z and p do not change, because only Step 4 uses the cutoff. Now there are 2 false alarms (FP 2). A lower cutoff sends more panels to review.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is a probability not a label? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A probability is a number from 0 to 1 that the model computes from the readings. A label is the answer that the inspector recorded. The action comes from the probability and a cutoff that we choose, and the label is used only afterwards to judge the action.

- [ ] I said that the model computes the probability from the readings.
- [ ] I said that the label is the inspector's answer, not a model output.
- [ ] I said that a cutoff turns the probability into an action, and the label only judges that action.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
