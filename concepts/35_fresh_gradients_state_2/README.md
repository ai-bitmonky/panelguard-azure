# Fresh gradients at State 1, then the update to State 2

State 1 is the model after the first update: w = 0.28, b = -1.37. You compute fresh gradients from the new probabilities, average them, and take the next step with the learning rate 0.50. This time the weight gradient is negative, so the step makes w larger. The worksheet lane rounds every operation.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **State 1**: the model after the first update, w = 0.28, b = -1.37. State 2: the model after the second update.
- **Fresh gradients**: gradients computed from the probabilities of the current state, not reused from an earlier state.
- **Update rule**: step = learning rate x G, then new = old - step. The learning rate here is eta = 0.50.
- **Worksheet rule**: every arithmetic operation is rounded to 2 decimals, half up (round_half_up is given).

## 1. Predict (before you write code)
At State 1 (w = 0.28) the shared weight gradient is G_w = -0.17: negative. After the update with eta = 0.50, is the new w larger than 0.28, smaller, or the same?

- `"larger"`: Larger
- `"smaller"`: Smaller
- `"the same"`: The same

Write your answer into `starter.py`, for example `MY_PREDICTION = "larger"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/35_fresh_gradients_state_2
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One panel's contributions in the worksheet lane
Write `ws_contributions(p, y, f)`.
- `g_z = round_half_up(p - y)` (subtract the label).
- Return the tuple `(g_w, g_b)` with `g_w = round_half_up(g_z * f)` and `g_b = g_z`.
- Expected at State 1: P101 (p 0.31, y 0, f 2) `(0.62, 0.31)`. P102 (0.37, 0, 3) `(1.11, 0.37)`. P103 (0.44, 1, 4) `(-2.24, -0.56)`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Fresh gradients, then State 2"). Write only Step 1.

Context: Three training panels: P101 f = 2, y = 0; P102 f = 3, y = 0; P103 f = 4, y = 1. State 1 of the model is w = 0.28, b = -1.37, and its worksheet probabilities are p = 0.31, 0.37, 0.44. The learning rate is eta = 0.50. The worksheet lane rounds every arithmetic operation to 2 decimals, half up, with the given function round_half_up(x). Step 1 computes the gradient contributions of one panel from its fresh probability.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def ws_contributions(p, y, f):
    """Return (g_w, g_b) of one panel: g_z = round(p - y), g_w = round(g_z * f), g_b = g_z."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `ws_contributions(p, y, f)`.
- `g_z = round_half_up(p - y)` (subtract the label).
- Return the tuple `(g_w, g_b)` with `g_w = round_half_up(g_z * f)` and `g_b = g_z`.
- Expected at State 1: P101 (p 0.31, y 0, f 2) `(0.62, 0.31)`. P102 (0.37, 0, 3) `(1.11, 0.37)`. P103 (0.44, 1, 4) `(-2.24, -0.56)`.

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

P103: 0.44 - 1 = -0.56, and -0.56 x 4 = -2.24.
</details>

<details><summary>Hint 2</summary>

The bias path has no factor f.
</details>

### Step 2. Average a column in the worksheet lane
Write `ws_mean(values)`.
- `total = round_half_up(sum(values))`.
- Return `round_half_up(total / len(values))`.
- Expected: `[0.62, 1.11, -2.24]` gives `-0.17` (sum -0.51). `[0.31, 0.37, -0.56]` gives `0.04` (sum 0.12).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Fresh gradients, then State 2"). Write only Step 2.

Context: Three training panels: P101 f = 2, y = 0; P102 f = 3, y = 0; P103 f = 4, y = 1. State 1 of the model is w = 0.28, b = -1.37, and its worksheet probabilities are p = 0.31, 0.37, 0.44. The learning rate is eta = 0.50. The worksheet lane rounds every arithmetic operation to 2 decimals, half up, with the given function round_half_up(x). Step 2 averages the panel contributions into the shared gradient G.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `ws_mean(values)`.
- `total = round_half_up(sum(values))`.
- Return `round_half_up(total / len(values))`.
- Expected: `[0.62, 1.11, -2.24]` gives `-0.17` (sum -0.51). `[0.31, 0.37, -0.56]` gives `0.04` (sum 0.12).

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

Keep the signs: the large negative contribution of P103 makes the sum negative.
</details>

<details><summary>Hint 2</summary>

Divide by len(values).
</details>

### Step 3. The update step, with a negative gradient
Write `ws_step(old, grad, eta)`.
- `step = round_half_up(eta * grad)`.
- Return `round_half_up(old - step)`.
- A negative gradient gives a negative step, and subtracting it makes the value larger.
- Expected: w: `ws_step(0.28, -0.17, 0.50)` gives `0.37` (step -0.085 -> -0.09). b: `ws_step(-1.37, 0.04, 0.50)` gives `-1.39` (step 0.02).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Fresh gradients, then State 2"). Write only Step 3.

Context: Three training panels: P101 f = 2, y = 0; P102 f = 3, y = 0; P103 f = 4, y = 1. State 1 of the model is w = 0.28, b = -1.37, and its worksheet probabilities are p = 0.31, 0.37, 0.44. The learning rate is eta = 0.50. The worksheet lane rounds every arithmetic operation to 2 decimals, half up, with the given function round_half_up(x). Step 3 is the update rule for one parameter in the worksheet lane.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad). A negative grad makes the value larger."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `ws_step(old, grad, eta)`.
- `step = round_half_up(eta * grad)`.
- Return `round_half_up(old - step)`.
- A negative gradient gives a negative step, and subtracting it makes the value larger.
- Expected: w: `ws_step(0.28, -0.17, 0.50)` gives `0.37` (step -0.085 -> -0.09). b: `ws_step(-1.37, 0.04, 0.50)` gives `-1.39` (step 0.02).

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

0.28 - (-0.09) = 0.28 + 0.09.
</details>

<details><summary>Hint 2</summary>

Keep the sign of the step. Do not take its size with abs().
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Fresh gradients at State 1, then the update to State 2
State 1: w = 0.28, b = -1.37   learning rate eta = 0.50

panel    f     p  y  p - y    g_w    g_b
P101     2  0.31  0   0.31   0.62   0.31
P102     3  0.37  0   0.37   1.11   0.37
P103     4  0.44  1  -0.56  -2.24  -0.56
G_w = -0.51 / 3 = -0.17     G_b = 0.12 / 3 = 0.04

w: step = 0.50 x (-0.17) = -0.09   new = 0.28 - (-0.09) = 0.37
b: step = 0.50 x (0.04) = 0.02   new = -1.37 - (0.02) = -1.39

State 2: w = 0.37, b = -1.39
Your prediction: (not written)
Result: w went from 0.28 to 0.37.
```
Read the table: the fresh contributions are 0.62, 1.11, -2.24 (weight) and 0.31, 0.37, -0.56 (bias). G_w = -0.17 and G_b = 0.04. State 2 is w = 0.37, b = -1.39.

