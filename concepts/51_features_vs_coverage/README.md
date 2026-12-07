# Separate the effect of better features from better training coverage

Two things changed at the same time: the features (f only -> f, h, d) and the training set (3 original records -> 12 records). You run all four combinations with the same training settings and the same validation panels, and you write a function that lists which settings differ between two runs. An improvement can be credited to one change only when that change is the only difference.

Time: 8 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Run**: one training with fixed settings, then one check on the same six validation panels at the cutoff 0.50.
- **Feature set**: "f" = (f,) or "fhd" = (f, h, d).
- **Training set**: "original" = P101 to P103, or "expanded" = the 12 records with varied h and d.
- **Matched comparison**: two runs that differ in exactly one setting.

## 1. Predict (before you write code)
Before: mean only (f), 3 original training records: the gate fails. After: f, h, d with 12 training records: the gate passes. Which run passes the gate?

- `"features"`: f, h, d with the 3 original records already passes.
- `"coverage"`: f only with the 12 records already passes.
- `"both"`: Only f, h, d with the 12 records passes.

Write your answer into `starter.py`, for example `MY_PREDICTION = "features"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/51_features_vs_coverage
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One input tuple per record, for a feature set
Write `make_inputs(records, feature_set)`.
- Input: a list of `(readings, label)` pairs, for example `((2, 4), 0)`, and `feature_set`, `"f"` or `"fhd"`.
- Return a list with one tuple per record: `(f,)` for `"f"`, `(f, h, d)` for `"fhd"`, with f = (s1 + s2) / 2, h = |s1 - s2|, d = s1 - s2. Also one feature is a tuple: `(f,)`.
- Expected: `make_inputs([((4, 2), 1)], "fhd")` gives `[(3.0, 2, 2)]`; with `"f"`: `[(3.0,)]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Better features versus better coverage"). Write only Step 1.

Context: A logistic model is trained (zero start, full batch, learning rate 0.05, 4000 updates) and then checked on six validation panels at the cutoff 0.50 against the gate recall 100% AND FP <= 1. A run is described by its feature set ("f" or "fhd") and its training set ("original" or "expanded"). Step 1 turns records into model inputs for one feature set.

The file already has these lines (outside Step 1):
```python
TRAINING_SETS = {"original": [((1, 3), 0), ...], "expanded": [...]}  # (readings, label)
VALIDATION = [((2, 4), 0), ...]   # six panels P201 to P206: (readings, label)
LEARNING_RATE, UPDATES, CUTOFF = 0.05, 4000, 0.50

def train(X, Y, learning_rate, updates):
    """Zero start, full-batch updates. Return (weights, bias)."""

def probability_of(x, weights, bias):
    """Return p = 1 / (1 + exp(-(weights . x + bias)))."""

def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. REVIEW when p >= cutoff."""

def passes_gate(counts):
    """Return True when FN == 0 (recall 100%) and FP <= 1."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def make_inputs(records, feature_set):
    """Return one feature tuple per record: (f,) for "f", or (f, h, d) for "fhd"."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `make_inputs(records, feature_set)`.
- Input: a list of `(readings, label)` pairs, for example `((2, 4), 0)`, and `feature_set`, `"f"` or `"fhd"`.
- Return a list with one tuple per record: `(f,)` for `"f"`, `(f, h, d)` for `"fhd"`, with f = (s1 + s2) / 2, h = |s1 - s2|, d = s1 - s2. Also one feature is a tuple: `(f,)`.
- Expected: `make_inputs([((4, 2), 1)], "fhd")` gives `[(3.0, 2, 2)]`; with `"f"`: `[(3.0,)]`.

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

Unpack each record as `(s1, s2), label`.
</details>

<details><summary>Hint 2</summary>

`(f,)` with a comma is a tuple with one value. `(f)` is only a number.
</details>

### Step 2. One run: train, then check on validation
Write `run(feature_set, training)`.
- Train with the given `train(X, Y, LEARNING_RATE, UPDATES)` on `TRAINING_SETS[training]`, with X from `make_inputs(records, feature_set)` (Step 1) and Y = the labels.
- Score the `VALIDATION` records with the frozen weights: the same feature set, and `probability_of(x, weights, bias)`. Count with `confusion(probs, labels, CUTOFF)`.
- Return the dict `{"features": feature_set, "training": training, "learning_rate": LEARNING_RATE, "updates": UPDATES, "counts": counts, "pass": passes_gate(counts)}`.
- Expected: `run("fhd", "expanded")` has the counts TP 3, FN 0, FP 0, TN 3 and pass `True`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Better features versus better coverage"). Write only Step 2.

Context: A logistic model is trained (zero start, full batch, learning rate 0.05, 4000 updates) and then checked on six validation panels at the cutoff 0.50 against the gate recall 100% AND FP <= 1. A run is described by its feature set ("f" or "fhd") and its training set ("original" or "expanded"). Step 2 runs one combination of a feature set and a training set with the shared settings. It may use make_inputs from Step 1, which is already in the file.

The file already has these lines (outside Step 2):
```python
TRAINING_SETS = {"original": [((1, 3), 0), ...], "expanded": [...]}  # (readings, label)
VALIDATION = [((2, 4), 0), ...]   # six panels P201 to P206: (readings, label)
LEARNING_RATE, UPDATES, CUTOFF = 0.05, 4000, 0.50

