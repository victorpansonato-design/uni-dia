"""Twin-tube luminaires, plus the sky and sun Cycles uses."""
import json
import math
from pathlib import Path
from types import SimpleNamespace

import bpy
import numpy as np

# Radiance in units of 100 cd/m2, so a white wall under classroom light sits near 1.
# Values live in finishes.json, "light"; the bake must use the same ones.
LIGHT = json.loads((Path(__file__).parent / "finishes.json").read_text(encoding="utf-8"))["light"]
SKIRT = .30                                        # share of the height the opaque sides cover, set by the light on the slab
LIT_ROWS = 5                                       # C1 to C5, inventory "lit-fixtures"


def luminaires(ctx):
    """Centres along each tray and the common body length, solved in rows.py."""
    centers = [[] for _ in range(9)]
    for key, x in ctx.base.items():
        if key.startswith("lamp:"):
            centers[int(key[6]) - 1].append(x * ctx.marks.stretch[0])
    return SimpleNamespace(centers=centers, length=ctx.base["lampLength"], lit=ctx.m["tube"])


def oval(w, h, count=18):
    """Closed section hanging from y = 0: flat-topped above, round below. Counter-clockwise."""
    out = []
    for t in np.arange(count) * 2 * math.pi / count + math.pi / count:
        c, s = math.cos(t), math.sin(t)
        y = s * h * .56 if s < 0 else abs(s) ** .55 * h * .44
        out.append((math.copysign(abs(c) ** .85, c) * w / 2, y - h * .44))
    return out


def build(ctx):
    from .ceiling import fittings, tray_lines
    d, lamps = ctx.d, luminaires(ctx)
    w, h, r = d["luminaire.width"], d["luminaire.height"], d["luminaire.tubeRadius"]
    white, silver, hollow, lens, off, on = (ctx.finish_of(k) for k in (
        "tray", "fixture-silver", "tray-inside", "glass", "tube-off", "tube-on"))
    outer, inner = oval(w, h), [(x * .93, y * .93 - h * .03) for x, y in oval(w, h)]
    k = len(outer)
    body, clear = fittings(ctx), ctx.shared("Glass", "facade", "glass")
    live = ctx.shared("Tubes", "ceiling", "prop", emissive=True)
    cap = (lamps.length - lamps.lit) / 2
    for i, (a, _) in enumerate(tray_lines(ctx)):
        shell, tubes = (silver, live) if i < LIT_ROWS else (white, body)
        for x in lamps.centers[i]:
            y, z = a[1] + ctx.v["tilt"] * -x / ctx.v["W"], a[2]
            at = lambda dx, p: np.array([x + dx, y + p[1], z - p[0]])
            for side in (-1, 1):
                x0, x1 = side * lamps.lit / 2, side * lamps.length / 2
                # Travel towards +x so profile x points to -z on both ends.
                lo, hi = sorted((x0, x1))
                body.sweep([(x + lo, y, z), (x + hi, y, z)], profile=outer, material=shell, smooth=True, caps=False,
                           up=(0, 1, 0))
                for dx, n in ((lo, -1), (hi, 1)):
                    verts = [at(dx, p) for p in outer] + [at(dx, p) for p in inner]
                    ring = [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)]
                    body.mesh(verts, [(n, 0, 0)] * (2 * k), [f if n < 0 else f[::-1] for f in ring], shell)
                    # The bore is painted like the body; only its bottom is dark (p24, p26).
                    depth = dx - n * cap * .6
                    verts = [at(dx, p) for p in inner] + [at(depth, p) for p in inner]
                    facing = [(0, -math.sin(q), math.cos(q)) for q in np.arange(k) * 2 * math.pi / k]
                    wall = [(q, (q + 1) % k, k + (q + 1) % k, k + q) for q in range(k)]
                    body.mesh(verts, facing * 2, [f if n < 0 else f[::-1] for f in wall], shell)
                    body.mesh([at(depth, p) for p in inner], [(n, 0, 0)] * k, [range(k) if n < 0 else range(k)[::-1]], hollow)
            half = lamps.lit / 2 + r
            # Opaque roof whose sides come down to SKIRT: it keeps the slab over the tray in shade (p07, p30) and lets out
            # only the low light that fades beside the tube (p23).
            roof = sorted((p for p in outer if p[1] > -h * SKIRT), key=lambda p: p[0])
            edge = [(q * w / 2, -h * SKIRT) for q in (-1, 1)]
            roof = [edge[0], *roof, edge[1]]
            for line, paint, way in ((roof, shell, 1), ([(q[0] * .97, q[1] - h * .03) for q in roof], white, -1)):
                m = len(line)
                normals = [np.array([0, p[1] + h * .44, -p[0]]) * way for p in line]
                normals = [q / np.linalg.norm(q) for q in normals]
                body.mesh([at(-half, p) for p in line] + [at(half, p) for p in line], normals * 2,
                          [(q, m + q, m + q + 1, q + 1) for q in range(m - 1)], paint)
            for q in (-1, 1):
                c = z + q * d["luminaire.tubeGap"] / 2
                tubes.tube((x - half - r, y - h * .46, c), (x + half + r, y - h * .46, c), r, on if i < LIT_ROWS else off,
                           12, caps=False)
            arc = [p for p in outer if p[1] < -h * SKIRT] + edge
            arc = sorted(arc)
            normals = [np.array([0, p[1] + h * .44, -p[0]]) for p in arc]
            normals = [q / np.linalg.norm(q) for q in normals]
            n = len(arc)
            clear.mesh([at(-half, p) for p in arc] + [at(half, p) for p in arc], normals * 2,
                       [(q, n + q, n + q + 1, q + 1) for q in range(n - 1)], lens)
    daylight(ctx)


