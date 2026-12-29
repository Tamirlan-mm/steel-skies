"""Skeletons become meshes: bark tubes and twig cards in three levels, and the last level, a picture from eight sides.
Vertex data, all levels: uv; uv2 = (phase, sway); colour r = share of the sky seen (light in the crown), g = phase, b = young bark (bark only; there g = how far it is a mere twig)."""
import json, math
import numpy as np
from PIL import Image
from scipy.cluster.vq import kmeans2
from scipy.ndimage import gaussian_filter
from snap import *

VIEWS = 8


class Cards:
    """The pictures of one kind of twig and how tightly each may be cut."""
    def __init__(s, folder, k):
        s.c = np.asarray(Image.open(f'{folder}/{k}_c.png').convert('RGBA')); s.n = np.asarray(Image.open(f'{folder}/{k}_n.png').convert('RGB')); s.pic = Pic(s.c, s.n, own=.55); s.tag = {}
        H, W = s.c.shape[:2]
        for i, c in enumerate(json.load(open(f'{folder}/{k}.json'))['cards']):
            u0, v0, u1, v1 = c['uv']; a = s.c[round((1 - v1) * H):round((1 - v0) * H), round(u0 * W):round(u1 * W), 3] > 90; a = a[::-1]; c['mask'] = a; s.tag.setdefault(c['tag'], []).append(c)
    def edges(s, c, rows):
        """Left and right ends (shares of the width) at each row of a card's mesh, and where its top is."""
        key = ('e', rows)
        if key in c: return c[key]
        a = c['mask']; h, w = a.shape; ys = np.where(a.any(1))[0]; top = min(1., (ys.max() + 3) / h); vs = np.linspace(0, top, rows); l, r = np.ones(h), np.zeros(h)
        for y in ys: x = np.where(a[y])[0]; l[y], r[y] = x[0] / w, (x[-1] + 1) / w
        L, Rr = [], []
        for i in range(rows):
            lo, hi = int((vs[max(0, i - 1)]) * h), int(vs[min(rows - 1, i + 1)] * h); L.append(l[lo:hi].min()); Rr.append(r[lo:hi].max())
        # a corner need only reach as far as the picture does between it and its neighbours
        L, Rr = np.minimum(np.array(L) - .006, .5), np.maximum(np.array(Rr) + .006, .5); c[key] = (np.clip(L, 0, 1), np.clip(Rr, 0, 1), vs); return c[key]


def place(g, c, cards, at, d, front, size, phase, sway, crown, rows=3, cols=3, fold=.10, droop=.10, wide=1., mat=0, light=1.):
    """Many copies of card c. at, d, front: (n, 3); size: (n,) times the picture's own metres. crown(p, front) -> normals"""
    n = len(at)
    if not n: return
    d = unit(np.asarray(d, float)); f = np.asarray(front, float); s = unit(np.cross(d, f)); f = np.cross(s, d); L, Rr, vs = cards.edges(c, rows); uu = np.stack([L + (Rr - L) * j / (cols - 1) for j in range(cols)], 1)  # rows, cols
    if cols == 3: uu[:, 1] = np.clip(.5, L + .02, Rr - .02)
    W, H = c['w'] * size * wide, c['h'] * size; v = np.repeat(vs[:, None], cols, 1); a = uu - .5
    P = at[:, None, None] + d[:, None, None] * (v[None, ..., None] * H[:, None, None, None]) + s[:, None, None] * (a[None, ..., None] * W[:, None, None, None]) - f[:, None, None] * ((np.abs(a) ** 1.2 * 2 * fold)[None, ..., None] * W[:, None, None, None]) - np.array([0, 1, 0]) * ((v ** 2 * droop)[None, ..., None] * H[:, None, None, None])
    N = crown(P.reshape(-1, 3), np.repeat(f, rows * cols, 0)); u0, v0, u1, v1 = c['uv']; UV = np.stack([u0 + (u1 - u0) * uu, v0 + (v1 - v0) * v], -1); UV = np.broadcast_to(UV, (n, rows, cols, 2)).reshape(-1, 2)
    ex = np.stack([np.broadcast_to(np.asarray(phase)[:, None, None], (n, rows, cols)), np.asarray(sway)[:, None, None] + .13 * v[None] * H[:, None, None]], -1).reshape(-1, 2)
    i, k = np.meshgrid(np.arange(rows - 1), np.arange(cols - 1), indexing='ij'); q = (i * cols + k).ravel(); T = np.concatenate([np.stack([q, q + 1, q + cols], 1), np.stack([q + 1, q + cols + 1, q + cols], 1)]); T = (np.arange(n)[:, None, None] * rows * cols + T[None]).reshape(-1, 3)
    g.add(P.reshape(-1, 3), N, UV, np.ones((n * rows * cols, 3)), T, mat); g.ex.append(ex.astype('f4'))


