# Rarer defects make false alarms dominate the review queue

Two streams of 10,000 panels. The model's rates stay fixed: defect recall 90% and a false-positive rate of 1% of the accepted panels. With 10% damaged panels the review queue has 900 true hits and 90 false alarms: precision 90.9%. With 1% damaged it has 90 true hits and 99 false alarms: precision 47.6%. Only the class mix changed.

Time: 6 to 7 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Prevalence**: the fraction of incoming panels that are actually damaged.
- **False-positive rate**: FP / (FP + TN), the share of ACCEPTED panels that are wrongly reviewed.
- **Precision**: TP / (TP + FP), the share of true hits in the review queue. It is different from the false-positive rate.
- **Review queue**: all panels sent for review, TP + FP. Its size is the review workload.

## 1. Predict (before you write code)
Defect recall stays 90% and the false-positive rate stays 1% of the accepted panels. The share of damaged panels drops from 10% to 1%. What happens to the precision of the review queue (90.9% at 10%)?

- `"90.9%"`: It stays 90.9%, because the rates did not change
- `"about 47.6%"`: It drops to about 47.6%
- `"about 99%"`: It rises to about 99%

Write your answer into `starter.py`, for example `MY_PREDICTION = "90.9%"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/77_prevalence_and_precision
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Damaged and accepted panels from the prevalence
Write `class_counts(total, prevalence)`.
- Prevalence is the fraction of panels that are actually damaged, for example 0.10.
- Return `(damaged, accepted)` as whole numbers: `damaged = round(total * prevalence)` and `accepted = total - damaged`.
- Use `round()`, not `int()`: `int()` cuts off decimals, and a product such as 100 x 0.29 is 28.999... in floating point.
- Expected for 10,000 panels: 10% gives `(1000, 9000)`; 1% gives `(100, 9900)`.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Prevalence and precision"). Write only Step 1.

Context: An inspection model sends panels to a review queue. Its rates are held fixed for an arithmetic comparison: defect recall 0.90 (share of damaged panels reviewed) and a false-positive rate of 0.01 (share of ACCEPTED panels reviewed). Two streams of 10,000 panels differ only in prevalence, the fraction of damaged panels. Step 1 turns a prevalence into the number of damaged and accepted panels in one stream.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def class_counts(total, prevalence):
    """Return (damaged, accepted) panels for a stream of `total` panels."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `class_counts(total, prevalence)`.
- Prevalence is the fraction of panels that are actually damaged, for example 0.10.
- Return `(damaged, accepted)` as whole numbers: `damaged = round(total * prevalence)` and `accepted = total - damaged`.
- Use `round()`, not `int()`: `int()` cuts off decimals, and a product such as 100 x 0.29 is 28.999... in floating point.
- Expected for 10,000 panels: 10% gives `(1000, 9000)`; 1% gives `(100, 9900)`.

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

Two lines: the damaged count, then the rest.
</details>

<details><summary>Hint 2</summary>

round(x) without a second argument returns an int.
</details>

### Step 2. True hits and false alarms in the review queue
Write `expected_queue(damaged, accepted, recall, fp_rate)`.
- TP (true hits) = `recall * damaged`.
- FP (false alarms) = `fp_rate * accepted`. The false-positive rate is a share of the ACCEPTED panels, FP / (FP + TN), not of all panels.
- Return the tuple `(TP, FP)`. Do not round.
- Expected with recall 0.90 and fp_rate 0.01: 10% prevalence gives `(900, 90)`; 1% gives `(90, 99)`.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Prevalence and precision"). Write only Step 2.

Context: An inspection model sends panels to a review queue. Its rates are held fixed for an arithmetic comparison: defect recall 0.90 (share of damaged panels reviewed) and a false-positive rate of 0.01 (share of ACCEPTED panels reviewed). Two streams of 10,000 panels differ only in prevalence, the fraction of damaged panels. Step 2 computes how many true hits and false alarms enter the review queue, with fixed rates.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def expected_queue(damaged, accepted, recall, fp_rate):
    """Return (TP, FP): true hits = recall x damaged; false alarms = fp_rate x ACCEPTED."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `expected_queue(damaged, accepted, recall, fp_rate)`.
- TP (true hits) = `recall * damaged`.
- FP (false alarms) = `fp_rate * accepted`. The false-positive rate is a share of the ACCEPTED panels, FP / (FP + TN), not of all panels.
- Return the tuple `(TP, FP)`. Do not round.
- Expected with recall 0.90 and fp_rate 0.01: 10% prevalence gives `(900, 90)`; 1% gives `(90, 99)`.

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

Each rate multiplies its own class.
</details>

<details><summary>Hint 2</summary>

False alarms can only come from accepted panels.
</details>

### Step 3. Precision of the review queue
Write `queue_precision(tp, fp)`.
- Return `tp / (tp + fp)`: the share of true hits in the review queue.
- Return a fraction, not a percent.
- Expected: (900, 90) gives about `0.909`; (90, 99) gives about `0.476`.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Prevalence and precision"). Write only Step 3.

Context: An inspection model sends panels to a review queue. Its rates are held fixed for an arithmetic comparison: defect recall 0.90 (share of damaged panels reviewed) and a false-positive rate of 0.01 (share of ACCEPTED panels reviewed). Two streams of 10,000 panels differ only in prevalence, the fraction of damaged panels. Step 3 computes the precision: how many of the reviewed panels are really damaged.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def queue_precision(tp, fp):
    """Return TP / (TP + FP), the share of true hits in the review queue."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `queue_precision(tp, fp)`.
- Return `tp / (tp + fp)`: the share of true hits in the review queue.
- Return a fraction, not a percent.
- Expected: (900, 90) gives about `0.909`; (90, 99) gives about `0.476`.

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

The queue is TP + FP.
</details>

<details><summary>Hint 2</summary>

One line is enough.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Fixed rates: defect recall 90%, false-positive rate 1% of accepted panels

prevalence  damaged  accepted     TP     FP  queue  precision
     10.0%     1000      9000    900     90    990      90.9%
      1.0%      100      9900     90     99    189      47.6%

The recall and the false-positive rate did not change. The mix of incoming panels changed.

Your prediction: (not written)
Result at 1% prevalence: precision 47.6%
```
Read the two rows. 10%: TP 900, FP 90, queue 990, precision 90.9%. 1%: TP 90, FP 99, queue 189, precision 47.6%. The recall and the false-positive rate are the same in both rows.

