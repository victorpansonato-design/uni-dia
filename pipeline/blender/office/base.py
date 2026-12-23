"""Common ground of the office modules: materials by name, a mesh kit, and placing of finished pieces.

Project metres, Y up, the same axes as the application. Pieces are modelled at the origin, standing on y = 0, with the front
towards +z and the piece's right hand (as seen by who looks at its front) towards +x.

    kit = Kit(ctx, "chair")
    kit.box(center, size, "oak", bevel=.004)        chamfered box          kit.tube / sweep / lathe / quad / decal
    kit.block / prism / plate / skin / cable        rounded shapes, see pipeline/blender/room/parts.py and room/context.py
    ctx.piece(kit)                                  -> bpy object, welded, with uv in place
"""
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent))
from room import parts                              # noqa: E402
from room.context import Batch, linear              # noqa: E402

TEXTURES = ROOT / "assets/office/textures"
# name: sRGB colour or texture file, roughness, metalness, extras. `tile` is the size in metres of one texture repeat.
MATERIALS = {
    "plaster": dict(color="#f3eee6", rough=.85), "ceiling-paint": dict(color="#f7f4ef", rough=.9),
    "skirting": dict(color="#f5f3ef", rough=.45), "navy-paint": dict(color="#2e3a58", rough=.7),
    "navy": dict(color="#2e3a58", rough=.42), "navy-dark": dict(color="#131d3a", rough=.6),
    "vinyl": dict(texture="vinyl", tile=1.7, rough=.36), "oak": dict(texture="oak", tile=1., rough=.48),
    "oak-h": dict(texture="oak-h", tile=1., rough=.48), "oak-shade": dict(color="#6f5538", rough=.8),
    "fabric-grey": dict(texture="fabric-grey", tile=.55, rough=.95), "fabric-navy": dict(texture="fabric-navy", tile=.55, rough=.95),
    "brickwork": dict(texture="brickwork", tile=(2.0007, 2.805), rough=.4), "tile": dict(texture="tile", tile=.3, rough=.15),
    "white": dict(color="#f4f4f2", rough=.3), "white-matt": dict(color="#efefec", rough=.6), "ceramic": dict(color="#f1efea", rough=.35),
    "grey": dict(color="#8b8e93", rough=.5), "graphite": dict(color="#3b3f45", rough=.5), "charcoal": dict(color="#23262b", rough=.5),
    "black": dict(color="#141517", rough=.45), "black-gloss": dict(color="#0c0d0f", rough=.12), "rubber": dict(color="#1b1c1e", rough=.8),
    "mesh-black": dict(color="#17181b", rough=.8, two_sided=True), "steel": dict(color="#c4c7ca", rough=.28, metal=1),
    "chrome": dict(color="#dcdee0", rough=.1, metal=1), "leaf": dict(color="#5f9038", rough=.5, two_sided=True),
    "leaf-dark": dict(color="#41702b", rough=.5, two_sided=True), "stem": dict(color="#8f9a4e", rough=.6), "soil": dict(color="#3a2c22", rough=1),
    "yellow": dict(color="#cfa127", rough=.6), "blue-strip": dict(color="#21409a", rough=.35), "sign-white": dict(color="#fafafa", rough=.6),
}


def rgb(value):
    return [int(value[i:i + 2], 16) for i in (1, 3, 5)]


