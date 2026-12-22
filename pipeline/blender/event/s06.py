"""Engenharia e Arquitetura: a lit tower model, a spaghetti bridge under load, a flat without its roof and the shout meter."""
import math

import numpy as np

from room.context import unit
from room.parts import Frame, circle, rrect, spline, turn

from .craft import Craft

PAINTS = {
    "corian": ("#918c83", .30, 0),
    "pasta": ("#e8bd62", .45, 0), "glue": ("#f5dfa4", .25, 0), "slab": ("#f4f4f1", .45, 0), "asphalt": ("#34373d", .8, 0), "lawn": ("#5f7f3b", .85, 0),
    "tree": ("#3f6b34", .8, 0), "tree-2": ("#7f9a45", .8, 0), "bark": ("#5b3d28", .8, 0), "iron": ("#1c2027", .4, .4), "yellow": ("#facc15", .38, 0),
    "blue": ("#1f6feb", .35, 0), "sofa": ("#3f6e8c", .8, 0), "linen": ("#ece4d6", .85, 0), "terra": ("#c06a45", .7, 0), "car": ("#c62828", .25, .2),
    "oak": ("#b98a5a", .5, 0), "water": ("#4aa9c9", .08, 0), "room": ("#3b3a3d", .7, 0), "stone": ("#c9c6bd", .7, 0),
}


def tree(b, u, y, d, h, tone="tree"):
    b.tube((u, y, d), (u, y + h * .4, d), h * .045, "bark", 6, caps=False)
    rng = np.random.default_rng(int(abs(u * 7919 + d * 104729)))
    for i in range(3):
        a = rng.uniform(0, math.tau)
        off = h * .13
        r = h * rng.uniform(.23, .30)
        b.ball((u + math.cos(a) * off, y + h * (.52 + .15 * i), d + math.sin(a) * off), (r, r * .9, r), tone, 5, 8)


def car(b, at, tone):
    """About 4.4 m at 1:100."""
    b.block(Frame(at(0, 0, .0035), at.x, at.y), (.044, .018, .0065), tone, r=.002, corner=.005, steps=1)
    b.block(Frame(at(-.002, 0, .0095), at.x, at.y), (.024, .0158, .0052), "dark", r=.0018, corner=.004, steps=1)
    for x in (-.0135, .0135):
        for y in (-1, 1):
            b.lathe(at(x, y * .0072, .0036), at.y * y, [(.0036, 0), (.0036, .002), (0, .002)], "dark", 10)


def person(b, at, tone):
    """1.70 m at 1:100."""
    b.lathe(at(0, 0, 0), at.z, [(.0016, 0), (.0021, .008), (.0027, .0125), (.0012, .0143)], tone, 6)
    b.ball(at(0, 0, .0158), (.0015, .0018, .0015), "oak", 3, 6)


