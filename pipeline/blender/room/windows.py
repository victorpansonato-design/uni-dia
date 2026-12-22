"""Window wall: olive piers and beam, three glazed bays, seven solar shades with their chains, stickers on the glass."""
import math

import numpy as np

from .context import fillet
from .facade import band_heights, bands, glass_art, glazing, joinery, pane, quad_from
from .shades import chain, roller


def build(ctx):
    v, m, d, marks = ctx.v, ctx.m, ctx.d, ctx.marks
    W, L, beam = v["W"], v["L"], v["beamZ"]
    kx, _, kz = marks.stretch
    bevel = d["bevel"]
    face, deep = -W, -W - d["window.glassOffset"] - d["window.jamb"] * .6
    glass_x = -W - d["window.glassOffset"]
    olive, dark, white, alu, glass = (ctx.finish_of(k) for k in (
        "olive", "skirting", "frame", "aluminium", "glass"))
    piers = [(v[k] - m[f"windowPier.{k}.width"] / 2, v[k] + m[f"windowPier.{k}.width"] / 2) for k in "IJ"]
    # Head of the bays: under the olive beam, which shrinks to a narrow band below the low slab (p36, p39).
    high = ctx.ceiling(-W, -piers[1][1], False) - m["windowBeamHeight"]
    low = min(high, ctx.ceiling(-W, -L, True) - d["window.lowBand"])
    tops = [high, high, low]
    b, foot = ctx.shared("Trim", "shell", "wall", "joinery"), d["skirting.depth"]
    b.span((deep, high, -beam), (face, ctx.ceiling(-W, 0) + bevel, 0), olive, bevel, skip="+y-x+z-z")
    b.span((deep, low, -L), (face, ctx.ceiling(-W, -beam, True) + bevel, -beam), olive, bevel, skip="+y-x+z-z")
    for near, far in piers:
        b.span((deep, 0, -far), (face + bevel, high + bevel * 2, -near), olive, bevel, skip="+y-y-x")
        b.span((deep, 0, -far - foot / 2), (face + foot, d["skirting.height"], -near + foot / 2), dark, bevel, skip="-y-x")

    # Returns of the opening at both ends, seen past the shades (p36).
    b.span((deep, low, -beam), (face, high + bevel, -piers[1][1]), olive, bevel, skip="+y-x+z-z")
    for z, k, top in ((0, "+z", high), (-L, "-z", low)):
        b.quad(*[(x, y, z) for x, y in (((deep, 0), (face, 0), (face, top), (deep, top)) if k == "-z" else
                                        ((face, 0), (deep, 0), (deep, top), (face, top)))], olive)

    bays = [(0., piers[0][0]), (piers[0][1], piers[1][0]), (piers[1][1], L)]
    g, f = glazing(ctx), joinery(ctx)
    jamb, deepness, joint = d["window.jamb"], d["window.depth"], d["glass.joint"] / 2
    head, bar = v["head"], m["transomFrameHeight"] * .62
    t, panes = d["glass.thickness"] / 2, d["window.panes"]
    clip, stud = d["window.clip"], d["window.stud"]
    x0, x1 = glass_x - deepness / 2, glass_x + deepness / 2
    y_seams = []
    for (near, far), top in zip(bays, tops):
        for lo, hi, skip in (((x0, 0, -near - jamb), (x1, top, -near), "-y+y+z"), ((x0, 0, -far), (x1, top, -far + jamb), "-y+y-z"),
                             ((x0, head, -far + jamb), (x1, head + bar, -near - jamb), "-z+z"),
                             ((x0, top - jamb * .6, -far + jamb), (x1, top, -near - jamb), "-z+z+y"),
                             ((x0, 0, -far + jamb), (x1, jamb * .5, -near - jamb), "-z+z-y")):
            f.span(lo, hi, white, bevel, skip=skip)
        cuts = np.linspace(near + jamb, far - jamb, panes + 1)
        y_seams.append(cuts[1:-1])
        for a, c in zip(cuts, cuts[1:]):
            for lo, hi in ((jamb * .5, head), (head + bar, top - jamb * .6)):
                pane(g, f, (glass_x - t, lo, -c + joint), (glass_x + t, hi, -a - joint), glass, alu)
        for depth in cuts[1:-1]:
            # J1 carries a round stud on each joint; J2 and J3 a barrel-shaped clip in the transom (p11, p36, p37, p39).
            if near > 0:
                f.box((glass_x, d["window.clipY"], -depth), (clip * .4, clip * .5, clip), white, clip * .12)
            else:
                for s in (-1, 1):
                    f.lathe((glass_x + s * t, d["window.buttonY"], -depth), (s, 0, 0),
                            [(stud, 0), (stud, stud * .5), (stud * .75, stud * .75), (0, stud * .8)], alu, 12)
    # Thin white pipe over the last bay, from the step to the brick and down the corner (p36).
    r = d["cornerPipe.radius"]
    y = ctx.ceiling(-W, -L, True) - r * 1.6
    f.sweep(fillet([(face + r, y, -beam), (face + r, y, -L + r * 3), (face + r, y - d["beamPipe.drop"], -L + r * 3)], r * 3, 5), r, white, 10)
    hardware(ctx, f, glass_x, white, alu)

    a = glass_art(ctx)
    film_of = lambda name: ctx.graphic(name, two_sided=True, backlight=ctx.finishes["window-film"]["backlight"])
    blue = film_of("window-logos-intact")          # the stripes use its solid middle, saving a draw call
    solid = [(.5, .5)] * 4
    y0, y1 = getattr(ctx, "band", None) or band_heights(ctx)
    film = glass_x - t - d["film.lift"]                      # applied outside, read from the car park
    for i, (near, far) in enumerate(bays):
        stop = (-near - jamb, -far + jamb)
        mark = marks["windowLogo"].get(f"J{i + 1}")
        if not mark:
            bands(a, ctx, stop[0], stop[1], film, y0, y1, blue, axis=2, uvs=solid)
            continue
        z, y, w, h = quad_from(ctx, mark[0], (-ctx.base["W"] - d["window.glassOffset"], 0, 0), (1, 0, 0))
        art = "window-logos" if i == 0 else "window-logos-intact"      # the torn film is in J1 only
        w, h = ctx.graphic_size(art)
        y = (y0 + y1) / 2 + h * .06
        print(f"window logo J{i + 1} z {z:.2f} width {w:.2f}")
        a.decal((film, y, z), (0, 0, 1), (0, 1, 0), film_of(art), (w, h))
        bands(a, ctx, stop[0], z + w * .52, film, y0, y1, blue, axis=2, uvs=solid)
        bands(a, ctx, z - w * .52, stop[1], film, y0, y1, blue, axis=2, uvs=solid)
    shades(ctx, bays, tops, white, alu)


