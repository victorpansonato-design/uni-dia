"""Textures of the refurbished student office. Run with tools/venv-light: python pipeline/textures/office.py <folder of Poly Haven 2k diffuse jpgs>.

Sources are CC0 (polyhaven.com), listed in assets/office/credits.json. The brick is the one photographed for the event room.
"""
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/office/textures"
SOURCE = Path(sys.argv[1])


def load(name):
    return np.asarray(Image.open(SOURCE / f"{name}.jpg").convert("RGB"), np.float32) / 255


def save(name, rgb, quality=92):
    Image.fromarray((rgb.clip(0, 1) * 255 + .5).astype(np.uint8)).save(OUT / f"{name}.jpg", quality=quality)


def grade(rgb, mean, contrast=1., colour=1.):
    """Bring the picture to a mean sRGB colour, keeping `contrast` of its light and `colour` of its hue variation."""
    flat = rgb.reshape(-1, 3).mean(0)
    light = (rgb - flat).mean(2, keepdims=True)
    hue = rgb - flat - light
    return np.array(mean) / 255 + light * contrast + hue * colour


def resize(rgb, w, h):
    return np.asarray(Image.fromarray((rgb.clip(0, 1) * 255).astype(np.uint8)).resize((w, h), Image.LANCZOS), np.float32) / 255


OUT.mkdir(parents=True, exist_ok=True)
save("vinyl", grade(load("laminate_floor_02"), (152, 143, 135), 1.05, .3))
oak = grade(load("silver_oak_veneer_01"), (214, 180, 138), 1.1, .7)
save("oak-h", oak)                                   # grain along u
save("oak", np.rot90(oak).copy())                    # grain along v
weave = load("poly_wool_herringbone")
save("fabric-grey", grade(weave, (176, 174, 170), 1.25, .3))
save("fabric-navy", grade(weave, (43, 54, 82), .62, .2))
Image.MAX_IMAGE_PIXELS = None
brick = Image.open(ROOT / "assets/surfaces/brick/basecolor.png").convert("RGB").crop((1200, 0, 2384, 1660))
save("brickwork", grade(np.asarray(brick, np.float32) / 255, (178, 92, 54), 1.15, 1.35))
n = 512                                              # white square tile, 5 cm, with a soft joint
y, x = np.mgrid[0:n, 0:n] / n
rng = np.random.default_rng(3)
cell = 4
edge = np.minimum.reduce([(x * cell) % 1, 1 - (x * cell) % 1, (y * cell) % 1, 1 - (y * cell) % 1])
tone = .93 + rng.uniform(-.018, .012, (cell, cell))[(y * cell).astype(int), (x * cell).astype(int)]
tile = np.where(edge < .022, .74, tone - .05 * np.exp(-(edge - .022) / .02))
save("tile", np.repeat(tile[..., None], 3, 2) * (1, .995, .98))
(ROOT / "assets/office/credits.json").write_text(json.dumps({
    "license": "CC0, polyhaven.com", "vinyl": "laminate_floor_02", "oak": "silver_oak_veneer_01", "fabric": "poly_wool_herringbone",
    "brickwork": "assets/surfaces/brick, foto da sala do evento", "tile": "sintetizado aqui"}, indent=1, ensure_ascii=False), encoding="utf8")
