# Batch size changes the number of updates in an epoch

The same 24 training records are used with three batch sizes: B = 3, 6 and 12. You count the updates of 2 epochs, the record presentations of a fixed number of updates, and the epochs that these presentations make. The result shows that "8 updates" is a different amount of training for each batch size.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Update**: one change of the weights. Here every batch gives one update.
- **Epoch**: one full pass through the training set.
- **Record presentation**: one use of one training record in one update. A repeated use is not a new panel.
- **Training budget**: the amount of training that a comparison keeps the same, for example 2 epochs or 8 updates.

## 1. Predict (before you write code)
N = 24 training records. Every batch gives one update. The run stops after 8 updates. How many epochs does the run with batch size B = 12 complete?

- `"1"`
- `"2"`
- `"4"`
- `"8"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "1"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/44_batch_size_budget
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Updates in the same number of epochs
Write `updates_for_epochs(n, batch, epochs)`.
- Return the number of updates in `epochs` full epochs, as an int.
- Use the given function `updates_per_epoch(n, batch)`.
- Expected for N = 24 and 2 epochs: B = 3 gives `16`, B = 6 gives `8`, B = 12 gives `4`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Batch size and the training budget"). Write only Step 1.

Context: The same N = 24 training records are trained with the batch sizes B = 3, 6 and 12. Every batch gives one update. The batches of one epoch are given by batch_sizes(n, batch); the last batch can be smaller. Each new epoch uses the same batches again in the same order. Step 1 counts the updates of a fixed number of epochs.

The file already has these lines (outside Step 1):
```python
def batch_sizes(n, batch):
    """Return the list of batch sizes of one epoch. The last batch can be smaller; keep it."""

def updates_per_epoch(n, batch):
    """Return the number of updates in one epoch: ceil(n / batch), as an int."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def updates_for_epochs(n, batch, epochs):
    """Return the number of updates in `epochs` full epochs, as an int."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `updates_for_epochs(n, batch, epochs)`.
- Return the number of updates in `epochs` full epochs, as an int.
- Use the given function `updates_per_epoch(n, batch)`.
- Expected for N = 24 and 2 epochs: B = 3 gives `16`, B = 6 gives `8`, B = 12 gives `4`.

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

Every epoch has the same number of updates.
</details>

<details><summary>Hint 2</summary>

Do not compute epochs * n // batch: it loses the last, smaller batch. Use updates_per_epoch.
</details>

### Step 2. Record presentations in the same number of updates
Write `presentations(n, batch, updates)`.
- Return the record presentations of the first `updates` updates, as an int.
- The presentations of one update are the actual size of its batch. Use the given function `batch_sizes(n, batch)` for the batches of one epoch. After the last batch, the next epoch starts again with the first batch.
- Do not compute updates * batch: the last batch of an epoch can be smaller.
- Expected for N = 24 and 8 updates: B = 3 gives `24`, B = 6 gives `48`, B = 12 gives `96`. For N = 5, B = 2 (batches [2, 2, 1]), 4 updates give `7`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Batch size and the training budget"). Write only Step 2.

Context: The same N = 24 training records are trained with the batch sizes B = 3, 6 and 12. Every batch gives one update. The batches of one epoch are given by batch_sizes(n, batch); the last batch can be smaller. Each new epoch uses the same batches again in the same order. Step 2 counts the record presentations of a fixed number of updates.

