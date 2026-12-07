# Choose the cutoff on validation, freeze it, then test once

The six-feature model is frozen. On validation (R501-R508) three candidate cutoffs pass the gate with the same counts, so a tie rule declared in advance chooses 0.50. Then the fresh test (R601-R608) is used once with the frozen cutoff: TP 4, FN 0, FP 0, TN 4, PASS. R602 and R606 have the same spot readings; the line length separates them.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Gate**: the release targets. Here recall 100% AND at most 1 false positive (FP <= 1).
- **Tie rule**: the rule, declared before validation, that chooses between cutoffs with equal results. Here: fewest FP, then closest to 0.50.
- **Frozen**: fixed and not changed again. The preprocessing, the coefficients and the cutoff are frozen before the test.
- **Fresh test**: records that were never used to train or to choose anything. They are used once.

## 1. Predict (before you write code)
On validation, the cutoffs 0.30, 0.50 and 0.70 all give TP 4, FN 0, FP 0, TN 4. The rule declared in advance says: after the gate, fewest FP, then the cutoff closest to 0.50. Which cutoff is frozen?

- `"0.30"`: 0.30, because it reviews the most panels
- `"0.50"`
- `"0.70"`: 0.70, because it reviews the fewest panels
- `"test decides"`: Try all three on the test records and keep the best

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.30"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/67_choose_cutoff_then_test_once
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The gate: recall 100% AND at most 1 false positive
Write `passes_gate(counts, max_fp=1)`.
- `counts` is a dict with the keys `"TP"`, `"FN"`, `"FP"`, `"TN"`.
- Return `True` only when both targets hold: recall is 100% (there is at least one damaged record, TP + FN > 0, and FN is 0) AND FP is at most `max_fp`.
- Return `False` otherwise. With no damaged record, recall is not defined: return `False`.
- Use the parameter `max_fp`, not the number 1 and not MAX_FP.
- Expected: TP 4, FN 0, FP 0, TN 4 gives `True`. FP 2 gives `False`. FN 1 gives `False`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Choose the cutoff, then test once"). Write only Step 1.

Context: A frozen metal-panel inspection model gives each record a probability p of damage. A record gets REVIEW when p >= cutoff. Outcomes are counted as TP, FN, FP, TN (TP = damaged and reviewed, FN = damaged and missed, FP = accepted but reviewed, TN = accepted and not reviewed). Validation chooses the cutoff; the fresh test is used once, only to judge. Step 1 is the inspection gate. A cutoff passes only when it misses no damaged record and gives at most max_fp false positives.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def passes_gate(counts, max_fp=1):
    """True when recall is 100% (at least one damaged record, FN = 0) and FP <= max_fp."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `passes_gate(counts, max_fp=1)`.
- `counts` is a dict with the keys `"TP"`, `"FN"`, `"FP"`, `"TN"`.
- Return `True` only when both targets hold: recall is 100% (there is at least one damaged record, TP + FN > 0, and FN is 0) AND FP is at most `max_fp`.
- Return `False` otherwise. With no damaged record, recall is not defined: return `False`.
- Use the parameter `max_fp`, not the number 1 and not MAX_FP.
- Expected: TP 4, FN 0, FP 0, TN 4 gives `True`. FP 2 gives `False`. FN 1 gives `False`.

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

Three conditions joined with `and`.
</details>

<details><summary>Hint 2</summary>

'At most' includes the limit: FP = 1 with max_fp = 1 passes.
</details>

### Step 2. Choose the cutoff with the rule declared in advance
Write `choose_cutoff(table, max_fp=1)`.
- `table` is a list of pairs `(cutoff, counts)`, one for each candidate cutoff on validation.
- Rule 1: keep only the cutoffs whose counts pass the gate (`passes_gate` from Step 1, with the parameter `max_fp`).
- If none passes, return `None`.
- Rule 2: of these, keep the cutoffs with the fewest FP.
- Rule 3: of these, return the cutoff closest to 0.50. If two are equally close, return the higher one.
- Expected on validation: 0.30, 0.50 and 0.70 all give TP 4 FN 0 FP 0 TN 4, so the result is `0.5`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Choose the cutoff, then test once"). Write only Step 2.

Context: A frozen metal-panel inspection model gives each record a probability p of damage. A record gets REVIEW when p >= cutoff. Outcomes are counted as TP, FN, FP, TN (TP = damaged and reviewed, FN = damaged and missed, FP = accepted but reviewed, TN = accepted and not reviewed). Validation chooses the cutoff; the fresh test is used once, only to judge. Step 2 chooses the operating cutoff on validation with a rule that was declared before the results were seen.

The file already has these lines (outside Step 2):
```python
def passes_gate(counts, max_fp=1): ...  # Step 1: True when FN = 0 (with at least one defect) and FP <= max_fp
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def choose_cutoff(table, max_fp=1):
    """Return the chosen cutoff from [(cutoff, counts), ...] by the declared rule, or None."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `choose_cutoff(table, max_fp=1)`.
