# Moving the cutoff on frozen scores cannot meet every target

Training weights change the fitted parameters. The action cutoff only changes the decisions from already computed scores. On a frozen validation set (10 damaged, 990 accepted, given as score groups) you count the outcomes for a cutoff, find the highest cutoff with 100% recall, and show that no cutoff meets 100% recall AND FP <= 1.

Time: 7 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Frozen scores**: the scores of a fixed, trained model. Changing the cutoff does not retrain the model.
- **Score group**: a pair (score, number of panels). (0.4, 15) means 15 panels have the score 0.4.
- **Recall**: TP / (TP + FN). Precision: TP / (TP + FP).
- **Feasible**: a cutoff exists that meets all targets at the same time.

## 1. Predict (before you write code)
Damaged panels: 6 at score 0.8, 2 at 0.6, 2 at 0.4. Accepted panels: 1 at 0.8, 4 at 0.6, 15 at 0.4, 970 at 0.1. Can any cutoff give 100% recall AND at most 1 false positive?

- `"yes, 0.30"`: Yes, the cutoff 0.30
- `"yes, 0.70"`: Yes, the cutoff 0.70
- `"no"`: No cutoff can

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes, 0.30"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/75_cutoff_on_frozen_scores
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Count outcomes on grouped, frozen scores
Write `counts_at_cutoff(damaged, accepted, cutoff)`.
- `damaged` and `accepted` are lists of pairs `(score, number of panels with this score)`.
- A panel gets REVIEW when its score is at or above the cutoff (`>=`).
- TP = damaged panels with REVIEW. FN = the other damaged panels. FP = accepted panels with REVIEW. TN = the other accepted panels. Count panels: add the numbers, not the pairs.
- Return a dict with the keys `"TP"`, `"FN"`, `"FP"`, `"TN"`.
- Expected at c = 0.50: TP 8, FN 2, FP 5, TN 985. At c = 0.30: TP 10, FN 0, FP 20, TN 970.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Cutoffs on frozen scores"). Write only Step 1.

Context: A frozen metal-panel inspection model has scored a validation set. The scores are given as groups: lists of pairs (score, number of panels). A panel gets REVIEW when score >= cutoff. Outcomes: TP = damaged and reviewed, FN = damaged and missed, FP = accepted but reviewed, TN = accepted and not reviewed. Target: 100% recall AND FP <= max_fp. Step 1 counts TP, FN, FP, TN for one cutoff on a frozen validation set given as score groups.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def counts_at_cutoff(damaged, accepted, cutoff):
    """Return {"TP", "FN", "FP", "TN"} for REVIEW when score >= cutoff. Groups are (score, count)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `counts_at_cutoff(damaged, accepted, cutoff)`.
- `damaged` and `accepted` are lists of pairs `(score, number of panels with this score)`.
- A panel gets REVIEW when its score is at or above the cutoff (`>=`).
- TP = damaged panels with REVIEW. FN = the other damaged panels. FP = accepted panels with REVIEW. TN = the other accepted panels. Count panels: add the numbers, not the pairs.
- Return a dict with the keys `"TP"`, `"FN"`, `"FP"`, `"TN"`.
- Expected at c = 0.50: TP 8, FN 2, FP 5, TN 985. At c = 0.30: TP 10, FN 0, FP 20, TN 970.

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

Each pair is (score, n). For TP, add n over the damaged groups whose score is >= cutoff.
</details>

<details><summary>Hint 2</summary>

FN = all damaged panels - TP. TN = all accepted panels - FP.
</details>

### Step 2. The highest cutoff that still catches every defect
Write `full_recall_cutoff(damaged)`.
- Return the highest cutoff at which every damaged panel gets REVIEW (score >= cutoff): this is the lowest score among the damaged groups.
- Any higher cutoff misses at least one defect.
- When `damaged` is empty, return `None`.
- Return only the score, a number.
- Expected for DAMAGED: `0.4`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Cutoffs on frozen scores"). Write only Step 2.

Context: A frozen metal-panel inspection model has scored a validation set. The scores are given as groups: lists of pairs (score, number of panels). A panel gets REVIEW when score >= cutoff. Outcomes: TP = damaged and reviewed, FN = damaged and missed, FP = accepted but reviewed, TN = accepted and not reviewed. Target: 100% recall AND FP <= max_fp. Step 2 finds where 100% recall starts on the frozen scores.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def full_recall_cutoff(damaged):
    """Return the highest cutoff that still reviews every damaged panel, or None if there is none."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `full_recall_cutoff(damaged)`.
- Return the highest cutoff at which every damaged panel gets REVIEW (score >= cutoff): this is the lowest score among the damaged groups.
- Any higher cutoff misses at least one defect.
- When `damaged` is empty, return `None`.
- Return only the score, a number.
- Expected for DAMAGED: `0.4`.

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

Take the smallest score among the damaged groups. The counts n do not matter here.
</details>

<details><summary>Hint 2</summary>

Check for an empty list first.
</details>

### Step 3. Is the target possible with any cutoff?
Write `feasible(damaged, accepted, max_fp)`.
- Get `c = full_recall_cutoff(damaged)` (Step 2).
- Count FP at c with `counts_at_cutoff` (Step 1).
- Return `(c, FP, FP <= max_fp)`.
- Why one cutoff is enough: a higher cutoff misses a defect; a lower cutoff can only add reviews, so FP cannot go down. If the target fails at c, it fails at every cutoff.
- Expected: `(0.4, 20, False)`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Cutoffs on frozen scores"). Write only Step 3.