The file already has these lines (outside Step 2):
```python
def batch_sizes(n, batch):
    """Return the list of batch sizes of one epoch. The last batch can be smaller; keep it."""

def updates_per_epoch(n, batch):
    """Return the number of updates in one epoch: ceil(n / batch), as an int."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def presentations(n, batch, updates):
    """Return the record presentations of the first `updates` updates: the sum of the actual batch sizes."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `presentations(n, batch, updates)`.
- Return the record presentations of the first `updates` updates, as an int.
- The presentations of one update are the actual size of its batch. Use the given function `batch_sizes(n, batch)` for the batches of one epoch. After the last batch, the next epoch starts again with the first batch.
- Do not compute updates * batch: the last batch of an epoch can be smaller.
- Expected for N = 24 and 8 updates: B = 3 gives `24`, B = 6 gives `48`, B = 12 gives `96`. For N = 5, B = 2 (batches [2, 2, 1]), 4 updates give `7`.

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

Update k (counted from 0) uses the batch with the position k % len(sizes) in the list.
</details>

<details><summary>Hint 2</summary>

For N = 5, B = 2: the updates use the batches 2, 2, 1, 2, ... so 4 updates give 2 + 2 + 1 + 2.
</details>

### Step 3. Epochs from presentations
Write `epochs_done(n, shown)`.
- Input: `n`, the number of training records, and `shown`, a number of record presentations.
- Return how many epochs these presentations make: `shown / n`, as a float. Do not round.
- Expected for N = 24: 24 gives `1.0`, 48 gives `2.0`, 96 gives `4.0`. For N = 5, 7 gives `1.4`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Batch size and the training budget"). Write only Step 3.

Context: The same N = 24 training records are trained with the batch sizes B = 3, 6 and 12. Every batch gives one update. The batches of one epoch are given by batch_sizes(n, batch); the last batch can be smaller. Each new epoch uses the same batches again in the same order. Step 3 turns a number of record presentations into a number of epochs.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def epochs_done(n, shown):
    """Return how many epochs `shown` record presentations make: shown / n, as a float."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `epochs_done(n, shown)`.
- Input: `n`, the number of training records, and `shown`, a number of record presentations.
- Return how many epochs these presentations make: `shown / n`, as a float. Do not round.
- Expected for N = 24: 24 gives `1.0`, 48 gives `2.0`, 96 gives `4.0`. For N = 5, 7 gives `1.4`.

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

One epoch uses every record once: one epoch = n presentations.
</details>

<details><summary>Hint 2</summary>

Use normal division `/`, so that a part of an epoch is kept (1.4 epochs).
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Batch size and the training budget
N = 24 training records. One update after every batch.

Part 1. The same budget of 2 epochs
   B  updates/epoch  updates  presentations
   3              8       16             48
   6              4        8             48
  12              2        4             48

Part 2. The same budget of 8 updates
   B  presentations  epochs
   3             24    1.00
   6             48    2.00
  12             96    4.00

Part 3. A last batch that is smaller: N = 5, B = 2, batches [2, 2, 1]
  4 updates = 7 presentations = 1.40 epochs

Your prediction for B = 12: (not written)
Result: 8 updates = 96 presentations = 4.00 epochs
```
Read Part 1: with the same 2 epochs, every run has 48 presentations, but 16, 8 and 4 updates. Read Part 2: with the same 8 updates, the runs have 24, 48 and 96 presentations, so 1, 2 and 4 epochs. Part 3 shows why Step 2 adds the actual batch sizes: 4 updates give 7 presentations, not 8.

Your prediction and the result: The run with B = 12 completes 4 epochs: 8 updates x 12 records = 96 presentations, and 96 / 24 = 4. With B = 3, the same 8 updates make only 24 presentations: 1 epoch.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that adds up the actual batch sizes. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. This line counts the records that each update really used. With a smaller last batch, updates x B would count records that do not exist.
   </details>

2. Are 8 updates the same amount of training for every batch size?
   - a) Yes. Each run changes the weights 8 times.
   - b) No. Updates x actual batch size gives the presentations: 24, 48 or 96 here.
   - c) Yes, when the learning rate is the same.
   - d) No, because a larger batch always trains better.

   <details><summary>Answer</summary>

   b) The number of updates is the same, but each update uses a different number of records. A comparison of batch sizes must say which budget it keeps the same: epochs, updates or time.
   </details>

3. The run with B = 12 has 96 presentations after 8 updates. How many different physical panels did it see?
   - a) 96
   - b) 24: each of the 24 records was used 4 times.
   - c) 12
   - d) 8

   <details><summary>Answer</summary>

   b) A presentation is one use of one record. Using a record again is not a new physical panel. The training set still has 24 panels.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. Parts 1 and 2 look the same as in your program. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Nothing, because 24 is divisible by 3, 6 and 12.
   - b) When the last batch of an epoch is smaller, it counts records that do not exist: N = 5, B = 2, 4 updates give 8 presentations instead of 7.
   - c) The number of epochs in Part 1 is wrong.
   - d) It counts each record only once.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 43: `return updates * batch`. b) updates x batch treats every batch as full. For N = 24 and B = 3, 6 or 12 all batches are full, so the tables look right. For N = 5 and B = 2 the batches are 2, 2 and 1: 4 updates use 7 records, and the program prints 8 and 1.60 epochs. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Change the update budget from 8 to 12: in the given numbers, set `STOP_AFTER = 12`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed in Part 2?
- a) Nothing, because the batch sizes did not change.
- b) Every run has 1.5 times more presentations: 36, 72 and 144, so 1.50, 3.00 and 6.00 epochs.
- c) Only the run with B = 12 changed.
- d) Part 1 changed too.

<details><summary>Answer</summary>

b) 12 updates instead of 8 is 1.5 times the budget for each run. The ratio between the runs stays the same: B = 12 still sees 4 times more presentations than B = 3. Part 1 does not use STOP_AFTER, so it does not change.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must a comparison of batch sizes say which budget it keeps the same? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The same number of updates gives a different number of record presentations for each batch size, and the same number of epochs gives a different number of updates, so the result of the comparison depends on the budget that we keep fixed.

- [ ] I said that the same number of updates gives different presentations for each batch size.
- [ ] I said that the same number of epochs gives a different number of updates.
- [ ] I said that the comparison must state the budget: epochs, updates or time.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
