"""Tray rows solved from photo marks: every lamp and slot seen in several photos ties the depth and height of its row.

data/measurements.json knows these rows to 6-19 cm (sigma), the marks to a few pixels. The solution starts at the
measured value and is held there by priors, so a row without marks keeps its measurement.
"""
import numpy as np

from .trace import Marks, details

PIXEL = 4.                                         # how well a point is known; a worse camera counts less
HELD = {"depth": .08, "drop": .03, "length": .03}  # priors in metres


def height(v, i, drop, depth):
    return v["Y"] + v["slope"] * depth / v["L"] - (v["rearStep"] if i > 6 else 0) - drop


class Views:
    """Projection of point n through camera n, vectorised."""

    def __init__(self, cameras, names):
        cams = [cameras[n] for n in names]
        self.centre = np.array([c.center for c in cams])
        self.turn = np.array([c.rotation for c in cams])
        self.blur = np.maximum([c.error for c in cams], PIXEL)
        self.f, self.cx, self.cy, self.k1, self.k2 = np.array([[c.f, c.cx, c.cy, c.k1, c.k2] for c in cams]).T

    def __call__(self, points):
        c = np.einsum("ni,nij->nj", points - self.centre, self.turn)
        depth = np.maximum(-c[:, 2], .05)
        x, y = c[:, 0] / depth, -c[:, 1] / depth
        r2 = x * x + y * y
        k = self.f * (1 + self.k1 * r2 + self.k2 * r2 * r2)
        return np.column_stack([x * k + self.cx, y * k + self.cy])


def solve(residual, p, steps=15):
    """Damped Gauss-Newton with a numeric Jacobian and soft-L1 weights."""
    p = np.asarray(p, float)
    cost = lambda r: np.sum(2 * (np.sqrt(1 + r * r) - 1))
    r, damp = residual(p), 1e-3
    for _ in range(steps):
        jac = np.column_stack([(residual(p + e) - r) / 1e-5 for e in np.eye(len(p)) * 1e-5])
        w = 1 / np.sqrt(1 + r * r)
        a, b = jac.T @ (jac * w[:, None]), jac.T @ (r * w)
        while damp < 1e6:
            step = np.linalg.solve(a + damp * np.diag(np.diag(a) + 1e-9), -b)
            after = residual(p + step)
            if cost(after) < cost(r):
                p, r, damp = p + step, after, damp * .3
                break
            damp *= 4
        else:
            break
    return p, r


def refine(base):
    """Returns the updated trayN, dropN and the lamp centres: {"tray0": ..., "lamp:C1A": x, "lampLength": ...}."""
    marks, d = Marks(base, base), details(base)
    axis, least = d["luminaire.height"] * .46, d["tray.size"] + d["tray.gap"]
    names = sorted(set(marks["caps"]) | set(marks["lit"]))
    depth0 = np.array([base[f"tray{i}"] for i in range(9)])
    drop0 = np.array([base[f"drop{i}"] for i in range(9)])
    # Lamps: one line per end of each mark. Which end is which comes from the starting guess.
    photo, row, lamp, cap, end, want = [], [], [], [], [], []
    guess = [[] for _ in names]
    for kind in ("caps", "lit"):
        for name, group in marks[kind].items():
            i, k = int(name[1]) - 1, names.index(name)
            y = height(base, i, drop0[i], depth0[i]) - axis
            for mark in group:
                pixels = np.reshape(mark[1:], (2, 2))
                xs = [marks.cameras[mark[0]].hit(q, (0, y, 0), (0, 1, 0))[0] for q in pixels]
                guess[k].append(np.mean(xs))
                for x, q in zip(xs, pixels):
                    photo.append(mark[0]), row.append(i), lamp.append(k), cap.append(kind == "caps"), want.append(q)
                    end.append(-.5 if x == min(xs) else .5)
    row, lamp, cap, end, want = map(np.array, (row, lamp, cap, end, want))
    see = Views(marks.cameras, photo)
    # Slots: only the distance to the projected centre line of the underside counts.
    slots = [(m[0], int(key[1]) - 1, q) for key, group in marks["holes"].items() for m in group for q in np.reshape(m[1:], (-1, 2))]
    slot_see, slot_row = Views(marks.cameras, [s[0] for s in slots]), np.array([s[1] for s in slots])
    slot_want = np.array([s[2] for s in slots])
    slot_x = np.array([marks.cameras[n].hit(q, (0, height(base, i, drop0[i], depth0[i]), 0), (0, 1, 0))[0] for n, i, q in slots])

    def rows(p):
        return depth0 + p[:9], np.maximum(least, drop0 + p[9:18])

    def level(p, i, x):
        depth, drop = rows(p)
        step = np.where(i > 6, base["rearStep"], 0)
        return base["Y"] + base["slope"] * depth[i] / base["L"] - step - drop[i] - base["tilt"] * x / base["W"], -depth[i]

    def residual(p):
        x = p[19:][lamp] + end * np.where(cap, d["luminaire.length"] + p[18], base["tube"])
        y, z = level(p, row, x)
        out = ((see(np.column_stack([x, y - axis, z])) - want) / see.blur[:, None]).ravel()
        ends = []
        for shift in (-.05, .05):
            y, z = level(p, slot_row, slot_x + shift)
            ends.append(slot_see(np.column_stack([slot_x + shift, y, z])))
        along = ends[1] - ends[0]
        away = slot_want - ends[0]
        across = (along[:, 0] * away[:, 1] - along[:, 1] * away[:, 0]) / np.linalg.norm(along, axis=1)
        return np.r_[out, across / slot_see.blur, p[:9] / HELD["depth"], p[9:18] / HELD["drop"], p[18] / HELD["length"]]

    p, r = solve(residual, np.r_[np.zeros(19), [np.clip(np.median(g), -base["W"], 0) for g in guess]])
    depth, drop = rows(p)
    new = {"lampLength": d["luminaire.length"] + p[18]}
    for i in range(9):
        new[f"tray{i}"], new[f"drop{i}"] = float(depth[i]), float(drop[i])
    new.update({f"lamp:{n}": float(x) for n, x in zip(names, p[19:])})
    pixels = np.abs(r[:-19]) * np.r_[np.repeat(see.blur, 2), slot_see.blur]
    print(f"rows: {len(pixels)} residuals, rms {np.sqrt(np.mean(pixels ** 2)):.1f} px, median {np.median(pixels):.1f} px, "
          f"slots median {np.median(pixels[len(want) * 2:]):.1f} px, lamp length {new['lampLength']:.3f}")
    print("rows:", " ".join(f"C{i + 1} {depth[i]:.2f}/{drop[i]:.3f}" for i in range(9)))
    return new
