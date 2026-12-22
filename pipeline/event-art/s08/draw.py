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



indigo, frost = "#6366f1", "#afc9ff"
im = Image.new("RGB", (1660, 2048), "#0e0f25")
d = ImageDraw.Draw(im)
for i in range(128):
    t = i / 127
    y = 1370 - 1450*t
    cx = 1350 - 330*cos(t*5)
    r = 500 - 230*sin(10*t)
    c = (41+int(66*t), 36+int(73*t), 86+int(167*t))
    pts = [(cx+r*cos(a*.02*pi), y+r*.19*sin(a*.02*pi)+70*sin(3*a*.02*pi+14*t)) for a in range(101)]
    d.line(pts, c, 4)
title(104, 255, "DESAFIO", 46, frost, 620, font="Inter")
title(96, 383, "Meu primeiro", 110)
title(96, 507, "app", 110)
title(345, 507, "</>", 100, indigo, 500)
im.save(OUT / "wall.png")

im = Image.new("RGB", (1280, 720), "#181921")
d = ImageDraw.Draw(im)
d.rectangle((0, 0, 1280, 59), "#292a34")
title(640, 30, "Visual Studio Code", 32, WHITE, 530, "mm", "Inter")
d.rectangle((0, 60, 64, 720), "#22242f")
d.rectangle((17, 89, 38, 116), outline=frost, width=3)
d.rectangle((26, 98, 47, 125), "#22242f", frost, 3)
d.ellipse((19, 158, 41, 180), outline=frost, width=3)
d.line((37, 176, 48, 187), frost, 4)
d.line([(21, 225), (45, 242), (21, 259), (21, 225)], frost, 3)
d.rectangle((65, 60, 330, 122), "#25273a")
d.line((65, 60, 330, 60), indigo, 5)
title(88, 92, "JS   app.js      ×", 29, "#ffe16f")
for i, (line, c) in enumerate([
    ("// Meu primeiro app", "#87bf94"),
    ("const botao = document", "#84caff"),
    ('    .querySelector("button");', "#ffb894"),
    ("", WHITE),
    ("botao.onclick = () => {", "#c6a2ff"),
    ('    botao.textContent = "Olá!";', "#ffc991"),
    ("};", "#c6a2ff"),
]):
    title(109, 188+i*68, line, 42, c, 500, font="Inter")
d.rectangle((812, 60, 1279, 690), "#26293d")
title(850, 96, "Prévia", 29, frost)
d.rounded_rectangle((870, 151, 1220, 617), 36, "#f2f4ff")
title(1045, 293, "</>", 75, indigo, 550, "mm")
title(1045, 382, "Meu primeiro app", 31, "#171a33", 670, "mm")
d.rounded_rectangle((924, 448, 1166, 522), 34, "#5452dd")
title(1045, 482, "Clique aqui", 33, WHITE, 550, "mm")
d.rectangle((0, 680, 1280, 720), "#1c64b5")
title(36, 700, "main", 18)
title(1040, 700, "{ }  JavaScript", 23)
im.save(OUT / "editor.png")
