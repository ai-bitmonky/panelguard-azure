# Mean reduction: average the batch contributions with the actual record count

The shared model receives one gradient per batch. You compare the sum and the mean of the contributions, see what happens when every record is duplicated, and compute the mean loss of each batch when the last batch is incomplete. The mean always divides by the actual number of records.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Reduction**: the rule that turns the values of many records into one number. Sum reduction adds them. Mean reduction adds them and divides by their count.
- **Batch**: the records used together for one update.
- **Incomplete final batch**: the last batch has fewer records than the planned batch size, because the records ran out.
- **Duplicated record**: a copy of a record. It is not a new, independent panel.

## 1. Predict (before you write code)
The weight contributions are 0.88, 1.68 and -1.28. Now every record is duplicated once, so there are six contributions. What happens to the sum and to the mean?

- `"mean doubles"`: The mean doubles; the sum stays the same.
- `"sum doubles"`: The sum doubles; the mean stays the same.
- `"both double"`: Both double.
- `"nothing"`: Nothing changes.

Write your answer into `starter.py`, for example `MY_PREDICTION = "mean doubles"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/32_mean_reduction_batches
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Mean reduction with the actual count
Write `mean_reduction(values)`.
- Input: a list of numbers, for example `[0.88, 1.68, -1.28]`.
- Return their sum divided by the number of values in the list, as a float. Do not round.
- Expected: `[0.88, 1.68, -1.28]` gives `0.426667`. `[0.20, 0.60]` gives `0.40`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Mean reduction over a batch"). Write only Step 1.

Context: A batch of three training panels gives the weight-gradient contributions 0.88, 1.68 and -1.28 and the losses 0.58, 0.82 and 0.39. A second, incomplete batch has only two losses: 0.20 and 0.60. One shared model receives one value per batch. Step 1 is the mean reduction: one number for the whole batch.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def mean_reduction(values):
    """Return the sum of the values divided by the number of values."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `mean_reduction(values)`.
- Input: a list of numbers, for example `[0.88, 1.68, -1.28]`.
- Return their sum divided by the number of values in the list, as a float. Do not round.
- Expected: `[0.88, 1.68, -1.28]` gives `0.426667`. `[0.20, 0.60]` gives `0.40`.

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

Use `len(values)`, not a fixed number.
</details>

<details><summary>Hint 2</summary>

Keep the signs: -1.28 lowers the sum.
</details>

### Step 2. Sum and mean, before and after duplicating
Write `reductions(values)`.
- Make a duplicated list in which every value appears twice (for example the list followed by itself).
- Return the tuple `(sum, mean, sum_duplicated, mean_duplicated)`. Use `mean_reduction` from Step 1 for the means.
- Do not change the input list.
- Expected for `[0.88, 1.68, -1.28]`: `(1.28, 0.426667, 2.56, 0.426667)`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Mean reduction over a batch"). Write only Step 2.

Context: A batch of three training panels gives the weight-gradient contributions 0.88, 1.68 and -1.28 and the losses 0.58, 0.82 and 0.39. A second, incomplete batch has only two losses: 0.20 and 0.60. One shared model receives one value per batch. Step 2 shows what duplicated records do to the sum and to the mean.

The file already has these lines (outside Step 2). Use them; do not write them again:
```python
def mean_reduction(values):
    """Return the sum of the values divided by the number of values."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def reductions(values):
    """Return (sum, mean, sum_duplicated, mean_duplicated); duplicated = every value twice."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `reductions(values)`.
- Make a duplicated list in which every value appears twice (for example the list followed by itself).
- Return the tuple `(sum, mean, sum_duplicated, mean_duplicated)`. Use `mean_reduction` from Step 1 for the means.
- Do not change the input list.
- Expected for `[0.88, 1.68, -1.28]`: `(1.28, 0.426667, 2.56, 0.426667)`.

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

Make a new list in which every value appears twice: join the list with itself. This gives a new list and leaves the input as it is.
</details>

<details><summary>Hint 2</summary>

Do not use `values.extend(values)` or `+=` on the input: that changes the caller's list.
</details>

### Step 3. One mean per batch; the last batch can be shorter
Write `batch_means(values, batch_size)`.
- Split the values into batches in their order: the first `batch_size` values, then the next `batch_size` values, and so on. The last batch has the values that are left; it can be shorter.
- Return a list with the mean of each batch. Divide by the actual number of values in that batch (use `mean_reduction`). Do not round.
- Expected: `[0.58, 0.82, 0.39, 0.20, 0.60]` with batch_size 3 gives `[0.596667, 0.40]`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Mean reduction over a batch"). Write only Step 3.

