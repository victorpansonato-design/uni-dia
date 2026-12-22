"""Dog with an open flank, dog skull and dog knee, sculpted as signed distance fields. Our own work, no external model.

tools/blender/blender.exe -b --factory-startup -t 3 --python pipeline/event-art/s02/sculpt.py
x to the visitor's right (the dog looks left), y up, z towards the visitor, metres.
"""
import sys
from pathlib import Path
import bpy
import numpy as np

OUT = Path(__file__).resolve().parents[3] / "assets/event/s02"
V = lambda *a: np.array(a, float)


def ball(c, r):
    return lambda p: np.linalg.norm(p - V(*c), axis=-1) - r


def egg(c, r, turn=0, lean=0):
    r = V(*r)
    a, b = np.radians(turn), np.radians(lean)
    m = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]]) @ np.array([[1, 0, 0], [0, np.cos(b), -np.sin(b)], [0, np.sin(b), np.cos(b)]])

    def f(p):
        q = (p - V(*c)) @ m
        k0, k1 = np.linalg.norm(q / r, axis=-1), np.linalg.norm(q / r ** 2, axis=-1)
        return k0 * (k0 - 1) / np.maximum(k1, 1e-9)
    return f


def limb(*points):
    """Round cones through (x, y, z, radius)."""
    pts = [V(*q) for q in points]

    def f(p):
        best = np.full(p.shape[:-1], 1e9)
        for a, b in zip(pts, pts[1:]):
            d = b[:3] - a[:3]
            t = np.clip(((p - a[:3]) @ d) / (d @ d), 0, 1)
            t2 = t * t * (3 - 2 * t) if len(pts) > 2 else t
            best = np.minimum(best, np.linalg.norm(p - a[:3] - t[..., None] * d, axis=-1) - (a[3] + (b[3] - a[3]) * t2))
        return best
    return f


def melt(a, b, k):
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1)
    return b + (a - b) * h - k * h * (1 - h)


def union(parts, k):
    def f(p):
        d = parts[0](p)
        for q in parts[1:]:
            d = melt(d, q(p), k)
        return d
    return f


def carve(a, b, k=.004):
    return lambda p: -melt(-a(p), b(p), k)


def both(sides):
    """Mirror for left and right limbs."""
    return lambda p: sides(np.concatenate([p[..., :2], np.abs(p[..., 2:])], -1))


def surface(f, low, high, step):
    axes = [np.arange(a, b + step, step) for a, b in zip(low, high)]
    grid = np.stack(np.meshgrid(*axes, indexing="ij"), -1)
    d = np.stack([f(layer) for layer in grid])
    inside = d < 0
    n = np.array(d.shape) - 1
    acc, count = np.zeros((*n, 3)), np.zeros(n)
    at = np.stack(np.meshgrid(*[np.arange(k) for k in n], indexing="ij"), -1)
    corner = [(i, j, k) for i in (0, 1) for j in (0, 1) for k in (0, 1)]
    take = lambda arr, c: arr[c[0]:c[0] + n[0], c[1]:c[1] + n[1], c[2]:c[2] + n[2]]
    for c in corner:
        for ax in range(3):
            if c[ax]:
                continue
            e = list(c)
            e[ax] = 1
            a, b = take(d, c), take(d, e)
            hit = (a < 0) != (b < 0)
            t = np.where(hit, a / np.where(hit, a - b, 1), 0)
            pos = np.broadcast_to(V(*c), (*n, 3)).copy()
            pos[..., ax] += t
            acc += pos * hit[..., None]
            count += hit
    live = count > 0
    index = np.full(tuple(n), -1)
    index[live] = np.arange(live.sum())
    verts = V(*low) + (at[live] + acc[live] / count[live][:, None]) * step
    faces = []
    for ax in range(3):
        u, v = [a for a in range(3) if a != ax]
        s = [slice(1, m) for m in n]
        s[ax] = slice(0, n[ax])
        a = inside[tuple(slice(x.start, x.stop) for x in s)]
        t = list(s)
        t[ax] = slice(1, n[ax] + 1)
        b = inside[tuple(t)]
        cells = np.argwhere(a != b)
        flip = a[a != b]
        cells = cells + [0 if i == ax else 1 for i in range(3)]
        q = []
        for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
            c = cells.copy()
            c[:, u] -= du
            c[:, v] -= dv
            q.append(index[c[:, 0], c[:, 1], c[:, 2]])
        q = np.stack(q, 1)
        faces.append(q)
    return verts, np.concatenate(faces)


