"""Synthetic reference fixture only. Numbers here are not measurements of Certifica."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, required=True)
parser.add_argument("--width", type=float, default=4)
parser.add_argument("--length", type=float, default=6)
parser.add_argument("--height", type=float, default=3)
args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:])
args.out.mkdir(parents=True, exist_ok=True)
w, l, h = args.width, args.length, args.height
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene["synthetic_fixture"] = True
scene.render.engine = 'CYCLES'
scene.cycles.max_bounces = 8
scene.cycles.diffuse_bounces = 5
scene.cycles.use_denoising = False
scene.world = bpy.data.worlds.new("Sky")
sky = (1.7, 2.1, 2.6, 1.)
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = sky


def material(name, color, roughness=1., specular=0., emission=0.):
    mat = bpy.data.materials.new(name)
    shader = mat.node_tree.nodes.get("Principled BSDF")
    shader.inputs["Base Color"].default_value = (*color, 1.)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Specular IOR Level"].default_value = specular
    shader.inputs["Emission Color"].default_value = (1., 1., 1., 1.)
    shader.inputs["Emission Strength"].default_value = emission
    mat.use_backface_culling = True
    return mat


white = material("White", (.76,) * 3)
orange = material("Orange", (.72, .19, .045))
floor = material("Dark", (.065, .07, .08), .28, .5)
gray = material("18 percent", (.18,) * 3)
lamp = material("Tube", (0.,) * 3, emission=28.)
fabric = material("Fabric", (.75,) * 3)
tree = fabric.node_tree
translucent = tree.nodes.new("ShaderNodeBsdfTranslucent")
translucent.inputs["Color"].default_value = (.66, .66, .66, 1.)
tree.links.new(translucent.outputs[0], tree.nodes["Material Output"].inputs["Surface"])


def panel(name, origin, u, v, mat=white, surface="wall"):
    p, a, b = map(Vector, [origin, u, v])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata([p, p+a, p+a+b, p+b], [], [(0, 1, 2, 3)])
    uv = mesh.uv_layers.new(name="uv")
    for loop, pair in zip(uv.uv, [(0, 0), (a.length, 0), (a.length, b.length), (0, b.length)]):
        loop.vector = pair
    obj = bpy.data.objects.new(name, mesh)
    scene.collection.objects.link(obj)
    mesh.materials.append(mat)
    obj["surface"] = surface
    if mat != fabric:
        obj["lightmap"] = "shell"


X, Y, Z = (w, 0, 0), (0, l, 0), (0, 0, h)
panel("Floor", (-w, 0, 0), X, Y, floor, "floor")
panel("Ceiling", (-w, 0, h), Y, X, white, "ceiling")
panel("Front", (-w, 0, 0), Z, X)
panel("Back", (-w, l, 0), X, Z, orange)
panel("Right", (0, 0, 0), Z, Y)
panel("Left near", (-w, 0, 0), (0, .25*l, 0), Z)
panel("Left far", (-w, .75*l, 0), (0, .25*l, 0), Z)
panel("Sill", (-w, .25*l, 0), (0, .5*l, 0), (0, 0, .25*h))
panel("Lintel", (-w, .25*l, .85*h), (0, .5*l, 0), (0, 0, .15*h))
panel("Window", (-w, .25*l, .25*h), (0, .5*l, 0), (0, 0, .6*h), fabric, "blind")
panel("Card", (-.625*w, .985*l, .35*h), (.25*w, 0, 0), (0, 0, .3*h), gray, "prop")

for x in (-.7*w, -.3*w):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.016*w, depth=.34*l,
                                       location=(x, .62*l, .95*h), rotation=(math.pi/2, 0, 0))
    obj = bpy.context.object
    obj.data.materials.append(lamp)
    obj["emissive"] = True
    obj["surface"] = "prop"

bpy.ops.object.camera_add(location=(-w/2, .08*l, h/2), rotation=(math.pi/2, 0, 0))
scene.camera = cam = bpy.context.object
cam.data.lens = 22
cam.data.sensor_fit = 'HORIZONTAL'
scene.render.resolution_x = 640
scene.render.resolution_y = 400
scene.render.resolution_percentage = 100
fixture = dict(center=[-w/2, h/2, -l/2], boxMin=[-w, 0, -l], boxMax=[0, h, 0],
               sky=sky, width=scene.render.resolution_x, height=scene.render.resolution_y)
(args.out / "fixture.json").write_text(json.dumps(fixture))
bpy.ops.wm.save_as_mainfile(filepath=str(args.out / "test.blend"))
