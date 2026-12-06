# The sigmoid turns a score into a probability: exact values and worksheet values

You write the sigmoid p = 1 / (1 + exp(-z)) and use it for the three panels. A worksheet computes the same p by hand and rounds each operation to 2 decimals. You compute both: the program keeps the exact value and rounds only when it prints.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Score (z)**: z = w * f + b. Here w = 0.50 and b = -1.25.
- **Sigmoid**: the function p = 1 / (1 + exp(-z)). It turns any score into a number between 0 and 1.
- **Probability (p)**: the model's estimated probability that the panel is damaged (label 1). It is computed, not measured and not decided by the inspector.
- **exp(a)**: e to the power a, with e = 2.718. exp(0) = 1.
- **Worksheet rule**: round each arithmetic operation to 2 decimals, half up (0.125 becomes 0.13).

## 1. Predict (before you write code)
Panel P101 has the score z = -0.25. Which probability does the sigmoid give?

- `"A"`: About 0.44: a little below 0.50
- `"B"`: 0.25
- `"C"`: Exactly 0.50
- `"D"`: -0.25

Write your answer into `starter.py`, for example `MY_PREDICTION = "A"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/08_sigmoid_exact_and_worksheet
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Sigmoid: p = 1 / (1 + exp(-z))
Write `probability(z)`.
- Input: the score `z`.
- Return `p = 1 / (1 + exp(-z))`, a float between 0 and 1. Use `math.exp`.
- Do not round. The program rounds only when it prints.
- Expected: z = 0 gives `0.5`. P101 (z = -0.25) `0.4378`, P102 (z = 0.25) `0.5622`, P103 (z = 0.75) `0.6792` (here rounded to 4 decimals).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Sigmoid: score to probability"). Write only Step 1.

Context: A small panel-inspection model. For each panel, z = w * f + b with w = 0.50 and b = -1.25. The sigmoid p = 1 / (1 + exp(-z)) turns the score into the probability that the panel is damaged. A worksheet computes the same p by hand: it rounds each operation to 2 decimals, half up. The file already has feature(readings), score(f, w, b) and round2(x) (rounds to 2 decimals, half up), and imports math. Step 1 is the exact sigmoid.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `probability(z)`.
- Input: the score `z`.
- Return `p = 1 / (1 + exp(-z))`, a float between 0 and 1. Use `math.exp`.
- Do not round. The program rounds only when it prints.
- Expected: z = 0 gives `0.5`. P101 (z = -0.25) `0.4378`, P102 (z = 0.25) `0.5622`, P103 (z = 0.75) `0.6792` (here rounded to 4 decimals).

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

### Step 2. The worksheet: round each operation to 2 decimals
Write `worksheet(z)`. It computes p as the worksheet does, in three operations:
1. `e = round2(math.exp(-z))`
2. `d = round2(1 + e)`
3. `p = round2(1 / d)`
- Each operation uses the rounded result of the operation before it. Use the given `round2`.
- Return the tuple `(e, d, p)`.
- Expected for P101 (z = -0.25): `(1.28, 2.28, 0.44)`. For z = 0: `(1.0, 2.0, 0.5)`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Sigmoid: score to probability"). Write only Step 2.

Context: A small panel-inspection model. For each panel, z = w * f + b with w = 0.50 and b = -1.25. The sigmoid p = 1 / (1 + exp(-z)) turns the score into the probability that the panel is damaged. A worksheet computes the same p by hand: it rounds each operation to 2 decimals, half up. The file already has feature(readings), score(f, w, b) and round2(x) (rounds to 2 decimals, half up), and imports math. Step 2 reproduces the hand calculation of the worksheet.

The file already has these lines (outside Step 2):
```python
def round2(x): ...  # given: rounds x to 2 decimals, half up
import math
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def worksheet(z):
    """Return (e, d, p) of the worksheet: each operation rounded to 2 decimals, half up."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `worksheet(z)`. It computes p as the worksheet does, in three operations:
1. `e = round2(math.exp(-z))`
2. `d = round2(1 + e)`
3. `p = round2(1 / d)`
- Each operation uses the rounded result of the operation before it. Use the given `round2`.
- Return the tuple `(e, d, p)`.
- Expected for P101 (z = -0.25): `(1.28, 2.28, 0.44)`. For z = 0: `(1.0, 2.0, 0.5)`.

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

Write three lines, one per operation. Each line calls `round2`.
</details>

<details><summary>Hint 2</summary>

Operation 2 uses the rounded e from operation 1, not `math.exp(-z)` again.
</details>

### Step 3. Exact and worksheet probability for each panel
Write `sigmoid_rows(panels, w, b)`.
- `panels`: a list of dicts with the keys `"id"` and `"readings"`.
- For each panel: `z = score(feature(readings), w, b)` (given functions), `p = probability(z)` (Step 1) and `sheet_p`, the third value of `worksheet(z)` (Step 2).
- Return a list of dicts with the keys `"panel"`, `"z"`, `"p"`, `"sheet_p"`, in the order of `panels`. Use the parameters `w` and `b`, not `W` and `B`.
- Expected for P101: `{"panel": "P101", "z": -0.25, "p": 0.4378..., "sheet_p": 0.44}`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Sigmoid: score to probability"). Write only Step 3.

Context: A small panel-inspection model. For each panel, z = w * f + b with w = 0.50 and b = -1.25. The sigmoid p = 1 / (1 + exp(-z)) turns the score into the probability that the panel is damaged. A worksheet computes the same p by hand: it rounds each operation to 2 decimals, half up. The file already has feature(readings), score(f, w, b) and round2(x) (rounds to 2 decimals, half up), and imports math. Step 3 puts the exact probability and the worksheet probability side by side.

The file already has these lines (outside Step 3):
```python
def feature(readings): ...   # given: the mean of the readings
def score(f, w, b): ...      # given: w * f + b
def probability(z): ...      # Step 1
def worksheet(z): ...        # Step 2: returns (e, d, p)
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def sigmoid_rows(panels, w, b):
    """Return one dict {"panel", "z", "p", "sheet_p"} per panel, in the order of panels."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `sigmoid_rows(panels, w, b)`.
