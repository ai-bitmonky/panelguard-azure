# Split the physical panels, not their photographs

One physical panel can have several photographs: view A, view B, later also augmented copies. You group the photos by their panel id, give every photo the split of its panel, and write a check that finds leakage: one physical panel with photos in more than one split.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Physical panel**: one real panel with one panel id, for example P101.
- **Photo**: one image of a panel. One panel can have several photos (view A, view B).
- **Split**: the set that a record belongs to: train, validation or test.
- **Train**: adjusts w and b. Validation: chooses the settings and the cutoff. Test: judges the frozen procedure.
- **Leakage**: one physical panel has photos in more than one split. Then the test contains a panel that the model already knows.

## 1. Predict (before you write code)
A tool splits the photos, not the panels. It puts view A of P101 into train and view B of P101 into test. Can the two views of P101 be placed in different splits?

- `"yes"`: Yes, because they are two different photos.
- `"no"`: No, because they show the same physical panel.

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/05_split_by_panel
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Group the photos by physical panel
Write `group_by_panel(photos)`.
- Input: `photos`, a list of dicts with the keys `"photo"`, `"panel"` and `"view"`.
- Return a dict: panel id -> list of the photo ids of that panel, in the order of `photos`.
- Expected with the given photos: `{"P101": ["IMG-1", "IMG-2"], "P201": ["IMG-3"], "P301": ["IMG-4", "IMG-5"]}`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Split by physical panel"). Write only Step 1.

Context: A list of photos of inspected panels. Each photo is a dict with the keys "photo" (the photo id), "panel" (the panel id of the physical panel) and "view". One physical panel can have several photos. Each physical panel must be in exactly one split: train, validation or test. Step 1 groups the photo ids by the panel id of their physical panel.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def group_by_panel(photos):
    """Return a dict: panel id -> list of the photo ids of that panel, in the order of photos."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `group_by_panel(photos)`.
- Input: `photos`, a list of dicts with the keys `"photo"`, `"panel"` and `"view"`.
- Return a dict: panel id -> list of the photo ids of that panel, in the order of `photos`.
- Expected with the given photos: `{"P101": ["IMG-1", "IMG-2"], "P201": ["IMG-3"], "P301": ["IMG-4", "IMG-5"]}`.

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

Start with an empty dict. For each photo, add its photo id to the list of its panel.
</details>

<details><summary>Hint 2</summary>

`groups.setdefault(panel_id, [])` returns the list of the panel and creates it the first time. Do not replace the list: append to it.
</details>

### Step 2. Every photo gets the split of its panel
Write `assign_splits(photos, split_of_panel)`.
- `split_of_panel`: a dict panel id -> split, for example `{"P101": "train", ...}`.
- Return a dict: photo id -> split. The split of a photo is the split of its panel.
- Expected: `IMG-1` and `IMG-2` (both P101) get `"train"`, `IMG-3` gets `"validation"`, `IMG-4` and `IMG-5` get `"test"`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Split by physical panel"). Write only Step 2.

Context: A list of photos of inspected panels. Each photo is a dict with the keys "photo" (the photo id), "panel" (the panel id of the physical panel) and "view". One physical panel can have several photos. Each physical panel must be in exactly one split: train, validation or test. Step 2 gives every photo the split of its physical panel, so all views of a panel stay together.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def assign_splits(photos, split_of_panel):
    """Return a dict: photo id -> split. Every photo gets the split of its physical panel."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `assign_splits(photos, split_of_panel)`.
- `split_of_panel`: a dict panel id -> split, for example `{"P101": "train", ...}`.
- Return a dict: photo id -> split. The split of a photo is the split of its panel.
- Expected: `IMG-1` and `IMG-2` (both P101) get `"train"`, `IMG-3` gets `"validation"`, `IMG-4` and `IMG-5` get `"test"`.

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

Look up the split with the panel id of the photo, not with the photo id.
</details>

<details><summary>Hint 2</summary>

One loop over `photos` is enough. The key of the result is the photo id; the value is the split of its panel.
</details>

### Step 3. Find leakage: one panel in two splits
Write `leaked_panels(photos, photo_splits)`.
- `photo_splits`: a dict photo id -> split. It can come from any tool, also from a tool that split the photos and not the panels.
- Return the sorted list of the panel ids whose photos are in more than one split. Any two different splits count: train and validation, train and test, validation and test.
- Use `group_by_panel` from Step 1 to get the photos of each panel.
- Expected: with the split from Step 2, `[]`. With `PHOTO_SHUFFLE_SPLIT`, `["P101"]`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Split by physical panel"). Write only Step 3.

Context: A list of photos of inspected panels. Each photo is a dict with the keys "photo" (the photo id), "panel" (the panel id of the physical panel) and "view". One physical panel can have several photos. Each physical panel must be in exactly one split: train, validation or test. Step 3 checks any photo split for leakage.

