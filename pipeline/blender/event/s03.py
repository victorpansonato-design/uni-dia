"""Stand 3, Health and Care: listen to a chest, look into a microscope, measure glucose."""
import math

import numpy as np

from .s01 import Kit
from .s02 import curve


def stethoscope(k, chest, normal, skin):
    """Worn around the neck of the manikin; `chest` is where it listens and `skin(x, y)` gives points of the chest."""
    b, n = k.b, np.array(normal, float) / np.linalg.norm(normal)
    b.lathe(chest, n, [(0, 0), (.024, 0), (.0265, .003), (.0265, .008), (.021, .012), (.011, .015), (.009, .024), (0, .025)], k.steel, 32)
    with k("cyan") as flat:
        b.lathe(chest, n, [(.0275, .0025), (.0290, .0045), (.0275, .0075)], flat, 32)
    on = lambda x, y, out=.010: (lambda p, q: p + q * out)(*skin(x, y))
    stem, yoke = chest + n * .018, on(-.030, .285, .016)
    with k("navy") as flat:
        b.sweep(curve([stem, on(.070, .285, .020), on(.045, .205, .016), on(.0, .185, .016), on(-.026, .230, .016), yoke], 44), .0062, flat, 10)
    for path, tip in (([yoke, on(-.060, .350, .014), on(-.082, .420, .014), on(-.080, .480, .012)], (-.066, .530, .020)),
                      ([yoke, on(-.004, .350, .014), on(.040, .430, .014), on(.066, .480, .012)], (.074, .530, .016))):
        path = [*path, path[-1] + (tip[0] * .10, .034, -.030), path[-1] + (tip[0] * .05, .046, -.075)]
        pts = curve(path, 36)
        half = int(len(pts) * .42)
        with k("navy") as flat:
            b.sweep(pts[:half + 1], .0058, flat, 10)
        b.sweep(pts[half:], .0034, k.steel, 10)
        d = pts[-1] - pts[-2]
        with k("black") as flat:
            b.lathe(pts[-1], d / np.linalg.norm(d), [(.0045, -.004), (.0075, .002), (.0065, .010), (0, .014)], flat, 14)


class Metals:
    """Steel and gold in one material, so the trophy costs no draw call: the picture has steel on the left and gold on the right."""

    def __init__(self, k):
        self.k, self.gold = k, set()
        k.steel = k.s.picture("metal", "metal.png", rough=.24)
        k.steel.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1

    def __enter__(self):
        self.first = len(self.k.b.uvs)
        return self.k.steel

    def __exit__(self, *_):
        self.gold.update(range(self.first, len(self.k.b.uvs)))

    def done(self):
        b, face = self.k.b, 0
        slot = b.slot(self.k.steel)
        for i, uv in enumerate(b.uvs):
            metal, loops = b.slots[face] == slot, 0
            while loops < len(uv):
                loops, face = loops + len(b.faces[face]), face + 1
            if metal:
                b.uvs[i] = np.tile((.75 if i in self.gold else .25, .5), (len(uv), 1))


