# One update with learning rate 0.10, then evaluate the new model

The candidate learning rate 0.10 is applied on the worksheet: from w = 0.50, b = -1.25 with the old-state gradients G_w = 0.43 and G_b = 0.23. You compute the new state, run a forward pass at the new state to evaluate it, and measure how much the mean training loss improved.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Old-state gradients**: G_w = 0.43 and G_b = 0.23, computed at w = 0.50, b = -1.25.
- **Evaluate**: run a forward pass at the new state and compute the mean loss of the same training panels.
- **Improvement**: old mean loss minus new mean loss. A positive number means the update lowered the loss.
- **Worksheet rule**: every arithmetic operation is rounded to 2 decimals, half up (helper functions are given).

## 1. Predict (before you write code)
Before the update the worksheet mean loss is 0.60. With eta = 0.50 one update gave 0.55. With the smaller learning rate eta = 0.10, what will the new mean loss be?

- `"0.58"`
- `"0.55"`
- `"0.60"`
- `"0.62"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.58"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/39_update_and_evaluate_rate_010
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The new state with learning rate 0.10
Write `first_update(w, b, g_w, g_b, eta)`.
- Return the tuple `(ws_step(w, g_w, eta), ws_step(b, g_b, eta))`. `ws_step` is given.
- Expected: `first_update(0.50, -1.25, 0.43, 0.23, 0.10)` gives `(0.46, -1.27)` (steps 0.043 -> 0.04 and 0.023 -> 0.02).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Update with rate 0.10, then evaluate"). Write only Step 1.

Context: Three training panels P101 (readings (1, 3), y = 0), P102 ((2, 4), y = 0), P103 ((3, 5), y = 1). The old model is w = 0.50, b = -1.25 with the worksheet mean loss 0.60 and the gradients G_w = 0.43, G_b = 0.23. The learning rate is eta = 0.10. The worksheet lane rounds every operation to 2 decimals, half up; helper functions are given. Step 1 applies the update rule to both parameters with the learning rate 0.10.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
PANELS = [{"id": "P101", "readings": (1, 3), "label": 0}, ...]  # three panels
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def first_update(w, b, g_w, g_b, eta):
    """Return the new state (w_new, b_new): ws_step for w with g_w and for b with g_b."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `first_update(w, b, g_w, g_b, eta)`.
- Return the tuple `(ws_step(w, g_w, eta), ws_step(b, g_b, eta))`. `ws_step` is given.
- Expected: `first_update(0.50, -1.25, 0.43, 0.23, 0.10)` gives `(0.46, -1.27)` (steps 0.043 -> 0.04 and 0.023 -> 0.02).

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

The weight uses g_w, the bias uses g_b.
</details>

<details><summary>Hint 2</summary>

Use the parameters, not W0, B0, G_W or G_B from the top of the file.
</details>

### Step 2. Evaluate the new state with a new forward pass
Write `evaluate(w, b)`.
- For every panel in `PANELS`, take the loss from `ws_panel(panel, w, b)` (it returns `(f, p, loss)`).
- Return the tuple `(losses, mean)`: the list of the three losses, and `ws_mean(losses)`.
- Use the state that you get as parameters, not the old model.
- Expected at (0.46, -1.27): `([0.53, 0.76, 0.45], 0.58)`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Update with rate 0.10, then evaluate"). Write only Step 2.

Context: Three training panels P101 (readings (1, 3), y = 0), P102 ((2, 4), y = 0), P103 ((3, 5), y = 1). The old model is w = 0.50, b = -1.25 with the worksheet mean loss 0.60 and the gradients G_w = 0.43, G_b = 0.23. The learning rate is eta = 0.10. The worksheet lane rounds every operation to 2 decimals, half up; helper functions are given. Step 2 evaluates a model state on the training panels with a new forward pass.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
PANELS = [{"id": "P101", "readings": (1, 3), "label": 0}, ...]  # three panels
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def evaluate(w, b):
    """Return (losses, mean): the worksheet loss of every panel at (w, b), and ws_mean of these losses."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `evaluate(w, b)`.
- For every panel in `PANELS`, take the loss from `ws_panel(panel, w, b)` (it returns `(f, p, loss)`).
- Return the tuple `(losses, mean)`: the list of the three losses, and `ws_mean(losses)`.
- Use the state that you get as parameters, not the old model.
- Expected at (0.46, -1.27): `([0.53, 0.76, 0.45], 0.58)`.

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

ws_panel computes z and p again from w and b. The old probabilities 0.44, 0.56, 0.68 belong to the old model.
</details>

<details><summary>Hint 2</summary>

The loss is the third value that ws_panel returns.
</details>

### Step 3. How much did the mean loss improve?
Write `improvement(old_mean, new_mean)`.
- Return `round_half_up(old_mean - new_mean)`. A positive result means that the update lowered the loss.
- Expected: `improvement(0.60, 0.58)` gives `0.02`. `improvement(0.60, 0.55)` gives `0.05`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Update with rate 0.10, then evaluate"). Write only Step 3.

Context: Three training panels P101 (readings (1, 3), y = 0), P102 ((2, 4), y = 0), P103 ((3, 5), y = 1). The old model is w = 0.50, b = -1.25 with the worksheet mean loss 0.60 and the gradients G_w = 0.43, G_b = 0.23. The learning rate is eta = 0.10. The worksheet lane rounds every operation to 2 decimals, half up; helper functions are given. Step 3 measures the improvement of the mean training loss.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
PANELS = [{"id": "P101", "readings": (1, 3), "label": 0}, ...]  # three panels
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def improvement(old_mean, new_mean):
    """Return round(old_mean - new_mean). Positive: the update lowered the mean loss."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `improvement(old_mean, new_mean)`.
- Return `round_half_up(old_mean - new_mean)`. A positive result means that the update lowered the loss.
- Expected: `improvement(0.60, 0.58)` gives `0.02`. `improvement(0.60, 0.55)` gives `0.05`.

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

Old minus new.
</details>

<details><summary>Hint 2</summary>

A worse new loss gives a negative improvement. Keep the sign.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
One update with learning rate 0.10, then evaluate (worksheet lane)
old model: w = 0.50, b = -1.25   G_w = 0.43, G_b = 0.23   old mean loss = 0.60

Step 1  w: step = 0.10 x 0.43 = 0.043 -> 0.04   w_new = 0.50 - 0.04 = 0.46
Step 1  b: step = 0.10 x 0.23 = 0.023 -> 0.02   b_new = -1.25 - 0.02 = -1.27

Step 2  forward pass at w = 0.46, b = -1.27
        P101  f = 2  p = 0.41  y = 0  loss = 0.53
        P102  f = 3  p = 0.53  y = 0  loss = 0.76
        P103  f = 4  p = 0.64  y = 1  loss = 0.45
        sum = 1.74   mean = 0.58

Step 3  improvement = 0.60 - 0.58 = 0.02

Your prediction: (not written)
Result: new state w = 0.46, b = -1.27; new mean loss 0.58.
```
Read Step 1: the steps are 0.043 -> 0.04 and 0.023 -> 0.02, so the new state is w = 0.46, b = -1.27. Read Step 2: p = 0.41, 0.53, 0.64 and the losses 0.53, 0.76, 0.45; the mean is 0.58. Step 3: the improvement is 0.02.

