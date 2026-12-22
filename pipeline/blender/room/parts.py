"""Shared parts of the object modules: one packed atlas for every small colour, and a Batch that builds rounded shapes.

The atlas holds the artwork of assets/graphics, flat swatches and small patterns, with roughness and metalness in a second
image, so a whole module costs one draw call. Paint names are the keys of PAINT and PATTERN plus the artwork names.
Sizes come from objects.json: [value, source]. Sources starting with "product" are standard sizes and ignore the room scale.
"""
import json
import math
from pathlib import Path

import bpy
import numpy as np

from .context import Batch, unit

HERE = Path(__file__).parent
SIZE = 2048
CELL = 32
# name: (sRGB, roughness, metalness). Read from p02 p13 p16 p29 p32 p33 p36 against the white wall, not raw samples.
PAINT = {
    "chrome": ((206, 202, 194), .07, 1), "steel": ((150, 150, 148), .38, 1), "zinc": ((132, 133, 133), .42, .8),
    "glass-edge": ((92, 128, 118), .12, 0), "glass-back": ((150, 172, 166), .5, 0),
    "plastic": ((217, 219, 218), .28, 0), "plastic-side": ((199, 201, 202), .38, 0), "vane": ((206, 208, 207), .22, 0),
    "socket": ((228, 226, 220), .3, 0), "socket-well": ((205, 200, 188), .4, 0), "cream": ((204, 197, 176), .45, 0),
    "toggle": ((206, 200, 130), .4, 0), "switch-face": ((44, 44, 46), .5, 0),
    "shelf": ((236, 236, 231), .42, 0), "shelf-edge": ((214, 210, 198), .55, 0), "paint-white": ((226, 229, 230), .4, 0),
    "cage": ((180, 185, 186), .38, 0), "cage-in": ((170, 175, 177), .5, 0), "projector": ((214, 215, 212), .4, 0),
    "cabinet": ((228, 234, 236), .3, 0), "cabinet-side": ((188, 180, 174), .45, 0),
    "black": ((22, 22, 24), .42, 0), "black-gloss": ((14, 14, 16), .16, 0), "dark": ((9, 9, 10), .8, 0),
    "rubber": ((26, 26, 28), .5, 0), "graphite": ((49, 49, 51), .52, 0), "graphite-side": ((30, 31, 33), .45, 0),
    "speaker": ((32, 33, 38), .55, 0), "speaker-cloth": ((36, 37, 43), .75, 0), "logo": ((196, 197, 196), .4, 0), "print": ((78, 80, 84), .5, 0),
    "remote": ((238, 236, 226), .4, 0), "key-white": ((222, 223, 219), .45, 0), "key-green": ((168, 193, 128), .5, 0),
    "key-grey": ((120, 124, 124), .5, 0), "lcd": ((112, 122, 120), .2, 0), "lcd-frame": ((160, 163, 160), .4, 0),
    "blue": ((16, 82, 190), .35, 0), "red": ((186, 32, 40), .35, 0), "pink": ((226, 158, 156), .2, 0),
    "yellow": ((233, 206, 36), .4, 0), "orange": ((248, 98, 30), .4, 0), "green": ((36, 124, 92), .45, 0),
    "paper": ((226, 224, 220), .7, 0), "led": ((255, 40, 30), .3, 0),
    "bin": ((128, 142, 161), .42, 0), "bin-lid": ((140, 155, 179), .38, 0), "bin-groove": ((110, 123, 144), .5, 0),
    "bag": ((4, 4, 5), .36, 0), "disc": ((214, 214, 216), .45, 0), "lens-grey": ((126, 126, 122), .12, 0),
    "guard": ((222, 222, 217), .4, 0),
}
# name: (size in metres, roughness, metalness)
PATTERN = {"galvanised": (.16, .4, .75), "grille": (.34, .5, 0), "mic-mesh": (.02, .35, .9), "felt": (.05, .95, 0)}
# name: (longest side in atlas pixels, colour behind transparent pixels)
ART = {"metal-notice": (1000, "zinc"), "ac-front-label": (512, "plastic-side"), "ac-front-data": (512, "plastic-side"),
       "ac-front-mark": (384, "plastic"), "ac-rear-brand": (512, "plastic"), "ac-rear-data": (384, "plastic-side"),
       "ac-rear-seal": (704, "plastic"), "eraser-label": (512, "paper")}


