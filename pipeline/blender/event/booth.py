"""Structure every stand shares: back wall, fins on a recessed kick, deep lit header with downlights. Owner: hall.

Five draw calls: shell, wall art, accent LED, lenses, header. The free space for the authors is u .05-2.00, y 0-2.13, d .07-1.30;
the hall puts a post of light on the boundary between two stands, at the front, outside that space.
"""
from math import cos, pi, sin

FIN, REACH, KICK = .035, .62, .07


def booth(ctx, s):
    w, d, h, low = s.width, s.depth, s.height, s.header_low
    dark = s.paint("shell", "#1d1f2c", rough=.34)
    edge = s.paint("edge", s.accent, glow=5)
    lens = s.paint("lens", "#fff1de", glow=14)
    b = s.batch("booth")
    b.span((0, 0, 0), (w, h, .06), dark, .004, skip="-z-y")
    for u in (0, w - FIN):
        b.span((u, KICK, .06), (u + FIN, h, REACH), dark, .005, skip="-z")
        b.span((u + .01, 0, .06), (u + FIN - .01, KICK, REACH - .03), dark, 0, skip="-y+y-z")
        # Side of the header: closes the box from the fin to the front.
        b.span((u, low, REACH), (u + FIN, h, d - .16), dark, .004, skip="-z+z")
    # Header: a thick box, its face framed by a raised lip, with a stepped soffit behind it.
    b.span((0, low, d - .16), (w, h, d - .006), dark, .006)
    for lo, hi in (((0, h - .013), (w, h)), ((0, low), (.018, h - .013)), ((w - .018, low), (w, h - .013))):
        b.span((*lo, d - .008), (*hi, d + .006), dark, .003, skip="-z")
    b.span((FIN, low + .05, d - .24), (w - FIN, h - .05, d - .16), dark, .004, skip="+z-x+x+y")
    b.span((FIN, h - .05, .06), (w - FIN, h, d - .16), dark, .003, skip="-z+z-x+x")
    spots = [w * k for k in (.2, .5, .8)]
    for u in spots:
        b.lathe((u, low + .001, d - .095), (0, -1, 0), [(.040, 0), (.040, .005), (.030, .005), (.027, -.012)], dark, 16)
    if (s.art / "wall.png").exists():
        art = s.picture("wall", "wall.png", rough=.9)
        art.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .15        # matt print: blacks stay black
        b.decal((w / 2, (h - .05) / 2, .062), (1, 0, 0), (0, 1, 0), art, (w - .07, h - .05))
    s.add(b, reflect=True)

    e = s.batch("edges")
    for u in (.012, w - .023):                     # flush line on the front edge of each fin
        e.span((u, KICK + .01, REACH), (u + .011, low, REACH + .002), edge, 0, skip="-z")
    e.span((.018, low + .001, d - .006), (w - .018, low + .010, d + .003), edge, 0, skip="-z")        # fillet under the lettering
    e.span((FIN + .01, h - .058, .066), (w - FIN - .01, h - .051, .078), edge, 0, skip="+y-z")        # cove over the wall art
    for u in spots:
        n = 12
        e.mesh([(u + .027 * cos(2 * pi * i / n), low - .002, d - .095 + .027 * sin(2 * pi * i / n)) for i in range(n)],
               [(0, -1, 0)] * n, [range(n)], lens)
    s.add(e, lightmap=False, emissive=True, reflect=True)
    if (s.art / "header.png").exists():
        b = s.batch("header").decal((w / 2, (low + h) / 2, d + .002), (1, 0, 0), (0, 1, 0), s.picture("header", "header.png", 2.2),
                                    (w - .04, h - low - .03))
        s.add(b, lightmap=False, emissive=True, reflect=True)
    for u in spots:                                # counter light, crossing to the back wall
        s.lamp((u, low - .02, d - .1), (u, .9, .42), power=170, color="#fff1de", size=.03, angle=74, soft=.8)
    # Strip hidden behind the header, as wide as the panel: white with a little of the accent, so every wall art reads.
    accent = [int(s.accent[i:i + 2], 16) for i in (1, 3, 5)]
    strip(s, (w / 2, low + .02, d - .30), (w / 2, .95, .06), 20, "#%02x%02x%02x" % tuple(round(.82 * 255 + .18 * c) for c in accent), w * .86)
    strip(s, (w / 2, h - .07, .20), (w / 2, 1.2, .06), 5, s.accent, w * .9)


def strip(s, at, aim, power, color, length):
    """Linear LED, only in the bake: a lamp of the stand turned into a long rectangle across the stand."""
    obj = s.lamp(at, aim, power, color)
    obj.data.type = "AREA"
    data = obj.data
    data.shape, data.size, data.size_y = "RECTANGLE", length, .05
    obj.visible_camera = obj.visible_glossy = False
