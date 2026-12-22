"""Blue swing-top bin with its black bag (p01 p02 p05 p27 p30 p35)."""
import math
import random

import numpy as np

from .context import fillet
from .parts import Frame, Kit, finish, rrect, sizes


def grooved(w, d, r, depth, seg=4):
    """Rounded rectangle with two shallow vertical grooves on each side, always the same vertex count."""
    base = rrect(w, d, r, seg)
    out = []
    k = seg + 1
    for i in range(4):
        out.extend(base[i * k:(i + 1) * k])
        a, b = base[(i + 1) * k - 1], base[((i + 1) * k) % len(base)]
        t = b - a
        n = np.array([t[1], -t[0]]) / np.linalg.norm(t)
        for c in (.2, .8):
            for shift, inward in ((-.034, 0), (-.012, 1), (.012, 1), (.034, 0)):
                out.append(a + t * (c + shift) - n * depth * inward)
    return np.array(out)


def build(ctx):
    s = sizes(ctx)
    b = Kit(ctx, "Bin")
    x, z = s["bin.center"]
    (bw, bd), (rw, rd) = s["bin.base"], s["bin.rim"]
    rim, ridge, bag = s["bin.rimY"], s["bin.ridgeY"], s["bin.bagY"]
    at = Frame((x, 0, z), (1, 0, 0), (0, 0, -1))         # plan axes, z up

    def ring(w, d, r, y, depth=0.):
        line = grooved(w, d, r, depth)
        return np.column_stack([line, np.full(len(line), y)]) @ at.basis.T + at.o
    body = lambda y: (bw + (rw - .03 - bw) * y / rim, bd + (rd - .03 - bd) * y / rim)
    levels = [(.0, -.006, 0), (.004, -.0015, 0), (.012, 0, .0), (.035, 0, .003), (bag + .01, 0, .003)]
    b.skin([ring(body(y)[0] + 2 * g, body(y)[1] + 2 * g, .028, y, k) for y, g, k in levels], "bin", caps="s")
    # Bag folded over the rim: creased band.
    rng = random.Random(3)
    rows = []
    count, levels = 120, 20
    # Sharp folds that run along the band at a slant, each fading in and out on the way round.
    folds = [(rng.uniform(.10, .24), rng.choice((-4, -3, -2, -1, 1, 2, 3, 4)), rng.uniform(0, 1), rng.uniform(.1, .35),
              rng.randint(3, 7), rng.randint(2, 6), rng.uniform(0, math.tau), rng.uniform(.5, 1)) for _ in range(12)]
    for j, y in enumerate(np.linspace(bag, rim + .012, levels)):
        w, d = body(y)
        line = rrect(w + .012, d + .012, .03, 5)
        length = np.linalg.norm(np.roll(line, -1, 0) - line, axis=1).cumsum()
        total = length[-1]
        length = np.concatenate([[0], length])
        loop = np.vstack([line, line[:1]])
        q = np.arange(count) / count * total
        pts = np.column_stack([np.interp(q, length, loop[:, i]) for i in (0, 1)])
        out = pts / np.linalg.norm(pts, axis=1, keepdims=True)
        turn = q / total * math.tau
        crease = sum(a * (1 - np.abs(np.sin(math.pi * (j * rate + turn / math.tau * lean + f + wander * np.sin(turn * k + g))))) ** 4
                     * np.maximum(np.sin(turn * fade + g), 0) for rate, lean, f, wander, k, fade, g, a in folds)
        belly = math.sin(math.pi * j / (levels - 1))
        amount = .001 + .0065 * crease * (.25 + .75 * belly) + .003 * belly * (1 + .5 * np.sin(turn * 3 + 1))
        lift = (.0015 * np.sin(turn * 5 + 1) + .001 * np.sin(turn * 13)) * (j == 0)
        rows.append(np.column_stack([pts + out * np.reshape(amount, (-1, 1)), y + lift]) @ at.basis.T + at.o)
    b.skin(rows, "bag")
    b.skin([rows[0], (rows[0] - (x, 0, z)) * (.955, 1, .955) + (x, 0, z)], "bag", flip=True)
    # Lid: lipped rim, gabled roof with the ridge along z, rounded crown, swing flaps on the slopes.
    lip = .032
    b.skin([ring(rw + 2 * g, rd + 2 * g, .03, y) for y, g in
            ((rim, -.007), (rim + .002, 0), (rim + lip - .006, 0), (rim + lip - .001, -.003), (rim + lip, -.008), (rim + lip, -.04))], "bin-lid")
    foot, top = rim + lip - .001, ridge
    half = rw / 2 - .012
    gable = fillet([(half, foot - .009), (half, foot + .006), (.030, top), (-.030, top), (-half, foot + .006), (-half, foot - .009)],
                   .03, 5)
    long = rd - .026
    end = Frame((x, 0, z - long / 2), (1, 0, 0), (0, 1, 0))
    b.prism(gable, end, long, "bin-lid", r=.006, back=.006, steps=2, crease=30)
    # Arched panel on each gable and its groove.
    height = top - foot
    arch = fillet([(half * .60, foot + .004), (.032, top - height * .10), (-.032, top - height * .10), (-half * .60, foot + .004)],
                  .035, 6)
    for k in (-1, 1):
        face = Frame((x, 0, z + k * (long / 2)), (k, 0, 0), (0, 1, 0))
        b.prism(arch, face.at(0, 0, -.001), .0014, "bin-groove", caps="f")
        shrink = (arch - (0, foot)) * (.95, .965) + (0, foot + .001)
        b.prism(shrink, face.at(0, 0, -.001), .0045, "bin-lid", r=.002, steps=2, crease=30)
    # One swing flap bent over the ridge between two ribs, with a dark slit under each free edge.
    slope = np.array([half - .030, foot + .006 - top])
    run = np.linalg.norm(slope)
    slope /= run
    out = np.array([-slope[1], slope[0]])
    reach = run * .80

    def band(lift, reach):
        c, e = np.array([.030, top]) + out * lift, np.array([.030, top]) + slope * reach
        right = [e - out * .003, e + out * lift, c]
        return fillet([*right, *((-px, py) for px, py in right[::-1])], .03, 5)
    span = long * .74
    b.prism(band(.0022, reach), Frame((x, 0, z - span / 2), (1, 0, 0), (0, 1, 0)), span, "bin-lid", r=.0018, back=.0018, steps=1,
            crease=30)
    for k in (-1, 1):
        rib = Frame((x, 0, z + k * (span / 2 + .003) - .0035), (1, 0, 0), (0, 1, 0))
        b.prism(band(.0045, reach + .008), rib, .007, "bin-lid", r=.0025, back=.0025, steps=2, crease=30)
        spot = np.array([.030, top]) + slope * (reach + .0025)
        slit = Frame((x + k * spot[0], spot[1], z), (0, 0, -k), (-k * slope[0], -slope[1], 0))
        b.block(slit.at(0, 0, -.001), (span * .96, .004, .0018), "dark", r=0, caps="f")
    finish(ctx, b, "loose")
