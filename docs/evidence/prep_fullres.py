"""Cache the full-resolution ELPV images (300x300) as arrays, in the same order as the lab's labels."""
import pathlib, sys, json
import numpy as np
from PIL import Image

root = pathlib.Path(sys.argv[1])            # .../elpv_dataset/data
rows = [l.split() for l in (root / 'labels.csv').read_text().splitlines() if l.strip()]
ids = np.array([int(pathlib.Path(r[0]).stem.replace('cell', '')) for r in rows])
prob = np.array([float(r[1]) for r in rows]); kind = np.array([r[2] for r in rows])
lab = json.load(open('labels.json'))['rows']
assert [r[0] for r in lab] == ids.tolist(), 'cell order differs from the lab'
assert np.allclose([r[1] for r in lab], np.round(prob, 2), atol=0.01), 'labels differ from the lab'
X300 = np.stack([np.asarray(Image.open(root / r[0]).convert('L')) for r in rows])
print(X300.shape, X300.dtype)
np.save('X300.npy', X300)
X224 = np.stack([np.asarray(Image.fromarray(x).resize((224, 224), Image.LANCZOS)) for x in X300])
np.save('X224.npy', X224)
np.save('prob.npy', prob); np.save('kind.npy', kind); np.save('ids.npy', ids)
print('ok', X224.shape, 'labels', {float(v): int((np.round(prob, 2) == v).sum()) for v in np.unique(np.round(prob, 2))})
