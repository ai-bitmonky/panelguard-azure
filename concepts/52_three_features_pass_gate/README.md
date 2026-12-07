# Three features pass the revised validation gate: choose the cutoff by a declared rule

The frozen three-feature model z = 1.724 f + 1.929 h + 0.802 d - 7.805 scores the six revised validation panels. You compute their probabilities with the full-precision saved weights, check three candidate cutoffs against the gate, and choose one cutoff by a rule that was declared before: pass the gate, fewest FP, then closest to 0.50. Then the procedure is frozen for the test.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Frozen model**: the saved weights and bias, used without any change.
- **Gate**: recall 100% (FN = 0) AND FP <= 1.
- **Selection rule (declared before)**: among the cutoffs that pass, take the fewest FP; on a tie, the cutoff closest to 0.50.
- **Frozen procedure**: the preprocessing, the weights and the cutoff. Only then is the test set opened.

## 1. Predict (before you write code)
The frozen three-feature model is checked at the cutoffs 0.20, 0.50 and 0.90. The declared rule: among the cutoffs that pass recall 100% AND FP <= 1, take the fewest FP, then the one closest to 0.50. Which cutoff does the rule select?

- `"0.20"`
- `"0.50"`
- `"0.90"`
- `"none"`: none: no cutoff passes

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.20"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/52_three_features_pass_gate
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Score the panels with the frozen three-feature model
Write `probabilities(panels, weights, bias)`.
- For each panel: `x = features(readings)` gives (f, h, d); `z = weights[0] * f + weights[1] * h + weights[2] * d + bias`; `p = 1 / (1 + exp(-z))`.
- Return the list of p, in the order of the panels. Do not round. Use the parameters, not WEIGHTS and BIAS from the top of the file.
- Expected with the saved weights: P201 `0.4060`, P202 `0.1814`, P203 `0.0126`, P204 `0.8668`, P205 `0.9442`, P206 `0.9993` (here rounded to 4 decimals).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Three features pass the gate"). Write only Step 1.

Context: A frozen three-feature model scores the six revised validation panels P201 to P206: x = (f, h, d) with f = (s1 + s2) / 2, h = |s1 - s2|, d = s1 - s2, z = weights . x + bias, p = 1 / (1 + exp(-z)). REVIEW when p >= cutoff. The gate: recall 100% AND FP <= 1. Step 1 scores the validation panels. The weights are frozen: they are not changed.

The file already has these lines (outside Step 1):
```python
import math

WEIGHTS = [1.7236319157828779, 1.9288761928182252, 0.8021089630922058]  # full precision
BIAS = -7.804804556746592

def features(readings):
    """Return (f, h, d) = ((s1 + s2) / 2, |s1 - s2|, s1 - s2)."""

def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. REVIEW when p >= cutoff."""

def passes_gate(counts):
    """Return True when FN == 0 (recall 100%) and FP <= 1."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def probabilities(panels, weights, bias):
    """Return p for each panel: x = features(readings), z = weights . x + bias, p = 1 / (1 + exp(-z))."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `probabilities(panels, weights, bias)`.
- For each panel: `x = features(readings)` gives (f, h, d); `z = weights[0] * f + weights[1] * h + weights[2] * d + bias`; `p = 1 / (1 + exp(-z))`.
- Return the list of p, in the order of the panels. Do not round. Use the parameters, not WEIGHTS and BIAS from the top of the file.
- Expected with the saved weights: P201 `0.4060`, P202 `0.1814`, P203 `0.0126`, P204 `0.8668`, P205 `0.9442`, P206 `0.9993` (here rounded to 4 decimals).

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

`math.exp` comes from `import math`, which the file already has.
</details>

<details><summary>Hint 2</summary>

The rounded coefficients 1.724, 1.929, 0.802, -7.805 give slightly different p values. Use the full-precision weights.
</details>

### Step 2. Check every candidate cutoff against the gate
Write `sweep(probs, labels, cutoffs)`.
- For each cutoff c, in order: `counts = confusion(probs, labels, c)` and `passes_gate(counts)`.
- Return a list with one dict per cutoff: `{"cutoff": c, "counts": counts, "pass": True or False}`.
- Expected: c = 0.20 gives TP 3, FN 0, FP 1, TN 2, PASS. c = 0.50 gives TP 3, FN 0, FP 0, TN 3, PASS. c = 0.90 gives TP 2, FN 1, FP 0, TN 3, FAIL.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Three features pass the gate"). Write only Step 2.

Context: A frozen three-feature model scores the six revised validation panels P201 to P206: x = (f, h, d) with f = (s1 + s2) / 2, h = |s1 - s2|, d = s1 - s2, z = weights . x + bias, p = 1 / (1 + exp(-z)). REVIEW when p >= cutoff. The gate: recall 100% AND FP <= 1. Step 2 checks each candidate cutoff with the given functions confusion and passes_gate.

The file already has these lines (outside Step 2):
```python
import math