class Office:
    """What Batch needs from a context, plus the plan and the list of finished objects."""

    def __init__(self):
        self.plan = json.loads((ROOT / "data/office.plan.json").read_text(encoding="utf8"))
        self.cache, self.objects, self.groups = {}, [], {}

    def tile(self, name):
        return MATERIALS.get(name, {}).get("tile", 1.)

    def material(self, name, **given):
        """By name from MATERIALS, or a new one: color="#rrggbb", rough, metal, emission="#rrggbb", strength, picture=path, alpha."""
        if name in self.cache:
            return self.cache[name]
        look = {**MATERIALS.get(name, {}), **given}
        if not look:
            raise KeyError(f"unknown material {name}")
        mat = self.cache[name] = bpy.data.materials.new(name)
        mat.use_backface_culling = not look.get("two_sided")
        inp, links = mat.node_tree.nodes["Principled BSDF"].inputs, mat.node_tree.links
        inp["Base Color"].default_value = (*linear(rgb(look.get("color", "#cccccc"))), 1)
        inp["Roughness"].default_value, inp["Metallic"].default_value = look.get("rough", .5), look.get("metal", 0)
        inp["Alpha"].default_value = look.get("alpha", 1)
        picture = look.get("picture") or (TEXTURES / f"{look['texture']}.jpg" if "texture" in look else None)
        if "emission" in look:
            inp["Emission Color"].default_value = (*linear(rgb(look["emission"])), 1)
            inp["Emission Strength"].default_value = look.get("strength", 1)
        if picture:
            node = mat.node_tree.nodes.new("ShaderNodeTexImage")
            node.image = bpy.data.images.load(str(picture), check_existing=True)
            if "strength" in look and "emission" not in look:
                inp["Base Color"].default_value = (0, 0, 0, 1)
                inp["Emission Strength"].default_value = look["strength"]
                links.new(node.outputs["Color"], inp["Emission Color"])
            else:
                links.new(node.outputs["Color"], inp["Base Color"])
            if look.get("cut"):
                links.new(node.outputs["Alpha"], inp["Alpha"])
        return mat

    def piece(self, kit):
        return kit.object()

    def place(self, piece, group, at=(0, 0, 0), yaw=0, surface="prop"):
        """Put a copy of a piece where the plan says: `yaw` in degrees about the vertical, front at +z of the plan turning towards +x."""
        a, at = math.radians(180 - yaw), (at[0], at[1], -at[2])                    # plan to room: the plan is drawn mirrored
        turn = Matrix(((math.cos(a), -math.sin(a), 0, at[0]), (math.sin(a), math.cos(a), 0, -at[2]), (0, 0, 1, at[1]), (0, 0, 0, 1)))
        mesh = piece.data.copy()
        mesh.transform(turn)
        self.groups.setdefault((group, surface), []).append(bpy.data.objects.new(f"{piece.name}-{group}", mesh))

    def settle(self, kit, group, surface="prop"):
        """Architecture, already drawn in its place."""
        self.groups.setdefault((group, surface), []).append(kit.object())

    def finish(self):
        """One object for each lightmap and surface: few draw calls."""
        scene = bpy.context.scene.collection
        for (group, surface), found in self.groups.items():
            for obj in found:
                scene.objects.link(obj)
            first = found[0]
            if len(found) > 1:
                with bpy.context.temp_override(active_object=first, object=first, selected_objects=found, selected_editable_objects=found):
                    bpy.ops.object.join()
            first.name = first.data.name = f"{group}-{surface}"
            first["surface"], first["lightmap"] = surface, group
            self.objects.append(first)
        self.groups = {}


class Kit(parts.Kit):
    """Batch with the rounded shapes of the room objects. Paint names are the materials above; nothing is culled."""

    def __init__(self, ctx, name):
        Batch.__init__(self, ctx, name)
        self.rects = {}

    def object(self, name=None):
        kept, parts.seen = parts.seen, lambda points, normals, ctx: np.ones(len(points), bool)
        try:
            return super().object(name)
        finally:
            parts.seen = kept


class RoomKit(Kit):
    """Kit drawn in plan coordinates. The plan is the mirror image of the room, so the finished mesh is turned over along z.
    Pictures with a reading direction must be drawn mirrored; loose pieces go through Office.place, which only moves them."""

    def object(self, name=None):
        uvs, order, start = np.vstack(self.uvs), [], 0
        for face in self.faces:
            order.extend(range(start + len(face) - 1, start - 1, -1))
            start += len(face)
        self.faces, self.uvs = [face[::-1] for face in self.faces], [uvs[order]]
        self.verts, self.normals = ([v * (1, 1, -1) for v in stack] for stack in (self.verts, self.normals))
        return super().object(name)
