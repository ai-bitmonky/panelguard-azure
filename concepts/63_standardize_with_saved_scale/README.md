# Standardize a new value with the saved training mean and spread

Standardizing a feature means: subtract the training mean, then divide by the training spread. The mean (1.2625 mm) and the spread (2.395536 mm) come from the 32 training lengths and are saved. You write the standardization, apply it to new records with the saved values, and compare it with the other recipe, fixed division by 10 mm.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Training mean**: the mean of a feature over the training records. Here 1.2625 mm.
- **Spread**: the standard deviation of the feature over the training records. Here 2.395536 mm.
- **Standardized value**: (value - mean) / spread. It says how many spreads the value is above the mean.
- **Recipe**: the declared rule that turns a raw feature into a model input, for example L / 10 or (L - mean) / spread.
- **Constant-feature rule**: when a column has spread 0, the standardized value is 0.0. The program never divides by 0.

## 1. Predict (before you write code)
A new panel has a crack line of length L = 8 mm. The saved training mean is 1.2625 mm and the saved spread is 2.395536 mm. What is its standardized length?

- `"0.80"`
- `"2.81"`
- `"3.34"`
- `"6.74"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.80"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/63_standardize_with_saved_scale
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Standardize one value with the saved mean and spread
Write `standardize(value, mean, spread)`.
- Return `(value - mean) / spread`, as a float. Do not round it.
- Use the parameters `mean` and `spread`, not `SAVED_MEAN` and `SAVED_SPREAD` from the top of the file. The checks call the function with other numbers.
- Constant-feature rule: when `spread` is 0, return `0.0`. Never divide by 0. (A spread of 0 means that the column had the same value in every training record.)
- Expected with mean 1.2625 and spread 2.395536: L = 8 gives `2.812523` (about 2.81); L = mean gives `0.0`; L = mean + spread gives `1.0`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Standardize with the saved scale"). Write only Step 1.

Context: A saved model gets its line-length input from a declared recipe. The recipe used here is standardization: subtract the training mean, divide by the training spread. The mean and spread were calculated once from 32 training records and saved (SAVED_MEAN = 1.2625, SAVED_SPREAD = 2.395536). Step 1 standardizes one value: it says how many training spreads the value is above or below the training mean.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def standardize(value, mean, spread):
    """Return (value - mean) / spread. A spread of 0 gives 0.0 (constant-feature rule)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `standardize(value, mean, spread)`.
- Return `(value - mean) / spread`, as a float. Do not round it.
- Use the parameters `mean` and `spread`, not `SAVED_MEAN` and `SAVED_SPREAD` from the top of the file. The checks call the function with other numbers.
- Constant-feature rule: when `spread` is 0, return `0.0`. Never divide by 0. (A spread of 0 means that the column had the same value in every training record.)
- Expected with mean 1.2625 and spread 2.395536: L = 8 gives `2.812523` (about 2.81); L = mean gives `0.0`; L = mean + spread gives `1.0`.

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

Subtract first, then divide: the difference `value - mean` needs its own brackets.
</details>

<details><summary>Hint 2</summary>

Test `spread == 0` before the division and return 0.0 there.
</details>

### Step 2. Standardize a batch: the saved values, never new ones
Write `standardize_batch(values, mean, spread)`.
- Input: a list of values, and the saved `mean` and `spread`.
- Return a new list with `standardize(value, mean, spread)` for each value, in the same order. Use your function from Step 1.
- Do not calculate a mean or a spread from `values`. The batch must never change the ruler: the same value gives the same result in every batch, also in a batch of one value.
- Do not change the input list.
- Expected for the new records R601, R602, R605, R606 (L = 0.4, 0.8, 0.3, 8.0): about `-0.36`, `-0.19`, `-0.40`, `2.81`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Standardize with the saved scale"). Write only Step 2.

Context: A saved model gets its line-length input from a declared recipe. The recipe used here is standardization: subtract the training mean, divide by the training spread. The mean and spread were calculated once from 32 training records and saved (SAVED_MEAN = 1.2625, SAVED_SPREAD = 2.395536). Step 2 standardizes a whole batch of new records with the mean and spread saved from training.

The file already has these lines (outside Step 2):
```python
def standardize(value, mean, spread): ...  # Step 1: (value - mean) / spread, 0.0 when spread is 0
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def standardize_batch(values, mean, spread):
    """Return a new list: each value standardized with the given saved mean and spread."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `standardize_batch(values, mean, spread)`.
- Input: a list of values, and the saved `mean` and `spread`.
- Return a new list with `standardize(value, mean, spread)` for each value, in the same order. Use your function from Step 1.
- Do not calculate a mean or a spread from `values`. The batch must never change the ruler: the same value gives the same result in every batch, also in a batch of one value.
- Do not change the input list.
- Expected for the new records R601, R602, R605, R606 (L = 0.4, 0.8, 0.3, 8.0): about `-0.36`, `-0.19`, `-0.40`, `2.81`.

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

One list comprehension is enough: one call of `standardize` per value.
</details>

<details><summary>Hint 2</summary>

The only mean and spread in this function are the parameters. Nothing is calculated from the batch.
</details>

### Step 3. One value, two recipes: fixed division or standardization
Write `apply_recipe(value, recipe)`.
- `recipe` is a dict. Its key `"kind"` says which recipe to use.
- Kind `"fixed"`: the dict also has `"reference"`. Return `value / recipe["reference"]`.
- Kind `"standardized"`: the dict also has `"mean"` and `"spread"`. Return `standardize(value, recipe["mean"], recipe["spread"])` (Step 1).
- Any other kind: raise `ValueError`. Never guess a recipe.
- Take every number from the recipe dict, not from the top of the file.
- Expected for L = 8: fixed with reference 10 gives `0.8`; standardized with the saved values gives about `2.81`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Standardize with the saved scale"). Write only Step 3.

Context: A saved model gets its line-length input from a declared recipe. The recipe used here is standardization: subtract the training mean, divide by the training spread. The mean and spread were calculated once from 32 training records and saved (SAVED_MEAN = 1.2625, SAVED_SPREAD = 2.395536). Step 3 turns one value into a model input with a recipe. The same 8 mm gives 0.80 with fixed division and 2.81 with standardization. A saved model works only with the recipe it was trained with.

The file already has these lines (outside Step 3):
```python
def standardize(value, mean, spread): ...  # Step 1: (value - mean) / spread, 0.0 when spread is 0
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def apply_recipe(value, recipe):
    """Return the model input for one value with a recipe dict of kind "fixed" or "standardized"."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `apply_recipe(value, recipe)`.
