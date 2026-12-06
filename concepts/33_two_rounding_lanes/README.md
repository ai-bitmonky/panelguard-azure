# Two rounding lanes: the same update gives w = 0.286667 or w = 0.28

The update rule is new = old - learning rate x gradient. You compute it in two lanes. The exact lane keeps every number unrounded. The worksheet lane rounds every operation to 2 decimals, half up. The two lanes give different model states, and each lane must be carried on with its own numbers.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Update rule**: w_new = w - alpha x G_w and b_new = b - alpha x G_b. alpha is the learning rate.
- **Exact lane**: no rounding inside the calculation. Only the display is rounded.
- **Worksheet lane**: every arithmetic operation is rounded to 2 decimals, half up.
- **Half up**: a midpoint goes away from zero. 0.215 becomes 0.22, and -0.085 becomes -0.09.

## 1. Predict (before you write code)
The exact lane gives w_new = 0.50 - 0.50 x 0.426667 = 0.286667. The worksheet lane rounds every operation to 2 decimals, half up. Which w_new does the worksheet lane give?

- `"0.29"`
- `"0.28"`
- `"0.286667"`
- `"0.30"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.29"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/33_two_rounding_lanes
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Round half up to 2 decimals
Write `round_half_up(x)`.
- Return `x` rounded to 2 decimals, as a float. A midpoint goes away from zero: `0.215` gives `0.22`, `0.115` gives `0.12`, `-0.085` gives `-0.09`, `2.675` gives `2.68`.
- Use the `decimal` part of the standard library: `Decimal(str(x))`, then `.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. The file already imports `Decimal` and `ROUND_HALF_UP`.
- Do not use the built-in `round()`: `round(0.215, 2)` gives `0.21`, because 0.215 is stored as 0.21499999...

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Two rounding lanes for one update"). Write only Step 1.

Context: One full-batch update of a model with w = 0.50, b = -1.25 and the learning rate alpha = 0.50. The gradients are G_w = 1.28 / 3 and G_b = 0.68 / 3 (sums of the panel contributions divided by 3 panels). The update rule is new = old - alpha * G. We compute it in two lanes: exact, and the worksheet lane that rounds every operation to 2 decimals, half up. Step 1 is the rounding rule of the worksheet lane.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `round_half_up(x)`.
- Return `x` rounded to 2 decimals, as a float. A midpoint goes away from zero: `0.215` gives `0.22`, `0.115` gives `0.12`, `-0.085` gives `-0.09`, `2.675` gives `2.68`.
- Use the `decimal` part of the standard library: `Decimal(str(x))`, then `.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)`. The file already imports `Decimal` and `ROUND_HALF_UP`.
- Do not use the built-in `round()`: `round(0.215, 2)` gives `0.21`, because 0.215 is stored as 0.21499999...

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

`str(0.215)` is the text '0.215'. A Decimal made from this text is exactly 0.215.
</details>

<details><summary>Hint 2</summary>

`Decimal(0.215)` (without str) keeps the binary error 0.21499999... and rounds down.
</details>

### Step 2. Exact lane: one update step
Write `exact_update(old, grad, alpha)`.
- Return `old - alpha * grad`, as a float. Do not round.
- Expected: w: `exact_update(0.50, 1.28 / 3, 0.50)` gives `0.286667`. b: `exact_update(-1.25, 0.68 / 3, 0.50)` gives `-1.363333`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Two rounding lanes for one update"). Write only Step 2.

Context: One full-batch update of a model with w = 0.50, b = -1.25 and the learning rate alpha = 0.50. The gradients are G_w = 1.28 / 3 and G_b = 0.68 / 3 (sums of the panel contributions divided by 3 panels). The update rule is new = old - alpha * G. We compute it in two lanes: exact, and the worksheet lane that rounds every operation to 2 decimals, half up. Step 2 is the update rule in the exact lane.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def exact_update(old, grad, alpha):
    """Return old - alpha * grad, not rounded (the exact lane)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `exact_update(old, grad, alpha)`.
- Return `old - alpha * grad`, as a float. Do not round.
- Expected: w: `exact_update(0.50, 1.28 / 3, 0.50)` gives `0.286667`. b: `exact_update(-1.25, 0.68 / 3, 0.50)` gives `-1.363333`.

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

The step goes against the gradient: subtract.
</details>

<details><summary>Hint 2</summary>

0.50 x 0.426667 = 0.213333, and 0.50 - 0.213333 = 0.286667.
</details>

### Step 3. Worksheet lane: round every operation
Write `worksheet_update(old, grad, alpha)`.
- Operation 1: `g = round_half_up(grad)`.
- Operation 2: `step = round_half_up(alpha * g)`.
- Operation 3: return `round_half_up(old - step)`.
- Use `round_half_up` from Step 1.
- Expected: w: `worksheet_update(0.50, 1.28 / 3, 0.50)` gives `0.28` (G 0.43, step 0.215 -> 0.22). b: `worksheet_update(-1.25, 0.68 / 3, 0.50)` gives `-1.37` (G 0.23, step 0.115 -> 0.12).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Two rounding lanes for one update"). Write only Step 3.

Context: One full-batch update of a model with w = 0.50, b = -1.25 and the learning rate alpha = 0.50. The gradients are G_w = 1.28 / 3 and G_b = 0.68 / 3 (sums of the panel contributions divided by 3 panels). The update rule is new = old - alpha * G. We compute it in two lanes: exact, and the worksheet lane that rounds every operation to 2 decimals, half up. Step 3 is the same update in the worksheet lane, which rounds after every operation.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def worksheet_update(old, grad, alpha):
    """Worksheet lane: round grad, then round alpha * grad, then round old - step. Return the new value."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `worksheet_update(old, grad, alpha)`.
