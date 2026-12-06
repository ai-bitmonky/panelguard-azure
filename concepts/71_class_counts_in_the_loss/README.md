# See how the class counts enter the training loss

990 accepted and 10 damaged training records. A deliberately limited model gives every record the same probability p. You compute the total loss of each class, the mean loss, and the constant p that the loss prefers: p = 0.01. With the cutoff 0.50 this model misses all 10 defects.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Constant predictor**: a model that gives the same p to every record. It cannot tell panels apart.
- **Cross-entropy loss of one record**: -ln(p) for a damaged record, -ln(1 - p) for an accepted record.
- **Class total**: the sum of the losses of all records of one class.
- **Mean loss**: the sum of all record losses / the number of records. Training makes this number small.

## 1. Predict (before you write code)
Every one of the 1,000 training records gets p = 0.01. Which class adds more total loss: the 990 accepted records or the 10 damaged records?

- `"accepted"`: The 990 accepted records
- `"damaged"`: The 10 damaged records
- `"equal"`: Both add the same

Write your answer into `starter.py`, for example `MY_PREDICTION = "accepted"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/71_class_counts_in_the_loss
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The total loss of each class
Write `class_totals(p, n0, n1)`.
- Every record gets the same probability `p`. So all accepted records have the same loss, and all damaged records have the same loss.
- Use the given `record_loss(p, y)`: it is `-ln(1 - p)` for y = 0 and `-ln(p)` for y = 1.
- Return a tuple `(accepted total, damaged total)` = `(n0 * record_loss(p, 0), n1 * record_loss(p, 1))`.
- Expected for p = 0.01, n0 = 990, n1 = 10: about `(9.9498, 46.0517)`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Class counts in the loss"). Write only Step 1.

Context: A training pool has n0 accepted records (label y = 0) and n1 damaged records (y = 1), for example 990 and 10. A deliberately limited constant predictor gives every record the same damage probability p. The training loss is the mean binary cross-entropy over all records. Step 1 computes how much total loss each class adds when every record gets the same p.

The file already has these lines (outside Step 1):
```python
import math
def record_loss(p, y): ...  # given: -ln(p) when y == 1, -ln(1 - p) when y == 0
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def class_totals(p, n0, n1):
    """Return (total loss of the n0 accepted records, total loss of the n1 damaged records)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `class_totals(p, n0, n1)`.
- Every record gets the same probability `p`. So all accepted records have the same loss, and all damaged records have the same loss.
- Use the given `record_loss(p, y)`: it is `-ln(1 - p)` for y = 0 and `-ln(p)` for y = 1.
- Return a tuple `(accepted total, damaged total)` = `(n0 * record_loss(p, 0), n1 * record_loss(p, 1))`.
- Expected for p = 0.01, n0 = 990, n1 = 10: about `(9.9498, 46.0517)`.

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

Two multiplications: count of the class times the loss of one record of that class.
</details>

<details><summary>Hint 2</summary>

An accepted record has y = 0, so its loss uses 1 - p.
</details>

### Step 2. The mean loss over all records
Write `mean_loss(p, n0, n1)`.
- Get the two totals with `class_totals` from Step 1.
- Return `(accepted total + damaged total) / (n0 + n1)`: the mean over all records.
- Every record counts once. Do not divide by the number of classes.
- Expected for 990 / 10: p = 0.01 gives about `0.0560`; p = 0.50 gives about `0.6931`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Class counts in the loss"). Write only Step 2.

Context: A training pool has n0 accepted records (label y = 0) and n1 damaged records (y = 1), for example 990 and 10. A deliberately limited constant predictor gives every record the same damage probability p. The training loss is the mean binary cross-entropy over all records. Step 2 computes the mean training loss of the constant predictor.

The file already has these lines (outside Step 2):
```python
def class_totals(p, n0, n1): ...  # Step 1: returns (accepted total, damaged total)
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def mean_loss(p, n0, n1):
    """Return the mean loss over all n0 + n1 records."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `mean_loss(p, n0, n1)`.
- Get the two totals with `class_totals` from Step 1.
- Return `(accepted total + damaged total) / (n0 + n1)`: the mean over all records.
- Every record counts once. Do not divide by the number of classes.
- Expected for 990 / 10: p = 0.01 gives about `0.0560`; p = 0.50 gives about `0.6931`.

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

Unpack the pair: `a, d = class_totals(p, n0, n1)`.
</details>

<details><summary>Hint 2</summary>

The denominator is the number of records, n0 + n1.
</details>

### Step 3. The constant p with the smallest mean loss
Write `best_constant(n0, n1, candidates)`.
- `candidates` is a list of probabilities, for example 0.01, 0.02, ..., 0.99.
- Return the candidate with the smallest `mean_loss(candidate, n0, n1)`. On a tie, return the first one.
- Return the probability, not the loss. Return only a value from `candidates`.
- Expected for 990 / 10 on the grid 0.01 ... 0.99: `0.01` (which is 10 / 1000).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Class counts in the loss"). Write only Step 3.

