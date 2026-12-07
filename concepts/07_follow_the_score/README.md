# Follow one number through the calculation: f, then w * f, then z = w * f + b

You follow panel P101 through the score calculation, one operation at a time. The feature f = 2 is multiplied by the weight w = 0.50. Then the bias b = -1.25 is added. The raw score is z = -0.25. Then you use the same functions for all three panels.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **s1, s2**: the brightness at two fixed spots of the panel (two readings).
- **Feature (f)**: the average brightness, f = (s1 + s2) / 2.
- **Weight (w)**: the number that multiplies f. Given here: w = 0.50.
- **Weighted contribution (wf)**: w * f.
- **Bias (b)**: the number added to wf. Given here: b = -1.25.
- **Raw score (z)**: z = wf + b = w * f + b.

## 1. Predict (before you write code)
Panel P101 has s1 = 1 and s2 = 3. The model uses w = 0.50 and b = -1.25. What value of f is multiplied by w, and what is the final raw score z?

- `"A"`: f = 2 and z = -0.25
- `"B"`: f = 4 and z = 0.75
- `"C"`: f = 2 and z = 2.25
- `"D"`: f = 3 and z = 0.25

Write your answer into `starter.py`, for example `MY_PREDICTION = "A"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/07_follow_the_score
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Weighted contribution: wf = w * f
Write `weighted(f, w)`.
- Inputs: the feature `f` and the weight `w`.
- Return `w * f`, as a float. Do not round.
- Use the parameter `w`, not `W` from the top of the file.
- Expected for P101: `weighted(2.0, 0.50)` returns `1.0`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Follow the score"). Write only Step 1.

Context: A small panel-inspection model with one feature. The feature f is the mean of the two readings s1 and s2 of a panel. The model multiplies f by a weight w and adds a bias b: z = w * f + b. The same w and b are used for every panel. The file already has feature(readings), which returns the mean. Step 1 computes the weighted contribution of the feature.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def weighted(f, w):
    """Return the weighted contribution wf = w * f."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `weighted(f, w)`.
- Inputs: the feature `f` and the weight `w`.
- Return `w * f`, as a float. Do not round.
- Use the parameter `w`, not `W` from the top of the file.
- Expected for P101: `weighted(2.0, 0.50)` returns `1.0`.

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

The weight multiplies the feature. Nothing is added in this step.
</details>

<details><summary>Hint 2</summary>

The function needs one line: return the product of the two parameters. Do not use W from the top of the file.
</details>

### Step 2. Raw score: z = wf + b
Write `score(f, w, b)`.
- Inputs: the feature `f`, the weight `w` and the bias `b`.
- Return `z = w * f + b`, as a float. Use `weighted(f, w)` from Step 1 for the first term. Do not round.
- Use the parameters `w` and `b`, not `W` and `B` from the top of the file. The checks call the function with other numbers.
- Expected for P101: `score(2.0, 0.50, -1.25)` returns `-0.25`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Follow the score"). Write only Step 2.

Context: A small panel-inspection model with one feature. The feature f is the mean of the two readings s1 and s2 of a panel. The model multiplies f by a weight w and adds a bias b: z = w * f + b. The same w and b are used for every panel. The file already has feature(readings), which returns the mean. Step 2 adds the bias to the weighted contribution.

The file already has these lines (outside Step 2):
```python
def weighted(f, w): ...  # Step 1: returns w * f
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def score(f, w, b):
    """Return the raw score z = w * f + b."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `score(f, w, b)`.
- Inputs: the feature `f`, the weight `w` and the bias `b`.
- Return `z = w * f + b`, as a float. Use `weighted(f, w)` from Step 1 for the first term. Do not round.
- Use the parameters `w` and `b`, not `W` and `B` from the top of the file. The checks call the function with other numbers.
- Expected for P101: `score(2.0, 0.50, -1.25)` returns `-0.25`.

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

b is already negative here. Add it: `1.0 + (-1.25) = -0.25`.
</details>

<details><summary>Hint 2</summary>

Use the parameters of the function. `W` and `B` at the top of the file are only the numbers of this example.
</details>

### Step 3. The trace: every intermediate value of one panel
Write `trace(readings, w, b)`.
- Return a list of three `(name, value)` pairs, in this order: `("f", f)`, `("wf", wf)`, `("z", z)`.
- Compute f with the given `feature(readings)`, wf with Step 1 and z with Step 2. Do not round.
- Expected for P101 `(1, 3)` with w = 0.50, b = -1.25: `[("f", 2.0), ("wf", 1.0), ("z", -0.25)]`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Follow the score"). Write only Step 3.

Context: A small panel-inspection model with one feature. The feature f is the mean of the two readings s1 and s2 of a panel. The model multiplies f by a weight w and adds a bias b: z = w * f + b. The same w and b are used for every panel. The file already has feature(readings), which returns the mean. Step 3 returns all intermediate values of one panel, so that each number can be followed.

The file already has these lines (outside Step 3):
```python
def feature(readings): ...  # given: returns the mean of the readings
def weighted(f, w): ...      # Step 1
def score(f, w, b): ...      # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def trace(readings, w, b):
    """Return [("f", f), ("wf", wf), ("z", z)] for one panel."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `trace(readings, w, b)`.
