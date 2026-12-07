# Compare the observed edge with the intact outline: missing area A in mm²

The chipped panel P304 is compared with an intact reference of the same design. You align the observed image with the reference, count the pixels where the reference has material but the observed panel has none, and convert the count to an area: 320 pixels x (0.1 mm)² = 3.2 mm². Design holes are not counted as missing area.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Reference**: the intact outline of the same design. '#' = material, '.' = no material.
- **Design hole**: a hole that is part of the design. It is '.' in the reference, so it is never counted as missing.
- **Align (register)**: shift the observed image so that it lies on the reference.
- **Missing pixel**: '#' in the reference and '.' in the aligned observed image.
- **Pixel area**: (0.1 mm)² = 0.01 mm² at 0.1 mm per pixel.

## 1. Predict (before you write code)
After alignment, 320 pixels of P304 are missing. The calibration is 0.1 mm per pixel, so each pixel is 0.1 mm by 0.1 mm. What is the missing area A?

- `"32 mm2"`: 32 mm²
- `"3.2 mm2"`: 3.2 mm²
- `"0.32 mm2"`: 0.32 mm²

Write your answer into `starter.py`, for example `MY_PREDICTION = "32 mm2"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/58_chip_missing_area
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Align the observed image with the reference
Write `align(observed, dx)`.
- Input: the observed image (a list of strings) and `dx`, the number of columns that it lies too far to the right.
- Return a new list: each row without its first `dx` characters, followed by `dx` '.' characters. Every row keeps its length.
- Expected: `align(["..##.."], 2)` gives `["##...."]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Chip area from the intact outline"). Write only Step 1.

Context: Two images of the same size, each a list of strings: the intact reference outline of the design and the camera image of panel P304. '#' = material, '.' = no material (outside the plate or a design hole). The observed image was captured 2 columns too far to the right. The calibration is 0.1 mm per pixel. Step 1 registers the observed image with the reference by a shift of whole columns.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def align(observed, dx):
    """Return the image shifted dx columns to the left: each row loses its first dx characters
    and gets dx '.' at the end, so the length stays the same."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `align(observed, dx)`.
- Input: the observed image (a list of strings) and `dx`, the number of columns that it lies too far to the right.
- Return a new list: each row without its first `dx` characters, followed by `dx` '.' characters. Every row keeps its length.
- Expected: `align(["..##.."], 2)` gives `["##...."]`.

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

A slice that starts at index dx drops the first dx characters of a row.
</details>

<details><summary>Hint 2</summary>

Multiplying a string by a number repeats it. Add dx dots at the end, so that every row keeps its length.
</details>

### Step 2. Count the missing pixels
Write `missing_pixels(reference, observed)`.
- Both images have the same size.
- Return the number of positions where the reference has '#' (material expected) and the observed image has '.' (no material).
- Design holes are '.' in the reference, so they are never counted.
- Expected for P304 after alignment: `320`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Chip area from the intact outline"). Write only Step 2.

Context: Two images of the same size, each a list of strings: the intact reference outline of the design and the camera image of panel P304. '#' = material, '.' = no material (outside the plate or a design hole). The observed image was captured 2 columns too far to the right. The calibration is 0.1 mm per pixel. Step 2 counts the material that the design expects but the panel does not have.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def missing_pixels(reference, observed):
    """Return the number of pixels that are '#' in the reference and '.' in the observed image."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `missing_pixels(reference, observed)`.
- Both images have the same size.
- Return the number of positions where the reference has '#' (material expected) and the observed image has '.' (no material).
- Design holes are '.' in the reference, so they are never counted.
- Expected for P304 after alignment: `320`.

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

`zip(reference, observed)` gives the rows in pairs. zip the two rows again to get the pixels in pairs.
</details>

<details><summary>Hint 2</summary>

Count only one case: '#' in the reference AND '.' in the observed image.
</details>

### Step 3. Pixels to mm²
Write `area_mm2(pixels, mm_per_pixel)`.
- One pixel is mm_per_pixel wide and mm_per_pixel high, so its area is `mm_per_pixel ** 2`.
- Return `pixels * mm_per_pixel ** 2`.
- Expected: `area_mm2(320, 0.1)` gives `3.2` (in floating point about 3.2000000000000006).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Chip area from the intact outline"). Write only Step 3.

