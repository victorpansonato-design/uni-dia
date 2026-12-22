"""Runs inside Blender: exports the visible triangles and renders the requested pinhole views.

blender -b --factory-startup FILE.blend --python blender_worker.py -- job.json
Everything leaves in the project frame (Y up); Blender is Z up: (x, y, z)_project -> (x, -z, y)_blender.
"""
import json
import sys
import time
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

LUT_SIZE, LUT_MIN, LUT_MAX = 49, -12.0, 7.0
STARTED = time.perf_counter()


def say(text):
    """Progress line that compare.py echoes; "begin X" / "end X" also arm its watchdog."""
    print(f"AUDIT {text}", flush=True)


def export_geometry(out):
    depsgraph = bpy.context.evaluated_depsgraph_get()
    triangles, tri_object, tri_material = [], [], []
    objects, materials, material_index = [], [], {}
    for instance in depsgraph.object_instances:
        obj = instance.object
        original = obj.original
        if obj.type not in {"MESH", "CURVE", "SURFACE", "FONT", "META"} or not instance.show_self:
            continue
        if original.hide_render or (original.users_collection
                                    and all(c.hide_render for c in original.users_collection)):
            continue
        mesh = obj.to_mesh()
        mesh.calc_loop_triangles()
        count = len(mesh.loop_triangles)
        if count:
            coords = np.empty(len(mesh.vertices) * 3, np.float32)
            mesh.vertices.foreach_get("co", coords)
            coords = coords.reshape(-1, 3).astype(np.float64)
            world = np.array(instance.matrix_world)
            coords = coords @ world[:3, :3].T + world[:3, 3]
            corners = np.empty(count * 3, np.int32)
            mesh.loop_triangles.foreach_get("vertices", corners)
            slots = np.empty(count, np.int32)
            mesh.loop_triangles.foreach_get("material_index", slots)
            names = [s.material.name if s.material else "" for s in obj.material_slots] or [""]
            lookup = []
            for name in names:
                if name not in material_index:
                    material_index[name] = len(materials)
                    materials.append(name)
                lookup.append(material_index[name])
            tri = coords[corners].reshape(-1, 3, 3)
            triangles.append(tri[..., [0, 2, 1]] * [1, 1, -1])
            tri_object.append(np.full(count, len(objects)))
            tri_material.append(np.array(lookup)[np.minimum(slots, len(lookup) - 1)])
            objects.append({
                "name": original.name,
                "surface": str(original.get("surface", "")),
                "lightmap": str(original.get("lightmap", "")),
                "emissive": bool(original.get("emissive", False)),
                "collections": [c.name for c in original.users_collection],
            })
        obj.to_mesh_clear()
    if not triangles:
        raise SystemExit("The .blend has no renderable geometry")
    np.savez(out / "geometry.npz", triangles=np.concatenate(triangles),
             object=np.concatenate(tri_object), material=np.concatenate(tri_material))
    (out / "geometry.json").write_text(json.dumps({"objects": objects, "materials": materials}), encoding="utf-8")


def set_camera(scene, data, spec):
    """spec: project-frame position and three.js quaternion [x,y,z,w]; focal and size in pinhole pixels."""
    to_blender = Matrix(((1, 0, 0), (0, 0, -1), (0, 1, 0)))
    x, y, z, w = spec["quaternion"]
    matrix = (to_blender @ Quaternion((w, x, y, z)).to_matrix()).to_4x4()
    matrix.translation = to_blender @ Vector(spec["position"])
    scene.camera.matrix_world = matrix
    data.type = "PERSP"
    data.sensor_fit = "HORIZONTAL"
    data.sensor_width = 36
    data.lens = spec["focal"] * 36 / spec["width"]
    data.shift_x = data.shift_y = 0
    data.clip_start, data.clip_end = 0.02, 500
    scene.render.resolution_x = spec["width"]
    scene.render.resolution_y = spec["height"]
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1


