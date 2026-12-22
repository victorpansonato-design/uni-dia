"""Believable B-mode picture: speckle in polar coordinates, a kidney with its bright sinus, gut gas shadow. No patient data."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as nd
ROOT = Path(__file__).resolve().parents[3]
rng = np.random.default_rng(12)
W, H = 1280, 720
R, A = 620, 700                      # samples along depth and angle
r, a = np.mgrid[0:R, 0:A].astype(float)
r /= R; a = (a / A - .5)
def tissue(sr, sa):
    n = nd.gaussian_filter(rng.normal(size=(R, A)), (sr, sa)) + 1j * nd.gaussian_filter(rng.normal(size=(R, A)), (sr, sa))
    e = np.abs(n); return e / e.mean()
speck = .72 * tissue(1.5, 3.6) + .28 * tissue(3, 8)
soft = nd.gaussian_filter(rng.normal(size=(R, A)), (22, 60)); soft /= soft.std()
base = .30 + .05 * soft
half = np.radians(33); r0 = .16
rr = r0 + r * (1 - r0); X = rr * np.sin(a * 2 * half); Y = rr * np.cos(a * 2 * half)
def oval(cx, cy, rx, ry, t):
    t = np.radians(t); x, y = X - cx, Y - cy
    u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t)
    return np.hypot(u / rx, v / ry), np.arctan2(v / ry, u / rx)
wob = 1 + .03 * soft
def mix(b, m, v): return b * (1 - m) + v * m
S = lambda d, w: 1 / (1 + np.exp(np.clip(d / w, -40, 40)))
q, th = oval(.01, .56, .215, .118, -10); q = q * wob
base = mix(base, S(q - 1.08, .02), .74)                       # capsule
base = mix(base, S(q - 1.0, .02), .185)                       # cortex
p = .5 + .5 * np.cos(th * 9 + .6)
base = mix(base, S(np.abs(q - .66) - .13, .03) * (p > .55) * .8, .07)      # medullary pyramids
base = mix(base, S(q - (.46 + .06 * np.cos(5 * th)), .05), .66)            # sinus fat
q2, _ = oval(.0, .565, .045, .014, -10); base = mix(base, S(q2 - 1, .12), .05)
for d, w, v in ((.205, .006, .85), (.235, .004, .5), (.262, .007, .75), (.305, .004, .42)):
    base = mix(base, np.exp(-((rr + .012 * np.sin(a * 7 + d * 40) - d) / w) ** 2), v)
q3, _ = oval(-.30, .40, .10, .06, 25); base = mix(base, S(np.abs(q3 * wob - 1) - .10, .05), .72); base = mix(base, S(q3 - .8, .06), .10)
q4, _ = oval(.30, .63, .06, .05, 0); base = mix(base, S(q4 - 1, .05), .02)      # vessel
base *= 1 + .45 * S(np.abs(X - .30) - .05, .01) * (Y > .68)
base = mix(base, np.exp(-((Y - .86 - .05 * np.sin(X * 6)) / .010) ** 2) * .9, .8)  # diaphragm-like deep line
gain = np.interp(rr, [.16, .3, .6, .85, 1], [1.05, 1, .95, .75, .45])
polar = np.clip(base * speck * gain * 1.25, 0, 1.2) ** .82
img = Image.new("RGB", (W, H), (6, 9, 10)); d = ImageDraw.Draw(img)
yy, xx = np.mgrid[0:H, 0:W].astype(float); cx, cy, sc = 560, -62, 745
dx, dy = (xx - cx) / sc, (yy - cy) / sc; rad, ang = np.hypot(dx, dy), np.arctan2(dx, dy)
val = nd.map_coordinates(polar, [(rad - r0) / (1 - r0) * R, (ang / (2 * half) + .5) * A], order=1, cval=0)
val = nd.gaussian_filter(val, .6) * ((np.abs(ang) < half) & (rad > r0) & (rad < 1))
g = np.clip(val, 0, 1)[..., None] * [236, 244, 246]
img = Image.fromarray(np.uint8(np.maximum(np.asarray(img), g))); d = ImageDraw.Draw(img)
def F(name, size, weight):
    f = ImageFont.truetype(str(ROOT / f".work/fonts/{name}.ttf"), size)
    try: f.set_variation_by_axes([weight] if name == "Sora" else [14, weight])
    except Exception: pass
    return f
G = (52, 211, 120)
d.text((36, 30), "Rim", font=F("Sora", 62, 600), fill="white"); d.text((38, 106), "Cão · corte longitudinal", font=F("Inter", 26, 400), fill=(170, 196, 184))
for i in range(11): d.line((966, 70 + i * 58, 966 + (22 if i % 5 == 0 else 12), 70 + i * 58), fill=(150, 170, 165), width=2)
for i in range(60): v = 255 - i * 4; d.rectangle((1218, 80 + i * 4, 1238, 84 + i * 4), fill=(v, v, v))
P, Q = (415, 392), (716, 330)
for x, y in (P, Q): d.line((x - 13, y, x + 13, y), fill=G, width=3); d.line((x, y - 13, x, y + 13), fill=G, width=3)
for i in range(0, 30, 2):
    t0, t1 = i / 30, (i + 1) / 30; d.line((P[0] + (Q[0] - P[0]) * t0, P[1] + (Q[1] - P[1]) * t0, P[0] + (Q[0] - P[0]) * t1, P[1] + (Q[1] - P[1]) * t1), fill=G, width=2)
for i, t in enumerate(("Modo B", "Doppler", "Medir", "Congelar")):
    y = 372 + i * 78; on = i == 0
    d.rounded_rectangle((1030, y, 1244, y + 60), 14, fill=G if on else (24, 34, 32)); d.text((1137, y + 30), t, font=F("Inter", 26, 600), fill=(4, 26, 14) if on else (206, 220, 214), anchor="mm")
img.save(ROOT / "assets/event/s02/ultrasound.png")
