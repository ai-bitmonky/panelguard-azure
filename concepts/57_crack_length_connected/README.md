# Look across the surface for a connected thin line: crack length L in mm

A camera image of the whole panel P306 has been turned into a thin-line mask: '#' marks a crack-like pixel. You find the neighbours of a pixel, group the '#' pixels into connected lines, and convert the longest line into a length: L = 80 pixels x 0.1 mm per pixel = 8 mm. A diagonal step still connects two pixels of one crack.

Time: 8 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Mask**: the image as rows of text. '#' = a crack-like pixel, '.' = background.
- **Neighbours (8-connected)**: the up to 8 pixels around a pixel, including the 4 diagonal ones.
- **Connected line**: a group of '#' pixels where you can walk from any pixel to any other through neighbours.
- **L**: the length of the longest connected crack-like line, in mm. For a traced line one pixel wide, its length in pixels is its number of pixels.

## 1. Predict (before you write code)
The traced crack line on P306 has 80 pixels. The calibration is 0.1 mm per pixel. What is the crack length L?

- `"0.8 mm"`
- `"8 mm"`
- `"80 mm"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.8 mm"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/57_crack_length_connected
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The 8 neighbours of a pixel
Write `neighbours(r, c, rows, cols)`.
- Return the list of the positions `(row, col)` around `(r, c)`: `(r + dr, c + dc)` for dr and dc in -1, 0, 1, except (0, 0) itself.
- Keep only positions inside the image: 0 <= row < rows and 0 <= col < cols.
- Diagonal positions count: a thin crack often steps diagonally.
- Expected: a pixel inside the image has 8 neighbours. The corner pixel (0, 0) has 3.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Crack length from a connected thin line"). Write only Step 1.

Context: A thin-line mask of the whole panel P306 is a list of strings, one per image row: '#' = crack-like pixel, '.' = background. The calibration is 0.1 mm per pixel. Pixels that touch at a side or at a corner belong to the same line (8-connected). Step 1 lists the neighbours of one pixel, diagonals included.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def neighbours(r, c, rows, cols):
    """Return the list of the (row, col) positions around (r, c) inside the image: up to 8, diagonals included."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `neighbours(r, c, rows, cols)`.
- Return the list of the positions `(row, col)` around `(r, c)`: `(r + dr, c + dc)` for dr and dc in -1, 0, 1, except (0, 0) itself.
- Keep only positions inside the image: 0 <= row < rows and 0 <= col < cols.
- Diagonal positions count: a thin crack often steps diagonally.
- Expected: a pixel inside the image has 8 neighbours. The corner pixel (0, 0) has 3.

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

Two loops over (-1, 0, 1), one for the row step and one for the column step.
</details>

<details><summary>Hint 2</summary>

Skip (0, 0), and skip positions with a row or column outside the image.
</details>

### Step 2. Group the crack pixels into connected lines
Write `line_sizes(mask)`.
- Input: the mask, a list of strings of equal length. `mask[r][c]` is '#' or '.'.
- Group the '#' pixels: two '#' pixels are in the same line when you can walk from one to the other through neighbours (Step 1) that are all '#'.
- Return the list of the line sizes (number of pixels), largest first.
- Expected for MASK: `[80, 12, 1, 1, 1]`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Crack length from a connected thin line"). Write only Step 2.

Context: A thin-line mask of the whole panel P306 is a list of strings, one per image row: '#' = crack-like pixel, '.' = background. The calibration is 0.1 mm per pixel. Pixels that touch at a side or at a corner belong to the same line (8-connected). Step 2 finds the connected lines in the mask. It may use neighbours from Step 1, which is already in the file.

The file already has these lines (outside Step 2):
```python
def neighbours(r, c, rows, cols):
    """Return the list of the (row, col) positions around (r, c) inside the image: up to 8, diagonals included."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def line_sizes(mask):
    """Group the '#' pixels into connected lines (through neighbours). Return the sizes, largest first."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `line_sizes(mask)`.
- Input: the mask, a list of strings of equal length. `mask[r][c]` is '#' or '.'.
- Group the '#' pixels: two '#' pixels are in the same line when you can walk from one to the other through neighbours (Step 1) that are all '#'.
- Return the list of the line sizes (number of pixels), largest first.
- Expected for MASK: `[80, 12, 1, 1, 1]`.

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

Keep a set `seen`. For each '#' pixel not in seen: start a new line with a to-do list [(r, c)], and take pixels from the list until it is empty.
</details>

<details><summary>Hint 2</summary>

For each pixel you take, add its '#' neighbours that are not seen yet to seen and to the to-do list. Count the pixels you take.
</details>

### Step 3. L in mm
Write `crack_length_mm(sizes, mm_per_pixel)`.
- Input: the sizes from Step 2 and the calibration.
- Return L = the largest size x mm_per_pixel. Only the longest line counts. Return 0.0 for an empty list.
- Expected for MASK: 80 x 0.1 = `8.0` mm (in floating point about 8.000000000000002).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Crack length from a connected thin line"). Write only Step 3.

