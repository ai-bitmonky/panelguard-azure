# Six input slots: each feature, divisor and weight in the same position

The saved whole-surface model has six input slots: f, h, d, L, A, T. Each slot has a fixed divisor (the scaling recipe) and a saved weight. You build the raw features of record R606, scale them, and compute the score z = 4.3764684 and p = 0.9876. The order of the slots must be the same in all three lists.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Input slot**: one fixed position in the input list. Slot 4 is always the line length L.
- **Raw feature**: the measured or derived number before scaling, for example L = 8 mm.
- **Divisor**: the fixed number that the recipe divides a raw feature by. For L it is 10 mm.
- **Input x**: raw feature / divisor. For L = 8 mm, x4 = 0.80. This is a normalized length, not a probability.
- **Contribution**: weight * input for one slot. The score z is the sum of the six contributions plus the bias.

## 1. Predict (before you write code)
Record R606 has a crack line of L = 8 mm. The recipe divides L by 10 mm. The saved weight of the length slot is w4 = 7.9456. What is the length contribution w4 * x4 to the score?

- `"0.80"`
- `"6.36"`
- `"7.95"`
- `"63.56"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.80"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/64_six_input_slots
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Put the six raw features in the slot order
Write `raw_features(record)`.
- `record` is a dict with the keys `s1`, `s2`, `length_mm`, `area_mm2` and `texture`.
- Get f, h and d with the given function `three_features(record["s1"], record["s2"])`.
- Return a list of six numbers in this fixed order: `[f, h, d, L, A, T]`. L is `length_mm`, A is `area_mm2`, T is `texture`.
- Do not divide anything here. Step 2 scales.
- Expected for R606: `[2.8, 1.0, -1.0, 8.0, 0.08, 0.14]` (f, h and d may show tiny float digits).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Six input slots"). Write only Step 1.

Context: A saved logistic-regression model for metal panel inspection has six input slots in a fixed order: f (mean brightness), h (contrast), d (direction), L (crack line length), A (missing area), T (texture). Each raw feature is divided by its own fixed divisor, then multiplied by its own saved weight. The bias is added once. Step 1 builds the list of six raw features of one record, in the fixed slot order.

The file already has these lines (outside Step 1):
```python
def three_features(s1, s2): ...  # given: returns (f, h, d) = ((s1 + s2) / 2, abs(s1 - s2), s1 - s2)
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def raw_features(record):
    """Return the six raw features as a list in the slot order f, h, d, L, A, T."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `raw_features(record)`.
- `record` is a dict with the keys `s1`, `s2`, `length_mm`, `area_mm2` and `texture`.
- Get f, h and d with the given function `three_features(record["s1"], record["s2"])`.
- Return a list of six numbers in this fixed order: `[f, h, d, L, A, T]`. L is `length_mm`, A is `area_mm2`, T is `texture`.
- Do not divide anything here. Step 2 scales.
- Expected for R606: `[2.8, 1.0, -1.0, 8.0, 0.08, 0.14]` (f, h and d may show tiny float digits).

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

three_features returns three values. Unpack them into f, h and d in one assignment.
</details>

<details><summary>Hint 2</summary>

The order of the list is the order of SLOTS at the top of the file.
</details>

### Step 2. Divide each raw feature by its own divisor
Write `scale_inputs(raw, divisors)`.
- Inputs: the list of six raw features and the list of six divisors, in the same slot order.
- Return a new list: position by position, raw feature divided by divisor.
- When the two lists have different lengths, raise `ValueError`. (`zip()` alone would drop the extra slot without a word.)
- Do not change the input lists.
- Expected for R606 with DIVISORS `[5, 5, 5, 10, 5, 1]`: `[0.56, 0.2, -0.2, 0.8, 0.016, 0.14]`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Six input slots"). Write only Step 2.

Context: A saved logistic-regression model for metal panel inspection has six input slots in a fixed order: f (mean brightness), h (contrast), d (direction), L (crack line length), A (missing area), T (texture). Each raw feature is divided by its own fixed divisor, then multiplied by its own saved weight. The bias is added once. Step 2 applies the saved scaling recipe: each slot has its own fixed divisor.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def scale_inputs(raw, divisors):
    """Return a new list: each raw feature divided by the divisor in the same position."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `scale_inputs(raw, divisors)`.
- Inputs: the list of six raw features and the list of six divisors, in the same slot order.
- Return a new list: position by position, raw feature divided by divisor.
- When the two lists have different lengths, raise `ValueError`. (`zip()` alone would drop the extra slot without a word.)
- Do not change the input lists.
- Expected for R606 with DIVISORS `[5, 5, 5, 10, 5, 1]`: `[0.56, 0.2, -0.2, 0.8, 0.016, 0.14]`.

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

Compare `len(raw)` and `len(divisors)` first.
</details>

<details><summary>Hint 2</summary>

Then divide each raw value by the divisor in the same position. `zip()` pairs them; a list comprehension collects the results.
</details>

### Step 3. Multiply each input by the weight in the same slot, then add the bias
Write `score(x, weights, bias)`.
- Return `z = w1*x1 + w2*x2 + ... + w6*x6 + bias`, as a float. Each weight multiplies the input in the same position. Add the bias once.
- When `x` and `weights` have different lengths, raise `ValueError`.
- Use the parameters, not WEIGHTS and BIAS from the top of the file.
- Expected for R606: about `4.3764684`. Then p = sigmoid(z) is about 0.9876.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Six input slots"). Write only Step 3.

