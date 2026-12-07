# Chain rule: multiply the two local slopes to get dL/dz

The score z changes p, and p changes the loss. The chain rule says: the slope of the loss with respect to z is the product of the two local slopes. You compute dL/dz = (dL/dp)(dp/dz) = -0.32 for the damaged panel with p = 0.68, and use it to predict the loss after a small score increase.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **dL/dp = -1/p and dp/dz = p(1 - p)**: the two local slopes. They are given in the file.
- **Chain rule**: when z changes p and p changes L, then dL/dz = (dL/dp) x (dp/dz).
- **dL/dz**: how much the loss changes for a very small change of the score z.
- **Baseline loss**: the loss before the change, L0 = -ln(0.68) = 0.385662.

## 1. Predict (before you write code)
The damaged panel has p = 0.68 and the loss 0.385662. Its score z rises by 0.001. What happens to the loss?

- `"up 0.0002"`: It goes up by about 0.0002, because p goes up by about 0.0002.
- `"down 0.0003"`: It goes down by about 0.0003.
- `"down 0.0015"`: It goes down by about 0.0015.
- `"no change"`: It does not change, because 0.001 is too small.

Write your answer into `starter.py`, for example `MY_PREDICTION = "up 0.0002"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/27_chain_rule_multiply
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. dL/dz: multiply the two local slopes
Write `chain_slope(p)`.
- Return `dL/dz = (dL/dp) * (dp/dz)`. Use the given functions `loss_slope(p)` and `sigmoid_slope(p)`.
- Do not round.
- Expected: p = 0.68 gives `-0.32` (-1.470588 x 0.2176). p = 0.5 gives `-0.5`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Chain rule: multiply the two slopes"). Write only Step 1.

Context: One damaged panel (label y = 1) with the damage probability p = 0.68 and the loss L = -ln(p). The file already has loss_slope(p) = dL/dp = -1/p and sigmoid_slope(p) = dp/dz = p(1 - p). We follow a small score increase dz = 0.001 through the chain: z changes p, and p changes the loss. Step 1 combines the two local slopes with the chain rule.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
def loss_slope(p):
    """Return dL/dp for the loss L = -ln(p) of a damaged panel: -1 / p."""
def sigmoid_slope(p):
    """Return dp/dz of the sigmoid, computed from the probability p: p * (1 - p)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def chain_slope(p):
    """Return dL/dz = (dL/dp) * (dp/dz) for the damaged panel with probability p."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `chain_slope(p)`.
- Return `dL/dz = (dL/dp) * (dp/dz)`. Use the given functions `loss_slope(p)` and `sigmoid_slope(p)`.
- Do not round.
- Expected: p = 0.68 gives `-0.32` (-1.470588 x 0.2176). p = 0.5 gives `-0.5`.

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

The chain rule multiplies the slopes along the path z -> p -> L.
</details>

<details><summary>Hint 2</summary>

The result is negative: a higher score lowers the loss of this damaged panel.
</details>

### Step 2. Predict the change of the loss
Write `predicted_loss_change(p, dz)`.
- Return the predicted change of the loss for a small score change `dz`: `(dL/dz) * dz`. Use your `chain_slope` from Step 1.
- Do not round.
- Expected: p = 0.68 and dz = 0.001 give `-0.00032`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Chain rule: multiply the two slopes"). Write only Step 2.

Context: One damaged panel (label y = 1) with the damage probability p = 0.68 and the loss L = -ln(p). The file already has loss_slope(p) = dL/dp = -1/p and sigmoid_slope(p) = dp/dz = p(1 - p). We follow a small score increase dz = 0.001 through the chain: z changes p, and p changes the loss. Step 2 uses dL/dz to predict how much the loss changes when the score rises by dz.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def loss_slope(p):
    """Return dL/dp for the loss L = -ln(p) of a damaged panel: -1 / p."""
def sigmoid_slope(p):
    """Return dp/dz of the sigmoid, computed from the probability p: p * (1 - p)."""
def chain_slope(p):
    """Return dL/dz = (dL/dp) * (dp/dz) for the damaged panel with probability p."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def predicted_loss_change(p, dz):
    """Return the predicted change of the loss for a small score change dz: (dL/dz) * dz."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `predicted_loss_change(p, dz)`.
- Return the predicted change of the loss for a small score change `dz`: `(dL/dz) * dz`. Use your `chain_slope` from Step 1.
- Do not round.
- Expected: p = 0.68 and dz = 0.001 give `-0.00032`.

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

Use the whole chain z -> p -> L, not only the last link.
</details>

<details><summary>Hint 2</summary>

-0.32 x 0.001 = -0.00032.
</details>

### Step 3. The predicted loss after the change
Write `loss_after(p, dz)`.
- Return the baseline loss `-ln(p)` plus the predicted change from Step 2. Use `math.log`.
- Do not round.
- Expected: p = 0.68 and dz = 0.001 give `0.385342` (0.385662 - 0.000320).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Chain rule: multiply the two slopes"). Write only Step 3.

Context: One damaged panel (label y = 1) with the damage probability p = 0.68 and the loss L = -ln(p). The file already has loss_slope(p) = dL/dp = -1/p and sigmoid_slope(p) = dp/dz = p(1 - p). We follow a small score increase dz = 0.001 through the chain: z changes p, and p changes the loss. Step 3 adds the predicted change to the baseline loss -ln(p).

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def predicted_loss_change(p, dz):
    """Return the predicted change of the loss for a small score change dz: (dL/dz) * dz."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def loss_after(p, dz):
    """Return the predicted loss after the score rises by dz: -ln(p) + predicted change."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `loss_after(p, dz)`.
- Return the baseline loss `-ln(p)` plus the predicted change from Step 2. Use `math.log`.
- Do not round.
- Expected: p = 0.68 and dz = 0.001 give `0.385342` (0.385662 - 0.000320).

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

The baseline loss of a damaged panel is -ln(p). It is positive.
</details>

<details><summary>Hint 2</summary>

The loss is always positive. A small change makes it a little smaller here, not negative.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Chain rule for one damaged panel (y = 1)
p = 0.68   baseline loss L0 = -ln(p) = 0.385662   score change dz = 0.001

dL/dp = -1/p     = -1.470588   (given)
dp/dz = p(1 - p) = 0.217600   (given)
Step 1  dL/dz = (dL/dp)(dp/dz) = -0.320000
Step 2  predicted loss change  = -0.3200 x 0.001 = -0.000320
Step 3  predicted loss after   = 0.385342   exact: 0.385343

p goes up by about 0.0002176. The loss goes down by about 0.000320.
Your prediction: (not written)
```
Read Steps 1 to 3. dL/dz = -0.32 is negative, so a higher score gives a lower loss for this damaged panel. The predicted loss 0.385342 and the exact loss 0.385343 differ only in the sixth decimal.

