# Contrast h = |s1 - s2| and direction d = s1 - s2 recover what the mean hides

The mean f = (s1 + s2) / 2 gives P201, P202, P204 and P205 the same input. You add two features from the same two readings: the contrast h = |s1 - s2| and the signed direction d = s1 - s2. Then you show that f and d give back both readings. The three features describe the two readings; they are not new sensors.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **f**: the mean of the two readings, (s1 + s2) / 2.
- **h**: the contrast magnitude, |s1 - s2|. It is never negative.
- **d**: the signed direction, s1 - s2 (first reading minus second reading). It can be negative.
- **Input of the model**: the values that the model receives for one panel, here (f, h, d).

## 1. Predict (before you write code)
P201 has the readings (2, 4) and is accepted. P205 has the readings (4, 2) and is damaged. Which of the features f = (s1 + s2) / 2, h = |s1 - s2| and d = s1 - s2 are different for these two panels?

- `"f"`: f only
- `"h"`: h only
- `"d"`: d only
- `"none"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "f"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/49_contrast_and_direction
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Contrast h = |s1 - s2|
Write `contrast(s1, s2)`.
- Return the contrast magnitude `h = |s1 - s2|`, the size of the difference between the two readings. It is never negative.
- Expected: P201 (2, 4) gives `2`, P204 (1, 5) gives `4`, P205 (4, 2) gives `2`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Contrast and direction"). Write only Step 1.

Context: Each validation panel has two brightness readings (s1, s2). The mean f = (s1 + s2) / 2 is the same (3.0) for four panels with different labels. Two more features are made from the same two readings: the contrast h and the direction d. Step 1 measures how different the two readings are, without the sign.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def contrast(s1, s2):
    """Return the contrast magnitude h = |s1 - s2|."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `contrast(s1, s2)`.
- Return the contrast magnitude `h = |s1 - s2|`, the size of the difference between the two readings. It is never negative.
- Expected: P201 (2, 4) gives `2`, P204 (1, 5) gives `4`, P205 (4, 2) gives `2`.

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

Python has `abs()` for the absolute value.
</details>

<details><summary>Hint 2</summary>

(2, 4) and (4, 2) must give the same h = 2.
</details>

### Step 2. Direction d = s1 - s2
Write `direction(s1, s2)`.
- Return the signed direction `d = s1 - s2`: the first reading minus the second reading. Keep the sign.
- Expected: P201 (2, 4) gives `-2`, P204 (1, 5) gives `-4`, P205 (4, 2) gives `+2`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Contrast and direction"). Write only Step 2.

Context: Each validation panel has two brightness readings (s1, s2). The mean f = (s1 + s2) / 2 is the same (3.0) for four panels with different labels. Two more features are made from the same two readings: the contrast h and the direction d. Step 2 measures which reading is brighter, with the sign.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def direction(s1, s2):
    """Return the signed direction d = s1 - s2 (first reading minus second reading)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `direction(s1, s2)`.
- Return the signed direction `d = s1 - s2`: the first reading minus the second reading. Keep the sign.
- Expected: P201 (2, 4) gives `-2`, P204 (1, 5) gives `-4`, P205 (4, 2) gives `+2`.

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

Do not use abs() here: the sign is the information that h does not have.
</details>

<details><summary>Hint 2</summary>

(2, 4) and (4, 2) must give different values: -2 and +2.
</details>

### Step 3. Get both readings back from f and d
Write `readings_from(f, d)`.
- Inputs: the mean `f = (s1 + s2) / 2` and the direction `d = s1 - s2`.
- Return the tuple `(s1, s2)`: `s1 = f + d / 2` and `s2 = f - d / 2`.
- Expected: `readings_from(3.0, -2.0)` gives `(2.0, 4.0)` (P201). `readings_from(3.0, 2.0)` gives `(4.0, 2.0)` (P205).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Contrast and direction"). Write only Step 3.

Context: Each validation panel has two brightness readings (s1, s2). The mean f = (s1 + s2) / 2 is the same (3.0) for four panels with different labels. Two more features are made from the same two readings: the contrast h and the direction d. Step 3 shows that f and d keep all the information of the two readings.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def readings_from(f, d):
    """Return the two readings (s1, s2) from the mean f and the direction d."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `readings_from(f, d)`.
- Inputs: the mean `f = (s1 + s2) / 2` and the direction `d = s1 - s2`.
- Return the tuple `(s1, s2)`: `s1 = f + d / 2` and `s2 = f - d / 2`.
- Expected: `readings_from(3.0, -2.0)` gives `(2.0, 4.0)` (P201). `readings_from(3.0, 2.0)` gives `(4.0, 2.0)` (P205).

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

Add the two equations f = (s1 + s2) / 2 and d / 2 = (s1 - s2) / 2: you get s1.
</details>

<details><summary>Hint 2</summary>

Check with P201: f = 3, d = -2 gives s1 = 3 - 1 = 2 and s2 = 3 + 1 = 4.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Contrast and direction
panel  readings      f    h     d  label  readings from f and d
P201   (2, 4)      3.0  2.0  -2.0      0  (2, 4)
P202   (2.5, 3.5)  3.0  1.0  -1.0      0  (2.5, 3.5)
P203   (2, 2)      2.0  0.0   0.0      0  (2, 2)
P204   (1, 5)      3.0  4.0  -4.0      1  (1, 5)
P205   (4, 2)      3.0  2.0   2.0      1  (4, 2)
P206   (5.5, 2.5)  4.0  3.0   3.0      1  (5.5, 2.5)

The model receives f, h, d. Panels with the same input and different labels:
  none: every accepted panel has a different input from every damaged panel

Your prediction for P201 and P205: (not written)
Result: different features: d
```
Read the table: P201, P202, P204 and P205 all have f = 3.0, but h and d differ. P201 (h 2, d -2) and P205 (h 2, d +2) differ only in d. P201 and P204 differ in h (2 and 4). The last column gives back the original readings from f and d. With (f, h, d) no accepted panel has the same input as a damaged one.

