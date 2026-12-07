# A new formula cannot show an unobserved defect: identical inputs give identical predictions

On the test, three damaged panels have exactly the same readings as accepted panels: P306 = P302, P304 = P303, P308 = P305. You find these pairs, compute the highest cutoff that still catches every damaged panel, and count the false alarms at that cutoff. The model cannot see the defects, so no cutoff helps: fresh evidence from the whole surface is needed.

Time: 6 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Input**: the values that the model receives, here (f, h, d) from the two spot readings.
- **Deterministic model**: the same input always gives the same p.
- **p_min**: the lowest p of the damaged panels to catch. A cutoff at or below p_min reviews all of them.
- **False alarm (FP)**: an accepted panel that gets REVIEW.

## 1. Predict (before you write code)
To catch every damaged test panel, the cutoff is lowered to the lowest p of the damaged panels (P308, about 0.067). How many accepted panels get REVIEW too?

- `"0"`
- `"1"`
- `"3"`
- `"4"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "0"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/54_identical_inputs_unseen_defect
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Find accepted and damaged panels with the same input
Write `identical_input_pairs(panels)`.
- For each accepted panel (label 0), in order, and each damaged panel (label 1), in order: when `features(readings)` of the two panels are equal, add the pair `(accepted id, damaged id)`.
- Return the list of pairs.
- Expected for the test: `[('P302', 'P306'), ('P303', 'P304'), ('P305', 'P308')]`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Identical inputs, unseen defect"). Write only Step 1.

Context: Eight test panels P301 to P308. Each panel dict has "id", "readings" (s1, s2) and "label" (1 = damaged). The frozen three-feature model gives each panel a probability p; the list probs is in the order of the panels. REVIEW when p >= cutoff. The given function features(readings) returns (f, h, d). Step 1 finds the test panels that the model cannot tell apart.

The file already has these lines (outside Step 1):
```python
def features(readings):
    """Return (f, h, d) = ((s1 + s2) / 2, |s1 - s2|, s1 - s2)."""
```

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def identical_input_pairs(panels):
    """Return the list of (accepted id, damaged id) pairs with the same features(readings), in panel order."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `identical_input_pairs(panels)`.
- For each accepted panel (label 0), in order, and each damaged panel (label 1), in order: when `features(readings)` of the two panels are equal, add the pair `(accepted id, damaged id)`.
- Return the list of pairs.
- Expected for the test: `[('P302', 'P306'), ('P303', 'P304'), ('P305', 'P308')]`.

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

Two loops, one inside the other. Check the two labels and the two feature tuples.
</details>

<details><summary>Hint 2</summary>

Tuples compare element by element: (2.5, 1, -1) == (2.5, 1, -1) is True.
</details>

### Step 2. The highest cutoff that catches the damaged panels
Write `cutoff_to_catch(panels, probs, ids)`.
- Inputs: the panels, their probabilities (same order), and `ids`, the list of the panel ids to catch.
- A panel is caught when p >= cutoff. So the highest cutoff that catches all of them is their lowest p, p_min.
- Return p_min exactly. Do not round: decisions use unrounded scores.
- Expected for all four damaged panels: the p of P308, `0.06698773463733058` (about 0.067).

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Identical inputs, unseen defect"). Write only Step 2.

Context: Eight test panels P301 to P308. Each panel dict has "id", "readings" (s1, s2) and "label" (1 = damaged). The frozen three-feature model gives each panel a probability p; the list probs is in the order of the panels. REVIEW when p >= cutoff. The given function features(readings) returns (f, h, d). Step 2 finds how low the cutoff must go to catch the hidden defects.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def cutoff_to_catch(panels, probs, ids):
    """Return the highest cutoff that gives REVIEW to every panel in ids: their lowest p, exact (not rounded)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `cutoff_to_catch(panels, probs, ids)`.
- Inputs: the panels, their probabilities (same order), and `ids`, the list of the panel ids to catch.
- A panel is caught when p >= cutoff. So the highest cutoff that catches all of them is their lowest p, p_min.
- Return p_min exactly. Do not round: decisions use unrounded scores.
- Expected for all four damaged panels: the p of P308, `0.06698773463733058` (about 0.067).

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

Keep the p of the panels whose id is in ids, then take `min(...)`.
</details>

<details><summary>Hint 2</summary>

0.067 (rounded) is larger than 0.066987..., so a rounded cutoff would miss P308.
</details>

### Step 3. Count the false alarms at that cutoff
Write `false_alarms(panels, probs, cutoff)`.
- Return the number of accepted panels (label 0) with `p >= cutoff`.
- Expected at the cutoff from Step 2: `3` (P302, P303 and P305).

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Identical inputs, unseen defect"). Write only Step 3.

Context: Eight test panels P301 to P308. Each panel dict has "id", "readings" (s1, s2) and "label" (1 = damaged). The frozen three-feature model gives each panel a probability p; the list probs is in the order of the panels. REVIEW when p >= cutoff. The given function features(readings) returns (f, h, d). Step 3 counts the cost of the low cutoff.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def false_alarms(panels, probs, cutoff):
    """Return the number of accepted panels (label 0) with p >= cutoff."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `false_alarms(panels, probs, cutoff)`.
- Return the number of accepted panels (label 0) with `p >= cutoff`.
- Expected at the cutoff from Step 2: `3` (P302, P303 and P305).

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

Two conditions together: label 0 AND p at or above the cutoff.
</details>

<details><summary>Hint 2</summary>

P305 has the same p as P308. At the cutoff p_min it is reviewed too.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Identical inputs, unseen defect
Part 1. Accepted and damaged panels with the same input
  P302 (accepted) and P306 (damaged): readings (2, 3), f = 2.5, h = 1, d = -1, p = 0.0856
  P303 (accepted) and P304 (damaged): readings (2, 4), f = 3, h = 2, d = -2, p = 0.4060
  P305 (accepted) and P308 (damaged): readings (3, 3), f = 3, h = 0, d = 0, p = 0.0670

Part 2. Lower the cutoff until P304, P306, P307, P308 get REVIEW
  highest cutoff that catches them: c = 0.0669877346
  caught: P304, P306, P307, P308 (4 of 4)
  false alarms at this cutoff: FP = 3
  gate (recall 100% AND FP <= 1): recall 4/4, FP 3: FAIL

Part 3. The inspector sees differences outside the spots. The model never receives them.
  Fresh evidence is needed: the whole surface, the edges, the local texture.

Your prediction (accepted panels reviewed): (not written)
Result: 3
```
Read Part 1: three accepted panels have twins with a defect: same readings, same f, h, d, same p. Part 2: the cutoff 0.0669877346 catches all four damaged panels, but FP = 3, so the gate fails. Part 3: the inspector sees the crack, the chip and the texture; the model never receives them.

