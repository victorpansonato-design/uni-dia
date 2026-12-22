"""Pixel marks in the photos turned into positions on room planes, with the cameras in force at build time.

marks.json holds [photo, column, row] in the 960x1280 frames of data/cameras.json. Because the ray is cast again on
every build, a corrected scale or camera moves the traced features with the rest of the room.
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[3]


def quaternion_matrix(q):
    x, y, z, w = np.asarray(q, float) / np.linalg.norm(q)
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


class Camera:
    def __init__(self, record):
        self.f, self.cx, self.cy, self.k1, self.k2 = record["params"]
        self.center = np.array(record["position"], float)
        self.error = record["reprojErrorPx"]
        self.rotation = quaternion_matrix(record["quaternion"])

    def project(self, points):
        """Pixels of project points, NaN when behind the camera."""
        c = (np.asarray(points, float) - self.center) @ self.rotation
        depth = np.where(c[..., 2] < -1e-6, -c[..., 2], np.nan)
        x, y = c[..., 0] / depth, -c[..., 1] / depth
        r2 = x * x + y * y
        k = self.f * (1 + self.k1 * r2 + self.k2 * r2 * r2)
        return np.stack([x * k + self.cx, y * k + self.cy], -1)

    def ray(self, pixel):
        d = (np.asarray(pixel, float) - (self.cx, self.cy)) / self.f
        u = d.copy()
        for _ in range(30):
            r2 = u @ u
            u = d / (1 + self.k1 * r2 + self.k2 * r2 * r2)
        return self.rotation @ np.array([u[0], -u[1], -1])

    def hit(self, pixel, point, normal):
        """Intersection of the pixel's ray with a plane."""
        d = self.ray(pixel)
        t = (np.asarray(point, float) - self.center) @ np.asarray(normal, float) / (d @ np.asarray(normal, float))
        return self.center + d * t


def cameras():
    return {r["id"]: Camera(r) for r in json.loads((ROOT / "data/cameras.json").read_text(encoding="utf8"))}


def details(base):
    """Sizes of room/details.json. Photo estimates follow the global scale, standard products and counts do not."""
    sizes = json.loads((Path(__file__).parent / "details.json").read_text(encoding="utf8"))
    ref = sizes["scaleReference"]
    factor = base[ref["key"]] / ref["value"]
    fixed = lambda x: x[1].startswith("product") or isinstance(x[0], int)
    return {k: x[0] if fixed(x) else (np.asarray(x[0]) * factor).tolist() for k, x in sizes.items() if isinstance(x, list)}


class Marks:
    """Reads marks.json. Rays are cast in the measured room; results then follow any --scale factor in x and z."""

    def __init__(self, base, values):
        self.data = json.loads((Path(__file__).parent / "marks.json").read_text(encoding="utf8"))
        self.cameras = cameras()
        self.base = base
        self.stretch = np.array([values["W"] / base["W"], values["Y"] / base["Y"], values["L"] / base["L"]])

    def __getitem__(self, path):
        node = self.data
        for key in path.split("."):
            node = node[int(key)] if isinstance(node, list) else node[key]
        return node

    def on_line(self, mark, a, b):
        """Point of the line a-b (measured metres) closest to the mark's ray. Two-point marks give two points."""
        cam, pixels = self.cameras[mark[0]], np.reshape(mark[1:], (-1, 2))
        a, u = np.asarray(a, float), np.asarray(b, float) - np.asarray(a, float)
        out = []
        for pixel in pixels:
            d, w = cam.ray(pixel), a - cam.center
            m = np.array([[u @ u, -(u @ d)], [u @ d, -(d @ d)]])
            out.append(a + u * np.linalg.solve(m, [-(u @ w), -(d @ w)])[0])
        return np.array(out) * self.stretch

    def on_plane(self, mark, point, normal):
        cam = self.cameras[mark[0]]
        return np.array([cam.hit(p, point, normal) for p in np.reshape(mark[1:], (-1, 2))]) * self.stretch