def train(X, Y, learning_rate, updates):
    """Zero start, full-batch updates. Return (weights, bias)."""

def probability_of(x, weights, bias):
    """Return p = 1 / (1 + exp(-(weights . x + bias)))."""

def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. REVIEW when p >= cutoff."""

def passes_gate(counts):
    """Return True when FN == 0 (recall 100%) and FP <= 1."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def run(feature_set, training):
    """Train on TRAINING_SETS[training] with feature_set, score VALIDATION at CUTOFF.
    Return {"features": .., "training": .., "learning_rate": .., "updates": .., "counts": {..}, "pass": ..}."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `run(feature_set, training)`.
- Train with the given `train(X, Y, LEARNING_RATE, UPDATES)` on `TRAINING_SETS[training]`, with X from `make_inputs(records, feature_set)` (Step 1) and Y = the labels.
- Score the `VALIDATION` records with the frozen weights: the same feature set, and `probability_of(x, weights, bias)`. Count with `confusion(probs, labels, CUTOFF)`.
- Return the dict `{"features": feature_set, "training": training, "learning_rate": LEARNING_RATE, "updates": UPDATES, "counts": counts, "pass": passes_gate(counts)}`.
- Expected: `run("fhd", "expanded")` has the counts TP 3, FN 0, FP 0, TN 3 and pass `True`.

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

Use the parameter `training` as the key in TRAINING_SETS to choose the records.
</details>

<details><summary>Hint 2</summary>

The validation records are only scored. They never go into train().
</details>

### Step 3. Which settings differ between two runs?
Write `changed_settings(run_a, run_b)`.
- Inputs: two dicts like the ones from Step 2.
- Compare only the four settings `"features"`, `"training"`, `"learning_rate"` and `"updates"`. `"counts"` and `"pass"` are results, not settings.
- Return the sorted list of the settings whose values differ.
- Expected: run ("f", "original") vs run ("fhd", "expanded") gives `['features', 'training']`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Better features versus better coverage"). Write only Step 3.

Context: A logistic model is trained (zero start, full batch, learning rate 0.05, 4000 updates) and then checked on six validation panels at the cutoff 0.50 against the gate recall 100% AND FP <= 1. A run is described by its feature set ("f" or "fhd") and its training set ("original" or "expanded"). Step 3 tells if a comparison of two runs is matched (exactly one difference).

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def changed_settings(run_a, run_b):
    """Return the sorted list of the settings that differ: features, training, learning_rate, updates."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `changed_settings(run_a, run_b)`.
- Inputs: two dicts like the ones from Step 2.
- Compare only the four settings `"features"`, `"training"`, `"learning_rate"` and `"updates"`. `"counts"` and `"pass"` are results, not settings.
- Return the sorted list of the settings whose values differ.
- Expected: run ("f", "original") vs run ("fhd", "expanded") gives `['features', 'training']`.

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

