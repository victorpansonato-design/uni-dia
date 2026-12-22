"""Odontologia e Nutrição: a giant dental model with its brush, the sugar challenge and a skin care corner."""
import math

import numpy as np

from room.context import unit
from room.parts import Frame, rrect, spline, turn

from .craft import Craft

PAINTS = {
    "corian": ("#918c83", .30, 0),
    "enamel": ("#f4efe2", .16, 0), "plaque": ("#c2187a", .25, 0), "gum": ("#d9727b", .28, 0), "tongue": ("#c04a56", .34, 0),
    "acrylic": ("#e88f98", .22, 0), "teal": ("#14b8a6", .3, 0), "bristle": ("#f7fbfb", .55, 0), "mint": ("#7fe3d5", .5, 0),
    "sugar": ("#fbfaf6", .8, 0), "cola": ("#b3121d", .22, .3), "juice": ("#f28a1c", .4, 0), "leaf": ("#3f9a3a", .5, 0),
    "cocoa": ("#4a2415", .35, 0), "foil": ("#7a2fa0", .28, .4), "cream": ("#f3e6d2", .45, 0), "rose": ("#e7b7ae", .35, 0),
    "berry": ("#c02650", .35, 0), "amber": ("#8a4312", .15, 0),
}
# Real crowns in millimetres from the middle line backwards: width along the arch, thickness, height, kind.
UPPER = [(8.6, 7.0, 10.6, "edge"), (6.8, 6.2, 9.4, "edge"), (7.7, 8.0, 10.4, "point"), (7.2, 9.0, 8.6, "two"), (7.0, 9.0, 8.2, "two"),
         (10.4, 11.2, 7.8, "four"), (9.8, 11.0, 7.4, "four")]
LOWER = [(5.6, 6.0, 9.0, "edge"), (6.1, 6.4, 9.2, "edge"), (7.0, 7.8, 10.4, "point"), (7.2, 8.0, 8.8, "two"), (7.3, 8.4, 8.4, "two"),
         (11.2, 10.4, 7.8, "four"), (10.6, 10.2, 7.4, "four")]


class Arch:
    """Half ellipse sampled by length, scaled so the teeth fill it. Local axes: x across, y towards the biting face, z forward."""

    def __init__(self, teeth, scale):
        self.scale = scale
        t = np.linspace(0, math.radians(97), 400)
        total = sum(w for w, *_ in teeth) * scale * .985
        a, b = 29., 45.
        pts = np.column_stack([a * np.sin(t), b * np.cos(t)])
        s = np.concatenate([[0], np.linalg.norm(np.diff(pts, axis=0), axis=1).cumsum()])
        k = total / s[-1]
        self.pts, self.s, self.length = pts * k, s * k, total
        self.depth = b * k

    def at(self, s):
        """Point, tangent towards +s and outward direction in the x, z plane. Negative s is the other side."""
        q = min(abs(s), self.length)
        p = np.array([np.interp(q, self.s, self.pts[:, i]) for i in (0, 1)])
        e = 1e-3 * self.length
        lo, hi = max(q - e, 0), min(q + e, self.length)
        d = np.array([np.interp(hi, self.s, self.pts[:, i]) - np.interp(lo, self.s, self.pts[:, i]) for i in (0, 1)])
        d = d / np.linalg.norm(d) if abs(s) > e else np.array([1., 0])
        n = np.array([-d[1], d[0]])
        if s < 0:
            p, d, n = p * (-1, 1), d * (1, -1), n * (-1, 1)
        return p, d, n


