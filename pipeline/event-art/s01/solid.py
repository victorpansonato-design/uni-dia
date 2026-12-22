"""BodyParts3D pieces -> one solid with real folds. Run with tools/venv-sfm: solid.py brain heart, then meshes.py -- reduce.

Every piece is filled in a voxel grid, the hollow inside is closed and the surface is read back with surface nets. Each vertex keeps
`s`, how exposed it is: 0 at the bottom of a groove, 1 on a crest. The stand paints it with a ramp, so folds survive a coarse lightmap.
Millimetres, Z up, front -Y, as in the source.
"""
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage as nd

ROOT = Path(__file__).resolve().parents[3]
SRC, OUT = ROOT / ".work/models/_src/stl", ROOT / ".work/models/_solid"
LOBES = {0: "72653 72654 72655 72656 BP51 72661 72662 72701 72702", 1: "72665 72666 72667 72668 72669 72670 BP49 BP50",
         2: "72685 72686 72687 72688 72689 72690 72800 72801 72804 72805 72705 72706", 3: "72975 72976", 4: "67944", 5: "67943 62004",
         6: "72977 72978 72717 72718"}


def points(name, h):
    """Surface samples closer than the voxel size."""
    raw = (SRC / f"{name if name.startswith('BP') else 'FMA' + name}.stl").read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    t = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].astype(np.float32)
    k = np.ceil(np.linalg.norm(t - np.roll(t, 1, 1), axis=2).max(1) / h * 1.4).astype(int).clip(1, 60)
    out = []
    for q in np.unique(k):
        i, j = np.meshgrid(np.arange(q + 1), np.arange(q + 1), indexing="ij")
        w = np.column_stack([i[i + j <= q], j[i + j <= q]]) / q
        a = t[k == q]
        out.append((a[:, None, 0] + w[None, :, :1] * (a[:, None, 1] - a[:, None, 0]) + w[None, :, 1:] * (a[:, None, 2] - a[:, None, 0])).reshape(-1, 3))
    return np.vstack(out)


class Grid:
    def __init__(self, low, high, h):
        self.h, self.low = h, np.asarray(low, float) - 8 * h
        self.shape = tuple(np.ceil((np.asarray(high, float) + 8 * h - self.low) / h).astype(int))
        self.label = np.full(self.shape, -1, np.int8)
        self.axes = np.meshgrid(*(self.low[i] + h * np.arange(self.shape[i], dtype=np.float32) for i in range(3)), indexing="ij", sparse=True)

    def shell(self, p):
        a = np.zeros(self.shape, bool)
        a[tuple(np.round((p - self.low) / self.h).astype(int).T)] = True
        return a

    def fill(self, p):
        """Inside of a closed piece, worked out in its own box."""
        i = np.round((p - self.low) / self.h).astype(int)
        low, high = i.min(0) - 1, i.max(0) + 2
        a = np.zeros(high - low, bool)
        a[tuple((i - low).T)] = True
        out = np.zeros(self.shape, bool)
        out[tuple(slice(*k) for k in zip(low, high))] = nd.binary_fill_holes(a)
        return out

    def near(self, a, r):                                       # millimetres
        return nd.distance_transform_edt(~a) * self.h <= r

    def shrink(self, a, r):
        return nd.distance_transform_edt(a) * self.h > r

    def hull(self, a, r):
        pad = int(r / self.h) + 2                               # the closing needs air around the piece
        big = self.shrink(self.near(np.pad(a, pad), r), r)[(slice(pad, -pad),) * 3]
        return big | nd.binary_fill_holes(a)

    def capsule(self, path, r):
        a = np.zeros(self.shape, bool)
        for p, q in zip(path[:-1], path[1:]):
            p, d = np.array(p, float), np.subtract(q, p).astype(float)
            t = np.clip(sum((self.axes[i] - p[i]) * d[i] for i in range(3)) / (d @ d), 0, 1)
            a |= sum((self.axes[i] - p[i] - t * d[i]) ** 2 for i in range(3)) <= r * r
        return a


def surface(solid):
    """Naive surface nets of a boolean volume, softened under one voxel. Vertices in voxels, quads."""
    f = nd.gaussian_filter(solid.astype(np.float32), .9) - .5
    s = f > 0
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    cut = tuple(n - 1 for n in f.shape)
    view = lambda a, c: a[c[0]:c[0] + cut[0], c[1]:c[1] + cut[1], c[2]:c[2] + cut[2]]
    count = sum(view(s, c).astype(np.int8) for c in corner)
    cell = np.argwhere((count > 0) & (count < 8))
    number = np.full(cut, -1, np.int32)
    number[tuple(cell.T)] = np.arange(len(cell))
    total, hits = np.zeros((len(cell), 3)), np.zeros(len(cell))
    value = {c: f[tuple((cell + c).T)] for c in corner}
    for a in corner:
        for axis in range(3):
            if a[axis]:
                continue
            b = tuple(1 if i == axis else a[i] for i in range(3))
            cross = (value[a] > 0) != (value[b] > 0)
            t = value[a][cross] / (value[a][cross] - value[b][cross])
            p = np.tile(np.array(a, float), (cross.sum(), 1))
            p[:, axis] += t
            total[cross] += p
            hits[cross] += 1
    v = cell + total / hits[:, None]
    quads = []
    for axis in range(3):
        u, w = (axis + 1) % 3, (axis + 2) % 3
        lo, hi = [slice(1, n - 1) for n in f.shape], [slice(1, n - 1) for n in f.shape]
        lo[axis], hi[axis] = slice(0, -1), slice(1, None)
        a, b = s[tuple(lo)], s[tuple(hi)]
        for flip, where in ((False, a & ~b), (True, ~a & b)):
            at = np.argwhere(where) + [0 if i == axis else 1 for i in range(3)]
            e, g = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[w]
            q = np.column_stack([number[tuple((at - x).T)] for x in (e * 0, e, e + g, g)])
            quads.append(q[:, ::-1] if flip else q)
    q = np.vstack(quads)
    return v, q[(q >= 0).all(1)], f


