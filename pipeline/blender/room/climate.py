"""Two different split units: LG over the entrance (p27 p31 p38 p05) and Elgin beside the ceiling step (p29 p40)."""
import numpy as np

from .context import fillet
from .parts import Frame, Kit, dedupe, finish, inset, sizes

# Side silhouettes as (distance from the wall, height) over the measured depth and height.
FRONT = [(0, 0), (.16, 0), (.60, .055), (.90, .215), (1, .46), (.985, .84), (.90, 1), (0, 1)]
REAR = [(0, 0), (.22, 0), (.62, .075), (.92, .30), (1, .52), (.97, .88), (.88, 1), (0, 1)]


def outline(shape, d, h, radii):
    """Rounded silhouette in metres, counter-clockwise."""
    pts = [np.array(p) * (d, h) for p in shape]
    out = []
    n = len(pts)
    for i, r in enumerate(radii):
        out.extend(fillet([pts[i - 1], pts[i], pts[(i + 1) % n]], r, 5)[1:-1] if r else [pts[i]])
    return dedupe(out)


def portion(line, lo, hi):
    """Stretch of the outline between two heights on the room side, bottom to top, exact at both ends."""
    d = line[:, 0].max()
    start = int(np.argmin(line[:, 0] + line[:, 1] * 10))
    ring = np.roll(line, -start, axis=0)
    ring = ring[ring[:, 0] > d * .12]
    out = [q for q in ring if lo < q[1] < hi]
    for level, where in ((lo, 0), (hi, len(out) + 1)):
        for a, b in zip(ring, ring[1:]):
            if a[1] <= level <= b[1] and b[1] > a[1]:
                out.insert(where, a + (b - a) * (level - a[1]) / (b[1] - a[1]))
                break
    return dedupe(out) if len(out) > 2 else np.array(out)


