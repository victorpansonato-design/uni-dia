"""Run with tools/venv-tex/Scripts/python.exe. Headers use the shared hall/shoot.mjs."""
from pathlib import Path
from math import sin, cos, pi
from PIL import Image, ImageDraw, ImageFont
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / "assets/event" / Path(__file__).parent.name
WHITE = "#f5f6fb"


def title(x, y, text, size, color=WHITE, weight=600, anchor="lm", font="Sora"):
    face = ImageFont.truetype(str(ROOT / ".work/fonts" / (font + ".ttf")), size)
    face.set_variation_by_axes([weight])
    d.text((x, y), text, font=face, fill=color, anchor=anchor)



gold, ivory, ink = "#d4a017", "#ffefce", "#191315"


def scales(x, y, r, c, line):
    def path(*pts):
        d.line([(x+a*r, y+b*r) for a,b in pts], c, line, joint="curve")
    path((0,-.68), (0,.62))
    path((-.85,-.22), (0,-.46), (.85,-.22))
    path((-.46,.72), (-.2,.64), (.2,.64), (.46,.72), (-.46,.72))
    d.ellipse((x-.085*r,y-.77*r,x+.085*r,y-.60*r), outline=c, width=line)
    for t in [-.72, .72]:
        path((t-.32,.28), (t,-.25), (t+.32,.28), (t-.32,.28))
        d.arc((x+(t-.32)*r, y+.05*r, x+(t+.32)*r, y+.51*r), 0, 180, c, line)


im = Image.new("RGB", (1660, 2048), ink)
d = ImageDraw.Draw(im)
for x in range(948, 1660, 48):
    d.line((x, 0, x, 2048), "#312321", 6)
for i in range(14):
    r = 357+i*17
    d.ellipse((1276-r, 775-r, 1276+r, 775+r), outline="#84603a" if i%4 else gold, width=3)
title(94, 356, "Júri simulado", 106, ivory, 550)
title(100, 478, "Qual é o seu veredito?", 54, gold, 420, font="Inter")
im.save(OUT / "wall.png")

im = Image.new("RGB", (1280, 720), "#101721")
d = ImageDraw.Draw(im)
for i in range(22):
    x = 883+30*i
    d.line([(x-158, 0), (x, 104), (x+230, 104), (x+230, 720)], "#374151", 4)
scales(1020, 387, 188, gold, 7)
d.line((85, 240, 200, 240), gold, 5)
title(80, 341, "Núcleo de", 86, ivory, 550)
title(80, 450, "Prática Jurídica", 86, ivory, 550)
im.save(OUT / "video.png")

im = Image.new("RGB", (1050, 582), ink)
d = ImageDraw.Draw(im)
for i,role in enumerate(["Acusação", "Defesa", "Jurado"]):
    x = i*350
    d.rectangle((x+12, 12, x+338, 478), outline=gold, width=5)
    scales(x+175, 168, 105, gold, 5)
    title(x+175, 326, role, 51, ivory, 650, "mm")
    title(x+175, 412, "JÚRI SIMULADO", 23, gold, 520, "mm")
# Floor inlay on the same print sheet as the role cards
d.rounded_rectangle((22, 518, 102, 569), radius=9, fill=gold)
d.rounded_rectangle((42, 507, 81, 531), radius=4, fill=gold)
d.ellipse((43, 524, 81, 562), ink, ivory, 4)
title(126, 534, "Tire sua foto", 70, ivory, 640)
im.save(OUT / "cards.png")

# Quarter-sawn walnut. A distorted periodic field gives continuous long grain
# around the turned pieces without image seams at whole metres.
rng = np.random.default_rng(9)
y, x = np.mgrid[0:640, 0:640] * (2*pi/640)
phase = y + .013*np.sin(2*x+4*y) + .017*np.cos(x+5*y) + .003*np.sin(7*x-11*y)
grain = 8*np.sin(12*phase) + 4*np.sin(27*phase) + 3*np.sin(48*phase)
for n in range(60, 225, 7):
    grain += 1.55*np.sin(n*phase+rng.uniform(0,2*pi)+rng.integers(-3,4)*x)
grain += rng.normal(0, 3, y.shape)
color = np.array([103, 51, 30]) + grain[..., None]*np.array([1., .78, .52])
Image.fromarray(np.clip(color, 0, 255).astype('uint8')).save(OUT / "walnut.png")
