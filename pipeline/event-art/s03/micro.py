"""Blood smear as seen in the microscope, the glucose meter display, and the microscope's textures at 512 px."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets/event/s03"
rng = np.random.default_rng(8)
W, H = 1024, 576
yy, xx = np.mgrid[0:H * 2, 0:W * 2].astype(float)
img = np.ones((H * 2, W * 2, 3)) * [247, 238, 232]
white = [(1010, 560, 150), (1660, 250, 128), (330, 900, 120)]
cells = []
for _ in range(30000):
    x, y, r = rng.uniform(-40, W * 2 + 40), rng.uniform(-40, H * 2 + 40), rng.uniform(50, 60)
    if all((x - a) ** 2 + (y - b) ** 2 > ((r + c) * .93) ** 2 for a, b, c in cells) and all((x - a) ** 2 + (y - b) ** 2 > (r + c) ** 2 for a, b, c in white):
        cells.append((x, y, r))
    if len(cells) > 172:
        break
def stamp(x, y, R, f):
    a, b, c, d = max(0, int(y - R)), min(H * 2, int(y + R)), max(0, int(x - R)), min(W * 2, int(x + R))
    if a < b and c < d:
        f(slice(a, b), slice(c, d))
smooth = lambda d, w: 1 / (1 + np.exp(np.clip(d / w, -30, 30)))
for x, y, r in cells:
    e, t = rng.uniform(.88, 1.0), rng.uniform(0, 3.14)
    def f(a, b):
        u, v = xx[a, b] - x, yy[a, b] - y
        q = np.hypot((u * np.cos(t) + v * np.sin(t)), (-u * np.sin(t) + v * np.cos(t)) / e) / r
        m = smooth(q - 1, .018)[..., None]
        pale = np.exp(-(q / .42) ** 2.4)[..., None]
        c = np.array([222, 112, 118]) * (1 - pale * .8) + np.array([246, 214, 208]) * pale * .8
        c = c - (np.exp(-((q - .93) / .07) ** 2) * 22)[..., None]
        img[a, b] = img[a, b] * (1 - m) + c * m
    stamp(x, y, r * 1.3, f)
for i, (x, y, r) in enumerate(white):
    def f(a, b):
        u, v = xx[a, b] - x, yy[a, b] - y
        ang = np.arctan2(v, u)
        q = np.hypot(u, v) / r * (1 + .03 * np.sin(ang * 5 + i))
        m = smooth(q - 1, .02)[..., None]
        grain = rng.normal(0, 7, (*q.shape, 1))
        img[a, b] = img[a, b] * (1 - m) + (np.array([214, 190, 226]) + grain) * m
        if i == 1:
            n = np.hypot(u + 8, v - 6) / (r * .78)
        else:
            lobes = [(-.38, -.22, .34), (.02, .30, .33), (.38, -.16, .33), (-.18, .10, .17), (.22, .10, .16)]
            n = np.min([np.hypot(u / r - p, v / r - s) / k for p, s, k in lobes], 0)
        n = smooth(n - 1, .05)[..., None]
        tone = np.array([96, 48, 150]) + 16 * np.sin(u / 11)[..., None] * np.cos(v / 9)[..., None]
        img[a, b] = img[a, b] * (1 - n) + tone * n
    stamp(x, y, r * 1.3, f)
for _ in range(26):
    x, y = rng.uniform(0, W * 2), rng.uniform(0, H * 2)
    def f(a, b):
        m = smooth(np.hypot(xx[a, b] - x, yy[a, b] - y) / 13 - 1, .1)[..., None]
        img[a, b] = img[a, b] * (1 - m) + np.array([140, 90, 170]) * m
    stamp(x, y, 20, f)
im = Image.fromarray(np.uint8(np.clip(img, 0, 255))).resize((W, H), Image.LANCZOS)
def F(name, size, weight):
    f = ImageFont.truetype(str(ROOT / f".work/fonts/{name}.ttf"), size)
    f.set_variation_by_axes([weight] if name == "Sora" else [14, weight])
    return f
d = ImageDraw.Draw(im, "RGBA")
d.rectangle((0, H - 118, W, H), fill=(5, 22, 30, 232))
d.text((40, H - 59), "Sangue humano", font=F("Sora", 56, 600), fill="white", anchor="lm")
d.text((W - 40, H - 59), "Encontre o glóbulo branco", font=F("Inter", 31, 500), fill=(125, 226, 242), anchor="rm")
im = Image.fromarray(np.roll(np.asarray(im), 118, 0))                # caption on top, clear of the microscope that stands in front
im.save(OUT / "micro.png")
g = Image.new("RGB", (256, 192), (206, 222, 214)); d = ImageDraw.Draw(g)
d.text((128, 62), "Insira", font=F("Sora", 52, 700), fill=(18, 40, 44), anchor="mm"); d.text((128, 122), "a tira", font=F("Sora", 52, 700), fill=(18, 40, 44), anchor="mm")
g.save(OUT / "meter.png")
for p in (ROOT / ".work/models/industrial_microscope/textures").glob("*.jpg"):
    t = Image.open(p)
    if t.width > 512:
        t.resize((512, 512), Image.LANCZOS).save(p, quality=92)
