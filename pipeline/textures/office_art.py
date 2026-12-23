"""Drawn pictures of the refurbished student office: glass blocks, floor symbol, queue screen and the outline of the wall sign.

Run with tools/venv-light: python pipeline/textures/office_art.py
"""
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/office/art"
OUT.mkdir(parents=True, exist_ok=True)


def blocks(columns=17, rows=4, n=128):
    """Glass block screen with daylight behind it: each block has its own tone, darker towards its rim."""
    rng = np.random.default_rng(11)
    y, x = np.mgrid[0:rows * n, 0:columns * n] / n
    i, j = y.astype(int), x.astype(int)
    u, v = x % 1 - .5, y % 1 - .5
    edge = .5 - np.maximum(abs(u), abs(v))
    tone = rng.uniform(.9, 1, (rows, columns))[i, j] * (.94 + .06 * np.cos(9 * u + rng.uniform(0, 6, (rows, columns))[i, j]) * np.cos(8 * v))
    tone *= np.clip((edge - .03) / .1, .55, 1)
    warm = np.array([1, .87, .66]) * (1 - .12 * rng.random((rows, columns))[i, j][..., None] * (0, .3, .8))
    glass = tone[..., None] * warm
    joint = np.array([.52, .45, .36])
    k = np.clip((edge - .045) / .012, 0, 1)[..., None]
    Image.fromarray(((joint * (1 - k) + glass * k).clip(0, 1) * 255).astype(np.uint8)).save(OUT / "blocks.jpg", quality=92)