Context: Two images of the same size, each a list of strings: the intact reference outline of the design and the camera image of panel P304. '#' = material, '.' = no material (outside the plate or a design hole). The observed image was captured 2 columns too far to the right. The calibration is 0.1 mm per pixel. Step 3 converts the pixel count into a projected area.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def area_mm2(pixels, mm_per_pixel):
    """Return the area in mm^2: pixels x (mm_per_pixel)^2, because one pixel is mm_per_pixel by mm_per_pixel."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `area_mm2(pixels, mm_per_pixel)`.
- One pixel is mm_per_pixel wide and mm_per_pixel high, so its area is `mm_per_pixel ** 2`.
- Return `pixels * mm_per_pixel ** 2`.
- Expected: `area_mm2(320, 0.1)` gives `3.2` (in floating point about 3.2000000000000006).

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

(0.1 mm)² = 0.01 mm².
</details>

<details><summary>Hint 2</summary>

A length uses mm_per_pixel once. An area uses it twice.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Chip area from the intact outline
Part 1. The lower right corner, reference and aligned observed image (# = material)
  ################################..   ################################..
  #........#######################..   #........#######################..
  #........#######################..   #........##################.......
  #........#######################..   #........################.........
  #........#######################..   #........##############...........
  #........#######################..   #........############.............
  #........#######################..   #........##########...............
  #........#######################..   #........########.................
  #........#######################..   #........######...................
  ################################..   #############.....................
  ################################..   ###########.......................
  ################################..   #########.........................
  ################################..   #######...........................
  ################################..   #####.............................
  ################################..   ###...............................
  ################################..   #.................................
  ################################..   ..................................
  ################################..   ..................................
  ..................................   ..................................
  ..................................   ..................................

Part 2. Missing pixels
  without alignment: 368   (false differences along the edges and the holes)
  after alignment:   320

Part 3. A = 320 x (0.1 mm)^2 = 320 x 0.01 mm^2 = 3.2 mm^2
  This is the projected missing area, not the depth of the chip.

Your prediction: (not written)
Result: A = 3.2 mm2
```
Read Part 1: after alignment, the two pictures match except for the chip at the lower right; the design hole is in both. Part 2: without alignment, 368 pixels look missing: 80 of them are false differences at the plate edge and the holes, and 32 chip pixels are hidden by the shift. After alignment, 320 remain. Part 3: A = 3.2 mm², a projected area, not a depth.

Your prediction and the result: A = 320 x (0.1 mm)² = 320 x 0.01 mm² = 3.2 mm². 32 would use 0.1 once, as for a length.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that uses the area of one pixel. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. One pixel covers 0.1 mm x 0.1 mm = 0.01 mm². A length (card on crack length) uses mm per pixel once; an area uses it twice.
   </details>

2. The design has a large round hole in the middle. Why is it not counted as missing area?
   - a) Because it is too far from the edge.
   - b) Because it is '.' in the reference too: material is missing only where the design expects it.
   - c) Because holes are always smaller than chips.
   - d) Because the alignment removes it.

   <details><summary>Answer</summary>

   b) Comparing with a same-design reference masks the allowed holes. Only material that the design expects and the panel does not have counts.
   </details>

3. Without alignment the count is 368, not 320. What does this difference show?
   - a) The chip is larger than 3.2 mm².
   - b) Camera alignment (and normal tolerances) create false differences. Register the images first, and calibrate tolerances on training and validation data.
   - c) The reference is wrong.
   - d) The calibration is wrong.

   <details><summary>Answer</summary>

   b) A shift of 2 pixels moves the left edge of the plate and the edges of the holes: 80 pixels look missing but are not damage. The shift also hides 32 chip pixels. So the raw count mixes damage and camera offset.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error, but it reports A = 32.0 mm². It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The count of missing pixels.
   - b) It uses mm per pixel once, as for a length. The area is 10 times too large: 32 mm² instead of 3.2 mm².
   - c) The alignment.
   - d) The design holes are counted.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 69: `return pixels * mm_per_pixel  # convert pixels to mm`. b) An area needs (mm per pixel)². With 0.1 mm per pixel, multiplying once gives a value 10 times too large. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Skip the alignment: in the given numbers, set `ALIGN_DX = 0`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing: the chip has the same size.
- b) The count is 368 instead of 320, so A = 3.7 mm² instead of 3.2 mm²: the false differences at the plate edge and the holes are counted as chip.
- c) A becomes 0.
- d) Only Part 1 changed.

<details><summary>Answer</summary>

b) With dx = 0 nothing is shifted, and every edge of the plate and the holes looks partly missing. Alignment is the first step of the recipe, before any counting.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is the missing area measured against an aligned, same-design reference? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Only the reference says where material should be, so it excludes the design holes, and only after alignment do the remaining differences show missing material instead of a camera offset.

- [ ] I said that the reference shows where material is expected (design holes excluded).
- [ ] I said that alignment removes false differences from the camera offset.
- [ ] I said that the missing pixels times (0.1 mm)² give the area.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
