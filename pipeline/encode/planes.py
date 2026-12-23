"""Clean baked light on the real planes of the room instead of on the pieces of the unwrap.

A slatted wall is a hundred charts one or two texels wide, and a row of cabinet doors is four. Filtered chart by chart each one
keeps its own stain. Here every texel is dropped on the flat surface it belongs to, the whole surface goes through the network
filter as one picture, and each texel reads its value back.
"""
import numpy as np
from scipy import ndimage

DEAD = 1e-3                                        # texels sealed by another object, for instance under a batten
DEPTH = .026                                       # metres; parts this shallow belong to the plane behind them


def texel_size(position, mask):
    """Median distance on the surface between neighbouring texels of a chart."""
    pair = mask[:, 1:] & mask[:, :-1]
    step = np.linalg.norm(position[:, 1:][pair] - position[:, :-1][pair], axis=1)
    return float(np.median(step[step < .1]))


def planes(points, normals, texel, area=.12):
    """Large flat surfaces as (normal, offset), biggest first, and the plane of each texel or -1."""
    owner, found = np.full(len(points), -1), []
    # Offsets are compared per direction, and directions first: slopes of a few degrees stay apart.
    key = np.round(normals * 40).astype(int)
    _, first, direction, count = np.unique(key, axis=0, return_index=True, return_inverse=True, return_counts=True)
    direction = direction.reshape(-1)
    for d in np.argsort(-count):
        if count[d] * texel**2 < area:
            break
        inside = np.flatnonzero((direction == d) & (owner < 0))
        if not len(inside):
            continue
        n = np.median(normals[inside], 0)
        n /= np.linalg.norm(n)
        near = np.flatnonzero((normals @ n > .9995) & (owner < 0))
        offset = points[near] @ n
        order = np.argsort(offset)
        for run in np.split(order, np.flatnonzero(np.diff(offset[order]) > .001) + 1):
            if len(run) * texel**2 >= area:
                owner[near[run]] = len(found)
                found.append((n, float(np.median(offset[run]))))
    return found, owner


def axes(n):
    u = np.cross((0, 0, 1) if abs(n[2]) < .9 else (1, 0, 0), n)
    u /= np.linalg.norm(u)
    return u, np.cross(n, u)


def groups(points, normals, texel):
    """Indices of texels that share one picture, with the axes of that picture."""
    found, owner = planes(points, normals, texel)
    out = [(np.flatnonzero(owner == i), *axes(n)) for i, (n, _) in enumerate(found)]
    # Sides of battens: one direction, many shallow strips in front of the same backing.
    for i, (n, offset) in enumerate(found):
        host = points[owner == i]
        u, v = axes(n)
        flat = np.column_stack([host @ u, host @ v])
        low, high = flat.min(0) - .01, flat.max(0) + .01
        rest = np.flatnonzero((owner < 0) & (abs(points @ n - offset) < DEPTH) & (abs(normals @ n) < .05))
        at = np.column_stack([points[rest] @ u, points[rest] @ v])
        rest = rest[((at > low) & (at < high)).all(1)]
        for side in (u, -u, v, -v):
            part = rest[normals[rest] @ side > .99]
            if len(part) * texel**2 >= .12:
                owner[part] = len(found)
                out.append((part, u, v))
    return out


def fill(rgb, weight):
    """Holes take the mean of a coarser level, so nothing noisy or black reaches the filter from outside."""
    if weight.all() or min(weight.shape) < 2:
        return np.where(weight[..., None] > 0, rgb / np.maximum(weight, 1e-9)[..., None], rgb.sum((0, 1)) / max(weight.sum(), 1e-9))
    h, w = weight.shape
    even = ((0, h % 2), (0, w % 2))
    small = lambda a: sum(a[i::2, j::2] for i in (0, 1) for j in (0, 1))
    rough = fill(small(np.pad(rgb, (*even, (0, 0)))), small(np.pad(weight, even)))
    row, col = (np.clip((np.arange(n) - .5) / 2, 0, m - 1) for n, m in zip((h, w), rough.shape))
    grid = np.meshgrid(row, col, indexing="ij")
    wide = np.stack([ndimage.map_coordinates(rough[..., c], grid, order=1, mode="nearest") for c in range(3)], -1)
    return np.where(weight[..., None] > 0, rgb / np.maximum(weight, 1e-9)[..., None], wide)


