# The three-feature model misses defects outside its view: the frozen test fails

The frozen procedure (features f, h, d, the saved weights and the cutoff 0.50) is run once on eight untouched test panels P301 to P308. You list the damaged panels that it misses, compute the recall, and write the release decision. Only P307 is reviewed: recall 1/4 = 25%, so the test FAILS. The missed defects lie outside the two sampled spots.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Test set**: panels that played no part in training or in any choice. It is opened once, after freezing.
- **Frozen procedure**: the features (f, h, d), the saved weights and bias, and the cutoff 0.50.
- **Missed defect (FN)**: a damaged panel with p below the cutoff.
- **Recall**: TP / (TP + FN), the fraction of the damaged panels that are reviewed.

## 1. Predict (before you write code)
The test has 8 panels, 4 of them damaged. Three damaged panels have defects outside the two sampled spots: an edge chip, a crack and a rough texture. How many damaged panels does the frozen procedure send to review at the cutoff 0.50?

- `"4"`
- `"3"`
- `"1"`
- `"0"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "4"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/53_frozen_test_fails
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. List the missed damaged panels
Write `missed_defects(panels, probs, cutoff)`.
- Inputs: the list of panel dicts, the list of probabilities (same order), and the cutoff.
- Return the list of the ids of the damaged panels (label 1) with `p < cutoff`, in the order of the panels. These are the false negatives (FN).
- Expected at the cutoff 0.50: `['P304', 'P306', 'P308']`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The frozen test fails"). Write only Step 1.

Context: A frozen three-feature model and the cutoff 0.50 are run once on eight test panels P301 to P308. Each panel dict has "id", "readings", "label" (1 = damaged) and "defect" (a short note). The list probs holds the probability of each panel, in the same order. REVIEW when p >= cutoff. The release gate is recall 100% AND FP <= 1. Step 1 finds the damaged test panels that the frozen procedure does not send to review.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def missed_defects(panels, probs, cutoff):
    """Return the ids of the damaged panels (label 1) with p below the cutoff, in the order of the panels."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `missed_defects(panels, probs, cutoff)`.
- Inputs: the list of panel dicts, the list of probabilities (same order), and the cutoff.
- Return the list of the ids of the damaged panels (label 1) with `p < cutoff`, in the order of the panels. These are the false negatives (FN).
- Expected at the cutoff 0.50: `['P304', 'P306', 'P308']`.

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

`zip(panels, probs)` gives each panel with its p.
</details>

<details><summary>Hint 2</summary>

Two conditions together: label 1 AND p below the cutoff.
</details>

### Step 2. Recall on the test
Write `recall(panels, probs, cutoff)`.
- Return TP / (TP + FN) as a fraction from 0 to 1: the number of damaged panels with `p >= cutoff`, divided by the number of all damaged panels.
- Expected at the cutoff 0.50: `0.25` (1 of 4 damaged panels is reviewed).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The frozen test fails"). Write only Step 2.

Context: A frozen three-feature model and the cutoff 0.50 are run once on eight test panels P301 to P308. Each panel dict has "id", "readings", "label" (1 = damaged) and "defect" (a short note). The list probs holds the probability of each panel, in the same order. REVIEW when p >= cutoff. The release gate is recall 100% AND FP <= 1. Step 2 computes the recall of the frozen procedure on the test panels.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def recall(panels, probs, cutoff):
    """Return TP / (TP + FN): the fraction of the damaged panels with p at or above the cutoff."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `recall(panels, probs, cutoff)`.
- Return TP / (TP + FN) as a fraction from 0 to 1: the number of damaged panels with `p >= cutoff`, divided by the number of all damaged panels.
- Expected at the cutoff 0.50: `0.25` (1 of 4 damaged panels is reviewed).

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

First keep the p values of the damaged panels only. Then count the ones at or above the cutoff.
</details>

<details><summary>Hint 2</summary>

The accepted panels are not part of recall.
</details>

### Step 3. The release decision
Write `release_decision(recall_value, fp, max_fp)`.
- Return the text `"PASS"` when recall_value is 1.0 (100%) AND fp <= max_fp. Otherwise return `"FAIL"`.
- Use the parameter max_fp, not MAX_FP.
- Expected for the test: `release_decision(0.25, 0, 1)` gives `"FAIL"`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The frozen test fails"). Write only Step 3.

Context: A frozen three-feature model and the cutoff 0.50 are run once on eight test panels P301 to P308. Each panel dict has "id", "readings", "label" (1 = damaged) and "defect" (a short note). The list probs holds the probability of each panel, in the same order. REVIEW when p >= cutoff. The release gate is recall 100% AND FP <= 1. Step 3 applies the release gate to the test result.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def release_decision(recall_value, fp, max_fp):
    """Return "PASS" when recall is 100% AND fp <= max_fp. Otherwise return "FAIL"."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `release_decision(recall_value, fp, max_fp)`.
- Return the text `"PASS"` when recall_value is 1.0 (100%) AND fp <= max_fp. Otherwise return `"FAIL"`.
- Use the parameter max_fp, not MAX_FP.
- Expected for the test: `release_decision(0.25, 0, 1)` gives `"FAIL"`.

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

Both targets must hold: join the two comparisons with `and`.
</details>

<details><summary>Hint 2</summary>

FP = 0 alone does not make a PASS: 3 of 4 damaged panels are missed.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
The frozen test fails
Frozen procedure: f, h, d; saved weights; cutoff 0.50. The test is run once.

panel  readings  y      p  review  inspector's note
P301   (1, 2)    0  0.016  no      
P302   (2, 3)    0  0.086  no      
P303   (2, 4)    0  0.406  no      
P304   (2, 4)    1  0.406  no      small edge chip
P305   (3, 3)    0  0.067  no      
P306   (2, 3)    1  0.086  no      crack away from the sample spots
P307   (1, 5)    1  0.867  yes     broad brightness defect
P308   (3, 3)    1  0.067  no      local rough texture away from the spots

Missed damaged panels (FN): P304, P306, P308
  P304: small edge chip
  P306: crack away from the sample spots
  P308: local rough texture away from the spots
Recall = 25%   FP = 0
Release decision: FAIL

Your prediction (damaged panels reviewed): (not written)
Result: 1 of 4
```
Read the table: only P307 is reviewed. The three missed panels have a chip, a crack and a texture defect away from the two spots, so their readings look like those of accepted panels. Recall 25%, FP 0: the release decision is FAIL. Validation passed, but this frozen test failed.

