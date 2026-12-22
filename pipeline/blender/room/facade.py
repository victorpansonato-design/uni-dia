"""Entrance facade: painted posts and rails, glazing, sliding leaf, artwork on the glass and four grey roller shades."""
import math

import numpy as np

from .shades import chain, roller


def pane(b, frame, lo, hi, glass, edge):
    """Glass sheet facing Z or X (its thin axis): two faces in glass, the four narrow ones opaque, in the frame's mesh."""
    lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
    size, c = hi - lo, (lo + hi) / 2
    thin = int(np.argmin(size))
    b.box(c, size, glass, 0, skip="".join(s + "xyz"[a] for a in range(3) if a != thin for s in "-+"))
    frame.box(c, size, edge, 0, skip="-" + "xyz"[thin] + "+" + "xyz"[thin])


def joinery(ctx):
    """One mesh for posts, rails, jambs and hardware of the facade and the windows."""
    return ctx.shared("Joinery", "facade", "prop", "joinery")


def glazing(ctx):
    return ctx.shared("Glass", "facade", "glass")


def glass_art(ctx):
    return ctx.shared("GlassArt", "facade", "prop")


def bands(b, ctx, x0, x1, z, y0, y1, paint, axis=0, uvs=None):
    """Pair of vinyl stripes; the gap is a quarter of a stripe (assets/graphics/index.json)."""
    bar = (y1 - y0) * 4 / 9
    for lo in (y0, y1 - bar):
        if axis == 0:
            b.quad((x0, lo, z), (x1, lo, z), (x1, lo + bar, z), (x0, lo + bar, z), paint, uvs)
        else:
            b.quad((z, lo, x1), (z, lo, x0), (z, lo + bar, x0), (z, lo + bar, x1), paint, uvs)


def band_heights(ctx):
    marks = ctx.marks
    found = np.mean([marks.on_plane(k, (0, 0, 0), (0, 0, 1))[:, 1] for k in marks["bands"]], axis=0)
    return found.min(), found.max()


def quad_from(ctx, mark, point, normal):
    """Artwork corners TL, TR, BR, BL as read, straightened to a rectangle: centre and size on the plane."""
    q = ctx.marks.on_plane(mark, point, normal)
    axis = 0 if abs(normal[2]) > .5 else 2
    left, right = (q[0, axis] + q[3, axis]) / 2, (q[1, axis] + q[2, axis]) / 2
    top, bottom = (q[0, 1] + q[1, 1]) / 2, (q[2, 1] + q[3, 1]) / 2
    return (left + right) / 2, (top + bottom) / 2, abs(right - left), abs(top - bottom)