Your prediction and the result: The new state is w = 0.46, b = -1.27, and the mean loss is 0.58: an improvement of 0.02. The smaller step lowers the loss less than eta = 0.50 (0.05) in this one step. The full-precision value is 0.575746.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that runs the forward pass at the new state. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. ws_panel computes z, p and the loss again from w = 0.46 and b = -1.27. Without this new forward pass the update cannot be judged.
   </details>

2. The old losses were 0.58, 0.82, 0.39. The new losses are 0.53, 0.76, 0.45. Which panel got worse?
   - a) P101
   - b) P102
   - c) P103: 0.39 -> 0.45, because the update lowered every score, also the damaged panel's.
   - d) None

   <details><summary>Answer</summary>

   c) The update follows the mean gradient. It lowers the mean loss; single panels can move the other way.
   </details>

3. Before a second step with eta = 0.10, which gradients do we use?
   - a) G_w = 0.43 and G_b = 0.23 again.
   - b) Fresh gradients computed at the new state w = 0.46, b = -1.27.
   - c) The gradients of the eta = 0.50 run.
   - d) No gradients: the loss is already lower.

   <details><summary>Answer</summary>

   b) Recalculate z, p, the loss and the gradients before taking another step. The old gradients describe the old model.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare Step 2 and Step 3 with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The new state is wrong.
   - b) The evaluation uses the old model W0, B0, not the new state. It shows the old losses (mean 0.60) and reports no improvement, although the update did lower the loss.
   - c) The mean is rounded twice.
   - d) Nothing: the losses are the same.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 65: `losses = [ws_panel(panel, W0, B0)[2] for panel in PANELS]  # loss of each panel`. b) evaluate(w, b) gets the new state but uses the constants from the top of the file. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Use the other candidate: set `ETA = 0.50`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing.
- b) The new state is w = 0.28, b = -1.37, the mean loss is 0.55, and the improvement is 0.05.
- c) The gradients changed.
- d) The mean loss went up.

<details><summary>Answer</summary>

b) The same old-state gradients with a five times larger learning rate give larger steps (0.215 -> 0.22 and 0.115 -> 0.12). In this one step the larger rate lowers the training loss more. A learning rate is still chosen with complete runs and validation data.
</details>

Then put the old value back.

## 6. Explain it in your own words
How do you know whether one update helped? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Run a new forward pass at the new state on the same panels and compare its mean loss with the mean loss of the old state; here 0.58 is below 0.60, so the update lowered the training loss by 0.02.

- [ ] I said that a new forward pass is needed at the new state.
- [ ] I said that the mean losses of the old and the new state are compared.
- [ ] I gave the numbers or said what a positive improvement means.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
