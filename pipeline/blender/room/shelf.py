"""Wall shelf with its brackets, and everything left on it: laptop, microphone, remotes, eraser, marker, cords (p13 p29 p32)."""
import math

import numpy as np

from .context import unit
from .electrical import plug, socket_center
from .parts import Frame, Kit, finish, rrect, sizes, turn, wall


class Shelf:
    """Positions on the top as shares of the measured shelf: u from the door end to the brick end, w from the wall."""

    def __init__(self, ctx):
        # The survey measures the straight front edge; the rounded corners lie outside it.
        self.width, self.depth = ctx.m["shelfWidth"] + 2 * sizes(ctx)["shelf.corner"], ctx.m["shelfDepth"]
        self.y, self.z = ctx.v["shelfY"], -ctx.v["shelfZ"]

    def at(self, u, w, yaw=0, lift=0):
        """Frame lying on the top: x towards the door, y towards the wall, z up."""
        frame = Frame((-w * self.depth, self.y + lift, self.z + (.5 - u) * self.width), (0, 0, 1), (1, 0, 0))
        return frame.turned(turn(roll=yaw))


def board(ctx, shelf):
    s = sizes(ctx)
    b = Kit(ctx, "Shelf")
    t, r = s["shelf.thickness"], s["shelf.corner"]
    outline = rrect(shelf.width, shelf.depth, (.002, .002, r, r), 8)
    b.prism(outline, shelf.at(.5, .5, lift=-t), t, "shelf-edge", r=.0012, back=.0012, steps=1, face="shelf", crease=30)
    # Pressed steel brackets: flanged strip on the wall, arm under the board, diagonal brace.
    drop, reach, w = s["bracket.drop"], s["bracket.reach"], s["bracket.width"]
    y, sheet = shelf.y - t, .002
    for u in (.2, .8):
        z = shelf.z + (.5 - u) * shelf.width
        back = wall(z, y - drop / 2)
        b.block(back, (w, drop, sheet), "paint-white", r=.0006, corner=.003, steps=1)
        for k in (-1, 1):
            b.block(back.at(k * (w / 2 - sheet / 2), 0, sheet), (sheet, drop - .004, .011), "paint-white", r=.0006, steps=1)
        for q in (-.3, .22):
            b.lathe(back(0, q * drop, sheet), back.z, [(.0042, 0), (.0038, .0016), (0, .0022)], "steel", 10)
        b.block(Frame((-reach / 2, y - sheet, z), (0, 0, 1), (1, 0, 0)), (w, reach, sheet), "paint-white", r=.0006, corner=.003,
                steps=1)
        a, c = np.array([-.012, y - drop * .74, z]), np.array([-reach * .8, y - .004, z])
        b.sweep([a, c], profile=rrect(w * .62, .003, .0005, 1), material="paint-white", up=(0, 1, 0))
        for k in (-1, 1):
            shift = np.array([0, -.005, k * w * .3])
            b.sweep([a + shift, c + shift], profile=rrect(.002, .011, .0005, 1), material="paint-white", up=(0, 1, 0))
    finish(ctx, b)


def laptop(b, ctx, shelf):
    w, t, d = sizes(ctx)["laptop.size"]
    # Hinge along the wall; lid logo in the room-side corner nearest the door.
    at = shelf.at(.72, .467, yaw=-1)
    foot = .0018
    for x in (-.4, .4):
        for y in (-.38, .38):
            b.block(at.at(x * w, y * d), (.03, .008, foot), "rubber", r=0, corner=.003, caps="")
    base = t * .55
    lid = foot + base + .0008
    b.prism(rrect(w - .003, d - .004, .006, 4), at.at(0, 0, foot), base, "graphite-side", r=.001, back=.004)
    b.prism(rrect(w, d, .006, 4), at.at(0, 0, lid), t - lid, "graphite", r=.0014, back=.0008)
    corner = at(w / 2 - .042, -d / 2 + .04, t + .0002)
    b.text("ThinkPad", Frame(corner, at.y * .8 + at.x * .6, at.y * .6 - at.x * .8), .0115, "logo", .01)
    for k, y, pw in ((-1, .055, .012), (-1, .02, .010), (-1, -.02, .015), (1, .06, .03), (1, .0, .014), (1, -.04, .012)):
        side = Frame(at(k * (w / 2 - .0013), y, foot + base * .55), at.y * k, at.z)
        b.block(side, (pw, .0045, .0004), "dark", r=0, corner=.001, caps="f")
    return at, w, d


