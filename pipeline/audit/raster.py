"""Z-buffer of the exported triangles in the pinhole image, and the edges found in it. No Blender needed."""
import numpy as np

NEAR = 0.02
CREASE_COS = np.cos(np.radians(20))
DEPTH_TOL = 0.006  # relative 1/z jump that counts as a depth discontinuity

KIND_DEPTH, KIND_NORMAL, KIND_MATERIAL = 0, 1, 2


def _clip_near(tris, ids):
    """Cut triangles at z = NEAR; a triangle may become two."""
    front = tris[..., 2] > NEAR
    count = front.sum(1)
    out, out_ids = [tris[count == 3]], [ids[count == 3]]
    for tri, mask, i in zip(tris[(count > 0) & (count < 3)], front[(count > 0) & (count < 3)],
                            ids[(count > 0) & (count < 3)]):
        poly = []
        for a in range(3):
            b = (a + 1) % 3
            if mask[a]:
                poly.append(tri[a])
            if mask[a] != mask[b]:
                t = (NEAR - tri[a, 2]) / (tri[b, 2] - tri[a, 2])
                poly.append(tri[a] + t * (tri[b] - tri[a]))
        for k in range(1, len(poly) - 1):
            out.append(np.array([[poly[0], poly[k], poly[k + 1]]]))
            out_ids.append(np.array([i]))
    return np.concatenate(out), np.concatenate(out_ids)


def rasterize(optical, f, width, height):
    """optical: (n, 3, 3) triangles in the optical frame. Returns triangle index (-1 = empty) and 1/z.

    Scanline: the three half-planes give each (triangle, row) its pixel span, so long thin
    triangles cost only the pixels they cover.
    """
    zbuf = np.zeros(width * height)
    tbuf = np.full(width * height, -1, np.int64)
    tris, ids = _clip_near(optical, np.arange(len(optical)))
    inv = 1 / tris[..., 2]
    x = tris[..., 0] * inv * f + width / 2 - 0.5  # pixel-index coordinates
    y = tris[..., 1] * inv * f + height / 2 - 0.5
    x0 = np.clip(np.ceil(x.min(1)), 0, width).astype(np.int64)
    x1 = np.clip(np.floor(x.max(1)), -1, width - 1).astype(np.int64)
    y0 = np.clip(np.ceil(y.min(1)), 0, height).astype(np.int64)
    y1 = np.clip(np.floor(y.max(1)), -1, height - 1).astype(np.int64)
    area = (x[:, 1] - x[:, 0]) * (y[:, 2] - y[:, 0]) - (x[:, 2] - x[:, 0]) * (y[:, 1] - y[:, 0])
    keep = (x1 >= x0) & (y1 >= y0) & (np.abs(area) > 1e-9)
    x, y, inv, x0, x1, y0, y1, area, ids = (a[keep] for a in (x, y, inv, x0, x1, y0, y1, area, ids))

    # Barycentric weights as planes: w_i(px, py) = a_i*px + b_i*py + c_i
    j, k = [1, 2, 0], [2, 0, 1]
    a = (y[:, j] - y[:, k]) / area[:, None]
    b = (x[:, k] - x[:, j]) / area[:, None]
    c = (x[:, j] * y[:, k] - x[:, k] * y[:, j]) / area[:, None]
    za, zb, zc = (a * inv).sum(1), (b * inv).sum(1), (c * inv).sum(1)

    rows = y1 - y0 + 1
    tri = np.repeat(np.arange(len(rows)), rows)
    py = y0[tri] + np.arange(len(tri)) - np.repeat(np.cumsum(rows) - rows, rows)
    left, right = x0[tri].astype(float), x1[tri].astype(float)
    for edge in range(3):
        slope = a[tri, edge]
        rest = b[tri, edge] * py + c[tri, edge] + 1e-7
        with np.errstate(divide="ignore", invalid="ignore"):
            cross = -rest / slope
        left = np.where(slope > 1e-12, np.maximum(left, cross), left)
        right = np.where(slope < -1e-12, np.minimum(right, cross), right)
        right = np.where((np.abs(slope) <= 1e-12) & (rest < 0), -1.0, right)
    start = np.ceil(np.clip(left, 0, width)).astype(np.int64)
    length = np.maximum(np.floor(np.clip(right, -1, width - 1)).astype(np.int64) - start + 1, 0)
    tri, py, start, length = (v[length > 0] for v in (tri, py, start, length))

    end = np.cumsum(length)
    total = int(end[-1]) if len(end) else 0
    cuts = np.searchsorted(end, np.arange(2_000_000, total, 2_000_000))
    for lo, hi in zip(np.r_[0, cuts], np.r_[cuts, len(length)]):  # chunks bound the memory
        n = length[lo:hi]
        t = np.repeat(tri[lo:hi], n)
        yy = np.repeat(py[lo:hi], n)
        xx = np.repeat(start[lo:hi], n) + np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
        pixel = yy * width + xx
        depth = za[t] * xx + zb[t] * yy + zc[t]
        np.maximum.at(zbuf, pixel, depth)
        won = depth >= zbuf[pixel]
        tbuf[pixel[won]] = ids[t[won]]
    return tbuf.reshape(height, width), zbuf.reshape(height, width)


