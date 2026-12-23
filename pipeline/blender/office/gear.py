"""Equipment and the plant of the office. Each function returns one finished piece at the origin, front towards +z.

    palm  workstation  printer  espresso  purifier  cups  split_ac(width)  tv  kiosk
Sizes are in metres and come from the brief of the room; wall pieces have their back on z = 0.
"""
import math

import bpy
import numpy as np
from room.context import fillet, unit
from room.parts import Frame, inset, rrect

from .base import Kit

UP = np.array([0., 1, 0])


def front(x=0, y=0, z=0):
    return Frame((x, y, z), (1, 0, 0), UP)


def flat(x=0, y=0, z=0):
    """Outline seen from above: x right, y to the back, extruded upwards."""
    return Frame((x, y, z), (1, 0, 0), (0, 0, -1))


def well(kit, frame, outer, inner, z, depth, paint, floor, wall=None):
    """Flat rim between two outlines at height z, and a recess inside the inner one."""
    at = lambda ring, h: [frame(x, y, h) for x, y in ring]
    kit.skin([at(outer, z), at(inner, z)], paint)
    kit.skin([at(inner, z), at(inner, z - depth)], wall or floor)
    deep = at(inner, z - depth)
    return kit.mesh(deep, np.tile(frame.z, (len(deep), 1)), [range(len(deep))], floor)


def case(kit, frame, size, paint, hole, depth, floor, wall=None, corner=.01, r=.004, back=None, segments=2, steps=2):
    """Rounded box with a recess in its front: hole = (x, y, w, h, corner) from the middle of the face."""
    w, h, d = size
    outline = rrect(w, h, corner, segments)
    kit.prism(outline, frame, d, paint, r=r, back=r if back is None else back, steps=steps, caps="b")
    x, y, a, b, c = hole
    return well(kit, frame, inset(outline, r), rrect(a, b, c, segments) + (x, y), d, depth, paint, floor, wall)


def extrusion(kit, points, width, paint, holes=(), r=.006):
    """Side profile [(z, y), ...], from the bottom up the front and down the back, run across x with rounded ends.

    holes = [((z, y) near the middle of an edge, (x, y, w, h) from that middle, depth, floor paint)].
    """
    outline = np.array([(-z, y) for z, y in points], float)[::-1]
    half, after = width / 2 - r, np.roll(outline, -1, axis=0)
    skip = np.zeros(len(outline), bool)
    for (z, y), (cx, cy, w, h), depth, floor in holes:
        i = np.linalg.norm((outline + after) / 2 - (-z, y), axis=1).argmin()
        skip[i] = True
        p, q = (np.array([0, v[1], -v[0]]) for v in (outline[i], after[i]))
        frame = Frame((p + q) / 2, (1, 0, 0), p - q)
        well(kit, frame, rrect(2 * half, np.linalg.norm(p - q), 0), rrect(w, h, 0) + (cx, cy), 0, depth, paint, floor)
    kit.prism(outline, Frame((-half, 0, 0), (0, 0, -1), UP), 2 * half, paint, caps="", skip=skip)
    kit.prism(outline, Frame((half, 0, 0), (0, 0, -1), UP), r, paint, r=r, caps="f")
    kit.prism(outline[::-1] * (-1, 1), Frame((-half, 0, 0), (0, 0, 1), UP), r, paint, r=r, caps="f")


def lettering(kit, body, frame, height, paint, bold=.012):
    """kit.text with the Inter that ships with Blender and rounder curves, for words read up close."""
    curve = bpy.data.curves.new("text", "FONT")
    curve.font = bpy.data.fonts.load(bpy.utils.system_resource("DATAFILES", path="fonts") + "/Inter.woff2", check_existing=True)
    curve.body, curve.resolution_u, curve.offset = body, 2, bold
    obj = bpy.data.objects.new("text", curve)
    mesh = obj.to_mesh()
    points = np.array([v.co[:2] for v in mesh.vertices])
    faces = [list(p.vertices) for p in mesh.polygons]
    obj.to_mesh_clear()
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    low, high = points.min(axis=0), points.max(axis=0)
    points = (points - (low + high) / 2) * height / (high[1] - low[1])
    kit.mesh([frame(x, y) for x, y in points], np.tile(frame.z, (len(points), 1)), faces, paint)