def microphone(b, ctx, shelf):
    n, r = sizes(ctx)["mic.length"], .018
    at = shelf.at(.81, .078, yaw=2, lift=.0255)
    a, d = at(n / 2), -at.x                             # from the orange end, by the door, to the head

    def turned(profile, paint):
        b.lathe(a, d, profile, paint, 24)
    turned([(0, -.0005), (r * .82, 0), (r * .9, .0015), (r * .92, .006)], "orange")
    turned([(r * .94, .005), (r, .0075), (r * 1.02, .06), (r * 1.06, n * .62), (r * 1.1, n * .715)], "black")
    turned([(r * 1.1, n * .715), (r * 1.2, n * .72), (r * 1.2, n * .745), (r * 1.14, n * .75)], "steel")
    turned([(r * 1.12, .75 * n), (r * 1.3, .79 * n), (r * 1.41, .84 * n), (r * 1.42, .87 * n)], "mic-mesh")
    turned([(r * 1.43, .868 * n), (r * 1.46, .874 * n), (r * 1.46, .888 * n), (r * 1.43, .894 * n)], "steel")
    dome = [(r * 1.42 * math.cos(t), (.893 + .107 * math.sin(t)) * n) for t in np.linspace(0, math.pi / 2, 6)]
    turned(dome[:-1] + [(0, n)], "mic-mesh")
    # White mark (illegible) and display window on the grip, on the upper room side.
    facing = unit(-at.y * .75 + at.z * .65)
    for along, size, paint in ((.2 * n, (.014, .008), "logo"), (.5 * n, (.03, .012), "black-gloss")):
        spot = Frame(a + d * along + facing * (r * 1.03 + .0006), at.x, np.cross(facing, at.x))
        b.block(spot.at(0, 0, -.0004), (*size, .0008), paint, r=0, corner=.001, caps="f")


def remote(b, frame, size, keys, screen=None, waist=.94, corner=.32):
    """Hand control lying on its back. x runs along the body, screen end at +x; keys are (x, y, w, h, paint) in shares."""
    n, w, t = size
    rings = []
    for grow, z in ((-.006, 0), (-.0025, .003), (0, t * .6), (-.0004, t * .86), (-.0014, t * .96), (-.003, t)):
        line = rrect(n + 2 * grow, w + 2 * grow, w * corner, 5)
        line = line * np.column_stack([np.ones(len(line)), 1 - (1 - waist) * (line[:, 0] < 0)])
        rings.append(np.column_stack([line, np.full(len(line), z)]) @ frame.basis.T + frame.o)
    b.skin(rings, "remote", caps="e")
    top = frame.at(0, 0, t)
    if screen:
        x, sw, sh = screen
        b.block(top.at(x * n), (sw * n + .005, sh * w + .005, .0009), "lcd-frame", r=.0004, corner=.003, steps=1, caps="f")
        b.block(top.at(x * n, 0, .0004), (sw * n, sh * w, .0008), "lcd", r=0, corner=.0015, caps="f")
    for x, y, kw, kh, tone in keys:
        b.block(top.at(x * n, y * w, -.0004), (kw * n, kh * w, .0019), tone, r=.0006, corner=min(kw * n, kh * w) * .4,
                steps=1, caps="f", segments=2)


def grid(x0, x1, nx, y0, y1, ny, w, h, tone, skip=()):
    return [(x, y, w, h, tone) for i, x in enumerate(np.linspace(x0, x1, nx)) for j, y in enumerate(np.linspace(y0, y1, ny))
            if (i, j) not in skip]


