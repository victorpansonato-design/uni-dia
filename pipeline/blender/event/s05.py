"""Movimento e Reabilitação: a round wall of reaction lights, grip dynamometers, a spine model and training gear."""
import math

import numpy as np

from room.context import unit
from room.parts import Frame, circle, rrect, spline, turn

from .craft import Craft

PAINTS = {
    "corian": ("#918c83", .30, 0), "weight": ("#8d98a3", .42, 0),
    "bone": ("#e6d8b8", .42, 0), "cartilage": ("#8fb8c9", .3, 0), "nerve": ("#e2b63c", .4, 0), "orange": ("#f26a12", .38, 0),
    "teal": ("#0f8f8a", .5, 0), "mat": ("#5a606b", .85, 0), "iron": ("#1c2027", .4, .4), "grip": ("#e2571a", .55, 0), "slate": ("#33475f", .55, 0), "face": ("#f6f6f2", .4, 0), "smoke": ("#4a2a1c", .18, 0), "sand": ("#d8b98c", .6, 0),
}


def lights(b, on, u, y, d):
    """Lacquered disc on a halo, eight pads round one."""
    out = (0, 0, 1)
    r = .50
    b.lathe((u, y, d), out, [(r - .05, 0), (r - .05, .030)], "dark", 64)
    on.lathe((u, y, d + .012), out, [(r - .045, 0), (r - .045, .010)], on.led, 64)
    b.lathe((u, y, d + .030), out, [(0, 0), (r - .01, 0), (r, .008), (r, .020), (r - .006, .026), (0, .026)][1:], "black", 96)
    b.lathe((u, y, d + .0562), out, [(r - .020, 0), (r - .020, .0012), (r - .026, .0012), (r - .026, 0)], "brass", 96)
    spots = [(0, 0)] + [(.335 * math.sin(k * math.tau / 8), .335 * math.cos(k * math.tau / 8)) for k in range(8)]
    for i, (x, z) in enumerate(spots):
        at = (u + x, y + z, d + .056)
        b.lathe(at, out, [(.094, 0), (.094, .012), (.088, .019), (.080, .019)], "graphite", 32)
        lit = i in (2, 5)
        dome = [(.078 * math.cos(a), .012 + .017 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 5)]
        (on if lit else b).lathe(at, out, dome[:-1] + [(0, .029)], on.lit if lit else "smoke", 32)
        if lit:
            on.lathe(at, out, [(.108, .0006), (.096, .0006)], on.lit, 32)
        else:
            on.lathe(at, out, [(.0865, .0195), (.0805, .0195)], on.idle, 32)