- `panels`: a list of dicts with the keys `"id"` and `"readings"`.
- For each panel: `z = score(feature(readings), w, b)` (given functions), `p = probability(z)` (Step 1) and `sheet_p`, the third value of `worksheet(z)` (Step 2).
- Return a list of dicts with the keys `"panel"`, `"z"`, `"p"`, `"sheet_p"`, in the order of `panels`. Use the parameters `w` and `b`, not `W` and `B`.
- Expected for P101: `{"panel": "P101", "z": -0.25, "p": 0.4378..., "sheet_p": 0.44}`.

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

`worksheet(z)` returns three values. `sheet_p` is the last one: `worksheet(z)[2]`.
</details>

<details><summary>Hint 2</summary>

Keep `p` exact. Only the worksheet value is rounded.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Sigmoid: score to probability
w = 0.50   b = -1.25

Part 1. The sigmoid at z = 0: p = 0.5000

Part 2. Worksheet for P101 (z = -0.25), each operation rounded to 2 decimals
exp(0.25) = 1.28  ->  1 + 1.28 = 2.28  ->  1 / 2.28 = 0.44

Part 3. Exact and worksheet probability
panel      z   p exact   p worksheet
P101  -0.25    0.4378          0.44
P102   0.25    0.5622          0.56
P103   0.75    0.6792          0.68

Your prediction: (not written)
Result for P101: p = 0.4378 (worksheet 0.44)
```
Read Parts 1 to 3 of the output. Part 1: z = 0 gives p = 0.5000. Part 2 is the worksheet for P101: 1.28, then 2.28, then 0.44. Part 3 shows both values for each panel: the exact p differs from the worksheet p in the third decimal, because the worksheet rounds every operation.

Your prediction and the result: A. exp(0.25) = 1.284, so p = 1 / 2.284 = 0.4378 (the worksheet gives 0.44). A score below 0 gives a probability below 0.50. A probability is never negative.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that turns the score into a probability. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. This is the sigmoid. Any score becomes a number between 0 and 1, and a higher score gives a higher probability.
   </details>

2. Your program printed p = 0.4378 for P101. Is this p a measurement or an inspector decision?
   - a) A measurement of the panel.
   - b) The inspector's decision.
   - c) Neither. It is a model output, computed from f, w and b.
   - d) Both.

   <details><summary>Answer</summary>

   c) The measured input f and the inspector's label y stay fixed. p is what the current model computes. Other w and b give another p for the same panel.
   </details>

3. Why does your probability function return the exact value and not the worksheet value 0.44?
   - a) Because the worksheet is wrong.
   - b) Because rounding every operation changes the result a little, and later calculations (loss, gradient) need the exact value.
   - c) Because Python cannot round.
   - d) There is no reason.

   <details><summary>Answer</summary>

   b) 0.44 is good for a hand calculation. The program keeps 0.4378. Small rounding errors add up, and a small change of the loss can disappear when the values are rounded.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The worksheet values are wrong.
   - b) The exact probability is rounded to 2 decimals: the column 'p exact' shows 0.4400 instead of 0.4378.
   - c) A score of 0 gives 0.
   - d) The probability can be above 1.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 46: `return round(1 / (1 + math.exp(-z)), 2)`. b) The docstring says: not rounded. With round(..., 2) the program loses the exact value, and every later calculation uses 0.44 instead of 0.4378. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Lower the bias: in the given numbers, set `B = -1.50`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs of Part 3. What is the probability of P102 now, and why?
- a) 0.5622, because the bias does not change p.
- b) Exactly 0.5000, because its score is now z = 0 and exp(0) = 1.
- c) 0.2500, because z fell by 0.25.
- d) 0.0000, because the score is 0.

<details><summary>Answer</summary>

b) z of P102 = 0.50 * 3 - 1.50 = 0. The sigmoid gives 1 / (1 + 1) = 0.50 at z = 0. Every score fell by 0.25, so every probability fell, but not by the same amount: the sigmoid is a curve, not a line.
</details>

Then put the old value back.

## 6. Explain it in your own words
What does the sigmoid do with a score, and what is p at z = 0? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The sigmoid turns any score into a probability between 0 and 1, a higher score gives a higher probability, and z = 0 gives exactly p = 0.50 because exp(0) = 1.

- [ ] I said that the result is between 0 and 1.
- [ ] I said that a higher score gives a higher probability.
- [ ] I said that z = 0 gives p = 0.50 and why (exp(0) = 1).
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
