# Measure local variation before averaging it away: T = the largest patch texture score

A rough spot on P308 changes the texture, not the mean brightness. You write the patch texture score T_patch = mean |difference of horizontal neighbours| / 10, cut patches from the image, and take the largest patch score as the panel score T. One score for the whole image dilutes the small rough area; the largest local score keeps it.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Brightness scale**: 0 to 10. The image is a list of rows of brightness values.
- **Horizontal neighbours**: two pixels next to each other in one row.
- **T_patch**: the mean absolute difference of horizontal neighbours in a patch, divided by 10.
- **T (panel score)**: the largest T_patch over fixed-size overlapping patches.

## 1. Predict (before you write code)
The rows [5, 5, 5, 5] and [1, 9, 1, 9] both have the mean brightness 5. T_patch = mean |difference of horizontal neighbours| / 10. What are their scores?

- `"both 0"`
- `"0 and 0.8"`
- `"both 0.8"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "both 0"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/59_local_texture_score
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The patch texture score T_patch
Write `patch_texture(patch)`.
- Input: a patch, a list of rows of brightness values (0 to 10).
- For every row, take the absolute difference of each pair of horizontal neighbours: `|row[i + 1] - row[i]|`. A row of 4 values has 3 pairs.
- Return the mean of all these differences, divided by 10.
- Expected: `[[5, 5, 5, 5]]` gives `0.0`. `[[1, 9, 1, 9]]` gives `0.8` (differences 8, 8, 8).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Local texture score"). Write only Step 1.

Context: A brightness image of panel P308 is a list of rows (lists of numbers from 0 to 10). Most of the surface is the normal finish (values 5 and 6); a small area has a local rough texture (1, 9, 1, 9, ...). Patches are square parts of the image. The given function patch_starts(length, patch, stride) returns the start positions of patches that cover one side. Step 1 measures how much neighbouring pixels differ inside one patch.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def patch_texture(patch):
    """Return T_patch: the mean of |row[i + 1] - row[i]| over all rows of the patch, divided by 10."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `patch_texture(patch)`.
- Input: a patch, a list of rows of brightness values (0 to 10).
- For every row, take the absolute difference of each pair of horizontal neighbours: `|row[i + 1] - row[i]|`. A row of 4 values has 3 pairs.
- Return the mean of all these differences, divided by 10.
- Expected: `[[5, 5, 5, 5]]` gives `0.0`. `[[1, 9, 1, 9]]` gives `0.8` (differences 8, 8, 8).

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

Use abs(): without it, +8 and -8 cancel out.
</details>

<details><summary>Hint 2</summary>

Divide by the number of pairs, not by the number of pixels.
</details>

### Step 2. Cut one patch from the image
Write `cut(image, top, left, size)`.
- Return the size x size patch whose upper left pixel is `image[top][left]`: the rows `top` to `top + size - 1`, and in each of them the values `left` to `left + size - 1`.
- Return it as a list of rows (lists).
- Expected: `cut(image, 0, 0, 4)` gives the first 4 values of the first 4 rows.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Local texture score"). Write only Step 2.

Context: A brightness image of panel P308 is a list of rows (lists of numbers from 0 to 10). Most of the surface is the normal finish (values 5 and 6); a small area has a local rough texture (1, 9, 1, 9, ...). Patches are square parts of the image. The given function patch_starts(length, patch, stride) returns the start positions of patches that cover one side. Step 2 cuts one square patch out of the image.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def cut(image, top, left, size):
    """Return the size x size patch whose upper left pixel is image[top][left], as a list of rows."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `cut(image, top, left, size)`.
- Return the size x size patch whose upper left pixel is `image[top][left]`: the rows `top` to `top + size - 1`, and in each of them the values `left` to `left + size - 1`.
- Return it as a list of rows (lists).
- Expected: `cut(image, 0, 0, 4)` gives the first 4 values of the first 4 rows.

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

First take the rows: a slice of the image from top, `size` rows long. A slice stops before its end index.
</details>

<details><summary>Hint 2</summary>

Then, from each of these rows, take the values with a slice from left, `size` values long.
</details>

### Step 3. The panel score T: the largest patch score
Write `panel_texture(image, size, stride)`.
- For every `top` in `patch_starts(len(image), size, stride)` and every `left` in `patch_starts(len(image[0]), size, stride)`: score the patch `cut(image, top, left, size)` with `patch_texture`.
- Return the pair `(T, (top, left))`: the largest score and the position of its patch. On a tie, keep the first patch (top to bottom, then left to right).
- Expected for P308: `(0.8, (6, 10))`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Local texture score"). Write only Step 3.

Context: A brightness image of panel P308 is a list of rows (lists of numbers from 0 to 10). Most of the surface is the normal finish (values 5 and 6); a small area has a local rough texture (1, 9, 1, 9, ...). Patches are square parts of the image. The given function patch_starts(length, patch, stride) returns the start positions of patches that cover one side. Step 3 scans all patches and keeps the largest score. It uses patch_texture (Step 1) and cut (Step 2), which are already in the file.

The file already has these lines (outside Step 3):
```python
def patch_starts(length, patch, stride):
    """Start positions of the patches along one side; they cover the whole length."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def panel_texture(image, size, stride):
    """Return (T, (top, left)): the largest T_patch over all patches, and where that patch starts."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `panel_texture(image, size, stride)`.
