# One training record: a computed feature and a recorded label, joined by the panel id

You turn two logs into training records. The sensor log gives the readings, and you compute the feature from them. The inspector log gives the label, which the inspector recorded independently. The panel id joins the two logs. A panel without a recorded label gets no training record.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Reading**: one measured brightness value at a fixed spot of the panel (s1, s2).
- **Feature (f)**: one number computed from the readings. Here it is the mean of the readings.
- **Label (y)**: the inspector's recorded answer. 0 = accepted, 1 = damaged. The model does not compute it.
- **Training record**: one panel id with its feature f and its label y.
- **Panel id**: the name of one physical panel, for example P101. It joins the two logs.

## 1. Predict (before you write code)
The sensor log has four panels: P101, P102, P103 and P104. The inspector log has labels for P103, P101 and P102, in this order. P104 is not inspected yet. How many training records will the program make?

- `"3"`: 3 records
- `"4"`: 4 records

Write your answer into `starter.py`, for example `MY_PREDICTION = "3"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/04_training_record
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Feature: the mean of the readings
Write `feature(readings)`.
- Input: `readings`, a tuple of numbers, for example `(1, 3)`.
- Return the mean of all readings, as a float. The mean is the sum of the readings divided by the number of readings.
- It must work for any number of readings: `(2, 4, 9)` gives `5.0`.
- Expected: P101 `(1, 3)` gives `2.0`, P104 `(4, 4)` gives `4.0`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One training record"). Write only Step 1.

Context: Two logs describe the same panels. The sensor log has the panel id and the readings. The inspector log has the panel id and the label (0 = accepted, 1 = damaged), in the inspector's own order. A training record pairs the feature, computed from the readings, with the label recorded by the inspector. Step 1 turns the readings of one panel into one number, the feature f.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def feature(readings):
    """Return the mean of all readings in the tuple, as a float."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `feature(readings)`.
- Input: `readings`, a tuple of numbers, for example `(1, 3)`.
- Return the mean of all readings, as a float. The mean is the sum of the readings divided by the number of readings.
- It must work for any number of readings: `(2, 4, 9)` gives `5.0`.
- Expected: P101 `(1, 3)` gives `2.0`, P104 `(4, 4)` gives `4.0`.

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

Python has `sum()` for the sum of a tuple and `len()` for the number of items in it.
</details>

<details><summary>Hint 2</summary>

Use normal division `/`. Integer division `//` drops the .5: the mean of `(1, 2)` is 1.5, not 1.
</details>

### Step 2. One record: computed feature, recorded label
Write `make_record(panel_id, readings, label)`.
- Return a dict with exactly three keys: `"panel"`, `"f"` and `"y"`.
- `"panel"`: the parameter `panel_id`.
- `"f"`: the feature of `readings`. Call `feature` from Step 1.
- `"y"`: the parameter `label`, unchanged. Do not compute y from f: a panel with a high f can have the label 0.
- Expected: `make_record("P101", (1, 3), 0)` returns `{"panel": "P101", "f": 2.0, "y": 0}`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One training record"). Write only Step 2.

Context: Two logs describe the same panels. The sensor log has the panel id and the readings. The inspector log has the panel id and the label (0 = accepted, 1 = damaged), in the inspector's own order. A training record pairs the feature, computed from the readings, with the label recorded by the inspector. Step 2 builds one training record from a panel id, its readings and its recorded label.

