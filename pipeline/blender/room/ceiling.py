"""Slab with raised joints, rear step, perforated trays with their hangers, conduits and loose cables."""
import math
import random

import numpy as np

from .context import fillet, sag


def tray_lines(ctx, values=None):
    """Bottom centre line of each tray, white wall -> windows, following the slope of the ceiling."""
    v = values or ctx.v
    lines = []
    for i in range(9):
        depth = v[f"tray{i}"]
        y = v["Y"] + v["slope"] * depth / v["L"] - (v["rearStep"] if i > 6 else 0) - v[f"drop{i}"]
        lines.append((np.array([0, y, -depth]), np.array([-v["W"], y + v["tilt"], -depth])))
    return lines


def on_tray(ctx, i, mark):
    return ctx.marks.on_line(mark, *tray_lines(ctx, ctx.base)[i])[:, 0]


def on_slab(ctx, depth, mark):
    """Marks cast on the slab level found at a measured depth."""
    base = ctx.base
    return ctx.marks.on_plane(mark, (0, base["Y"] + base["slope"] * depth / base["L"], 0), (0, 1, 0))


def tray_ends(ctx, i):
    """x where the tray starts at the white wall and stops at the windows."""
    ends = ctx.marks["trayEnds"]
    find = lambda key: float(np.mean([on_tray(ctx, i, k) for k in ends[key]])) if key in ends else None
    white, window = find(f"C{i + 1}white"), find(f"C{i + 1}")
    limit = -ctx.v["W"] + ctx.d["bevel"]
    return white or -ctx.d["bevel"], max(window or limit, limit)


def perforated(b, ctx, a, end, paint, dark, plain=()):
    """Square channel from a to end, slots on the underside. `plain` lists hidden stretches (metres from a)."""
    d = ctx.d
    s, pitch = d["tray.size"], d["tray.pitch"]
    a, end = np.asarray(a, float), np.asarray(end, float)
    length = np.linalg.norm(end - a)
    t = (end - a) / length
    side = np.cross(t, (0, 1, 0))
    side /= np.linalg.norm(side)
    up = np.cross(side, t)
    c = d["tray.fold"]
    at = lambda x, y, z: a + t * x + up * y + side * z
    # Sides: folded lower edge and two pressed grooves (p36).
    g, gh = d["tray.groove"], s * .09
    side_line = [(s / 2 - c, 0), (s / 2, c)]
    for level in (s * .36, s * .68):
        side_line += [(s / 2, level - gh), (s / 2 - g, level - gh * .3), (s / 2 - g, level + gh * .3), (s / 2, level + gh)]
    side_line = np.array(side_line + [(s / 2, s)])
    seg = np.diff(side_line, axis=0)
    seg_n = np.column_stack([seg[:, 1], -seg[:, 0]]) / np.linalg.norm(seg, axis=1)[:, None]
    for k in (-1, 1):
        verts, normals, faces = [], [], []
        for q, n in enumerate(seg_n):
            soft = [(0, -1), (1, 0)] if q == 0 else [n, n]
            for x in (0, length):
                for (z, y), (nz, ny) in zip(side_line[q:q + 2], soft):
                    verts.append(at(x, y, z * k))
                    normals.append(up * ny + side * nz * k)
            faces.append((4 * q, 4 * q + 1, 4 * q + 3, 4 * q + 2)[::-k])
        b.mesh(verts, normals, faces, paint)
    # Lid seen through the slots, and the outer top.
    w = s / 2 - c
    b.mesh([at(0, s * .8, -w), at(length, s * .8, -w), at(length, s * .8, w), at(0, s * .8, w)], [-up] * 4, [(0, 1, 2, 3)],
           dark)
    b.mesh([at(0, s, -s / 2), at(length, s, -s / 2), at(length, s, s / 2), at(0, s, s / 2)], [up] * 4, [(3, 2, 1, 0)], paint)
    for x, n, order in ((0, -t, 1), (length, t, -1)):
        b.mesh([at(x, 0, -s / 2), at(x, s, -s / 2), at(x, s, s / 2), at(x, 0, s / 2)], [n] * 4, [(0, 1, 2, 3)[::order]], paint)
    # Underside, cell by cell. Hidden stretches collapse into one quad.
    count = max(1, round(length / pitch))
    step = length / count
    hx, hz = d["tray.slotLength"] / 2, d["tray.slotWidth"] / 2
    q = hz * .55
    slot = [(-hx, -hz + q), (-hx + q, -hz), (hx - q, -hz), (hx, -hz + q), (hx, hz - q), (hx - q, hz), (-hx + q, hz),
            (-hx, hz - q)]
    run = None
    for i in range(count + 1):
        x0, x1 = i * step, (i + 1) * step
        solid = i < count and any(lo < x0 and x1 < hi for lo, hi in plain)
        if solid:
            run = x0 if run is None else run
            continue
        if run is not None:
            b.mesh([at(run, 0, -w), at(x0, 0, -w), at(x0, 0, w), at(run, 0, w)], [-up] * 4, [(0, 1, 2, 3)], paint)
            run = None
        if i == count:
            break
        mid = (x0 + x1) / 2
        verts = [at(x0, 0, -w), at(x1, 0, -w), at(x1, 0, w), at(x0, 0, w)] + [at(mid + p, 0, z) for p, z in slot]
        b.mesh(verts, [-up] * 12, [(0, 1, 6, 5), (1, 7, 6), (1, 2, 8, 7), (2, 9, 8), (2, 3, 10, 9), (3, 11, 10),
                                   (3, 0, 4, 11), (0, 5, 4)], paint)


