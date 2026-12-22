"""The refurbished hall: dark shell, black ceiling with a violet-lit grid, truss and fixtures, LED wall, arrival. Owner: hall.

Light sources that shine in the bake are lamps; what the visitor sees lit is a cheap emissive face fed by assets/event/hall/leds.png.
"""
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from room import corridor, facade
from room.context import ROOT, linear

ART = ROOT / "assets/event/hall"
LEDS = ("blue", "violet", "lime", "line", "white", "warm", "ice", "off")          # flat columns of leds.png
WASHES, ATLAS = ("blue", "violet", "lime"), 20                                    # then washes four columns wide
TINT = {"blue": "#2a5cff", "violet": "#7a2cff", "lime": "#a4ff3c", "white": "#fff1de", "warm": "#ffa050", "ember": "#ff7a30"}
RHYTHM = ("violet", "blue", "blue", "lime", "blue", "violet", "blue")             # posts from the entrance to the LED wall
POST, LED = .075, .018                            # section of the posts and width of their light line


def rgb(value):
    return [int(value[i:i + 2], 16) for i in (1, 3, 5)]


def picture(ctx, name, file, glow=0., rough=.5, clamp=True, alpha=False, two_sided=False):
    mat = ctx.material("hall-" + name, color=(0, 0, 0) if glow else (255, 255, 255), roughness=rough, two_sided=two_sided)
    node, links = ctx.image(mat, ART / file, clamp=clamp), mat.node_tree.links
    shader = mat.node_tree.nodes["Principled BSDF"].inputs
    links.new(node.outputs["Color"], shader["Emission Color" if glow else "Base Color"])
    if glow:
        shader["Emission Strength"].default_value = glow
        shader["Specular IOR Level"].default_value = 0 if alpha else .5
    if alpha:
        links.new(node.outputs["Alpha"], shader["Alpha"])
    return mat


GAIN = 5.5                                         # level of the scenic light against the stands


def lamp(kind, at, aim, power, color, size=.1, angle=60, soft=.7, length=None, spread=180):
    """Bake-only light in room metres. AREA lamps are `size` by `length`, the length running along z or, on flat aims, along x."""
    data = bpy.data.lights.new("hall-lamp", kind)
    data.energy, data.color = power * GAIN, linear(rgb(TINT.get(color, color)))
    if kind == "SPOT":
        data.shadow_soft_size, data.spot_size, data.spot_blend = size, math.radians(angle), soft
    else:
        data.shape, data.size, data.size_y, data.spread = "RECTANGLE", size, length or size, math.radians(spread)
    obj = bpy.data.objects.new("hall-lamp", data)
    a, b = (Vector((p[0], -p[2], p[1])) for p in (at, aim))
    obj.matrix_world = Matrix.Translation(a) @ (b - a).to_track_quat("-Z", "Y").to_matrix().to_4x4()
    obj.visible_camera = obj.visible_glossy = False
    bpy.context.scene.collection.objects.link(obj)
    return obj


