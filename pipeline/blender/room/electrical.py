"""Socket plates, wall port, surface switches with their conduit, metal notice and pier conduit (p01 p02 p11 p29 p33 p34)."""
import math

import numpy as np

from .parts import Frame, Kit, circle, finish, rrect, sizes, turn, wall


def outlet_depths(ctx):
    v = ctx.v
    return [v["o0"], ctx.m["outletNearBin"]] + [v[f"o{i}"] for i in range(1, 12)]


def socket_center(ctx, col, row):
    """Offset of one of the four sockets: col -1 is towards the brick, row 1 is the upper one."""
    px, py = sizes(ctx)["socket.pitch"]
    return col * px / 2, row * py / 2


def plate_steps(b, w, h, steps, frame, paint, r=.004, seg=3):
    """Terraced frame: [(inset, height), ...] from the wall inwards, smooth across the steps."""
    rings = [np.column_stack([rrect(w - 2 * q, h - 2 * q, max(r - q * .5, .0015), seg), np.full(4 * seg + 4, z)])
             @ frame.basis.T + frame.o for q, z in steps]
    b.skin(rings, paint)


def outlet(b, ctx, frame):
    s = sizes(ctx)
    w, h = ctx.m["outletPlateSize"]
    top, rim = s["socket.plateDepth"], s["socket.bezel"]
    # Side wall and raised rim, then the concave slope down to the module.
    plate_steps(b, w, h, [(0, 0), (.0004, top * .55), (.0012, top * .9), (.0026, top), (.004, top * .95)], frame, "socket")
    floor = top * .55
    slope = [(.004 + (rim - .004) * t, top * .95 - (top * .95 - floor) * math.sin(t * math.pi / 2)) for t in (0, .3, .65, 1)]
    plate_steps(b, w, h, slope, frame, "socket")
    iw, ih = s["socket.insert"]
    # Elongated hexagon of NBR 14136.
    hexagon = np.array([(-iw / 2, 0), (-iw / 2 + ih * .42, -ih / 2), (iw / 2 - ih * .42, -ih / 2), (iw / 2, 0),
                        (iw / 2 - ih * .42, ih / 2), (-iw / 2 + ih * .42, ih / 2)])
    holes = [hexagon + socket_center(ctx, c, r) for c in (-1, 1) for r in (-1, 1)]
    face = frame.at(0, 0, floor)
    deep = floor - .0006                                # the well stops just in front of the wall
    b.plate(rrect(w - 2 * rim, h - 2 * rim, .0015, 3), holes, face, .0004, "socket", back=False)
    for c in (-1, 1):
        for r in (-1, 1):
            x, y = socket_center(ctx, c, r)
            well = face.at(x, y, -deep)
            b.prism(hexagon[::-1] * (1, 1), well, deep - .0002, "socket-well", caps="")
            pts = np.column_stack([hexagon, np.zeros(6)]) @ well.basis.T + well.o
            b.mesh(pts, np.tile(well.z, (6, 1)), [range(6)], "socket-well")
            for k, drop in ((-1, 0), (0, s["socket.earth"]), (1, 0)):
                hole = circle(s["socket.hole"] / 2, 8, (k * s["socket.pin"], ih * .08 - drop))
                pts = np.column_stack([hole, np.full(8, .0002)]) @ well.basis.T + well.o
                b.mesh(pts, np.tile(well.z, (8, 1)), [range(8)], "dark")


def plug(b, frame, length=.034):
    """Black two-pin plug pushed in a socket. Returns where the cord leaves."""
    b.skin([np.column_stack([rrect(w, h, .0045, 3), np.full(16, z)]) @ frame.basis.T + frame.o
            for w, h, z in ((.027, .0145, -.004), (.028, .0155, .004), (.026, .0155, .016), (.014, .012, length - .003),
                            (.011, .010, length))], "rubber", caps="e")
    end = frame(0, 0, length)
    b.tube(end, frame(0, 0, length + .014), .0042, "rubber", 8)
    return frame(0, 0, length + .014)


def switch_box(b, frame, size):
    """Galvanised surface box, dark insert and a cream rocker."""
    w, h, d = size
    b.block(frame, (w - .001, h, d), "galvanised", r=.0025, corner=.004, steps=1, segments=2)
    b.block(frame.at(0, 0, d - .001), (w * .74, h * .93, .0035), "switch-face", r=.001, corner=.002, steps=1, segments=1)
    for y in (-1, 1):
        b.lathe(frame(0, y * h * .41, d + .002), frame.z, [(.0032, 0), (.0032, .0012), (.0022, .002), (0, .002)], "steel", 8)


def rocker(b, frame, tilt):
    b.block(frame.turned(turn(pitch=tilt)).at(0, 0, -.004),
            (.0095, .024, .013), "toggle", r=.0015, steps=1, segments=1)