Loop over the four setting names and keep a name when run_a[name] != run_b[name].
</details>

<details><summary>Hint 2</summary>

`sorted(...)` returns a sorted list.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Better features versus better coverage
Same settings in every run: rate 0.05, 4000 updates, cutoff 0.50, validation P201-P206
Inputs of P201 (accepted) and P205 (damaged): "f" [(3.0,), (3.0,)], "fhd" [(3.0, 2, -2), (3.0, 2, 2)]

Part 1. All four combinations
features  training   TP  FN  FP  TN  gate
f         original    1   2   0   3  FAIL
f         expanded    3   0   2   1  FAIL
fhd       original    2   1   2   1  FAIL
fhd       expanded    3   0   0   3  PASS

Part 2. Compare ('f', 'original') with ('fhd', 'expanded')
  settings that differ: ['features', 'training']
  Not matched: the change in the result cannot be credited to one setting alone.

Your prediction: (not written)
Result: the runs that pass: [('fhd', 'expanded')]
```
Read Part 1: three runs FAIL and one run PASSES. Part 2 compares the first run with the last run: two settings differ, features and training. So the improvement cannot be credited to the new features alone. Part 1 shows that neither change alone was enough here.

Your prediction and the result: Only the run with f, h, d AND the 12 records passes. f, h, d with the 3 original records fails (TP 2, FN 1, FP 2): those records show no variation in h and d. f only with 12 records fails (TP 3, FP 2): the four f = 3 panels still share one score.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that compares one setting of the two runs. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. This comparison finds every difference between two runs. Only when exactly one setting differs can the change of the result be credited to that setting.
   </details>

2. The team reports: "The new features h and d made the gate pass." What is wrong with this sentence?
   - a) Nothing. The new features were added, and the gate passes.
   - b) The training set also changed. Part 1 shows that the features alone (3 records) fail.
   - c) The validation panels changed.
   - d) The cutoff changed.

   <details><summary>Answer</summary>

   b) The before and after runs differ in two settings. The matched run (f, h, d with 3 records) fails, so the 12 training records with varied h and d are part of the improvement.
   </details>

3. Why do all four runs use the same learning rate, the same updates and the same validation panels?
   - a) To make the program faster.
   - b) So that each pair of runs that differs in one setting is a matched comparison.
   - c) Because the training set has 12 records.
   - d) Because a different learning rate is not allowed.

   <details><summary>Answer</summary>

   b) If the budget or the validation panels changed too, a difference in the result could come from them. Keep training groups, validation records and the comparison budget the same.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Look at Part 1 of its output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The validation panels are used for training.
   - b) Every run trains on the 12 expanded records, also the runs named "original". So the table says that f, h, d with the 3 original records passes, which is false.
   - c) The cutoff is ignored.
   - d) The features are computed in the wrong order.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 84: `records = TRAINING_SETS["expanded"]`. b) run() ignores its parameter `training`. The rows named "original" show the results of the expanded set, and the false conclusion is "the new features alone fix the gate". The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Make the comparison matched: in the given numbers, set `COMPARE = (("f", "expanded"), ("fhd", "expanded"))`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What does Part 2 say now?
- a) Nothing changed.
- b) Only 'features' differs, so on the 12 records the pass can be credited to the features f, h, d.
- c) Only 'training' differs.
- d) The runs in Part 1 changed.

<details><summary>Answer</summary>

b) Both runs use the 12 records now, so the only difference is the feature set. With the same training data, f, h, d passes and f alone fails. Part 1 does not change: the runs are the same.
</details>

Then put the old value back.

## 6. Explain it in your own words
When can you credit an improvement to the new features? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Only when the two runs differ in the features and in nothing else, with the same training records, the same training settings and the same validation panels; here the training set also changed, so the features alone cannot take the credit.

- [ ] I said that the two runs must differ in exactly one setting.
- [ ] I named what must stay the same: training records, training settings, validation panels.
- [ ] I said that here the training set also changed.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
