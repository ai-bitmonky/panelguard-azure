# Rare defects: a 99% accuracy that catches no defect

A separate stream has 1,000 panels: 990 accepted and 10 damaged. A model that always answers 'accepted' gets 99% accuracy and catches 0 of the 10 defects. You write the three numbers that show this: the majority-class baseline, the defect recall, and the precision, which is undefined when nothing is reviewed.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Class**: all panels with the same inspector label. Imbalance: the classes have very different counts.
- **Majority-class baseline**: the accuracy of always answering the most common class. Here 990 / 1000 = 99%.
- **Defect recall**: TP / (TP + FN), the share of damaged panels that were sent for review.
- **Precision**: TP / (TP + FP), the share of damaged panels among the reviewed panels.
- **Undefined**: 0 / 0 has no value. The program shows it as 'undefined', not as 0.

## 1. Predict (before you write code)
The stream has 990 accepted and 10 damaged panels. A model answers 'accepted' (NO REVIEW) for every panel. What is its accuracy?

- `"1%"`
- `"50%"`
- `"99%"`
- `"100%"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "1%"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/69_high_accuracy_baseline
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The majority-class baseline
Write `majority_baseline(labels)`.
- `labels` is a list of 0 (accepted) and 1 (damaged).
- Return the accuracy of a rule that always answers the most common class: the count of the larger class divided by the number of labels, as a fraction.
- The most common class can be 0 or 1. Do not assume that it is 0.
- Expected for the stream (990 accepted, 10 damaged): `0.99`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("High accuracy, no defect caught"). Write only Step 1.

Context: A metal-panel inspection stream has 1,000 panels: 990 accepted (label 0) and 10 damaged (label 1). A model gives each panel the action REVIEW or NO REVIEW. The outcomes are counted in a dict with the keys TP (damaged, reviewed), FN (damaged, missed), FP (accepted, reviewed), TN (accepted, not reviewed). Step 1 computes the baseline: the accuracy that needs no model at all.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def majority_baseline(labels):
    """Return the accuracy of always answering the most common class, as a fraction."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `majority_baseline(labels)`.
- `labels` is a list of 0 (accepted) and 1 (damaged).
- Return the accuracy of a rule that always answers the most common class: the count of the larger class divided by the number of labels, as a fraction.
- The most common class can be 0 or 1. Do not assume that it is 0.
- Expected for the stream (990 accepted, 10 damaged): `0.99`.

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

Count the damaged labels with `sum`. The accepted count is the rest.
</details>

<details><summary>Hint 2</summary>

`max(accepted, damaged)` is the count of the most common class.
</details>

### Step 2. Defect recall: caught of all damaged
Write `defect_recall(counts)`.
- `counts` is a dict with the keys `"TP"`, `"FN"`, `"FP"`, `"TN"`.
- Return `TP / (TP + FN)`, a fraction from 0 to 1.
- When `TP + FN` is 0 (no damaged panel), return `None`: recall is not defined.
- Expected for 'always accepted' (TP 0, FN 10): `0.0`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("High accuracy, no defect caught"). Write only Step 2.

Context: A metal-panel inspection stream has 1,000 panels: 990 accepted (label 0) and 10 damaged (label 1). A model gives each panel the action REVIEW or NO REVIEW. The outcomes are counted in a dict with the keys TP (damaged, reviewed), FN (damaged, missed), FP (accepted, reviewed), TN (accepted, not reviewed). Step 2 computes the recall of the rare class: which share of the damaged panels was caught.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def defect_recall(counts):
    """Return TP / (TP + FN), or None when there is no damaged panel."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `defect_recall(counts)`.
- `counts` is a dict with the keys `"TP"`, `"FN"`, `"FP"`, `"TN"`.
- Return `TP / (TP + FN)`, a fraction from 0 to 1.
- When `TP + FN` is 0 (no damaged panel), return `None`: recall is not defined.
- Expected for 'always accepted' (TP 0, FN 10): `0.0`.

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

Recall divides by the damaged panels only, not by all panels.
</details>

<details><summary>Hint 2</summary>

Test the denominator for 0 before you divide.
</details>

### Step 3. Precision: undefined when nothing is reviewed
Write `review_precision(counts)`.
- Return `TP / (TP + FP)`: the share of damaged panels among the reviewed panels.
- When `TP + FP` is 0 (no panel reviewed), return `None`. 0 / 0 is undefined. Do not return 0: some software shows 0 here, but that is a display convention, not evidence.
- Expected for 'always accepted': `None` (printed as undefined). For TP 8, FP 5: about `0.615`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("High accuracy, no defect caught"). Write only Step 3.

Context: A metal-panel inspection stream has 1,000 panels: 990 accepted (label 0) and 10 damaged (label 1). A model gives each panel the action REVIEW or NO REVIEW. The outcomes are counted in a dict with the keys TP (damaged, reviewed), FN (damaged, missed), FP (accepted, reviewed), TN (accepted, not reviewed). Step 3 computes the precision of the review queue, and handles the case with no review.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def review_precision(counts):
    """Return TP / (TP + FP), or None when no panel was reviewed (0 / 0 is undefined)."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `review_precision(counts)`.
- Return `TP / (TP + FP)`: the share of damaged panels among the reviewed panels.
- When `TP + FP` is 0 (no panel reviewed), return `None`. 0 / 0 is undefined. Do not return 0: some software shows 0 here, but that is a display convention, not evidence.
- Expected for 'always accepted': `None` (printed as undefined). For TP 8, FP 5: about `0.615`.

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

The structure is the same as Step 2, with a different denominator.
</details>

<details><summary>Hint 2</summary>

Return None, the Python value, not the text "None" and not 0.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Stream: 1000 panels, 10 damaged. Model: always NO REVIEW
Four counts: TP 0  FN 10  FP 0  TN 990

Accuracy of the model           99.0%
Q1 Majority-class baseline      99.0%
Q2 Defect recall                0.0%
   Review precision             undefined
   Review workload              0 panels
Q3 Class mix of this evaluation 10 damaged of 1000 (the operating mix)

Your prediction: (not written)
Result: accuracy 99.0%, and 10 of 10 damaged panels are missed
```
Read the output. The model's accuracy, 99.0%, equals the baseline, 99.0%: the model adds nothing. The defect recall is 0.0%. The precision is undefined, because the workload is 0 panels.

