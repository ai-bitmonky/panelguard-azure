# A low-loss checkpoint must still pass the gate: no cutoff gives recall 100% and FP <= 1

The checkpoint with the lowest validation loss (w = 1.98, b = -6.79) gives four panels the same p = 0.2994. You count TP, FN, FP and TN at a cutoff, write the gate test (recall 100% AND FP <= 1), and try every cutoff that can give different actions. None passes: the gate needs a better input, not another cutoff.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Action**: REVIEW when p >= c (the cutoff), else NO REVIEW.
- **TP**: damaged and reviewed. FN: damaged and missed. FP: accepted but reviewed. TN: accepted and not reviewed.
- **Recall**: TP / (TP + FN), the fraction of the damaged panels that are reviewed.
- **Gate**: the release targets, both together: recall = 100% AND FP <= 1.
- **Feasible cutoff**: a cutoff that passes the gate.

## 1. Predict (before you write code)
The chosen checkpoint gives P203 p = 0.0557, P206 p = 0.7558, and the four panels P201, P202 (accepted), P204, P205 (damaged) the same p = 0.2994. Is there any cutoff c that gives recall 100% AND FP <= 1?

- `"yes"`: Yes
- `"no"`: No

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/47_gate_no_feasible_cutoff
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Count TP, FN, FP and TN at one cutoff
Write `confusion(probs, labels, cutoff)`.
- Inputs: the list of probabilities, the list of labels (1 = damaged, 0 = accepted), and the cutoff.
- A panel gets REVIEW when `p >= cutoff`. p equal to the cutoff gives REVIEW.
- Return the dict `{"TP": .., "FN": .., "FP": .., "TN": ..}`. TP = damaged and reviewed, FN = damaged and not reviewed, FP = accepted and reviewed, TN = accepted and not reviewed.
- Expected for the six panels: cutoff 0.20 gives TP 3, FN 0, FP 2, TN 1. Cutoff 0.50 gives TP 1, FN 2, FP 0, TN 3.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The gate: no feasible cutoff"). Write only Step 1.

Context: The chosen checkpoint (w = 1.98, b = -6.79) gives six validation panels the probabilities [0.2994, 0.2994, 0.0557, 0.2994, 0.2994, 0.7558] (rounded here) with the labels [0, 0, 0, 1, 1, 1] (1 = damaged). A panel gets REVIEW when p >= cutoff. The release gate needs recall = 100% AND FP <= 1. Step 1 counts the four outcomes at one cutoff.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def confusion(probs, labels, cutoff):
    """Return {"TP": .., "FN": .., "FP": .., "TN": ..}. A panel gets REVIEW when p >= cutoff."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `confusion(probs, labels, cutoff)`.
- Inputs: the list of probabilities, the list of labels (1 = damaged, 0 = accepted), and the cutoff.
- A panel gets REVIEW when `p >= cutoff`. p equal to the cutoff gives REVIEW.
- Return the dict `{"TP": .., "FN": .., "FP": .., "TN": ..}`. TP = damaged and reviewed, FN = damaged and not reviewed, FP = accepted and reviewed, TN = accepted and not reviewed.
- Expected for the six panels: cutoff 0.20 gives TP 3, FN 0, FP 2, TN 1. Cutoff 0.50 gives TP 1, FN 2, FP 0, TN 3.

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

Start with all four counts at 0. For each pair (p, y), decide REVIEW first, then add 1 to one count.
</details>

<details><summary>Hint 2</summary>

The label decides between TP/FN (label 1) and FP/TN (label 0). The action decides inside each pair.
</details>

### Step 2. The gate: recall 100% AND FP <= max_fp
Write `passes_gate(counts, max_fp)`.
- Input: a dict like the one from Step 1, and `max_fp`, the largest number of false positives allowed.
- Recall = TP / (TP + FN): the fraction of the damaged panels that get REVIEW.
- Return `True` when recall is 100% (1.0) AND FP <= max_fp. Otherwise return `False`.
- Use the parameter max_fp, not GATE_MAX_FP.
- Expected: TP 3, FN 0, FP 2 gives `False` (too many FP). TP 1, FN 2, FP 0 gives `False` (missed damage). TP 3, FN 0, FP 1 gives `True`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The gate: no feasible cutoff"). Write only Step 2.

Context: The chosen checkpoint (w = 1.98, b = -6.79) gives six validation panels the probabilities [0.2994, 0.2994, 0.0557, 0.2994, 0.2994, 0.7558] (rounded here) with the labels [0, 0, 0, 1, 1, 1] (1 = damaged). A panel gets REVIEW when p >= cutoff. The release gate needs recall = 100% AND FP <= 1. Step 2 tests the two release targets together.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def passes_gate(counts, max_fp):
    """Return True when recall = TP / (TP + FN) is 100% AND FP <= max_fp, else False."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `passes_gate(counts, max_fp)`.
