"""Floor, white wall with its skirting, brick wall with the olive pier, top band and notice."""


def build(ctx):
    v, m, d = ctx.v, ctx.m, ctx.d
    W, L, beam = v["W"], v["L"], v["beamZ"]
    bevel = d["bevel"]

    b = ctx.batch("Floor")
    # Runs out to the glass behind the shades and to the outer face of the facade.
    out, front = d["window.glassOffset"] + d["window.jamb"], d["frame.outer"]
    b.quad((-W - out, 0, front), (0, 0, front), (0, 0, -L), (-W - out, 0, -L), "floor", ctx.uv("floor", [(-W - out, 0, front), (0, 0, front), (0, 0, -L), (-W - out, 0, -L)], None))
    ctx.add(b.object(), "shell", "floor", "shell")

    b = ctx.batch("WhiteWall")
    # One face with the step of the ceiling in its top edge: two faces would leave a seam in the light map.
    pts = [(0, 0, -L), (0, 0, 0), (0, ctx.ceiling(0, 0, False), 0), (0, ctx.ceiling(0, -beam, False), -beam),
           (0, ctx.ceiling(0, -beam, True), -beam), (0, ctx.ceiling(0, -L, True), -L)]
    b.mesh(pts, [(-1, 0, 0)] * len(pts), [tuple(range(len(pts)))], "wall", ctx.uv("wall", pts, None))
    ctx.add(b.object(), "shell", "wall", "shell")

    dark, olive = ctx.finish_of("skirting"), ctx.finish_of("olive")
    h, t = d["skirting.height"], d["skirting.depth"]
    r = t * .7
    b = ctx.shared("Trim", "shell", "wall", "joinery")   # thin strips: starved in the atlas of the planes
    # Rounded top edge, as in p35. Profile x points into the wall, so the run goes from the door to the brick.
    b.sweep([(-t, 0, 0), (-t, 0, -L)], profile=[(0, 0), (t, 0), (t, h), (r, h), (r * .3, h - r * .3), (0, h - r)],
            material=dark, up=(0, 1, 0))
    b.span((-W, 0, -L), (0, d["brickBase.height"], -L + d["brickBase.depth"]), dark, bevel * .5, skip="-z-y-x+x")

    pier0, pier1 = -v["post"] - v["postWidth"] / 2, -v["post"] + v["postWidth"] / 2
    face = -L + v["postDepth"]
    top = ctx.ceiling(-v["post"], -L)
    b.span((pier0, 0, -L), (pier1, top + bevel, face), olive, bevel, skip="-z+y-y")
    band, proud = m["brickBeamHeight"], v["postDepth"] * .4
    for x0, x1 in ((-W, pier0), (pier1, 0)):
        # The slab tilts along the band: the top goes up into it, so no light shows between them.
        y = ctx.ceiling((x0 + x1) / 2, -L)
        top = max(ctx.ceiling(x0, -L), ctx.ceiling(x1, -L)) + bevel
        b.span((x0, y - band, -L), (x1, top, -L + proud), olive, bevel, skip="-z+y-x+x")

    b = ctx.batch("BrickWall")
    pts = [(-W, 0, -L), (0, 0, -L), (0, ctx.ceiling(0, -L) - band, -L), (-W, ctx.ceiling(-W, -L) - band, -L)]
    b.quad(*pts, "brick", ctx.uv("brick", pts, None))
    ctx.add(b.object(), "shell", "wall", "shell")

    # The notice screwed to the pier.
    b = ctx.batch("BrickNotice")
    b.decal((-v["post"], v["notice"], face + d["film.lift"]), (1, 0, 0), (0, 1, 0), ctx.graphic("brick-notice"),
            ctx.graphic_size("brick-notice"))
    ctx.add(b.object(), "shell", "prop", "props")