# Plant ---------------------------------------------------------------------------------------------------------------

POT, HEIGHT, REACH = .56, 1.65, .42
# fronds, height of the tips, their distance from the axis, length with leaflets, share painted in the light green
TIERS = [(4, 1.47, .10, .54, 1.), (6, 1.31, .19, .52, .84), (6, 1.17, .22, .50, .67), (7, 1.02, .26, .46, .55), (6, .87, .27, .36, .34)]
PAIRS = 22


def frond(rng, turn, top, reach, length):
    """(centre line from the soil to the tip, its radii, leaflets as rows of left/right points)."""
    out, side = np.array([math.cos(turn), 0, math.sin(turn)]), np.array([-math.sin(turn), 0, math.cos(turn)])
    foot = out * rng.uniform(.015, .075) + side * rng.uniform(-.03, .03) + UP * (POT - .075)
    # Rises almost straight, then arches over: a cubic whose last handle points outwards and a little down.
    tip = out * reach + side * rng.uniform(-.05, .05) + UP * top
    rise = foot + (tip - foot) * (.12, .62, .12)
    bend = tip - out * reach * .55 + UP * (.06 + .1 * reach - .22 * max(0, .15 - reach))
    t = np.linspace(0, 1, 60)[:, None]
    line = (1 - t) ** 3 * foot + 3 * t * (1 - t) ** 2 * rise + 3 * t ** 2 * (1 - t) * bend + t ** 3 * tip
    run = np.concatenate([[0], np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()])
    at = lambda s: np.array([np.interp(s, run, line[:, k]) for k in range(3)])
    start, blades = run[-1] - length, []
    for k in range(PAIRS):
        u = (k + .5) / PAIRS
        for hand in (-1, 1):
            s = start + length * min(1, u + hand * .008)
            here = at(s)
            ahead = unit(at(s + .01) - at(s - .02))
            across = unit(side - ahead * (side @ ahead))
            over = np.cross(across, ahead)
            over *= 1 if over @ (UP - .6 * out) > 0 else -1
            angle = math.radians((64 if reach < .15 else 54) - 38 * u ** 1.1 + rng.uniform(-5, 5))
            size = .27 * min(1, .55 + 1.6 * u) * (1 - .42 * u ** 3) * rng.uniform(.9, 1.08)
            way = unit(ahead * math.cos(angle) + across * hand * math.sin(angle) + over * .30)
            wide = unit(np.cross(over + across * hand * -.5, way)) * hand
            fall = rng.uniform(.3, .55) * size
            blades.append([(here + way * size * q - UP * fall * q ** 2.2, wide * w) for q, w in
                           ((0, .003), (.3, .0082), (.68, .0062), (1, 0))])
    picks = [0, .3, .55, .8, 1]
    stops = [start * q for q in picks] + [start + length * q for q in (.25, .5, .75, 1)]
    radii = [.0085, .0075, .0065, .0055, .005, .004, .003, .002, .001]
    return np.array([at(s) for s in stops]), radii, blades


