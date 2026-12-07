# Count the four outcomes before you judge inspection quality: recall, precision, accuracy and a gate

A ledger of ten panels has, for each panel, the action (REVIEW or NO REVIEW) and the inspector label. You turn each pair into one of four outcomes, count them, compute recall, precision and accuracy, and apply a quality gate with two limits. Review is the positive action.

Time: 8 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Positive action**: REVIEW (the panel is sent for review). Negative action: NO REVIEW.
- **TP (true positive)**: damaged and reviewed. FP (false positive): accepted but reviewed, a false alarm.
- **FN (false negative)**: damaged but not reviewed, a missed defect. TN (true negative): accepted and not reviewed.
- **Recall**: TP / (TP + FN). Of the actual defects, the share that was caught.
- **Precision**: TP / (TP + FP). Of the reviewed panels, the share that was damaged.
- **Accuracy**: (TP + TN) / all panels.
- **Gate**: limits that we set before we compare candidates, here at most 0 missed defects and at most 1 false alarm. Both limits must hold.

## 1. Predict (before you write code)
In the ten-panel ledger the model caught all 3 defects (recall 100%), but it also sent 2 accepted panels for review. The gate allows at most 0 missed defects and at most 1 false alarm. Is 100% recall enough to pass this gate?

- `"yes"`: Yes
- `"no"`: No

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/11_four_outcomes
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One pair -> one of four outcomes
Write `outcome(action, label)`.
- Inputs: the action (`"REVIEW"` or `"NO REVIEW"`) and the label (1 = damaged, 0 = accepted).
- Return `"TP"` for REVIEW and label 1, `"FP"` for REVIEW and label 0, `"TN"` for NO REVIEW and label 0, `"FN"` for NO REVIEW and label 1.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Four outcomes and a gate"). Write only Step 1.

Context: A ledger of inspected panels. Each entry is a pair (action, label): the action is "REVIEW" or "NO REVIEW", the label is 1 (damaged) or 0 (accepted). REVIEW is the positive action. The four outcomes are TP (REVIEW, 1), FP (REVIEW, 0), TN (NO REVIEW, 0) and FN (NO REVIEW, 1). Step 1 names the outcome of one panel.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def outcome(action, label):
    """Return "TP", "FP", "TN" or "FN" for one action and its inspector label."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `outcome(action, label)`.
- Inputs: the action (`"REVIEW"` or `"NO REVIEW"`) and the label (1 = damaged, 0 = accepted).
- Return `"TP"` for REVIEW and label 1, `"FP"` for REVIEW and label 0, `"TN"` for NO REVIEW and label 0, `"FN"` for NO REVIEW and label 1.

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

The second letter is the action: P for REVIEW, N for NO REVIEW. The first letter says if the action was right (T) or wrong (F).
</details>

<details><summary>Hint 2</summary>

Test the action first. Inside each case, the label decides between the two texts.
</details>

### Step 2. Count the four outcomes
Write `count_outcomes(ledger)`.
- `ledger`: a list of `(action, label)` pairs.
- Return a dict with exactly the four keys `"TP"`, `"FP"`, `"FN"`, `"TN"`. Each value is the number of pairs with that outcome. A count can be 0: the key is still there.
- Use `outcome` from Step 1.
- Expected for the given ledger: `{"TP": 3, "FP": 2, "FN": 0, "TN": 5}`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Four outcomes and a gate"). Write only Step 2.

Context: A ledger of inspected panels. Each entry is a pair (action, label): the action is "REVIEW" or "NO REVIEW", the label is 1 (damaged) or 0 (accepted). REVIEW is the positive action. The four outcomes are TP (REVIEW, 1), FP (REVIEW, 0), TN (NO REVIEW, 0) and FN (NO REVIEW, 1). Step 2 counts the outcomes of the whole ledger.

The file already has these lines (outside Step 2):
```python
def outcome(action, label): ...  # Step 1: returns "TP", "FP", "TN" or "FN"
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def count_outcomes(ledger):
    """Return {"TP": n, "FP": n, "FN": n, "TN": n} for the (action, label) pairs."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `count_outcomes(ledger)`.
- `ledger`: a list of `(action, label)` pairs.
- Return a dict with exactly the four keys `"TP"`, `"FP"`, `"FN"`, `"TN"`. Each value is the number of pairs with that outcome. A count can be 0: the key is still there.
- Use `outcome` from Step 1.
- Expected for the given ledger: `{"TP": 3, "FP": 2, "FN": 0, "TN": 5}`.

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

Start with a dict that has all four outcomes as keys, each with the count 0, so that an outcome that never happens still shows 0.
</details>

<details><summary>Hint 2</summary>

Unpack each pair into the action and the label in the loop header. outcome from Step 1 gives the key to add 1 to.
</details>

### Step 3. Recall, precision and accuracy
Write `metrics(counts)`.
- `counts`: a dict with the keys `"TP"`, `"FP"`, `"FN"`, `"TN"`.
- Return a dict with three keys, each a number from 0 to 1 (not a percent):
- `"recall"` = TP / (TP + FN)
- `"precision"` = TP / (TP + FP)
- `"accuracy"` = (TP + TN) / (TP + FP + FN + TN)
- You may assume TP + FN > 0 and TP + FP > 0.
- Expected for the given ledger: recall `1.0`, precision `0.6`, accuracy `0.8`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Four outcomes and a gate"). Write only Step 3.

