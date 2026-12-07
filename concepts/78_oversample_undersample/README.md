# Repeat rare records or use fewer common records

The training pool has 990 accepted and 10 damaged physical panels. Random oversampling repeats damaged records until there are 990 damaged entries: 1,980 entries, but still only 10 distinct damaged panels. Random undersampling keeps 10 of the 990 accepted records: 20 entries. You write both, with a fixed seed, and count the distinct panels.

Time: 7 to 8 minutes. The same card is in the browser page `concepts/cards.html`.

## Files
- `starter.py`: your file. Write each step inside its `# STEP n` ... `# END STEP n` part.
- `checks.py`: the automatic checks. Run `python checks.py`, or open the Testing panel in VS Code (each step is one test). Do not change this file.
- `buggy.py`: for the part "Find the bug". Open it only when you get there.
- `solutions/solution.py`: the reference solution. Open it only after you finish the card.

## Words used in this card
- **Entry**: one row in the training list. Several entries can come from the same physical panel.
- **Random oversampling**: repeat records of the rare class, drawn with replacement, until the classes have equal entries.
- **Random undersampling**: keep a random subset of the common class, drawn without replacement.
- **Seed**: a fixed start value of the random generator. The same seed gives the same draws in every run.

## 1. Predict (before you write code)
The 10 damaged panels D01-D10 are oversampled with replacement until there are 990 damaged entries. How many DISTINCT damaged panels are in these 990 entries?

- `"10"`
- `"980"`
- `"990"`

Write your answer into `starter.py`, for example `MY_PREDICTION = "10"`. The program prints it at the end, next to the result.

## 2. Build
For each step, choose one way:
- **Type it yourself**: write the function in its `# STEP n` part of `starter.py`.
- **Ask Copilot**: open Copilot Chat (Ctrl+Alt+I). Choose the agent **concept-coach**, or use plain Copilot Chat. Paste the prompt of the step. Read the code and answer the coach's question before you use the code.

After each step, run the checks:
```bash
cd concepts/78_oversample_undersample
python checks.py
```
A failed check says what is wrong. It does not show the code.

### Step 1. Random oversampling: repeat damaged records
Write `oversample(minority, target, rng)`.
- `minority` is a list of records (dicts with `id` and `label`). `rng` is a `random.Random` object.
- If `target` is smaller than `len(minority)`, raise `ValueError`.
- Start a new list with every original record once, in the original order.
- Then append `rng.choice(minority)` until the list has `target` entries. Call `rng.choice` once for each new entry, so that the checks can reproduce your result.
- Use the `rng` parameter. Do not call `random.choice` directly and do not make a new generator.
- Expected for the 10 damaged records and target 990: 990 entries.

<details><summary>Prompt for Copilot (Step 1)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Oversampling and undersampling"). Write only Step 1.

Context: A training pool for metal-panel inspection has 990 accepted and 10 damaged physical panels. Each record is a dict {"id": ..., "label": 0 or 1}. The physical panels were already split into train, validation and test; resampling happens only inside training. A random.Random object with a fixed seed is passed in as rng. Step 1 oversamples the rare damaged class: records are drawn with replacement until both classes have the same number of entries.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def oversample(minority, target, rng):
    """Return a new list of `target` entries: every original once, then rng.choice(minority) until full."""
    raise NotImplementedError("Step 1")