def build(name, pieces, scale=1.):
    """pieces: (group, field, low, high, step, triangles)"""
    vs, ns, fs, gs, base = [], [], [], [], 0
    for group, f, low, high, step, tris in pieces:
        v, q = surface(f, low, high, step)
        me = bpy.data.meshes.new("m")
        me.from_pydata(v, [], q.tolist())
        o = bpy.data.objects.new("m", me)
        bpy.context.scene.collection.objects.link(o)
        if tris < len(q) * 2:
            m = o.modifiers.new("d", "DECIMATE")
            m.ratio = tris / (len(q) * 2)
            with bpy.context.temp_override(active_object=o, object=o):
                bpy.ops.object.modifier_apply(modifier="d")
        me = o.data
        me.calc_loop_triangles()
        v = np.array([p.co for p in me.vertices])
        t = np.array([x.vertices[:] for x in me.loop_triangles])
        h = step * .6
        n = np.stack([f(v + e) - f(v - e) for e in np.eye(3) * h], -1)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        label = group(v[t].mean(1)) if callable(group) else np.full(len(t), group)
        vs.append(v * scale), ns.append(n), fs.append(t + base), gs.append(label)
        base += len(v)
    np.savez_compressed(OUT / f"{name}.npz", v=np.vstack(vs).astype("f4"), n=np.vstack(ns).astype("f4"), f=np.vstack(fs).astype("i4"),
                        g=np.concatenate(gs).astype("i1"))
    print("SAVED", name, len(np.vstack(fs)), np.bincount(np.concatenate(gs)).tolist(), flush=True)


bpy.ops.wm.read_factory_settings(use_empty=True)
wanted = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else ["dog", "skull", "knee"]

if "dog" in wanted:
    trunk = union([egg((-.125, .300, 0), (.118, .108, .080), -12), egg((.03, .318, 0), (.150, .078, .068), 6), egg((.165, .330, 0), (.088, .078, .069)),
                   egg((-.215, .305, 0), (.040, .055, .048), 20)], .05)
    neck = limb((-.185, .345, 0, .072), (-.235, .415, 0, .058), (-.285, .470, 0, .050))
    skull = union([egg((-.300, .492, 0), (.060, .050, .050), 12), both(egg((-.312, .472, .024), (.036, .030, .026)))], .02)
    snout = union([limb((-.335, .480, 0, .036), (-.414, .463, 0, .0250)), egg((-.385, .446, 0), (.048, .017, .021), 10), both(egg((-.400, .455, .013), (.032, .021, .015), 10)), egg((-.352, .452, 0), (.036, .022, .024), 6)], .010)
    brow = both(egg((-.342, .507, .020), (.016, .010, .012)))
    ear = both(union([egg((-.283, .496, .048), (.028, .018, .012), 20, 25), egg((-.276, .448, .0625), (.030, .055, .0080), -8, 8)], .016))
    front = both(union([limb((-.150, .290, .048, .048), (-.128, .195, .056, .030), (-.140, .085, .056, .0215), (-.146, .034, .056, .0195)),
                        egg((-.156, .019, .056), (.027, .0165, .023))], .018))
    toe = lambda x, z: both(union([egg((x + abs(d) * .45, .0125, z + d), (.0165, .0135, .0068)) for d in (-.0185, -.0063, .0063, .0185)], .0015))
    hind = both(union([egg((.172, .285, .046), (.068, .078, .034), 18), limb((.150, .235, .056, .046), (.122, .178, .060, .031), (.205, .100, .056, .0185), (.198, .034, .056, .0165)),
                       egg((.186, .019, .056), (.028, .0165, .023))], .020))
    tail = limb((.235, .352, 0, .022), (.290, .372, 0, .017), (.340, .415, 0, .0125), (.372, .478, 0, .007))
    head = union([skull, snout, brow], .022)
    coat = union([union([union([trunk, neck], .06), head], .035), front, hind, tail, ear], .018)
    coat = union([coat, toe(-.180, .056), toe(.161, .056)], .003)
    socket = both(ball((-.3545, .492, .0300), .0085))
    mouth = both(limb((-.436, .447, .003, .0024), (-.405, .438, .024, .0030), (-.362, .444, .035, .0024)))
    coat = carve(carve(coat, socket, .004), mouth, .003)
    window = egg((-.005, .318, .085), (.196, .066, .062), 4)
    body = carve(coat, window, .006)

    def paint(c):
        g = np.zeros(len(c), int)                                   # fur
        g[window(c) < .0035] = 1                                    # cut face
        return g
    nose = union([egg((-.4375, .4665, 0), (.0115, .0105, .0145)), both(egg((-.434, .463, .008), (.009, .008, .007)))], .004)
    eyes = both(ball((-.3520, .4920, .0285), .0092))
    collar = lambda p: np.maximum(neck(p) - .0085, np.abs((p - V(-.228, .408, 0)) @ (V(-.55, .8, 0) / np.linalg.norm(V(-.55, .8, 0)))) - .010)
    tag = egg((-.262, .352, 0), (.011, .013, .004), 30)
    box = lambda c, r: (tuple(np.subtract(c, r)), tuple(np.add(c, r)))
    # organs, a little proud of the opening so that they read from the aisle
    heart = union([egg((-.128, .287, .052), (.028, .034, .026), -28), limb((-.118, .312, .050, .010), (-.108, .332, .046, .009), (-.085, .338, .042, .008))], .010)
    lung = union([egg((-.142, .334, .040), (.040, .028, .026), 10), egg((-.092, .336, .040), (.040, .030, .026), -14), egg((-.080, .305, .036), (.022, .026, .020), -25)], .005)
    liver = union([egg((-.034, .312, .042), (.024, .044, .030), 14), egg((-.022, .292, .050), (.022, .030, .024), 30)], .005)
    stomach = union([egg((.018, .322, .046), (.030, .030, .027), -20), egg((.036, .302, .050), (.026, .020, .021), 20)], .014)
    spleen = egg((.060, .310, .062), (.010, .032, .010), 24)
    kidney = carve(egg((.094, .345, .046), (.026, .016, .017), 8), ball((.094, .328, .060), .010), .008)
    coil = []
    for r in range(3):
        y = .328 - r * .0165
        coil += [(.082 + r * .004, y, .054, .0088), (.165 - r * .008, y - .002, .050, .0088)][:: 1 if r % 2 == 0 else -1]
    gut = union([limb(*coil), limb((.150, .338, .044, .012), (.176, .322, .040, .012), (.168, .296, .042, .011))], .003)
    pieces = [(paint, body, (-.46, -.004, -.11), (.39, .56, .115), .0040, 14500),
              (3, nose, *box((-.436, .465, 0), (.018, .018, .022)), .0018, 500), (4, eyes, *box((-.352, .492, 0), (.012, .012, .042)), .0016, 500),
              (5, collar, (-.34, .33, -.085), (-.13, .47, .085), .0036, 1000), (6, tag, *box((-.262, .352, 0), (.016, .018, .008)), .0014, 200),
              (7, heart, (-.17, .24, .015), (-.06, .36, .09), .0028, 900), (8, lung, (-.19, .27, .005), (-.04, .375, .08), .0032, 1000),
              (9, liver, (-.07, .255, .005), (.012, .365, .085), .0030, 700), (10, stomach, (-.02, .275, .01), (.07, .36, .085), .0028, 600),
              (11, spleen, (.035, .27, .045), (.09, .35, .08), .0024, 350), (12, kidney, (.06, .322, .02), (.13, .37, .07), .0024, 450),
              (13, gut, (.06, .27, .02), (.20, .36, .075), .0026, 1900)]
    build("dog", pieces, 1.12)

