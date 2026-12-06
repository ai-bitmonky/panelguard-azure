# Two local slopes: how p changes the loss, and how the score changes p

A damaged panel (y = 1) has the damage probability p = 0.68 and the loss L = -ln(p). You write the two local slopes of the backward pass: dL/dp = -1/p and dp/dz = p(1 - p). Then you use a slope to predict a small change, and the program compares the prediction with the exact change.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Local slope (derivative)**: how much one value changes for a very small change of another value, at the current point.
- **dL/dp**: the local slope of the loss L = -ln(p) with respect to p. It is -1/p.
- **dp/dz**: the local slope of the sigmoid p = 1 / (1 + exp(-z)) with respect to the score z. It is p(1 - p).
- **Linear prediction**: for a small change dx, the change of the result is about slope * dx.

## 1. Predict (before you write code)
A damaged panel (y = 1) has p = 0.68 and the loss L = -ln(0.68) = 0.386. If p is increased slightly from 0.68, does the loss increase or decrease?

- `"increases"`: The loss increases.
- `"decreases"`: The loss decreases.
- `"stays"`: The loss stays the same.

Write your answer into `starter.py`, for example `MY_PREDICTION = "increases"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/25_local_slopes_loss_sigmoid
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. dL/dp: the slope of the loss -ln(p)
Write `loss_slope(p)`.
- Input: the damage probability `p` of a damaged panel (label 1). Its loss is `L = -ln(p)`.
- Return the derivative `dL/dp = -1 / p`, as a float. Do not round.
- Expected: p = 0.68 gives `-1.4706` (rounded here to 4 decimals). p = 0.5 gives `-2.0`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Two local slopes: dL/dp and dp/dz"). Write only Step 1.

Context: One damaged panel: the inspector label is y = 1, the model's damage probability is p = 0.68, and its loss is L = -ln(p). The probability comes from the score z with the sigmoid p = 1 / (1 + exp(-z)). We compute the local slopes dL/dp and dp/dz at this panel, as numbers. Step 1 computes how fast the loss changes when p changes.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def loss_slope(p):
    """Return dL/dp for the loss L = -ln(p) of a damaged panel: -1 / p."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `loss_slope(p)`.
- Input: the damage probability `p` of a damaged panel (label 1). Its loss is `L = -ln(p)`.
- Return the derivative `dL/dp = -1 / p`, as a float. Do not round.
- Expected: p = 0.68 gives `-1.4706` (rounded here to 4 decimals). p = 0.5 gives `-2.0`.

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

The derivative of ln(p) is 1/p. The loss has a minus sign in front of ln.
</details>

<details><summary>Hint 2</summary>

The result must be negative: a larger probability for the true label gives a smaller loss.
</details>

### Step 2. dp/dz: the slope of the sigmoid
Write `sigmoid_slope(p)`.
- Input: the probability `p` (already computed by the sigmoid). It is not the score z.
- Return the derivative of the sigmoid `dp/dz = p * (1 - p)`, as a float. Do not round.
- Expected: p = 0.68 gives `0.2176`. p = 0.5 gives `0.25`, the largest value.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Two local slopes: dL/dp and dp/dz"). Write only Step 2.

Context: One damaged panel: the inspector label is y = 1, the model's damage probability is p = 0.68, and its loss is L = -ln(p). The probability comes from the score z with the sigmoid p = 1 / (1 + exp(-z)). We compute the local slopes dL/dp and dp/dz at this panel, as numbers. Step 2 computes how fast p changes when the score z changes. The sigmoid has a short formula for this slope that uses p itself.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def sigmoid_slope(p):
    """Return dp/dz of the sigmoid, computed from the probability p: p * (1 - p)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `sigmoid_slope(p)`.
- Input: the probability `p` (already computed by the sigmoid). It is not the score z.
- Return the derivative of the sigmoid `dp/dz = p * (1 - p)`, as a float. Do not round.
- Expected: p = 0.68 gives `0.2176`. p = 0.5 gives `0.25`, the largest value.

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

Do not apply the sigmoid again: the input is already the probability.
</details>

<details><summary>Hint 2</summary>

0.68 * 0.32 = 0.2176.
</details>

### Step 3. Predict a small change with a slope
Write `approx_change(slope, dx)`.
- Inputs: a local `slope` and a small change `dx` of the input.
- Return the predicted change of the result: `slope * dx`.
- Expected: slope 0.2176 and dx 0.001 give `0.0002176`. slope -1.4706 and dx 0.001 give `-0.0014706`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Two local slopes: dL/dp and dp/dz"). Write only Step 3.

Context: One damaged panel: the inspector label is y = 1, the model's damage probability is p = 0.68, and its loss is L = -ln(p). The probability comes from the score z with the sigmoid p = 1 / (1 + exp(-z)). We compute the local slopes dL/dp and dp/dz at this panel, as numbers. Step 3 uses a local slope to predict the change of a result for a small change of its input.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def approx_change(slope, dx):
    """Return the predicted change of a result for a small change dx of its input: slope * dx."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `approx_change(slope, dx)`.
- Inputs: a local `slope` and a small change `dx` of the input.
- Return the predicted change of the result: `slope * dx`.
- Expected: slope 0.2176 and dx 0.001 give `0.0002176`. slope -1.4706 and dx 0.001 give `-0.0014706`.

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

Near the current point, the curve is almost a straight line with this slope.
</details>

<details><summary>Hint 2</summary>

One multiplication. Keep the sign of the slope.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Two local slopes for one damaged panel (y = 1)
p = 0.68   loss L = -ln(p) = 0.385662

Step 1  dL/dp = -1/p      = -1.4706
Step 2  dp/dz = p(1 - p)  = 0.2176

Step 3  small changes: predicted with the slope, and exact
  score rises by dz = 0.001:  dp about 0.2176 x 0.001 = 0.00021760   exact: 0.00021756
  p rises by dp = 0.001:      dL about -1.4706 x 0.001 = -0.00147059  exact: -0.00146951

Your prediction: (not written)
Result: when p rises a little from 0.68, the loss decreases (dL/dp = -1.4706).
```
Read Step 3. For each small change, the prediction with the slope and the exact change agree in the first three significant digits. This is what a local slope means: near the current point, the curve is almost a straight line.

