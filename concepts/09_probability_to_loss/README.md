# Turn a probability into a loss: q is the probability of the recorded label, loss = -ln(q)

The loss says how wrong the model was for one record. You write it in two operations. First q: the probability that the model gave to the label that the inspector recorded. Then loss = -ln(q). A confident wrong prediction gets a large loss.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Binary**: two labels. Accepted y = 0, damaged y = 1.
- **Probability (p)**: the model's probability that the panel is damaged (y = 1).
- **q**: the probability that the model gave to the recorded label. y = 1: q = p. y = 0: q = 1 - p.
- **ln**: the natural logarithm, the inverse of exp: ln(exp(a)) = a. In Python: math.log.
- **Loss**: -ln(q). A penalty: 0 when q = 1, larger when q is smaller. It is not a probability and not an amount of physical damage.

## 1. Predict (before you write code)
The inspector accepted a panel (y = 0). The model gives p = 0.90 for damaged. Is the loss small?

- `"yes"`: Yes, because 0.90 is a high probability.
- `"no"`: No, the loss is large.

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/09_probability_to_loss
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Loss: -ln(q)
Write `loss(q)`.
- Input: `q`, a probability with 0 < q <= 1.
- Return `-ln(q)`, as a float. Use `math.log` (the natural logarithm). Do not round.
- Expected: q = 0.10 gives `2.3026`, q = 0.50 gives `0.6931`, q = 1 gives `0` (here rounded to 4 decimals).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probability to loss"). Write only Step 1.

Context: A panel-inspection model gives p, the probability that a panel is damaged (label y = 1). The inspector records the label y: 0 = accepted, 1 = damaged. q is the probability that the model gave to the recorded label, and the loss of one record is -ln(q). The file already imports math. Step 1 turns q into the loss.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def loss(q):
    """Return the loss -ln(q), not rounded."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `loss(q)`.
- Input: `q`, a probability with 0 < q <= 1.
- Return `-ln(q)`, as a float. Use `math.log` (the natural logarithm). Do not round.
- Expected: q = 0.10 gives `2.3026`, q = 0.50 gives `0.6931`, q = 1 gives `0` (here rounded to 4 decimals).

Rules:
- Use only the Python standard library. The file already imports math.
- Put one short comment on each line that explains the line.
- Write only this function. Do not repeat lines that the file already has.
- Do not write code for other steps. Do not change other parts of the file or checks.py.
- Do not open or copy files from the solutions folder.
After the code, ask me one short question that checks that I understand it.
````
</details>

<details><summary>Hint 1</summary>

`math.log(x)` is the natural logarithm ln. `math.log10` is a different function.
</details>

<details><summary>Hint 2</summary>

ln(q) is negative for q below 1. The minus sign makes the loss positive.
</details>

### Step 2. q: the probability of the recorded label
Write `q_for_label(p, y)`.
- Inputs: `p`, the probability of damaged (y = 1), and `y`, the recorded label (0 or 1).
- Return `p` when y = 1. Return `1 - p` when y = 0.
- Expected: `q_for_label(0.90, 0)` returns `0.1` (about: 1 - 0.90). `q_for_label(0.90, 1)` returns `0.9`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probability to loss"). Write only Step 2.

Context: A panel-inspection model gives p, the probability that a panel is damaged (label y = 1). The inspector records the label y: 0 = accepted, 1 = damaged. q is the probability that the model gave to the recorded label, and the loss of one record is -ln(q). The file already imports math. Step 2 uses the recorded label to choose q.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def q_for_label(p, y):
    """Return the probability of the recorded label: p when y = 1, 1 - p when y = 0."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `q_for_label(p, y)`.
- Inputs: `p`, the probability of damaged (y = 1), and `y`, the recorded label (0 or 1).
- Return `p` when y = 1. Return `1 - p` when y = 0.
- Expected: `q_for_label(0.90, 0)` returns `0.1` (about: 1 - 0.90). `q_for_label(0.90, 1)` returns `0.9`.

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

The label says which side of the probability bar counts: damaged (p) or accepted (1 - p).
</details>

<details><summary>Hint 2</summary>

One `if` on y is enough. Do not compare p with 0.5: the label decides, not the larger side.
</details>

### Step 3. The loss of each record
Write `loss_rows(cases)`.
- `cases`: a list of `(p, y)` pairs.
- Return a list of dicts with the keys `"p"`, `"y"`, `"q"`, `"loss"`, one per pair, in the same order. Use `q_for_label` (Step 2) and `loss` (Step 1). Do not round.
- Expected for `(0.90, 0)`: `{"p": 0.9, "y": 0, "q": 0.1, "loss": 2.3026...}`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probability to loss"). Write only Step 3.