if "skull" in wanted:
    top = union([egg((.040, .062, 0), (.050, .034, .034), -8), limb((.012, .062, 0, .027), (-.030, .050, 0, .0225), (-.100, .036, 0, .0150)), limb((.030, .094, 0, .004), (.094, .070, 0, .005)),
                 egg((.088, .046, 0), (.016, .020, .024)), both(egg((-.004, .064, .026), (.012, .010, .010)))], .014)
    arch = both(limb((-.022, .038, .020, .008), (.004, .030, .042, .0062), (.036, .034, .049, .0052), (.062, .044, .034, .0062)))
    top = union([top, arch], .006)
    top = carve(top, both(egg((.004, .052, .036), (.019, .017, .018), 10)), .005)
    top = carve(top, both(egg((.045, .058, .046), (.024, .022, .011))), .012)
    top = carve(top, egg((-.115, .040, 0), (.014, .009, .009), 20), .003)
    jaw = both(limb((.064, .036, .036, .0070), (.056, .004, .032, .0105), (.010, -.004, .023, .0085), (-.050, .002, .012, .0075), (-.100, .009, .005, .0070)))
    ram = both(egg((.048, .024, .034), (.013, .024, .0045), -8))
    jaw = union([jaw, ram], .008)
    teeth = [limb((-.094, .028, .0115, .0046), (-.097, .010, .0135, .0012)), limb((-.088, .013, .010, .0044), (-.0865, .033, .0135, .0012))]
    for i, (h, w) in enumerate(((.006, .004), (.008, .0048), (.009, .0052), (.013, .0068), (.008, .006))):
        x = -.070 + i * .0155
        teeth.append(egg((x, .024 + i * .0008, .0135 + i * .0033), (w, h, .0032)))
        teeth.append(egg((x + .006, .013 - i * .0005, .0115 + i * .0030), (w, h * .85, .0030)))
    teeth += [egg((-.110, .021, z), (.0026, .008, .0024)) for z in (.0022, .0066)] + [egg((-.106, .013, z), (.0026, .007, .0022)) for z in (.002, .006)]
    teeth = both(union(teeth, .001))
    build("skull", [(0, top, (-.125, .005, -.062), (.115, .108, .062), .0024, 3000), (0, jaw, (-.115, -.018, -.05), (.082, .060, .05), .0024, 1200),
                    (1, teeth, (-.118, -.002, -.036), (.01, .042, .036), .0014, 1300)], 1.35)

