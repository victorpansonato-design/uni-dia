"""Colour difference per surface and misalignment between model edges and photo edges."""
import cv2
import numpy as np
from scipy.spatial import cKDTree

LUMA = np.array([0.2126, 0.7152, 0.0722])


def to_linear(srgb):
    """sRGB in [0, 1] -> linear."""
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def to_srgb(linear):
    linear = np.clip(linear, 0, 1)
    return np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)


def lab(linear):
    """Linear sRGB (..., 3) -> CIELAB, D65."""
    xyz = linear @ np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]]).T
    t = xyz / [0.95047, 1.0, 1.08883]
    f = np.where(t > (6 / 29) ** 3, np.cbrt(np.maximum(t, 0)), t / (3 * (6 / 29) ** 2) + 4 / 29)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def delta_e2000(one, two):
    l1, a1, b1 = np.moveaxis(np.asarray(one, float), -1, 0)
    l2, a2, b2 = np.moveaxis(np.asarray(two, float), -1, 0)
    c_mean = (np.hypot(a1, b1) + np.hypot(a2, b2)) / 2
    g = 0.5 * (1 - np.sqrt(c_mean ** 7 / (c_mean ** 7 + 25.0 ** 7)))
    a1, a2 = a1 * (1 + g), a2 * (1 + g)
    c1, c2 = np.hypot(a1, b1), np.hypot(a2, b2)
    h1, h2 = np.degrees(np.arctan2(b1, a1)) % 360, np.degrees(np.arctan2(b2, a2)) % 360
    grey = c1 * c2 == 0
    dh = np.where(grey, 0, (h2 - h1 + 180) % 360 - 180)
    d_light, d_chroma = l2 - l1, c2 - c1
    d_hue = 2 * np.sqrt(c1 * c2) * np.sin(np.radians(dh / 2))
    light, chroma = (l1 + l2) / 2, (c1 + c2) / 2
    hue = np.where(grey, h1 + h2, (h1 + h2 + np.where(np.abs(h1 - h2) > 180, np.where(h1 + h2 < 360, 360, -360), 0)) / 2)
    t = (1 - 0.17 * np.cos(np.radians(hue - 30)) + 0.24 * np.cos(np.radians(2 * hue))
         + 0.32 * np.cos(np.radians(3 * hue + 6)) - 0.2 * np.cos(np.radians(4 * hue - 63)))
    s_l = 1 + 0.015 * (light - 50) ** 2 / np.sqrt(20 + (light - 50) ** 2)
    s_c = 1 + 0.045 * chroma
    s_h = 1 + 0.015 * chroma * t
    rotation = -2 * np.sqrt(chroma ** 7 / (chroma ** 7 + 25.0 ** 7)) * np.sin(
        np.radians(60 * np.exp(-((hue - 275) / 25) ** 2)))
    return np.sqrt((d_light / s_l) ** 2 + (d_chroma / s_c) ** 2 + (d_hue / s_h) ** 2
                   + rotation * (d_chroma / s_c) * (d_hue / s_h))


def dominant_colour(pixels_lab, radius):
    """Boolean mask of the pixels around the most frequent colour (lightness down-weighted for shading)."""
    features = pixels_lab * [0.6, 1.0, 1.0]
    rng = np.random.default_rng(0)
    sample = features[rng.choice(len(features), min(len(features), 6000), replace=False)]
    tree = cKDTree(sample)
    seeds = sample[:300]
    centre = seeds[np.argmax(tree.query_ball_point(seeds, radius / 2, return_length=True))]
    for _ in range(8):
        centre = sample[tree.query_ball_point(centre, radius)].mean(0)
    return np.linalg.norm(features - centre, axis=1) <= radius


def colour_regions(photo, render, region_ids, regions, clutter, patches, scale):
    """photo/render: linear RGB images; region_ids: per pixel index into regions (-1 = ignore);
    patches: surface -> mask of hand-picked clean pixels of that surface in this photo;
    scale: image width / 960, so the pixel counts below mean the same area at any size."""
    out = []
    size = max(3, int(round(5 * scale)) | 1)
    kernel = np.ones((size, size), np.uint8)
    area = scale * scale
    for index, info in enumerate(regions):
        mask = region_ids == index
        if mask.sum() < 200 * area:
            continue
        inner = cv2.erode(mask.astype(np.uint8), kernel).astype(bool)
        if inner.sum() < 100 * area:
            continue
        patch = inner & patches.get(info["surface"], False)
        clear = inner & ~clutter
        if patch.sum() >= 400 * area:
            sampling, candidates = "patch", patch
        elif clear.sum() >= max(400 * area, 0.02 * inner.sum()):
            sampling, candidates = "clear", clear
        else:
            sampling, candidates = "cluttered", inner
        a, b = photo[candidates], render[candidates]
        keep = dominant_colour(lab(a), 9.0 if sampling == "cluttered" else 14.0)
        if keep.sum() < 50 * area:
            continue
        mean_a, mean_b = a[keep].mean(0), b[keep].mean(0)
        lab_a, lab_b = lab(mean_a), lab(mean_b)
        out.append(dict(
            info, visiblePixels=int(mask.sum()), usedPixels=int(keep.sum()),
            inlierFraction=round(float(keep.mean()), 3),
            sampling=sampling,
            confidence="low" if sampling == "cluttered" else "high" if keep.mean() > 0.5 else "medium",
            photo={"srgb": np.rint(to_srgb(mean_a) * 255).astype(int).tolist(), "lab": lab_a.round(2).tolist()},
            render={"srgb": np.rint(to_srgb(mean_b) * 255).astype(int).tolist(), "lab": lab_b.round(2).tolist()},
            deltaE2000=round(float(delta_e2000(lab_a, lab_b)), 2)))
    return out


