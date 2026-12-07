# Count epochs, updates and checkpoints: ceil(N / B) updates in one epoch

You write three small counting functions for a training run with N = 24 records and batch size B = 6. They give the batches of one epoch, the number of updates in one epoch, and where a checkpoint saved after update 10 stands: how many epochs are complete and how far the next epoch is.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Batch**: the records used together for one update. B is the batch size.
- **Update**: one change of the weights and the bias. Here every batch gives one update.
- **Epoch**: one full pass through the training set. Every training record is used once.
- **ceil**: round up to the next whole number. ceil(2.5) = 3.
- **Checkpoint**: a saved training state after a chosen update.

## 1. Predict (before you write code)
A small training set has N = 5 records. The batch size is B = 2, and every batch gives one update. How many updates are in one epoch?

- `"2"`
- `"2.5"`
- `"3"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "2"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/43_epochs_updates_checkpoints
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The batches of one epoch
Write `batch_sizes(n, batch)`.
- Inputs: `n`, the number of training records, and `batch`, the batch size.
- Return a list with the size of each batch of one epoch, in order.
- All batches have `batch` records, except the last one: it has the records that are left. Keep this smaller last batch.
- Expected: `batch_sizes(24, 6)` gives `[6, 6, 6, 6]`. `batch_sizes(5, 2)` gives `[2, 2, 1]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Epochs, updates and checkpoints"). Write only Step 1.

Context: A training run has N training records. It uses them in batches of B records. Every batch gives one update of the weights. One epoch is one full pass through all N records. The last batch of an epoch can be smaller than B, and it is kept. Step 1 lists the batch sizes of one epoch.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def batch_sizes(n, batch):
    """Return the list of batch sizes of one epoch. The last batch can be smaller; keep it."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `batch_sizes(n, batch)`.
- Inputs: `n`, the number of training records, and `batch`, the batch size.
- Return a list with the size of each batch of one epoch, in order.
- All batches have `batch` records, except the last one: it has the records that are left. Keep this smaller last batch.
- Expected: `batch_sizes(24, 6)` gives `[6, 6, 6, 6]`. `batch_sizes(5, 2)` gives `[2, 2, 1]`.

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

The sizes must add up to n, because every record is used once in an epoch.
</details>

<details><summary>Hint 2</summary>

Take `min(batch, records left)` again and again until no records are left.
</details>

### Step 2. Updates in one epoch: ceil(N / B)
Write `updates_per_epoch(n, batch)`.
- Every batch gives one update, so the number of updates in one epoch is the number of batches.
- Return `ceil(n / batch)` as an int. ceil means: round up to the next whole number.
- Expected: `updates_per_epoch(24, 6)` gives `4`. `updates_per_epoch(5, 2)` gives `3`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Epochs, updates and checkpoints"). Write only Step 2.

Context: A training run has N training records. It uses them in batches of B records. Every batch gives one update of the weights. One epoch is one full pass through all N records. The last batch of an epoch can be smaller than B, and it is kept. Step 2 counts the updates in one epoch.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def updates_per_epoch(n, batch):
    """Return the number of updates in one epoch: ceil(n / batch), as an int."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `updates_per_epoch(n, batch)`.
- Every batch gives one update, so the number of updates in one epoch is the number of batches.
- Return `ceil(n / batch)` as an int. ceil means: round up to the next whole number.
- Expected: `updates_per_epoch(24, 6)` gives `4`. `updates_per_epoch(5, 2)` gives `3`.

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

`//` rounds down. Here you need to round up: the last, smaller batch also gives one update.
</details>

<details><summary>Hint 2</summary>

`math.ceil` rounds a division up (add `import math`). Without math: think of what you must add to n so that the whole-number division `//` rounds up.
</details>

### Step 3. Where the checkpoint stands
Write `position(update, per_epoch)`.
- Inputs: `update`, the number of updates that are done, and `per_epoch`, the updates in one epoch.
- Return a tuple of two ints: (the number of complete epochs, the number of batches already done in the next epoch).
- Expected: `position(10, 4)` gives `(2, 2)`: 2 complete epochs + 2 of 4 batches of epoch 3. `position(8, 4)` gives `(2, 0)`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Epochs, updates and checkpoints"). Write only Step 3.

