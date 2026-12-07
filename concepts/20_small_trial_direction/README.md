# A small trial shows a useful direction: change b a little, compare the mean loss, read the slope

The three training records stay fixed and w stays 0.50. You turn the bias from -1.25 to -1.24 and compare the mean loss before and after. The change of the loss divided by the change of b is the local slope. A positive slope says: the loss rises when b rises, so reduce b by a small step.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Mean BCE loss (L)**: the mean of -ln(q) over the three records. BCE means binary cross-entropy. L measures the model's error. It is not a derivative.
- **Trial**: change one parameter by a small step, compute L again, keep everything else fixed.
- **Δb**: the step of the bias, new b minus old b. ΔL: new L minus old L. The program prints them as db and dL.
- **Local slope**: ΔL / Δb. It estimates how fast L changes with b near the current b.
- **Estimate**: a finite trial is not the exact derivative. A smaller step gives a closer estimate.

## 1. Predict (before you write code)
With w = 0.50 fixed, the mean loss is 0.59624995 at b = -1.25 and 0.59852571 at b = -1.24. To lower the loss, should b go up or down?

- `"up"`: Up
- `"down"`: Down

Write your answer into `starter.py`, for example `MY_PREDICTION = "up"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/20_small_trial_direction
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The local slope: ΔL / Δb
Write `slope(loss_old, loss_new, step)`.
- Return `(loss_new - loss_old) / step`. Do not round.
- Expected: `slope(0.59624995, 0.59852571, 0.01)` returns `0.227576` (about).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A small trial on b"). Write only Step 1.

Context: A panel-inspection model z = w * f + b with three fixed training records f = [2, 3, 4], y = [0, 0, 1]. The file already has mean_loss(w, b): the mean BCE loss of the three records, at full precision. At w = 0.50, b = -1.25 it is 0.59624995. Step 1 turns two losses and the step between them into a slope.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def slope(loss_old, loss_new, step):
    """Return the local slope (loss_new - loss_old) / step."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `slope(loss_old, loss_new, step)`.
- Return `(loss_new - loss_old) / step`. Do not round.
- Expected: `slope(0.59624995, 0.59852571, 0.01)` returns `0.227576` (about).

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

First the change of the loss: new minus old. Then divide by the step.
</details>

<details><summary>Hint 2</summary>

The order matters: new minus old. Old minus new gives the opposite sign.
</details>

### Step 2. The trial: change only b
Write `trial_bias(w, b, step)`.
- Compute `loss_old = mean_loss(w, b)` and `loss_new = mean_loss(w, b + step)` with the given function. w and the records stay fixed.
- Return `slope(loss_old, loss_new, step)` from Step 1. Do not round the losses.
- Expected: `trial_bias(0.50, -1.25, 0.01)` returns `0.227576` (about).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A small trial on b"). Write only Step 2.

Context: A panel-inspection model z = w * f + b with three fixed training records f = [2, 3, 4], y = [0, 0, 1]. The file already has mean_loss(w, b): the mean BCE loss of the three records, at full precision. At w = 0.50, b = -1.25 it is 0.59624995. Step 2 is the small trial: only the bias changes.

The file already has these lines (outside Step 2):
```python
def mean_loss(w, b): ...  # given: mean BCE loss of the three records
def slope(loss_old, loss_new, step): ...  # Step 1
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def trial_bias(w, b, step):
    """Return the slope of the mean loss when only b changes by step."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `trial_bias(w, b, step)`.
- Compute `loss_old = mean_loss(w, b)` and `loss_new = mean_loss(w, b + step)` with the given function. w and the records stay fixed.
- Return `slope(loss_old, loss_new, step)` from Step 1. Do not round the losses.
- Expected: `trial_bias(0.50, -1.25, 0.01)` returns `0.227576` (about).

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

Only the second argument of mean_loss changes: `b + step`.
</details>

<details><summary>Hint 2</summary>

Use the full values of the losses. Rounded losses hide this small change.
</details>

### Step 3. The direction for b
Write `direction(slope_value)`.
- Return `"reduce b"` when the slope is above 0, `"increase b"` when it is below 0, and `"keep b"` when it is exactly 0.
- Expected: slope 0.227576 gives `"reduce b"`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A small trial on b"). Write only Step 3.

Context: A panel-inspection model z = w * f + b with three fixed training records f = [2, 3, 4], y = [0, 0, 1]. The file already has mean_loss(w, b): the mean BCE loss of the three records, at full precision. At w = 0.50, b = -1.25 it is 0.59624995. Step 3 turns the sign of the slope into a direction that lowers the loss.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def direction(slope_value):
    """Return "reduce b", "increase b" or "keep b" from the sign of the slope."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `direction(slope_value)`.