def palm(ctx):
    kit, rng = Kit(ctx, "palm"), np.random.default_rng(11)
    kit.lathe((0, 0, 0), UP, [(0, 0), (.112, 0), (.122, .008), (.152, .15), (.177, .32), (.189, .46), (.19, .55), (.186, POT),
                             (.172, POT), (.167, .552), (.163, .49)], "ceramic", 32)
    kit.lathe((0, 0, 0), UP, [(.163, .49), (.08, .5), (0, .503)], "leaf-dark", 32)      # moss over the soil
    leaves, stalks, turn = {"leaf": [], "leaf-dark": []}, [], 0.
    for count, top, reach, length, light in TIERS:
        turn += .7
        for k in range(count):
            line, radii, blades = frond(rng, turn + (k + rng.uniform(-.22, .22)) * 2 * math.pi / count, top + rng.uniform(-.06, .05),
                                        reach * rng.uniform(.85, 1.1), length * rng.uniform(.93, 1.07))
            stalks.append((line, radii))
            leaves["leaf" if (k + .5) / count < light else "leaf-dark"] += blades
    tips = np.array([c for blades in leaves.values() for b in blades for c, _ in b])
    high, wide = tips[:, 1].max(), np.hypot(tips[:, 0], tips[:, 2]).max()

    def fit(p):
        """Bring the crown to the exact size of the brief."""
        return np.array([p[0] * REACH / wide, POT + (p[1] - POT) * (HEIGHT - POT) / (high - POT) if p[1] > POT else p[1], p[2] * REACH / wide])

    for line, radii in stalks:
        line = np.array([fit(p) for p in line])
        rings = []
        for i, (p, r) in enumerate(zip(line, radii)):
            d = unit(line[min(i + 1, len(line) - 1)] - line[max(i - 1, 0)])
            x = unit(np.cross((0, 0, 1), d))
            y = np.cross(d, x)
            rings.append([p + r * (x * math.cos(a) + y * math.sin(a)) for a in np.arange(4) * math.pi / 2])
        kit.skin(rings, "stem")
    for paint, blades in leaves.items():
        for blade in blades:
            centre, half = np.array([fit(c) for c, _ in blade]), np.array([w for _, w in blade])
            points = np.vstack([np.column_stack([centre - half, centre + half]).reshape(-1, 3)[:6], centre[3:]])
            along = np.gradient(centre, axis=0)
            normal = np.cross(along, half + half[1] * 1e-3)
            normal /= np.linalg.norm(normal, axis=1, keepdims=True)
            normal *= np.where(normal[1:2] @ UP < 0, -1, 1)[:, None]
            kit.mesh(points, normal[[0, 0, 1, 1, 2, 2, 3]], [(0, 1, 3, 2), (2, 3, 5, 4), (4, 5, 6)], paint)
    return ctx.piece(kit)


# Desk ----------------------------------------------------------------------------------------------------------------

def workstation(ctx):
    kit = Kit(ctx, "workstation")
    w, h = .54, .322
    case(kit, front(0, .108 + h / 2, -.12), (w, h, .022), "black", (0, .004, w - .016, h - .024, .002), .001, "black-gloss", "black",
         corner=.006, r=.002, back=.006, segments=1)
    kit.block(front(0, .27, -.145), (.24, .17, .027), "black", r=.01, corner=.012, segments=2)      # electronics
    kit.block(front(0, .13, -.168), (.055, .24, .024), "black", r=.004, corner=.004, segments=1)    # neck
    kit.block(flat(0, 0, -.13), (.24, .18, .012), "black", r=0, corner=.02, segments=3)
    kit.prism([(-.065, 0), (.065, 0), (.065, .018), (-.065, .009)], Frame((-.27, 0, .13), (0, 0, -1), UP), .44, "black", caps="fb")
    slope = Frame((-.05, .0135, .13), (1, 0, 0), (0, 9, -130))
    for k in range(5):                              # rows of keys: letters, arrows, numbers
        for x, long in ((-.072, .272), (.105, .056), (.177, .064)):
            kit.box(slope(x, .046 - k * .023, .001), (long, .019, .005), "charcoal", rotation=slope.basis)
    rings = []                                      # mouse, long side along z
    for y, k in ((0, .94), (.012, 1), (.024, .86), (.032, .55)):
        t = np.arange(14) * 2 * math.pi / 14
        rings.append([(.26 + .031 * k * math.cos(a), y, .13 - .053 * k * math.sin(a)) for a in t])
    kit.skin(rings, "black", caps="se")
    kit.block(flat(.26, .0305, .114), (.007, .02, .003), "charcoal", r=0)
    return ctx.piece(kit)


