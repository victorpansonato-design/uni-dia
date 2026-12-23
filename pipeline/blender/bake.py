"""Blender background script. Bake all atlas IDs in a disposable copy."""
import argparse
import math
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np


TINY = .03                                         # metres; screws and the beads of the blind chains
CELL = 4                                           # texels reserved for each tiny part


def tiny_parts(mesh):
    """Number of the loose part of each face, or -1 when the part is large enough for a real unwrap."""
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in mesh.edges:
        a, b = map(root, edge.vertices)
        parent[a] = b
    _, part = np.unique([root(i) for i in range(len(parent))], return_inverse=True)
    co = np.empty(len(parent) * 3)
    mesh.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3)
    low, high = np.full((part.max() + 1, 3), np.inf), np.full((part.max() + 1, 3), -np.inf)
    np.minimum.at(low, part, co)
    np.maximum.at(high, part, co)
    small = np.linalg.norm(high - low, axis=1) < TINY
    number = np.where(small, small.cumsum() - 1, -1)
    return number[part[[face.vertices[0] for face in mesh.polygons]]], int(small.sum())


def cells(mesh, number, first, size):
    """All faces of a tiny part share one small square: one light value is all the eye can tell apart."""
    uv = {}
    for face, part in zip(mesh.polygons, number):
        if part < 0:
            continue
        row, column = divmod(first + part, size // CELL)
        n = face.loop_total
        for k in range(n):
            angle = 2 * math.pi * k / n + math.pi / 4
            uv[face.loop_start + k] = ((column + .5) * CELL + 1.35 * math.cos(angle),
                                       (row + .5) * CELL + 1.35 * math.sin(angle))
    return uv


def prepare_uv(objects, size, padding):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        if obj.modifiers or obj.data.users > 1:
            bpy.ops.object.convert(target="MESH")
        obj.select_set(False)
        if min(obj.scale) <= 0:
            raise ValueError(f"Apply mirrored transforms first: {obj.name}")
        mesh = obj.data
        if not mesh.uv_layers or len(mesh.uv_layers) > 2:
            raise ValueError(f"Expected material UV first: {obj.name}")
        if len(mesh.uv_layers) == 1:
            mesh.uv_layers.new(name="uv1")
        if mesh.uv_layers[0].name == 'uv1':
            raise ValueError(f"Reserve uv1 for baked lighting: {obj.name}")
        mesh.uv_layers.active_index = 1
        mesh.uv_layers[0].active_render = True

    tiny, count = [], 0
    for obj in objects:
        number, found = tiny_parts(obj.data)
        tiny.append((number, count))
        count += found
        obj.data.polygons.foreach_set("select", number < 0)
        obj.select_set(True)
    strip = math.ceil(count / (size // CELL)) * CELL / size
    print(f'Unwrap, {count} tiny parts in {strip:.1%} of the atlas', flush=True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True, isolate_users=True)
    bpy.context.tool_settings.mesh_select_mode = (False, False, True)
    bpy.ops.object.mode_set(mode="EDIT")
    print('Project', flush=True)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001, correct_aspect=False)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    print('Pack', flush=True)
    bpy.ops.uv.pack_islands(margin_method="FRACTION", margin=padding / size, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    # Thousands of small charts plus their margins can exceed the square. Shrink the whole layout to fit.
    layers = [obj.data.uv_layers[1] for obj in objects]
    charts = [np.empty(len(layer.uv)*2, dtype=np.float32) for layer in layers]
    for layer, coords in zip(layers, charts):
        layer.uv.foreach_get("vector", coords)
    normal = [np.repeat(number < 0, [face.loop_total for face in obj.data.polygons])
              for obj, (number, _) in zip(objects, tiny)]
    top = max(coords.reshape(-1, 2)[keep].max(initial=0) for coords, keep in zip(charts, normal)) / (1 - strip)
    print(f"Atlas extent {top:.3f}, margin {padding / max(top, 1):.1f} px", flush=True)
    if padding / max(top, 1) < 1.5:
        raise ValueError(f"Too many charts for {size} px")
    for obj, layer, coords, (number, first) in zip(objects, layers, charts, tiny):
        coords /= max(top, 1) * 1.00001
        coords[1::2] += strip
        for loop, (u, v) in cells(obj.data, number, first, size).items():
            coords[2*loop:2*loop+2] = u / size, v / size
        layer.uv.foreach_set("vector", coords)
        if not np.isfinite(coords).all() or coords.min() < -1e-5 or coords.max() > 1.00001:
            raise ValueError(f"Atlas overflow: {obj.name}")
        layer.name = "uv1"


def geometry(atlas, objects, out, size):
    """Position and normal of every texel, for the filter that crosses chart edges. Expects the target active."""
    scene = bpy.context.scene
    turn = objects[0].matrix_world.to_quaternion()
    for obj in objects:
        # Normals come in object space, which only has to be the same for the whole atlas.
        if obj.matrix_world.to_quaternion().rotation_difference(turn).angle % (2 * math.pi) > 1e-3:
            raise ValueError(f"Mixed rotations in one atlas: {obj.name}")
    node = objects[0].material_slots[0].material.node_tree.nodes.active
    image, samples = node.image, scene.cycles.samples
    scene.cycles.samples = 1
    for kind in ("POSITION", "NORMAL"):
        bpy.ops.object.bake(type=kind, normal_space="OBJECT", use_clear=True, margin=0, uv_layer="uv1")
        rgba = np.empty((size, size, 4), dtype=np.float32)
        image.pixels.foreach_get(rgba.ravel())
        np.save(out / f"{atlas}.{kind.lower()}.npy", rgba[::-1, :, :3] * (2 if kind == "NORMAL" else 1) - (kind == "NORMAL"))
    scene.cycles.samples = samples


def bake(atlas, objects, args):
    share = dict(item.split("=") for item in args.scale.split(",") if item)
    size = max(256, int(args.size * float(share.get(atlas, 1))))
    if size.bit_count() != 1:
        raise ValueError(f"Atlas size must be a power of two: {atlas} {size}")
    image = bpy.data.images.new(atlas, width=size, height=size, float_buffer=True, alpha=True)
    image.generated_color = (0., 0., 0., 0.)
    image.colorspace_settings.name = "Linear Rec.709"
    mats = {slot.material for obj in objects for slot in obj.material_slots}
    if not mats or None in mats or any(not obj.material_slots for obj in objects):
        raise ValueError(f"Missing material for {atlas}")
    targets = []
    for mat in mats:
        nodes = mat.node_tree.nodes
        old = nodes.active
        node = nodes.new("ShaderNodeTexImage")
        node.image = image
        nodes.active = node
        targets.append((nodes, old, node))
    # Blender stretches UVs by the aspect of each active image, so unwrap only after the square target is active.
    # Small parts fill the atlas with margins, so they get the least that bilinear filtering allows.
    small = sum(len(obj.data.polygons) for obj in objects) > 1200
    prepare_uv(objects, size, args.padding or (2 if small else max(4, size // 256)))
    start = time.perf_counter()
    print('Start bake', flush=True)
    result = bpy.ops.object.bake(type="DIFFUSE", pass_filter={"DIRECT", "INDIRECT"},
                                 use_clear=True, margin=0, uv_layer="uv1")
    if "FINISHED" not in result:
        raise RuntimeError(f"Bake failed: {atlas}")
    rgba = np.empty((size, size, 4), dtype=np.float32)
    image.pixels.foreach_get(rgba.ravel())
    valid = rgba[:, :, 3] > .5
    print(f"BAKE {atlas}: {time.perf_counter()-start:.3f}s, {valid.sum()} texels", flush=True)
    if not valid.any() or valid.all() or not np.isfinite(rgba).all() or rgba[:, :, :3].max() <= 0:
        raise ValueError("Blank, invalid or unmasked atlas")
    np.save(args.out / (atlas + ".mask.npy"), valid[::-1])
    scene = bpy.context.scene
    fmt = scene.render.image_settings
    fmt.file_format = 'OPEN_EXR'
    fmt.color_depth = '16'
    fmt.color_mode = 'RGB'
    fmt.exr_codec = 'ZIP'
    image.save_render(str(args.out / (atlas + ".exr")), scene=scene)
    geometry(atlas, objects, args.out, size)
    for nodes, old, node in targets:
        nodes.remove(node)
        nodes.active = old
    bpy.data.images.remove(image)
    for obj in objects:
        obj.data.uv_layers.active_index = 0


def use_gpu():
    """Cycles on the graphics chip when there is one: about four times the speed of the processor on the notebook of the project."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = kind
        except TypeError:
            continue
        prefs.refresh_devices()
        if any(d.type == kind for d in prefs.devices):
            for d in prefs.devices:
                d.use = d.type == kind
            bpy.context.scene.cycles.device = "GPU"
            print("Device", kind, flush=True)
            return
    print("Device CPU", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--samples", type=int, required=True)
    parser.add_argument("--padding", type=int)
    parser.add_argument("--scale", default="", help="Atlas size relative to --size, e.g. corridor=0.25,props=0.5")
    parser.add_argument("--gpu", action="store_true")
    parser.add_argument("--rays", default="", help="Samples relative to --samples, e.g. solid=2,plant=0.5")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_denoising = False
    groups = {}
    for obj in scene.objects:
        if obj.type == "MESH" and "lightmap" in obj:
            key = obj["lightmap"]
            if not re.fullmatch(r"[a-zA-Z0-9_-]+", key) or key == "probe":
                raise ValueError(f"Invalid atlas: {key}")
            groups.setdefault(key, []).append(obj)
    if not groups:
        raise ValueError("Missing object property 'lightmap'")
    if args.gpu:
        use_gpu()
    rays = dict(item.split("=") for item in args.rays.split(",") if item)
    for atlas, objects in groups.items():
        scene.cycles.samples = max(1, round(args.samples * float(rays.get(atlas, 1))))
        bake(atlas, objects, args)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "baked.blend"))


if __name__ == "__main__":
    main()