def geo(): g = Geo(); g.ex = []; return g


def barks(g, plant, lod, budget):
    """Tubes for the wood, thick ones first, until the budget is used."""
    br = sorted(plant.br, key=lambda b: (b['lev'] > 0, -b['r'][0])); used = 0; there = []
    for b in br:
        p, r = b['p'], b['r']; r0 = r[0] if b['lev'] else r[2]
        if lod == 2 and b['lev'] and p[0][1] > .3: # its foot goes onto the wood as it is drawn here, with fewer bends than it grew; what grows from a bough that was left out would hang in the air
            if not there: continue
            D = np.concatenate(there); i = np.sqrt(((D - p[0]) ** 2).sum(1))
            if i.min() > .9 + r0: continue
            p = p.copy(); p[0] = D[i.argmin()]
        if lod == 0: 
            if r0 < .0045: continue
            sides = 18 if r0 > .3 else 14 if r0 > .12 else 8 if r0 > .06 else 6 if r0 > .03 else 4 if r0 > .013 else 3; tol = .10 * r0 + .012
        elif lod == 1:
            if r0 < .018: continue
            sides = 8 if r0 > .2 else 6 if r0 > .1 else 4 if r0 > .05 else 3; tol = .4 * r0 + .05
        else:
            small = plant.h < 8 and budget > 60; rods = budget > 150; # a pollard's rods and its head have to be there even far off, or the crown floats
            if r0 < (.018 if rods else .022 if small else .07) and b['lev']: continue
            sides = 5 if b['lev'] == 0 else 3; tol = .35 * r0 + .05 if rods and b['lev'] == 0 else r0 + (.10 if small else .25)
        # keep only the points that bend it
        keep = {0, len(p) - 1}; todo = [(0, len(p) - 1)]
        if b['lev'] == 0 and len(p) > 4 and lod < 2: keep |= {1, 2, 3}
        while todo:
            a, c = todo.pop()
            if c - a < 2: continue
            v = p[c] - p[a]; l = np.linalg.norm(v) + 1e-9; q = p[a + 1:c] - p[a]; t = np.clip(q @ v / l ** 2, 0, 1); e = np.linalg.norm(q - t[:, None] * v, axis=1) + np.abs(r[a + 1:c] - (r[a] + (r[c] - r[a]) * t)) * (2 if b['lev'] == 0 else 1); m = int(e.argmax())
            if e[m] > tol: keep.add(a + 1 + m); todo += [(a, a + 1 + m), (a + 1 + m, c)]
        k = sorted(keep); n = 2 * sides * (len(k) - 1)
        if used + n > budget: 
            if b['lev'] == 0: pass
            else: continue
        used += n; pts, rad = p[k], r[k]; there.append(np.concatenate([a + (c - a) * np.linspace(0, 1, 24)[:, None] for a, c in zip(pts[:-1], pts[1:])])); times = max(1, round(2 * math.pi * r0 / .75)); k0 = g.n; h = Geo(); tube(h, pts, rad, sides, (1, 1, 1), 1, (times, 1.0)); P, N, UV, C, T, M = h.flat(); q = sides + 1; y = np.repeat(b['young'][k], q); C = C.copy(); C[:, 3] = y; tw_ = np.clip(1.25 - rad / (.030 if b['lev'] else .045), 0, 1); tw_ = np.repeat(tw_, q); C[:, :3] = 1 - tw_[:, None]
        if b['lev'] == 0 and lod == 0 and r0 > .1: # roots and old scars: not a pipe
            a = np.tile(np.arange(q) / sides * 2 * np.pi, len(k)); yy = np.repeat(pts[:, 1], q); ph = plant.g.uniform(0, 6.28, 4); w = np.exp(-np.maximum(0, yy) / (r0 * 1.6)); z = 1 + w * .16 * np.sin(a * 5 + ph[0]) + w * .10 * np.sin(a * 3 + ph[1]) + .045 * np.sin(a * 2 + ph[2] + yy * 1.3) + .03 * np.sin(a * 4 + ph[3] - yy * 2.1); c = np.repeat(pts, q, 0); P = c + (P - c) * z[:, None]
        mats = np.where(y[T].mean(1) > .5, 2, 1); g.P.append(P.astype('f4')); g.N.append(N); g.UV.append(UV); g.C.append(C); g.T.append(T + g.n); g.M.append(mats.astype('i4')); g.n += len(P); g.ex.append(np.stack([np.zeros(len(P)), np.repeat(b['sway'][k], q)], 1).astype('f4'))
    return used


