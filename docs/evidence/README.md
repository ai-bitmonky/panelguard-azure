# Evidence: what was measured, and how to repeat it

`EVIDENCE.md` is the table of measured results quoted in the labs, the design document and the trainer runbook.
It was produced on 2 December 2026 on the public ELPV dataset (2,624 electroluminescence photos of solar cells,
licence CC BY-NC-SA 4.0 — not included here) with the lab's own split and one rule: every threshold is chosen on
validation and applied unchanged to the test tray.

| File | What it is |
|---|---|
| `EVIDENCE.md` | The results table and how to read it |
| `results/res_*.json` | Raw numbers per model, including intervals and per-lane counts |
| `evalkit.py` | The evaluation rules (split, Wilson interval, cut-offs, two gates, three lanes) |
| `exp_a_svc64.py` | Lab Step 2 re-run: scikit-learn SVC on hand-made features, 64 px |
| `exp_b_cnn64.py` | Lab Step 3 re-run: the small CNN in PyTorch, and the lab's blend |
| `exp_c_pretrained.py` | Pretrained resnet18d: frozen features, then fine-tuned at 224 px |
| `prep_fullres.py` | Caches the full-resolution photos as arrays |
| `make_evidence.py` | Builds `EVIDENCE.md` from the result files |

To repeat: download ELPV yourself (`scripts/get_elpv.py` explains the licence), adjust the paths at the top of the
scripts (they point at the folders used on the day), run A, B, C in that order, then `make_evidence.py`.
The fine-tuning run took about 19 minutes on 2 CPU cores; on a GPU it takes a few minutes.

These numbers describe one research dataset with noisy labels. They are not a forecast for any production line.
