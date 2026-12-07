# Calculate balanced class weights instead of guessing them

A class weight multiplies the loss of every record of its class. The balanced starting rule a_k = N / (2 n_k) gives 990 accepted and 10 damaged records the same total weight, 500 each: a0 = 0.50505, a1 = 50, a ratio of 99 : 1. You compute the weights, the weighted mean loss, and the constant p that each set of weights prefers. The 95 : 5 example gives 19 : 1.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Class weight a_k**: a loss multiplier for every record of class k. It is not an extra panel and not a feature coefficient of the model.
- **Balanced weights**: a_k = N / (2 n_k). Each class then has the total weight N / 2.
- **Weighted mean loss**: sum(a_i x loss_i) / sum(a_i), over all records i.
- **Cost-based weights**: weights chosen from the cost of each error, for example 1 for a false alarm and 5 for a missed crack.

## 1. Predict (before you write code)
The training pool has 990 accepted and 10 damaged records. With balanced weights, one damaged record gets how many times the loss weight of one accepted record?

- `"10"`
- `"50"`
- `"99"`
- `"990"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "10"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/72_balanced_class_weights
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Balanced class weights: a_k = N / (2 n_k)
Write `balanced_weights(n0, n1)`.
- N = n0 + n1 is the number of records. 2 is the number of classes.
- Return a tuple `(a0, a1)` with `a0 = N / (2 * n0)` and `a1 = N / (2 * n1)`. Do not round.
- Then the total weight of each class is N / 2: n0 * a0 = n1 * a1.
- Expected for 990 / 10: about `(0.50505, 50.0)`. For 95 / 5: about `(0.5263, 10.0)`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Balanced class weights"). Write only Step 1.

Context: A training pool has n0 accepted records (y = 0) and n1 damaged records (y = 1), for example 990 and 10. A class weight a_k multiplies the cross-entropy loss of every record of class k. For this calculation a constant predictor gives every record the same damage probability p. Step 1 calculates the balanced class weights from the class counts.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def balanced_weights(n0, n1):
    """Return (a0, a1) with a_k = N / (2 * n_k), where N = n0 + n1."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `balanced_weights(n0, n1)`.
- N = n0 + n1 is the number of records. 2 is the number of classes.
- Return a tuple `(a0, a1)` with `a0 = N / (2 * n0)` and `a1 = N / (2 * n1)`. Do not round.
- Then the total weight of each class is N / 2: n0 * a0 = n1 * a1.
- Expected for 990 / 10: about `(0.50505, 50.0)`. For 95 / 5: about `(0.5263, 10.0)`.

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

Compute N first. Then two divisions with brackets around `2 * n_k`.
</details>

<details><summary>Hint 2</summary>

The smaller class gets the larger weight.
</details>

### Step 2. The weighted mean loss divides by the sum of the weights
Write `weighted_mean_loss(p, n0, n1, a0, a1)`.
- Every record gets the same probability `p` (a constant predictor). Use the given `record_loss(p, y)`.
- Each accepted record's loss is multiplied by `a0`; each damaged record's loss by `a1`.
- Return `(n0 * a0 * loss0 + n1 * a1 * loss1) / (n0 * a0 + n1 * a1)`.
- Divide by the sum of the weights, not by the number of records. (With balanced weights the two are equal, 1000. With the cost weights (1, 5) they are not.)
- Expected with balanced weights for 990 / 10: p = 0.01 gives about `2.3076`; p = 0.50 gives about `0.6931`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Balanced class weights"). Write only Step 2.

Context: A training pool has n0 accepted records (y = 0) and n1 damaged records (y = 1), for example 990 and 10. A class weight a_k multiplies the cross-entropy loss of every record of class k. For this calculation a constant predictor gives every record the same damage probability p. Step 2 computes the weighted mean training loss of a constant predictor.

The file already has these lines (outside Step 2):
```python
import math
def record_loss(p, y): ...  # given: -ln(p) when y == 1, -ln(1 - p) when y == 0
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def weighted_mean_loss(p, n0, n1, a0, a1):
    """Return sum(a_i * loss_i) / sum(a_i) for a constant prediction p."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `weighted_mean_loss(p, n0, n1, a0, a1)`.
- Every record gets the same probability `p` (a constant predictor). Use the given `record_loss(p, y)`.
- Each accepted record's loss is multiplied by `a0`; each damaged record's loss by `a1`.
- Return `(n0 * a0 * loss0 + n1 * a1 * loss1) / (n0 * a0 + n1 * a1)`.
- Divide by the sum of the weights, not by the number of records. (With balanced weights the two are equal, 1000. With the cost weights (1, 5) they are not.)
- Expected with balanced weights for 990 / 10: p = 0.01 gives about `2.3076`; p = 0.50 gives about `0.6931`.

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

Write the numerator and the denominator as two separate lines.
</details>

<details><summary>Hint 2</summary>

The denominator is the total weight of all records: each class count times the weight of its class, added together.
</details>

### Step 3. Which constant p does the weighted loss prefer?
Write `best_weighted_constant(n0, n1, a0, a1, candidates)`.
- Return the candidate p with the smallest `weighted_mean_loss(p, n0, n1, a0, a1)`. On a tie, the first.
- Return the probability, not the loss.
- Expected on the grid 0.01 ... 0.99 for 990 / 10: no weights (1, 1) gives `0.01`; cost weights (1, 5) give `0.05`; balanced weights give `0.5`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Balanced class weights"). Write only Step 3.

Context: A training pool has n0 accepted records (y = 0) and n1 damaged records (y = 1), for example 990 and 10. A class weight a_k multiplies the cross-entropy loss of every record of class k. For this calculation a constant predictor gives every record the same damage probability p. Step 3 shows how the weights change the objective: which constant p is best now.

The file already has these lines (outside Step 3):
```python
def weighted_mean_loss(p, n0, n1, a0, a1): ...  # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def best_weighted_constant(n0, n1, a0, a1, candidates):
    """Return the candidate p with the smallest weighted mean loss (the first one on a tie)."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `best_weighted_constant(n0, n1, a0, a1, candidates)`.
