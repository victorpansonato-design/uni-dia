"""Tools of stands s04, s05 and s06: a palette that paints a whole stand with one material, and furniture they share."""
import math

import bpy
import numpy as np

from room import parts
from room.context import Batch, unit
from room.parts import Frame, Kit, rrect

from .stand import ROOT, rgb

CELL, SIZE = 32, 512
SWATCH = {
    "corian": ("#e9e9e4", .32, 0), "white": ("#f1f1ee", .38, 0), "black": ("#101114", .38, 0), "dark": ("#07080a", .7, 0),
    "graphite": ("#26282d", .45, 0), "steel": ("#b9bcc0", .24, 1), "chrome": ("#d6d8da", .08, 1), "brass": ("#c79a4b", .25, 1),
    "rubber": ("#17181a", .72, 0), "red": ("#d21f2c", .32, 0), "paper": ("#e9e5da", .75, 0),
}


def walnut(n=SIZE):
    """Grain running along v, sRGB 0..1."""
    rng = np.random.default_rng(8)
    y, x = np.mgrid[0:n, 0:n] / n
    warp = sum(a * np.sin(math.tau * (f * y + p)) for a, f, p in ((.018, 1, .2), (.008, 3, .6), (.004, 7, .1)))
    t = x + warp + .02 * np.sin(math.tau * (2 * x + y))
    rings = .5 + .5 * np.sin(math.tau * (9 * t + .8 * np.sin(math.tau * 2.3 * t)))
    fine = np.repeat(np.convolve(rng.normal(0, 1, n), np.ones(3) / 3, "same")[None], n, 0)
    pores = rng.normal(0, 1, (n // 32, n)).repeat(32, 0)
    v = np.clip(.52 + .22 * (rings - .5) + .07 * fine + .035 * pores, 0, 1)[..., None]
    return np.array([.21, .115, .062]) * (1 - v) + np.array([.53, .335, .20]) * v


def palette(s, extra):
    key = f"{s.id}-palette"
    if key in s.ctx.cache:
        return s.ctx.cache[key]
    paints = {**SWATCH, **extra}
    color, orm = np.full((SIZE, SIZE * 2, 3), .5, np.float32), np.zeros((SIZE, SIZE * 2, 3), np.float32)
    orm[..., 0] = 1
    rects = {}
    for i, (name, (tone, rough, metal)) in enumerate(paints.items()):
        x, y = i % (SIZE // CELL) * CELL, i // (SIZE // CELL) * CELL
        color[y:y + CELL, x:x + CELL] = np.array(rgb(tone)) / 255
        orm[y:y + CELL, x:x + CELL, 1:] = rough, metal
        rects[name] = np.array([x + CELL / 2, y + CELL / 2] * 2) / (SIZE * 2, SIZE, SIZE * 2, SIZE)
    color[:, SIZE:] = walnut()
    orm[:, SIZE:, 1] = .42
    rects["walnut"] = np.array([.505, .01, .995, .99])
    mat = bpy.data.materials.new(key)
    mat.use_backface_culling = True
    shader, nodes, links = mat.node_tree.nodes["Principled BSDF"], mat.node_tree.nodes, mat.node_tree.links
    for name, data in (("color", color), ("orm", orm[::4, ::4])):
        h, w = data.shape[:2]
        image = bpy.data.images.new(f"{key}-{name}", w, h, alpha=False)
        if name == "orm":
            image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(np.dstack([data, np.ones((h, w), np.float32)]).astype(np.float32).ravel())
        image.update()
        image.pack()
        node = nodes.new("ShaderNodeTexImage")
        node.image = image
        if name == "color":
            links.new(node.outputs["Color"], shader.inputs["Base Color"])
        else:
            split = nodes.new("ShaderNodeSeparateColor")
            links.new(node.outputs["Color"], split.inputs[0])
            links.new(split.outputs["Green"], shader.inputs["Roughness"])
            links.new(split.outputs["Blue"], shader.inputs["Metallic"])
    s.ctx.cache[key] = mat, rects
    return s.ctx.cache[key]


class Craft(Kit):
    """Kit of the room objects in stand space (u, y, d). Paint names go to the palette; real materials pass through."""

    def __init__(self, s, name, paints=()):
        Batch.__init__(self, s.ctx, f"{s.id}-{name}")
        self.stand = s
        self.atlas, self.rects = palette(s, dict(paints))

    def mesh(self, verts, normals, faces, material, uvs=None):
        if not isinstance(material, str):
            return Batch.mesh(self, verts, normals, faces, material, uvs)
        faces = [list(f) for f in faces]
        rect = self.rects[material]
        Batch.mesh(self, verts, normals, faces, self.atlas, None)
        uv = self.uvs[-1]
        if material == "walnut":                        # each face shows 0.9 m of board, shifted so neighbours differ
            starts = np.concatenate([[0], np.cumsum([len(f) for f in faces])[:-1]])
            count = np.diff(np.append(starts, len(uv)))
            uv /= .9
            low = np.minimum.reduceat(uv, starts)
            size = np.maximum(np.maximum.reduceat(uv, starts) - low, 1e-6)
            room = np.maximum(1 - size, 0)
            shift = np.abs(np.sin(low * 78.2 + 1.3)) * room
            uv[:] = (uv - np.repeat(low, count, 0)) / np.repeat(np.maximum(size, 1), count, 0) + np.repeat(shift, count, 0)
            self.uvs[-1] = rect[:2] + np.clip(uv, 0, 1) * (rect[2:] - rect[:2])
        else:
            uv[:] = rect[:2]
        return self

    def object(self, name=None):
        """Welded like the room objects, but closed: nothing is dropped."""
        kept, parts.seen = parts.seen, lambda points, normals, ctx: np.ones(len(points), bool)
        try:
            return super().object(name)
        finally:
            parts.seen = kept

    def slab(self, u0, y0, d0, u1, y1, d1, paint, r=.004, corner=None, steps=2, face=None):
        """Rounded box between two corners, front face towards the visitor."""
        at = Frame(((u0 + u1) / 2, (y0 + y1) / 2, d0), (1, 0, 0), (0, 1, 0))
        return self.block(at, (u1 - u0, y1 - y0, d1 - d0), paint, r=r, corner=corner, steps=steps, face=face)

    def deck(self, u, y, d, w, depth, thick, paint, corner=.02, r=.003, segments=6):
        """Horizontal board whose top is at `y`, plan corners rounded."""
        at = Frame((u, y - thick, d), (1, 0, 0), (0, 0, -1))
        return self.prism(rrect(w, depth, corner, segments), at, thick, paint, r=r, back=r, steps=2)

    def label(self, body, frame, height, paint, bold=.01):
        curve = bpy.data.curves.new("text", "FONT")
        path = ROOT / ".work/fonts/Sora.ttf"
        curve.font = bpy.data.fonts.load(str(path), check_existing=True)
        curve.body, curve.resolution_u, curve.offset = body, 2, bold
        obj = bpy.data.objects.new("text", curve)
        mesh = obj.to_mesh()
        verts = np.array([v.co for v in mesh.vertices])[:, :2]
        faces = [list(p.vertices) for p in mesh.polygons]
        flip = [p.normal.z < 0 for p in mesh.polygons]
        obj.to_mesh_clear()
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)
        lo, hi = verts.min(0), verts.max(0)
        verts = (verts - (lo + hi) / 2) * height / .7
        pts = np.column_stack([verts, np.zeros(len(verts))]) @ frame.basis.T + frame.o
        return self.mesh(pts, np.tile(frame.z, (len(pts), 1)), [f[::-1] if q else f for f, q in zip(faces, flip)], paint)

    def counter(self, led, u0, u1, d0, d1, top, plinth=.08, pitch=.034):
        """Slatted walnut front on a black carcass, corian top and a line of light under it."""
        self.slab(u0 + .02, 0, d0, u1 - .02, plinth, d1 - .07, "dark", r=0)
        self.slab(u0 + .012, plinth, d0, u1 - .012, top - .05, d1 - .035, "black", r=.002)
        n = round((u1 - u0 - .03) / pitch)
        step = (u1 - u0 - .03) / n
        for i in range(n):
            u = u0 + .015 + step * (i + .5)
            self.slab(u - step * .36, plinth, d1 - .035, u + step * .36, top - .05, d1 - .012, "walnut", r=.0025, corner=0, steps=1)
        for u, k in ((u0 + .012, -1), (u1 - .012, 1)):
            self.block(Frame((u, (plinth + top - .05) / 2, (d0 + d1 - .03) / 2), (0, 0, -k), (0, 1, 0)),
                       (d1 - d0 - .03, top - .05 - plinth, .008), "walnut", r=.002, steps=1)
        self.deck((u0 + u1) / 2, top, (d0 + d1) / 2, u1 - u0, d1 - d0, .036, "corian", corner=.018)
        self.mesh([(u0 + .03, top - .043, d1 - .02), (u1 - .03, top - .043, d1 - .02), (u1 - .03, top - .037, d1 - .02),
                   (u0 + .03, top - .037, d1 - .02)], [(0, 0, 1)] * 4, [(0, 1, 2, 3)], led)

    def grid(self, points, paint, mask=None, other=None, wrap=True, inward=False):
        """Smooth surface through points[row][column]; faces where mask(row, column) go to the paint `other`."""
        p = np.asarray(points, float)
        m, k = p.shape[:2]
        flat = p.reshape(-1, 3)
        faces, second = [], []
        normals = np.zeros_like(flat)
        for j in range(m - 1):
            for i in range(k if wrap else k - 1):
                q = (i + 1) % k
                f = [j * k + i, j * k + q, (j + 1) * k + q, (j + 1) * k + i]
                if inward:
                    f.reverse()
                n = np.cross(flat[f[2]] - flat[f[0]], flat[f[3]] - flat[f[1]])
                for v in f:
                    normals[v] += n
                (second if mask is not None and mask(j, i) else faces).append(f)
        _, back = np.unique(np.round(flat, 6), axis=0, return_inverse=True)
        total = np.zeros((back.max() + 1, 3))
        np.add.at(total, back.ravel(), normals)
        normals = total[back.ravel()]
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        for group, tone in ((faces, paint), (second, other)):
            if group:
                self.mesh(flat, normals, group, tone)
        return self

    def ball(self, center, radii, paint, rows=10, cols=18, basis=None):
        a, b = np.linspace(-math.pi / 2, math.pi / 2, rows + 1), np.arange(cols) * math.tau / cols
        m = np.eye(3) if basis is None else basis
        pts = [[np.array(center) + m @ (np.array(radii) * (math.cos(p) * math.cos(t), math.sin(p), -math.cos(p) * math.sin(t)))
                for t in b] for p in a]
        return self.grid(pts, paint)