WEIGHTS = [1.7236319157828779, 1.9288761928182252, 0.8021089630922058]  # full precision
BIAS = -7.804804556746592

def features(readings):
    """Return (f, h, d) = ((s1 + s2) / 2, |s1 - s2|, s1 - s2)."""

def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. REVIEW when p >= cutoff."""

def passes_gate(counts):
    """Return True when FN == 0 (recall 100%) and FP <= 1."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def sweep(probs, labels, cutoffs):
    """Return one row per cutoff, in order: {"cutoff": c, "counts": {..}, "pass": True or False}."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `sweep(probs, labels, cutoffs)`.
- For each cutoff c, in order: `counts = confusion(probs, labels, c)` and `passes_gate(counts)`.
- Return a list with one dict per cutoff: `{"cutoff": c, "counts": counts, "pass": True or False}`.
- Expected: c = 0.20 gives TP 3, FN 0, FP 1, TN 2, PASS. c = 0.50 gives TP 3, FN 0, FP 0, TN 3, PASS. c = 0.90 gives TP 2, FN 1, FP 0, TN 3, FAIL.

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

One loop over the cutoffs. Inside: call confusion, then build the dict.
</details>

<details><summary>Hint 2</summary>

Keep the order of the cutoffs.
</details>

### Step 3. Select the cutoff by the declared rule
Write `select_cutoff(rows)`.
- Input: the rows from Step 2.
- The rule, declared before the comparison: (1) keep only the rows that pass; (2) take the fewest FP; (3) on a tie, take the cutoff closest to 0.50.
- Return the cutoff value of the selected row. Return `None` when no row passes.
- Expected for the three cutoffs: `0.5`. For two passing rows with FP 0 at c = 0.30 and c = 0.45: `0.45`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Three features pass the gate"). Write only Step 3.

Context: A frozen three-feature model scores the six revised validation panels P201 to P206: x = (f, h, d) with f = (s1 + s2) / 2, h = |s1 - s2|, d = s1 - s2, z = weights . x + bias, p = 1 / (1 + exp(-z)). REVIEW when p >= cutoff. The gate: recall 100% AND FP <= 1. Step 3 applies a selection rule that was written down before the results were seen.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def select_cutoff(rows):
    """Among the rows that pass: fewest FP, then the cutoff closest to 0.50. Return that cutoff, or None."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `select_cutoff(rows)`.
- Input: the rows from Step 2.
- The rule, declared before the comparison: (1) keep only the rows that pass; (2) take the fewest FP; (3) on a tie, take the cutoff closest to 0.50.
- Return the cutoff value of the selected row. Return `None` when no row passes.
- Expected for the three cutoffs: `0.5`. For two passing rows with FP 0 at c = 0.30 and c = 0.45: `0.45`.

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

`min()` with a `key` function picks the row with the smallest key. Let the key give two values: the FP count first, then the distance to 0.50.
</details>

<details><summary>Hint 2</summary>

The distance to 0.50 is abs(cutoff - 0.50).
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Three features pass the gate
Frozen model: z = 1.724 f + 1.929 h + 0.802 d - 7.805 (scores use the full-precision weights)

