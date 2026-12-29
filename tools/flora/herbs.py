"""Herbs, grasses and corn as they grow: every plant from its own parts, in metres, foot at the origin, y up.
Colours are the ones of the last third of July. Each function adds one plant to a Geo; `pics` of leaves are numbers of a Shelf."""
import math
import numpy as np
from snap import *

UP = np.array([0., 1., 0.])


class R:
    def __init__(s, seed): s.g = np.random.default_rng(seed)
    def __call__(s, a, b): return float(s.g.uniform(a, b))
    def n(s, k): return float(s.g.normal(0, k))
    def v(s, k): return s.g.normal(0, k, 3)
    def pick(s, l): return l[int(s.g.integers(len(l)))]
    def flat(s):
        a = s(0, 6.283); return np.array([math.cos(a), 0, math.sin(a)])


def arc(r, p, d, L, n, droop=0., wob=.04, late=1.):
    """A stalk or blade from p along d, bowing to the ground: droop, more towards the tip with `late`."""
    q = [np.asarray(p, float)]; d = np.asarray(d, float); d = d / np.linalg.norm(d); w = r.v(wob)
    for i in range(n):
        t = (i + 1) / n; d = d + w / n - UP * droop * (t ** late) * (late + 1) / n + r.v(wob * .3) / n; d /= np.linalg.norm(d); q.append(q[-1] + d * L / n)
    return np.array(q)


def ribbon(g, pts, w, col, face=None, fold=.25, tip=None):
    """A grass blade: w: widths along it. col: one colour or (foot, tip)."""
    pts = np.asarray(pts, float); n = len(pts); d = unit(np.gradient(pts, axis=0)); f = np.asarray(face if face is not None else [.3, 1, .2], float); s = unit(np.cross(d, f)); nn = np.cross(s, d); w = np.asarray(w, float)[:, None]
    P = np.stack([pts - s * w / 2, pts - nn * w * fold * .5, pts + s * w / 2], 1).reshape(-1, 3); N = np.stack([unit(nn - s * fold), nn, unit(nn + s * fold)], 1).reshape(-1, 3); c = np.asarray(col, float); c = np.repeat(c[:1] + (c[1:2] - c[:1]) * np.linspace(0, 1, n)[:, None], 3, 0) if c.ndim == 2 else np.broadcast_to(c, (n * 3, 3)).copy(); c[1::3] = c[1::3] * 1.08
    i, k = np.meshgrid(np.arange(n - 1), [0, 1], indexing='ij'); q = (i * 3 + k).ravel(); g.add(P, N, None, c, np.concatenate([np.stack([q, q + 3, q + 1], 1), np.stack([q + 1, q + 3, q + 4], 1)]), -1)


def leafy(g, r, p, d, L, w, col, droop=.9, n=7, late=1.): # one grass leaf
    q = arc(r, p, d, L, n, droop, .15, late); t = np.linspace(0, 1, n + 1); ribbon(g, q, w * np.minimum(1, .55 + t * 2.2) * np.clip((1 - t) * 2.2, .04, 1), col, fold=r(.15, .5))


def bead(g, p, d, L, w, col, sides=5): # a grain, a boll, a bud
    d = np.asarray(d, float) / max(1e-9, np.linalg.norm(d)); tube(g, [p, p + d * L * .22, p + d * L * .55, p + d * L * .85, p + d * L], [w * .15, w * .42, w * .5, w * .3, w * .06], sides, col)


def ball(g, c, rad, col, sides=8, rows=5, squash=1.):
    t = np.linspace(-1, 1, rows + 1); tube(g, [np.asarray(c, float) + UP * rad * squash * a for a in t], [max(rad * .05, rad * math.sqrt(max(0, 1 - a * a))) for a in t], sides, col)


mixc = lambda a, b, t: np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


# ---- corn