def hardware(ctx, f, glass_x, white, alu):
    """Pull handle and latch on the glass of J2 (inventory window-hardware; the latch is only clear in p11)."""
    d, stretch = ctx.d, ctx.marks.stretch
    grip, reach = d["handle.radius"], d["handle.reach"]
    (hy, hz), (ly, lz) = d["handle.at"], d["latch.at"]
    z, half = -hz * stretch[2], d["handle.length"] / 2
    x = glass_x + reach
    f.sweep(fillet([(glass_x, hy - half, z), (x, hy - half, z), (x, hy + half, z), (glass_x, hy + half, z)], reach * .5, 5), grip, white, 10)
    w, h, t = d["latch.size"]
    f.box((glass_x + t / 2, ly, -lz * stretch[2]), (t, h, w), alu, t * .2)
    f.lathe((glass_x + t, ly, -lz * stretch[2]), (1, 0, 0), [(w * .3, 0), (w * .3, t * .6), (0, t * .7)], alu, 12)


def shades(ctx, bays, tops, white, alu):
    v, d, marks = ctx.v, ctx.d, ctx.marks
    W, r = v["W"], d["shade.tube"]
    x = -W + d["window.shadeOffset"]
    gaps = [float(np.median([marks.on_plane(k, (-ctx.base["W"], 0, 0), (1, 0, 0))[0, 2] for k in group]))
            for group in marks["shadeGaps"]]
    print("shade gaps", " ".join(f"{g:.2f}" for g in gaps))
    cuts = [[gaps[0]], gaps[1:3], [gaps[3]]]
    h = joinery(ctx)
    # The sun reaches the cloth of the first two bays; a canopy shades the last one (p05, p28 against p36).
    # Cycles links lights by object, so the last bay is its own object.
    sunny = ctx.shared("Shades", "windows", "blind", "shades"), ctx.finish_of("blind")
    shaded = ctx.shared("ShadesRear", "windows", "blind", "shades"), ctx.finish_of("blind-rear")
    side = d["chain.side"] * 2
    count, wave = 0, d["window.wave"]
    drop = d["chain.drop"] * 1.2
    for (near, far), inner, top, (f, cloth) in zip(bays, cuts, tops, (sunny, sunny, shaded)):
        y = top - r * 1.2
        ends = [-near - side] + inner + [-far + side]
        for i in range(len(ends) - 1):
            z0 = ends[i] - (d["shade.gap"] / 2 if i else 0)
            z1 = ends[i + 1] + (d["shade.gap"] / 2 if i < len(ends) - 2 else 0)
            phase = np.random.default_rng(count).uniform(0, 6.28, 3)
            width = z0 - z1

            slack = d["window.slack"] * (count == 0)          # the shade by the door hangs proud of its neighbour (p28)

            def bulge(s, t, phase=phase, width=width, slack=slack):
                # Gentle vertical waves, stronger towards the hem (p24, p28).
                u = s * width
                return slack * t + wave * t ** .7 * math.sin(9.5 * u + phase[0]) + wave * .45 * t * math.sin(21 * u + phase[1])
            roller(ctx, f, h, (x, y, z0), (x, y, z1), d["shade.clearance"], bulge, cloth, alu, white, normal=(1, 0, 0),
                   back=True, columns=26, rows=12)
            # The chain sits on the outer end of the first and last shade of each bay, and in the gaps otherwise.
            z = z1 + side / 2 if i == len(ends) - 2 and i else z0 - side / 2
            chain(ctx, h, (x + r + side / 2, y, z), drop, white, along=(1, 0, 0))
            count += 1
