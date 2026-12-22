"""Run with tools/venv-tex/Scripts/python.exe. Headers use the shared hall/shoot.mjs."""
from pathlib import Path
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets/event" / Path(__file__).parent.name
WHITE = "#f5f6fb"


def title(x, y, text, size, color=WHITE, weight=600, anchor="lm", font="Sora"):
    face = ImageFont.truetype(str(ROOT / ".work/fonts" / (font + ".ttf")), size)
    face.set_variation_by_axes([weight])
    d.text((x, y), text, font=face, fill=color, anchor=anchor)



navy, blue, ice = "#071529", "#327ef7", "#78daff"
im = Image.new("RGB", (1660, 2048), navy)
d = ImageDraw.Draw(im)
for x in range(0, 1660, 34):
    for y in range(0, 2048, 34):
        d.ellipse((x, y, x+2, y+2), "#214572")
for i in range(20):
    x, y = 1190+i*40, 825-i*6
    c = [blue, "#172f5b", "#234f84", "#163967"][i % 4]
    d.line([(x-400, -2), (x-400, 55), (x, 455), (x, y), (x-78, y+78)], c, 4)
    d.ellipse((x-90, y+66, x-66, y+90), navy, c, 5)
for i in range(9):
    y = 870+i*40
    d.line([(0, y), (320, y), (510, y-190), (740, y-190)], "#205199", 4)
    d.ellipse((730, y-200, 750, y-180), navy, blue, 4)
title(107, 241, "COMANDO DE VOZ", 45, ice, 630, font="Inter")
title(91, 385, "Alexa, acenda", 144, WHITE, 680)
title(91, 554, "a luz.", 144, WHITE, 680)
for i in range(36):
    x = 543+i*14
    h = 7 + int(abs(sin(i*.4)*sin(i*.18))*57)
    d.rounded_rectangle((x, 545-h, x+6, 545+h), 3, ice)
im.save(OUT / "wall.png")

im = Image.new("RGB", (920, 800), "#122338")
d = ImageDraw.Draw(im)
title(58, 75, "Circuito interativo", 58)
title(60, 146, "Feche o circuito e observe a casa.", 39, ice, 500, font="Inter")
d.line((60, 207, 860, 207), "#34557b", 3)
for x, label in zip([170, 460, 750], ["Sala", "Suíte", "Jardim"]):
    d.rounded_rectangle((x-122, 243, x+122, 749), 16, navy, "#2b4872", 3)
    for sign, c in [(-1, blue), (1, "#d69852")]:
        t = x + sign*88
        d.line([(x, 363), (t, 363), (t, 593), (x, 593)], c, 7)
        for y in (419, 519):
            d.ellipse((t-13, y-13, t+13, y+13), navy, c, 5)
    title(x, 690, label, 46, WHITE, 620, "mm")
# Reserve the lower strip of the print sheet for the speaker's knitted sleeve.
# The repeat wraps exactly once around the device.
sheet = Image.new("RGB", (920, 1120), "#101722")
sheet.paste(im)
d = ImageDraw.Draw(sheet)
for y in range(803, 1120, 5):
    for x in range(0,920,5):
        offset = 2 if y % 10 == 3 else 0
        d.line((x+offset, y, x+offset+2, y+2), "#495264", 2)
        d.line((x+offset+1, y+3, x+offset+3, y+1), "#252e40", 2)
sheet.save(OUT / "panel.png")

# Garden: mown grass above, leaf tones in the strip below. One material for lawn and trees.
from random import Random
rng = Random(3)
grass = Image.new("RGB", (512, 512), "#1d3318")
d = ImageDraw.Draw(grass)
tones = ["#1a2f15", "#223c1b", "#2a4a20", "#335726", "#3d632c"]
for i in range(15000):
    x, y, h = rng.uniform(0, 512), rng.uniform(0, 400), rng.uniform(3, 7)
    d.line((x, y, x+rng.uniform(-2, 2), y-h), tones[min(4, int(abs(rng.gauss(1.7, 1))))], 1)
for i, c in enumerate(["#1f3a1c", "#2a4b24", "#37592b", "#456a34"]):
    d.rectangle((i*128, 400, i*128+127, 511), c)
grass.save(OUT / "garden.png")

# Emission colours of everything that shines (glow 3): signal blue and lamp amber.
glow = Image.new("RGB", (32, 16), "#459aff")
glow.paste("#c18c51", (16, 0, 32, 16))
glow.save(OUT / "glow.png")
