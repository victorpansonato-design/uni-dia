"""Studio picture of one piece, one render.

tools/blender/blender.exe -b --factory-startup -t 3 --python-exit-code 1 -P pipeline/blender/office/preview.py -- chairs tub_chair fabric-navy --out .work/office/shots/x.png
Views: front three-quarter, side, rear three-quarter, side by side. --look "x,y,z,tx,ty,tz" renders a single close-up instead.
"""
import argparse
import importlib
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from office.base import Kit, Office                 # noqa: E402

parser = argparse.ArgumentParser()
parser.add_argument("module"), parser.add_argument("function"), parser.add_argument("args", nargs="*")
parser.add_argument("--out", type=Path, required=True), parser.add_argument("--look")
parser.add_argument("--size", type=int, default=480), parser.add_argument("--samples", type=int, default=16)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
bpy.ops.wm.read_factory_settings(use_empty=True)
scene, ctx = bpy.context.scene, Office()
piece = getattr(importlib.import_module("office." + args.module), args.function)(ctx, *args.args)
scene.collection.objects.link(piece)
points = [Vector(c) for c in piece.bound_box]
low, high = (Vector([f(p[i] for p in points) for i in range(3)]) for f in (min, max))
size, middle = high - low, (low + high) / 2
print(f"SIZE w={size.x:.3f} h={size.z:.3f} d={size.y:.3f} bottom={low.z:.3f} TRIS {sum(len(p.vertices) - 2 for p in piece.data.polygons)}"
      f" MATERIALS {[m.name for m in piece.data.materials]}", flush=True)
floor = Kit(ctx, "floor")
floor.quad((-4, low.z, 4), (4, low.z, 4), (4, low.z, -4), (-4, low.z, -4), ctx.material("studio", color="#b9b5ae", rough=.6))
scene.collection.objects.link(floor.object())
scene.world = bpy.data.worlds.new("w")
back = scene.world.node_tree.nodes["Background"].inputs
back["Color"].default_value, back["Strength"].default_value = (1, .98, .95, 1), .55
reach = max(size) * 1.1
for at, power in (((-1.6, -1.5, 2), 60), ((2, -.6, 1.4), 22)):
    data = bpy.data.lights.new("l", "AREA")
    data.size, data.energy = reach, power * reach ** 2
    lamp = bpy.data.objects.new("l", data)
    lamp.location = middle + Vector(at) * reach
    lamp.rotation_euler = (middle - lamp.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(lamp)
camera = scene.camera = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
scene.collection.objects.link(camera)
camera.data.lens, camera.data.clip_start = 60, .01
scene.render.engine, scene.cycles.samples, scene.cycles.use_denoising = "CYCLES", args.samples, True
scene.view_settings.view_transform = "Khronos PBR Neutral"
scene.render.resolution_x = scene.render.resolution_y = args.size


def shoot(at, to, path):
    camera.location, camera.rotation_euler = at, (to - at).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


args.out = args.out.resolve()
args.out.parent.mkdir(parents=True, exist_ok=True)
if args.look:
    v = [float(q) for q in args.look.split(",")]
    shoot(Vector((v[0], -v[2], v[1])), Vector((v[3], -v[5], v[4])), args.out)
else:
    # Three turned copies in one picture: far cheaper than three renders.
    step = math.hypot(size.x, size.y) * 1.08
    centre = Vector((middle.x, middle.y, 0))
    piece.hide_render = True
    for k, angle in enumerate((-35, -90, -215)):
        copy = bpy.data.objects.new("copy", piece.data)
        copy.matrix_world = (Matrix.Translation(((k - 1) * step, 0, 0)) @ Matrix.Rotation(math.radians(angle), 4, "Z")
                             @ Matrix.Translation(-centre))
        scene.collection.objects.link(copy)
    width = max(3 * step, size.z * 2.2)
    scene.render.resolution_x, scene.render.resolution_y = args.size * 2, int(args.size * 2 * max(.36, min(1, size.z * 1.35 / width)))
    away = width * 1.06 / (2 * math.tan(camera.data.angle / 2)) + step / 2
    shoot(Vector((0, -away, middle.z + away * .3)), Vector((0, 0, middle.z)), args.out)
print("SHOT", args.out, flush=True)
