"""Twigs with all their leaves or needles, as they grow, and pictures of them: the cards the crowns are dressed with.

  python twigs.py <out folder> <kind> ...        -> <kind>_c.png, <kind>_n.png, <kind>.json
Every card: foot at the bottom centre, growing up the picture, its sky side to the eye. Sizes in metres are the real ones.
"""
import json, math, os, sys
import numpy as np
from PIL import Image
from snap import *
import shapes as LV

UP = np.array([0., 1., 0.])
HERE = os.path.dirname(os.path.abspath(__file__)); SCANS = os.environ.get('SCANS', HERE + '/../src/leaf')


class R:
    """Random numbers for a plant."""
    def __init__(s, seed): s.g = np.random.default_rng(seed)
    def __call__(s, a, b): return float(s.g.uniform(a, b))
    def n(s, sig): return float(s.g.normal(0, sig))
    def v(s, sig): return s.g.normal(0, sig, 3)
    def pick(s, l): return l[int(s.g.integers(len(l)))]


def rot(d, ang, ax):
    ax = np.asarray(ax, float); ax = ax / np.linalg.norm(ax); c, s = math.cos(ang), math.sin(ang); d = np.asarray(d, float)
    return d * c + np.cross(ax, d) * s + ax * (ax @ d) * (1 - c)


def wander(r, p, d, L, n, bend=.25, pull=(0, 0, 0), flat=.25):
    """A twig: from p along d, wandering in the card's plane, drawn by `pull`."""
    pts = [np.asarray(p, float)]; d = np.asarray(d, float); d = d / np.linalg.norm(d); w = r(-1, 1) * bend / n * 2; pull = np.asarray(pull, float)
    for i in range(n):
        d = rot(d, w + r(-1, 1) * bend / n * 1.5, (0, 0, 1)); d = d + pull / n + np.array([0, 0, r.n(bend * flat / n)]); d /= np.linalg.norm(d); pts.append(pts[-1] + d * L / n)
    return np.array(pts)


def at(pts, t):
    k = min(max(t, 0), .9999) * (len(pts) - 1); i = int(k); d = pts[i + 1] - pts[i]; return pts[i] + d * (k - i), d / np.linalg.norm(d)


class Kind:
    """Collects the leaf pictures of one plant and hands out their numbers."""
    def __init__(s): s.pics = []
    def pic(s, c, n): s.pics.append(Pic(c, n, own=0.0)); return len(s.pics) - 1
    def drawn(s, name, n=3, **o): return [s.pic(*x) for x in LV.drawn(name, n, **o)]
    def scan(s, name, idx, col, sat=.85):
        out = []
        for i in idx:
            c = np.asarray(Image.open(f'{SCANS}/{name}_{i}.png').convert('RGBA'), np.float32); n = np.asarray(Image.open(f'{SCANS}/{name}_{i}_n.png').convert('RGB'), np.float32); w = c[..., 3] > 128; m = c[..., :3][w].mean(0)
            c[..., :3] = (np.array(col) * 255 * (c[..., :3] / m) ** sat).clip(0, 255); out.append(s.pic(c, n))
        return out


def one_leaf(g, r, p, d, up, L, pics, col=1., curl=(.05, .5), fold=(.05, .25), pet=.2, petcol=(.36, .40, .20), rows=5, cols=5, wide=1., hang=0., hue=.045, petr=.0008):
    """Petiole and blade."""
    q = p + d * pet * L + np.array([0, 0, r(-.02, .05)]) * L; dd = d.copy()
    if hang: dd = dd - UP * hang; dd /= np.linalg.norm(dd)
    if pet > .02: tube(g, [p, (p + q) / 2 + r.v(.02) * L, q], [petr * 1.2, petr, petr], 3, petcol)
    s = r(.80, 1.16) * col; h = r.n(hue); blade(g, q, dd, up, L, L * wide, (0, 0, 1, 1), r.pick(pics), (s * (1 + h * 1.4), s, s * (1 - h)), rows, cols, r(*fold), r(*curl), flip=r(0, 1) < .5, twist=r.n(.25))


