# Score gradient of each panel: three local slopes give g_z = p - y

The loss uses q, the probability of the recorded label: q = p for label 1 and q = 1 - p for label 0. You multiply three local slopes along the path z -> p -> q -> L and get the score gradient g_z of each panel. For all three panels the product equals the short form p - y. Then you read the sign of g_z.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **q**: the probability that the model gives to the recorded label. q = p when y = 1, and q = 1 - p when y = 0.
- **dq/dp**: how q changes when p changes. It is 1 when y = 1 and -1 when y = 0.
- **dL/dq**: the slope of the loss L = -ln(q). It is -1/q.
- **Score gradient g_z**: dL/dz = (dp/dz)(dq/dp)(dL/dq). For the sigmoid with this loss it equals p - y.

## 1. Predict (before you write code)
P103 is damaged (y = 1) and the model gives it p = 0.68. Will its score gradient g_z be positive, negative or zero?

- `"positive"`: Positive
- `"negative"`: Negative
- `"zero"`: Zero

Write your answer into `starter.py`, for example `MY_PREDICTION = "positive"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/28_score_gradient_p_minus_y
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. dq/dp: the slope of the label selector
Write `q_slope(y)`.
- Input: the inspector label `y` (1 = damaged, 0 = accepted).
- For y = 1, q = p, so return `1`. For y = 0, q = 1 - p, so return `-1`.
- Expected: P101 and P102 (y = 0) give `-1`. P103 (y = 1) gives `1`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score gradient: g_z = p - y"). Write only Step 1.

Context: Three panels with worksheet probabilities: P101 p = 0.44, y = 0; P102 p = 0.56, y = 0; P103 p = 0.68, y = 1 (y is the inspector label, 1 = damaged). The loss is L = -ln(q), where q = p if y = 1, otherwise q = 1 - p. The slope of the sigmoid is dp/dz = p(1 - p). We follow the chain rule backward from the loss to the score z. Step 1 is the local slope of the label selector q.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def q_slope(y):
    """Return dq/dp: 1 when y = 1 (q = p), and -1 when y = 0 (q = 1 - p)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `q_slope(y)`.
- Input: the inspector label `y` (1 = damaged, 0 = accepted).
- For y = 1, q = p, so return `1`. For y = 0, q = 1 - p, so return `-1`.
- Expected: P101 and P102 (y = 0) give `-1`. P103 (y = 1) gives `1`.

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

When p rises by 0.01, how does 1 - p change?
</details>

<details><summary>Hint 2</summary>

Return the numbers 1 or -1, not the label itself.
</details>

### Step 2. g_z: multiply the three local slopes
Write `score_gradient(p, y)`.
- Compute `q = p` if y = 1, otherwise `q = 1 - p`.
- Multiply three local slopes: `dp/dz = p * (1 - p)`, `dq/dp = q_slope(y)` from Step 1, and `dL/dq = -1 / q`.
- Return the product, as a float. Do not round.
- Expected: P101 `0.44`, P102 `0.56`, P103 `-0.32`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score gradient: g_z = p - y"). Write only Step 2.

Context: Three panels with worksheet probabilities: P101 p = 0.44, y = 0; P102 p = 0.56, y = 0; P103 p = 0.68, y = 1 (y is the inspector label, 1 = damaged). The loss is L = -ln(q), where q = p if y = 1, otherwise q = 1 - p. The slope of the sigmoid is dp/dz = p(1 - p). We follow the chain rule backward from the loss to the score z. Step 2 follows the chain rule backward from the loss L = -ln(q) to the score z.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def q_slope(y):
    """Return dq/dp: 1 when y = 1 (q = p), and -1 when y = 0 (q = 1 - p)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def score_gradient(p, y):
    """Return g_z = (dp/dz) * (dq/dp) * (dL/dq), with q = p if y = 1, otherwise 1 - p."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `score_gradient(p, y)`.
- Compute `q = p` if y = 1, otherwise `q = 1 - p`.
- Multiply three local slopes: `dp/dz = p * (1 - p)`, `dq/dp = q_slope(y)` from Step 1, and `dL/dq = -1 / q`.
- Return the product, as a float. Do not round.
- Expected: P101 `0.44`, P102 `0.56`, P103 `-0.32`.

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

For P101: 0.44 x 0.56 = 0.2464, times -1, times -1/0.56. Two minus signs give a plus.
</details>

<details><summary>Hint 2</summary>

All three factors go into the product. Leaving out dq/dp flips the sign for a panel with y = 0.
</details>

### Step 3. Read the sign of g_z
Write `suggestion(g_z)`.
- Return the text `"LOWER"` when g_z is above 0: a lower score gives a lower loss for this panel.
- Return `"RAISE"` when g_z is below 0: a higher score gives a lower loss.
- Return `"KEEP"` when g_z is exactly 0.
- Expected: P101 `LOWER`, P102 `LOWER`, P103 `RAISE`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Score gradient: g_z = p - y"). Write only Step 3.

Context: Three panels with worksheet probabilities: P101 p = 0.44, y = 0; P102 p = 0.56, y = 0; P103 p = 0.68, y = 1 (y is the inspector label, 1 = damaged). The loss is L = -ln(q), where q = p if y = 1, otherwise q = 1 - p. The slope of the sigmoid is dp/dz = p(1 - p). We follow the chain rule backward from the loss to the score z. Step 3 turns the sign of a score gradient into the direction that lowers this panel's loss.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def suggestion(g_z):
    """Return "LOWER" when g_z > 0, "RAISE" when g_z < 0, and "KEEP" when g_z == 0."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `suggestion(g_z)`.
- Return the text `"LOWER"` when g_z is above 0: a lower score gives a lower loss for this panel.
- Return `"RAISE"` when g_z is below 0: a higher score gives a lower loss.
- Return `"KEEP"` when g_z is exactly 0.
- Expected: P101 `LOWER`, P102 `LOWER`, P103 `RAISE`.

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

Training moves against the gradient: a positive gradient means 'go down'.
</details>

<details><summary>Hint 2</summary>

Test g_z > 0 first, then g_z < 0. What is left is 0.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Score gradient of each panel, backward from the loss
panel     p  y      q  dp/dz  dq/dp    dL/dq     g_z   p - y  the score should
P101   0.44  0   0.56  0.2464     -1  -1.7857    0.44    0.44  LOWER
P102   0.56  0   0.44  0.2464     -1  -2.2727    0.56    0.56  LOWER
P103   0.68  1   0.68  0.2176      1  -1.4706   -0.32   -0.32  RAISE

The column g_z equals the column p - y for every panel.
Your prediction for P103: (not written)
Result for P103: g_z = -0.32
```
Read the table. The column g_z equals the column p - y in every row. The two accepted panels (y = 0) get positive gradients and LOWER. The damaged panel P103 gets -0.32 and RAISE.