SMALL = .015                    # metres: pieces with a side under this get no chamfer
FLAT = .003                     # and lose their walls when they also stand out less than this
WELD = 2e-5
EYES = (1., 2.)                 # height of the visitor's eyes, with slack
CLEAR = .2                      # their distance from the walls
OUTSIDE = 2.                    # how far outside the door they may stand


class Sizes(dict):
    def __missing__(self, key):
        raise KeyError(f"{key} is not in pipeline/blender/room/objects.json")


def sizes(ctx):
    """objects.json with photo estimates following the global scale, as context.py does for details.json."""
    if not hasattr(ctx, "object_sizes"):
        raw = json.loads((HERE / "objects.json").read_text(encoding="utf8"))
        ref = raw["scaleReference"]
        k = ctx.base[ref["key"]] / ref["value"]
        out = Sizes()
        for name, item in raw.items():
            if isinstance(item, list):
                fixed = item[1].startswith(("product", "marks", "count", "angle", "ratio"))
                out[name] = item[0] if fixed else (np.array(item[0]) * k if isinstance(item[0], list) else item[0] * k)
        ctx.object_sizes = out
    return ctx.object_sizes


# Atlas ---------------------------------------------------------------------------------------------------------------

def resize(image, width, height):
    """Area filter: differences of the running sum read at fractional pixel edges."""
    for axis, count in ((0, height), (1, width)):
        image = np.moveaxis(image, axis, 0)
        n = len(image)
        total = np.concatenate([np.zeros_like(image[:1], np.float64), np.cumsum(image, axis=0, dtype=np.float64)])
        edge = np.linspace(0, n, count + 1)
        low = np.minimum(edge.astype(int), n - 1)
        part = (edge - low).reshape(-1, *[1] * (image.ndim - 1))
        image = np.moveaxis(np.diff(total[low] * (1 - part) + total[low + 1] * part, axis=0) * count / n, 0, axis)
    return image


def patterns(rng):
    """256 px tiles, sRGB 0..1."""
    n = 256
    y, x = np.mgrid[0:n, 0:n] / n
    grey = lambda v: np.repeat(np.clip(v, 0, 1)[..., None], 3, 2)
    # Zinc spangle: random cells with their own tone, plus fine streaks.
    seeds = rng.random((420, 2))
    d = np.stack([np.hypot((x - a + .5) % 1 - .5, ((y - b + .5) % 1 - .5) * .6) for a, b in seeds])
    zinc = rng.uniform(.34, .45, 420)[d.argmin(0)] + rng.normal(0, .02, (n, n))
    dots = lambda k, r: np.hypot((x * k) % 1 - .5, (y * k + .5 * (np.floor(x * k) % 2)) % 1 - .5) < r
    grille = np.where(dots(42, .36), .34, .72)
    mesh = np.where((np.abs((x * 24) % 1 - .5) < .17) | (np.abs((y * 24) % 1 - .5) < .17), .82, .26)
    felt = .30 + rng.normal(0, .09, (n, n))
    return {"galvanised": grey(zinc) * (1, 1, .99), "grille": grey(grille), "mic-mesh": grey(mesh),
            "felt": grey(felt) * (1.02, .97, .93)}