Context: A saved logistic-regression model for metal panel inspection has six input slots in a fixed order: f (mean brightness), h (contrast), d (direction), L (crack line length), A (missing area), T (texture). Each raw feature is divided by its own fixed divisor, then multiplied by its own saved weight. The bias is added once. Step 3 computes the score z of the saved six-feature model from the scaled inputs.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def score(x, weights, bias):
    """Return z = w1*x1 + ... + w6*x6 + bias. The lists must have the same length."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `score(x, weights, bias)`.
- Return `z = w1*x1 + w2*x2 + ... + w6*x6 + bias`, as a float. Each weight multiplies the input in the same position. Add the bias once.
- When `x` and `weights` have different lengths, raise `ValueError`.
- Use the parameters, not WEIGHTS and BIAS from the top of the file.
- Expected for R606: about `4.3764684`. Then p = sigmoid(z) is about 0.9876.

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

`zip(weights, x)` gives the pairs (weight, input). Multiply each pair, then add the products with `sum()`.
</details>

<details><summary>Hint 2</summary>

Check the lengths before the sum, and add the bias after it.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Six input slots: raw feature -> divisor -> input -> weight
Record R606: s1 = 2.3, s2 = 3.3, L = 8.0 mm, A = 0.08 mm2, T = 0.14

slot     raw  divisor  input x   weight w   contribution w*x
f       2.80      5.0    0.560     7.4325           4.1622
h       1.00      5.0    0.200     8.2377           1.6475
d      -1.00      5.0   -0.200     3.0041          -0.6008
L       8.00     10.0    0.800     7.9456           6.3565
A       0.08      5.0    0.016     8.8704           0.1419
T       0.14      1.0    0.140     7.7853           1.0899
z = sum of contributions + bias (-8.4208) = 4.3764684
p = sigmoid(z) = 0.9876

Your prediction for the length contribution: (not written)
Result: 0.80 x 7.9456 = 6.35648, about 6.36
```
Read the table row by row: each slot has its raw value, its divisor, its input and its weight. The length row gives the largest contribution, 6.3565. All six contributions plus the bias -8.4208 give z = 4.3764684 and p = 0.9876.

Your prediction and the result: x4 = 8 / 10 = 0.80, and 0.80 x 7.9456 = 6.35648, about 6.36. 63.56 is the mistake of the pitfall: raw L = 8 given to a weight that was fitted for L / 10. 0.80 is the input, not the contribution.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 3 that pairs each weight with its input. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. zip pairs the lists by position: the first weight with the first input, and so on. This is why the order of the slots must be the same in RECORD, DIVISORS and WEIGHTS.
   </details>

2. Can you swap the area slot and the texture slot in raw_features, and leave the weights as they are?
   - a) Yes, the sum is the same in any order.
   - b) No. Each coefficient belongs to one fixed input. A swap multiplies the area by the texture weight.
   - c) Yes, because both are divided by a divisor.
   - d) No, because the list must be sorted.

   <details><summary>Answer</summary>

   b) A sum does not depend on the order of its terms, but each term is weight * input of the same slot. Swap two inputs, and each one is multiplied by the wrong weight.
   </details>

3. Why does scale_inputs raise ValueError when there are 5 divisors for 6 raw features?
   - a) Because Python cannot divide lists.
   - b) Because zip() would stop at 5 and drop the texture slot without an error.
   - c) Because the divisors must be integers.
   - d) Because the bias needs its own divisor.

   <details><summary>Answer</summary>

   b) zip() stops at the shorter list. The texture input would be missing, and the score would still be a number. A clear error is better than a wrong score.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The divisors are applied in the wrong order.
   - b) Area and length are swapped: the area gets the length divisor and the length weight, and the score is wrong.
   - c) The bias is added twice.
   - d) The texture is lost.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 40: `return [f, h, d, record["area_mm2"], record["length_mm"], record["texture"]]`. b) The list puts A in slot 4 and L in slot 5. L = 8 is then divided by 5 and multiplied by the area weight 8.8704: contribution 14.19 instead of 6.36. The program still prints a probability, so nothing looks broken. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Feed the raw length to the model: in DIVISORS, change the divisor of L from 10.0 to 1.0, so that `DIVISORS = [5.0, 5.0, 5.0, 1.0, 5.0, 1.0]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing, because the weight is the same.
- b) The length contribution becomes 63.5648, z becomes about 61.58, and p shows 1.0000.
- c) Only p changes a little.
- d) All six contributions change.

<details><summary>Answer</summary>

b) The weight 7.9456 was fitted for L / 10. Given raw L = 8, the contribution is 10 times larger: 63.5648. The score jumps from 4.38 to 61.58. A recipe change needs a model that was trained with that recipe. Do not mix fixed division and other recipes under the same coefficients.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must the feature list, the divisor list and the weight list use the same slot order? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Each saved weight was fitted for one input made with one divisor, so the score is right only when each raw feature is divided by its own divisor and multiplied by its own weight; a different order still gives a number, but a wrong one.

- [ ] I said that each weight belongs to one input slot.
- [ ] I said that each slot also has its own divisor from the recipe.
- [ ] I said that a wrong order still gives a number, so the mistake is not visible.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