Context: A panel-inspection model gives p, the probability that a panel is damaged (label y = 1). The inspector records the label y: 0 = accepted, 1 = damaged. q is the probability that the model gave to the recorded label, and the loss of one record is -ln(q). The file already imports math. Step 3 computes the loss of several records.

The file already has these lines (outside Step 3):
```python
def loss(q): ...            # Step 1: returns -ln(q)
def q_for_label(p, y): ...  # Step 2: returns p or 1 - p
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def loss_rows(cases):
    """Return one dict {"p", "y", "q", "loss"} per (p, y) pair, in the same order."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `loss_rows(cases)`.
- `cases`: a list of `(p, y)` pairs.
- Return a list of dicts with the keys `"p"`, `"y"`, `"q"`, `"loss"`, one per pair, in the same order. Use `q_for_label` (Step 2) and `loss` (Step 1). Do not round.
- Expected for `(0.90, 0)`: `{"p": 0.9, "y": 0, "q": 0.1, "loss": 2.3026...}`.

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

For each pair: first q, then the loss of q.
</details>

<details><summary>Hint 2</summary>

Unpack each pair in the loop: `for p, y in cases:`.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Probability to loss

Part 1. loss = -ln(q)
q = 0.10  ->  loss = 2.303
q = 0.50  ->  loss = 0.693
q = 1.00  ->  loss = 0.000

Part 2. Records: the recorded label chooses q
   p  y     q   loss
0.90  0  0.10  2.303
0.50  0  0.50  0.693
0.10  0  0.90  0.105
0.90  1  0.90  0.105

Your prediction: (not written)
Result for p = 0.90, y = 0: q = 0.10, loss = 2.303
```
Read Part 1 and Part 2 of the output. Part 1: the loss is 0 for q = 1 and grows when q gets smaller. Part 2: the same p = 0.90 gives the loss 2.303 for an accepted panel and 0.105 for a damaged panel. The label decides which q counts.

Your prediction and the result: No. The recorded label is accepted, so q = 1 - 0.90 = 0.10, and the loss is -ln(0.10) = 2.303. The model was confident and wrong. A confident wrong prediction gets a large penalty.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that uses the label to choose q. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. The label is used here, after the prediction: it chooses which probability is judged. The model's p does not change.
   </details>

2. Your loss function gets q = 1. What does it return, and what does it mean?
   - a) 1: the model was fully right.
   - b) 0: the model gave the whole probability to the recorded label, so there is no penalty.
   - c) A very large number.
   - d) It stops with an error.

   <details><summary>Answer</summary>

   b) ln(1) = 0, so the loss is 0. Any q below 1 gives a positive loss.
   </details>

3. The loss of the record (p = 0.90, y = 0) is 2.303. What is 2.303?
   - a) A probability.
   - b) The amount of damage on the panel.
   - c) A penalty: it is large because the model gave only 0.10 to the recorded label.
   - d) The number of defects.

   <details><summary>Answer</summary>

   c) The loss is a penalty for the model. It is not a probability (it can be above 1) and it says nothing about the size of a defect.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The loss is negative.
   - b) q is the probability of the other label. The confident wrong prediction (p = 0.90, y = 0) gets the small loss 0.105 instead of 2.303.
   - c) The loss of q = 1 is not 0.
   - d) Nothing, because the sum of both probabilities is 1.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 35: `return 1 - p if y == 1 else p`. b) For y = 0 the recorded label is accepted, so q = 1 - p. This version swaps the two cases. A model that is confident and wrong now looks good. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Make the model more confident and still wrong: in the given numbers, change the first case to `(0.99, 0)`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs of Part 2. What happened to the loss of the first case?
- a) It fell, because p is higher.
- b) It doubled from 2.303 to 4.605: q fell from 0.10 to 0.01.
- c) It stayed the same.
- d) It became 0.99.

<details><summary>Answer</summary>

b) q = 1 - 0.99 = 0.01 and -ln(0.01) = 4.605. When q goes towards 0, the loss grows without limit. The more confident the wrong prediction, the larger the penalty.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does a confident wrong prediction get a large loss? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

A confident wrong prediction gives only a small probability q to the recorded label, and -ln(q) grows fast when q gets small: q = 0.10 gives 2.303 and q = 0.01 gives 4.605.

- [ ] I said that q is the probability of the recorded label.
- [ ] I said that q is small when the prediction is confident and wrong.
- [ ] I said that -ln(q) grows when q gets small, with a number.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
