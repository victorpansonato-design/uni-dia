"""Before/after proof: JSON points projected by every camera, and the overlay images."""
import json
from pathlib import Path
import cv2
import numpy as np
from scipy.spatial.transform import Rotation
load = lambda p: json.loads(Path(p).read_text(encoding='utf8'))
W = Path('.work/sfm')
old, new = [(load(a), load(b)) for a, b in ((W / 'before-scale-cameras.json', W / 'before-scale-measurements.json'), ('data/cameras.json', 'data/measurements.json'))]
f = new[1]['scale']['factor']

def points(m):
    v, d = m['values'], m['measurements']
    P = [[-x, y, -z] for x in (0, v['W']) for y in (0, v['Y']) for z in (0, v['L'], v['I'], v['J'], v['beamZ'])]
    P += [[0, v['boardY'] + a * v['boardHeight'], -v['boardStart'] - b * v['boardWidth']] for a in (0, 1) for b in (0, 1)]
    for k, e in d.items():
        if k.endswith('.center'): P.append(e['value'])
        if k.endswith('.endpoints'): P += e['value']
    return np.array(P, float)

def project(c, X):
    fo, cx, cy, k1, k2 = c['params']
    d = Rotation.from_quat(c['quaternion']).inv().apply(X - np.array(c['position']))
    u = np.c_[d[:, 0], -d[:, 1]] / -d[:, 2:]
    r = (u * u).sum(1, keepdims=True)
    ok = (-d[:, 2] > .3) & (r[:, 0] < 2.6)
    return u * (1 + k1 * r + k2 * r * r) * fo + [cx, cy], ok

A, B = points(old[1]), points(new[1])
worst = n = 0
for a, b in zip(old[0], new[0], strict=True):
    assert {k: v for k, v in a.items() if k != 'position'} == {k: v for k, v in b.items() if k != 'position'}
    (pa, ok), (pb, _) = project(a, A), project(b, B)
    e = np.linalg.norm(pa - pb, axis=1)[ok]
    n += len(e); worst = max(worst, e.max())
print(len(new[0]), 'cameras', n, 'projections, max shift px', round(float(worst), 4))
bad = 0
for k, m in old[1]['measurements'].items():
    q = new[1]['measurements'][k]
    assert np.allclose(np.array(m['value']) * f, q['value'], atol=6e-6) and m['method'] == q['method'], k
for k, v in old[1]['values'].items():
    assert abs(v * f - new[1]['values'][k]) < 6e-6, k
diff = {p.name: float((cv2.absdiff(cv2.imread(str(p)), cv2.imread(str(W / 'overlay' / p.name))).max(axis=2) > 40).mean()) for p in sorted((W / 'overlay_before').glob('p*.jpg'))}
print(len(diff), 'overlays, worst fraction of changed pixels', max(diff.items(), key=lambda t: t[1]), 'identical', sum(v == 0 for v in diff.values()))