def building(b, g, glass, warm, u, y, d):
    """Mixed-use block at 1:100: thin slabs behind a glass skin, lit rooms and core, brises, shops at street level."""
    base = Frame((u, y, d), (1, 0, 0), (0, 0, -1))              # plan x, y; z up
    b.prism(rrect(.40, .34, .010, 3), base, .026, "walnut", r=.003, steps=2)
    b.prism(rrect(.39, .33, .006, 3), base.at(0, 0, .026), .003, "stone", r=.001, steps=1)
    g0 = base.at(0, 0, .029)
    b.prism(rrect(.39, .055, 0), g0.at(0, -.132, 0), .0008, "asphalt", caps="f")
    for i in range(9):
        b.block(g0.at(-.10 + i * .034, -.132, .0008), (.017, .0016, .0002), "slab", r=0, caps="f")
    for i in range(6):
        b.block(g0.at(-.150, -.153 + i * .0080, .0008), (.022, .0040, .0002), "slab", r=0, caps="f")
    b.prism(rrect(.070, .20, .02, 4), g0.at(.150, .02, 0), .003, "lawn", r=.001, steps=1)
    rng = np.random.default_rng(6)
    ground, high = .044, .0365

    def volume(at, w, h, floors, z0, brise):
        """`w` along x, `h` along y; the front looks to -y."""
        top = z0 + floors * high
        gw, gh = w - .012, h - .012
        for i in range(floors + 1):
            b.prism(rrect(w, h, .003, 1), at.at(0, 0, z0 + i * high), .0030, "slab")
        g.prism(rrect(gw, gh, 0), at.at(0, 0, z0 + .003), top - z0 - .003, glass, caps="")
        for i in range(floors):
            z = z0 + i * high
            # Ceiling light, back of the rooms and a few blinds: depth behind the skin.
            warm.block(at.at(0, 0, z + high - .0016), (gw * .86, gh * .80, .0014), warm.warm, r=0)
            n = max(3, round(gw / .032))
            for j in range(n):
                x = (j + .5) / n * gw - gw / 2
                lit = rng.random() < .48
                (warm if lit else b).block(at.at(x, -gh * .10, z + .003), (gw / n * .97, .0015, high - .0050), warm.warm if lit else "room", r=0, caps="b" if 0 else "sf")
                if rng.random() < .5:
                    b.block(at.at(x + rng.uniform(-.006, .006), -gh * .32, z + .003), (.011, .006, .0075), ("sofa", "terra", "oak")[j % 3], r=0, caps="f")
            for q in (-1, 1):
                lit = rng.random() < .6
                (warm if lit else b).block(at.at(q * gw * .40, gh * .18, z + .003), (.0015, gh * .5, high - .0050), warm.warm if lit else "room", r=0)
        for j in range(round(gw / .016) + 1):                    # mullions run the full height
            x = -gw / 2 + j * gw / round(gw / .016)
            b.block(at.at(x, -gh / 2 - .0006, z0 + .003), (.0011, .0020, top - z0 - .003), "iron", r=0, caps="")
        for j in range(round(gh / .020) + 1):
            for q in (-1, 1):
                b.block(at.at(q * (gw / 2 + .0006), -gh / 2 + j * gh / round(gh / .020), z0 + .003), (.0020, .0011, top - z0 - .003), "iron", r=0, caps="")
        x0, x1 = brise                                           # timber fins, floor to floor, set at an angle
        count = round((x1 - x0) / .0068)
        for i in range(floors):
            for j in range(count):
                if rng.random() < .12:
                    continue
                f = at.at(x0 + (j + .5) * (x1 - x0) / count, -h / 2 + .0005, z0 + i * high + .003).turned(turn(roll=28 if i % 2 else -28))
                b.block(f, (.0011, .0068, high - .003), "oak", r=0, caps="")
        return top
    # Street level: columns, shop windows, awnings and people.
    warm.block(g0.at(-.022, .030, .001), (.185, .110, ground - .003), warm.warm, r=0, caps="")
    g.prism(rrect(.198, .124, 0), g0.at(-.022, .030, .001), ground - .001, glass, caps="")
    for i in range(7):
        b.tube(g0(-.120 + i * .0325, -.052, 0), g0(-.120 + i * .0325, -.052, ground), .0024, "slab", 10, caps=False)
    for i, tone in enumerate(("terra", "yellow", "blue")):
        x = -.092 + i * .070
        f = Frame(g0(x, -.034, .030), g0.x, unit(-g0.y * .93 - g0.z * .37))
        b.block(f.at(0, .012, 0), (.050, .026, .0012), tone, r=0)
        b.block(g0.at(x + .012, -.0338, .001), (.010, .0014, .022), "iron", r=0)
        b.block(g0.at(x - .012, -.0338, .009), (.022, .0008, .002), "slab", r=0)
    low = volume(g0.at(-.012, .024, 0), .238, .160, 5, ground, (-.118, -.030))
    b.prism(rrect(.222, .144, .002, 1), g0.at(-.012, .024, low + .003), .0012, "lawn", caps="f")
    top = volume(g0.at(-.040, .036, 0), .158, .124, 12, low + .012, (.012, .078))
    for x, z in ((.066, .066), (.082, .012), (.066, -.030), (.092, .045), (.022, -.042)):      # terrace garden
        tree(b, *g0(x, z, low + .004), .026, "tree-2" if x > .07 else "tree")
    b.block(g0.at(.080, -.012, low + .004), (.022, .010, .0050), "oak", r=0)
    roof = g0.at(-.040, .036, top + .003)
    b.block(roof.at(-.030, .010, 0), (.050, .052, .020), "slab", r=.001, steps=1)
    for j in range(9):
        b.block(roof.at(.012 + j * .0072, .004, .017), (.0018, .070, .0022), "oak", r=0)
    for x in (.012, .070):
        for z in (-.028, .036):
            b.block(roof.at(x, z, 0), (.0022, .0022, .017), "iron", r=0, caps="")
    b.block(roof.at(.040, .004, 0), (.036, .040, .0016), "water", r=0)
    for x, z, h, tone in ((.150, .100, .052, "tree"), (.158, .050, .046, "tree-2"), (.146, .000, .054, "tree"), (.156, -.050, .044, "tree-2"), (-.172, .060, .050, "tree"),
                          (-.172, -.020, .046, "tree-2"), (-.110, -.094, .040, "tree"), (.060, -.094, .042, "tree-2")):
        tree(b, *g0(x, z, .001), h, tone)
    for x, z, a, tone in ((-.05, -.119, 0, "car"), (.09, -.145, 180, "blue"), (.03, -.145, 180, "slab")):
        car(b, Frame(g0(x, z, .0008), g0.x, g0.y).turned(turn(roll=a)), tone)
    for x, z, tone in ((-.075, -.082, "blue"), (-.068, -.080, "terra"), (-.010, -.088, "iron"), (.028, -.076, "yellow"), (.100, -.088, "sofa"), (-.140, -.090, "terra"), (.108, -.085, "linen")):
        person(b, g0.at(x, z, .001), tone)


