# The starting weight and bias are declared values: w = 0 still gets a gradient

The record of P101 is fixed: f = 2, y = 0. The weight w and the bias b are not measured: they are starting values that we declare, and training changes them. You compute the gradient of w and compare two declared starts. With w = 0 the gradient is 1.00, so training can begin.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Fixed record**: the panel's measured feature f and its recorded label y. Training does not change them.
- **Parameter**: a value that training changes. Here: the weight w and the bias b.
- **Declared starting state**: the values of w and b before training. We choose them and write them down.
- **Gradient of w (g_w)**: how much the loss of this record changes when w changes a little. For this model g_w = (p - y) * f. In this card the formula is given.
- **Setting**: a value that we choose, for example the learning rate or the cutoff. A setting is not a measured feature of the panel.

## 1. Predict (before you write code)
A second declared start sets w = 0 and b = 0. The record of P101 stays f = 2, y = 0. Does w = 0 mean that training cannot begin?

- `"yes"`: Yes. With w = 0 the gradient of w is 0.
- `"no"`: No. The gradient of w is not 0.

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/06_declared_start
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The gradient of w: g_w = (p - y) * f
Write `weight_gradient(p, y, f)`.
- Inputs: the probability `p`, the label `y` (0 or 1) and the feature `f`.
- Return `g_w = (p - y) * f`, as a float. Do not round it.
- Expected: `weight_gradient(0.50, 0, 2.0)` returns `1.0`. `weight_gradient(0.30, 1, 4.0)` returns `-2.8`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Declared starting state"). Write only Step 1.

Context: One logistic unit for panel inspection. A fixed training record has the feature f and the label y (0 = accepted, 1 = damaged). The score is z = w * f + b and the probability is p = 1 / (1 + exp(-z)). The weight w and the bias b are declared starting values. The gradient of w for one record is g_w = (p - y) * f. Step 1 computes the gradient of the weight for one record.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def weight_gradient(p, y, f):
    """Return the gradient of w for one record: g_w = (p - y) * f."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `weight_gradient(p, y, f)`.
- Inputs: the probability `p`, the label `y` (0 or 1) and the feature `f`.
- Return `g_w = (p - y) * f`, as a float. Do not round it.
- Expected: `weight_gradient(0.50, 0, 2.0)` returns `1.0`. `weight_gradient(0.30, 1, 4.0)` returns `-2.8`.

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

First the difference between the probability and the label, then multiply by the feature.
</details>

<details><summary>Hint 2</summary>

The difference needs brackets. Without them, Python first multiplies y by f and then subtracts.
</details>

### Step 2. One declared start: z, p and g_w for the fixed record
Write `start_report(record, w, b)`.
- `record`: a dict with the keys `"panel"`, `"f"` and `"y"`. Do not change it.
- Compute `z = score(f, w, b)` and `p = probability(z)` with the given functions, and `g_w = weight_gradient(p, y, f)` with Step 1. f and y come from the record.
- Return a dict with exactly five keys: `"w"`, `"b"`, `"z"`, `"p"`, `"g_w"`. Do not round.
- Expected for P101 with w = 0.50, b = -1.25: z `-0.25`, p `0.4378`, g_w `0.8756` (here rounded to 4 decimals). With w = 0, b = 0: z `0.0`, p `0.5`, g_w `1.0`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Declared starting state"). Write only Step 2.

Context: One logistic unit for panel inspection. A fixed training record has the feature f and the label y (0 = accepted, 1 = damaged). The score is z = w * f + b and the probability is p = 1 / (1 + exp(-z)). The weight w and the bias b are declared starting values. The gradient of w for one record is g_w = (p - y) * f. Step 2 computes the numbers of one declared starting state for the fixed record.

The file already has these lines (outside Step 2):
```python
import math
def score(f, w, b): ...        # given: returns z = w * f + b
def probability(z): ...        # given: returns p = 1 / (1 + exp(-z))
def weight_gradient(p, y, f): ...  # Step 1: returns (p - y) * f
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def start_report(record, w, b):
    """Return {"w", "b", "z", "p", "g_w"} for one declared start and the fixed record."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `start_report(record, w, b)`.
- `record`: a dict with the keys `"panel"`, `"f"` and `"y"`. Do not change it.
- Compute `z = score(f, w, b)` and `p = probability(z)` with the given functions, and `g_w = weight_gradient(p, y, f)` with Step 1. f and y come from the record.
- Return a dict with exactly five keys: `"w"`, `"b"`, `"z"`, `"p"`, `"g_w"`. Do not round.
- Expected for P101 with w = 0.50, b = -1.25: z `-0.25`, p `0.4378`, g_w `0.8756` (here rounded to 4 decimals). With w = 0, b = 0: z `0.0`, p `0.5`, g_w `1.0`.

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

Read f and y from the record: `record["f"]`, `record["y"]`. w and b are the parameters.
</details>

<details><summary>Hint 2</summary>

The gradient uses the feature f of the record. Check the order of the arguments: `weight_gradient(p, y, f)`.
</details>