Context: A frozen metal-panel inspection model has scored a validation set. The scores are given as groups: lists of pairs (score, number of panels). A panel gets REVIEW when score >= cutoff. Outcomes: TP = damaged and reviewed, FN = damaged and missed, FP = accepted but reviewed, TN = accepted and not reviewed. Target: 100% recall AND FP <= max_fp. Step 3 decides if 100% recall and FP <= max_fp can be met together by moving only the cutoff.

The file already has these lines (outside Step 3):
```python
def counts_at_cutoff(damaged, accepted, cutoff): ...  # Step 1
def full_recall_cutoff(damaged): ...  # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def feasible(damaged, accepted, max_fp):
    """Return (cutoff, FP at that cutoff, True/False): can 100% recall come with FP <= max_fp?"""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `feasible(damaged, accepted, max_fp)`.
- Get `c = full_recall_cutoff(damaged)` (Step 2).
- Count FP at c with `counts_at_cutoff` (Step 1).
- Return `(c, FP, FP <= max_fp)`.
- Why one cutoff is enough: a higher cutoff misses a defect; a lower cutoff can only add reviews, so FP cannot go down. If the target fails at c, it fails at every cutoff.
- Expected: `(0.4, 20, False)`.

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

Three lines: the cutoff, the FP at it, and the return.
</details>

<details><summary>Hint 2</summary>

`counts_at_cutoff(...)["FP"]` is the number of false positives.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Frozen validation scores. REVIEW when score >= c.
   c   TP  FN   FP    TN   recall  precision
0.70    6   4    1   989    60.0%     85.7%
0.50    8   2    5   985    80.0%     61.5%
0.30   10   0   20   970   100.0%     33.3%

Highest cutoff with 100% recall: 0.40. False positives there: 20.
Target 100% recall AND FP <= 1: not met by any cutoff

Your prediction: (not written)
Result: no
```
Read the table: c = 0.70 gives recall 60.0% and precision 85.7%; c = 0.50 gives 80.0% and 61.5%; c = 0.30 gives 100.0% and 33.3%. The highest cutoff with 100% recall is 0.40, and it has 20 false positives. The target is not met by any cutoff.

Your prediction and the result: No. To catch the two defects at 0.4, the cutoff must be 0.4 or lower, and then all 20 accepted panels with a score of 0.4 or more are reviewed too: FP = 20. A higher cutoff misses defects. Improve the scores, the information or the procedure instead.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 1 that counts the damaged panels with REVIEW. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. This line adds n, the number of panels in each group. With 'score >= cutoff', a score equal to the cutoff gets REVIEW.
   </details>

2. You lower the cutoff from 0.50 to 0.30. What can happen to recall and precision on these frozen scores?
   - a) Recall can go down.
   - b) Recall cannot go down. Precision need not always fall: count the actual outcomes.
   - c) Both always go up.
   - d) Nothing, the scores are frozen.

   <details><summary>Answer</summary>

   b) A lower cutoff only adds reviews, so TP cannot fall. Precision depends on which panels are added. Here it falls from 61.5% to 33.3%, but that is a count, not a rule.
   </details>

3. No cutoff meets the target. What is the right next step?
   - a) Report the cutoff 0.30 as a success, because recall is 100%.
   - b) Do not claim success by moving the cutoff. Improve the scores, the information or the operating procedure, for example with new training candidates compared on validation.
   - c) Lower the target to FP <= 20 without saying so.
   - d) Choose the cutoff on the test set.

   <details><summary>Answer</summary>

   b) The cutoff only moves along the existing scores. If the scores do not separate the classes enough, only a better model or better evidence can help.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Scores equal to the cutoff are missed.
   - b) TP counts score groups, not panels: at 0.30 TP is 3 and FN is 7, so recall looks like 30%.
   - c) FP counts groups too.
   - d) The table has the wrong cutoffs.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 26: `tp = sum(1 for score, n in damaged if score >= cutoff)`. b) Each pair (score, n) is a group of n panels. Adding 1 per group counts 3 groups instead of 10 panels. FP still counts panels, so the table mixes two units. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Suppose a better model gives every damaged panel the score 0.8: set `DAMAGED = [(0.8, 6), (0.8, 2), (0.8, 2)]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing, the cutoffs are the same.
- b) Recall is 100% at every shown cutoff; the highest full-recall cutoff is 0.80 with FP 1, so the target is met.
- c) Only precision changes.
- d) The target is met at 0.30 only.

<details><summary>Answer</summary>

b) The cutoffs did not change. The scores did. With all defects at 0.8, the cutoff 0.8 catches all 10 and reviews only 1 accepted panel. Better scores, not a different cutoff, made the target feasible.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can moving the cutoff not fix a model whose frozen scores do not separate the classes? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The cutoff only chooses a point on the existing scores, and catching the lowest-scored defect also reviews every accepted panel at or above that score, so only better scores or better evidence can lower the false positives at 100% recall.

- [ ] I said that the cutoff does not change the scores.
- [ ] I said that full recall forces the cutoff down to the lowest defect score.
- [ ] I said that better scores or evidence are needed, not a different cutoff.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