def culm(g, r, x, h, rad, col, lean=.05, nod=.0, n=12, leaves=3, leafcol=((.60, .54, .30), (.70, .62, .38)), lw=.009, ll=.2, ldroop=1.4, l0=.12, l1=.72):
    d = UP + r.flat() * abs(r.n(lean)); q = arc(r, x, d, h, n, 0, .05); f = unit(q[-1] - q[-3]); 
    if nod: # the last part gives under the ear
        b = r.flat(); dd = unit(q[-4] - q[-5])
        for i in range(3): dd = unit(dd + (b - UP * .45) * nod * (.10 + .12 * i)); q[n - 2 + i] = q[n - 3 + i] + dd * h / n
    c = np.asarray(col, float); c = c if c.ndim == 2 else np.stack([c * .92, c]); tube(g, q, np.linspace(rad, rad * .55, n + 1), 5, mixc(c[:1], c[1:2], np.linspace(0, 1, n + 1)[:, None]))
    for i in range(leaves):
        t = l0 + (l1 - l0) * (i + r(0, .8)) / leaves; k = t * n; j = int(k); p = q[j] + (q[j + 1] - q[j]) * (k - j); a = r.flat(); lc = leafcol[0] if t < .35 else leafcol[1]; tube(g, [q[max(0, j - 1)], p], [rad * 1.25, rad * 1.2], 5, np.asarray(lc) * 1.02); leafy(g, r, p, UP * r(.8, 1.6) + a, ll * r(.7, 1.2), lw * r(.8, 1.2), (np.asarray(lc) * r(.85, 1.1), np.asarray(lc) * r(.8, 1.05) * [1, .95, .85]), droop=ldroop * r(.7, 1.3))
    return q, unit(q[-1] - q[-2])


def ear(g, r, p, d, L, col, awn, awncol, rows=17, wide=.0052, spread=.28, bend=.5):
    q = arc(r, p, d, L, 10, bend, .02); s = unit(np.cross(d, r.v(1.))); 
    for i in range(rows):
        t = (i + .5) / rows; k = t * 10; j = int(k); c = q[j] + (q[j + 1] - q[j]) * (k - j); dd = unit(q[j + 1] - q[j]); sz = math.sin(math.pi * min(1, .22 + t * .72)) ** .5
        for a in (-1, 1): e = unit(dd + s * a * spread); cc = np.asarray(col) * r(.82, 1.12); bead(g, c + s * a * wide * .35, e, .0145 * sz, wide * sz, cc); hairs(g, np.stack([c + e * .010] * 2), np.stack([unit(dd + s * a * spread * r(.5, 1.1) + r.v(.10)) for _ in range(2)]), awn * r(.75, 1.1) * (1.1 - .4 * t), .0007, awncol)
    return q


def rye(g, r, x, h=1.45): 
    c = mixc((.64, .55, .31), (.73, .61, .37), r(0, 1)) * r(.92, 1.06); q, d = culm(g, r, x, h - .10, .0021, np.stack([c * [.86, .9, .82], c]), .035, r(.4, 1.6), leaves=3, leafcol=(np.array([.55, .46, .29]), np.array([.62, .55, .33])), lw=.009, ll=.16, ldroop=2.2, l1=.8)
    ear(g, r, q[-1], d, r(.10, .135), (.71, .61, .40), .048, (.77, .67, .45), rows=20, wide=.0078, bend=r(.5, 1.6))


def barley(g, r, x, h=.80):
    c = mixc((.60, .58, .28), (.68, .60, .32), r(0, 1)); q, d = culm(g, r, x, h - .06, .0019, np.stack([mixc(c, (.46, .52, .22), .5), c]), .06, r(.8, 2.2), leaves=4, leafcol=(np.array([.60, .54, .30]), np.array([.46, .52, .22])), lw=.012, ll=.2, ldroop=1.7)
    ear(g, r, q[-1], d, r(.07, .09), (.66, .62, .32), .115, (.74, .69, .40), rows=14, wide=.006, spread=.2, bend=r(.8, 2.))


def oats(g, r, x, h=.95):
    c = mixc((.50, .56, .25), (.64, .62, .32), r(0, 1)); q, d = culm(g, r, x, h - .22, .0021, np.stack([mixc(c, (.62, .56, .30), .4), c]), .05, 0., leaves=4, leafcol=(np.array([.60, .55, .30]), np.array([.42, .50, .21])), lw=.014, ll=.24, ldroop=1.4); ax = arc(r, q[-1], d, .24, 8, .35, .05); tube(g, ax, np.linspace(.0011, .0005, 9), 4, c); side = r.flat()
    for i in range(6):
        p = ax[min(8, 1 + i)]; m = 4 if i < 4 else 2
        for j in range(m):
            a = unit(r.flat() + side * .7); L = .085 * (1 - i / 7) * r(.5, 1.15) + .012; b = arc(r, p, a * .9 + UP * .75, L, 5, 1.8, .1); hairs(g, b[:-1], b[1:] - b[:-1], L / 5 * 1.25, .0007, c); k = .92 + r(-.1, .15); sc = np.array([.72, .69, .41]) * k
            e = unit(-UP + a * r(-.2, .6)); 
            for s in (-1, 1): bead(g, b[-1], unit(e + np.cross(a, UP) * .22 * s), .023, .0062, sc)
            if i < 4 and r(0, 1) < .6: bead(g, b[2], unit(-UP + a * .7), .021, .0055, sc)