- Return `"reduce b"` when the slope is above 0, `"increase b"` when it is below 0, and `"keep b"` when it is exactly 0.
- Expected: slope 0.227576 gives `"reduce b"`.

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

A positive slope: L rises when b rises. To lower L, move b the other way.
</details>

<details><summary>Hint 2</summary>

Three cases: `> 0`, `< 0`, and the rest.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
A small trial on b
f = [2, 3, 4], y = [0, 0, 1], w = 0.50 (fixed)

b = -1.25:  L = 0.59624995
b = -1.24:  L = 0.59852571
db = 0.01   dL = 0.00227576
slope = dL / db = 0.227576
Your trial_bias: 0.227576
Direction: reduce b

Your prediction: (not written)
Result: the slope is positive, so reduce b.
```
Read the output. db = 0.01, dL = 0.00227576, slope = 0.227576. The slope is positive, so the direction is 'reduce b'. w and the three records did not change.

Your prediction and the result: Down. ΔL = 0.00227576 for Δb = 0.01, so the local slope is 0.227576 > 0: the loss rises as b increases. So reduce b by a small step.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that changes only b. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Only the bias moves. w and the records stay fixed, so the change of L belongs to b alone.
   </details>

2. Is L = 0.59624995 a derivative?
   - a) Yes, it is the slope of the loss.
   - b) No. L is the mean BCE loss, the model's error. The slope 0.2276 is the estimate of the derivative.
   - c) Yes, because it is small.
   - d) No, it is a probability.

   <details><summary>Answer</summary>

   b) L is a value of the loss. The slope compares two values of L. Do not mix the two.
   </details>

3. Your trial gives the slope 0.227576. Is this the exact derivative of L with respect to b?
   - a) Yes.
   - b) No. A finite trial is an estimate; a smaller step gets closer to the exact rate.
   - c) No, the exact derivative is 0.
   - d) Yes, because the step 0.01 is small.

   <details><summary>Answer</summary>

   b) The slope of a straight line between two points of a curve depends on the step. As the step shrinks, the estimate approaches the exact rate, about 0.226393.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The slope has the wrong value.
   - b) A positive slope gives 'increase b'. Moving b up makes the loss rise: the step goes the wrong way.
   - c) w is changed.
   - d) Nothing, because the slope is small.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 55: `return "increase b"`. b) A positive slope means: the loss rises as b increases. To lower the loss, b must go down. This version moves b in the direction that raises the loss. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Use a larger step: in the given numbers, set `STEP = 0.1`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The direction becomes 'increase b'.
- b) The slope estimate changes from 0.227576 to 0.238181. The direction stays 'reduce b'.
- c) The loss at b = -1.25 changes.
- d) Nothing.

<details><summary>Answer</summary>

b) A finite trial depends on its step: L is a curve, not a line. The sign, and so the direction, stays the same here. The loss at the old b does not change, because b = -1.25 is the same.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does a positive local slope suggest reducing b? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A positive slope means that the mean loss rises when b increases near b = -1.25, so a small decrease of b lowers the loss.

- [ ] I said that a positive slope means the loss rises as b rises.
- [ ] I said that we want a lower loss, so b moves the other way.
- [ ] I said that this holds near the current b, for a small step.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