Your prediction and the result: The loss goes down by about 0.00032: dL/dz = -1.470588 x 0.2176 = -0.32, and -0.32 x 0.001 = -0.00032. The new loss is about 0.385342. 0.0015 would be the change for dp = 0.001, but p rises only by 0.0002.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where the chain rule combines the two local slopes. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. The chain rule multiplies the slopes along the path z -> p -> L: (-1.470588) x 0.2176 = -0.32.
   </details>

2. Why does a tiny score rise make the damage probability go up but the loss go down here?
   - a) Because dp/dz is positive (p goes up) and dL/dp is negative for a damaged panel (a higher p lowers the loss). The product dL/dz is negative.
   - b) Because the loss always goes down when the score goes up.
   - c) Because the label is 0.
   - d) Because the change is rounded.

   <details><summary>Answer</summary>

   a) The label is 1, so a higher damage probability is closer to the truth and the loss falls. For a panel with label 0, the same score rise would make the loss go up.
   </details>

3. With p = 0.68, dL/dz = -0.32. Which short formula gives the same number?
   - a) p - 1, because -1/p x p(1 - p) = -(1 - p)
   - b) p x (1 - p)
   - c) -ln(p)
   - d) 1/p

   <details><summary>Answer</summary>

   a) -1/p x p(1 - p) = -(1 - p) = p - 1 = 0.68 - 1 = -0.32. With the label y = 1 this is p - y. The next card shows that this short form holds for both labels.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare Step 2 and Step 3 with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) dL/dz gets the wrong sign.
   - b) It skips one link of the chain: it treats dz as a change of p. The predicted change is -0.00147 instead of -0.00032, almost 5 times too large.
   - c) The baseline loss is wrong.
   - d) Nothing: dL/dp and dL/dz are the same.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 42: `return loss_slope(p) * dz  # loss slope times the small change`. b) dz is a change of the score. It changes p by only 0.2176 x dz. Multiplying dz by dL/dp skips the sigmoid link. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Take a damaged panel that the model scores low: set `P = 0.20`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What is dL/dz now?
- a) -0.32, the same as before.
- b) -0.80, which is p - 1 = 0.20 - 1.
- c) -5.0, which is -1/p.
- d) 0.16, which is p(1 - p).

<details><summary>Answer</summary>

b) dL/dz = -1/0.20 x 0.20 x 0.80 = -0.80 = p - 1. The further the probability is from the true label 1, the larger the size of the score gradient. The predicted loss change is -0.0008.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why do we multiply dL/dp and dp/dz to get dL/dz? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A small change of z first changes p by (dp/dz) times that change, and that change of p then changes the loss by (dL/dp) times it, so the loss changes by the product of the two slopes times the change of z.

- [ ] I said that z changes p first, and p then changes the loss.
- [ ] I said that each link scales the small change by its slope.
- [ ] I said that the two scalings multiply.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