def entrance(b, ctx):
    v, s = ctx.v, sizes(ctx)
    w, h, d = s["switch.box"]
    n = s["switch.count"]
    z, y = -v["switchZ"], v["switchY"]
    for i in range(n):
        box = wall(z + (i - (n - 1) / 2) * w, y)
        switch_box(b, box, (w, h, d))
        rocker(b, box.at(0, 0, d + .002), 16 if i else -16)
    r, x = s["conduit.radius"], -d * .55
    pz = z + (n - 1) / 2 * w
    base, top = y + h / 2, s["conduit.top"]
    b.lathe((x, base - .002, pz), (0, 1, 0), [(r * 1.32, 0), (r * 1.32, .026), (r * 1.2, .0275), (r, .0275)], "steel", 16)
    b.tube((x - r * 1.2, base + .016, pz - .004), (x - r * 2, base + .016, pz - .004), .003, "steel", 8)
    pipe(b, (x, base + .025, pz), (x, top, pz), r)
    b.lathe((x, top - .03, pz), (0, 1, 0), [(r, 0), (r * 1.25, .001), (r * 1.25, .034), (r, .036)], "steel", 16)
    # Black hose over the top of C1 (p01).
    from .ceiling import tray_lines
    a = tray_lines(ctx)[0][0]
    level = a[1] + ctx.d["tray.size"] + s["hose.radius"]
    b.cable([(x, top - .004, pz), (x, top + .05, pz), (x - .004, top + .088, pz - .03), (x - .012, top + .105, pz - .1),
             (x - .03, top + .135, pz - .22), (x - .07, level - .004, a[2] + .05), (x - .14, level, a[2] + .005),
             (x - .34, level, a[2])], s["hose.radius"], sides=10, per=5)


def pipe(b, a, c, r, sides=16):
    """Galvanised pipe in lengths that each show the whole zinc pattern."""
    a, c = np.asarray(a, float), np.asarray(c, float)
    n = max(1, round(np.linalg.norm(c - a) / .3))
    for i in range(n):
        b.tube(a + (c - a) * i / n, a + (c - a) * (i + 1) / n, r, "galvanised", sides, caps=False)


def pier(b, ctx):
    v, s = ctx.v, sizes(ctx)
    w, h, d = s["switch.box"]
    near = -(v["J"] - ctx.m["windowPier.J.width"] / 2)
    z = near + s["pierConduit.offset"]
    face = -v["W"] + .004
    y = s["pierSwitch.y"]
    frame = Frame((face, y, z), (0, 0, -1), (0, 1, 0))
    for col, row in ((0, -1), (1, -1), (1, 1)):
        box = frame.at(col * w, row * h / 2)
        switch_box(b, box, (w, h, d))
        rocker(b, box.at(0, 0, d + .002), 14)
    r = s["conduit.radius"] * .85
    from .ceiling import tray_lines
    top = tray_lines(ctx)[5][1][1] - .012
    x = face + d * .3
    pipe(b, (x, y, z), (x, top, z), r, 12)
    b.lathe((x, y, z), (0, 1, 0), [(r * 1.3, 0), (r * 1.3, .028), (r, .029)], "steel", 12)
    b.lathe((x, top - .02, z), (0, 1, 0), [(r, 0), (r * 1.25, .001), (r * 1.25, .024), (0, .026)], "steel", 12)
    b.cable([(x, top, z), (x, top + .014, z + .004), (face + .012, top + .021, z + .035)], .008, sides=8)


def notice(b, ctx):
    v, s = ctx.v, sizes(ctx)
    w, h = ctx.graphic_size("metal-notice")
    d = s["notice.depth"]
    at = wall(-v["signZ"], v["signY"])
    b.block(at, (w, h, d), "switch-face", r=.0006, corner=.002, steps=1, segments=2, caps="")
    b.art("metal-notice", at.at(0, 0, d), w - .001, h - .001)


def port(b, ctx):
    s = sizes(ctx)
    w, h = s["port.plate"]
    z = ctx.m["shelfOutletCenter"][2]
    at = wall(z, s["port.y"])
    opening = rrect(.019, .015, .001, 1) + (0, .004)
    b.plate(rrect(w - .003, h - .003, .003, 3), [opening], at.at(0, 0, .006), .001, "cream", back=False)
    b.block(at, (w, h, .006), "cream", r=.0015, corner=.004, caps="")
    b.prism(rrect(.019, .015, .001, 1)[::-1], at.at(0, .004, .0005), .0055, "dark", caps="")
    b.block(at.at(0, .004), (.02, .016, .0008), "dark", r=0, caps="f")
    for k in (-1, 1):
        b.lathe(at(0, k * h * .36, .006), at.z, [(.0033, 0), (.003, .0008), (0, .0011)], "steel", 10)
    return at.at(0, .004)


def build(ctx):
    b = Kit(ctx, "Electrical")
    for depth in outlet_depths(ctx):
        outlet(b, ctx, wall(-depth, ctx.v["outletY"]))
    port(b, ctx)
    entrance(b, ctx)
    pier(b, ctx)
    notice(b, ctx)
    finish(ctx, b)