def daylight(ctx):
    scene = bpy.context.scene
    scene.view_settings.view_transform = LIGHT["viewTransform"]
    scene.view_settings.exposure = LIGHT["exposure"]
    world = scene.world
    node = world.node_tree.nodes["Background"]
    node.inputs["Color"].default_value = (.80, .90, 1., 1)
    node.inputs["Strength"].default_value = LIGHT["world"]
    # Day enters each bay from a lamp outside the glass, unseen by camera and reflections: the picture of the street
    # stays at the brightness the eye sees, and the light of each bay is set on its own.
    W, y, gap = ctx.v["W"], ctx.v["Y"], ctx.d["window.glassOffset"] + ctx.d["window.dayGap"]
    edges = (0, ctx.v["I"], ctx.v["J"], ctx.v["L"])
    for i, radiance in enumerate(LIGHT["day"]):
        near, far = edges[i], edges[i + 1]
        lamp = bpy.data.lights.new(f"Day-J{i + 1}", "AREA")
        lamp.shape, lamp.size, lamp.size_y = "RECTANGLE", y, far - near
        lamp.energy, lamp.color = radiance * math.pi * y * (far - near), LIGHT["dayColor"]
        obj = bpy.data.objects.new(lamp.name, lamp)
        obj.location, obj.rotation_euler = ctx.p(-W - gap, y / 2, -(near + far) / 2), (0, math.radians(-90), 0)
        obj.visible_camera = obj.visible_glossy = False
        ctx.collections["exterior"].objects.link(obj)
    # The sun only draws the shadow of the frames on the cloth of the first two bays (p28, p24, p05).
    sun = bpy.data.lights.new("Sun", "SUN")
    sun.energy, sun.angle, sun.color = LIGHT["sun"], math.radians(LIGHT["sunAngle"]), LIGHT["sunColor"]
    obj = bpy.data.objects.new("Sun", sun)
    obj.rotation_euler = (math.radians(20), math.radians(-62), 0)
    ctx.collections["exterior"].objects.link(obj)

    def link():
        for role, names in (("receiver", ("Shades",)), ("blocker", ("Joinery", "Trim", "GlassArt", "Shades"))):
            group = bpy.data.collections.new("Sun " + role)
            for name in names:
                if name in bpy.data.objects:
                    group.objects.link(bpy.data.objects[name])
            setattr(obj.light_linking, role + "_collection", group)
    ctx.after.append(link)