```

Spec for Step 1:
Write `oversample(minority, target, rng)`.
- `minority` is a list of records (dicts with `id` and `label`). `rng` is a `random.Random` object.
- If `target` is smaller than `len(minority)`, raise `ValueError`.
- Start a new list with every original record once, in the original order.
- Then append `rng.choice(minority)` until the list has `target` entries. Call `rng.choice` once for each new entry, so that the checks can reproduce your result.
- Use the `rng` parameter. Do not call `random.choice` directly and do not make a new generator.
- Expected for the 10 damaged records and target 990: 990 entries.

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

First copy the originals into a new list. Then the input list stays unchanged.
</details>

<details><summary>Hint 2</summary>

A while loop that runs until the list has target entries can append one random choice per pass.
</details>

### Step 2. Random undersampling: keep fewer accepted records
Write `undersample(majority, size, rng)`.
- Return `size` records chosen at random WITHOUT replacement: no record twice.
- Use `rng.sample(majority, size)`. Do not use `rng.choices`: it draws with replacement.
- Expected for the 990 accepted records and size 10: 10 different accepted records.

<details><summary>Prompt for Copilot (Step 2)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Oversampling and undersampling"). Write only Step 2.

Context: A training pool for metal-panel inspection has 990 accepted and 10 damaged physical panels. Each record is a dict {"id": ..., "label": 0 or 1}. The physical panels were already split into train, validation and test; resampling happens only inside training. A random.Random object with a fixed seed is passed in as rng. Step 2 undersamples the common accepted class: a random subset is kept for this training run.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def undersample(majority, size, rng):
    """Return `size` records chosen at random WITHOUT replacement (no record twice)."""
    raise NotImplementedError("Step 2")
```

Spec for Step 2:
Write `undersample(majority, size, rng)`.
- Return `size` records chosen at random WITHOUT replacement: no record twice.
- Use `rng.sample(majority, size)`. Do not use `rng.choices`: it draws with replacement.
- Expected for the 990 accepted records and size 10: 10 different accepted records.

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

One line is enough. The spec names the method of rng that draws without replacement.
</details>

<details><summary>Hint 2</summary>

sample = without replacement, choices = with replacement.
</details>

### Step 3. Count distinct physical panels, not entries
Write `distinct_panels(entries)`.
- Return the number of different `id` values among the entries.
- A repeated record is the same physical panel: it counts once.
- Expected after oversampling: 990 damaged entries but `10` distinct damaged panels.

<details><summary>Prompt for Copilot (Step 3)</summary>

````text
I am doing a small Python exercise in the file starter.py ("Oversampling and undersampling"). Write only Step 3.

Context: A training pool for metal-panel inspection has 990 accepted and 10 damaged physical panels. Each record is a dict {"id": ..., "label": 0 or 1}. The physical panels were already split into train, validation and test; resampling happens only inside training. A random.Random object with a fixed seed is passed in as rng. Step 3 counts how many independent physical panels the entries really contain.

Fill in this function. Keep the name and the parameters exactly as they are:

```python
def distinct_panels(entries):
    """Return the number of different physical panel ids among the entries."""
    raise NotImplementedError("Step 3")
```

Spec for Step 3:
Write `distinct_panels(entries)`.
- Return the number of different `id` values among the entries.
- A repeated record is the same physical panel: it counts once.
- Expected after oversampling: 990 damaged entries but `10` distinct damaged panels.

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

A set keeps each value only once.
</details>

<details><summary>Hint 2</summary>

Collect the ids in a set, then count the set.
</details>

## 3. Prove
`python checks.py` must show that all steps pass. Then run the program:
```bash
python starter.py
```
The output must look like this (your prediction line shows your own answer):
```text
Training pool: 990 accepted + 10 damaged physical panels

Random oversampling (damaged records repeated with replacement)
  entries: 990 accepted + 990 damaged = 1980
  distinct damaged panels: 10
  entries per damaged id: D01 102, D02 110, D03 94, D04 108, D05 104, D06 89, D07 97, D08 107, D09 109, D10 70

Random undersampling (accepted records, without replacement)
  entries: 10 accepted + 10 damaged = 20
  distinct accepted panels kept: 10; not used in this run: 980
  kept: A050, A075, A097, A155, A332, A405, A549, A667, A841, A971

Your prediction: (not written)
Result: 990 damaged entries, 10 distinct damaged panels
```
Read the output. Oversampling: 990 + 990 = 1,980 entries, 10 distinct damaged panels; the line 'entries per damaged id' shows that the repetitions per id differ. Undersampling: 10 + 10 = 20 entries; 980 accepted panels are not used in this run.

