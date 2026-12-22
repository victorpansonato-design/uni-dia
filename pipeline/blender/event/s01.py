"""Stand 1, Psychology: the brain in front of a moving illusion, a memory challenge and pieces that fool the eye.

The first functions (palette, meshes, cabinet, monitor) also serve stands 2 and 3.
"""
import math

import numpy as np

from .palettes import PALETTES, RAMPS


class Kit:
    """One batch per stand with few materials. `with kit("name"):` paints what is drawn inside with that palette colour."""

    def __init__(self, s, name="furniture"):
        self.s, self.b = s, s.batch(name)
        self.names = list(PALETTES[s.id])
        self.flat = s.picture("palette", "palette.png", rough=.38)
        self.lacquer = s.paint("lacquer", "#0c0d13", rough=.22)
        self.steel = s.paint("steel", "#c9ccd1", rough=.24, metal=1.)
        self.led = s.paint("edge", s.accent, glow=6)
        self.glow = s.batch("glow")

    @property
    def walnut(self):
        mat = self.s.picture("walnut", "walnut.png", rough=.42)
        for node in mat.node_tree.nodes:
            if node.type == "TEX_IMAGE":
                node.extension = "REPEAT"
        return mat

    def sticker(self, center, right, up, size, area):
        """Small picture kept in the lower half of the palette; `area` = (u0, v0, u1, v1) from its bottom left."""
        c, r, t = np.array(center, float), np.array(right, float) * size[0] / 2, np.array(up, float) * size[1] / 2
        u0, v0, u1, v1 = area
        self.b.quad(c - r - t, c + r - t, c + r + t, c - r + t, self.flat, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)])

    def at(self, name):
        i = self.names.index(name)
        return ((i % 8 + .5) / 8, 1 - (i // 8 + .5) / 8)

    def __call__(self, name):
        kit, b = self, self.b

        class Painting:
            def __enter__(self):
                self.first, self.face = len(b.uvs), len(b.slots)
                return kit.flat

            def __exit__(self, *_):
                for i in range(self.first, len(b.uvs)):
                    b.uvs[i] = np.tile(kit.at(name), (len(b.uvs[i]), 1))
        return Painting()

    def mesh(self, file, at, scale=1., turn=0, colors=("white",), tilt=0, skin=None):
        """Prepared npz (see pipeline/event-art): x to the visitor's right, y up, z towards the visitor, base at y = 0."""
        data = np.load(self.s.art / file)
        a, t = math.radians(turn), math.radians(tilt)
        r = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ np.array(
            [[1, 0, 0], [0, math.cos(t), -math.sin(t)], [0, math.sin(t), math.cos(t)]])
        v, n = data["v"] * scale @ r.T + at, data["n"] @ r.T
        for g in np.unique(data["g"]):
            f = data["f"][data["g"] == g]
            used, f = np.unique(f, return_inverse=True)
            if skin and g in skin[0]:                                # (groups, material, uv from local x, y)
                self.b.mesh(v[used], n[used], f.reshape(-1, 3).tolist(), skin[1], skin[2](data["v"][used]))
                continue
            if "s" in data and colors[g] in RAMPS.get(self.s.id, ()):          # folds: colour runs from groove to crest
                row = list(RAMPS[self.s.id]).index(colors[g])
                uv = np.column_stack([.5 + (6 + 244 * data["s"][used]) / 512, np.full(len(used), .5 - (16 + 32 * row) / 512)])
                self.b.mesh(v[used], n[used], f.reshape(-1, 3).tolist(), self.flat, uv)
                continue
            with self(colors[g]) as flat:
                self.b.mesh(v[used], n[used], f.reshape(-1, 3).tolist(), flat, np.zeros((len(used), 2)))
        return self

    def cabinet(self, u0, u1, d0, d1, top=.86, doors=4, front=None, stone=None):
        """Counter: recessed toe, walnut fronts with shadow gaps, thin dark stone top and a line of light under it."""
        b = self.b
        b.span((u0 + .03, 0, d0), (u1 - .03, .09, d1 - .06), self.lacquer, 0, skip="-y+y-z")
        b.span((u0, .09, d0), (u1, top - .045, d1 - .02), self.lacquer, .003, skip="-z+y")
        w = (u1 - u0) / doors
        for i in range(doors):
            lo, hi = (u0 + i * w + .003, .095, d1 - .02), (u0 + (i + 1) * w - .003, top - .075, d1)
            if front:
                with self(front) as flat:
                    b.span(lo, hi, flat, .002, skip="-z")
            else:
                b.span(lo, hi, self.walnut, .002, skip="-z")
        lo, hi = (u0 - .01, top - .03, d0), (u1 + .01, top, d1 + .02)
        if stone:
            with self(stone) as flat:
                b.span(lo, hi, flat, .005, skip="-z")
        else:
            b.span(lo, hi, self.lacquer, .005, skip="-z")
        self.glow.span((u0 + .01, top - .062, d1 - .019), (u1 - .01, top - .052, d1 - .012), self.led, 0)
        return top

    def monitor(self, name, file, center, width, tilt=0, facing=0, stand=None, ratio=9 / 16, depth=.018, color="black"):
        """Slim screen; `stand` is the height of the surface under it."""
        c, h = np.array(center, float), width * ratio
        a, t = math.radians(facing), math.radians(tilt)
        right = np.array([math.cos(a), 0, -math.sin(a)])
        normal = np.array([math.sin(a) * math.cos(t), math.sin(t), math.cos(a) * math.cos(t)])
        up = np.cross(normal, right)
        with self(color) as flat:
            self.b.box(c - normal * (depth / 2 + .001), (width + .018, h + .018, depth), flat, .003, rotation=np.column_stack([right, up, normal]))
        if stand is not None:
            back = c - normal * depth
            foot = np.array([back[0], stand, back[2]]) - np.array([normal[0], 0, normal[2]]) * .05
            self.b.tube(foot, back - up * h * .1, .011, self.steel, 10)
            self.b.lathe(foot, (0, 1, 0), [(0, 0), (.075, 0), (.075, .006), (0, .008)], self.steel, 28)
        self.s.screen(name, file, c + normal * .001, (width, h), facing=facing, tilt=tilt)

    def done(self):
        self.s.add(self.b, reflect=True)
        if self.glow.verts:
            self.s.add(self.glow, lightmap=False, emissive=True, reflect=True)


def build(s):
    k = Kit(s)
    b, mid = k.b, s.width / 2
    top = k.cabinet(.06, s.width - .06, .07, .50, doors=4, stone="stone")
    # peninsula where two or three students play, facing the brain
    k.cabinet(mid - .42, mid + .42, .50, .86, top, doors=2, stone="stone")

    # hero: the brain, one colour per lobe, on a turned base
    d, base = .37, 1.03
    b.lathe((mid, top, d), (0, 1, 0), [(0, 0), (.15, 0), (.15, .012), (.143, .02), (0, .02)], k.steel, 56)
    b.lathe((mid, top + .02, d), (0, 1, 0), [(.10, 0), (.10, .035), (.092, .045), (0, .045)], k.lacquer, 48)
    b.tube((mid, top + .06, d), (mid, base + .12, d), .009, k.steel, 14)
    k.glow.lathe((mid, top + .019, d), (0, 1, 0), [(.108, 0), (.108, .007), (.101, .007)], k.led, 56)
    k.mesh("brain.npz", (mid, base, d), 1.5, turn=-62, colors=("frontal", "parietal", "temporal", "occipital", "cerebellum", "stem", "inner"))

    # memory challenge: touch table, and the same game in turned wood pieces
    k.monitor("memory", "memory.png", (.35, top + .122, .33), .52, tilt=46, stand=top)
    k.monitor("video", "video.png", (s.width - .35, top + .122, .33), .52, tilt=46, stand=top)
    symbols = {(0, 0): "frontal", (3, 1): "frontal", (1, 1): "parietal", (4, 0): "temporal"}
    b.span((mid - .30, top, .600), (mid + .30, top + .010, .850), k.walnut, .003, skip="-y")
    for i in range(5):
        for j in range(2):
            u, z = mid + (i - 2) * .117, .665 + j * .120
            open_ = (i, j) in symbols
            with k("white" if open_ else "violet") as flat:
                b.box((u, top + .019, z), (.106, .018, .108), flat, .005)
            with k(symbols.get((i, j), "lilac")) as flat:
                if not open_:
                    b.lathe((u, top + .0281, z), (0, 1, 0), [(.026, 0), (.026, .0012), (.018, .0012), (.018, 0)], flat, 28)
                elif symbols[i, j] == "parietal":
                    b.box((u, top + .0292, z), (.050, .0022, .050), flat, 0, rotation=(0, 45, 0))
                else:
                    b.lathe((u, top + .0281, z), (0, 1, 0), [(.032, 0), (.032, .0022), (0, .0022)], flat, 6 if symbols[i, j] == "temporal" else 32)

    # spiral that seems to sink when it turns
    c, n = np.array((mid + .345, top + .105, .555)), np.array((-.20, .10, .97))
    n /= np.linalg.norm(n)
    r = np.cross((0, 1, 0), n)
    r /= np.linalg.norm(r)
    b.lathe(c - n * .012, n, [(0, 0), (.088, 0), (.088, .010), (0, .010)], k.steel, 48)
    ring = [(math.cos(q), math.sin(q)) for q in np.linspace(0, 2 * math.pi, 48, endpoint=False)]
    b.mesh([c - n * .0012 + (r * x + np.cross(n, r) * y) * .084 for x, y in ring], np.tile(n, (48, 1)), [range(48)], k.flat,
           [(.25 + x * .247, .25 + y * .247) for x, y in ring])
    b.lathe(c - n * .002, n, [(.012, 0), (.012, .012), (.008, .016), (0, .016)], k.steel, 20)
    b.tube((c[0], top, c[2] - .02), c - n * .014, .006, k.steel, 10)
    b.lathe((c[0], top, c[2] - .02), (0, 1, 0), [(0, 0), (.05, 0), (.05, .008), (0, .010)], k.steel, 32)

    # wire cube that flips inside out when you stare at it
    c, h = np.array((mid - .345, top + .115, .555)), .050
    a, t = math.radians(38), math.radians(35)
    rot = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]]) @ np.array(
        [[math.cos(t), 0, math.sin(t)], [0, 1, 0], [-math.sin(t), 0, math.cos(t)]])
    corners = {(x, y, z): rot @ (np.array((x, y, z)) * h) + c for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)}
    for p, v in corners.items():
        b.lathe(v - (0, .0055, 0), (0, 1, 0), [(0, 0), (.0045, .002), (.0055, .0055), (.0045, .009), (0, .011)], k.steel, 10)
        for axis in range(3):
            if p[axis] < 0:
                q = list(p)
                q[axis] = 1
                b.tube(v, corners[tuple(q)], .0035, k.steel, 8, caps=False)
    low = min(corners.values(), key=lambda v: v[1])
    b.tube((low[0], top, low[2]), low, .003, k.steel, 8)
    b.lathe((low[0], top, low[2]), (0, 1, 0), [(0, 0), (.045, 0), (.045, .008), (0, .010)], k.steel, 32)
    k.done()

    s.lamp((mid - .35, 2.10, 1.15), (mid, 1.25, d), power=9, color="#fff4e8", size=.04, angle=26)
    s.lamp((mid + .55, 2.10, .30), (mid, 1.25, d), power=8, color="#a58bff", size=.05, angle=34)