def long_segments(points, width, height, min_length):
    """Straight segments among pinhole edge points (straight lines stay straight without distortion)."""
    if not len(points):
        return []
    mask = np.zeros((height, width), np.uint8)
    cells = np.minimum(points.astype(int), [width - 1, height - 1])
    mask[cells[:, 1], cells[:, 0]] = 255
    found = cv2.HoughLinesP(mask, 1, np.pi / 720, 50, minLineLength=min_length, maxLineGap=3)
    if found is None:
        return []
    tree = cKDTree(points)
    taken = np.zeros((height, width), np.uint8)
    segments = []
    lines = found.reshape(-1, 4).astype(float) + 0.5
    for x0, y0, x1, y1 in sorted(lines.tolist(), key=lambda s: -np.hypot(s[2] - s[0], s[3] - s[1])):
        start, end = np.array([x0, y0]), np.array([x1, y1])
        length = np.linalg.norm(end - start)
        direction = (end - start) / length
        # Refit to the sub-pixel edge points around the Hough segment.
        along = np.linspace(0, length, int(length / 2) + 2)
        near = np.unique(np.concatenate(tree.query_ball_point(start + along[:, None] * direction, 1.6)).astype(int))
        if len(near) < 10:
            continue
        centre = points[near].mean(0)
        axis = np.linalg.svd(points[near] - centre, full_matrices=False)[2][0]
        axis = axis if axis @ direction > 0 else -axis
        t = np.arange((start - centre) @ axis, (end - centre) @ axis, 3.0)
        samples = centre + t[:, None] * axis
        cell = np.clip(samples.astype(int), 0, [width - 1, height - 1])
        fresh = taken[cell[:, 1], cell[:, 0]] == 0
        if fresh.sum() < max(10, min_length / 6):
            continue
        cv2.line(taken, (int(x0), int(y0)), (int(x1), int(y1)), 1, 7)
        segments.append((samples[fresh], axis))
    return segments


def photo_gradient(image):
    """Per-channel derivatives of the photo, in grey levels per pixel."""
    smooth = cv2.GaussianBlur(image.astype(np.float32), (0, 0), 1.0)
    return (cv2.Scharr(smooth, cv2.CV_32F, 1, 0, scale=1 / 32), cv2.Scharr(smooth, cv2.CV_32F, 0, 1, scale=1 / 32))


def search_edge(gradient, points, normals, radius):
    """Signed distance along the normal from each point to the nearest well-oriented photo edge (nan = none)."""
    offsets = np.arange(-radius, radius + 0.25, 0.5, dtype=np.float32)
    at = points[:, None, :] + normals[:, None, :] * offsets[None, :, None]
    map_x, map_y = (at[..., 0] - 0.5).astype(np.float32), (at[..., 1] - 0.5).astype(np.float32)
    gx = cv2.remap(gradient[0], map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    gy = cv2.remap(gradient[1], map_x, map_y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    across = np.abs(gx * normals[:, None, 0, None] + gy * normals[:, None, 1, None])
    total = np.sqrt(gx * gx + gy * gy)
    score = np.where(across > 0.9 * total, across, 0).max(-1)  # strongest channel, within 26 degrees
    peak = np.zeros_like(score, bool)
    peak[:, 1:-1] = (score[:, 1:-1] >= score[:, :-2]) & (score[:, 1:-1] > score[:, 2:])
    peak &= (score >= 2.0) & (score >= 0.45 * score.max(1, keepdims=True))
    distance = np.where(peak, np.abs(offsets), np.inf)
    best = distance.argmin(1)
    rows = np.arange(len(points))
    k = np.clip(best, 1, len(offsets) - 2)
    left, mid, right = score[rows, k - 1], score[rows, k], score[rows, k + 1]
    curve = left - 2 * mid + right
    sub = np.where(curve < 0, 0.5 * (left - right) / np.where(curve < 0, curve, 1), 0)
    result = offsets[k] + 0.5 * np.clip(sub, -0.5, 0.5)
    result[~np.isfinite(distance[rows, best])] = np.nan
    return result


def consistent(along, offsets, tolerance, max_slope=0.03):
    """A real edge gives offsets that vary linearly along it; clutter does not. Returns the supporting samples."""
    valid = np.flatnonzero(np.isfinite(offsets))
    if len(valid) < 8:
        return np.zeros(len(offsets), bool), None
    rng = np.random.default_rng(0)
    i, j = valid[rng.integers(len(valid), size=(2, 300))]
    span = along[j] - along[i]
    ok = np.abs(span) > 1e-6
    slope = (offsets[j[ok]] - offsets[i[ok]]) / span[ok]
    keep = np.abs(slope) <= max_slope
    slope, anchor = slope[keep], i[ok][keep]
    if not len(slope):
        return np.zeros(len(offsets), bool), None
    predicted = offsets[anchor, None] + slope[:, None] * (along[None, :] - along[anchor, None])
    support = np.abs(offsets[None, :] - predicted) <= tolerance  # nan compares False
    best = support.sum(1).argmax()
    fit = np.polyfit(along[support[best]], offsets[support[best]], 1)
    return np.abs(offsets - np.polyval(fit, along)) <= tolerance, fit


def stats(values):
    if not len(values):
        return {"median": None, "p90": None, "samples": 0}
    values = np.abs(values)
    return {"median": round(float(np.median(values)), 2), "p90": round(float(np.percentile(values, 90)), 2),
            "samples": len(values)}
