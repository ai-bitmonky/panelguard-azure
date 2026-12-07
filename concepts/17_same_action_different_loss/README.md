# The recorded label chooses q: two missed defects get the same action but different losses

One probability p gives two different outputs. The action uses p and the cutoff, not the label. The loss uses q, the probability of the label that the inspector recorded. Panels A and B are both damaged and both get NO REVIEW, but B gets a much larger loss, because the model was confident and wrong. P101 uses the rounded p = 0.44, not the exact 0.4378 from z = -0.25: this card takes p as given, and the rounded value keeps the numbers short.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **p**: the model's estimate of damaged, from 0 to 1.
- **Probability bar**: damaged p and accepted 1 - p. The two parts add up to 1.
- **q**: the selection probability. The recorded label y chooses it: y = 1 gives q = p, y = 0 gives q = 1 - p. It is not the larger side of the bar.
- **Loss**: -ln(q). Action: REVIEW if p >= cutoff, else NO REVIEW.
- **Missed defect**: a damaged panel (y = 1) with the action NO REVIEW (a false negative).

## 1. Predict (before you write code)
A panel has p = 0.44 and the inspector recorded the label y = 1 (damaged). What is q, the probability that the loss uses?

- `"0.44"`
- `"0.56"`
- `"0.50"`
- `"1.00"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0.44"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/17_same_action_different_loss
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Two outputs from one p: the action and the loss
Write `panel_result(p, y, cutoff)`.
- `action` = `decide_action(p, cutoff)`. It does not use y.
- `q` = `q_for_label(p, y)`: the probability of the recorded label, not the larger side of the bar.
- Return a dict with exactly the keys `"action"`, `"q"`, `"loss"` (= `loss(q)`). Do not round.
- Expected for panel A (p = 0.49, y = 1, cutoff 0.50): action `NO REVIEW`, q `0.49`, loss `0.71335`. For P101 (p = 0.44, y = 0): q `0.56`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Same action, different loss"). Write only Step 1.

Context: A panel-inspection model gives p, the probability of damaged. The action is REVIEW if p >= cutoff, else NO REVIEW. The recorded label y (1 = damaged, 0 = accepted) chooses q: p for y = 1, 1 - p for y = 0. The loss is -ln(q). The file already has decide_action(p, cutoff), q_for_label(p, y) and loss(q). Step 1 computes the action and the loss of one panel.

The file already has these lines (outside Step 1):
```python
def decide_action(p, cutoff): ...  # given: "REVIEW" if p >= cutoff else "NO REVIEW"
def q_for_label(p, y): ...         # given: p for y = 1, 1 - p for y = 0
def loss(q): ...                   # given: -ln(q)
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def panel_result(p, y, cutoff):
    """Return {"action", "q", "loss"} for one panel."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `panel_result(p, y, cutoff)`.
- `action` = `decide_action(p, cutoff)`. It does not use y.
- `q` = `q_for_label(p, y)`: the probability of the recorded label, not the larger side of the bar.
- Return a dict with exactly the keys `"action"`, `"q"`, `"loss"` (= `loss(q)`). Do not round.
- Expected for panel A (p = 0.49, y = 1, cutoff 0.50): action `NO REVIEW`, q `0.49`, loss `0.71335`. For P101 (p = 0.44, y = 0): q `0.56`.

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

The action and q come from different inputs: the action from p and the cutoff, q from p and y.
</details>

<details><summary>Hint 2</summary>

Do not use `max(p, 1 - p)`: the recorded label chooses the side, also when it is the smaller one.
</details>

### Step 2. Find the missed defects
Write `missed_defects(panels, cutoff)`.
- `panels`: a list of dicts with the keys `"panel"`, `"p"` and `"y"`.
- Return the list of the panel names that are damaged (y = 1) and get the action NO REVIEW, in the order of `panels`. Use `panel_result` from Step 1 or `decide_action`.
- Expected with the given panels and the cutoff 0.50: `["A", "B"]`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Same action, different loss"). Write only Step 2.

Context: A panel-inspection model gives p, the probability of damaged. The action is REVIEW if p >= cutoff, else NO REVIEW. The recorded label y (1 = damaged, 0 = accepted) chooses q: p for y = 1, 1 - p for y = 0. The loss is -ln(q). The file already has decide_action(p, cutoff), q_for_label(p, y) and loss(q). Step 2 finds the false negatives: damaged panels that are not sent for review.

The file already has these lines (outside Step 2):
```python
def panel_result(p, y, cutoff): ...  # Step 1: returns {"action", "q", "loss"}
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def missed_defects(panels, cutoff):
    """Return the names of the damaged panels (y = 1) that get NO REVIEW, in order."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `missed_defects(panels, cutoff)`.
- `panels`: a list of dicts with the keys `"panel"`, `"p"` and `"y"`.
- Return the list of the panel names that are damaged (y = 1) and get the action NO REVIEW, in the order of `panels`. Use `panel_result` from Step 1 or `decide_action`.
- Expected with the given panels and the cutoff 0.50: `["A", "B"]`.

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

Two conditions: the label is 1 and the action is NO REVIEW.
</details>

<details><summary>Hint 2</summary>

P101 also gets NO REVIEW, but it is accepted (y = 0): that is a true negative, not a miss.
</details>

