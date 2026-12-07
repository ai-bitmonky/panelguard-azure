# Count the training labels before you discuss imbalance

The saved six-feature model was trained on 32 records in three trays. You count the labels that the inspector recorded: overall, as shares, and per tray. The result is 14 accepted and 18 damaged. The claim '20 accepted / 12 damaged' was made from the tray descriptions, not from the labels.

Time: 6 to 7 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Label**: the inspector's recorded answer for one record. 0 = accepted, 1 = damaged.
- **Class**: all records with the same label. This card has two classes.
- **Share**: the count of one class divided by the number of all records.
- **Imbalance**: the two classes have very different counts. You can only say this after you count.

## 1. Predict (before you write code)
Tray 1 has 12 records of earlier brightness and contrast cases. Tray 2 has 8 additional accepted surfaces. Tray 3 has 12 local-defect records (4 cracks, 4 chips, 4 texture defects). How many of the 32 training records are labelled damaged?

- `"12"`
- `"18"`
- `"20"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "12"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/66_count_training_labels
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Count the recorded labels
Write `count_labels(records)`.
- `records` is a list of dicts with the keys `id`, `tray` and `label` (0 = accepted, 1 = damaged).
- Return a dict `{0: number of records with label 0, 1: number of records with label 1}`.
- Both keys must be in the dict, also when a class has no records (then its value is 0).
- Count only the labels. Do not use the tray.
- Expected for the 32 training records: `{0: 14, 1: 18}`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Count the training labels"). Write only Step 1.

Context: A metal panel inspection model was trained on 32 records (R401 to R432) in three trays. Each record is a dict with the keys id, tray and label. label 0 = accepted, 1 = damaged (the inspector's record). Step 1 counts the accepted and damaged training records from the labels.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def count_labels(records):
    """Return a dict {0: number of accepted records, 1: number of damaged records}."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `count_labels(records)`.
- `records` is a list of dicts with the keys `id`, `tray` and `label` (0 = accepted, 1 = damaged).
- Return a dict `{0: number of records with label 0, 1: number of records with label 1}`.
- Both keys must be in the dict, also when a class has no records (then its value is 0).
- Count only the labels. Do not use the tray.
- Expected for the 32 training records: `{0: 14, 1: 18}`.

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

Start with a dict that has both keys, 0 and 1, each with the count 0.
</details>

<details><summary>Hint 2</summary>

In the loop, the label of the record is the key: add 1 to the count under that key.
</details>

### Step 2. The share of each class
Write `class_shares(counts)`.
- Input: a dict `{0: accepted, 1: damaged}` like the result of Step 1.
- Return a tuple `(share accepted, share damaged)`. Each share is the count of the class divided by the number of all records.
- Return fractions between 0 and 1, not percents. Do not round.
- Expected for `{0: 14, 1: 18}`: `(0.4375, 0.5625)`, which the program prints as 43.75% and 56.25%.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Count the training labels"). Write only Step 2.

Context: A metal panel inspection model was trained on 32 records (R401 to R432) in three trays. Each record is a dict with the keys id, tray and label. label 0 = accepted, 1 = damaged (the inspector's record). Step 2 turns the two class counts into shares of all records.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def class_shares(counts):
    """Return (share accepted, share damaged) as fractions of all records."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `class_shares(counts)`.
- Input: a dict `{0: accepted, 1: damaged}` like the result of Step 1.
- Return a tuple `(share accepted, share damaged)`. Each share is the count of the class divided by the number of all records.
- Return fractions between 0 and 1, not percents. Do not round.
- Expected for `{0: 14, 1: 18}`: `(0.4375, 0.5625)`, which the program prints as 43.75% and 56.25%.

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

The total is the sum of the two counts.
</details>

<details><summary>Hint 2</summary>

Return two divisions, separated by a comma.
</details>

### Step 3. Count each tray separately
Write `counts_by_tray(records)`.
- Return a dict: tray number -> `{0: accepted, 1: damaged}` for the records of that tray.
- Each tray needs its own new count dict. Both keys 0 and 1 must be in it.
- Expected for the training records: tray 1 `{0: 6, 1: 6}`, tray 2 `{0: 8, 1: 0}`, tray 3 `{0: 0, 1: 12}`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Count the training labels"). Write only Step 3.

Context: A metal panel inspection model was trained on 32 records (R401 to R432) in three trays. Each record is a dict with the keys id, tray and label. label 0 = accepted, 1 = damaged (the inspector's record). Step 3 counts the labels per tray, to see where the damaged records are.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def counts_by_tray(records):
    """Return a dict {tray: {0: accepted, 1: damaged}} with one separate count per tray."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `counts_by_tray(records)`.
- Return a dict: tray number -> `{0: accepted, 1: damaged}` for the records of that tray.
- Each tray needs its own new count dict. Both keys 0 and 1 must be in it.
- Expected for the training records: tray 1 `{0: 6, 1: 6}`, tray 2 `{0: 8, 1: 0}`, tray 3 `{0: 0, 1: 12}`.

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

When a tray is not yet a key of the result, add it with a new dict that has both labels, 0 and 1, each with the count 0.
</details>

<details><summary>Hint 2</summary>

Do not use `dict.fromkeys(..., {0: 0, 1: 0})`: it puts the same dict object under every key.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Training-label count, R401 to R432
tray  records  accepted  damaged
   1       12         6        6
   2        8         8        0
   3       12         0       12
total      32        14       18

Shares: 43.75% accepted, 56.25% damaged

Your prediction (damaged records): (not written)
Result: 18 damaged and 14 accepted. The claim '20 accepted / 12 damaged' is wrong.
```
Read the tray table. Tray 1 has 6 accepted and 6 damaged records, tray 2 has 8 accepted, tray 3 has 12 damaged. The totals are 14 and 18: 43.75% accepted and 56.25% damaged. This training set is not a rare-defect set. Rare defects are a different question: how many damaged panels arrive in the operating stream.

