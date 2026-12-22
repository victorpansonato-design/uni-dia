"""Projector cages, speakers, access point and guarded lamps (p04 p16 p24 p25 p26 p27 p28 p30 p36 p38)."""
import math

import numpy as np

from .parts import Frame, Kit, circle, finish, rrect, sizes, turn


def projector(b, ctx, key, tray, side):
    """`side` stretches the run of the leads along x, from the stem to the tray."""
    v, s = ctx.v, sizes(ctx)
    cx, cy, cz = ctx.m[f"projector.{key}.center"]
    w, h, d = ctx.m[f"projector.{key}.size"]             # along x, y, z
    t, r = s["projector.wall"], s["projector.hole"] / 2 * 1.1
    o = np.array([cx, cy, cz])
    face = lambda n, right, up, half: Frame(o + np.array(n, float) * half, right, up)
    paint, inside = "cage", "cage-in"
    three = [circle(r, 18, (w * q, h * .04)) for q in (-.34, -.02, .315)]
    for n, right in (((0, 0, 1), (1, 0, 0)), ((0, 0, -1), (-1, 0, 0))):
        b.plate(rrect(w, h, .002, 1), three if n[2] > 0 else [c * (-1, 1) for c in three], face(n, right, (0, 1, 0), d / 2), t,
                paint, inside)
    # Lens side, towards the board: two windows and a post between them. Cable side: one opening.
    two = [rrect(d * a, h * .72, .009, 4) + (d * q, 0) for a, q in ((.405, -.222), (.385, .24))]
    b.plate(rrect(d, h, .002, 1), two, face((1, 0, 0), (0, 0, -1), (0, 1, 0), w / 2), t, paint, inside)
    b.plate(rrect(d, h, .002, 1), [rrect(d * .85, h * .72, .009, 4)], face((-1, 0, 0), (0, 0, 1), (0, 1, 0), w / 2), t, paint, inside)
    six = [circle(r, 18, (w * q, d * p)) for q in (-.31, 0, .31) for p in (-.25, .25)]
    b.plate(rrect(w, d, .002, 1), six, face((0, -1, 0), (1, 0, 0), (0, 0, 1), h / 2), t, paint, inside)
    b.plate(rrect(w, d, .002, 1), six, face((0, 1, 0), (1, 0, 0), (0, 0, -1), h / 2), t, paint, inside)

    # The projector itself, hung upside down on the floor of the cage, lens near the door end.
    pw, ph, pd = s["projector.body"]
    low = cy - h / 2 + t + .004
    base = Frame((cx - .02, low, cz + .008), (0, 0, -1), (-1, 0, 0))       # x to the brick, y away from the board, z up
    b.block(base, (pw, pd, ph), "projector", r=.010, corner=.022, steps=3, segments=5)
    front = Frame(base(0, -pd / 2 - .0002, ph * .5), (0, 0, -1), (0, 1, 0))
    b.block(front.at(-pw * .27, -.002, -.0005), (.066, .056, .002), "black", r=.0008, corner=.006, steps=1)
    lens = front.at(-pw * .27, -.002, .001)
    b.lathe(lens.o, lens.z, [(.024, 0), (.024, .012), (.021, .013), (.019, .006), (.017, .003)], "black", 24)
    b.lathe(lens.o, lens.z, [(.018, .002), (.012, .0055), (0, .0075)], "black-gloss", 20)
    b.text("EPSON", Frame(front(pw * .015, -.018, .0004), -front.x, -front.y), .0085, "print", .008)
    for k in range(9):
        b.block(front.at(pw * (.24 + k * .022), 0, -.0002), (.0036, ph * .55, .0006), "dark", r=0, caps="f")
    end = Frame((cx - .02, low + ph * .5, cz + .008 + pw / 2 + .0002), (1, 0, 0), (0, 1, 0))
    for k in range(6):
        b.block(end.at(pd * .1, (k - 2.5) * .009, -.0002), (.07, .0036, .0006), "dark", r=0, caps="f")
    # Mount plate between projector and stem, seen through the windows.
    b.lathe((cx, cy + h / 2 - t - .003, cz), (0, -1, 0), [(.055, 0), (.055, .004), (.018, .005), (.018, .02), (0, .02)], "cage-in", 20)

    # Stem, clamp and flange.
    q = s["stem.radius"]
    top = ctx.ceiling(cx, cz, low=False)
    b.tube((cx, cy + h / 2 + .012, cz), (cx, top, cz), q, paint, 24, caps=False)
    b.lathe((cx, cy + h / 2, cz), (0, 1, 0), [(q * 1.45, 0), (q * 1.45, .008), (q * 1.25, .012), (q * 1.25, .03), (q, .032)], paint, 24)
    for k in (-1, 1):
        ear = Frame((cx + k * q * 1.3, cy + h / 2 + .017, cz), (0, 0, -k), (0, 1, 0))
        b.block(ear, (.03, .034, .004), paint, r=.001, corner=.014, steps=1)
        b.lathe(ear(0, .002, .004), ear.z, [(.006, 0), (.006, .005), (.003, .006), (0, .006)], "steel", 6)
        bolt = Frame((cx, cy + h / 2 + .062, cz + k * q), (k, 0, 0), (0, 1, 0))
        b.lathe(bolt.o, bolt.z, [(.0055, 0), (.0055, .004), (0, .0045)], "steel", 6)
    f = s["flange.radius"]
    b.lathe((cx, top, cz), (0, -1, 0), [(f, 0), (f, .0035), (f - .001, .0045), (q * 1.02, .0045)], paint, 28)
    for k in range(4):
        a = math.tau * (k + .5) / 4
        b.lathe((cx + f * .76 * math.cos(a), top - .0045, cz + f * .76 * math.sin(a)), (0, -1, 0),
                [(.0065, 0), (.0065, .005), (.003, .006), (0, .006)], "steel", 6)

    # Leads: out of the stem near the ceiling, one arched to the tray, one short loop; another down the open side.
    y = v["Y"] + v["slope"] * v[f"tray{tray}"] / v["L"] - (v["rearStep"] if tray > 6 else 0) - v[f"drop{tray}"]
    ty, tz = y + ctx.d["tray.size"], -v[f"tray{tray}"]
    out = np.array([cx + side * q * .6, top - .055, cz - q * .7])
    b.cable([out, out + (side * .03, .012, -.02), out + (side * .10, -.03, (tz - cz) * .45), (cx + side * .22, ty + .05, tz + .01),
             (cx + side * .27, ty, tz)], .0036)
    b.cable([out + (0, -.012, 0), out + (side * .016, -.06, -.012), (cx + side * .045, ty + .03, cz + (tz - cz) * .5),
             (cx + side * .10, ty + .012, tz + .012), (cx + side * .15, ty + .004, tz)], .0036)
    # Taped bundle on the tray beside the hanger.
    lump = np.array([cx + .2 * side - .1, ty + .004, tz + .006])
    b.lathe(lump - (.05, 0, 0), (1, .08, 0), [(0, 0), (.008, .008), (.014, .03), (.012, .06), (.009, .085), (0, .1)], "bag", 9)
    x = cx - w / 2
    b.cable([(cx - q, cy + h / 2 + .10, cz + .01), (cx - .10, cy + h / 2 + .055, cz + .03), (x - .012, cy + h / 2 + .01, cz + .05),
             (x - .016, cy + .02, cz + .045), (x + .01, cy - .03, cz + .03), (cx - pd / 2 - .03, low + ph * .5, cz + .02)], .0034)
    b.block(Frame((x - .013, cy + .03, cz + .046), (0, 0, 1), (0, 1, 0)), (.014, .042, .014), "rubber", r=.003)


