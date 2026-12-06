# Re-score the saved checkpoints on the revised validation set

Training saved 20 checkpoints: 4 learning rates x 5 update counts. You score the six revised validation panels with one saved checkpoint (w = 1.98, b = -6.79), add up their losses, and choose the checkpoint with the lowest validation loss sum from the table of all 20. Validation only scores: it never changes w and b.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Checkpoint**: a saved state of the model, here the values of w and b after a number of updates.
- **Validation loss sum S**: the losses of all validation panels added up. Lower is better.
- **Loss of one panel**: -ln(1 - p) for label 0, and -ln(p) for label 1.
- **Frozen**: the values of w and b do not change while the panels are scored.

## 1. Predict (before you write code)
P201 and P202 (accepted) and P204 and P205 (damaged) all have f = 3. The saved checkpoint has w = 1.98 and b = -6.79. Which probabilities does it give these four panels?

- `"different"`: Four different values, because the readings are different.
- `"same"`: One value for all four.
- `"by_label"`: A low value for the accepted panels and a high value for the damaged ones.

Write your answer into `starter.py`, for example `MY_PREDICTION = "different"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/46_rescore_saved_checkpoints
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Score the validation panels with a frozen checkpoint
Write `rescore(w, b, panels)`.
- Inputs: the saved weight `w`, the saved bias `b`, and the list of panel dicts.
- Return the list of probabilities, one per panel, in order. For each panel: f = `feature(readings)`, z = w * f + b, p = `probability(z)`. Do not round.
- Do not change w or b. Use the parameters, not SAVED_W and SAVED_B.
- Expected with w = 1.98, b = -6.79: P203 (f = 2) about `0.0557`, the four panels with f = 3 about `0.2994`, P206 (f = 4) about `0.7558`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Re-score the saved checkpoints"). Write only Step 1.

Context: A one-feature model scores panels: f = mean of the readings, z = w * f + b, p = 1 / (1 + exp(-z)). Training saved 20 checkpoints. Each one is now scored on six validation panels P201 to P206 (label 0 = accepted, 1 = damaged). Scoring never changes w and b. The given functions are feature(readings) and probability(z). Step 1 scores the six validation panels with one saved checkpoint.

The file already has these lines (outside Step 1):
```python
import math

def feature(readings):
    """Return the mean of the readings, as a float."""

def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def rescore(w, b, panels):
    """Return the list of probabilities p of the panels, in order, for the frozen model (w, b)."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `rescore(w, b, panels)`.
- Inputs: the saved weight `w`, the saved bias `b`, and the list of panel dicts.
- Return the list of probabilities, one per panel, in order. For each panel: f = `feature(readings)`, z = w * f + b, p = `probability(z)`. Do not round.
- Do not change w or b. Use the parameters, not SAVED_W and SAVED_B.
- Expected with w = 1.98, b = -6.79: P203 (f = 2) about `0.0557`, the four panels with f = 3 about `0.2994`, P206 (f = 4) about `0.7558`.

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

One line is enough: a list comprehension over the panels.
</details>

<details><summary>Hint 2</summary>

The label is not used to score. It is used only in the loss of Step 2.
</details>

### Step 2. The validation loss sum S
Write `validation_loss_sum(probs, labels)`.
- Inputs: the list of probabilities from Step 1 and the list of labels, in the same order.
- The loss of one panel is `-ln(1 - p)` for label 0 and `-ln(p)` for label 1. Use `math.log`.
- Return the SUM S of all losses, not the mean. The table of the 20 checkpoints compares sums.
- Expected for the six panels with w = 1.98, b = -6.79: S = `3.460724` (rounded to 6 decimals).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Re-score the saved checkpoints"). Write only Step 2.

Context: A one-feature model scores panels: f = mean of the readings, z = w * f + b, p = 1 / (1 + exp(-z)). Training saved 20 checkpoints. Each one is now scored on six validation panels P201 to P206 (label 0 = accepted, 1 = damaged). Scoring never changes w and b. The given functions are feature(readings) and probability(z). Step 2 adds up the losses of the validation panels.

The file already has these lines (outside Step 2):
```python
import math

def feature(readings):
    """Return the mean of the readings, as a float."""

def probability(z):
    """Return the probability p = 1 / (1 + exp(-z)), not rounded."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def validation_loss_sum(probs, labels):
    """Return S, the SUM of the panel losses: -ln(1 - p) for label 0, -ln(p) for label 1."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `validation_loss_sum(probs, labels)`.
- Inputs: the list of probabilities from Step 1 and the list of labels, in the same order.
- The loss of one panel is `-ln(1 - p)` for label 0 and `-ln(p)` for label 1. Use `math.log`.
- Return the SUM S of all losses, not the mean. The table of the 20 checkpoints compares sums.
- Expected for the six panels with w = 1.98, b = -6.79: S = `3.460724` (rounded to 6 decimals).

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

`math.log` is the natural logarithm ln.
</details>

<details><summary>Hint 2</summary>

zip(probs, labels) gives the pairs (p, y). Add the loss of each pair to a total.
</details>

### Step 3. Choose the checkpoint with the lowest S
Write `best_checkpoint(table)`.
- Input: a dict (learning rate, updates) -> S, like LOSS_TABLE.
- Return the key with the lowest S. Lower is better.
- Declared tie rule: when two keys have the same S, return the one with fewer updates (the second number of the key).
- Expected for LOSS_TABLE: `(1.0, 100)`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Re-score the saved checkpoints"). Write only Step 3.

Context: A one-feature model scores panels: f = mean of the readings, z = w * f + b, p = 1 / (1 + exp(-z)). Training saved 20 checkpoints. Each one is now scored on six validation panels P201 to P206 (label 0 = accepted, 1 = damaged). Scoring never changes w and b. The given functions are feature(readings) and probability(z). Step 3 chooses one checkpoint from the table of validation loss sums.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def best_checkpoint(table):
    """Return the key (rate, updates) with the lowest S. On a tie, the key with fewer updates."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `best_checkpoint(table)`.