def build(ctx):
    v, m, d, marks = ctx.v, ctx.m, ctx.d, ctx.marks
    W, kx = v["W"], marks.stretch[0]
    frame, z1 = m["frameWidth"], d["frame.outer"]
    top, head = np.mean([marks.on_plane(k, (0, 0, z1), (0, 0, 1))[:, 1] for k in marks["header"]], axis=0)
    tall = top - head
    print(f"header {head:.3f} to {top:.3f}")
    z0 = z1 - d["frame.depth"]
    sash, bevel, film = d["frame.sash"], d["bevel"], d["film.lift"]
    rail, sill, screw = d["frame.rail"], d["frame.sill"], d["frame.screw"]
    white, alu, dark, glass = (ctx.finish_of(k) for k in ("frame", "aluminium", "track", "glass"))
    steel = alu
    roof = lambda x: ctx.ceiling(x, 0)

    jamb = -v["jamb"]
    door = -(v["door"] + v["jamb"])                # inner edge of the post beside the leaf
    posts = [(door - frame, door), (-v["U"] - frame * .46, -v["U"] + frame * .46), (-W, -W + frame * .8)]
    b = joinery(ctx)
    b.span((jamb, 0, z0), (frame * .62, roof(0), z1), white, bevel, skip="-y+y")
    for x0, x1 in posts:
        b.span((x0, 0, z0), (x1, roof(x0), z1), white, bevel, skip="-y+y")
        for k in (-1, 0, 1):
            if x0 > -W:
                b.lathe(((x0 + x1) / 2 + k * frame * .3, roof(x0) - frame * .2, z1), (0, 0, 1), [(screw, 0), (screw, screw / 6), (0, screw / 3)],
                        steel, 8)
    # Header over the opening, deeper than the rails of the fixed bays, with the track underneath.
    b.span((door, head, z0), (jamb, head + tall, z1 + bevel), white, bevel, skip="-x+x")
    b.span((door, head + tall * .55, z1 + bevel * .8), (jamb, head + tall * .562, z1 + bevel * 1.3), dark, 0, skip="-x+x-z")
    rail_end = float(marks.on_plane(marks["railEnd"][0], (0, 0, -d["leaf.offset"]), (0, 0, 1))[0, 0])
    zl = -d["leaf.offset"]
    low, lip = d["track.height"], d["track.lip"]
    b.span((rail_end, head - low * .4, zl - low), (jamb, head + low, zl + low), alu, bevel)
    b.span((door, head - low, z0 + lip), (jamb, head, z1 - lip * 2), dark, 0, skip="-x+x+y")
    for k in (1, 3):
        b.span((door, head - low - lip * .4, z0 + lip * (k + 1)), (jamb, head - low, z0 + lip * (k + 2)), alu, 0, skip="-x+x+y")
    b.span((door, roof(0) - sash, z0 + rail), (jamb, roof(0), z1 - rail), white, bevel, skip="-x+x+y")

    bays = [(posts[1][1], posts[0][0]), (posts[2][1], posts[1][0])]
    for x0, x1 in bays:
        b.span((x0, head + tall * .3, z0), (x1, head + tall, z1 - bevel * 2), white, bevel, skip="-x+x")
        b.span((x0, 0, z0 + rail / 2), (x1, sill, z1 - rail / 2), white, bevel, skip="-x+x-y")
        b.span((x0, roof(x0) - sash, z0 + rail), (x1, roof(x0), z1 - rail), white, bevel, skip="-x+x+y")
    # Glazing beads around every opening.
    y_low, y_mid = sill, head + tall * .3
    openings = [(x0, x1, y_low, y_mid) for x0, x1 in bays] + [
        (x0, x1, head + tall, roof(x0) - sash) for x0, x1 in bays + [(door, jamb)]]
    s, zg, q = sash * .5, 0., d["frame.bead"] / 2
    for x0, x1, lo, hi in openings:
        for face in (-1, 1):
            z = zg + face * (q + d["glass.thickness"] / 2)
            for box in (((x0, lo, z - q), (x0 + s, hi, z + q)), ((x1 - s, lo, z - q), (x1, hi, z + q)),
                        ((x0 + s, lo, z - q), (x1 - s, lo + s, z + q)),
                        ((x0 + s, hi - s, z - q), (x1 - s, hi, z + q))):
                b.span(*box, white, bevel * .5)
    # Strike plate on the jamb and floor guide of the leaf.
    leaf_edge = float(np.mean([marks.on_plane(k, (0, 0, zl), (0, 0, 1))[0, 0] for k in marks["leafEdge"]]))
    lock = marks.on_plane(marks["lock"][0], (0, 0, zl), (0, 0, 1))[0]
    ly = lock[1]
    st, sh_, sd = d["strike.size"]
    b.span((jamb - st, ly - sh_ / 2, zl - sd * .4), (jamb + bevel, ly + sh_ / 2, zl + sd * .6), white, bevel * .6)
    b.span((jamb - st - film, ly - sh_ / 7, zl - sd / 8), (jamb, ly + sh_ / 7, zl + sd / 6), dark, 0)
    guide = [marks.on_plane(k, (0, 0, zl), (0, 0, 1))[0, 0] for k in marks["guide"]]
    gw, gh, wall = d["guide.size"]
    for k in (-1, 1):
        inner, outer = sorted((zl + k * (gw / 2 - wall), zl + k * gw / 2))
        b.span((min(guide), 0, inner), (max(guide), gh, outer), alu, wall * .2, skip="-y")
    b.span((min(guide), 0, zl - gw / 2), (max(guide), wall, zl + gw / 2), alu, 0, skip="-y")

    # Lock: white shell with a curved inner side, two discs and the dark cylinder (p02).
    lw, lh = ctx.graphic_size("door-lock")
    half, disc = d["lock.depth"] / 2, d["lock.disc"]
    curve = [(leaf_edge + bevel, ly - lh / 2), (leaf_edge + bevel, ly + lh / 2)]
    curve += [(leaf_edge - lw + lw * .22 * (abs(t) ** 2.2), ly + t * lh / 2) for t in np.linspace(1, -1, 9)]
    curve = np.array(curve)
    k = len(curve)
    for zf in (-1, 1):
        plane = zl + zf * half
        b.mesh([(x, y, plane) for x, y in curve], [(0, 0, zf)] * k, [range(k) if zf > 0 else range(k)[::-1]], white)
        for dy, rad, mat in ((.34, .13, white), (-.34, .13, white), (0, .13, dark)):
            r = rad * lh / 2 * 1.4
            b.lathe((leaf_edge - lw * .45, ly + dy * lh, plane), (0, 0, zf), [(r, 0), (r, disc * .6), (r - disc * .4, disc), (0, disc)],
                    mat, 14)
    out = np.roll(curve, -1, axis=0) - curve
    normals = np.column_stack([out[:, 1], -out[:, 0], 0 * out[:, 0]])
    ccw = 1 if np.sum(curve[:, 0] * np.roll(curve[:, 1], -1) - np.roll(curve[:, 0], -1) * curve[:, 1]) > 0 else -1
    normals = ccw * normals / np.linalg.norm(normals, axis=1, keepdims=True)
    for i in range(k):
        p, q = curve[i], curve[(i + 1) % k]
        order = (0, 1, 2, 3)[::-ccw]
        b.mesh([(*p, zl - half), (*p, zl + half), (*q, zl + half), (*q, zl - half)], [normals[i]] * 4, [order], white)
    # Roller clamp near the top corner of the leaf.
    b.box((leaf_edge - low * 1.6, head - low * 3.4, zl), (low * 1.2, low * 2.6, low * 1.3), alu, bevel)
    # Back plate of the room sign.
    cx, cy, *_ = quad_from(ctx, marks["sign"][0], (0, 0, z1), (0, 0, 1))
    sw, sh = ctx.graphic_size("room-sign")
    b.box((cx, cy, d["sign.depth"] * 1.5), (sw, sh, d["sign.depth"]), white, d["sign.depth"] * .2)

    g = glazing(ctx)
    t = d["glass.thickness"] / 2
    gap = d["glass.joint"] / 2
    first = [bays[0][0]] + sorted(-x * kx for x in m["glassSeamsFromWhite"]) + [bays[0][1]]
    second = list(np.linspace(*bays[1], 4))
    for xs in (first, second):
        for x0, x1 in zip(xs, xs[1:]):
            for lo, hi in ((y_low, y_mid), (head + tall, roof(x0) - sash)):
                pane(g, b, (x0 + gap, lo, zg - t), (x1 - gap, hi, zg + t), glass, dark)
    pane(g, b, (door, head + tall, zg - t), (jamb, roof(0) - sash, zg + t), glass, dark)
    hidden = float(marks.on_plane(marks["leafHidden"][0], (0, 0, zl), (0, 0, 1))[0, 0])
    print(f"sliding leaf {leaf_edge:.2f} -> {hidden:.2f}, lock at {ly:.2f}, sign {sw:.3f} x {sh:.3f}")
    pane(g, b, (hidden, d["leaf.clearance"], zl - t), (leaf_edge, head + d["leaf.clearance"], zl + t), glass, dark)

    a = glass_art(ctx)
    a.decal((cx, cy, d["sign.depth"] * 2 + film), (1, 0, 0), (0, 1, 0), ctx.graphic("room-sign"), (sw, sh))
    lx, y, *_ = quad_from(ctx, marks["logo"][0], (0, 0, 0), (0, 0, 1))
    gw, gh = ctx.graphic_size("entrance-logo")
    glued = zg + t + film
    a.decal((lx, y, glued), (1, 0, 0), (0, 1, 0), ctx.graphic("entrance-logo", two_sided=True), (gw, gh))
    blue = ctx.finish_of("vinyl-blue")
    y0, y1 = band_heights(ctx)
    ctx.band = (y0, y1)
    print(f"logo {gw:.2f} x {gh:.2f} at {lx:.2f}, {y:.2f}; bands {y0:.3f} to {y1:.3f}")
    bands(a, ctx, bays[0][0], lx - gw * .49, glued, y0, y1, blue)
    bands(a, ctx, lx + gw * .47, bays[0][1], glued, y0, y1, blue)
    bands(a, ctx, *bays[1], glued, y0, y1, blue)
    bands(a, ctx, hidden + (leaf_edge - hidden) * .18, leaf_edge, zl + t + film, y0, y1, blue)
    shades(ctx, white, alu)