def looks(g, pics, ys, wide, n=2, px=14):
    """Cover and mean lit colour from n sides, for matching one level to another."""
    out = []
    for k in range(n): r = shot(g, pics, (-wide, 0, wide, ys), (max(8, int(2 * wide * px)), max(8, int(ys * px))), az=k * math.pi / n + .3, ss=3); a = r['a']; out.append((a.mean(), (r['c'] * a[..., None] * (.4 + .6 * r['e'][..., None])).sum((0, 1)) / max(1e-6, a.sum()), a))
    return np.mean([o[0] for o in out]), np.mean([o[1] for o in out], 0), out


def light(g, pics, src, top=None):
    """Writes each corner's share of the sky into colour r (kept in C's 4th place while painting)."""
    P, N, UV, C, T, M = g.flat(); scale = max(np.ptp(P[:, 1]), 1e-3); s = sky(src, pics, P + N * .0, 36, 640, bias=.012 * scale + .05, soft=.03 * scale + .12, down=.3); top = top or np.percentile(s[M_of(g) == 0] if (M_of(g) == 0).any() else s, 98); return np.clip(s / top, 0, 1), top


def M_of(g):
    P, N, UV, C, T, M = g.flat(); m = np.zeros(len(P), 'i4'); m[T.reshape(-1)] = np.repeat(M, 3); return m


