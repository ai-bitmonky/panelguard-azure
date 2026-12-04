"""Experiment A: reproduce the lab's Step 2 scikit-learn inspector (64x64, features A+B+C, SVC C=3) with the lab's own split.
Also: several label definitions, to show how much of the 'accuracy ceiling' is the label, not the model."""
import json, sys
import numpy as np
from sklearn.decomposition import PCA
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from evalkit import lab_split, full_report, show, save

X = np.load('X64.npy'); rows = json.load(open('labels.json'))['rows']
prob = np.array([r[1] for r in rows]); kind = np.array([r[2] for r in rows])
y = (prob >= 0.5).astype(int)
tr, va, te = lab_split(y)
Xs = X.astype(np.float32) / 255


def line_finder(imgs, box=16, bins=9):
    gx = np.zeros_like(imgs); gy = np.zeros_like(imgs)
    gx[:, :, 1:-1] = imgs[:, :, 2:] - imgs[:, :, :-2]
    gy[:, 1:-1, :] = imgs[:, 2:, :] - imgs[:, :-2, :]
    strength = np.hypot(gx, gy)
    angle = np.minimum((np.arctan2(gy, gx) % np.pi) / np.pi * bins, bins - 1).astype(int)
    n, h, w = imgs.shape; g = h // box
    H = np.stack([np.where(angle == k, strength, 0).reshape(n, g, box, g, box).sum(axis=(2, 4)) for k in range(bins)], axis=-1)
    H /= np.linalg.norm(H, axis=3, keepdims=True) + 1e-3
    return H.reshape(n, -1)


def dark_map(imgs):
    n = len(imgs)
    dark = imgs < imgs.mean(axis=(1, 2), keepdims=True) - 0.15
    return np.hstack([imgs.mean(axis=2), imgs.mean(axis=1), dark.reshape(n, 8, 8, 8, 8).mean(axis=(2, 4)).reshape(n, -1), imgs.std(axis=(1, 2))[:, None]])


def small32(imgs):
    return imgs.reshape(len(imgs), 32, 2, 32, 2).mean(axis=(2, 4)).reshape(len(imgs), -1)


pca = PCA(n_components=40, svd_solver='full', random_state=0).fit(small32(Xs)[tr])
F = np.hstack([line_finder(Xs), dark_map(Xs), pca.transform(small32(Xs))])
svc = Pipeline([('scale', StandardScaler()), ('model', SVC(C=3, probability=True, random_state=0))]).fit(F[tr], y[tr])
p = svc.predict_proba(F)[:, 1]
np.save('p_svc64.npy', p)
R = full_report('A. Lab Step 2 — SVC on hand features, 64x64, all 4 label levels (defect = score >= 0.5)', y[va], p[va], y[te], p[te])
show(R); save(R, 'res_a_svc64.json')

# per cell type on test
for k in ('mono', 'poly'):
    mv = kind[va] == k; mt = kind[te] == k
    Rk = full_report(f'A-{k}. same model, {k} cells only', y[va][mv], p[va][mv], y[te][mt], p[te][mt])
    show(Rk); save(Rk, f'res_a_svc64_{k}.json')

# the test cells where experts were unsure vs sure: how much of the error sits on ambiguous labels?
sure = (prob[te] == 0.0) | (prob[te] == 1.0)
from evalkit import best_acc_threshold
cut = best_acc_threshold(y[va], p[va]); pred = (p[te] >= cut).astype(int)
print(f"errors on test: sure-label cells {int((pred[sure] != y[te][sure]).sum())}/{int(sure.sum())} = {100*(pred[sure] != y[te][sure]).mean():.1f}% | unsure-label cells (0.33/0.67) {int((pred[~sure] != y[te][~sure]).sum())}/{int((~sure).sum())} = {100*(pred[~sure] != y[te][~sure]).mean():.1f}%")