Your prediction and the result: Only 1: P307 (1, 5), p = 0.867, a broad brightness defect that the two spots do see. P304, P306 and P308 have readings like accepted panels, so they get low p. Recall = 1/4 = 25%: FAIL.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that decides that a damaged panel is missed. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. A damaged panel with p below the cutoff gets no review: a missed defect. The gate allows none.
   </details>

2. After the fail, someone proposes: "Lower the cutoff to 0.06; then all 4 damaged test panels are reviewed." Is this a fair next step?
   - a) Yes. The cutoff can be tuned until the test passes.
   - b) No. Choosing the cutoff from test results makes the test part of the development. Keep the failed result, use it as diagnostic evidence, and evaluate a new procedure on new panels.
   - c) Yes, if the new cutoff is written down.
   - d) No, because 0.06 is smaller than 0.50.

   <details><summary>Answer</summary>

   b) A test that is used to choose stops being an independent check. At 0.06 the procedure would also review at least three accepted panels (FP >= 3), so it would fail anyway.
   </details>

3. Why does the model miss P304, P306 and P308?
   - a) The learning rate was too small.
   - b) Their defects lie outside the two sampled spots, so the inputs (f, h, d) do not contain them.
   - c) The cutoff 0.50 is too high for every model.
   - d) The labels are wrong.

   <details><summary>Answer</summary>

   b) f, h and d are made from the two spot readings only. A crack, a chip or a texture defect elsewhere does not change these readings, so no weights can react to it.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error, but it prints a different release decision. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The recall is computed wrongly.
   - b) With `or`, FP = 0 alone gives PASS: a procedure that misses 3 of 4 damaged panels is released.
   - c) It reports FAIL for every test.
   - d) The missed panels are listed in the wrong order.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 65: `if recall_value == 1.0 or fp <= max_fp`. b) The gate needs both targets. With `or`, one target is enough. FP = 0 holds here, so the release decision says PASS, although recall is 25%. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
For diagnosis only (not to choose a cutoff): set `CUTOFF = 0.30` and run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The test now passes.
- b) P304 is caught, but P303 (accepted, same readings (2, 4)) is reviewed too. Recall 50%, FP 1: still FAIL. P306 and P308 stay missed.
- c) All damaged panels are caught.
- d) Nothing changed.

<details><summary>Answer</summary>

b) P303 and P304 have the same readings, so they always get the same action. A lower cutoff trades a false alarm for one catch, and P306 and P308 stay below. Put CUTOFF back to 0.50: the frozen procedure must not be tuned on the test.
</details>

Then put the old value back.

## 6. Explain it in your own words
Validation passed, but the frozen test failed. What does this tell you? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The validation panels did not contain defects outside the two sampled spots, but the test panels do, and the inputs f, h and d cannot see such defects, so the procedure needs new evidence from the whole surface, not a new cutoff chosen on the test.

- [ ] I said that the missed defects are outside the two sampled spots.
- [ ] I said that f, h and d are made only from the two spot readings.
- [ ] I said that the fix is new evidence, not tuning on the test.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