### Step 3. Rank the panels by loss
Write `rank_by_loss(panels, cutoff)`.
- Return a list of `(panel name, loss)` pairs for all panels, sorted by the loss from the largest to the smallest. The loss comes from `panel_result` (Step 1). Do not round.
- Expected with the given panels: B (4.60517) first, then A (0.71335), then P101.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Same action, different loss"). Write only Step 3.

Context: A panel-inspection model gives p, the probability of damaged. The action is REVIEW if p >= cutoff, else NO REVIEW. The recorded label y (1 = damaged, 0 = accepted) chooses q: p for y = 1, 1 - p for y = 0. The loss is -ln(q). The file already has decide_action(p, cutoff), q_for_label(p, y) and loss(q). Step 3 shows which wrong prediction the loss punishes most.

The file already has these lines (outside Step 3):
```python
def panel_result(p, y, cutoff): ...  # Step 1
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def rank_by_loss(panels, cutoff):
    """Return [(name, loss)] for all panels, the largest loss first."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `rank_by_loss(panels, cutoff)`.
- Return a list of `(panel name, loss)` pairs for all panels, sorted by the loss from the largest to the smallest. The loss comes from `panel_result` (Step 1). Do not round.
- Expected with the given panels: B (4.60517) first, then A (0.71335), then P101.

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

Build the list of pairs first. Then sort it.
</details>

<details><summary>Hint 2</summary>

`sorted` can sort by the second value of each pair with its `key` argument. `reverse=True` puts the largest first.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Same action, different loss
cutoff = 0.50

panel     p  y  bar: accepted | damaged   action        q     loss
P101   0.44  0       0.56    |  0.44    NO REVIEW  0.56  0.57982
A      0.49  1       0.51    |  0.49    NO REVIEW  0.49  0.71335
B      0.01  1       0.99    |  0.01    NO REVIEW  0.01  4.60517

Missed defects: A, B
Ranked by loss: B 4.60517  A 0.71335  P101 0.57982

Your prediction: (not written)
Result: q for p = 0.44 and y = 1 is 0.44
```
Read the output. A and B are both damaged and both get NO REVIEW: the same wrong action. Their losses are 0.71335 and 4.60517. B's model was confident and wrong (p = 0.01), so its q = 0.01 is tiny and its loss is large. P101 also gets NO REVIEW, but it is accepted, so it is not a missed defect.

Your prediction and the result: q = 0.44. The recorded label is damaged, so q = p, even though 0.44 is the smaller side of the bar. With y = 0 (as for P101), q would be 1 - 0.44 = 0.56.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Why are the losses of A and B different, although both are damaged and both get NO REVIEW?
   - a) Because the cutoff is different for A and B.
   - b) Because the action uses only p < 0.50, but the loss uses q = p of the recorded label: 0.49 for A, 0.01 for B, and -ln(0.01) is much larger.
   - c) Because B has a larger defect.
   - d) Because the loss uses the action.

   <details><summary>Answer</summary>

   b) The action has two values only. The loss measures how much probability the model gave to the recorded label. A confident wrong prediction gets a larger loss.
   </details>

2. Find the line in your code that chooses q. Write down its line number.

   <details><summary>Answer</summary>

   In Step 1. The label y chooses which side of the bar is judged. The action line does not use y.
   </details>

3. Panel C is damaged (y = 1) with p = 0.70 and the cutoff 0.50. What does your panel_result give?
   - a) REVIEW, q = 0.70, loss 0.357
   - b) NO REVIEW, q = 0.30, loss 1.204
   - c) REVIEW, q = 0.30, loss 1.204
   - d) REVIEW, q = 1.00, loss 0

   <details><summary>Answer</summary>

   a) 0.70 >= 0.50 gives REVIEW. The label is damaged, so q = p = 0.70 and the loss is -ln(0.70) = 0.357: small but not 0, because the model was not fully sure.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The action of panel A.
   - b) q is the larger side of the bar, not the probability of the recorded label. Panel B gets q = 0.99 and almost no loss, although it is a confident wrong prediction.
   - c) The loss is negative.
   - d) Nothing for P101, so nothing at all.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 44: `q = max(p, 1 - p)`. b) Use the probability of the recorded class, not the larger side of the bar. For P101 both give 0.56, so that row looks right. For the damaged panels A and B the label is the smaller side. The check of Step 1 finds it.
</details>

## 5. Change one thing and compare
Lower the cutoff: in the given numbers, set `CUTOFF = 0.45`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The losses of A and B.
- b) Only the action of A: 0.49 >= 0.45 gives REVIEW, so A is no longer a missed defect. All losses stay the same.
- c) The ranking by loss.
- d) Nothing.

<details><summary>Answer</summary>

b) The cutoff changes actions, not losses. The loss depends on p and the recorded label only. B is still missed: p = 0.01 is below any sensible cutoff.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can two missed defects have the same action but different losses? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The action only checks if p is below the cutoff, but the loss is -ln(q) with q the probability of the recorded label, so the panel where the model was more confident and wrong (q = 0.01) gets a much larger loss than the panel with q = 0.49.

- [ ] I said that the action uses only p and the cutoff.
- [ ] I said that the loss uses q, the probability of the recorded label.
- [ ] I said that the more confident wrong prediction gets the larger loss.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