def broad(g, r, c):
    """Broadleaf spray: main twig, side twigs, leaves in two ranks along them."""
    k = lambda n, d: c.get(n, d); main = wander(r, (0, 0, 0), (r(-.08, .08), 1, 0), c['len'], 10, k('bend', .35), k('pull', (0, 0, 0))); R0 = k('r', .005); bark = k('bark', (.27, .21, .17))
    tube(g, main, np.linspace(R0, .0014, len(main)), 6, bark); tw = [(main, k('main0', .45), k('mainleaves', 10))]; sg = r.pick([-1, 1]); ns = c['sides']
    for i in range(ns):
        t = np.clip(k('t0', .1) + (k('t1', .93) - k('t0', .1)) * (i + r(-.3, .3)) / max(1, ns - 1), .03, .97); p, d = at(main, t); sg = -sg; ln = c['side'] * (1 - k('taper', .55) * t) * r(.7, 1.15) * min(1, .55 + t * 1.6)
        dd = rot(d, math.radians(r(*k('ang', (38, 66)))) * sg, (0, 0, 1)) + np.array([0, 0, r(-.4, .4) * k('deep', 1.)]); s = wander(r, p, dd, ln, 6, k('bend', .35), k('spull', k('pull', (0, 0, 0)))); tube(g, s, np.linspace(R0 * .5, .0009, len(s)), 4, bark); tw.append((s, k('from', .12), k('leaves', 9) * ln / c['side']))
        for j in range(k('subs', 0)):
            u = r(.25, .85); p2, d2 = at(s, u); l2 = ln * r(.3, .5); s2 = wander(r, p2, rot(d2, math.radians(r(35, 60)) * (1 if j % 2 else -1), (0, 0, 1)) + np.array([0, 0, r(-.3, .3)]), l2, 4, k('bend', .35), k('spull', (0, 0, 0))); tube(g, s2, [.001] * 5, 3, bark); tw.append((s2, .15, k('leaves', 9) * .45))
    for s, t0, n in tw:
        n = max(2, round(n * r(.85, 1.15))); sg = r.pick([-1, 1])
        for i in range(n + 1):
            t = t0 + (1 - t0) * np.clip((i + r(-.3, .3)) / n, 0, 1) ** k('cluster', .85); p, d = at(s, t); sg = -sg; end = i == n
            if r(0, 1) < k('miss', .06): continue
            a = math.radians(r(*k('leafang', (30, 75)))) * (.2 if end else 1); dd = rot(d, a * sg, (0, 0, 1)) + np.array([0, 0, r(-.35, .25)]); dd /= np.linalg.norm(dd)
            up = np.array([r.n(k('tilt', .45)), r.n(k('tilt', .45)), 1.]); k('one', one_leaf)(g, r, p + np.array([0, 0, r(-.008, .012)]), dd, up, c['leaf'] * r(.68, 1.15) * (.8 if t < .3 else 1), c['pics'], pet=k('petiole', .25), hang=k('hang', 0), petcol=k('petcol', (.36, .40, .20)), wide=k('wide', 1.), curl=k('curl', (.05, .5)))


def pinnate(g, r, p, d, up, L, pics, n=5, leaf=.38, pet=.2, rachis=(.36, .42, .20), ang=(48, 66), end=True, wide=1., **_):
    """A compound leaf (ash, raspberry, potato, vetch) of length L."""
    pts = wander(r, p, d, L, 5, .25); tube(g, pts, np.linspace(.0016, .0008, 6) * (L / .25) ** .5, 3, rachis); up = np.asarray(up, float); up /= np.linalg.norm(up)
    for i in range(n):
        t = .28 + .66 * i / n; q, e = at(pts, t)
        for sg in (-1, 1):
            dd = rot(e, math.radians(r(*ang)) * sg, up) + r.v(.12); one_leaf(g, r, q, dd / np.linalg.norm(dd), up + r.v(.25), L * leaf * r(.85, 1.1) * (1 - .25 * abs(t - .55)), pics, pet=.04, rows=4, cols=3, wide=wide)
    if end: q, e = at(pts, .99); one_leaf(g, r, q, e, up, L * leaf * 1.05, pics, pet=.03, rows=4, cols=3, wide=wide)


# ---- needles

