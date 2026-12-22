"""Compare the .blend with the photos, camera by camera.

tools/venv-sfm/Scripts/python.exe pipeline/audit/compare.py p23 p24 --blend .work/room/room.blend

Writes to .work/audit/ (or --out):
  pXX-render.png  Cycles view through the camera of data/cameras.json, with the photo's radial distortion
  pXX-edges.png   model edges over the photo (magenta: depth, green: normal, cyan: material)
  pXX-side.png    photo | render, render exposure matched to the photo
  pXX.json        colour per visible surface region (CIELAB, dE2000) and edge misalignment in pixels
--mode edges skips Cycles and writes only pXX-edges.png and pXX.json (alignment).

The default render is a draft for colour and framing (480 px wide, few bounces, time limited);
--final renders at photo width with the .blend's bounces. Edges are always measured at photo width.
"""
import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time

STARTED = time.perf_counter()  # before the heavy imports, so the printed times include them

from concurrent.futures import ThreadPoolExecutor
from functools import cached_property
from pathlib import Path

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")

import cv2
import numpy as np
from scipy.ndimage import map_coordinates

import metrics
import raster
from camera import ROOT, Pinhole, camera_from_record, load_cameras

cv2.setNumThreads(4)
BLENDER = ROOT / "tools/blender/blender.exe"
WORKER = Path(__file__).with_name("blender_worker.py")
PATCHES = Path(__file__).with_name("patches.json")
THREADS = 4
MIN_FREE_GB = 1.2
DRAFT = {"width": 480, "samples": 32, "timeLimit": 10, "watchdog": 40}
FINAL = {"width": 960, "samples": 128, "timeLimit": 0, "watchdog": 1800}
LOAD_LIMIT = 180  # seconds for Blender to open the file and export it
SHELL_COLLECTIONS = {"shell", "ceiling", "facade", "windows"}
OTHER_COLLECTIONS = {"props", "loose", "corridor", "exterior"}
EDGE_COLOURS = np.array([[255, 0, 255], [0, 255, 0], [255, 255, 0]], np.uint8)  # BGR: depth, normal, material