- Return a list of three `(name, value)` pairs, in this order: `("f", f)`, `("wf", wf)`, `("z", z)`.
- Compute f with the given `feature(readings)`, wf with Step 1 and z with Step 2. Do not round.
- Expected for P101 `(1, 3)` with w = 0.50, b = -1.25: `[("f", 2.0), ("wf", 1.0), ("z", -0.25)]`.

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

Compute f first. Then use f for both wf and z.
</details>

<details><summary>Hint 2</summary>

Each pair is a tuple: the name as a text, then the value. The list has the three pairs in the order f, wf, z.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Follow the score
Input (panel P101): s1 = 1, s2 = 3, w = 0.50, b = -1.25

Part 1. One operation at a time for P101
1  f  = (s1 + s2) / 2 = (1 + 3) / 2 = 2.00
2  wf = w * f = 0.50 * 2.00 = 1.00
3  z  = wf + b = 1.00 + (-1.25) = -0.25

Part 2. The same w and b for all three panels (your trace)
panel  readings      f     wf      z
P101   (1, 3)     2.00   1.00  -0.25
P102   (2, 4)     3.00   1.50   0.25
P103   (3, 5)     4.00   2.00   0.75

Your prediction: (not written)
Result: f = 2 is multiplied by w, and z = -0.25
```
Read Part 1 and Part 2 of the output. Part 1 shows each operation for P101: f = 2.00, wf = 1.00, z = -0.25. Part 2 uses the same w and b for all three panels. Only f changes from panel to panel.

Your prediction and the result: A. f = (1 + 3) / 2 = 2 is the number that w multiplies: wf = 0.50 * 2 = 1. Then z = 1 + (-1.25) = -0.25. B uses the sum instead of the mean. C subtracts the bias. D uses the numbers of P102.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that adds the bias. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The bias is added after the multiplication. b is the same for every panel, so it moves every score by the same amount.
   </details>

2. Your score function gets f = 4, w = 2 and b = 1. What does it return?
   - a) 9.0
   - b) 6.0
   - c) 10.0
   - d) -0.25

   <details><summary>Answer</summary>

   a) z = w * f + b = 2 * 4 + 1 = 9. 10.0 would be w * (f + b): the bias is not multiplied by the weight.
   </details>

3. Why must score use its parameters w and b, and not W and B from the top of the file?
   - a) Because Python does not allow capital letters.
   - b) Because the same function must work for other values of w and b. Training changes them.
   - c) Because W and B are rounded.
   - d) It makes no difference.

   <details><summary>Answer</summary>

   b) W and B are only the starting numbers of this example. Training changes w and b, and other cards call score with other values. A function that reads W and B gives the right result only for this one example.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and prints the same output. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Nothing, because the output is the same.
   - b) score ignores its parameters w and b and always uses W = 0.50 and B = -1.25. With other values of w or b it returns a wrong score.
   - c) The feature f is computed wrongly.
   - d) The score is rounded.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 41: `return weighted(f, W) + B`. b) The output is the same only because the program calls score with W and B. Training changes w and b, and then this score function still returns the old score. The check of Step 2 calls score with other numbers and finds it.
</details>

## 5. Change one thing and compare
Double the weight: in the given numbers, set `W = 1.00`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs of Part 1. What changed?
- a) f changes from 2 to 4.
- b) wf changes from 1.00 to 2.00, and z rises by 1.00 to 0.75. f stays 2.
- c) Only z changes.
- d) The bias changes.

<details><summary>Answer</summary>

b) f comes from the readings, so it does not change. wf = 1.00 * 2 = 2.00. z = 2.00 - 1.25 = 0.75. The score rose by f * 0.50 = 1.00, because w rose by 0.50.
</details>

Then put the old value back.

## 6. Explain it in your own words
In z = w * f + b, which number comes from the panel and which numbers are parameters? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

f comes from the panel, because it is the mean of the measured readings, and w and b are parameters: they are the same for every panel and training changes them.

- [ ] I said that f is computed from the measured readings.
- [ ] I said that w and b are the same for every panel.
- [ ] I said that training changes w and b, not f.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