### Step 3. Compare declared starts on the same record
Write `compare_starts(record, starts)`.
- `starts`: a list of `(w, b)` pairs, for example `[(0.50, -1.25), (0.0, 0.0)]`.
- Return a list with one `start_report(record, w, b)` for each pair, in the order of `starts`.
- Each start uses the same fixed record. Do not change w or b between the starts.
- Expected with the given starts: two reports. The second one has g_w `1.0`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Declared starting state"). Write only Step 3.

Context: One logistic unit for panel inspection. A fixed training record has the feature f and the label y (0 = accepted, 1 = damaged). The score is z = w * f + b and the probability is p = 1 / (1 + exp(-z)). The weight w and the bias b are declared starting values. The gradient of w for one record is g_w = (p - y) * f. Step 3 compares several declared starting states with the same record and the same rule.

The file already has these lines (outside Step 3):
```python
def start_report(record, w, b): ...  # Step 2: returns {"w", "b", "z", "p", "g_w"}
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def compare_starts(record, starts):
    """Return one start_report for each (w, b) pair in starts, in the same order."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `compare_starts(record, starts)`.
- `starts`: a list of `(w, b)` pairs, for example `[(0.50, -1.25), (0.0, 0.0)]`.
- Return a list with one `start_report(record, w, b)` for each pair, in the order of `starts`.
- Each start uses the same fixed record. Do not change w or b between the starts.
- Expected with the given starts: two reports. The second one has g_w `1.0`.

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

One loop over `starts`. Each item is a pair: unpack it into w and b in the loop header.
</details>

<details><summary>Hint 2</summary>

Each item of the list is the dict that start_report returns for one (w, b) pair. Do not change the record.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Declared starting state
Fixed record P101: f = 2.0, y = 0

Part 1. The gradient formula with the numbers of the worked example
g_w = (p - y) * f = (0.50 - 0) * 2.0 = 1.00

Part 2. Two declared starts, the same fixed record
start     w      b      z      p     g_w
A       0.50  -1.25  -0.25  0.438   0.88
B       0.00   0.00   0.00  0.500   1.00

Your prediction: (not written)
Result: at w = 0 the gradient of w is 1.00, so training can begin: the answer is no.
```
Read Part 1 and Part 2 of the output. Part 1 is the formula with the numbers: g_w = (0.50 - 0) * 2.0 = 1.00. Part 2 has the same record for both starts. Only w and b differ, and so z, p and g_w differ.

Your prediction and the result: No. With w = 0 and b = 0: z = 0, p = 0.50 and g_w = (0.50 - 0) * 2 = 1.00. The gradient uses the feature f, not the weight w. So training can change w. Caution: this single logistic unit does not show that all weights of a network with hidden units may start at zero.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that computes the gradient of w. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. g_w = (p - y) * f. The factor is the feature f. The weight w is not in the formula, so w = 0 does not make the gradient 0.
   </details>

2. Where do the values w = 0.50 and b = -1.25 come from?
   - a) They are measured on the panel.
   - b) They are declared starting values. Training changes them.
   - c) They are chosen with the labels of the final test.
   - d) The inspector records them.

   <details><summary>Answer</summary>

   b) Measurements are recorded. Parameters are adjustable starting values. Declare the start, and compare alternatives with the same training data and rule. Never choose them from the labels of the final test.
   </details>

3. Your compare_starts ran two starts on the same record. What stayed the same in both reports?
   - a) z
   - b) p
   - c) f and y of the record
   - d) g_w

   <details><summary>Answer</summary>

   c) The record is fixed: f = 2 and y = 0 are measured and recorded. Only the declared values w and b change, and with them z, p and g_w.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) z is computed with the wrong bias.
   - b) The gradient uses w instead of the feature f. With w = 0 it shows g_w = 0, and training seems unable to begin.
   - c) The label y is changed.
   - d) p is no longer between 0 and 1.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 46: `g_w = weight_gradient(p, record["y"], w)`. b) weight_gradient(p, y, f) needs the feature f as its third argument. With w it gives (0.50 - 0) * 0 = 0 for the second start. This is the wrong idea that w = 0 blocks training. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Suppose the inspector had found a defect on P101: in the given numbers, set `"y": 1` in `RECORD`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs of Part 2. What changed?
- a) z and p of both starts.
- b) Only g_w: it becomes negative (-1.00 at w = 0). z and p stay the same, because they do not use the label.
- c) Nothing, because the gradient does not use y.
- d) Only the first start changes.

<details><summary>Answer</summary>

b) z and p come from f, w and b only. The label enters only the gradient: (0.50 - 1) * 2 = -1.00. A negative gradient means that a larger w lowers the loss of this record.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can training begin from w = 0 in this single logistic unit? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The gradient g_w = (p - y) * f uses the feature f and not the weight w, so at w = 0 it is (0.50 - 0) * 2 = 1.00 for P101, and training can change w.

- [ ] I gave the formula or said that the gradient uses f, not w.
- [ ] I gave the number: g_w = 1.00 for P101 at w = 0.
- [ ] I said that this is about one logistic unit, not about networks with hidden units.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
