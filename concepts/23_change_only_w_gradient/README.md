# Change only w: estimate the gradient of the loss with small trials

You estimate how fast the mean loss changes when only the weight w changes. Each trial adds a small amount delta to w, computes the new mean loss, and divides the change by delta. Every trial starts again from w = 0.50. As delta gets smaller, the estimate settles near the gradient G_w = 0.426.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Mean loss L**: the mean of the binary cross-entropy losses of P101, P102 and P103. At w = 0.50, b = -1.25 it is 0.59624995.
- **Trial**: one new value of w, w + delta, with b unchanged. After the trial, w goes back to 0.50.
- **Slope estimate**: (L(new) - L(old)) / delta. It says how much L changes for each unit of change in w.
- **Gradient G_w**: the value that the slope estimate approaches when delta becomes very small. Here G_w is about 0.426297.

## 1. Predict (before you write code)
The table tries delta = 0.1, 0.01, 0.001, 0.0001 and 0.00001. With delta = 0.1 the slope estimate dL/delta is 0.534. What happens to dL/delta as delta gets smaller?

- `"about 0.53"`: It stays about 0.53.
- `"about 0.43"`: It settles near 0.43.
- `"0"`: It goes to 0, because dL goes to 0.
- `"grows"`: It grows without limit, because we divide by a very small number.