def wheelchair(n=1024):
    """International symbol of access, drawn at four times the size and reduced."""
    image = Image.new("L", (n, n), 0)
    draw = ImageDraw.Draw(image)
    p = lambda *q: [tuple(v * n for v in c) for c in q]
    line = lambda pts, w: (draw.line(p(*pts), 255, int(w * n), joint="curve"),
                           [draw.ellipse([(x - w / 2) * n, (y - w / 2) * n, (x + w / 2) * n, (y + w / 2) * n], 255) for x, y in pts])
    draw.ellipse([.345 * n, .05 * n, .485 * n, .19 * n], 255)
    line([(.425, .26), (.445, .56), (.70, .56), (.80, .83), (.88, .80)], .075)
    line([(.44, .38), (.64, .38)], .06)
    ring = Image.new("L", (n, n), 0)
    ImageDraw.Draw(ring).arc([.15 * n, .40 * n, .69 * n, .94 * n], 20, 245, 255, int(.07 * n))
    image = Image.fromarray(np.maximum(np.asarray(image), np.asarray(ring))).resize((n // 2, n // 2), Image.LANCZOS)
    out = Image.new("RGBA", image.size, (246, 246, 244, 255))
    out.putalpha(image)
    out.save(OUT / "wheelchair.png")


def sign():
    """The mark as a solid plate: colour filled to the border, plus its outline in units of its own width."""
    mark = Image.open(ROOT / "assets/graphics/entrance-logo.png").convert("RGBA")
    alpha = np.asarray(mark)[..., 3] > 127
    rows, columns = np.where(alpha.any(1))[0], np.where(alpha.any(0))[0]
    box = (columns[0], rows[0], columns[-1] + 1, rows[-1] + 1)
    mark, alpha = mark.crop(box), alpha[box[1]:box[3], box[0]:box[2]]
    h, w = alpha.shape
    blue = np.asarray(mark)[h // 2, np.where(alpha[h // 2])[0][2], :3]
    plate = Image.new("RGBA", mark.size, (*map(int, blue), 255))
    plate.alpha_composite(mark)
    plate.convert("RGB").resize((2048, round(2048 * h / w)), Image.LANCZOS).save(OUT / "sign.png")
    top, bottom = alpha.argmax(0), h - 1 - alpha[::-1].argmax(0)
    ring = [(x, bottom[x]) for x in range(0, w)] + [(x, top[x]) for x in range(w - 1, -1, -1)]

    def simplify(points, tolerance):
        points = np.asarray(points, float)
        keep, stack = {0, len(points) - 1}, [(0, len(points) - 1)]
        while stack:
            a, b = stack.pop()
            if b - a < 2:
                continue
            d = points[b] - points[a]
            q = points[a + 1:b] - points[a]
            far = abs(d[0] * q[:, 1] - d[1] * q[:, 0]) / max(np.hypot(*d), 1e-9)
            k = int(far.argmax())
            if far[k] > tolerance:
                keep.add(a + 1 + k)
                stack += [(a, a + 1 + k), (a + 1 + k, b)]
        return points[sorted(keep)]
    ring = simplify(ring, w / 1500)
    outline = [[round(x / w, 5), round((h - y) / w, 5)] for x, y in ring]
    (OUT / "sign.json").write_text(json.dumps({"aspect": h / w, "blue": "#%02x%02x%02x" % tuple(blue), "outline": outline}))
    print("sign", len(outline), "points, aspect", round(h / w, 4))
    # Queue screen. Zeros on purpose: it shows where the call appears, not a real one.
    w, h = 1920, 1080
    y, x = np.mgrid[0:h, 0:w]
    glow = np.exp(-(((x - w / 2) / 930) ** 2 + ((y - h / 2) / 570) ** 2))[..., None]
    screen = Image.fromarray((np.array([10, 20, 52]) * (1 - glow) + np.array([26, 48, 110]) * glow).astype(np.uint8)).convert("RGBA")
    small = mark.resize((560, round(560 * mark.height / mark.width)), Image.LANCZOS)
    screen.alpha_composite(small, ((w - small.width) // 2, 90))
    draw = ImageDraw.Draw(screen)

    def text(at, body, size, colour, weight=700):
        font = ImageFont.truetype(str(ROOT / ".work/fonts/Sora.ttf"), size)
        font.set_variation_by_axes([weight])
        draw.text(at, body, font=font, fill=colour, anchor="mm")
    for middle, label, value in ((w * .31, "SENHA", "000"), (w * .77, "GUICHÊ", "00")):
        text((middle, 400), label, 118, (190, 206, 242), 600), text((middle, 690), value, 370, (255, 255, 255))
    draw.line([(w * .585, 340), (w * .585, 880)], (120, 145, 205), 6)
    screen.convert("RGB").save(OUT / "screen.png")


def garden(w=768, h=384):
    """Trees out of focus under a bright sky, as seen at the end of the corridor."""
    rng = np.random.default_rng(6)
    soft = lambda k: np.asarray(Image.fromarray((rng.random((h // k, w // k)) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float) / 255
    leaf = .5 * soft(48) + .3 * soft(16) + .2 * soft(6)
    y = np.mgrid[0:h, 0:w][0] / h
    crown = np.clip((y - .18 + (soft(64) - .5) * .5) / .14, 0, 1)[..., None]
    green = np.array([.36, .50, .22]) * (.45 + 1.1 * leaf[..., None])
    image = np.array([.93, .97, 1.]) * (1 - crown) + green * crown
    Image.fromarray((image.clip(0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3)).save(OUT / "garden.jpg", quality=90)


def rooms(w=2048, h=512):
    """Classrooms behind the glazing across the corridor, out of focus: pale walls, light fittings, blinds, doors and stacked chairs."""
    rng = np.random.default_rng(9)
    image = Image.new("RGB", (w, h), (150, 160, 166))
    draw = ImageDraw.Draw(image)
    for y in range(h):                             # darker towards the floor
        k = y / h
        draw.line([(0, y), (w, y)], tuple(int(v * (1.02 - .42 * max(0, k - .45))) for v in (150, 160, 166)))
    draw.rectangle([0, 0, w, h * .2], fill=(118, 122, 122))
    for i in range(9):
        x = i * w / 9
        for q in range(2):
            a = x + (.18 + .42 * q) * w / 9
            draw.rectangle([a, h * (.07 + .05 * q), a + w * .035, h * (.085 + .05 * q)], fill=(250, 252, 255))
        kind = rng.integers(3)
        if kind == 0:                              # blinds
            for j in range(12):
                a = x + (.08 + .07 * j) * w / 9
                draw.rectangle([a, h * .24, a + w * .0055, h * .74], fill=(188, 196, 200))
        elif kind == 1:                            # door ajar to a bright room
            draw.rectangle([x + .3 * w / 9, h * .3, x + .62 * w / 9, h * .97], fill=(92, 98, 104))
            draw.rectangle([x + .34 * w / 9, h * .33, x + .5 * w / 9, h * .97], fill=(196, 202, 200))
        else:                                      # white board
            draw.rectangle([x + .12 * w / 9, h * .34, x + .84 * w / 9, h * .62], fill=(214, 219, 221))
        for j in range(int(rng.integers(2, 6))):
            a, t = x + rng.uniform(.05, .85) * w / 9, h * rng.uniform(.70, .76)
            draw.rounded_rectangle([a, t, a + w * .012, t + h * .11], 6, fill=(44, 48, 54))
            draw.rectangle([a + 3, t + h * .15, a + w * .012 - 3, t + h * .17], fill=(52, 56, 62))
    image.filter(ImageFilter.GaussianBlur(3.5)).save(OUT / "rooms.jpg", quality=90)


garden()
rooms()
blocks()
wheelchair()
sign()
