"""Check that the render path and the rasterizer agree with the camera formula to better than 0.5 px.

tools/venv-sfm/Scripts/python.exe pipeline/audit/selftest.py

200 points spread over whole frames (corners included) become small emissive spheres. Each is rendered
by Cycles through the same camera setup and resampling used by compare.py, its centroid is measured in
the final distorted image, and compared with the RADIAL formula. Also checks dE2000 on a published pair.
"""
import json
import shutil
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np

import metrics
import raster
from camera import ROOT, Pinhole, camera_from_record, load_cameras
from compare import WORKER, run_blender

PHOTOS = ["p05", "p23", "p02", "p28"]  # both lens groups: wide (~508 px focal) and normal (~890 px)
PER_PHOTO = 50
RADIUS_PX = 5.0

SCENE_SCRIPT = """
import json, sys
import bpy, bmesh
points = json.load(open(sys.argv[-2]))
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
mat = bpy.data.materials.new('dot')
mat.use_nodes = True
tree = mat.node_tree
emission = tree.nodes.new('ShaderNodeEmission')
tree.links.new(emission.outputs[0], tree.nodes['Material Output'].inputs['Surface'])
scene.world = bpy.data.worlds.new('black')
scene.world.use_nodes = True
scene.world.node_tree.nodes['Background'].inputs['Color'].default_value = (0, 0, 0, 1)
sphere = bmesh.new()
bmesh.ops.create_icosphere(sphere, subdivisions=3, radius=1)
mesh = bpy.data.meshes.new('dot')
sphere.to_mesh(mesh)
mesh.materials.append(mat)
for i, (x, y, z, radius) in enumerate(points):
    obj = bpy.data.objects.new(f'dot{i}', mesh)
    scene.collection.objects.link(obj)
    obj.location = (x, -z, y)
    obj.scale = (radius,) * 3
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
"""


def sample_points(cam, rng):
    """A jittered 5x10 grid of pixels, edges and corners included, at random depths."""
    margin = 14
    xs = np.linspace(margin, cam.width - margin, 5)
    ys = np.linspace(margin, cam.height - margin, 10)
    uv = np.stack(np.meshgrid(xs, ys), -1).reshape(-1, 2)
    inner = (uv > margin + 1) & (uv < [cam.width - margin - 1, cam.height - margin - 1])
    uv = uv + rng.uniform(-6, 6, uv.shape) * inner
    xy = cam.undistort(uv)
    z = rng.uniform(1.0, 12.0, len(uv))
    return cam.world(np.concatenate([xy, np.ones((len(xy), 1))], 1) * z[:, None]), RADIUS_PX * z / cam.f


def centroid(image, at):
    """Intensity centroid in a window around the expected position (continuous pixel coordinates)."""
    half = 10
    x0, y0 = np.maximum(np.floor(at).astype(int) - half, 0)
    patch = image[y0:int(at[1]) + half + 1, x0:int(at[0]) + half + 1]
    total = patch.sum()
    if total < 1:
        return None
    gy, gx = np.mgrid[0:patch.shape[0], 0:patch.shape[1]]
    return np.array([(patch * gx).sum(), (patch * gy).sum()]) / total + [x0 + 0.5, y0 + 0.5]


def check_delta_e():
    value = metrics.delta_e2000([50, 2.6772, -79.7751], [50, 0, -82.7485])  # Sharma et al., pair 1
    assert abs(value - 2.0425) < 1e-3, value


def main():
    check_delta_e()
    out = ROOT / ".work/audit"
    out.mkdir(parents=True, exist_ok=True)
    records = load_cameras()
    rng = np.random.default_rng(7)
    render_errors, raster_errors, per_photo = [], [], {}
    for name in PHOTOS:
        temp = Path(tempfile.mkdtemp(prefix="selftest-", dir=out))
        cam = camera_from_record(records[name], records[name]["width"])
        pinhole = Pinhole.for_camera(cam)
        points, radii = sample_points(cam, rng)
        (temp / "points.json").write_text(json.dumps(np.column_stack([points, radii]).tolist()))
        (temp / "scene.py").write_text(SCENE_SCRIPT)
        blend = (temp / "dots.blend").resolve()
        run_blender(None, temp / "scene.py", [(temp / "points.json").resolve(), blend], out / "selftest.log")
        job = {"out": str(temp.resolve()), "render": True, "samples": 16, "threads": 4, "denoise": False,
               "viewTransform": "Standard",
               "cameras": [{"id": name, "position": cam.position.tolist(), "quaternion": cam.quaternion,
                            "focal": pinhole.f, "width": pinhole.width, "height": pinhole.height}]}
        (temp / "job.json").write_text(json.dumps(job))
        run_blender(blend, WORKER, [(temp / "job.json").resolve()], out / "selftest.log")

        linear = np.load(temp / f"{name}.npy")
        image = cv2.remap(linear, pinhole.map_x, pinhole.map_y, cv2.INTER_LINEAR)[..., 1].astype(float)
        triangles = np.load(temp / "geometry.npz")["triangles"]
        tbuf, _ = raster.rasterize(cam.view(triangles), pinhole.f, pinhole.width, pinhole.height)
        mask = cv2.remap((tbuf >= 0).astype(np.float32), pinhole.map_x, pinhole.map_y, cv2.INTER_LINEAR)

        expected = cam.project(points)
        errors = []
        for at in expected:
            for source, bucket in ((image, render_errors), (mask.astype(float), raster_errors)):
                found = centroid(source, at)
                if found is None:
                    raise SystemExit(f"{name}: point expected at {at.round(1)} was not drawn")
                bucket.append(np.linalg.norm(found - at))
            errors.append(render_errors[-1])
        per_photo[name] = round(float(max(errors)), 3)
        shutil.rmtree(temp, ignore_errors=True)

    report = {"points": len(render_errors), "perPhotoRenderMaxPx": per_photo}
    for label, values in (("render", render_errors), ("rasterizer", raster_errors)):
        report[label] = {"meanPx": round(float(np.mean(values)), 3), "maxPx": round(float(np.max(values)), 3)}
    (out / "selftest.json").write_text(json.dumps(report, indent=1))
    print(json.dumps(report))
    if max(report["render"]["maxPx"], report["rasterizer"]["maxPx"]) >= 0.5:
        sys.exit("FAILED: error of 0.5 px or more")
    print("OK")


if __name__ == "__main__":
    main()
