"""COLMAP RADIAL camera in the project frame (metres, Y up), as stored in data/cameras.json.

Optical frame: x right, y down, z forward. Continuous pixel coordinates have (0, 0) at the
top-left corner of the image, so the centre of pixel (i, j) is (i + 0.5, j + 0.5).
"""
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[2]
FLIP = np.diag([1.0, -1.0, -1.0])  # three.js camera (y up, -z forward) <-> optical


@dataclass
class Camera:
    id: str
    width: int
    height: int
    f: float
    cx: float
    cy: float
    k1: float
    k2: float
    position: np.ndarray
    quaternion: list

    @property
    def to_optical(self):
        """Rotation taking project-frame vectors to the optical frame."""
        return FLIP @ Rotation.from_quat(self.quaternion).as_matrix().T

    def view(self, points):
        return (np.asarray(points) - self.position) @ self.to_optical.T

    def world(self, optical):
        return optical @ self.to_optical + self.position

    def distort(self, xy):
        """Normalised pinhole coordinates -> photo pixels."""
        r2 = (xy * xy).sum(-1, keepdims=True)
        return xy * (1 + self.k1 * r2 + self.k2 * r2 * r2) * self.f + [self.cx, self.cy]

    def project(self, points):
        optical = self.view(points)
        return self.distort(optical[..., :2] / optical[..., 2:])

    def undistort(self, uv):
        """Photo pixels -> normalised pinhole coordinates (Newton on the radius)."""
        xy = (uv - [self.cx, self.cy]) / self.f
        rd = np.sqrt((xy * xy).sum(-1))
        r = rd.copy()
        for _ in range(30):
            r2 = r * r
            slope = 1 + 3 * self.k1 * r2 + 5 * self.k2 * r2 * r2
            step = (r * (1 + self.k1 * r2 + self.k2 * r2 * r2) - rd) / np.maximum(slope, 0.05)
            r -= step
            if np.abs(step).max() * self.f < 1e-4:
                break
        r2 = r * r
        residual = np.abs(r * (1 + self.k1 * r2 + self.k2 * r2 * r2) - rd).max() * self.f
        if residual > 0.01:
            raise ValueError(f"{self.id}: distortion is not invertible over the frame ({residual:.2f} px)")
        return xy * np.where(rd > 1e-12, r / np.maximum(rd, 1e-12), 1.0)[..., None]


@dataclass
class Pinhole:
    """Undistorted image with room to spare, from which the photo geometry is resampled."""
    f: float
    width: int
    height: int
    map_x: np.ndarray  # cv2.remap maps: photo pixel -> pinhole pixel index
    map_y: np.ndarray
    rays: np.ndarray  # normalised pinhole coordinates of each photo pixel
    limit: np.ndarray  # largest |x|, |y| among them

    @classmethod
    def for_camera(cls, cam, supersample=1.0):
        u, v = np.meshgrid(np.arange(cam.width) + 0.5, np.arange(cam.height) + 0.5)
        rays = cam.undistort(np.stack([u, v], -1))
        f = cam.f * supersample
        limit = np.abs(rays).reshape(-1, 2).max(0)
        half = np.ceil(limit * f).astype(int) + 3
        width, height = int(2 * half[0]), int(2 * half[1])
        map_x = (rays[..., 0] * f + width / 2 - 0.5).astype(np.float32)
        map_y = (rays[..., 1] * f + height / 2 - 0.5).astype(np.float32)
        return cls(f, width, height, map_x, map_y, rays, limit)

    def normalised(self, uv):
        """Continuous pinhole pixels -> normalised coordinates."""
        return (uv - [self.width / 2, self.height / 2]) / self.f


def load_cameras(path=None):
    records = json.loads((path or ROOT / "data/cameras.json").read_text(encoding="utf-8"))
    return {r["id"]: r for r in records}


def camera_from_record(record, width):
    """Camera rescaled to an output image of the given width."""
    if record["model"] != "RADIAL":
        raise ValueError(f"{record['id']}: unsupported camera model {record['model']}")
    scale = width / record["width"]
    f, cx, cy, k1, k2 = record["params"]
    return Camera(record["id"], width, round(record["height"] * scale), f * scale, cx * scale, cy * scale,
                  k1, k2, np.array(record["position"], float), record["quaternion"])
