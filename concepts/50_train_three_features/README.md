# Teach the model the variation it lacked: train z = w_f f + w_h h + w_d d + b on 12 records

The three original training records all have h = 2 and d = -2, so they cannot show how h and d relate to damage. Nine added training records have varied h and d. You write the score for any number of features, the mean gradients of one full batch, and the training loop: zero start, learning rate 0.05, 4000 updates. The result is z = 1.724 f + 1.929 h + 0.802 d - 7.805.

Time: 8 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Features x = (f, h, d)**: mean, contrast |s1 - s2| and direction s1 - s2 of the two readings.
- **Score z = w_f f + w_h h + w_d d + b**: one weight per feature, and one bias.
- **Score gradient g**: p - y for one record (sigmoid with binary cross-entropy).
- **Mean gradient**: G_j = mean of g x_j over the batch for weight j, and G_b = mean of g for the bias.
- **Full batch**: all 12 training records in every update. Validation records are never used for updates.

## 1. Predict (before you write code)
The three original training records P101 (1, 3), P102 (2, 4) and P103 (3, 5) all have h = 2 and d = -2. Can training on these three records alone teach the model how h and d relate to damage?

- `"yes"`: Yes
- `"no"`: No

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/50_train_three_features
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. The score for any number of features
Write `score(x, weights, bias)`.
- Inputs: `x`, a tuple of feature values, `weights`, a list with one weight per feature, and `bias`.
- Return `z = weights[0] * x[0] + weights[1] * x[1] + ... + bias`. The bias is added once.
- It must work for any number of features (1, 3, 4, ...).
- Expected: x = (3.0, 2, -2), weights [1.724, 1.929, 0.802], bias -7.805 gives about `-0.379`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Train with three features"). Write only Step 1.

Context: A logistic model with three features per training record: x = (f, h, d). The score is z = sum of weights[j] * x[j] plus bias, and p = 1 / (1 + exp(-z)). Training uses all 12 training records in every update (full batch), mean binary cross-entropy, zero starting values, learning rate 0.05 and 4000 updates. The given function probability(z) returns p. Step 1 computes the score of one record from its features.

The file already has these lines (outside Step 1):
```python
import math

def probability(z):
    """Return p = 1 / (1 + exp(-z))."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def score(x, weights, bias):
    """Return z = weights[0] * x[0] + weights[1] * x[1] + ... + bias, for any number of features."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `score(x, weights, bias)`.
- Inputs: `x`, a tuple of feature values, `weights`, a list with one weight per feature, and `bias`.
- Return `z = weights[0] * x[0] + weights[1] * x[1] + ... + bias`. The bias is added once.
- It must work for any number of features (1, 3, 4, ...).
- Expected: x = (3.0, 2, -2), weights [1.724, 1.929, 0.802], bias -7.805 gives about `-0.379`.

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

Pair each weight with the feature value in the same position (`zip()` does this) and multiply each pair.
</details>

<details><summary>Hint 2</summary>

Add the products with `sum(...)`, then add the bias once.
</details>

### Step 2. Mean gradients of one full batch
Write `mean_gradients(X, Y, weights, bias)`.
- Inputs: `X`, the list of feature tuples, `Y`, the list of labels (0 or 1), and the current weights and bias.
- For each record: `p = probability(score(x, weights, bias))` and the score gradient `g = p - y`.
- Return the pair `(G, G_b)`: `G` is a list with `G[j] = mean of g * x[j]` over all records, and `G_b = mean of g`. Use the same weights and bias for every record: do not update inside the loop.
- Expected at zero weights and bias with the 12 training records: G about `[-0.2292, -0.5417, 0.125]`, G_b `0.0`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Train with three features"). Write only Step 2.

Context: A logistic model with three features per training record: x = (f, h, d). The score is z = sum of weights[j] * x[j] plus bias, and p = 1 / (1 + exp(-z)). Training uses all 12 training records in every update (full batch), mean binary cross-entropy, zero starting values, learning rate 0.05 and 4000 updates. The given function probability(z) returns p. Step 2 averages the gradient contributions of all records. It may use score from Step 1, which is already in the file.

The file already has these lines (outside Step 2):
```python
import math