Context: A batch of three training panels gives the weight-gradient contributions 0.88, 1.68 and -1.28 and the losses 0.58, 0.82 and 0.39. A second, incomplete batch has only two losses: 0.20 and 0.60. One shared model receives one value per batch. Step 3 computes the mean loss of each batch. The last batch is incomplete.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def mean_reduction(values):
    """Return the sum of the values divided by the number of values."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def batch_means(values, batch_size):
    """Split the values into batches of batch_size, in order (the last batch may be shorter); return each batch mean."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `batch_means(values, batch_size)`.
- Split the values into batches in their order: the first `batch_size` values, then the next `batch_size` values, and so on. The last batch has the values that are left; it can be shorter.
- Return a list with the mean of each batch. Divide by the actual number of values in that batch (use `mean_reduction`). Do not round.
- Expected: `[0.58, 0.82, 0.39, 0.20, 0.60]` with batch_size 3 gives `[0.596667, 0.40]`.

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

Loop over the start index of each batch: from 0 to the end of the list, in steps of batch_size. A slice stops at the end of the list without an error, so the last batch can be shorter.
</details>

<details><summary>Hint 2</summary>

The incomplete batch [0.20, 0.60] has 2 records: its mean is 0.80 / 2.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Mean reduction over a batch

Part 1. Weight contributions [0.88, 1.68, -1.28]
Step 1  mean = 0.426667
Step 2  sum = 1.28   mean = 0.426667
        every record duplicated:   sum = 2.56   mean = 0.426667

Part 2. Losses [0.58, 0.82, 0.39, 0.2, 0.6] in batches of 3
Step 3  batch 1: [0.58, 0.82, 0.39]  ->  mean = 0.596667  (3 records)
Step 3  batch 2: [0.2, 0.6]  ->  mean = 0.400000  (2 records)

Your prediction: (not written)
Result: duplicating doubles the sum (1.28 -> 2.56); the mean stays 0.426667.
```
Read Part 1: the mean 0.426667 is the same before and after duplicating; only the sum doubles. Read Part 2: batch 1 has 3 records and the mean 0.596667 (shown as 0.60). Batch 2 has only 2 records, and its mean is 0.80 / 2 = 0.40.

Your prediction and the result: The sum goes from 1.28 to 2.56. The mean stays 0.426667, because the sum and the record count both double. The duplicates are not new, independent panels, so they add no new evidence.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that makes the mean depend on the actual number of records. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. len(values) counts the records that are really there. A fixed number would give a wrong mean for any batch of another size.
   </details>

2. Why does the shared model receive the mean of the contributions and not the sum?
   - a) The mean is always smaller.
   - b) With the mean, the size of the gradient does not grow with the batch size, so one learning rate means the same step for every batch size.
   - c) The sum cannot be negative.
   - d) The mean removes the damaged panels.

   <details><summary>Answer</summary>

   b) A sum of 6 records is about twice a sum of 3 records. With the sum, the learning rate would have to change with the batch size. A sum reduction is possible, but then the learning rate must be read with it.
   </details>

3. The duplicated records gave the same mean. Are they new, independent panels?
   - a) Yes: there are now six records.
   - b) No: they are copies of the same three panels. They add no new evidence.
   - c) Yes, if their labels are kept.
   - d) Only for the bias.

   <details><summary>Answer</summary>

   b) A copy of P101 has the same readings and the same label. It repeats evidence; it does not add any.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Run it and compare batch 2 with your output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Batch 1 gets a wrong mean.
   - b) The incomplete final batch is divided by the planned size 3 instead of its actual count 2. Its mean becomes 0.27 instead of 0.40.
   - c) The batches are taken in the wrong order.
   - d) The sum is used instead of the mean.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 42: `means.append(sum(batch) / batch_size)  # mean of the batch`. b) batch_size is the plan, not the count. The last batch [0.20, 0.60] has 2 records, so its mean is 0.80 / 2 = 0.40. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Use smaller batches: set `BATCH_SIZE = 2`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed in Part 2?
- a) Nothing.
- b) There are 3 batches now: [0.58, 0.82], [0.39, 0.20] and [0.60]. The last batch has 1 record, and its mean is 0.60.
- c) There are 2 batches, both with 2 records.
- d) Part 1 changed too.

<details><summary>Answer</summary>

b) 5 records in batches of 2 give 2 full batches and 1 incomplete batch with 1 record. Each mean divides by its actual count. Part 1 does not use BATCH_SIZE.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must the mean of the last batch divide by its actual count? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The mean must describe the records that are in the batch, so the last batch with 2 records divides by 2; dividing by the planned size 3 makes its mean too small and gives its records less weight.

- [ ] I said that the last batch has fewer records than planned.
- [ ] I said that the mean divides by the count of records in that batch.
- [ ] I said what goes wrong with the planned size.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