def small_things(b, ctx, shelf):
    # The three controls lie across the shelf with the screen end towards the wall (p13).
    remote(b, shelf.at(.443, .495, yaw=94), (.155, .042, .02), grid(-.36, -.02, 4, -.27, .27, 3, .075, .17, "key-white"),
           (.27, .30, .62))
    keys = grid(-.27, .0, 4, -.27, .27, 3, .055, .16, "key-green", {(0, 1), (3, 0)})
    keys += [(-.40, 0, .02, .34, "key-grey"), (.06, 0, .05, .5, "key-green")]
    remote(b, shelf.at(.366, .55, yaw=95), (.158, .047, .021), keys, (.29, .27, .66))
    keys = grid(-.33, .14, 9, -.33, .33, 5, .03, .11, "key-white", {(4, 2), (4, 1), (4, 3), (5, 2)})
    keys += [(-.42, .22, .035, .16, "dark"), (-.42, -.22, .035, .16, "key-grey"), (-.07, 0, .06, .24, "key-grey")]
    keys += [(x, y, .05, .22, "black") for x in (.24, .31, .38) for y in (-.29, 0, .29)]
    remote(b, shelf.at(.245, .595, yaw=95), (.176, .052, .024), keys, waist=.98, corner=.2)

    # Slim black pen between the two larger controls.
    at = shelf.at(.305, .505, yaw=93, lift=.0065)
    b.lathe(at(-.075), at.x, [(0, 0), (.0025, .001), (.0048, .03), (.006, .07), (.0064, .13), (.0055, .148), (0, .15)], "black", 14)

    # Eraser: blue shell on a thick felt, label on the face that looks at the room.
    n, h, w = sizes(ctx)["eraser.size"]
    at = shelf.at(.245, .175, yaw=-5)
    b.prism(rrect(n - .002, w + .001, .008, 3), at, h * .24, "felt", r=.002, steps=1, caps="f")
    rings = [np.column_stack([rrect(n + 2 * grow, w + 2 * grow, .009, 4), np.full(20, z * h)]) @ at.basis.T + at.o
             for grow, z in ((-.002, .2), (0, .24), (0, .72), (-.001, .74), (-.004, .93), (-.009, 1))]
    b.skin(rings, "blue", caps="e")
    b.art("eraser-label", Frame(at(-n * .03, -w / 2 - .0006, h * .5), at.x, at.z), *ctx.graphic_size("eraser-label"))
    # Small board peeking out behind the eraser, green and blue (p32).
    at = shelf.at(.165, .06, yaw=3)
    b.block(at, (.03, .012, .006), "green", r=.0006, steps=1)
    b.block(at.at(.02, 0, .001), (.012, .013, .006), "blue", r=.0008, steps=1)

    # Red marker: cap to the brick, white label with a yellow stripe, pale tail.
    m = sizes(ctx)["marker.length"]
    at = shelf.at(.345, .29, yaw=4, lift=.0092)
    for a, c, r0, r1, tone in ((0, .30, .0068, .0082, "red"), (.30, .70, .0086, .0086, "paper"),
                               (.70, .80, .0087, .0087, "yellow"), (.80, .97, .0084, .008, "pink")):
        b.lathe(at((a - .5) * m), at.x, [(r0 * .8, 0), (r0, .0012), (r1, (c - a) * m)], tone, 16)
    b.lathe(at(-.5 * m), at.x, [(0, 0), (.0055, .0001)], "red", 16)
    b.lathe(at(.47 * m), at.x, [(.008, 0), (.005, .003), (0, .0035)], "pink", 16)
    # Leaflet under the microphone (p13), illegible.
    at = shelf.at(.68, .125, yaw=3)
    b.block(at, (.16, .055, .0007), "paper", r=0, caps="f")
    b.block(at.at(-.03, -.008, .0002), (.06, .009, .0007), "red", r=0, caps="f")