Context: A thin-line mask of the whole panel P306 is a list of strings, one per image row: '#' = crack-like pixel, '.' = background. The calibration is 0.1 mm per pixel. Pixels that touch at a side or at a corner belong to the same line (8-connected). Step 3 converts the longest line into a length in mm.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def crack_length_mm(sizes, mm_per_pixel):
    """Return L: the size of the longest line (pixels) times mm_per_pixel. Return 0.0 when there is no line."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `crack_length_mm(sizes, mm_per_pixel)`.
- Input: the sizes from Step 2 and the calibration.
- Return L = the largest size x mm_per_pixel. Only the longest line counts. Return 0.0 for an empty list.
- Expected for MASK: 80 x 0.1 = `8.0` mm (in floating point about 8.000000000000002).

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

`max(sizes)` is the longest line.
</details>

<details><summary>Hint 2</summary>

A length uses mm per pixel once: pixels x 0.1.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Crack length from a connected thin line
Mask 16 x 64 pixels, 95 crack-like pixels, 0.1 mm per pixel
Neighbours of pixel (6, 4): [(5, 3), (5, 4), (5, 5), (6, 3), (6, 5), (7, 3), (7, 4), (7, 5)]

Connected lines (pixels, largest first): [80, 12, 1, 1, 1]
L = 80 pixels x 0.1 mm = 8.0 mm

Other lines: a straight 12-pixel mark (1.2 mm) and single pixels (noise).
A scratch or a seam can also form a line: line contrast and shape checks are still needed.

Your prediction: (not written)
Result: L = 8.0 mm
```
Read the output: pixel (6, 4) has 8 neighbours. The mask has 95 crack-like pixels in 5 lines: [80, 12, 1, 1, 1]. The crack is the line of 80 pixels, so L = 8.0 mm. It needs the diagonal neighbours: the crack steps diagonally many times.

Your prediction and the result: L = 80 pixels x 0.1 mm = 8 mm. The mask also has a straight 12-pixel mark (1.2 mm) and single noise pixels; they are separate lines and do not add to L.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that makes the diagonal pixels neighbours too. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. With dr and dc both in -1, 0, 1, the four corner positions are included. A one-pixel-wide crack that steps diagonally stays one connected line.
   </details>

2. The largest line in a mask is a straight mark of 12 pixels along a machining seam. Is it a crack?
   - a) Yes. Every connected line is a crack.
   - b) Not necessarily. Seams and scratches can resemble cracks; line contrast and shape checks are needed, and the inspector gives the label.
   - c) No, because 12 pixels is too short.
   - d) Yes, if it is the longest line.

   <details><summary>Answer</summary>

   b) L measures the longest crack-like candidate. It is evidence for the model, not a confirmed defect.
   </details>

3. Why is the whole panel imaged, and not only the two sample spots?
   - a) To make the image larger.
   - b) Because the crack on P306 is far from the two spots. The spot readings never contain it.
   - c) Because the spots are too bright.
   - d) To save computing time.

   <details><summary>Answer</summary>

   b) P306 had the same spot readings as the accepted P302. Only evidence from the whole surface can show the crack. Inspect the full region, not a location chosen by hand.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error, but it reports a much shorter crack. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The calibration.
   - b) Only the 4 side neighbours are used. Every diagonal step cuts the crack, so the 80-pixel crack breaks into short pieces and the straight 12-pixel mark looks like the longest line: L = 1.2 mm.
   - c) Pixels outside the image are used.
   - d) The lines are sorted the wrong way.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 43: `for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):`. b) The docstring says up to 8 neighbours, diagonals included. With 4 neighbours a thin diagonal crack falls apart, and the measured L becomes the length of a straight mark. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Make a one-pixel gap in the crack: in MASK, row 6 (the 7th string), change the '#' at column 31 (the 32nd character) to '.'. In the browser, "Make the change for me" does it. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What happens to L?
- a) Nothing: one pixel does not matter.
- b) The crack splits into two lines of 40 and 39 pixels, so L falls from 8.0 mm to 4.0 mm.
- c) L becomes 7.9 mm.
- d) L becomes 1.2 mm.

<details><summary>Answer</summary>

b) L measures the longest CONNECTED line. A one-pixel gap from blur or low contrast cuts the crack in two, and L halves. This is why a recipe can also use a fragmentation-tolerant length summary, chosen on training and validation data.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must diagonal pixels count as neighbours when you measure a thin crack? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A crack one pixel wide often continues to a pixel that touches only at a corner, so with only side neighbours the crack breaks into short pieces and L is far too small.

- [ ] I said that a thin crack steps diagonally.
- [ ] I said that side neighbours alone break the crack into pieces.
- [ ] I said that L would then be too small.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
