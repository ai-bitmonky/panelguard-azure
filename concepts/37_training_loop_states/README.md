# The training loop: forward pass, fresh gradients, update, and again

One training step is: a forward pass, fresh gradients at the current state, and one update of w and b together. You write the mean loss of a state, the gradients of a state, and the loop that repeats the step. The worksheet lane gives the mean losses 0.60, 0.55 and 0.54 for State 0, 1 and 2.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **State**: the values of w and b at one moment. State 0 is w = 0.50, b = -1.25.
- **Training step**: forward pass at the current state, gradients at the current state, then one update of w and b together.
- **Full-batch update**: both G_w and G_b come from the same state; w and b change only after both are computed.
- **Worksheet rule**: every arithmetic operation is rounded to 2 decimals, half up. All helper functions are given.

## 1. Predict (before you write code)
The mean loss is 0.60 at State 0 and 0.55 at State 1. The second update gives State 2: w = 0.37, b = -1.39. What is the mean loss of State 2?

- `"0.54"`
- `"0.60"`
- `"0.50"`
- `"0.00"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.54"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/37_training_loop_states
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The mean loss of a state
Write `mean_loss(w, b)`.
- For every panel in `PANELS`, take the loss from the given `ws_panel(panel, w, b)` (it returns `(f, p, loss)`).
- Return `ws_mean(losses)` (given).
- Expected: State 0 (0.50, -1.25) `0.60`. State 1 (0.28, -1.37) `0.55`. State 2 (0.37, -1.39) `0.54`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The training loop: State 0, 1, 2"). Write only Step 1.

Context: Three training panels P101 (readings (1, 3), y = 0), P102 ((2, 4), y = 0), P103 ((3, 5), y = 1). The model starts at State 0: w = 0.50, b = -1.25, learning rate eta = 0.50. The worksheet lane rounds every operation to 2 decimals, half up. The file already has worksheet helper functions for one panel and for the update. Step 1 computes the mean loss of the three panels at one state.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
PANELS = [{"id": "P101", "readings": (1, 3), "label": 0}, ...]  # three panels
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
def ws_contributions(p, y, f):
    """Return (g_w, g_b) of one panel: g_z = round(p - y), g_w = round(g_z * f), g_b = g_z."""
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def mean_loss(w, b):
    """Return the worksheet mean loss of all PANELS at the state (w, b): ws_mean of the panel losses."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `mean_loss(w, b)`.
- For every panel in `PANELS`, take the loss from the given `ws_panel(panel, w, b)` (it returns `(f, p, loss)`).
- Return `ws_mean(losses)` (given).
- Expected: State 0 (0.50, -1.25) `0.60`. State 1 (0.28, -1.37) `0.55`. State 2 (0.37, -1.39) `0.54`.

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

ws_panel returns three values. The loss is the third one: index 2.
</details>

<details><summary>Hint 2</summary>

Use the parameters w and b, not W0 and B0.
</details>

### Step 2. Fresh gradients of a state
Write `gradients(w, b)`.
- For every panel: `f, p, _ = ws_panel(panel, w, b)`, then `ws_contributions(p, label, f)` gives `(g_w, g_b)`.
- Return the tuple `(G_w, G_b)`: `ws_mean` of all g_w values and `ws_mean` of all g_b values.
- Expected: State 0 `(0.43, 0.23)`. State 1 (0.28, -1.37) `(-0.17, 0.04)`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The training loop: State 0, 1, 2"). Write only Step 2.

Context: Three training panels P101 (readings (1, 3), y = 0), P102 ((2, 4), y = 0), P103 ((3, 5), y = 1). The model starts at State 0: w = 0.50, b = -1.25, learning rate eta = 0.50. The worksheet lane rounds every operation to 2 decimals, half up. The file already has worksheet helper functions for one panel and for the update. Step 2 computes the shared gradients from the probabilities of the given state.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
PANELS = [{"id": "P101", "readings": (1, 3), "label": 0}, ...]  # three panels
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
def ws_contributions(p, y, f):
    """Return (g_w, g_b) of one panel: g_z = round(p - y), g_w = round(g_z * f), g_b = g_z."""
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def gradients(w, b):
    """Return (G_w, G_b) at the state (w, b): contributions from fresh p of every panel, then ws_mean of each column."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `gradients(w, b)`.
- For every panel: `f, p, _ = ws_panel(panel, w, b)`, then `ws_contributions(p, label, f)` gives `(g_w, g_b)`.
- Return the tuple `(G_w, G_b)`: `ws_mean` of all g_w values and `ws_mean` of all g_b values.
- Expected: State 0 `(0.43, 0.23)`. State 1 (0.28, -1.37) `(-0.17, 0.04)`.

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

Collect the (g_w, g_b) tuples in a list, then average each column.
</details>

<details><summary>Hint 2</summary>

The label of a panel is panel["label"].
</details>

### Step 3. The loop: one update of w and b together, again and again
Write `train(w, b, eta, n_updates)`.
- Start the list with `(w, b, mean_loss(w, b))`.
- Repeat `n_updates` times: compute `g_w, g_b = gradients(w, b)` at the current state; then set `w = ws_step(w, g_w, eta)` and `b = ws_step(b, g_b, eta)`; then append `(w, b, mean_loss(w, b))`.
- Both gradients must come from the same state: compute them before you change w or b.
- Expected with (0.50, -1.25, 0.50, 2): `[(0.50, -1.25, 0.60), (0.28, -1.37, 0.55), (0.37, -1.39, 0.54)]`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The training loop: State 0, 1, 2"). Write only Step 3.

Context: Three training panels P101 (readings (1, 3), y = 0), P102 ((2, 4), y = 0), P103 ((3, 5), y = 1). The model starts at State 0: w = 0.50, b = -1.25, learning rate eta = 0.50. The worksheet lane rounds every operation to 2 decimals, half up. The file already has worksheet helper functions for one panel and for the update. Step 3 repeats the training step and records every state.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
PANELS = [{"id": "P101", "readings": (1, 3), "label": 0}, ...]  # three panels
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero."""
def ws_panel(panel, w, b):
    """Worksheet forward pass of one panel: return (f, p, loss)."""
def ws_contributions(p, y, f):
    """Return (g_w, g_b) of one panel: g_z = round(p - y), g_w = round(g_z * f), g_b = g_z."""
def ws_mean(values):
    """Return round(round(sum of the values) / number of values)."""
def ws_step(old, grad, eta):
    """Return round(old - step) with step = round(eta * grad)."""
def mean_loss(w, b):
    """Return the worksheet mean loss of all PANELS at the state (w, b)."""
def gradients(w, b):
    """Return (G_w, G_b) at the state (w, b)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def train(w, b, eta, n_updates):
    """Return the list of states [(w, b, mean_loss)], from the start state to the state after n_updates."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `train(w, b, eta, n_updates)`.
- Start the list with `(w, b, mean_loss(w, b))`.
- Repeat `n_updates` times: compute `g_w, g_b = gradients(w, b)` at the current state; then set `w = ws_step(w, g_w, eta)` and `b = ws_step(b, g_b, eta)`; then append `(w, b, mean_loss(w, b))`.
- Both gradients must come from the same state: compute them before you change w or b.
- Expected with (0.50, -1.25, 0.50, 2): `[(0.50, -1.25, 0.60), (0.28, -1.37, 0.55), (0.37, -1.39, 0.54)]`.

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

Call gradients(w, b) once per update, inside the loop, before any parameter changes.
</details>

<details><summary>Hint 2</summary>

The list has n_updates + 1 entries: the start state and one state after each update.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
The training loop (worksheet lane)
State 0: w = 0.50, b = -1.25   eta = 0.50   updates = 2

Step 1  mean loss at State 0 = 0.60
Step 2  gradients at State 0: G_w = 0.43, G_b = 0.23

Step 3  state      w      b   mean loss   losses P101, P102, P103
            0   0.50  -1.25        0.60   0.58, 0.82, 0.39
            1   0.28  -1.37        0.55   0.37, 0.46, 0.82
            2   0.37  -1.39        0.54   0.42, 0.56, 0.65

Your prediction for State 2: (not written)
Result: State 2 has the mean loss 0.54.
```
Read the table of Step 3. State 0: 0.60. State 1 (w 0.28, b -1.37): 0.55. State 2 (w 0.37, b -1.39): 0.54. Every state comes from fresh gradients at the state before it.