def flax(g, r, x, h=.68):
    c = mixc((.50, .55, .24), (.62, .60, .28), r(0, 1)); q = arc(r, x, UP + r.flat() * r(0, .12), h * .84, 10, 0, .06); tube(g, q, np.linspace(.0013, .0009, 11), 4, np.stack([mixc((.60, .52, .28), c, min(1, i / 4)) for i in range(11)]))
    for i in range(26): # the low leaves are shed
        t = .34 + .66 * i / 26; k = min(9.99, t * 10); j = int(k); p = q[j] + (q[j + 1] - q[j]) * (k - j); a = i * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]); leafy(g, r, p, UP * 1.2 + o, .024 * r(.8, 1.2), .0032, np.array([.42, .52, .23]) * r(.85, 1.15), droop=.3, n=3)
    for i in range(int(r(4, 8))):
        o = r.flat(); p = q[int(r(7, 10.9))]; b = arc(r, p, UP * 1.5 + o * r(.3, .8), r(.05, .11), 5, .1, .1); tube(g, b, np.linspace(.0007, .0005, 6), 3, c)
        for e in ([b[-1]] if r(0, 1) < .5 else [b[-1], b[3] + o * .012]):
            z = r(0, 1)
            if z < .07: # a last flower
                for k in range(5): a = k * 1.2566; w = np.array([math.cos(a), .45, math.sin(a)]); ribbon(g, [e, e + w * .006, e + w * .0125], [.002, .0095, .006], (.38, .50, .80), face=UP)
            else: ball(g, e + UP * .003, .0040, mixc((.50, .53, .24), (.63, .47, .24), r(0, 1)) * r(.9, 1.1), 6, 4, 1.1); hairs(g, (e + UP * .006)[None], UP[None], .003, .0008, (.6, .48, .26))


# ---- the hay meadow

def blades(g, r, x, n, h, w=.005, col=((.30, .38, .15), (.44, .50, .22)), droop=1.3, spread=.02):
    for _ in range(n): o = r.flat(); k = r(.75, 1.15); leafy(g, r, x + o * r(0, spread), UP * r(1.4, 3.2) + o, h * r(.5, 1.1), w * r(.7, 1.3), (np.asarray(col[0]) * k, mixc(col[1], (.62, .56, .32), max(0, r(-.6, .7))) * k), droop=droop * r(.4, 1.3), n=8, late=1.4)


def panicle(g, r, x, h, kind=0):
    """Meadow grasses in seed: 0 airy (bent, meadow grass), 1 lumped (cocksfoot), 2 one-sided (fescue), 3 a spike (timothy, foxtail)."""
    c = [(.56, .46, .34), (.55, .52, .34), (.60, .55, .33), (.50, .52, .33)][kind]; c = np.asarray(c) * r(.88, 1.1); s = mixc((.48, .50, .24), (.62, .55, .32), r(0, 1)); pl = [.20, .12, .18, .075][kind] * r(.8, 1.2); q, d = culm(g, r, x, h - pl, .0011, s, .08, r(0, .7), leaves=2, leafcol=(np.array([.50, .50, .26]), np.array([.40, .47, .20])), lw=.005, ll=.17, ldroop=1.4); ax = arc(r, q[-1], d, pl, 10, .25 if kind < 3 else .05, .05); tube(g, ax, np.linspace(.0007, .0004, 11), 3, c)
    if kind == 3:
        P = ax[np.clip((np.linspace(0, .97, 130) * 10).astype(int), 0, 9)] + (np.linspace(0, .97, 130) * 10 % 1)[:, None] * (ax[1] - ax[0]); a = np.arange(130) * 2.4; o = np.stack([np.cos(a), .25 + 0 * a, np.sin(a)], 1); hairs(g, P, o, .0052, .0022, c); return
    for i in range(1, 11):
        t = i / 10
        for j in range([4, 2, 2][kind]):
            o = r.flat(); L = [(.062 * (1 - t) + .012), (.034 * (1 - t) ** .6 + .006), (.05 * (1 - t) + .012)][kind] * r(.6, 1.2); b = arc(r, ax[i], o + UP * [.5, .9, 1.3][kind], L, 4, .5, .12); hairs(g, b[:-1], b[1:] - b[:-1], L / 4 * 1.2, .0005, c)
            m = [6, 9, 4][kind]; k = r.g.integers(1 if kind == 0 else 2, 5, m); P = b[k] + r.g.normal(0, [.004, .004, .002][kind], (m, 3)); hairs(g, P, r.g.normal(0, .5, (m, 3)) + unit(o + UP * .8), [.0042, .007, .010][kind], [.0018, .0034, .0024][kind], c * r(.85, 1.15))


