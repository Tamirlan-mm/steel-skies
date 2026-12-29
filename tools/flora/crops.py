"""Field crops, meadow, weeds and garden rows as tufts for MultiMesh carpets.

  python crops.py <out folder> <parts folder> <kind> ...     -> <kind>_c.png, <kind>_n.png, parts/<kind>.npz and .json for pack.py
Every plant is first grown whole (herbs.py), then pictured; near tufts are many small upright pictures of single stalks, or real
leaves cut from the same sheet; the middle and far levels are pictures of a whole piece of the stand.
Vertex data: uv; uv2 = (phase, share of the height); colour r = light down in the stand, g = phase.
"""
import json, os, sys
import numpy as np
from PIL import Image
from snap import *
from herbs import *
import shapes as LV
from twigs import shade


class Shelf:
    """All pictures of one kind on one sheet."""
    def __init__(s, size): s.S = size; s.c = np.zeros((size, size, 3), 'f4'); s.a = np.zeros((size, size), 'f4'); s.n = np.zeros((size, size, 3), 'f4') + [.5, .5, 1]; s.cells = {}; s.pics = []; s.x = s.y = s.row = 0
    def room(s, w, h):
        if s.x + w > s.S: s.x = 0; s.y += s.row; s.row = 0
        if s.y + h > s.S: raise SystemExit('the sheet is full')
        r = (s.x, s.y); s.x += w; s.row = max(s.row, h); return r
    def paste(s, name, c, a, n, W, H, foot=0.):
        h, w = a.shape; x, y = s.room(w, h); a = a.copy(); a[:2] = 0; a[:, :2] = a[:, -2:] = 0; s.c[y:y + h, x:x + w] = bleed(c, a); s.a[y:y + h, x:x + w] = a; s.n[y:y + h, x:x + w] = n * .5 + .5
        m = a > .3; ys = np.where(m.any(1))[0]; s.cells[name] = dict(uv=(x / s.S, 1 - (y + h) / s.S, (x + w) / s.S, 1 - y / s.S), w=W, h=H, mask=m[::-1], cover=float(m.mean())); return s.cells[name]
    def leaf(s, name, px, c, n): # a leaf's own picture; also for painting whole plants
        im = lambda x: np.asarray(Image.fromarray(x).resize((px, px), Image.LANCZOS), 'f4') / 255; q = im(np.asarray(c, np.uint8)); s.paste(name, q[..., :3], q[..., 3], im(np.asarray(n, np.uint8)) * 2 - 1, 1., 1.); s.cells[name]['pic'] = len(s.pics); s.pics.append(Pic(c, n, own=0.)); return len(s.pics) - 1
    def drawn(s, name, px, n, **o): return [s.leaf(f'{name}{i}', px, *x) for i, x in enumerate(LV.drawn(name, n, **o))]
    def swatch(s, name, col, px=32): c = np.ones((px, px, 3)) * col; x, y = s.room(px, px); s.c[y:y + px, x:x + px] = c; s.a[y:y + px, x:x + px] = 1; e = 8 / s.S; s.cells[name] = dict(uv=(x / s.S + e, 1 - (y + px) / s.S + e, (x + px) / s.S - e, 1 - y / s.S - e), col=np.asarray(col, float)); return name
    def bake(s, name, g, W, H, w, h, az=0., el=0., ss=4, much=.5, y0=0., pic=False, front=None):
        if much: shade(g, s.pics, much, front=front or (0, .5, .87), bias=.012, soft=.05, res=900, dirs=16)
        r = shot(g, s.pics, (-W / 2, y0, W / 2, y0 + H), (w, h), az, el, ss); c = s.paste(name, r['c'], r['a'], r['n'], W, H)
        if pic: q = lambda x: (x.clip(0, 1) * 255 + .5).astype(np.uint8); c['pic'] = len(s.pics); s.pics.append(Pic(q(np.dstack([bleed(r['c'], r['a']), r['a']])), q(r['n'] * .5 + .5), own=0.))
        return c
    def trim(s): h = min(s.S, -(-(s.y + s.row) // 128) * 128); s.c, s.a, s.n = s.c[:h], s.a[:h], s.n[:h]; return h
    def save(s, p): Image.fromarray((np.dstack([s.c, s.a]).clip(0, 1) * 255 + .5).astype(np.uint8)).save(p + '_c.png'); png(p + '_n.png', s.n)


class Low:
    """What goes into the game."""
    def __init__(s): s.P, s.N, s.UV, s.ph, s.T, s.n = [], [], [], [], [], 0
    def add(s, P, N, UV, T, ph): P = np.asarray(P, 'f4').reshape(-1, 3); s.P.append(P); s.N.append(np.broadcast_to(np.asarray(N, 'f4'), P.shape)); s.UV.append(np.asarray(UV, 'f4').reshape(-1, 2)); s.T.append(np.asarray(T).reshape(-1, 3) + s.n); s.ph.append(np.full(len(P), ph, 'f4')); s.n += len(P)
    @property
    def tris(s): return sum(len(t) for t in s.T)
    def mesh(s, high, dark=.3, bright=1.2):
        P, N, UV, ph = (np.concatenate(x) for x in (s.P, s.N, s.UV, s.ph)); T = np.concatenate(s.T); y = np.clip(P[:, 1] / high, 0, 1); l = dark + (1 - dark) * np.clip(y * bright, 0, 1) ** 1.1; uv = UV.copy(); uv[:, 1] = 1 - uv[:, 1]
        return dict(pos=P, nor=unit(N).astype('f4'), uv=uv, uv2=np.stack([ph, y], 1).astype('f4'), col=np.stack([l, ph, 0 * l], 1).astype('f4'), ix=T.astype('u4'))


def edges(c, rows):
    k = ('e', rows)
    if k in c: return c[k]
    a = c['mask']; h, w = a.shape; ys = np.where(a.any(1))[0]; top = min(1., (ys.max() + 3) / h); vs = np.linspace(0, 1, rows) ** .85 * top; l, r = np.ones(h), np.zeros(h)
    for y in ys: x = np.where(a[y])[0]; l[y], r[y] = x[0] / w, (x[-1] + 1) / w
    L, Q = [], []
    for i in range(rows): lo, hi = int(vs[max(0, i - 1)] * h), max(int(vs[max(0, i - 1)] * h) + 1, int(vs[min(rows - 1, i + 1)] * h)); L.append(l[lo:hi].min()); Q.append(r[lo:hi].max())
    c[k] = (np.minimum(np.array(L) - .01, .5).clip(0, 1), np.maximum(np.array(Q) + .01, .5).clip(0, 1), vs); return c[k]


def upright(m, c, x, z, yaw, rows=3, size=1., lean=(0, 0), ph=0., out=.35, wide=1.):
    """A picture of stalks standing in the tuft."""
    L, Q, vs = edges(c, rows); s = np.array([math.cos(yaw), 0, -math.sin(yaw)]); f = np.array([math.sin(yaw), 0, math.cos(yaw)]); H = c['h'] * size; u = np.stack([L, Q], 1); P = np.array([x, 0, z]) + s * ((u - .5) * c['w'] * size * wide)[..., None] + UP * (vs * H)[:, None, None] + np.array([lean[0], 0, lean[1]]) * ((vs ** 1.5) * H)[:, None, None]
    u0, v0, u1, v1 = c['uv']; UV = np.stack([u0 + (u1 - u0) * u, np.repeat(v0 + (v1 - v0) * vs[:, None], 2, 1)], -1); r = math.hypot(x, z) + 1e-6; N = UP * .9 + f * .25 + np.array([x / r, 0, z / r]) * out; T = np.concatenate([[[i * 2, i * 2 + 1, i * 2 + 2], [i * 2 + 1, i * 2 + 3, i * 2 + 2]] for i in range(rows - 1)]); m.add(P, unit(N), UV, T, ph)


class Herb:
    """A plant as a list of its parts, so that the same plant can be painted whole and built lightly."""
    def __init__(s): s.o = []
    def stem(s, pts, r0, r1, col): s.o.append(('stem', np.asarray(pts, float), r0, r1, col))
    def leaf(s, p, d, up, L, pic, wide=1., curl=.4, fold=.2, rows=3, cols=2, tint=1., gravity=0.): s.o.append(('leaf', np.asarray(p, float), unit(np.asarray(d, float)), np.asarray(up, float), L, pic, wide, curl, fold, rows, cols, tint, gravity))
    def cup(s, c, rad, tall, a0, half, pic, tint=1., n=4):
        """A leaf that lies closed around a head: a piece of a ball, the leaf's foot below, its tip over the crown."""
        u, v = np.meshgrid(np.linspace(-1, 1, n + 1), np.linspace(0, 1, n + 1)); e = np.radians(158 - 180 * v); a = a0 + u * half * np.sin(np.clip(e, .5, 2.4)) ** -.35; O = np.stack([np.cos(a) * np.sin(e), np.cos(e), np.sin(a) * np.sin(e)], -1).reshape(-1, 3); i = np.arange(n * (n + 1)).reshape(n, n + 1)[:, :n].ravel()
        T = np.concatenate([np.stack([i, i + n + 1, i + 1], 1), np.stack([i + 1, i + n + 1, i + n + 2], 1)]); s.o.append(('cup', np.asarray(c, float) + O * [rad, tall, rad], O, np.stack([u * .5 + .5, v], -1).reshape(-1, 2), T, pic, tint))
    def join(s, h, at=(0, 0, 0), yaw=0., size=1.):
        c, n = math.cos(yaw), math.sin(yaw); M = np.array([[c, 0, n], [0, 1, 0], [-n, 0, c]]); at = np.asarray(at, float)
        for q in h.o: s.o.append((q[0], q[1] @ M.T * size + at, q[2] * size, q[3] * size, q[4]) if q[0] == 'stem' else (q[0], q[1] @ M.T * size + at, q[2] @ M.T) + q[3:] if q[0] == 'cup' else (q[0], M @ q[1] * size + at, M @ q[2], M @ q[3], q[4] * size) + q[5:])
    def whole(s, sh, g=None):
        g = g or Geo()
        for q in s.o:
            if q[0] == 'stem': tube(g, q[1], np.linspace(q[2], q[3], len(q[1])), 6, sh.cells[q[4]]['col'])
            elif q[0] == 'cup': g.add(q[1], q[2], q[3], np.ones(3) * q[6], q[4], sh.cells[q[5]]['pic'])
            else: _, p, d, up, L, pic, wide, curl, fold, rows, cols, tint, gr = q; blade(g, p, d, up, L, L * wide, (0, 0, 1, 1), sh.cells[pic]['pic'], np.ones(3) * tint, max(4, rows), max(3, cols), fold, curl, gravity=gr)
        return g
    def light(s, sh, m, r, sides=3):
        """The same with few triangles."""
        for q in s.o:
            ph = r(0, 1)
            if q[0] == 'stem':
                pts = q[1][::max(1, (len(q[1]) - 1) // 2)] if len(q[1]) > 3 else q[1]; pts = pts if np.allclose(pts[-1], q[1][-1]) else np.r_[pts, q[1][-1:]]; h = Geo(); tube(h, pts, np.linspace(q[2], q[3], len(pts)) * 1.15, sides, (1, 1, 1)); P, N, UV, C, T, M = h.flat(); u = sh.cells[q[4]]['uv']; m.add(P, N * .7 + UP * .4, np.tile([(u[0] + u[2]) / 2, (u[1] + u[3]) / 2], (len(P), 1)), T, .5)
            elif q[0] == 'cup': u = np.array(sh.cells[q[5]]['uv']); m.add(q[1], q[2] * .8 + UP * .3, u[:2] + (u[2:] - u[:2]) * q[3], q[4], ph)
            else:
                _, p, d, up, L, pic, wide, curl, fold, rows, cols, tint, gr = q; h = Geo(); blade(h, p, d, up, L, L * wide, sh.cells[pic]['uv'], 0, (1, 1, 1), rows, cols, fold if cols > 2 else 0, curl, gravity=gr); P, N, UV, C, T, M = h.flat(); N = N * np.sign(N[:, 1:2] + .2) * .7 + UP * .5; m.add(P, N, UV, T, ph)


def clump(fn, r, n, wx, wz):
    """Many plants on a piece of ground wx by wz."""
    g = Geo(); k = max(1, round(math.sqrt(n * wx / wz))); q = max(1, round(n / k))
    for i in range(k):
        for j in range(q): fn(g, r, np.array([((i + r(.05, .95)) / k - .5) * wx, 0, ((j + r(.05, .95)) / q - .5) * wz]))
    return g


# ---- stands of stalks: rye, oats, barley, flax, clover, meadow, sedge

def stand(sh, r, kinds, high, near, mid, far, cards, radius, rows=3, tuftw=(.95, 2.3), much=.55):
    """kinds: a list of plant functions for each variant; near: (cells, stalks in one, metres wide, px wide, px high); mid, far: (stalks, metres wide, deep, px w, px h)"""
    V = len(kinds); out = [[] for _ in range(V)]; H = high * 1.04; n, k, W, pw, ph = near; per = n // V
    for v in range(V):
        for i in range(per):
            g = Geo(); f = kinds[v]
            for j in range(k): f(g, r, np.array([((j + r(.2, .8)) / k - .5) * W * .62, 0, r(-.03, .03)]))
            sh.bake(f'n{v}_{i}', g, W, H, pw, ph, much=.35)
    for v in range(V):
        for i in range(max(1, 4 // V)): sh.bake(f'm{v}_{i}', clump(kinds[v], r, mid[0], mid[1] * .9, mid[2]), mid[1], H, mid[3], mid[4], much=much)
    # a carpet puts one variant on a whole far tile: so every middle and far tuft holds all the mixes, or the field would show squares
    every = lambda g, r, x: kinds[int(r(0, V))](g, r, x)
    for v in range(min(V, 2)): sh.bake(f'f{v}', clump(every, r, far[0], far[1] * .96, far[2]), far[1], H, far[3], far[4], ss=3, much=much)
    for v in range(V):
        m = Low()
        for i in range(cards): a = i * 2.39996 + r(-.3, .3); q = radius * math.sqrt((i + .5) / cards); upright(m, sh.cells[f'n{v}_{i % per}'], q * math.cos(a), q * math.sin(a), r(0, 6.283), rows, r(.88, 1.03), (r.n(.05), r.n(.05)), i / cards)
        out[v].append(m); m = Low(); q = max(1, 4 // V)
        for i in range(3): a = i * math.pi / 3 + r(-.2, .2); upright(m, sh.cells[f'm{(v + i) % V}_{i % q}'], math.sin(a) * .10, math.cos(a) * .10, a, 3 if high > .5 else 2, tuftw[0] / mid[1] if high < .3 else 1., (r.n(.03), r.n(.03)), i / 3, wide=tuftw[0] / mid[1])
        out[v].append(m); m = Low()
        for i in range(2): a = i * math.pi / 2 + r(-.2, .2); upright(m, sh.cells[f'f{(v + i) % min(V, 2)}'], 0, 0, a, 2, 1., (0, 0), i / 2, wide=tuftw[1] / far[1])
        out[v].append(m)
    return out


# ---- plants of real leaves

def herbs(sh, r, plants, high, W, px, spread=.25, far=1.):
    """plants: for each variant a list of (Herb, x, z, yaw, size)"""
    out = []; hs = []
    for v, l in enumerate(plants):
        h = Herb()
        for q, x, z, a, s in l: h.join(q, (x, 0, z), a, s)
        hs.append(h)
        for k in range(2): sh.bake(f'm{v}_{k}', h.whole(sh), W, high * 1.04, px[0], px[1], az=k * math.pi / 2, much=.6)
    for v, h in enumerate(hs):
        m = Low(); h.light(sh, m, r); a = Low()
        for k in range(2): upright(a, sh.cells[f'm{v}_{k}'], 0, 0, k * math.pi / 2, 3 if high > .5 else 2, ph=k / 2)
        if high < W * .8: # low and broad: from above it needs a lid
            c = sh.cells.get(f't{v}') or sh.bake(f't{v}', h.whole(sh), W, W, px[0] // 2 * 2, px[0] // 2 * 2, el=math.pi / 2 - .001, y0=-W / 2, much=.6, front=(0, 1, .05)); u = c['uv']; P, _, _, _, T, _ = h.whole(sh).flat(); e = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); w = np.abs(e[:, 1]); at = P[T].mean(1)[:, 1]; o = np.argsort(at); y = float(at[o][np.searchsorted(np.cumsum(w[o]), .80 * w.sum())]); print(f'  lid at {y:.2f} of {P[:, 1].max():.2f}'); a.add([[-W / 2, y, W / 2], [W / 2, y, W / 2], [W / 2, y, -W / 2], [-W / 2, y, -W / 2]], UP, [[u[0], u[1]], [u[2], u[1]], [u[2], u[3]], [u[0], u[3]]], [[0, 1, 2], [0, 2, 3]], .5)
        b = Low()
        for k in range(2): upright(b, sh.cells[f'm{v}_{k}'], 0, 0, k * math.pi / 2, 2, ph=k / 2)
        out.append([m, a, b])
    return out


def scatter(r, make, n, rad, sizes=(.8, 1.05)): return [(make(i), rad * math.sqrt((i + .3) / n) * math.cos(i * 2.4 + 1), rad * math.sqrt((i + .3) / n) * math.sin(i * 2.4 + 1), r(0, 6.283), r(*sizes)) for i in range(n)]


def nettle(sh, r):
    sh.swatch('stem', (.34, .36, .18)); sh.swatch('top', (.40, .47, .24)); sh.drawn('nettle', 256, 3)
    def one(i, h=1.05):
        p = Herb(); H = h * r(.85, 1.1); q = arc(r, (0, 0, 0), UP + r.flat() * .12, H, 6, 0, .06); p.stem(q, .0036, .0016, 'stem'); n = 10
        for k in range(n):
            t = .22 + .76 * (k + .3) / n; c = q[int(t * 6)] + (q[min(6, int(t * 6) + 1)] - q[int(t * 6)]) * (t * 6 % 1); L = .140 * math.sin(math.pi * min(1, .30 + t * .60)) ** .8 * r(.85, 1.1); a = k * 1.5708 + r.n(.12)
            for z in (0, math.pi): o = np.array([math.cos(a + z), 0, math.sin(a + z)]); p.leaf(c + o * .012, o + UP * (.10 if t < .85 else .7), UP + o * .2, L * 1.06, f'nettle{r.pick([0, 1, 2])}', curl=.6, gravity=.45, rows=3 if t < .42 else 2)
        return p
    return herbs(sh, r, [scatter(r, one, 4, .20) for _ in range(3)], 1.12, .72, (256, 384))


def burdock(sh, r):
    sh.swatch('stem', (.42, .36, .27)); sh.drawn('burdock', 384, 2); g = Geo()
    for i in range(3): # burs
        c = np.array([(i - 1) * .022, .02 + .012 * (i % 2), 0]); tube(g, [[c[0], -.012, 0], c], [.0014, .0012], 4, (.40, .40, .22)); ball(g, c, .010, (.40, .44, .22), 10, 6); k = 90; a = np.arange(k) * 2.4; y = 1 - 2 * (np.arange(k) + .5) / k; hairs(g, np.repeat(c[None], k, 0), np.stack([np.sqrt(1 - y * y) * np.cos(a), y, np.sqrt(1 - y * y) * np.sin(a)], 1), .0165, .0012, (.50, .52, .30)); hairs(g, np.repeat((c + UP * .008)[None], 30, 0), r.g.normal(0, .35, (30, 3)) + UP, .014, .0018, (.55, .28, .50))
    sh.bake('bur', g, .075, .06, 128, 104, y0=-.012, much=0, pic=True); sh.cells['bur']['pic'] = len(sh.pics) - 1
    def one(i):
        p = Herb(); n = 7
        for k in range(n): a = k * 2.4 + r.n(.2); o = np.array([math.cos(a), 0, math.sin(a)]); L = r(.32, .46) * (1 - .05 * k); f = o * (.05 + .16 * (1 - k / n)) + UP * (.10 + .16 * k / n + r(0, .08)); p.stem([o * .02, f * .6 + UP * .03, f], .008, .005, 'stem'); p.leaf(f, o + UP * r(.25, .7), UP, L, f'burdock{k % 2}', curl=1.2, fold=.35, rows=4, cols=3, gravity=.5, tint=r(.9, 1.1))
        if i % 3 != 2:
            H = r(.95, 1.2); q = arc(r, (0, 0, 0), UP, H, 6, 0, .08); p.stem(q, .011, .004, 'stem')
            for k in range(6): c = q[2 + int(k * .67)]; o = np.array([math.cos(k * 2.4), 0, math.sin(k * 2.4)]); e = c + o * r(.10, .2) + UP * r(.10, .22); p.stem([c, e], .004, .0022, 'stem'); p.leaf(c, o + UP * .2, UP, .16 * (1.1 - k * .1), f'burdock{k % 2}', curl=.9, gravity=.3); p.leaf(e - UP * .01, UP, o, .075, 'bur', .95, 0, 0, 2, 2); p.leaf(e - UP * .01, UP, np.cross(o, UP), .075, 'bur', .95, 0, 0, 2, 2)
        return p
    return herbs(sh, r, [[(one(v), 0, 0, 0, 1.)] for v in range(3)], 1.25, 1.15, (384, 384))


def pinnate(sh, r, name, pics, L, pairs, side, end, W, stem=.0042, ang=60, px=256):
    """A leaf of broad lobed leaflets, laid flat and painted into one picture (hogweed)."""
    p = Herb(); top = L * (1 - end * .9); p.stem([[0, 0, 0], [0, top * .5, 0], [0, top, 0]], stem, stem * .6, 'stem'); a = math.radians(ang)
    for k in range(pairs):
        for z in (-1, 1): p.leaf([0, top * (.34 + .52 * k / max(1, pairs - 1)), .001 * k], [z * math.sin(a + r.n(.1)), math.cos(a), 0], [0, 0, 1], L * side * (1.08 - .16 * k) * r(.92, 1.08), r.pick(pics), 1., 0, 0, 4, 3)
    p.leaf([0, top * .96, .004], [0, 1, 0], [0, 0, 1], L * end, pics[0], 1., 0, 0, 4, 3); sh.bake(name, p.whole(sh), W, W, px, px, much=0, pic=True)


def umbels(sh, r, col, high, rad, leafw, dots=22, seeds=False, leafcol=(.27, .37, .14), n=3, big=False, pairs=5, leaves=5):
    sh.swatch('stem', (.42, .47, .23)); g = Geo(); umbel(g, r, .06, 19 if big else 14, col, dots=dots, size=.0062 if big else .0046, seeds=seeds); sh.bake('side', g, .14, .07, 256, 128, y0=-.002, much=.3, pic=True); sh.bake('above', g, .14, .14, 256, 256, el=math.pi / 2 - .001, y0=-.07, much=0, pic=True)
    if big: sh.drawn('currant', 192, 2, col=leafcol)
    for i in range(2): # the leaf from above: broad and lobed, or cut like a fern's
        if big: pinnate(sh, r, f'leaf{i}', ['currant0', 'currant1'], .37, 2, .50, .52, .40); continue
        g = Geo(); cut_leaf(g, r, .30, .23, leafcol, pairs, 3 if pairs > 6 else 4, .011 if pairs > 6 else .0165, 2, 52); sh.bake(f'leaf{i}', g, .32, .32, 256, 256, much=0, pic=True)
    def one(i):
        p = Herb(); H = high * r(.82, 1.); q = arc(r, (0, 0, 0), UP + r.flat() * .1, H * .86, 6, 0, .08); p.stem(q, .0065 if big else .0038, .0026, 'stem')
        def head(c, d, s): f = unit(np.cross(d, [.3, .1, .9])); p.leaf(c, d, f, .07 * s, 'side', 2., 0, 0, 2, 2); p.leaf(c, d, np.cross(d, f), .07 * s, 'side', 2., 0, 0, 2, 2); e = unit(f); p.leaf(c + d * .034 * s - e * .07 * s, e, d, .14 * s, 'above', 1., 0, 0, 2, 2)
        head(q[-1], unit(q[-1] - q[-2]), rad / .06)
        for k in range(4 if big else 6): c = q[2 + k % 4]; o = np.array([math.cos(k * 2.4), 0, math.sin(k * 2.4)]); e = c + o * r(.08, .16) + UP * (H * r(.80, .95) - c[1]) * r(.7, 1.); p.stem([c, (c + e) / 2 + o * .02, e], .0028, .0016, 'stem'); head(e, unit(UP + o * .3), rad / .06 * r(.55, .85))
        for k in range(leaves): t = .02 + .5 * k / leaves; c = q[int(t * 6)]; o = np.array([math.cos(k * 2.4 + 1), 0, math.sin(k * 2.4 + 1)]); e = c + o * leafw * .4 + UP * leafw * r(.3, .6); p.stem([c, e], .0024, .0014, 'stem'); p.leaf(e, o + UP * .35, UP, leafw * (1.1 - .5 * k / leaves), f'leaf{k % 2}', 1., .9, .1, 3, 2, gravity=.4)
        return p
    return herbs(sh, r, [scatter(r, one, 1 if big else 2, .05 if big else .14) for _ in range(n)], high, 1.22 if big else .7 if leaves < 6 else 1.0, (496, 512) if big else (256, 384) if leaves < 6 else (360, 384))


def spires(sh, r, high, pictures, n, stem, leafn, leafL, leafup, wide, headL, headw, per, spread, curl=.5, t0=.15, bare=.0, heads=1, headsize=(.8, 1.1), px=(256, 512), gravity=.15, W=.6, twist=0.):
    """Upright weeds: a stem, leaves in a spiral, a head at the top. pictures: names of the leaf cells."""
    def one(i):
        p = Herb(); H = high * r(.80, .98) - headL * .55; q = arc(r, (0, 0, 0), UP + r.flat() * .12, H, 6, 0, .07); p.stem(q, stem, stem * .45, 'stem')
        for k in range(leafn):
            t = t0 + (1 - bare - t0) * (k + r(0, .6)) / leafn; j = min(5, int(t * 6)); c = q[j] + (q[j + 1] - q[j]) * (t * 6 - j); a = k * 2.39996; o = np.array([math.cos(a), 0, math.sin(a)]); L = leafL * (1 - .55 * abs(t - .4) / .6) * r(.8, 1.15); p.leaf(c, o + UP * leafup * r(.7, 1.3), UP - o * .2 + r.v(twist), L, r.pick(pictures), wide, curl, .1, 3 if L > .09 else 2, 2, gravity=gravity, tint=r(.9, 1.1))
        for k in range(heads):
            a = k * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]); c = q[-1] if k == 0 else q[4 + k % 2]; e = c if k == 0 else c + (o * .5 + UP) * r(.06, .16)
            if k: p.stem([c, e], stem * .5, stem * .35, 'stem')
            d = unit(UP + o * (.0 if k == 0 else .3)); f = unit(np.cross(d, [.3, .1, .9])); s = r(*headsize) * (1 if k == 0 else .85)
            for z in range(2): p.leaf(e - d * .01, d, f if z else np.cross(d, f), headL * s, f'head{k % 2}' if f'head{k % 2}' in sh.cells else 'head0', headw / headL, 0, 0, 2, 2)
        return p
    return herbs(sh, r, [scatter(r, one, per, spread) for _ in range(n)], high, W, px)


def heads(sh, fn, L, w, px, n=2, **k):
    for i in range(n): g = Geo(); fn(g); sh.bake(f'head{i}', g, w, L, px[0], px[1], much=.3, pic=True, **k)


KINDS = {}
def kind(name, size=2048, **meta):
    def deco(f): KINDS[name] = (f, size, meta); return f
    return deco


@kind('rye', high=1.55, lodge=1., natural=(1.35, 1.65), per_m2=(9, 1.7, .34), stiff=.2, hides=1.2, field=1)
def _(sh, r): f = lambda g, r, x: rye(g, r, x, 1.45 * r(.84, 1.04)); return stand(sh, r, [f, f, lambda g, r, x: f(g, r, x)], 1.55, (12, 3, .26, 160, 1024), (52, 1.1, .5, 512, 512), (120, 2.5, .8, 1024, 512), 17, .20, 4)


@kind('barley', high=.86, natural=(.7, .95), per_m2=(10, 2.2, .45), stiff=.4, hides=1.4, field=2)
def _(sh, r): f = lambda g, r, x: barley(g, r, x, .80 * r(.84, 1.04)); return stand(sh, r, [f, f, lambda g, r, x: f(g, r, x)], .86, (12, 4, .20, 160, 688), (70, 1.0, .45, 512, 440), (150, 2.4, .7, 1024, 368), 17, .19, 3)


@kind('oats', high=1.0, natural=(.8, 1.1), per_m2=(10, 2.2, .45), stiff=.4, hides=1.4, field=2)
def _(sh, r): f = lambda g, r, x: oats(g, r, x, .95 * r(.84, 1.03)); return stand(sh, r, [f, f, lambda g, r, x: f(g, r, x)], 1.0, (12, 2, .22, 168, 760), (44, 1.0, .45, 512, 512), (100, 2.4, .7, 1024, 432), 17, .19, 3)


@kind('flax', high=.72, natural=(.55, .8), per_m2=(10, 2.4, .45), stiff=.4, hides=1.3, field=5)
def _(sh, r): f = lambda g, r, x: flax(g, r, x, .66 * r(.86, 1.05)); return stand(sh, r, [f, f, lambda g, r, x: f(g, r, x)], .72, (12, 6, .18, 160, 640), (110, .95, .45, 512, 392), (230, 2.3, .7, 1024, 320), 18, .19, 3)


@kind('clover', high=.52, natural=(.35, .6), per_m2=(10, 2.6, .5), stiff=.6, hides=2., field=7)
def _(sh, r):
    c, n = LV.drawn('clover', 1)[0]; pic = Pic(c, n); g = Geo() # the leaf of three with its pale mark
    for i in range(3): a = i * 2.0944; d = np.array([math.sin(a), math.cos(a), .15]); blade(g, [0, 0, 0], d, [0, 0, 1], .5, .5 * 1.05, (0, 0, 1, 1), 0, (1, 1, 1), 5, 5, .15, .2); s = np.array([math.cos(a), -math.sin(a), 0]); ribbon(g, [d * .20 - s * .13 + [0, 0, .06], d * .33 + [0, 0, .07], d * .20 + s * .13 + [0, 0, .06]], [.02, .035, .02], (.42, .52, .30), face=[0, 0, 1])
    s3 = shot(g, [pic], (-.52, -.45, .52, .59), (256, 256)); q = lambda x: (x.clip(0, 1) * 255 + .5).astype(np.uint8); sh.pics.append(Pic(q(np.dstack([bleed(s3['c'], s3['a']), s3['a']])), q(s3['n'] * .5 + .5)))
    def f(tim, head):
        def one(g, r, x):
            z = r(0, 1)
            if z < tim: panicle(g, r, x, r(.38, .52), 3)
            elif z < tim + .12: blades(g, r, x, 3, .36)
            else: clover(g, r, x, r(.24, .42), 0, r(0, 1) < head)
        return one
    return stand(sh, r, [f(.12, .5), f(.3, .4), f(.05, .75)], .54, (12, 5, .22, 168, 408), (70, .95, .5, 512, 304), (150, 2.3, .8, 1024, 240), 18, .19, 3)


@kind('meadow', high=.88, natural=(.55, .95), per_m2=(10, 2.2, .45), stiff=.1, hides=1.2, field=8)
def _(sh, r):
    def f(w): # the shares: airy, cocksfoot, fescue, timothy, sorrel, daisy, bell, vetch, buttercup, yarrow, leaves
        w = np.cumsum(np.array(w, float) / sum(w))
        def one(g, r, x):
            k = int(np.searchsorted(w, r(0, 1))); h = r(.62, .84)
            if k < 4: panicle(g, r, x, h * [1, 1.02, .98, .95][k], k); blades(g, r, x, 2, .34, .0042)
            else: [lambda: sorrel(g, r, x, h * .95), lambda: daisy(g, r, x, h * .75), lambda: bell(g, r, x, h * .72), lambda: vetch(g, r, x, h * .75), lambda: buttercup(g, r, x, h * .72), lambda: yarrow(g, r, x, h * .7), lambda: blades(g, r, x, 6, .46, .006)][k - 4]()
        return one
    return stand(sh, r, [f([9, 3, 6, 3, .7, .5, .4, .6, .4, .3, 5]), f([7, 2, 4, 2, 3, 3, .5, .5, 1, 1, 5]), f([7, 3, 5, 2, 1, .8, 2.2, 2.5, .8, .3, 5])], .88, (15, 5, .24, 136, 640), (58, 1.0, .5, 512, 448), (130, 2.4, .8, 1024, 376), 18, .20, 3)


@kind('sedge', high=.95, natural=(.7, 1.1), per_m2=(9, 2., .4), stiff=.2, hides=1.6, field=12)
def _(sh, r):
    def f(hd):
        def one(g, r, x):
            blades(g, r, x, 7, .80, .0065, ((.26, .34, .14), (.38, .46, .20)), droop=1.1, spread=.015)
            if r(0, 1) < hd:
                q, d = culm(g, r, x, r(.65, .85), .0014, (.38, .46, .20), .1, .6, leaves=0)
                for i in range(3): bead(g, q[-1 - i * 2], unit(d + r.v(.5)), .032, .0062, (.36, .25, .16), 6)
        return one
    return stand(sh, r, [f(.3), f(.6), f(.1)], .95, (12, 2, .32, 168, 504), (26, 1.05, .5, 512, 448), (60, 2.4, .8, 1024, 400), 13, .22, 3)


@kind('reed', high=2.3, natural=(1.6, 2.7), per_m2=(6, 1.4, .3), stiff=.1, hides=1.3)
def _(sh, r):
    def f(g, r, x):
        q, d = culm(g, r, x, 2.05 * r(.8, 1.05), .0042, ((.52, .50, .28), (.42, .48, .22)), .04, .3, n=14, leaves=9, leafcol=(np.array([.36, .44, .21]),) * 2, lw=.024, ll=.42, ldroop=.9, l0=.2, l1=.95); ax = arc(r, q[-1], d, .22, 8, .5, .05); c = np.array([.42, .30, .26])
        for i in range(8):
            for j in range(5): b = arc(r, ax[i], d + r.flat() * .5, .10 * (1.1 - i / 9), 4, .8, .1); k = r.g.integers(0, 5, 14); hairs(g, b[k] + r.g.normal(0, .004, (14, 3)), r.g.normal(0, .3, (14, 3)) + d - UP * .3, .013, .0032, c * r(.8, 1.2))
    return stand(sh, r, [f, f, lambda g, r, x: f(g, r, x)], 2.3, (6, 2, .56, 256, 1024), (16, 1.3, .5, 512, 512), (34, 2.6, .8, 1024, 512), 9, .24, 4)


@kind('potato', high=.56, natural=(.45, .65), per_m2=(6, 2.6, .5), stiff=.9, hides=2.5, field=6, row=.66)
def _(sh, r):
    pics = [sh.pics.append(Pic(*x)) or len(sh.pics) - 1 for x in LV.drawn('potato', 3)]; sh.swatch('stem', (.34, .41, .19))
    for i in range(3): g = Geo(); feather(g, r, pics, 4, .19, .080, .95); sh.bake(f'leaf{i}', g, .255, .28, 416, 456, much=.25, pic=True)
    g = Geo()
    for i in range(7):
        a = i * 2.4; c = np.array([math.cos(a), 0, math.sin(a)]) * .028 * math.sqrt(i / 7) * 1.4 + UP * (.045 + r(-.01, .01)); tube(g, [[0, -.01, 0], c], [.0012, .0010], 4, (.38, .44, .22))
        for k in range(5): b = k * 1.2566 + i; o = np.array([math.cos(b), .25, math.sin(b)]); ribbon(g, [c, c + o * .009, c + o * .018], [.006, .0155, .003], np.array([.90, .87, .90]) * r(.92, 1.), face=UP, fold=.1)
        bead(g, c, UP, .010, .005, (.88, .66, .12))
    sh.bake('head0', g, .10, .09, 192, 176, y0=-.01, much=.1, pic=True)
    def one(i):
        p = Herb(); n = 6
        for k in range(n):
            a = k * 6.283 / n + r.n(.25); o = np.array([math.cos(a), 0, math.sin(a)]); q = arc(r, o * .03, UP * 1.6 + o * r(.4, .9), r(.36, .46), 5, .15, .1); p.stem(q, .0050, .0030, 'stem')
            for j in range(4): c = q[2 + j if j < 3 else 5]; b = a + (j * 2.4) + r.n(.3); e = np.array([math.cos(b), 0, math.sin(b)]); e = unit(e + o * .5); p.leaf(c, e + UP * (.45 if j < 3 else .9), UP, .22 * r(.85, 1.1) * (1 if j < 3 else .8), f'leaf{(j + k) % 3}', .92, .9, .2, 3, 3 if j == 0 else 2, gravity=.5, tint=r(.88, 1.12))
            if k < (3, 1, 2)[i]: e = q[-1] + UP * .07 + o * .02; p.stem([q[-1], e], .002, .0016, 'stem'); p.leaf(e, UP, o, .085, 'head0', 1.1, 0, 0, 2, 2); p.leaf(e, UP, np.cross(o, UP), .085, 'head0', 1.1, 0, 0, 2, 2)
        return p
    return herbs(sh, r, [[(one(v), 0, 0, 0, 1.)] for v in range(3)], .56, .74, (512, 400))


@kind('nettle', 1024, high=1.12, natural=(.7, 1.4), stiff=.3, hides=1.6)
def _(sh, r): return nettle(sh, r)


@kind('burdock', 1536, high=1.25, natural=(.9, 1.6), stiff=.7, hides=1.6)
def _(sh, r): return burdock(sh, r)


@kind('parsley', 1536, high=1.0, natural=(.7, 1.2), stiff=.2, hides=.7)
def _(sh, r): return umbels(sh, r, (.88, .88, .80), 1.0, .045, .27, leafcol=(.29, .39, .16), pairs=6, leaves=8)


@kind('hogweed', 1536, high=1.4, natural=(1.0, 1.7), stiff=.4, hides=.7)
def _(sh, r): return umbels(sh, r, (.80, .82, .62), 1.4, .085, .41, big=True, leafcol=(.24, .34, .13), leaves=7)


@kind('dill', 1536, high=.95, natural=(.7, 1.1), stiff=.2, hides=.4, garden=True)
def _(sh, r): return umbels(sh, r, (.78, .72, .22), .95, .055, .16, leafcol=(.36, .46, .26), pairs=7)


@kind('wormwood', 1536, high=1.15, natural=(.7, 1.4), stiff=.4, hides=1.2)
def _(sh, r):
    sh.swatch('stem', (.44, .36, .30))
    for i in range(2): g = Geo(); cut_leaf(g, r, .10, .060, ((.33, .40, .24), (.42, .47, .34))[i], 4, 2, .0105, 2, 45); sh.bake(f'leaf{i}', g, .11, .11, 192, 192, much=0, pic=True)
    for i in range(3): # it is a bush: every leaf of the stem has a leafy shoot in its corner
        p = Herb(); p.stem([[0, 0, 0], [.004, .09, 0], [0, .17, 0]], .0022, .0010, 'stem')
        for k in range(11): z = 1 - 2 * (k % 2); p.leaf([0, .012 + .155 * k / 11, .002 * k], [z * r(.6, 1.1), r(.5, 1.), r(-.2, .5)], [r.n(.35), r.n(.3), 1], .095 * (1.08 - .045 * k), f'leaf{int(r(0, 2))}', 1., .3, .1, 4, 3)
        p.leaf([0, .165, .02], [0, 1, .1], [0, 0, 1], .06, 'leaf1', 1., 0, 0, 4, 3); sh.bake(f'sprig{i}', p.whole(sh), .23, .23, 288, 288, much=.35, pic=True)
    def hd(g):
        ax = arc(r, (0, 0, 0), UP, .29, 10, .1, .05); tube(g, ax, np.linspace(.0016, .0008, 11), 4, (.45, .40, .30))
        for i in range(1, 11):
            for z in range(3): o = r.flat(); b = arc(r, ax[i], UP * 1.2 + o, .10 * (1.1 - i / 11) + .012, 5, .3, .1); hairs(g, b[:-1], b[1:] - b[:-1], .02, .0009, (.45, .43, .30)); k = r.g.integers(1, 6, 13); P = b[k] + r.g.normal(0, .003, (13, 3)); [bead(g, q, UP + r.v(.5), .0052, .0038, np.array([.55, .53, .38]) * r(.85, 1.1), 4) for q in P]
    heads(sh, hd, .32, .16, (192, 384)); return spires(sh, r, 1.15, ['sprig0', 'sprig1', 'sprig2'], 3, .0046, 17, .235, 1.15, 1., .34, .19, 3, .13, heads=4, t0=.05, bare=.06, px=(384, 576), curl=.25, twist=.8, W=.75)


@kind('thistle', 1536, high=1.0, natural=(.7, 1.3), stiff=.4, hides=1.)
def _(sh, r):
    sh.swatch('stem', (.38, .43, .24))
    def lf(g, L): # wavy, spined
        for s in (-1, 1):
            for i in range(6): t = .08 + .80 * i / 6; q = math.sin(math.pi * min(1, t * .85 + .22)); ribbon(g, [[0, L * t, 0], [s * .013 * q, L * (t + .05), .005], [s * .027 * q, L * (t + .10), .0]], [.028, .018, .0008], np.array([.28, .38, .18]) * r(.9, 1.1), face=[0, 0, 1], fold=.3); hairs(g, np.array([[s * .026 * q, L * (t + .098), 0]]), np.array([[s, .5, 0]]), .005, .0008, (.70, .68, .50))
        ribbon(g, [[0, 0, 0], [0, L * .5, .004], [0, L, 0]], [.008, .024, .001], (.31, .40, .20), face=[0, 0, 1])
    for i in range(2): g = Geo(); lf(g, .13); sh.bake(f'leaf{i}', g, .14, .14, 224, 224, much=0, pic=True)
    def hd(g):
        for i in range(5): o = r.flat() * .5; q = arc(r, (0, 0, 0), UP + o, r(.05, .10), 4, .1, .1); tube(g, q, [.0014] * 5, 4, (.38, .43, .24)); c = q[-1]; bead(g, c - UP * .002, UP, .016, .012, (.36, .36, .26), 8); hairs(g, np.repeat((c + UP * .011)[None], 46, 0), r.g.normal(0, .42, (46, 3)) + UP, .0125, .0014, np.array([.66, .44, .66]) * r(.9, 1.1))
    heads(sh, hd, .14, .13, (192, 208)); return spires(sh, r, 1.0, ['leaf0', 'leaf1'], 3, .0036, 20, .20, .60, 1., .17, .16, 3, .16, heads=4, t0=.06, bare=.10, px=(288, 448), curl=.7, gravity=.3, twist=.55)


@kind('fireweed', 1536, high=1.3, natural=(.9, 1.6), stiff=.2, hides=.9)
def _(sh, r):
    sh.swatch('stem', (.48, .30, .24)); sh.drawn('lance', 192, 3)
    def hd(g):
        ax = arc(r, (0, 0, 0), UP, .36, 14, .02, .04); tube(g, ax, np.linspace(.0024, .0008, 15), 5, (.52, .24, .32))
        for i in range(36):
            t = i / 36; a = i * 2.4; o = np.array([math.cos(a), .15, math.sin(a)]); p = ax[int(t * 14)] + (ax[int(t * 14) + 1] - ax[int(t * 14)]) * (t * 14 % 1)
            if t < .62: # open flowers of four
                c = p + o * .026; hairs(g, p[None], o[None], .026, .0014, (.55, .22, .36)); s = np.cross(unit(o), UP)
                for k in range(4): b = k * 1.57 + .78; e = unit(s * math.cos(b) + UP * math.sin(b) + o * .25); ribbon(g, [c, c + e * .007, c + e * .0145], [.002, .0085, .003], np.array([.70, .34, .57]) * r(.9, 1.12), face=o, fold=.05)
            else: bead(g, p + o * .003, o - UP * .5, .018 * (1.3 - t), .0045, (.62, .26, .42), 4)
    heads(sh, hd, .38, .10, (128, 480)); return spires(sh, r, 1.3, ['lance0', 'lance1', 'lance2'], 3, .0036, 28, .175, .55, 1.15, .40, .105, 3, .14, curl=.6, gravity=.22, twist=.6, t0=.10, bare=.02, px=(256, 512), W=.55)


@kind('plantain', 1536, high=.30, natural=(.15, .4), stiff=.6, hides=.5)
def _(sh, r):
    sh.swatch('stem', (.42, .47, .24)); sh.drawn('plantain', 256, 2)
    heads(sh, lambda g: (tube(g, [[0, 0, 0], [0, .03, 0]], [.0012, .0012], 4, (.42, .46, .24)), tube(g, [[0, .03, 0], [0, .035, 0], [0, .09, 0], [0, .13, 0]], [.0014, .0032, .0032, .0010], 8, (.42, .40, .22)), hairs(g, np.stack([0 * (a := np.arange(160)), .032 + .095 * a / 160, 0 * a], 1), np.stack([np.cos(a * 2.4), .2 + 0 * a, np.sin(a * 2.4)], 1), .0052, .0022, (.46, .43, .25))), .14, .03, (48, 224))
    def one(i):
        p = Herb()
        for k in range(8): a = k * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]); p.leaf(o * .01 + UP * .005, o + UP * r(.25, .9), UP, r(.13, .19), f'plantain{k % 2}', 1., .8, .25, 3, 2, gravity=.3, tint=r(.9, 1.1))
        for k in range(4): o = r.flat(); q = arc(r, (0, 0, 0), UP * 2 + o, r(.10, .18), 3, 0, .1); p.stem(q, .0012, .0010, 'stem'); [p.leaf(q[-1], UP, f, .12, 'head0', .22, 0, 0, 2, 2) for f in (o, np.cross(o, UP))]
        return p
    return herbs(sh, r, [scatter(r, one, 2, .14) for _ in range(3)], .32, .55, (320, 192))


@kind('cabbage', 1536, high=.36, natural=(.28, .42), stiff=1., hides=3., garden=True)
def _(sh, r):
    sh.drawn('cabbage', 384, 3); sh.swatch('stem', (.50, .54, .40))
    def one(i): # late July: the head is closing, the wide outer leaves lie open round it
        p = Herb(); R0 = r(.090, .106); c = np.array([0, .085 + R0, 0]); p.stem([[0, 0, 0], [0, .06, 0], [0, .12, 0]], .021, .017, 'stem')
        for k in range(9): a = k * 2.4 + r.n(.12); o = np.array([math.cos(a), 0, math.sin(a)]); q = k / 9; p.leaf(o * .015 + UP * (.035 + .05 * q), o + UP * (.32 + 1.5 * q), UP, r(.28, .34) * (1.06 - .20 * q), f'cabbage{k % 3}', 1.05, .75, .22, 4, 3, gravity=.32 - .28 * q, tint=r(.86, 1.02) * (1 + .10 * q))
        for k in range(5): p.cup(c, R0 * (1.10 - .035 * k), R0 * (.98 - .03 * k), k * 2.4 + .6, 1.35 - .05 * k, f'cabbage{k % 3}', 1.08 + .05 * k)
        return p
    return herbs(sh, r, [[(one(v), 0, 0, 0, 1.)] for v in range(3)], .38, .72, (384, 208))


@kind('beet', 1536, high=.42, natural=(.32, .5), stiff=.8, hides=1.6, garden=True)
def _(sh, r):
    sh.drawn('beet', 384, 3); sh.swatch('stem', (.48, .13, .20))
    def one(i):
        p = Herb()
        for k in range(10): a = k * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]); e = o * r(.05, .10) + UP * r(.10, .17); p.stem([o * .01, e], .0045, .0034, 'stem'); p.leaf(e, o + UP * r(.8, 2.), UP - o * .1, r(.19, .27), f'beet{k % 3}', .95, .9, .3, 4, 2, gravity=.5, tint=r(.9, 1.1))
        return p
    return herbs(sh, r, [scatter(r, one, 2, .12) for v in range(3)], .44, .70, (384, 240))


@kind('sunflower', 2048, high=1.75, natural=(1.3, 2.1), stiff=.4, hides=.7, garden=True)
def _(sh, r):
    sh.swatch('stem', (.42, .48, .24)); sh.drawn('sunflower', 384, 2); g = Geo()
    for ring in range(2):
        for i in range(22): a = i / 22 * 6.283 + ring * .14; o = np.array([math.cos(a), math.sin(a), .1]); ribbon(g, [o * .045, o * .078, o * (.118 - ring * .01)], [.012, .026, .003], np.array([.92, .68, .08]) * r(.9, 1.05), face=[0, 0, 1], fold=.1)
    for i in range(520): k = math.sqrt(i / 520) * .056; a = i * 2.39996; bead(g, [math.cos(a) * k, math.sin(a) * k, .012 - k * .1], [0, 0, 1], .010, .0062, (.30, .19, .08) if k > .03 else (.42, .36, .12), 4)
    sh.bake('face', g, .25, .25, 256, 256, y0=-.125, much=.2, pic=True, front=(0, 0, 1))
    def one(i):
        p = Herb(); H = r(1.4, 1.62); q = arc(r, (0, 0, 0), UP, H, 6, 0, .05); f = r.flat(); q[-1] += f * .05; p.stem(q, .011, .0065, 'stem')
        for k in range(12): t = .15 + .78 * k / 12; c = q[int(t * 6)] + (q[int(t * 6) + 1] - q[int(t * 6)]) * (t * 6 % 1); a = k * 2.4; o = np.array([math.cos(a), 0, math.sin(a)]); e = c + o * .09 + UP * .05; p.stem([c, e], .004, .003, 'stem'); p.leaf(e, o + UP * .15, UP, .27 * (1.1 - .45 * abs(t - .5) * 2), f'sunflower{k % 2}', .85, .9, .2, 4, 2, gravity=.6, tint=r(.9, 1.1))
        d = unit(f + UP * .25); u = unit(UP - d * d[1]); p.leaf(q[-1] + d * .02 - u * .125, u, d, .25, 'face', 1., 0, 0, 2, 2); return p
    return herbs(sh, r, [[(one(v), 0, 0, 0, 1.)] for v in range(3)], 1.78, .80, (320, 704))


@kind('hemp', 1536, high=1.9, natural=(1.5, 2.3), stiff=.3, hides=1.6, garden=True)
def _(sh, r):
    sh.swatch('stem', (.40, .46, .22)); pics = [len(sh.pics) for _ in range(1)]; sh.pics.append(Pic(*LV.drawn('lance', 1, col=(.24, .36, .13), teeth=(12, .02, 0))[0]))
    for i in range(2):
        g = Geo(); tube(g, [[0, 0, 0], [0, .05, 0]], [.0012, .0010], 4, (.42, .47, .24))
        for k in range(-3, 4): a = k * .52; L = .135 * (1 - .13 * abs(k)); d = np.array([math.sin(a), math.cos(a), .05]); blade(g, [0, .05, .001 * k], d, [0, 0, 1], L, L * .95, (0, 0, 1, 1), 0, np.ones(3) * r(.9, 1.1), 6, 5, .2, .3)
        sh.bake(f'leaf{i}', g, .22, .20, 256, 232, much=.1, pic=True)
    for i in range(3): # the side shoots
        p = Herb(); p.stem([[0, 0, 0], [.004, .12, 0], [0, .22, 0]], .0026, .0012, 'stem')
        for k in range(8): z = 1 - 2 * (k % 2); p.leaf([0, .03 + .18 * (k // 2) / 4, .002 * k], [z * r(.7, 1.1), r(.35, .8), r(-.2, .4)], [r.n(.3), r.n(.25), 1], .165 * (1.05 - .055 * k), f'leaf{int(r(0, 2))}', 1., .3, .1, 5, 4)
        p.leaf([0, .20, .02], [0, 1, .1], [0, 0, 1], .10, 'leaf1', 1., 0, 0, 4, 3); sh.bake(f'sprig{i}', p.whole(sh), .32, .32, 288, 288, much=.3, pic=True)
    def hd(g):
        q = arc(r, (0, 0, 0), UP, .24, 6, 0, .05); tube(g, q, np.linspace(.002, .001, 7), 4, (.42, .48, .24))
        for i in range(60): p = q[int(i / 10.01)] + r.v(.006); d = unit(r.flat() + UP * .9); blade(g, p, d, UP, .075 * (1.15 - i / 80), .06 * (1.15 - i / 80), (0, 0, 1, 1), 0, np.ones(3) * r(.95, 1.2), 4, 3, .1, .4)
    heads(sh, hd, .30, .16, (160, 304)); return spires(sh, r, 1.9, ['sprig0', 'sprig1', 'leaf0', 'sprig2'], 3, .0056, 26, .30, .75, 1., .32, .20, 3, .16, curl=.5, t0=.12, bare=.02, px=(256, 576), W=.85, gravity=.25, twist=.5)


def main():
    out, parts = sys.argv[1:3]; os.makedirs(parts, exist_ok=True)
    for k in sys.argv[3:]:
        f, size, meta = KINDS[k]; r = R(sum(ord(c) * 31 ** i for i, c in enumerate(k)) % 2 ** 31); sh = Shelf(size); L = f(sh, r); high = meta['high']; arrays = {}
        for v, l in enumerate(L):
            for i, m in enumerate(l):
                for a, x in m.mesh(high).items(): arrays[f'{k}_{v}_leaf_{i}/{a}'] = x
        lin = lambda c: np.where(c <= .04045, c / 12.92, ((c + .055) / 1.055) ** 2.4); u0, v0, u1, v1 = [q * size for q in sh.cells['m0_0']['uv']]; c = sh.c[int(size - v1):int(size - v0), int(u0):int(u1)]; a = sh.a[int(size - v1):int(size - v0), int(u0):int(u1)]; w = a * np.linspace(1, .25, len(a))[:, None]; mean = (lin(c) * w[..., None]).sum((0, 1)) / w.sum(); tris = [[m.tris for m in l] for l in L]; h = sh.trim(); sh.save(f'{out}/{k}')
        for a in arrays:
            if a.endswith('/uv'): arrays[a][:, 1] *= size / h
        far = [26, 86, 215] if 'per_m2' in meta else [22, 70, 180]; spread = max(np.abs(L[0][0].mesh(high)['pos'][:, [0, 2]]).max(), .1)
        kit = {'class': 'crop' if 'per_m2' in meta else 'weed', 'leaf': k, 'high': high, 'many': len(L), 'stem': 0, 'egg': [round(float(spread / high), 3), .5, .5], 'wide': round(float(spread), 2), 'tint': [1, 1, 1], 'far': far, 'topples': False, 'mean': [round(float(x), 4) for x in mean], 'tris': tris[0], **{a: list(b) if isinstance(b, tuple) else b for a, b in meta.items() if a != 'high'}}
        np.savez(f'{parts}/{k}.npz', **arrays); json.dump(dict(kind=k, kit=kit), open(f'{parts}/{k}.json', 'w'), indent=1, default=float); print(k, size, 'triangles', tris, 'sheet', size, 'x', h, 'mean', kit['mean'], flush=True)


if __name__ == '__main__': main()
