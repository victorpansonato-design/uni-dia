"""BodyParts3D pieces -> light, watertight meshes for the stands. Run with Blender: -b --python meshes.py -- brain heart torso

Brain and heart come from solid.py (run it first), here they only lose triangles.

Source: BodyParts3D, (c) The Database Center for Life Science, CC BY 4.0. STL files in .work/models/_src/stl, millimetres, Z up, front -Y.
Output npz in metres, visitor's frame: x to his right, y up, z towards him; v, n (vertices, normals), f (triangles), g (group per triangle).
"""
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.kdtree import KDTree

ROOT = Path(__file__).resolve().parents[3]
SRC = ROOT / ".work/models/_src/stl"


def read(name):
    raw = (SRC / f"{name if name.startswith('BP') else 'FMA' + name}.stl").read_bytes()
    n = int(np.frombuffer(raw, "<u4", 1, 80)[0])
    t = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]), n, 84)["v"].astype(float)
    return t


def mesh(tris):
    key, index = np.unique(np.round(tris.reshape(-1, 3), 3), axis=0, return_inverse=True)
    f = index.reshape(-1, 3)
    f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    me = bpy.data.meshes.new("m")
    me.from_pydata(key, [], f.tolist())
    o = bpy.data.objects.new("m", me)
    bpy.context.scene.collection.objects.link(o)
    return o


def apply(o, kind, **kw):
    m = o.modifiers.new("x", kind)
    for k, v in kw.items():
        setattr(m, k, v)
    with bpy.context.temp_override(active_object=o, object=o):
        bpy.ops.object.modifier_apply(modifier="x")


def largest(o):
    me = o.data
    n = len(me.vertices)
    e = np.empty(len(me.edges) * 2, int)
    me.edges.foreach_get("vertices", e)
    e = e.reshape(-1, 2)
    label = np.arange(n)
    while True:
        low = np.minimum(label[e[:, 0]], label[e[:, 1]])
        new = label.copy()
        np.minimum.at(new, e[:, 0], low)
        np.minimum.at(new, e[:, 1], low)
        new = new[new]
        if (new == label).all():
            break
        label = new
    keep = label == np.bincount(label).argmax()
    f = np.array([p.vertices[:] for p in me.polygons if len(p.vertices) == 4 or len(p.vertices) == 3], dtype=object)
    v = np.empty(n * 3)
    me.vertices.foreach_get("co", v)
    f = [list(p) for p in f if keep[p[0]]]
    m2 = bpy.data.meshes.new("k")
    remap = np.cumsum(keep) - 1
    m2.from_pydata(v.reshape(-1, 3)[keep], [], [[int(remap[i]) for i in p] for p in f])
    o.data = m2


def save(o, path, size, groups=None, axis=1):
    me = o.data
    me.calc_loop_triangles()
    v = np.array([p.co for p in me.vertices])
    n = np.array([p.normal for p in me.vertices])
    f = np.array([t.vertices[:] for t in me.loop_triangles])
    g = np.zeros(len(f), int)
    if groups:
        tree = KDTree(sum(len(p) for _, p in groups))
        i = 0
        for k, p in groups:
            for q in p:
                tree.insert(q, k)
        tree.balance()
        g = np.array([tree.find(c)[1] for c in v[f].mean(1)])
    turn = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    v, n = v @ turn.T, n @ turn.T
    low, high = v.min(0), v.max(0)
    v = (v - [(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2]) * (size / (high - low)[axis])
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(path, v=v.astype("f4"), n=n.astype("f4"), f=f.astype("i4"), g=g.astype("i1"))
    print("SAVED", path.name, len(f), (high - low).round(0).tolist(), np.bincount(g).tolist(), flush=True)


def reduce(name, faces, path, size, axis=1, rim=None):
    """Fewer triangles; normals, exposure `s` and group come from the dense surface."""
    d = np.load(ROOT / f".work/models/_solid/{name}.npz")
    me = bpy.data.meshes.new("m")
    me.from_pydata(d["v"], [], d["q"].tolist())
    o = bpy.data.objects.new("m", me)
    bpy.context.scene.collection.objects.link(o)
    apply(o, "DECIMATE", ratio=faces / (len(me.polygons) * 2))
    me = o.data
    me.calc_loop_triangles()
    v, f = np.array([p.co for p in me.vertices]), np.array([t.vertices[:] for t in me.loop_triangles])
    tree = KDTree(len(d["v"]))
    for i, p in enumerate(d["v"]):
        tree.insert(p, i)
    tree.balance()
    near = np.array([[i for _, i, _ in tree.find_n(p, 6)] for p in v])
    n = d["n"][near].mean(1)
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    g = d["g"][[tree.find(c)[1] for c in v[f].mean(1)]]
    if rim:                                                     # straight edge where the vein meets the muscle
        edge = np.intersect1d(f[g == 0], f[g == 2])
        edge = edge[(abs(v[edge, 2] - rim) < 11) & (v[edge, 0] < 3)]
        v[edge, 2] = rim
    s = d["s"][near].mean(1)
    way = v - v.mean(0)
    outer = (n * way).sum(1) > .45 * np.linalg.norm(way, axis=1)
    s = np.interp(s, np.quantile(s[outer], np.linspace(.03, .97, 30)), np.linspace(0, 1, 30))    # ramp spread over what the visitor sees
    turn = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)
    v, n = v @ turn.T, n @ turn.T
    low, high = v.min(0), v.max(0)
    k, base = size / (high - low)[axis], np.array([(low[0] + high[0]) / 2, low[1], (low[2] + high[2]) / 2])
    paths = {key: ((d[key] @ turn.T - base) * k).astype("f4") for key in d.files if key.startswith("path")}
    np.savez_compressed(path, v=((v - base) * k).astype("f4"), n=n.astype("f4"), f=f.astype("i4"), g=g.astype("i1"), s=s.astype("f4"), **paths)
    print("SAVED", path.name, len(f), (high - low).round(0).tolist(), np.bincount(g).tolist(), flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
wanted = sys.argv[sys.argv.index("--") + 1:]
if "brain" in wanted:
    reduce("brain", 13900, ROOT / "assets/event/s01/brain.npz", .30, 2)
if "heart" in wanted:
    reduce("heart", 4400, ROOT / "assets/event/s03/heart.npz", .19, rim=1268)
if "torso" in wanted:
    t = read("7163")
    c = t.mean(1)
    top = c[:, 2].max()
    low, high = top - .235 * 1000, 0
    print("skin", t.reshape(-1, 3).min(0), t.reshape(-1, 3).max(0), flush=True)
    keep = (c[:, 2] < top - 205) & (c[:, 2] > top - 800) & (abs(c[:, 0] - np.median(c[:, 0])) < 215)
    o = mesh(t[keep])
    apply(o, "REMESH", mode="VOXEL", voxel_size=4.)
    largest(o)
    apply(o, "SMOOTH", factor=.5, iterations=3)
    apply(o, "DECIMATE", ratio=min(1, 9000 / (len(o.data.polygons) * 2)))
    save(o, ROOT / "assets/event/s03/torso.npz", .56)
