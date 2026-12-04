"""Experiment C: what the curriculum actually asks for on Day 5 — a PRETRAINED classifier, fine-tuned, at usable resolution.

  python exp_c_pretrained.py probe     # C1: frozen ImageNet features (300 px) + logistic regression  (minutes on CPU)
  python exp_c_pretrained.py finetune [epochs] [soft]   # C2: fine-tune resnet18d at 224 px

Same split and the same 'choose on validation, report on test' rule as the lab. Weights: timm resnet18d.ra2_in1k / efficientnet_b0.ra_in1k
(downloaded from the timm GitHub release, Apache-2.0)."""
import json, sys, time
import numpy as np
import torch, torch.nn as nn, timm
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from evalkit import lab_split, full_report, show, save

torch.manual_seed(0); np.random.seed(0); torch.set_num_threads(2)
import os
W = os.environ.get('PG_WEIGHTS_DIR', './weights') + '/'   # folder holding the timm weight files named below
prob = np.round(np.load('prob.npy'), 2); kind = np.load('kind.npy')
y = (prob >= 0.5).astype(int); tr, va, te = lab_split(y)
MEAN, STD = 0.449, 0.226          # grey replicated to 3 channels: average of the ImageNet channel stats


def backbone(name, file, num_classes=0):
    m = timm.create_model(name, pretrained=False, num_classes=1000)
    m.load_state_dict(torch.load(W + file, map_location='cpu'))
    m.reset_classifier(num_classes)
    return m.to(memory_format=torch.channels_last)


def batch(Xu8, idx):
    x = torch.from_numpy(Xu8[idx]).float().div_(255).sub_(MEAN).div_(STD)
    return x[:, None].expand(-1, 3, -1, -1).contiguous(memory_format=torch.channels_last)


def sure_report(name, p, tag):
    """Same scores, but judged only on cells where the experts were sure (score 0 or 1)."""
    sv = np.isin(prob[va], (0.0, 1.0)); st = np.isin(prob[te], (0.0, 1.0))
    R = full_report(name + ' — judged on SURE-label cells only', y[va][sv], p[va][sv], y[te][st], p[te][st]); show(R); save(R, f'res_{tag}_sure.json')


mode = sys.argv[1]
if mode == 'probe':
    X = np.load('X300.npy')
    for name, file in [(n, f) for n, f in (('resnet18d', 'resnet18d_ra2-48a79e06.pth'), ('efficientnet_b0', 'efficientnet_b0_ra-3dd342df.pth')) if len(sys.argv) < 3 or sys.argv[2] == n]:
        import os
        if os.path.exists(f'F_{name}.npy'):
            F = np.load(f'F_{name}.npy'); cached = True
        else:
            cached = False
        m = None if cached else backbone(name, file).eval(); t0 = time.time(); F = F if cached else []
        with torch.no_grad():
            for i in ([] if cached else range(0, len(X), 64)):
                idx = np.arange(i, min(i + 64, len(X)))
                xb = batch(X, idx)
                F.append(((m(xb) + m(xb.flip(3))) / 2).numpy())
        if not cached:
            F = np.concatenate(F); np.save(f'F_{name}.npy', F)
        print(f'{name}: features {F.shape} in {time.time() - t0:.0f}s ({len(X) / (time.time() - t0):.1f} img/s incl. flip)', flush=True)
        best = None
        for C in (0.01, 0.03, 0.1, 0.3, 1.0):
            clf = make_pipeline(StandardScaler(), LogisticRegression(C=C, max_iter=3000, class_weight='balanced')).fit(F[tr], y[tr])
            p = clf.predict_proba(F)[:, 1]; a = roc_auc_score(y[va], p[va])
            if best is None or a > best[0]: best = (a, C, p)
        a, C, p = best; np.save(f'p_probe_{name}.npy', p)
        R = full_report(f'C1. Frozen pretrained {name} (300 px) + logistic regression (C={C})', y[va], p[va], y[te], p[te]); show(R); save(R, f'res_c_probe_{name}.json')
        sure_report(f'C1. Frozen pretrained {name}', p, f'c_probe_{name}')