def slab(ctx):
    v, d = ctx.v, ctx.d
    W, L, beam = v["W"], v["L"], v["beamZ"]
    b = ctx.batch("Ceiling")
    # Half width of the smooth ridge above each tray, from its visible edge in two photos.
    found = [abs(-on_slab(ctx, ctx.base[f"tray{int(key[1]) - 1}"], mark)[0, 2] - v[f"tray{int(key[1]) - 1}"])
             for key, marks in ctx.marks["rolls"].items() for mark in marks]
    print("ridge edges", [round(q, 3) for q in found])
    half, tall = float(np.mean(found)), d["roll.height"]
    print(f"ceiling ridge half width {half:.3f} m from {len(found)} marks")
    profile = [(0., 0.)]
    for i in range(7):
        for a in np.linspace(-1, 1, 11):
            profile.append((v[f"tray{i}"] + a * half, tall * math.sqrt(max(0, 1 - a * a)) ** 1.2))
    profile = [q for q in profile if q[0] < beam] + [(beam, 0.)]

    def strip(points, low):
        z = np.array([-q[0] for q in points])
        y = np.array([ctx.ceiling(0, -q[0], low) - q[1] for q in points])
        slope = np.gradient(y, z)
        normals = np.column_stack([0 * z, -np.ones_like(z), slope])
        normals /= np.linalg.norm(normals, axis=1, keepdims=True)
        verts = np.vstack([np.column_stack([0 * z, y, z]), np.column_stack([0 * z - W, y + v["tilt"], z])])
        n = len(z)
        b.mesh(verts, np.vstack([normals, normals]), [(k, n + k, n + k + 1, k + 1) for k in range(n - 1)], "ceiling",
               ctx.uv("ceiling", verts, (0, -1, 0)))
    strip(profile, False)
    strip([(beam, 0.), (L, 0.)], True)
    # Vertical face of the step, lower edge eased.
    r = d["bevel"] * 2
    low, high = ctx.ceiling(0, -beam, True), ctx.ceiling(0, -beam, False)
    t = v["tilt"]
    pts = [(-W, low + t + r, -beam), (0, low + r, -beam), (0, high, -beam), (-W, high + t, -beam)]
    b.quad(*pts, "ceiling", ctx.uv("ceiling", [(x, y, z - y + low) for x, y, z in pts], None))
    n0, n1 = (0, 0, 1), (0, -1, 0)
    pts = [(-W, low + t, -beam - r), (0, low, -beam - r), (0, low + r, -beam), (-W, low + t + r, -beam)]
    b.mesh(pts, [n1, n1, n0, n0], [(0, 1, 2, 3)], "ceiling", ctx.uv("ceiling", pts, None))
    joints(ctx, b)
    # Round cover painted over near the brick corner (p16).
    r0, (x, z) = d["cover.radius"], d["cover.fromCorner"]
    y = ctx.ceiling(-x, -L + z)
    b.lathe((-x, y + d["film.lift"], -L + z), (0, -1, 0), [(r0, 0), (r0 * .96, d["cover.height"]), (0, d["cover.height"] * 1.2)], "ceiling", 28)
    ctx.add(b.object(), "ceiling", "ceiling", "ceiling")