def free_gb():
    class Status(ctypes.Structure):
        _fields_ = [("length", ctypes.c_ulong), ("load", ctypes.c_ulong)] + [
            (n, ctypes.c_ulonglong) for n in ("total", "available", "tp", "ap", "tv", "av", "ev")]

    status = Status()
    status.length = ctypes.sizeof(status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    return status.available / 2 ** 30


def log(message):
    print(f"[{time.perf_counter() - STARTED:6.1f}s] {message}", flush=True)


def run_blender(blend, script, arguments, log_path, limit=None, on_export=None):
    """Run a Blender script once enough memory is free, echoing its AUDIT lines.

    With a limit, a "begin X" not followed by "end X" within that many seconds kills Blender;
    returns X in that case and None on success.
    """
    waited = 0
    while free_gb() < MIN_FREE_GB:
        if waited % 30 == 0:
            log(f"waiting for memory: {free_gb():.2f} GB free, need {MIN_FREE_GB} GB")
        if waited >= 1800:
            raise SystemExit("Gave up waiting for free memory")
        time.sleep(5)
        waited += 5
    command = [str(BLENDER), "-b", "--factory-startup", "-t", str(THREADS)]
    if blend:
        command.append(str(blend))
    command += ["--python-exit-code", "1", "--python", str(script), "--", *map(str, arguments)]
    log("starting Blender")
    with open(log_path, "w", encoding="utf-8", errors="replace") as handle:
        process = subprocess.Popen(command, stdout=handle, stderr=subprocess.STDOUT)
    stage, since, load_since, pending = None, None, time.perf_counter(), ""
    try:
        with open(log_path, encoding="utf-8", errors="replace") as reader:
            while True:
                finished = process.poll() is not None
                pending += reader.read()
                *lines, pending = pending.split("\n")
                for line in lines:
                    if not line.startswith("AUDIT "):
                        continue
                    text = line[6:].strip()
                    load_since = None
                    if text.startswith("begin "):
                        stage, since = text[6:], time.perf_counter()
                        log(f"Blender: rendering {stage}" + (f" (limit {limit}s)" if limit else ""))
                    elif text.startswith("end "):
                        log(f"Blender: {stage} rendered in {time.perf_counter() - since:.1f}s")
                        stage = None
                    else:
                        log(f"Blender: {text}")
                        if on_export and text.startswith("geometry exported"):
                            on_export()
                if finished:
                    break
                if limit and stage and time.perf_counter() - since > limit:
                    log(f"Blender: {stage} exceeded {limit}s, killing Blender")
                    return stage
                if limit and load_since and time.perf_counter() - load_since > LOAD_LIMIT:
                    raise SystemExit(f"Blender did not open the file within {LOAD_LIMIT}s. Log: {log_path}")
                time.sleep(0.3)
    finally:
        if process.poll() is None:
            process.kill()
            process.wait()
    if process.returncode:
        tail = Path(log_path).read_text(encoding="utf-8", errors="replace")[-3000:]
        raise SystemExit(f"Blender failed ({process.returncode}). Log: {log_path}\n{tail}")
    return None


def load_photo(name, width, record):
    """BGR photo at the output width; the HD copy is used when the output is larger than the original."""
    path = ROOT / "reference/photos" / f"{name}.jpg"
    hd = ROOT / "reference/photos-hd" / f"{name}.jpg"
    if width > record["width"] and hd.exists():
        path = hd
    image = cv2.imread(str(path))
    if image is None:
        raise SystemExit(f"Photo not found: {path}")
    height = round(record["height"] * width / record["width"])
    if image.shape[:2] != (height, width):
        interpolation = cv2.INTER_AREA if image.shape[1] > width else cv2.INTER_CUBIC
        image = cv2.resize(image, (width, height), interpolation=interpolation)
    return image


class Scene:
    def __init__(self, folder):
        data = np.load(folder / "geometry.npz")
        meta = json.loads((folder / "geometry.json").read_text(encoding="utf-8"))
        self.triangles = data["triangles"]
        self.object = data["object"]
        self.material = data["material"]
        self.objects = meta["objects"]
        self.materials = meta["materials"]
        surfaces = np.array([o["surface"] or "unknown" for o in self.objects])
        shell = np.array([self.is_shell(o) for o in self.objects])
        emissive = np.array([o["emissive"] for o in self.objects])
        self.surface = surfaces[self.object]
        self.shell = shell[self.object]
        self.emissive = emissive[self.object]

    @staticmethod
    def is_shell(obj):
        collections = set(obj["collections"])
        if obj["emissive"] or collections & OTHER_COLLECTIONS or obj["lightmap"] in ("props", "corridor"):
            return False
        return bool(collections & SHELL_COLLECTIONS) or obj["lightmap"] in ("shell", "ceiling") or obj["surface"] in (
            "floor", "wall", "ceiling", "glass", "blind")

    def regions(self):
        """Group triangles by (surface, material); emissive ones are left out."""
        keys = {}
        index = np.full(len(self.object), -1)
        for surface, material in sorted(set(zip(self.surface.tolist(), self.material.tolist()))):
            mine = (self.surface == surface) & (self.material == material) & ~self.emissive
            if not mine.any():
                continue
            index[mine] = len(keys)
            names = sorted({self.objects[i]["name"] for i in np.unique(self.object[mine])})
            keys[len(keys)] = {"surface": surface, "material": self.materials[material], "objects": names[:8]}
        return index, list(keys.values())


class View:
    """G-buffer of the model for one camera."""

    def __init__(self, scene, cam, pinhole, outside):
        keep = np.ones(len(scene.object), bool)
        if outside:  # the camera looks in through the entrance glass
            keep = scene.surface != "glass"
        self.ids = np.flatnonzero(keep)
        optical = cam.view(scene.triangles[self.ids])
        self.tbuf, self.zbuf = raster.rasterize(optical, pinhole.f, pinhole.width, pinhole.height)
        self.planes, self.normals = raster.depth_planes(optical, pinhole.f, pinhole.width, pinhole.height)
        self.scene = scene
        ix = np.clip(np.rint(pinhole.map_x).astype(int), 0, pinhole.width - 1)
        iy = np.clip(np.rint(pinhole.map_y).astype(int), 0, pinhole.height - 1)
        local = self.tbuf[iy, ix]
        self.triangle = np.where(local >= 0, self.ids[local], -1)  # per photo pixel
        with np.errstate(divide="ignore"):
            depth = 1 / self.zbuf[iy, ix]
        depth[local < 0] = np.nan
        optical_points = np.concatenate([pinhole.rays, np.ones(depth.shape + (1,))], -1) * depth[..., None]
        self.height = cam.world(optical_points)[..., 1]

    @cached_property
    def edges(self):
        return raster.find_edges(self.tbuf, self.zbuf, self.planes, self.normals,
                                 self.scene.material[self.ids], self.scene.shell[self.ids])


def draw_edges(photo, cam, pinhole, view):
    points, kinds, _, _ = view.edges
    out = photo.copy()
    height, width = photo.shape[:2]
    uv = cam.distort(pinhole.normalised(points))
    # The radial polynomial folds back far outside the frame: keep only points that round-trip.
    rays = pinhole.normalised(points)
    limit = pinhole.limit + 4 / pinhole.f
    inside = (np.abs(rays) <= limit).all(1) & (uv >= 0).all(1) & (uv[:, 0] < width) & (uv[:, 1] < height)
    cells = uv[inside].astype(int)
    size = 2 if width >= 700 else 1
    for kind in (raster.KIND_MATERIAL, raster.KIND_NORMAL, raster.KIND_DEPTH):
        mask = np.zeros((height, width), np.uint8)
        mine = cells[kinds[inside] == kind]
        mask[mine[:, 1], mine[:, 0]] = 1
        out[cv2.dilate(mask, np.ones((size, size), np.uint8)) > 0] = EDGE_COLOURS[kind]
    return out


def alignment(photo, cam, pinhole, view, clutter_height, debug=None):
    """Distance from long shell edges of the model to the photo's own edges, in photo pixels.

    The headline numbers use edges above the furniture; edges below it (floor junctions), where the
    photo may show a desk instead of the room, are summarised apart in "lowEdges".
    """
    points, _, shell, depth = view.edges
    points, depth = points[shell], depth[shell]
    scale = photo.shape[1] / 960
    gradient = metrics.photo_gradient(photo)
    segments = metrics.long_segments(points, pinhole.width, pinhole.height, 90 * scale * pinhole.f / cam.f)
    edges, kept, all_offsets = [], {False: [], True: []}, []
    for samples, axis in segments:
        rays = pinhole.normalised(samples)
        uv = cam.distort(rays)
        tangent = cam.distort(rays + axis * 2 / pinhole.f) - uv
        tangent /= np.linalg.norm(tangent, axis=1, keepdims=True)
        normal = np.stack([-tangent[:, 1], tangent[:, 0]], 1)
        inside = (np.abs(rays) <= pinhole.limit).all(1) & (uv >= 2).all(1) & (uv[:, 0] < cam.width - 2) & (
            uv[:, 1] < cam.height - 2)
        if inside.sum() < 20:
            continue
        uv, normal, samples, rays = uv[inside], normal[inside], samples[inside], rays[inside]
        offsets = metrics.search_edge(gradient, uv, normal, 14 * scale)
        along = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(uv, axis=0), axis=1))])
        support, fit = metrics.consistent(along, offsets, 2.0 * scale)
        fraction = float(support.mean())
        near = support.copy()
        if fit is not None:
            near = np.abs(offsets - np.polyval(fit, along)) <= 5 * scale
        nearest = [((points - end) ** 2).sum(1).argmin() for end in samples[[0, -1]]]
        z = 1 / np.maximum(depth[nearest], 1e-9)
        world = cam.world(np.concatenate([rays[[0, -1]], np.ones((2, 1))], 1) * z[:, None])
        accepted = fit is not None and fraction >= 0.45 and support.sum() >= 15
        low = bool(world[:, 1].mean() < clutter_height)
        edge = {
            "from": uv[0].round(1).tolist(), "to": uv[-1].round(1).tolist(),
            "worldFrom": world[0].round(3).tolist(), "worldTo": world[1].round(3).tolist(),
            "lengthPx": round(float(along[-1]), 1), "support": round(fraction, 2), "measured": bool(accepted),
            "low": low,
        }
        all_offsets.extend(offsets[np.isfinite(offsets)])
        if accepted:
            values = offsets[near]
            kept[low].extend(values)
            shift = np.median(values) * normal.mean(0)
            edge.update(photoMinusModelPx=shift.round(2).tolist(), **{
                k: v for k, v in metrics.stats(values).items() if k != "samples"})
            if debug is not None:
                for p, n, value, used in zip(uv, normal, offsets, near):
                    if used:
                        q = p + n * value
                        cv2.line(debug, p.astype(int).tolist(), q.astype(int).tolist(), (0, 200, 255), 1)
                        cv2.circle(debug, q.astype(int).tolist(), 1, (0, 0, 255), -1)
        edges.append(edge)
    measured = sum(e["measured"] for e in edges)
    result = metrics.stats(np.array(kept[False]))
    result.update(edgesMeasured=measured, edgesRejected=len(edges) - measured,
                  lowEdges=metrics.stats(np.array(kept[True])),
                  allMatches=metrics.stats(np.array(all_offsets)), searchRadiusPx=round(14 * scale, 1),
                  edges=sorted(edges, key=lambda e: -e["lengthPx"]))
    return result


