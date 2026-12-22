"""Side view of the dog's coat: tan, dark saddle, cream belly, muzzle and socks, with hair strokes that follow the body. Also shrinks the video picture."""
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd
ROOT = Path(__file__).resolve().parents[3]
W, H = 896, 625
rng = np.random.default_rng(5)
yy, xx = np.mgrid[0:H, 0:W].astype(float)
x, y = xx / W * .86 - .46, (1 - yy / H) * .60 - .01                # the dog's own metres
def hair(angle, long, thin, seed):
    n = np.random.default_rng(seed).normal(size=(H + 500, W + 500))
    n = nd.rotate(nd.gaussian_filter(n, (thin, long)), angle, reshape=False, order=1)[250:250 + H, 250:250 + W]
    return n / n.std()
soft = nd.gaussian_filter(rng.normal(size=(H, W)), 14); soft /= soft.std()
s = lambda d, w: 1 / (1 + np.exp(-np.clip(d / w, -40, 40)))
body = hair(-14, 10, .75, 1)
leg = hair(82, 9, .75, 2)
head = hair(12, 5, .65, 3)
wl = s(.225 - y, .018) * s(np.abs(x - .02) - .09, .01)
wh = s(-.245 - x, .012) * s(y - .40, .01)
stroke = body * (1 - wl) * (1 - wh) + leg * wl + head * wh
j = stroke * .010 + soft * .006                                     # strokes also fray the borders between colours
tan, dark, cream, deep = (np.array(c, float) for c in ((176, 112, 62), (74, 46, 30), (232, 214, 184), (140, 82, 42)))
c = np.ones((H, W, 3)) * tan
mix = lambda c, k, m: c * (1 - m[..., None]) + k * m[..., None]
back = .372 + .02 * np.sin((x + .1) * 9)
c = mix(c, dark, .92 * s(y + j - back, .010) * s(x + j + .215, .012) * s(.33 - x, .02))
c = mix(c, deep, .75 * s(-(np.hypot((x + .276) / .034, (y - .452) / .062) - 1) + j * 9, .10))                      # ear
belly = np.interp(x, [-.30, -.20, -.10, .10, .2], [.36, .30, .235, .262, .20])
c = mix(c, cream, s(belly - y + j, .009) * s(-.02 - np.abs(x + .03) + .16, .02))
c = mix(c, cream, s(-.187 - (y - .33) * .30 - x + j, .008) * s(.385 - y, .012) * s(y - .19, .01))                      # chest
c = mix(c, cream, s(.105 - y + j * 1.3, .008))                                                                        # socks
c = mix(c, cream, s(-.366 - x + j * .7, .006) * s(y - .38, .01))                                                      # muzzle
c = mix(c, cream, s(x - .352 + j, .005) * s(y - .40, .01))                                                            # tail tip
c = mix(c, dark, .55 * s(.0135 - np.hypot(x + .352, y - .492), .003))                                                 # around the eye
c = mix(c, np.array([60, 36, 30.]), .75 * s(.0024 - np.abs(y - (.4405 + .10 * np.abs(x + .40) ** 1.2)), .0008) * s(-.36 - x, .003))  # lip line
for cx in (-.180, .161):
    pass
c *= (1 + .085 * stroke + .05 * soft)[..., None]
Image.fromarray(np.uint8(np.clip(c, 0, 255))).save(ROOT / "assets/event/s02/coat.png")
for f in ("ultrasound", "video"):
    p = ROOT / f"assets/event/s02/{f}.png"; im = Image.open(p)
    if im.width > 1024: im.resize((1024, 576), Image.LANCZOS).save(p)
p = ROOT / "assets/event/s01/video.png"; im = Image.open(p)
if im.width > 1024: im.resize((1024, 576), Image.LANCZOS).save(p)