Your prediction and the result: g_z of P103 is 0.68 - 1 = -0.32: negative. P103 is damaged, so a higher damage probability lowers its loss. A negative gradient means: raise the score. P101 and P102 (y = 0) have positive gradients: lower their scores.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where the three local slopes are multiplied. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. For P101: 0.2464 x (-1) x (-1/0.56) = 0.44. The two minus signs cancel, and p(1 - p)/(1 - p) leaves p. This is why g_z = p - 0 = 0.44.
   </details>

2. Why is the score gradient of P103 negative?
   - a) Because its feature f = 4 is the largest.
   - b) Because y = 1 and p = 0.68 is below 1: g_z = p - y = -0.32. A higher score raises p and lowers its loss.
   - c) Because its probability was rounded.
   - d) Because the loss is negative.

   <details><summary>Answer</summary>

   b) g_z = p - y is negative when p is below the label 1. Raising the score moves p toward 1 and lowers the loss of P103.
   </details>

3. The table uses the worksheet probabilities (0.44, 0.56, 0.68). What does the gradient formula differentiate?
   - a) The rounding to 2 decimals.
   - b) The smooth formula: sigmoid plus cross-entropy, evaluated at the displayed p. The rounding is not differentiated.
   - c) The label y.
   - d) Nothing: p - y is not a derivative.

   <details><summary>Answer</summary>

   b) The chain rule works on the smooth formulas. We only put the displayed numbers into them. Rounding is a display rule of the worksheet; it has no useful slope.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the columns g_z and p - y. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Only P103 gets a wrong gradient.
   - b) dq/dp is left out. For the accepted panels (y = 0) the sign flips: P101 gets -0.44 and RAISE, so training would push an accepted panel toward 'damaged'.
   - c) All gradients become 0.
   - d) Nothing: the product has the same value.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 39: `return dp_dz * dl_dq  # chain rule: dL/dz = dL/dq * dp/dz`. b) For y = 1, dq/dp = 1, so leaving it out changes nothing for P103. For y = 0, dq/dp = -1, so leaving it out flips the sign. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Suppose the inspector had recorded P102 as damaged: in PANELS, change P102 to `"y": 1`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed for P102?
- a) Nothing, because p is the same.
- b) g_z becomes 0.56 - 1 = -0.44, and the suggestion becomes RAISE.
- c) g_z becomes 1.56.
- d) Only q changed; g_z is still 0.56.

<details><summary>Answer</summary>

b) The label decides which probability the loss uses: now q = p = 0.56 and dq/dp = 1. The same p gives the opposite direction. The label enters training here, in the loss and its gradient.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does an accepted panel (y = 0) get a positive score gradient? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

For y = 0 the loss is -ln(1 - p), so a higher score raises p and lowers q = 1 - p, which raises the loss; the gradient g_z = p - 0 = p is therefore positive and training lowers the score.

- [ ] I said that the loss of an accepted panel uses q = 1 - p.
- [ ] I said that a higher score makes that loss larger.
- [ ] I said that the positive gradient means training lowers the score.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