- `recipe` is a dict. Its key `"kind"` says which recipe to use.
- Kind `"fixed"`: the dict also has `"reference"`. Return `value / recipe["reference"]`.
- Kind `"standardized"`: the dict also has `"mean"` and `"spread"`. Return `standardize(value, recipe["mean"], recipe["spread"])` (Step 1).
- Any other kind: raise `ValueError`. Never guess a recipe.
- Take every number from the recipe dict, not from the top of the file.
- Expected for L = 8: fixed with reference 10 gives `0.8`; standardized with the saved values gives about `2.81`.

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

Compare the value of the key "kind" with "fixed" first, then with "standardized".
</details>

<details><summary>Hint 2</summary>

The last line, after both `if` blocks, raises the ValueError.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Standardize new values with the saved training mean and spread
Saved from training: mean = 1.2625 mm   spread = 2.395536 mm

Part 1. Three landmarks on the standardized number line
  mean - spread  L = -1.1330 mm  ->  -1.00
  mean           L =  1.2625 mm  ->   0.00
  mean + spread  L =  3.6580 mm  ->   1.00

Part 2. New records, standardized with the SAVED values
record  L (mm)  standardized  recipe fixed (L/10)  recipe standardized
R601     0.40         -0.36                 0.04                -0.36
R602     0.80         -0.19                 0.08                -0.19
R605     0.30         -0.40                 0.03                -0.40
R606     8.00          2.81                 0.80                 2.81

