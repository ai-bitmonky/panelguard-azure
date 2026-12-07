# One forward pass: the same w and b for all three panels, then the mean loss

You follow one panel from f to its loss, and then reuse the same rule for all three panels. The model stays fixed for the whole batch: w = 0.50 and b = -1.25 for every panel. At the end you compute the mean loss of the batch.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Training record**: panel id, feature f and recorded label y.
- **Forward pass**: the calculation from f to the loss: z, p, q, loss.
- **Batch**: the group of records that one forward pass uses. Here: P101, P102, P103.
- **Fixed model**: w and b do not change during the forward pass over the batch.
- **Mean loss**: the sum of the losses divided by the number of records.
- **Worksheet rule**: round each arithmetic operation to 2 decimals, half up. The program does not round.

## 1. Predict (before you write code)
P101 (y = 0), P102 (y = 0) and P103 (y = 1) go through the same model, w = 0.50 and b = -1.25. Their probabilities of damaged are about 0.44, 0.56 and 0.68. Which panel has the largest loss?

- `"P101"`
- `"P102"`
- `"P103"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "P101"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/10_forward_pass_batch
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One record: f -> z -> p -> q -> loss
Write `forward(record, w, b)`.
- `record`: a dict with the keys `"panel"`, `"f"` and `"y"`.
- Compute with the given functions: `z = score(f, w, b)`, `p = probability(z)`, `q = q_for_label(p, y)`, and the loss `loss(q)`.
- Return a dict with exactly the keys `"panel"`, `"z"`, `"p"`, `"q"`, `"loss"`. Do not round.
- Expected for P101 (f = 2, y = 0): z `-0.25`, p `0.4378`, q `0.5622`, loss `0.5759` (here rounded to 4 decimals).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Forward pass over a batch"). Write only Step 1.

Context: A panel-inspection model with one feature. Each training record is a dict with the keys "panel", "f" (the feature) and "y" (the recorded label, 0 = accepted, 1 = damaged). The file already has score(f, w, b) = w * f + b, probability(z) = 1 / (1 + exp(-z)), q_for_label(p, y) (p for y = 1, 1 - p for y = 0) and loss(q) = -ln(q). Step 1 is the forward pass of one record.

The file already has these lines (outside Step 1):
```python
def score(f, w, b): ...      # given: w * f + b
def probability(z): ...      # given: 1 / (1 + exp(-z))
def q_for_label(p, y): ...   # given: p for y = 1, 1 - p for y = 0
def loss(q): ...             # given: -ln(q)
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def forward(record, w, b):
    """Return {"panel", "z", "p", "q", "loss"} for one record, not rounded."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `forward(record, w, b)`.
- `record`: a dict with the keys `"panel"`, `"f"` and `"y"`.
- Compute with the given functions: `z = score(f, w, b)`, `p = probability(z)`, `q = q_for_label(p, y)`, and the loss `loss(q)`.
- Return a dict with exactly the keys `"panel"`, `"z"`, `"p"`, `"q"`, `"loss"`. Do not round.
- Expected for P101 (f = 2, y = 0): z `-0.25`, p `0.4378`, q `0.5622`, loss `0.5759` (here rounded to 4 decimals).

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

Four lines, one per operation, in the order z, p, q, loss. Each line uses the result of the line before.
</details>

<details><summary>Hint 2</summary>

The label y is used only for q. z and p do not use it.
</details>

### Step 2. The batch: the same w and b for every record
Write `batch_rows(records, w, b)`.
- Return a list with `forward(record, w, b)` for each record, in the order of `records`.
- Use the same `w` and `b` for every record. Do not change w or b inside the loop: the parameters are updated only after the whole batch.
- Expected: three rows. Their losses are about 0.5759, 0.8259 and 0.3869.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Forward pass over a batch"). Write only Step 2.

Context: A panel-inspection model with one feature. Each training record is a dict with the keys "panel", "f" (the feature) and "y" (the recorded label, 0 = accepted, 1 = damaged). The file already has score(f, w, b) = w * f + b, probability(z) = 1 / (1 + exp(-z)), q_for_label(p, y) (p for y = 1, 1 - p for y = 0) and loss(q) = -ln(q). Step 2 runs the forward pass over the whole batch with a fixed model.

The file already has these lines (outside Step 2):
```python
def forward(record, w, b): ...  # Step 1: returns {"panel", "z", "p", "q", "loss"}
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def batch_rows(records, w, b):
    """Return forward(record, w, b) for every record, with the same w and b."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `batch_rows(records, w, b)`.
- Return a list with `forward(record, w, b)` for each record, in the order of `records`.
- Use the same `w` and `b` for every record. Do not change w or b inside the loop: the parameters are updated only after the whole batch.
- Expected: three rows. Their losses are about 0.5759, 0.8259 and 0.3869.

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

One loop over the records. For each record, call forward from Step 1 with the same w and b, and collect the rows in a list.
</details>

<details><summary>Hint 2</summary>