Write your answer into `starter.py`, for example `MY_PREDICTION = "about 0.53"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/23_change_only_w_gradient
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The change of the loss when only w changes
Write `loss_change(w, b, delta)`.
- Compute the mean loss twice with the given function `mean_loss(w, b)`: once at `w + delta` (the trial) and once at `w` (the old value). Keep `b` the same both times.
- Return the new loss minus the old loss, as a float. Do not round.
- Use the parameters `w`, `b` and `delta`, not `W` and `B` from the top of the file.
- Expected with w = 0.50, b = -1.25: delta = 0.1 gives `0.05342762`, delta = 0.01 gives `0.00437409`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Change only w: estimate its gradient"). Write only Step 1.

Context: Three panels P101, P102, P103 with the feature f = 2, 3, 4 and the labels y = 0, 0, 1. The model is z = w * f + b, p = sigmoid(z). The given function mean_loss(w, b) returns the mean binary cross-entropy loss of the three panels. The start values are w = 0.50 and b = -1.25. We estimate the slope of the loss in w by changing only w by a small amount delta. Step 1 computes the change of the mean loss when only w changes by delta.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
def mean_loss(w, b):
    """Return the mean binary cross-entropy loss of the three panels for this w and b."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def loss_change(w, b, delta):
    """Return L(w + delta, b) - L(w, b): the change of the mean loss when only w changes."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `loss_change(w, b, delta)`.
- Compute the mean loss twice with the given function `mean_loss(w, b)`: once at `w + delta` (the trial) and once at `w` (the old value). Keep `b` the same both times.
- Return the new loss minus the old loss, as a float. Do not round.
- Use the parameters `w`, `b` and `delta`, not `W` and `B` from the top of the file.
- Expected with w = 0.50, b = -1.25: delta = 0.1 gives `0.05342762`, delta = 0.01 gives `0.00437409`.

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

Call `mean_loss` two times. Only the first argument is different between the two calls.
</details>

<details><summary>Hint 2</summary>

The order matters: new minus old. A positive result means that the loss went up.
</details>

### Step 2. Slope estimate: the change divided by delta
Write `slope_estimate(w, b, delta)`.
- Return `(L(w + delta, b) - L(w, b)) / delta`, as a float. You can use your `loss_change` from Step 1.
- Do not round.
- Expected with w = 0.50, b = -1.25: delta = 0.1 gives `0.534276`, delta = 0.001 gives `0.427411`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Change only w: estimate its gradient"). Write only Step 2.

Context: Three panels P101, P102, P103 with the feature f = 2, 3, 4 and the labels y = 0, 0, 1. The model is z = w * f + b, p = sigmoid(z). The given function mean_loss(w, b) returns the mean binary cross-entropy loss of the three panels. The start values are w = 0.50 and b = -1.25. We estimate the slope of the loss in w by changing only w by a small amount delta. Step 2 divides the change of the loss by delta. The result estimates the slope of the loss in w.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def loss_change(w, b, delta):
    """Return L(w + delta, b) - L(w, b): the change of the mean loss when only w changes."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def slope_estimate(w, b, delta):
    """Return the slope estimate (L(w + delta, b) - L(w, b)) / delta."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `slope_estimate(w, b, delta)`.
- Return `(L(w + delta, b) - L(w, b)) / delta`, as a float. You can use your `loss_change` from Step 1.
- Do not round.
- Expected with w = 0.50, b = -1.25: delta = 0.1 gives `0.534276`, delta = 0.001 gives `0.427411`.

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

A slope is a change divided by the step that caused it.
</details>

<details><summary>Hint 2</summary>

Divide by `delta`, not by `w + delta`.
</details>

### Step 3. One trial per delta, each from the same w
Write `trial_table(w, b, deltas)`.
- Input: the start values `w`, `b` and a list `deltas`, for example `[0.1, 0.01, 0.001, 0.0001, 0.00001]`.
- Return a list with one tuple per delta, in the same order: `(delta, w_new, L_new, dL, slope)`.
  - `w_new = w + delta`, `L_new = mean_loss(w_new, b)`, `dL = L_new - mean_loss(w, b)`, `slope = dL / delta`.
- Every trial starts from the same `w`. Do not change `w` between the trials: reset before each trial.
- Do not round. The expected values below are rounded for display; your function returns the full values.
- Expected first row: `(0.1, 0.6, 0.64967757, 0.05342762, 0.534276)`. Last row: slope `0.426308`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Change only w: estimate its gradient"). Write only Step 3.

Context: Three panels P101, P102, P103 with the feature f = 2, 3, 4 and the labels y = 0, 0, 1. The model is z = w * f + b, p = sigmoid(z). The given function mean_loss(w, b) returns the mean binary cross-entropy loss of the three panels. The start values are w = 0.50 and b = -1.25. We estimate the slope of the loss in w by changing only w by a small amount delta. Step 3 runs one trial for each delta and collects the results in a table. Every trial starts from the same w.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def loss_change(w, b, delta):
    """Return L(w + delta, b) - L(w, b): the change of the mean loss when only w changes."""
def slope_estimate(w, b, delta):
    """Return the slope estimate (L(w + delta, b) - L(w, b)) / delta."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def trial_table(w, b, deltas):
    """Return one row (delta, w_new, L_new, dL, slope) per delta. Every trial starts from the same w."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `trial_table(w, b, deltas)`.
- Input: the start values `w`, `b` and a list `deltas`, for example `[0.1, 0.01, 0.001, 0.0001, 0.00001]`.
- Return a list with one tuple per delta, in the same order: `(delta, w_new, L_new, dL, slope)`.
  - `w_new = w + delta`, `L_new = mean_loss(w_new, b)`, `dL = L_new - mean_loss(w, b)`, `slope = dL / delta`.
- Every trial starts from the same `w`. Do not change `w` between the trials: reset before each trial.
- Do not round. The expected values below are rounded for display; your function returns the full values.
- Expected first row: `(0.1, 0.6, 0.64967757, 0.05342762, 0.534276)`. Last row: slope `0.426308`.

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

One loop over `deltas`. Inside the loop, compute the five values and append one tuple.
</details>

<details><summary>Hint 2</summary>

Use a new name for the trial weight (for example `w_new`). If you assign to `w` inside the loop, the next trial does not start from 0.50.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Change only w: estimate its gradient
w = 0.50   b = -1.25   L(old) = 0.59624995   (mean loss of P101, P102, P103)

First trial: w = 0.50 + 0.1. dL = 0.05342762. dL/delta = 0.534276.

All trials, each from w = 0.50:
   delta    w (new)     L (new)          dL   dL/delta
     0.1    0.60000  0.64967757  0.05342762   0.534276
    0.01    0.51000  0.60062404  0.00437409   0.437409
   0.001    0.50100  0.59667736  0.00042741   0.427411
  0.0001    0.50010  0.59629259  0.00004264   0.426409
   1e-05    0.50001  0.59625421  0.00000426   0.426308

Each trial starts again from w = 0.50. b stays -1.25.
The estimate with the smallest delta: 0.426308. The gradient G_w is about 0.426297.

Your prediction: (not written)
Result: dL/delta is 0.53 for the largest delta and 0.43 for the smallest delta.
```
Read the table. Column w (new) is always 0.50 + delta: every trial starts from 0.50. The column dL/delta settles near 0.4263. A positive slope means: a larger w gives a larger loss here, so training will make w a little smaller.