def apply_view(linear, lut, low, high):
    """Scene-linear RGB -> display RGB in [0, 1] through the sampled view transform (trilinear in log2)."""
    n = len(lut)
    position = (np.log2(np.maximum(linear, 2.0 ** low)) - low) / (high - low) * (n - 1)
    position = np.clip(position, 0, n - 1).reshape(-1, 3).T
    out = [map_coordinates(lut[..., c], position, order=1) for c in range(3)]
    return np.stack(out, -1).reshape(linear.shape)


def match_exposure(linear, photo_display, mask, lut, low, high):
    """Exposure in EV that makes the median displayed luminance of the render equal to the photo's."""
    index = np.flatnonzero(mask.ravel())
    index = index[::max(1, len(index) // 20000)]
    render = linear.reshape(-1, 3)[index]
    target = np.median(photo_display.reshape(-1, 3)[index] @ metrics.LUMA)
    lo, hi = -14.0, 14.0
    for _ in range(30):
        mid = (lo + hi) / 2
        value = np.median(apply_view(render * 2 ** mid, lut, low, high) @ metrics.LUMA)
        lo, hi = (mid, hi) if value < target else (lo, mid)
    return (lo + hi) / 2


def load_patches(name, width, height):
    """surface -> mask of the hand-drawn clean areas of this photo (patches.json)."""
    shapes = json.loads(PATCHES.read_text(encoding="utf-8")).get(name, {})
    masks = {}
    for surface, polygons in shapes.items():
        mask = np.zeros((height, width), np.uint8)
        cv2.fillPoly(mask, [np.rint(np.array(p) * width / 960).astype(np.int32) for p in polygons], 1)
        masks[surface] = mask.astype(bool)
    return masks


def compare_colour(scene, view, photo, hdr, lut, view_info, clutter_height, patches):
    low, high = view_info["lutMin"], view_info["lutMax"]
    photo_display = photo[..., ::-1] / 255.0
    index, regions = scene.regions()
    ids = np.where(view.triangle >= 0, index[view.triangle], -1)
    with np.errstate(invalid="ignore"):
        clutter = view.height < clutter_height
    opaque = np.isin(scene.surface[view.triangle], ["wall", "ceiling", "prop", "unknown"])
    reference = (ids >= 0) & ~clutter & opaque & (photo_display.max(-1) < 0.97)
    if reference.sum() < 1000:
        reference = ids >= 0
    if not reference.any():
        raise SystemExit("The model is not visible from this camera")
    exposure = match_exposure(hdr, photo_display, reference, lut, low, high)
    display = np.clip(apply_view(hdr * 2 ** exposure, lut, low, high), 0, 1)
    found = metrics.colour_regions(metrics.to_linear(photo_display), metrics.to_linear(display), ids, regions,
                                   clutter, patches, photo.shape[1] / 960)
    surfaces = {}
    for region in found:
        surfaces.setdefault(region["surface"], []).append(region)
    summary = {}
    for name, rows in sorted(surfaces.items()):
        good = [r for r in rows if r["confidence"] != "low"]  # cluttered samples may show furniture
        summary[name] = {
            "deltaE2000": round(float(np.average([r["deltaE2000"] for r in good],
                                                 weights=[r["usedPixels"] for r in good])), 2) if good else None,
            "usedPixels": sum(r["usedPixels"] for r in good), "regions": rows}
    black = float(np.median(hdr[ids >= 0] @ metrics.LUMA))
    return summary, exposure, np.rint(display[..., ::-1] * 255).astype(np.uint8), black


def parse_arguments(records):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("photos", nargs="+", help="photo names, e.g. p05 p23")
    parser.add_argument("--blend", type=Path, default=ROOT / ".work/room/room.blend")
    parser.add_argument("--mode", choices=["full", "edges"], default="full")
    parser.add_argument("--final", action="store_true", help="slow, higher quality render at photo width")
    parser.add_argument("--samples", type=int, help=f"Cycles samples (default {DRAFT['samples']}, "
                                                    f"{FINAL['samples']} with --final)")
    parser.add_argument("--width", type=int, help=f"render width in pixels (default {DRAFT['width']}, "
                                                  f"{FINAL['width']} with --final); in --mode edges, the image width")
    parser.add_argument("--out", type=Path, default=ROOT / ".work/audit")
    parser.add_argument("--view-transform", help="override the .blend view transform, e.g. Standard or AgX")
    parser.add_argument("--no-denoise", action="store_true")
    parser.add_argument("--clutter-height", type=float, default=1.1,
                        help="surfaces below this height in metres may be hidden by furniture in the photos")
    parser.add_argument("--debug", action="store_true", help="also write pXX-matches.png")
    args = parser.parse_args()
    args.names = [Path(n).stem.lower() for n in args.photos]
    unknown = [n for n in args.names if n not in records]
    if unknown:
        parser.error(f"unknown photos: {', '.join(unknown)}")
    if not args.blend.is_file():
        parser.error(f".blend not found: {args.blend}")
    return args


def render_views(args, temp, cameras, pinholes, quality, on_export):
    """Export the geometry and, in full mode, render every view. Returns the views that timed out."""
    pending, timed_out = list(cameras), []
    while True:
        job = {
            "out": str(temp.resolve()), "render": args.mode == "full", "threads": THREADS,
            "samples": args.samples or quality["samples"], "timeLimit": quality["timeLimit"],
            "draft": not args.final, "denoise": not args.no_denoise, "viewTransform": args.view_transform,
            "cameras": [{"id": n, "position": cameras[n].position.tolist(), "quaternion": cameras[n].quaternion,
                         "focal": pinholes[n].f, "width": pinholes[n].width, "height": pinholes[n].height}
                        for n in pending],
        }
        (temp / "job.json").write_text(json.dumps(job), encoding="utf-8")
        slow = run_blender(args.blend.resolve(), WORKER, [(temp / "job.json").resolve()], args.out / "blender.log",
                           quality["watchdog"], on_export)
        if slow is None:
            return timed_out
        timed_out.append(slow)
        pending = pending[pending.index(slow) + 1:]
        if not pending:
            return timed_out


def measure_edges(args, name, record, scene, room):
    """Write pXX-edges.png and start the report of one photo. Needs only the exported geometry."""
    start = time.perf_counter()
    width = args.width if args.mode == "edges" and args.width else record["width"]
    cam = camera_from_record(record, width)
    pinhole = Pinhole.for_camera(cam)
    photo = load_photo(name, width, record)
    outside = cam.position[2] > 0 or not -room["W"] < cam.position[0] < 0 or cam.position[2] < -room["L"]
    log(f"{name}: edges and alignment at {width}px")
    view = View(scene, cam, pinhole, outside)
    cv2.imwrite(str(args.out / f"{name}-edges.png"), draw_edges(photo, cam, pinhole, view))
    debug = photo.copy() if args.debug else None
    report = {
        "photo": name, "blend": str(args.blend), "mode": args.mode, "size": [cam.width, cam.height],
        "cameraReprojErrorPx": record.get("reprojErrorPx"), "cameraConfidence": record.get("confidence"),
        "alignment": alignment(photo, cam, pinhole, view, args.clutter_height, debug),
    }
    if args.debug:
        cv2.imwrite(str(args.out / f"{name}-matches.png"), debug)
    report["hostSeconds"] = round(time.perf_counter() - start, 2)
    return report, outside


def finish(args, name, record, scene, temp, quality, timed_out, report, outside):
    """Add the colour comparison (full mode) and write pXX.json."""
    start = time.perf_counter()
    line = ""
    if args.mode == "full" and name in timed_out:
        for suffix in ("render", "side"):  # an older image must not pass for this run's
            (args.out / f"{name}-{suffix}.png").unlink(missing_ok=True)
        report["renderTimeout"] = {"limitSeconds": quality["watchdog"], "blenderKilled": True}
        report["warning"] = "no render: the time limit was exceeded and Blender was killed"
        line = " | RENDER TIMED OUT"
    elif args.mode == "full":
        log(f"{name}: colour comparison")
        cam = camera_from_record(record, args.width or quality["width"])
        pinhole = Pinhole.for_camera(cam)
        photo = load_photo(name, cam.width, record)
        view = View(scene, cam, pinhole, outside)
        linear = np.load(temp / f"{name}.npy")
        hdr = cv2.remap(linear, pinhole.map_x, pinhole.map_y, cv2.INTER_LINEAR)
        lut = np.load(temp / "lut.npy")
        view_info = json.loads((temp / "view.json").read_text(encoding="utf-8"))
        surfaces, exposure, render, black = compare_colour(
            scene, view, photo, hdr, lut, view_info, args.clutter_height, load_patches(name, cam.width, cam.height))
        cv2.imwrite(str(args.out / f"{name}-render.png"), render)
        gap = np.full((cam.height, 8, 3), 255, np.uint8)
        cv2.imwrite(str(args.out / f"{name}-side.png"), np.hstack([photo, gap, render]))
        report.update(renderSize=[cam.width, cam.height], quality="final" if args.final else "draft",
                      exposureEV=round(exposure, 3), viewTransform=view_info["viewTransform"],
                      samples=args.samples or quality["samples"],
                      renderSeconds=float((temp / f"{name}.time").read_text()), surfaces=surfaces)
        if black <= 1e-5:
            report["warning"] = "the render is black: the .blend has no light reaching this view"
            log(f"{name}: WARNING {report['warning']}")
        line = " | dE " + " ".join(f"{k}={v['deltaE2000']}" for k, v in surfaces.items())
    report["hostSeconds"] = round(report["hostSeconds"] + time.perf_counter() - start, 2)
    (args.out / f"{name}.json").write_text(json.dumps(report, indent=1, ensure_ascii=False), encoding="utf-8")
    a = report["alignment"]
    log(f"{name}: edges median {a['median']} px, p90 {a['p90']} px "
        f"({a['edgesMeasured']} measured, {a['edgesRejected']} rejected){line}")


def main():
    sys.stdout.reconfigure(line_buffering=True)
    records = load_cameras()
    args = parse_arguments(records)
    args.out.mkdir(parents=True, exist_ok=True)
    quality = FINAL if args.final else DRAFT
    room = json.loads((ROOT / "data/measurements.json").read_text(encoding="utf-8"))["values"]
    cameras, pinholes = {}, {}
    if args.mode == "full":
        log("preparing the render cameras")
        for name in args.names:
            cameras[name] = camera_from_record(records[name], args.width or quality["width"])
            pinholes[name] = Pinhole.for_camera(cameras[name])
    temp = Path(tempfile.mkdtemp(prefix="job-", dir=args.out))
    edges = []

    def analyse_edges():
        scene = Scene(temp)
        return scene, {n: measure_edges(args, n, records[n], scene, room) for n in args.names}

    try:
        with ThreadPoolExecutor(1) as pool:
            def on_export():  # edges are measured while Cycles is still rendering
                if not edges:
                    edges.append(pool.submit(analyse_edges))

            timed_out = render_views(args, temp, cameras, pinholes, quality, on_export)
            scene, reports = edges[0].result()
        for name in args.names:
            finish(args, name, records[name], scene, temp, quality, timed_out, *reports[name])
    finally:
        shutil.rmtree(temp, ignore_errors=True)
    log(f"done: {len(args.names)} photo(s)")
    return 2 if timed_out else 0


if __name__ == "__main__":
    sys.exit(main())
