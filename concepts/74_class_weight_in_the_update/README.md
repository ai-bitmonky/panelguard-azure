# A class weight changes the gradient and the update

A two-record batch: CW-A (accepted, f = 1) and CW-D (damaged, f = 2), both with p = 0.50 at w = 0. With the class weights 1 : 99 of the earlier pool, the weighted mean gradient is -0.985 instead of -0.25, and one update moves w to 0.0985 instead of 0.025. Both probabilities rise, also the accepted one.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Per-record gradient**: (p - y) x f. It says how the loss of one record changes when w changes.
- **Record weight**: the class weight of the record's label. Here 1 for accepted, 99 for damaged.
- **Weighted mean gradient G**: sum(a_i x g_i) / sum(a_i).
- **Update**: w_new = w - alpha x G, with the learning rate alpha.

## 1. Predict (before you write code)
Both records start at p = 0.50. The weighted update gives the damaged record 99 times the weight of the accepted record. After the update, what happens to p of the accepted record CW-A?

- `"up"`: It goes up
- `"down"`: It goes down
- `"unchanged"`: It stays at 0.50

Write your answer into `starter.py`, for example `MY_PREDICTION = "up"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/74_class_weight_in_the_update
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Give each record the weight of its class
Write `record_weights(labels, class_weights)`.
- `labels` is a list of 0 and 1. `class_weights` is a dict, for example `{0: 1.0, 1: 99.0}`.
- Return a list with one weight per record: `class_weights[label]` for each label, in the same order.
- Expected for the batch CW-A (y = 0), CW-D (y = 1): `[1.0, 99.0]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A class weight in the update"). Write only Step 1.

Context: A logistic model with one feature f: p = 1 / (1 + exp(-(w * f + b))). Training updates w with w - alpha * G, where G is the mean gradient of the batch. Class weights (accepted 1, damaged 99) make the damaged records count more. A two-record batch: CW-A (f = 1, y = 0) and CW-D (f = 2, y = 1), start w = 0, b = 0 fixed, alpha = 0.10. Step 1 turns the class weights into one weight per record.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def record_weights(labels, class_weights):
    """Return a list with the class weight of each record's label, in the same order."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `record_weights(labels, class_weights)`.
- `labels` is a list of 0 and 1. `class_weights` is a dict, for example `{0: 1.0, 1: 99.0}`.
- Return a list with one weight per record: `class_weights[label]` for each label, in the same order.
- Expected for the batch CW-A (y = 0), CW-D (y = 1): `[1.0, 99.0]`.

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

One list comprehension over the labels.
</details>

<details><summary>Hint 2</summary>

The label itself is the key of the dict.
</details>

### Step 2. The weighted mean gradient divides by the sum of the weights
Write `weighted_gradient(gradients, weights)`.
- Both lists have one value per record, in the same order.
- Return `sum(a_i * g_i) / sum(a_i)`.
- Divide by the sum of the weights, not by the number of records. Then multiplying all weights by the same factor (for example 2 and 198 instead of 1 and 99) gives the same G.
- Expected for the gradients `[+0.50, -1.00]`: weights `[1, 1]` give `-0.25`; weights `[1, 99]` give `-0.985`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A class weight in the update"). Write only Step 2.

Context: A logistic model with one feature f: p = 1 / (1 + exp(-(w * f + b))). Training updates w with w - alpha * G, where G is the mean gradient of the batch. Class weights (accepted 1, damaged 99) make the damaged records count more. A two-record batch: CW-A (f = 1, y = 0) and CW-D (f = 2, y = 1), start w = 0, b = 0 fixed, alpha = 0.10. Step 2 averages the per-record gradients with the record weights.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def weighted_gradient(gradients, weights):
    """Return sum(a_i * g_i) / sum(a_i): the weighted mean gradient of the batch."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `weighted_gradient(gradients, weights)`.
- Both lists have one value per record, in the same order.
- Return `sum(a_i * g_i) / sum(a_i)`.
- Divide by the sum of the weights, not by the number of records. Then multiplying all weights by the same factor (for example 2 and 198 instead of 1 and 99) gives the same G.
- Expected for the gradients `[+0.50, -1.00]`: weights `[1, 1]` give `-0.25`; weights `[1, 99]` give `-0.985`.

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

The numerator multiplies each gradient by the weight in the same position, then adds the products.
</details>

<details><summary>Hint 2</summary>

The denominator is the sum of all record weights, not the number of records.
</details>

### Step 3. One weighted update of w
Write `one_update(w, b, alpha, batch, class_weights)`.
- `batch` is a list of dicts with the keys `f` and `y`. b stays fixed.
- For each record, compute `p = probability(w, b, f)` and the gradient `record_gradient(p, y, f)` (both given), all from the OLD w.
- Get the record weights with Step 1 and the weighted mean gradient G with Step 2.
- Return the new weight `w - alpha * G`.
- Expected from w = 0 with alpha 0.10: weights 1 : 1 give `0.025`; weights 1 : 99 give `0.0985`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("A class weight in the update"). Write only Step 3.

