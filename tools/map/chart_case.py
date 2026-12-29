"""What the maps lie in: the Soviet planshet, brown leather round a celluloid window, and the German Kartenbrett, a varnished board with a
spring clip and two leather corners. No picture of a real one is used: only their make and sizes.

    python tools/map/chart_case.py <out folder>     ->  chart_rkka_case.webp, chart_heer_case.webp (over the sheet, with holes), chart_heer_board.webp, and *_n.png
"""
import math, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from sheet import noise
PPM = 5.; SS = 2.; out = sys.argv[1]; R = np.random.default_rng(5)


def grid(w, h): H, W = int(h * PPM), int(w * PPM); y, x = np.mgrid[0:H, 0:W].astype('f4'); return (x + .5) / PPM - w / 2, (y + .5) / PPM - h / 2


def box(x, y, a, b, r):
    """Distance to a box with round corners, less than 0 inside."""
    q, p = np.abs(x) - a + r, np.abs(y) - b + r; return np.hypot(np.maximum(q, 0), np.maximum(p, 0)) + np.minimum(np.maximum(q, p), 0) - r


def leather(shape, col, seed):
    n = np.abs(noise(shape, .32 * PPM, seed)); m = np.abs(noise(shape, .22 * PPM, seed + 1)); pores = np.minimum(n, m); h = np.clip(pores * 1.6, 0, .8) * .10; big = noise(shape, 14 * PPM, seed + 2); mid = noise(shape, 3 * PPM, seed + 3)
    v = (.80 + .30 * np.clip(pores, 0, .9)) * (1 + .10 * big + .06 * mid); return np.stack([v * c for c in col], -1).astype('f4'), h.astype('f4')


def stitches(h, a, x, y, d, at, col=(188, 160, 112), step=4.2, long=3.0, wide=.9):
    """Thread in and out along the line where the distance `d` is `at`."""
    along = np.where(np.abs(np.gradient(d)[0]) > np.abs(np.gradient(d)[1]), x, y); on = np.abs(d - at); u = np.abs((along % step) - step / 2)
    groove = np.exp(-(on / 1.0) ** 2); h -= .22 * groove; a *= (1 - .35 * groove)[..., None]
    t = np.clip((wide / 2 - on) * PPM + .5, 0, 1) * np.clip((long / 2 - u) * PPM + .5, 0, 1); h += .5 * t * np.sqrt(np.clip(1 - (on / (wide / 2 + .1)) ** 2, 0, 1)); a[:] = a * (1 - t[..., None]) + np.array(col, 'f4') / 255 * t[..., None] * (.75 + .25 * np.cos((along + on * 1.5) * 9)[..., None])


def scratches(shape, n, seed, long=22.):
    r = np.random.default_rng(seed); H, W = shape; a = np.zeros(shape, 'f4')
    for _ in range(n):
        x, y = r.random(2) * (W, H); t = r.normal(.5, .7); l = r.exponential(long) * PPM; k = int(l) + 2; s = np.arange(k) / k; b = r.normal(0, .12); px = x + np.cos(t + b * s) * s * l; py = y + np.sin(t + b * s) * s * l
        i, j = py.astype(int), px.astype(int); ok = (i >= 0) & (i < H) & (j >= 0) & (j < W); a[i[ok], j[ok]] = np.maximum(a[i[ok], j[ok]], (r.random() ** 3 * .7 + .08) * (np.sin(s * math.pi) ** .5)[ok])
    return nd.gaussian_filter(a, .55) * 1.7


