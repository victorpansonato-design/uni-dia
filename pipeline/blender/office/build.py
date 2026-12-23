"""Build the refurbished student office.

    tools/blender/blender.exe -b --factory-startup -t 6 --python-exit-code 1 -P pipeline/blender/office/build.py -- [options]

    --out PATH            .blend to write (default .work/office/office.blend)
    --shots 1,2,3,4       render these views to .work/office/shots/<n>.png (the four corners the user approved)
    --view x,y,z,tx,ty,tz --shot NAME     one free view
    --width 768 --samples 32 --bare       --bare leaves the furniture out
"""
import argparse
import math
import sys
import time
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from office.base import ROOT, Office                # noqa: E402
from office.shell import Shell                      # noqa: E402

# Eye, target and horizontal field of view, in room coordinates. The approved pictures came out mirrored; these are the real sides.
VIEWS = {"1": ((-3.55, 1.6, .45), (5.0, 1.35, .55), 84), "2": ((-3.0, 2.05, -2.6), (3.2, 1.0, 1.9), 86),
         "3": ((5.2, 2.05, -2.1), (-1.4, 1.0, 1.5), 86), "4": ((4.75, 1.65, 2.95), (-2.6, 1.3, -.75), 86)}


def furnish(ctx, shell):
    from office import chairs, gear
    plan = ctx.plan
    visitor, waiting, task = chairs.tub_chair(ctx, "fabric-grey"), chairs.tub_chair(ctx, "fabric-navy"), chairs.task_chair(ctx)
    station = gear.workstation(ctx)
    n = 0
    for row in plan["desks"]:
        z0, z1 = row["z"]
        for i in range(row["count"]):
            x, n = row["x"] + (i + .5) * row["pitch"], n + 1
            turn = (-7, 5, 0, 9, -4, 6, -8)[n % 7]                                # used chairs never stand in line
            ctx.place(visitor, "seats", (x + turn / 300, 0, z0 - .30 - abs(turn) / 250), turn)
            ctx.place(task, "tasks", (x - turn / 260, 0, z1 + .30), 180 + turn * 2)
            ctx.place(station, "gear", (x, plan["desk"]["top"], (z0 + z1) / 2 - .04))
    for key in ("newSeats", "waitingSeats"):
        s = plan[key]
        for row in range(s["rows"]):
            for i in range(s["count"]):
                ctx.place(waiting, "seats", (s["x"] + i * s["pitch"], 0, s["z"] + row * s["rowPitch"]))
    s, k, yaw = plan["sideboard"], plan["kiosk"], shell.tv_yaw
    f = shell.tv_frame(sum(s["x"]) / 2 + .2, s["top"])
    ctx.place(gear.printer(ctx), "gear", f(0, .0005, .23), yaw)
    ctx.place(gear.kiosk(ctx), "gear", (k["at"][0], 0, k["at"][1]), k["yaw"])
    screens = plan["tvs"]
    tv = gear.tv(ctx, *screens["size"])
    for x in screens["x"]:
        ctx.place(tv, "gear", shell.tv_frame(x, screens["bottom"])(0, 0, .002), yaw)
    for ac in plan["acs"]:
        if ac["wall"] == "back":
            ctx.place(gear.split_ac(ctx), "gear", (shell.F - .021, ac["y"], ac["z"]), -90)
        else:
            ctx.place(gear.split_ac(ctx), "gear", shell.tv_frame(ac["x"], ac["y"])(0, 0, .002), yaw)
    c = plan["coffee"]
    z = shell.Q + .30
    ctx.place(gear.espresso(ctx), "gear", (c["x"][0] + .30, c["top"] + .0005, z)), ctx.place(gear.purifier(ctx), "gear", (c["x"][0] + .72, c["top"] + .0005, z - .02))
    ctx.place(gear.cups(ctx), "gear", (c["x"][0] + 1.06, c["top"] + .0005, z - .06))
    ctx.place(gear.palm(ctx), "plant", (plan["plant"][0], 0, plan["plant"][1]), 20)


def shoot(name, eye, target, fov, args):
    scene = bpy.context.scene
    camera = scene.camera = bpy.data.objects.new("view", bpy.data.cameras.new("view"))
    scene.collection.objects.link(camera)
    at, to = (Vector((p[0], -p[2], p[1])) for p in (eye, target))
    camera.location, camera.rotation_euler = at, (to - at).to_track_quat("-Z", "Y").to_euler()
    camera.data.angle, camera.data.clip_start = math.radians(fov), .02
    r, c = scene.render, scene.cycles
    r.resolution_x, r.resolution_y = args.width, args.width * 2 // 3
    r.filepath = str(ROOT / f".work/office/shots/{name}.png")
    c.samples, c.use_denoising = args.samples, True
    scene.view_settings.view_transform, scene.view_settings.exposure = "Khronos PBR Neutral", args.exposure
    bpy.ops.render.render(write_still=True)
    print("SHOT", r.filepath, flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / ".work/office/office.blend")
    parser.add_argument("--shots", default=""), parser.add_argument("--view"), parser.add_argument("--shot", default="view")
    parser.add_argument("--width", type=int, default=768), parser.add_argument("--samples", type=int, default=32)
    parser.add_argument("--fov", type=float, default=80), parser.add_argument("--exposure", type=float, default=0)
    parser.add_argument("--bare", action="store_true")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    then = time.perf_counter()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system, scene.render.engine = "METRIC", "CYCLES"
    scene.cycles.max_bounces, scene.cycles.diffuse_bounces, scene.cycles.transparent_max_bounces = 7, 5, 8
    scene.cycles.sample_clamp_indirect = 4                                        # stray bright samples stain the light maps
    scene.cycles.caustics_reflective = scene.cycles.caustics_refractive = False     # light by way of a polished floor is mostly noise
    scene.world = bpy.data.worlds.new("World")
    scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0
    ctx = Office()
    shell = Shell(ctx)
    shell.build()
    if not args.bare:
        furnish(ctx, shell)
    ctx.finish()
    for obj in ctx.objects:
        tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        print(f"PART {obj.name:18} {tris:6} tris {len(obj.data.materials)} materials", flush=True)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
    print(f"BUILT in {time.perf_counter() - then:.1f}s", flush=True)
    for name in filter(None, args.shots.split(",")):
        shoot(name, *VIEWS[name], args)
    if args.view:
        v = [float(q) for q in args.view.split(",")]
        shoot(args.shot, v[:3], v[3:], args.fov, args)


if __name__ == "__main__":
    main()