def shoot(g, r, pts, per_cm, L, W, col, new=None, ang=(48, 68), flatness=.35, twig=(.42, .28, .16), rt=.0016, tip=True):
    """A twig clothed in needles, set round it, thinner below. new: colour of this summer's growth (the last share of the twig)."""
    pts = np.asarray(pts, float); ln = np.linalg.norm(np.diff(pts, axis=0), axis=1).sum(); n = max(6, int(ln * 100 * per_cm)); tube(g, pts, np.linspace(rt, rt * .6, len(pts)), 4, twig)
    t = (np.arange(n) + r.g.random(n)) / n; k = np.minimum(t, .9999) * (len(pts) - 1); i = k.astype(int); f = (k - i)[:, None]; p = pts[i] * (1 - f) + pts[i + 1] * f; d = unit(pts[i + 1] - pts[i])
    a = np.cross(d, [0, 0, 1.]); a = unit(a); b = np.cross(a, d); ph = r.g.random(n) * 2 * np.pi; ph = ph - flatness * np.sin(2 * ph) * .5 - (flatness * .9) * np.cos(ph) * 0
    o = a * np.cos(ph)[:, None] + b * np.sin(ph)[:, None]; an = np.radians(r.g.uniform(*ang, n)) * (1 - .55 * np.clip((t - .85) / .15, 0, 1)); dd = d * np.cos(an)[:, None] + o * np.sin(an)[:, None] + r.g.normal(0, .06, (n, 3))
    c = np.array(col)[None] * r.g.uniform(.72, 1.2, (n, 1)); 
    if new is not None: q = np.clip((t - r(.45, .7)) / .12, 0, 1)[:, None]; c = c * (1 - q) + np.array(new)[None] * r.g.uniform(.85, 1.12, (n, 1)) * q
    hairs(g, p + o * .0008, dd, L * r.g.uniform(.75, 1.1, n), W, c, side=o + r.g.normal(0, .5, (n, 3)))


def spruce_frond(g, r, L=.95, side=.42, ns=30, pull=(0, 0, 0), ang=(48, 64), new=(.33, .43, .17), sub=True, needle=.019, old=(.145, .235, .10), taper=.75):
    """A flat fan of shoots, as on the outer branches."""
    main = wander(r, (0, 0, 0), (0, 1, 0), L, 10, .12, pull); tube(g, main, np.linspace(.0055, .0018, 11), 5, (.33, .23, .15)); shoot(g, r, main[3:], 15, needle, .0019, old, new)
    sg = 1
    for i in range(ns):
        t = .06 + .90 * (i + r(-.2, .2)) / ns; p, d = at(main, t); sg = -sg; ln = side * (1 - taper * t) * r(.75, 1.12) * min(1, .5 + 2.4 * t); s = wander(r, p, rot(d, math.radians(r(*ang)) * sg, (0, 0, 1)) + np.array([0, 0, r(-.25, .1)]), ln, 6, .2, np.asarray(pull) * .8)
        shoot(g, r, s, 15, needle, .0019, old, new)
        if sub:
            for j in range(int(ln / .040)):
                u = .15 + .8 * (j + r(0, .5)) / max(1, int(ln / .040)); p2, d2 = at(s, u); l2 = (.05 + ln * .28 * (1 - u)) * r(.7, 1.2); s2 = wander(r, p2, rot(d2, math.radians(r(40, 60)) * (1 if j % 2 else -1), (0, 0, 1)) + np.array([0, 0, r(-.25, .1)]), l2, 3, .15, np.asarray(pull) * .5); shoot(g, r, s2, 15, needle * .95, .0019, old, new, rt=.0012)


def spruce_comb(g, r, W=.62, H=.62):
    """What hangs under an old spruce limb: the limb runs up the picture; the curtain falls to one side. Drawn hanging: foot at the top."""
    for i in range(7):
        x = (i - 3) * W / 7 * .95 + r(-.03, .03); ln = H * r(.55, 1.) * (1 - .09 * abs(i - 3)); s = wander(r, (x * .75, 0, r(-.05, .05)), (x * .35 + r(-.08, .08), 1, r(-.1, .1)), ln, 8, .18); shoot(g, r, s, 15, .018, .0019, (.14, .225, .095), (.30, .40, .16), rt=.0014)
        for j in range(int(ln / .038)):
            u = .06 + .88 * (j + r(0, .6)) / int(ln / .038); p2, d2 = at(s, u); l2 = r(.05, .16) * (1 - .5 * u); s2 = wander(r, p2, rot(d2, math.radians(r(28, 48)) * (1 if j % 2 else -1), (0, 0, 1)) + np.array([0, .25, r(-.35, .35)]), l2, 3, .2); shoot(g, r, s2, 15, .017, .0019, (.14, .225, .095), (.30, .40, .16), rt=.0011)