def sorrel(g, r, x, h=.7):
    c = np.array([.56, .27, .18]) * r(.85, 1.15); q, d = culm(g, r, x, h, .0020, (.52, .33, .22), .06, 0, leaves=2, leafcol=(np.array([.40, .44, .20]),) * 2, lw=.014, ll=.08, ldroop=.6, l1=.45)
    for i in range(16):
        t = .55 + .45 * i / 16; p = q[min(11, int(t * 12))]; b = arc(r, p, UP * 1.6 + r.flat(), .11 * (1.25 - t) * r(.6, 1.2) + .02, 5, .1, .1); m = 14; k = r.g.integers(0, 5, m); P = b[k] + r.g.normal(0, .003, (m, 3)); hairs(g, b[:-1], b[1:] - b[:-1], .02, .0007, c); hairs(g, P, r.g.normal(0, 1, (m, 3)) - UP, .0050, .0045, c * r(.8, 1.2))


def daisy(g, r, x, h=.55):
    q, d = culm(g, r, x, h, .0015, (.36, .44, .18), .10, 0, leaves=4, leafcol=(np.array([.27, .36, .14]),) * 2, lw=.007, ll=.05, ldroop=.6); d = unit(d + r.flat() * .5); s = unit(np.cross(d, [.2, .1, 1.])); t = np.cross(s, d); c = q[-1]
    for i in range(20): a = i / 20 * 6.283 + r.n(.05); o = s * math.cos(a) + t * math.sin(a); e = r.n(.0015); ribbon(g, [c + o * .006, c + o * .014 + d * (.001 + e), c + o * .0225 + d * e], [.003, .0058, .0036], np.array([.93, .93, .90]) * r(.92, 1.), face=d, fold=.05)
    ball(g, c + d * .001, .0072, (.86, .66, .10), 10, 4, .55)


def bell(g, r, x, h=.5):
    q, d = culm(g, r, x, h, .0010, (.40, .47, .22), .12, 0, leaves=3, leafcol=(np.array([.32, .41, .17]),) * 2, lw=.004, ll=.05, ldroop=.5)
    for i in range(int(r(3, 7))):
        p = q[int(r(6, 12))]; b = arc(r, p, UP * 1.2 + r.flat(), r(.04, .11), 4, .2, .1); hairs(g, b[:-1], b[1:] - b[:-1], .03, .0008, (.42, .47, .24)); dd = unit(b[-1] - b[-2] + r.v(.3)); s = unit(np.cross(dd, [.3, .2, .9])); t = np.cross(s, dd)
        for k in range(5): a = k * 1.2566; o = s * math.cos(a) + t * math.sin(a); ribbon(g, [b[-1], b[-1] + dd * .009 + o * .006, b[-1] + dd * .018 + o * .013], [.003, .0095, .0030], np.array([.46, .39, .74]) * r(.9, 1.1), face=o, fold=0)