def read_pixels(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    width, height = image.size
    pixels = np.empty(width * height * 4, np.float32)
    image.pixels.foreach_get(pixels)
    bpy.data.images.remove(image)
    return pixels.reshape(height, width, 4)[::-1, :, :3]


def view_lut(scene, out):
    """Sample the scene view transform so the host can apply it with any exposure."""
    steps = 2.0 ** np.linspace(LUT_MIN, LUT_MAX, LUT_SIZE)
    r, g, b = np.meshgrid(steps, steps, steps, indexing="ij")
    side = int(np.ceil(LUT_SIZE ** 1.5))
    rgba = np.ones((side * side, 4), np.float32)
    rgba[:LUT_SIZE ** 3, :3] = np.stack([r, g, b], -1).reshape(-1, 3)
    image = bpy.data.images.new("audit_lut", side, side, alpha=True, float_buffer=True)
    image.pixels.foreach_set(rgba.ravel())
    settings = scene.render.image_settings
    settings.file_format, settings.color_mode, settings.color_depth = "PNG", "RGB", "16"
    scene.view_settings.exposure = 0
    scene.render.dither_intensity = 0
    path = out / "lut.png"
    image.save_render(str(path), scene=scene)
    bpy.data.images.remove(image)
    loaded = bpy.data.images.load(str(path), check_existing=False)
    loaded.colorspace_settings.name = "Non-Color"
    pixels = np.empty(side * side * 4, np.float32)
    loaded.pixels.foreach_get(pixels)
    np.save(out / "lut.npy", pixels.reshape(-1, 4)[:LUT_SIZE ** 3, :3].reshape(LUT_SIZE, LUT_SIZE, LUT_SIZE, 3))


def main():
    job = json.loads(Path(sys.argv[sys.argv.index("--") + 1]).read_text(encoding="utf-8"))
    out = Path(job["out"])
    scene = bpy.context.scene
    say(f"blend loaded, exporting geometry")
    export_geometry(out)
    say(f"geometry exported ({time.perf_counter() - STARTED:.1f}s in the script)")
    if not job["render"]:
        return
    data = bpy.data.cameras.new("audit")
    camera = bpy.data.objects.new("audit", data)
    scene.collection.objects.link(camera)
    scene.camera = camera
    render = scene.render
    render.engine = "CYCLES"
    render.threads_mode, render.threads = "FIXED", job["threads"]
    render.use_compositing = render.use_sequencer = False
    render.use_border = False
    render.use_motion_blur = False
    render.film_transparent = False
    render.use_persistent_data = True
    cycles = scene.cycles
    cycles.device = "CPU"
    cycles.samples = job["samples"]
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.02
    cycles.time_limit = job.get("timeLimit", 0)
    cycles.use_denoising = job["denoise"]
    if job["denoise"]:
        cycles.denoiser = "OPENIMAGEDENOISE"
    if job.get("draft"):
        cycles.max_bounces = 6
        cycles.diffuse_bounces = 4
        cycles.glossy_bounces = 4
        cycles.transmission_bounces = 6
        cycles.transparent_max_bounces = 8
        cycles.volume_bounces = 0
        cycles.caustics_reflective = cycles.caustics_refractive = False
        cycles.denoising_quality = cycles.denoising_prefilter = "FAST"
    if job.get("viewTransform"):
        scene.view_settings.view_transform = job["viewTransform"]
        scene.view_settings.look = "None"
    # Before any render, so it exists even if a slow view gets Blender killed.
    view_lut(scene, out)
    (out / "view.json").write_text(json.dumps({
        "viewTransform": scene.view_settings.view_transform, "look": scene.view_settings.look,
        "lutMin": LUT_MIN, "lutMax": LUT_MAX}), encoding="utf-8")
    say("view transform sampled")
    for spec in job["cameras"]:
        say(f"begin {spec['id']}")
        start = time.perf_counter()
        set_camera(scene, data, spec)
        settings = render.image_settings
        settings.media_type = "IMAGE"
        settings.file_format, settings.color_mode, settings.color_depth = "OPEN_EXR", "RGB", "32"
        render.filepath = str(out / f"{spec['id']}.exr")
        bpy.ops.render.render(write_still=True)
        np.save(out / f"{spec['id']}.npy", read_pixels(out / f"{spec['id']}.exr"))
        (out / f"{spec['id']}.time").write_text(f"{time.perf_counter() - start:.2f}")
        say(f"end {spec['id']}")


main()
