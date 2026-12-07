# Change only b and shrink the step: the rate approaches the gradient of b

You repeat the trial on the bias with smaller and smaller steps δ = 0.1, 0.01, ..., 0.00001. Each trial starts again from b = -1.25 and changes only b. The rate ΔL / δ approaches one number, the gradient of b, about 0.226393. Then you see that rounding the probabilities to 2 decimals hides these small changes.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Mean loss (L)**: the mean of [-y ln(p) - (1 - y) ln(1 - p)] over the three records, at full precision.
- **Trial**: b(new) = b + δ, with w = 0.50 fixed. Reset: every trial starts again from b = -1.25.
- **Rate**: ΔL / δ, with ΔL = L(new) - L(old).
- **Gradient of b (G_b)**: the limit of the rate when δ goes to 0. Here about 0.226393.
- **Rounding hides small changes**: when every p is rounded to 2 decimals, a small change of b may not change any p.

## 1. Predict (before you write code)
The step δ for b shrinks from 0.1 to 0.00001. What happens to the rate ΔL / δ?

- `"A"`: It approaches one value, about 0.2264.
- `"B"`: It shrinks to 0, because ΔL shrinks.
- `"C"`: It grows without limit, because δ is tiny.
- `"D"`: It stays 0.238181.

Write your answer into `starter.py`, for example `MY_PREDICTION = "A"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/22_shrink_the_step
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One trial: change only b by δ
Write `trial_row(w, b, delta)`.
- `b_new = b + delta`. w stays the same.
- `L_old = mean_loss(w, b)`, `L_new = mean_loss(w, b_new)` (given function).
- Return a dict with exactly the keys `"delta"`, `"b_new"`, `"L_new"`, `"dL"` (= L_new - L_old) and `"rate"` (= dL / delta). Do not round.
- Expected for delta = 0.01: b_new `-1.24`, L_new `0.59852571`, dL `0.00227576`, rate `0.227576` (about).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Shrink the step for b"). Write only Step 1.

Context: A panel-inspection model z = w * f + b, p = sigmoid(z), with three fixed records f = [2, 3, 4], y = [0, 0, 1]. Start: w = 0.50, b = -1.25. The file already has mean_loss(w, b), the mean loss at full precision (0.59624995 at the start), round2(x) (rounds to 2 decimals, half up), and imports math. Step 1 is one trial of the bias.

The file already has these lines (outside Step 1):
```python
def mean_loss(w, b): ...  # given: mean loss of the three records, full precision
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def trial_row(w, b, delta):
    """Return {"delta", "b_new", "L_new", "dL", "rate"} for one trial that changes only b."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `trial_row(w, b, delta)`.
- `b_new = b + delta`. w stays the same.
- `L_old = mean_loss(w, b)`, `L_new = mean_loss(w, b_new)` (given function).
- Return a dict with exactly the keys `"delta"`, `"b_new"`, `"L_new"`, `"dL"` (= L_new - L_old) and `"rate"` (= dL / delta). Do not round.
- Expected for delta = 0.01: b_new `-1.24`, L_new `0.59852571`, dL `0.00227576`, rate `0.227576` (about).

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

Two calls of mean_loss: one at b, one at b + delta. w is the same in both.
</details>

<details><summary>Hint 2</summary>

rate = dL / delta. Keep every value at full precision.
</details>

### Step 2. Many trials, each from the same start
Write `trial_table(w, b, deltas)`.
- Return a list with `trial_row(w, b, delta)` for each delta in `deltas`, in order.
- Reset before each trial: every trial starts from the same `b`. Do not add the deltas up.
- Expected for the deltas `[0.1, 0.01, 0.001, 0.0001, 0.00001]`: b_new `-1.15, -1.24, -1.249, -1.2499, -1.24999`, and the rates move towards 0.226393.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Shrink the step for b"). Write only Step 2.

Context: A panel-inspection model z = w * f + b, p = sigmoid(z), with three fixed records f = [2, 3, 4], y = [0, 0, 1]. Start: w = 0.50, b = -1.25. The file already has mean_loss(w, b), the mean loss at full precision (0.59624995 at the start), round2(x) (rounds to 2 decimals, half up), and imports math. Step 2 repeats the trial with smaller and smaller steps.

The file already has these lines (outside Step 2):
```python
def trial_row(w, b, delta): ...  # Step 1
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def trial_table(w, b, deltas):
    """Return trial_row(w, b, delta) for each delta. Every trial starts from the same b."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `trial_table(w, b, deltas)`.
- Return a list with `trial_row(w, b, delta)` for each delta in `deltas`, in order.
- Reset before each trial: every trial starts from the same `b`. Do not add the deltas up.
- Expected for the deltas `[0.1, 0.01, 0.001, 0.0001, 0.00001]`: b_new `-1.15, -1.24, -1.249, -1.2499, -1.24999`, and the rates move towards 0.226393.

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

One loop or list comprehension over `deltas`. Each call gets the original b.
</details>

<details><summary>Hint 2</summary>

Do not assign a new value to b inside the loop.
</details>

### Step 3. The same loss with probabilities rounded to 2 decimals
Write `rounded_mean_loss(w, b)`.
- For each record of `F` and `Y` (given lists): `p = round2(1 / (1 + math.exp(-(w * f + b))))`.
- The loss of the record is `-ln(p)` for y = 1 and `-ln(1 - p)` for y = 0. Use `math.log`.
- Return the mean of the three losses. Do not round the result.
- Expected: `rounded_mean_loss(0.50, -1.25)` returns `0.5955` (about, with p = 0.44, 0.56, 0.68). At b = -1.24 the rounded p values are the same, so the loss is the same.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Shrink the step for b"). Write only Step 3.