def vetch(g, r, x, h=.55, flower=True):
    q = arc(r, x, UP + r.flat() * .45, h, 12, .1, .5); tube(g, q, np.linspace(.0011, .0007, 13), 3, (.38, .45, .20))
    for i in range(2, 13):
        o = r.flat(); b = arc(r, q[i], o + UP * .5, .075, 6, .3, .2); hairs(g, b[:-1], b[1:] - b[:-1], .014, .0007, (.35, .43, .18)); lc = np.array([.29, .39, .17]) * r(.9, 1.1)
        for k in range(1, 7):
            s = unit(np.cross(b[k] - b[k - 1], UP))
            for z in (-1, 1): ribbon(g, [b[k], b[k] + s * z * .008 + UP * .001, b[k] + s * z * .017], [.0015, .0042, .001], lc, face=UP)
        if flower and i > 6 and r(0, 1) < .5: # a one-sided row of violet flowers
            f = arc(r, q[i], UP * 1.5 + o, .10, 8, .2, .1); hairs(g, f[:-1], f[1:] - f[:-1], .015, .0008, (.4, .45, .25)); n = 24; P = f[4 + np.arange(n) % 5] + r.g.normal(0, .0015, (n, 3)); hairs(g, P, o - UP * r(.2, .7) + r.g.normal(0, .35, (n, 3)), .0115, .0040, np.array([.42, .30, .68]) * r(.9, 1.15))


def buttercup(g, r, x, h=.5):
    q, d = culm(g, r, x, h, .0010, (.38, .46, .19), .14, 0, leaves=3, leafcol=(np.array([.29, .39, .14]),) * 2, lw=.006, ll=.06, ldroop=.6)
    for p in ([q[-1]] + [q[int(r(7, 11))] + r.flat() * .03 + UP * .07 for _ in range(int(r(0, 3)))]):
        for k in range(5): a = k * 1.2566; o = np.array([math.cos(a), .3, math.sin(a)]); ribbon(g, [p, p + o * .006, p + o * .0115], [.003, .0095, .006], (.90, .76, .12), face=UP)


def yarrow(g, r, x, h=.5):
    q, d = culm(g, r, x, h, .0016, (.42, .46, .25), .05, 0, leaves=5, leafcol=(np.array([.32, .39, .20]),) * 2, lw=.010, ll=.07, ldroop=.4)
    for i in range(16):
        a = i * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]) * math.sqrt(i / 16) * .032; p = q[-1] + o + UP * (.018 - .10 * (o @ o) / .032); hairs(g, q[-1][None], (p - q[-1])[None], np.linalg.norm(p - q[-1]), .0011, (.45, .48, .28)); hairs(g, np.repeat(p[None], 14, 0) + r.g.normal(0, .0035, (14, 3)) * [1, .2, 1], r.g.normal(0, 1, (14, 3)) * [1, .3, 1], .004, .004, np.array([.86, .85, .80]) * r(.85, 1.))


def clover(g, r, x, h, leaf, head=True):
    """leaf: the three-fingered leaf's picture number"""
    q = arc(r, x, UP + r.flat() * r(.1, .5), h, 10, .1, .25); tube(g, q, np.linspace(.0017, .0010, 11), 4, (.40, .44, .22))
    for i in range(7):
        k = 1 + int(i / 7 * 9.5); o = r.flat(); p = arc(r, q[k], o + UP * 1.2, r(.03, .10) * (1.2 - i / 9), 4, .3, .15); hairs(g, p[:-1], p[1:] - p[:-1], .025, .0011, (.38, .45, .20)); L = .036 * r(.8, 1.2); u = unit(UP + r.v(.35)); dd = unit(np.cross(u, r.v(1.))); blade(g, p[-1] - dd * L * .5, dd, u, L, L, (0, 0, 1, 1), leaf, np.ones(3) * r(.85, 1.12), 2, 2)
    if head:
        c = q[-1] + UP * .008; n = 150; a = np.arange(n) * 2.4; y = 1 - 1.6 * (np.arange(n) + .5) / n; o = np.stack([np.sqrt(np.maximum(0, 1 - y * y)) * np.cos(a), y, np.sqrt(np.maximum(0, 1 - y * y)) * np.sin(a)], 1); col = mixc((.72, .38, .52), (.55, .36, .30), max(0, r(-.8, 1))); hairs(g, c + o * .006, o + UP * .3, r(.0085, .011), .0032, col * (1 + .25 * y[:, None] * 0) * (np.random.default_rng(3).uniform(.8, 1.15, (n, 1))))


# ---- pictures of parts: seen from above, foot at the bottom of the picture

