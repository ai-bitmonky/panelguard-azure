# Compare learning rates: every candidate restarts from the same model

The learning rate alpha sets the size of the step new = old - alpha x G. You take one full-precision step with alpha = 0.10, 0.50 and 5.00. A fair comparison restarts every candidate from the same initial model w = 0.50, b = -1.25. Then you mark which steps lowered the training loss.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Learning rate alpha**: the number that multiplies the gradient in the update w_new = w - alpha x G_w, b_new = b - alpha x G_b.
- **Reset**: every candidate starts again from the same initial model. The candidates are compared, not chained.
- **Training loss J**: the mean loss of the training panels P101, P102, P103 at full precision. J = 0.596250 at the start.
- **Gradient at the start**: G_w = 0.426297, G_b = 0.226393 (full precision).

## 1. Predict (before you write code)
From w = 0.50, b = -1.25 (training loss 0.596250) each candidate takes one step. Which learning rate gives the lowest training loss after this one step?

- `"0.10"`: alpha = 0.10
- `"0.50"`: alpha = 0.50
- `"5.00"`: alpha = 5.00

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.10"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/38_compare_learning_rates
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One full-precision step with a learning rate
Write `one_step(w, b, alpha)`.
- Get `(G_w, G_b)` from the given `batch_gradients(w, b)`.
- Return the tuple `(w - alpha * G_w, b - alpha * G_b)`. Do not round.
- Expected from (0.50, -1.25): alpha 0.10 gives `(0.457370, -1.272639)`; alpha 0.50 gives `(0.286851, -1.363196)`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Compare learning rates from one start"). Write only Step 1.

Context: Training panels P101 to P103 with f = [2, 3, 4] and y = [0, 0, 1]. The initial model is w = 0.50, b = -1.25, with the full-precision mean training loss J = 0.596250. The file already has mean_loss(w, b) and batch_gradients(w, b), both at full precision. The update rule is w_new = w - alpha * G_w, b_new = b - alpha * G_b. Step 1 is one update at full precision with a chosen learning rate.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
def mean_loss(w, b):
    """Return the full-precision mean training loss of the three panels at (w, b)."""
def batch_gradients(w, b):
    """Return (G_w, G_b) at (w, b), full precision."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def one_step(w, b, alpha):
    """Return (w_new, b_new) after one full-precision update with learning rate alpha."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `one_step(w, b, alpha)`.
- Get `(G_w, G_b)` from the given `batch_gradients(w, b)`.
- Return the tuple `(w - alpha * G_w, b - alpha * G_b)`. Do not round.
- Expected from (0.50, -1.25): alpha 0.10 gives `(0.457370, -1.272639)`; alpha 0.50 gives `(0.286851, -1.363196)`.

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

Both parameters use the same alpha and gradients from the same model.
</details>

<details><summary>Hint 2</summary>

Subtract: the step goes against the gradient.
</details>

### Step 2. One candidate per rate, each from the same start
Write `compare_rates(w, b, rates)`.
- For each `alpha` in `rates`, in order: `w_new, b_new = one_step(w, b, alpha)` from the SAME start `(w, b)`.
- Append the row `(alpha, w_new, b_new, mean_loss(w_new, b_new))`. Do not round.
- Do not carry the result of one candidate into the next: every candidate restarts from `(w, b)`.
- Expected training losses: alpha 0.10 `0.575746`, alpha 0.50 `0.551434`, alpha 5.00 `2.970754`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Compare learning rates from one start"). Write only Step 2.

Context: Training panels P101 to P103 with f = [2, 3, 4] and y = [0, 0, 1]. The initial model is w = 0.50, b = -1.25, with the full-precision mean training loss J = 0.596250. The file already has mean_loss(w, b) and batch_gradients(w, b), both at full precision. The update rule is w_new = w - alpha * G_w, b_new = b - alpha * G_b. Step 2 runs every candidate learning rate from the same initial model.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def mean_loss(w, b):
    """Return the full-precision mean training loss of the three panels at (w, b)."""
def batch_gradients(w, b):
    """Return (G_w, G_b) at (w, b), full precision."""
def one_step(w, b, alpha):
    """Return (w_new, b_new) after one full-precision update with learning rate alpha."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def compare_rates(w, b, rates):
    """Return one row (alpha, w_new, b_new, loss_new) per rate. Every candidate starts from the same (w, b)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `compare_rates(w, b, rates)`.
- For each `alpha` in `rates`, in order: `w_new, b_new = one_step(w, b, alpha)` from the SAME start `(w, b)`.
- Append the row `(alpha, w_new, b_new, mean_loss(w_new, b_new))`. Do not round.
- Do not carry the result of one candidate into the next: every candidate restarts from `(w, b)`.
- Expected training losses: alpha 0.10 `0.575746`, alpha 0.50 `0.551434`, alpha 5.00 `2.970754`.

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

Use new names (w_new, b_new) for the result. Do not assign to w or b inside the loop.
</details>

<details><summary>Hint 2</summary>

