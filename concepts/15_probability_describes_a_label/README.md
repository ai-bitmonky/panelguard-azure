# A probability describes a label: p for damaged, 1 - p for accepted

p = 1 / (1 + exp(-z)) is the estimated probability that the label is damaged (y = 1). The other label, accepted, has the probability 1 - p. You write both, rebuild the sigmoid table from z = -6 to z = 6, and read the side of 0.50 from the sign of z alone.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Probability of damaged (p)**: the estimated probability that the panel has the label y = 1.
- **Probability of accepted**: 1 - p, the estimated probability of the label y = 0. The two add up to 1.
- **Percent probability**: 100 * p. p = 0.68 is 68%.
- **Damage size**: how much of the surface is damaged. p does not describe it.
- **Review decision**: the action from p and a cutoff. It is a third, different quantity.

## 1. Predict (before you write code)
The model shows p = 0.68 for a panel (P103). What does 0.68 mean?

- `"A"`: 68% of the panel surface is damaged.
- `"B"`: The estimated probability that the panel has the label damaged.
- `"C"`: The panel is sent for review.
- `"D"`: The inspector is 68% sure.

Write your answer into `starter.py`, for example `MY_PREDICTION = "A"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/15_probability_describes_a_label
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. One probability for each label
Write `class_probabilities(z)`.
- Compute `p = probability(z)` with the given function.
- Return a dict with two keys: `"damaged"`: p, and `"accepted"`: 1 - p. Do not round.
- Expected for z = 0.75 (P103): damaged `0.6792`, accepted `0.3208` (here rounded to 4 decimals). For z = 0: both `0.5`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A probability describes a label"). Write only Step 1.

Context: A panel-inspection model gives the score z. The sigmoid p = 1 / (1 + exp(-z)) is the estimated probability that the panel's label is damaged (y = 1). 1 - p is the probability of the label accepted (y = 0). The file already has probability(z), the sigmoid. Step 1 gives the probability of each of the two labels.

The file already has these lines (outside Step 1):
```python
def probability(z): ...  # given: 1 / (1 + exp(-z))
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def class_probabilities(z):
    """Return {"damaged": p, "accepted": 1 - p}."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `class_probabilities(z)`.
- Compute `p = probability(z)` with the given function.
- Return a dict with two keys: `"damaged"`: p, and `"accepted"`: 1 - p. Do not round.
- Expected for z = 0.75 (P103): damaged `0.6792`, accepted `0.3208` (here rounded to 4 decimals). For z = 0: both `0.5`.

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

The sigmoid gives the probability of damaged (y = 1). The other label gets the rest.
</details>

<details><summary>Hint 2</summary>

The two values must add up to 1.
</details>

### Step 2. The sigmoid table
Write `table_rows(zs)`.
- `zs`: a list of scores.
- Return a list of dicts, one per score, in the same order, with the keys `"z"`, `"p"` (the probability of damaged) and `"percent"` (= 100 * p). Do not round: the program rounds when it prints.
- Expected for z = 1: p `0.7311`, percent `73.11` (here rounded).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A probability describes a label"). Write only Step 2.

Context: A panel-inspection model gives the score z. The sigmoid p = 1 / (1 + exp(-z)) is the estimated probability that the panel's label is damaged (y = 1). 1 - p is the probability of the label accepted (y = 0). The file already has probability(z), the sigmoid. Step 2 rebuilds the table that reads a score as a probability and a percent.

The file already has these lines (outside Step 2):
```python
def probability(z): ...  # given
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def table_rows(zs):
    """Return [{"z", "p", "percent"}] for each score, not rounded."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `table_rows(zs)`.
- `zs`: a list of scores.
- Return a list of dicts, one per score, in the same order, with the keys `"z"`, `"p"` (the probability of damaged) and `"percent"` (= 100 * p). Do not round: the program rounds when it prints.
- Expected for z = 1: p `0.7311`, percent `73.11` (here rounded).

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

One dict per score, with the three keys. percent is p multiplied by 100.
</details>

<details><summary>Hint 2</summary>

Keep the order of `zs`.
</details>

### Step 3. The side of 0.50 from the sign of z
Write `side_of_half(z)`.
- Return `"below 0.50"` when z < 0, `"at 0.50"` when z == 0, `"above 0.50"` when z > 0.
- Use only the sign of z. Do not compute exp: for a very large score like z = -800, `math.exp(800)` stops with an OverflowError.
- Expected: z = -3 gives `"below 0.50"` (p = 0.0474). z = 3 gives `"above 0.50"` (p = 0.9526).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A probability describes a label"). Write only Step 3.