def speaker(b, ctx, key, yaw, pitch):
    s = sizes(ctx)
    w, h = ctx.m["speakerFrontSize"]
    deep = s["speaker.depth"]
    o = np.array(ctx.m[f"speaker.{key}.center"])
    level = Frame(o, (1, 0, 0), (0, 1, 0)).turned(turn(yaw=yaw))
    body = Frame(o, (1, 0, 0), (0, 1, 0)).turned(turn(yaw=yaw, pitch=pitch)).at(0, 0, deep / 2)

    def ring(k, q, z, r=.006):
        line = rrect(w * k, h * q, r, 4)
        return np.column_stack([line, np.full(len(line), z)]) @ body.basis.T + body.o
    b.skin([ring(.985, .98, 0), ring(1, 1, -.004), ring(1, 1, -.020), ring(.985, .98, -.0235)], "speaker")
    b.skin([ring(.972, .965, -.0235), ring(.95, .94, -.095), ring(.80, .84, -.112), ring(.62, .70, -.185), ring(.60, .67, -deep + .003),
            ring(.58, .64, -deep)][::-1], "speaker", caps="s")
    # Cloth front, slightly domed, inside the bezel.
    b.skin([ring(.985, .98, 0), ring(.965, .95, -.0015)], "speaker", closed=True)
    b.skin([ring(.965, .95, -.0015), ring(.6, .6, .0025), ring(.2, .2, .0035, .01)], "speaker-cloth", caps="e")
    b.block(body.at(w * .02, h * .16, .0025), (.011, .011, .0012), "logo", r=0, corner=.001, caps="f")
    # U bracket parallel to the ceiling, arms down to the side knobs.
    pivot = (np.array(body(0, 0, -.075)) - o) @ level.basis
    ceiling = ctx.ceiling(o[0], o[2])
    up = min(h / 2 + .035, ceiling - o[1] - .012)
    arm = w * .475 + .012
    for k in (-1, 1):
        lo, hi = pivot[1] - .012, up
        side = Frame(level(k * arm, (lo + hi) / 2, pivot[2]), level.z * -k, level.y)
        b.block(side, (.028, hi - lo, .003), "black", r=.0008, corner=.006, steps=1)
        axis = level.x * k
        b.lathe(level(k * (arm - .016), pivot[1], pivot[2]), axis, [(.012, 0), (.012, .016)], "black", 12)
        b.lathe(level(k * (arm + .003), pivot[1], pivot[2]), axis, [(.026, 0), (.029, .003), (.029, .012), (.025, .015), (0, .015)],
                "black", 14)
    strap = Frame(level(0, up, pivot[2]), level.x, -level.z)
    b.block(strap.at(0, 0, -.003), (2 * arm + .004, .028, .003), "black", r=.0008, corner=.003, steps=1)
    foot = level(0, up, pivot[2])
    b.lathe(foot, (0, 1, 0), [(.016, 0), (.016, max(ceiling - foot[1], .004))], "black", 14)
    back = body(w * .1, -h * .1, -deep)
    b.lathe(back, -body.z, [(.012, 0), (.012, .008), (.005, .01), (.005, .02)], "black", 10)
    return back - body.z * .02, foot