Context: A panel-inspection model z = w * f + b, p = sigmoid(z), with three fixed records f = [2, 3, 4], y = [0, 0, 1]. Start: w = 0.50, b = -1.25. The file already has mean_loss(w, b), the mean loss at full precision (0.59624995 at the start), round2(x) (rounds to 2 decimals, half up), and imports math. Step 3 shows what happens when a program rounds the probabilities at each step.

The file already has these lines (outside Step 3):
```python
F = [2, 3, 4]
Y = [0, 0, 1]
def round2(x): ...  # given: rounds to 2 decimals, half up
import math
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def rounded_mean_loss(w, b):
    """Return the mean loss with every probability rounded to 2 decimals first."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `rounded_mean_loss(w, b)`.
- For each record of `F` and `Y` (given lists): `p = round2(1 / (1 + math.exp(-(w * f + b))))`.
- The loss of the record is `-ln(p)` for y = 1 and `-ln(1 - p)` for y = 0. Use `math.log`.
- Return the mean of the three losses. Do not round the result.
- Expected: `rounded_mean_loss(0.50, -1.25)` returns `0.5955` (about, with p = 0.44, 0.56, 0.68). At b = -1.24 the rounded p values are the same, so the loss is the same.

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

Round p, not the loss. Then use the rounded p in the logarithm.
</details>

<details><summary>Hint 2</summary>

Loop over `zip(F, Y)`, add up the losses, divide by `len(F)`.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Shrink the step for b
Start: w = 0.50, b = -1.25. Change only b; reset before each trial.
Initial mean loss: L(old) = 0.59624995
One trial, delta = 0.1: dL = 0.02381814, rate = 0.238181

Part 1. Full precision
delta      b(new)       L(new)       dL            rate
0.1        -1.15000  0.62006809  0.02381814  0.238181
0.01       -1.24000  0.59852571  0.00227576  0.227576
0.001      -1.24900  0.59647646  0.00022651  0.226511
0.0001     -1.24990  0.59627259  0.00002264  0.226405
1e-05      -1.24999  0.59625221  0.00000226  0.226394

Part 2. Probabilities rounded to 2 decimals at each step
delta      dL            rate
0.1        0.02599922  0.259992
0.01       0.00000000  0.000000
0.001      0.00000000  0.000000
0.0001     0.00000000  0.000000
1e-05      0.00000000  0.000000

Your prediction: (not written)
Result: the rates approach one value; the smallest step gives 0.226394.
```
Read Part 1 and Part 2 of the output. Part 1 reproduces the trial table: each b(new) is -1.25 + δ, and the rate approaches 0.226393. Part 2 uses probabilities rounded to 2 decimals: for δ = 0.01 and smaller, ΔL is 0, so the rate is 0. Rounding hides these tiny changes.

Your prediction and the result: A. ΔL shrinks together with δ, so their ratio stays near one value: 0.238181, 0.227576, 0.226511, 0.226405, 0.226394. As δ shrinks, the rate approaches G_b ≈ 0.226393. With probabilities rounded to 2 decimals the small trials show ΔL = 0 instead.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that starts every trial from the same b. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Each trial gets the original b. So every rate describes the same point, b = -1.25.
   </details>

2. Why does Part 2 show the rate 0 for δ = 0.01?
   - a) Because b did not change.
   - b) Because the rounded probabilities are the same at b = -1.25 and b = -1.24 (0.44, 0.56, 0.68), so the loss does not change.
   - c) Because the gradient is 0.
   - d) Because math.log rounds.

   <details><summary>Answer</summary>

   b) At b = -1.24 the exact p of P101 is 0.4403: it rounds to 0.44, as before. Rounding at each step hides changes that are smaller than the last decimal kept.
   </details>

3. The smallest trial gives 0.226394. Is this the exact gradient?
   - a) Yes.
   - b) No. It is a close estimate. The limit for δ -> 0 is about 0.226393.
   - c) No, the exact gradient is 0.238181.
   - d) Yes, because δ = 0.00001 is the smallest possible step.

   <details><summary>Answer</summary>

   b) A finite step always leaves a small difference. Smaller δ helps only until rounding and numerical precision interfere.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The first trial is wrong.
   - b) b is not reset: each trial starts where the previous one ended (-1.15, then -1.14, ...), so the rates describe different points and do not approach 0.226393.
   - c) The rate is divided by the wrong δ.
   - d) Nothing, because the steps are small.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 58: `b = row["b_new"]`. b) The rule is: change only b, and reset b before each trial. Without the reset, b(new) is -1.15, -1.14, -1.139, ... The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Start from another bias: in the given numbers, set `B = -1.50`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare Part 1 before and after. What happened to the rates?
- a) They approach the same value, 0.226393.
- b) They approach another value, about 0.1667: the gradient of b depends on the current parameters.
- c) They are all 0.
- d) They grow without limit.

<details><summary>Answer</summary>

b) The gradient is a local rate: it belongs to one point (w, b). At b = -1.50 the loss curve has another slope.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must b be reset to -1.25 before each trial? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Each trial must measure the change of the loss from the same point b = -1.25, so that all rates estimate the same gradient and only the step size differs.

- [ ] I said that every trial starts from the same b.
- [ ] I said that the rates then describe the same point.
- [ ] I said that only δ changes from trial to trial.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
