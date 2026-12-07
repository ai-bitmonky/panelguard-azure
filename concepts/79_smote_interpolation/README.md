# SMOTE makes a synthetic feature vector, not a newly inspected panel

SMOTE makes a new minority training vector between a damaged record A and a nearby damaged neighbour B: x_new = A + t (B - A). With A = (0.20, 0.40), B = (0.60, 0.80) and t = 0.25 the result is (0.30, 0.50). You write the interpolation, a synthetic record that keeps its sources, and a version that respects the feature rule h = |d|.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **SMOTE**: Synthetic Minority Over-sampling Technique. It makes new minority vectors between nearby minority records.
- **Interpolation fraction t**: where the new point lies between A (t = 0) and B (t = 1).
- **Synthetic record**: a made feature vector with an assigned minority label. It is not an inspected panel.
- **Feature rule**: a fixed relation between features. Here h = |d|, because h = |s1 - s2| and d = s1 - s2.

## 1. Predict (before you write code)
A = (0.20, 0.40) and B = (0.60, 0.80) are two damaged training records (scaled length, texture). SMOTE makes S with t = 0.25. What is S?

- `"(0.30, 0.50)"`
- `"(0.40, 0.60)"`
- `"(0.10, 0.10)"`
- `"(0.50, 0.70)"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "(0.30, 0.50)"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/79_smote_interpolation
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Interpolate: a + t (b - a)
Write `interpolate(a, b, t)`.
- `a` and `b` are lists of numbers of the same length. `t` is a number from 0 to 1.
- Return a new list: `a[i] + t * (b[i] - a[i])` for each position i.
- t = 0 gives a, t = 1 gives b, t = 0.25 gives the point a quarter of the way from a to b.
- Raise `ValueError` when t is outside 0 ... 1 or when the lengths differ.
- Do not round. Expected: A = [0.20, 0.40], B = [0.60, 0.80], t = 0.25 gives `[0.30, 0.50]` (with tiny float digits).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("SMOTE interpolation"). Write only Step 1.

Context: SMOTE (Synthetic Minority Over-sampling Technique) makes synthetic training vectors for the rare damaged class of a metal-panel inspection model: x_new = A + t * (B - A), where A and B are two damaged training records and 0 <= t <= 1. Step 1 is the core of SMOTE: a point on the segment between two feature vectors.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def interpolate(a, b, t):
    """Return the list a + t * (b - a), element by element. 0 <= t <= 1 and equal lengths, else ValueError."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `interpolate(a, b, t)`.
- `a` and `b` are lists of numbers of the same length. `t` is a number from 0 to 1.
- Return a new list: `a[i] + t * (b[i] - a[i])` for each position i.
- t = 0 gives a, t = 1 gives b, t = 0.25 gives the point a quarter of the way from a to b.
- Raise `ValueError` when t is outside 0 ... 1 or when the lengths differ.
- Do not round. Expected: A = [0.20, 0.40], B = [0.60, 0.80], t = 0.25 gives `[0.30, 0.50]` (with tiny float digits).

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

`zip(a, b)` gives the pairs (a[i], b[i]).
</details>

<details><summary>Hint 2</summary>

Check t and the lengths first, then one list comprehension.
</details>

### Step 2. A synthetic record, marked as synthetic
Write `synthetic_record(rec_a, rec_b, t)`.
- Both records are dicts with `id`, `x` (a list) and `label`. Both must have label 1 (minority, damaged); else raise `ValueError`.
- Return a new dict with exactly these keys (do not change the two input records):
  `"id"`: `"SYN-" + rec_a id + "-" + rec_b id`, for example `"SYN-A-B"`;
  `"x"`: `interpolate(rec_a["x"], rec_b["x"], t)` (Step 1);
  `"label"`: `1`; `"synthetic"`: `True`; `"sources"`: `[rec_a id, rec_b id]`.
- Expected for A, B and t = 0.25: x = `[0.30, 0.50]`, id `"SYN-A-B"`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("SMOTE interpolation"). Write only Step 2.

Context: SMOTE (Synthetic Minority Over-sampling Technique) makes synthetic training vectors for the rare damaged class of a metal-panel inspection model: x_new = A + t * (B - A), where A and B are two damaged training records and 0 <= t <= 1. Step 2 builds a synthetic minority record. It keeps its sources, so it is never mistaken for an inspected panel.

The file already has these lines (outside Step 2):
```python
def interpolate(a, b, t): ...  # Step 1: a + t * (b - a), element by element
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def synthetic_record(rec_a, rec_b, t):
    """Return a new synthetic minority record between two minority records (ValueError otherwise)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `synthetic_record(rec_a, rec_b, t)`.
- Both records are dicts with `id`, `x` (a list) and `label`. Both must have label 1 (minority, damaged); else raise `ValueError`.
- Return a new dict with exactly these keys (do not change the two input records):
  `"id"`: `"SYN-" + rec_a id + "-" + rec_b id`, for example `"SYN-A-B"`;
  `"x"`: `interpolate(rec_a["x"], rec_b["x"], t)` (Step 1);
  `"label"`: `1`; `"synthetic"`: `True`; `"sources"`: `[rec_a id, rec_b id]`.
- Expected for A, B and t = 0.25: x = `[0.30, 0.50]`, id `"SYN-A-B"`.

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

Check the two labels first.
</details>

<details><summary>Hint 2</summary>

Build the dict in one return statement. Use an f-string for the id.
</details>

### Step 3. Respect the feature rules: interpolate readings, then derive
Write `smote_from_readings(rec_a, rec_b, t)`.
- Each record has `readings`, a list `[s1, s2]` of raw spot readings.
- Interpolate the readings with `interpolate` (Step 1). Then return `three_features(s1, s2)` (given): `[f, h, d]` with h = |s1 - s2| and d = s1 - s2.
- Do not interpolate f, h and d directly: that can break the rule h = |d|.
- Expected for P204 (1, 5), P205 (4, 2), t = 0.25: readings (1.75, 4.25), so `[3.0, 2.5, -2.5]`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("SMOTE interpolation"). Write only Step 3.

Context: SMOTE (Synthetic Minority Over-sampling Technique) makes synthetic training vectors for the rare damaged class of a metal-panel inspection model: x_new = A + t * (B - A), where A and B are two damaged training records and 0 <= t <= 1. Step 3 makes a synthetic record from raw readings, so that the derived features stay consistent (h = |d|).

The file already has these lines (outside Step 3):
```python
def three_features(s1, s2): ...  # given: returns [(s1 + s2) / 2, abs(s1 - s2), s1 - s2]
def interpolate(a, b, t): ...  # Step 1
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def smote_from_readings(rec_a, rec_b, t):
    """Interpolate the raw readings, then compute [f, h, d] from them, so that h = |d| still holds."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `smote_from_readings(rec_a, rec_b, t)`.