- Input: a dict (learning rate, updates) -> S, like LOSS_TABLE.
- Return the key with the lowest S. Lower is better.
- Declared tie rule: when two keys have the same S, return the one with fewer updates (the second number of the key).
- Expected for LOSS_TABLE: `(1.0, 100)`.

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

`min(table, key=...)` returns the key with the smallest value of the key function.
</details>

<details><summary>Hint 2</summary>

Use a key function that returns the pair (S, updates): Python compares S first, then updates.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Re-score the saved checkpoints
Saved checkpoint: w = 1.98, b = -6.79 (frozen)

Part 1. Score each validation panel. w and b do not change.
panel     f       z       p  label
P201   3.0   -0.85  0.2994  0
P202   3.0   -0.85  0.2994  0
P203   2.0   -2.83  0.0557  0
P204   3.0   -0.85  0.2994  1
P205   3.0   -0.85  0.2994  1
P206   4.0    1.13  0.7558  1
S = 3.460724   mean = S / 6 = 0.576787

Part 2. Validation loss sum S of all 20 checkpoints (lower is better)
rate        10     100     300    1000    5000
0.10    3.902   3.767   3.587   3.587   3.587 
0.50    3.871   3.494   3.599   4.816   5.969 
1.00    4.235   3.461*  3.968   5.294   5.969 
2.00    5.153   3.980   5.192   5.969   5.969 
Lowest S (*): learning rate 1.00, update 100, S = 3.461
Your S for w = 1.98, b = -6.79: 3.461

Your prediction for the four f = 3 panels: (not written)
Result: their p values are [0.2994]
```
Read Part 1: P203 has p = 0.0557, the four f = 3 panels have p = 0.2994, P206 has p = 0.7558, and S = 3.460724. Part 2 marks the lowest sum: learning rate 1.00, update 100, S = 3.461. This is the same checkpoint that you scored.

Your prediction and the result: All four panels get p = 0.2994. The model receives only f = 3, so z = 1.98 x 3 - 6.79 = -0.85 for each of them. The checkpoint does not see the labels when it scores.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that computes the loss of one panel. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The loss uses the label: -ln(p) for a damaged panel and -ln(1 - p) for an accepted panel. This is the only place in the card where the label is used.
   </details>

2. Does scoring the validation panels change w and b?
   - a) Yes. Each validation panel gives one gradient update.
   - b) No. Validation only scores the frozen checkpoint. Training changed w and b before.
   - c) Yes, but only for the best checkpoint.
   - d) No, because the learning rate is 0 on validation panels.

   <details><summary>Answer</summary>

   b) Your functions read w and b and never assign new values to them. A validation set that changes the model would become a second training set.
   </details>

3. Checkpoint (1.00, 100) has the lowest S. Does this show that a cutoff exists that gives recall 100% and FP <= 1?
   - a) Yes. The lowest loss is always good enough.
   - b) No. The lowest S chooses a candidate. The release gate is a separate check.
   - c) Yes, when S is below 4.
   - d) No, because S must be 0.

   <details><summary>Answer</summary>

   b) S ranks the checkpoints against each other. The gate asks a different question: do the actions at one cutoff meet the targets? The next card checks it.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Compare its S with the table entry of the same checkpoint. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The probabilities of the panels.
   - b) It returns the mean loss 0.577, but the table of the 20 checkpoints holds sums. Mean and sum cannot be compared.
   - c) The best checkpoint is chosen with the highest loss.
   - d) The labels are swapped.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 67: `return total / len(probs)`. b) The docstring and the table use the SUM S = 3.461. The code divides by the number of panels and prints 0.577. Compared with the sums in the table, this checkpoint would look far better than it is. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Score a different pair (w, b) by hand: in the given numbers, set `SAVED_B = -7.50`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed in Part 1?
- a) Only the p of the damaged panels.
- b) All p are lower. The four f = 3 panels still share one p (0.1736), and S rises to about 4.42.
- c) The four f = 3 panels now get different p values.
- d) Nothing, because b is not used in the score.

<details><summary>Answer</summary>

b) A lower bias lowers every score by the same amount. The four panels with f = 3 still get one shared p, because no choice of w and b can separate equal inputs. The table in Part 2 does not change: it holds the 20 saved checkpoints, and this pair is not one of them.
</details>

Then put the old value back.

## 6. Explain it in your own words
What does the validation loss sum S decide, and what does it not decide? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

S ranks the saved checkpoints on the validation panels and chooses the one with the lowest loss, but it does not change w and b and it does not show that any cutoff meets the release targets.

- [ ] I said that S compares the saved checkpoints and the lowest S is chosen.
- [ ] I said that validation does not change w and b.
- [ ] I said that the gate (recall and FP at a cutoff) is a separate check.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