def printer(ctx):
    kit = Kit(ctx, "printer")
    w = .45
    # Body with the paper exit, cassette below it, scanner lid with the document tray above.
    case(kit, front(0, .085, -.19), (w, .17, .35), "black", (-.03, .032, .33, .062, .004), .12, "rubber", corner=.012, r=.006)
    kit.block(front(0, .032, .158), (w - .03, .05, .012), "charcoal", r=.003, corner=.004, segments=1)
    kit.block(front(0, .046, .168), (.13, .012, .007), "rubber", r=0)
    kit.box((-.03, .0885, .120), (.29, .008, .13), "charcoal", rotation=(-6, 0, 0))
    case(kit, flat(0, .173, -.0115), (w, .357, .067), "black", (0, .03, .32, .22, .006), .010, "charcoal", "black", corner=.022, r=.008,
         back=.002, segments=3)
    kit.block(flat(0, .23, -.095), (.26, .05, .0085), "black", r=0, corner=.004, segments=1)
    panel = Frame((.115, .205, .1695), (1, 0, 0), (0, 1, -.35))
    case(kit, panel, (.17, .058, .014), "charcoal", (-.02, 0, .10, .042, .002), .001, "black-gloss", corner=.005, r=.002, segments=1, steps=1)
    kit.block(panel.at(.06, 0, .0135), (.02, .02, .003), "rubber", r=0, corner=.006, segments=2)
    return ctx.piece(kit)


# Coffee corner -------------------------------------------------------------------------------------------------------

def espresso(ctx):
    kit = Kit(ctx, "espresso")
    case(kit, front(0, .1965, -.21), (.28, .393, .36), "black", (0, -.0315, .19, .19, .008), .13, "black", corner=.012, r=.006)
    kit.block(front(0, .322, .149), (.264, .14, .034), "black", r=.006, corner=.012, face="black-gloss", segments=2)
    for i in range(3):                              # lit touch keys
        for j in range(3):
            kit.block(front(-.045 + i * .045, .352 - j * .028, .183), (.010, .010, .001), "white", r=0, corner=.004, segments=1)
    kit.block(front(0, .248, .10), (.056, .05, .062), "chrome", r=.004, corner=.006, segments=1)     # spout head
    for x in (-.014, .014):
        kit.tube((x, .225, .135), (x, .195, .135), .007, "chrome", sides=10)
    case(kit, flat(0, .0, .147), (.27, .126, .056), "black", (0, 0, .24, .10, .008), .006, "black", corner=.014, r=.004, back=.002)
    for k in range(6):
        kit.box((0, .0525, .108 + k * .0155), (.238, .004, .006), "chrome", skip="-x+x-y")
    kit.block(flat(0, .392, -.06), (.2, .2, .008), "black", r=0, corner=.012, segments=2)            # lid of the bean hopper
    return ctx.piece(kit)


def purifier(ctx):
    kit = Kit(ctx, "purifier")
    half, back, curve = .14, .17, lambda x: -.128 - .042 * (1 - abs(x / .14) ** 3.5)
    edge = lambda xs: [(x, curve(x)) for x in xs]
    rear = [(half, back - .012), (half - .012, back), (.012 - half, back), (-half, back - .012)]
    whole = rear + edge(np.array([-1, -.97, -.9, -.75, -.4, 0, .4, .75, .9, .97, 1]) * half)
    niche = (rear + edge(np.array([-1, -.97, -.9, -.75]) * half) + [(-.105, -.02), (-.09, 0), (.09, 0), (.105, -.02)]
             + edge(np.array([.75, .9, .97, 1]) * half))
    kit.prism(whole, flat(), .05, "white", back=.003, steps=1)
    kit.prism(niche, flat(0, .05), .245, "white", caps="")
    kit.prism(whole, flat(0, .295), .105, "white", r=.014, steps=3)
    kit.block(flat(0, .049, .085), (.15, .10, .004), "grey", r=0, corner=.02, segments=3)            # drip grid
    for k in range(5):
        kit.box((0, .0535, .053 + k * .016), (.12, .002, .005), "graphite", skip="-y")
    kit.block(front(0, .262, .0), (.05, .07, .02), "white-matt", r=.004, corner=.01, segments=2)
    kit.sweep(fillet([(0, .255, .015), (0, .255, .075), (0, .2, .075)], .025, 4), .011, "white-matt", 10)
    kit.block(Frame((0, .262, .088), (1, 0, 0), (0, 1, .25)), (.026, .06, .008), "grey", r=0, corner=.008, segments=2)
    return ctx.piece(kit)