- Input: a dict like the one from Step 1, and `max_fp`, the largest number of false positives allowed.
- Recall = TP / (TP + FN): the fraction of the damaged panels that get REVIEW.
- Return `True` when recall is 100% (1.0) AND FP <= max_fp. Otherwise return `False`.
- Use the parameter max_fp, not GATE_MAX_FP.
- Expected: TP 3, FN 0, FP 2 gives `False` (too many FP). TP 1, FN 2, FP 0 gives `False` (missed damage). TP 3, FN 0, FP 1 gives `True`.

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

Recall uses the damaged panels only: TP and FN. FP is not part of recall.
</details>

<details><summary>Hint 2</summary>

Both targets must hold: join the two comparisons with `and`.
</details>

### Step 3. Try every cutoff that can change an action
Write `feasible_cutoffs(probs, labels, max_fp)`.
- Candidates: every distinct value in `probs`, from small to large. A cutoff between two neighbouring p values gives the same actions as the next p value, so these candidates cover every possible set of actions that reviews at least one panel.
- For each candidate c: count with `confusion(probs, labels, c)` (Step 1) and test with `passes_gate(counts, max_fp)` (Step 2).
- Return the list of the candidates that pass, from small to large. Do not round them.
- Expected for the six panels with max_fp = 1: `[]`, an empty list.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("The gate: no feasible cutoff"). Write only Step 3.