def build(plant, cards, barkpics, o):
    """-> three levels of Geo (with .ex = uv2 and light in C[:, 0]), measurements"""
    rng = plant.g; pics = [cards.pic] + barkpics; tw = plant.tw; at = np.array([t[0] for t in tw]); d = np.array([t[1] for t in tw]); tags = np.array([t[2] if t[2] in cards.tag else 'spray' for t in tw]); size = np.array([t[3] for t in tw]) * o.get('card', 1.); sway = np.array([t[4] for t in tw]); up = np.array([t[5] for t in tw])
    # too many for the budget: fewer and a little larger
    tri = {'spray': 4, 'comb': 4} if o.get('thin') else {'spray': 8, 'strand': 6, 'comb': 6, 'bough': 8}; cost = np.array([tri.get(t, 8) for t in tags]); room = o.get('leaf', 18500); full = cost.sum()
    if full > room: keep = rng.random(len(tw)) < room / full; size = size * math.sqrt(min(1.35, full / room)); at, d, tags, size, sway, up = at[keep], d[keep], tags[keep], size[keep], sway[keep], up[keep]
    lo, hi = np.percentile(at, 4, 0), np.percentile(at, 98, 0); mid = np.array([np.median(at[:, 0]), (lo[1] + hi[1]) / 2, np.median(at[:, 2])]); half = np.maximum((hi - lo) / 2, .15); half[[0, 2]] = max(half[0], half[2]); lumps = plant.lump if plant.lump is not None and len(plant.lump) else kmeans2(at, max(2, len(at) // 60), seed=1, minit='++')[0]
    from scipy.spatial import cKDTree
    LT = cKDTree(lumps)
    def crown(p, f):
        o1 = unit((p - mid) / half ** 1.4 + [0, .25, 0]); o2 = unit(p - lumps[LT.query(p)[1]] + [0, .15, 0]); s = np.sign((f * o1).sum(1, keepdims=True)); s[s == 0] = 1; return unit(o1 * .6 + o2 * .55 + f * s * .25)
    ph = rng.random(len(at)); out = unit((at - mid) / half); L0 = geo(); hang = np.isin(tags, ['strand', 'comb']); front = unit(up * .45 + out * .55 + rng.normal(0, .42, (len(at), 3))); front[hang] = unit(up[hang] * [1, .2, 1] + out[hang] * [.4, 0, .4] * (tags[hang] == 'strand')[:, None] + rng.normal(0, .25, (hang.sum(), 3)))
    if o.get('fronts') == 'up': k = ~hang; front[k] = unit(up[k] + rng.normal(0, .22, (k.sum(), 3)) + out[k] * .12)
    for t in np.unique(tags):
        cs = cards.tag[t]; w = np.where(tags == t)[0]; pick = rng.integers(len(cs), size=len(w))
        for i, c in enumerate(cs):
            j = w[pick == i]; kw = dict(rows=4, cols=2, fold=0, droop=0) if t in ('strand', 'comb') else dict(rows=3, cols=2 if o.get('thin') else 3, fold=o.get('fold', .10), droop=o.get('droop', .10)); kw['rows'] = 3 if o.get('thin') else kw['rows']; place(L0, c, cards, at[j], d[j], front[j], size[j], ph[j], sway[j], crown, **kw)
    leaf0 = L0.tris; b0 = barks(L0, plant, 0, o.get('bark', 6500)); P = L0.flat()[0]; reach = float(np.percentile(np.hypot(P[:, 0], P[:, 2]), 99.7)); ys = float(P[:, 1].max()) + .05; l0, top = light(L0, pics, L0); src = L0
    def dye(g, l): # paint with the light in the 4th place; thin wood in the twig's colour
        C = g.flat()[3]; y = C[:, 3].copy(); g.thin = 1 - C[:, 0]; C = 1 - g.thin[:, None] * (1 - np.array([*o.get('twig', (.55, .5, .48)), 1])); C = C.astype('f4'); C[:, 3] = l; g.C = [C]; g.young = y; g.light = l
    dye(L0, l0); c0, m0, o0 = looks(L0, pics, ys, reach); mids = at + d * (size * np.array([cards.tag[t][0]['h'] * .5 for t in tags]))[:, None]; tsize = size * np.array([cards.tag[t][0]['h'] for t in tags]); levels = [L0]; info = {'near': [leaf0, b0]}
    big = cards.tag.get('bough', cards.tag['spray'])
    for lod, want, barkroom in ((1, o.get('mid', 2350), o.get('midbark', 560)), (2, o.get('far', 236), o.get('farbark', 60))):
        # one twig stands for its neighbours, a little larger; far off a bough does
        cross = 1 if lod == 1 else 2; n = min(max(3, int(want / 2 / cross)), max(3, int(len(mids) * .8))); cen, lab = kmeans2(np.concatenate([mids, d * tsize[:, None] * .25], 1), n, seed=3, minit='++', iter=8); rows_ = []
        for k in range(len(cen)):
            j = np.where(lab == k)[0]
            if not len(j): continue
            if lod == 1: i = j[((mids[j] - cen[k, :3]) ** 2).sum(1).argmin()]; rows_.append((at[i], d[i], size[i] * min(1.7, len(j) ** .5), front[i], sway[i], i)); continue
            q = mids[j]; w8 = tsize[j]; c = np.average(q, axis=0, weights=w8); dd = (d[j] * w8[:, None]).sum(0) / w8.sum(); oo = unit((c - mid) / half); ext = np.sqrt(((q - c) ** 2).sum(1).mean()); dd = unit(dd * o.get('along', 1.) + oo * .35 + rng.normal(0, .12, 3) - np.array([0, o.get('hang', 0), 0])); rows_.append((c, dd, 1.9 * ext + .75 * w8.mean(), oo, sway[j].mean(), 0))
        c, dd, S, ff, sw, who = (np.array([r[i] for r in rows_]) for i in range(6)); grow = 1.0
        for it in range(5):
            g = geo(); r2 = np.random.default_rng(77 + lod)
            if lod == 1:
                for t in np.unique(tags):
                    cs = cards.tag[t]; w = np.where(tags[who] == t)[0]; pick = r2.integers(len(cs), size=len(w))
                    for i, card in enumerate(cs): j = w[pick == i]; place(g, card, cards, c[j], dd[j], ff[j], S[j] * grow, r2.random(len(j)), sw[j], crown, rows=2, cols=2, fold=0, droop=0)
            else:
                for x in range(cross):
                    f = unit(ff * .8 + r2.normal(0, .5, ff.shape) + np.array([0, .35, 0])) if x == 0 else unit(np.cross(dd, f) + r2.normal(0, .25, ff.shape)); pick = r2.integers(len(big), size=len(c))
                    for i, card in enumerate(big):
                        j = pick == i; sz = S[j] * grow / card['h']; place(g, card, cards, c[j] - dd[j] * (S[j] * grow * .5)[:, None], dd[j], f[j], sz, r2.random(j.sum()), sw[j], crown, rows=2, cols=2, fold=0, droop=0)
            leafn = g.tris; bn = barks(g, plant, lod, barkroom); l, _ = light(g, pics, src, top); dye(g, l); cc, mm, _ = looks(g, pics, ys, reach)
            if abs(cc / c0 - 1) < .025: break
            grow *= float(np.clip((c0 / cc) ** .8, .8, 1.25))
        g.mean = mm / m0; levels.append(g); info['mid' if lod == 1 else 'far'] = [leafn, bn, round(float(cc / c0), 3), round(grow, 2), [round(float(x), 2) for x in mm / m0]]
    # how much it hides: what of the light gets through the middle of the crown
    leafy = M_of(L0) == 0; Q = P[leafy]; rr = np.hypot(Q[:, 0] - np.median(Q[:, 0]), Q[:, 2] - np.median(Q[:, 2])); y0, y1 = np.percentile(Q[:, 1], [2.5, 98.5]); hw = float(np.percentile(rr, 93)); H = ys; a = o0[0][2]; hh, ww = a.shape; yy, xx = np.mgrid[0:hh, 0:ww]; e = ((xx / ww - .5) * 2 * reach / hw) ** 2 + (((1 - yy / hh) * ys - (y0 + y1) / 2) / ((y1 - y0) / 2)) ** 2; inn = e < .6; through = np.mean([1 - x[2][inn].mean() for x in o0]); path = 2 * hw * np.sqrt(1 - e[inn]).mean(); info.update(top=ys, reach=reach, half_width=hw, half_height=float((y1 - y0) / 2), centre=float((y0 + y1) / 2), through=float(through), hides_per_m=float(-math.log(max(.004, through)) / path), cover=float(c0))
    return levels, pics, info


def impostor(L0, pics, info, cell):
    """Eight looks round the tree. -> colour+cover, normal+depth+light pictures side by side; metres across and high"""
    W, H = 2 * info['reach'] * 1.01, info['top'] * 1.005; w, h = cell; C, A, N, X = [], [], [], []
    for k in range(VIEWS):
        r = shot(L0, pics, (-W / 2, 0, W / 2, H), (w, h), az=k * 2 * math.pi / VIEWS, ss=4 if h > 400 else 6); a = r['a'].copy(); a[:2] = a[:, :2] = a[:, -2:] = 0; C.append(bleed(r['c'], a, .3, 16)); A.append(a); n = bleed(r['n'], a, .3, 16); q = [gaussian_filter(x, h / 85) for x in (r['z'] * a, a)]; r['z'] = q[0] / np.maximum(q[1], 1e-3) * (q[1] > 1e-3); z = bleed(np.dstack([r['z'] / W + .5, r['e'], r['e']]), a * 0 + (q[1] > 1e-3), .3, 16); N.append(np.dstack([n[..., :2] * .5 + .5, z[..., 0].clip(0, 1)])); X.append(z[..., 1])
    return np.concatenate(C, 1), np.concatenate(A, 1), np.concatenate(N, 1), np.concatenate(X, 1), W, H


def quad(W, H, v0, v1):
    """The mesh of the last level. uv: across one look, down the picture; uv2: metres across, metres high."""
    x = W / 2; return dict(pos=np.array([[-x, 0, 0], [x, 0, 0], [x, H, 0], [-x, H, 0]], 'f4'), nor=np.tile([0, 0, 1.], (4, 1)).astype('f4'), uv=np.array([[0, 1 - v0], [1, 1 - v0], [1, 1 - v1], [0, 1 - v1]], 'f4'), uv2=np.tile([W, H], (4, 1)).astype('f4'), col=np.ones((4, 3), 'f4'), ix=np.array([[0, 2, 1], [0, 3, 2]], 'u4'))


def mesh(g, leafy, phase_only=False):
    """One part of a level as the glb writer wants it."""
    P, N, UV, C, T, M = g.flat(); ex = np.concatenate(g.ex); t = T[(M == 0) == leafy]
    if not len(t): return dict(ix=np.zeros((0, 3), 'u4'))
    use = np.unique(t); back = np.zeros(len(P), 'i4'); back[use] = np.arange(len(use)); l = g.light[use]; lit = .34 + .66 * l ** 1.1; col = np.stack([lit, ex[use, 0] if leafy else g.thin[use], np.zeros(len(use)) if leafy else g.young[use]], 1)
    uv = UV[use].copy(); uv[:, 1] = 1 - uv[:, 1] if leafy else uv[:, 1]
    return dict(pos=P[use], nor=N[use], uv=uv, uv2=ex[use], col=col, ix=back[t][:, [0, 2, 1]])
