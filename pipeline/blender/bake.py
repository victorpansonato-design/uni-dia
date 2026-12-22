"""Blender background script. Bake all atlas IDs in a disposable copy."""
import argparse
import math
import re
import sys
import time
from pathlib import Path

import bpy
import numpy as np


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

    for obj in objects:
        obj.select_set(True)
    print('Unwrap', flush=True)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True, isolate_users=True)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    print('Project', flush=True)
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=.001)
    bpy.ops.uv.select_all(action='SELECT')
    bpy.ops.uv.average_islands_scale()
    print('Pack', flush=True)
    bpy.ops.uv.pack_islands(margin_method="FRACTION", margin=padding / size, shape_method="AABB")
    bpy.ops.object.mode_set(mode="OBJECT")
    for obj in objects:
        uv = obj.data.uv_layers[1].uv
        coords = np.empty(len(uv)*2, dtype=np.float32)
        uv.foreach_get("vector", coords)
        if not np.isfinite(coords).all() or coords.min() < -1e-5 or coords.max() > 1.00001:
            raise ValueError(f"Atlas overflow: {obj.name}")
        obj.data.uv_layers[1].name = "uv1"


def bake(atlas, objects, args):
    size = args.size
    prepare_uv(objects, size, args.padding or max(4, size // 128))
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
    for nodes, old, node in targets:
        nodes.remove(node)
        nodes.active = old
    bpy.data.images.remove(image)
    for obj in objects:
        obj.data.uv_layers.active_index = 0


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--size", type=int, required=True)
    parser.add_argument("--samples", type=int, required=True)
    parser.add_argument("--padding", type=int)
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
    args.out.mkdir(parents=True, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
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
    for atlas, objects in groups.items():
        bake(atlas, objects, args)
    bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "baked.blend"))


if __name__ == "__main__":
    main()
