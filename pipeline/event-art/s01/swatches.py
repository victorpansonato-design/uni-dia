"""Small textures: colour palettes, walnut and the spiral disc. Run with tools/venv-tex."""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "blender/event"))
ROOT = Path(__file__).resolve().parents[3]
from palettes import PALETTES, RAMPS
sheets = {}
for sid, colors in PALETTES.items():
    a = np.zeros((512, 512, 3), np.uint8)               # upper half colours, lower half small pictures
    for i, c in enumerate(colors.values()):
        a[i // 8 * 64:i // 8 * 64 + 64, i % 8 * 64:i % 8 * 64 + 64] = [int(c[k:k + 2], 16) for k in (1, 3, 5)]
    sheets[sid] = a
n = 512
rng = np.random.default_rng(4)
def noise(sx, sy):
    k = np.fft.fftfreq(n)[:, None] ** 2 * sy ** 2 + np.fft.fftfreq(n)[None] ** 2 * sx ** 2
    x = np.fft.ifft2(np.fft.fft2(rng.normal(size=(n, n))) * np.exp(-k * 20)).real
    return x / x.std()
warp = noise(120, 14) * .35
y = np.arange(n)[:, None] / n
rings = .5 + .5 * np.sin(2 * np.pi * (y * 7 + warp))
fine = noise(60, .8)
t = np.clip(.45 + .22 * (rings - .5) + .10 * fine + .08 * noise(200, 30), 0, 1)[..., None]
wood = np.array([104, 68, 42]) * (1 - t) + np.array([204, 150, 100]) * t
for sid in ("s01",):
    Image.fromarray(np.uint8(np.clip(wood, 0, 255))).resize((384, 384), Image.LANCZOS).save(ROOT / f"assets/event/{sid}/walnut.png")
m = 384 * 3
yy, xx = np.mgrid[:m, :m] / (m / 2) - 1
r, a = np.hypot(xx, yy), np.arctan2(yy, xx)
s = np.sin(2 * a + 26 * np.sqrt(r + .01))
d = np.where((s > 0)[..., None], [245, 242, 255], [30, 14, 74])
sheets["s01"][256:, :256] = np.asarray(Image.fromarray(np.uint8(d)).resize((256, 256), Image.LANCZOS))
sheets["s03"][256:448, :256] = np.asarray(Image.open(ROOT / "assets/event/s03/meter.png").convert("RGB").resize((256, 192)))
for sid, ramps in RAMPS.items():
    for i, tones in enumerate(ramps.values()):
        t = np.linspace(-.02, 1.02, 256)
        c = np.array([[int(h[k:k + 2], 16) for k in (1, 3, 5)] for h in tones], float)
        sheets[sid][256 + 32 * i:288 + 32 * i, 256:] = np.column_stack([np.interp(t, (0, .5, 1), c[:, k]) for k in range(3)]).round()
metal = np.zeros((64, 128, 3), np.uint8)                # left steel, right gold: one material for both metals of stand 3
metal[:, :64], metal[:, 64:] = (201, 204, 209), (232, 172, 62)
Image.fromarray(metal).save(ROOT / "assets/event/s03/metal.png")
for sid, a in sheets.items():
    Image.fromarray(a).save(ROOT / f"assets/event/{sid}/palette.png")