Your prediction and the result: 3 accepted panels: P302 (p 0.086), P303 (p 0.406) and P305 (p 0.067). P305 has the same readings (3, 3) as P308, so it has exactly the same p. FP = 3, so the gate (FP <= 1) fails.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in your code that finds the highest cutoff that still catches every damaged panel. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. Every panel to catch needs p >= cutoff, so the cutoff can be at most their lowest p. Any rounding up of this value misses the panel with the lowest p.
   </details>

2. Can a new deterministic formula of s1 and s2 separate P302 (accepted) from P306 (cracked)?
   - a) Yes, a formula with more terms can.
   - b) No. Both panels have s1 = 2 and s2 = 3. Any formula of the same inputs gives the same output.
   - c) Yes, if the model is trained longer.
   - d) No, because the crack is too small.

   <details><summary>Answer</summary>

   b) A formula can only combine the values it receives. The crack is far below the spots and does not change s1 or s2. New evidence of the unseen defect must be captured.
   </details>

3. After this test failure, what is the next release evaluation based on?
   - a) The same eight test panels, reshuffled.
   - b) New, independent physical panels. The old test becomes diagnostic evidence.
   - c) The validation panels P201 to P206.
   - d) The training records.

   <details><summary>Answer</summary>

   b) The old test has now been used to learn what goes wrong. Reshuffling it does not make it new. A fair release decision needs panels that played no part in any choice.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. Look at the "caught" line of its output. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Nothing: 0.067 and 0.066987 are the same for practice.
   - b) The cutoff is rounded up to 0.067, which is above P308's exact p 0.066987. P308 is missed, and the output says only 3 of 4 are caught.
   - c) It counts the accepted panels as caught.
   - d) It uses the highest p instead of the lowest.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 59: `return round(min(p_values), 3)`. b) The docstring asks for the exact value. Rounding 0.066987... to 3 decimals gives 0.067, and 0.066987 < 0.067, so P308 and P305 fall below the cutoff. The program then reports FP = 2 with a missed defect. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Try to catch only one hidden defect: in the given numbers, set `CATCH = ["P304", "P307"]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What does catching P304 cost?
- a) Nothing: FP = 0.
- b) The cutoff is P304's p (0.4060). Its accepted twin P303 has the same p, so FP = 1 for one catch.
- c) FP = 3, as before.
- d) P306 is caught too.

<details><summary>Answer</summary>

b) Every damaged panel that has an accepted twin brings its twin into review. One catch costs one false alarm here. P306 and P308 are still missed.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why can no cutoff and no new formula of s1 and s2 catch the hidden defects without false alarms? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Each hidden defect sits on a panel whose two readings are the same as those of an accepted panel, so every formula of these readings gives both panels the same p and the same action; only new evidence from the whole surface can separate them.

- [ ] I said that the damaged and the accepted twin have the same readings.
- [ ] I said that the same input gives the same p and the same action.
- [ ] I said that new evidence (whole surface, edges, texture) is needed.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
