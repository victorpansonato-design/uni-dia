"""Refurbished student office, from data/office.plan.json to public/assets/office. Run with tools/venv-light.

python pipeline/office.py [--size 1024] [--samples 256] [--work .work/luz/office] [--from build|light|model|install]
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STEPS = ("build", "light", "model", "install")
# Clean light comes from samples, not from texels: one every 1.5 cm is enough for soft light. The corridor stays behind glass.
SCALE = "corridor=0.5"
RAYS = "solid=2,wood=2,corridor=0.5,plant=0.5,gear=0.5,tasks=0.5"
EXPOSURE = [.66, 1.05]
WHITE = ".95,1,1.1"                                 # the camera balances for the warm bounce of so much oak
TITLE = "Central de Atendimento ao Aluno"
WALL, THING = .32, .22                             # how close the visitor's eyes get to a wall and to furniture


def run(*command):
    subprocess.run(list(map(str, command)), cwd=ROOT, check=True, stdin=subprocess.DEVNULL)


def navigation(plan):
    """Free floor [x, z]: the public side of the counters, the waiting room and the new space."""
    e = plan["envelope"]
    x0, x1, z0, step, line = e["entrance"] + WALL, e["back"] - WALL, e["rear"] + WALL, e["step"], e["beamLine"]
    front = x1 + WALL - plan["cabinet"]["depth"] - WALL
    side = plan["sideboard"]["depth"]
    wall = lambda x: e["tvWall"]["atEntrance"] + (x - e["entrance"]) / (e["back"] - e["entrance"]) * (e["tvWall"]["atBack"] - e["tvWall"]["atEntrance"])
    post = e["post"]
    end = line + post + THING
    area = [[x0, z0], [step - post - WALL, z0], [step - post - WALL, end], [step + WALL, end], [step + WALL, z0],
            [front, z0], [front, line], [x1, line], [x1, wall(x1) - WALL], [x0, wall(x0) - WALL]]
    box = lambda name, x, z: {"id": name, "min": [round(x[0] - THING, 3), round(z[0] - THING, 3)], "max": [round(x[1] + THING, 3), round(z[1] + THING, 3)]}
    long, short = plan["desks"]
    reach = lambda row: [row["x"], row["x"] + row["count"] * row["pitch"]]
    seats = lambda s: ([s["x"] - .3, s["x"] + (s["count"] - 1) * s["pitch"] + .3], [e["rear"], s["z"] + (s["rows"] - 1) * s["rowPitch"] + .28])
    kiosk, plant = plan["kiosk"]["at"], plan["plant"]
    # Chairs of visitors and staff belong to the counters: nobody walks through them.
    obstacles = [box("long-counter", [reach(long)[0], e["back"]], [long["z"][0] - .55, 3]), box("short-counter", [-4, reach(short)[1]], [short["z"][0] - .55, 3]),
                 box("sideboard", plan["sideboard"]["x"], [wall(0) - side, 3]), box("pillar", e["pillar"]["x"], e["pillar"]["z"]),
                 box("coffee", [step, plan["coffee"]["x"][1]], [e["rear"], e["rear"] + plan["coffee"]["depth"]]),
                 box("new-seats", *seats(plan["newSeats"])), box("waiting-seats", *seats(plan["waitingSeats"])),
                 box("kiosk", [kiosk[0] - .15, kiosk[0] + .15], [kiosk[1] - .21, kiosk[1] + .21]), box("plant", [plant[0] - .2, plant[0] + .2], [plant[1] - .2, plant[1] + .2])]
    # Plan to room: the plan is drawn mirrored.
    for o in obstacles:
        o["min"][1], o["max"][1] = -o["max"][1], -o["min"][1]
    return {"eyeHeight": 1.6, "area": [[round(x, 3), round(-z, 3)] for x, z in area], "obstacles": obstacles,
            "start": {"position": [x0 + .05, .3], "lookAt": [5, 1.35, .45], "wide": True}}


def install(work, out, plan):
    out.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((work / "delivery/manifest.json").read_text())
    for old in out.glob("*.ktx2"):
        old.unlink()
    for file in {manifest["probe"]["url"], *(m[tier] for m in manifest["lightmaps"] for tier in ("high", "low"))}:
        shutil.copyfile(work / "delivery" / file, out / file)
    shutil.copyfile(work / "room.web.glb", out / "room.glb")
    (out / "nav.json").write_text(json.dumps(navigation(plan), indent=1), newline="\n")
    manifest.update(title=TITLE, exposure=EXPOSURE, nav="nav.json")
    manifest["bytes"] = {path.name: path.stat().st_size for path in sorted(out.iterdir()) if path.name != "manifest.json"}
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), newline="\n")
    seen = [manifest["model"], manifest["probe"]["url"], *(m["high"] for m in manifest["lightmaps"])]
    print(f"download {sum(manifest['bytes'][f] for f in seen) / 2**20:.1f} MiB")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--size", type=int, default=1024), parser.add_argument("--samples", type=int, default=256)
    parser.add_argument("--scale", default=SCALE), parser.add_argument("--work", type=Path, default=ROOT / ".work/luz/office")
    parser.add_argument("--from", dest="start", choices=STEPS, default="build")
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    todo = STEPS[STEPS.index(args.start):]
    plan = json.loads((ROOT / "data/office.plan.json").read_text(encoding="utf8"))
    blend, probe = work / "office.blend", work / "room.json"
    if "build" in todo:
        run(ROOT / "tools/blender/blender.exe", "-b", "--factory-startup", "-t", 6, "--python-exit-code", 1,
            "--python", "pipeline/blender/office/build.py", "--", "--out", blend)
    if "light" in todo:
        e = plan["envelope"]
        top = e["ceiling"]["atBack"] + e["ceiling"]["slope"] * 4
        probe.write_text(json.dumps(dict(center=[1.6, 1.5, .2], boxMin=[e["entrance"], 0, -e["tvWall"]["atEntrance"]], boxMax=[e["back"], round(top, 2), -e["rear"]])))
        run(sys.executable, "pipeline/run.py", "--size", args.size, "--samples", args.samples, "--scale", args.scale, "--rays", RAYS, "--gpu", "--filter", "planes", "--white", WHITE,
            "--blend", blend, "--probe", probe, "--work", work)
    if "model" in todo:
        run("node", "pipeline/encode/model.mjs", work / "room.glb", work / "room.web.glb")
    install(work, ROOT / "public/assets/office", plan)


if __name__ == "__main__":
    main()