- `table` is a list of pairs `(cutoff, counts)`, one for each candidate cutoff on validation.
- Rule 1: keep only the cutoffs whose counts pass the gate (`passes_gate` from Step 1, with the parameter `max_fp`).
- If none passes, return `None`.
- Rule 2: of these, keep the cutoffs with the fewest FP.
- Rule 3: of these, return the cutoff closest to 0.50. If two are equally close, return the higher one.
- Expected on validation: 0.30, 0.50 and 0.70 all give TP 4 FN 0 FP 0 TN 4, so the result is `0.5`.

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

First a list of the passing pairs. Then the smallest FP among them. Then the closest to 0.50.
</details>

<details><summary>Hint 2</summary>

A key function for min() can return a pair: first the distance to 0.50, then the cutoff with a minus sign. min() compares the first values, and on a tie the second.
</details>

### Step 3. Test once with the frozen cutoff
Write `final_test(ps, labels, cutoff, max_fp=1)`.
- If `cutoff` is `None` (validation froze no cutoff), raise `ValueError`.
- Count the outcomes with the given `outcome_counts(ps, labels, cutoff)`.
- Return a pair `(counts, verdict)`. The verdict is `"PASS"` when the counts pass the gate of Step 1 (with the parameter `max_fp`), else `"HOLD"`.
- Use the cutoff you get. Do not try other cutoffs on the test records: the test only judges.
- Expected on the fresh test with the cutoff 0.50: TP 4, FN 0, FP 0, TN 4 and `"PASS"`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Choose the cutoff, then test once"). Write only Step 3.

Context: A frozen metal-panel inspection model gives each record a probability p of damage. A record gets REVIEW when p >= cutoff. Outcomes are counted as TP, FN, FP, TN (TP = damaged and reviewed, FN = damaged and missed, FP = accepted but reviewed, TN = accepted and not reviewed). Validation chooses the cutoff; the fresh test is used once, only to judge. Step 3 applies the frozen model and the frozen cutoff once to fresh test records.

The file already has these lines (outside Step 3):
```python
def outcome_counts(ps, labels, cutoff): ...  # given: REVIEW when p >= cutoff; returns {"TP", "FN", "FP", "TN"}
def passes_gate(counts, max_fp=1): ...  # Step 1
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def final_test(ps, labels, cutoff, max_fp=1):
    """Apply the frozen cutoff once. Return (counts, "PASS" or "HOLD")."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `final_test(ps, labels, cutoff, max_fp=1)`.
- If `cutoff` is `None` (validation froze no cutoff), raise `ValueError`.
- Count the outcomes with the given `outcome_counts(ps, labels, cutoff)`.
- Return a pair `(counts, verdict)`. The verdict is `"PASS"` when the counts pass the gate of Step 1 (with the parameter `max_fp`), else `"HOLD"`.
- Use the cutoff you get. Do not try other cutoffs on the test records: the test only judges.
- Expected on the fresh test with the cutoff 0.50: TP 4, FN 0, FP 0, TN 4 and `"PASS"`.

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

Two lines do the work: one call of outcome_counts, one call of passes_gate.
</details>

<details><summary>Hint 2</summary>

There is no loop over cutoffs in this function.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Validation R501-R508 (the frozen model gives p)
  R501 0.051  R502 0.189  R503 0.272  R504 0.090  R505 0.836  R506 0.974  R507 0.988  R508 0.948
cutoff  TP  FN  FP  TN  gate
  0.30   4   0   0   4  pass
  0.50   4   0   0   4  pass
  0.70   4   0   0   4  pass
Chosen on validation and frozen: cutoff = 0.5

Fresh test R601-R608, frozen cutoff, used once
  R601 0.038  R602 0.246  R603 0.280  R604 0.088  R605 0.839  R606 0.988  R607 0.986  R608 0.952
  TP 4  FN 0  FP 0  TN 4  ->  PASS

R602: spots (2.3, 3.3)  L = 0.8 mm  y = 0  p = 0.246
R606: spots (2.3, 3.3)  L = 8.0 mm  y = 1  p = 0.988

Your prediction: (not written)
Result: the rule chooses 0.5
```
Read the validation table: all three cutoffs pass, and the rule freezes 0.5. The fresh test gives TP 4, FN 0, FP 0, TN 4: PASS. The last lines show R602 (accepted) and R606 (cracked): the same spots (2.3, 3.3), but L = 0.8 mm and L = 8 mm, so p = 0.246 and p = 0.988.