def pine_brush(g, r, p, d, ln, L, col, new, w=.0016, dens=26):
    """The last years of a pine twig: long paired needles all round."""
    s = wander(r, p, d, ln, 4, .25); shoot(g, r, s, dens, L, w, col, None, (28, 58), 0., (.45, .30, .18), .0024)
    # this summer's candle, short pale needles
    e = s[-1]; dd = s[-1] - s[-2]; dd /= np.linalg.norm(dd); q = wander(r, e, dd, ln * .45, 3, .15); shoot(g, r, q, dens, L * .72, w, new, None, (18, 42), 0., (.52, .42, .22), .002)


def pine_spray(g, r, L=.62, n=11, needle=.055, side=.30, col=(.185, .265, .135), new=(.30, .38, .17), ang=(30, 62), dens=26):
    main = wander(r, (0, 0, 0), (r(-.1, .1), 1, 0), L, 8, .35); tube(g, main, np.linspace(.0075, .003, 9), 6, (.44, .28, .17)); sg = 1; pine_brush(g, r, main[-1], main[-1] - main[-2], .13, needle, col, new, dens=dens)
    for i in range(n):
        t = .24 + .74 * (i + r(-.2, .2)) / n; p, d = at(main, t); sg = -sg; ln = side * (1.05 - .55 * t) * r(.6, 1.1); s = wander(r, p, rot(d, math.radians(r(*ang)) * sg, (0, 0, 1)) + np.array([0, .12, r(-.45, .45)]), ln, 5, .3, (0, .25, 0)); tube(g, s, np.linspace(.004, .0022, 6), 5, (.44, .28, .17)); pine_brush(g, r, s[-1], s[-1] - s[-2], r(.09, .14), needle * r(.85, 1.1), col, new, dens=dens)
        if ln > .13:
            for j in (0, 1):
                p2, d2 = at(s, r(.45, .8)); s2 = wander(r, p2, rot(d2, math.radians(r(35, 60)) * (1 if j else -1), (0, 0, 1)) + np.array([0, .1, r(-.4, .4)]), ln * r(.3, .5), 3, .3); tube(g, s2, [.0028, .0025, .0022, .002], 4, (.44, .28, .17)); pine_brush(g, r, s2[-1], s2[-1] - s2[-2], r(.07, .12), needle * r(.8, 1.05), col, new, dens=dens)


def juniper_spray(g, r, L=.5, n=26):
    main = wander(r, (0, 0, 0), (r(-.05, .05), 1, 0), L, 8, .2); shoot(g, r, main, 12, .012, .0015, (.23, .33, .23), None, (45, 70), 0., (.40, .28, .17), .0025); sg = 1
    for i in range(n):
        t = .04 + .92 * i / n; p, d = at(main, t); sg = -sg; ln = .22 * (1 - .6 * t) * r(.6, 1.15); s = wander(r, p, rot(d, math.radians(r(25, 48)) * sg, (0, 0, 1)) + np.array([0, .1, r(-.4, .4)]), ln, 5, .25, (0, .3, 0)); shoot(g, r, s, 12, .012, .0015, (.23, .33, .23), (.31, .42, .28), (45, 70), 0., (.40, .28, .17), .0015)
        for j in range(3):
            p2, d2 = at(s, r(.2, .85)); s2 = wander(r, p2, rot(d2, math.radians(r(25, 45)) * r.pick([-1, 1]), (0, 0, 1)) + np.array([0, .1, r(-.3, .3)]), ln * r(.25, .5), 3, .2); shoot(g, r, s2, 12, .011, .0015, (.23, .33, .23), (.31, .42, .28), (45, 70), 0., (.40, .28, .17), .0012)


# ---- pictures

def shade(g, pics, much=.75, front=(0, 0, 1), bias=.012, soft=.05, res=768, dirs=26):
    """Leaves under leaves are darker: the share of the sky on the card's front goes into the colour."""
    P, N, UV, C, T, M = g.flat(); f = np.asarray(front, float); f /= np.linalg.norm(f); a = np.cross(f, [.2, .9, .1]); a /= np.linalg.norm(a); Q = np.stack([a, f, np.cross(a, f)])
    h = Geo(); h.add(P @ Q.T, N @ Q.T, UV, C, T, 0); h.M = [M]; s = sky(h, pics, P @ Q.T, dirs, res, bias, soft, down=0.); s = np.clip(s / np.percentile(s, 97), 0, 1); C = C.copy(); C[:, :3] *= (1 - much + much * s ** 1.1)[:, None]; g.C = [C]; return s