Nothing in this function assigns a new value to w or b.
</details>

### Step 3. The mean loss of the batch
Write `mean_loss(rows)`.
- `rows`: the list from Step 2.
- Return the sum of the `"loss"` values divided by the number of rows. Do not round.
- It must work for any number of rows.
- Expected for the three panels: sum `1.7887`, mean `0.5962` (here rounded to 4 decimals).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Forward pass over a batch"). Write only Step 3.

Context: A panel-inspection model with one feature. Each training record is a dict with the keys "panel", "f" (the feature) and "y" (the recorded label, 0 = accepted, 1 = damaged). The file already has score(f, w, b) = w * f + b, probability(z) = 1 / (1 + exp(-z)), q_for_label(p, y) (p for y = 1, 1 - p for y = 0) and loss(q) = -ln(q). Step 3 summarises the batch in one number.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def mean_loss(rows):
    """Return the mean of the "loss" values of the rows."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `mean_loss(rows)`.
- `rows`: the list from Step 2.
- Return the sum of the `"loss"` values divided by the number of rows. Do not round.
- It must work for any number of rows.
- Expected for the three panels: sum `1.7887`, mean `0.5962` (here rounded to 4 decimals).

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

Add the "loss" value of every row: `sum()` can add the values that a loop over the rows gives.
</details>

<details><summary>Hint 2</summary>

Divide by `len(rows)`, not by the number 3: a batch can have more or fewer records.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Forward pass over a batch
P101 alone: z = -0.25, p = 0.4378, q = 0.5622, loss = 0.5759

panel  f  y   w and b          z       p       q    loss
P101  2  0   0.50, -1.25   -0.25  0.4378  0.5622  0.5759
P102  3  0   0.50, -1.25    0.25  0.5622  0.4378  0.8259
P103  4  1   0.50, -1.25    0.75  0.6792  0.6792  0.3869

Sum of losses = 1.7887; mean = 0.5962

Your prediction: (not written)
Result: the largest loss is P102 (0.8259)
```
Read the output. The line 'w and b' is the same for all three rows: the model stays fixed. The mean loss is 1.7887 / 3 = 0.5962. The worksheet rounds every operation to 2 decimals and shows 0.58, 0.82, 0.39, sum 1.79, mean 0.60. Its P102 loss is 0.82 because it uses the rounded q = 0.44; the exact loss is 0.8259.

Your prediction and the result: P102. It is accepted (y = 0), but the model gives it p = 0.5622 (0.56 on the worksheet) for damaged. So q = 1 - p = 0.4378, the smallest q of the three, and the loss is -ln(q) = 0.8259. The worksheet, with the rounded q = 0.44, gives -ln(0.44) = 0.82. P101 has q = 0.56 and P103 has q = 0.68.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Did w change before your program processed P102?
   - a) Yes, after P101.
   - b) No. All three records use the same w and b.
   - c) Only b changed.
   - d) It depends on the loss of P101.

   <details><summary>Answer</summary>

   b) The forward pass uses one fixed model for the whole batch. The parameters are updated only after the batch gradients are collected.
   </details>

2. Find the line in your code that divides by the number of records. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. The mean divides by the number of rows. With len(rows) the same function works for a batch of any size.
   </details>

3. A batch has 4 records with the losses 0.2, 0.4, 0.6 and 0.8. What does your mean_loss return?
   - a) 2.0
   - b) 0.5
   - c) 0.667
   - d) 0.8

   <details><summary>Answer</summary>

   b) (0.2 + 0.4 + 0.6 + 0.8) / 4 = 2.0 / 4 = 0.5. Dividing by 3 would give 0.667.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The loss of P101 is wrong.
   - b) w changes after each record, so P102 and P103 are computed with another model than P101. The mean loss belongs to no single model.
   - c) The mean divides by the wrong number.
   - d) Nothing: updating w is what training does.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 64: `w -= 0.5 * (row["p"] - record["y"]) * record["f"]`. b) The rule is: the parameters are updated only after the batch gradients are collected. Here w changes inside the forward pass. The rows of P102 and P103 change, and the mean loss no longer measures the model w = 0.50, b = -1.25. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Suppose the inspector had recorded P102 as damaged: in the given numbers, set `"y": 1` for P102. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) z and p of P102.
- b) Only q and the loss of P102 (q 0.44 -> 0.56, loss 0.83 -> 0.58), and so the mean loss.
- c) The losses of all three panels.
- d) w and b.

<details><summary>Answer</summary>

b) z and p use only f, w and b. The label enters at q. The mean loss falls from 0.5962 to 0.5129, because the model's p = 0.56 now points to the recorded label.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must w and b stay the same for every record of one forward pass? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The mean loss must measure one fixed model, so all records of the batch are computed with the same w and b, and the parameters are updated only after the whole batch.

- [ ] I said that the mean loss measures one fixed model.
- [ ] I said that every record uses the same w and b.
- [ ] I said that the update comes after the whole batch.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