def build(s):
    k = Kit(s)
    gold = Metals(k)
    b, mid = k.b, s.width / 2
    top = k.cabinet(.06, s.width - .06, .07, .54, doors=4, front="ocean")
    front = k.cabinet(mid - .36, mid + .36, .54, .86, top, doors=2, front="ocean")

    # hero: the microscope on a lit plinth, in front of the slide it sees
    d, rise = .60, .15
    b.lathe((mid, front, d), (0, 1, 0), [(.190, 0), (.190, rise - .008), (.182, rise), (0, rise)], k.lacquer, 72)
    for y in (.004, rise - .020):
        k.glow.lathe((mid, front + y, d), (0, 1, 0), [(.1915, 0), (.1935, .003), (.1935, .007), (.1915, .010)], k.led, 72)
    s.model("industrial_microscope", (mid, front + rise, d), turn=-58, height=.46, faces=8500)
    k.monitor("micro", "micro.png", (mid, 1.585, .13), .88)
    # slides, on a white tray at hand height
    with k("white") as flat:
        b.span((mid + .205, front, .60), (mid + .345, front + .012, .83), flat, .003, skip="-y")
    for i, c in enumerate(("pink", "purple", "teal", "orange", "red")):
        z = .625 + i * .038
        with k("glass") as flat:
            b.box((mid + .275, front + .0135, z), (.105, .003, .027), flat, 0)
        with k(c) as flat:
            b.box((mid + .285, front + .0155, z), (.034, .0014, .018), flat, 0)

    # the listening manikin, with the stethoscope of the challenge
    u, scale = .335, .96
    b.lathe((u, top, .30), (0, 1, 0), [(0, 0), (.165, 0), (.165, .020), (.158, .028), (0, .028)], k.lacquer, 56)
    base = np.array((u, top + .028, .30))
    k.mesh("torso.npz", base, scale, turn=10, colors=("skin", "grey"))
    data = np.load(s.art / "torso.npz")
    a = math.radians(10)
    r = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    v, n = data["v"] * scale @ r.T + base, data["n"] @ r.T

    def skin(x, y):
        near = np.hypot(v[:, 0] - u - x * scale, v[:, 1] - base[1] - y * scale) + (n[:, 2] < .2) * 9
        i = int(near.argmin())
        return v[i], n[i]
    point, normal = skin(.075, .335)
    stethoscope(k, point, normal, skin)
    for x, y in ((-.050, .425), (.060, .425), (-.075, .30)):          # where to listen
        p, q = skin(x, y)
        b.lathe(p - q * .002, q, [(.0125, 0), (.0125, .0035), (.0085, .0035), (.0085, .002), (0, .002)], k.steel, 24)

    # right: video, prize and the glucose test
    k.monitor("video", "video.png", (1.745, 1.610, .11), .44)
    with gold as flat:
        o = np.array((1.86, top, .20))
        b.lathe(o, (0, 1, 0), [(0, 0), (.060, 0), (.060, .035), (.048, .042), (.017, .065), (.012, .100), (.020, .118), (.058, .160), (.074, .255), (.070, .255), (.052, .162), (.030, .146), (0, .140)], flat, 32)
        for side in (-1, 1):
            b.sweep(curve([o + (side * .070, .236, 0), o + (side * .110, .230, 0), o + (side * .106, .178, 0), o + (side * .056, .154, 0)], 16), .0052, flat, 10)
    b.lathe((1.63, top, .20), (0, 1, 0), [(0, 0), (.062, 0), (.062, .012), (0, .014)], k.lacquer, 36)
    b.tube((1.63, top + .012, .20), (1.63, top + .10, .20), .005, k.steel, 10)
    at, size, a = np.array((1.63, top + .075, .20)), 1.08, math.radians(12)
    k.mesh("heart.npz", at, size, turn=12, colors=("heart", "vessel", "vein"))
    data, r = np.load(s.art / "heart.npz"), np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    for i, name in enumerate(sorted(f for f in data.files if f.startswith("path"))):      # coronary arteries
        with k("vessel") as flat:
            b.sweep(data[name] * size @ r.T + at, (.0027, .0019, .0019, .0027, .0019)[i], flat, 6)
    with k("white") as flat:
        b.span((1.46, top, .345), (1.95, top + .010, .525), flat, .004, skip="-y")
    c = np.array((1.565, top + .060, .435))
    e = math.radians(50)
    up, nn = np.array((0, math.cos(e), -math.sin(e))), np.array((0, math.sin(e), math.cos(e)))
    frame = np.column_stack([(1, 0, 0), up, nn])
    with k("white") as flat:
        b.box(c - nn * .004, (.118, .168, .022), flat, .010, rotation=frame)
    with k("navy") as flat:
        b.box(c + nn * .001, (.106, .156, .026), flat, .010, rotation=frame)
    with k("cyan") as flat:
        b.box(c - up * .054 + nn * .0145, (.040, .022, .006), flat, .002, rotation=frame)
    k.sticker(c + up * .020 + nn * .0143, (1, 0, 0), up, (.088, .066), (.004, .129, .496, .496))
    with k("strip") as flat:
        b.box(c - up * .094, (.012, .040, .0022), flat, 0, rotation=frame)
    with k("red") as flat:
        b.box(c - up * .110 + nn * .0014, (.007, .006, .001), flat, 0, rotation=frame)
    with k("teal") as flat:
        b.lathe((1.695, top + .010, .43), (0, 1, 0), [(0, 0), (.021, 0), (.021, .062), (0, .062)], flat, 28)
    with k("white") as flat:
        b.lathe((1.695, top + .072, .43), (0, 1, 0), [(.0225, 0), (.0225, .010), (0, .012)], flat, 28)
    pen = np.array((1.75, top + .022, .485))
    with k("navy") as flat:
        b.lathe(pen, (1, 0, -.35), [(0, 0), (.008, .002), (.011, .012), (.011, .070)], flat, 20)
    with k("cyan") as flat:
        b.lathe(pen, (1, 0, -.35), [(.011, .070), (.0115, .072), (.0115, .118), (.006, .126), (0, .126)], flat, 20)
    for i, name in enumerate(("cyan", "orange", "purple", "green", "yellow")):
        with k(name) as flat:
            b.lathe((1.77 + i * .030, top + .015, .378), (.25, 0, 1), [(0, 0), (.005, 0), (.005, .026), (.002, .028), (.002, .040), (0, .040)], flat, 10)
    # prize box of the stethoscope challenge
    for x, z, h, name in ((mid - .275, .70, .10, "cyan"), (.66, .36, .075, "white")):
        y0, turn = top, 16
        with k(name) as flat:
            b.box((x, y0 + h / 2, z), (.11, h, .11), flat, .003, rotation=(0, turn, 0))
        a = math.radians(turn)
        with k("gold") as flat:
            for q in (0, 90):
                b.box((x, y0 + h / 2 + .0008, z), (.1125, h + .002, .016), flat, 0, rotation=(0, turn + q, 0))
            for e in (-1, 1):
                ex = np.array((math.cos(a), 0, -math.sin(a))) * e
                p = np.array((x, y0 + h, z))
                b.sweep(curve([p, p + ex * .026 + (0, .026, 0), p + ex * .042 + (0, .012, 0), p], 14), .004, flat, 6)
    gold.done()
    k.done()
    s.lamp((mid - .55, 2.10, 1.25), (mid, 1.22, d), power=75, color="#fff1e4", size=.04, angle=24)
    s.lamp((mid + .60, 2.08, 1.20), (mid, 1.22, d), power=40, color="#fff6ee", size=.04, angle=24)
    s.lamp((.75, 2.08, 1.15), (.335, 1.20, .30), power=45, color="#fff1e4", size=.05, angle=34)
