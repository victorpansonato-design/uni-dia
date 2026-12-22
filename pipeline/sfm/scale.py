"""Absolute scale from standard-size objects in the HD photos. Read-only on data/.

Every length is measured in the units of the structural fit (scale 1). If data/ was already
scaled, the recorded factor is divided out first, so re-running gives the same answer.
Writes .work/sfm/scale/result.json, consumed by apply_scale.py.
"""
import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1')
import cv2
import numpy as np
from scipy.optimize import minimize_scalar
from scipy.spatial.transform import Rotation

cv2.setNumThreads(1)
survey = json.loads(Path('data/measurements.json').read_text(encoding='utf8'))
K = survey['scale']['factor'] if survey['scale'].get('applied') else 1.
V = {k: v / K for k, v in survey['values'].items()}
C = {c['id']: c for c in json.loads(Path('data/cameras.json').read_text(encoding='utf8'))}
index = json.loads(Path('reference/photos-hd/index.json').read_text(encoding='utf8'))

def camera(p):
    c = C[f'p{p:02d}']
    return c['params'], np.array(c['position']) / K, Rotation.from_quat(c['quaternion']), index[f'p{p:02d}']['scaleFromLow']

def hit(p, uv, axis, val):
    """HD pixels to the plane axis = val."""
    (f, cx, cy, k1, k2), o, R, s = camera(p)
    q = ((np.asarray(uv, float).reshape(-1, 2) + .5) / s - .5 - [cx, cy]) / f
    u = q.copy()
    for _ in range(30):
        r = (u * u).sum(1, keepdims=True)
        u = q / (1 + k1 * r + k2 * r * r)
    d = R.apply(np.c_[u[:, 0], -u[:, 1], -np.ones(len(u))])
    return o + d * ((val - o[axis]) / d[:, axis])[:, None]

def rectify(p, axes, origin, size, res, fixed):
    """Orthographic view of a plane; axes = ((axis, sign), (axis, sign))."""
    (f, cx, cy, k1, k2), o, R, s = camera(p)
    n, m = int(size[0] / res), int(size[1] / res)
    U, W = np.meshgrid((np.arange(n) + .5) * res, (np.arange(m) + .5) * res)
    X = np.tile(np.array(fixed, float), (n * m, 1))
    for (axis, sign), start, grid in zip(axes, origin, (U, W)):
        X[:, axis] = start + sign * grid.ravel()
    d = R.inv().apply(X - o)
    u = np.c_[d[:, 0], -d[:, 1]] / -d[:, 2:]
    r = (u * u).sum(1, keepdims=True)
    uv = ((u * (1 + k1 * r + k2 * r * r) * f + [cx, cy] + .5) * s - .5).reshape(m, n, 2).astype(np.float32)
    return cv2.remap(cv2.imread(f'reference/photos-hd/p{p:02d}.jpg'), uv[..., 0], uv[..., 1], cv2.INTER_LINEAR).astype(float)

def period(sig, res, lo, hi, harmonic=1):
    t = np.arange(sig.shape[-1]) * res
    f = np.linspace(1 / hi, 1 / lo, 1200)
    s = (sig - sig.mean(-1, keepdims=True)) * np.hanning(len(t))
    return 1 / f[(np.abs(s @ np.exp(-2j * np.pi * np.outer(t, f * harmonic))) ** 2).sum(0).argmax()]

def tactile():
    """Tile-to-tile distance in p01, relief columns seen from inside in p31 and p35."""
    res = .001
    g = rectify(1, ((0, 1), (2, 1)), (-1., .1), (1.05, .42), res, (0, 0, 0)).sum(2)
    hp = cv2.GaussianBlur(g, (0, 0), 3) - cv2.GaussianBlur(g, (0, 0), 12)
    yy, xx = np.mgrid[-12:13, -12:13]
    centres = []
    for x0, y0 in ((90, 110), (322, 113), (556, 114), (789, 116)):
        rows = []
        for r in range(5):
            for c in range(5):
                X, Y = int(x0 + c * 45.4), int(y0 + r * 46)
                if X > 960 and r > 2:
                    continue
                s = np.clip(hp[Y - 12:Y + 13, X - 12:X + 13], 0, None)
                rows.append((c, r, X + (s * xx).sum() / s.sum(), Y + (s * yy).sum() / s.sum()))
        q = np.array(rows)
        A = np.c_[q[:, :2], np.ones(len(q))]
        centres.append(np.array([2, 2, 1]) @ np.linalg.lstsq(A, q[:, 2:], rcond=None)[0])
    centres = np.array(centres) * res + [-1., .1]
    module = np.linalg.norm(centres[-1] - centres[0]) / 3
    zref = centres[:, 1].mean()
    out = {'p01': module}
    marks = {35: (960, 828, 1060, 833.6), 31: (816.667, 1395.833, 933.333, 1399.167)}
    for p, uv in marks.items():
        h = hit(p, uv, 1, 0)
        z, (x0, x1) = h[:, 2].mean(), np.sort(h[:, 0])
        a = rectify(p, ((0, 1), (2, 1)), (x0, z - .06), (x1 - x0, .12), .001, (0, 0, 0))
        r = a[..., 0] + .5 * a[..., 1]
        pitch = period(r - cv2.blur(r, (151, 1)), .001, .038, .056)
        zc = camera(p)[1][2]
        out[f'p{p:02d}'] = 5 * pitch * (zref - zc) / (z - zc)   # floor hit is grazing: use the strip depth from p01
    return out