def cords(b, ctx, shelf, lap):
    """Cords of p32: photo pixels cast on planes parallel to the wall, tied to the modelled ends."""
    s = sizes(ctx)
    at, w, d = lap
    under = shelf.y - s["shelf.thickness"]
    near, far = shelf.z + shelf.width / 2, shelf.z - shelf.width / 2

    def trace(out, *pixels):
        """`out` is the distance from the wall, one for all or running evenly from first to last."""
        return [ctx.marks.on_plane(["p32", *p], (-q, 0, 0), (1, 0, 0))[0]
                for p, q in zip(pixels, np.linspace(*np.broadcast_to(out, 2), len(pixels)))]
    # Thick loop: from the laptop's far end, round behind the shelf, a wide sweep below, up to the near bracket.
    end = at(-w / 2, d * .2, .009)
    b.tube(end, end - at.x * .03, .0052, "rubber", 10)
    low = trace(.1, (481, 560), (495, 602), (516, 660), (560, 715), (610, 750), (660, 754), (715, 733), (752, 690), (772, 630),
                (777, 580))
    low += trace((.11, .16), (772, 555), (762, 536), (748, 523))
    b.cable([end - at.x * .028, (end[0] - .01, end[1] + .004, far - .025), (end[0] - .02, under - .02, far - .03),
             (low[0][0] - .02, low[0][1], min(low[0][2], far)), *low[1:], (-.17, under - .006, low[-1][2] - .05),
             (-.18, under - .005, low[-1][2] - .13)], .0038, sides=8)
    # Thin lead beside it, down to the supply on the floor.
    x, z = s["supply.position"]
    supply = np.array([x, 0, z])
    drop = trace(.085, (497, 560), (512, 615), (521, 680), (512, 725), (497, 760))
    out = at(-w / 2, d * .33, .009)
    b.tube(out, out - at.x * .014, .0035, "rubber", 8)
    b.cable([out - at.x * .012, (out[0], out[1] + .01, far - .03), (out[0] - .01, under - .03, far - .025), *drop,
             (-.055, .09, z + .09), (-.10, .03, z + .06), (-.16, .0035, z + .13), (-.215, .003, z + .21), (-.19, .003, z + .27),
             (-.125, .003, z + .20), (-.13, .003, z + .11), (-.105, .012, z + .058)], .0021)
    box = Frame(supply, (.55, 0, .84), (.84, 0, -.55))
    b.block(box, (.048, .1, .03), "black", r=.004, corner=.006)
    b.block(box.at(0, -.022, .0298), (.044, .026, .0006), "paper", r=0, corner=.001, caps="f")
    b.block(Frame(box(0, -.0495, .015), box.x, box.z), (.02, .014, .006), "rubber", r=.002, steps=1)
    # Mains lead from the lower far socket of T9, with its pale tag.
    face = wall(-ctx.v["o7"], ctx.v["outletY"], s["socket.plateDepth"] * .55).at(*socket_center(ctx, -1, -1))
    leave = plug(b, face)
    p1 = leave + (-.014, -.012, -.012)
    p2 = p1 + (-.004, -.040, -.028)
    b.tube(p1, p2, .0062, "paper", 10)
    b.cable([leave, p1, p2, p2 + (.006, -.06, -.022), p2 + (.012, -.13, -.02), (-.075, .13, p2[2] - .05),
             (-.105, .03, p2[2] - .07), (-.17, .0045, p2[2] - .12), (-.225, .004, p2[2] - .2), (-.205, .004, p2[2] - .28),
             (-.15, .004, p2[2] - .33), (-.135, .006, z + .085), box(0, -.052, .015)], .0031)
    # Slack loops under the board.
    hang = trace(.12, (607, 541), (630, 572), (655, 592), (685, 597), (698, 583), (706, 572), (722, 555), (738, 534))
    b.cable([(hang[0][0], under + .001, hang[0][2]), *hang, (-.05, under + .001, hang[-1][2] + .035)], .0021)
    hang = trace(.2, (585, 537), (590, 566), (592, 588))
    b.cable([(hang[0][0], under + .001, hang[0][2]), *hang], .002)
    b.tube(hang[1], hang[2], .0045, "rubber", 8)
    # Video lead: metal plug beside the laptop, over the controls and the door end, loop, back under the board.
    jack = shelf.at(.475, .235, yaw=160, lift=.009)
    b.lathe(jack(-.012), jack.x, [(0, 0), (.0065, .0002), (.0065, .01), (.008, .0105), (.008, .019), (.005, .02), (.0045, .03)],
            "chrome", 14)
    # It turns back behind the near brace and hangs along the front before it goes up under the board.
    loop = trace((.24, .22), (765, 560), (790, 580), (815, 601), (829, 607)) + trace((.2, .06), (833, 597), (820, 572), (797, 550),
                                                                                   (770, 537), (750, 533))
    loop += trace((.06, .16), (732, 533), (700, 543), (665, 562), (625, 583), (590, 584), (562, 562), (548, 527))
    b.cable([jack(.016), shelf.at(.38, .29, lift=.03)(), shelf.at(.25, .40, lift=.032)(), shelf.at(.16, .465, lift=.007)(),
             shelf.at(.08, .53, lift=.0032)(), shelf.at(-.004, .575, lift=.0026)(), *loop, (loop[-1][0], under + .001, loop[-1][2])], .0023)


def port_lead(b, ctx, shelf):
    """Lead from the wall port, passing under the far end of the shelf (p29)."""
    y, z = sizes(ctx)["port.y"], ctx.m["shelfOutletCenter"][2]
    under = shelf.y - sizes(ctx)["shelf.thickness"]
    far = shelf.z - shelf.width / 2
    b.block(wall(z, y + .004, .002), (.013, .012, .012), "rubber", r=.001, steps=1)
    b.cable([(-.012, y + .003, z), (-.026, y - .012, z + .012), (-.04, under - .012, far - .03), (-.07, under - .03, far + .04),
             (-.12, under - .012, far + .14), (-.15, under - .006, far + .22)], .0032)


def build(ctx):
    shelf = Shelf(ctx)
    board(ctx, shelf)
    b = Kit(ctx, "ShelfItems")
    lap = laptop(b, ctx, shelf)
    microphone(b, ctx, shelf)
    small_things(b, ctx, shelf)
    cords(b, ctx, shelf, lap)
    port_lead(b, ctx, shelf)
    finish(ctx, b, "loose")
