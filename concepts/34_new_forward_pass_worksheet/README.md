# A new forward pass after the update: the worksheet lane at w = 0.28, b = -1.37

After the update the model is w = 0.28, b = -1.37. The readings and the labels stay the same. You write the forward pass of the worksheet lane, which rounds every arithmetic operation to 2 decimals, half up: score, probability, loss. Then you compare the new mean loss with the old one.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Forward pass**: from the readings to the loss: f, z = w * f + b, p = 1 / (1 + exp(-z)), q, L = -ln(q).
- **Worksheet rule**: every arithmetic operation is rounded to 2 decimals, half up (round_half_up is given).
- **Model state**: the current values of w and b. Here w = 0.28 and b = -1.37 after one update.
- **q**: the probability of the recorded label. q = p when y = 1, and q = 1 - p when y = 0.

## 1. Predict (before you write code)
Before the update (w = 0.50, b = -1.25) the mean loss was 0.60. After one update the model is w = 0.28, b = -1.37. Is the new mean loss lower, the same, or higher?

- `"lower"`: Lower
- `"the same"`: The same
- `"higher"`: Higher

Write your answer into `starter.py`, for example `MY_PREDICTION = "lower"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/34_new_forward_pass_worksheet
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Worksheet score: two operations, two roundings
Write `ws_score(w, b, f)`.
- Operation 1: `weighted = round_half_up(w * f)`.
- Operation 2: return `round_half_up(weighted + b)`.
- Use the parameters, not `W` and `B` from the top of the file.
- Expected with w = 0.28, b = -1.37: P101 (f = 2) `-0.81`, P102 (f = 3) `-0.53`, P103 (f = 4) `-0.25`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A new forward pass after the update"). Write only Step 1.

Context: Three training panels: P101 readings (1, 3), f = 2, y = 0; P102 (2, 4), f = 3, y = 0; P103 (3, 5), f = 4, y = 1. After one update the model state is w = 0.28, b = -1.37. The worksheet lane rounds every arithmetic operation to 2 decimals, half up, with the given function round_half_up(x). Step 1 computes the score z of one panel in the worksheet lane.

The file already has these lines (outside Step 1). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def ws_score(w, b, f):
    """Worksheet score: weighted feature = round(w * f), then z = round(weighted feature + b)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `ws_score(w, b, f)`.
- Operation 1: `weighted = round_half_up(w * f)`.
- Operation 2: return `round_half_up(weighted + b)`.
- Use the parameters, not `W` and `B` from the top of the file.
- Expected with w = 0.28, b = -1.37: P101 (f = 2) `-0.81`, P102 (f = 3) `-0.53`, P103 (f = 4) `-0.25`.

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

0.28 x 2 = 0.56; 0.56 + (-1.37) = -0.81.
</details>

<details><summary>Hint 2</summary>

Round after each of the two operations.
</details>

### Step 2. Worksheet probability: three operations, three roundings
Write `ws_probability(z)`.
- Operation 1: `e = round_half_up(math.exp(-z))`.
- Operation 2: `d = round_half_up(1 + e)`.
- Operation 3: return `round_half_up(1 / d)`.
- Expected: z = -0.81 gives `0.31` (e = 2.25, d = 3.25). z = -0.53 gives `0.37`. z = -0.25 gives `0.44`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A new forward pass after the update"). Write only Step 2.

Context: Three training panels: P101 readings (1, 3), f = 2, y = 0; P102 (2, 4), f = 3, y = 0; P103 (3, 5), f = 4, y = 1. After one update the model state is w = 0.28, b = -1.37. The worksheet lane rounds every arithmetic operation to 2 decimals, half up, with the given function round_half_up(x). Step 2 computes the sigmoid p = 1 / (1 + exp(-z)) in the worksheet lane.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def ws_probability(z):
    """Worksheet sigmoid: e = round(exp(-z)), d = round(1 + e), p = round(1 / d)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `ws_probability(z)`.
- Operation 1: `e = round_half_up(math.exp(-z))`.
- Operation 2: `d = round_half_up(1 + e)`.
- Operation 3: return `round_half_up(1 / d)`.
- Expected: z = -0.81 gives `0.31` (e = 2.25, d = 3.25). z = -0.53 gives `0.37`. z = -0.25 gives `0.44`.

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

Note the minus sign: exp(-z). For z = -0.81 this is exp(0.81) = 2.2479.
</details>

<details><summary>Hint 2</summary>

A negative score must give p below 0.5.
</details>

### Step 3. Worksheet loss of one panel
Write `ws_loss(p, y)`.
- `q = p` if y = 1, otherwise `q = round_half_up(1 - p)`.
- Return `round_half_up(-math.log(q))`.
- Expected: P101 (p 0.31, y 0) `0.37`. P102 (p 0.37, y 0) `0.46`. P103 (p 0.44, y 1) `0.82`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A new forward pass after the update"). Write only Step 3.

Context: Three training panels: P101 readings (1, 3), f = 2, y = 0; P102 (2, 4), f = 3, y = 0; P103 (3, 5), f = 4, y = 1. After one update the model state is w = 0.28, b = -1.37. The worksheet lane rounds every arithmetic operation to 2 decimals, half up, with the given function round_half_up(x). Step 3 computes the cross-entropy loss of one panel in the worksheet lane.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def round_half_up(x):
    """Return x rounded to 2 decimals; a midpoint goes away from zero (0.215 -> 0.22, -0.085 -> -0.09)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def ws_loss(p, y):
    """Worksheet loss: q = p if y == 1, else round(1 - p); return round(-ln(q))."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `ws_loss(p, y)`.
- `q = p` if y = 1, otherwise `q = round_half_up(1 - p)`.
- Return `round_half_up(-math.log(q))`.
- Expected: P101 (p 0.31, y 0) `0.37`. P102 (p 0.37, y 0) `0.46`. P103 (p 0.44, y 1) `0.82`.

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

The label decides which probability the loss uses.
</details>

<details><summary>Hint 2</summary>

-ln(0.69) = 0.3711 -> 0.37.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
A new forward pass after the update (worksheet lane)
model state: w = 0.28, b = -1.37   readings and labels are unchanged

panel  readings  y    f  w x f      z  exp(-z)      p     q   loss
P101   (1, 3)    0    2   0.56  -0.81     2.25   0.31  0.69   0.37
P102   (2, 4)    0    3   0.84  -0.53     1.70   0.37  0.63   0.46
P103   (3, 5)    1    4   1.12  -0.25     1.28   0.44  0.44   0.82

sum of losses = 1.65   mean = 1.65 / 3 = 0.55
mean loss before the update = 0.60

Your prediction: (not written)
Result: the mean loss went from 0.60 to 0.55.
```
Read the table: p = 0.31, 0.37, 0.44 and the losses 0.37, 0.46, 0.82. The sum is 1.65 and the mean is 1.65 / 3 = 0.55. The update lowered the mean loss from 0.60 to 0.55.