- Return the candidate p with the smallest `weighted_mean_loss(p, n0, n1, a0, a1)`. On a tie, the first.
- Return the probability, not the loss.
- Expected on the grid 0.01 ... 0.99 for 990 / 10: no weights (1, 1) gives `0.01`; cost weights (1, 5) give `0.05`; balanced weights give `0.5`.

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

`min(candidates, key=...)` returns the candidate with the smallest key.
</details>

<details><summary>Hint 2</summary>

The key calls weighted_mean_loss from Step 2 with the same n0, n1, a0, a1.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Training pool: 990 accepted + 10 damaged = 1000 records
Balanced weights: a0 = 0.50505   a1 = 50.00000
Total class weight: accepted 500.0   damaged 500.0   sum 1000.0
Damaged-to-accepted loss-weight ratio a1 / a0 = 99 : 1

Constant p   weighted mean loss (balanced)   with cost weights a0, a1 = 1, 5
   0.01           2.3076                          0.2310
   0.50           0.6931                          0.6931

Best constant p, no weights (1, 1):   0.01
Best constant p, cost weights (1, 5): 0.05
Best constant p, balanced weights:    0.50

Your prediction: (not written)
Result: a1 / a0 = 50 / 0.50505 = 99
```
Read the output. Each class has the total weight 500.0; the sum is 1000.0. With balanced weights, p = 0.01 gives the weighted mean 2.3076 and p = 0.50 gives 0.6931, so the weighted loss now prefers p = 0.50. The cost weights (1, 5) prefer 0.05. The objective changed; the training records did not.

Your prediction and the result: a1 / a0 = 50 / 0.50505 = 990 / 10 = 99. 50 is a1 itself. For the 95 : 5 pool the ratio is 95 / 5 = 19.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that computes the sum of the weights or divides by it. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The weighted mean divides by the total weight. If you divide by the number of records instead, the result is right only when the weights sum to N, as balanced weights do.
   </details>

2. Does the 5% defect share of the 95 : 5 pool mean that you must use the defect weight 5?
   - a) Yes, 5% means weight 5.
   - b) No. Inverse frequency gives the ratio 19 : 1. A cost ratio or validation may support another choice.
   - c) Yes, because the cost of a miss is 5.
   - d) No, the weight must always be 99.

   <details><summary>Answer</summary>

   b) Balanced weights give 95 / 5 = 19 : 1. A cost of 5 for a missed crack gives a milder candidate, 5 : 1. Each needs a stated reason, and validation compares the candidates.
   </details>

3. Are class weights extra panels?
   - a) Yes, weight 99 adds 98 copies of each defect.
   - b) No. They change how strongly each record's error counts in the loss. No new panel is observed.
   - c) Yes, they are new model coefficients.
   - d) No, they are the cutoff.

   <details><summary>Answer</summary>

   b) Loss weights are not new evidence and not the model's feature coefficients. They change the learning objective only.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The balanced weights are wrong.
   - b) The weighted mean divides by the number of records. It is right for balanced weights (both are 1000) but wrong for the cost weights (1, 5).
   - c) The best constant is always 0.5.
   - d) The ratio is 19 instead of 99.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 41: `return weighted_sum / (n0 + n1)  # mean over all records`. b) With balanced weights the sum of the weights is exactly N = 1000, so the balanced column looks right. With the cost weights (1, 5) the sum is 1040, and the printed means are too large. A test with only balanced weights would not find this. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Use the fresh 100-record count example: set `N0, N1 = 95, 5`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing, the weights do not depend on the counts.
- b) a0 = 0.52632, a1 = 10.0, total weight 50 per class, and the ratio becomes 19 : 1.
- c) The ratio stays 99 : 1.
- d) The balanced best constant becomes 0.05.

<details><summary>Answer</summary>

b) a0 = 100 / 190 = 0.52632 and a1 = 100 / 10 = 10, so the ratio is 95 / 5 = 19. Each class still has half of the total weight. The balanced best constant stays 0.5: that is what 'balanced' means.
</details>

Then put the old value back.

## 6. Explain it in your own words
What do balanced class weights change, and what do they not change? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Balanced weights change the training objective so that both classes have the same total weight and rare-class mistakes count more, but they add no new panels or information and are only a starting candidate to compare on validation.

- [ ] I said that the weights change the loss (the objective).
- [ ] I said that they add no new panels or evidence.
- [ ] I said that they are a candidate to compare on validation, not an automatic best setting.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
