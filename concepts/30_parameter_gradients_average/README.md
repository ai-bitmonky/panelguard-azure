# Send each score gradient to w and b, then average over the batch

The score is z = w * f + b. A panel's score gradient g_z goes to the weight through the factor f (dz/dw = f) and to the bias through the factor 1 (dz/db = 1). You compute the contributions of P101, P102 and P103 and average them into the shared gradients G_w and G_b. All three use the same old w and b.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Score gradient g_z = p - y**: the gradient of one panel's loss with respect to its score.
- **Weight contribution**: g_w = g_z x f, because dz/dw = f.
- **Bias contribution**: g_b = g_z, because dz/db = 1.
- **Shared gradient**: G_w = (sum of g_w) / N and G_b = (sum of g_b) / N, with N = number of panels in the batch.

## 1. Predict (before you write code)
The weight contributions of the three panels are 0.88, 1.68 and -1.28. What is the shared gradient G_w that the weight receives?

- `"1.28"`: 1.28, the sum
- `"0.43"`: 0.43, the mean
- `"1.68"`: 1.68, the largest contribution
- `"3.84"`: 3.84, the sum of the sizes

Write your answer into `starter.py`, for example `MY_PREDICTION = "1.28"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/30_parameter_gradients_average
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One panel: the weight branch and the bias branch
Write `panel_gradients(p, y, f)`.
- Compute the score gradient `g_z = p - y`.
- Return the tuple `(g_w, g_b)` with `g_w = g_z * f` (because dz/dw = f) and `g_b = g_z` (because dz/db = 1).
- Do not round.
- Expected with the worksheet p: P101 `(0.88, 0.44)`, P102 `(1.68, 0.56)`, P103 `(-1.28, -0.32)`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Send g_z to w and b, then average"). Write only Step 1.

Context: Three training panels: P101 readings (1, 3), y = 0; P102 (2, 4), y = 0; P103 (3, 5), y = 1. The feature f is the mean of the readings, the score is z = w * f + b, p = sigmoid(z), and the score gradient of one panel is g_z = p - y. The model starts at w = 0.50, b = -1.25. The worksheet probabilities are p = 0.44, 0.56, 0.68. Step 1 sends one panel's score gradient to the two parameters.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def panel_gradients(p, y, f):
    """Return the tuple (g_w, g_b) of one panel: g_z = p - y, g_w = g_z * f, g_b = g_z."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `panel_gradients(p, y, f)`.
- Compute the score gradient `g_z = p - y`.
- Return the tuple `(g_w, g_b)` with `g_w = g_z * f` (because dz/dw = f) and `g_b = g_z` (because dz/db = 1).
- Do not round.
- Expected with the worksheet p: P101 `(0.88, 0.44)`, P102 `(1.68, 0.56)`, P103 `(-1.28, -0.32)`.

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

z = w * f + b. If w rises by a small amount, z rises by f times that amount. If b rises, z rises by the same amount.
</details>

<details><summary>Hint 2</summary>

Only the weight branch has the factor f.
</details>

### Step 2. Average each column
Write `average_gradients(contributions)`.
- Input: a list of tuples `(g_w, g_b)`, one per panel.
- Return the tuple `(G_w, G_b)`: the mean of all g_w values and the mean of all g_b values. Divide by the number of tuples in the list. Do not round.
- Expected for the three panels: `(0.426667, 0.226667)` (1.28 / 3 and 0.68 / 3).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Send g_z to w and b, then average"). Write only Step 2.

Context: Three training panels: P101 readings (1, 3), y = 0; P102 (2, 4), y = 0; P103 (3, 5), y = 1. The feature f is the mean of the readings, the score is z = w * f + b, p = sigmoid(z), and the score gradient of one panel is g_z = p - y. The model starts at w = 0.50, b = -1.25. The worksheet probabilities are p = 0.44, 0.56, 0.68. Step 2 turns the panel contributions into one gradient for each shared parameter.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def average_gradients(contributions):
    """Return (G_w, G_b): the mean of the g_w values and the mean of the g_b values in the list of tuples."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `average_gradients(contributions)`.
- Input: a list of tuples `(g_w, g_b)`, one per panel.
- Return the tuple `(G_w, G_b)`: the mean of all g_w values and the mean of all g_b values. Divide by the number of tuples in the list. Do not round.
- Expected for the three panels: `(0.426667, 0.226667)` (1.28 / 3 and 0.68 / 3).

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

G_w = (0.88 + 1.68 - 1.28) / 3.
</details>

<details><summary>Hint 2</summary>

Use len(contributions), not a fixed 3: a batch can have another size.
</details>

### Step 3. The whole batch at full precision, from the same w and b
Write `batch_gradients(panels, w, b)`.
- Input: a list of panel dicts (keys `"readings"` and `"label"`), and the old `w` and `b`.
- For each panel: `f = feature(readings)`, `p = probability(w * f + b)` (not rounded), then `panel_gradients(p, label, f)` from Step 1.
- Every panel uses the same `w` and `b`. Do not change them inside the loop.
- Return `average_gradients(...)` of the contributions (Step 2).
- Expected with w = 0.50, b = -1.25: `(0.426297, 0.226393)`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Send g_z to w and b, then average"). Write only Step 3.

Context: Three training panels: P101 readings (1, 3), y = 0; P102 (2, 4), y = 0; P103 (3, 5), y = 1. The feature f is the mean of the readings, the score is z = w * f + b, p = sigmoid(z), and the score gradient of one panel is g_z = p - y. The model starts at w = 0.50, b = -1.25. The worksheet probabilities are p = 0.44, 0.56, 0.68. Step 3 computes the shared gradients from the readings, with p at full precision.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def feature(readings):
    """Return the mean of all readings in the tuple, as a float."""
def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
def panel_gradients(p, y, f):
    """Return the tuple (g_w, g_b) of one panel: g_z = p - y, g_w = g_z * f, g_b = g_z."""
def average_gradients(contributions):
    """Return (G_w, G_b): the mean of the g_w values and the mean of the g_b values in the list of tuples."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def batch_gradients(panels, w, b):
    """Return (G_w, G_b) for the panels at full precision. Every panel uses the same w and b."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `batch_gradients(panels, w, b)`.
- Input: a list of panel dicts (keys `"readings"` and `"label"`), and the old `w` and `b`.
- For each panel: `f = feature(readings)`, `p = probability(w * f + b)` (not rounded), then `panel_gradients(p, label, f)` from Step 1.
- Every panel uses the same `w` and `b`. Do not change them inside the loop.
- Return `average_gradients(...)` of the contributions (Step 2).
- Expected with w = 0.50, b = -1.25: `(0.426297, 0.226393)`.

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

Collect one (g_w, g_b) tuple per panel in a list, then average the list once at the end.
</details>

<details><summary>Hint 2</summary>

Use the parameters w and b, not W and B: the checks call the function with other values.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Send each score gradient to w and b, then average
old model: w = 0.50, b = -1.25   batch: P101, P102, P103   N = 3

Part 1. Worksheet probabilities (2 decimals)
panel    f     p  y    g_z    g_w = g_z x f   g_b = g_z
P101     2  0.44  0   0.44            0.88        0.44
P102     3  0.56  0   0.56            1.68        0.56
P103     4  0.68  1  -0.32           -1.28       -0.32
sum g_w = 1.28   G_w = 0.426667  (worksheet shows 0.43)
sum g_b = 0.68   G_b = 0.226667  (worksheet shows 0.23)

Part 2. Full precision: p computed from w and b
G_w = 0.426297   G_b = 0.226393

Your prediction for G_w: (not written)
Result: G_w = 0.43 on the worksheet, 0.426297 at full precision.
```
Read Part 1: the columns g_w and g_b match the worksheet (0.88, 1.68, -1.28 and 0.44, 0.56, -0.32), and G_w = 0.43, G_b = 0.23. Read Part 2: at full precision G_w = 0.426297 and G_b = 0.226393. These are the values that the small trials of w and b approached.

