"""Wood seen from afar (600-4000 m): 64 x 64 m of canopy and 64 m of wood edge, out of the trees' own far pictures.

  python stands.py <out folder> <parts folder>        (after trees.py; reads <out>/<kind>_card_c/_n.png and the cards' sizes)
Every tree is one upright card that stand.gdshader turns to the eye; beneath them lies a dark body, so that no light shows through the wood.
Vertex data: uv; uv2 = (metres from the card's own middle, phase); colour r = light, g = phase, b = shade of green."""
import json, math, os, sys
import numpy as np
from PIL import Image

S = 64.
GAP = 10      # bare air between the pictures: far off, their small sizes would show the foot of one tree over the top of another
# kind: share, height, how narrow a tree in the wood grows against one alone
MIX = {'sprucewood': dict(trees=[('spruce', .56, (17, 26), .85), ('pine', .28, (19, 26), .72), ('birch', .12, (16, 23), .75), ('aspen', .04, (17, 23), .85)], edge=[('sprucelet', .3, (3, 8), 1.), ('birch', .35, (8, 15), .9), ('sallow', .35, (2.5, 5), 1.)]),
       'birchwood': dict(trees=[('birch', .66, (15, 23), .78), ('aspen', .20, (16, 24), .9), ('alder', .10, (12, 18), .9), ('spruce', .04, (10, 20), .9)], edge=[('sallow', .4, (2.5, 5.5), 1.1), ('alder', .3, (6, 12), 1.), ('birch', .3, (7, 13), .9)]),
       'mixedwood': dict(trees=[('birch', .36, (16, 24), .78), ('spruce', .32, (15, 26), .85), ('pine', .12, (19, 26), .75), ('aspen', .12, (17, 24), .9), ('alder', .08, (12, 17), .9)], edge=[('sallow', .35, (2.5, 5.5), 1.1), ('alder', .25, (6, 12), 1.), ('birch', .25, (7, 13), .9), ('sprucelet', .15, (3, 8), 1.)])}
LOOKS = {'spruce': [(v, a) for v in range(3) for a in (0, 3, 5)], 'pine': [(v, a) for v in range(3) for a in (1, 4, 6)], 'birch': [(v, a) for v in range(4) for a in (0, 3)], 'aspen': [(v, a) for v in range(2) for a in (0, 2, 5)], 'alder': [(v, a) for v in range(2) for a in (1, 4)], 'sprucelet': [(0, 0), (1, 3)], 'sallow': [(0, 0), (1, 2), (0, 5)]}


class Sheet:
    def __init__(s, w, h): s.W, s.H = w, h; s.c = np.zeros((h, w, 4)); s.n = np.zeros((h, w, 4)) + [.5, .5, .5, 1]; s.x = s.y = s.row = 0
    def put(s, c, n):
        h, w = c.shape[:2]
        if s.x + w > s.W: s.x = 0; s.y += s.row; s.row = 0
        assert s.y + h <= s.H, 'the sheet is full'
        x, y = s.x, s.y; s.c[y:y + h, x:x + w] = c; s.n[y:y + h, x:x + w] = n; s.x += w + GAP; s.row = max(s.row, h + GAP); return (x / s.W, y / s.H, (x + w) / s.W, (y + h) / s.H)


def shrink(a, w, h, alpha=None):
    """Smaller, the colour weighed by its cover."""
    im = lambda x: np.asarray(Image.fromarray(x.astype('f4')).resize((w, h), Image.BOX if a.shape[1] % w == 0 else Image.LANCZOS), 'f8')
    if alpha is None: k = im(a[..., 3]); return np.dstack([im(a[..., i] * (a[..., 3] + .004)) / (k + .004) for i in range(3)] + [k])
    k = im(alpha); return np.dstack([im(a[..., i] * (alpha + .004)) / (k + .004) for i in range(4)])


def poisson(g, n, w, d, near, wrap=True):
    P = []
    for _ in range(n * 60):
        p = g.random(2) * [w, d]
        if all(math.hypot(min(abs(p[0] - q[0]), w - abs(p[0] - q[0])) if wrap else p[0] - q[0], min(abs(p[1] - q[1]), d - abs(p[1] - q[1])) if wrap else p[1] - q[1]) > near for q in P): P.append(p)
        if len(P) == n: break
    return np.array(P)


