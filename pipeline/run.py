"""Run serially in tools/venv-light. All intermediates stay outside the delivery."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys
import time

import psutil

ROOT = Path(__file__).resolve().parents[1]
BLENDER = ROOT / "tools/blender/blender.exe"
PIPE = ROOT / "pipeline"
os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="6", MKL_NUM_THREADS="6")
# Planes hold the soft gradients the eye reads; small parts and the corridor need far fewer texels.
SCALE = "shell=1,ceiling=1,fittings=1,joinery=1,props=1,shades=0.5,corridor=0.25"
PROFILES = {"draft": (512, 32, 256, 16, 0), "final": (2048, 128, 1024, 64, 2)}


def run(label, command):
    while psutil.virtual_memory().available < 1.2 * 2**30:
        print("Waiting for free RAM", flush=True)
        time.sleep(5)
    print(f"Starting {label}", flush=True)
    then = time.perf_counter()
    path = work / f"{label}.log"
    with path.open("wb") as log:
        proc = psutil.Popen(list(map(str, command)), stdout=log, stderr=-2)
        peak = 0
        while proc.poll() is None:
            try:
                # The Windows venv launcher delegates to a child python.exe.
                for child in [proc, *proc.children(recursive=True)]:
                    try:
                        peak = max(peak, child.memory_info().peak_wset)
                    except psutil.NoSuchProcess:
                        pass
            except psutil.NoSuchProcess:
                break
            time.sleep(.05)
        status = proc.wait()
    print(path.read_text(errors="replace")[-1200:], flush=True)
    if status:
        raise RuntimeError(f"{label} failed. See {path}")
    stats[label] = dict(seconds=round(time.perf_counter()-then, 2), peakMiB=round(peak/2**20, 1))
    print(label, stats[label], flush=True)
    (work/"timing.json").write_text(json.dumps(stats, indent=2))


def blender(name, source, *options):
    command = [BLENDER, "-b", "--factory-startup", "--disable-autoexec", "-t", 6, "--python-exit-code", 1]
    if source:
        command.append(source)
    run(name, [*command, "-P", PIPE/"blender"/(name+".py"), "--", "--out", work, *options])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--profile", choices=PROFILES, default="draft")
    parser.add_argument("--blend", type=Path)
    parser.add_argument("--probe", type=Path, help="JSON with center, boxMin, boxMax in glTF meters")
    parser.add_argument("--work", type=Path, default=ROOT/".work/luz")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--size", type=int, choices=[512, 1024, 2048])
    parser.add_argument("--samples", type=int)
    parser.add_argument("--scale", default=SCALE, help="Size of each atlas relative to --size")
    parser.add_argument("--rays", default="", help="Samples of each atlas relative to --samples")
    parser.add_argument("--gpu", action="store_true", help="Bake on the graphics chip")
    parser.add_argument("--filter", choices=["charts", "planes"], default="charts", help="planes: flat surfaces are cleaned whole")
    parser.add_argument("--white", default="1,1,1", help="White balance gain of the baked light, r,g,b")
    parser.add_argument("--verify", action="store_true", help="Render fixture and run local web comparison")
    args = parser.parse_args()
    if bool(args.blend) != bool(args.probe) or (args.verify and args.blend):
        parser.error("Use --blend with --probe, or --verify with the synthetic fixture")
    stats = {}
    work = args.work.resolve()
    out = args.out.resolve() if args.out else work/"delivery"
    work.mkdir(exist_ok=True, parents=True)
    out.mkdir(exist_ok=True, parents=True)
    size, samples, width, probe_samples, quality = PROFILES[args.profile]
    source = args.blend.resolve() if args.blend else work/"test.blend"
    if not args.blend:
        blender("testroom", None)
    params = json.loads((args.probe or work/"fixture.json").read_text())
    box = {k: params[k] for k in ("center", "boxMin", "boxMax")}
    (work/"probe.json").write_text(json.dumps(box))
    blender("bake", source, "--size", args.size or size, "--samples", args.samples or samples,
            "--scale", args.scale, "--rays", args.rays, *(["--gpu"] if args.gpu else []))
    blender("export", work/"baked.blend")
    blender("probe", source, "--width", width, "--samples", probe_samples, "--center", *box["center"])
    run("encode", [sys.executable, PIPE/"encode/maps.py", "--work", work, "--out", out, "--quality", quality,
                   "--white", args.white, "--filter", args.filter])
    shutil.copyfile(work/"room.glb", out/"room.glb")
    if args.verify:
        viewer = work/"viewer"
        shutil.copytree(PIPE/"encode/viewer", viewer, dirs_exist_ok=True)
        shutil.copyfile(PIPE/"encode/compare.py", work/"compare.py")
        run("npm", ["npm.cmd", "ci", "--prefix", viewer, "--ignore-scripts", "--no-audit", "--no-fund"])
        blender("reference", source, "--samples", 64)
        run("browser", ["node", work/"viewer/check.mjs", out])
        run("compare", [sys.executable, work/"compare.py", work])
    print(stats)