def probability(z):
    """Return p = 1 / (1 + exp(-z))."""

def score(x, weights, bias):
    """Return z = weights[0] * x[0] + weights[1] * x[1] + ... + bias, for any number of features."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def mean_gradients(X, Y, weights, bias):
    """Return (G, G_b): G[j] = mean of (p - y) * x[j], and G_b = mean of (p - y), over all records."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `mean_gradients(X, Y, weights, bias)`.
- Inputs: `X`, the list of feature tuples, `Y`, the list of labels (0 or 1), and the current weights and bias.
- For each record: `p = probability(score(x, weights, bias))` and the score gradient `g = p - y`.
- Return the pair `(G, G_b)`: `G` is a list with `G[j] = mean of g * x[j]` over all records, and `G_b = mean of g`. Use the same weights and bias for every record: do not update inside the loop.
- Expected at zero weights and bias with the 12 training records: G about `[-0.2292, -0.5417, 0.125]`, G_b `0.0`.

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

Weight path: g times the feature. Bias path: g times 1.
</details>

<details><summary>Hint 2</summary>

Add up g * x[j] and g for all records, then divide each total by len(X).
</details>

### Step 3. The training loop
Write `train(X, Y, learning_rate, updates)`.
- Start with all weights 0.0 (one per feature, `len(X[0])`) and bias 0.0.
- Repeat `updates` times: `G, G_b = mean_gradients(X, Y, weights, bias)`, then `weights[j] = weights[j] - learning_rate * G[j]` and `bias = bias - learning_rate * G_b`.
- Return the pair `(weights, bias)`.
- Expected with the 12 training records, rate 0.05 and 4000 updates: weights about `[1.724, 1.929, 0.802]` and bias about `-7.805`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Train with three features"). Write only Step 3.

Context: A logistic model with three features per training record: x = (f, h, d). The score is z = sum of weights[j] * x[j] plus bias, and p = 1 / (1 + exp(-z)). Training uses all 12 training records in every update (full batch), mean binary cross-entropy, zero starting values, learning rate 0.05 and 4000 updates. The given function probability(z) returns p. Step 3 is the full-batch training loop. It uses mean_gradients from Step 2, which is already in the file.

The file already has these lines (outside Step 3):
```python
def mean_gradients(X, Y, weights, bias):
    """Return (G, G_b): G[j] = mean of (p - y) * x[j], and G_b = mean of (p - y), over all records."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def train(X, Y, learning_rate, updates):
    """Start from zero weights and zero bias. Do `updates` full-batch updates. Return (weights, bias)."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `train(X, Y, learning_rate, updates)`.
- Start with all weights 0.0 (one per feature, `len(X[0])`) and bias 0.0.
- Repeat `updates` times: `G, G_b = mean_gradients(X, Y, weights, bias)`, then `weights[j] = weights[j] - learning_rate * G[j]` and `bias = bias - learning_rate * G_b`.
- Return the pair `(weights, bias)`.
- Expected with the 12 training records, rate 0.05 and 4000 updates: weights about `[1.724, 1.929, 0.802]` and bias about `-7.805`.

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

Compute G and G_b once per update, from the old weights. Then change all weights and the bias.
</details>

<details><summary>Hint 2</summary>

new = old - learning_rate x gradient: subtract, because the gradient points to a higher loss.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Train with three features
Part 1. Training records (validation records P201-P206 are not used)
id     readings    f    h     d  y
P101   (1, 3)    2.0    2    -2  0
P102   (2, 4)    3.0    2    -2  0
P103   (3, 5)    4.0    2    -2  1
T404   (2, 2)    2.0    0     0  0
T405   (3, 3)    3.0    0     0  0
T406   (4, 4)    4.0    0     0  0
T407   (1, 5)    3.0    4    -4  1
T408   (0, 6)    3.0    6    -6  1
T409   (4, 2)    3.0    2     2  1
T410   (5, 1)    3.0    4     4  1
T411   (2, 1)    1.5    1     1  0
T412   (5, 5)    5.0    0     0  1

Part 2. Train on all 12 records: rate 0.05, 4000 updates, zero start
  mean loss at the start: 0.6931
  mean loss at the end:   0.1626
  z = 1.724 f + 1.929 h + 0.802 d - 7.805

Part 3. The same training on the 3 original records only (all h = 2, d = -2)
  z = 5.304 f - 4.106 h + 4.106 d - 2.053
  w_h + w_d = 0.000: the two weights move together, as one extra bias 2 w_h - 2 w_d.

Your prediction (3 original records teach h and d?): (not written)
Result: no. With h and d constant, their weights only shift every score by the same amount.
```
Read Part 2: the mean loss falls from 0.6931 (ln 2, all p = 0.5) to 0.1626, and the learned model is z = 1.724 f + 1.929 h + 0.802 d - 7.805. Read Part 3: trained on the three original records only, the weights of h and d are -4.106 and +4.106: they move together and carry no information about h or d.

