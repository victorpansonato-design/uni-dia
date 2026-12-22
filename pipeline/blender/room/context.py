"""Shared build context. Every coordinate here is in project metres (Y up); conversion to Blender happens on output.

Quick reference for module authors (`build(ctx)` is the only thing a module must export):

    ctx.v["W"], ctx.m["windowPier.I.width"], ctx.inv["bin"], ctx.spec     data, read on every run
    ctx.d["tray.size"]                                                    sizes from room/details.json, with their source
    ctx.width, ctx.length, ctx.ceiling(x, z)                              envelope; ceiling() follows slope and step
    ctx.p(x, y, z)                                                        project metres -> Blender Vector
    ctx.material(name, color=None, roughness=.5, metallic=0, ...)         texture folder, else inventory colour, else color=
    ctx.graphic(name), ctx.graphic_size(name)                             artwork material (alpha aware) and (w, h) in metres

    obj = ctx.box("Lid", center, size, material, bevel=.004)              also rotation=(rx, ry, rz) in degrees or a 3x3
    obj = ctx.tube("Pipe", a, b, radius, material, sides=16)
    obj = ctx.sweep("Cable", points, radius, material, sides=8)           or profile=[(x, y), ...] instead of radius
    obj = ctx.decal("Seal", center, right, up, material, size=None)       UV 0..1, faces cross(right, up)
    ctx.add(obj, "props", "prop", lightmap="props", emissive=False)

    b = ctx.batch("Socket")        accumulate many primitives in one mesh, one draw call per material:
    b.box(...); b.tube(...); b.sweep(...); b.decal(...); b.lathe(...); b.mesh(...)      same arguments, without the name
    ctx.add(b.object(), "props", "prop", lightmap="props")
    b = ctx.shared("Trim", "shell", "wall", "shell")     the same, one object across modules; do not call object() on it
    ctx.join("Bin", [obj, obj])    joins ready objects, keeping normals, UVs and materials
"""
import json
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Euler, Vector

from .rows import refine
from .trace import Marks, details

ROOT = Path(__file__).resolve().parents[3]
COLLECTIONS = ("shell", "ceiling", "facade", "windows", "props", "loose", "corridor", "exterior")
SURFACES = ("floor", "wall", "glass", "blind", "ceiling", "prop")
LIGHTMAPS = (None, "shell", "ceiling", "fittings", "props", "corridor", "joinery", "shades")
CHAMFER_FROM = .015                                # metres; a thinner box gets no chamfer, it would only cost atlas area
# Textures that are one picture of a whole room plane.
WHOLE = ("floor", "ceiling", "brick", "wall")
# Surface folders whose fallback colour lives under another inventory id.
INVENTORY_COLOR = {"brick": "brickwork", "wall": "white-wall", "ceiling": "ceiling-panels", "olive": "window-piers",
                   "blind": "solar-shades", "shade": "entrance-shades", "corridor-brick": "corridor",
                   "corridor-floor": "floor"}


def linear(rgb):
    c = np.asarray(rgb, float)
    if c.max() > 1:
        c = c / 255
    return np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4)


def unit(v):
    v = np.asarray(v, float)
    return v / max(np.linalg.norm(v), 1e-12)


def rotation(value):
    if value is None:
        return np.eye(3)
    if np.shape(value) == (3, 3):
        return np.asarray(value, float)
    return np.array(Euler([math.radians(a) for a in value]).to_matrix())