def sealed(total, weight, dark):
    """Cells mostly made of black texels lie under another object. The odd ray that leaks in there is not light."""
    near = lambda a: ndimage.uniform_filter(a, 5, mode="constant")
    share = near(dark) / np.maximum(near(weight + dark), 1e-9)
    return share > .3


def blur(a, sigma):
    return ndimage.gaussian_filter(a, (sigma, sigma, 0)[:a.ndim], mode="nearest")


def settle(picture, noisy, weight, share=.8):
    """The network keeps faint stains as if they were shade. What varies less than the noise measured there is noise.
    Real shadows are many times stronger and pass whole."""
    seen = (weight > 0).astype(float)
    spread = np.square(noisy - blur(noisy, 2)).mean(-1) * seen
    noise = np.sqrt(blur(spread, 6) / np.maximum(blur(seen, 6), 1e-3))
    # Along each side in turn, so the shade that runs into a corner is part of the mean and not of the detail.
    for sigma in ((10, 0, 0), (0, 10, 0), (3, 3, 0)):
        base = ndimage.gaussian_filter(picture, sigma, mode="nearest")
        detail = picture - base
        size = np.square(detail.mean(-1)) + 1e-12
        picture = base + detail * np.clip(1 - np.square(share * noise) / size, 0, 1)[..., None]
    return picture


def clean(rgb, position, normal, mask, network, smallest=5, halo=16):
    """Returns the light and which texels were done. `network(picture)` is the noise filter."""
    done, out = np.zeros(mask.shape, bool), rgb.copy()
    points, normals, light = position[mask].astype(np.float64), normal[mask].astype(np.float64), rgb[mask]
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    texel = texel_size(position, mask)
    cell, alive = texel * 1.15, light.max(1) > DEAD
    result, finished, pictures = light.copy(), np.zeros(len(light), bool), 0
    for index, u, v in groups(points, normals, texel):
        at = np.column_stack([points[index] @ v, points[index] @ u]) / cell
        size, turn = np.linalg.eigh(np.cov(at.T))
        if size[1] > 16 * size[0]:                 # a beam that slopes lies straight in its picture
            at = at @ turn
        at -= np.floor(at.min(0))
        place = at.astype(int)
        shape = place.max(0) + 1
        joined = np.zeros(shape, bool)
        joined[tuple(place.T)] = True
        reach = max(2, round(.05 / cell))
        joined = ndimage.binary_dilation(np.pad(joined, reach), np.ones((3, 3), bool), iterations=reach)[reach:-reach, reach:-reach]
        islands, count = ndimage.label(joined, np.ones((3, 3)))
        belongs = islands[tuple(place.T)]
        for island, bounds in enumerate(ndimage.find_objects(islands), 1):
            chosen = belongs == island
            use = chosen & alive[index]
            size = [s.stop - s.start for s in bounds]
            if min(size) < smallest or max(size) < 4 * smallest or use.sum() < 200:
                continue
            origin = np.array([s.start for s in bounds]) - halo
            q = place[use] - origin
            shape = (size[0] + 2 * halo, size[1] + 2 * halo)
            total, weight, dark = np.zeros((*shape, 3)), np.zeros(shape), np.zeros(shape)
            np.add.at(total, tuple(q.T), light[index[use]]), np.add.at(weight, tuple(q.T), 1)
            np.add.at(dark, tuple((place[chosen & ~use] - origin).T), 1)
            shut = sealed(total, weight, dark)
            if (weight * ~shut).sum() < 200:
                continue
            total[shut], weight[shut] = 0, 0
            picture, near = fill(total, weight), blur(weight, 4)
            # Next to an edge the mean of many texels, or the noise of the last row would be drawn out into streaks.
            soft = (weight == 0) & (near > 1e-3)
            picture[soft] = blur(total, 4)[soft] / near[soft][:, None]
            picture = np.minimum(picture, blur(picture, 2) * 3)
            picture = settle(network(picture.astype(np.float32)), picture, weight)
            back = (at[chosen] - origin - .5).T
            result[index[chosen]] = np.stack([ndimage.map_coordinates(picture[..., c], back, order=1, mode="nearest") for c in range(3)], -1)
            finished[index[chosen]] = True
            pictures += 1
    out[mask], done[mask] = result, finished
    print(f"{pictures} planes hold {finished.mean():.0%} of the texels, {texel * 1000:.1f} mm each", flush=True)
    return out, done