Your prediction and the result: The mean loss is 0.55, lower than 0.60. But not every panel improved: the loss of the damaged panel P103 rose from 0.39 to 0.82, because the update lowered all three scores.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that computes exp(-z). Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. For P101, z = -0.81, so exp(-z) = exp(0.81) = 2.2479 -> 2.25. Then p = 1 / 3.25 = 0.3077 -> 0.31.
   </details>

2. Before the update the losses were 0.58, 0.82 and 0.39. Which panel's loss went up?
   - a) P101
   - b) P102
   - c) P103: 0.39 -> 0.82. The update lowered w and b, so every score fell, also the score of the damaged panel.
   - d) None

   <details><summary>Answer</summary>

   c) One update lowers the mean loss, not every single loss. The two accepted panels gained more than P103 lost.
   </details>

3. What changed between the old forward pass and this one?
   - a) The readings.
   - b) The labels.
   - c) Only the model state: w and b.
   - d) The panels in the batch.

   <details><summary>Answer</summary>

   c) Sensor readings and labels stay fixed. Training changes only the parameters, and then computes everything after them again.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare the columns p and loss with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Only the rounding changes.
   - b) The sign inside exp is lost: a negative score gives p above 0.5. P101 gets p = 0.69 instead of 0.31, and the losses are wrong.
   - c) The labels are swapped.
   - d) The bias is not used.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 43: `e = round_half_up(math.exp(z))  # exponential term`. b) The sigmoid is 1 / (1 + exp(-z)). With exp(z) the function returns 1 - p. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Run the same forward pass for the old model: set `W, B = 0.50, -1.25`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What does the old model give?
- a) The same table.
- b) p = 0.44, 0.56, 0.68, losses 0.58, 0.82, 0.39, and the mean loss 0.60. The update lowered the mean loss by 0.05.
- c) A mean loss of 0.55.
- d) An error, because the old model is not allowed.

<details><summary>Answer</summary>

b) The same code with the old state gives the old worksheet numbers. Only w and b differ between the two passes. The comparison shows the effect of one update.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must we run a new forward pass after every update? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The scores, probabilities and losses depend on w and b, so after an update the old values describe the old model, and only a new forward pass shows how the new model does on the same panels.

- [ ] I said that z, p and the loss depend on w and b.
- [ ] I said that the old values belong to the old model.
- [ ] I said that the readings and labels stay the same.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