def fillet(points, radius, segments=6, closed=False):
    """Round the corners of a polyline (2D or 3D) with arcs."""
    pts = [np.asarray(p, float) for p in points]
    out = [] if closed else [pts[0]]
    for i in range(0 if closed else 1, len(pts) if closed else len(pts) - 1):
        prev, here, after = pts[i - 1], pts[i], pts[(i + 1) % len(pts)]
        a, b = prev - here, after - here
        la, lb = np.linalg.norm(a), np.linalg.norm(b)
        cos = np.clip(a @ b / (la * lb), -1, 1)
        if cos < -.9999 or radius <= 0:
            out.append(here)
            continue
        half = math.acos(cos) / 2
        cut = min(radius / math.tan(half), la * .499, lb * .499)
        r = cut * math.tan(half)
        a, b = a / la, b / lb
        center = here + unit(a + b) * r / math.sin(half)
        start, end = here + a * cut - center, here + b * cut - center
        angle = math.acos(np.clip(start @ end / (r * r), -1, 1))
        for t in np.linspace(0, 1, segments + 1):
            out.append(center + (math.sin((1 - t) * angle) * start + math.sin(t * angle) * end) / math.sin(angle))
    if not closed:
        out.append(pts[-1])
    return np.array(out)


def sag(a, b, drop, count=12):
    """Loose cable between two points: a parabola hanging by `drop` at the middle."""
    t = np.linspace(0, 1, count)[:, None]
    line = (1 - t) * np.asarray(a, float) + t * np.asarray(b, float)
    line[:, 1] -= (4 * t * (1 - t))[:, 0] * drop
    return line


