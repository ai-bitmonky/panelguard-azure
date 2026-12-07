# Write the measurement recipe before comparing models: calibration, patches, candidate rule

Before any model is compared, the capture and extraction settings are fixed: a 640 x 480 image at 0.1 mm per pixel, 32 x 32 pixel patches with a stride of 16 pixels, and a crack candidate rule contrast >= 3. You convert a crack width to pixels, place patches that cover the whole panel, and write the candidate rule. A candidate is evidence, not a confirmed defect.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Calibration**: 0.1 mm per pixel. One pixel is 0.1 mm wide.
- **Patch**: a square part of the image, here 32 x 32 pixels.
- **Stride**: the step between the start positions of two neighbouring patches, here 16 pixels (50% overlap).
- **Contrast**: background brightness minus local brightness. A crack is darker than the surface around it.
- **Candidate**: a place that passes the candidate rule. Only the inspection gives the true label.

## 1. Predict (before you write code)
The aligned image is 640 x 480 pixels. Patches are 32 x 32 pixels, and a new patch starts every 16 pixels (stride 16), across and down, over the whole image. How many patches are there?

- `"300"`
- `"600"`
- `"1131"`
- `"1200"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "300"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/56_measurement_recipe
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Resolution: a width in pixels
Write `width_in_pixels(width_mm, mm_per_pixel)`.
- Return `width_mm / mm_per_pixel` as a float. Do not cut or round it to a whole number.
- Expected: `width_in_pixels(0.3, 0.1)` gives about `3.0` (in floating point 2.9999999999999996). `width_in_pixels(8.0, 0.1)` gives `80.0`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The measurement recipe"). Write only Step 1.

Context: A measurement recipe for a camera image of a panel: aligned 640 x 480 pixel image, calibration 0.1 mm per pixel, 32 x 32 pixel patches with a stride of 16 pixels that must cover the whole panel, and a crack candidate rule: contrast = background - local >= 3. Brightness is on a 0 to 10 scale. Step 1 converts a physical width into pixels with the calibration.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def width_in_pixels(width_mm, mm_per_pixel):
    """Return the width in pixels: width_mm / mm_per_pixel, as a float (not cut to a whole number)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `width_in_pixels(width_mm, mm_per_pixel)`.
- Return `width_mm / mm_per_pixel` as a float. Do not cut or round it to a whole number.
- Expected: `width_in_pixels(0.3, 0.1)` gives about `3.0` (in floating point 2.9999999999999996). `width_in_pixels(8.0, 0.1)` gives `80.0`.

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

Do not use int(): int(2.9999999999999996) is 2.
</details>

### Step 2. Patches that cover the whole panel
Write `patch_starts(length, patch, stride)`.
- Return the list of start positions of the patches along one side of the image.
- Starts are 0, stride, 2 * stride, ... as long as `start + patch <= length` (the patch lies inside the image).
- If the last of these patches ends before the edge, add one more start at `length - patch`, so that the whole length is covered.
- Expected: `patch_starts(640, 32, 16)` gives 39 starts, 0 to 608. `patch_starts(100, 32, 16)` gives `[0, 16, 32, 48, 64, 68]`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The measurement recipe"). Write only Step 2.

Context: A measurement recipe for a camera image of a panel: aligned 640 x 480 pixel image, calibration 0.1 mm per pixel, 32 x 32 pixel patches with a stride of 16 pixels that must cover the whole panel, and a crack candidate rule: contrast = background - local >= 3. Brightness is on a 0 to 10 scale. Step 2 places the patches along one side so that no part of the panel is left out.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def patch_starts(length, patch, stride):
    """Return the start positions of the patches along one side. They must cover the whole length:
    0, stride, 2 * stride, ... while start + patch <= length, plus one last patch at length - patch if needed."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `patch_starts(length, patch, stride)`.
- Return the list of start positions of the patches along one side of the image.
- Starts are 0, stride, 2 * stride, ... as long as `start + patch <= length` (the patch lies inside the image).
- If the last of these patches ends before the edge, add one more start at `length - patch`, so that the whole length is covered.
- Expected: `patch_starts(640, 32, 16)` gives 39 starts, 0 to 608. `patch_starts(100, 32, 16)` gives `[0, 16, 32, 48, 64, 68]`.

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

The last start whose patch still fits is length - patch. `range()` stops before its end value, so its end must be one more than that.
</details>

<details><summary>Hint 2</summary>

Then test: does the last patch end at the edge (start + patch == length)? If not, add length - patch.
</details>

### Step 3. The crack candidate rule
Write `is_candidate(local, background, min_contrast)`.
- A crack is darker than the surface around it. contrast = background - local.
- Return `True` when the contrast is at least `min_contrast` (>=), else `False`.
- Expected with min_contrast 3: crack (local 2, background 7) gives `True`; shadow (3, 7) gives `True`; scratch mark (5, 7) gives `False`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The measurement recipe"). Write only Step 3.

Context: A measurement recipe for a camera image of a panel: aligned 640 x 480 pixel image, calibration 0.1 mm per pixel, 32 x 32 pixel patches with a stride of 16 pixels that must cover the whole panel, and a crack candidate rule: contrast = background - local >= 3. Brightness is on a 0 to 10 scale. Step 3 writes the rule that selects crack candidates.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def is_candidate(local, background, min_contrast):
    """Return True when contrast = background - local is at least min_contrast."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `is_candidate(local, background, min_contrast)`.
- A crack is darker than the surface around it. contrast = background - local.
- Return `True` when the contrast is at least `min_contrast` (>=), else `False`.
- Expected with min_contrast 3: crack (local 2, background 7) gives `True`; shadow (3, 7) gives `True`; scratch mark (5, 7) gives `False`.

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

One comparison, returned directly.
</details>

<details><summary>Hint 2</summary>

Do not use abs(): a place brighter than the background is not a dark line.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
The measurement recipe
Image 640 x 480 pixels, 0.1 mm per pixel, patches 32 x 32, stride 16

Part 1. Resolution: a crack of 0.3 mm is 3.0 pixels wide.
  Three pixels do not guarantee detection: blur and contrast still matter.

Part 2. Patches over the whole panel
  across: 39 starts, first [0, 16, 32], last 608 (ends at 640 of 640)
  down:   29 starts, first [0, 16, 32], last 448 (ends at 480 of 480)
  patches: 39 x 29 = 1131
  overlap of neighbours: 16 of 32 pixels = 50%

Part 3. Crack candidate rule: contrast = background - local >= 3
  crack        local 2, background 7, contrast 5: candidate
  shadow       local 3, background 7, contrast 4: candidate
  scratch mark local 5, background 7, contrast 2: not a candidate
  A candidate is evidence for review. The inspection gives the true label.

Your prediction (number of patches): (not written)
Result: 1131
```
Read Part 1: 0.3 mm is 3.0 pixels at 0.1 mm per pixel. Part 2: 39 x 29 = 1131 patches; the last patch ends exactly at 640 and at 480, so the whole panel is covered with 50% overlap. Part 3: the crack and the shadow both pass contrast >= 3: the rule finds candidates, not confirmed defects.

