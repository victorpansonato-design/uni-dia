"""Two back-painted glass panels held off the wall by twelve chrome buttons (p23 p30 p33 p34 p07)."""
from .parts import Kit, finish, rrect, sizes, wall


def build(ctx):
    v, s = ctx.v, sizes(ctx)
    front, glass, gap = ctx.m["boardOffset"], s["board.glass"], s["board.gap"]
    width, height = (v["boardWidth"] - gap) / 2, v["boardHeight"]
    y = v["boardY"] + height / 2
    face = ctx.material("board-glass", color=(172, 202, 197), roughness=.05)
    b, g = Kit(ctx, "BoardMounts"), Kit(ctx, "BoardGlass")
    r, head, edge = s["button.diameter"] / 2, s["button.head"], s["button.inset"]
    for k in (0, 1):
        z = -v["boardStart"] - width / 2 - k * (width + gap)
        back = wall(z, y, front - glass)
        # The painted face reaches the polished edge; only the edge shows the green of the glass.
        b.prism(rrect(width, height, s["board.corner"], 2), back, glass, "glass-edge", r=.0012, steps=1, caps="b")
        g.prism(rrect(width - .0024, height - .0024, s["board.corner"], 2), back.at(0, 0, glass - .0001), .0001, face, caps="f")
        for u in (-1, 0, 1):
            for w in (-1, 1):
                at = wall(z + u * (width / 2 - edge), y + w * (height / 2 - edge))
                b.lathe(at.o, at.z, [(r * .92, 0), (r * .92, front - glass)], "steel", 20)
                b.lathe(at(0, 0, front), at.z, [(r, 0), (r, head - .002), (r - .0006, head - .0007), (r - .002, head), (0, head)],
                        "chrome", 28)
    ctx.add(g.object(), "props", "glass", "props")
    finish(ctx, b)
