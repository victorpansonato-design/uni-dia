"""Build the empty Certifica room from data/ and assets/ alone.

    tools/blender/blender.exe -b --factory-startup -t 4 --python pipeline/blender/build_room.py -- [options]

    --out PATH          .blend to write (default .work/room/room.blend)
    --only shell,board  build just these modules
    --scale W=1.05      multiply a measured value, to prove the model is parametric (repeatable)
    --strict            stop at the first module error
"""
import argparse
import importlib
import sys
import time
import traceback
from pathlib import Path

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
MODULES = ("shell", "ceiling", "facade", "windows", "corridor", "exterior", "lights",
           "board", "climate", "electrical", "shelf", "cabinet", "av", "bin")


def stats(objects):
    """Triangles and draw calls (one per material used by each mesh)."""
    tris = calls = 0
    for obj in objects:
        if obj.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in obj.data.polygons)
            calls += len({p.material_index for p in obj.data.polygons})
    return tris, calls


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, default=ROOT / ".work/room/room.blend")
    parser.add_argument("--only")
    parser.add_argument("--scale", action="append", default=[])
    parser.add_argument("--strict", action="store_true")
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    args = parser.parse_args(argv)
    started = time.perf_counter()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.render.engine = "CYCLES"
    scene.world = bpy.data.worlds.new("World")

    from room.context import Context
    ctx = Context({k: float(f) for k, f in (item.split("=") for item in args.scale)})
    wanted = args.only.split(",") if args.only else MODULES
    failed = []
    for name in MODULES:
        if name not in wanted:
            continue
        if not (HERE / "room" / f"{name}.py").exists():
            print(f"WARNING module '{name}' not written yet, skipped", flush=True)
            continue
        then, before = time.perf_counter(), len(ctx.objects)
        filled = {k: b.triangles for k, (b, _) in ctx.shares.items()}
        try:
            importlib.import_module(f"room.{name}").build(ctx)
        except Exception:
            if args.strict:
                raise
            traceback.print_exc()
            failed.append(name)
        tris, calls = stats(ctx.objects[before:])
        tris += sum(b.triangles - filled.get(k, 0) for k, (b, _) in ctx.shares.items())
        print(f"MODULE {name:<11} {tris:>7} tris {calls:>3} own calls {time.perf_counter() - then:6.2f}s", flush=True)
    ctx.finish()
    total = stats(ctx.objects)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out.resolve()), compress=True)
    print(f"TOTAL {total[0]} tris {total[1]} calls {time.perf_counter() - started:.2f}s -> {args.out}", flush=True)
    if failed:
        print("FAILED modules: " + ", ".join(failed), flush=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