def bricks():
    res, L = .003, V['L']
    walls = ((12, -6., -2.15), (13, -6., -2.15), (15, -6., -2.15), (16, -1.5, -.1), (17, -6.1, -2.8), (19, -5.2, -2.15), (24, -6., -2.15))
    def one(wall):
        p, x0, x1 = wall
        y0 = .8 if p == 16 else .95
        a = rectify(p, ((0, 1), (1, -1)), (x0, 2.55), (x1 - x0, 2.55 - y0), res, (0, 0, -L))
        g = cv2.GaussianBlur(a[..., 2] - a[..., 1], (0, 0), 1)
        g = g - cv2.blur(g, (121, 121))
        n = int(.45 / res)
        height = np.median([period(g[:, i:i + n].mean(1)[None], res, .105, .13) for i in range(0, g.shape[1] - n + 1, n)])
        first = period(g[::3], res, .21, .27)
        return f'p{p:02d}', (period(g[::3], res, first * .98, first * 1.02, 2), height)
    with ThreadPoolExecutor(4) as pool:
        return dict(pool.map(one, walls))

def tubes():
    low = [(30, 4, 337, 391, 596, 359), (40, 4, 133, 408, 534, 267), (25, 3, 312, 288, 533, 253), (28, 2, 317, 240, 521, 263), (16, 8, 154, 95, 536, 72)]
    picks = [(p, j, *[v * 1.5625 for v in uv]) for p, j, *uv in low]
    picks += [(31, 4, 414, 322, 1114, 222), (38, 3, 148.4, 340.6, 925, 671.9)]
    picks += [(38, j, a / .8, 900 + b / .8, c / .8, 900 + d / .8) for j, a, b, c, d in
              ((2, 163, 125, 497, 190), (2, 658, 222, 857, 262), (1, 163, 310, 393, 333), (1, 508, 344, 675, 360), (0, 437, 421, 573, 429), (0, 733, 432, 830, 437))]
    out = {}
    for p, j, *uv in picks:
        h = hit(p, uv, 2, -V[f'tray{j}'])
        out.setdefault(f'p{p:02d}', []).append(np.linalg.norm(h[1] - h[0]))
    return {k: float(np.mean(v)) for k, v in out.items()}

def quad(p, uv, axis, val):
    h = hit(p, uv, axis, val)
    e = np.linalg.norm(np.roll(h, -1, 0) - h, axis=1)
    return (e[0] + e[2]) / 2, (e[1] + e[3]) / 2

def outlets():
    pins = {33: ([530, 467, 594, 487, 842, 490, 906, 511, 540, 722, 602, 741, 847, 748, 909, 769], (580, 1240)),
            34: ([590, 354, 645, 311, 862, 223, 915, 182, 896, 460, 946, 420, 630, 600, 683, 558], (100, 1280))}
    pitch = {}
    for p, (uv, o) in pins.items():
        h = hit(p, np.array(uv, float).reshape(-1, 2) / 6 + o, 0, 0.).reshape(4, 2, 3)
        pitch[f'p{p}'] = float(np.linalg.norm(h[:, 1] - h[:, 0], axis=1).mean())
    plate = {33: (631.7, 1279.2, 775, 1289.2, 775, 1409, 637.5, 1396.7), 34: (151.6, 1319.9, 279.4, 1263.8, 292.2, 1371, 174.5, 1433.3), 30: (206.2, 1600.8, 251.3, 1566.2, 249.6, 1619.7, 206.2, 1658.5)}
    return pitch, {f'p{p}': float(np.mean(quad(p, uv, 0, -.009))) for p, uv in plate.items()}

def signs():
    pillar = {16: (302, 594.5, 409, 592.5, 413.5, 667.5, 307.5, 668.5), 19: (561, 578, 645, 563, 647.6, 647.6, 565.7, 657), 15: (888.5, 744.6, 946, 743, 947, 784.6, 890, 788.5)}
    door = {1: (1281, 892, 1322, 883, 1322, 953, 1281, 954), 2: (1240, 752, 1302, 738, 1298, 858, 1240, 861)}
    out = {f'p{p}': quad(p, uv, 2, V['postDepth'] - V['L']) for p, uv in pillar.items()}
    out |= {f'p0{p}': quad(p, uv, 0, -.003) for p, uv in door.items()}
    return out

def split_unit():
    out = {}
    for p, uv in {31: (590.6, 812.2, 590.6, 898.9, 667.9, 943), 2: (1042.9, 471, 1041.9, 571, 994.5, 631.3)}.items():
        h = hit(p, uv, 0, 0.)
        out[f'p{p:02d}'] = np.linalg.norm(np.diff(h, axis=0), axis=1)[::-1]
    return out