def frame_of(g, pad=.012, q=99.95):
    P = g.flat()[0]; top = np.percentile(P[:, 1], q) + pad; wide = 2 * np.percentile(np.abs(P[:, 0]), q) + pad; return wide, top


class Atlas:
    """Cards side by side on one picture."""
    def __init__(s, w, h): s.w, s.h = w, h; s.c = np.zeros((h, w, 3), 'f4'); s.a = np.zeros((h, w), 'f4'); s.n = np.zeros((h, w, 3), 'f4') + [.5, .5, 1]; s.cards = []; s.gap = []
    def put(s, x, y, w, h, g, pics, tag, W=None, H=None, x0=None, y0=0., az=0., el=0., ss=4, **more):
        """Takes the picture of g into the cell; keeps the plant's own proportions."""
        fw, fh = frame_of(g); 
        if W is None: H = max(fh, fw * h / w); W = H * w / h
        x0 = -W / 2 if x0 is None else x0; r = shot(g, pics, (x0, y0, x0 + W, y0 + H), (w, h), az, el, ss); s.paste(x, y, r, tag, W, H, **more); return s.cards[-1]
    def paste(s, x, y, r, tag, W, H, **more):
        h, w = r['a'].shape; a = r['a'].copy(); a[:1], a[-1:], a[:, :1], a[:, -1:] = 0, a[-1:], 0, 0; s.c[y:y + h, x:x + w] = bleed(r['c'], a); s.a[y:y + h, x:x + w] = a; n = r['n'].copy(); f = np.clip(a * 2, 0, 1)[..., None]; s.n[y:y + h, x:x + w] = bleed(n, a) * .5 + .5
        s.cards.append(dict(tag=tag, uv=[x / s.w, 1 - (y + h) / s.h, (x + w) / s.w, 1 - y / s.h], w=round(W, 4), h=round(H, 4), cover=round(float((a > .4).mean()), 3), **more)); print('  ', tag, w, h, '%.2f x %.2f m' % (W, H), 'cover', s.cards[-1]['cover'], flush=True)
    def save(s, p, meta=None):
        Image.fromarray((np.dstack([s.c, s.a]).clip(0, 1) * 255 + .5).astype(np.uint8)).save(p + '_c.png'); png(p + '_n.png', s.n); json.dump({'cards': s.cards, **(meta or {})}, open(p + '.json', 'w'), indent=1, default=float)


def heap(r, sprays, n, L, wide, deep=.5, limb=(.30, .24, .19), rl=.012, droop=0.):
    """A bough: many sprays along a limb, for the coarser levels."""
    g = Geo(); main = wander(r, (0, 0, 0), (0, 1, 0), L, 8, .25); tube(g, main, np.linspace(rl, .003, 9), 6, limb); sg = 1
    for i in range(n):
        t = .1 + .88 * (i + r(-.3, .3)) / n; p, d = at(main, t); sg = -sg; s = sprays[i % len(sprays)] if i % 2 else r.pick(sprays); P = s.flat()[0]; h = P[:, 1].max(); reach = wide * (1 - .55 * t) * r(.55, 1.); dd = rot(d, math.radians(r(35, 70)) * sg * (0.15 if i == n - 1 else 1), (0, 0, 1)); q = p + dd * max(0, reach - h) + np.array([0, 0, r(-deep, deep) * .4])
        if reach > h: tube(g, [p, q], [.005, .003], 4, limb)
        dd = dd + np.array([0, -droop, r(-.35, .35)]); f, a, b = frame(dd, (r.n(.35), r.n(.35), 1.)); M = np.stack([-a if a[0] < 0 else a, f, b], 1); M[:, 0] = np.cross(M[:, 1], M[:, 2]); g.join(s, M, q)
    return g


