"""Event room, from the parametric model to public/assets/event. Run with tools/venv-light.

python pipeline/event.py [--size 1024] [--samples 40] [--work .work/luz/evento] [--from build|light|model|install]
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ("build", "light", "model", "install")
SCALE = "corridor=0.5"
# A dark show floor: the light meter may only breathe a little.
EXPOSURE = [.9, 1.15]


def run(*command):
    subprocess.run(list(map(str, command)), cwd=ROOT, check=True, stdin=subprocess.DEVNULL)


def install(work, out):
    (out / "screens").mkdir(parents=True, exist_ok=True)
    manifest = json.loads((work / "delivery/manifest.json").read_text())
    for old in out.glob("*.ktx2"):
        old.unlink()
    for new in (work / "delivery").glob("*.ktx2"):
        shutil.copyfile(new, out / new.name)
    shutil.copyfile(work / "room.web.glb", out / "room.glb")
    shutil.copyfile(ROOT / "assets/event/nav.json", out / "nav.json")
    glb = (out / "room.glb").read_bytes()
    nodes = json.loads(glb[20:20 + int.from_bytes(glb[12:16], "little")])["nodes"]
    screens = {node["extras"]["screen"] for node in nodes if "screen" in node.get("extras", {})}
    for name in screens:
        shutil.copyfile(ROOT / f"assets/event/screens/{name}.mp4", out / f"screens/{name}.mp4")
    manifest.update(exposure=EXPOSURE, nav="nav.json", screens={name: f"screens/{name}.mp4" for name in sorted(screens)})
    files = [path for path in sorted(out.rglob("*")) if path.is_file() and path.name != "manifest.json"]
    manifest["bytes"] = {path.relative_to(out).as_posix(): path.stat().st_size for path in files}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), newline="\n")
    print(f"{len(screens)} screens, {sum(manifest['bytes'].values()) / 2**20:.1f} MiB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=1024)
    parser.add_argument("--samples", type=int, default=40)
    parser.add_argument("--scale", default=SCALE)
    parser.add_argument("--work", type=Path, default=ROOT / ".work/luz/evento")
    parser.add_argument("--from", dest="start", choices=STEPS, default="build")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    todo = STEPS[STEPS.index(args.start):]
    blend, probe = work / "event.blend", work / "room.json"
    if "build" in todo:
        run(ROOT / "tools/blender/blender.exe", "-b", "--factory-startup", "-t", 6, "--python-exit-code", 1,
            "--python", "pipeline/blender/event/build_event.py", "--", "--out", blend)
    if "light" in todo:
        spec = json.loads((ROOT / "data/event.plan.json").read_text(encoding="utf8"))
        room = json.loads((ROOT / "data/room.spec.json").read_text(encoding="utf8"))
        width, length, top = room["room"]["width"], room["room"]["length"], spec["hall"]["ceilingGrid"]
        probe.write_text(json.dumps(dict(center=[-width / 2, 1.5, -length / 2], boxMin=[-width, 0, -length], boxMax=[0, top, 0])))
        run(sys.executable, "pipeline/run.py", "--size", args.size, "--samples", args.samples, "--scale", args.scale,
            "--blend", blend, "--probe", probe, "--work", work)
    if "model" in todo:
        run("node", "pipeline/encode/model.mjs", work / "room.glb", work / "room.web.glb")
    install(work, ROOT / "public/assets/event")


if __name__ == "__main__":
    main()