Context: A panel-inspection model gives the score z. The sigmoid p = 1 / (1 + exp(-z)) is the estimated probability that the panel's label is damaged (y = 1). 1 - p is the probability of the label accepted (y = 0). The file already has probability(z), the sigmoid. Step 3 reads the curve without computing it: a larger z gives a larger p, and z = 0 gives 0.50.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def side_of_half(z):
    """Return "below 0.50", "at 0.50" or "above 0.50" from the sign of z only."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `side_of_half(z)`.
- Return `"below 0.50"` when z < 0, `"at 0.50"` when z == 0, `"above 0.50"` when z > 0.
- Use only the sign of z. Do not compute exp: for a very large score like z = -800, `math.exp(800)` stops with an OverflowError.
- Expected: z = -3 gives `"below 0.50"` (p = 0.0474). z = 3 gives `"above 0.50"` (p = 0.9526).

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

The sigmoid is 0.50 exactly at z = 0, and it rises with z.
</details>

<details><summary>Hint 2</summary>

Two comparisons are enough: `z < 0` and `z == 0`.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
A probability describes a label

Part 1. P103, z = 0.75
damaged  (y = 1): 0.6792
accepted (y = 0): 0.3208
sum: 1.0000

Part 2. The sigmoid table
   z       p   percent
  -6  0.0025     0.25%
  -3  0.0474     4.74%
  -1  0.2689    26.89%
   0  0.5000    50.00%
   1  0.7311    73.11%
   3  0.9526    95.26%
   6  0.9975    99.75%

Part 3. The side of 0.50 from the sign of z
z =  -800: p is below 0.50
z =    -3: p is below 0.50
z =     0: p is at 0.50
z =     3: p is above 0.50

Your prediction: (not written)
Result: B. damaged 0.68, accepted 0.32.
```
Read Parts 1 to 3 of the output. Part 1: P103 has 0.6792 for damaged and 0.3208 for accepted (the worksheet rounds to 0.68 and 0.32). Part 2 rebuilds the table: z = -6 gives 0.25%, z = 6 gives 99.75%. Part 3 gives the side of 0.50 even for z = -800, where exp would overflow.

Your prediction and the result: B. p = 0.68 is the estimated probability of the damaged label for the whole panel. The accepted label has 1 - p = 0.32. p says nothing about the size of the damage, and the review decision is a third quantity: it needs a cutoff.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that gives the label accepted its probability. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. The sigmoid gives the probability of damaged. accepted is the only other label, so it gets 1 - p.
   </details>

2. Your class_probabilities gives damaged = 0.9526 for z = 3. What does it give for accepted?
   - a) 0.9526
   - b) 0.0474
   - c) 0.5
   - d) 1.9526

   <details><summary>Answer</summary>

   b) 1 - 0.9526 = 0.0474. This is also p for z = -3: the sigmoid is symmetric, p(-z) = 1 - p(z).
   </details>

3. Probability, damage size and review decision: how many different quantities are these?
   - a) One: they all come from p.
   - b) Two: p and the decision.
   - c) Three different quantities.
   - d) It depends on the cutoff.

   <details><summary>Answer</summary>

   c) p estimates the chance of the damaged label. The damage size is a measurement of the surface. The review decision comes from p and a cutoff that we choose.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The two values no longer add up to 1.
   - b) The labels are swapped: P103 shows 0.32 for damaged, but the sigmoid gives the probability of damaged, 0.68.
   - c) The table in Part 2 is wrong.
   - d) Nothing, because both labels are still there.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 33: `return {"damaged": 1 - p, "accepted": p}`. b) p = 1 / (1 + exp(-z)) is the probability that y = 1, damaged. This version gives it to accepted. A high score would then mean a low chance of damage. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Turn the score of the panel around: in the given numbers, set `Z_PANEL = -0.75`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare Part 1 before and after. What happened to the two probabilities?
- a) Both fell.
- b) They swapped: damaged 0.3208, accepted 0.6792.
- c) Both became 0.5.
- d) damaged became -0.6792.

<details><summary>Answer</summary>

b) The sigmoid is symmetric around z = 0: p(-z) = 1 - p(z). A probability is never negative.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does p = 0.68 not mean that 68% of the surface is damaged? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

p is the model's estimated probability that the whole panel has the label damaged, so it describes a label and not the size of the damage, and the review decision is a third quantity that needs a cutoff.

- [ ] I said that p is the probability of the damaged label.
- [ ] I said that p does not describe the size of the damage.
- [ ] I said that the review decision is a separate quantity.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