Context: A training run has N training records. It uses them in batches of B records. Every batch gives one update of the weights. One epoch is one full pass through all N records. The last batch of an epoch can be smaller than B, and it is kept. Step 3 says where a checkpoint saved after a given update stands.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def position(update, per_epoch):
    """Return (complete epochs, batches done in the next epoch) after `update` updates."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `position(update, per_epoch)`.
- Inputs: `update`, the number of updates that are done, and `per_epoch`, the updates in one epoch.
- Return a tuple of two ints: (the number of complete epochs, the number of batches already done in the next epoch).
- Expected: `position(10, 4)` gives `(2, 2)`: 2 complete epochs + 2 of 4 batches of epoch 3. `position(8, 4)` gives `(2, 0)`.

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

Complete epochs: whole-number division `//`. Batches of the next epoch: the remainder `%`.
</details>

<details><summary>Hint 2</summary>

After update 8 with 4 updates per epoch, epochs 1 and 2 are complete and epoch 3 has not started.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Epochs, updates and checkpoints
N = 24 training records, batch size B = 6, planned epochs = 3

Part 1. The batches of one epoch
  batch 1: records 1-6 (6 records)
  batch 2: records 7-12 (6 records)
  batch 3: records 13-18 (6 records)
  batch 4: records 19-24 (6 records)
  updates in one epoch = 4
  small example N = 5, B = 2: batch sizes [2, 2, 1], updates in one epoch = 3

Part 2. The updates of each epoch (* = a checkpoint is saved after this update)
  epoch 1: updates 1 2 3 4
  epoch 2: updates 5 6 7 8
  epoch 3: updates 9 10* 11 12

Part 3. The checkpoint after update 10
  2 complete epochs + 2 of 4 batches of epoch 3
  To predict only: keep the weights and the bias.
  To resume training exactly: also keep the optimizer state, the counters,
  and the data order and random state.

Your prediction for N = 5, B = 2: (not written)
Result: 3 updates in one epoch (batch sizes [2, 2, 1])
```
Read Part 3. The checkpoint after update 10 stands at 2 complete epochs + 2 of 4 batches of epoch 3. Epoch 3 is half done. Updates 11 and 12 have not run yet.

Your prediction and the result: One epoch has 3 updates. The batch sizes are 2, 2 and 1. The last batch has only one record, but it still gives one update. So the count is 5 / 2 = 2.5, rounded up to 3.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that rounds the number of updates up. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. This line makes the last, smaller batch count as one update. Without it, 5 records with B = 2 would give 2 updates, and record 5 would never be used for an update.
   </details>

2. Epoch 3 is complete. Does this show that the training worked?
   - a) Yes. A complete epoch means the model has learned the records.
   - b) No. An epoch only counts a full pass. Check the training loss and the validation results.
   - c) Yes, when the batch size is small.
   - d) No, because an epoch must have more updates.

   <details><summary>Answer</summary>

   b) An epoch counts how often every record was used. It says nothing about the quality of the model. The training loss and the validation results show that.
   </details>

3. The run stops after update 10. You want to continue later exactly where it stopped. What must the checkpoint keep?
   - a) Only the weights and the bias.
   - b) The weights and the bias, the optimizer state, the counters (update 10, epoch 3, batch 2), and the data order and random state.
   - c) The validation loss of update 10.
   - d) A new copy of the training records.

   <details><summary>Answer</summary>

   b) The weights and the bias are enough to predict. To resume exactly, the run must also know its counters and the order of the next batches. Without them, epoch 3 would start again or use other records.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. For N = 24 and B = 6 it prints the same tables as your program. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Nothing, because 24 / 6 is a whole number.
   - b) When N / B is not a whole number, the last, smaller batch gets no update: N = 5, B = 2 gives 2 updates instead of 3.
   - c) The checkpoint is saved after the wrong update.
   - d) Every epoch gets one update too many.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 38: `return n // batch`. b) `//` rounds down. For N = 24 and B = 6 this gives the right answer, because 24 / 6 = 4 exactly. For N = 5 and B = 2 it gives 2, but the batches are 2, 2 and 1, so there are 3 updates. The check of Step 2 finds it, and the small example line of the output shows it.
</details>

## 5. Change one thing and compare
Change the batch size from 6 to 4: in the given numbers, set `B = 4`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. Where does the checkpoint after update 10 stand now?
- a) At the same place: 2 complete epochs + 2 of 4 batches.
- b) 1 complete epoch + 4 of 6 batches of epoch 2.
- c) 2 complete epochs + 4 of 6 batches of epoch 3.
- d) The program stops, because 24 / 4 is not allowed.

<details><summary>Answer</summary>

b) With B = 4 there are 24 / 4 = 6 updates in one epoch. Update 10 = 6 updates of epoch 1 + 4 updates of epoch 2. The same update number means a different place in the training when the batch size changes.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why are the number of epochs and the number of updates two different counts? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

An epoch counts full passes through the training records, but an update counts weight changes, one per batch, so one epoch has ceil(N / B) updates and this number depends on the batch size.

- [ ] I said that an epoch is one full pass through all training records.
- [ ] I said that an update is one weight change, one per batch.
- [ ] I said that the number of updates in one epoch is ceil(N / B), so it depends on the batch size.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