def access_point(b, ctx):
    v, s = ctx.v, sizes(ctx)
    r, x = s["disc.radius"], s["disc.x"] * ctx.marks.stretch[0]
    y = v["Y"] + v["slope"] * v["tray4"] / v["L"] - v["drop4"] + v["tilt"] * -x / v["W"]
    o, d = (x, y, -v["tray4"]), (0, -1, 0)
    b.lathe(o, d, [(r * .55, 0), (r * .55, .006)], "print", 24)
    b.lathe(o, d, [(r * .6, .005), (r * .93, .008), (r, .015), (r * .985, .021), (r * .90, .027), (r * .72, .032), (r * .405, .0355)],
            "disc", 40, crease=50)
    b.lathe(o, d, [(r * .405, .0355), (r * .40, .0342), (r * .385, .0342), (r * .38, .0357)], "key-grey", 32)
    b.lathe(o, d, [(r * .38, .0357), (0, .0372)], "disc", 32)
    b.block(Frame((x + .012, y - .0372, -v["tray4"]), (1, 0, 0), (0, 0, 1)), (.012, .006, .0006), "print", r=0, corner=.002, caps="f")
    b.cable([(x + .06, y + .01, -v["tray4"] + .015), (x + .02, y + .05, -v["tray4"] + .03), (x - .05, y + .045, -v["tray4"] + .026),
             (x - .09, y + .03, -v["tray4"] + .012)], .003, "blue")


