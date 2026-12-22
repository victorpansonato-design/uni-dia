"""Export a disposable baked scene and check the actual GLB attributes."""
import argparse
import json
import struct
import sys
from pathlib import Path

import bpy

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
model = args.out / "room.glb"
scene = bpy.context.scene
# The web surrogate for the fixture's diffuse transmitter sees a uniform sky.
if scene.get("synthetic_fixture", False):
    mat = bpy.data.materials["Fabric"]
    tree = mat.node_tree
    node = tree.nodes["Principled BSDF"]
    sky = scene.world.node_tree.nodes["Background"].inputs["Color"].default_value
    scale = tree.nodes["Translucent BSDF"].inputs["Color"].default_value
    node.inputs["Emission Color"].default_value = tuple(a*b for a, b in zip(sky, scale))
    node.inputs["Emission Strength"].default_value = 1.
    tree.links.new(node.outputs[0], tree.nodes["Material Output"].inputs["Surface"])

# Fabric that lets light through is a mix in Cycles. The baked atlas already holds the transmitted light
# (the DIFFUSE pass includes the translucent lobe), so glTF only needs the Principled half.
for mat in bpy.data.materials:
    nodes = mat.node_tree.nodes if mat.node_tree else []
    if not scene.get("synthetic_fixture", False) and any(n.type == "BSDF_TRANSLUCENT" for n in nodes):
        principled = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
        output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        mat.node_tree.links.new(principled.outputs[0], output.inputs["Surface"])

bpy.ops.export_scene.gltf(filepath=str(model), export_format="GLB", export_texcoords=True,
                          export_extras=True, export_yup=True, export_animations=False,
                          export_cameras=True, export_lights=False, use_renderable=True)
with model.open("rb") as file:
    file.seek(12)
    length, kind = struct.unpack("<I4s", file.read(8))
    assert kind == b"JSON"
    data = json.loads(file.read(length))
ids = []
for node in data["nodes"]:
    atlas = node.get("extras", {}).get("lightmap")
    if atlas:
        ids.append(atlas)
        for primitive in data["meshes"][node["mesh"]]["primitives"]:
            if not {"TEXCOORD_0", "TEXCOORD_1"} <= primitive["attributes"].keys():
                raise ValueError(f"UV lost on {node['name']}")
expected = [o["lightmap"] for o in scene.objects if o.type == "MESH" and "lightmap" in o]
if not ids or sorted(ids) != sorted(expected):
    raise ValueError("GLB extras lost")
(args.out / "atlases.json").write_text(json.dumps(sorted(set(ids))))