def shades(ctx, white, alu):
    marks, d, W = ctx.marks, ctx.d, ctx.v["W"]
    z = -d["shade.offset"]
    edges = [float(np.median([marks.on_plane(k, (0, 0, z), (0, 0, 1))[0, 0] for k in group]))
             for group in marks["shadeEdges"]] + [-W + d["shade.tube"] * 3]
    print("entrance shades", " ".join(f"{e:.2f}" for e in edges))
    f, h, cloth = ctx.shared("Shades", "windows", "blind", "shades"), joinery(ctx), ctx.finish_of("shade")
    clear, wave, crease = d["shade.clearance"], d["shade.wave"], d["shade.crease"]
    for i in range(4):
        x1, x0 = edges[i], edges[i + 1]
        if i < 2:
            pts = np.array([marks.on_plane(k, (0, 0, z), (0, 0, 1))[0] for k in marks["shadeBottom"][i]])
            low = float(np.clip(pts[:, 1].mean(), clear * .5, None))
        else:
            low = clear
        top = ctx.ceiling(x0, z) - d["shade.tube"] * 2
        rng = np.random.default_rng(20 + i)
        phase = rng.uniform(0, 6.28, 3)
        width, height = x1 - x0, top - low

        def bulge(s, t, i=i, phase=phase):
            """Offset of the cloth: s along the width from the door side, t down from the tube."""
            out = wave * t * math.sin(5.1 * s + phase[0]) + wave * .65 * t * t * math.sin(11.3 * s + phase[1])
            if i == 0:                             # the diagonal crease of p30 and p38, and the slack corner of p01
                line = .30 + .42 * (t - .25)
                out += crease * min(1, max(0, (t - .2) * 2.2)) * math.exp(-((s - line) / .085) ** 2)
                out -= crease * 1.3 * max(0, t - .72) * 3 * math.exp(-((s - .93) / .07) ** 2)
            if i == 1:
                out += crease * 1.2 * max(0, t - .6) * math.exp(-((s - .10) / .08) ** 2)
            return out
        roller(ctx, f, h, (x1, top, z), (x0, top, z), low, bulge, cloth, alu, white, normal=(0, 0, -1), back=False,
               columns=22, rows=16)
    drop = d["chain.drop"]
    y = ctx.ceiling(0, z) - d["shade.tube"] * 2
    side = d["chain.side"]
    for x in (edges[0] + side * 2, edges[2] + side, edges[4] - side * 2):
        chain(ctx, h, (x, y, z - side), drop, white, along=(0, 0, 1))
