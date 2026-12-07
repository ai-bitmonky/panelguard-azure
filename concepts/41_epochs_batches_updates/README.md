# Epochs, batches and updates: one epoch is one complete pass through the training set

A batch is the set of records used together for one update. An epoch ends when every training record has been used once. You split an epoch's order of records into batches, count the updates per epoch, and log two epochs of training: first with our three panels in one batch, then with six records in batches of two.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Batch**: the records used together for one update. Batch size B: the planned number of records in a batch.
- **Update**: one change of the parameters, after one batch.
- **Epoch**: one complete pass through the training set. Every record is used once. It counts a pass, not a time.
- **Shuffling**: a new order of the same records for the next epoch. The records and labels do not change.

## 1. Predict (before you write code)
Six training records A to F, two records per batch, one update after each batch. How many updates are made in 2 epochs?

- `"2"`: 2: one per epoch
- `"3"`
- `"6"`
- `"12"`: 12: one per record and epoch

Write your answer into `starter.py`, for example `MY_PREDICTION = "2"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/41_epochs_batches_updates
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Split one epoch's order into batches
Write `make_batches(order, batch_size)`.
- Input: a list of record names in the order of this epoch, and the batch size.
- Return a list of batches. Each batch is a list of consecutive records: the first `batch_size` records, then the next `batch_size`, and so on. The last batch has the records that are left; it can be shorter.
- Keep the order. Do not drop any record.
- Expected: `make_batches(["A", "B", "C", "D", "E", "F"], 2)` gives `[["A", "B"], ["C", "D"], ["E", "F"]]`. Our three panels with batch size 3 give one batch: `[["P101", "P102", "P103"]]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Epochs, batches and updates"). Write only Step 1.

Context: A training set of N records is used in epochs. In each epoch the records come in a given order, are split into batches of batch_size records (the last batch can be shorter), and one parameter update follows each batch. Example: six records A to F, batch size 2; epoch 1 uses the order A B C D E F, epoch 2 the shuffled order D A F B C E. Step 1 splits the records of one epoch into batches.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def make_batches(order, batch_size):
    """Split the list order into consecutive batches of batch_size records; the last batch may be shorter."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `make_batches(order, batch_size)`.
- Input: a list of record names in the order of this epoch, and the batch size.
- Return a list of batches. Each batch is a list of consecutive records: the first `batch_size` records, then the next `batch_size`, and so on. The last batch has the records that are left; it can be shorter.
- Keep the order. Do not drop any record.
- Expected: `make_batches(["A", "B", "C", "D", "E", "F"], 2)` gives `[["A", "B"], ["C", "D"], ["E", "F"]]`. Our three panels with batch size 3 give one batch: `[["P101", "P102", "P103"]]`.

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

`range()` with a step gives the start index of every batch: 0, batch_size, 2 * batch_size, and so on.
</details>

<details><summary>Hint 2</summary>

A slice from a start index to start + batch_size stops at the end of the list without an error, so the last batch can be shorter.
</details>

### Step 2. How many updates does one epoch have?
Write `updates_per_epoch(n_records, batch_size)`.
- Return the number of batches in one epoch: one update follows each batch.
- A shorter last batch also counts: 7 records with batch size 2 give 4 updates.
- Expected: (3, 3) gives `1`. (6, 2) gives `3`. (7, 2) gives `4`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Epochs, batches and updates"). Write only Step 2.

Context: A training set of N records is used in epochs. In each epoch the records come in a given order, are split into batches of batch_size records (the last batch can be shorter), and one parameter update follows each batch. Example: six records A to F, batch size 2; epoch 1 uses the order A B C D E F, epoch 2 the shuffled order D A F B C E. Step 2 counts the updates in one epoch from the number of records and the batch size.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def updates_per_epoch(n_records, batch_size):
    """Return the number of updates in one epoch: one per batch, including a shorter last batch."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `updates_per_epoch(n_records, batch_size)`.
- Return the number of batches in one epoch: one update follows each batch.
- A shorter last batch also counts: 7 records with batch size 2 give 4 updates.
- Expected: (3, 3) gives `1`. (6, 2) gives `3`. (7, 2) gives `4`.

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

6 records / 2 per batch = 3 batches. With 7 records, the 7th record needs its own batch.
</details>

<details><summary>Hint 2</summary>

`math.ceil` rounds up. The file already imports math. Integer division `//` rounds down.
</details>

### Step 3. Log two epochs: the update number continues
Write `training_log(orders, batch_size)`.
- Input: a list of orders, one per epoch (for example the order of epoch 1 and the shuffled order of epoch 2).
- For each epoch (numbered from 1), split its order with `make_batches` from Step 1. For each batch, add 1 to the update counter and append `(epoch, update, batch)`.
- The update counter does not restart in a new epoch.
- Expected for the six records, batch size 2: 6 entries; the first is `(1, 1, ["A", "B"])`, the fourth `(2, 4, ["D", "A"])`, the last `(2, 6, ["C", "E"])`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Epochs, batches and updates"). Write only Step 3.