Your prediction and the result: Precision drops to 90 / (90 + 99) = 47.6%. There are fewer damaged panels to find (90 true hits), but more accepted panels that can raise a false alarm (99). More than half of the queue is now false alarms.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that computes the false alarms. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. fp_rate multiplies the accepted panels only. When defects get rarer, there are more accepted panels, so the same rate gives more false alarms.
   </details>

2. What is the difference between the false-positive rate (1%) and the share of false alarms in the queue (52.4% at 1% prevalence)?
   - a) There is none.
   - b) FP / (FP + TN) is a share of the accepted panels. FP / (TP + FP) is a share of the reviewed panels.
   - c) The first is a percent, the second a fraction.
   - d) The second is the recall.

   <details><summary>Answer</summary>

   b) The two divide FP by different groups. A small rate on a very large accepted group can still fill the queue with false alarms.
   </details>

3. Where must precision and workload be measured?
   - a) On a balanced 50 : 50 audit set.
   - b) On a representative class mix, like the operating stream.
   - c) On the training set.
   - d) It does not matter.

   <details><summary>Answer</summary>

   b) Precision depends on prevalence. A balanced diagnostic set can show weaknesses, but its precision need not match the operating stream.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) TP is wrong.
   - b) The false-positive rate is applied to all panels, not to the accepted panels: FP is 100 in both streams instead of 90 and 99.
   - c) Precision becomes a percent.
   - d) The class counts are swapped.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 34: `fp = fp_rate * (damaged + accepted)  # false alarms in the stream`. b) 1% of 10,000 is 100 in both streams. The correct counts are 1% of 9,000 = 90 and 1% of 9,900 = 99. The precision changes a little (90.0% and 47.4%), so the mistake is easy to miss. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Make defects even rarer: set `PREVALENCES = [0.10, 0.001]`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) Nothing, the rates are the same.
- b) The second row: 10 damaged, TP 9, FP 99.9 (printed 100), precision 8.3%.
- c) Both rows change.
- d) Precision rises.

<details><summary>Answer</summary>

b) At 0.1% only 10 panels are damaged and 9 are caught, but 1% of 9,990 accepted panels still gives 99.9 false alarms. About 11 of every 12 reviewed panels are false alarms. The first row does not change.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why does precision fall when defects get rarer, even if the model's rates do not change? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

True hits scale with the number of damaged panels and false alarms scale with the number of accepted panels, so when damaged panels get rarer the true hits shrink while the false alarms grow, and precision falls.

- [ ] I said that true hits depend on the damaged panels.
- [ ] I said that false alarms depend on the accepted panels.
- [ ] I said that the class mix, not the model, changed.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