def bridge(b, u, y, d, span, rise, wide):
    """Bowstring truss of spaghetti bundles, glued joints, two planes and the bracing between them."""
    n = 12
    xs = np.linspace(-span / 2, span / 2, n + 1)
    arc = lambda x: rise * (1 - (2 * x / span) ** 2) ** .82 if abs(x) < span / 2 - 1e-6 else 0
    low = [np.array([u + x, y, 0]) for x in xs]
    top = [np.array([u + x, y + arc(x), 0]) for x in xs]

    def bundle(p, q, count, r=.0021):
        p, q = np.array(p), np.array(q)
        t = unit(q - p)
        s = unit(np.cross(t, (.3, .2, 1)))
        v = np.cross(t, s)
        spots = [(0, 0)] if count == 1 else [(math.cos(a) * r * 1.9, math.sin(a) * r * 1.9) for a in np.arange(count) * math.tau / count]
        rng = np.random.default_rng(int(abs(p @ (911, 733, 577)) * 100) + 1)
        for a, c in spots:
            j = rng.uniform(-.004, .004, 2)
            b.sweep([p - t * (.003 + j[0]) + s * a + v * c, q + t * (.003 + j[1]) + s * a + v * c], r, "pasta", 5, smooth=True)
    for q in (-1, 1):
        z = np.array([0, 0, d + q * wide / 2])
        for i in range(n):
            bundle(low[i] + z, low[i + 1] + z, 5)
            bundle(top[i] + z, top[i + 1] + z, 6)
            if 0 < i:
                bundle(low[i] + z, top[i] + z, 3)
            if 0 < i < n / 2:
                bundle(top[i] + z, low[i + 1] + z, 3)
            if n / 2 <= i < n - 1:
                bundle(low[i] + z, top[i + 1] + z, 3)
        for i in range(n + 1):
            b.ball(low[i] + z, (.0100, .0092, .0092), "glue", 4, 7)
            if 0 < i < n:
                b.ball(top[i] + z, (.0104, .0094, .0092), "glue", 4, 7)
    a, c = np.array([0, 0, d - wide / 2]), np.array([0, 0, d + wide / 2])
    for i in range(n + 1):
        bundle(low[i] + a, low[i] + c, 3)
        if 1 < i < n - 1:
            bundle(top[i] + a, top[i] + c, 2)
        if i < n:
            bundle(low[i] + (a if i % 2 else c), low[i + 1] + (c if i % 2 else a), 1)
        if 1 < i < n - 2:
            bundle(top[i] + (a if i % 2 else c), top[i + 1] + (c if i % 2 else a), 1)