def dynamometer(b, frame, k=1.):
    """Hydraulic hand dynamometer: dial above, fixed post, moving grip in front of it. y runs up along the frame."""
    f = lambda x, y, z=0.: frame(x * k, y * k, z * k)
    z = frame.z
    # Frame: a closed loop of flat steel with the hydraulic block on top.
    loop = [(-.034, .012), (-.030, .000), (.030, .000), (.034, .012), (.034, .125), (-.034, .125)]
    pts = spline([f(x, y) for x, y in loop], 1, closed=True)
    b.sweep(pts, profile=rrect(.013 * k, .022 * k, .003 * k, 2), material="steel", closed=True, up=z)
    b.block(Frame(f(0, .136, -.017), frame.x, frame.y), (.082 * k, .040 * k, .034 * k), "steel", r=.005 * k, corner=.010 * k, steps=3)
    # Grips: the fixed one follows the palm, the other the fingers.
    for y0, bow, r in ((.028, -.006, .0105), (.082, .007, .0115)):
        line = [f(x, y0 + bow * (1 - (x / .028) ** 2)) for x in np.linspace(-.028, .028, 9)]
        rings = []
        for i, p in enumerate(line):
            g = r * k * (1.0 + (.10 * math.cos(i * math.pi) if y0 > .05 else .05))
            rings.append([p + frame.y * math.cos(a) * g * .8 + z * math.sin(a) * g * 1.25 for a in np.arange(18) * math.tau / 18])
        b.skin(rings, "grip", caps="se")
    for x in (-.017, .017):
        b.tube(f(x, .086), f(x, .122), .0048 * k, "chrome", 16)
    # Dial.
    c = f(0, .196, -.012)
    b.lathe(c, z, [(0, 0), (.046 * k, 0), (.048 * k, .003 * k), (.048 * k, .024 * k), (.045 * k, .027 * k), (.0415 * k, .027 * k),
                   (.0410 * k, .022 * k)], "black", 48)
    b.lathe(c + z * .0221 * k, z, [(.0412 * k, 0), (0, 0)], "face", 48)
    up, right = frame.y, frame.x
    for i in range(31):
        a = math.radians(225 - i * 9)
        ray = right * math.cos(a) + up * math.sin(a)
        long = .0075 if i % 5 == 0 else .004
        m = Frame(c + z * .0222 * k + ray * (.0375 - long / 2) * k, np.cross(ray, z), ray)
        b.block(m, ((.0013 if i % 5 == 0 else .0007) * k, long * k, .0002 * k), "black", r=0, caps="f")
    for a, tone, w in ((math.radians(108), "red", .0019), (math.radians(84), "black", .0016)):
        ray = right * math.cos(a) + up * math.sin(a)
        b.block(Frame(c + z * .0232 * k + ray * .012 * k, np.cross(ray, z), ray), (w * k, .040 * k, .0006 * k), tone, r=0, caps="f")
    b.lathe(c + z * .023 * k, z, [(.005 * k, 0), (.005 * k, .002 * k), (0, .003 * k)], "steel", 20)


def cradle(b, u, y, d, k, yaw, base="walnut"):
    """Sloping stand that shows the dial to the visitor."""
    f = Frame((u, y, d), (1, 0, 0), (0, 1, 0)).turned(turn(yaw=yaw))
    floor = Frame(f.o, f.x, -f.z)
    b.prism(rrect(.15 * k, .12 * k, .012, 5), floor, .022, base, r=.003, steps=2)
    lean = Frame(f(0, .032, .012 * k), f.x, f.y).turned(turn(pitch=-16))
    b.block(lean.at(0, .055 * k, -.034 * k), (.030 * k, .15 * k, .005), "iron", r=.0015, corner=.010, steps=1)
    b.block(lean.at(0, -.004, -.030 * k), (.05 * k, .008, .046 * k), "iron", r=.0015, corner=.002, steps=1)
    dynamometer(b, lean.at(0, .010 * k, .001), k)