def make(kind, out):
    r = R(sum(ord(c) * 31 ** i for i, c in enumerate(kind)) % 2 ** 31); K = Kind(); A = Atlas(2048, 2048); sprays = []; meta = {}
    def spray(fn, *a, much=.7, **k):
        g = Geo(); fn(g, r, *a, **k); P = g.flat()[0]
        # its middle over its foot
        for _ in range(2):
            P = g.flat()[0]; m = P.mean(0); an = math.atan2(m[0], m[1]); c, s = math.cos(an), math.sin(an); Q = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.]]); f = g.flat(); g.P = [(f[0] @ Q.T).astype('f4')]; g.N = [(f[1] @ Q.T).astype('f4')]
        shade(g, K.pics, much); sprays.append(g); return g
    four = [(0, 0), (1024, 0), (0, 1024)]
    def boughs(n, L, wide, use=None, tag='bough', **k):
        for i in range(4):
            g = heap(r, use or sprays, n, L * r(.92, 1.08), wide, **k); shade(g, K.pics, .85, bias=.03, soft=.10, res=900, dirs=18); A.put(1024 + (i % 2) * 512, 1024 + (i // 2) * 512, 512, 512, g, K.pics, tag, ss=5)
    def three(gs, tag='spray'):
        for (x, y), g in zip(four, gs): A.put(x, y, 1024, 1024, g, K.pics, tag)
    if kind == 'birch':
        p = K.drawn('birch', 3) + K.drawn('birch2', 2); a = dict(pics=p, len=.74, side=.36, sides=17, leaves=13, mainleaves=18, subs=1, leaf=.052, bend=.35, ang=(22, 50), tilt=.55, petiole=.32, r=.0032, bark=(.24, .14, .11), hang=.0, cluster=1., wide=1.0)
        three([spray(broad, a), spray(broad, {**a, 'sides': 15})])
        # long hanging strands: two to a cell, drawn foot up, tip down when hung
        st = dict(a, len=1.25, side=.20, sides=19, leaves=8, mainleaves=26, main0=.1, subs=0, ang=(12, 30), taper=.35, bend=.22, r=.0026, leafang=(20, 62), petiole=.36)
        for i in range(2): A.put(i * 512, 1024, 512, 1024, spray(broad, {**st, 'len': 1.25 - .15 * i}), K.pics, 'strand')
        # the coarse levels hang too: a curtain of strands, drawn foot up
        for i in range(4):
            g = Geo()
            for j in range(15): x = (j / 14 - .5) * 1.05 + r(-.06, .06); y = r(0, .55) * (1.2 - abs(x)); M = np.eye(3); q = r.n(.13); M[:2, :2] = [[math.cos(q), math.sin(q)], [-math.sin(q), math.cos(q)]]; f = r.pick([-1, 1]); M[:, 0] *= f; M[:, 2] *= f; g.join(sprays[2 + j % 2] if j % 3 else sprays[j % 2], M, (x, y, r(-.3, .3)))
            shade(g, K.pics, .85, bias=.03, soft=.10, res=900, dirs=18); A.put(1024 + (i % 2) * 512, 1024 + (i // 2) * 512, 512, 512, g, K.pics, 'bough', ss=5)
    elif kind == 'lime':
        p = K.drawn('lime', 4); b = K.drawn('bract', 2)
        def one(g, r, p_, d, up, L, pics, **k):
            one_leaf(g, r, p_, d, up, L, pics, **k)
            if r(0, 1) < .10: # the pale wing of the flowers and its small nuts
                dd = d + r.v(.4); dd /= np.linalg.norm(dd); one_leaf(g, r, p_, dd, up + r.v(.3), L * .95, b, 1.0, pet=.05, rows=4, cols=3); q = p_ + dd * L * .55
                for _ in range(5): e = dd + r.v(.55); hairs(g, q[None], e[None], L * .55, .0012, (.55, .55, .28)); c = q + e / np.linalg.norm(e) * L * .55; tube(g, [c - UP * .003, c, c + UP * .003], [.0015, .0032, .0015], 5, (.52, .54, .30))
        a = dict(pics=p, one=one, len=.70, side=.38, sides=15, leaves=13, mainleaves=17, leaf=.072, ang=(42, 68), tilt=.34, petiole=.42, r=.0045, bark=(.30, .22, .17), cluster=1., bend=.4, leafang=(40, 80), curl=(.0, .4))
        three([spray(broad, a), spray(broad, a), spray(broad, {**a, 'sides': 17, 'len': .76, 'leaf': .066})]); boughs(13, 1.75, 1.15)
    elif kind == 'maple':
        p = K.scan('LeafSet010', [0, 1, 2, 3], (.25, .36, .13)); a = dict(pics=p, len=.76, side=.40, sides=12, leaves=7, mainleaves=11, leaf=.175, ang=(42, 66), tilt=.34, petiole=.01, r=.006, bark=(.32, .27, .21), cluster=.75, bend=.35, leafang=(30, 80), petcol=(.45, .30, .20))
        three([spray(broad, a), spray(broad, a), spray(broad, {**a, 'sides': 14})]); boughs(13, 1.8, 1.2)
    elif kind == 'ash':
        p = K.drawn('leaflet', 3)
        def one(g, r, p_, d, up, L, pics, **k): pinnate(g, r, p_, d, up, L, pics, n=5, leaf=.36, wide=.86)
        a = dict(pics=p, one=one, len=.62, side=.30, sides=6, leaves=4, mainleaves=7, leaf=.24, ang=(40, 60), tilt=.35, r=.007, bark=(.36, .35, .29), cluster=.7, leafang=(25, 70), miss=.02)
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.8, 1.2)
    elif kind == 'aspen':
        p = K.drawn('aspen', 4); a = dict(pics=p, len=.64, side=.32, sides=14, leaves=11, mainleaves=15, leaf=.056, ang=(35, 60), tilt=.75, petiole=.85, r=.005, bark=(.40, .37, .28), cluster=.75, leafang=(30, 95), petcol=(.47, .47, .28))
        three([spray(broad, a) for _ in range(3)]); boughs(14, 1.7, 1.05)
    elif kind == 'alder':
        p = K.drawn('alder', 3) + K.drawn('alderg', 1); a = dict(pics=p, len=.66, side=.34, sides=13, leaves=10, mainleaves=14, leaf=.074, ang=(40, 66), tilt=.38, petiole=.28, r=.005, bark=(.27, .22, .18), cluster=.85, leafang=(35, 75))
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.7, 1.05)
    elif kind == 'willow':
        p = K.drawn('willow', 4); a = dict(pics=p, len=.80, side=.42, sides=17, leaves=15, mainleaves=22, leaf=.092, ang=(22, 46), tilt=.6, petiole=.08, r=.004, bark=(.42, .40, .24), cluster=1., leafang=(22, 55), curl=(.1, .8), wide=1.15, hue=.1)
        three([spray(broad, a) for _ in range(3)]); boughs(15, 1.8, 1.05)
    elif kind == 'sallow':
        p = K.drawn('sallow', 4); a = dict(pics=p, len=.58, side=.30, sides=12, leaves=10, mainleaves=14, leaf=.058, ang=(28, 55), tilt=.5, petiole=.14, r=.0045, bark=(.33, .28, .20), cluster=1., leafang=(30, 70))
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.0, .7)
    elif kind == 'apple':
        p = K.drawn('apple', 4, spots=.02); a = dict(pics=p, len=.56, side=.26, sides=11, leaves=9, mainleaves=11, leaf=.076, ang=(40, 75), tilt=.5, petiole=.3, r=.0055, bark=(.33, .28, .24), cluster=.55, leafang=(25, 85), bend=.55)
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.35, .95)
    elif kind == 'hedge':
        p = K.drawn('apple', 3) + K.drawn('birch2', 1); a = dict(pics=p, len=.50, side=.26, sides=13, leaves=11, mainleaves=15, leaf=.046, ang=(35, 65), tilt=.5, petiole=.2, r=.0042, bark=(.33, .28, .24), cluster=.75, leafang=(25, 80), bend=.5)
        three([spray(broad, a) for _ in range(3)]); boughs(13, .9, .65)
    elif kind == 'cherry':
        p = K.drawn('cherry', 4); a = dict(pics=p, len=.60, side=.28, sides=11, leaves=9, mainleaves=13, leaf=.080, ang=(35, 60), tilt=.45, petiole=.25, r=.0045, bark=(.33, .22, .19), cluster=.7, leafang=(30, 75), hang=.15)
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.35, .9)
    elif kind == 'lilac':
        p = K.scan('LeafSet004', [0, 3, 4, 5], (.21, .32, .13)); a = dict(pics=p, len=.58, side=.28, sides=11, leaves=7, mainleaves=11, leaf=.105, ang=(32, 55), tilt=.4, petiole=.01, r=.005, bark=(.38, .35, .29), cluster=.9, leafang=(40, 70))
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.0, .75)
    elif kind == 'hazel':
        p = K.scan('LeafSet009', [0, 1, 3, 5], (.25, .37, .14)); a = dict(pics=p, len=.66, side=.36, sides=9, leaves=6, mainleaves=10, leaf=.098, ang=(42, 66), tilt=.35, petiole=.15, r=.005, bark=(.38, .30, .22), cluster=1., leafang=(40, 75))
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.2, .8)
    elif kind == 'currant':
        p = K.drawn('currant', 3); q = K.drawn('gooseberry', 2)
        def one(g, r, p_, d, up, L, pics, **k):
            one_leaf(g, r, p_, d, up, L, pics, **k)
            if r(0, 1) < .2:
                e = p_.copy()
                for j in range(6): e = e + np.array([r.n(.004), -.009, r.n(.004)]) + d * .002; c = e + r.v(.005); tube(g, [c - UP * .0045, c - UP * .002, c + UP * .002, c + UP * .0045], [.001, .0045, .0045, .001], 6, r.pick([(.50, .04, .035), (.55, .06, .04), (.45, .30, .12)]))
        a = dict(pics=p, one=one, len=.52, side=.26, sides=10, leaves=7, mainleaves=10, leaf=.066, ang=(28, 52), tilt=.45, petiole=.5, r=.0045, bark=(.35, .27, .20), cluster=.8, leafang=(35, 85)); three([spray(broad, a), spray(broad, a), spray(broad, {**a, 'pics': q, 'leaf': .042, 'sides': 13, 'leaves': 9})]); boughs(12, .8, .6)
    elif kind == 'raspberry':
        p = K.drawn('raspberry', 4)
        def one(g, r, p_, d, up, L, pics, **k): 
            pinnate(g, r, p_, d, up, L, pics, n=r.pick([1, 2, 2]), leaf=.5, ang=(60, 80))
            if r(0, 1) < .22:
                for j in range(4): e = p_ + d * L * .4 + r.v(.02); tube(g, [e - UP * .008, e - UP * .004, e + UP * .003, e + UP * .007], [.002, .0065, .007, .002], 7, r.pick([(.52, .07, .08), (.55, .16, .12), (.50, .46, .28)]))
        a = dict(pics=p, one=one, len=.7, side=.2, sides=5, leaves=4, mainleaves=11, main0=.15, leaf=.165, ang=(30, 55), tilt=.35, r=.004, bark=(.45, .33, .22), cluster=1., leafang=(50, 85), miss=.0); three([spray(broad, a) for _ in range(3)]); boughs(10, .9, .55)
    elif kind == 'spruce':
        three([spray(spruce_frond, much=.55), spray(spruce_frond, L=.85, side=.46, ns=20, much=.55)])
        for i in range(2): A.put(i * 512, 1024, 512, 1024, spray(spruce_comb, W=.40, H=.80, much=.5), K.pics, 'comb')
        boughs(15, 1.8, 1.0, use=sprays[:2], limb=(.30, .22, .15))
    elif kind == 'pine':
        three([spray(pine_spray, much=.6), spray(pine_spray, L=.55, n=12, much=.6), spray(pine_spray, L=.6, side=.36, n=13, much=.6)]); boughs(14, 1.35, .95, limb=(.42, .27, .17))
    elif kind == 'juniper':
        three([spray(juniper_spray, much=.6) for _ in range(3)]); boughs(13, .85, .5, limb=(.38, .27, .18))
    elif kind == 'oak':
        p = K.scan('LeafSet016', [0, 1, 2, 3, 4], (.27, .37, .14)); a = dict(pics=p, len=.66, side=.35, sides=13, leaves=10, mainleaves=13, leaf=.105, ang=(40, 70), tilt=.38, petiole=.06, r=.006, bark=(.33, .28, .22), cluster=.55, leafang=(25, 80), bend=.45)
        three([spray(broad, a) for _ in range(3)]); boughs(13, 1.75, 1.15)
    elif kind == 'poplar':
        p = K.drawn('birch2', 3, teeth=(16, .02, 0), col=(.27, .38, .15), pts=[(0, 0), (.2, 0), (.42, .08), (.46, .2), (.40, .36), (.27, .58), (.13, .80), (.04, .94), (0, 1)]); a = dict(pics=p, len=.74, side=.34, sides=15, leaves=11, mainleaves=17, leaf=.066, ang=(20, 42), tilt=.65, petiole=.6, r=.005, bark=(.44, .40, .30), cluster=1., leafang=(30, 90))
        three([spray(broad, a) for _ in range(3)]); boughs(15, 1.8, .85)
    else: raise SystemExit('no such kind ' + kind)
    os.makedirs(out, exist_ok=True); A.save(f'{out}/{kind}', meta)


if __name__ == '__main__':
    for k in sys.argv[2:]: print(k, flush=True); make(k, sys.argv[1])