def feather(g, r, pics, n, L, leaf, wide=1., end=1.2, small=True, stalk=(.36, .42, .20)):
    """A leaf of leaflets (potato, burnet): pairs growing to the tip, tiny ones between."""
    ax = np.array([[0, y, 0] for y in np.linspace(0, L, 9)]) + np.array([[r.n(.002), 0, 0] for _ in range(9)]); tube(g, ax, np.linspace(.0026, .0012, 9), 5, stalk)
    for i in range(n):
        t = .30 + .56 * i / max(1, n - 1); y = L * t; s = leaf * (.62 + .38 * i / max(1, n - 1)) * r(.9, 1.1)
        for z in (-1, 1): d = np.array([z * r(.85, 1.1), r(.35, .55), r(-.15, .25)]); p = np.array([0, y + r.n(.004), 0]); hairs(g, p[None], unit(d)[None], .010, .0016, stalk); blade(g, p + unit(d) * .008, d, [0, 0, 1], s, s * wide, (0, 0, 1, 1), r.pick(pics), np.ones(3) * r(.86, 1.12), 4, 5, r(.1, .3), r(.1, .5))
        if small and i < n - 1:
            for z in (-1, 1): d = np.array([z, .3, .1]); blade(g, [0, y + L * .05, .002], d, [0, 0, 1], s * .28, s * .28 * wide, (0, 0, 1, 1), r.pick(pics), np.ones(3) * r(.85, 1.1), 3, 3)
    s = leaf * end; blade(g, [0, L * .9, .003], [r.n(.1), 1, .05], [0, 0, 1], s, s * wide, (0, 0, 1, 1), r.pick(pics), np.ones(3), 4, 5, .15, .3)


def cut_leaf(g, r, L, w, col, pairs=6, sub=3, lw=.007, depth=2, ang=50, under=None):
    """A leaf cut into strips again and again (wormwood, dill, thistle, parsley)."""
    col = np.asarray(col, float)
    def strip(p, d, l, k, wd):
        q = np.array([p + d * l * t + np.array([0, 0, .06 * l * math.sin(t * 3)]) for t in np.linspace(0, 1, 5)]); ribbon(g, q, wd * np.array([.6, .9, 1., .8, .1]), col * r(.88, 1.12), face=[0, 0, 1], fold=.2)
        if k <= 0: return
        for i in range(sub if k < depth else pairs):
            t = .12 + .80 * (i + .5) / (sub if k < depth else pairs)
            for z in (-1, 1):
                a = math.radians(ang + r.n(5)) * z; c, s = math.cos(a), math.sin(a); dd = np.array([d[0] * c + d[1] * s, -d[0] * s + d[1] * c, r.n(.12)]); strip(p + d * l * t, unit(dd), l * (w / L if k == depth else .42) * (1.15 - .75 * abs(t - .4) * 1.4) * r(.85, 1.1) * (.5 if k == depth else 1), k - 1, wd * .8)
    strip(np.zeros(3), np.array([0, 1., 0]), L, depth, lw)


def umbel(g, r, rad, rays, col, ray=(.45, .50, .26), up=.55, dots=26, size=.0040, seeds=False, y0=0., flat=.25):
    """Rays from one point, each with its own small umbel. Foot of the rays at the origin."""
    for i in range(rays):
        a = i * 2.39996; k = math.sqrt((i + .5) / rays); o = np.array([math.cos(a) * k, 0, math.sin(a) * k]) * rad; t = o + UP * (rad * up * (1 - flat * k * k)); b = np.array([[0, 0, 0], t * .5 + UP * rad * .06 * 0, t]); tube(g, b, [.0011, .0009, .0008], 3, ray); s = rad * (1.05 / math.sqrt(rays)) * .95
        for j in range(8): u = np.array([math.cos(j * .785), .55, math.sin(j * .785)]) * s * .8; hairs(g, t[None], u[None], np.linalg.norm(u), .0006, ray)
        P = t + UP * s * .5 + np.stack([(q := np.sqrt(np.arange(dots) / dots) * s) * np.cos(np.arange(dots) * 2.4), r.g.normal(0, s * .06, dots), q * np.sin(np.arange(dots) * 2.4)], 1)
        if seeds: hairs(g, P, r.g.normal(0, .3, (dots, 3)) + UP, .0075, .0030, np.asarray(col) * r(.85, 1.1))
        else:
            c = np.asarray(col) * r(.86, 1.04)
            for z in range(3): hairs(g, P - np.stack([np.cos(np.arange(dots) + z * 2.1), 0 * P[:, 0], np.sin(np.arange(dots) + z * 2.1)], 1) * size * .5, np.stack([np.cos(np.arange(dots) + z * 2.1), 0 * P[:, 0], np.sin(np.arange(dots) + z * 2.1)], 1), size, size * .7, c, side=UP)
