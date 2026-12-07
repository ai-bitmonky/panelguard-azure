# Different averages can still hide the difference: the collision at f = 3

The revised validation set has six panels P201 to P206 with the means 2, 3 and 4. You group the panels by their feature f, count the labels in each group, and find the f values that hold both labels. Four panels share f = 3: two accepted and two damaged. A model that sees only f must treat them alike.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Feature f**: the mean of the two readings, f = (s1 + s2) / 2.
- **Label y**: the inspector's answer. 0 = accepted, 1 = damaged.
- **Collision**: panels with the same input value but different labels.
- **Gate**: the release targets. Here recall = 100% and false positives FP <= 1, both together.

## 1. Predict (before you write code)
In the revised validation set, the means are 2, 3 and 4. P201 (2, 4) is accepted and P204 (1, 5) is damaged. Can a model that sees only f give P201 and P204 different decisions?

- `"yes"`: Yes, because the means are not all the same now.
- `"no"`: No.

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/45_same_mean_collision
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Group the panels by f
Write `group_by_feature(panels)`.
- Input: a list of panel dicts with the keys `"id"`, `"readings"` and `"label"`.
- Return a dict. Key: the feature f of a panel, from the given function `feature(readings)`. Value: the list of the ids of all panels with this f, in the order of the input list.
- Expected for PANELS: `{3.0: ['P201', 'P202', 'P204', 'P205'], 2.0: ['P203'], 4.0: ['P206']}`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Same mean, different labels"). Write only Step 1.

Context: Six validation panels P201 to P206. Each panel has two readings (s1, s2) and an inspector label y (0 = accepted, 1 = damaged). The model sees only the feature f = (s1 + s2) / 2, not the panel id. The given function feature(readings) returns f as a float. Step 1 groups the panels by the only value that the model sees: f.

The file already has these lines (outside Step 1):
```python
PANELS = [{"id": "P201", "readings": (2, 4), "label": 0}, ...]  # six panels

def feature(readings):
    """Return the mean of the readings, as a float."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def group_by_feature(panels):
    """Return a dict: feature value f -> list of the panel ids with this f, in the order of the panels."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `group_by_feature(panels)`.
- Input: a list of panel dicts with the keys `"id"`, `"readings"` and `"label"`.
- Return a dict. Key: the feature f of a panel, from the given function `feature(readings)`. Value: the list of the ids of all panels with this f, in the order of the input list.
- Expected for PANELS: `{3.0: ['P201', 'P202', 'P204', 'P205'], 2.0: ['P203'], 4.0: ['P206']}`.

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

Start with an empty dict. For each panel, compute f, then append the id to the list for f.
</details>

<details><summary>Hint 2</summary>

`groups.setdefault(f, [])` returns the list for f and creates an empty one when f is new.
</details>

### Step 2. Count the labels in each f group
Write `label_counts(panels)`.
- Return a dict. Key: the feature f. Value: a tuple `(accepted, damaged)`: the number of panels with this f and label 0, and the number with this f and label 1.
- Expected for PANELS: `{3.0: (2, 2), 2.0: (1, 0), 4.0: (0, 1)}`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Same mean, different labels"). Write only Step 2.

Context: Six validation panels P201 to P206. Each panel has two readings (s1, s2) and an inspector label y (0 = accepted, 1 = damaged). The model sees only the feature f = (s1 + s2) / 2, not the panel id. The given function feature(readings) returns f as a float. Step 2 counts the inspector labels inside each f group.

The file already has these lines (outside Step 2):
```python
PANELS = [{"id": "P201", "readings": (2, 4), "label": 0}, ...]  # six panels

def feature(readings):
    """Return the mean of the readings, as a float."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def label_counts(panels):
    """Return a dict: feature value f -> (number of accepted panels, number of damaged panels)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `label_counts(panels)`.
- Return a dict. Key: the feature f. Value: a tuple `(accepted, damaged)`: the number of panels with this f and label 0, and the number with this f and label 1.
- Expected for PANELS: `{3.0: (2, 2), 2.0: (1, 0), 4.0: (0, 1)}`.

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

Get the counts so far for f, with (0, 0) when f is new (`.get()` of a dict takes a default value). Add 1 to one of the two, then store the pair again.
</details>

<details><summary>Hint 2</summary>

Label 0 = accepted, label 1 = damaged. The first number of the pair is the accepted count.
</details>

### Step 3. Find the f values with both labels
Write `colliding_features(counts)`.
- Input: a dict like the one from Step 2: f -> (accepted, damaged).
- Return the sorted list of the f values that have at least one accepted panel AND at least one damaged panel.
- Expected for the counts of PANELS: `[3.0]`. For `{5.0: (1, 1), 1.0: (3, 0)}`: `[5.0]`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Same mean, different labels"). Write only Step 3.