- Each record has `readings`, a list `[s1, s2]` of raw spot readings.
- Interpolate the readings with `interpolate` (Step 1). Then return `three_features(s1, s2)` (given): `[f, h, d]` with h = |s1 - s2| and d = s1 - s2.
- Do not interpolate f, h and d directly: that can break the rule h = |d|.
- Expected for P204 (1, 5), P205 (4, 2), t = 0.25: readings (1.75, 4.25), so `[3.0, 2.5, -2.5]`.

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

First interpolate the two readings lists with Step 1. The result is the new pair (s1, s2).
</details>

<details><summary>Hint 2</summary>

Then compute the features from the new readings with the given three_features.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Part 1. A = [0.20, 0.40], B = [0.60, 0.80], t = 0.25
  B - A = [0.40, 0.40]   x_new = A + t (B - A) = [0.30, 0.50]
  SYN-A-B: x = [0.30, 0.50]  label = 1  synthetic = True  sources = ['A', 'B']

Part 2. Two damaged panels: P204 readings [1.0, 5.0], P205 readings [4.0, 2.0]
  features [f, h, d]: P204 [3.00, 4.00, -4.00]   P205 [3.00, 2.00, 2.00]
  interpolate readings, then derive: [3.00, 2.50, -2.50]   h = |d|? yes
  interpolate f, h, d directly    : [3.00, 3.50, -2.50]   h = |d|? NO

Your prediction: (not written)
Result: S = (0.30, 0.50)
```
Part 1 shows S = [0.30, 0.50] with label 1, synthetic = True and its sources A and B. Part 2 shows the feature rule: interpolating the readings gives [3.00, 2.50, -2.50] with h = |d|; interpolating f, h, d directly gives [3.00, 3.50, -2.50], and h = |d| is broken.

Your prediction and the result: B - A = (0.40, 0.40), and 0.25 x (0.40, 0.40) = (0.10, 0.10). S = A + (0.10, 0.10) = (0.30, 0.50), a quarter of the way from A to B. (0.10, 0.10) is only the step; (0.50, 0.70) is three quarters of the way.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that marks the record as synthetic. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The mark and the sources keep the record traceable. A count of independent defects must never include synthetic records.
   </details>

2. Does the assigned defect label prove that the synthetic point is a real defect?
   - a) Yes, it was made from two defects.
   - b) No. The method assumes that the local interpolation is useful. No panel was inspected.
   - c) Yes, if t = 0.25.
   - d) No, synthetic points have no label.

   <details><summary>Answer</summary>

   b) An interpolated vector may not describe a physically possible defect. SMOTE fills gaps between nearby minority training vectors; it does not observe anything new.
   </details>

3. Where must the neighbours A and B come from?
   - a) From any split, the more the better.
   - b) From the training split only, after any scaling was fitted there.
   - c) From the test split, to make it balanced.
   - d) From validation.

   <details><summary>Answer</summary>

   b) A neighbour from validation or test would copy information from held-out panels into training. That is leakage.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The synthetic record loses its sources.
   - b) It interpolates f, h, d directly, so h = 3.5 but |d| = 2.5: the feature rule h = |d| is broken.
   - c) t is outside 0 ... 1.
   - d) The label becomes 0.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 64: `return interpolate(three_features(*rec_a["readings"]), three_features(*rec_b["readings"]), t)`. b) h is a non-linear function of the readings (an absolute value). Interpolating h and d separately gives a vector that no pair of readings can produce. Interpolate the measured values, then derive the features. Part 2 of the output shows 'h = |d|? NO' twice. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Move S closer to B: set `T = 0.75`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing.
- b) S becomes [0.50, 0.70]. Part 2 becomes [3.00, 0.50, 0.50] from the readings, and the direct interpolation [3.00, 2.50, 0.50] still breaks h = |d|.
- c) The label of S changes.
- d) S moves towards A.

<details><summary>Answer</summary>

b) t = 0.75 is three quarters of the way to B. The readings become (3.25, 2.75): f = 3, h = 0.5, d = 0.5. Direct interpolation of h gives 2.5, which is again not |d|. The label stays 1, and the record is still synthetic.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is a SMOTE record not a newly inspected panel? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A SMOTE record is a feature vector computed between two existing minority training records with an assigned label, so it adds no new observation, may not describe a physically possible defect, and must stay marked as synthetic.

- [ ] I said that it is computed from two existing training records.
- [ ] I said that its label is assigned, not inspected.
- [ ] I said that it must stay marked and never count as an independent defect.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
