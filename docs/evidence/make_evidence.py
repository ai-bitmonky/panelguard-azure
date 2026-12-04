import json, os, pathlib
HERE = pathlib.Path(__file__).resolve().parent
RES = HERE / 'results'
rows=[('res_a_svc64.json','A. Lab Step 2: SVC on hand-made features, 64 px'),('res_b_cnn64.json','B1. Lab Step 3: small CNN from scratch, 64 px (PyTorch port of the lab recipe)'),('res_b_blend64.json','B2. Lab blend of A and B1 (what lab Steps 5-8 use)'),('res_c_probe_resnet18d.json','C1. Frozen ImageNet resnet18d features at 300 px + logistic regression'),('res_c_ft.json','C2. Pretrained resnet18d fine-tuned at 224 px (8 epochs, CPU)'),('res_c_ft_soft.json','C3. As C2, trained on the expert scores as soft labels')]
out=["# EVIDENCE — measured results (2 Dec 2026)","","Data: ELPV 1.0.0.post1, 2,624 EL cell photos (CC BY-NC-SA 4.0), labels: defect = expert score >= 0.5 (4 levels: 0, 0.33, 0.67, 1).","Split: the lab's own — stratified 60/20/20 by cell, seed 42 (1,574 / 525 / 525). **Every threshold and gate is chosen on validation and applied unchanged to the test tray** (525 cells, 164 defects).","Caveats that apply to every row: split is by cell, not module (optimistic); one small test tray; 15.3% of all cells carry an unsure expert score (0.33/0.67).","","| model | AUC (test) | accuracy (test) [95% CI] | recall / false alarms at that cut | at the 95%-recall cut from validation: test recall · good cells stopped · accuracy | three lanes with validation gates: auto-pass / person / auto-stop | defects auto-passed | accuracy of automated decisions |","|---|---|---|---|---|---|---|---|"]
for f,name in rows:
    try: R=json.load(open(RES / f))
    except Exception:
        if 'C3' not in name: out.append(f"| {name} | (not run) | | | | | | |")
        continue
    t=R['test_at_best_accuracy_cut(val)']; r=R['test_at_95recall_cut(val)']; L=R['test_lanes(val gates)']
    out.append(f"| {name} | {R['auc_test']:.3f} | {100*t['accuracy']:.1f}% [{100*t['accuracy_ci95'][0]:.1f}–{100*t['accuracy_ci95'][1]:.1f}] | {100*t['recall']:.1f}% / {100*t['false_alarm_rate']:.1f}% | {100*r['recall']:.1f}% · {100*r['false_alarm_rate']:.1f}% · {100*r['accuracy']:.1f}% | {100*L['auto_pass_share']:.0f}% / {100*L['person_share']:.0f}% / {100*L['auto_stop_share']:.0f}% | {L['defects_auto_passed']}/{L['defects']} = {100*L['defect_escape_rate_auto']:.1f}% | {100*L['auto_decision_accuracy']:.1f}% |")
out+=["","Published reference on the same data and label definition: Deitsch et al. 2019 report 82.44% (SVM) and 88.42% (fine-tuned CNN, full resolution) average accuracy.",""]
for f,name in [('res_c_probe_resnet18d_sure.json','C1 judged only on cells with a sure label (score 0 or 1)'),('res_c_ft_sure.json','C2 judged only on cells with a sure label (score 0 or 1)'),('res_c_ft_soft_sure.json','C3 judged only on cells with a sure label')]:
    try:
        R=json.load(open(RES / f)); t=R['test_at_best_accuracy_cut(val)']; L=R['test_lanes(val gates)']
        out.append(f"* {name}: n={R['n_test']} ({R['defects_test']} defects) · AUC {R['auc_test']:.3f} · accuracy {100*t['accuracy']:.1f}% [{100*t['accuracy_ci95'][0]:.1f}–{100*t['accuracy_ci95'][1]:.1f}] · lanes {100*L['auto_pass_share']:.0f}/{100*L['person_share']:.0f}/{100*L['auto_stop_share']:.0f} · auto-decision accuracy {100*L['auto_decision_accuracy']:.1f}% · defects auto-passed {100*L['defect_escape_rate_auto']:.1f}%")
    except Exception: pass
if (RES / 'speed.txt').exists():
    for l in open(RES / 'speed.txt'):
        if l.startswith('inference'): out.append(""); out.append("C2 speed on this sandbox (2 CPU threads, no GPU, PyTorch, two forward passes per image for flip averaging): "+l.strip())
out+=["","Model A error split on the test tray: 16.7% wrong on sure-label cells (73/436) vs 24.7% wrong on unsure-label cells (22/89).","","Reading: the lab's models are ~82% accurate. They reach the 95%-recall target only by stopping 45–62% of good cells (one gate) or by sending 43–59% of all cells to a person (two gates). No number here is a production number: it is one public research dataset with noisy labels."]
open(HERE / 'EVIDENCE.md','w').write('\n'.join(out)+'\n')
print('written')
