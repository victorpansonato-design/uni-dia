"""Backdrops behind the three bays, from the reconstruction in assets/exterior."""
import bpy

from .context import ROOT
from .lights import LIGHT


def backdrop(ctx, name, file, strength):
    """Emissive picture at the brightness the eye sees. The light of day comes from the lamps of lights.py."""
    mat = bpy.data.materials.new(name)
    mat.use_backface_culling = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Roughness"].default_value = 1
    shader.inputs["Specular IOR Level"].default_value = 0
    node = ctx.image(mat, ROOT / "assets/exterior" / file)
    mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Emission Color"])
    shader.inputs["Emission Strength"].default_value = strength
    return mat


def build(ctx):
    planes = ctx.outside["planes"]
    v = ctx.v
    # The index was written in the scale of its day; its own pier position tells the factor to today's.
    kz = v["I"] / abs(planes["J1"]["glassZRangeM"][1])
    distance = -planes["J1"]["centerM"][0] * kz - ctx.base["W"]
    x = -v["W"] - distance
    print(f"backdrops {distance:.2f} m behind the window plane, scale {kz:.3f}")
    # Cut at the piers, so neighbours continue each other without two faces on the same plane.
    limits = {"J1": (None, -v["I"]), "J2": (-v["I"], -v["J"]), "J3": (-v["J"], None)}
    b = ctx.batch("Outside")
    reach = ctx.d["window.skyReach"]
    for name, (z0, z1) in limits.items():
        p = planes[name]
        c, (w, h) = [k * kz for k in p["centerM"]], [k * kz for k in p["sizeM"]]
        left, right = c[2] + w / 2, c[2] - w / 2   # z falls to the right for who looks out
        z0, z1 = left if z0 is None else z0, right if z1 is None else z1
        u0, u1 = (left - z0) / w, (left - z1) / w
        y0, y1 = c[1] - h / 2, c[1] + h / 2
        picture = backdrop(ctx, f"outside-{name}", p["file"], LIGHT["backdrop"])
        # Beyond its borders the picture continues mirrored, so oblique views through the first and last panes stay filled.
        across = [(u0, u1)]
        if name == "J1":
            across.insert(0, (u0 - reach / w, u0))
        if name == "J3":
            across.append((u1, u1 + reach / w))
        fold = lambda t: -t if t < 0 else 2 - t if t > 1 else t
        for a, c in across:
            for low, high in ((0, 1), (1, 1 + reach / h)):
                b.quad((x, y0 + low * h, left - a * w), (x, y0 + low * h, left - c * w), (x, y0 + high * h, left - c * w),
                       (x, y0 + high * h, left - a * w), picture,
                       [(fold(a), fold(low)), (fold(c), fold(low)), (fold(c), fold(high)), (fold(a), fold(high))])
    ctx.add(b.object(), "exterior", "prop")