Your prediction and the result: The loss decreases, because dL/dp = -1/0.68 = -1.4706 is negative. A larger probability for the true label (damaged) gives a smaller loss. An increase of p by 0.001 lowers the loss by about 0.0015.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that computes how the score changes the probability. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. dp/dz = p(1 - p) = 0.68 x 0.32 = 0.2176. It is positive for every p: raising the score always raises the damage probability.
   </details>

2. The score increases by a small amount dz. What is the approximate change of the probability?
   - a) dp is about 0.2176 + dz
   - b) dp is about 0.2176 x dz
   - c) dp is about dz / 0.2176
   - d) dp = dz

   <details><summary>Answer</summary>

   b) A local slope times a small change gives the change: dp is about (dp/dz) x dz = 0.2176 x dz. For dz = 0.001 this is 0.0002176. The exact change is 0.00021756.
   </details>

3. Why does sigmoid_slope take p as its input and not z?
   - a) Because z is not known.
   - b) Because the slope of the sigmoid can be written with p alone: p(1 - p). p is already computed in the forward pass, so no new exp is needed.
   - c) Because p and z are the same number.
   - d) Because the label decides it.

   <details><summary>Answer</summary>

   b) The forward pass already computed p. The sigmoid has the special property dp/dz = p(1 - p), so the backward pass reuses p. Applying the sigmoid to p again would be wrong.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the line of Step 2 with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) dL/dp gets the wrong sign.
   - b) dp/dz is computed at the wrong point: the sigmoid is applied to p, which is already a probability. It gives 0.2232 instead of 0.2176.
   - c) The small change dz is too large.
   - d) Nothing: s(1 - s) is the correct formula.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 31: `s = 1 / (1 + math.exp(-p))  # sigmoid`. b) s(1 - s) is the right formula when s is the sigmoid of the score. Here the input is the probability 0.68, so s = sigmoid(0.68) = 0.66 is a probability of a probability. The function must use p itself: 0.68 x 0.32 = 0.2176. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Make the model much less sure that the damaged panel is damaged: set `P = 0.10`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happened to dL/dp?
- a) It stayed -1.4706.
- b) It became -10.0: when the model gives the true label a small probability, the loss changes much faster.
- c) It became positive.
- d) It became 0.

<details><summary>Answer</summary>

b) dL/dp = -1/0.10 = -10. A confident wrong prediction sits on the steep part of the loss curve, so a small increase of p lowers the loss a lot. dp/dz = 0.10 x 0.90 = 0.09 is smaller than 0.2176.
</details>

Then put the old value back.

## 6. Explain it in your own words
What do the two local slopes dL/dp and dp/dz tell you for this panel? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

dL/dp = -1.4706 says that a small rise of p lowers the loss, and dp/dz = 0.2176 says that a small rise of the score raises p; each one is the change of one value per small change of the value before it.

- [ ] I gave the sign of each slope and what it means.
- [ ] I said that a slope is a change per small change of the input.
- [ ] I named which value changes which: z changes p, p changes the loss.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
