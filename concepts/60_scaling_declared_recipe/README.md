# Scaling changes the numerical ruler, not the panel: divide by a declared reference

A scaled value is a measurement divided by a reference size in the same unit: 8 mm / 10 mm = 0.80, and 0.008 m / 0.010 m = 0.80. The saved model uses a declared recipe of divisors for its six features [5, 5, 5, 10, 5, 1]. You write the scaling, apply the recipe to one panel record, and list the values outside -1 to 1: scaling does not clip and keeps the sign.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Scaled value**: measurement / reference, both in the same unit. 0.80 means 80% of the reference.
- **Recipe**: the declared divisors of the features. f, h, d: 5 brightness units. L: 10 mm. A: 5 mm². T: 1.
- **Clip**: cut a value to a limit, for example to 1. Scaling here does NOT clip.
- **L, A, T**: crack length (mm), missing chip area (mm²) and texture score from the whole-surface cards.

## 1. Predict (before you write code)
A panel has the contrast h = 6 brightness units. The declared recipe divides h by 5. What is the scaled h?

- `"1.0"`
- `"1.2"`
- `"0.83"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "1.0"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/60_scaling_declared_recipe
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. A scaled value: measurement / reference
Write `scaled(value, reference)`.
- Return `value / reference`. The two must be in the same unit; the unit cancels.
- Do not clip the result to 0..1, and keep the sign.
- Expected: `scaled(8, 10)` and `scaled(0.008, 0.010)` both give `0.8`. `scaled(6, 5)` gives `1.2`. `scaled(-6, 5)` gives `-1.2`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Scaling with a declared recipe"). Write only Step 1.

Context: The saved model uses six features of a panel: f, h, d (brightness units), L (mm), A (mm^2) and T. Before the model uses them, each is divided by the divisor of a declared recipe: {"f": 5, "h": 5, "d": 5, "L": 10, "A": 5, "T": 1}. Scaling does not clip and keeps the sign. Step 1 divides one measurement by its reference size.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def scaled(value, reference):
    """Return value / reference. Both must be in the same unit. Do not clip; keep the sign."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `scaled(value, reference)`.
- Return `value / reference`. The two must be in the same unit; the unit cancels.
- Do not clip the result to 0..1, and keep the sign.
- Expected: `scaled(8, 10)` and `scaled(0.008, 0.010)` both give `0.8`. `scaled(6, 5)` gives `1.2`. `scaled(-6, 5)` gives `-1.2`.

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

One division.
</details>

<details><summary>Hint 2</summary>

Do not use min(), max() or abs(): 1.2 and -1.2 are valid scaled values.
</details>

### Step 2. Apply the declared recipe to a record
Write `scale_record(record, recipe)`.
- Inputs: a dict feature name -> value, and the recipe, a dict feature name -> divisor.
- Return a new dict with one entry for every name in the recipe: `scaled(record[name], recipe[name])`.
- Names in the record that are not in the recipe are left out.
- Expected for RECORD: f `0.8`, h `1.2`, d `-1.2`, L `0.8`, A `0.64`, T `0.8`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Scaling with a declared recipe"). Write only Step 2.

Context: The saved model uses six features of a panel: f, h, d (brightness units), L (mm), A (mm^2) and T. Before the model uses them, each is divided by the divisor of a declared recipe: {"f": 5, "h": 5, "d": 5, "L": 10, "A": 5, "T": 1}. Scaling does not clip and keeps the sign. Step 2 applies the declared divisors to every feature. It may use scaled from Step 1, which is already in the file.

The file already has these lines (outside Step 2):
```python
def scaled(value, reference):
    """Return value / reference. Both must be in the same unit. Do not clip; keep the sign."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def scale_record(record, recipe):
    """Return a new dict: for every feature name in the recipe, scaled(record[name], recipe[name])."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `scale_record(record, recipe)`.
- Inputs: a dict feature name -> value, and the recipe, a dict feature name -> divisor.
- Return a new dict with one entry for every name in the recipe: `scaled(record[name], recipe[name])`.
- Names in the record that are not in the recipe are left out.
- Expected for RECORD: f `0.8`, h `1.2`, d `-1.2`, L `0.8`, A `0.64`, T `0.8`.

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

Loop over `recipe.items()`: each item is (name, divisor).
</details>

<details><summary>Hint 2</summary>

A dict comprehension builds the new dict in one line.
</details>

### Step 3. Which scaled values lie outside -1 to 1?
Write `outside_unit_range(values)`.
- Input: a dict feature name -> scaled value.
- Return the sorted list of the names whose value is below -1 or above 1. Exactly 1 or -1 is inside.
- Expected for the scaled RECORD: `['d', 'h']`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Scaling with a declared recipe"). Write only Step 3.