def rig(b, u, y, d, span, deck):
    """Steel portals under the bridge ends, scale and the hanging stack of weights."""
    b.deck(u, y + .022, d, span + .13, .24, .022, "iron", corner=.012)
    for q in (-1, 1):
        x = u + q * (span / 2 + .008)
        for z in (-.072, .072):
            b.tube((x, y + .022, d + z), (x, deck - .020, d + z), .009, "steel", 20)
            b.lathe((x, y + .022, d + z), (0, 1, 0), [(.018, 0), (.018, .006), (.010, .009)], "iron", 24)
        b.slab(x - .026, deck - .022, d - .092, x + .026, deck - .007, d + .092, "iron", r=.002, steps=1)
        b.slab(x - .024, deck - .007, d - .088, x + .024, deck - .004, d + .088, "rubber", r=0)
    b.slab(u - .010, deck + .003, d - .060, u + .010, deck + .013, d + .060, "steel", r=.002, steps=1)
    b.tube((u, deck + .004, d), (u, deck - .055, d), .0045, "steel", 12)
    # Digital load cell in the line of the hook.
    b.slab(u - .046, deck - .112, d - .014, u + .046, deck - .044, d + .012, "yellow", r=.005, corner=.008)
    b.slab(u - .036, deck - .096, d + .0139, u + .036, deck - .058, d + .0146, "dark", r=0)
    b.sweep(spline([(u, deck - .111, d), (u + .008, deck - .121, d), (u, deck - .132, d), (u - .008, deck - .125, d)], 4), .0022, "steel", 8, smooth=True)
    foot = y + .045
    b.tube((u, deck - .125, d), (u, foot, d), .0048, "steel", 12)
    b.lathe((u, foot - .004, d), (0, 1, 0), [(0, 0), (.092, 0), (.094, .003), (.094, .007), (0, .007)], "steel", 36)
    at = foot + .003
    for r, h, tone in ((.088, .030, "iron"), (.088, .030, "yellow"), (.074, .026, "iron"), (.060, .022, "yellow")):
        b.lathe((u, at, d), (0, 1, 0), [(.006, 0), (r - .002, 0), (r, .002), (r, h - .002), (r - .002, h), (r * .72, h), (r * .70, h - .002), (r * .36, h - .002),
                                        (r * .34, h), (.006, h)], tone, 40)
        at += h + .0006
    for i, (r, h) in enumerate(((.034, .016), (.028, .014), (.022, .012))):       # weights waiting their turn
        x = u + .20 + i * .070
        b.lathe((x, y + .022, d + .045), (0, 1, 0), [(0, 0), (r - .002, 0), (r, .002), (r, h * 1.6), (r - .002, h * 1.7), (r * .3, h * 1.7), (r * .26, h * 2.2), (r * .42, h * 2.6),
                                                      (r * .4, h * 3), (0, h * 3.1)], "brass", 32)