Your prediction and the result: dL/delta goes 0.534, 0.437, 0.427, 0.4264, 0.4263. dL gets smaller, but delta gets smaller at the same rate, so the ratio settles near the gradient G_w = 0.426297. The large delta 0.1 overestimates it, because the loss curve bends over a wide step.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where the trial changes w. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. This is the only change in the trial. b is the same in both calls, so the change of the loss comes from w alone. This is why the result is the gradient for w, not for b.
   </details>

2. Your estimate is positive: about 0.43. What does it suggest for w?
   - a) Make w a little larger, because the slope is positive.
   - b) Make w a little smaller, because a larger w gives a larger loss.
   - c) Leave w as it is, because 0.43 is small.
   - d) Change b instead.

   <details><summary>Answer</summary>

   b) A positive slope means: the loss goes up when w goes up. To lower the loss, move w in the opposite direction, by a small step. The size of that step is chosen later with the learning rate.
   </details>

3. Why does the program keep p and the loss at full precision?
   - a) Full precision is faster.
   - b) The changes of the loss are very small (0.00000426 for delta = 0.00001). Rounding p to 2 decimals removes them, so dL can become 0.
   - c) Rounding changes the labels.
   - d) Python cannot round a probability.

   <details><summary>Answer</summary>

   b) With delta = 0.00001, p changes only in the sixth decimal. If p is rounded to 2 decimals, the old and the new p are usually the same number, and dL is 0. The Change part shows this.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the column w (new) with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The first row is wrong.
   - b) The trials add up: the second trial starts from 0.60, not from 0.50. From row 2 on, the rows estimate the slope at other values of w.
   - c) b changes in every trial.
   - d) The loss is rounded.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 63: `w = w_new  # continue from the new weight`. b) The docstring says: every trial starts from the same w. After the first trial, w is 0.60. The second trial then tests 0.61, the third 0.611, and so on. These rows estimate the slope near 0.61, where it is larger. The check of Step 3 finds it: w_new must be 0.50 + delta in every row.
</details>

## 5. Change one thing and compare
Round p to 2 decimals inside the given mean_loss: set `ROUND_P_TO = 2`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happened to dL/delta for the small values of delta?
- a) Nothing changed.
- b) The small trials give dL = 0, so dL/delta is 0. Rounding hides the tiny changes of the loss.
- c) All slopes became exactly 0.43.
- d) The program stopped with an error.

<details><summary>Answer</summary>

b) With p rounded to 2 decimals, a change of w by 0.001 or less does not change any rounded p. The loss stays the same, dL is 0, and the estimate says 'no slope'. This is why gradient estimates keep full precision. Set ROUND_P_TO back to None afterwards.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must every trial start from the same w? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The slope estimate describes the loss near one value of w, so every trial must compare the loss at w + delta with the loss at the same start value w; if the trials add up, each row measures the slope at a different w.

- [ ] I said that the estimate is about the slope at one value of w.
- [ ] I said that each trial compares w + delta with the same start value.
- [ ] I said what goes wrong when the trials add up.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