Context: The saved model uses six features of a panel: f, h, d (brightness units), L (mm), A (mm^2) and T. Before the model uses them, each is divided by the divisor of a declared recipe: {"f": 5, "h": 5, "d": 5, "L": 10, "A": 5, "T": 1}. Scaling does not clip and keeps the sign. Step 3 shows that scaling without clipping can give values outside -1 to 1.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def outside_unit_range(values):
    """Return the sorted list of the names whose value is below -1 or above 1."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `outside_unit_range(values)`.
- Input: a dict feature name -> scaled value.
- Return the sorted list of the names whose value is below -1 or above 1. Exactly 1 or -1 is inside.
- Expected for the scaled RECORD: `['d', 'h']`.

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

abs(v) > 1 covers both sides.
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
Scaling with a declared recipe
Part 1. One physical length, two units
  8 mm / 10 mm       = 0.80
  0.008 m / 0.010 m  = 0.80
  0.008 m / 10 mm    = 0.0008   <- wrong: the two units differ
  0.80 means 80% of the chosen reference length. It is not the probability of damage.

Part 2. The declared recipe applied to one panel record
feature   value  divisor  scaled
f             4        5    0.80
h             6        5    1.20
d            -6        5   -1.20
L             8       10    0.80
A           3.2        5    0.64
T           0.8        1    0.80

Part 3. Scaled values outside -1 to 1: ['d', 'h']
  Scaling does not clip. Values can exceed 1, and signed differences stay negative.

Your prediction (scaled h): (not written)
Result: 1.2
```
Read Part 1: 8 mm / 10 mm and 0.008 m / 0.010 m both give 0.80, but 0.008 m / 10 mm gives 0.0008: the units must match. Part 2: the recipe gives f 0.80, h 1.20, d -1.20, L 0.80, A 0.64, T 0.80. Part 3: h and d lie outside -1 to 1. That is allowed.

Your prediction and the result: The scaled h is 6 / 5 = 1.2. Scaling does not clip: a value above the reference size gives a scaled value above 1. 1.0 would be a clipped value; 0.83 would divide by 6, a different recipe.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that turns a measurement into a scaled value. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. Dividing by a reference in the same unit removes the unit. The result says how large the measurement is compared with the reference: 0.80 = 80% of 10 mm.
   </details>

2. The scaled crack length is 0.80. What does 0.80 mean?
   - a) The probability of damage is 80%.
   - b) The crack is 80% of the chosen reference length (8 mm of 10 mm).
   - c) 80% of the panel is cracked.
   - d) The model is 80% sure.

   <details><summary>Answer</summary>

   b) A scaled value is a measurement on a new numerical ruler. The probability of damage comes only from the model's score.
   </details>

3. The largest L in the training records is 9 mm. May you change the L divisor from 10 to 9 for the saved model?
   - a) Yes. 9 is the better number.
   - b) No. The saved weights were fitted with the recipe [5, 5, 5, 10, 5, 1]. A new recipe needs a newly trained model.
   - c) Yes, if the test panels also have L up to 9 mm.
   - d) No, because 9 is not a round number.

   <details><summary>Answer</summary>

   b) The divisors are a declared choice, not a learned optimum. Keep units, scale and fitted coefficients together: changing one without the others changes every score.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Compare its Part 2 and Part 3 with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The units of the record.
   - b) Values are clipped to -1..1: h = 6 becomes 1.0 instead of 1.2, and d = -6 becomes -1.0. The model then gets different inputs from the ones it was trained with.
   - c) The sign of d is lost.
   - d) L is divided by the wrong divisor.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 27: `return min(max(ratio, -1.0), 1.0)`. b) The docstring says: do not clip. Clipping makes h = 5 and h = 6 look the same, and it changes the inputs that the fitted weights expect. Part 3 then reports no value outside -1 to 1. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Try another divisor for L: in the given numbers, change `"L": 10` in RECIPE to `"L": 9`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed, and what does it mean for the saved model?
- a) Nothing changed.
- b) The scaled L is 0.89 instead of 0.80. The saved weights expect the old recipe, so this recipe needs a newly trained model.
- c) All scaled values changed.
- d) L is now outside -1 to 1.

<details><summary>Answer</summary>

b) Only L changes. The physical crack is the same, but the number that the model receives is different. A recipe is part of the saved procedure; change it only together with a new training.
</details>

Then put the old value back.

## 6. Explain it in your own words
What does scaling change, and what does it not change? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Scaling changes the numbers that describe a measurement, by dividing them by a declared reference in the same unit, but it does not change the panel, it does not clip, and the fitted model must always get the same recipe it was trained with.

- [ ] I said that scaling divides by a reference in the same unit.
- [ ] I said that the panel (the physical measurement) does not change.
- [ ] I said that the saved model needs the same recipe it was trained with.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