- Operation 1: `g = round_half_up(grad)`.
- Operation 2: `step = round_half_up(alpha * g)`.
- Operation 3: return `round_half_up(old - step)`.
- Use `round_half_up` from Step 1.
- Expected: w: `worksheet_update(0.50, 1.28 / 3, 0.50)` gives `0.28` (G 0.43, step 0.215 -> 0.22). b: `worksheet_update(-1.25, 0.68 / 3, 0.50)` gives `-1.37` (G 0.23, step 0.115 -> 0.12).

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

Three operations, three roundings. Round the gradient first.
</details>

<details><summary>Hint 2</summary>

If you round only at the end, you get 0.29, not 0.28.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Two rounding lanes for one update
w = 0.50   b = -1.25   alpha = 0.50   G_w = 1.28/3 = 0.426667   G_b = 0.68/3 = 0.226667

Step 1  half up: 0.215 -> 0.22   0.115 -> 0.12   -0.085 -> -0.09

Exact lane (no rounding inside)
  w_new = 0.50 - 0.50 x 0.426667 = 0.286667
  b_new = -1.25 - 0.50 x 0.226667 = -1.363333

Worksheet lane (every operation rounded to 2 decimals, half up)
  G = 0.43   step = 0.50 x 0.43 = 0.215 -> 0.22   w_new = 0.50 - 0.22 = 0.28
  G = 0.23   step = 0.50 x 0.23 = 0.115 -> 0.12   b_new = -1.25 - 0.12 = -1.37

The exact w_new 0.286667 rounds to 0.29. The worksheet lane gives 0.28.
Your prediction for the worksheet w: (not written)
Result: exact state w = 0.286667, b = -1.363333; worksheet state w = 0.28, b = -1.37.
```
Read the two lanes. Exact: w = 0.286667, b = -1.363333. Worksheet: w = 0.28, b = -1.37. Both are correct results of their own rule. The next forward pass of the worksheet continues with w = 0.28 and b = -1.37.

Your prediction and the result: The worksheet lane gives 0.28. It rounds G_w to 0.43 first. The step 0.50 x 0.43 = 0.215 rounds half up to 0.22, and 0.50 - 0.22 = 0.28. The exact value 0.286667 would round to 0.29: the difference arose earlier, when G_w was rounded.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code where the worksheet lane rounds the step. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. 0.50 x 0.43 = 0.215 is a midpoint. Half up gives 0.22. This rounding moves the worksheet w to 0.28.
   </details>

2. 0.286667 rounds to 0.29 at two decimals. Why does the worksheet lane give 0.28?
   - a) Because the worksheet rounds down.
   - b) Because the worksheet rounded earlier operations: G_w = 0.43 and the step 0.215 -> 0.22. The lanes separated before the last operation.
   - c) Because the exact lane is wrong.
   - d) Because alpha was rounded.

   <details><summary>Answer</summary>

   b) Rounding at each operation changes the inputs of the next operation. Rounding the final exact value is a different rule and gives 0.29.
   </details>

3. Your worksheet state is w = 0.28, b = -1.37. Which numbers go into the next step?
   - a) The exact gradients with the worksheet state.
   - b) A new forward pass and new gradients computed in the worksheet lane, from w = 0.28 and b = -1.37.
   - c) The old gradients 0.43 and 0.23 again.
   - d) The exact state 0.286667 and -1.363333 with worksheet rounding.

   <details><summary>Answer</summary>

   b) Choose one lane and carry it on. Never combine one lane's gradient with the other lane's saved state.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the line of Step 1 and the worksheet lane with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Nothing: round() rounds half up.
   - b) The midpoint 0.215 becomes 0.21, because the float 0.215 is stored as 0.21499999... The worksheet w becomes 0.29 instead of 0.28.
   - c) The exact lane changes.
   - d) Negative numbers cannot be rounded.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 26: `return round(x, 2)  # round to 2 decimals`. b) The built-in round() works on the binary float value, and 0.215 is a little below the midpoint in binary. The worksheet rule is half up on the decimal number. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Use a smaller learning rate: set `ALPHA = 0.10`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What are the new states?
- a) The same as before.
- b) Exact: w = 0.457333, b = -1.272667. Worksheet: w = 0.46, b = -1.27. The steps are 5 times smaller.
- c) Worksheet: w = 0.28, b = -1.37.
- d) The gradients changed.

<details><summary>Answer</summary>

b) The gradients do not depend on alpha. The steps 0.10 x 0.43 = 0.043 -> 0.04 and 0.10 x 0.23 = 0.023 -> 0.02 are smaller, so the model moves less. Here both lanes round to the same 2-decimal state.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must you carry one rounding lane consistently through all steps? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Each lane gives its own model state (0.286667 or 0.28), and the next forward pass and gradients depend on that state, so mixing a gradient from one lane with the state of the other lane gives numbers that belong to neither calculation.

- [ ] I said that the two lanes give different states.
- [ ] I said that the next step depends on the state.
- [ ] I said what goes wrong when lanes are mixed.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
