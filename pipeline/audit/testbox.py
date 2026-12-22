"""Test box for the audit tool: the measured shell, board, door and brick pillar. Not the room model.

blender -b --factory-startup --python testbox.py -- OUT.blend
All dimensions come from data/measurements.json; colours and lights are placeholders.
"""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parents[2]
survey = json.loads((ROOT / "data/measurements.json").read_text(encoding="utf-8"))
v = survey["values"]
m = {k: (x["value"] if isinstance(x, dict) else x) for k, x in survey["measurements"].items()}
W, L = v["W"], v["L"]

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene


def material(name, colour, roughness=0.9):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*colour, 1)
    shader.inputs["Roughness"].default_value = roughness
    return mat


white = material("white", (0.72, 0.71, 0.69))
brick = material("brick", (0.35, 0.09, 0.03))
floor = material("floor", (0.035, 0.035, 0.04), 0.3)
olive = material("olive", (0.09, 0.09, 0.04))
board = material("board", (0.35, 0.45, 0.43), 0.15)
blind = material("blind", (0.55, 0.53, 0.48))
glass = material("glass", (0.3, 0.33, 0.35), 0.1)
door = material("door", (0.18, 0.2, 0.22), 0.3)


def add(name, mesh, mat, surface, collection, lightmap):
    obj = bpy.data.objects.new(name, mesh)
    mesh.materials.append(mat)
    target = bpy.data.collections.get(collection)
    if target is None:
        target = bpy.data.collections.new(collection)
        scene.collection.children.link(target)
    target.objects.link(obj)
    obj["surface"], obj["lightmap"] = surface, lightmap
    return obj


def face(name, corners, mat, surface="wall", collection="shell", lightmap="shell"):
    """corners in project metres (Y up)."""
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -z, y) for x, y, z in corners], [], [tuple(range(len(corners)))])
    return add(name, mesh, mat, surface, collection, lightmap)


def box(name, low, high, mat, surface="wall", collection="shell", lightmap="shell"):
    (a, b, c), (d, e, f) = low, high
    p = [(x, y, z) for x in (a, d) for y in (b, e) for z in (c, f)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([(x, -z, y) for x, y, z in p], [],
                     [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])
    return add(name, mesh, mat, surface, collection, lightmap)


beam = -v["beamZ"]
front = [m["height.entranceDoor"], m["height.entranceWindows"]]  # ceiling at x=0 and x=-W
high = [m["height.beamHigh"], m["height.beamWHigh"]]
low = [m["height.stepLowWhite"], m["height.stepLowWindows"]]
back = [m["height.brickWhite"], m["height.brickWindows"]]

face("floor", [(0, 0, 0), (-W, 0, 0), (-W, 0, -L), (0, 0, -L)], floor, "floor")
face("wall_white", [(0, 0, 0), (0, 0, -L), (0, back[0], -L), (0, low[0], beam), (0, high[0], beam), (0, front[0], 0)],
     white)
face("wall_windows", [(-W, 0, 0), (-W, front[1], 0), (-W, high[1], beam), (-W, low[1], beam), (-W, back[1], -L),
                      (-W, 0, -L)], blind, "blind", "windows")
face("wall_brick", [(0, 0, -L), (-W, 0, -L), (-W, back[1], -L), (0, back[0], -L)], brick)
face("ceiling_front", [(0, front[0], 0), (0, high[0], beam), (-W, high[1], beam), (-W, front[1], 0)],
     white, "ceiling", "ceiling", "ceiling")
face("ceiling_riser", [(0, high[0], beam), (0, low[0], beam), (-W, low[1], beam), (-W, high[1], beam)],
     white, "ceiling", "ceiling", "ceiling")
face("ceiling_rear", [(0, low[0], beam), (0, back[0], -L), (-W, back[1], -L), (-W, low[1], beam)],
     white, "ceiling", "ceiling", "ceiling")

# Entrance facade at z = 0: white jamb, door leaf, then glass.
x0, x1, head = -v["jamb"], -(v["jamb"] + v["door"]), v["head"]
face("jamb", [(0, 0, 0), (0, front[0], 0), (x0, front[0], 0), (x0, 0, 0)], white, collection="facade")
face("door", [(x0, 0, 0), (x0, head, 0), (x1, head, 0), (x1, 0, 0)], door, "glass", "facade")
face("transom", [(x0, head, 0), (x0, front[0], 0), (x1, front[0], 0), (x1, head, 0)], glass, "glass", "facade")
face("facade", [(x1, 0, 0), (x1, front[0], 0), (-W, front[1], 0), (-W, 0, 0)], glass, "glass", "facade")

# Window piers, flush with the window plane.
for name in ("I", "J"):
    half, z = m[f"windowPier.{name}.width"] / 2, -v[name]
    box(f"pier_{name}", (-W, 0, z - half), (-W + 0.005, back[1] if z < beam else front[1], z + half), olive)

post, half = v["post"], v["postWidth"] / 2
box("pillar", (-post - half, 0, -L), (-post + half, back[0], -L + v["postDepth"]), olive)

start, end = v["boardStart"], v["boardStart"] + v["boardWidth"]
box("board", (-m["boardOffset"], v["boardY"], -end), (0, v["boardY"] + v["boardHeight"], -start), board,
    "prop", "props", "props")

scene.world = bpy.data.worlds.new("world")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.6, 0.65, 0.7, 1)
for i, z in enumerate((0.15, 0.4, 0.65, 0.9)):
    for x in (0.25, 0.75):
        light = bpy.data.lights.new(f"area{i}{x}", "AREA")
        light.size, light.energy = 1.2, 28
        obj = bpy.data.objects.new(light.name, light)
        scene.collection.objects.link(obj)
        obj.location = (-W * x, L * z, min(back) - 0.25)

scene.view_settings.view_transform = "AgX"
out = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
bpy.ops.wm.save_as_mainfile(filepath=str(out))