def depth_planes(optical, f, width, height):
    """Per triangle (a, b, c) with 1/z = a*ix + b*iy + c at pixel index (ix, iy), and the unit normal."""
    normal = np.cross(optical[:, 1] - optical[:, 0], optical[:, 2] - optical[:, 0])
    normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-20)
    d = (normal * optical[:, 0]).sum(1)
    d = np.where(np.abs(d) < 1e-9, 1e-9, d)
    a, b = normal[:, 0] / f / d, normal[:, 1] / f / d
    c = normal[:, 2] / d + a * (0.5 - width / 2) + b * (0.5 - height / 2)
    return np.stack([a, b, c], 1), normal


def find_edges(tbuf, zbuf, planes, normals, tri_material, tri_shell):
    """Edge points between neighbouring pixels: continuous pinhole coords, kind, shell flag, 1/z."""
    points, kinds, shells, depths = [], [], [], []
    for axis in (1, 0):
        first = (slice(None), slice(None, -1)) if axis else (slice(None, -1), slice(None))
        second = (slice(None), slice(1, None)) if axis else (slice(1, None), slice(None))
        ta, tb = tbuf[first], tbuf[second]
        iy, ix = np.nonzero(ta != tb)
        a, b = ta[iy, ix], tb[iy, ix]
        jy, jx = iy + (axis == 0), ix + (axis == 1)
        za, zb = zbuf[iy, ix], zbuf[jy, jx]
        empty = (a < 0) | (b < 0)

        # Surfaces that meet agree on 1/z at the shared pixel border; a depth step does not.
        mx, my = (ix + jx) / 2, (iy + jy) / 2
        pa = planes[a, 0] * mx + planes[a, 1] * my + planes[a, 2]
        pb = planes[b, 0] * mx + planes[b, 1] * my + planes[b, 2]
        depth = empty | (np.abs(pa - pb) > DEPTH_TOL * np.maximum(za, zb))
        crease = ~empty & (np.abs((normals[a] * normals[b]).sum(1)) < CREASE_COS)
        material = ~empty & (tri_material[a] != tri_material[b])
        edge = depth | crease | material
        kind = np.where(depth, KIND_DEPTH, np.where(crease, KIND_NORMAL, KIND_MATERIAL))
        shell = np.where(a < 0, True, tri_shell[a]) & np.where(b < 0, True, tri_shell[b])
        points.append(np.stack([ix + (1.0 if axis else 0.5), iy + (0.5 if axis else 1.0)], 1)[edge])
        kinds.append(kind[edge])
        shells.append(shell[edge])
        depths.append(np.maximum(za, zb)[edge])
    return tuple(np.concatenate(v) for v in (points, kinds, shells, depths))