Context: A training pool has n0 accepted records (label y = 0) and n1 damaged records (y = 1), for example 990 and 10. A deliberately limited constant predictor gives every record the same damage probability p. The training loss is the mean binary cross-entropy over all records. Step 3 finds which constant probability the plain (unweighted) loss prefers.

The file already has these lines (outside Step 3):
```python
def mean_loss(p, n0, n1): ...  # Step 2: mean loss over all n0 + n1 records
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def best_constant(n0, n1, candidates):
    """Return the candidate p with the smallest mean loss (the first one on a tie)."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `best_constant(n0, n1, candidates)`.
- `candidates` is a list of probabilities, for example 0.01, 0.02, ..., 0.99.
- Return the candidate with the smallest `mean_loss(candidate, n0, n1)`. On a tie, return the first one.
- Return the probability, not the loss. Return only a value from `candidates`.
- Expected for 990 / 10 on the grid 0.01 ... 0.99: `0.01` (which is 10 / 1000).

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

`min(candidates, key=...)` returns the item with the smallest key, and the first one on a tie.
</details>

<details><summary>Hint 2</summary>

The key is a function of one candidate p: `lambda p: mean_loss(p, n0, n1)`.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Constant predictor on 990 accepted + 10 damaged training records
     p  loss/accepted  loss/damaged  total accepted  total damaged  mean loss
  0.01        0.01005       4.60517          9.9498        46.0517     0.0560
  0.10        0.10536       2.30259        104.3069        23.0259     0.1273
  0.50        0.69315       0.69315        686.2157         6.9315     0.6931

Best constant p on the grid 0.01 ... 0.99: 0.01 (= 10 / 1000 = 0.0100)
With the cutoff 0.50, p = 0.01 gives NO REVIEW for every panel: 10 of 10 damaged panels missed.

Your prediction: (not written)
Result at p = 0.01: accepted total 9.9498, damaged total 46.0517
```
Read the table. At p = 0.01 the mean loss is (9.9498 + 46.0517) / 1000 = 0.0560. At p = 0.50 it is 0.6931. The best constant on the grid is 0.01 = 10 / 1000, the share of damaged records. With the cutoff 0.50, this p gives NO REVIEW to every panel, so all 10 defects are missed.

Your prediction and the result: The 10 damaged records add 46.0517, the 990 accepted records add 9.9498. One damaged record has the loss -ln(0.01) = 4.60517; one accepted record has -ln(0.99) = 0.01005. Few records do not automatically add little loss.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that divides by the number of records. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Every record counts once in the mean. This is how the class counts enter the loss: 990 accepted records pull p down much more than 10 damaged records pull it up.
   </details>

2. Why does the plain mean loss prefer p = 0.01 for this constant predictor?
   - a) Because 0.01 is the smallest candidate.
   - b) Because 0.01 = 10 / 1000, the share of damaged records. The 990 accepted records dominate the sum.
   - c) Because the cutoff is 0.50.
   - d) Because the damaged records add little loss.

   <details><summary>Answer</summary>

   b) Among constant predictions, the unweighted cross-entropy is smallest at p = n1 / N. Try the change: with 950 / 50 the best constant becomes 0.05.
   </details>

3. Can class weighting make this constant predictor find the damaged panels?
   - a) Yes, with a large enough weight.
   - b) No. Weighting changes the loss, but a constant predictor gives every panel the same p. It has no information to tell panels apart.
   - c) Yes, if the cutoff is 0.01.
   - d) No, because the loss is already 0.

   <details><summary>Answer</summary>

   b) Weights change priorities. They cannot add information that the model does not have. Useful features are needed to separate the classes.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The class totals are wrong.
   - b) The mean divides by the number of classes (2), not by the number of records (1,000).
   - c) The best constant is the largest candidate.
   - d) The loss uses log10.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 41: `return (accepted_total + damaged_total) / 2  # mean of the two class totals`. b) Dividing by 2 gives 28.0 instead of 0.0560 at p = 0.01. The printed best constant can still look plausible, so the mistake is easy to miss. The mean of a training loss is over records. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Use a training pool with more damaged records: set `N0, N1 = 950, 50`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Only the damaged totals.
- b) All totals and means change, and the best constant becomes 0.05 = 50 / 1000.
- c) The best constant stays 0.01.
- d) The per-record losses change.

<details><summary>Answer</summary>

b) The per-record losses depend only on p, so they do not change. The totals and the mean change with the counts. The best constant follows the share of damaged records: 50 / 1000 = 0.05. It is still below 0.50, so all damaged panels are still missed.
</details>

Then put the old value back.

## 6. Explain it in your own words
How do the class counts enter the mean training loss? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The mean loss adds the loss of every record and divides by the number of records, so each class adds its count times its per-record loss, and the large accepted class pulls a constant prediction towards the share of damaged records.

- [ ] I said that the mean is over records, not over classes.
- [ ] I said that each class adds count x per-record loss.
- [ ] I said that the large class pulls the prediction towards its own label.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