Context: A logistic model with one feature f: p = 1 / (1 + exp(-(w * f + b))). Training updates w with w - alpha * G, where G is the mean gradient of the batch. Class weights (accepted 1, damaged 99) make the damaged records count more. A two-record batch: CW-A (f = 1, y = 0) and CW-D (f = 2, y = 1), start w = 0, b = 0 fixed, alpha = 0.10. Step 3 combines the steps into one parameter update with class weights.

The file already has these lines (outside Step 3):
```python
def probability(w, b, f): ...  # given: 1 / (1 + exp(-(w * f + b)))
def record_gradient(p, y, f): ...  # given: (p - y) * f
def record_weights(labels, class_weights): ...  # Step 1
def weighted_gradient(gradients, weights): ...  # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def one_update(w, b, alpha, batch, class_weights):
    """Do one weighted gradient step for w (b stays fixed). Return the new w."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `one_update(w, b, alpha, batch, class_weights)`.
- `batch` is a list of dicts with the keys `f` and `y`. b stays fixed.
- For each record, compute `p = probability(w, b, f)` and the gradient `record_gradient(p, y, f)` (both given), all from the OLD w.
- Get the record weights with Step 1 and the weighted mean gradient G with Step 2.
- Return the new weight `w - alpha * G`.
- Expected from w = 0 with alpha 0.10: weights 1 : 1 give `0.025`; weights 1 : 99 give `0.0985`.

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

First a list of the gradients, then a list of the weights, then G.
</details>

<details><summary>Hint 2</summary>

The minus sign: a negative G makes w larger.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Start: w = 0.00, b = 0.00 (fixed), alpha = 0.10
record   f  y     p   gradient (p - y) f
CW-A     1  0  0.50   +0.50
CW-D     2  1  0.50   -1.00

unweighted weights [1.0, 1.0]  G = -0.2500  w_new = 0.00 - 0.10 x (-0.2500) = 0.0250
weighted   weights [1.0, 99.0]  G = -0.9850  w_new = 0.00 - 0.10 x (-0.9850) = 0.0985

After the update     unweighted p   weighted p
  CW-A   (accepted)       0.5062       0.5246
  CW-D   (damaged)        0.5125       0.5491

Your prediction for CW-A: (not written)
Result: p of CW-A goes from 0.5000 to 0.5246 after the weighted update
```
Read the output. The per-record gradients are +0.50 (CW-A) and -1.00 (CW-D). Unweighted: G = -0.25 and w_new = 0.025. Weighted 1 : 99: G = -0.985 and w_new = 0.0985. In the table after the update, both probabilities are higher with weights: 0.5246 and 0.5491.

Your prediction and the result: p of CW-A goes up, from 0.5000 to 0.5246 (unweighted: 0.5062). Both records share the one weight w. The weighted update raises w more, so both scores rise. More influence for a defect can also increase false alarms.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that divides by the sum of the weights. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Dividing by sum(weights) makes G a weighted mean. With 1 : 99 the damaged record decides 99% of G.
   </details>

2. Why does p of the accepted record CW-A rise after the weighted update?
   - a) Because its label changed.
   - b) Because both records share one weight w. The damaged record pushes w up, and this raises every score with f > 0.
   - c) Because the class weight of CW-A is 99.
   - d) Because the bias changed.

   <details><summary>Answer</summary>

   b) There is only one w. A larger w raises w * f for every panel. This is why more weight on defects can also send more accepted panels to review.
   </details>

3. Do the class weights set the final cutoff for REVIEW?
   - a) Yes, a weight of 99 means the cutoff 0.01.
   - b) No. Weights change the learning objective and the updates. The cutoff is chosen later, on validation, with the model frozen.
   - c) Yes, the cutoff becomes 1 / 99.
   - d) No, there is no cutoff with class weights.

   <details><summary>Answer</summary>

   b) Weights act during training. The cutoff acts on the scores of the frozen model. They are two different controls.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The record weights are swapped.
   - b) G is divided by the number of records (2), not by the sum of the weights (100): G = -49.25 and w jumps to 4.925.
   - c) The update goes the wrong way.
   - d) Nothing: 1 + 99 = 2.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 50: `return total / len(gradients)  # average over the batch`. b) The weighted sum is -98.5. Divided by 2 records it gives -49.25, 50 times too large. The step is then 50 times too large, and both probabilities jump close to 1. Unweighted, the mistake is invisible, because then the sum of the weights equals the number of records. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Multiply both class weights by 2: set `CLASS_WEIGHTS = {0: 2.0, 1: 198.0}`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) G doubles and w_new doubles.
- b) Only the printed record weights. G, w_new and the probabilities stay the same.
- c) G halves.
- d) The unweighted row changes.

<details><summary>Answer</summary>

b) G = sum(a g) / sum(a). Multiplying all weights by 2 multiplies the numerator and the denominator by 2, so G stays -0.985. Only the ratio between the class weights matters for this weighted mean.
</details>

Then put the old value back.

## 6. Explain it in your own words
How does a class weight change one training update? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The class weight multiplies each record's gradient before the batch average, which is divided by the sum of the weights, so the rare class decides more of G and the update moves the shared weight w further, which changes the scores of all panels.

- [ ] I said that the weight multiplies each record's gradient.
- [ ] I said that the average divides by the sum of the weights.
- [ ] I said that the shared w changes the scores of all panels, also the accepted ones.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