class Batch:
    """Mesh accumulator. Vertices carry explicit normals, so chamfers shade as rounded edges."""

    def __init__(self, ctx, name):
        self.ctx, self.name = ctx, name
        self.verts, self.normals, self.faces, self.uvs, self.slots, self.mats = [], [], [], [], [], []
        self.count = 0

    def slot(self, material):
        if isinstance(material, str):
            material = self.ctx.material(material)
        if material not in self.mats:
            self.mats.append(material)
        return self.mats.index(material)

    def mesh(self, verts, normals, faces, material, uvs=None):
        """Raw geometry. `uvs` is per vertex; without it each face is box-projected, one repeat per tile of the texture."""
        verts = np.asarray(verts, float).reshape(-1, 3)
        slot = self.slot(material)
        faces = [list(face) for face in faces]
        if uvs is None and self.mats[slot].name in WHOLE:
            uvs = self.ctx.uv(self.mats[slot].name, verts, None)
        normals = np.asarray(normals, float).reshape(-1, 3)
        flat = np.concatenate(faces).astype(int)
        out = np.empty((len(flat), 2))
        sizes = np.array([len(f) for f in faces])
        starts = np.concatenate([[0], sizes.cumsum()[:-1]])
        for k in set(sizes.tolist()):
            at = starts[sizes == k][:, None] + np.arange(k)
            pts = verts[flat[at]]
            fan = pts[:, 1:] - pts[:, :1]
            facing = np.cross(fan[:, :-1], fan[:, 1:]).sum(axis=1)
            # The normals say which side is visible; the winding follows them.
            turned = np.einsum("fi,fi->f", facing, normals[flat[at]].sum(axis=1)) < 0
            flat[at[turned]] = flat[at[turned][:, ::-1]]
            for i in np.flatnonzero(sizes == k)[turned]:
                faces[i].reverse()
            if uvs is None:
                pts[turned] = pts[turned][:, ::-1]
                facing[turned] *= -1
                out[at] = project(pts, facing[:, None])
        if uvs is None:
            out /= self.ctx.tile(self.mats[slot].name)
        else:
            out = np.asarray(uvs, float).reshape(-1, 2)[flat]
        self.uvs.append(out)
        self.faces.extend([[i + self.count for i in face] for face in faces])
        self.slots.extend([slot] * len(faces))
        self.verts.append(verts)
        self.normals.append(normals)
        self.count += len(verts)
        return self

    def box(self, center, size, material, bevel=.003, rotation=None, skip=""):
        """Chamfered box. `skip` drops hidden faces, e.g. "-x+y"."""
        c, h, r = np.asarray(center, float), np.abs(np.asarray(size, float)) / 2, rotation_matrix(rotation)
        bevel = min(bevel, h.min() * .49) if h.min() * 2 >= CHAMFER_FROM else 0
        skipped = {skip[i:i + 2] for i in range(0, len(skip), 2)}
        verts, normals, index = [], [], {}
        for axis in range(3):
            for sign in (-1, 1):
                others = [a for a in range(3) if a != axis]
                for s0 in (-1, 1):
                    for s1 in (-1, 1):
                        s = np.zeros(3)
                        s[axis], s[others[0]], s[others[1]] = sign, s0, s1
                        p = s * (h - bevel)
                        p[axis] = sign * h[axis]
                        for o in others:           # no chamfer, and no gap, towards a dropped face
                            if "-+"[int(s[o] > 0)] + "xyz"[o] in skipped:
                                p[o] = s[o] * h[o]
                        n = np.zeros(3)
                        n[axis] = sign
                        index[axis, tuple(s)] = len(verts)
                        verts.append(p)
                        normals.append(n)
        faces = []

        def put(loop):
            pts = np.array([verts[i] for i in loop])
            n = np.cross(pts[1] - pts[0], pts[2] - pts[0])
            faces.append(loop if n @ pts.mean(axis=0) > 0 else loop[::-1])

        for axis in range(3):
            u, v = [a for a in range(3) if a != axis]
            for sign in (-1, 1):
                if "-+"[sign > 0] + "xyz"[axis] in skipped:
                    continue
                loop = []
                for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    s = [0, 0, 0]
                    s[axis], s[u], s[v] = sign, su, sv
                    loop.append(index[axis, tuple(map(float, s))])
                put(loop)
        if bevel > 0:
            def hidden(s, axes):
                return any("-+"[s[a] > 0] + "xyz"[a] in skipped for a in axes)
            for along in range(3):
                u, v = [a for a in range(3) if a != along]
                for su in (-1., 1.):
                    for sv in (-1., 1.):
                        s = [0., 0., 0.]
                        s[u], s[v] = su, sv
                        if hidden(s, (u, v)):
                            continue
                        lo, hi = list(s), list(s)
                        lo[along], hi[along] = -1., 1.
                        put([index[u, tuple(lo)], index[u, tuple(hi)], index[v, tuple(hi)], index[v, tuple(lo)]])
            for sx in (-1., 1.):
                for sy in (-1., 1.):
                    for sz in (-1., 1.):
                        if not hidden((sx, sy, sz), (0, 1, 2)):
                            put([index[a, (sx, sy, sz)] for a in range(3)])
        used = sorted({i for f in faces for i in f})
        remap = {old: new for new, old in enumerate(used)}
        verts, normals = np.array(verts)[used], np.array(normals)[used]
        return self.mesh(verts @ r.T + c, normals @ r.T, [[remap[i] for i in f] for f in faces], material)

    def span(self, lo, hi, material, bevel=.003, skip=""):
        """Box given by two opposite corners."""
        lo, hi = np.asarray(lo, float), np.asarray(hi, float)
        return self.box((lo + hi) / 2, hi - lo, material, bevel, skip=skip)

    def tube(self, a, b, radius, material, sides=16, caps=True, bevel=0):
        a, b = np.asarray(a, float), np.asarray(b, float)
        if bevel:
            d = unit(b - a)
            k = np.linalg.norm(b - a)
            return self.lathe(a, d, [(0, 0), (radius - bevel, 0), (radius, bevel), (radius, k - bevel),
                                     (radius - bevel, k), (0, k)], material, sides)
        return self.sweep([a, b], radius, material, sides, caps=caps)

    def sweep(self, points, radius=None, material=None, sides=8, profile=None, closed=False, caps=True, up=None,
              smooth=False):
        """Run a circle (radius) or a counter-clockwise 2D polygon (profile) along a polyline.

        Profile x points to cross(tangent, up) and y to `up`. Sharp profile edges stay sharp unless smooth=True.
        """
        pts = np.asarray(points, float)
        n = len(pts)
        tangent = np.array([unit(unit(pts[(i + 1) % n] - pts[i] if closed or i < n - 1 else pts[i] - pts[i - 1]) +
                                 unit(pts[i] - pts[i - 1] if closed or i else pts[1] - pts[0])) for i in range(n)])
        ref = np.asarray(up, float) if up is not None else (
            np.array([0., 1, 0]) if abs(tangent[0][1]) < .9 else np.array([1., 0, 0]))
        if profile is None:
            t = np.arange(sides) * 2 * math.pi / sides
            ring = np.column_stack([np.cos(t), np.sin(t)])
            shape, shape_n = ring * radius, ring
            edges = [(i, (i + 1) % sides) for i in range(sides)]
        else:
            shape = np.asarray(profile, float)
            k = len(shape)
            nxt = np.roll(shape, -1, axis=0) - shape
            nxt = np.column_stack([nxt[:, 1], -nxt[:, 0]])
            nxt /= np.maximum(np.linalg.norm(nxt, axis=1, keepdims=True), 1e-12)
            if smooth:
                shape_n = nxt + np.roll(nxt, 1, axis=0)
                shape_n /= np.linalg.norm(shape_n, axis=1, keepdims=True)
                edges = [(i, (i + 1) % k) for i in range(k)]
            else:
                shape = np.repeat(shape, 2, axis=0)
                shape_n = np.column_stack([np.roll(nxt, 1, axis=0), nxt]).reshape(-1, 2)
                edges = [(2 * i + 1, (2 * i + 2) % (2 * k)) for i in range(k)]
        k = len(shape)
        length = np.concatenate([[0], np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()])
        if closed:
            length = np.append(length, length[-1] + np.linalg.norm(pts[0] - pts[-1]))
        around = np.concatenate([[0], np.linalg.norm(np.diff(np.vstack([shape, shape[:1]]), axis=0), axis=1).cumsum()])
        verts, normals, uvs, frames = [], [], [], []
        y = unit(ref - tangent[0] * (ref @ tangent[0]))
        for i in list(range(n)) + ([0] if closed else []):
            d = tangent[i]
            y = unit(y - d * (y @ d))
            x = np.cross(d, y)
            prev = unit(pts[i] - pts[i - 1]) if closed or i else d
            stretch = 1 / max(d @ prev, .3)
            verts.append(pts[i] + shape[:, :1] * x * (stretch if abs(x @ prev) > abs(y @ prev) else 1)
                         + shape[:, 1:] * y * (stretch if abs(y @ prev) >= abs(x @ prev) else 1))
            normals.append(shape_n[:, :1] * x + shape_n[:, 1:] * y)
            uvs.append(np.column_stack([np.full(k, length[len(verts) - 1]), around[:k]]))
            frames.append((d, x, y))
        faces = [(i * k + a, (i + 1) * k + a, (i + 1) * k + b, i * k + b)
                 for i in range(len(verts) - 1) for a, b in edges]
        self.mesh(np.vstack(verts), np.vstack(normals), faces, material, np.vstack(uvs))
        if caps and not closed:
            order = [e[0] for e in edges]
            for end, sign in ((0, -1), (len(verts) - 1, 1)):
                loop = verts[end][order]
                self.mesh(loop, np.tile(frames[end][0] * sign, (len(loop), 1)),
                          [range(len(loop))[::-sign]], material)
        return self

    def lathe(self, origin, axis, profile, material, sides=24, crease=35):
        """Revolve [(radius, height), ...] around an axis. Corners above `crease` degrees stay sharp."""
        origin, d = np.asarray(origin, float), unit(axis)
        x = unit(np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0)))
        y = np.cross(d, x)
        prof = np.asarray(profile, float)
        seg = np.diff(prof, axis=0)
        seg_n = np.column_stack([seg[:, 1], -seg[:, 0]])
        seg_n /= np.maximum(np.linalg.norm(seg_n, axis=1, keepdims=True), 1e-12)
        limit = math.cos(math.radians(crease))
        t = np.arange(sides) * 2 * math.pi / sides
        ring = np.cos(t)[:, None] * x + np.sin(t)[:, None] * y
        for i in range(len(seg)):
            verts, normals = [], []
            for j, other in ((i, i - 1), (i + 1, i + 1)):
                n = seg_n[i]
                if 0 <= other < len(seg) and seg_n[other] @ n > limit:
                    n = unit(n + seg_n[other])
                verts.append(origin + ring * prof[j, 0] + d * prof[j, 1])
                normals.append(ring * n[0] + d * n[1])
            faces = []
            for a in range(sides):
                b = (a + 1) % sides
                if prof[i, 0] < 1e-9:
                    faces.append((a, sides + b, sides + a))
                elif prof[i + 1, 0] < 1e-9:
                    faces.append((a, b, sides + a))
                else:
                    faces.append((a, b, sides + b, sides + a))
            self.mesh(np.vstack(verts), np.vstack(normals), faces, material)
        return self

    def quad(self, a, b, c, d, material, uvs=None):
        """Single flat face, counter-clockwise seen from its visible side."""
        pts = np.array([a, b, c, d], float)
        n = unit(np.cross(pts[1] - pts[0], pts[2] - pts[0]))
        return self.mesh(pts, np.tile(n, (4, 1)), [(0, 1, 2, 3)], material, uvs)

    def decal(self, center, right, up, material, size=None):
        """Artwork card, UV 0..1. `right` and `up` as read by the viewer. Without size they are full extents."""
        c, r, u = (np.asarray(a, float) for a in (center, right, up))
        if size is not None:
            r, u = unit(r) * size[0], unit(u) * size[1]
        return self.quad(c - r / 2 - u / 2, c + r / 2 - u / 2, c + r / 2 + u / 2, c - r / 2 + u / 2, material,
                         [(0, 0), (1, 0), (1, 1), (0, 1)])

    @property
    def triangles(self):
        return sum(len(f) - 2 for f in self.faces)

    def object(self, name=None):
        verts = np.vstack(self.verts)
        normals = np.vstack(self.normals)
        to_blender = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
        mesh = bpy.data.meshes.new(name or self.name)
        mesh.from_pydata(verts @ to_blender.T, [], self.faces)
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", np.array(self.slots, np.int32))
        layer = mesh.uv_layers.new(name="uv")
        layer.uv.foreach_set("vector", np.vstack(self.uvs).astype(np.float32).ravel())
        mesh.polygons.foreach_set("use_smooth", np.ones(len(self.faces), bool))
        mesh.normals_split_custom_set_from_vertices((normals @ to_blender.T).tolist())
        mesh.update()
        return bpy.data.objects.new(name or self.name, mesh)


