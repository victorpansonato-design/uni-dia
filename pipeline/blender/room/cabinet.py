"""Vented wall box in the brick corner, the receiver, control and round grille on it, power strip and cords (p16 p19 p24 p32)."""
import math

import numpy as np

from .electrical import plug, socket_center
from .parts import Frame, Kit, circle, finish, rrect, sizes, turn, wall


def case(b, ctx):
    """Returns the height of the top."""
    v, s = ctx.v, sizes(ctx)
    depth, height = ctx.m["cabinetFrontSize"]            # out from the white wall, vertical
    length = v["boxZ"]
    y, near = v["boxY"], -v["L"] + length
    t = .0012
    # Side facing the door, with the six slots high up beside the wall.
    side = Frame((-depth / 2, y, near), (1, 0, 0), (0, 1, 0))
    slots = [rrect(.0055, .044, .0027, 3) + (depth * (.26 + k * .034), height * .30) for k in range(6)]
    b.plate(rrect(depth, height, .002, 1), slots, side, t, "cabinet", inside="dark")
    b.block(side.at(depth * .33, height * .30, -.012), (.1, .06, .001), "dark", r=0, caps="f")
    for x, h in ((.23, .43), (.42, .12)):
        b.lathe(side(depth * x, height * h, 0), side.z, [(.0022, 0), (.0022, .0006), (0, .0009)], "print", 8)
    # Bent sheet body: top, bottom, back towards the brick.
    middle = (-depth / 2, y, near - length / 2)
    b.block(Frame((middle[0], y + height / 2 - t, middle[2]), (1, 0, 0), (0, 0, -1)), (depth, length, t), "cabinet-side", r=0,
            corner=.002, caps="f")
    b.block(Frame((middle[0], y - height / 2 + t, middle[2]), (1, 0, 0), (0, 0, 1)), (depth, length, t), "cabinet", r=0,
            corner=.002, caps="f")
    # Dark inside, seen through the wedge the loose cover leaves open.
    b.block(Frame((-depth + .012, y, middle[2]), (0, 0, 1), (0, 1, 0)), (length - .003, height - .003, .001), "dark", r=0, caps="f")
    # Cover with the oblong grille, hinged at the bottom and leaning out at the top.
    lean = math.degrees(math.atan2(s["cabinet.lip"], height))
    foot = Frame((-depth - .004, y - height / 2, middle[2]), (0, 0, 1), (0, 1, 0)).turned(turn(pitch=lean))
    cover = foot.at(0, height / 2)
    w, h = length * .70, height * .40
    grille = rrect(w, h, h / 2, 8) + (0, -height * .02)
    hole = circle(.013, 14, (-length * .02, height * .31))
    b.plate(rrect(length, height, .018, 5), [grille, hole], cover, .0012, "cabinet-side", inside="dark")
    b.prism(rrect(length, height, .018, 5), cover.at(0, 0, -.013), .0125, "cabinet-side", caps="")
    b.block(cover.at(0, -height * .02, -.004), (w + .012, h + .012, .001), "grille", r=0, caps="f")
    b.block(cover.at(-length * .02, height * .31, -.006), (.034, .034, .001), "dark", r=0, caps="f")
    return y + height / 2


def on_top(b, ctx, top):
    far = -ctx.v["L"]
    # Receiver: low black case, small pale label, two short aerials.
    at = Frame((-.195, top, far + .185), (1, 0, 0), (0, 0, -1)).turned(turn(roll=-4))
    b.block(at, (.172, .098, .036), "black", r=.007, corner=.012, steps=3, segments=4)
    b.block(at.at(-.045, .0, .0359), (.018, .012, .0004), "paper", r=0, caps="f")
    front = Frame(at(0, -.0492, .018), at.x, at.z)
    b.block(front, (.125, .018, .0008), "black-gloss", r=0, corner=.003, caps="f")
    for x, tilt in ((.062, -7), (.088, 5)):
        base = at(x, .02, .012)
        up = np.array([math.sin(math.radians(tilt)), 1, .10])
        up = up / np.linalg.norm(up)
        b.lathe(base, up, [(.0035, 0), (.0035, .018), (.0024, .02), (.0022, .118), (.0040, .122), (.0040, .138), (0, .141)], "black", 10)
    b.cable([at(.085, .0, .016), at(.115, -.015, .018), at(.14, .01, .012), at(.155, .06, .006), at(.165, .14, .004)], .004)
    # Control lying in front, big white ring and tiny keys.
    at = Frame((-.178, top, far + .292), (1, 0, 0), (0, 0, -1)).turned(turn(roll=-11))
    b.block(at, (.152, .042, .016), "black", r=.005, corner=.012, steps=3, segments=4)
    face = at.at(-.022, 0, .0161)
    b.plate(circle(.0135, 20), [circle(.0075, 14)], face, .0002, "logo", back=False)
    b.block(at.at(-.062, .004, .0157), (.006, .006, .0008), "red", r=0, corner=.003, caps="f")
    for i in range(4):
        for j in range(3):
            tone = ("key-grey", "logo", "key-grey")[j]
            b.block(at.at(.012 + i * .0125, (j - 1) * .0105, .0157), (.0055, .0035, .0008), tone, r=0, corner=.001, caps="f")
    b.block(at.at(.064, 0, .0157), (.007, .016, .0008), "logo", r=0, corner=.002, caps="f")
    # Unidentified round grille on a pale square, leaning on the wall: dark disc, pale rim and swirling spokes.
    w, h = sizes(ctx)["fanCard.size"]
    foot = Frame((-.045, top + .002, far + .108), (0, 0, 1), (0, 1, 0)).turned(turn(pitch=-9))
    card = foot.at(0, h / 2)
    b.block(card, (w, h, .012), "disc", r=.003, corner=.03, segments=5)
    r = w * .455
    b.lathe(card(0, 0, .012), card.z, [(r, 0), (r, .003), (r * .94, .005), (r * .88, .003)], "graphite-side", 32)
    b.lathe(card(0, 0, .012), card.z, [(r * .9, .001), (0, .001)], "black", 32)
    b.lathe(card(0, 0, .012), card.z, [(r * .24, .001), (r * .24, .005), (r * .2, .006), (0, .006)], "graphite-side", 20)
    for k in range(9):
        a = k * math.tau / 9
        arc = [card(r * q * math.cos(a + twist), r * q * math.sin(a + twist), .0145)
               for q, twist in ((.22, 0), (.42, .16), (.64, .24), (.88, .2))]
        b.sweep(arc, profile=rrect(.0075, .003, .0008, 1), material="logo", up=card.z)