Your prediction and the result: The mean loss of State 2 is 0.54 (losses 0.42, 0.56, 0.65). The second update lowered it by only 0.01. It helped the damaged panel P103 (0.82 -> 0.65) and made the two accepted panels a little worse.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your loop that computes the gradients for an update. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. This line is inside the loop and before any change of w or b. So every update uses fresh gradients, and G_w and G_b come from the same state.
   </details>

2. From State 1 to State 2, which panel's loss went down?
   - a) P101: 0.37 -> 0.42
   - b) P102: 0.46 -> 0.56
   - c) P103: 0.82 -> 0.65
   - d) All three

   <details><summary>Answer</summary>

   c) The second update raised w, so the scores of the larger features rose. This helps the damaged panel P103 and hurts the two accepted panels. The mean still went down a little.
   </details>

3. Why must G_w and G_b both be computed before w or b changes?
   - a) Because it is faster.
   - b) Because a full-batch update moves from one state to the next. If b's gradient is computed after w has changed, it belongs to a mixed state that is neither the old nor the new one.
   - c) Because b does not affect the loss.
   - d) Because the worksheet rounds.

   <details><summary>Answer</summary>

   b) Both gradients describe the loss at one point (w, b). The update then moves both coordinates at once.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the states with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The mean loss of State 0.
   - b) The gradient for b is computed after w has changed, so it belongs to a mixed state. State 1 gets b = -1.29 instead of -1.37, and every later state differs.
   - c) w is updated twice.
   - d) Nothing: the order of the updates does not matter.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 86: `g_b = gradients(w, b)[1]  # gradient for b`. b) A full-batch update computes G_w and G_b at the same state, then changes both. Here b's gradient sees the new w = 0.28 with the old b. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Train longer: set `N_UPDATES = 5`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happens to the mean loss after State 2?
- a) It drops to 0.
- b) States 0 to 2 are the same as before. After that the mean loss goes down only slowly: 0.54, 0.54, 0.53.
- c) States 0 to 2 change.
- d) The program stops after 2 updates.

<details><summary>Answer</summary>

b) The loop repeats the same training step from each new state, so States 0, 1 and 2 are the same as before. Later, w and b move in small steps and the mean loss falls slowly (0.53 at State 5). It does not reach 0, because one feature with this model cannot give every panel a probability close to its label.
</details>

Then put the old value back.

## 6. Explain it in your own words
What happens in one training step, in order? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

At the current state we run a forward pass, compute fresh gradients G_w and G_b from it, and then update w and b together with new = old - eta x G; the next step starts from the new state.

- [ ] I named the forward pass, the gradients and the update, in this order.
- [ ] I said that the gradients are computed fresh at the current state.
- [ ] I said that w and b change together.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