def cups(ctx):
    kit = Kit(ctx, "cups")
    case(kit, flat(), (.22, .12, .018), "oak", (0, 0, .204, .104, .004), .010, "oak", corner=.008, r=.002, back=0, segments=1, steps=1)
    # Nested mouth down: the rims pile up at the bottom and the last cup shows whole.
    for x, rims in ((-.043, 4), (.043, 3)):
        lines = [(.034, 0)]
        for k in range(rims):
            lines += [(.0335, .013 * (k + 1)), (.0355 if k < rims - 1 else .0315, .013 * (k + 1))]
        lines += [(.024, .013 * rims + .062), (0, .013 * rims + .062)]
        kit.lathe((x, .008, 0), UP, lines, "white-matt", 12)
    return ctx.piece(kit)


# On the wall ---------------------------------------------------------------------------------------------------------

def split_ac(ctx, width=.9):
    kit = Kit(ctx, "split-ac")
    lip, chin = (.098, 0), (.178, .052)
    bow = fillet([chin, (.21, .085), (.21, .3), (.02, .3)], .035, 5)[1:-1]
    profile = [(0, .008), (.008, 0), lip, chin, *bow, (.03, .3), (0, .3)]
    slot, inlet = width - .11, ((bow[-1][0] + .03) / 2, .3)
    extrusion(kit, profile, width, "white", [((.138, .026), (0, -.002, slot, .072), .035, "black"),
                                            (inlet, (0, 0, width - .09, .10), .012, "graphite")], r=.012)
    vane = Frame((0, .026, .138), (1, 0, 0), (0, .052, .08))
    kit.block(vane.turned(np.array(Frame((0, 0, 0), (1, 0, 0), (0, 1, .10)).basis)).at(0, -.001, -.010), (slot - .012, .044, .008), "white",
              r=0, corner=.003, segments=1)
    for k in range(4):                              # bars across the inlet
        kit.box((0, .294, inlet[0] - .036 + k * .024), (width - .09, .006, .006), "white", skip="-x+x-y")
    # Seam of the front panel, a hair above the surface.
    kit.box((0, .098, .2095), (width - .03, .0025, .002), "grey", skip="-z")
    kit.block(front(width / 2 - .10, .125, .2095), (.05, .012, .0012), "grey", r=0, corner=.003, segments=1)
    return ctx.piece(kit)


def tv(ctx, width=.95, height=.55):
    kit = Kit(ctx, "tv")
    kit.block(front(0, height * .45, 0), (width * .5, height * .55, .036), "black", r=.008, corner=.01, segments=1, steps=1)
    case(kit, front(0, height / 2, .032), (width, height, .028), "black", (0, .004, width - .018, height - .024, .001), .001, "black-gloss", "black", corner=.006,
         r=.002, back=.008, segments=1, steps=1)
    return ctx.piece(kit)


def kiosk(ctx):
    kit = Kit(ctx, "kiosk")
    kit.block(flat(), (.42, .30, .025), "charcoal", r=.004, corner=.012, segments=2)
    foot, knee, brow = (.135, .024), (.135, 1.09), (.03, 1.425)
    top = fillet([knee, brow, (.02, 1.45), (-.135, 1.45), (-.135, .024)], .02, 3)[1:-1]
    middle = (knee + np.array(top[0])) / 2
    extrusion(kit, [foot, knee, *top, (-.135, .024)], .40, "navy",
              [(middle, (0, .012, .30, .225), .006, "black-gloss"), ((.135, .557), (0, .30, .105, .045), .02, "charcoal")], r=.008)
    kit.block(front(0, .829, .134), (.125, .012, .014), "charcoal", r=0)                              # lip under the ticket mouth
    lettering(kit, "Senhas", front(0, .47, .1362), .078, "sign-white")
    return ctx.piece(kit)