Context: The chosen checkpoint (w = 1.98, b = -6.79) gives six validation panels the probabilities [0.2994, 0.2994, 0.0557, 0.2994, 0.2994, 0.7558] (rounded here) with the labels [0, 0, 0, 1, 1, 1] (1 = damaged). A panel gets REVIEW when p >= cutoff. The release gate needs recall = 100% AND FP <= 1. Step 3 tries every cutoff that can give different actions and keeps the ones that pass. It uses confusion (Step 1) and passes_gate (Step 2), which are already in the file.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def feasible_cutoffs(probs, labels, max_fp):
    """Try every distinct p value as the cutoff, from small to large. Return the list of the cutoffs that pass."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `feasible_cutoffs(probs, labels, max_fp)`.
- Candidates: every distinct value in `probs`, from small to large. A cutoff between two neighbouring p values gives the same actions as the next p value, so these candidates cover every possible set of actions that reviews at least one panel.
- For each candidate c: count with `confusion(probs, labels, c)` (Step 1) and test with `passes_gate(counts, max_fp)` (Step 2).
- Return the list of the candidates that pass, from small to large. Do not round them.
- Expected for the six panels with max_fp = 1: `[]`, an empty list.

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

Each distinct p is a candidate cutoff, once each, from small to large: a set removes the repeats, and `sorted()` puts them in order.
</details>

<details><summary>Hint 2</summary>

A list comprehension with an `if` keeps only the candidates that pass.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
The gate: no feasible cutoff
Checkpoint w = 1.98, b = -6.79
Gate: recall 100% AND FP <= 1
panel   p       label
P201   0.2994  0
P202   0.2994  0
P203   0.0557  0
P204   0.2994  1
P205   0.2994  1
P206   0.7558  1

Part 1. Example cutoffs
cutoff  TP  FN  FP  TN  recall  gate
0.2000   3   0   2   1  100.0%  FAIL
0.5000   1   2   0   3   33.3%  FAIL

Part 2. Every cutoff that gives different actions: each distinct p
cutoff  TP  FN  FP  TN  recall  gate
0.0557   3   0   3   0  100.0%  FAIL
0.2994   3   0   2   1  100.0%  FAIL
0.7558   1   2   0   3   33.3%  FAIL

Feasible cutoffs: none: NO FEASIBLE CUTOFF

Your prediction (a cutoff passes?): (not written)
Result: no. The four panels with p = 0.2994 always get the same action.
```
Read Part 2. The cutoff 0.0557 reviews every panel (FP 3). The cutoff 0.2994 catches all damaged panels but has FP 2. The cutoff 0.7558 has FP 0 but recall 33.3%. No row passes: NO FEASIBLE CUTOFF. The next step is to investigate the representation, not to try more cutoffs.

Your prediction and the result: No. To catch P204 and P205, c must be at or below 0.2994. Then P201 and P202 are reviewed too: FP = 2. With c above 0.2994, P204 and P205 are missed: recall at most 1/3. Every cutoff fails.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that computes the recall. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Recall = TP / (TP + FN) counts the damaged panels that are missed. A gate that needs recall 100% allows no FN at all.
   </details>

2. Why is it enough to try only the distinct p values as cutoffs?
   - a) Because the gate uses only p values.
   - b) Because any cutoff between two neighbouring p values gives the same actions as the next p value.
   - c) Because the cutoff must be one of the labels.
   - d) Because a cutoff of 0.50 is always one of them.

   <details><summary>Answer</summary>

   b) The action changes only when the cutoff passes a p value. So the distinct p values list every set of actions that reviews at least one panel. If none of them passes, no cutoff passes.
   </details>

3. Does the checkpoint with the smallest validation loss automatically pass the gate?
   - a) Yes. The lowest loss is the best model, so it passes.
   - b) No. Here the same-mean collision makes every one-feature checkpoint fail the gate.
   - c) Yes, if the learning rate is 1.00.
   - d) No, but a different optimizer would fix it.

   <details><summary>Answer</summary>

   b) Ranking chooses a candidate. The gate checks the actions. Any one-feature model gives the four f = 3 panels one p, so another optimizer or another cutoff cannot split them.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error, but it reports a feasible cutoff. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The counts at each cutoff.
   - b) It computes TP / (TP + FP), the precision. At the cutoff 0.7558 this is 100%, so a cutoff that misses 2 of 3 damaged panels passes the gate.
   - c) The gate allows FP = 2.
   - d) The cutoffs are tried in the wrong order.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 51: `recall = counts["TP"] / (counts["TP"] + counts["FP"])`. b) Recall is TP / (TP + FN). The code divides by TP + FP. At the cutoff 0.7558 only P206 is reviewed: TP 1, FP 0, so TP / (TP + FP) = 100%, but 2 damaged panels are missed. The program then releases a model that misses most damage. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Relax the gate: in the given numbers, set `GATE_MAX_FP = 2`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing. The model is the same, so the result is the same.
- b) The cutoffs 0.20 and 0.2994 pass now (TP 3, FP 2). The model did not change: only the target did.
- c) All cutoffs pass now.
- d) The four f = 3 panels get different p values.

<details><summary>Answer</summary>

b) With FP <= 2 allowed, reviewing all four f = 3 panels is acceptable, so every cutoff from 0.0558 up to 0.2994 passes. The scores and the counts are the same as before. Changing a release target after you see the results is a decision for the people who own the gate, not a fix of the model.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can no cutoff make this one-feature model pass the gate? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Four panels with f = 3 get the same p = 0.2994, so every cutoff either reviews all four, which gives FP = 2, or reviews none of them, which misses P204 and P205, and both cases fail recall 100% AND FP <= 1.

- [ ] I said that the four f = 3 panels have the same p, so they always get the same action.
- [ ] I said that reviewing them gives FP = 2.
- [ ] I said that not reviewing them misses two damaged panels, so recall falls below 100%.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