A column with zero spread (constant in training): standardize(3.0, 3.0, 0.0) = 0.0

Your prediction for an 8 mm line: (not written)
Result: (8.0 - 1.2625) / 2.395536 = 2.812523, about 2.81
```
Read Part 1: the mean gives 0, one spread above the mean gives +1, one spread below gives -1. L = mean - spread is -1.13 mm, a length that cannot exist: a negative standardized value means below the training mean, not a negative length. In Part 2, R606 (8 mm) gives 0.80 with the fixed recipe and 2.81 with the standardized recipe.

Your prediction and the result: The standardized length is (8 - 1.2625) / 2.395536 = 2.812523, about 2.81. The length is about 2.81 training spreads above the training mean. This is not a probability. 0.80 is the other recipe (8 / 10). 3.34 forgets to subtract the mean. 6.74 forgets to divide by the spread.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 where each value is standardized. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. This line uses only the mean and spread from the parameters. They were saved from training. Nothing on this line depends on the other values in the batch.
   </details>

2. R601 has L = 0.4 mm and the standardized value -0.36. What does the minus sign mean?
   - a) The length is negative.
   - b) The length is below the training mean of 1.2625 mm.
   - c) The panel has no defect.
   - d) The probability of damage is 36% lower.

   <details><summary>Answer</summary>

   b) -0.36 means 0.36 training spreads below the training mean. The physical length is 0.4 mm, a positive number. A standardized value is not a probability and not a label.
   </details>

3. A saved model was trained with the fixed recipe L / 10. Can you give it the standardized value 2.81 for an 8 mm line instead of 0.80?
   - a) Yes, both describe the same 8 mm.
   - b) Yes, if you also round it.
   - c) No. Its coefficients were fitted for L / 10. A different recipe needs a model trained with it.
   - d) No, because standardized values must be below 1.

   <details><summary>Answer</summary>

   c) Both recipes describe the same 8 mm, but each coefficient belongs to one recipe. The weight for L / 10 multiplies 0.80. Given 2.81, the contribution is 3.5 times larger, and the score is wrong.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The training mean is calculated wrongly.
   - b) Each new batch gets its own mean and spread, so the same length gives a different value in a different batch.
   - c) A spread of 0 stops the program.
   - d) The fixed recipe divides by the wrong reference.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 55: `mean, spread = fit_scale(values)`. b) The function calculates a new mean and spread from the incoming batch and ignores the saved values. R606 (8 mm) now gets 1.73, not 2.81, and the value changes when the batch changes. Validation, test and live records must use the ruler saved from training. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Change the new record R606 from 8.0 mm to 0.5 mm: in NEW_PANELS, set `{"id": "R606", "length_mm": 0.5}`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The standardized values of all four records.
- b) Only the row of R606: its values change. R601, R602 and R605 keep their values.
- c) The saved mean and spread.
- d) Nothing.

<details><summary>Answer</summary>

b) The saved mean and spread come from the training records only. A different batch does not change them, so R601 stays at -0.36. Only R606 changes: 0.5 mm gives -0.32 (standardized) and 0.05 (fixed). The last line of the output also uses 8 mm and does not change.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must validation, test and live records use the mean and spread saved from training? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The model's coefficients were fitted to inputs made with the training mean and spread, so every later record must use the same saved values; a mean and spread calculated from a new batch would give the same length a different input in each batch.

- [ ] I said that the mean and spread are calculated once, from the training records.
- [ ] I said that the coefficients belong to inputs made with these values.
- [ ] I said that new values from a batch would change the input of the same length.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