def flat(b, warm, u, y, d):
    """One-bedroom flat at 1:25 with the roof off."""
    w, h = .40, .27
    f = Frame((u, y, d), (1, 0, 0), (0, 0, -1)).turned(turn(roll=0))
    b.prism(rrect(w + .03, h + .03, .008, 4), f, .018, "walnut", r=.002, steps=1)
    z = .018
    b.prism(rrect(w, h, 0), f.at(0, 0, z), .001, "oak", caps="f")
    b.block(f.at(.142, .078, z + .001), (.112, .112, .0008), "stone", r=0, caps="f")
    wall = lambda x0, y0, x1, y1, top=.092: b.prism(rrect(abs(x1 - x0), abs(y1 - y0), 0), f.at((x0 + x1) / 2, (y0 + y1) / 2, z), top, "slab", r=.0006, steps=1)
    t = .006
    wall(-w / 2, h / 2 - t, w / 2, h / 2)
    wall(-w / 2, -h / 2, -w / 2 + t, h / 2)
    wall(w / 2 - t, -h / 2, w / 2, h / 2)
    wall(-w / 2, -h / 2, w / 2, -h / 2 + t, .014)              # cut low towards the visitor
    wall(.002, h / 2 - .115, .002 + t, h / 2)
    wall(.080, .018, w / 2, .018 + t)
    wall(.002, .018, .034, .018 + t)
    q = f.at(0, 0, z + .001)
    # Bedroom.
    b.block(q.at(-.105, .062, 0), (.088, .112, .010), "oak", r=.001, corner=.003, steps=1)
    b.block(q.at(-.105, .060, .010), (.082, .104, .010), "slab", r=.004, corner=.006)
    b.block(q.at(-.105, .040, .0165), (.085, .066, .006), "sofa", r=.003, corner=.005)
    b.block(q.at(-.105, .120, 0), (.092, .006, .044), "terra", r=.002, corner=.002)
    for x in (-.126, -.084):
        b.block(q.at(x, .098, .020), (.034, .020, .008), "linen", r=.0035, corner=.006)
    for x in (-.166, -.044):
        b.block(q.at(x, .114, 0), (.020, .020, .018), "walnut", r=.001, steps=1)
        b.lathe(q(x, .114, .018), q.z, [(.0014, 0), (.0014, .012)], "brass", 8)
        warm.lathe(q(x, .114, .029), q.z, [(.007, 0), (.005, .012)], warm.warm, 16)
    b.block(q.at(-.178, .02, 0), (.030, .10, .072), "oak", r=.001, steps=1)
    # Living room.
    b.block(q.at(-.10, -.066, 0), (.12, .080, .0012), "linen", r=0, corner=.004, caps="f")
    b.block(q.at(-.10, -.108, .003), (.100, .036, .015), "sofa", r=.004, corner=.006)
    b.block(q.at(-.10, -.121, .003), (.100, .012, .032), "sofa", r=.004, corner=.005)
    for x in (-.148, -.052):
        b.block(q.at(x, -.106, .003), (.011, .040, .024), "sofa", r=.004, corner=.004)
    for x, tone in ((-.128, "yellow"), (-.075, "terra")):
        b.block(q.at(x, -.108, .017), (.017, .010, .015), tone, r=.003, corner=.004)
    b.lathe(q(-.10, -.058, 0), q.z, [(.003, 0), (.003, .015), (.021, .016), (.021, .018), (0, .018)], "walnut", 28)
    b.block(q.at(-.10, -.006, 0), (.105, .016, .017), "walnut", r=.001, steps=1)
    b.block(q.at(-.10, -.004, .020), (.070, .0025, .040), "dark", r=0)
    # Dining table with its chairs, kitchen line, bathroom.
    b.lathe(q(.075, -.066, 0), q.z, [(.012, 0), (.003, .003), (.003, .027), (.030, .028), (.030, .031), (0, .031)], "oak", 32)
    for i in range(4):
        a = i * math.pi / 2 + .5
        c = Frame(q(.075 + .040 * math.cos(a), -.066 + .040 * math.sin(a), 0), q.x, q.y).turned(turn(roll=math.degrees(a) - 90))
        b.block(c.at(0, 0, .015), (.017, .017, .003), "terra", r=.001, corner=.004, steps=1)
        b.block(c.at(0, .0085, .015), (.016, .0024, .021), "terra", r=0, corner=.001)
        for m in (-1, 1):
            for n in (-1, 1):
                b.tube(c(m * .006, n * .006, 0), c(m * .006, n * .006, .016), .0009, "iron", 5, caps=False)
    b.block(q.at(.182, -.058, 0), (.024, .135, .034), "slab", r=.001, steps=1)
    b.block(q.at(.182, -.058, .034), (.026, .137, .002), "iron", r=0)
    b.block(q.at(.182, -.030, .0360), (.016, .024, .0004), "steel", r=0, caps="f")
    b.block(q.at(.182, .002, 0), (.026, .030, .070), "steel", r=.002, steps=1)
    b.block(q.at(.176, .080, 0), (.028, .074, .020), "slab", r=.004, corner=.010)
    b.block(q.at(.176, .080, .0201), (.019, .062, .0004), "water", r=0, corner=.008, caps="f")
    b.block(q.at(.116, .117, 0), (.036, .018, .030), "oak", r=.001, steps=1)
    b.lathe(q(.116, .116, .030), q.z, [(.005, 0), (.009, .006), (.008, .006), (.004, .002), (0, .002)], "slab", 16)
    b.lathe(q(.046, -.112, 0), q.z, [(0, 0), (.006, 0), (.008, .012), (0, .012)], "stone", 14)
    b.ball(q(.046, -.112, .026), (.013, .016, .013), "tree", 5, 8)