def atlas(ctx):
    """(material, {name: (u0, v0, u1, v1)}). Built once per run and packed into the .blend."""
    if "objects-atlas" in ctx.cache:
        return ctx.cache["objects-atlas"]
    color = np.full((SIZE, SIZE, 3), .8, np.float32)            # row 0 is the bottom, as in Blender
    surface = np.zeros((SIZE // 2, SIZE // 2, 3), np.float32)   # occlusion, roughness, metalness
    surface[..., 0] = 1
    rects = {}

    def put(name, tile, x, y, rough, metal, pad=8):
        h, w = tile.shape[:2]
        framed = np.pad(tile, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
        color[y:y + h + 2 * pad, x:x + w + 2 * pad] = framed
        surface[y // 2:(y + h + 2 * pad + 1) // 2, x // 2:(x + w + 2 * pad + 1) // 2, 1:] = rough, metal
        rects[name] = np.array([x + pad, y + pad, x + pad + w, y + pad + h]) / SIZE
        return w + 2 * pad

    for i, (name, (rgb, rough, metal)) in enumerate(PAINT.items()):
        col, row = i % (SIZE // CELL), i // (SIZE // CELL)
        put(name, np.full((CELL - 8, CELL - 8, 3), np.array(rgb) / 255), col * CELL, row * CELL, rough, metal, 4)
    x, top = 0, (1 + len(PAINT) // (SIZE // CELL)) * CELL
    for name, tile in patterns(np.random.default_rng(5)).items():
        x += put(name, tile, x, top, *PATTERN[name][1:])
    x, y, tall = 0, top + 272, 0
    for name, (side, behind) in ART.items():
        source = bpy.data.images.load(str(HERE.parents[2] / "assets/graphics" / ctx.graphics[name]["png"]))
        w, h = source.size
        pixels = np.empty(w * h * 4, np.float32)
        source.pixels.foreach_get(pixels)
        bpy.data.images.remove(source)
        pixels = pixels.reshape(h, w, 4)
        alpha = pixels[..., 3:]
        flat = pixels[..., :3] * alpha + np.array(PAINT[behind][0]) / 255 * (1 - alpha)
        if name == "metal-notice":
            # Bare metal reads darker than the art printed on paper; the lettering is engraved and filled in black.
            tone = np.median(flat, axis=(0, 1))
            ink = 1 - (flat / tone).mean(axis=2)
            ink = np.maximum.reduce([np.roll(ink, (i, j), (0, 1)) for i in (-3, 0, 3) for j in (-3, 0, 3)])
            ink = np.clip(ink * 3, 0, 1)[..., None]
            flat = .72 * tone * (1 - ink) + .02 * ink
        k = side / max(w, h)
        w, h = (int(round(q * k)) // 2 * 2 for q in (w, h))
        if x + w + 16 > SIZE:
            x, y, tall = 0, y + tall, 0
        _, rough, metal = PAINT[behind]
        x += put(name, resize(flat, w, h), x, y, .55 if name == "metal-notice" else rough, 0)
        tall = max(tall, h + 16)
    assert y + tall <= SIZE, "atlas overflow"

    mat = bpy.data.materials.new("objects-atlas")
    mat.use_backface_culling = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    links = mat.node_tree.links
    for name, data in (("objects-color", color), ("objects-orm", surface)):
        h, w = data.shape[:2]
        image = bpy.data.images.new(name, w, h, alpha=False)
        if name == "objects-orm":
            image.colorspace_settings.name = "Non-Color"
        image.pixels.foreach_set(np.dstack([data, np.ones((h, w), np.float32)]).astype(np.float32).ravel())
        image.update()
        image.pack()
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        if name == "objects-color":
            links.new(node.outputs["Color"], shader.inputs["Base Color"])
        else:
            split = mat.node_tree.nodes.new("ShaderNodeSeparateColor")
            links.new(node.outputs["Color"], split.inputs[0])
            links.new(split.outputs["Green"], shader.inputs["Roughness"])
            links.new(split.outputs["Blue"], shader.inputs["Metallic"])
    ctx.cache["objects-atlas"] = mat, rects
    return mat, rects


# Outlines ------------------------------------------------------------------------------------------------------------

def rrect(w, h, r, steps=4):
    """Counter-clockwise rounded rectangle centred on the origin. `r` may be four radii: ++, -+, --, +-."""
    radii = r if isinstance(r, (tuple, list)) else (r,) * 4
    out = []
    for k, (sx, sy) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        q = min(radii[k], w / 2, h / 2)
        if q <= 1e-6:
            out.append((sx * w / 2, sy * h / 2))
            continue
        for t in np.linspace(0, math.pi / 2, steps + 1) + k * math.pi / 2:
            out.append((sx * (w / 2 - q) + q * math.cos(t), sy * (h / 2 - q) + q * math.sin(t)))
    return dedupe(out)


def circle(r, sides=16, center=(0, 0)):
    t = np.arange(sides) * 2 * math.pi / sides
    return np.column_stack([center[0] + r * np.cos(t), center[1] + r * np.sin(t)])


def dedupe(points):
    pts = np.asarray(points, float)
    keep = np.linalg.norm(pts - np.roll(pts, 1, axis=0), axis=1) > 1e-6
    return pts[keep]


def edge_normals(outline):
    d = np.roll(outline, -1, axis=0) - outline
    n = np.column_stack([d[:, 1], -d[:, 0]])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def inset(outline, amount, keep=None):
    """Move every edge inwards. Edges flagged in `keep` (edge i joins vertices i and i + 1) stay where they are."""
    n = edge_normals(outline)
    p = np.roll(n, 1, axis=0)
    if keep is None or not np.any(keep):
        return outline - (n + p) / np.maximum(1 + (n * p).sum(1, keepdims=True), .3) * amount
    a = np.where(keep, 0., amount)
    b = np.roll(a, 1)
    cross = p[:, 0] * n[:, 1] - p[:, 1] * n[:, 0]
    out = outline - (n * a[:, None] + p * b[:, None]) / 2 * 1.0
    bent = np.abs(cross) > .05
    out[bent] = (outline - np.column_stack([(b * n[:, 1] - a * p[:, 1]), (a * p[:, 0] - b * n[:, 0])])
                 / np.where(bent, cross, 1)[:, None])[bent]
    return out


def spline(points, per=6, closed=False):
    """Centripetal-ish Catmull-Rom through the points."""
    p = np.asarray(points, float)
    n = len(p)
    if n < 3 and not closed:
        return p
    at = (lambda i: p[i % n]) if closed else (lambda i: p[i] if 0 <= i < n else (2 * p[0] - p[1] if i < 0 else 2 * p[-1] - p[-2]))
    out = []
    for i in range(n if closed else n - 1):
        a, b, c, d = (at(i + k) for k in (-1, 0, 1, 2))
        for t in np.arange(per) / per:
            out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def turn(yaw=0, pitch=0, roll=0):
    """Rotation matrix in degrees: roll about z, then pitch about x, then yaw about y (Y up)."""
    a, b, c = (math.radians(q) for q in (yaw, pitch, roll))
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return ry @ rx @ rz


class Frame:
    """Local axes: x right, y up, z towards the viewer. f(x, y, z) gives project metres."""

    def __init__(self, origin, right, up):
        self.o, self.x = np.asarray(origin, float), unit(right)
        up = np.asarray(up, float)
        self.y = unit(up - self.x * (up @ self.x))
        self.z = np.cross(self.x, self.y)

    def __call__(self, x=0, y=0, z=0):
        return self.o + self.x * x + self.y * y + self.z * z

    def at(self, x=0, y=0, z=0):
        return Frame(self(x, y, z), self.x, self.y)

    def turned(self, matrix):
        m = np.column_stack([self.x, self.y, self.z]) @ matrix
        return Frame(self.o, m[:, 0], m[:, 1])

    @property
    def basis(self):
        return np.column_stack([self.x, self.y, self.z])


def wall(z, y, out=0):
    """Frame on the white wall as seen from the room: right is the door side (+z), z points into the room (-x)."""
    return Frame((-out, y, z), (0, 0, 1), (0, 1, 0))


def seen(points, normals, ctx):
    """Which faces some visitor could see from the front: eyes anywhere in the room, or just outside the door."""
    lo, hi = np.array([CLEAR - ctx.v["W"], EYES[0], CLEAR - ctx.v["L"]]), np.array([-CLEAR, EYES[1], OUTSIDE])
    return np.maximum(normals * (lo - points), normals * (hi - points)).sum(axis=1) > 1e-5


class Kit(Batch):
    """Batch that understands paint names, drops the faces nobody sees and welds the rest.

    Every loose edge splits a chart of the light map, so touching faces share vertices and keep their own corner normals.
    """

    def object(self, name=None):
        verts, normals, uvs = np.vstack(self.verts), np.vstack(self.normals), np.vstack(self.uvs)
        _, first, weld = np.unique(np.round(verts / WELD).astype(np.int64), axis=0, return_index=True, return_inverse=True)
        weld = first[weld.ravel()]
        faces, slots, corners, known, start = [], [], [], set(), 0
        middle = np.array([verts[f].mean(axis=0) for f in self.faces])
        facing = []
        for f in self.faces:
            p = verts[f]
            facing.append(np.cross(p, np.roll(p, -1, axis=0)).sum(axis=0))
        visible = seen(middle, np.array(facing) / np.maximum(np.linalg.norm(facing, axis=1, keepdims=True), 1e-15), self.ctx)
        for face, slot, show in zip(self.faces, self.slots, visible):
            at = range(start, start + len(face))
            start += len(face)
            if not show:
                continue
            ring = [int(weld[i]) for i in face]
            pick = [k for k in range(len(ring)) if ring[k] != ring[k - 1]]
            if len({ring[k] for k in pick}) < 3:
                continue
            if len({ring[k] for k in pick}) < len(pick) or frozenset(ring) in known:
                pick, ring = range(len(face)), list(face)   # welding would fold this one
            known.add(frozenset(ring))
            faces.append([ring[k] for k in pick])
            slots.append(slot)
            corners.extend((face[k], at[k]) for k in pick)
        source, loops = np.array(corners).T
        used, index = np.unique(np.concatenate(faces), return_inverse=True)
        to_blender = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], float)
        mesh = bpy.data.meshes.new(name or self.name)
        cuts = np.cumsum([len(f) for f in faces])[:-1]
        mesh.from_pydata((verts[used] @ to_blender.T).tolist(), [], [q.tolist() for q in np.split(index, cuts)])
        for mat in self.mats:
            mesh.materials.append(mat)
        mesh.polygons.foreach_set("material_index", np.array(slots, np.int32))
        mesh.uv_layers.new(name="uv").uv.foreach_set("vector", uvs[loops].astype(np.float32).ravel())
        mesh.polygons.foreach_set("use_smooth", np.ones(len(faces), bool))
        mesh.normals_split_custom_set((normals[source] @ to_blender.T).tolist())
        mesh.update()
        return bpy.data.objects.new(name or self.name, mesh)

    def __init__(self, ctx, name):
        super().__init__(ctx, name)
        self.atlas, self.rects = atlas(ctx)

    def mesh(self, verts, normals, faces, material, uvs=None):
        if not isinstance(material, str) or material not in self.rects:
            return super().mesh(verts, normals, faces, material, uvs)
        rect, faces = self.rects[material], [list(f) for f in faces]
        super().mesh(verts, normals, faces, self.atlas, uvs)
        uv = self.uvs[-1]                               # one row per face corner
        if material in PAINT:
            uv[:] = (rect[:2] + rect[2:]) / 2
            return self
        if material in PATTERN:
            # Each face shows the pattern once, at its real size when it fits.
            starts = np.concatenate([[0], np.cumsum([len(f) for f in faces])[:-1]])
            count = np.diff(np.append(starts, len(uv)))
            uv /= PATTERN[material][0]
            uv -= np.repeat(np.floor(np.minimum.reduceat(uv, starts) + 1e-6), count, axis=0)
            uv /= np.repeat(np.maximum(np.maximum.reduceat(uv, starts), 1), count, axis=0)
        self.uvs[-1] = rect[:2] + np.clip(uv, 0, 1) * (rect[2:] - rect[:2])
        return self

    def prism(self, outline, frame, depth, paint, r=0., back=0., steps=2, crease=40, caps="fb", face=None, keep=None, skip=None):
        """Outline in the frame's x, y extruded from z = 0 to `depth`. `r` rounds the front edge, `back` the rear one.

        caps: f front, b back. `face` paints the front cap differently. `keep` flags outline edges that stay square, `skip` edges without a wall.
        """
        outline = dedupe(outline)
        n = edge_normals(outline)
        p = np.roll(n, 1, axis=0)
        k = len(outline)
        sharp = (n * p).sum(1) < math.cos(math.radians(crease))
        mean = n + p
        mean /= np.maximum(np.linalg.norm(mean, axis=1, keepdims=True), 1e-12)
        ends = np.array([(n[i] if sharp[i] else mean[i], p[(i + 1) % k] if sharp[(i + 1) % k] else mean[(i + 1) % k])
                         for i in range(k)])
        rings = []                                      # inset, z, tilt of the normal towards +z
        for t in np.linspace(0, 1, steps + 1) * math.pi / 2 if back else (math.pi / 2,):
            rings.append((back * (1 - math.sin(t)), back * (1 - math.cos(t)), -math.cos(t), math.sin(t)))
        for t in np.linspace(1, 0, steps + 1) * math.pi / 2 if r else (math.pi / 2,):
            rings.append((r * (1 - math.sin(t)), depth - r * (1 - math.cos(t)), math.cos(t), math.sin(t)))
        base = frame.basis
        verts, normals = [], []
        for amount, z, nz, nr in rings:
            ring = inset(outline, amount, keep) if amount else outline
            for i in range(k):
                for q, m in ((ring[i], ends[i, 0]), (ring[(i + 1) % k], ends[i, 1])):
                    verts.append((*q, z))
                    normals.append((*(m * nr), nz))
        w = 2 * k
        faces = [(j * w + 2 * i, j * w + 2 * i + 1, (j + 1) * w + 2 * i + 1, (j + 1) * w + 2 * i)
                 for j in range(len(rings) - 1) for i in range(k) if skip is None or not skip[i]]
        self.mesh(np.array(verts) @ base.T + frame.o, np.array(normals) @ base.T, faces, paint)
        for flag, j, sign in (("b", 0, -1), ("f", -1, 1)):
            if flag in caps:
                ring = inset(outline, rings[j][0], keep) if rings[j][0] else outline
                pts = np.column_stack([ring, np.full(k, rings[j][1])]) @ base.T + frame.o
                self.mesh(pts, np.tile(frame.z * sign, (k, 1)), [range(k)[::sign]], face if face and sign > 0 else paint)
        return self

    def block(self, frame, size, paint, r=.002, corner=None, steps=2, face=None, caps="fb", segments=3):
        """Rounded box standing on the frame's z = 0, centred in x and y: size = (w, h, depth)."""
        w, h, depth = size
        corner = r if corner is None else corner
        if min(size) < SMALL:                           # too small for a chamfer to show
            r = 0
            if min(w, h) < SMALL:
                corner = 0
        if max(w, h) < SMALL and depth < FLAT:          # keys and marks: only the face
            caps = "f"
            frame, depth = frame.at(0, 0, depth), 0
            ring = rrect(w, h, corner, segments)
            return self.mesh(np.column_stack([ring, np.zeros(len(ring))]) @ frame.basis.T + frame.o,
                             np.tile(frame.z, (len(ring), 1)), [range(len(ring))], face or paint)
        return self.prism(rrect(w, h, corner, segments), frame, depth, paint, r=min(r, depth / 2 * .98), steps=steps, face=face,
                          caps=caps)

    def plate(self, outline, holes, frame, thick, paint, inside=None, crease=40, back=True):
        """Sheet with openings; its front face lies on the frame's z = 0."""
        from mathutils.geometry import tessellate_polygon
        loops = [dedupe(outline)] + [dedupe(h)[::-1] for h in holes]
        flat = np.vstack(loops)
        tris = tessellate_polygon([[(x, y, 0) for x, y in loop] for loop in loops])
        fixed = []
        for a, b, c in tris:
            u, v = flat[b] - flat[a], flat[c] - flat[a]
            cross = u[0] * v[1] - u[1] * v[0]
            if abs(cross) > 1e-12:
                fixed.append((a, b, c) if cross > 0 else (a, c, b))
        for z, sign in ((0, 1), (-thick, -1)) if back else ((0, 1),):
            pts = np.column_stack([flat, np.full(len(flat), z)]) @ frame.basis.T + frame.o
            self.mesh(pts, np.tile(frame.z * sign, (len(flat), 1)), [t[::sign] for t in fixed],
                      paint if sign > 0 else inside or paint)
        low = frame.at(0, 0, -thick)
        for loop in loops:
            self.prism(loop, low, thick, paint, caps="", crease=crease)
        return self

    def skin(self, rings, paint, closed=True, caps="", flip=False):
        """Smooth surface through equal-length rings ordered along the shape; outward for counter-clockwise rings."""
        rings = np.asarray(rings, float)
        m, k = rings.shape[:2]
        faces = []
        for j in range(m - 1):
            for i in range(k if closed else k - 1):
                q = (i + 1) % k
                f = (j * k + i, j * k + q, (j + 1) * k + q, (j + 1) * k + i)
                faces.append(f[::-1] if flip else f)
        verts = rings.reshape(-1, 3)
        normals = np.zeros_like(verts)
        for f in faces:
            n = np.cross(verts[f[2]] - verts[f[0]], verts[f[3]] - verts[f[1]])
            normals[list(f)] += n
        normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
        self.mesh(verts, normals, faces, paint)
        for flag, j, sign in (("s", 0, -1), ("e", -1, 1)):
            if flag in caps:
                loop = rings[j][::sign * (-1 if flip else 1)]
                n = unit(sum(np.cross(loop[i] - loop[0], loop[i + 1] - loop[0]) for i in range(1, k - 1)))
                self.mesh(loop, np.tile(n, (k, 1)), [range(k)], paint)
        return self

    def cable(self, points, radius, paint="rubber", per=6, sides=6, caps=True):
        return self.sweep(spline(points, per), radius, paint, sides, smooth=True, caps=caps)

    def text(self, body, frame, height, paint, bold=0.):
        """Flat lettering centred on the frame, facing its z."""
        curve = bpy.data.curves.new("text", "FONT")
        curve.body, curve.resolution_u, curve.offset = body, 1, bold
        obj = bpy.data.objects.new("text", curve)
        mesh = obj.to_mesh()
        verts = np.array([v.co for v in mesh.vertices])[:, :2]
        faces = [list(p.vertices) for p in mesh.polygons]
        obj.to_mesh_clear()
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)
        lo, hi = verts.min(0), verts.max(0)
        verts = (verts - (lo + hi) / 2) * height / (hi[1] - lo[1])
        area = sum((verts[f[1]] - verts[f[0]])[0] * (verts[f[2]] - verts[f[0]])[1]
                   - (verts[f[1]] - verts[f[0]])[1] * (verts[f[2]] - verts[f[0]])[0] for f in faces)
        pts = np.column_stack([verts, np.zeros(len(verts))]) @ frame.basis.T + frame.o
        return self.mesh(pts, np.tile(frame.z, (len(pts), 1)), [f if area > 0 else f[::-1] for f in faces], paint)

    def art(self, name, frame, width, height):
        return self.decal(frame.o, frame.x * width, frame.y * height, name)

    def wrap(self, name, curve, along, u0, u1, lift=.0006):
        """Artwork bent over a profile. `curve` runs downwards as 3D points; `along` is the reader's right, from u0 to u1."""
        curve = np.asarray(curve, float)
        along = np.asarray(along, float)
        s = np.concatenate([[0], np.linalg.norm(np.diff(curve, axis=0), axis=1).cumsum()])
        t = np.gradient(curve, axis=0)
        n = np.cross(t, along)                          # down x right = out of the page
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        verts = np.vstack([curve + n * lift + along * u0, curve + n * lift + along * u1])
        v = 1 - s / s[-1]
        k = len(curve)
        uvs = np.vstack([np.column_stack([0 * v, v]), np.column_stack([0 * v + 1, v])])
        return self.mesh(verts, np.vstack([n, n]), [(i + 1, k + i + 1, k + i, i) for i in range(k - 1)], name, uvs)


def finish(ctx, kit, collection="props", surface="prop"):
    return ctx.add(kit.object(), collection, surface, "props")