Your prediction and the result: No. Part 3 shows it: the weights of h and d move, but always with w_h = -w_d. With h = 2 and d = -2 for every record, 2 w_h - 2 w_d only shifts every score by the same amount, like an extra bias. The records show no change in h or d, so nothing can be learned about it.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that computes the score gradient g of one record. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. g = p - y is the gradient of the loss with respect to the score. The weight of each feature gets g x[j], and the bias gets g.
   </details>

2. Why does mean_gradients use the same weights and bias for every record of the batch?
   - a) Because the weights are 0.
   - b) Because a full-batch update first collects every record's contribution from the same old state, then averages, then changes the weights once.
   - c) Because the validation records need it.
   - d) Because Python cannot change a list inside a loop.

   <details><summary>Answer</summary>

   b) If the weights changed after each record, the later records would see a different model, and the update would depend on the order of the records.
   </details>

3. Does this run use the validation panels P201 to P206?
   - a) Yes, for the gradient.
   - b) No. They give no gradient updates. They are scored later with the frozen weights.
   - c) Yes, to choose the learning rate during the loop.
   - d) Only P201 and P205.

   <details><summary>Answer</summary>

   b) X and Y hold only the 12 training records. Validation must stay outside the training loop, or it stops being a fair check.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error and also reaches a low loss. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The sign of the gradient.
   - b) The gradients are sums, not means: G[j] and G_b are 12 times too large, so every step is 12 times larger than the learning rate 0.05 says.
   - c) The bias is never updated.
   - d) Only the first record is used.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 58: `G[j] += g * value  # accumulate`. b) The docstring asks for the mean. Without the division by n, the step size depends on the number of records: here the run behaves like learning rate 0.6. The weights are different from 1.724, 1.929, 0.802. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Train for a smaller budget: in the given numbers, set `UPDATES = 1000`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed in Part 2?
- a) Nothing: 1000 updates reach the same weights.
- b) The weights are smaller (about 0.667, 1.085, 0.393, bias -3.331) and the end loss is higher. The learned model depends on the training budget.
- c) The weights have the opposite signs.
- d) The training loss at the start changed.

<details><summary>Answer</summary>

b) Each update moves the weights a little. After 1000 updates the training is not finished, so the weights are different. A model is described by its features, its data AND its training settings: zero start, rate 0.05, 4000 full-batch updates.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can the three original training records not teach the model the effect of h and d? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

All three records have h = 2 and d = -2, so these features never change in the training data, and their weights can only shift every score by the same amount, like an extra bias; the nine added records with varied h and d are needed.

- [ ] I said that h and d are the same for all three original records.
- [ ] I said that constant features act only like an extra bias.
- [ ] I said that training records with varied h and d are needed.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