def crown(b, place, arch, s, tooth, stain, seed):
    w, t, h, kind = tooth
    k = arch.scale
    w, t, h = w * k * .5 * .985, t * k * .5, h * k
    p, d, n = arch.at(s)
    cols = 20
    phi = np.arange(cols) * math.tau / cols
    ex = {"edge": .72, "point": .85, "two": .8, "four": .68}[kind]
    x = np.sign(np.cos(phi)) * np.abs(np.cos(phi)) ** ex
    z = np.sign(np.sin(phi)) * np.abs(np.sin(phi)) ** ex
    rings = []
    if kind == "edge":
        table = [(-.12, .74, .84, 0), (.05, .80, .93, 0), (.22, .88, .98, .02), (.45, .95, .82, .04), (.68, 1, .60, .06), (.86, 1, .40, .08),
                 (.96, .97, .27, .09), (1, .9, .16, .09), (1.003, .4, .05, .09), (1.003, 0, 0, .09)]
    elif kind == "point":
        table = [(-.12, .76, .84, 0), (.05, .84, .94, 0), (.25, .95, 1, .02), (.5, 1, .88, .03), (.7, .93, .68, .05), (.84, .68, .46, .06),
                 (.94, .36, .26, .07), (1, .12, .1, .07), (1.01, 0, 0, .07)]
    else:
        table = [(-.12, .80, .84, 0), (.05, .87, .93, 0), (.25, .96, 1, 0), (.5, 1, .99, 0), (.72, .98, .92, 0), (.88, .90, .80, 0),
                 (.96, .74, .64, 0), (.90, .48, .42, 0), (.80, .22, .2, 0), (.78, 0, 0, 0)]
    for f, kx, kz, lean in table:
        rise = np.zeros(cols)
        if kind == "four" and .8 < f:
            rise = .11 * np.cos(4 * (phi - math.pi / 4)) * (1 if kx > .4 else .5)
        if kind == "two" and .8 < f:
            rise = .13 * -np.cos(2 * phi) * (1 if kx > .4 else .5)
        u, v = x * w * kx, z * t * kz - lean * t
        y = (f + rise) * h
        rings.append([place(p[0] + d[0] * a + n[0] * c, e, p[1] + d[1] * a + n[1] * c) for a, c, e in zip(u, v, y)])
    # Rings run counter-clockwise seen from the root when the biting side is up, so the sign depends on the placement.
    a, c, e = (np.array(q) for q in (rings[2][0], rings[2][5], rings[4][0]))
    outward = np.cross(c - a, e - a) @ (a - np.mean(rings[2], axis=0)) > 0
    b.grid(rings, "enamel", inward=not outward)
    if stain:                                           # film of dye whose free edge wanders over the crown
        rings = np.array(rings)
        front = np.flatnonzero(np.sin(phi) > -.35)
        front = np.roll(front, -int(np.argmax(np.diff(front) > 1)) - 1) if np.any(np.diff(front) > 1) else front
        fine = np.linspace(0, len(front) - 1, 33)
        film = []
        for f in np.linspace(0, 1, 5):
            row = []
            for q in fine:
                i, r = int(min(q, len(front) - 2)), q - int(min(q, len(front) - 2))
                side = rings[:, front[i]] * (1 - r) + rings[:, front[i + 1]] * r
                angle = math.sin(math.pi * q / (len(front) - 1))
                far = .8 + angle ** .5 * (1.6 + .55 * math.sin(q * 1.7 + seed) + .35 * math.sin(q * 3.9 + seed * 2)) * (1 if seed % 1 < .75 else .7)
                j = 1 + f * far
                low = int(j)
                point = side[low] * (1 - j + low) + side[low + 1] * (j - low)
                middle = rings[low].mean(axis=0)
                row.append(point + unit(point - middle) * .00035)
            film.append(row)
        b.grid(film, "plaque", wrap=False, inward=not outward)


def gum(b, place, arch, teeth, height):
    """Horseshoe of gum with a scallop round every neck and a swelling over every root."""
    edges = np.concatenate([[0], np.cumsum([q[0] for q in teeth])]) * arch.length / sum(q[0] for q in teeth)
    k = arch.scale
    rings = []
    for s in np.linspace(-arch.length * 1.02, arch.length * 1.02, 141):
        q = min(abs(s), arch.length * .999)
        i = min(np.searchsorted(edges, q, "right") - 1, len(teeth) - 1)
        f = (q - edges[i]) / (edges[i + 1] - edges[i])
        mid = math.sin(math.pi * f)
        thick = teeth[i][1] * k * .5
        p, d, n = arch.at(s)
        ends = 1 if abs(s) < arch.length else .8
        rim = (.20 - .17 * mid ** .7) * teeth[i][2] * k
        out, inn = thick * (1.13 + .10 * mid) * ends, thick * 1.12 * ends
        profile = [(-inn * 1.25, -height), (-inn * 1.22, -height * .5), (-inn * 1.1, -height * .12), (-inn * .92, rim * .7), (-inn * .6, rim),
                   (out * .6, rim), (out * .90, rim * .75), (out * 1.12, -height * .14), (out * 1.24, -height * .5), (out * 1.2, -height)]
        rings.append([place(p[0] + n[0] * c, y, p[1] + n[1] * c) for c, y in profile])
    c = np.array(rings)
    out = np.cross(c[70][8] - c[70][7], c[71][7] - c[70][7]) @ (c[70][7] - c[70].mean(0)) > 0
    b.skin(rings, "gum", caps="se", flip=out)