Context: A ledger of inspected panels. Each entry is a pair (action, label): the action is "REVIEW" or "NO REVIEW", the label is 1 (damaged) or 0 (accepted). REVIEW is the positive action. The four outcomes are TP (REVIEW, 1), FP (REVIEW, 0), TN (NO REVIEW, 0) and FN (NO REVIEW, 1). Step 3 computes the three quality numbers from the four counts.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def metrics(counts):
    """Return {"recall", "precision", "accuracy"}, each a number from 0 to 1."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `metrics(counts)`.
- `counts`: a dict with the keys `"TP"`, `"FP"`, `"FN"`, `"TN"`.
- Return a dict with three keys, each a number from 0 to 1 (not a percent):
- `"recall"` = TP / (TP + FN)
- `"precision"` = TP / (TP + FP)
- `"accuracy"` = (TP + TN) / (TP + FP + FN + TN)
- You may assume TP + FN > 0 and TP + FP > 0.
- Expected for the given ledger: recall `1.0`, precision `0.6`, accuracy `0.8`.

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

Recall looks at the damaged panels (TP and FN). Precision looks at the reviewed panels (TP and FP).
</details>

<details><summary>Hint 2</summary>

Accuracy divides by the number of all panels: the sum of the four counts, not the number 10.
</details>

### Step 4. The gate: both limits must hold
Write `gate(counts, max_fn, max_fp)`.
- Return `"PASS"` when FN <= max_fn and also FP <= max_fp. Otherwise return `"HOLD"`.
- Expected for the given ledger with max_fn = 0 and max_fp = 1: `"HOLD"`, because FP = 2.

<details><summary>Prompt for Copilot (Step 4)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Four outcomes and a gate"). Write only Step 4.

Context: A ledger of inspected panels. Each entry is a pair (action, label): the action is "REVIEW" or "NO REVIEW", the label is 1 (damaged) or 0 (accepted). REVIEW is the positive action. The four outcomes are TP (REVIEW, 1), FP (REVIEW, 0), TN (NO REVIEW, 0) and FN (NO REVIEW, 1). Step 4 applies the quality gate. The limits are set before candidates are compared.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def gate(counts, max_fn, max_fp):
    """Return "PASS" when FN <= max_fn and FP <= max_fp, else "HOLD"."""
    raise NotImplementedError("Step 4")
```

Spec for Step 4:
Write `gate(counts, max_fn, max_fp)`.
- Return `"PASS"` when FN <= max_fn and also FP <= max_fp. Otherwise return `"HOLD"`.
- Expected for the given ledger with max_fn = 0 and max_fp = 1: `"HOLD"`, because FP = 2.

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

The word is AND: one limit that fails is enough for HOLD.
</details>

<details><summary>Hint 2</summary>

A value equal to the limit is allowed: use `<=`.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Four outcomes and a gate

Outcome of each panel: TP TN FP TN TP TN TP TN FP TN

                 damaged (1)   accepted (0)
REVIEW           TP = 3        FP = 2
NO REVIEW        FN = 0        TN = 5

Recall    = 3 / (3 + 0) = 100%
Precision = 3 / (3 + 2) = 60%
Accuracy  = (3 + 5) / 10 = 80%

Gate: FN 0 <= 0 and FP 2 <= 1  ->  HOLD

Your prediction: (not written)
Result: recall 100%, gate HOLD, so the answer is no.
```
Read the output. The counts are TP 3, FP 2, FN 0, TN 5: together 10 panels. Recall is 100% and accuracy is 80%, but the gate says HOLD because of the two false alarms.

Your prediction and the result: No. Both conditions must pass. Recall 100% (FN = 0) passes, but FP = 2 is above the limit of 1. The gate result is HOLD.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that combines the two limits of the gate. Write down its line number.

   <details><summary>Answer</summary>

   In Step 4. Both limits must hold. With `or`, a model with 100% recall would pass with any number of false alarms.
   </details>

2. Another model never sends a panel for review. On these ten panels: TP 0, FP 0, FN 3, TN 7. What are its accuracy and its recall?
   - a) Accuracy 70%, recall 0%
   - b) Accuracy 0%, recall 0%
   - c) Accuracy 70%, recall 70%
   - d) Accuracy 100%, recall 0%

   <details><summary>Answer</summary>

   a) (0 + 7) / 10 = 70% accuracy, but it misses all 3 defects: recall 0 / 3 = 0%. Accuracy can hide missed rare defects. Always look at the four counts.
   </details>

3. Your metrics function returned precision 0.6. What does 0.6 mean here?
   - a) 60% of the damaged panels were caught.
   - b) Of the 5 reviewed panels, 3 were damaged.
   - c) 60% of all panels were right.
   - d) The model is 60% sure.

   <details><summary>Answer</summary>

   b) Precision = TP / (TP + FP) = 3 / 5. It is about the reviewed panels. The caught share of the damaged panels is the recall: 3 / 3.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The counts are wrong.
   - b) The gate passes when only one limit holds. The ledger gets PASS although FP = 2 is above the limit.
   - c) Recall and precision are swapped.
   - d) A value equal to the limit gives HOLD.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 58: `if counts["FN"] <= max_fn or counts["FP"] <= max_fp:`. b) The gate needs both conditions (AND). With `or`, FN = 0 alone gives PASS. The check of Step 4 finds it.
</details>

## 5. Change one thing and compare
Allow more review work: in the given numbers, set `MAX_FP = 2`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The counts and the three metrics.
- b) Only the gate result: HOLD becomes PASS.
- c) Recall falls.
- d) Nothing.

<details><summary>Answer</summary>

b) The model and its counts are the same. Only the limit changed. This is why the limits for missed defects and review work are set before candidates are compared, not after we see the results.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is 100% recall not enough to pass this gate? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The gate has two limits that must both hold, and recall 100% shows only that no defect was missed, while FP = 2 false alarms is above the limit of 1, so the result is HOLD.

- [ ] I said that both limits must hold (AND).
- [ ] I said what recall 100% means: no missed defect.
- [ ] I gave the reason for HOLD: FP = 2 is above the limit 1.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