The row for alpha = 5.00 must start from w = 0.50, not from the result of alpha = 0.50.
</details>

### Step 3. Did this step lower the training loss?
Write `verdict(start_loss, new_loss)`.
- Return `"LOWER"` when new_loss is below start_loss, `"WORSE"` when it is above, `"SAME"` when equal.
- Expected with the start loss 0.596250: alpha 0.10 `LOWER`, 0.50 `LOWER`, 5.00 `WORSE`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Compare learning rates from one start"). Write only Step 3.

Context: Training panels P101 to P103 with f = [2, 3, 4] and y = [0, 0, 1]. The initial model is w = 0.50, b = -1.25, with the full-precision mean training loss J = 0.596250. The file already has mean_loss(w, b) and batch_gradients(w, b), both at full precision. The update rule is w_new = w - alpha * G_w, b_new = b - alpha * G_b. Step 3 compares the training loss after one step with the training loss before it.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def verdict(start_loss, new_loss):
    """Return "LOWER" when new_loss < start_loss, "WORSE" when it is higher, "SAME" when equal."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `verdict(start_loss, new_loss)`.
- Return `"LOWER"` when new_loss is below start_loss, `"WORSE"` when it is above, `"SAME"` when equal.
- Expected with the start loss 0.596250: alpha 0.10 `LOWER`, 0.50 `LOWER`, 5.00 `WORSE`.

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

A lower loss is better here.
</details>

<details><summary>Hint 2</summary>

Two comparisons; the remaining case is equal.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Compare learning rates: one step from the same initial model
initial model: w = 0.50, b = -1.25   J = 0.596250   G_w = 0.426297, G_b = 0.226393

Step 1  alpha = 0.10: w = 0.457370, b = -1.272639

Step 2 and 3
alpha          w          b   training loss   after this one step
 0.10   0.457370  -1.272639        0.575746   LOWER
 0.50   0.286851  -1.363196        0.551434   LOWER
 5.00  -1.631485  -2.381964        2.970754   WORSE

These are training losses after one step, not validation or test results.
Your prediction: (not written)
```
Read the table. Every row starts from w = 0.50, b = -1.25. alpha 0.10 and 0.50 lower the training loss. alpha 5.00 moves w to -1.631485 and makes the training loss 2.970754: much worse.

Your prediction and the result: alpha = 0.50 gives 0.551434, alpha = 0.10 gives 0.575746, and alpha = 5.00 gives 2.970754: worse than the start. A positive gradient gives a local direction, not permission for an arbitrarily large step.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where each candidate restarts from the initial model. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. w and b are the start values and never change inside the loop. So every candidate starts from the same model.
   </details>

2. Does alpha = 0.50 win because its training loss after this one step is lowest?
   - a) Yes: lowest training loss wins.
   - b) Not yet. One step on the training panels is not enough. Compare complete runs on held-out (validation) evidence, then freeze the choice before the final test.
   - c) No: the smallest rate always wins.
   - d) No: alpha = 5.00 wins because it moves furthest.

   <details><summary>Answer</summary>

   b) The table is a calculated one-step comparison on training data. A learning rate is chosen with complete training runs and a validation set.
   </details>

3. Is the alpha = 0.10 row the next step after the alpha = 0.50 row?
   - a) Yes, the rows are in order.
   - b) No. Every row restarts from the original model w = 0.50, b = -1.25.
   - c) Only for the bias.
   - d) Yes, after a reset of the loss.

   <details><summary>Answer</summary>

   b) The rows are alternatives, not a sequence. A fair comparison gives every candidate the same start.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the rows with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The first row.
   - b) The candidates are chained: alpha 0.50 starts from the result of alpha 0.10, and alpha 5.00 from that. The comparison is not fair any more.
   - c) The losses are rounded.
   - d) The gradients are not used.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 60: `w, b = one_step(w, b, alpha)  # apply the step`. b) Assigning the result to w and b changes the start of the next candidate. Each row then measures a different situation. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Try a middle candidate instead of 5.00: set `RATES = [0.10, 0.50, 2.00]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What does alpha = 2.00 give?
- a) The lowest training loss of all.
- b) A training loss of 1.101391: WORSE than the start 0.596250, but not as bad as 5.00 (2.970754).
- c) The same row as 5.00.
- d) A training loss between 0.551434 and 0.575746.

<details><summary>Answer</summary>

b) alpha = 2.00 moves w from 0.50 to -0.352594: past the useful range, so the training loss goes up. Already alpha = 1.00 gives 0.644928, worse than the start. The gradient shows a direction near the current model; a large step leaves that region. This is why candidates are compared, not guessed.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must every candidate learning rate restart from the same initial model? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Only with the same start does a difference in the result come from the learning rate alone; if a candidate continues from another candidate's result, it starts from a different model and the comparison is not fair.

- [ ] I said that all candidates start from the same model.
- [ ] I said that then the difference comes only from the learning rate.
- [ ] I said what goes wrong when candidates are chained.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