def plate(b, place, arch, low, high, paint, grow):
    line = [arch.at(s) for s in np.linspace(-arch.length, arch.length, 40)]
    line = np.array([p + n * grow for p, d, n in line])
    line = np.vstack([line, [(line[-1][0] * .9, line[-1][1] - .02), (line[0][0] * .9, line[0][1] - .02)]])
    rings = [[place(x * k, y, z * k) for x, z in line] for y, k in ((low, .985), (low + (high - low) * .15, 1), (high, 1), (high, .5), (high, .02))]
    c = np.array(rings)
    out = np.cross(c[1][20] - c[1][19], c[2][19] - c[1][19]) @ (c[1][19] - c[1].mean(0)) > 0
    b.skin(rings, paint, caps="s", flip=not out)


def jaws(b, u, y, d, k):
    """Open model, the biting faces towards the visitor. Returns a function that finds a lower tooth."""
    lower, upper = Arch(LOWER, k), Arch(UPPER, k)
    body = 13.5 * k
    floor = lambda x, h, z: np.array([u + x, y + .012 + body + h, d - lower.depth * .45 + z])
    # The upper jaw turns about the hinge behind the last molars.
    gape = math.radians(27)
    hinge = np.array([y + .012 + body + 10 * k, d - lower.depth * .45 - 25 * k])
    shut = 9 * k

    def roof(x, h, z):
        up, fore = shut - h, z + 25 * k + 1.2 * k
        return np.array([u + x, hinge[0] + up * math.cos(gape) + fore * math.sin(gape), hinge[1] - up * math.sin(gape) + fore * math.cos(gape)])
    for place, arch, teeth, stained in ((floor, lower, LOWER, {-1, -2, -3, -4, 1, 2, 4, 5}), (roof, upper, UPPER, {1, 2, 3, 5, 6, -2, -4})):
        total = sum(q[0] for q in teeth)
        at = 0
        for i, tooth in enumerate(teeth):
            s = (at + tooth[0] / 2) * arch.length / total
            at += tooth[0]
            for side in (-1, 1):
                crown(b, place, arch, s * side, tooth, (i + 1) * side in stained, i * 1.7 + side)
        gum(b, place, arch, teeth, body * .8)
        plate(b, place, arch, -body, -body * .72, "acrylic", 7.5 * k)
    # Palate with its folds, tongue with the middle groove.
    rows = []
    for f in np.linspace(1, 0, 9):
        row = []
        for s in np.linspace(-upper.length, upper.length, 40):
            p, _, n = upper.at(s)
            q = (p - n * 5 * k) * (f, f) + (0, upper.depth * .25 * (1 - f))
            row.append(roof(q[0], -body * (.25 + .5 * (1 - f ** 2)) + .5 * k * math.sin(q[1] / k * 1.1) * (1 - f) * f * 4, q[1]))
        rows.append(row)
    c = np.array(rows)
    n = np.cross(c[3][20] - c[3][19], c[4][19] - c[3][19])
    b.grid(rows, "acrylic", wrap=True, inward=n[1] > 0)
    rows = []
    for f in np.linspace(0, 1, 17):
        z = lower.depth * (-.05 + .80 * f)
        half = 17.5 * k * math.sqrt(max(1 - max(0, (f - .35) / .65) ** 2.4, 0)) * (.86 + .14 * f)
        lift = 5 * k * math.sin(math.pi * min(1, .25 + f * .72))
        row = []
        for t in np.linspace(0, math.tau, 20, endpoint=False):
            x, h = half * math.cos(t), math.sin(t)
            groove = 1.6 * k * math.exp(-(x / (2.4 * k)) ** 2) * (h > 0) * math.sin(math.pi * f)
            row.append(floor(x, -body * .35 + lift + (4.8 * k if h > 0 else 4 * k) * h * math.sqrt(max(half / (17.5 * k), .05)) - groove, z))
        rows.append(row)
    b.grid(rows, "tongue", inward=True)
    # Articulator: two steel arms and the shaft of the hinge.
    r = 2.1 * k
    b.tube((u - 40 * k, hinge[0], hinge[1] - 3 * k), (u + 40 * k, hinge[0], hinge[1] - 3 * k), r, "steel", 20)
    for q in (-1, 1):
        x = u + q * 33 * k
        base = floor(q * 33 * k, -body * .9, 4 * k)
        top = roof(q * 33 * k, -body * .9, 4 * k)
        for end in (base, top):
            b.sweep([(x, *end[1:]), (x, end[1] * .3 + hinge[0] * .7, hinge[1] - 5 * k), (x, hinge[0], hinge[1] - 3 * k)],
                    profile=rrect(6 * k, 2.6 * k, .8 * k, 2), material="steel", up=(1, 0, 0))
        b.lathe((x - q * 4 * k, hinge[0], hinge[1] - 3 * k), (q, 0, 0), [(4 * k, 0), (4 * k, 9 * k), (3.4 * k, 10 * k), (0, 10 * k)], "chrome", 24)
    return floor, lower