Context: Six validation panels P201 to P206. Each panel has two readings (s1, s2) and an inspector label y (0 = accepted, 1 = damaged). The model sees only the feature f = (s1 + s2) / 2, not the panel id. The given function feature(readings) returns f as a float. Step 3 finds the collisions: f values that hold both labels.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def colliding_features(counts):
    """Return the sorted list of the f values that have at least one accepted AND at least one damaged panel."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `colliding_features(counts)`.
- Input: a dict like the one from Step 2: f -> (accepted, damaged).
- Return the sorted list of the f values that have at least one accepted panel AND at least one damaged panel.
- Expected for the counts of PANELS: `[3.0]`. For `{5.0: (1, 1), 1.0: (3, 0)}`: `[5.0]`.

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

"At least one" means the count is greater than 0.
</details>

<details><summary>Hint 2</summary>

Loop over `counts.items()`. Each item is `(f, (accepted, damaged))`.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Same mean, different labels
panel  readings      f  label
P201   (2, 4)      3.0  0
P202   (2.5, 3.5)  3.0  0
P203   (2, 2)      2.0  0
P204   (1, 5)      3.0  1
P205   (4, 2)      3.0  1
P206   (5.5, 2.5)  4.0  1

Part 1. What the model sees: one group per value of f
   f  panels                      accepted  damaged
 2.0  P203                               1        0
 3.0  P201, P202, P204, P205             2        2
 4.0  P206                               0        1

Part 2. Collisions: one f value, both labels
  f = 3.0: 4 panels get the same score: P201, P202, P204, P205

Your prediction (different decisions for P201 and P204 possible?): (not written)
Result: P201 and P204 both have f = 3.0. Same input, so the same decision: no.
```
Read Part 1: the group f = 3.0 has four panels, 2 accepted and 2 damaged. Part 2 shows that this is the only collision. The groups f = 2.0 and f = 4.0 have one label each, but one collision is enough to block the gate: recall 100% AND FP <= 1.

Your prediction and the result: No. P201 and P204 both have f = 3.0. The model sees f, not the panel id, so the same f gives the same score and the same decision. Four panels share f = 3: two accepted and two damaged.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that decides if an f value is a collision. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. An f value is a collision when its group has at least one accepted and at least one damaged panel. Any rule that uses only f must give both panels the same decision, so one of them is wrong.
   </details>

2. P201 and P204 have different readings: (2, 4) and (1, 5). Why does the model still give them the same score?
   - a) Because their labels are different.
   - b) Because the model receives only f = 3.0 for both. It does not see the readings or the panel id.
   - c) Because the weight w is too small.
   - d) Because the cutoff is 0.50.

   <details><summary>Answer</summary>

   b) The feature f is the only input of the model. Different readings with the same mean become the same input. No weight, bias or cutoff can separate two equal inputs.
   </details>

3. Must all six means be equal to block the gate (recall 100% AND FP <= 1)?
   - a) Yes. Otherwise a cutoff can separate the panels.
   - b) No. The four tied panels at f = 3 are enough: 2 damaged and 2 accepted get the same decision.
   - c) Yes, because P203 and P206 also need the same mean.
   - d) No, because the gate does not use the labels.

   <details><summary>Answer</summary>

   b) If the four panels at f = 3 are reviewed, FP >= 2. If they are not reviewed, P204 and P205 are missed, so recall is at most 1/3. One collision blocks the gate.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and prints the same output as your program for these six panels. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Nothing. The output is the same, so the code is right.
   - b) A group with exactly 1 accepted and 1 damaged panel is not reported, although it is a collision.
   - c) The group f = 3.0 is not reported.
   - d) Panels without a collision are reported.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 62: `if accepted > 1 and damaged > 1`. b) The docstring says "at least one" of each label, which is > 0. The code asks for at least two. For these six panels the f = 3 group has 2 and 2, so the output is the same. Two panels with the same f and different labels would be missed. The check of Step 3 tests such a group and finds it.
</details>

## 5. Change one thing and compare
Move one damaged panel away from f = 3: change the readings of P204 from (1, 5) to (2, 5). Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. Is the collision gone?
- a) Yes. No f value has both labels now.
- b) No. f = 3.0 still has P201, P202 (accepted) and P205 (damaged). P204 is alone at f = 3.5.
- c) No. Now f = 3.5 is a collision too.
- d) Yes, because P204 is the only damaged panel at f = 3.

<details><summary>Answer</summary>

b) P204 now has f = 3.5, a group with one label. But P205 still shares f = 3.0 with two accepted panels, so the collision stays. As long as one damaged and one accepted panel share an f value, a model that sees only f gets one of them wrong.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can a model that sees only the mean f not separate P201 from P204? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Both panels have f = 3.0, and the model receives only f, so they get the same score and the same decision, although P201 is accepted and P204 is damaged.

- [ ] I said that both panels have the same f = 3.0.
- [ ] I said that the model receives only f, not the readings or the panel id.
- [ ] I said that the same input gives the same score and the same decision.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