Context: A training set of N records is used in epochs. In each epoch the records come in a given order, are split into batches of batch_size records (the last batch can be shorter), and one parameter update follows each batch. Example: six records A to F, batch size 2; epoch 1 uses the order A B C D E F, epoch 2 the shuffled order D A F B C E. Step 3 runs through all epochs and logs every update.

The file already has these lines (outside Step 3). Use them; do not write them again:
```python
def make_batches(order, batch_size):
    """Split the list order into consecutive batches of batch_size records; the last batch may be shorter."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def training_log(orders, batch_size):
    """Return a list of (epoch, update, batch): epochs count from 1, update numbers continue across epochs."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `training_log(orders, batch_size)`.
- Input: a list of orders, one per epoch (for example the order of epoch 1 and the shuffled order of epoch 2).
- For each epoch (numbered from 1), split its order with `make_batches` from Step 1. For each batch, add 1 to the update counter and append `(epoch, update, batch)`.
- The update counter does not restart in a new epoch.
- Expected for the six records, batch size 2: 6 entries; the first is `(1, 1, ["A", "B"])`, the fourth `(2, 4, ["D", "A"])`, the last `(2, 6, ["C", "E"])`.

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

Two loops: over the epochs, and inside it over the batches of that epoch.
</details>

<details><summary>Hint 2</summary>

Create the update counter once, before the epoch loop.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Epochs, batches and updates

Case 1. Our three panels
N = 3 records, batch size B = 3
Step 1  epoch 1 batches: [['P101', 'P102', 'P103']]
Step 2  updates per epoch: 1
Step 3  epoch  update  batch
            1       1  P101, P102, P103
            2       2  P101, P102, P103
After 2 epochs: 2 updates; each record was used 2 times.

Case 2. Six records, shuffled in epoch 2
N = 6 records, batch size B = 2
Step 1  epoch 1 batches: [['A', 'B'], ['C', 'D'], ['E', 'F']]
Step 2  updates per epoch: 3
Step 3  epoch  update  batch
            1       1  A, B
            1       2  C, D
            1       3  E, F
            2       4  D, A
            2       5  F, B
            2       6  C, E
After 2 epochs: 6 updates; each record was used 2 times.

Your prediction: (not written)
Result: 6 updates after 2 epochs.
```
Read Case 1: one batch with all three panels, so each epoch has exactly 1 update. Read Case 2: 3 updates per epoch; epoch 2 uses the shuffled order D A F B C E and continues with updates 4, 5 and 6. Every record was used twice.

Your prediction and the result: 6 records / 2 per batch = 3 batches = 3 updates per epoch. 2 epochs give 6 updates, and every record is used twice. With our three panels in one batch of 3, 1 batch = 1 update = 1 epoch.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that counts one update. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. The counter grows once per batch and is never reset, so the update numbers continue across epochs: 1 to 3 in epoch 1, 4 to 6 in epoch 2.
   </details>

2. Did epoch 2 add new panels to the training set?
   - a) Yes: D, A, F, B, C, E are new records.
   - b) No. The records and labels stay fixed; epoch 2 uses the same records in another order. Only the model parameters change.
   - c) Yes, if the order is shuffled.
   - d) No, because epoch 2 uses only half of the records.

   <details><summary>Answer</summary>

   b) Shuffling changes the order, not the records or labels. Each record still appears once in the pass.
   </details>

3. With our three panels, why is 1 batch = 1 update = 1 epoch?
   - a) Because an epoch is one update by definition.
   - b) Because the batch contains the whole training set (B = N = 3). With B = 2 and N = 6, one epoch has 3 updates.
   - c) Because there are three panels.
   - d) Because the learning rate is 0.50.

   <details><summary>Answer</summary>

   b) The equality holds only when one batch is the whole training set. Smaller batches let the model update before it has seen the whole set.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and prints the same output for both cases. It has one mistake. Think of a training set with 7 records. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Case 2 prints the wrong number of updates.
   - b) Integer division rounds down: with 7 records and batch size 2 it says 3 updates, but there are 4 batches. The shorter last batch is not counted.
   - c) The epochs are counted from 0.
   - d) Nothing: // and ceil always give the same result.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 36: `return n_records // batch_size  # number of batches`. b) 6 / 2 and 3 / 3 divide exactly, so the output does not show the mistake. The check of Step 2 tests 7 records and finds it.
</details>

## 5. Change one thing and compare
Use larger batches in Case 2: set `BATCH_SIZE = 4`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed in Case 2?
- a) Nothing.
- b) Each epoch has 2 batches now: 4 records and a shorter batch of 2. There are 4 updates after 2 epochs, and each record is still used twice.
- c) Each record is used four times.
- d) Each epoch has 4 updates.

<details><summary>Answer</summary>

b) 6 / 4 rounded up is 2 updates per epoch. A larger batch size means fewer updates per epoch. The number of times each record is used depends only on the number of epochs.
</details>

Then put the old value back.

## 6. Explain it in your own words
What is the difference between a batch, an update and an epoch? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A batch is the group of records used together, an update is the one change of the parameters that follows each batch, and an epoch is one complete pass in which every training record is used once.

- [ ] I said that a batch is a group of records.
- [ ] I said that one update follows each batch.
- [ ] I said that an epoch uses every record once.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