The file already has these lines (outside Step 3):
```python
def group_by_panel(photos): ...  # Step 1: returns {panel id: [photo ids]}
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def leaked_panels(photos, photo_splits):
    """Return the sorted panel ids whose photos are in more than one split."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `leaked_panels(photos, photo_splits)`.
- `photo_splits`: a dict photo id -> split. It can come from any tool, also from a tool that split the photos and not the panels.
- Return the sorted list of the panel ids whose photos are in more than one split. Any two different splits count: train and validation, train and test, validation and test.
- Use `group_by_panel` from Step 1 to get the photos of each panel.
- Expected: with the split from Step 2, `[]`. With `PHOTO_SHUFFLE_SPLIT`, `["P101"]`.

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

For each panel, make the set of the splits of its photos. A set keeps each split only once.
</details>

<details><summary>Hint 2</summary>

A panel leaks when its set of splits has more than one element. Return `sorted(...)` of these panel ids.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Split the physical panels, not their photographs

Part 1. Photos grouped by physical panel
P101: IMG-1, IMG-2
P201: IMG-3
P301: IMG-4, IMG-5

Part 2. Split by panel (your assign_splits)
photo  panel  view  split
IMG-1  P101   A     train
IMG-2  P101   B     train
IMG-3  P201   A     validation
IMG-4  P301   A     test
IMG-5  P301   B     test
Leaked panels: none

Part 3. Split by photo (the other tool)
photo  panel  view  split
IMG-1  P101   A     train
IMG-2  P101   B     test
IMG-3  P201   A     validation
IMG-4  P301   A     test
IMG-5  P301   B     test
Leaked panels: P101

Your prediction: (not written)
Result: P101 in two splits is leakage, so the answer is no.
```
Read Parts 1 to 3 of the output. Part 2 splits by panel: both photos of P101 are in train, both photos of P301 are in test, and no panel leaks. Part 3 uses the photo split of a tool: P101 has one photo in train and one in test, so it leaks.

Your prediction and the result: No. Both views show the same physical panel P101. When view A is in train and view B is in test, the test contains a panel that the model already saw in training. Your check in Part 3 reports P101 as leaked. Keep all views and later augmented copies of a panel together.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that decides the split of one photo. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The split is looked up with the panel id. So every photo of one panel gets the same split, and a split by panel cannot leak.
   </details>

2. Later P101 gets a third photo: an augmented copy of view A (rotated). Into how many different splits can the three photos of P101 go?
   - a) 1
   - b) 2
   - c) 3
   - d) Any number, because the copy is a new photo.

   <details><summary>Answer</summary>

   a) All photos of one physical panel go into one split, also augmented copies. Your assign_splits does this, because it uses the panel id of each photo.
   </details>

3. In PHOTO_SHUFFLE_SPLIT no photo is in two splits. Why is it still leakage?
   - a) Because the test set is too small.
   - b) Because the test contains a photo of a physical panel that the model saw in training.
   - c) Because validation has only one photo.
   - d) It is not leakage.

   <details><summary>Answer</summary>

   b) Two photos of one panel look very similar. The model can recognise the panel instead of judging the surface. The test result is then better than it will be on new panels.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and prints the same output for the given photos. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) A panel with photos only in train is reported as leaked.
   - b) A panel with photos in train and validation is not reported. Only train plus test counts as leakage here.
   - c) The photos are grouped by view instead of by panel.
   - d) The list of leaked panels is not sorted.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 58: `if "train" in splits and "test" in splits:`. b) Any two splits leak: a panel in train and validation makes the validation result too good, and the cutoff is then chosen on a familiar panel. The given photo split happens to have only a train/test leak, so the output is the same. The check of Step 3 uses a train/validation leak and finds it.
</details>

## 5. Change one thing and compare
Move P101 to validation: in the given numbers, set `"P101": "validation"` in `SPLIT_OF_PANEL`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Only IMG-1 moves to validation, so P101 leaks.
- b) IMG-1 and IMG-2 both move to validation. Part 2 still has no leaked panel.
- c) Part 3 changes too.
- d) Nothing, because the split is fixed.

<details><summary>Answer</summary>

b) Both photos of P101 follow their panel. A split made per panel moves all views together, so it cannot leak. Part 3 does not change, because it uses the split of the other tool.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why do we split the physical panels and not the photos? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Photos of the same physical panel are almost the same data, so when they are in different splits the test contains a panel that the model already saw, and the test result is better than the result on new panels.

- [ ] I said that photos of one panel are almost the same data.
- [ ] I said that a split by photo puts a known panel into the test (leakage).
- [ ] I said that leakage makes the test result look better than it is on new panels.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