rotation_matrix = rotation


def project(points, normal):
    """Box projection in metres, upright and unmirrored for whoever faces the surface. Floor and ceiling: u=x, v=-z.

    Works on one face (n, 3) or a stack (faces, n, 3) with normals that broadcast to it.
    """
    points = np.asarray(points, float)
    x, y, z = np.moveaxis(points, -1, 0)
    normal = np.broadcast_to(np.asarray(normal, float), points.shape)
    axis = np.abs(normal).argmax(axis=-1)
    sign = np.where(np.take_along_axis(normal, axis[..., None], -1)[..., 0] >= 0, 1, -1)
    return np.stack([np.where(axis == 0, -z * sign, np.where(axis == 2, x * sign, x)),
                     np.where(axis == 1, -z * sign, y)], -1)


class Context:
    def __init__(self, scale=None):
        def read(path, default=None):
            path = ROOT / path
            return json.loads(path.read_text(encoding="utf8")) if path.exists() else default
        survey = read("data/measurements.json")
        self.survey = survey
        self.base = dict(survey["values"])
        # Every measured item, including the vector ones that `values` leaves out.
        self.m = {k: item["value"] for k, item in survey["measurements"].items()}
        self.base.update(refine({**self.m, **self.base}))
        self.v = dict(self.base)
        for key, factor in (scale or {}).items():
            self.v[key] *= factor
        self.m.update(self.v)
        self.marks = Marks(self.base, self.v)
        self.finishes = read("pipeline/blender/room/finishes.json")
        self.d = details(self.base)                # sizes no measurement covers
        self.spec = read("data/room.spec.json")
        self.inv = {item["id"]: item for item in read("data/inventory.json")}
        self.graphics = read("assets/graphics/index.json", {})
        self.surfaces = read("assets/surfaces/index.json", {})
        self.outside = read("assets/exterior/index.json", {})
        self.width, self.length = self.v["W"], self.v["L"]
        self.cache, self.collections, self.objects, self.shares = {}, {}, [], {}
        self.after = []
        scene = bpy.context.scene
        for name in COLLECTIONS:
            col = bpy.data.collections.new(name)
            scene.collection.children.link(col)
            self.collections[name] = col

    @staticmethod
    def p(x, y, z):
        return Vector((x, -z, y))

    def ceiling(self, x, z, low=None):
        """Ceiling height at a plan position. `low` forces the plane behind (True) or before (False) the step."""
        v = self.v
        depth = -z
        behind = depth > v["beamZ"] if low is None else low
        return v["Y"] + v["tilt"] * -x / v["W"] + v["slope"] * depth / v["L"] - (v["rearStep"] if behind else 0)

    def uv(self, name, points, normal):
        """UV 0 of a room plane, in the frame assets/surfaces/index.json gives; without the entry, the whole plane is 0..1."""
        entry = self.surfaces.get(name, {})
        if entry.get("kind") == "plane":
            at = np.asarray(points, float) / self.marks.stretch - entry["origin"]
            along = lambda axis: at[:, "xyz".index(axis[1])] * (1 if axis[0] == "+" else -1)
            return np.column_stack([along(entry["u"]) / entry["sizeM"][0], along(entry["v"]) / entry["sizeM"][1]])
        x, y, z = np.asarray(points, float).T
        W, L = self.width, self.length
        if name in ("floor", "ceiling"):
            return np.column_stack([1 + x / W, -z / L])
        if name == "brick":
            return np.column_stack([1 + x / W, y / (self.m["height.brickWhite"] - self.m["brickBeamHeight"])])
        if name == "wall":
            return np.column_stack([1 + z / L, y / self.v["Y"]])
        return project(points, normal)

    def tile(self, name):
        """Metres covered by one repeat of a tiling surface: index.json, else finishes.json, else 1 m."""
        size = self.surfaces.get(name, {}).get("sizeM") or self.finishes.get(name, {}).get("tile")
        return tuple(size) if size and name not in WHOLE else (1., 1.)

    # Materials -----------------------------------------------------------------------------------------------------

    def material(self, name, color=None, roughness=None, metallic=0., specular=.5, emission=None, strength=1.,
                 alpha=1., two_sided=False, transmission=1., surface=None, tint=None):
        """Shared material by name. Textures win over `color`, which wins over the inventory sample. `surface` names the
        folder of the textures when several materials share them."""
        if name in self.cache:
            return self.cache[name]
        mat = bpy.data.materials.new(name)
        self.cache[name] = mat
        name = surface or name
        folder = ROOT / "assets/surfaces" / name
        mat.use_backface_culling = not two_sided
        shader = mat.node_tree.nodes["Principled BSDF"]
        inp = shader.inputs
        if color is None:
            item = self.inv.get(INVENTORY_COLOR.get(name, name))
            color = item["colorSrgb"]["rgb"] if item and item.get("colorSrgb") else None
            if color is None:
                if not (folder / "basecolor.png").exists():
                    print(f"WARNING material '{name}' has no texture, inventory colour or color=", flush=True)
                color = (.8, .8, .8)
        inp["Base Color"].default_value = (*linear(color), 1)
        inp["Roughness"].default_value = .5 if roughness is None else roughness
        inp["Metallic"].default_value = metallic
        inp["Specular IOR Level"].default_value = specular
        inp["Alpha"].default_value = alpha
        if emission is not None:
            inp["Emission Color"].default_value = (*linear(emission), 1)
            inp["Emission Strength"].default_value = strength
        given = self.surfaces.get(name, {}).get("scalars", {})
        inp["IOR"].default_value = given.get("ior", 1.5)
        inp["Coat Weight"].default_value = given.get("clearcoat", 0)
        inp["Coat Roughness"].default_value = given.get("clearcoatRoughness", .03)
        links = mat.node_tree.links
        # Pictures of a whole plane clamp at the border, tiles repeat.
        load = lambda file, data=False: self.image(mat, folder / file, data, name in WHOLE).outputs["Color"]
        base = None
        if (folder / "basecolor.png").exists():
            base = load("basecolor.png")
            if tint is not None:                   # glTF: factor times map
                gain = mat.node_tree.nodes.new("ShaderNodeMix")
                gain.data_type, gain.blend_type = "RGBA", "MULTIPLY"
                gain.inputs[0].default_value = 1
                gain.inputs[7].default_value = (tint, tint, tint, 1)
                links.new(base, gain.inputs[6])
                base = gain.outputs[2]
            links.new(base, inp["Base Color"])
        for file, channel, target in (("roughness.png", "Green", "Roughness"), ("clearcoat.png", "Red", "Coat Weight"),
                                      ("opacity.png", None, "Alpha"), ("mask.png", None, "Alpha")):
            if (folder / file).exists():
                out = load(file, True)
                if channel:
                    split = mat.node_tree.nodes.new("ShaderNodeSeparateColor")
                    links.new(out, split.inputs[0])
                    out = split.outputs[channel]
                gain = given.get("clearcoat", 1) if target == "Coat Weight" else alpha if file == "opacity.png" else 1
                if gain != 1:                      # glTF: factor times map
                    factor = mat.node_tree.nodes.new("ShaderNodeMath")
                    factor.operation = "MULTIPLY"
                    factor.inputs[1].default_value = gain
                    links.new(out, factor.inputs[0])
                    out = factor.outputs[0]
                links.new(out, inp[target])
        if (folder / "transmission.png").exists():
            # Light the fabric lets through. pipeline/blender/export.py knows this layout: glTF takes the Principled node.
            glow = mat.node_tree.nodes.new("ShaderNodeBsdfTranslucent")
            mix = mat.node_tree.nodes.new("ShaderNodeMixShader")
            if base:
                links.new(base, glow.inputs["Color"])
            scale = mat.node_tree.nodes.new("ShaderNodeMath")
            scale.operation = "MULTIPLY"
            scale.inputs[1].default_value = transmission
            links.new(load("transmission.png", True), scale.inputs[0])
            links.new(scale.outputs[0], mix.inputs[0])
            links.new(shader.outputs[0], mix.inputs[1])
            links.new(glow.outputs[0], mix.inputs[2])
            links.new(mix.outputs[0], mat.node_tree.nodes["Material Output"].inputs["Surface"])
        if (folder / "normal.png").exists():
            bump = mat.node_tree.nodes.new("ShaderNodeNormalMap")
            bump.uv_map = "uv"
            links.new(load("normal.png", True), bump.inputs["Color"])
            links.new(bump.outputs[0], inp["Normal"])
        return mat

    def finish_of(self, name):
        """Material described in room/finishes.json: colour sampled from the photos plus the look of the paint or metal."""
        return self.material(name, **{k: v for k, v in self.finishes.get(name, {}).items() if k not in ("source", "tile")})

    @staticmethod
    def image(mat, path, data=False, clamp=False):
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = bpy.data.images.load(str(path), check_existing=True)
        if clamp:
            node.extension = "EXTEND"
        if data:
            node.image.colorspace_settings.name = "Non-Color"
        return node

    def graphic(self, name, two_sided=False, roughness=.45, backlight=0.):
        """Material with the artwork from assets/graphics, transparent where the PNG is. `backlight` is for film on windows:
        radiance of the light that crosses it, tinted by the artwork."""
        key = "graphic:" + name + (":2" if two_sided else "")
        if key in self.cache:
            return self.cache[key]
        entry = self.graphics[name]
        mat = bpy.data.materials.new(name)
        self.cache[key] = mat
        mat.use_backface_culling = not two_sided
        shader = mat.node_tree.nodes["Principled BSDF"]
        shader.inputs["Roughness"].default_value = roughness
        node = self.image(mat, ROOT / "assets/graphics" / entry["png"])
        links = mat.node_tree.links
        links.new(node.outputs["Color"], shader.inputs["Base Color"])
        if two_sided:
            # Film on the glass is cut, not blended: the browser then draws it before the cloth that hangs in front of it.
            cut = mat.node_tree.nodes.new("ShaderNodeMath")
            cut.operation = "ROUND"
            links.new(node.outputs["Alpha"], cut.inputs[0])
            links.new(cut.outputs[0], shader.inputs["Alpha"])
        else:
            links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
        if backlight:
            links.new(node.outputs["Color"], shader.inputs["Emission Color"])
            shader.inputs["Emission Strength"].default_value = backlight
        if entry.get("normalOpenGL"):
            bump = mat.node_tree.nodes.new("ShaderNodeNormalMap")
            normal = self.image(mat, ROOT / "assets/graphics" / entry["normalOpenGL"], data=True)
            links.new(normal.outputs["Color"], bump.inputs["Color"])
            links.new(bump.outputs[0], shader.inputs["Normal"])
        return mat

    def graphic_size(self, name):
        return tuple(self.graphics[name]["sizeM"])

    # Geometry ------------------------------------------------------------------------------------------------------

    def batch(self, name):
        return Batch(self, name)

    def shared(self, name, collection, surface, lightmap=None, emissive=False):
        """Batch that several modules fill, so equal materials cost one draw call. `finish` turns it into an object."""
        if name not in self.shares:
            self.shares[name] = (Batch(self, name), (collection, surface, lightmap, emissive))
        return self.shares[name][0]

    def finish(self):
        for batch, where in self.shares.values():
            if batch.faces:
                self.add(batch.object(), *where)
        self.shares = {}
        for task in self.after:                    # what needs the finished objects, such as light linking
            task()

    def box(self, name, center, size, material, bevel=.003, rotation=None, skip=""):
        return Batch(self, name).box(center, size, material, bevel, rotation, skip).object()

    def tube(self, name, a, b, radius, material, sides=16, caps=True, bevel=0):
        return Batch(self, name).tube(a, b, radius, material, sides, caps, bevel).object()

    def sweep(self, name, points, radius=None, material=None, sides=8, profile=None, closed=False, caps=True, up=None,
              smooth=False):
        return Batch(self, name).sweep(points, radius, material, sides, profile, closed, caps, up, smooth).object()

    def decal(self, name, center, right, up, material, size=None):
        return Batch(self, name).decal(center, right, up, material, size).object()

    def join(self, name, objects):
        scene = bpy.context.scene.collection
        for obj in objects:
            if not obj.users_collection:
                scene.objects.link(obj)
        first = objects[0]
        if len(objects) > 1:
            with bpy.context.temp_override(active_object=first, object=first, selected_objects=objects,
                                           selected_editable_objects=objects):
                bpy.ops.object.join()
        for col in list(first.users_collection):
            col.objects.unlink(first)
        first.name = first.data.name = name
        return first

    def add(self, obj, collection, surface, lightmap=None, emissive=False):
        if collection not in COLLECTIONS or surface not in SURFACES or lightmap not in LIGHTMAPS:
            raise ValueError(f"{obj.name}: unknown collection, surface or lightmap: {collection}, {surface}, {lightmap}")
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        self.collections[collection].objects.link(obj)
        obj["surface"] = surface
        if lightmap:
            obj["lightmap"] = lightmap
        if emissive:
            obj["emissive"] = True
        self.objects.append(obj)
        return obj