def guard(b, ctx, tray, x):
    """Bulkhead lamp: pale oval rim, grey bowl, wire cage with two long bars and four hoops."""
    v, s = ctx.v, sizes(ctx)
    n, w, h = s["guard.size"]
    x = x * ctx.marks.stretch[0]
    y = v["Y"] + v["slope"] * v[f"tray{tray}"] / v["L"] - v[f"drop{tray}"] + v["tilt"] * -x / v["W"]
    at = Frame((x, y, -v[f"tray{tray}"]), (1, 0, 0), (0, 0, 1))          # z points down
    rim = .030

    def ring(k, z, grow=0.):
        line = rrect(n * k + grow, w * k + grow, w * k / 2, 8)
        return np.column_stack([line, np.full(len(line), z)]) @ at.basis.T + at.o
    b.skin([ring(.94, 0), ring(1, .004), ring(1, rim - .004), ring(.97, rim), ring(.88, rim), ring(.86, rim - .006)], "guard", caps="s")
    b.skin([ring(.86, rim - .006), ring(.85, rim + .012), ring(.79, rim + .030), ring(.62, rim + .043), ring(.30, rim + .048)],
           "lens-grey", caps="e")
    wire = .0027
    bowl = lambda q: rim - .004 + (h - rim) * (1 - abs(q) ** 3.2)
    for p in (-.42, .42):                                 # long bars
        span = (n / 2 - w * .5 * (1 - math.sqrt(1 - p * p))) * .95
        b.sweep([at(span * q, p * w * .5, bowl(q) - .004) for q in np.linspace(-1, 1, 15)], wire, "guard", 6, caps=False, up=(0, 0, 1))
    for q in (-.66, -.22, .22, .66):                      # hoops across
        half = w * .5 * .96 * (1 if abs(q) < .5 else .93)
        b.sweep([at(n * .5 * q, half * p, bowl(p) * (1 if abs(q) < .5 else .94) - .001) for p in np.linspace(-1, 1, 13)], wire, "guard", 6,
                caps=False, up=(1, 0, 0))
    for p in (-1, 1):
        b.lathe(at(p * n * .465, 0, rim), at.z, [(.004, 0), (.003, .002), (0, .0025)], "steel", 8)


def build(ctx):
    s = sizes(ctx)
    b = Kit(ctx, "Projectors")
    projector(b, ctx, "Q", 2, .55)
    projector(b, ctx, "R", 7, 1)
    finish(ctx, b)
    b = Kit(ctx, "Speakers")
    from .ceiling import tray_lines
    lines = tray_lines(ctx)
    for key, (yaw, pitch) in zip("ABCD", s["speaker.aim"]):
        tail, foot = speaker(b, ctx, key, yaw, pitch)
        line = lines[0 if key in "AB" else 8]
        a = line[0] if key in "AD" else line[1]
        inward = -1 if key in "AD" else 1
        end = np.array([a[0] + inward * .06, a[1] + .02, a[2]])
        b.cable([tail, tail + (tail - np.array(ctx.m[f"speaker.{key}.center"])) * .25 + (0, -.01, 0), (tail + end) / 2 + (0, -.03, 0), end], .003)
    finish(ctx, b)
    b = Kit(ctx, "CeilingDevices")
    access_point(b, ctx)
    for tray, x in zip((0, 3), s["guard.x"]):
        guard(b, ctx, tray, x)
    finish(ctx, b)