class Hall:
    def __init__(self, ctx):
        self.ctx, self.plan = ctx, ctx.plan
        self.W, self.L = ctx.width, ctx.length
        s = ctx.plan["stand"]
        self.depth, self.height, self.low, self.pitch = s["depth"], s["height"], s["headerLow"], s["width"]
        self.near = max(e["start"] for e in ctx.plan["stands"])
        self.far = min(e["start"] for e in ctx.plan["stands"]) - s["width"]
        self.fronts = (-self.W + self.depth, -self.depth)                          # plane of the headers, left and right
        self.middle = sum(self.fronts) / 2
        self.grid = ctx.plan["hall"]["ceilingGrid"]
        paint = lambda name, color, rough, metal=0.: ctx.material("hall-" + name, color=rgb(color), roughness=rough, metallic=metal)
        self.black = paint("black", "#0b0c10", .55)
        self.felt = paint("felt", "#1d1e29", .92)
        self.slat = paint("slat", "#2a2b38", .5)
        self.lacquer = paint("lacquer", "#101119", .28)
        self.metal = paint("grid", "#7d7f8b", .42, .35)
        self.alu = paint("truss", "#b4b7bf", .33, .8)
        self.walnut = paint("walnut", "#5b3a24", .42)
        self.led = picture(ctx, "leds", "leds.png", 5.)
        self.solid, self.lights = ctx.batch("HallWalls"), ctx.batch("HallLeds")

    def glow(self, corners, tint, fade=False):
        """Lit face, corners counter-clockwise from the bottom left. `fade` runs the gradient from bottom to top."""
        u = (LEDS.index(tint) + .5) / ATLAS
        self.lights.quad(*corners, self.led, [(u, .02), (u, .02), (u, .98), (u, .98)] if fade else [(u, .5)] * 4)

    def wash(self, corners, tint):
        """Broad soft column of light on a face, corners as in `glow`."""
        u = len(LEDS) + 4 * WASHES.index(tint)
        a, c = (u + .15) / ATLAS, (u + 3.85) / ATLAS
        self.lights.quad(*corners, self.led, [(a, .01), (c, .01), (c, .99), (a, .99)])

    def bar(self, lo, hi, tint):
        """Thin lit strip with five faces is too much for the eye to notice: box without chamfer, one colour."""
        lo, hi = np.minimum(lo, hi), np.maximum(lo, hi)
        x0, y0, z0, x1, y1, z1 = *lo, *hi
        for q in (((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), ((x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)),
                  ((x1, y0, z1), (x1, y0, z0), (x1, y1, z0), (x1, y1, z1)), ((x0, y0, z0), (x0, y0, z1), (x0, y1, z1), (x0, y1, z0)),
                  ((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1))):
            self.glow(q, tint)

    # Shell -----------------------------------------------------------------------------------------------------------

    def floor(self):
        ctx, W, L = self.ctx, self.W, self.L
        mat = picture(ctx, "floor", "floor.png", clamp=False)
        node = ctx.image(mat, ART / "floor-roughness.png", data=True)
        split = mat.node_tree.nodes.new("ShaderNodeSeparateColor")
        mat.node_tree.links.new(node.outputs["Color"], split.inputs[0])
        mat.node_tree.links.new(split.outputs["Green"], mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"])
        front = ctx.d["frame.outer"]
        pts = np.array([(-W, 0, front), (0, 0, front), (0, 0, -L), (-W, 0, -L)])
        b = ctx.batch("HallFloor").quad(*pts, mat, np.column_stack([pts[:, 0], -pts[:, 2]]) / 2.4)
        ctx.place(b.object(), "floor", "hall")

    def slats(self, b, x, z0, z1, side, y0=.1, y1=None):
        """Vertical battens on a wall across x; `side` is where they face."""
        width, gap, deep = .034, .02, .028
        count = int((z0 - z1) / (width + gap))
        step = (z0 - z1) / count
        for i in range(count):
            z = z0 - (i + .5) * step
            top = y1 or self.ctx.ceiling(x, z)
            b.span((x, y0, z - width / 2), (x + side * deep, top, z + width / 2), self.slat, 0,
                   skip="-y+y" + ("-x" if side > 0 else "+x"))

    def walls(self):
        ctx, W, L = self.ctx, self.W, self.L
        b = self.solid
        for x, side in ((-W, 1), (0, -1)):
            for z0, z1, low in ((0, -ctx.v["beamZ"], False), (-ctx.v["beamZ"], -L, True)):
                pts = [(x, 0, z0), (x, 0, z1), (x, ctx.ceiling(x, z1, low), z1), (x, ctx.ceiling(x, z0, low), z0)]
                b.quad(*(pts if side > 0 else [pts[1], pts[0], pts[3], pts[2]]), self.felt)
            for z0, z1 in ((-.05, self.near + .06), (self.far, -L + .02)):
                self.slats(b, x, z0, z1, side)
                b.span((x, 0, z1), (x + side * .012, .1, z0), self.black, 0, skip="-y" + ("-x" if side > 0 else "+x"))
            # Felt panels over the stands, one per stand, with a thin shadow joint.
            for k in range(6):
                z = self.near - k * self.pitch
                top = min(ctx.ceiling(x, z), ctx.ceiling(x, z - self.pitch)) - .02
                b.span((x, self.height + .012, z - self.pitch + .006), (x + side * .03, top, z - .006), self.felt, .004,
                       skip="-x" if side > 0 else "+x")
            # The gable at each end of a row.
            front = x + side * self.depth
            for z, out in ((self.near, .06), (self.far, -.03)):
                b.span((x, 0, z), (front, self.height, z + out), self.lacquer, .004, skip="-y")
        brick = [(-W, 0, -L), (0, 0, -L), (0, ctx.ceiling(0, -L), -L), (-W, ctx.ceiling(-W, -L), -L)]
        b.quad(*brick, "brick", ctx.uv("brick", brick, None))
        # LED wall: plinth with a recessed foot, carcass, thin metal frame.
        (cx, cy, cz), (w, h) = self.plan["hall"]["screen"].values()
        x0, x1, y0, y1, t = cx - w / 2, cx + w / 2, cy - h / 2, cy + h / 2, .022
        b.span((x0 - .16, .07, -L + .02), (x1 + .16, y0 - .06, cz + .16), self.lacquer, .008)
        b.span((x0 - .1, 0, -L + .02), (x1 + .1, .07, cz + .10), self.black, 0, skip="-y+y-z")
        b.span((x0 - t, y0 - t, -L + .02), (x1 + t, y1 + t, cz - .004), self.black, .004, skip="-z")
        for lo, hi in (((x0 - t, y0 - t), (x1 + t, y0)), ((x0 - t, y1), (x1 + t, y1 + t)), ((x0 - t, y0), (x0, y1)), ((x1, y0), (x1 + t, y1))):
            b.span((*lo, cz - .006), (*hi, cz + .012), self.lacquer, .003, skip="-z")
        screen = ctx.batch("HallScreen").decal((cx, cy, cz), (1, 0, 0), (0, 1, 0), picture(ctx, "telao", "telao.png", 2.1, .35), (w, h))
        obj = ctx.place(screen.object(), "prop", emissive=True)
        obj["screen"] = "telao"
        self.bar((x0 - .1, .058, cz + .10), (x1 + .1, .068, cz + .112), "line")
        for k in range(5):
            lamp("SPOT", (x0 + w * (k + .5) / 5, .03, cz + .5), (x0 + w * (k + .5) / 5, .45, cz + .16), 14, ("violet", "blue")[k % 2], .03, 110, 1.)
        # Ember light grazing the bricks from the floor only: deep orange below, dark towards the ceiling.
        for a, c in ((-W, x0), (x1, 0)):
            m = (a + c) / 2
            self.bar((a + .12, .012, -L + .10), (c - .16, .024, -L + .125), "warm")
            for u in (-.22, .22):
                lamp("SPOT", (m + u, .05, -L + .20), (m + u, 1.9, -L), 13, "ember", .02, 84, 1.)
        lamp("AREA", (cx, cy, cz + .03), (cx, cy, 0), 60, "#6a55ff", w, length=h)

    # Ceiling ---------------------------------------------------------------------------------------------------------

    def ceiling(self):
        ctx, W, L, g = self.ctx, self.W, self.L, self.grid
        b, beam = ctx.batch("HallCeiling"), ctx.v["beamZ"]
        for z0, z1, low in ((ctx.d["frame.outer"], -beam, False), (-beam, -L, True)):
            b.quad((-W, ctx.ceiling(-W, z1, low), z1), (0, ctx.ceiling(0, z1, low), z1), (0, ctx.ceiling(0, z0, low), z0),
                   (-W, ctx.ceiling(-W, z0, low), z0), self.black)
        b.quad((-W, ctx.ceiling(-W, -beam, True), -beam), (0, ctx.ceiling(0, -beam, True), -beam), (0, ctx.ceiling(0, -beam, False), -beam),
               (-W, ctx.ceiling(-W, -beam, False), -beam), self.black)
        # Metal grid: deep mains across and along, a shallow lay-in rim in every cell.
        xs, zs = np.linspace(-W, 0, 7), np.linspace(-.12, -L + .05, 14)
        for x in xs:
            b.span((x - .03, g, zs[-1]), (x + .03, g + .075, zs[0]), self.metal, .004, skip="-z+z+y")
        for z in zs:
            b.span((-W, g + .001, z - .03), (0, g + .076, z + .03), self.metal, .004, skip="-x+x+y")
        for x in (xs[1:] + xs[:-1]) / 2:
            b.span((x - .009, g + .03, zs[-1]), (x + .009, g + .06, zs[0]), self.metal, 0, skip="-z+z+y")
        for z in (zs[1:] + zs[:-1]) / 2:
            b.span((-W, g + .031, z - .009), (0, g + .061, z + .009), self.metal, 0, skip="-x+x+y")
        ctx.place(b.object(), "ceiling", "rig")
        # Violet wash from bars on top of the stands; a cooler one down the middle.
        span = self.near - self.far
        for x, side in ((-W + .45, 1), (-.45, -1)):
            for k in range(6):
                z = self.near - (k + .5) * self.pitch
                lamp("AREA", (x, 2.56, z), (x + side * .42, 3.0, z), 26, "violet" if k % 3 else "blue", .06, length=self.pitch * .9, spread=150)
        for k in range(5):
            z = self.near - span * (k + .5) / 5
            lamp("AREA", (self.middle, 2.70, z), (self.middle, 3.0, z), 9, "violet", .8, length=1.8, spread=170)
        for k in range(4):                         # barely violet fill, so the whole room reads
            z = self.near - span * (k + .5) / 4
            lamp("AREA", (self.middle, 2.58, z), (self.middle, 0, z), 10, "#b9b0ff", 2.6, length=2.4)
        for z in (-.75, self.far - .6):
            lamp("AREA", (self.middle, 2.6, z), (self.middle, 3.0, z), 16, "blue", 3.6, length=.5, spread=170)

    def truss(self, b, a, c, side=.15, y=2.66):
        """Square aluminium truss: four chords, a zigzag on both sides and below."""
        a, c = np.array([a[0], y, a[1]], float), np.array([c[0], y, c[1]], float)
        n = np.linalg.norm(c - a)
        t = (c - a) / n
        s, up = np.cross(t, (0, 1, 0)) * side / 2, np.array([0, side, 0])
        for k in (-1, 1):
            for h in (0, 1):
                b.tube(a + s * k + up * h, c + s * k + up * h, .0125, self.alu, 6, caps=False)
        count = round(n / .3) * 2
        for i in range(count):
            p, q = a + t * n * i / count, a + t * n * (i + 1) / count
            for k in (-1, 1):
                b.tube(p + s * k + up * (i % 2), q + s * k + up * ((i + 1) % 2), .005, self.alu, 4, caps=False)
            f = 1 if i % 2 else -1
            b.tube(p + s * f, q - s * f, .005, self.alu, 4, caps=False)

    def head(self, b, x, z, aim, tint):
        """Compact moving head hanging from the grid, 27 cm tall."""
        top = np.array([x, self.grid - .002, z])
        b.box(top - (0, .028, 0), (.17, .05, .13), self.black, .008)
        pivot = top - (0, .165, 0)
        d = np.asarray(aim, float) - pivot
        d /= np.linalg.norm(d)
        pan = np.cross(d, (0, 1, 0))
        pan /= np.linalg.norm(pan)
        turn = np.column_stack([pan, (0, 1, 0), np.cross(pan, (0, 1, 0))])
        b.box(top - (0, .062, 0), (.19, .022, .06), self.black, .005, rotation=turn)
        for k in (-1, 1):
            b.box(top - (0, .118, 0) + pan * k * .086, (.018, .13, .055), self.black, .005, rotation=turn)
        b.lathe(pivot - d * .085, d, [(0, 0), (.045, 0), (.062, .02), (.066, .07), (.066, .125), (.058, .165), (.05, .165), (.05, .155)],
                self.black, 14)
        self.disc(pivot + d * .071, d, .05, tint)
        return pivot + d * .08, d

    def disc(self, at, d, radius, tint, sides=14):
        x = np.cross(d, (0, 1, 0) if abs(d[1]) < .9 else (1, 0, 0))
        x /= np.linalg.norm(x)
        y, a = np.cross(d, x), np.arange(sides) * 2 * math.pi / sides
        pts = at + radius * (np.cos(a)[:, None] * x + np.sin(a)[:, None] * y)
        u = (LEDS.index(tint) + .5) / ATLAS
        self.lights.mesh(pts, [d] * sides, [range(sides)], self.led, [(u, .95 if tint in ("line", "white") else .06)] * sides)

    def par(self, b, x, z, aim, tint="white"):
        """Small theatre projector clamped under the truss side, with yoke and barn ring."""
        pivot = np.array([x, 2.70, z])
        d = np.asarray(aim, float) - pivot
        d /= np.linalg.norm(d)
        b.lathe(pivot - d * .08, d, [(0, 0), (.028, 0), (.043, .03), (.046, .13), (.054, .135), (.054, .16), (.046, .16)], self.black, 12)
        self.disc(pivot + d * .07, d, .045, tint, 12)
        for k in (-1, 1):
            b.box(pivot + (0, .05, k * .053), (.022, .12, .006), self.black, 0)
        b.box(pivot + (0, .108, 0), (.022, .008, .112), self.black, 0)

    def rig(self):
        ctx, b = self.ctx, self.ctx.batch("HallRig")
        rails = (self.fronts[0] + .55, self.fronts[1] - .55)
        z0, z1 = self.near - .12, self.far - .1
        for x in rails:
            self.truss(b, (x, z0), (x, z1))
        for z in (z0 - .1, (z0 + z1) / 2, z1 + .1):
            self.truss(b, (rails[0] + .08, z), (rails[1] - .08, z))
        for x in rails:                            # hangers
            for z in np.linspace(z0 - .4, z1 + .4, 7):
                b.span((x - .02, 2.81, z - .02), (x + .02, self.grid + .01, z + .02), self.black, 0, skip="-y+y")
        # Pools of light down the aisle, one between each pair of stands.
        for k in range(6):
            z = self.near - (k + .5) * self.pitch
            for i, x in enumerate(rails):
                inward = 1 if i == 0 else -1
                self.par(b, x + inward * .14, z, (x + inward * .75, 0, z))
                lamp("SPOT", (x + inward * .14, 2.6, z), (x + inward * .75, 0, z), 230, "white", .05, 74, 1.)
        lens = []
        for k, tint in enumerate(("blue", "violet", "blue")):
            z = self.near - (k * 2 + 1) * self.pitch
            for i, x in enumerate(rails):
                inward = 1 if i == 0 else -1
                start, d = self.head(b, x + inward * .42, z, (x - inward * .32, 0, z - .5), tint)
                if k < 2:                          # never across the line of sight to the LED wall
                    lens.append((start, d, tint))
                lamp("SPOT", start, start + d, 110, tint, .03, 24, .6)
        ctx.place(b.object(), "prop", "rig")["reflect"] = False
        beams = ctx.batch("HallBeams")
        haze = picture(ctx, "beam", "beam.png", 1.3, alpha=True, two_sided=True)
        for at, d, tint in lens:
            x = np.cross(d, (0, 1, 0))
            x /= np.linalg.norm(x)
            y, a, n = np.cross(d, x), np.linspace(0, 2 * math.pi, 21), 21
            ring = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y
            u = .25 if tint == "blue" else .75
            beams.mesh(np.vstack([at + ring * .04, at + d * 2.1 + ring * .13]), np.vstack([ring, ring]),
                       [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], haze, [(u, .99)] * n + [(u, .01)] * n)
        ctx.place(beams.object(), "glass", emissive=True)["reflect"] = False

    # Light columns and lines -----------------------------------------------------------------------------------------

    def columns(self):
        """A slim post carries the headers between two stands: its face is a column of light, blue, violet, a touch of lime."""
        ctx, b, p = self.ctx, self.solid, POST / 2
        for i, x in enumerate(self.fronts):
            out = 1 if i == 0 else -1              # towards the aisle
            for k, tint in enumerate(RHYTHM):
                z = self.near - k * self.pitch
                z += .03 if k == 0 else 0
                top = self.low if 0 < k < 6 else self.height
                # Dark extrusion with a slim LED at the bottom of a groove, not a lit face: it keeps its shape from the side.
                b.sweep([(x, 0, z), (x, top, z)], material=self.lacquer, up=(out, 0, 0), caps=False,
                        profile=[(-p, -.07), (p, -.07), (p, .008), (p - .004, .012), (LED / 2, .012), (LED / 2, .003),
                                 (-LED / 2, .003), (-LED / 2, .012), (.004 - p, .012), (-p, .008)])
                face, h = x + out * .0036, LED / 2 - .0002
                quad = [(face, .05, z + h), (face, .05, z - h), (face, self.height - .04 if k in (0, 6) else self.low - .03, z - h),
                        (face, self.height - .04 if k in (0, 6) else self.low - .03, z + h)]
                self.glow(quad if out > 0 else [quad[1], quad[0], quad[3], quad[2]], tint, fade=True)
                lamp("AREA", (x + out * .03, .55, z), (x + out, .25, z), 9, tint, .05, length=.9)
                lamp("SPOT", (x + out * .10, .04, z), (x + out * .02, 2.4, z), 14, tint, .02, 60)
                if 0 < k < 6:                      # blade behind the post, both sides washed with light
                    back, y0, y1 = x - out * .36, .06, self.low - .01
                    b.span((back, 0, z - .017), (x - out * .06, self.low, z + .017), self.lacquer, .004, skip="-y+y")
                    for q in (-1, 1):
                        a, c = (back, x - out * .07) if (q > 0) == (out > 0) else (x - out * .07, back)
                        f = z + q * .0185
                        self.wash([(a, y0, f), (c, y0, f), (c, y1, f), (a, y1, f)], tint)
                # No coloured lamp points into the stands: it stained gowns and counters. The blades carry the colour.
                # Frieze over the stands.
                lamp("SPOT", (x - out * .9, 2.52, z), (x - out * 1.32, 2.86, z), 40, tint, .02, 120, 1.)
            # Continuous line of light over the headers: it draws the perspective to the LED wall.
            y = self.height + .004
            self.bar((x - out * .05, y, self.far), (x - out * .036, y + .014, self.near), "line")
        # Washes climbing the slatted walls at the entrance and beside the LED wall.
        for x, side in ((-self.W, 1), (0, -1)):
            for z, tint in ((-.35, "blue"), (-1.05, "violet"), (self.far - .35, "blue"), (self.far - .85, "lime" if side > 0 else "violet")):
                by_brick = z < self.far - .6       # turned away from the bricks, which keep their own colour
                lean = .34 if by_brick else 0
                lamp("SPOT", (x + side * .13, .05, z), (x + side * .02, 2.3, z + lean), 130 if by_brick else 300, tint, .02, 44 if by_brick else 66, .9)
                if not by_brick:
                    lamp("SPOT", (x + side * .5, .08, z), (x, 1.5, z), 130, tint, .03, 80, 1.)
                b.lathe((x + side * .13, 0, z), (0, 1, 0), [(.05, 0), (.05, .05), (.044, .055), (.044, .048)], self.black, 14)
                self.disc(np.array([x + side * .13, .05, z]), np.array([0, 1., 0]), .044, tint)
        # Lines of light across the grid, one per pair of stands.
        for k in range(1, 6):
            z = self.near - k * self.pitch
            self.bar((self.fronts[0] + .05, self.grid - .013, z - .008), (self.fronts[1] - .05, self.grid - .003, z + .008), "ice" if k % 2 else "line")

    # Arrival ---------------------------------------------------------------------------------------------------------

    def arrival(self):
        ctx, b, z, deep = self.ctx, self.solid, self.near + .07, .10
        x0, x1 = self.fronts
        y0, y1 = 2.56, 2.80
        b.span((x0 - .02, y0, z - deep), (x1 + .02, y1, z), self.lacquer, .006)
        w = x1 - x0 - .06
        sign = ctx.batch("HallSigns")
        words, cy = picture(ctx, "portico", "portico.png", 2.6), (y0 + y1) / 2 + .004      # upper row: title, lower row: desk plate
        x, h, f = self.middle, w / 32, z + .002
        sign.quad((x - w / 2, cy - h, f), (x + w / 2, cy - h, f), (x + w / 2, cy + h, f), (x - w / 2, cy + h, f), words,
                  [(0, .5), (1, .5), (1, 1), (0, 1)])
        f, ym, zm = -5.231, .88, -.75
        sign.quad((f, ym - .066, zm + .264), (f, ym - .066, zm - .264), (f, ym + .066, zm - .264), (f, ym + .066, zm + .264), words,
                  [(0, 0), (.25, 0), (.25, .5), (0, .5)])
        self.bar((x0, y0 - .008, z - .03), (x1, y0 - .001, z - .018), "ice")
        # Guide on the gable that faces the door.
        gw, gh, front = 1.27, 1.27 * 2048 / 1100, self.near + .062
        sign.decal((-self.depth / 2, .06 + gh / 2, front), (1, 0, 0), (0, 1, 0), picture(ctx, "guia", "guia.png", 1.05), (gw, gh))
        ctx.place(sign.object(), "prop", emissive=True)
        # Brand on the other gable, behind the desk, with a halo.
        lw, lh = ctx.graphic_size("entrance-logo")
        k = 1.02 / lw
        gx = -self.W + self.depth / 2
        b.box((gx, 1.72, front + .012), (1.02, lh * k * .8, .016), self.black, 0)
        b.decal((gx, 1.72, front + .024), (1, 0, 0), (0, 1, 0), ctx.graphic("entrance-logo", two_sided=True), (1.02, lh * k))
        lamp("SPOT", (gx, 2.7, -.7), (gx, 1.6, front), 30, "white", .04, 48, 1.)
        lamp("SPOT", (-self.depth / 2, 2.7, -.35), (-self.depth / 2, 0, -.7), 45, "white", .06, 70, 1.)
        lamp("SPOT", (-5.0, 2.7, -.7), (-4.8, 0, -.75), 40, "white", .06, 70, 1.)
        lamp("SPOT", (-5.9, 2.75, -.75), (-5.45, .95, -.75), 45, "white", .04, 60, 1.)
        # Credential desk, facing the door: walnut battens, floating top, light at the foot.
        cx0, cx1, za, zb = -5.72, -5.24, -1.18, -.32
        b.span((cx0 + .05, 0, za + .05), (cx1 - .06, .09, zb - .05), self.black, 0, skip="-y+y")
        b.span((cx0, .09, za), (cx1 - .02, .98, zb), self.lacquer, .004)
        b.span((cx1 - .02, .80, za), (cx1 + .008, .98, zb), self.lacquer, .004, skip="-x")
        count = 20
        for i in range(count):
            z = zb - (i + .5) * (zb - za) / count
            b.span((cx1 - .02, .10, z - .014), (cx1, .80, z + .014), self.walnut, .003, skip="-x")
        b.span((cx0 - .03, 1.0, za - .02), (cx1 + .04, 1.035, zb + .02), self.lacquer, .008)
        b.span((cx0 + .03, .98, za + .03), (cx1 - .05, 1.0, zb - .03), self.black, 0, skip="-y+y")
        self.bar((cx1 - .048, .985, za + .03), (cx1 - .04, .995, zb - .03), "ice")
        self.bar((cx1 - .058, .07, za + .05), (cx1 - .05, .085, zb - .05), "ice")
        lamp("SPOT", (-3.7, 2.7, -.8), (cx1, .55, -.75), 110, "white", .05, 44, 1.)
        lamp("AREA", (cx1 - .03, .07, (za + zb) / 2), (cx1 + .6, 0, (za + zb) / 2), 5, "blue", .03, length=.8)
        # On the desk: tablet on a stand, tray of badges with lanyards.
        lean = math.radians(28)
        c, n = np.array([-5.44, 1.13, -.55]), np.array([-math.cos(lean), math.sin(lean), 0])
        b.box(c, (.008, .18, .26), self.alu, .003, rotation=(0, 0, -28))
        self.glow([c + n * .0055 + np.array([math.sin(lean) * v, math.cos(lean) * v, u]) for u, v in ((-.12, -.082), (.12, -.082), (.12, .082), (-.12, .082))], "ice")
        b.tube((-5.43, 1.035, -.55), (-5.43, 1.10, -.55), .012, self.alu, 10)
        b.lathe((-5.43, 1.035, -.55), (0, 1, 0), [(.06, 0), (.06, .006), (0, .008)], self.alu, 20)
        b.span((-5.62, 1.035, -1.08), (-5.36, 1.06, -.78), self.walnut, .004, skip="-y")
        white = ctx.material("hall-badge", color=(236, 237, 242), roughness=.45)
        for i in range(8):
            z = -.81 - i * .034
            b.box((-5.49, 1.085, z), (.14, .09, .003), white, 0, rotation=(12, 0, 0))

    def doorway(self):
        """Real entrance and corridor of the room module, moved into the event and its lightmaps."""
        ctx, first = self.ctx, len(self.ctx.objects)
        ctx.finish_of("glass").node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (.006, .007, .010, 1)   # dark room: no veil
        facade.build(ctx)
        corridor.build(ctx)
        # The old roller shades leave: the glazing shows the event to whoever walks down the corridor.
        for name, (batch, where) in ctx.shares.items():
            if batch.faces and name != "Shades":
                ctx.add(batch.object(), *where)
        ctx.shares = {}
        shader = ctx.finish_of("tube-on").node_tree.nodes["Principled BSDF"].inputs
        shader["Emission Color"].default_value, shader["Emission Strength"].default_value = (*linear(rgb("#c9c4ff")), 1), 3.5
        door = -(ctx.v["jamb"] + ctx.v["door"] / 2)
        lamp("SPOT", (door - .5, 2.9, 1.5), (door - .2, .9, .05), 26, "white", .1, 80, 1.)
        lamp("SPOT", (-2.7, 2.9, 1.5), (-2.7, 1.25, 0), 26, "white", .1, 70, 1.)
        lamp("SPOT", (door, 3.0, 1.1), (door, 0, 1.0), 20, "white", .1, 80, 1.)
        old, ctx.objects[first:] = ctx.objects[first:], []
        for obj in old:
            emissive = bool(obj.get("emissive"))
            art = obj["surface"] == "glass" or emissive
            if "lightmap" in obj:
                del obj["lightmap"]
            ctx.place(obj, obj["surface"], None if art else "corridor", emissive)
            if obj["surface"] != "floor":
                obj["reflect"] = False


def build(ctx):
    h = Hall(ctx)
    h.doorway()
    h.floor()
    h.walls()
    h.ceiling()
    h.rig()
    h.columns()
    h.arrival()
    ctx.place(h.solid.object(), "wall", "hall")
    ctx.place(h.lights.object(), "prop", emissive=True)