Part 1. The validation panels
panel     f    h     d  y  p(damage)
P201   3.0  2.0  -2.0  0  0.4060
P202   3.0  1.0  -1.0  0  0.1814
P203   2.0  0.0  +0.0  0  0.0126
P204   3.0  4.0  -4.0  1  0.8668
P205   3.0  2.0  +2.0  1  0.9442
P206   4.0  3.0  +3.0  1  0.9993

Part 2. The candidate cutoffs (REVIEW when p >= c)
   c  TP  FN  FP  TN  result
0.20   3   0   1   2  PASS
0.50   3   0   0   3  PASS
0.90   2   1   0   3  FAIL

Part 3. Selected c = 0.50: recall = 3/3, FP = 0.
  Freeze: preprocessing (f, h, d), the weights and bias, and the cutoff. Then open the test.

Your prediction: (not written)
Result: the rule selects 0.50
```
Read Part 1: P201 (2, 4) gets 0.4060 and P204 (1, 5) gets 0.8668, although both have f = 3: their h differs (2 and 4). P201 and P205 (4, 2) differ in d (-2 and +2). Part 2: two cutoffs pass. Part 3: the rule selects 0.50 with recall 3/3 and FP 0. Only now is the procedure frozen and the test opened.

Your prediction and the result: The rule selects 0.50. Both 0.20 and 0.50 pass the gate, but 0.20 has FP 1 (P201, p = 0.4060) and 0.50 has FP 0. The cutoff 0.90 misses P204 (p = 0.8668).

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that applies the preference "fewest FP, then closest to 0.50". Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. This line is the declared rule. It was written before the results were seen, so the choice of the cutoff does not depend on which answer we would like.
   </details>

2. Why must the selection rule be declared before the cutoffs are compared?
   - a) Because Python needs it first.
   - b) So that the choice does not follow the results: otherwise we could pick the rule that gives the answer we want.
   - c) Because the test set needs it.
   - d) Because the rule changes the probabilities.

   <details><summary>Answer</summary>

   b) A rule chosen after the results can always be made to favour one cutoff. Declaring it first makes the selection a fixed procedure.
   </details>

3. Validation passes with c = 0.50. What happens next?
   - a) Release the model now.
   - b) Freeze the preprocessing, the weights and the cutoff, then open the untouched test once.
   - c) Try more cutoffs on the test set.
   - d) Retrain on the validation panels.

   <details><summary>Answer</summary>

   b) The validation panels were used to choose. Only a test set that played no part in the choices can show how the frozen procedure works on new panels.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error, but it selects a different cutoff. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) It selects a cutoff that fails the gate.
   - b) It takes the first passing cutoff, 0.20, with FP 1, and ignores the declared preference for fewer FP (0.50 has FP 0).
   - c) It returns None.
   - d) The counts in the table are wrong.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 78: `return passing[0]["cutoff"]`. b) The docstring declares: fewest FP, then closest to 0.50. The code takes the first passing row. With the cutoffs in this order it selects 0.20, which sends the accepted panel P201 to review. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Add one more candidate cutoff: in the given numbers, set `CUTOFFS = [0.20, 0.45, 0.50, 0.90]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. Which cutoff is selected now, and why?
- a) 0.45, because it is new.
- b) 0.50: 0.45 also passes with FP 0, so the tie rule decides, and 0.50 is closer to 0.50.
- c) 0.20, because it is first.
- d) none, because two cutoffs tie.

<details><summary>Answer</summary>

b) 0.45 is above P201 (0.4060), so it has FP 0 too. Two cutoffs tie on FP, and the declared tie rule keeps 0.50. Note: the candidate list is also a choice; declare it before the comparison.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is the cutoff chosen on validation and then frozen before the test? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The validation panels are used to make choices like the cutoff, so they are no longer an independent check; the frozen procedure (features, weights, cutoff) must then be judged once on a test set that played no part in any choice.

- [ ] I said that the cutoff is chosen with the validation panels by a declared rule.
- [ ] I said that features, weights and cutoff are frozen together.
- [ ] I said that the test must not take part in any choice.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
