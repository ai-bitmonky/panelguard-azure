# EVIDENCE — measured results (2 Dec 2026)

Data: ELPV 1.0.0.post1, 2,624 EL cell photos (CC BY-NC-SA 4.0), labels: defect = expert score >= 0.5 (4 levels: 0, 0.33, 0.67, 1).
Split: the lab's own — stratified 60/20/20 by cell, seed 42 (1,574 / 525 / 525). **Every threshold and gate is chosen on validation and applied unchanged to the test tray** (525 cells, 164 defects).
Caveats that apply to every row: split is by cell, not module (optimistic); one small test tray; 15.3% of all cells carry an unsure expert score (0.33/0.67).

| model | AUC (test) | accuracy (test) [95% CI] | recall / false alarms at that cut | at the 95%-recall cut from validation: test recall · good cells stopped · accuracy | three lanes with validation gates: auto-pass / person / auto-stop | defects auto-passed | accuracy of automated decisions |
|---|---|---|---|---|---|---|---|
| A. Lab Step 2: SVC on hand-made features, 64 px | 0.868 | 81.9% [78.4–85.0] | 59.8% / 8.0% | 95.7% · 62.3% · 55.8% | 27% / 57% / 16% | 7/164 = 4.3% | 91.1% |
| B1. Lab Step 3: small CNN from scratch, 64 px (PyTorch port of the lab recipe) | 0.872 | 81.0% [77.4–84.1] | 50.0% / 5.0% | 98.2% · 61.8% · 57.0% | 27% / 59% / 14% | 3/164 = 1.8% | 96.3% |
| B2. Lab blend of A and B1 (what lab Steps 5-8 use) | 0.882 | 82.1% [78.6–85.1] | 59.2% / 7.5% | 94.5% · 45.1% · 67.2% | 39% / 43% / 18% | 9/164 = 5.5% | 92.3% |
| C1. Frozen ImageNet resnet18d features at 300 px + logistic regression | 0.892 | 81.5% [78.0–84.6] | 68.9% / 12.7% | 95.7% · 52.6% · 62.5% | 34% / 51% / 15% | 7/164 = 4.3% | 94.5% |
| C2. Pretrained resnet18d fine-tuned at 224 px (8 epochs, CPU) | 0.922 | 85.7% [82.5–88.4] | 71.3% / 7.8% | 94.5% · 41.5% · 69.7% | 42% / 40% / 18% | 9/164 = 5.5% | 96.2% |

Published reference on the same data and label definition: Deitsch et al. 2019 report 82.44% (SVM) and 88.42% (fine-tuned CNN, full resolution) average accuracy.

* C1 judged only on cells with a sure label (score 0 or 1): n=436 (143 defects) · AUC 0.912 · accuracy 84.6% [81.0–87.7] · lanes 41/37/22 · auto-decision accuracy 94.2% · defects auto-passed 4.9%
* C2 judged only on cells with a sure label (score 0 or 1): n=436 (143 defects) · AUC 0.942 · accuracy 87.8% [84.4–90.6] · lanes 44/34/22 · auto-decision accuracy 96.9% · defects auto-passed 4.9%

C2 speed on this sandbox (2 CPU threads, no GPU, PyTorch, two forward passes per image for flip averaging): inference incl. flip-TTA: 66 ms per image on 2 CPU threads

Model A error split on the test tray: 16.7% wrong on sure-label cells (73/436) vs 24.7% wrong on unsure-label cells (22/89).

Reading: the lab's models are ~82% accurate. They reach the 95%-recall target only by stopping 45–62% of good cells (one gate) or by sending 43–59% of all cells to a person (two gates). No number here is a production number: it is one public research dataset with noisy labels.