def spine(b, u, y, d, height):
    """Cervical to sacrum in its four curves, discs, processes and the cord."""
    names = [("c", 7), ("t", 12), ("l", 5)]
    table = []
    for kind, n in names:
        for i in range(n):
            f = i / (n - 1)
            if kind == "c":
                table.append((kind, .0135 + .003 * f, .0175 + .005 * f, .014))
            elif kind == "t":
                table.append((kind, .0185 + .009 * f, .024 + .010 * f, .0135 + .0045 * f))
            else:
                table.append((kind, .0275 + .003 * f, .038 + .006 * f, .024))
    gap = {"c": .005, "t": .0045, "l": .009}
    total = sum(h * 1 + gap[q] for q, _, _, h in table)
    k = height * .84 / total
    curve = lambda f: .028 * math.sin(math.tau * (f * 1.02 - .02)) * (.55 + .75 * f) * (1 if f > .27 else 1.1)      # forward is +d
    top = y + height
    run = 0
    path = []
    for i, (kind, depth, width, h) in enumerate(table):
        f0 = (run + h / 2) / total
        run += h + gap[kind]
        p = np.array([u, top - f0 * height * .84, d - curve(f0)])
        e = .02
        t = unit(np.array([0, -e * height * .84, -(curve(f0 + e) - curve(f0 - e)) / 2]))
        up = -t
        fore = np.cross((1., 0, 0), up)
        path.append(p - fore * (depth * .75 + .006) * k)
        a = np.arange(14) * math.tau / 14

        def ring(w, dd, q):
            back = np.where(np.sin(a) < 0, .72, 1)
            return [p + np.array([1., 0, 0]) * math.cos(t) * w * k / 2 - fore * -math.sin(t) * dd * m * k / 2 + up * q * k for t, m in zip(a, back)]
        b.skin([ring(width * .92, depth * .92, -h / 2), ring(width, depth, -h * .42), ring(width * .86, depth * .84, 0), ring(width, depth, h * .42),
                ring(width * .92, depth * .92, h / 2)], "bone", caps="se", flip=True)
        if i < len(table) - 1:
            b.skin([ring(width * .96, depth * .97, -h / 2 - gap[kind]), ring(width * 1.0, depth * 1.02, -h / 2 - gap[kind] / 2),
                    ring(width * .96, depth * .97, -h / 2)], "cartilage", flip=True)
        back = p - fore * depth * k * .36
        x = np.array([1., 0, 0])

        def horn(a0, a1, r0, r1, flat=1.):
            axis = unit(a1 - a0)
            s = unit(np.cross(axis, up if abs(axis @ up) < .9 else fore))
            q = np.cross(axis, s)
            rings = [[c + s * math.cos(g) * r * flat + q * math.sin(g) * r for g in np.arange(5) * math.tau / 5]
                     for c, r in ((a0, r0), (a0 * .5 + a1 * .5, (r0 + r1) * .46), (a1, r1))]
            b.skin(rings, "bone", caps="e")
        arm = {"c": .017, "t": .026, "l": .034}[kind] * k * (1 + .1 * math.sin(i))
        for q in (-1, 1):
            root = back + x * q * width * k * .34
            joint = root - fore * .013 * k
            horn(root, joint, .0042 * k, .0040 * k)
            horn(joint, joint + x * q * arm * .72 - fore * (.008 if kind == "t" else .002) * k + up * .002 * k, .0042 * k, .0030 * k)
            horn(joint, back - fore * .024 * k, .0040 * k, .0036 * k)
            horn(joint - up * .008 * k, joint + up * .010 * k, .0036 * k, .0032 * k)
        droop = {"c": .15, "t": 1.05, "l": .12}[kind]
        reach = {"c": .016, "t": .030, "l": .030}[kind] * k * (1.45 if i == 6 else 1)
        tip = back - fore * .024 * k + unit(-fore - up * droop) * reach
        horn(back - fore * .022 * k, tip, .0058 * k if kind == "l" else .0042 * k, .0044 * k if kind == "l" else .0028 * k)
    b.sweep(spline(path, 2), .0036 * k, "nerve", 8, smooth=True)
    # Sacrum and coccyx: a wedge that curls backwards then forwards.
    f0 = 1.0
    start = np.array([u, top - .845 * height, d - curve(f0)])
    rings = []
    for g in np.linspace(0, 1, 12):
        w, t = (.050 * (1 - g) ** .75 + .005) * k * 1.15, (.019 * (1 - g) + .004) * k
        c = start + np.array([0, -g * height * .145, -.030 * k * math.sin(g * math.pi * .8) - .004 * k])
        ridge = 1 + .12 * math.sin(g * math.pi * 9)
        rings.append([c + (w * math.cos(a), 0, t * math.sin(a) * (ridge if math.sin(a) < 0 else .8)) for a in np.arange(20) * math.tau / 20])
    b.skin(rings, "bone", caps="se", flip=False)
    for q in (-1, 1):
        for i in range(4):
            c = start + (q * (.017 - i * .0025) * k, -(.022 + i * .020) * height * 1.25, .001 - .010 * k * i / 4)
            b.lathe(c + (0, 0, .004 * k), (0, 0, 1), [(.0028 * k, 0), (.0028 * k, .0045 * k), (0, .0045 * k)], "dark", 10)
    # Stand.
    b.lathe((u, y - .030, d - .02), (0, 1, 0), [(.078, 0), (.078, .012), (.074, .016), (0, .016)], "walnut", 48)
    rod = d - .105
    b.sweep([(u, y - .016, d - .02), (u, y + .010, d - .02), (u, y + .03, rod), (u, top + .012, rod), (u, top + .030, d - .02), (u, top + .012, d + .002)],
            .0042, "steel", 12)


