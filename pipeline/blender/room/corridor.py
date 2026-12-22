"""Enough of the corridor to start the visit outside: floor, slab, brick and glass-grid wall, tactile paving."""
import numpy as np

from .context import ROOT


def wall_picture(ctx, file):
    mat = ctx.material("corridor-wall", color=(150, 80, 50), roughness=.6)
    links, shader = mat.node_tree.links, mat.node_tree.nodes["Principled BSDF"]
    links.new(ctx.image(mat, ROOT / "assets/exterior" / file).outputs["Color"], shader.inputs["Base Color"])
    return mat


def build(ctx):
    v, m, d = ctx.v, ctx.m, ctx.d
    W, side = v["W"], d["corridor.side"]
    picture = ctx.outside["planes"]["corridor"]
    far = picture["centerM"][2]
    front, bevel = d["frame.outer"], d["bevel"]
    x0, x1 = -W - side * .5, side
    roof = ctx.ceiling(0, 0)
    white, paint = ctx.finish_of("frame"), ctx.finish_of("corridor-ceiling")
    b = ctx.batch("Corridor")
    b.quad((x0, 0, far), (x1, 0, far), (x1, 0, front), (x0, 0, front), "corridor-floor")
    b.quad((x0, roof, front), (x1, roof, front), (x1, roof, far), (x0, roof, far), paint)
    # Opposite wall: one rectified picture (brick, glass grid, beam), repeated past its 5 m.
    (cx, cy, _), (w, h) = picture["centerM"], picture["sizeM"]
    u = lambda x: (cx + w / 2 - x) / w
    t = lambda y: (y - cy + h / 2) / h
    b.quad((x1, 0, far), (x0, 0, far), (x0, roof, far), (x1, roof, far), wall_picture(ctx, picture["file"]),
           [(u(x1), t(0)), (u(x0), t(0)), (u(x0), t(roof)), (u(x1), t(roof))])
    # Neighbouring facade past the white wall (edge visible in p01 and p02), and both ends closed plainly: assumed.
    head, tall = v["head"], m["transomFrameHeight"]
    edge, deep = m["frameWidth"] * .62, d["frame.depth"] * .6
    b.span((edge, 0, front - deep), (x1, head, front - deep * .3), white, bevel, skip="-z")
    b.span((edge, head, front - deep), (x1, head + tall, front + bevel), white, bevel, skip="-z")
    b.span((edge, head + tall, front - deep), (x1, roof, front - deep * .5), white, bevel, skip="-z")
    b.quad((x1, 0, front), (x1, 0, far), (x1, roof, far), (x1, roof, front), paint)
    b.quad((x0, 0, far), (x0, 0, front), (x0, roof, front), (x0, roof, far), paint)
    w, h = ctx.graphic_size("exit-marker")
    c, thick = picture["exitMarkerCenterM"], d["sign.depth"]
    b.box((c[0], c[1], far - thick / 2), (w, h, thick), white, thick * .2, skip="+z")
    b.decal((c[0], c[1], far - thick - d["film.lift"]), (-1, 0, 0), (0, 1, 0), ctx.graphic("exit-marker"), (w, h))
    ctx.add(b.object(), "corridor", "wall", "corridor")

    t = ctx.batch("TactilePaving")
    tile = ctx.graphic_size("tactile-warning")[0]
    lift = d["tactile.height"]
    warn, guide = ctx.graphic("tactile-warning"), ctx.graphic("tactile-guide")
    near = front + d["tactile.offset"]
    second = max(near + 4 * tile, d["tactile.far"])
    middle = -(v["jamb"] + v["door"] / 2)

    def plate(x, z, mat, turn=False):
        """Raised plate; the guide's ribs run along the walk (z) unless turned."""
        h, e = tile / 2 - d["film.lift"], lift * .6
        uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
        if turn:
            uv = uv[1:] + uv[:1]
        pts = [(x - h + e, lift, z + h - e), (x + h - e, lift, z + h - e), (x + h - e, lift, z - h + e), (x - h + e, lift, z - h + e)]
        t.quad(*pts, mat, uv)
        out = [(x - h, 0, z + h), (x + h, 0, z + h), (x + h, 0, z - h), (x - h, 0, z - h)]
        for i in range(4):
            j = (i + 1) % 4
            t.quad(out[i], out[j], pts[j], pts[i], mat, [(.01, .01), (.02, .01), (.02, .02), (.01, .02)])
    for k in range(4):
        for z in (near + tile / 2, second + tile / 2):
            plate(middle + (k - 1.5) * tile, z, warn)
    count = int(round((second - near - tile) / tile))
    for k in range(count):
        plate(middle, near + tile * 1.5 + k * (second - near - tile) / count, guide)
    ctx.add(t.object(), "corridor", "floor", "corridor")

    lamps(ctx, x0, x1, roof, far)


def lamps(ctx, x0, x1, roof, far):
    """Two rows of tubes seen through the transom."""
    on, length = ctx.finish_of("tube-on"), ctx.m["tube"]
    b, r = ctx.shared("Tubes", "ceiling", "prop", emissive=True), ctx.d["luminaire.tubeRadius"]
    low = roof - ctx.d["corridor.lampDrop"]
    for z in (far * .36, far * .72):
        for x in np.arange(x0 + length, x1 - length / 2, length * 1.9):
            for q in (-r * 2, r * 2):
                b.tube((x - length / 2, low, z + q), (x + length / 2, low, z + q), r, on, 8)