if "knee" in wanted:
    femur = union([limb((0, .215, 0, .0135), (.002, .150, .004, .0105), (0, .060, 0, .0145)), limb((0, .218, 0, .011), (-.024, .232, 0, .009)), ball((-.029, .236, 0), .0145),
                   egg((.013, .226, -.002), (.011, .018, .012)), both(lambda p: 1.)] [:-1] + [egg((x, .040, -.004), (.0125, .018, .021)) for x in (-.0135, .0135)], .009)
    femur = carve(femur, limb((0, .058, .024, .006), (0, .022, .010, .006)), .004)
    tibia = union([egg((0, .006, 0), (.027, .0085, .020)), limb((0, -.002, .002, .0165), (0, -.060, .004, .0105), (0, -.160, 0, .0085)), egg((0, -.166, 0), (.0135, .011, .011)), limb((0, .000, .015, .006), (0, -.045, .012, .004))], .010)
    fibula = limb((.026, -.006, -.008, .0055), (.020, -.080, -.004, .0032), (.013, -.160, 0, .0050))
    patella = egg((0, .062, .0245), (.0085, .0145, .0062))
    pads = union([egg((x, .0165, 0), (.0135, .0045, .018)) for x in (-.0125, .0125)], .003)
    straps = union([limb((0, .100, .016, .0045), (0, .078, .024, .0055)), limb((0, .050, .0265, .0052), (0, .010, .020, .0050), (0, -.022, .0155, .0050)), limb((.0265, .045, -.004, .0036), (.0275, -.006, -.006, .0032)),
                    limb((-.0265, .045, -.004, .0036), (-.0235, -.020, .002, .0032))], .003)
    build("knee", [(0, femur, (-.05, .015, -.035), (.035, .262, .032), .0030, 2200), (0, tibia, (-.034, -.182, -.028), (.034, .020, .028), .0030, 1500), (0, fibula, (.004, -.172, -.02), (.036, .006, .01), .0024, 400),
                   (0, patella, (-.012, .044, .015), (.012, .080, .034), .0020, 250), (1, pads, (-.03, .009, -.022), (.03, .024, .022), .0020, 400), (2, straps, (-.034, -.032, -.014), (.034, .108, .036), .0022, 900)], 1.25)

if "torso" in wanted:
    # listening manikin of stand 3
    chest = union([egg((0, .335, -.004), (.152, .185, .100)), egg((0, .130, 0), (.134, .170, .090)), egg((0, .000, 0), (.150, .100, .098)),
                   limb((-.150, .452, -.012, .050), (.150, .452, -.012, .050)), both(egg((.118, .300, -.030), (.046, .125, .056), -6))], .05)
    collar = both(limb((.014, .474, .056, .0085), (.080, .486, .044, .0075), (.150, .494, .004, .008)))
    pecs = both(egg((.066, .383, .066), (.074, .054, .036), -10))
    arms = both(union([egg((.186, .430, -.006), (.043, .062, .050)), limb((.194, .425, -.006, .046), (.214, .315, -.006, .040))], .03))
    traps = both(limb((.010, .520, -.020, .044), (.110, .478, -.022, .034)))
    neck = limb((0, .470, -.014, .058), (0, .620, .004, .054))
    abs_ = both(union([egg((.029, y, .078), (.028, .031, .016)) for y in (.262, .198, .134)] + [egg((.026, .055, .080), (.026, .050, .014))], .008))
    body = union([union([union([chest, traps, neck], .045), arms], .030), pecs], .018)
    body = union([union([body, abs_], .022), collar], .016)
    body = carve(body, limb((0, .315, .102, .003), (0, .110, .094, .003)), .012)
    body = carve(body, ball((0, .100, .096), .006), .006)
    cut = lambda p: np.maximum.reduce([body(p), -p[..., 1] + .002, p[..., 1] - .575, np.where(np.abs(p[..., 0]) > .150, .345 - p[..., 1], -1.)])
    label = lambda c: ((c[:, 1] < .006) | (c[:, 1] > .5735) | (np.abs(c[:, 0]) > .160) & (c[:, 1] < .3475)).astype(int)
    build("../s03/torso", [(label, cut, (-.27, -.01, -.14), (.27, .59, .15), .0060, 9000)])
