"""Procedural pictures of the hall: satin near-black floor, LED gradients and haze beams. Run: python pipeline/event-art/hall/textures.py"""
from pathlib import Path

import numpy as np
from PIL import Image

OUT = Path(__file__).resolve().parents[3] / "assets/event/hall"
rng = np.random.default_rng(4)


def noise(n, scale, stretch=1):
    """Tileable band-limited noise, zero mean and unit deviation."""
    fy, fx = np.meshgrid(np.fft.fftfreq(n) * n, np.fft.fftfreq(n) * n, indexing="ij")
    keep = np.exp(-((np.hypot(fx * stretch, fy) - scale) / (scale * .6)) ** 2)
    out = np.fft.ifft2(np.fft.fft2(rng.standard_normal((n, n))) * keep).real
    return (out - out.mean()) / out.std()


def save(name, data):
    Image.fromarray((np.clip(data, 0, 1) * 255 + .5).astype(np.uint8)).save(OUT / name)


def floor(n=1024):
    """Satin near-black vinyl, 2.4 m per repeat: even tone, fine mineral grain, roughness low enough for long reflections."""
    cloud = noise(n, 3) * .5 + noise(n, 9) * .32 + noise(n, 30) * .2
    grain = noise(n, 230)
    tone = .098 + cloud * .0012 + grain * .004
    chips = noise(n, 150) > 3.1
    tone = np.where(chips, tone + .03, tone)
    save("floor.png", np.stack([tone * .98, tone, tone * 1.10], -1))
    rough = .21 + cloud * .003
    save("floor-roughness.png", np.stack([np.zeros((n, n)), rough, np.zeros((n, n))], -1))


# Column of the atlas -> colours from the floor up (position, sRGB).
LEDS = {
    "blue": [(0, (90, 150, 255)), (.35, (38, 84, 255)), (1, (22, 22, 120))],
    "violet": [(0, (190, 120, 255)), (.4, (112, 48, 255)), (1, (44, 14, 130))],
    "lime": [(0, (225, 255, 110)), (.3, (120, 215, 60)), (.7, (30, 90, 220)), (1, (22, 22, 120))],
    "line": [(0, (128, 92, 255)), (1, (128, 92, 255))],
    "white": [(0, (255, 244, 228)), (1, (255, 244, 228))],
    "warm": [(0, (255, 176, 96)), (1, (255, 176, 96))],
    "ice": [(0, (88, 140, 255)), (1, (88, 140, 255))],
    "off": [(0, (6, 6, 10)), (1, (6, 6, 10))],
}


def leds(w=16, h=512):
    y = np.linspace(1, 0, h)
    columns = []
    for stops in LEDS.values():
        at, colors = [s[0] for s in stops], np.array([s[1] for s in stops]) / 255
        columns.append(np.repeat(np.stack([np.interp(y, at, colors[:, i]) for i in range(3)], -1)[:, None], w, 1))
    # Broad washes, dim, soft at both sides: a lamp climbing a wall. They follow the eight flat columns.
    across = np.linspace(-1, 1, w * 4)[None, :, None]
    for name in ("blue", "violet", "lime"):
        at, colors = [q[0] for q in LEDS[name]], np.array([q[1] for q in LEDS[name]]) / 255
        ramp = np.stack([np.interp(y, at, colors[:, i]) for i in range(3)], -1)[:, None]
        spread = .50 + .45 * y[:, None, None]
        columns.append(ramp * np.exp(-(across / spread) ** 2) * (.62 * (1 - y) ** .8 + .10)[:, None, None])
    save("leds.png", np.concatenate(columns, 1))


def beam(w=64, h=256):
    """Alpha along the cone: strong at the lens, gone before the floor. Left half blue, right half violet."""
    t = np.linspace(0, 1, h)[:, None]                   # 0 at the lens (top row)
    alpha = np.repeat((1 - t) ** 1.6 * .075, w, 1)
    color = np.where(np.arange(w)[None, :, None] < w // 2, np.array([.35, .52, 1.]), np.array([.62, .36, 1.]))
    save("beam.png", np.concatenate([np.broadcast_to(color, (h, w, 3)), alpha[..., None]], -1))


if __name__ == "__main__":
    floor()
    leds()
    beam()
