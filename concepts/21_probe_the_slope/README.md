# Probe the slope before an update: forward and central differences, then reset the weight

You estimate how the batch-mean loss J(w) changes with the weight, with b fixed at -1.25. A forward difference uses w and w + δ. A central difference uses w - δ and w + δ. Each trial value of w is a probe: after the probe, w must be back at 0.50.

Time: 7 to 9 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **J(w)**: the batch-mean loss of the three records as a function of w, with b fixed at -1.25.
- **δ (delta)**: a small nonzero step, here 0.01.
- **Forward difference**: (J(w + δ) - J(w)) / δ.
- **Central difference**: (J(w + δ) - J(w - δ)) / (2δ). It uses points on both sides of w.
- **Derivative**: the limiting local rate of change. A finite difference estimates it with a small nonzero step.
- **Probe**: a trial value of a parameter, used only to measure. It is not an accepted update.

## 1. Predict (before you write code)
To probe the slope, the program tries w = 0.51 (and w = 0.49). Is the trial w = 0.51 automatically the new trained weight?

- `"yes"`: Yes
- `"no"`: No

Write your answer into `starter.py`, for example `MY_PREDICTION = "yes"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/21_probe_the_slope
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Forward difference
Write `forward_difference(J, w, delta)`.
- `J` is a function: `J(w)` returns the loss for the weight w.
- Return `(J(w + delta) - J(w)) / delta`. Do not round.
- Expected with the given J at w = 0.50, delta = 0.01: `0.437409` (about).

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probe the slope of w"). Write only Step 1.

Context: A panel-inspection model with three fixed training records f = [2, 3, 4], y = [0, 0, 1]. The parameters are a dict like {"w": 0.50, "b": -1.25}. The file already has loss_at(params): the batch-mean loss for a parameter dict, at full precision. J(w) means loss_at with that w and the same b. Step 1 estimates the slope from w and one point to the right.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def forward_difference(J, w, delta):
    """Return (J(w + delta) - J(w)) / delta."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `forward_difference(J, w, delta)`.
- `J` is a function: `J(w)` returns the loss for the weight w.
- Return `(J(w + delta) - J(w)) / delta`. Do not round.
- Expected with the given J at w = 0.50, delta = 0.01: `0.437409` (about).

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

Call J twice: once at `w + delta`, once at `w`.
</details>

<details><summary>Hint 2</summary>

Keep the full values. Rounded losses (0.60 and 0.60) would give 0.
</details>

### Step 2. Central difference
Write `central_difference(J, w, delta)`.
- Return `(J(w + delta) - J(w - delta)) / (2 * delta)`. Do not round.
- Expected with the given J at w = 0.50, delta = 0.01: `0.426266` (about).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probe the slope of w"). Write only Step 2.

Context: A panel-inspection model with three fixed training records f = [2, 3, 4], y = [0, 0, 1]. The parameters are a dict like {"w": 0.50, "b": -1.25}. The file already has loss_at(params): the batch-mean loss for a parameter dict, at full precision. J(w) means loss_at with that w and the same b. Step 2 estimates the slope from one point on each side of w.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def central_difference(J, w, delta):
    """Return (J(w + delta) - J(w - delta)) / (2 * delta)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `central_difference(J, w, delta)`.
- Return `(J(w + delta) - J(w - delta)) / (2 * delta)`. Do not round.
- Expected with the given J at w = 0.50, delta = 0.01: `0.426266` (about).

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

The two points are 2 * delta apart, so divide by 2 * delta.
</details>

<details><summary>Hint 2</summary>

The brackets matter: `/ (2 * delta)`, not `/ 2 * delta`.
</details>

### Step 3. Probe w and leave the parameters unchanged
Write `probe(params, delta)`.
- `params`: a dict with the keys `"w"` and `"b"`.
- Make a function J(w) that returns `loss_at` for a COPY of params with that w (b unchanged). For example: `def J(w): return loss_at({**params, "w": w})`.
- Return a dict `{"forward": ..., "central": ...}` with Step 1 and Step 2 at `params["w"]`.
- After the call, `params` must be unchanged: the trial values are probes, not updates.
- Expected for `{"w": 0.50, "b": -1.25}`, delta 0.01: forward `0.437409`, central `0.426266`; w is still `0.50`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Probe the slope of w"). Write only Step 3.

Context: A panel-inspection model with three fixed training records f = [2, 3, 4], y = [0, 0, 1]. The parameters are a dict like {"w": 0.50, "b": -1.25}. The file already has loss_at(params): the batch-mean loss for a parameter dict, at full precision. J(w) means loss_at with that w and the same b. Step 3 probes the weight of a parameter dict, the way a training program holds its parameters.

The file already has these lines (outside Step 3):
```python
def loss_at(params): ...  # given: batch-mean loss for {"w": ..., "b": ...}
def forward_difference(J, w, delta): ...  # Step 1
def central_difference(J, w, delta): ...  # Step 2
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def probe(params, delta):
    """Return {"forward", "central"} for the weight of params. params stays unchanged."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `probe(params, delta)`.
- `params`: a dict with the keys `"w"` and `"b"`.
- Make a function J(w) that returns `loss_at` for a COPY of params with that w (b unchanged). For example: `def J(w): return loss_at({**params, "w": w})`.
- Return a dict `{"forward": ..., "central": ...}` with Step 1 and Step 2 at `params["w"]`.
- After the call, `params` must be unchanged: the trial values are probes, not updates.
- Expected for `{"w": 0.50, "b": -1.25}`, delta 0.01: forward `0.437409`, central `0.426266`; w is still `0.50`.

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

`{**params, "w": w}` makes a new dict: the same keys, w replaced. params itself does not change.
</details>

<details><summary>Hint 2</summary>

Do not write `trial = params`: that is the same dict, so a change of trial changes params.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Probe the slope of w
Training records: f = [2, 3, 4], y = [0, 0, 1]; b fixed at -1.25
w = 0.5100  ->  J = 0.600624040
w = 0.5000  ->  J = 0.596249949
w = 0.4900  ->  J = 0.592098718
Forward difference = 0.437409
Central difference = 0.426266

Your probe: forward 0.437409, central 0.426266
Parameters after the probe: w = 0.50, b = -1.25

Your prediction: (not written)
Result: after the probe w = 0.50, not the trial 0.51.
```
Read the output. J(0.51) = 0.600624040, J(0.50) = 0.596249949, J(0.49) = 0.592098718. The forward difference is 0.437409, the central difference 0.426266. The last line shows that w is still 0.50 after the probe.

Your prediction and the result: No. It is a probe, not an accepted update. The program measures J(0.51) and J(0.49) and then w is 0.50 again. An update is a separate, deliberate step.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that keeps the original parameters unchanged. Write down its line number.

   <details><summary>Answer</summary>

   In Step 3. The probe works on a copy. So the trial values of w never reach the real parameters.
   </details>

2. The exact rate at w = 0.50 is 0.426297. Which estimate is closer, and why?
   - a) Forward (0.437409), because it moves in the direction of training.
   - b) Central (0.426266), because it uses points on both sides of w, so the curvature of J cancels out to a large part.
   - c) Both are the same.
   - d) Neither: finite differences cannot estimate a derivative.

   <details><summary>Answer</summary>

   b) J is a curve. A one-sided step picks up the bend of the curve. With points on both sides, most of this error cancels.
   </details>

3. You round the losses to 2 decimals: J(0.51) = 0.60, J(0.50) = 0.60. What forward difference do you get?
   - a) 0.437
   - b) 0.0
   - c) 0.60
   - d) 1.0

   <details><summary>Answer</summary>

   b) (0.60 - 0.60) / 0.01 = 0. Two-decimal losses hide the change. Keep full precision.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) The forward difference is wrong.
   - b) trial is the same dict as params, so the probe changes the real weight: after the probe w is 0.49, not 0.50.
   - c) The central difference divides by the wrong number.
   - d) Nothing, because the trial values are close to 0.50.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 49: `trial = params`. b) In Python, `trial = params` gives a second name for the same dict. Each trial value is written into the real parameters, and the last one (0.49) stays. A probe must not become an update. The check of Step 3 finds it.
</details>

## 5. Change one thing and compare
Use a smaller step: in the given numbers, set `DELTA = 0.001`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Both estimates move closer to 0.426297; the forward difference moves much more (0.437409 -> 0.427411).
- b) Only the central difference changes.
- c) Both estimates become 0.
- d) w changes to 0.501.

<details><summary>Answer</summary>

a) A smaller δ gives a closer estimate. This helps only until rounding and numerical precision interfere. w is still 0.50 after the probe.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why must w be back at 0.50 after the probe? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

The trial values 0.51 and 0.49 only measure the slope of the loss, they are probes and not accepted updates, so the real parameters must stay unchanged until a deliberate update step.

- [ ] I said that the trial values only measure the slope.
- [ ] I said that a probe is not an update.
- [ ] I said that the parameters change only in a separate update step.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