def joints(ctx, b):
    """Hand-filled joints between slab panels: a low irregular bead (p38, p39)."""
    v, d = ctx.v, ctx.d
    depths = [ctx.m["frontSeams"][0]] + [v[f"seam{i}"] for i in range(2, 6)]
    for marks in ctx.marks["seams"].values():
        depths.append(-float(np.mean([on_slab(ctx, 0, k)[0, 2] for k in marks])))
    print("ceiling joints at", " ".join(f"{q:.2f}" for q in sorted(depths)))
    rng = random.Random(7)
    for depth in depths:
        verts, normals = [], []
        steps = 40
        for i in range(steps + 1):
            x = -v["W"] * i / steps
            y = ctx.ceiling(x, -depth, False)
            w = d["seam.width"] * rng.uniform(.6, 1.15) / 2
            h = d["seam.height"] * rng.uniform(.5, 1.2)
            z = -depth + rng.uniform(-1, 1) * d["seam.width"] * .12
            verts += [(x, y, z - w), (x, y - h, z), (x, y, z + w)]
            normals += [(0, -.8, -.6), (0, -1, 0), (0, -.8, .6)]
        faces = []
        for i in range(steps):
            k = 3 * i
            faces += [(k, k + 3, k + 4, k + 1), (k + 1, k + 4, k + 5, k + 2)]
        b.mesh(verts, normals, faces, "ceiling", ctx.uv("ceiling", verts, (0, -1, 0)))


def hangers(ctx, b, paint):
    """Clamps with straps on the slab; threaded rods where C8 crosses the step."""
    d, s = ctx.d, ctx.d["tray.size"]
    lines, at = tray_lines(ctx), {}
    for key, places in ctx.marks["brackets"].items():
        i = int(key[1]) - 1
        at[i] = [float(np.mean([on_tray(ctx, i, k) for k in marks])) for marks in places]
    # Rows seen only in part repeat the usual three positions where no strap was found: assumed.
    usual = [float(np.mean([xs[k] for xs in at.values() if len(xs) == 3])) for k in range(3)]
    reach = min(abs(a - b) for a in usual for b in usual if a != b) * .5
    for i in range(9):
        seen = at.get(i, [])
        if len(seen) < 3:
            at[i] = seen + [x for x in usual if all(abs(x - q) > reach for q in seen)]
    print("hangers", {f"C{i + 1}": [round(x, 2) for x in sorted(at[i])] for i in range(9)})
    w, t, foot = d["bracket.width"], d["bracket.sheet"], d["bracket.foot"]
    grip, thin = s + 2 * t, t * .3
    for i, (a, _) in enumerate(lines):
        y, z = a[1], a[2]
        for x in at[i]:
            y0 = y + ctx.v["tilt"] * -x / ctx.v["W"]
            roof = ctx.ceiling(x, z, low=i > 7) - (d["roll.height"] if i < 7 else 0)
            b.box((x, y0 + s / 2 - t / 2, z), (w, s + t, grip), paint, thin)
            if i == 7:
                rise = d["rod.tab"]
                b.box((x, y0 + s + rise / 2, z + s / 2 + t / 2), (w, rise, t), paint, thin)
                b.box((x, y0 + s + rise, z), (w, t, grip + foot * .3), paint, thin)
                b.tube((x, y0 + s + rise * .8, z), (x, roof, z), d["rod.radius"], paint, 6)
                r = d["rod.radius"] * 3
                b.lathe((x, roof, z), (0, -1, 0), [(r, 0), (r, t), (r / 2, t * 2), (0, t * 2.5)], paint, 8)
            else:
                b.box((x, (y0 + s + roof) / 2, z + grip / 2 + t / 2), (w, max(roof - y0 - s, t) + t * 4, t), paint, thin)
                b.box((x, roof - t / 2, z + grip / 2 + foot / 2), (w, t, foot), paint, thin)


def fittings(ctx):
    """One mesh for everything painted or metallic under the slab."""
    return ctx.shared("CeilingFittings", "ceiling", "prop", "fittings")