Your prediction and the result: 10. Oversampling repeats the same 10 records; it observes no new crack. 980 entries are copies. Each id appears a different number of times, because the copies are drawn at random.

## 4. Review: questions about your own code
Copilot can write code. Only you can check that you understand it. Answer these about the code in your `starter.py`.

1. Find the line in Step 2 that draws without replacement. Write down its line number.

   <details><summary>Answer</summary>

   In Step 2. rng.sample never returns a record twice. rng.choices could, and then fewer than 10 distinct accepted panels would be kept.
   </details>

2. Can undersampling remove useful information?
   - a) No, the accepted panels are all the same.
   - b) Yes. It can drop important normal finishes or borderline accepted panels from this run.
   - c) No, because it keeps 10 panels.
   - d) Yes, it removes damaged panels.

   <details><summary>Answer</summary>

   b) Undersampling is smaller and faster, but 980 accepted panels are not seen in this run, and some of them may be the hard cases.
   </details>

3. When may you oversample?
   - a) Before the split, so that every split has more defects.
   - b) After the split by physical panel, inside the training split only (and inside each training fold of cross-validation).
   - c) On the test set, to make the test balanced.
   - d) At any time.

   <details><summary>Answer</summary>

   b) Copies of one panel in training and in validation or test would leak information. Validation and test must stay as they are, with their real class mix.
   </details>

### Find the bug
This is a complete version of the same program, written by an AI assistant. It runs without an error. It has one mistake. You can run it and compare its output with yours. Open `buggy.py`.

1. Find the line with the mistake. Write down its line number.
2. What does this mistake break?
   - a) Oversampling keeps too few entries.
   - b) Undersampling draws WITH replacement, so the same accepted panel can be kept twice.
   - c) The seed is ignored.
   - d) distinct_panels counts entries.
3. Confirm it with the checks: `python checks.py buggy.py`.

<details><summary>Answer</summary>

Line 39: `return rng.choices(majority, k=size)  # random subset`. b) rng.choices draws with replacement. With 10 draws from 990 records a repeat is rare, so the output often looks correct, but the method is wrong, and the kept records differ from rng.sample. The check of Step 2 finds it.
</details>

## 5. Change one thing and compare
Use a different seed: set `SEED = 8`. Then run the program again.

1. Before the change, save the output: `python starter.py > before.txt`
2. Make the change in `starter.py`.
3. Save the new output: `python starter.py > after.txt`
4. Compare the two outputs side by side in VS Code: `code --diff before.txt after.txt`

Compare the two outputs. What changed?
- a) The number of entries.
- b) Only which records were drawn: the repetitions per damaged id and the kept accepted ids. The counts 1,980 / 10 / 20 stay the same.
- c) The number of distinct damaged panels.
- d) Nothing.

<details><summary>Answer</summary>

b) A different seed gives different random draws. The sizes are fixed by the method, and the number of distinct damaged panels stays 10, because no new panel was observed. Fix the seed when you compare methods, so that a difference comes from the method and not from the draw.
</details>

Then put the old value back.

## 6. Explain it in your own words
Why are 990 oversampled damaged entries not 990 independent defects? Answer in one sentence.

Write your sentence first. Then open the model answer and check your sentence.

<details><summary>Model answer and self-check</summary>

Oversampling only repeats the 10 damaged records that were observed, so the 990 entries contain the same 10 physical panels many times and add more defect exposures during learning, not new evidence about other defects.

- [ ] I said that the entries are copies of the same 10 panels.
- [ ] I said that no new defect is observed.
- [ ] I said what oversampling does add: more exposures of the rare class during training.
</details>

## Finished
Compare your file with `solutions/solution.py`. Different code can be right: the checks decide.

<!-- Generated by concepts/build_cards.py from card.json. Do not edit by hand. -->