def shell_of(line, thick):
    """Closed strip behind an open run of the silhouette."""
    t = np.gradient(line, axis=0)
    n = np.column_stack([t[:, 1], -t[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True)
    return np.vstack([line, (line - n * thick)[::-1]])


class Unit:
    def __init__(self, ctx, kit, depth, center, shape, radii, cap, end, lines):
        v, s = ctx.v, sizes(ctx)
        self.kit, self.h, self.d, self.w = kit, v["acH"], v["acDepth"], v["acWidth"]
        self.y, self.z = center - self.h / 2, -depth
        self.line = outline(shape, self.d, self.h, radii)
        slit0, slit1, cover = (q * self.h for q in lines)
        thick = s["ac.panel"]
        gap = .0018
        # Core with the dark gaps, end caps, then the visible skins on top of it.
        core = inset(self.line, thick * .8)
        deep = .012
        for lo, hi, a, c in ((slit0 - deep, slit1 + deep, cap, self.w - cap), (cover - deep, cover + deep, cap * .2, self.w - cap * .2),
                             (-1, cover, cap - deep / 2, cap + deep / 2), (-1, cover, self.w - cap - deep / 2, self.w - cap + deep / 2)):
            band = portion(core, lo, hi)
            closing = np.arange(len(band)) == len(band) - 1
            self.run(band, a, c, "dark", caps="", skip=closing)
        self.solid(portion(self.line, cover, self.h * 2), cover, 0, self.w, "plastic", end, end)
        lower = portion(self.line, -1, cover - gap)
        self.solid(lower, cover - gap, 0, cap, "plastic-side", end, 0, "b")
        self.solid(lower, cover - gap, self.w - cap, self.w, "plastic-side", 0, end, "f")
        rear = portion(self.line, -1, slit0)
        self.solid(rear, slit0, cap + .0008, self.w - cap - .0008, "plastic-side", 0, 0, "")
        vane = portion(self.line, slit1, cover - gap * 1.6)
        self.run(shell_of(inset_open(vane, .0025), .004), cap + .003, self.w - cap - .003, "vane", crease=30, caps="")

    def solid(self, line, level, a, b, paint, back, front, caps="fb"):
        """Part of the cabinet from an open run of the silhouette to the wall; only its outer edges are rounded."""
        low = line[0][1] < self.h * .02
        start = [(0, 0)] if low else [(0, level)]
        stop = [(0, self.h)] if line[-1][1] > self.h * .98 else [(0, level)]
        shape = dedupe(np.vstack([start, line, stop]))
        after = np.roll(shape, -1, axis=0)
        at_wall = (shape[:, 0] < 1e-6) & (after[:, 0] < 1e-6)
        at_seam = (np.abs(shape[:, 1] - level) < 1e-6) & (np.abs(after[:, 1] - level) < 1e-6)
        self.run(shape, a, b, paint, back=back, front=front, crease=30, keep=at_wall | at_seam, skip=at_wall | at_seam, caps=caps)

    def run(self, shape, a, b, paint, **kw):
        """Extrude a silhouette from the door end (0) to the brick end (width)."""
        frame = Frame((0, self.y, self.z + self.w / 2 - a), (-1, 0, 0), (0, 1, 0))
        extra = {k: kw[k] for k in ("caps", "crease", "keep", "skip") if k in kw}
        self.kit.prism(shape, frame, b - a, paint, r=kw.get("front", 0), back=kw.get("back", 0), steps=4, **extra)

    def side(self, towards_door):
        """Frame on an end face, origin at its lower corner beside the wall; x runs to the reader's right."""
        k = 1 if towards_door else -1
        frame = Frame((0, self.y, self.z + k * (self.w / 2 + .0006)), (k, 0, 0), (0, 1, 0))
        return lambda out, up: frame.at(-k * out * self.d, up * self.h)

    def on_front(self, name, u, top, size, lift=.0008):
        """Artwork wrapped on the cover: u from the brick end to the door end, `top` measured down from the top edge."""
        w, h = size
        line = portion(self.line, self.h * .3, self.h * .995)[::-1]
        s = np.concatenate([[0], np.linalg.norm(np.diff(line, axis=0), axis=1).cumsum()])
        t = top * self.h + np.linspace(0, h, 7)
        curve = np.column_stack([np.interp(t, s, line[:, i]) for i in (0, 1)])
        pts = [(-x, self.y + y, self.z + (u - .5) * self.w) for x, y in curve]
        self.kit.wrap(name, pts, (0, 0, 1), -w / 2, w / 2, lift)


def inset_open(line, amount):
    t = np.gradient(line, axis=0)
    n = np.column_stack([t[:, 1], -t[:, 0]])
    return line - n / np.linalg.norm(n, axis=1, keepdims=True) * amount


def knockout(kit, frame, size=.034):
    """Moulded outline of the pipe outlet: dashes around a rounded corner (p05 p29 p40)."""
    for x, y, w, h in ((-.5, .28, .06, .34), (-.5, -.25, .06, .34), (-.22, .5, .34, .06), (.28, .5, .3, .06), (-.2, -.5, .34, .06),
                       (-.2, .0, .05, .5), (.02, .22, .32, .05)):
        kit.block(frame.at(x * size, y * size, -.0004), (w * size, h * size, .0005), "print", r=0, corner=.0005, caps="f")


def build(ctx):
    v, s = ctx.v, sizes(ctx)
    size = ctx.graphic_size
    b = Kit(ctx, "SplitUnits")
    front = Unit(ctx, b, v["acX"], ctx.m["ac.X.center"][1], FRONT, (.004, .02, .03, .05, .05, .06, .018, .004),
                 s["ac.capFront"], s["ac.endRadius"], (.085, .112, .285))
    front.on_front("ac-front-mark", .5, .55, size("ac-front-mark"))
    side = front.side(False)
    w, h = size("ac-front-label")
    b.art("ac-front-label", side(.13 + w / 2 / front.d, .94 - h / 2 / front.h), w, h)
    b.block(side(.12, .13).at(0, 0, -.0003), (.04, .042, .0006), "dark", r=0, corner=.004, caps="f")
    side = front.side(True)
    w, h = size("ac-front-data")
    b.art("ac-front-data", side(.09 + w / 2 / front.d, .90 - h / 2 / front.h), w, h)
    knockout(b, side(.2, .14))

    rear = Unit(ctx, b, v["acZ"], ctx.m["ac.Z.center"][1], REAR, (.004, .02, .03, .045, .06, .06, .022, .004),
                s["ac.capRear"], s["ac.endRadiusRear"], (.135, .16, .36))
    rear.on_front("ac-rear-seal", .575, .075, size("ac-rear-seal"))
    rear.on_front("ac-rear-brand", .435, .43, size("ac-rear-brand"))
    side = rear.side(True)
    w, h = size("ac-rear-label")
    b.art("ac-front-label", side(.52, .90 - h / 2 / rear.h), w, h)
    w, h2 = size("ac-rear-data")
    b.art("ac-rear-data", side(.45, .87 - (h + h2 / 2) / rear.h), w, h2)
    knockout(b, side(.22, .15))

    # Supply cord of the rear unit up to the splice box at the end of C8 (p12 p24 p29).
    from .ceiling import tray_ends, tray_lines
    a = tray_lines(ctx)[7][0]
    x = tray_ends(ctx, 7)[0]
    b.cable([(-.07, rear.y + rear.h * .62, rear.z - rear.w / 2 + .01), (-.075, rear.y + rear.h * .6, rear.z - rear.w / 2 - .03),
             (-.08, a[1] + .03, a[2] + .06), (min(x, -.05) - .02, a[1] + .02, a[2] + .012)], .0045)
    finish(ctx, b)
