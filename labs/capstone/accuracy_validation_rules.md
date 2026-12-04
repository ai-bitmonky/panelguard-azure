# Accuracy validation rules (curriculum p.18) with worked sample sizes

## The rules

1. **Definition.** For the primary image-classification case, accuracy = correctly classified images ÷ **all** evaluated images.
2. **Show the population.** Report the evaluation population (which variants, stations, shifts, dates), the class counts, and the
   uncertain / abstained outputs (REVIEW, NO_VERDICT). Do not silently remove difficult samples.
3. **Other tasks, other metrics.** Detection / localisation tasks need their own agreed metrics (e.g. mAP, defect recall); do not
   relabel them as classification accuracy.
4. **Acceptance.** Employees and managers verify **> 95% accuracy on representative held-out project images**, together with the
   agreed defect-miss, false-reject and latency limits.
5. **Uncertainty.** Record sample counts and uncertainty so a small favourable sample is not mistaken for established production
   performance.

PanelGuard reporting set (ADR-003): plain accuracy (REVIEW resolved by a person, reviewer agreement stated) · accuracy of automated
decisions · review rate · defect escape rate · false-reject rate — each with n and a Wilson 95% interval.

Held-out set hygiene: split by module / batch / time (no module in two splits); frozen before the first experiment; touched once for
the final number; representative of the line's variant and shift mix.

## How many images? (computed by `sample_size.py`)

The Wilson score interval for k correct out of n:

    centre = (p + z²/2n) / (1 + z²/n)        half = z · sqrt( p(1-p)/n + z²/4n² ) / (1 + z²/n)        z = 1.96 (95%)
    lower bound = centre − half,  p = k / n

"> 95% accuracy" is shown only when the **lower bound** is above 0.95.

**Table 1 — Wilson 95% lower bound for an observed accuracy p on n held-out images**

| observed p | n = 50 | n = 100 | n = 200 | n = 500 | n = 1000 | n = 2000 | n = 5000 |
|---|---|---|---|---|---|---|---|
| 0.95 | 0.851 | 0.888 | 0.910 | 0.927 | 0.935 | 0.940 | 0.944 |
| 0.96 | 0.865 | 0.902 | 0.923 | 0.939 | 0.946 | 0.950 | 0.954 |
| 0.97 | 0.880 | 0.915 | 0.936 | 0.951 | 0.957 | 0.962 | 0.965 |
| 0.98 | 0.895 | 0.930 | 0.950 | 0.964 | 0.969 | 0.973 | 0.976 |
| 0.99 | 0.911 | 0.946 | 0.964 | 0.977 | 0.982 | 0.985 | 0.987 |

Read it: an observed 95% never proves "> 95%", whatever n is. An observed 97% on 100 images only proves "> 91.5%".

**Table 2 — smallest n so that the lower bound is above 0.95** (observed rate exactly p)

| observed p | smallest n | errors allowed at that n (about) |
|---|---|---|
| 0.96 | 1825 | 73 |
| 0.97 | 457 | 13 |
| 0.98 | 203 | 4 |
| 0.99 | 115 | 1 |

**Table 3 — the zero-failure rule.** With **no** errors in n trials, the error rate is below r at 95% confidence when
(1 − r)ⁿ ≤ 0.05, i.e. n ≥ ln(0.05) / ln(1 − r). The "rule of three" (n ≈ 3 / r) is the quick approximation.

| error-rate limit | n with zero errors (exact, 95%) | rule of three (3/limit) |
|---|---|---|
| 0.050 | 59 | 60 |
| 0.020 | 149 | 150 |
| 0.010 | 299 | 300 |
| 0.005 | 598 | 600 |

Use Table 3 for the **defect escape rate**: n counts *defective* parts, not all parts. Showing escapes below 1% with zero misses
needs 299 defects in the held-out set — plan the data collection for it.

## Worked example (lab numbers, for the method only)

Browser-lab test tray (docs/evidence/EVIDENCE.md): 525 cells, 164 defects. The lab blend is 82.1% accurate. Even a perfect run on that tray
(525 of 525) would give a Wilson lower bound of only about 0.993 for accuracy, but the defect side has only 164 defects: zero escapes
on 164 defects shows an escape rate below about 1.8% (3 / 164), not below 1%. Sample size limits what you may claim.

Run: `python labs/capstone/sample_size.py`
