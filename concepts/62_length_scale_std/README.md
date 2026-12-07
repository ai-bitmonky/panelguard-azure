# Calculate the length scale from the training records: standard deviation, dividing by N

Instead of a fixed reference size, a scale can be calculated from the training records. You expand the grouped crack lengths of the 32 training records, add up the squared deviations from the mean, and take the standard deviation with the convention of this recipe: divide by N, not N - 1. Result: mean 1.2625 mm, sigma about 2.395536 mm.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Mean mu**: the total of the values divided by their number N.
- **Squared deviation**: (L_i - mu)². Squaring makes every deviation positive, so they cannot cancel.
- **Variance**: the sum of the squared deviations divided by N (this recipe divides by N, not N - 1).
- **Standard deviation sigma**: the square root of the variance. It is in mm again.

## 1. Predict (before you write code)
Of the 32 training crack lengths, 28 are between 0.2 and 0.6 mm, and four are 6, 7, 8 and 9 mm. Which value is closest to their standard deviation?

- `"0.2"`: 0.2 mm
- `"2.4"`: 2.4 mm
- `"9"`: 9 mm

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.2"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/62_length_scale_std
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One value per training record
Write `expand(groups)`.
- Input: a list of `(value, count)` pairs.
- Return one list with every value repeated `count` times, in the order of the groups.
- Expected for GROUPS: 32 values, total 40.4 mm: 0.2 twelve times, then 0.4 eight times, ...

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Length scale from the training records"). Write only Step 1.

Context: The crack length L of 32 training records is given in groups: (length in mm, number of records). The groups are 0.2 mm x 12, 0.4 mm x 8, 0.6 mm x 8, 6 x 1, 7 x 1, 8 x 1, 9 x 1. Only training records are used. The scale is the population standard deviation: divide by N, not N - 1. Step 1 turns the grouped table into one value per training record.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def expand(groups):
    """Return the list of all values: each value repeated as many times as its count."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `expand(groups)`.
- Input: a list of `(value, count)` pairs.
- Return one list with every value repeated `count` times, in the order of the groups.
- Expected for GROUPS: 32 values, total 40.4 mm: 0.2 twelve times, then 0.4 eight times, ...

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

Two loops: over the groups, and `count` times inside.
</details>

<details><summary>Hint 2</summary>

`[value] * count` is a list with value repeated count times.
</details>

### Step 2. The sum of the squared deviations
Write `sum_squared_deviations(values)`.
- mu = the mean of the values (sum / N).
- Return the sum of `(value - mu) ** 2` over all values. Do not divide by N here.
- Expected for the 32 training lengths: mu = 1.2625 and the sum is `183.635` mm^2. Example: the 12 values 0.2 give 12 x (0.2 - 1.2625)² = 13.546875.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Length scale from the training records"). Write only Step 2.

Context: The crack length L of 32 training records is given in groups: (length in mm, number of records). The groups are 0.2 mm x 12, 0.4 mm x 8, 0.6 mm x 8, 6 x 1, 7 x 1, 8 x 1, 9 x 1. Only training records are used. The scale is the population standard deviation: divide by N, not N - 1. Step 2 measures how far the values lie from their mean.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def sum_squared_deviations(values):
    """Return the sum of (value - mu)^2 over all values, where mu is the mean of the values."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `sum_squared_deviations(values)`.
- mu = the mean of the values (sum / N).
- Return the sum of `(value - mu) ** 2` over all values. Do not divide by N here.
- Expected for the 32 training lengths: mu = 1.2625 and the sum is `183.635` mm^2. Example: the 12 values 0.2 give 12 x (0.2 - 1.2625)² = 13.546875.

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

Compute mu once, before the sum.
</details>

<details><summary>Hint 2</summary>

Squaring makes every deviation positive: without it, the deviations add up to 0.
</details>

### Step 3. The standard deviation, dividing by N
Write `std_population(values)`.
- variance = `sum_squared_deviations(values) / N`, with N = len(values). Divide by N, not N - 1.
- Return sigma = the square root of the variance (`math.sqrt`).
- Expected for the 32 training lengths: variance 5.73859375 mm^2, sigma about `2.395536` mm.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Length scale from the training records"). Write only Step 3.

Context: The crack length L of 32 training records is given in groups: (length in mm, number of records). The groups are 0.2 mm x 12, 0.4 mm x 8, 0.6 mm x 8, 6 x 1, 7 x 1, 8 x 1, 9 x 1. Only training records are used. The scale is the population standard deviation: divide by N, not N - 1. Step 3 turns the sum of squared deviations into the standard deviation. It may use sum_squared_deviations from Step 2, which is already in the file.