def strip(b, ctx, top):
    v, s = ctx.v, sizes(ctx)
    w, h, d = s["powerStrip.size"]
    z = -v["o11"] + .03
    y = v["boxY"] - ctx.m["cabinetFrontSize"][1] / 2 - .145 - h / 2
    at = wall(z, y)
    b.block(at, (w, h, d), "black", r=.004, corner=.006)
    for k in range(5):
        spot = at.at(0, h * (.36 - k * .165), d)
        b.lathe(spot.o, spot.z, [(.0165, 0), (.0165, .0015), (.015, .0015), (.014, .0004), (0, .0004)], "black-gloss", 16)
    b.block(at.at(0, -h * .43, d - .0002), (.014, .010, .0015), "led", r=.0005, steps=1)
    # Two bulky adapters sticking out, as in p16.
    for row, size in ((.36, (.036, .06, .045)), (.03, (.05, .046, .058))):
        q = at.at(-.004, h * row, d)
        b.block(q, size, "black", r=.004, corner=.006)
    # Cord down to T13 and the pair of dark plugs there.
    face = wall(-v["o11"], v["outletY"], s["socket.plateDepth"] * .55)
    lower, upper = (plug(b, face.at(*socket_center(ctx, -1, row)), .03) for row in (-1, 1))
    foot = at(0, -h / 2, d / 2)
    b.cable([foot + (0, .004, 0), foot + (-.002, -.03, 0), (upper[0] - .002, upper[1] + .05, upper[2] + .006),
             (upper[0] - .012, upper[1] + .012, upper[2]), upper], .0036)
    b.cable([lower, lower + (-.014, -.008, -.004), lower + (-.012, -.07, -.03), lower + (.012, -.22, -.055), (-.02, .085, lower[2] - .06),
             (-.03, .012, lower[2] - .02), (-.03, .01, lower[2] + .06)], .003)
    # Cords falling from the box: white spiral wrap and two dark ones with a loose tail.
    bottom = v["boxY"] - ctx.m["cabinetFrontSize"][1] / 2
    b.cable([(-.03, bottom + .01, z - .30), (-.026, bottom - .06, z - .28), (-.022, bottom - .16, z - .22), (-.02, y + h * .33, z - .1),
             (-.03, y + h * .28, z - .028)], .0065, "logo", sides=8)
    b.cable([(-.055, bottom + .01, z - .28), (-.045, bottom - .08, z - .25), (-.055, bottom - .17, z - .19), (-.05, y + .06, z - .1),
             at(-.02, h * .36, d + .02)], .003)
    b.cable([(-.06, bottom + .01, z - .30), (-.05, bottom - .10, z - .27), (-.06, y + .03, z - .20), (-.048, y - .06, z - .12),
             (-.06, y - .10, z - .09), (-.05, y - .15, z - .11), (-.065, y - .20, z - .14)], .0026)
    b.cable([at(-.028, h * .03, d + .03), (-.05, y - .01, z - .07), (-.045, y - .07, z - .10), (-.055, y - .14, z - .10),
             (-.06, y - .19, z - .13)], .0026)
    # Knot of spare lead hanging in the corner, pale.
    b.cable([(-.055, y + .10, z - .26), (-.085, y + .07, z - .24), (-.06, y + .04, z - .25), (-.09, y + .05, z - .27),
             (-.07, y + .095, z - .25), (-.05, y + .05, z - .26)], .0045, "key-grey")


def build(ctx):
    b = Kit(ctx, "CornerCabinet")
    top = case(b, ctx)
    strip(b, ctx, top)
    finish(ctx, b)
    b = Kit(ctx, "CabinetItems")
    on_top(b, ctx, top)
    finish(ctx, b, "loose")