def dumbbell(b, at, k, tone="weight"):
    """Hexagonal, lying along the frame's x."""
    n, r = .030 * k, .043 * k
    hexagon = circle(r, 6)
    for q in (-1, 1):
        f = Frame(at(q * .058 * k, r * math.cos(math.pi / 6), 0), -at.z * q, at.y)
        b.prism(hexagon @ np.array([[math.cos(math.pi / 6), math.sin(math.pi / 6)], [-math.sin(math.pi / 6), math.cos(math.pi / 6)]]) @
                np.array([[math.cos(math.pi / 6), -math.sin(math.pi / 6)], [math.sin(math.pi / 6), math.cos(math.pi / 6)]]), f, n * 2, tone,
                r=.007 * k, back=.005 * k, steps=2, crease=70)
        b.lathe(f(0, 0, n * 2), f.z, [(r * .5, 0), (r * .5, .0012), (0, .0012)], "orange", 24)
    c = at(0, r * math.cos(math.pi / 6), 0)
    b.lathe(c - at.x * .062 * k, at.x, [(.0125 * k, 0), (.0145 * k, .03 * k), (.0165 * k, .062 * k), (.0145 * k, .094 * k), (.0125 * k, .124 * k)], "chrome", 20)


def kettlebell(b, u, y, d, k, tone):
    r = .092 * k
    prof = [(0, 0), (.055 * k, 0)] + [(r * math.cos(a), r * .93 + r * math.sin(a)) for a in np.linspace(-.93, 1.18, 12)] + [(0, r * 1.93)]
    b.lathe((u, y, d), (0, 1, 0), prof, tone, 32)
    top = y + r * 1.66
    line = spline([(u - .040 * k, top - .012 * k, d), (u - .056 * k, top + .045 * k, d), (u - .040 * k, top + .088 * k, d), (u, top + .096 * k, d),
                   (u + .040 * k, top + .088 * k, d), (u + .056 * k, top + .045 * k, d), (u + .040 * k, top - .012 * k, d)], 5)
    b.sweep(line, .0165 * k, "graphite", 14, smooth=True)
    b.lathe((u, y + r * .95, d + r * .985), (0, 0, 1), [(.030 * k, -.006), (.030 * k, .002), (0, .003)], "face", 28)


def roller(b, u0, u1, y, d, r, tone):
    """Foam roller with its blocks, lying along u."""
    b.lathe((u0, y + r, d), (1, 0, 0), [(r * .62, 0), (r * .90, 0), (r * .90, u1 - u0), (r * .62, u1 - u0), (r * .62, 0)], "black", 32)
    rows = 5
    step = (u1 - u0) / rows
    for i in range(rows):
        for j in range(9):
            a = (j + .5 * (i % 2)) * math.tau / 9
            n = np.array([0, math.cos(a), math.sin(a)])
            f = Frame(np.array([u0 + step * (i + .5), y + r, d]) + n * r * .88, (1, 0, 0), np.cross(n, (1, 0, 0)))
            b.prism(rrect(step * .82, r * .54, .006, 1), f, r * .12, tone, r=.003, steps=1, caps="f")