Your prediction and the result: w becomes 0.37: larger. The step is 0.50 x (-0.17) = -0.085 -> -0.09, and 0.28 - (-0.09) = 0.37. The first update made w smaller; the fresh gradient at State 1 points the other way, mainly because P103 contributes -2.24.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that subtracts the step. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. For w the step is -0.09, so old - step = 0.28 + 0.09 = 0.37. The same rule makes a value smaller when the gradient is positive.
   </details>

2. Why is P103's weight contribution -2.24 so large?
   - a) Because its label is 0.
   - b) Because its score gradient is 0.44 - 1 = -0.56 and its feature is f = 4: -0.56 x 4 = -2.24.
   - c) Because it was rounded.
   - d) Because the learning rate is 0.50.

   <details><summary>Answer</summary>

   b) After the first update P103's probability fell to 0.44. The damaged panel is now far from its label, and its large feature multiplies the score gradient.
   </details>

3. Could we reuse the first gradients G_w = 0.43 and G_b = 0.23 for this second step?
   - a) Yes, the panels are the same.
   - b) No. Gradients describe the loss at one model state. At State 1 the probabilities are new, so z, p, the loss and the gradients must be computed again.
   - c) Yes, if the learning rate is smaller.
   - d) Only for the bias.

   <details><summary>Answer</summary>

   b) With the old gradients, w would fall again to 0.28 - 0.22 = 0.06. The fresh gradient says the opposite.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare State 2 with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) b gets a wrong value.
   - b) The sign of the step is lost: a negative gradient also makes w smaller. w becomes 0.19 instead of 0.37, and the loss goes up.
   - c) The step is rounded twice.
   - d) Nothing, because the step is small.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 61: `return round_half_up(old - abs(step))  # subtract the step size`. b) abs() keeps only the size of the step. The direction comes from the sign of the gradient. b is right by chance, because its gradient is positive. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Use a smaller learning rate: set `ETA = 0.10`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happened to b?
- a) b moved further.
- b) b does not move: the step 0.10 x 0.04 = 0.004 rounds to 0.00. w moves only to 0.30.
- c) b became positive.
- d) The gradients changed.

<details><summary>Answer</summary>

b) The gradients are the same, because they depend on State 1, not on the learning rate. On the worksheet a step smaller than 0.005 rounds to 0, so that parameter stays where it is.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why did the second update make w larger although the first update made it smaller? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The fresh gradient at State 1 is negative (-0.17), mainly because the damaged panel P103 now has a low probability, and new = old - eta x G with a negative G makes w larger.

- [ ] I said that the gradient was computed again at State 1.
- [ ] I said that the new gradient is negative, and why.
- [ ] I used the update rule new = old - eta x G.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