def brush(b, head, tail, up, k, tufts=True):
    """Toothbrush k times the real size; `head` is the middle of the bristle field, bristles point to `up`."""
    along = unit(np.array(tail) - head)
    up = unit(np.array(up) - along * (np.array(up) @ along))
    side = np.cross(along, up)
    back = np.array(head) - up * .0155 * k
    spots = [(-.016, .0040, .0022), (-.0145, .0058, .0025), (-.010, .0066, .0026), (.010, .0066, .0026), (.016, .0050, .0027),
             (.024, .0030, .0026), (.050, .0030, .0028), (.064, .0052, .0038), (.090, .0064, .0052), (.118, .0058, .0046), (.150, .0066, .0050),
             (.168, .0056, .0042), (.174, .0030, .0022)]
    rings = []
    for x, w, t in spots:
        bow = .004 * math.sin(max(0, x - .02) / .155 * math.pi) if x < .175 else 0
        rings.append([back + along * x * k + side * math.cos(a) * w * k + up * (math.sin(a) * t - bow) * k
                      for a in np.arange(16) * math.tau / 16])
    b.skin(rings[:8], "white", caps="s", flip=True)
    b.skin(rings[7:], "teal", caps="e", flip=True)
    if not tufts:
        b.prism(rrect(.028 * k, .011 * k, .004 * k, 2), Frame(back + up * .002 * k, along, side * -1), .0125 * k, "bristle")
    for i in range(9 if tufts else 0):
        for j in range(4):
            if i in (0, 8) and j in (0, 3):
                continue
            foot = back + along * (i - 4) * .0031 * k + side * (j - 1.5) * .0030 * k + up * .0022 * k
            long = (.0125 + .0012 * (i % 2) + .002 * (i == 0)) * k
            b.lathe(foot, up + along * .05 * ((i % 2) - .5), [(.00115 * k, 0), (.00135 * k, long * .92), (.0009 * k, long), (0, long)],
                    "teal" if j in (0, 3) or i in (0, 1) else "bristle", 7)