Your prediction and the result: 1131 patches: 39 starts across (0, 16, ..., 608) x 29 starts down (0, 16, ..., 448). 300 would be patches without overlap (stride 32). 1200 = 40 x 30 would put patches outside the image.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that makes sure the patches reach the edge of the panel. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Without full coverage, a defect near the edge could lie in no patch at all. The recipe covers the whole panel; it never uses a crop chosen around a known test defect.
   </details>

2. The shadow passes the rule contrast >= 3. Does this mean that the panel has a crack?
   - a) Yes. The rule identifies the true defect label.
   - b) No. The rule finds candidate evidence. The inspection supplies the label.
   - c) Yes, if the contrast is 4 or more.
   - d) No, because shadows have no contrast.

   <details><summary>Answer</summary>

   b) A threshold measures evidence. Seams, scratches and shadows can pass it too. The model is trained and checked against inspected labels.
   </details>

3. When are the recipe settings (calibration, patch size, stride, candidate rule) chosen?
   - a) After the final test, so they fit the test panels.
   - b) On training and validation data. Then the recipe is frozen and applied unchanged to the final test.
   - c) They are changed for every panel.
   - d) Only after the model is released.

   <details><summary>Answer</summary>

   b) The recipe is part of the procedure. If it is changed after looking at test panels, the test is no longer an independent check.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Look at Part 2 of its output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The patches overlap too much.
   - b) range stops one stride too early: the last patch ends at 624 of 640 and at 464 of 480, so a strip at the right and bottom edges is never inspected.
   - c) Patches lie outside the image.
   - d) The crack width in pixels is wrong.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 39: `return list(range(0, length - patch, stride))`. b) range(0, 608, 16) does not include 608. Without the last start, the last 16 pixels on each side lie in no patch. A chip on the bottom edge would never be measured. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Remove the overlap: in the given numbers, set `STRIDE = 32`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed in Part 2?
- a) Nothing.
- b) 20 x 15 = 300 patches and 0% overlap. A short crack that lies across a patch border is now split between two patches.
- c) The panel is no longer covered.
- d) There are more patches.

<details><summary>Answer</summary>

b) With stride 32 the patches touch but do not overlap. The whole panel is still covered, but a defect on a border is cut in two, and each half may look too weak. With 50% overlap, a small defect lies fully inside at least one patch.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is the measurement recipe written down and frozen before models are compared? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The recipe decides what the model can see, so if calibration, patches or the candidate rule changed between runs or after looking at the test, a difference in the results could come from the measurement and not from the model.

- [ ] I said that the recipe decides what evidence the model receives.
- [ ] I said that the settings are chosen on training and validation data, then frozen.
- [ ] I said that changing them between runs or after the test makes comparisons unfair.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
