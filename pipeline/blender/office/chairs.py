"""Chairs of the service centre: the upholstered tub chair of the visitors and the mesh-back task chair of the attendants."""
import math

import numpy as np

from room.context import unit
from room.parts import Frame, inset, rrect, spline, turn

from .base import Kit

SEAM = .002                     # depth of a stitched groove


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def travel(points):
    """Running length along a polyline."""
    return np.concatenate([[0], np.linalg.norm(np.diff(points, axis=0), axis=1).cumsum()])


def skin(kit, rows, paint, uv=None, closed=True):
    """Smooth surface through rows of points; `uv` in metres. Closed rows form a solid, and its normals point outwards."""
    rows = np.asarray(rows, float)
    if closed:
        rows = np.concatenate([rows, rows[:, :1]], axis=1)
    m, k = rows.shape[:2]
    if uv is None:
        around, along = travel(rows[m // 2]), travel(rows.mean(axis=1))
        uv = np.stack(np.broadcast_arrays(around[None], along[:, None]), -1)
    i, j = np.meshgrid(np.arange(m - 1), np.arange(k - 1), indexing="ij")
    a = (i * k + j).ravel()
    faces = np.column_stack([a, a + 1, a + k + 1, a + k])
    points = rows.reshape(-1, 3)
    p = points[faces]
    facing = np.cross(p[:, 2] - p[:, 0], p[:, 3] - p[:, 1])
    if closed and np.einsum("ij,ij", facing, p.mean(axis=1) - points.mean(axis=0)) < 0:
        facing = -facing
    # Points that meet share one normal: the closing column, the poles and the collapsed caps.
    _, same = np.unique(np.round(points, 6), axis=0, return_inverse=True)
    total = np.zeros((same.max() + 1, 3))
    np.add.at(total, same.ravel()[faces], facing[:, None])
    normals = total[same.ravel()]
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    kit.mesh(points, normals, faces, paint, np.asarray(uv).reshape(-1, 2) / kit.ctx.tile(paint))


def cushion(kit, outline, low, high, radius, crown, paint, seam=True):
    """Pad over a counter-clockwise (x, -z) outline. The cloth runs on from the top over the sides without a cut."""
    turnover = np.radians((0, 30, 60, 90))
    levels = [(radius * (1 - math.sin(t)), low + radius * (1 - math.cos(t))) for t in turnover]
    levels += [(radius * (1 - math.cos(t)), high - radius * (1 - math.sin(t))) for t in turnover]
    if seam:
        edge = high - radius
        levels[4:4] = [(0, edge - .007), (SEAM, edge - .004)]
    rows, uv, run = [], [], 0
    middle = outline.mean(axis=0)
    out = unit_rows(outline - inset(outline, .001))
    for amount, y in levels:
        rows.append(np.column_stack([inset(outline, amount), np.full(len(outline), y)]))
    top = rows[-1][:, :2]
    for share in (.72, .36, 0):
        rows.append(np.column_stack([middle + (top - middle) * share, np.full(len(top), high + crown * (1 - share ** 2))]))
    rows.insert(0, np.column_stack([np.tile(middle, (len(top), 1)), np.full(len(top), low)]))
    last = len(levels)
    for k in range(len(rows) - 1, -1, -1):
        if k >= last:
            uv.append(rows[k][:, :2])
        else:
            run += np.linalg.norm(rows[k + 1] - rows[k], axis=1).mean()
            uv.append(top + out * run)
    uv = np.array(uv[::-1])
    rows = np.array(rows)
    skin(kit, np.stack([rows[..., 0], rows[..., 2], -rows[..., 1]], -1), paint, np.concatenate([uv, uv[:, :1]], axis=1))


def unit_rows(v):
    return v / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-12)


# Tub chair -----------------------------------------------------------------------------------------------------------

HALF, BACK, FRONT = .298, -.287, .272          # outer plan of the shell at its highest
LOW, ARM, PEAK, SEAT = .325, .645, .78, .46
PAD, LIP = .062, .024                       # thickness of the upholstery, rounding of the arm fronts
NOSE, DROP = .075, .022                     # the arm tops round down over this length, by this much
LEAN = np.array([.1, .17])                  # how much the shell narrows towards its base, sideways and at the back


def tub_plan():
    """Outer outline from one arm front round the back to the other: points, inward normals, running length."""
    t = np.linspace(0, math.pi, 400)
    bend = np.column_stack([np.sign(np.cos(t)) * np.abs(np.cos(t)) ** .86 * HALF, BACK * np.sin(t) ** .86])
    line = np.vstack([[(HALF, FRONT - LIP)], bend, [(-HALF, FRONT - LIP)]])
    s = travel(line)
    even = np.linspace(0, s[-1], 401)
    line = np.column_stack([np.interp(even, s, line[:, i]) for i in (0, 1)])
    d = unit_rows(np.gradient(line, axis=0))
    return line, np.column_stack([d[:, 1], -d[:, 0]]), even


def tub_wall(point, inward, depth, y):
    """Shell point `depth` metres into the upholstery, at height y."""
    narrow = 1 - LEAN * (1 - (y[..., None] - LOW) / (PEAK - LOW))
    outer = point * np.where([True, False] | (point < 0), narrow, 1)
    x, z = np.moveaxis(outer + inward * depth[..., None], -1, 0)
    return np.stack([x, y, z], -1)


def tub_chair(ctx, fabric="fabric-grey"):
    kit = Kit(ctx, "tub-" + fabric)
    line, inward, length = tub_plan()
    whole, half = length[-1], PAD / 2
    at = lambda s: (np.array([np.interp(s, length, line[:, i]) for i in (0, 1)]),
                    unit([np.interp(s, length, inward[:, i]) for i in (0, 1)]))

    # Stations along the shell: (length, distance past the arm front, inset, groove, front panel). Two seams run down the back.
    lips = [(LIP * math.sin(t), LIP * (1 - math.cos(t))) for t in np.radians((90, 55, 25))]
    # The front of each arm is a panel of its own: its cloth is laid flat, from a doubled row onwards.
    ends = [(LIP, half, 0, True)] + [(*lip, 0, True) for lip in lips] + [(*lips[-1], 0, False)]
    seams = [whole * q for q in (.36, .64)]
    q = np.linspace(-1, 1, 35)
    places = .5 + .5 * (.72 * q + .28 * q ** 3)         # closer together round the back
    body = [(s, 0, 0, 0, False) for s in whole * places if min(abs(s - q) for q in seams) > .012]
    body += [(q + d, 0, 0, SEAM * (d == 0), False) for q in seams for d in (-.004, 0, .004)]
    stations = [(0, *e) for e in ends] + sorted(body) + [(whole, *e) for e in ends[::-1]]

    # Section: a pill, from the outer base up, over the top with its piping seam, and down the inside.
    top = np.radians((0, 27, 33, 39, 62, 90, 120, 150, 180))
    base = np.radians((180, 225, 270, 315))
    angle = np.concatenate([top, [math.pi], base, [0, 0]])
    lift = np.concatenate([np.ones(9), [.5], np.zeros(4), [0, .5]])
    piping, outside = np.arange(len(angle)) == 2, np.cos(angle) > .3
    soft = lambda v: np.sign(v) * np.abs(v) ** .8
    rows, uv = [], []
    for s, past, less, groove, panel in stations:
        point, normal = at(s)
        rise = smooth((1 - abs(2 * s / whole - 1) - .04) / .82)
        nose = np.clip(1 - (min(s, whole - s) + LIP - past) / NOSE, 0, 1)
        high, r = ARM + (PEAK - ARM) * rise - DROP * nose ** 2, half - less
        y = LOW + half + (high - LOW - PAD) * lift + r * soft(np.sin(angle))
        depth = half - r * soft(np.cos(angle)) + groove * outside + SEAM * piping * (r > LIP)
        ring = tub_wall(point, normal, depth, y)
        ring[:, 2] += past
        rows.append(ring)
        loop = np.vstack([ring, ring[:1]])
        uv.append(loop[:, :2] if panel else
                  np.column_stack([np.full(len(loop), s + past * (1 if s else -1)), high - travel(loop)]))
    skin(kit, rows, fabric, uv)

    # The seat fills the shell and closes its front.
    nook = [tub_wall(*at(s), np.array(PAD - .006), np.array(SEAT - .04))[[0, 2]] for s in np.linspace(.03, whole - .03, 19)]
    side, front = nook[0][0], FRONT - .008
    corner = .024
    face = [(-side, front - corner), (-side + corner, front)]
    face += [(x, front + .008 * (1 - (x / side) ** 2)) for x in np.linspace(-.6, .6, 4) * side]
    face += [(side - corner, front), (side, front - corner)]
    cushion(kit, np.array(nook + face) * (1, -1), LOW + .004, SEAT - .012, .024, .014, fabric)

    for sx in (-1, 1):
        for head, foot in ((.185, .232), (-.15, -.25)):
            leg(kit, (sx * (.2 if head > 0 else .17), LOW + .02, head), (sx * .25, 0, foot), .021, .0135)
    return ctx.piece(kit)


def leg(kit, head, foot, wide, narrow, sides=10):
    """Tapered wooden leg cut level with the floor."""
    head, foot = np.array(head), np.array(foot)
    t = np.arange(sides) * 2 * math.pi / sides
    ring = np.column_stack([np.cos(t), 0 * t, np.sin(t)])
    chamfer = .003
    level = lambda y, r: foot + (head - foot) * y / head[1] + ring * r
    skin(kit, [level(0, narrow - chamfer), level(chamfer, narrow), level(head[1], wide)], "oak")
    kit.mesh(level(0, narrow - chamfer), np.tile((0, -1, 0), (sides, 1)), [range(sides)], "oak")


# Task chair ----------------------------------------------------------------------------------------------------------

BACK_LOW, BACK_HIGH = .5, 1.045             # centre line of the back frame
TIP, WHEEL = .272, .026                     # reach of the star base, radius of its wheels
CLOTH = dict(color="#1a1b1d", rough=.95)


def back_point(x, y, out=0):
    """Curved surface of the back rest: hollow for the shoulders, forward at the waist, leaning away at the top."""
    waist, up = np.exp(-((y - .67) / .13) ** 2), np.clip(y - .67, 0, None)
    return np.stack([x, y, -.235 + .03 * waist - .2 * up - .1 * up ** 2 + .75 * np.square(x) - out], -1)


def back_outline():
    """Frame centre line in x, y: rounded, narrower at the waist than at the shoulders."""
    line = rrect(.43, BACK_HIGH - BACK_LOW, (.07, .07, .11, .11), 5)
    line = np.vstack([line, line[:1]])
    fine = []
    for a, b in zip(line[:-1], line[1:]):
        steps = math.ceil(np.linalg.norm(b - a) / .05)
        fine += [a + (b - a) * k / steps for k in range(steps)]
    x, y = np.array(fine).T
    y = y + (BACK_LOW + BACK_HIGH) / 2
    return np.column_stack([x * (.93 + .07 * smooth((y - BACK_LOW) / .4)), y])


def beam(kit, path, sizes, paint, up, sides=10, power=.7):
    """Closed soft-edged bar along a path. sizes: (width, height) at each point; the ends are rounded off."""
    path, sizes, up = np.asarray(path, float), np.broadcast_to(sizes, (len(path), 2)).astype(float), np.asarray(up, float)
    t = (np.arange(sides) + .5) * 2 * math.pi / sides
    soft = lambda v: np.sign(v) * np.abs(v) ** power
    d = unit_rows(np.gradient(path, axis=0))
    x = unit_rows(np.cross(d, up))
    y = np.cross(x, d)
    rows = []
    for k, (p, (w, h)) in enumerate(zip(path, sizes)):
        ring = p + np.outer(soft(np.cos(t)) * w / 2, x[k]) + np.outer(soft(np.sin(t)) * h / 2, y[k])
        cut = min(w, h) * .22 * d[k]
        if k == 0:
            rows += [np.tile(p, (sides, 1)), p + (ring - p) * .75, ring + cut]
        elif k == len(path) - 1:
            rows += [ring - cut, p + (ring - p) * .8, np.tile(p, (sides, 1))]
        else:
            rows.append(ring)
    skin(kit, rows, paint)


def task_chair(ctx):
    kit = Kit(ctx, "task-chair")
    ctx.material("chair-cloth", **CLOTH)

    # Back: soft frame, one sheet of mesh inside it, lumbar bar and the spine that carries both.
    outline = back_outline()
    middle = back_point(*outline.T)
    along = unit_rows(np.roll(middle, -1, axis=0) - np.roll(middle, 1, axis=0))
    out = unit_rows(np.cross(along, (0, 0, 1)))
    face = np.cross(out, along)
    t = (np.arange(8) + .5) * math.pi / 4
    soft = lambda v: np.sign(v) * np.abs(v) ** .7
    wide = .021 + .006 * smooth((.72 - outline[:, 1]) / .2)
    rows = np.stack([middle + out * (wide * soft(math.cos(q)))[:, None] + face * .014 * soft(math.sin(q)) for q in t], 1)
    skin(kit, np.concatenate([rows, rows[:1]]), "black")
    sheet = []
    for y in (BACK_LOW + BACK_HIGH - (BACK_HIGH - BACK_LOW) * np.cos(np.linspace(0, math.pi, 13))) / 2:
        right = outline[outline[:, 0] > 0]
        right = right[np.argsort(right[:, 1])]
        sheet.append(back_point(np.linspace(-1, 1, 7) * np.interp(y, right[:, 1], right[:, 0]), np.full(7, y), .004))
    skin(kit, sheet, "mesh-black", closed=False)
    x = np.linspace(-.2, .2, 7)
    beam(kit, back_point(x, np.full(7, .665), .02), [(.016, .05 + .03 * (1 - (q / .2) ** 2)) for q in x], "black", (0, 1, 0), 8)
    spine = spline([(0, .375, -.06), (0, .37, -.2), (0, .42, -.268), (0, .53, -.262), (0, .67, -.232)], 3)
    beam(kit, spine, (.065, .022), "black", (0, .4, 1), 8)

    # Seat: cloth pad on a plastic pan.
    seat = rrect(.49, .47, (.07, .07, .09, .09), 3)
    cushion(kit, seat - (0, .025), .408, .47, .026, .01, "chair-cloth")
    kit.prism(inset(seat, .018) - (0, .025), Frame((0, .388, 0), (1, 0, 0), (0, 0, -1)), .03, "black", back=.012)

    for sx in (-1, 1):
        x = sx * .281
        post = spline([(sx * .12, .379, .0), (sx * .235, .379, .0), (sx * .274, .405, .0), (x, .47, .0), (x, .662, .0)], 2)
        beam(kit, post, (.052, .02), "black", (sx * -.6, 1, 0), 8)
        kit.prism(rrect(.076, .255, .03, 3), Frame((x, .655, .02), (1, 0, 0), (0, 0, -1)), .032, "black", r=.012, back=.006)

    # Gas column, star base and twin castors.
    kit.lathe((0, .07, 0), (0, 1, 0), [(0, 0), (.036, 0), (.043, .008), (.043, .045), (.034, .062), (.027, .066), (.027, .2),
                                       (.02, .203), (.02, .285)], "black", 12)
    kit.block(Frame((0, .35, -.02), (1, 0, 0), (0, 0, -1)), (.15, .2, .045), "black", r=.01, corner=.03)
    for k in range(5):
        swing = turn(72 * k + 36)
        path = np.array([(0, .105, .02), (0, .105, .1), (0, .08, TIP - .012), (0, .072, TIP + .016)])
        beam(kit, path @ swing.T, [(.05, .042), (.044, .034), (.032, .022), (.028, .016)], "black", (0, 1, 0), 8)
        pivot = swing @ (0, 0, TIP)
        castor(kit, pivot, 72 * k + 36 + (70, -40, 115, 20, -80)[k])
    return ctx.piece(kit)


def castor(kit, pivot, yaw):
    """Twin wheels trailing behind their stem."""
    frame = turn(yaw)
    axle, trail, width, gap = frame[:, 0], frame[:, 2] * -.012, .017, .005
    centre = np.array([pivot[0], WHEEL, pivot[2]]) + trail
    r, e = WHEEL, .005
    for side in (-1, 1):
        kit.lathe(centre + axle * side * gap, axle * side, [(0, 0), (r - e, 0), (r, e), (r, width - e), (r - e, width), (0, width)],
                  "rubber", 12, crease=50)
    kit.tube((pivot[0], WHEEL, pivot[2]), (pivot[0], .074, pivot[2]), .007, "black", 8, caps=False)