Your prediction and the result: 18 are damaged and 14 are accepted. Tray 1 is not all accepted: it has 6 accepted and 6 damaged records. The answer 12 counts only tray 3, as the claim '20 accepted / 12 damaged' did.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 1 that counts the records of a label. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. The count uses the record's own label. This is why the count does not depend on what a tray is called.
   </details>

2. Why was the count '20 accepted / 12 damaged' wrong?
   - a) The labels were wrong.
   - b) It assumed that tray 1 was all accepted. Tray 1 has 6 damaged records.
   - c) Tray 2 has damaged records.
   - d) The total is not 32.

   <details><summary>Answer</summary>

   b) 20 = 12 (tray 1) + 8 (tray 2) treats all of tray 1 as accepted. The labels say 6 of tray 1 are damaged, so the correct count is 14 accepted and 18 damaged.
   </details>

3. Does this training set have rare defects?
   - a) Yes, defects are always rare.
   - b) No. 56.25% of the training records are damaged.
   - c) Yes, because tray 2 has no defects.
   - d) It cannot be known.

   <details><summary>Answer</summary>

   b) Count first. Here damaged records are the larger class. A stream with 990 accepted and 10 damaged panels asks a different question.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The total count is wrong.
   - b) All trays share one count dict, so every tray shows the totals 14 and 18.
   - c) Tray 3 is missing.
   - d) The shares are swapped.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 50: `result = dict.fromkeys(trays, {0: 0, 1: 0})`. b) dict.fromkeys puts the same dict object under every key. Each record adds to that one dict, so all three trays print 14 accepted and 18 damaged. The totals are still right, so the mistake is easy to miss. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
The inspector corrects one label in tray 2: the last record R420 is damaged. Set `TRAY_2_LABELS = [0, 0, 0, 0, 0, 0, 0, 1]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Only tray 2: 7 accepted and 1 damaged.
- b) Tray 2 and the totals: 13 accepted and 19 damaged, 40.62% and 59.38%.
- c) All three trays.
- d) Nothing, because tray 2 is described as accepted.

<details><summary>Answer</summary>

b) The counts follow the labels, not the tray description. One changed label moves one record from accepted to damaged in tray 2 and in the totals: 13 / 32 = 40.625% and 19 / 32 = 59.375% (printed as 40.62% and 59.38%). Tray 1 and tray 3 do not change.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why do you count the labels before you say that a training set is imbalanced? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Imbalance is a statement about the class counts, and the counts come only from the recorded labels, so a description of a tray or a guess can give a wrong count, as '20 accepted / 12 damaged' did here.

- [ ] I said that imbalance means different class counts.
- [ ] I said that the counts must come from the recorded labels.
- [ ] I said that descriptions or guesses can give a wrong count.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