elif mode == 'finetune':
    EPOCHS = int(sys.argv[2]) if len(sys.argv) > 2 else 8
    SOFT = len(sys.argv) > 3 and sys.argv[3] == 'soft'
    tag = 'c_ft_soft' if SOFT else 'c_ft'
    X = np.load('X224.npy')
    m = backbone('resnet18d', 'resnet18d_ra2-48a79e06.pth', num_classes=1)
    head = [p for n, p in m.named_parameters() if n.startswith('fc.')]; body = [p for n, p in m.named_parameters() if not n.startswith('fc.')]
    opt = torch.optim.AdamW([{'params': body, 'lr': 3e-4}, {'params': head, 'lr': 3e-3}], weight_decay=1e-4)
    steps = EPOCHS * ((len(tr) + 31) // 32); sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=[3e-4, 3e-3], total_steps=steps, pct_start=0.15)
    target = torch.tensor(prob if SOFT else y, dtype=torch.float32)         # soft = the expert score itself as the target
    n_def = int(y[tr].sum()); n_ok = len(tr) - n_def
    cw = torch.tensor([len(tr) / (2 * n_ok), len(tr) / (2 * n_def)], dtype=torch.float32)
    yt = torch.tensor(y)

    def predict(idx):
        m.eval(); out = []
        with torch.no_grad():
            for i in range(0, len(idx), 64):
                xb = batch(X, idx[i:i + 64])
                out.append(((torch.sigmoid(m(xb)) + torch.sigmoid(m(xb.flip(3)))) / 2).squeeze(1))
        return torch.cat(out).numpy()

    g = torch.Generator().manual_seed(0); best_auc, best_state, t0 = -1, None, time.time()
    for ep in range(EPOCHS):
        m.train(); perm = np.array(tr)[torch.randperm(len(tr), generator=g).numpy()]
        for i in range(0, len(perm), 32):
            b = perm[i:i + 32]; xb = batch(X, b)
            if torch.rand(1, generator=g) < 0.5: xb = xb.flip(3)
            if torch.rand(1, generator=g) < 0.5: xb = xb.flip(2)
            xb = xb * (1 + 0.2 * (torch.rand(len(b), 1, 1, 1, generator=g) - 0.5))     # mild exposure jitter (physically plausible for EL)
            loss = (nn.functional.binary_cross_entropy_with_logits(m(xb).squeeze(1), target[b], reduction='none') * cw[yt[b]]).mean()
            opt.zero_grad(); loss.backward(); opt.step(); sched.step()
        auc = roc_auc_score(y[va], predict(va))
        if auc > best_auc: best_auc, best_state = auc, {k: v.clone() for k, v in m.state_dict().items()}
        print(f'epoch {ep + 1:2d} val AUC {auc:.4f} (best {best_auc:.4f}) {time.time() - t0:.0f}s', flush=True)
    m.load_state_dict(best_state); torch.save(best_state, f'model_{tag}.pt')
    t1 = time.time(); p = predict(np.arange(len(y))); np.save(f'p_{tag}.npy', p)
    print(f'inference incl. flip-TTA: {1000 * (time.time() - t1) / len(y):.0f} ms per image on 2 CPU threads', flush=True)
    name = 'C2. Fine-tuned pretrained resnet18d (224 px)' + (' — trained on expert scores (soft labels)' if SOFT else '')
    R = full_report(name, y[va], p[va], y[te], p[te]); show(R); save(R, f'res_{tag}.json')
    sure_report(name, p, tag)
    for k in ('mono', 'poly'):
        mv = kind[va] == k; mt = kind[te] == k
        Rk = full_report(f'{name} — {k} only', y[va][mv], p[va][mv], y[te][mt], p[te][mt]); show(Rk); save(Rk, f'res_{tag}_{k}.json')
