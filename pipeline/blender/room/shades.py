"""Roller shade parts shared by the facade and the windows."""
import numpy as np


def roller(ctx, cloth, metal, start, end, low, bulge, fabric, bar, white, normal, back, columns, rows):
    """Tube, sheet and weight bar between two points of the tube axis.

    `normal` points into the room. With back=True the sheet leaves the tube on the window side, so the roll stays visible.
    `bulge(s, t)` is the offset of the cloth along `normal`, s across from start, t down from the tube.
    """
    r, cap, inset = ctx.d["shade.tube"], ctx.d["shade.cap"], ctx.d["shade.inset"]
    start, end, n = (np.asarray(q, float) for q in (start, end, normal))
    axis = (end - start) / np.linalg.norm(end - start)
    width = np.linalg.norm(end - start)
    cloth.tube(start + axis * cap, end - axis * cap, r, fabric, 20, caps=False)
    for p, k in ((start, 1), (end, -1)):
        metal.tube(p, p + axis * k * cap, r * 1.12, white, 18, bevel=cap * .15)
        metal.box(p + axis * k * cap * .25 + (0, r * .9, 0), np.abs(axis) * cap * .3 + np.abs(n) * r * 1.5 + (0, r * 1.7, 0), white, cap * .08, skip="+y")
    side = n * (-r if back else r)
    verts, uvs, tile = [], [], ctx.tile(fabric.name)
    height = start[1] - low
    for j in range(rows + 1):
        t = j / rows
        for i in range(columns + 1):
            s = i / columns
            verts.append(start + axis * (inset + s * (width - 2 * inset)) + side + n * bulge(s, t) - np.array([0, t * height, 0]))
            uvs.append((s * width / tile[0], (1 - t) * height / tile[1]))
    grid = np.array(verts).reshape(rows + 1, columns + 1, 3)
    du, dv = np.gradient(grid, axis=1), np.gradient(grid, axis=0)
    normals = np.cross(dv, du)
    normals /= np.linalg.norm(normals, axis=2, keepdims=True)
    flip = np.sign((normals @ n).mean())
    normals *= flip
    faces = []
    for j in range(rows):
        for i in range(columns):
            a, b, c, d = j * (columns + 1) + i, j * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i + 1, (j + 1) * (columns + 1) + i
            faces.append((a, d, c, b) if flip > 0 else (a, b, c, d))
    cloth.mesh(grid.reshape(-1, 3), normals.reshape(-1, 3), faces, fabric, uvs)
    # Flat weight bar following the hem.
    h, t = ctx.d["shade.bar"], ctx.d["shade.barDepth"] / 2
    hem = grid[-1][:: max(1, columns // 11)]
    if not np.allclose(hem[-1], grid[-1][-1]):
        hem = np.vstack([hem, grid[-1][-1]])
    metal.sweep(hem, profile=[(-t, -h / 2), (t, -h / 2), (t, h / 2), (-t, h / 2)], material=bar, up=(0, 1, 0))


def chain(ctx, b, top, drop, material, along):
    """Endless bead chain: two strands and the turn at the bottom. Each bead is a stretched octahedron."""
    top, along = np.asarray(top, float), np.asarray(along, float)
    r, spread = ctx.d["chain.bead"] / 2, ctx.d["chain.spread"]
    pitch = r * 3.4
    straight = drop - spread
    path = []
    for y in np.arange(0, straight, pitch):
        path.append((-spread / 2, -y))
    for a in np.linspace(0, np.pi, max(3, int(np.pi * spread / 2 / pitch) + 1))[1:-1]:
        path.append((-spread / 2 * np.cos(a), -straight - spread / 2 * np.sin(a)))
    for y in np.arange(straight, 0, -pitch):
        path.append((spread / 2, -y))
    across = np.cross(along, (0, 1, 0))
    unit = [along, -along, across, -across, np.array([0, 1., 0]), np.array([0, -1., 0])]
    corner = np.array([u * (r * 1.7 if k > 3 else r) for k, u in enumerate(unit)])
    faces = [(4, 0, 3), (4, 3, 1), (4, 1, 2), (4, 2, 0), (5, 3, 0), (5, 1, 3), (5, 2, 1), (5, 0, 2)]
    check = np.cross(corner[0] - corner[4], corner[3] - corner[4]) @ (corner[4] + corner[0] + corner[3])
    if check < 0:
        faces = [f[::-1] for f in faces]
    verts = np.concatenate([corner + top + along * s + np.array([0, y, 0]) for s, y in path])
    every = [tuple(i + 6 * k for i in f) for k in range(len(path)) for f in faces]
    b.mesh(verts, np.tile(np.array(unit), (len(path), 1)), every, material)