def cubes(b, u, y, d, count, size=.0205):
    """Sugar cubes in a square pile, two by two, each a little off."""
    rng = np.random.default_rng(int(u * 1000))
    for i in range(count):
        layer, spot = divmod(i, 4)
        a = Frame((u + ((spot % 2) - .5) * size * 1.12, y + layer * size * 1.01, d + ((spot // 2) - .5) * size * 1.12), (1, 0, 0), (0, 0, -1))
        a = a.turned(turn(roll=rng.uniform(-9, 9)))
        b.prism(rrect(size, size, 0), a, size, "sugar")


def foods(b, g, glass, y, d, us):
    can, box, bar, cup, soda = us
    # Drink can.
    b.lathe((can, y, d), (0, 1, 0), [(.021, 0), (.0235, .004), (.031, .012), (.033, .018)], "steel", 32)
    b.lathe((can, y, d), (0, 1, 0), [(.033, .018), (.033, .103)], "cola", 32)
    b.lathe((can, y, d), (0, 1, 0), [(.033, .103), (.0305, .112), (.0268, .119), (.0275, .1215), (.0258, .1215), (.0250, .1175), (0, .1175)], "steel", 32)
    b.lathe((can, y + .056, d), (0, 1, 0), [(.0332, 0), (.0333, .003), (.0333, .009), (.0332, .012)], "white", 32)
    b.deck(can + .004, y + .1192, d, .013, .02, .0012, "steel", corner=.006, r=0)
    # Juice carton with its straw.
    f = Frame((box, y + .055, d - .02), (1, 0, 0), (0, 1, 0)).turned(turn(yaw=14))
    b.block(f, (.056, .11, .04), "juice", r=.002, corner=.002)
    b.block(f.at(0, .045, .0398), (.0561, .0202, .0008), "leaf", r=0, caps="f")
    b.lathe(f(0, -.012, .0401), f.z, [(.0195, 0), (.0195, .0006), (0, .0006)], "cream", 28)
    b.lathe(f(0, -.012, .0407), f.z, [(.0155, 0), (.0155, .0006), (0, .0006)], "juice", 28)
    b.sweep([f(.012, .05, .02), f(.012, .085, .02), f(.026, .103, .02)], .0026, "white", 10)
    # Chocolate bar, half out of the foil.
    f = Frame((bar, y + .004, d + .006), (1, 0, 0), (0, .94, -.34)).turned(turn(roll=-8))
    b.block(f.at(0, .062, 0), (.062, .125, .008), "cocoa", r=.0015, steps=1)
    for i in range(3):
        for j in range(3):
            b.block(f.at((i - 1) * .0195, .068 + j * .0205, .0078), (.0178, .0188, .0045), "cocoa", r=.003, steps=1)
    b.block(f.at(0, .028, -.0015), (.068, .062, .0135), "foil", r=.003, corner=.003)
    b.block(f.at(0, .028, .0119), (.05, .022, .0006), "cream", r=0, caps="f")
    # Yogurt cup.
    b.lathe((cup, y, d), (0, 1, 0), [(0, 0), (.023, 0), (.0245, .003), (.031, .066), (.0345, .067), (.0345, .0705), (.032, .0712), (0, .0712)], "white", 32)
    b.lathe((cup, y + .018, d), (0, 1, 0), [(.0262, 0), (.0297, .034)], "berry", 32)
    # Soft drink bottle.
    b.lathe((soda, y, d), (0, 1, 0), [(0, .003), (.02, 0), (.031, .008), (.0325, .03), (.029, .06), (.0325, .09), (.031, .125), (.018, .160),
                                      (.0125, .170)], "amber", 32)
    b.lathe((soda, y + .072, d), (0, 1, 0), [(.0312, 0), (.0334, .018), (.0334, .040)], "mint", 32)
    b.lathe((soda, y + .168, d), (0, 1, 0), [(.0125, 0), (.0145, .001), (.0145, .017), (.0135, .019), (0, .019)], "white", 24)
    for u, n in zip(us, (36, 24, 28, 16, 44)):
        q = u + .080
        b.lathe((q, y, d), (0, 1, 0), [(.038, 0), (.038, .008), (.036, .010), (0, .010)], "brass", 32)
        cubes(b, q, y + .010, d, n)
        g.lathe((q, y + .008, d), (0, 1, 0), [(.0355, 0), (.0355, .262)], glass, 32)
        b.lathe((q, y + .267, d), (0, 1, 0), [(.0375, 0), (.0375, .007), (.007, .010), (.007, .020), (0, .022)], "brass", 32)


def care(b, g, glass, lit, u, y, d):
    """Mirror with a ring of light and the jars of a facial."""
    c = Frame((u, y + .245, d - .02), (1, 0, 0), (0, 1, 0)).turned(turn(pitch=-6))
    b.lathe((u, y, d - .02), (0, 1, 0), [(0, 0), (.062, 0), (.062, .006), (.057, .010), (.010, .013), (.0075, .02), (.0075, .10)], "brass", 40)
    b.lathe(c.o, c.z, [(0, -.010), (.128, -.010), (.134, -.004), (.134, .006), (.128, .011), (.127, .011)], "brass", 56)
    b.lathe(c.o, c.z, [(.106, .0105), (0, .0105)], "chrome", 56)
    g.lathe(c.o, c.z, [(.127, .011), (.106, .011)], lit, 56)
    for du, dd, r, h, tone in ((-.15, .06, .029, .042, "rose"), (.165, .05, .024, .034, "white"), (-.10, .115, .022, .030, "mint")):
        b.lathe((u + du, y, d + dd), (0, 1, 0), [(0, 0), (r * .94, 0), (r, .003), (r, h * .62), (r * .97, h * .64)], tone, 32)
        b.lathe((u + du, y + h * .64, d + dd), (0, 1, 0), [(r * 1.03, 0), (r * 1.03, h * .40), (r * .97, h * .44), (0, h * .44)], "brass", 32)
    q = (u + .115, y, d + .10)
    b.lathe(q, (0, 1, 0), [(0, 0), (.015, 0), (.0165, .002), (.0165, .060), (.0135, .068), (.008, .071)], "amber", 28)
    b.lathe((q[0], y + .071, q[2]), (0, 1, 0), [(.0095, 0), (.0095, .016), (.006, .018), (.0065, .036), (.004, .041), (0, .042)], "white", 24)


def build(s):
    led = s.paint("led", s.accent, glow=5)
    ring = s.paint("ring", "#fff4e4", glow=5)
    glass = s.paint("glass", "#dff3f0", rough=.04, alpha=.16, two_sided=True)
    b, g = Craft(s, "set", PAINTS), Craft(s, "clear")
    shine = Craft(s, "shine")
    top = .90
    b.counter(led, .06, 1.99, .07, .64, top)
    # Hero: jaws on a round stage of walnut and corian.
    hu, hd = .985, .36
    b.lathe((hu, top, hd), (0, 1, 0), [(.275, 0), (.275, .026), (.272, .030)], "walnut", 72)
    b.lathe((hu, top, hd), (0, 1, 0), [(.272, .030), (.266, .034), (0, .034)], "black", 72)
    k = .0060
    place, arch = jaws(b, hu, top + .034, hd + .015, k)
    p, d, n = arch.at(-arch.length * .42)
    touch = place(p[0] + n[0] * 4.6 * k, 5 * k, p[1] + n[1] * 4.6 * k)
    into = np.array([-n[0], .12, -n[1]])
    tail = touch + unit(np.array([-.72, .16, .66]))
    brush(b, touch - unit(into) * .001, tail, into, 3.0)
    rest = touch + unit(tail - touch) * .33 - unit(into) * .06
    foot = min(rest[2], .64 - .036 - .014)                    # the base stays on the counter, the stem reaches out to the handle
    b.lathe((rest[0], top, foot), (0, 1, 0), [(.036, 0), (.036, .006), (.005, .009), (0, .010)], "brass", 32)
    b.sweep(spline([(rest[0], top + .008, foot), (rest[0], (top + rest[1]) / 2, foot), (rest[0], rest[1] - .021, rest[2])], 4), .004, "brass", 10, smooth=True)
    # Practice brushes in a glass and the bottle of disclosing agent.
    cu, cd = .20, .44
    g.lathe((cu, top, cd), (0, 1, 0), [(0, .004), (.036, .004), (.041, .105)], glass, 36)
    for i in range(6):
        a = i * math.tau / 6 + .4
        foot = np.array([cu + .012 * math.cos(a), top + .008, cd + .012 * math.sin(a)])
        head = np.array([cu + .040 * math.cos(a), top + .172, cd + .040 * math.sin(a)])
        brush(b, head, foot, (math.cos(a), .2, math.sin(a)), 1.0, tufts=False)
    q = (.33, top, .47)
    b.lathe(q, (0, 1, 0), [(0, 0), (.026, 0), (.028, .003), (.028, .072), (.022, .084), (.011, .090)], "plaque", 32)
    b.lathe((q[0], top + .018, q[2]), (0, 1, 0), [(.0284, 0), (.0284, .040)], "white", 32)
    b.lathe((q[0], top + .090, q[2]), (0, 1, 0), [(.013, 0), (.013, .020), (.011, .023), (0, .023)], "white", 24)
    b.lathe((.43, top, .50), (0, 1, 0), [(0, .002), (.030, .002), (.034, .008), (.036, .008), (.031, 0)], "white", 32)
    # Sugar challenge on a floating shelf.
    y = 1.36
    b.deck(1.545, y, .165, .89, .20, .028, "walnut", corner=.006)
    shine.mesh([(1.12, y - .029, .235), (1.96, y - .029, .235), (1.96, y - .029, .245), (1.12, y - .029, .245)], [(0, -1, 0)] * 4, [(0, 1, 2, 3)], led)
    foods(b, g, glass, y, .175, [1.145, 1.322, 1.499, 1.676, 1.853])
    care(b, shine, glass, ring, 1.735, top, .33)
    s.add(b)
    s.add(shine, lightmap=False, emissive=True, reflect=True)
    s.add(g, lightmap=False, surface="glass")
    b = Craft(s, "bezel")
    b.slab(.075, 1.365, .062, .845, 1.812, .085, "black", r=.004)
    s.add(b)
    s.screen("main", "screen.png", (.46, 1.5885, .0862), (.75, .421875), glow=1.5)
    s.lamp((hu, 2.10, .95), (hu, 1.08, .42), power=48, color="#fff3e6", angle=26, size=.05)
    s.lamp((1.56, 2.12, .7), (1.56, 1.42, .17), power=28, color="#fff0dc", angle=50, size=.05)