def save(name, rgb, alpha, h):
    gy, gx = np.gradient(nd.gaussian_filter(h, .6) * PPM); n = np.stack([-gx, gy, np.ones_like(gx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    im = np.clip(rgb, 0, 1) ; im = Image.fromarray((np.dstack([im, np.clip(alpha, 0, 1)]) * 255 + .5).astype('u1'), 'RGBA')
    im.save(f'{out}/{name}.tmp.webp', quality=88, method=5); os.replace(f'{out}/{name}.tmp.webp', f'{out}/{name}.webp')
    im = Image.fromarray(((n * .5 + .5) * 255 + .5).astype('u1')); im.save(f'{out}/{name}_n.tmp.png'); os.replace(f'{out}/{name}_n.tmp.png', f'{out}/{name}_n.png'); print(name, im.size)


# ---- the planshet: 300 x 246 mm outside, the window 244 x 190, a little below the middle
W, H = 300., 246.; x, y = grid(W, H); a, h = leather(x.shape, (.33, .215, .125), 1); outer = box(x, y, W / 2 - .5, H / 2 - .5, 11); inner = box(x, y - 3, 122, 95, 5)
h += 1.3 * np.clip(-outer / 3., 0, 1) ** .5 + .9 * np.clip(inner / 2.4, 0, 1) ** .5; stitches(h, a, x, y, outer, -5.); stitches(h, a, x, y, inner, 5.); stitches(h, a, x, y, inner, 7.4)
rub = np.exp(-np.abs(outer + 1.2) / 1.4) + .8 * np.exp(-np.abs(inner - 1.2) / 1.1); rub *= .5 + .5 * noise(x.shape, 2.2 * PPM, 9); a += np.clip(rub, 0, 1)[..., None] * np.array((.26, .19, .12), 'f4') * .55
a *= (1 - .5 * np.exp(-np.clip(inner, 0, None) / .5))[..., None]; sc = scratches(x.shape, 260, 3); a += sc[..., None] * .10
# the flap's two press studs of brass over the window
for u in (-96., 96.):
    d = np.hypot(x - u, y + 107.5); k = np.clip((5.2 - d) * PPM + .5, 0, 1); dome = np.sqrt(np.clip(1 - (d / 5.4) ** 2, 0, 1)); h = h * (1 - k) + k * (1.2 + 2.0 * dome); a = a * (1 - (.6 * np.exp(-np.clip(d - 5.2, 0, None) / .8) * (1 - k))[..., None]); a = a * (1 - k[..., None]) + k[..., None] * np.array((.50, .40, .20), 'f4') * (.6 + .5 * dome[..., None] + .08 * noise(x.shape, .6 * PPM, 12)[..., None])
leather_on = np.clip(inner * PPM + .5, 0, 1); film = np.clip(scratches(x.shape, 900, 21, 14.) * .55 + .035 + .05 * np.exp(inner / 5.) + .02 * noise(x.shape, 25 * PPM, 23), 0, .6)      # the celluloid: yellowed, scratched all over
rgb = a * leather_on[..., None] + (1 - leather_on[..., None]) * np.array((.86, .80, .62), 'f4'); save('chart_rkka_case', rgb, np.clip(-outer * PPM + .5, 0, 1) * np.maximum(leather_on, film * (1 - leather_on)), h * leather_on)

# ---- the board: 252 x 214 mm of birch plywood under old varnish
W, H = 252., 214.; x, y = grid(W, H); o = box(x, y, W / 2 - .5, H / 2 - .5, 7); warp = noise(x.shape, 30 * PPM, 31) * 5 + noise(x.shape, (9 * PPM), 32) * .9
rings = np.sin((y * .55 + warp + .010 * x * y / 8) * 1.7); fibre = nd.gaussian_filter1d(R.standard_normal(x.shape).astype('f4'), 11 * PPM, axis=1); fibre /= fibre.std(); v = .86 + .024 * rings + .055 * fibre + .05 * noise(x.shape, 40 * PPM, 33)
a = np.stack([v * c for c in (.47, .365, .235)], -1); edge = np.exp(np.clip(o, None, 0) / 2.2); a *= (1 - .55 * edge * (.6 + .4 * noise(x.shape, 5 * PPM, 34)))[..., None]; sc = scratches(x.shape, 420, 35, 26.); a = a * (1 - .3 * sc[..., None]); h = 1.2 * np.clip(-o / 1.8, 0, 1) ** .5 + .02 * fibre
save('chart_heer_board', a, np.clip(-o * PPM + .5, 0, 1), h)
# over the sheet: the clip of blued steel at the top and leather corners below
a = np.zeros(x.shape + (3,), 'f4'); al = np.zeros_like(x); h = np.zeros_like(x)
le, lh = leather(x.shape, (.165, .115, .080), 41)
for s_ in (-1, 1):
    d = -((s_ * x - (W / 2 - .5)) + (y - (H / 2 - .5)) + 34) / math.sqrt(2); d = np.maximum(d, o); k = np.clip(-d * PPM + .5, 0, 1); l2, h2 = le.copy(), lh + 1.0 * np.clip(-d / 2.5, 0, 1) ** .5; stitches(h2, l2, x, y, d, -4., (150, 138, 112)); l2 += (np.exp(-np.abs(d + 1.) / 1.) * .10)[..., None]
    a = a * (1 - k[..., None]) + l2 * k[..., None]; al = np.maximum(al, k); h = h * (1 - k) + h2 * k
yy = y + H / 2 - 13; d = box(x, yy, 46, 12, 3.); k = np.clip(-d * PPM + .5, 0, 1); steel = .075 + .012 * noise(x.shape, .25 * PPM, 51) + .02 * noise(x.shape, 5 * PPM, 52); wear = np.exp(-np.abs(d + .5) / .7) * np.clip(.6 + .6 * noise(x.shape, 1.6 * PPM, 53), 0, 1.4); st = np.stack([steel * .96, steel, steel * 1.06], -1) + (wear * .22)[..., None] + (scratches(x.shape, 160, 54, 7.) * .15)[..., None]
hs = 1.2 * np.clip(-d / 1.2, 0, 1) ** .5 + 3.2 * np.exp(-((yy + 1.5) / 4.2) ** 2) * np.clip((44 - np.abs(x)) / 2., 0, 1)      # the rolled back of the spring
for u in (-36., 36.): q = np.hypot(x - u, yy - 7.5); r_ = np.clip((2.6 - q) * PPM + .5, 0, 1); hs = hs * (1 - r_) + r_ * (1.2 + 1.4 * np.sqrt(np.clip(1 - (q / 2.8) ** 2, 0, 1))); st = st * (1 - r_[..., None] * .4)
a = a * (1 - k[..., None]) + st * k[..., None]; al = np.maximum(al, k); h = h * (1 - k) + hs * k
a += (1 - np.clip(al * 50, 0, 1))[..., None] * .08; save('chart_heer_case', a, al, h)
