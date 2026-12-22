"""Stand 2, Veterinary Medicine: a dog whose flank opens on its organs, scanned by a working ultrasound."""
import math

import numpy as np

from .s01 import Kit


def probe(k, tip, back, color="silver"):
    """Curved-array probe; `tip` touches the skin and `back` is where the cable leaves."""
    b, tip, back = k.b, np.array(tip, float), np.array(back, float)
    d = (back - tip) / np.linalg.norm(back - tip)
    with k("black") as flat:
        b.lathe(tip, d, [(0, 0), (.020, .003), (.027, .012), (.027, .018)], flat, 20)
    with k(color) as flat:
        b.lathe(tip, d, [(.0275, .018), (.026, .034), (.016, .058), (.0145, .100), (.009, .112), (0, .112)], flat, 20)
    with k("grey") as flat:
        b.lathe(tip, d, [(.0075, .110), (.0055, .140), (0, .140)], flat, 10)
    return tip + d * .138


def curve(points, count=26):
    """Smooth line through the points (Catmull-Rom)."""
    p = np.array(points, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, max(3, count // (len(p) - 3)), endpoint=False):
            out.append(.5 * (2 * p[i] + (p[i + 1] - p[i - 1]) * t + (2 * p[i - 1] - 5 * p[i] + 4 * p[i + 1] - p[i + 2]) * t ** 2
                             + (3 * p[i] - p[i - 1] - 3 * p[i + 1] + p[i + 2]) * t ** 3))
    return np.array(out + [p[-2]])


def cart(k, u, d):
    """Ultrasound on wheels: base, column, tilted console, articulated monitor."""
    b, s = k.b, k.s
    for x in (-1, 1):
        for z in (-1, 1):
            at = np.array((u + x * .19, 0, d + z * .19))
            with k("black") as flat:
                b.lathe(at + (-.012, .035, 0), (1, 0, 0), [(0, 0), (.030, 0), (.035, .005), (.035, .019), (.030, .024), (0, .024)], flat, 20)
            b.tube(at + (0, .05, 0), at + (0, .10, 0), .010, k.steel, 10)
    with k("shell") as flat:
        b.box((u, .125, d), (.44, .055, .46), flat, .02)
        b.box((u, .44, d - .05), (.30, .58, .30), flat, .03)
        b.box((u, .825, d + .02), (.47, .05, .42), flat, .018, rotation=(8, 0, 0))
    with k("green") as flat:
        b.box((u, .60, d + .1015), (.22, .012, .004), flat, 0)
    with k("grey") as flat:
        for i in range(5):
            b.box((u, .30 + i * .03, d + .1015), (.20, .010, .004), flat, 0)
        b.box((u, .853, d + .02), (.435, .010, .375), flat, .004, rotation=(8, 0, 0))
    tilt = math.radians(8)
    top = lambda x, z, h=0: (u + x, .860 - z * math.sin(tilt) + h, d + .02 + z * math.cos(tilt))
    for r in range(4):
        for c in range(11):
            with k("white" if (r + c) % 9 else "green") as flat:
                b.box(top(-.115 + c * .023, -.135 + r * .025), (.019, .008, .020), flat, 0, rotation=(8, 0, 0))
    with k("green") as flat:
        b.lathe(top(0, .095), (0, 1, .14), [(.024, 0), (.024, .006), (.017, .014), (0, .019)], flat, 24)
    for i in range(6):
        with k("silver") as flat:
            b.lathe(top(-.165 + (i % 2) * .05, .03 + i // 2 * .045), (0, 1, .14), [(.015, 0), (.014, .014), (0, .015)], flat, 16)
    for i in range(3):
        for j in range(2):
            with k("white" if i else "amber") as flat:
                b.box(top(.10 + i * .035, .06 + j * .045), (.027, .009, .030), flat, 0, rotation=(8, 0, 0))
    # arm and monitor
    b.tube((u, .84, d - .15), (u, 1.13, d - .15), .022, k.steel, 18)
    b.lathe((u, 1.13, d - .15), (0, 1, 0), [(.030, -.02), (.030, .025), (0, .03)], k.steel, 20)
    b.tube((u, 1.13, d - .15), (u, 1.25, d - .075), .015, k.steel, 14)
    k.monitor("ultrasound", "ultrasound.png", (u, 1.29, d - .02), .53, tilt=6, color="shell", depth=.034)
    # two parked probes on the side of the console
    for i, z in enumerate((-.03, .07)):
        with k("black") as flat:
            b.lathe((u + .262, .80, d + z), (0, 1, 0), [(.024, 0), (.034, .05), (.029, .05), (.020, .002)], flat, 18)
        end = probe(k, (u + .262, .80, d + z), (u + .262, .95, d + z), "silver" if i else "white")
        with k("black") as flat:
            b.sweep(curve([end, end + (.012, .05, .01), end + (.030, -.04, .02), (u + .275, .50, d + z + .02), (u + .19, .30, d + .02 + z)]), .0045, flat, 6)


def build(s):
    k = Kit(s)
    b = k.b
    left, right = .06, 1.36
    top = k.cabinet(left, right, .07, .74, top=.80, doors=3, front="forest")
    # steel examination top with a rim and a rubber mat
    b.span((left + .02, top, .10), (right - .02, top + .014, .56), k.steel, .004, skip="-y")
    with k("forest") as flat:
        b.span((left + .06, top + .014, .13), (right - .06, top + .022, .53), flat, .003, skip="-y")

    at = np.array((.755, top + .022, .325))
    coat = s.picture("coat", "coat.png", rough=.92)
    k.mesh("dog.npz", at, 1.0, turn=0, skin=((0,), coat, lambda v: np.column_stack([(v[:, 0] / 1.12 + .46) / .86, (v[:, 1] / 1.12 + .01) / .60])),
           colors=("fur", "cut", "cream", "nose", "eye", "collar", "amber", "heart", "lung", "liver", "stomach",
                                                "spleen", "kidney", "gut"))
    # the probe rests on the flank, over the kidney the monitor shows
    cart_u, cart_d = 1.675, .60
    touch = at + np.array((.150, .425, .062)) * 1.0
    end = probe(k, touch, touch + (.055, .085, .075), "white")
    with k("black") as flat:
        b.sweep(curve([end, end + (.05, .035, .045), end + (.12, -.08, .06), (1.36, .93, .62), (1.40, .72, .72), (1.52, .60, .72)], 34), .005, flat, 7)
    cart(k, cart_u, cart_d)

    # anatomical pieces along the front edge
    k.mesh("skull.npz", (.30, top + .028, .655), 1.0, turn=24, colors=("bone", "white"))
    with k("black") as flat:
        b.span((.17, top, .595), (.45, top + .012, .725), flat, .004, skip="-y")
    b.tube((.31, top + .01, .65), (.31, top + .055, .652), .005, k.steel, 8)
    b.lathe((1.18, top, .655), (0, 1, 0), [(0, 0), (.055, 0), (.055, .012), (0, .014)], k.lacquer, 36)
    b.tube((1.18, top + .012, .650), (1.18, top + .06, .652), .005, k.steel, 8)
    k.mesh("knee.npz", (1.18, top + .245, .655), .92, turn=-28, colors=("bone", "gel", "pink"))
    # gel bottle
    with k("gel") as flat:
        b.lathe((.96, top, .665), (0, 1, 0), [(0, 0), (.026, 0), (.028, .006), (.028, .115), (.012, .135)], flat, 24)
    with k("white") as flat:
        b.lathe((.96, top + .135, .665), (0, 1, 0), [(.0125, 0), (.0125, .012), (.004, .034), (0, .035)], flat, 16)

    k.monitor("video", "video.png", (1.665, 1.90, .105), .56)
    k.done()
    s.lamp((.35, 2.10, 1.20), (.72, 1.10, .33), power=30, color="#fff2e2", size=.04, angle=40)
    s.lamp((1.25, 2.05, .20), (.85, 1.20, .25), power=18, color="#7dffb0", size=.05, angle=50)