def finish(name, grid, solid, label, scales, **extra):
    part, n = nd.label(solid)
    solid = part == np.bincount(part.ravel())[1:].argmax() + 1
    v, q, _ = surface(solid)
    dense = solid.astype(np.float32)
    soft = nd.gaussian_filter(dense, 1.5)
    n = -np.column_stack([nd.map_coordinates(np.gradient(soft, axis=i), v.T, order=1) for i in range(3)])
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
    s = sum(w * (.5 - nd.map_coordinates(nd.gaussian_filter(dense, r / grid.h), v.T, order=1)) for r, w in scales)
    low, high = np.percentile(s, (5, 80))
    where = nd.distance_transform_edt(label < 0, return_distances=False, return_indices=True)
    near = np.round(v).astype(int)
    g = label[tuple(where[(slice(None), *near.T)])]
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / f"{name}.npz", v=(v * grid.h + grid.low).astype("f4"), n=n.astype("f4"), q=q.astype("i4"),
             s=np.clip((s - low) / (high - low), 0, 1).astype("f4"), g=g.astype("i1"), **extra)
    print(name, grid.shape, len(v), "vertices", np.bincount(g).tolist(), flush=True)


def brain(h=1.):
    parts = [(k, points(i, h)) for k, ids in LOBES.items() for i in ids.split() if (SRC / f"{i if i.startswith('BP') else 'FMA' + i}.stl").exists()]
    every = np.vstack([p for _, p in parts])
    grid = Grid(every.min(0), every.max(0), h)
    solid, cortex = np.zeros(grid.shape, bool), np.zeros(grid.shape, bool)
    for k, p in parts:
        a = grid.fill(p)
        if k < 4:                                               # a little air between neighbours opens the grooves
            a = grid.shrink(a, 1.3)
            cortex |= a
        grid.label[a & ~solid] = k
        solid |= a
    hull = grid.hull(cortex, 15)
    solid |= grid.shrink(hull, 7)
    finish("brain", grid, solid, grid.label, ((2.6, 1.), (5., .8)))


def heart(h=.85):
    body, up, arch = (points(i, h) for i in ("7274", "3736", "3768"))
    grid = Grid(np.minimum(body.min(0), arch.min(0)) - 6, np.maximum(body.max(0), arch.max(0)) + (6, 6, 24), h)
    shell = grid.shell(body)
    muscle = nd.binary_fill_holes(shell | grid.shrink(grid.hull(shell, 11), 3.))
    x, y, z = grid.axes
    aorta = grid.fill(up) | grid.fill(arch)
    for px, py, lean in ((9, -112, -7), (14, -99, 1), (19, -86, 6)):       # branches of the arch
        aorta |= grid.capsule([(px, py, 1326), (px + lean, py + lean * .3, 1356)], 4.6 if lean < 0 else 3.8)
    aorta &= ~(z > 1353)
    front = [(k, np.flatnonzero(muscle[int((27 - grid.low[0]) / h), :, int((k - grid.low[2]) / h)])) for k in (1250, 1260)]
    c = np.array([27, grid.low[1] + max(j[0] for _, j in front) * h + 16, 1252])                     # outflow of the right ventricle
    trunk = [tuple(c), (30, c[1] + 5, 1280), (39, -118, 1298), (42, -100, 1305)]
    print("outflow", c.round(), flush=True)
    lung = grid.capsule(trunk, 11.5) | grid.capsule([trunk[-1], (62, -84, 1311), (74, -78, 1312)], 7.) | grid.capsule([trunk[-1], (4, -90, 1303), (-26, -88, 1300)], 7.)
    lung &= ~grid.near(aorta, .9)
    grid.label[muscle] = 0
    grid.label[np.broadcast_to((x < 2) & (z > 1268), grid.shape) & muscle] = 2          # superior vena cava
    grid.label[lung & ~muscle] = 2
    grid.label[aorta & ~muscle] = 1
    solid = muscle | aorta | lung

    def lay(path):                                              # coronary arteries: front points dropped on the muscle
        out = []
        t = np.linspace(0, 1, len(path))
        for px, pz in zip(*(np.interp(np.linspace(0, 1, 15), t, [p[i] for p in path]) for i in range(2))):
            i, k = int(round((px - grid.low[0]) / h)), int(round((pz - grid.low[2]) / h))
            j = np.flatnonzero(muscle[i, :, k])
            if len(j):
                out.append((px, grid.low[1] + j[0] * h - .3, pz))
        a = np.array(out)
        a[1:-1] = (a[:-2] + 2 * a[1:-1] + a[2:]) / 4
        return a.astype("f4")
    paths = {f"path{i}": lay(p) for i, p in enumerate((
        [(47, 1262), (51, 1245), (50, 1225), (52, 1206), (56, 1193)], [(51, 1243), (60, 1230), (66, 1214)], [(50, 1226), (40, 1212), (36, 1198)],
        [(6, 1262), (4, 1248), (-6, 1232), (-16, 1214), (-20, 1202)], [(-8, 1230), (8, 1218), (22, 1204)]))}
    finish("heart", grid, solid, grid.label, ((3., 1.), (7., .6)), **paths)


for name in sys.argv[1:]:
    {"brain": brain, "heart": heart}[name]()
