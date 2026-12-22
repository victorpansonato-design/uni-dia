"""Local space of a stand, so authors never deal with the room.

    u  metres from the left edge, as seen by a visitor in front of the stand (0 .. s.width)
    y  metres up from the floor
    d  metres from the wall towards the visitor (0 .. s.depth)

    b = s.batch("Counter")                 every Batch method (box, tube, sweep, lathe, decal, mesh), points are (u, y, d)
    s.add(b, lightmap=True)                baked light; lightmap=False only for glass and things that shine
    s.paint("walnut", "#5a3a22", rough=.4)                       plain material, private to the stand
    s.picture("wall", "wall.png", glow=0)                        art from assets/event/<id>/; glow > 0 makes it a light source
    s.screen("main", "screen.png", center, (w, h), facing=0, tilt=0)   LED screen or monitor picture, may later play a video
    s.model("industrial_microscope", at=(u, y, d), turn=30, height=.4)  downloaded glTF, scaled to its real height
    s.lamp((u, y, d), aim=(u, y, d), power=30, color="#ffffff", size=.1, angle=50)    spot, only exists in the bake
"""
import math
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[3]
AXES = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1)))     # project (Y up) -> Blender


def rgb(value):
    if isinstance(value, str):
        value = [int(value.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)]
    return value


class Stand:
    def __init__(self, ctx, entry, size):
        self.ctx, self.entry, self.id = ctx, entry, entry["id"]
        self.width, self.depth, self.height = size["width"], size["depth"], size["height"]
        self.header_low, self.accent, self.name = size["headerLow"], entry["accent"], entry["name"]
        self.art = ROOT / "assets/event" / self.id
        left, z = entry["side"] == "left", entry["start"]
        # Left wall: the visitor looks at -X and his right is -Z. Right wall is the mirror case, still a pure rotation.
        x = -ctx.width if left else 0
        u, d, origin = ((0, 0, -1), (1, 0, 0), (x, 0, z)) if left else ((0, 0, 1), (-1, 0, 0), (x, 0, z - self.width))
        project = Matrix(((u[0], 0, d[0], origin[0]), (0, 1, 0, 0), (u[2], 0, d[2], origin[2]), (0, 0, 0, 1)))
        self.matrix = AXES @ project @ AXES.inverted()
        self.objects = []

    def batch(self, name):
        return self.ctx.batch(f"{self.id}-{name}")

    def add(self, item, lightmap=True, surface="prop", emissive=False, reflect=False, screen=None):
        obj = item.object() if hasattr(item, "object") and not isinstance(item, bpy.types.Object) else item
        obj.matrix_world = self.matrix @ obj.matrix_world
        self.ctx.place(obj, surface, self.id if lightmap else None, emissive)
        if not reflect:
            obj["reflect"] = False
        if screen:
            obj["screen"] = screen
        self.objects.append(obj)
        return obj

    def paint(self, name, color, rough=.5, metal=0., glow=0., alpha=1., specular=.5, two_sided=False):
        kw = dict(emission=rgb(color), strength=glow) if glow else {}
        return self.ctx.material(f"{self.id}-{name}", color=rgb(color), roughness=rough, metallic=metal, alpha=alpha,
                                 specular=specular, two_sided=two_sided, **kw)

    def picture(self, name, file, glow=0., rough=.5, alpha=False):
        key = f"{self.id}-{name}"
        if key in self.ctx.cache:
            return self.ctx.cache[key]
        mat = self.ctx.material(key, color=(0, 0, 0) if glow else (255, 255, 255), roughness=rough)
        path = self.art / file
        if not path.exists():
            print(f"WARNING {self.id}: missing art {file}", flush=True)
            return mat
        node, links = self.ctx.image(mat, path, clamp=True), mat.node_tree.links
        shader = mat.node_tree.nodes["Principled BSDF"]
        links.new(node.outputs["Color"], shader.inputs["Emission Color" if glow else "Base Color"])
        if glow:
            shader.inputs["Emission Strength"].default_value = glow
        if alpha:
            links.new(node.outputs["Alpha"], shader.inputs["Alpha"])
        return mat

    def screen(self, name, file, center, size, facing=0, tilt=0, glow=1.6):
        """`facing` turns around the vertical axis and `tilt` leans the top backwards, both in degrees."""
        a, t = math.radians(facing), math.radians(tilt)
        right = np.array([math.cos(a), 0, -math.sin(a)])
        normal = np.array([math.sin(a) * math.cos(t), math.sin(t), math.cos(a) * math.cos(t)])
        b = self.batch(f"screen-{name}").decal(center, right, np.cross(normal, right), self.picture(f"screen-{name}", file, glow),
                                               size)
        return self.add(b, lightmap=False, emissive=True, reflect=True, screen=f"{self.id}-{name}")

    def model(self, name, at, turn=0, height=None, scale=1., lightmap=True, faces=8000):
        """glTF in .work/models/<name>/, one object, base at `at`. `height` in metres wins over `scale`."""
        folder = ROOT / ".work/models" / name
        file = next(iter(sorted([*folder.glob("*.gltf"), *folder.glob("*.glb")])))
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(file))
        new = [o for o in bpy.data.objects if o not in before]
        meshes = [o for o in new if o.type == "MESH"]
        for o in meshes:
            o.data = o.data.copy()
            o.data.transform(o.matrix_world)
            o.parent, o.matrix_world = None, Matrix()
        obj = self.ctx.join(f"{self.id}-{name}", meshes)
        for o in new:
            if o not in meshes:
                bpy.data.objects.remove(o)
        count = sum(len(p.vertices) - 2 for p in obj.data.polygons)
        if count > faces:
            mod = obj.modifiers.new("less", "DECIMATE")
            mod.ratio = faces / count
            with bpy.context.temp_override(active_object=obj, object=obj):
                bpy.ops.object.modifier_apply(modifier="less")
        while len(obj.data.uv_layers) > 1:
            obj.data.uv_layers.remove(obj.data.uv_layers[-1])
        if not obj.data.uv_layers:
            obj.data.uv_layers.new(name="uv")
        obj.data.uv_layers[0].name = "uv"
        co = np.array([v.co for v in obj.data.vertices])
        low, high = co.min(0), co.max(0)
        k = height / (high[2] - low[2]) if height else scale
        base = Matrix.Translation(-Vector(((low[0] + high[0]) / 2, (low[1] + high[1]) / 2, low[2])))
        obj.data.transform(Matrix.Translation(AXES @ Vector(at)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
                           @ Matrix.Scale(k, 4) @ base)
        return self.add(obj, lightmap=lightmap)

    def lamp(self, at, aim, power=30., color="#ffffff", size=.06, angle=55, soft=.6):
        light = bpy.data.lights.new(f"{self.id}-lamp", "SPOT")
        light.energy, light.shadow_soft_size = power, size
        light.color = [((c / 255 + .055) / 1.055) ** 2.4 if c > 10 else c / 3295 for c in rgb(color)]
        light.spot_size, light.spot_blend = math.radians(angle), soft
        obj = bpy.data.objects.new(f"{self.id}-lamp", light)
        at, aim = (AXES @ Vector(p) for p in (at, aim))
        obj.matrix_world = self.matrix @ Matrix.Translation(at) @ (aim - at).to_track_quat("-Z", "Y").to_matrix().to_4x4()
        bpy.context.scene.collection.objects.link(obj)
        return obj