def build(s):
    led = s.paint("led", s.accent, glow=5)
    lit = s.paint("pad-on", "#ff5204", glow=.75)
    idle = s.paint("pad-off", "#ff6a1a", glow=.3)
    b, on = Craft(s, "set", PAINTS), Craft(s, "shine")
    on.led, on.lit, on.idle = led, lit, idle
    lights(b, on, 1.025, 1.37, .062)

    # Left: strength station.
    top = .92
    b.counter(led, .06, .50, .07, .58, top)
    cradle(b, .275, top, .36, 2.0, 7)
    b.lathe((.105, top, .52), (0, 1, 0), [(.030, 0), (.034, .003), (.034, .020), (.028, .026), (0, .026)], "orange", 36)   # chalk tin
    b.slab(.075, 1.480, .062, .515, 1.740, .082, "black", r=.004)

    # Right: open walnut case with the gear; the spine on top.
    u0, u1, d0, d1 = 1.56, 1.99, .07, .52
    for u in (u0, u1 - .022):
        b.slab(u, 0, d0, u + .022, .90, d1, "walnut", r=.002, steps=1)
    for y in (.05, .345, .62):
        b.slab(u0 + .022, y, d0, u1 - .022, y + .022, d1 - .01, "walnut", r=.002, steps=1)
    b.slab(u0 + .022, .05, d0, u1 - .022, .90, d0 + .01, "sand", r=0)
    b.deck((u0 + u1) / 2, .93, (d0 + d1) / 2, u1 - u0, d1 - d0, .032, "corian", corner=.018)
    for y in (.340, .615, .892):
        on.quad((u0 + .03, y, d0 + .012), (u1 - .03, y, d0 + .012), (u1 - .03, y, d0 + .020), (u0 + .03, y, d0 + .020), led)
    spine(b, 1.775, .965, .30, .74)
    kettlebell(b, 1.67, .072, .32, .92, "slate")
    kettlebell(b, 1.87, .072, .34, 1.06, "orange")
    for i, u in enumerate((1.680, 1.870)):
        dumbbell(b, Frame((u, .367, .24), (1, 0, 0), (0, 1, 0)), .78)
        dumbbell(b, Frame((u, .367, .41), (1, 0, 0), (0, 1, 0)), .72)
    roller(b, 1.60, 1.95, .642, .40, .068, "teal")
    for i, tone in enumerate(("orange", "sand", "slate")):          # rolled elastic bands
        b.lathe((1.65 + i * .125, .642, .19), (0, 1, 0), [(.030, 0), (.047, 0), (.047, .10), (.036, .10), (.034, .092), (.026, .092), (.024, .10),
                                                         (.014, .10), (.012, .092), (0, .092)], tone, 32)

    # Exercise ball under the lights and a landing mat in front of them.
    r = .275
    rows = []
    for a in np.linspace(-math.pi / 2, math.pi / 2, 31):
        rr = r * (1 - .010 * max(0, math.cos(a * 15)) ** 6 * (abs(a) < 1.25))
        rows.append([(1.03 + rr * math.cos(a) * math.cos(t), r + rr * math.sin(a), .36 - rr * math.cos(a) * math.sin(t)) for t in np.arange(30) * math.tau / 30])
    b.grid(rows, "slate")
    c = (1.03, 0, .98)
    b.lathe(c, (0, 1, 0), [(.335, 0), (.335, .008), (.329, .012), (0, .012)], "mat", 72)
    b.lathe(c, (0, 1, 0), [(.312, .0121), (.312, .0126), (.303, .0126), (.303, .0121)], "orange", 72)
    for q in (-1, 1):
        f = Frame((c[0] + q * .085, .0122, c[2]), (1, 0, 0), (0, 0, -1)).turned(turn(roll=-q * 9))
        sole = spline([(0, .125), (-.036, .10), (-.043, .055), (-.032, 0), (-.030, -.06), (-.030, -.10), (0, -.125), (.030, -.10), (.030, -.06), (.030, 0),
                       (.043, .055), (.036, .10)], 3, closed=True)
        b.prism(sole * (1, 1), f, .0008, "orange", caps="f")
    s.add(b)
    s.add(on, lightmap=False, emissive=True, reflect=True)
    s.screen("main", "screen.png", (.295, 1.610, .0832), (.42, .23625), glow=1.5)
    s.lamp((1.03, 2.10, 1.05), (1.03, 1.30, .1), power=32, color="#ffe9d6", angle=44, size=.05)
    s.lamp((.275, 2.10, .95), (.275, 1.02, .38), power=34, color="#fff3e6", angle=24, size=.04)
    s.lamp((1.775, 2.10, .95), (1.775, 1.30, .30), power=42, color="#fff3e6", angle=32, size=.04)
    s.lamp((1.775, .60, .49), (1.775, .37, .30), power=5, color="#fff0e0", angle=120, size=.05)
    s.lamp((1.775, 1.9, 1.28), (1.775, .35, .35), power=36, color="#fff0e0", angle=34, size=.04)