The file already has these lines (outside Step 2):
```python
def feature(readings): ...  # Step 1: returns the mean of the readings
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def make_record(panel_id, readings, label):
    """Return one training record: {"panel": panel_id, "f": the feature, "y": the label}."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `make_record(panel_id, readings, label)`.
- Return a dict with exactly three keys: `"panel"`, `"f"` and `"y"`.
- `"panel"`: the parameter `panel_id`.
- `"f"`: the feature of `readings`. Call `feature` from Step 1.
- `"y"`: the parameter `label`, unchanged. Do not compute y from f: a panel with a high f can have the label 0.
- Expected: `make_record("P101", (1, 3), 0)` returns `{"panel": "P101", "f": 2.0, "y": 0}`.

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

The record keeps the label exactly as the inspector recorded it. Only f is computed.
</details>

<details><summary>Hint 2</summary>

One return statement with a dict literal is enough. It has the three keys panel, f and y.
</details>

### Step 3. Join the two logs by the panel id
Write `make_records(sensor_log, inspector_log)`.
- `sensor_log`: a list of `(panel_id, readings)` pairs. `inspector_log`: a list of `(panel_id, label)` pairs. The two lists can have different orders and different lengths.
- For each panel in `sensor_log`, find its label in `inspector_log` by the panel id. Do not use the position in the list.
- A panel without a label in `inspector_log` gets no record. A label for a panel that is not in `sensor_log` is not used.
- Return a list of records made with `make_record` from Step 2, in the order of `sensor_log`.
- Expected with the given logs: 3 records, P101 (f 2.0, y 0), P102 (f 3.0, y 0), P103 (f 4.0, y 1). P104 gets no record.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("One training record"). Write only Step 3.

Context: Two logs describe the same panels. The sensor log has the panel id and the readings. The inspector log has the panel id and the label (0 = accepted, 1 = damaged), in the inspector's own order. A training record pairs the feature, computed from the readings, with the label recorded by the inspector. Step 3 joins the sensor log and the inspector log into the list of training records.

The file already has these lines (outside Step 3):
```python
def make_record(panel_id, readings, label): ...  # Step 2: returns {"panel", "f", "y"}
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def make_records(sensor_log, inspector_log):
    """Return the records of all panels that have a label, in the order of the sensor log."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `make_records(sensor_log, inspector_log)`.
- `sensor_log`: a list of `(panel_id, readings)` pairs. `inspector_log`: a list of `(panel_id, label)` pairs. The two lists can have different orders and different lengths.
- For each panel in `sensor_log`, find its label in `inspector_log` by the panel id. Do not use the position in the list.
- A panel without a label in `inspector_log` gets no record. A label for a panel that is not in `sensor_log` is not used.
- Return a list of records made with `make_record` from Step 2, in the order of `sensor_log`.
- Expected with the given logs: 3 records, P101 (f 2.0, y 0), P102 (f 3.0, y 0), P103 (f 4.0, y 1). P104 gets no record.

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

Turn the inspector log into a dict from panel id to label: `dict()` makes one from a list of pairs. Then the order of the inspector log does not matter.
</details>

<details><summary>Hint 2</summary>

Loop over `sensor_log`. Use `in` to test if the panel id has a label before you make the record.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
One training record per panel

Part 1. Sensor log: the feature is computed from the readings.
panel  readings     f
P101   (1, 3)     2.0
P102   (2, 4)     3.0
P103   (3, 5)     4.0
P104   (4, 4)     4.0

Part 2. Training records: feature f + label y recorded by the inspector.
panel     f  y
P101    2.0  0
P102    3.0  0
P103    4.0  1
P104: no recorded label, so no training record.

Your prediction: (not written)
Result: 3 training records
```
Read Part 1 and Part 2 of the output. Part 1 has a feature for all four panels, because the feature comes from the readings. Part 2 has only the three panels with a recorded label. P103 has y = 1 although it is first in the inspector log: the panel id found its label, not the position.

Your prediction and the result: The program makes 3 records: P101, P102 and P103. P104 has readings, so its feature f = 4.0 can be computed. But P104 has no recorded label, and the program does not guess a label. A training record needs both parts.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that finds the label of a panel. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. The panel id is the key. The label is found by the panel id, so the order of the inspector log does not matter.
   </details>

2. Your make_record gets the readings (5, 5) and the label 0. What is y in the record?
   - a) 1, because f = 5.0 is high.
   - b) 0, because y is the recorded label, copied unchanged.
   - c) None, because the model has not decided yet.
   - d) It depends on w and b.

   <details><summary>Answer</summary>

   b) y is the inspector's answer. The record copies it. The feature f = 5.0 does not change it. The model never computes the label.
   </details>

3. The inspector log lists P103 first. Why does P101 still get the label 0?
   - a) Because Python sorts the list.
   - b) Because the label is found by the panel id, not by the position.
   - c) Because P101 is first in the sensor log.
   - d) Because the label 0 is the default.

   <details><summary>Answer</summary>

   b) The two logs are written independently, in different orders. Only the panel id says which label belongs to which readings.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and makes 3 records. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) P104 gets a training record.
   - b) Each panel gets the label at the same position in the inspector log. P101 gets the label 1 of P103.
   - c) The feature f is computed wrongly.
   - d) Nothing, because both logs have three or more entries.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 53: `for (panel_id, readings), (_, label) in zip(sensor_log, inspector_log):`. b) zip pairs the two lists by position. The inspector log has its own order, so P101 gets the label of P103 (1) and P103 gets the label of P102 (0). Two of the three records are wrong. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
The inspector now checks P104 and finds a defect. In the given numbers, activate the line for P104 in `INSPECTOR_LOG`: it becomes `("P104", 1),`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) P104 now has a training record with f = 4.0 and y = 1. The other records stay the same.
- b) Every label moves one place down.
- c) The feature of P104 changes.
- d) Nothing, because P104 is last in the inspector log.

<details><summary>Answer</summary>

a) The new label is at the end of the inspector log, but the panel id finds it. P104 gets a record. f = 4.0 is the same as before: the label does not change the feature.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must the label come from the inspector and not from the feature? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The label is the answer that the inspector recorded independently, and the model learns to predict it from the feature, so a label computed from the feature would contain only our own rule and not the real result of the inspection.

- [ ] I said that the inspector records the label independently.
- [ ] I said that the model learns to predict the label from the feature.
- [ ] I said that a label computed from the feature would not add real information.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