def fuse(items, nu=3.):
    """Student-t in log(factor): a discordant object keeps a bounded pull."""
    y = np.log([i['factor'] for i in items])
    s = np.array([i['sigma'] for i in items])
    cost = lambda m: ((nu + 1) / 2 * np.log1p(((y - np.asarray(m)[..., None]) / s) ** 2 / nu)).sum(-1)
    grid = np.linspace(y.min(), y.max(), 801)
    m0 = grid[cost(grid).argmin()]
    m = minimize_scalar(cost, bounds=(m0 - .01, m0 + .01), method='bounded', options={'xatol': 1e-9}).x
    g = np.linspace(m - .15, m + .15, 6001)
    post = np.exp(cost(m) - cost(g))
    cdf = np.cumsum(post) / post.sum()
    w = (nu + 1) / (nu + ((y - m) / s) ** 2) / s ** 2
    return float(np.exp(m)), [float(np.exp(np.interp(q, cdf, g))) for q in (.16, .84)], w / w.sum()

if __name__ == '__main__':
    tac, bri, tub, (pin, plate), sig, spl = tactile(), bricks(), tubes(), outlets(), signs(), split_unit()
    items = []
    def add(key, label, per, nominal, sigma, note):
        value = float(np.median(list(per.values())))
        items.append(dict(id=key, object=label, measured=value, nominal=nominal, factor=nominal / value, sigma=sigma,
                          photos=sorted(per), perPhoto={k: round(float(v), 5) for k, v in sorted(per.items())}, note=note))
    add('tactileTile', 'Placa tátil de alerta 25 x 25 cm, passo placa a placa', tac, .2515, .013,
        'Placa de 250 mm e folga de 1,5 mm. Quatro placas em linha na p01 e colunas de relevo na p31 e p35.')
    add('brickLength', 'Tijolo, comprimento com junta', {k: v[0] for k, v in bri.items()}, .250, .035,
        'Bloco 24 cm e junta de 10 mm. Formato suposto: o módulo externo, medido em placas táteis, dá cerca de 258 mm.')
    add('brickHeight', 'Tijolo, fiada com junta', {k: v[1] for k, v in bri.items()}, .125, .035,
        'Bloco 11,5 cm e junta de 10 mm. A junta horizontal aparente é mais grossa que 10 mm.')
    add('tube', 'Tubo T8 de 1,20 m, trecho visível', tub, 1.17, .032,
        'Desconto de 30 mm +- 30 mm pelo encaixe nas ponteiras, suposto.')
    add('socketPins', 'Tomada 2P+T, polo ao terra', pin, .00996, .027, 'Polos a 19 mm e terra deslocado 3 mm, quatro tomadas por foto.')
    add('wallPlate', 'Espelho 4x4 quadrado', plate, .120, .045, 'Marca não identificada. Modelos comuns variam de cerca de 115 a 125 mm.')
    add('signLength', 'Avisos, lado maior', {k: v[0] for k, v in sig.items()}, .300, .035, 'Razão próxima de 1,5 indica 30 x 20 cm, e não A4.')
    add('signWidth', 'Avisos, lado menor', {k: v[1] for k, v in sig.items()}, .200, .045, 'Mesmo formato suposto de 30 x 20 cm.')
    add('splitWidth', 'Split, largura', {k: v[0] for k, v in spl.items()}, 1.09, .07, 'Elgin de 24 ou 30 mil BTU/h. Modelo não legível.')
    add('desk', 'Tampo da carteira, altura', {'p15+p16+p19': survey['measurements']['desk']['value'] / K}, .73, .05, 'Altura típica, modelo não identificado.')
    f, ci, w = fuse(items)
    loo = {it['id']: round(fuse([o for o in items if o is not it])[0], 4) for it in items}
    # leave-one-out and the choice of tail also enter the quoted interval
    spread = np.std([fuse(items, nu)[0] for nu in (1., 2., 3., 5., 30.)] + list(loo.values()))
    stat = (ci[1] - ci[0]) / 2
    half = float(np.hypot(stat, np.hypot(spread, .01)))   # 1%: drift between the entrance and the brick wall
    for it, wi in zip(items, w):
        it |= dict(weight=round(float(wi), 4), residual=round(float(np.log(it['factor'] / f)), 4))
        it |= {k: round(it[k], 5) for k in ('measured', 'factor')}
        print(f"{it['id']:12s} {it['measured']:.4f} / {it['nominal']:.4f}  f={it['factor']:.4f} s={it['sigma']:.3f} w={wi:.3f} res={it['residual']:+.3f} sem={loo[it['id']]:.4f}", it['perPhoto'])
    print('factor', round(f, 4), 'stat68', np.round(ci, 4), 'half', round(half, 4))
    print('board', V['boardWidth'] * f, V['boardHeight'] * f)
    Path('.work/sfm/scale').mkdir(exist_ok=True)
    Path('.work/sfm/scale/result.json').write_text(json.dumps(dict(factor=round(f, 4), statistical68=np.round(ci, 4).tolist(), interval68=[round(f - half, 4), round(f + half, 4)], objects=items, leaveOneOut=loo), ensure_ascii=False, indent=1), encoding='utf8')