class Out:
    def __init__(s): s.P, s.N, s.U, s.V, s.C, s.T, s.n = [], [], [], [], [], [], 0
    def card(s, x, z, y, w, h, uv, ph, green, foot, flip=False, l=1.):
        u0, v0, u1, v1 = uv; u0, u1 = (u1, u0) if flip else (u0, u1); X = np.array([-.5, .5, .5, -.5]) * w; Y = np.array([0, 0, 1, 1.]) * h
        s.raw(np.stack([x + X, y + Y, np.full(4, z)], 1), np.tile([0, 0, -1.], (4, 1)), [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], np.stack([X, np.full(4, ph)], 1), np.stack([np.array([foot, foot, 1, 1]) * l, np.full(4, ph), np.full(4, green)], 1), [[0, 2, 1], [0, 3, 2]])
    def raw(s, P, N, U, V, C, T): s.P.append(P); s.N.append(N); s.U.append(U); s.V.append(V); s.C.append(C); s.T.append(np.asarray(T) + s.n); s.n += len(P)
    def mesh(s): f = lambda a: np.concatenate(a).astype('f4'); return dict(pos=f(s.P), nor=f(s.N), uv=f(s.U), uv2=f(s.V), col=f(s.C), ix=np.concatenate(s.T).astype('u4'))
    @property
    def tris(s): return sum(len(t) for t in s.T)


def body(o, uv, w, d, x0, z0, top, n, g, inset, wave=.10):
    """The dark inside: a lid under the crowns and walls behind the first stems."""
    nx = max(2, round(n * w / S)); nz = max(1, round(n * d / S)); u0, v0, u1, v1 = uv; e = .004; f = lambda a: 1 - abs(a % 2 - 1); X = np.linspace(x0 + inset[0], x0 + w - inset[0], nx + 1); Z = np.linspace(z0 + inset[1], z0 + d - inset[2], nz + 1); Y = top * (1 + wave * g.normal(size=(nz + 1, nx + 1)))
    P = np.stack([np.tile(X, (nz + 1, 1)), Y, np.tile(Z[:, None], (1, nx + 1))], -1); i, j = np.meshgrid(np.arange(nz), np.arange(nx), indexing='ij'); v = (i * (nx + 1) + j).ravel(); k = nx + 1; m = P.shape[0] * P.shape[1]
    o.raw(P.reshape(-1, 3), np.tile([0, 1., 0], (m, 1)), np.tile([u0 + (u1 - u0) * .5, v0 + e], (m, 1)), np.zeros((m, 2)), np.tile([.30, .5, .5], (m, 1)), np.concatenate([np.stack([v, v + 1, v + k], 1), np.stack([v + 1, v + k + 1, v + k], 1)]))
    for line, nrm in ((P[0], (0, 0, -1)), (P[-1], (0, 0, 1)), (P[:, 0], (-1, 0, 0)), (P[:, -1], (1, 0, 0))):
        m = len(line); low = line * [1, 0, 1]; Q = np.concatenate([low, line]); u = [u0 + e + (u1 - u0 - 2 * e) * f(a) for a in range(m)]; T = [];
        for a in range(m - 1): T += [[a, a + 1, a + m], [a + 1, a + m + 1, a + m]]
        T = np.array(T); gn = np.cross(Q[T[0, 1]] - Q[T[0, 0]], Q[T[0, 2]] - Q[T[0, 0]]); T = T if gn @ nrm > 0 else T[:, [0, 2, 1]]
        o.raw(Q, np.tile(np.array(nrm, float), (2 * m, 1)), np.concatenate([np.stack([u, np.full(m, v1 - e)], 1), np.stack([u, np.full(m, v0 + e)], 1)]), np.zeros((2 * m, 2)), np.tile([.42, .5, .5], (2 * m, 1)), T)


