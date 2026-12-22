"""Build the event room: refurbished hall plus twelve stands.

    tools/blender/blender.exe -b --factory-startup -t 3 --python pipeline/blender/event/build_event.py -- [options]

    --only hall,s01,s02   build just these parts (default everything)
    --out PATH            .blend to write (default .work/event/event.blend)
    --shot NAME           render .work/event/shots/NAME.png after building
    --view s01            camera in front of that stand (default), or "x,y,z,tx,ty,tz" in room metres
    --width 720 --samples 48 --seconds 25 --fov 62
"""
import argparse
import importlib
import json
import math
import sys
import time
import traceback
from pathlib import Path

import bpy
from mathutils import Vector

BLENDER = Path(__file__).resolve().parents[1]
ROOT = BLENDER.parents[1]
sys.path.insert(0, str(BLENDER))
from event.booth import booth                      # noqa: E402
from event.stand import Stand                      # noqa: E402
from room.context import Context                   # noqa: E402


class EventContext(Context):
    """The measured room, with free lightmap names."""

    def __init__(self):
        super().__init__()
        self.plan = json.loads((ROOT / "data/event.plan.json").read_text(encoding="utf-8"))
        self.event = bpy.data.collections.new("event")
        bpy.context.scene.collection.children.link(self.event)

    def place(self, obj, surface, lightmap=None, emissive=False):
        for col in list(obj.users_collection):
            col.objects.unlink(obj)
        self.event.objects.link(obj)
        obj["surface"] = surface
        if lightmap:
            obj["lightmap"] = lightmap
        if emissive:
            obj["emissive"] = True
        self.objects.append(obj)
        return obj


def shoot(args, plan):
    scene = bpy.context.scene
    camera = bpy.data.objects.new("View", bpy.data.cameras.new("View"))
    scene.collection.objects.link(camera)
    scene.camera = camera
    if args.view.startswith("s"):
        entry = next(e for e in plan["stands"] if e["id"] == args.view)
        w = plan["stand"]["width"]
        left = entry["side"] == "left"
        z = entry["start"] - w / 2
        at, to = ((-6.921 + 3.7, 1.5, z), (-6.921, 1.22, z)) if left else ((-3.7, 1.5, z), (0, 1.22, z))
    else:
        v = [float(k) for k in args.view.split(",")]
        at, to = v[:3], v[3:]
    at, to = (Vector((p[0], -p[2], p[1])) for p in (at, to))
    camera.location, camera.rotation_euler = at, (to - at).to_track_quat("-Z", "Y").to_euler()
    camera.data.sensor_fit, camera.data.angle = "HORIZONTAL", math.radians(args.fov)
    camera.data.clip_start = .02
    r, c = scene.render, scene.cycles
    r.resolution_x, r.resolution_y = args.width, args.width * 3 // 4
    r.filepath = str(ROOT / f".work/event/shots/{args.shot}.png")
    c.samples, c.time_limit, c.use_denoising, c.max_bounces = args.samples, args.seconds, True, 5
    scene.view_settings.view_transform = "Khronos PBR Neutral"
    bpy.ops.render.render(write_still=True)
    print("SHOT", r.filepath, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--only")
    parser.add_argument("--out", type=Path, default=ROOT / ".work/event/event.blend")
    parser.add_argument("--shot")
    parser.add_argument("--view", default="s01")
    for name, value in (("width", 720), ("samples", 48), ("seconds", 25), ("fov", 62)):
        parser.add_argument("--" + name, type=int, default=value)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system, scene.render.engine = "METRIC", "CYCLES"
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces = 5, 3      # dark walls: later bounces carry nothing
    scene.world = bpy.data.worlds.new("World")
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    ctx = EventContext()
    wanted = args.only.split(",") if args.only else ["hall", *(e["id"] for e in ctx.plan["stands"])]
    failed = []

    def part(name, work):
        then, first = time.perf_counter(), len(ctx.objects)
        try:
            work()
        except Exception:
            traceback.print_exc()
            failed.append(name)
        made = ctx.objects[first:]
        tris = sum(len(p.vertices) - 2 for o in made for p in o.data.polygons)
        calls = sum(len({p.material_index for p in o.data.polygons}) for o in made)
        print(f"PART {name} {tris} tris {calls} calls {time.perf_counter() - then:.1f}s", flush=True)

    if "hall" in wanted and (BLENDER / "event/hall.py").exists():
        part("hall", lambda: importlib.import_module("event.hall").build(ctx))
    else:                                          # stand preview: dark floor and a little violet fill
        b = ctx.batch("PreviewFloor")
        b.quad((-6.921, 0, 0), (0, 0, 0), (0, 0, -15.062), (-6.921, 0, -15.062), ctx.material("preview", color=(20, 20, 24), roughness=.25))
        ctx.place(b.object(), "floor", "hall")
        back = scene.world.node_tree.nodes["Background"].inputs
        back["Color"].default_value, back["Strength"].default_value = (.20, .16, .55, 1), .12
    for entry in ctx.plan["stands"]:
        if entry["id"] not in wanted:
            continue
        s = Stand(ctx, entry, ctx.plan["stand"])

        def work():
            booth(ctx, s)
            if (BLENDER / f"event/{s.id}.py").exists():
                importlib.import_module(f"event.{s.id}").build(s)
        part(s.id, work)
    ctx.finish()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
    if args.shot:
        shoot(args, ctx.plan)
    if failed:
        print("FAILED " + ",".join(failed), flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