Your prediction and the result: G_w = 1.28 / 3 = 0.426667, shown as 0.43 on the worksheet. At full precision it is 0.426297: the same number that the small trials of w approached. P103's contribution -1.28 pulls the other way, because P103 is damaged.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where the score gradient goes to the weight. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. z = w * f + b, so a small change of w changes z by f times as much. The weight contribution is g_z x f. The bias contribution has no f.
   </details>

2. Why do we not update the shared weight after each panel in a full-batch update?
   - a) Because it would be slower.
   - b) Because every contribution must use the same old w and b. If w changes after P101, P102 and P103 are computed with another model, and the mean no longer describes one model state.
   - c) Because the bias must be updated first.
   - d) Because P103 has a negative contribution.

   <details><summary>Answer</summary>

   b) A full-batch update computes all contributions at one model state, averages them, and changes w and b once. Updating between rows is a different method with smaller batches.
   </details>

3. Why is the bias contribution g_b equal to g_z, with no factor?
   - a) Because the bias is small.
   - b) Because z = w * f + b: when b rises by a small amount, z rises by the same amount (dz/db = 1).
   - c) Because the bias does not affect the loss.
   - d) Because f = 1 for the bias.

   <details><summary>Answer</summary>

   b) The chain rule multiplies g_z by dz/db = 1. So every panel sends its full score gradient to the bias.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the column g_b with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) G_w is wrong.
   - b) The bias gets the weight's contributions: g_b = g_z x f. G_b becomes 0.43 instead of 0.23, so the bias would move almost twice as far.
   - c) The signs of all gradients flip.
   - d) Nothing: f is 1 for every panel.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 42: `g_b = g_z * f  # bias gradient`. b) The line copies the weight branch. dz/db = 1, so g_b = g_z. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Leave the damaged panel out of the batch: set `BATCH = ["P101", "P102"]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happened to G_w and G_b?
- a) Nothing changed.
- b) Both became larger: G_w = 2.56 / 2 = 1.28 and G_b = 1.00 / 2 = 0.50. Without P103, no contribution pulls the other way.
- c) Both became negative.
- d) G_w stayed 0.43 because we divide by the batch size.

<details><summary>Answer</summary>

b) P103 is the only damaged panel. Its negative contributions ask for higher scores. Without it, every panel asks for lower scores, and the mean is larger. A batch with no damaged panels teaches the model only to say 'accepted'.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does the weight receive g_z x f but the bias receives g_z? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

In z = w * f + b a small change of w changes the score by f times that change, but a small change of b changes the score by the same amount, so the chain rule multiplies g_z by f for the weight and by 1 for the bias.

- [ ] I used the formula z = w * f + b.
- [ ] I said that dz/dw = f and dz/db = 1.
- [ ] I said that the chain rule multiplies g_z by these factors.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