Your prediction and the result: The rule freezes 0.50: all three pass the gate with FP 0, and 0.50 is closest to 0.50. The test records never choose: they are used once, with the frozen cutoff, and give PASS.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that applies 'closest to 0.50'. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. This line uses only the declared rule. No test record is used. This is what makes the later test result fresh evidence.
   </details>

2. R602 (accepted) and R606 (cracked) have the same spot readings (2.3, 3.3). Why does the model give them p = 0.246 and p = 0.988?
   - a) The model remembers the panel ids.
   - b) Their line lengths differ: L = 0.8 mm and L = 8 mm. The whole-surface features see the crack.
   - c) The cutoff is different for each panel.
   - d) The labels are part of the input.

   <details><summary>Answer</summary>

   b) With the spot features only, these two panels have identical inputs and must get the same p. The new observation L separates them: the length slot adds 6.36 to the score of R606.
   </details>

3. The test gives PASS on these 8 panels. What does this show?
   - a) Recall will be 100% on every future panel.
   - b) The frozen procedure passed this eight-panel gate. It is not proof of perfect recall on all panels.
   - c) The cutoff 0.50 is the best possible cutoff.
   - d) The test can now be used to tune the model.

   <details><summary>Answer</summary>

   b) 4 of 4 caught is an observed recall of 100% on four defects. Keep this frozen result as the baseline. The next questions need new, independent panels.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The gate accepts a cutoff with a missed defect.
   - b) The tie rule is missing: with equal FP, min() returns the first cutoff in the table (0.30), not the one closest to 0.50.
   - c) The test uses a different cutoff than validation.
   - d) No cutoff is chosen.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 78: `return min(passing, key=lambda row: row[1]["FP"])[0]`. b) min() with only the FP as key keeps the first of the equal rows. The frozen cutoff becomes 0.3, only because 0.30 is listed first. The test still passes here, so the output looks correct. A declared rule must give the same choice in any order. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Suppose the line of R606 was not captured: in TEST, change the L of R606 from 8.0 to 0.8, so that the line reads `{"id": "R606", "s1": 2.3, "s2": 3.3, "L": 0.8, ...}`. Then run again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The chosen cutoff changes to catch R606.
- b) R606 now gets p = 0.207, below 0.50: FN 1, and the test verdict is HOLD. The cutoff stays 0.5.
- c) Nothing changes, because R606 is labelled damaged.
- d) Validation fails.

<details><summary>Answer</summary>

b) Without the long line, R606 looks almost like R602. The frozen model gives it p = 0.207 and misses it. Validation and the frozen cutoff do not change: the test only judges. The verdict HOLD says that the evidence (L) matters, not that the cutoff should be moved on the test.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why is the cutoff chosen on validation and never on the test records? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The test must be fresh evidence about the frozen procedure, so if the test records chose the cutoff, the test result would describe a choice fitted to those same records and would no longer show how the procedure works on new panels.

- [ ] I said that validation chooses and the test only judges.
- [ ] I said that a choice made on the test records is fitted to them.
- [ ] I said that then the test no longer shows performance on new panels.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