def main():
    out, parts = sys.argv[1:3]; g = np.random.default_rng(5); sh = Sheet(2048, 2048); cells = {}; raw = {}
    for k, L in LOOKS.items():
        c = np.asarray(Image.open(f'{out}/{k}_card_c.png').convert('RGBA'), 'f8') / 255; n = np.asarray(Image.open(f'{out}/{k}_card_n.png').convert('RGBA'), 'f8') / 255; z = np.load(f'{parts}/{k}.npz'); many = json.load(open(f'{parts}/{k}.json'))['plants']; ch = c.shape[0] // len(many); cw = c.shape[1] // 8; cells[k] = []
        for v, a in L:
            size = z[f'{k}_{v}_card_3/uv2'][0]; A = c[v * ch:(v + 1) * ch, a * cw:(a + 1) * cw]; B = n[v * ch:(v + 1) * ch, a * cw:(a + 1) * cw]; w, h = (cw // 2, ch // 2) if ch >= 512 else (cw, ch) if ch <= 256 else (cw // 2, ch // 2); a_, b_ = shrink(A, w, h), shrink(B, w, h, A[..., 3]); raw[k, v, a] = (a_, b_, size); cells[k].append((sh.put(a_, b_), float(size[0]), float(size[1])))
    pick = lambda L: L[g.choice(len(L), p=np.array([x[1] for x in L]) / sum(x[1] for x in L))]
    clumps = {}
    for k, m in MIX.items(): # several trees in one picture, for the last level
        clumps[k] = []
        for _ in range(4):
            W, H = 20., 27.; pw, ph = 256, 344; C = np.zeros((ph, pw, 4)); N = np.zeros((ph, pw, 4)) + [.5, .5, .5, 1]; row = [(i, x) for i in range(3) for x in np.arange(3) * 5.4 + g.uniform(1.8, 3.6)]
            for i, x in row:
                t, _, hs, thin = pick(m['trees']); v, a = LOOKS[t][g.integers(len(LOOKS[t]))]; a_, b_, size = raw[t, v, a]; hh = g.uniform(*hs) * (1.04 - .06 * i); s = hh / size[1]; w = size[0] * s * thin; qw, qh = max(8, int(w / W * pw)), max(8, int(hh / H * ph)); q = shrink(a_, qw, qh); r = shrink(b_, qw, qh, np.asarray(Image.fromarray(a_[..., 3].astype('f4')).resize((a_.shape[1], a_.shape[0]))))
                x0 = int(np.clip(x / W * pw - qw / 2, 2, pw - 2 - qw)); y0 = ph - qh; al = q[..., 3:]; k_ = np.linspace(1, .5, qh)[:, None, None] * (.8 + .1 * i); q = q.copy(); q[..., :3] *= k_; D = C[y0:, x0:x0 + qw]; M = N[y0:, x0:x0 + qw]; na = al + D[..., 3:] * (1 - al); D[..., :3] = (q[..., :3] * al + D[..., :3] * D[..., 3:] * (1 - al)) / np.maximum(na, 1e-4); M[:] = np.where(D[..., 3:] < .01, r, r * al + M * (1 - al)); D[..., 3:] = na
            clumps[k].append((sh.put(C, N), W, H))
    U = np.zeros((128, 256, 4)); U[..., 3] = 1; U[..., :3] = np.array([.10, .13, .06]) # inside the wood: crowns and stems against the dark
    for q in range(90): # young trees and boughs, the farther the darker
        t = ('birch', 'spruce', 'alder', 'aspen', 'sallow')[g.integers(5)]; v, a = LOOKS[t][g.integers(len(LOOKS[t]))]; a_, b_, size = raw[t, v, a]; qh = int(g.integers(50, 120)); qw = max(12, int(qh * size[0] / size[1])); p_ = shrink(a_, qw, qh); x0 = int(g.integers(0, 256 - qw)); y0 = int(g.integers(0, 128)); y1 = min(128, y0 + qh); w = p_[:y1 - y0]; D = U[y0:y1, x0:x0 + qw]; al = w[..., 3:]; D[..., :3] = D[..., :3] * (1 - al) + w[..., :3] * al * (.45 + .45 * q / 90) * (1.1 - .5 * np.linspace(y0 / 128, y1 / 128, y1 - y0)[:, None, None])
    dark = sh.put(U, np.tile([.5, .5, .5, .55], (128, 256, 1)))
    h = -(-(sh.y + sh.row) // 128) * 128; fix = lambda uv: (uv[0], uv[1] * sh.H / h, uv[2], uv[3] * sh.H / h); dark = fix(dark); cells = {k: [(fix(u), w, q) for u, w, q in L] for k, L in cells.items()}; clumps = {k: [(fix(u), w, q) for u, w, q in L] for k, L in clumps.items()}; mean = {}
    c = sh.c[:h]; Image.fromarray((c.clip(0, 1) * 255 + .5).astype(np.uint8)).save(f'{out}/stand_c.png'); Image.fromarray((sh.n[:h].clip(0, 1) * 255 + .5).astype(np.uint8)).save(f'{out}/stand_n.png')
    for k, m in MIX.items():
        arrays = {}; tris = []; H = 24.
        for v in range(4):
            edge = v >= 2; lv = []
            for l in range(2):
                o = Out(); r = np.random.default_rng(100 * v + 7 + sum(map(ord, k)))
                def tree(x, z, L, foot, bright=1.):
                    t, _, hs, thin = L[r.choice(len(L), p=np.array([a[1] for a in L]) / sum(a[1] for a in L))]; uv, w, q = cells[t][r.integers(len(cells[t]))]; hh = r.uniform(*hs); s = hh / q; o.card(x, z, -.3, w * s * thin * r.uniform(.9, 1.1), hh, uv, r.random(), r.random(), foot, r.random() < .5, bright)
                if not edge:
                    body(o, dark, S, S, -S / 2, -S / 2, H * .40, 8 if l == 0 else 3, r, (1.5, 1.5, 1.5), .16)
                    if l == 0:
                        for x, z in poisson(r, 140, S, S, 4.0): tree(x - S / 2, z - S / 2, m['trees'], .42)
                    else:
                        for x, z in poisson(r, 17, S, S, 11.5): uv, w, q = clumps[k][r.integers(4)]; o.card(x - S / 2, z - S / 2, -.3, w, q * r.uniform(.88, 1.03), uv, r.random(), r.random(), .55, r.random() < .5)
                else: # the edge looks to -z; the wood goes on behind z = 14
                    body(o, dark, S, 12., -S / 2, 2., H * .27, 8 if l == 0 else 4, r, (0., 3., 0.), .16)
                    if l == 0:
                        for x in np.arange(0, S, 2.9): tree(x - S / 2 + r.uniform(-1.4, 1.4), 9.5 + r.uniform(-2, 2.5), m['trees'], .6)
                        for x in np.arange(1.2, S, 2.2): tree(x - S / 2 + r.uniform(-1.6, 1.6), 4.8 + r.uniform(-1.6, 1.6), [(a, b, (c_[0] * .55, c_[1] * .86), min(1, d * 1.2)) for a, b, c_, d in m['trees']], .75)
                        for x in np.arange(0, S, 1.5): tree(x - S / 2 + r.uniform(-1.5, 1.5), 1.4 + r.uniform(-1.4, 1.2), m['edge'], .8)
                    else:
                        for x in np.arange(4, S, 7.): uv, w, q = clumps[k][r.integers(4)]; o.card(x - S / 2 + r.uniform(-2, 2), 6 + r.uniform(-2, 3), -.3, w, q * r.uniform(.85, 1.), uv, r.random(), r.random(), .8, r.random() < .5)
                        for x in np.arange(1, S, 3.2): tree(x - S / 2 + r.uniform(-2, 2), 1.5 + r.uniform(-1.4, 1.2), m['edge'], .8)
                for a, b in o.mesh().items(): arrays[f'{k}_{v}_leaf_{l}/{a}'] = b
                lv.append(o.tris)
            tris.append(lv)
        np.savez(f'{parts}/{k}.npz', **arrays); json.dump(dict(kind=k, kit={'class': 'stand', 'leaf': 'stand', 'high': H, 'many': 4, 'stem': 0, 'egg': [1.33, .5, .5], 'side': S, 'inside': [0, 1], 'edge': [2, 3], 'edge_deep': 14., 'tint': [1, 1, 1], 'far': [1500, 5000], 'topples': False, 'hides': .5, 'natural': [16, 26], 'tris': tris}), open(f'{parts}/{k}.json', 'w'), indent=1); print(k, tris, 'sheet', sh.W, 'x', h, flush=True)


main()