Your prediction and the result: Only d is different: P201 has d = -2 and P205 has d = +2. Both have f = 3 and h = 2. Only the direction tells the model that the bright reading is the first one on P205.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that keeps the sign of the difference. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Only d keeps the sign. Without it, (2, 4) and (4, 2) look the same, and P201 (accepted) and P205 (damaged) collide again.
   </details>

2. Are f, h and d three independent sensor observations?
   - a) Yes. Each one adds a new measurement of the panel.
   - b) No. They are three descriptions of the same two readings. f and d give back both readings.
   - c) Yes, because h and d have different values.
   - d) No, because h is always equal to d.

   <details><summary>Answer</summary>

   b) Your Step 3 rebuilds (s1, s2) from f and d. So h = |d| adds no new information about the panel. It adds a different description that a linear score can use: the size of the difference without its sign.
   </details>

3. Why can the model now give P201 and P204 different scores?
   - a) Because their means are different.
   - b) Because their inputs differ: h is 2 for P201 and 4 for P204 (and d is -2 and -4).
   - c) Because the model sees the labels.
   - d) Because the cutoff changed.

   <details><summary>Answer</summary>

   b) Different inputs can get different scores. Training must still learn which differences predict damage. The features only make the differences visible.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Look at the end of its output: one collision is still there. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The contrast h becomes negative.
   - b) d loses its sign, so d = h. P201 (2, 4) and P205 (4, 2) get the same input (3, 2, 2) and collide.
   - c) The mean f is wrong.
   - d) Nothing: the same panels are reported.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 45: `return abs(s1 - s2)  # signed difference`. b) The docstring says d keeps the sign. With abs(), d is a copy of h, and the direction is lost. P201 and P205 get the same input again, so no model can separate them. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Give the model only f and h: in the given numbers, set `USE = ("f", "h")`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed at the end?
- a) Nothing: f and h separate all panels.
- b) P201 (accepted) and P205 (damaged) have the same input again: (3, 2).
- c) P201 and P204 collide again.
- d) All four f = 3 panels collide again.

<details><summary>Answer</summary>

b) Without d, the model cannot tell (2, 4) from (4, 2). The contrast h separates P201 from P204, but only the direction d separates P201 from P205. Each feature keeps a different clue.
</details>

Then put the old value back.

## 6. Explain it in your own words
What does d = s1 - s2 keep that h = |s1 - s2| loses? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

d keeps the sign, so it says which of the two readings is brighter, and this separates P201 (2, 4) from P205 (4, 2), which have the same f = 3 and the same h = 2.

- [ ] I said that d keeps the sign and h does not.
- [ ] I said that the sign says which reading is brighter.
- [ ] I used P201 and P205 (same f and h, different d) as the example.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
