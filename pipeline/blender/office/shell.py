"""Architecture of the refurbished student office: floor, walls, ceilings, slats, entrance, lamps and the corridor outside."""
import json
import math

import bpy
import numpy as np
from mathutils import Matrix, Vector

from .base import ROOT, RoomKit as Kit, linear, rgb
from room.parts import Frame, circle, rrect

ART = ROOT / "assets/office/art"
SKIRT, SKIRT_DEPTH = .08, .012
SLAT, GAP, SLAT_DEPTH = .034, .02, .02              # oak battens on a dark backing
PLANK, SEAM = 1.7 / 8, .0598                        # rows of the vinyl picture and where the first joint lies, in repeats


class Shell:
    def __init__(self, ctx):
        self.ctx, self.plan = ctx, ctx.plan
        e = self.env = ctx.plan["envelope"]
        self.E, self.F, self.D, self.W, self.Q = e["entrance"], e["back"], e["step"], e["beamLine"], e["rear"]
        self.wood, self.solid = Kit(ctx, "wood"), Kit(ctx, "solid")
        self.glow = ctx.material("led", color="#000000", emission="#fff8ee", strength=7.)

    # Heights and lines that slope ------------------------------------------------------------------------------------
    def top(self, x):
        c = self.env["ceiling"]
        return c["atBack"] + c["slope"] * (self.F - x)

    def low(self, x):
        c = self.env["lowCeiling"]
        return c["atStep"] + c["slope"] * (self.D - x)

    def tv(self, x):
        w = self.env["tvWall"]
        return w["atEntrance"] + (x - self.E) / (self.F - self.E) * (w["atBack"] - w["atEntrance"])

    def tv_frame(self, x, y):
        """Frame on the wall of the TV, z into the room."""
        slope = (self.tv(self.F) - self.tv(self.E)) / (self.F - self.E)
        return Frame((x, y, self.tv(x)), (-1, 0, -slope), (0, 1, 0))

    @property
    def tv_yaw(self):
        z = self.tv_frame(0, 0).z
        return math.degrees(math.atan2(z[0], z[2]))

    # Pieces ----------------------------------------------------------------------------------------------------------
    def run(self, kit, a, b, side):
        """Skirting from a to b (x, z), `side` is the unit vector into the room."""
        (x0, z0), (x1, z1), (nx, nz) = a, b, side
        p = lambda x, z, y, k: (x + nx * k, y, z + nz * k)
        front = [p(x0, z0, 0, SKIRT_DEPTH), p(x1, z1, 0, SKIRT_DEPTH), p(x1, z1, SKIRT, SKIRT_DEPTH), p(x0, z0, SKIRT, SKIRT_DEPTH)]
        cap = [front[3], front[2], p(x1, z1, SKIRT, 0), p(x0, z0, SKIRT, 0)]
        kit.mesh(front, [(nx, 0, nz)] * 4, [(0, 1, 2, 3)], "skirting")
        kit.mesh(cap, [(0, 1, 0)] * 4, [(0, 1, 2, 3)], "skirting")

    def slats(self, origin, along, across, out, length, width):
        """Battens parallel to `along`, repeated over `across`, standing out of a dark backing. `length` may be a function of the offset."""
        k = self.wood
        o, a, c, n = (np.asarray(v, float) for v in (origin, along, across, out))
        long = length if callable(length) else lambda s: length
        reach = [o, o + c * width, o + c * width + a * long(width), o + a * long(0)]
        k.mesh(reach, [n] * 4, [(0, 1, 2, 3)], "oak-shade")
        count = round(width / (SLAT + GAP))
        pitch = width / count
        for i in range(count):
            s0 = pitch * i + (pitch - SLAT) / 2
            s1 = s0 + SLAT
            p = [o + c * s + a * t + n * d for s, t in ((s0, 0), (s1, 0), (s1, long(s1)), (s0, long(s0))) for d in (0, SLAT_DEPTH)]
            paint = "oak" if abs(a[1]) > .5 else "oak-h"
            shift = (i * .377) % 1                 # neighbours come from different parts of the board
            def face(ids, normal, across0, across1):
                uv = [(u + shift, v) for u, v in ((across0, 0), (across1, 0), (across1, long(s1)), (across0, long(s0)))]
                uv = uv if paint == "oak" else [(v, u) for u, v in uv]
                k.mesh([p[j] for j in ids], [normal] * 4, [(0, 1, 2, 3)], paint, uv)
            face((1, 3, 5, 7), n, 0, SLAT)
            face((0, 1, 7, 6), -c, -SLAT_DEPTH, 0)
            face((3, 2, 4, 5), c, SLAT, SLAT + SLAT_DEPTH)

    @staticmethod
    def picture(kit, center, right, up, material):
        """Card whose picture reads correctly after RoomKit turns the room over."""
        c, r, u = (np.asarray(v, float) for v in (center, right, up))
        kit.quad(c - r / 2 - u / 2, c + r / 2 - u / 2, c + r / 2 + u / 2, c - r / 2 + u / 2, material, [(1, 0), (0, 0), (0, 1), (1, 1)])

    def lamp(self, at, aim, size, power, color="#fff7ec", spread=180):
        """Bake-only rectangle. `size` is (along x of the room or z, across)."""
        data = bpy.data.lights.new("lamp", "AREA")
        data.shape, data.size, data.size_y, data.energy, data.color = "RECTANGLE", size[0], size[1], power, linear(rgb(color))
        data.spread = math.radians(spread)
        a, b = (Vector((p[0], p[2], p[1])) for p in (at, aim))                  # plan to room, then Y up to Z up
        d = (b - a).normalized()
        obj = bpy.data.objects.new("lamp", data)
        # The long side follows room x when the lamp looks down, the horizontal when it looks sideways.
        right = Vector((1, 0, 0)) if abs(d.z) > .5 else Vector((0, 0, 1)).cross(d) * -1
        right = (right - d * right.dot(d)).normalized()
        up = (-d).cross(right)
        obj.matrix_world = Matrix.Translation(a) @ Matrix((right, up, -d)).transposed().to_4x4()
        obj.visible_camera = obj.visible_glossy = False
        bpy.context.scene.collection.objects.link(obj)

    def line(self, kit, x0, x1, z, height, power, width=.045):
        """Recessed light line under a sloping ceiling, with the lamp that bakes it."""
        y0, y1 = height(x0) - .004, height(x1) - .004
        kit.quad((x0, y0, z - width / 2), (x1, y1, z - width / 2), (x1, y1, z + width / 2), (x0, y0, z + width / 2), self.glow)
        steps = max(1, round((x1 - x0) / 2.5))
        for i in range(steps):
            a, b = (x0 + (x1 - x0) * (i + k) / steps for k in (0, 1))
            m, slope = (a + b) / 2, (height(b) - height(a)) / (b - a)
            # The lamp leans with the ceiling: a level one would sink half of its length into the slope.
            self.lamp((m, height(m) - .03, z), (m + slope, height(m) - .03 - 1, z), (b - a, width), power * (b - a))

    # Parts of the room -------------------------------------------------------------------------------------------------
    def floor(self):
        k = Kit(self.ctx, "floor")
        rng = np.random.default_rng(4)
        x0, x1, z = self.E, self.F, self.Q
        far, row = self.env["tvWall"]["atEntrance"] + .02, 0
        while z < far:                             # each row of planks shows another stretch of the picture
            end = min(z + PLANK, far)
            v = SEAM + int(rng.integers(8)) / 8
            u = rng.random()
            uv = [(u + x / 1.7, v + q / 1.7) for x, q in ((0, 0), (0, end - z), (x1 - x0, end - z), (x1 - x0, 0))]
            k.mesh([(x0, 0, z), (x0, 0, end), (x1, 0, end), (x1, 0, z)], [(0, 1, 0)] * 4, [(0, 1, 2, 3)], "vinyl", uv)
            z, row = end, row + 1
        self.ctx.settle(k, "floor", surface="floor")

    def walls(self):
        E, F, D, W, Q, k = self.E, self.F, self.D, self.W, self.Q, self.solid
        H, B, L = self.top, self.low, self.tv
        f = self.tv_frame(0, 0)
        k.mesh([(F, 0, L(F)), (E, 0, L(E)), (E, H(E), L(E)), (F, H(F), L(F))], [f.z] * 4, [(0, 1, 2, 3)], "plaster")
        self.run(k, (E, L(E)), (F, L(F)), (f.z[0], f.z[2]))
        k.quad((D, 0, Q), (F, 0, Q), (F, H(F), Q), (D, H(D), Q), "plaster")
        self.run(k, (D, Q), (F, Q), (0, 1))
        k.quad((F, 0, Q), (F, 0, W), (F, H(F), W), (F, H(F), Q), "plaster")
        # Slatted wall behind the counters.
        self.slats((F, 0, W - .1), (0, 1, 0), (0, 0, 1), (-1, 0, 0), H(F), L(F) - W + .1)      # up to the cabinet
        # Closing wall between waiting room and new space, both faces navy, with a pale post at its end.
        post = self.env["post"]
        k.quad((D, 0, W), (D, 0, Q), (D, H(D), Q), (D, H(D), W), "navy-paint")
        k.quad((D - post, 0, Q), (D - post, 0, W), (D - post, B(D) + .05, W), (D - post, B(D) + .05, Q), "navy-paint")
        self.run(k, (D, W), (D, Q), (1, 0)), self.run(k, (D - post, Q), (D - post, W), (-1, 0))
        half = post / 2
        k.box((D - half, B(D) / 2, W + .06), (post + .004, B(D), post), "plaster", bevel=.004, skip="-y+y")
        k.box((D - half, SKIRT / 2, W + .06), (post + .03, SKIRT, post + .026), "skirting", bevel=.003, skip="-y")
        # Pillar in the open.
        (x0, x1), (z0, z1) = self.env["pillar"]["x"], self.env["pillar"]["z"]
        k.box(((x0 + x1) / 2, H(x0) / 2, (z0 + z1) / 2), (x1 - x0, H(x0), z1 - z0), "plaster", bevel=.008, skip="-y+y")
        k.box(((x0 + x1) / 2, SKIRT / 2, (z0 + z1) / 2), (x1 - x0 + .024, SKIRT, z1 - z0 + .024), "skirting", bevel=.003, skip="-y")

    def ceilings(self):
        E, F, D, W, Q, k = self.E, self.F, self.D, self.W, self.Q, self.solid
        H, B, L = self.top, self.low, self.tv
        C = self.plan["door"]["canopyX"]
        k.quad((C, H(C), W), (F, H(F), W), (F, H(F), L(F)), (C, H(C), L(C)), "ceiling-paint")
        slope = self.env["ceiling"]["slope"]
        a = np.array([1, -slope, 0]) / math.hypot(1, slope)
        n = np.array([-slope, -1, 0]) / math.hypot(1, slope)
        self.slats((D, H(D), Q), a, (0, 0, 1), n, (F - D) * math.hypot(1, slope), W - Q)
        # Waiting room: battens across, following the low slope.
        slope = self.env["lowCeiling"]["slope"]
        c = np.array([1, -slope, 0]) / math.hypot(1, slope)
        n = np.array([-slope, -1, 0]) / math.hypot(1, slope)
        self.slats((E, B(E), W - .1), (0, 0, -1), c, n, W - .1 - Q, (D - E) * math.hypot(1, slope))
        # Sloping beam and the wall above it.
        d = self.env["beamDepth"]
        def beam(x0, x1, low, high, half, paint, up=True, z=W):
            v = [(x, h(x), z + s * half) for x in (x0, x1) for h in (low, high) for s in (-1, 1)]
            faces = [((1, 5, 7, 3), (0, 0, 1)), ((4, 0, 2, 6), (0, 0, -1)), ((0, 4, 5, 1), (0, -1, 0)), ((5, 4, 6, 7), (1, 0, 0)), ((0, 1, 3, 2), (-1, 0, 0))]
            if up:
                faces.append(((3, 7, 6, 2), (0, 1, 0)))
            for ids, normal in faces:
                k.mesh([v[i] for i in ids], [normal] * 4, [(0, 1, 2, 3)], paint)
        lip = lambda x: B(x) - SLAT_DEPTH - .012   # the battens die against a straight edge on both sides
        beam(E, D + .002, lip, lambda x: B(x) + d, .1, "navy-paint")
        beam(E, D - self.env["post"], lip, B, .014, "navy-paint", False, Q + .034)
        k.quad((E, B(E) + d, W), (D, B(D) + d, W), (D, H(D), W), (E, H(E), W), "navy-paint")
        beam(D, F, lambda x: H(x) - .22, H, .1, "ceiling-paint", False)

    def entrance(self):
        E, W, Q, k = self.E, self.W, self.Q, self.solid
        d, H, B, L = self.plan["door"], self.top, self.low, self.tv
        z0, z1 = d["z"]
        for a, b in ((z0 - .41, z0), (z1, z1 + .34)):
            k.box((E + .025, d["header"] / 2, (a + b) / 2), (.35, d["header"], b - a), "plaster", bevel=.006, skip="-y")
            k.box((E + .025, SKIRT / 2, (a + b) / 2), (.374, SKIRT, b - a + .02), "skirting", bevel=.003, skip="-y")
        k.box((E - .04, (d["top"] + d["header"]) / 2, (z0 + z1) / 2), (.14, d["header"] - d["top"], z1 - z0), "white-matt", bevel=.004)
        b0, b1 = d["brickZ"]
        k.quad((E + .02, 0, b1), (E + .02, 0, b0), (E + .02, d["header"], b0), (E + .02, d["header"], b1), "brickwork")
        # Dark ribbed canopy over the door.
        c, (y0, y1) = d["canopyX"], d["canopy"]
        far = L(E)
        k.quad((E, y0, W + .1), (c, y0, W + .1), (c, y0, L(c)), (E, y0, far), "graphite")
        k.quad((c, y0, L(c)), (c, y0, W + .1), (c, y1, W + .1), (c, y1, L(c)), "graphite")
        z = W + .16
        while z < L(c) - .05:
            k.box((c + .006, (y0 + y1) / 2, z), (.024, y1 - y0 - .07, .014), "graphite", bevel=0, skip="-x")
            z += .1
        for y in (y0 + .016, y1 - .016):
            k.box((c + .012, y, (W + .1 + L(c)) / 2), (.036, .034, L(c) - W - .1), "charcoal", bevel=.004, skip="-x")
        # Glass blocks up to the ceiling, daylight behind them.
        blocks = self.ctx.material("blocks", picture=ART / "blocks.jpg", strength=1.9)
        b = Kit(self.ctx, "blocks")
        a, z = H(c) - y1, L(c) - W
        b.quad((c, y1, L(c)), (c, y1, W), (c, H(c), W), (c, H(c), L(c)), blocks, [(0, 0), (1, 0), (1, 1), (0, 1)])
        self.emit(b)
        self.lamp((c + .06, (y1 + H(c)) / 2, (W + L(c)) / 2), (c + 3, 2.2, (W + L(c)) / 2), (z, a), 70, "#fff0da")
        self.glazing()

    def glazing(self):
        E, W, Q, k = self.E, self.W, self.Q, self.solid
        d, B = self.plan["door"], self.low
        z0, z1 = d["z"]
        glass, film = self.ctx.material("glass", color="#dfeae8", rough=.04, alpha=.1, two_sided=True), Kit(self.ctx, "film")
        panes = Kit(self.ctx, "panes")
        def bar(a, b, w=.03, paint="black"):
            a, b = np.array(a, float), np.array(b, float)
            k.box((a + b) / 2, np.maximum(abs(b - a), w), paint, bevel=.003)
        def pane(p, q, h0, h1):
            """Sheet between two plan points with its blue safety stripes, seen from both sides."""
            (x0, y0), (x1, y1) = p, q
            n = np.array([-(y1 - y0), 0, x1 - x0]) / math.hypot(x1 - x0, y1 - y0)
            panes.mesh([(x0, .01, y0), (x1, .01, y1), (x1, h1, y1), (x0, h0, y0)], [n] * 4, [(0, 1, 2, 3)], glass)
            for low, high in ((1., 1.075), (1.1, 1.12)):
                film.mesh([(x0, low, y0), (x1, low, y1), (x1, high, y1), (x0, high, y0)], [n] * 4, [(0, 1, 2, 3)],
                          self.ctx.material("stripe", color="#1f39c9", rough=.4, two_sided=True))
        middle = (z0 + z1) / 2
        pane((E, z0), (E, middle), d["top"], d["top"]), pane((E, middle), (E, z1), d["top"], d["top"])
        for z in (z0 + .015, middle, z1 - .015):
            bar((E, 0, z), (E, d["top"], z))
        bar((E, .02, z0), (E, .02, z1)), bar((E, d["top"] - .015, z0), (E, d["top"] - .015, z1))
        for side in (-1, 1):                       # pull handles on the inside
            z = middle + side * .07
            k.tube((E + .06, .8, z), (E + .06, 1.3, z), .011, "steel", sides=10)
            for y in (.86, 1.24):
                k.tube((E + .01, y, z), (E + .06, y, z), .008, "steel", sides=8, caps=False)
        a, b = z0 - .41, Q
        pane((E, a), (E, (a + b) / 2), B(E), B(E)), pane((E, (a + b) / 2), (E, b), B(E), B(E))
        bar((E, 0, b), (E, B(E), b)), bar((E, .02, a), (E, .02, b)), bar((E, B(E) - .02, a), (E, B(E) - .02, b))
        bar((E, 0, (a + b) / 2), (E, B(E), (a + b) / 2), .012, "steel")
        stop = -1.5
        half = (E + stop) / 2
        pane((E, Q), (half, Q), B(E), B(half)), pane((half, Q), (stop, Q), B(half), B(stop))
        bar((E, .02, Q), (stop, .02, Q)), bar((half, 0, Q), (half, B(half), Q), .012, "steel")
        k.box((-1.35, B(-1.5) / 2 + .02, Q), (.3, B(-1.5) + .04, .24), "plaster", bevel=.006, skip="-y")
        k.quad((-1.2, 0, Q + .02), (self.D, 0, Q + .02), (self.D, B(self.D), Q + .02), (-1.2, B(-1.2), Q + .02), "navy-paint")
        self.run(k, (-1.2, Q + .02), (self.D, Q + .02), (0, 1))
        self.ctx.settle(film, "solid", surface="prop")
        obj = panes.object()
        bpy.context.scene.collection.objects.link(obj)
        obj["surface"] = "glass"
        self.ctx.objects.append(obj)

    def emit(self, kit):
        """Faces that shine: no light map."""
        obj = kit.object()
        bpy.context.scene.collection.objects.link(obj)
        obj["surface"], obj["emissive"] = "prop", True
        obj.visible_diffuse = False                # the lamps next to them carry the light
        self.ctx.objects.append(obj)
        return obj

    def lights(self):
        k = Kit(self.ctx, "lines")
        self.line(k, -2.6, 4.88, .35 - .1, self.top, 24)
        self.line(k, -2.6, 4.90, 1.75, self.top, 24)
        self.line(k, self.D + .1, 4.88, -2.3, lambda x: self.top(x) - SLAT_DEPTH, 21)
        self.line(k, self.E + .35, self.D - .35, -2.25, lambda x: self.low(x) - SLAT_DEPTH, 13)
        x0, x1 = self.plan["coffee"]["x"]
        shelf = self.plan["coffee"]["shelf"]
        z = self.Q + .2
        k.quad((x0 + .03, shelf - .003, z - .008), (x1 - .03, shelf - .003, z - .008), (x1 - .03, shelf - .003, z + .008), (x0 + .03, shelf - .003, z + .008), self.glow)
        self.lamp(((x0 + x1) / 2, shelf - .02, z), ((x0 + x1) / 2, 0, z), (x1 - x0 - .06, .02), 7, "#ffe2b8")
        self.emit(k)

    def joinery(self):
        """Counters, sideboard, coffee corner and the cabinet of the old diplomas."""
        k, plan = Kit(self.ctx, "joinery"), self.plan
        top, high, thick = plan["desk"]["top"], plan["desk"]["screenTop"], plan["desk"]["thick"]
        for row in plan["desks"]:
            (z0, z1), pitch = row["z"], row["pitch"]
            depth, zc = z1 - z0, (z0 + z1) / 2
            for i in range(row["count"] + 1):
                x = row["x"] + i * pitch
                k.box((x, top / 2, zc), (.036, top, depth), "oak", bevel=.002, skip="-y")
                k.prism(rrect(depth + .1, high - top, (.07, .07, .012, .012), 5),
                        Frame((x + .02, (top + high) / 2, zc - .02), (0, 0, 1), (0, 1, 0)), .04, "fabric-navy", r=.012, back=.012, steps=2)
            for i in range(row["count"]):
                x = row["x"] + (i + .5) * pitch
                k.box((x, top - thick / 2, zc), (pitch - .038, thick, depth), "white", bevel=.003)
                k.box((x, (top - thick + .12) / 2 + .03, zc + .06), (pitch - .038, top - thick - .18, .018), "oak-h", bevel=0)
        # Sideboard against the wall of the TV.
        s = plan["sideboard"]
        x0, x1 = s["x"]
        f = self.tv_frame((x0 + x1) / 2, 0)
        k.block(Frame(f(0, s["top"] / 2 + .03, .004), f.x, f.y), (x1 - x0, s["top"] - .06, s["depth"] - .022), "oak-h", r=.002)
        k.block(Frame(f(0, .03, .004), f.x, f.y), (x1 - x0 - .04, .06, s["depth"] - .06), "charcoal", r=0)
        doors = 3
        w = (x1 - x0) / doors
        for i in range(doors):
            u = -(x1 - x0) / 2 + (i + .5) * w
            k.block(Frame(f(u, (s["top"] + .03) / 2, s["depth"] - .018), f.x, f.y), (w - .004, s["top"] - .09, .018), "oak-h", r=.0015)
        # Coffee corner.
        c = plan["coffee"]
        x0, x1 = c["x"]
        zf, w = self.Q + c["depth"], (x1 - x0) / 4
        xc = (x0 + x1) / 2
        k.box((xc, .04, self.Q + c["depth"] / 2 - .03), (x1 - x0 - .01, .08, c["depth"] - .06), "charcoal", bevel=0, skip="-y-z")
        k.box((xc, (.08 + c["top"] - .04) / 2, self.Q + c["depth"] / 2 - .01), (x1 - x0, c["top"] - .12, c["depth"] - .02), "navy", bevel=.002, skip="-z")
        for i in range(4):
            k.box((x0 + (i + .5) * w, (.08 + c["top"] - .04) / 2, zf - .009), (w - .004, c["top"] - .126, .018), "navy", bevel=.0015, skip="-z")
        k.box((xc, c["top"] - .02, self.Q + c["depth"] / 2 + .005), (x1 - x0 + .02, .04, c["depth"] + .01), "oak-h", bevel=.004, skip="-z")
        k.box((xc, (c["top"] + c["backTop"]) / 2, self.Q + .012), (x1 - x0, c["backTop"] - c["top"], .024), "navy", bevel=.002, skip="-z")
        k.quad((x0 + .02, c["top"], self.Q + .026), (x1 - .02, c["top"], self.Q + .026), (x1 - .02, c["shelf"] - .02, self.Q + .026),
               (x0 + .02, c["shelf"] - .02, self.Q + .026), "tile")
        k.box((xc, c["shelf"] + .015, self.Q + .024 + .12), (x1 - x0, .03, .24), "oak-h", bevel=.003)
        hole = Frame((x1 - .2, c["top"] + .0005, self.Q + .36), (1, 0, 0), (0, 0, -1))
        k.prism(circle(.095, 28), hole, .004, "steel", r=.0015), k.prism(circle(.078, 28), hole.at(0, 0, .0042), .0004, "black")
        # Cabinet of the diplomas, floor to ceiling.
        c = plan["cabinet"]
        F, front, z1 = self.F, self.F - c["depth"], self.W - .1
        width, tall = z1 - self.Q, self.top(front) - .02
        k.box(((front + F) / 2 + .015, c["plinth"] / 2, (self.Q + z1) / 2), (c["depth"] - .03, c["plinth"], width), "charcoal", bevel=0, skip="-y+x-z")
        k.box(((front + F) / 2 + .01, (c["plinth"] + tall) / 2, (self.Q + z1) / 2), (c["depth"] - .02, tall - c["plinth"], width), "oak", bevel=.002, skip="+x-z")
        w = width / c["doors"]
        for i in range(c["doors"]):
            z = self.Q + (i + .5) * w
            k.box((front + .009, (c["plinth"] + tall) / 2, z), (.018, tall - c["plinth"] - .006, w - .005), "oak", bevel=.0015, skip="+x")
            side = 1 if i % 2 == 0 else -1
            zh = z + side * (w / 2 - .045)
            k.box((front - .016, 1.08, zh), (.014, .22, .014), "black", bevel=.003)
            for y in (1.0, 1.16):
                k.box((front - .004, y, zh), (.012, .012, .012), "black", bevel=0)
            if side > 0:
                k.tube((front, .92, zh), (front - .006, .92, zh), .012, "steel", sides=14)
        self.ctx.settle(k, "joinery")

    def signs(self):
        art, s = json.loads((ART / "sign.json").read_text()), self.plan["logo"]
        k = Kit(self.ctx, "sign")
        frame = Frame((self.F - SLAT_DEPTH, s["y"], s["z"]), (0, 0, 1), (0, 1, 0))      # reads from the entrance
        w = s["width"]
        pts = ((np.array(art["outline"]) - (.5, art["aspect"] / 2)) * w * (-1, 1))[::-1]    # mirrored, see RoomKit
        side = self.ctx.material("sign-side", color=art["blue"], rough=.35)
        k.prism(pts, frame, .03, side, caps="")
        face = self.ctx.material("sign", picture=ART / "sign.png", rough=.35)
        from mathutils.geometry import tessellate_polygon
        tris = tessellate_polygon([[(x, y, 0) for x, y in pts]])
        flat = np.column_stack([pts, np.full(len(pts), .03)]) @ frame.basis.T + frame.o
        area = lambda t: np.cross(pts[t[1]] - pts[t[0]], pts[t[2]] - pts[t[0]])
        tris = [t if area(t) > 0 else t[::-1] for t in tris if abs(area(t)) > 1e-10]
        k.mesh(flat, [frame.z] * len(flat), tris, face, pts / w / (-1, art["aspect"]) + .5)
        x, z = self.plan["wheelchair"]
        mark = self.ctx.material("access", picture=ART / "wheelchair.png", cut=True, rough=.5)
        self.picture(k, (x, .0015, z), (.42, 0, 0), (0, 0, -.42), mark)
        self.ctx.settle(k, "joinery")
        t = self.plan["tvs"]
        width, height = t["size"]
        screen = Kit(self.ctx, "screen")
        for x in t["x"]:
            f = self.tv_frame(x, t["bottom"] + height / 2)
            self.picture(screen, f(0, .004, .0612), f.x * (width - .02), f.y * (height - .026), self.ctx.material("screen", picture=ART / "screen.png", strength=1.1))
        self.emit(screen)

    def corridor(self):
        """What the glass shows: dark polished floor with tactile paving, white rail, glazed rooms across and daylight at the end."""
        k, E, Q = Kit(self.ctx, "corridor"), self.E, self.Q
        m = self.ctx.material
        floor, roof = m("street-floor", color="#5d6063", rough=.35), m("street-roof", color="#b9b2a4", rough=.8)
        olive, frame, dim = m("street-pier", color="#77765f", rough=.8), "white-matt", m("street-room", picture=ART / "rooms.jpg", rough=.8)
        west, north, height = -9.6, -10.2, 3.0
        deep = 1.7                                 # rooms behind the glazing
        k.quad((west - deep, -.004, north - deep), (west - deep, -.004, 4.6), (E - .02, -.004, 4.6), (E - .02, -.004, north - deep), floor)
        k.quad((E - .02, -.004, north), (E - .02, -.004, Q - .02), (5.6, -.004, Q - .02), (5.6, -.004, north), floor)
        k.quad((west - deep, height, 4.6), (west - deep, height, north - deep), (E - .1, height, north - deep), (E - .1, height, 4.6), roof)
        k.quad((E - .1, height, Q - .1), (E - .1, height, north), (5.6, height, north), (5.6, height, Q - .1), roof)
        for i in range(24):                        # metal strips of the roof
            z = 4.4 - i * .6
            k.box((west / 2 + E / 2, height - .012, z), (E - west - .2, .024, .02), "grey", bevel=0, skip="+y")
        # Glazed rooms across the corridor and at the far side.
        def front(a, b, normal, bays):
            a, b, n = (np.array(v, float) for v in (a, b, normal))
            step = (b - a) / bays
            up = np.array([0, 1, 0])
            back, reach = -n * (deep - .1), step / np.linalg.norm(step) * deep
            k.quad(*(p + back for p in ((a - reach, b + reach, b + reach + up * height, a - reach + up * height) if np.cross(b - a, up) @ n > 0
                                         else (b + reach, a - reach, a - reach + up * height, b + reach + up * height))), dim, [(0, 0), (bays / 9, 0), (bays / 9, 1), (0, 1)])
            for i in range(bays + 1):
                p = a + step * i
                k.box(p + up * height / 2, np.abs(step) / np.linalg.norm(step) * .07 + np.abs(n) * .06 + up * height, frame, bevel=0, skip="-y+y")
            for y, t in ((.05, .1), (2.2, .07), (height - .06, .12)):
                k.box((a + b) / 2 + up * y, np.abs(b - a) + np.abs(n) * .05 + up * t, frame, bevel=0)
            for y, t in ((1.03, .07), (1.12, .02)):
                k.box((a + b) / 2 + up * y, np.abs(b - a) + np.abs(n) * .012 + up * t, "blue-strip", bevel=0)
        front((west, 0, 4.6), (west, 0, north), (1, 0, 0), 9)
        front((west, 0, north), (-2.2, 0, north), (0, 0, 1), 5)
        for x, z in ((west + .3, 2.0), (west + .3, -2.4), (west + .3, -6.8), (-4.6, north + .3), (E - .3, -6.6)):
            k.box((x, height / 2, z), (.3, height, .3), olive, bevel=.01, skip="-y+y")
        k.quad((5.6, 0, Q - .12), (-1.2, 0, Q - .12), (-1.2, height, Q - .12), (5.6, height, Q - .12), "plaster")
        k.quad((west - deep, 0, 4.58), (E - .02, 0, 4.58), (E - .02, height, 4.58), (west - deep, height, 4.58), "plaster")
        # Daylight and garden at the end of the side corridor.
        sky, garden = Kit(self.ctx, "sky"), m("garden", picture=ART / "garden.jpg", strength=1.7)
        card = [(0, 0), (1, 0), (1, 1), (0, 1)]
        sky.quad((5.6, 0, north), (5.6, 0, Q), (5.6, height, Q), (5.6, height, north), garden, card)
        sky.quad((-2.2, .9, north), (5.6, .9, north), (5.6, height, north), (-2.2, height, north), garden, card)
        k.quad((-2.2, 0, north), (5.6, 0, north), (5.6, .9, north), (-2.2, .9, north), "brickwork")
        # Tactile paving: a blue line with yellow squares at the turns.
        paint = lambda x, z, w, d, c: k.quad((x - w / 2, 0, z - d / 2), (x - w / 2, 0, z + d / 2), (x + w / 2, 0, z + d / 2), (x + w / 2, 0, z - d / 2), c)
        paint(-6.3, -2.6, .25, 13.6, "blue-strip"), paint(-5.2, .35, 1.95, .25, "blue-strip"), paint(-1.6, -5.9, 9.1, .25, "blue-strip")
        for x, z, w, d in ((-6.3, .35, .75, .75), (E - .55, .35, .5, .75), (-6.3, -5.9, .75, .75), (-2.2, -5.9, .75, .75)):
            k.box((x, .002, z), (w, .008, d), "yellow", bevel=0, skip="-y")
        # White rail beside the door.
        def rail(points):
            for y in (.92, .7, .48, .26):
                k.sweep([(x, y, z) for x, z in points], .021 if y > .9 else .014, "white", sides=8)
            for x, z in points:
                k.tube((x, 0, z), (x, .92, z), .021, "white", sides=8)
        rail([(E - .35, -1.15), (E - 1.1, -1.15), (E - 1.85, -1.15)]), rail([(E - .35, 1.75), (E - 1.1, 1.75), (E - 1.85, 1.75)])
        self.ctx.settle(k, "corridor")
        tubes = Kit(self.ctx, "tubes")
        for x, z in ((-5.4, 2.6), (-7.8, 1.0), (-5.4, -1.4), (-7.8, -3.6), (-5.4, -5.6), (-7.6, -8.2), (-2.4, -4.6), (-1.6, -7.6), (2.0, -5.6)):
            tubes.box((x, height - .06, z), (1.2, .05, .09), self.ctx.material("tube", color="#000000", emission="#f1f5ff", strength=6.), bevel=0)
            self.lamp((x, height - .1, z), (x, 0, z), (1.2, .1), 110, "#f1f5ff")
        self.emit(tubes), self.emit(sky)
        self.lamp((5.5, 1.6, -6.6), (-3, 1.2, -6.6), (6, 2.6), 260, "#f2f6ea")
        self.lamp((1.7, 1.9, north + .1), (1.7, .8, 0), (7.4, 2), 200, "#eef4f6")

    def build(self):
        for part in (self.floor, self.walls, self.ceilings, self.entrance, self.lights, self.joinery, self.signs, self.corridor):
            part()
        self.ctx.settle(self.wood, "wood", surface="wall")
        self.ctx.settle(self.solid, "solid", surface="wall")
