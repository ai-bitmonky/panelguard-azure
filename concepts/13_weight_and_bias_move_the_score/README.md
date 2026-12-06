# How the weight and the bias move the score: change of z = f * change of w + change of b

The feature stays fixed and you change one parameter at a time. A change of the weight changes the score by f times that change, so a panel with a larger f moves more. A change of the bias moves every score by the same amount. You write both rules and the program tests them on three panels.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Change (the sign Δ)**: new value minus old value. Δw = w_new - w_old, Δz = z_new - z_old.
- **Score**: z = w * f + b.
- **Slope**: the weight w. It says how much z rises when f rises by 1.
- **Intercept**: the bias b. At f = 0 the score is z = b.
- **Rule**: Δz = f * Δw + Δb. Only z changes: f is fixed, because it comes from the readings.

## 1. Predict (before you write code)
The feature is f = 2 and the bias stays fixed. The weight increases from -0.5 to 0.5. What is the change of the score, Δz?

- `"0.5"`
- `"1"`
- `"2"`
- `"4"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.5"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/13_weight_and_bias_move_the_score
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Try several weights: f and b stay fixed
Write `scores_for_weights(f, b, weights)`.
- `weights`: a list of weights. f and b are fixed.
- Return the list of scores `w * f + b`, one for each weight, in the same order. Do not round.
- Expected with f = 2, b = -1.25 and weights `[-1, -0.5, 0, 0.5, 1]`: `[-3.25, -2.25, -1.25, -0.25, 0.75]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Weight and bias move the score"). Write only Step 1.

Context: A panel-inspection model with one feature: z = w * f + b. The feature f is fixed (it comes from the readings). We change only the weight w or only the bias b and look at the score z. Step 1 changes only the weight.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def scores_for_weights(f, b, weights):
    """Return [w * f + b for each w in weights]: only the weight changes."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `scores_for_weights(f, b, weights)`.
- `weights`: a list of weights. f and b are fixed.
- Return the list of scores `w * f + b`, one for each weight, in the same order. Do not round.
- Expected with f = 2, b = -1.25 and weights `[-1, -0.5, 0, 0.5, 1]`: `[-3.25, -2.25, -1.25, -0.25, 0.75]`.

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

One score per weight: a loop or a list comprehension over `weights`.
</details>

<details><summary>Hint 2</summary>

With f = 2: z = 2w - 1.25. Each step of 0.5 in w moves z by 2 * 0.5 = 1.
</details>

### Step 2. Try several biases: f and w stay fixed
Write `scores_for_biases(f, w, biases)`.
- `biases`: a list of biases. f and w are fixed.
- Return the list of scores `w * f + b`, one for each bias, in the same order. Do not round.
- Expected with f = 2, w = 0.50 and biases `[-2, -1, 0, 1, 2]`: `[-1.0, 0.0, 1.0, 2.0, 3.0]`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Weight and bias move the score"). Write only Step 2.

Context: A panel-inspection model with one feature: z = w * f + b. The feature f is fixed (it comes from the readings). We change only the weight w or only the bias b and look at the score z. Step 2 changes only the bias.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def scores_for_biases(f, w, biases):
    """Return [w * f + b for each b in biases]: only the bias changes."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `scores_for_biases(f, w, biases)`.
- `biases`: a list of biases. f and w are fixed.
- Return the list of scores `w * f + b`, one for each bias, in the same order. Do not round.
- Expected with f = 2, w = 0.50 and biases `[-2, -1, 0, 1, 2]`: `[-1.0, 0.0, 1.0, 2.0, 3.0]`.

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

Same shape as Step 1, but now the loop goes over the biases.
</details>

<details><summary>Hint 2</summary>

w * f is the same for every bias: here 0.50 * 2 = 1. Each bias is added to it.
</details>

### Step 3. The rule: Δz = f * Δw + Δb
Write `predicted_change(f, dw, db)`.
- Inputs: the fixed feature `f`, the change of the weight `dw` and the change of the bias `db`.
- Return the change of the score: `f * dw + db`. Do not round.
- The program compares your rule with the real change of z for three panels.
- Expected: `predicted_change(2, 1.0, 0)` returns `2.0`. `predicted_change(3, 0, 0.10)` returns `0.1`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Weight and bias move the score"). Write only Step 3.

