# Accuracy definitions for PanelGuard (read before you quote any number)

The contract metric (curriculum p.18): **accuracy = correctly classified images ÷ all evaluated images**. Show the
evaluated population, the class counts, and the uncertain / abstained outputs. Never remove difficult images to make
the number look better.

## Four numbers, always together

| number | formula | what it tells you | what it hides |
|---|---|---|---|
| **Plain accuracy** (one cut-off) | (true defects stopped + true good passed) ÷ all images | how often one yes/no answer is right | how many defects are missed when defects are rare |
| **Accuracy of automated decisions** | correct auto-PASS + correct auto-STOP ÷ cells the machine decided alone | how trustworthy the machine is when it acts alone | how many cells it did NOT decide |
| **Review rate** | cells sent to a person (REVIEW + NO_VERDICT) ÷ all images | the human workload the system needs | whether the reviewers are right |
| **Defect escape rate** | defects auto-PASSED ÷ all defects | the misses that reach the customer | nothing: this is the number the client feels |

Add **auto-stop precision** (true defects ÷ cells auto-stopped: the cost of false rejects) and **machine-correct ÷ all
images** (review counted as "not decided") when you compare designs. Every rate gets a 95 % Wilson interval and its
counts, e.g. "escape 7.2 % (6/83), 95 % CI 3.4-14.9 %".

## Why a normal-heavy test set hides misses

Take a line where 2 % of cells are defective. A test set of 1,000 cells has 20 defects.
* A model that calls **every** cell good is right on 980 of 1,000: **98.0 % accuracy** — and misses **every** defect.
* A model that misses 5 of the 20 defects and wrongly stops 10 good cells is right on 985: 98.5 % accuracy, but the
  escape rate is 25 % (5/20, 95 % CI 11-47 %).

Accuracy is dominated by the majority class. So: report class counts, the defect recall (or escape rate) with its
interval, and make sure the test set has enough defects to measure misses at all (the release gate refuses fewer
than 30).

## Why "95 %" needs a definition before it means anything

* 95 % **plain accuracy** can be reached by a model that misses many defects (see above).
* 95 % **defect recall** can be bought by stopping half of the good cells (the browser lab did this; see
  [`docs/evidence/EVIDENCE.md`](../../../docs/evidence/EVIDENCE.md): at the 95 %-recall cut, 41.5-62.3 % of good cells were stopped on the real ELPV test tray).
* 95 % **accuracy of automated decisions** can be bought by sending most cells to a person.

A meaningful acceptance statement names all of them: *"On N representative held-out images (D defects), automated
decisions were X % correct (95 % CI a-b), Y % of cells went to review, the defect escape rate was Z % (95 % CI c-d),
p95 latency was L ms on the target hardware."*

## What it takes to exceed 95 % on a real line (the honest path)

1. A clearly defined decision task and acceptance population (which defects, which sizes, which variants).
2. Labels experts agree on (attribute agreement: kappa >= 0.75, target > 0.90). On ELPV 15.3 % of cells carry an
   unsure expert score ([`docs/evidence/EVIDENCE.md`](../../../docs/evidence/EVIDENCE.md)).
3. Images where the smallest reject-able defect spans enough pixels (resolution, focus, exposure).
4. Leakage-free splits by module / batch / time (M1).
5. A pretrained model fine-tuned at adequate resolution (M2).
6. Calibrated scores with a three-lane policy; report automated accuracy + review rate + escape rate with intervals (M3).
7. Release gates, drift watch and audit sampling of auto-passed parts in production (M4).

No number on data we have not seen should be promised.