Your prediction and the result: The accuracy is 990 / 1000 = 99%, the same as the majority-class baseline. The defect recall is 0 / 10 = 0%: all 10 damaged panels are missed. High accuracy alone cannot show useful defect detection.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 3 that handles 'no panel was reviewed'. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. When nothing is reviewed, precision is 0 / 0. None keeps this visible. A 0 would look like a measured result.
   </details>

2. A different model catches 10 of the 10 damaged panels in this stream. What does this show?
   - a) It will catch every future defect.
   - b) An observed recall of 100% on ten defects. It is not a guarantee for every future defect.
   - c) Its accuracy must be 100%.
   - d) Its precision must be 100%.

   <details><summary>Answer</summary>

   b) Ten defects are a small sample. Report the counts with the rate: 10/10 caught. Then check the false alarms, the precision and the workload too.
   </details>

3. Why compare the model's accuracy with the majority-class baseline?
   - a) Because the baseline is always 50%.
   - b) Because the baseline shows the accuracy that needs no model. Here it is already 99%.
   - c) Because the baseline is the recall.
   - d) Because a model must always beat 99%.

   <details><summary>Answer</summary>

   b) On an imbalanced stream, the baseline is high. A model that only matches it has learned nothing useful about defects.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The recall becomes undefined.
   - b) Precision shows 0.0% when nothing was reviewed. It looks like a measured result, but no panel was reviewed.
   - c) The accuracy changes.
   - d) The baseline is wrong.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 60: `return 0.0  # avoid division by zero`. b) With no review, TP + FP = 0 and precision is 0 / 0. Returning 0.0 prints '0.0%', which reads as 'all reviewed panels were false alarms'. The correct output is 'undefined'. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Change the model to the opposite rule: always review. Set `ALWAYS_ACTION = "REVIEW"`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing, because the stream is the same.
- b) Accuracy 1.0%, recall 100.0%, precision 1.0%, workload 1000 panels. The baseline stays 99.0%.
- c) Accuracy 99.0% and recall 100.0%.
- d) The baseline changes to 1.0%.

<details><summary>Answer</summary>

b) Always review catches all 10 defects, but 990 of the 1,000 reviews are false alarms: precision 1%, workload 1,000 panels. Neither rule is useful. You must look at recall, precision and workload together. The baseline depends only on the labels, so it does not change.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can a 99% accuracy hide a useless defect detector? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

When 99% of the panels are accepted, always answering 'accepted' already gives 99% accuracy while it misses every defect, so accuracy must be read next to the baseline, the defect recall, the precision and the workload.

- [ ] I said that the common class alone gives 99% accuracy.
- [ ] I said that this rule misses every defect (recall 0%).
- [ ] I said which numbers to report next to accuracy.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