def build(ctx):
    from .lights import luminaires
    v, d, marks = ctx.v, ctx.d, ctx.marks
    slab(ctx)
    paint, dark, silver, cable = (ctx.finish_of(k) for k in ("tray", "tray-inside", "fixture-silver", "cable"))
    s, tilt = d["tray.size"], lambda x: v["tilt"] * -x / v["W"]

    b = fittings(ctx)
    lamps, lines = luminaires(ctx), tray_lines(ctx)
    point = lambda i, x: np.array([x, lines[i][0][1] + tilt(x), lines[i][0][2]])
    ends = [tray_ends(ctx, i) for i in range(9)]
    for i in range(9):
        start, stop = ends[i]
        half = lamps.length / 2 - d["tray.pitch"]
        plain = [(start - x - half, start - x + half) for x in lamps.centers[i]]
        perforated(b, ctx, point(i, start), point(i, stop), paint, dark, plain)
    hangers(ctx, b, paint)

    # C8 stops short of the white wall: a channel drops from its end and runs to the wall (p24, p40).
    end, low = point(7, ends[7][0]), d["jog.drop"]
    b.box(end + (s * .5, s / 2 - low / 2, 0), (s, low + s, s), paint, d["tray.fold"])
    b.span((end[0] + s, end[1] - low, end[2] - s / 2), (0, end[1] - low + s, end[2] + s / 2), paint, d["tray.fold"], skip="+x")
    b.sweep(sag(end + (s * .5, s * .8, -s * .3), (-d["film.lift"], end[1] - low + s, end[2] - s * .3), -d["cable.thin"] * 3, 8),
            d["cable.thin"], cable, 6)

    # Link between C6 and C7 beside the white wall, joined by L plates; and the run on the window beam from C7 to the step.
    x = -d["link.offset"]
    a, c = point(5, x) - (0, 0, s / 2), point(6, x) + (0, 0, s / 2)
    perforated(b, ctx, a, c, paint, dark)
    for q, k in ((a, -1), (c, 1)):
        b.box(q + (0, -d["bracket.sheet"] / 2, k * s * .5), (s, d["bracket.sheet"], s * 1.6), paint, d["bracket.sheet"] * .3)
    x = -v["W"] + s * .75
    top = lambda depth: ctx.ceiling(x, -depth, False) - s - d["bevel"]
    perforated(b, ctx, (x, top(v["tray6"]), -v["tray6"] - s), (x, top(v["beamZ"]), -v["beamZ"]), paint, dark)

    duct(ctx, b, silver, dark)

    # Thin painted pipe in the corner of the white wall, C5 to C6.
    r = d["cornerPipe.radius"]
    b.sweep([(-r, ctx.ceiling(0, -z) - r, -z) for z in (v["tray4"], (v["tray4"] + v["tray5"]) / 2, v["tray5"])], r, paint, 8)

    # Loose cables.
    thin, thick = d["cable.thin"], d["cable.thick"]
    vee = [on_slab(ctx, ctx.base["tray3"], k)[0] - (0, d["tray.gap"], 0) for k in marks["cableV"]]
    for q in (vee[0], vee[2]):
        q[1] -= s * .5
    b.sweep(vee, thin, cable, 6)
    loop = [on_slab(ctx, ctx.base["tray5"], k)[0] - (0, d["tray.gap"] * 2, 0) for k in marks["cableLoop"]]
    b.sweep(fillet(loop, s * 2, 5), thin, cable, 6)
    # Black cable slung along the olive beam from C4 to C5, and clipped from C6 to the second pier.
    face = -v["W"] + thick * 1.2
    end = lambda i: np.array([face, lines[i][1][1], lines[i][1][2]])
    b.sweep(sag(end(3), end(4), d["cable.sag"], 14), thick, cable, 8)
    pier = v["J"] - ctx.m["windowPier.J.width"] / 2
    level = end(5)[1] + thick
    b.sweep(fillet([end(5), (face, level, end(5)[2] - s * 3), (face, level, -pier)], s, 4), thick, cable, 8)
    for f in (.3, .8):
        z = end(5)[2] * (1 - f) - pier * f
        b.box((face, level, z), (thick * 2.6, thick * 2.8, thick * 1.5), paint, d["bracket.sheet"] * .5)


def duct(ctx, b, paint, dark):
    """Closed channel fixed to the slab from C6 to the step, with one joint and an open dark end (p24, p39)."""
    v, d, m = ctx.v, ctx.d, ctx.marks["channel"]
    spot = lambda key: np.mean([on_slab(ctx, ctx.base["tray6"], k)[0] for k in m[key]], axis=0)
    x, far, near = spot("side")[0], -spot("end")[2], v["tray5"]
    far = min(far, v["beamZ"] - d["bevel"])
    w, h, e = d["duct.width"], d["duct.height"], d["bevel"]
    print(f"closed duct x {x:.2f}, {near:.2f} to {far:.2f}")
    roof = lambda depth: ctx.ceiling(x, -depth, False)
    # Trapezoid section, narrow side down; the path runs towards the step, so profile x points to -x.
    ring = [(-w / 2, 0), (-w * .40, -h + e), (-w * .40 + e, -h), (w * .40 - e, -h), (w * .40, -h + e), (w / 2, 0)]
    joint = (near + far) / 2
    gap = d["bracket.sheet"] * .4
    for a, c in ((near, joint - gap), (joint + gap, far)):
        b.sweep([(x, roof(a), -a), (x, roof(c), -c)], profile=ring, material=paint, up=(0, 1, 0))
    b.sweep([(x, roof(joint) - gap, -joint + gap * 2), (x, roof(joint) - gap, -joint - gap * 2)],
            profile=[(q[0] * .97, q[1] * .97) for q in ring], material=dark, up=(0, 1, 0), caps=False)
    b.box((x, roof(far) - h * .5, -far), (w * .5, h * .55, gap * 2), dark, 0)