- For every `top` in `patch_starts(len(image), size, stride)` and every `left` in `patch_starts(len(image[0]), size, stride)`: score the patch `cut(image, top, left, size)` with `patch_texture`.
- Return the pair `(T, (top, left))`: the largest score and the position of its patch. On a tie, keep the first patch (top to bottom, then left to right).
- Expected for P308: `(0.8, (6, 10))`.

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

Two loops, one inside the other, over the two lists of starts.
</details>

<details><summary>Hint 2</summary>

Keep the best score and its position; replace them only when a score is strictly larger.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Local texture score
Part 1. Two rows with the same mean 5
  row [5, 5, 5, 5]: mean 5, T_patch = 0.00
  row [1, 9, 1, 9]: mean 5, T_patch = 0.80

Part 2. The first patch (top 0, left 0): [[6, 5, 5, 6], [5, 5, 6, 5], [5, 6, 5, 5], [6, 5, 5, 6]]

Part 3. Patch scores (4 x 4, stride 2), one digit:
  0.1 0.1 0.1 0.1 0.1 0.1 0.1
  0.1 0.1 0.1 0.1 0.1 0.1 0.1
  0.1 0.1 0.1 0.1 0.3 0.4 0.2
  0.1 0.1 0.1 0.1 0.4 0.8 0.4
  0.1 0.1 0.1 0.1 0.2 0.4 0.2
  T = largest patch score = 0.80 at top 6, left 10
  one score for the whole image = 0.13 (the small rough area is diluted)

Your prediction: (not written)
Result: 0 and 0.8
```
Read Part 3: the patches of the normal finish score about 0.07, shown as 0.1 with one digit (the small 5/6 variation); the patch at top 6, left 10 scores 0.8. T = 0.80. One score for the whole image is only 0.13: the small rough area is diluted by the large smooth surface.

Your prediction and the result: 0 and 0.8. [5, 5, 5, 5] has the differences 0, 0, 0. [1, 9, 1, 9] has 8, 8, 8, so the mean is 8 and T_patch = 8 / 10 = 0.8. The mean brightness is the same; the texture is not.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that makes the differences positive. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. A rough texture goes up and down: +8, -8, +8. Without abs() the differences cancel out, and a rough patch looks smooth.
   </details>

2. Why is T the LARGEST patch score, and not one score for the whole image?
   - a) Because the largest number is always the correct one.
   - b) Because a small rough area changes only a few patches. One global score averages it with the large normal surface and dilutes it.
   - c) Because the whole image has no texture.
   - d) To make T smaller.

   <details><summary>Answer</summary>

   b) A local score keeps a small anomaly that a global average can dilute. The heat map of patch scores also keeps WHERE the anomaly is.
   </details>

3. The normal finish also scores about 0.07 (0.1 in the table), not 0. What follows for training?
   - a) Nothing: 0.07 is small.
   - b) Noise and the normal finish also create variation, so train on both normal and rough panels.
   - c) Set every score below 0.5 to 0.
   - d) Use only rough panels for training.

   <details><summary>Answer</summary>

   b) T is evidence, not a label. The model must learn from labelled examples where the normal variation ends and a defect begins.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error, but the rough patch gets a low score. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The patch positions.
   - b) The differences keep their sign, so +8 and -8 cancel out: [1, 9, 1, 9] scores 0.27 instead of 0.8, and a rough area looks almost smooth.
   - c) The score is not divided by 10.
   - d) Only the first row is used.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 51: `diffs.append(row[i + 1] - row[i])`. b) The docstring says |row[i + 1] - row[i]|. Without abs(), up and down steps cancel. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Use larger patches: in the given numbers, set `SIZE = 8`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happens to T?
- a) T stays 0.80.
- b) T falls to 0.27: an 8 x 8 patch holds the 4 x 4 rough area together with smooth surface, so the patch score is diluted too.
- c) T rises above 0.80.
- d) T becomes 0.

<details><summary>Answer</summary>

b) The patch size is part of the measurement recipe. A patch much larger than the defect dilutes it, like the global score. Choose the size on training and validation data, then freeze it.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does the panel score use the largest local patch score instead of one average over the panel? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A small rough area raises the score of only a few patches, so the largest patch score keeps it visible, while one average over the whole panel mixes it with the normal surface and dilutes it.

- [ ] I said that a small anomaly affects only a few patches.
- [ ] I said that the largest patch score keeps it.
- [ ] I said that a global average dilutes it.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