The file already has these lines (outside Step 3):
```python
import math

def sum_squared_deviations(values):
    """Return the sum of (value - mu)^2 over all values, where mu is the mean of the values."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def std_population(values):
    """Return sigma = sqrt(sum of squared deviations / N), with N = the number of values (not N - 1)."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `std_population(values)`.
- variance = `sum_squared_deviations(values) / N`, with N = len(values). Divide by N, not N - 1.
- Return sigma = the square root of the variance (`math.sqrt`).
- Expected for the 32 training lengths: variance 5.73859375 mm^2, sigma about `2.395536` mm.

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

Divide by len(values), then take math.sqrt.
</details>

<details><summary>Hint 2</summary>

statistics.stdev divides by N - 1. statistics.pstdev divides by N.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Length scale from the training records
Part 1. N = 32 training records, total length = 40.4 mm, mean mu = 1.2625 mm

Part 2. Squared deviations by group
  L (mm)  count  (L - mu)^2     count x (L - mu)^2
     0.2     12   1.12890625     13.546875
     0.4      8   0.74390625      5.951250
     0.6      8   0.43890625      3.511250
       6      1  22.44390625     22.443906
       7      1  32.91890625     32.918906
       8      1  45.39390625     45.393906
       9      1  59.86890625     59.868906
  sum of all 32 squared deviations = 183.635 mm^2

Part 3. variance = 183.635 / 32 = 5.73859375 mm^2;  sigma = 2.395536 mm
  Next: a length L becomes (L - 1.2625) / 2.395536, with this saved mean and spread.

Your prediction: (not written)
Result: sigma = 2.40 mm
```
Read Part 1: N = 32, total 40.4 mm, mu = 1.2625 mm. Part 2: the twelve 0.2 mm records give 13.546875 mm²; the four long records give most of the sum 183.635 mm². Part 3: variance 5.73859375 mm², sigma 2.395536 mm.

Your prediction and the result: sigma is about 2.40 mm. The 28 short lengths lie close to the mean 1.2625 mm, but the four long ones lie far from it, and squaring makes their deviations large: they give most of the 183.635 mm².

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that divides by N and takes the square root. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. Dividing by N gives the variance in mm². The square root brings the unit back to mm, so sigma can be used as a length scale.
   </details>

2. Why are the deviations squared before they are added?
   - a) To make the numbers larger.
   - b) Because the positive and the negative deviations from the mean would cancel: their plain sum is 0.
   - c) Because lengths are areas.
   - d) To remove the four long records.

   <details><summary>Answer</summary>

   b) The deviations from the mean always add up to 0. Squaring makes each of them positive. The square root at the end restores the unit mm.
   </details>

3. Which records may be used to calculate the mean and sigma of the scale?
   - a) All records, also validation and test.
   - b) Only the training records. Then the saved mean and sigma are used unchanged for validation, test and new panels.
   - c) Only the test records.
   - d) Only the four long records.

   <details><summary>Answer</summary>

   b) The scale is part of the preprocessing recipe. If validation or test records shaped it, they would no longer be independent checks.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Compare its sigma with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The mean.
   - b) statistics.stdev divides by N - 1: sigma = 2.433867 instead of 2.395536. The scale does not follow the declared convention (divide by N).
   - c) The squared deviations are not squared.
   - d) The groups are expanded wrongly.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 44: `return statistics.stdev(values)`. b) The docstring says N, not N - 1. Both are known formulas, but a recipe must use one convention everywhere, or the saved scale will not match. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Make the longest training crack longer: in GROUPS, change `(9, 1)` to `(19, 1)`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happens to mu and sigma?
- a) Nothing: one record of 32 does not matter.
- b) mu rises a little (1.2625 to 1.575 mm), but sigma rises a lot (2.40 to 3.69 mm), because the deviation of the one long record is squared.
- c) Only mu changes.
- d) sigma falls.

<details><summary>Answer</summary>

b) One far value changes the mean by 10/32 mm, but its squared deviation is large. A spread calculated from training data depends strongly on a few extreme records. This is one reason to compare it with a fixed engineering reference.
</details>

Then put the old value back.

## 6. Explain it in your own words
How is the length scale sigma calculated from the training records? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Subtract the training mean from every training length, square each deviation, add them up, divide by N (not N - 1), and take the square root, which gives the spread in mm.

- [ ] I said that the mean is subtracted and the deviations are squared.
- [ ] I said that the sum is divided by N, not N - 1.
- [ ] I said that the square root gives the result in mm, from training records only.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