def microphone(b, u, y, d):
    """Studio microphone on its desk arm, turned to the visitor."""
    b.lathe((u, y, d - .05), (0, 1, 0), [(.062, 0), (.062, .010), (.056, .015), (.012, .018), (.010, .024)], "iron", 40)
    head = np.array([u, y + .31, d])
    b.tube((u, y + .02, d - .05), (u, y + .235, d - .05), .0068, "steel", 20)
    axis = unit(np.array([0, .24, 1.]))
    f = Frame(head, (1, 0, 0), np.cross(axis, (1, 0, 0)))
    r = .030
    b.lathe(head - axis * .085, axis, [(0, 0), (.020, .001), (r - .002, .010), (r, .016), (r, .085)], "graphite", 40)
    b.lathe(head, axis, [(r + .0015, 0), (r + .0015, .008), (r, .009)], "brass", 40)
    dome = [(r * math.cos(a), .050 + r * .95 * math.sin(a)) for a in np.linspace(0, math.pi / 2, 7)]
    b.lathe(head, axis, [(r, .009), (r, .050)] + dome[1:-1] + [(0, .050 + r * .95)], "steel", 40)
    for i in range(20):                                    # ribs of the grille
        a = i * math.tau / 20
        n = f.x * math.cos(a) + f.y * math.sin(a)
        b.sweep([head + axis * .010 + n * (r + .0004), head + axis * .050 + n * (r + .0004), head + axis * .066 + n * r * .86, head + axis * .076 + n * r * .42], .0011,
                "iron", 5, smooth=True)
    for h in (.022, .036, .050):
        ring = [head + axis * h + (f.x * math.cos(a) + f.y * math.sin(a)) * (r + .0004) for a in np.arange(32) * math.tau / 32]
        b.sweep(ring, .0010, "iron", 5, closed=True, smooth=True)
    for q in (-1, 1):                                       # yoke
        b.sweep(spline([(u, y + .225, d - .05), (u + q * .026, y + .240, d - .046), (u + q * .040, y + .275, d - .036), tuple(head + (q * .038, 0, -.034))], 5), .0042, "steel", 10,
                smooth=True)
        b.lathe(head + (q * .031, 0, -.034), (q, 0, 0), [(.010, 0), (.010, .012), (.008, .014), (0, .014)], "iron", 20)


def build(s):
    led = s.paint("led", s.accent, glow=4)
    glass = s.paint("glass", "#d6ecff", rough=.04, alpha=.18, two_sided=True)
    b, shine, g = Craft(s, "set", PAINTS), Craft(s, "shine"), Craft(s, "clear")
    shine.warm, shine.cool = s.paint("window", "#ff9d3c", glow=.62), None
    top = .78
    b.counter(led, .06, 1.99, .07, .74, top)
    building(b, g, glass, shine, 1.375, top, .255)
    deck = top + .36
    rig(b, .625, top, .39, .90, deck)
    bridge(b, .625, deck + .003, .39, .95, .235, .13)
    flat(b, shine, 1.375, top, .585)
    microphone(b, 1.80, top, .50)
    b.slab(1.718, .965, .062, 1.882, 1.815, .092, "black", r=.006, corner=.012)
    b.slab(.080, 1.375, .062, .850, 1.815, .085, "black", r=.004)
    s.add(b)
    s.add(shine, lightmap=False, emissive=True, reflect=True)
    s.add(g, lightmap=False, surface="glass")
    s.screen("main", "screen.png", (.465, 1.595, .0862), (.75, .421875), glow=1.5)
    s.screen("vu", "vu.png", (1.80, 1.39, .0932), (.128, .8192), glow=2.0)
    s.lamp((1.40, 2.12, 1.05), (1.40, 1.05, .30), power=34, color="#f2f6ff", angle=42, size=.05)
    s.lamp((.625, 2.10, 1.1), (.625, 1.15, .38), power=48, color="#fff1dc", angle=46, size=.04)