Context: A panel-inspection model with one feature: z = w * f + b. The feature f is fixed (it comes from the readings). We change only the weight w or only the bias b and look at the score z. Step 3 predicts the change of the score without computing the score itself.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def predicted_change(f, dw, db):
    """Return the change of the score z when w changes by dw and b changes by db."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `predicted_change(f, dw, db)`.
- Inputs: the fixed feature `f`, the change of the weight `dw` and the change of the bias `db`.
- Return the change of the score: `f * dw + db`. Do not round.
- The program compares your rule with the real change of z for three panels.
- Expected: `predicted_change(2, 1.0, 0)` returns `2.0`. `predicted_change(3, 0, 0.10)` returns `0.1`.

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

The weight multiplies f, so a change of w is multiplied by f too. The bias is only added.
</details>

<details><summary>Hint 2</summary>

The bias change is not multiplied by f: every panel moves by the same db.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Weight and bias move the score

Part 1. f = 2.0, b = -1.25 fixed. Weights = [-1, -0.5, 0, 0.5, 1]
Scores = [-3.25, -2.25, -1.25, -0.25, 0.75]
Step between neighbouring scores: [1.00, 1.00, 1.00, 1.00]

Part 2. f = 2.0, w = 0.50 fixed. Biases = [-2, -1, 0, 1, 2]
Scores = [-1.00, 0.00, 1.00, 2.00, 3.00]
Step between neighbouring scores: [1.00, 1.00, 1.00, 1.00]
At f = 0 the score is z = b: [-2.00, -1.00, 0.00, 1.00, 2.00]

Part 3. Your rule against the real change, for three panels (start w = 0.50, b = -1.25)
experiment               f   real dz   your rule
w -0.5 -> 0.5 (dw = 1)  2      2.00        2.00
w -0.5 -> 0.5 (dw = 1)  3      3.00        3.00
w -0.5 -> 0.5 (dw = 1)  4      4.00        4.00
b +0.10                 2      0.10        0.10
b +0.10                 3      0.10        0.10
b +0.10                 4      0.10        0.10

Your prediction: (not written)
Result: Δz = 2
```
Read Parts 1 to 3 of the output. Part 1: each step of 0.5 in w moves z by 1, because f = 2. Part 2: each step of 1 in b moves z by 1, and at f = 0 the score would be z = b. Part 3: the weight change moves the three panels by different amounts (2, 3, 4), the bias change moves them all by 0.10.

Your prediction and the result: Δz = f * Δw = 2 * 1 = 2. The score goes from -2.25 to -0.25. The weight multiplies f, so its change is multiplied by f too.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. If b rises by 0.10, how much does each score rise?
   - a) 0.10 for every panel.
   - b) f * 0.10, so more for a larger f.
   - c) 0.05.
   - d) It depends on w.

   <details><summary>Answer</summary>

   a) z = w * f + b. The bias is added, not multiplied. A change of b moves the whole score line up or down by the same amount, and w is unchanged.
   </details>

2. Find the line in your code that computes the predicted change. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. f * dw is the part from the weight: it depends on the panel. db is the part from the bias: it is the same for every panel.
   </details>

3. For P101 the score rises by 1.00, from -0.25 to 0.75. Does its probability rise by 1.00 too?
   - a) Yes, p rises by 1.00.
   - b) No. p rises from 0.44 to 0.68: the sigmoid converts the score change into a smaller change of probability.
   - c) No, p does not change.
   - d) Yes, because p = z here.

   <details><summary>Answer</summary>

   b) A score change is not the same numerical change in probability. The sigmoid is a curve: the same Δz gives a different Δp at different scores, and p always stays between 0 and 1.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The weight change is predicted wrongly.
   - b) The bias change is multiplied by f: it predicts 0.20, 0.30, 0.40 for a bias change of 0.10, but every score really moves by 0.10.
   - c) The scores in Part 1 are wrong.
   - d) Nothing, because the bias is small.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 42: `return f * (dw + db)`. b) z = w * f + b: only w is multiplied by f. The rule is Δz = f * Δw + Δb. With f * (dw + db) the weight experiment still looks right (db = 0), but the bias experiment does not. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Use a brighter panel: in the given numbers, set `F = 4.0`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare Part 1 and Part 2 before and after. What changed?
- a) Nothing: the weights and biases are the same.
- b) Part 1: the step between neighbouring scores doubles from 1.00 to 2.00. Part 2: every score rises by 1.00, but the step stays 1.00.
- c) Part 2: the step between scores doubles too.
- d) Only Part 3 changes.

<details><summary>Answer</summary>

b) A weight step moves z by f * 0.5: 2 * 0.5 = 1 before, 4 * 0.5 = 2 after. In Part 2, w * f = 0.50 * 4 = 2 instead of 1, so every score is 1 higher, but a bias step of 1 still moves z by exactly 1.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does a weight change move the scores of different panels by different amounts, but a bias change moves them all by the same amount? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

In z = w * f + b the weight is multiplied by the feature, so Δz = f * Δw is larger for a panel with a larger f, while the bias is only added, so Δz = Δb is the same for every panel.

- [ ] I said that the weight is multiplied by f.
- [ ] I said that the bias is only added.
- [ ] I gave the rule Δz = f * Δw + Δb or both of its parts.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
