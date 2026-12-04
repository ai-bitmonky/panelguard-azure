"""Experiment B: the lab's Step 3 CNN (4 conv blocks 16/32/64/128, BN, ReLU, MaxPool, GAP, dropout .3, sigmoid) ported to PyTorch,
64x64 input, trained from scratch exactly as the take-home train.py describes (Adam 1e-3, class weights, random flips, best val-AUC epoch).
Then the lab's blend with the Step 2 SVC score (weight picked on validation by false alarms at 95% recall)."""
import json, sys, time
import numpy as np
import torch, torch.nn as nn
from sklearn.metrics import roc_auc_score
from evalkit import lab_split, full_report, show, save, recall_threshold

torch.manual_seed(0); np.random.seed(0); torch.set_num_threads(2)
EPOCHS = int(sys.argv[1]) if len(sys.argv) > 1 else 30
X = np.load('X64.npy').astype(np.float32) / 255
rows = json.load(open('labels.json'))['rows']
prob = np.array([r[1] for r in rows]); y = (prob >= 0.5).astype(int)
tr, va, te = lab_split(y)


def block(i, o):
    return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(), nn.MaxPool2d(2))


net = nn.Sequential(block(1, 16), block(16, 32), block(32, 64), block(64, 128), nn.AdaptiveAvgPool2d(1), nn.Flatten(), nn.Dropout(0.3), nn.Linear(128, 1))
opt = torch.optim.Adam(net.parameters(), 1e-3)
n_def = int(y[tr].sum()); n_ok = len(tr) - n_def
w = torch.tensor([len(tr) / (2 * n_ok), len(tr) / (2 * n_def)], dtype=torch.float32)
Xt = torch.tensor(X[:, None]); yt = torch.tensor(y, dtype=torch.float32)


def predict(idx):
    net.eval(); out = []
    with torch.no_grad():
        for i in range(0, len(idx), 256):
            out.append(torch.sigmoid(net(Xt[idx[i:i + 256]])).squeeze(1))
    return torch.cat(out).numpy()


best_auc, best_state, t0 = -1, None, time.time()
g = torch.Generator().manual_seed(0)
for ep in range(EPOCHS):
    net.train(); perm = torch.tensor(tr)[torch.randperm(len(tr), generator=g)]
    for i in range(0, len(perm), 32):
        b = perm[i:i + 32]; xb = Xt[b]; yb = yt[b]
        if torch.rand(1, generator=g) < 0.5: xb = xb.flip(3)
        if torch.rand(1, generator=g) < 0.5: xb = xb.flip(2)
        loss = (nn.functional.binary_cross_entropy_with_logits(net(xb).squeeze(1), yb, reduction='none') * w[yb.long()]).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    auc = roc_auc_score(y[va], predict(va))
    if auc > best_auc: best_auc, best_state = auc, {k: v.clone() for k, v in net.state_dict().items()}
    print(f'epoch {ep + 1:2d} val AUC {auc:.4f} (best {best_auc:.4f}) {time.time() - t0:.0f}s', flush=True)
net.load_state_dict(best_state)
p_cnn = predict(np.arange(len(y))); np.save('p_cnn64.npy', p_cnn)
R = full_report('B1. Lab Step 3 CNN alone — from scratch, 64x64', y[va], p_cnn[va], y[te], p_cnn[te]); show(R); save(R, 'res_b_cnn64.json')

p_svc = np.load('p_svc64.npy')


def far95(yv, s):
    cut = recall_threshold(yv, s); return float((s[yv == 0] >= cut).mean())


ws = [round(k, 1) for k in np.arange(0, 1.01, 0.1)]
best_w = min(ws, key=lambda k: far95(y[va], k * p_cnn[va] + (1 - k) * p_svc[va]))
p_blend = best_w * p_cnn + (1 - best_w) * p_svc; np.save('p_blend64.npy', p_blend)
R = full_report(f'B2. Lab blend (CNN weight {best_w}) — what the lab ships to Step 5-8', y[va], p_blend[va], y[te], p_blend[te], {'best_w': best_w}); show(R); save(R, 'res_b_blend64.json')
