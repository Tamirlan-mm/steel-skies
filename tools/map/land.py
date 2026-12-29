"""The masks and heights of a place out of its relief and its lines.

    python tools/map/land.py <clean relief .npz> <roads.json> <strip directions .npz> <far relief .npz> <far woods .npz> <out folder>

Writes height.f32 (2049 x 2049, 1 m), ground_a.png, ground_b.png (1 m) and far.f32, far_cover.png
(16 m and 8 m, 8 km across). What the channels mean stands in godot/shaders/land.gdshaderinc.
"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from malinava_lines import *

H, S, P = 1024, 2048, 128
BASE = 125.0          # m above the sea that are zero in the game
CROP = dict(grass=0, rye=1, oats=2, stubble=3, fallow=4, flax=5, potato=6, clover=7, hay=8, mown=9, garden=10, orchard=11, sedge=12, yard=13, wood=14, highway=17, road=18, track=19)
rng = np.random.default_rng(1944)


def poly(ps, n=S, m=1., pad=H):
    im = Image.new('L', (n, n)); d = ImageDraw.Draw(im)
    for p in ps: d.polygon([((x + pad) / m, (z + pad) / m) for x, z in p], fill=1)
    return np.asarray(im) > 0


def nearest_on(lines, n=S, pad=H):
    """Distance to the nearest of the lines, which one, how far along, on which side (metres, 1 m cells), and the distance again
    without the steps of the cells: what a bank or an edge must be cut by, or it comes out as a washboard."""
    im = np.zeros((n, n), 'i4'); al = np.zeros((n, n), 'f4'); tx = np.zeros((n, n), 'f4'); tz = np.zeros((n, n), 'f4'); px = np.zeros((n, n), 'f4'); pz = np.zeros((n, n), 'f4')
    for k, q in enumerate(lines, 1):
        q = np.array(q); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = np.arange(0, d[-1], .5)
        x, z = np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1]); gx, gz = np.gradient(nd.gaussian_filter1d(x, 8)), np.gradient(nd.gaussian_filter1d(z, 8)); L = np.hypot(gx, gz)
        i, j = np.floor(x + pad).astype(int), np.floor(z + pad).astype(int); ok = (i >= 0) & (i < n) & (j >= 0) & (j < n)
        im[j[ok], i[ok]] = k; al[j[ok], i[ok]] = s[ok]; tx[j[ok], i[ok]] = (gx / L)[ok]; tz[j[ok], i[ok]] = (gz / L)[ok]; px[j[ok], i[ok]] = x[ok]; pz[j[ok], i[ok]] = z[ok]
    if not im.any(): return None
    r, (jj, ii) = nd.distance_transform_edt(im == 0, return_indices=True)
    Z, X = np.mgrid[0:n, 0:n] + .5 - pad; g = lambda a: a[jj, ii]
    side = (X - g(px)) * -g(tz) + (Z - g(pz)) * g(tx)            # square to the way
    return np.where(r < 3, np.minimum(np.abs(side), r + 1.5), r).astype('f4'), g(im), g(al), side, np.where(r < 24, np.clip(np.abs(side), r - 1.5, r + 1.5), r).astype('f4')


def rounded(at, deep, soft):
    """A bank as grass and rain leave it, and as points a metre apart can show it."""
    u = np.arange(0, 20, .1); return u, nd.gaussian_filter1d(np.interp(u, at, deep), soft * 10, mode='nearest')


def bank(way, land, a, foot, steep):
    """Up or down from the bottom of the ditch to the land as it lies, no steeper than a spade leaves it."""
    room = np.maximum(a - foot, 0) * steep; return np.where(a < foot, way, np.clip(land, way - room, way + room))


DITCH = rounded([0, 4.5, 6.6, 20], [0, 0, 1.2, 1.2], .7)
SIDE = rounded([0, 2.4, 3.4, 20], [0, .04, .36, .36], .5)


def heights(clean, roads):
    """The ways of 1944 laid over the healed land: the raised highway between its ditches, the others hardly more than worn."""
    h = np.load(clean)['h'][P - 1:P + S + 1, P - 1:P + S + 1] - BASE           # cell middles, one more on every side
    h = .25 * (h[:-1, :-1] + h[1:, :-1] + h[:-1, 1:] + h[1:, 1:])              # the corners between them: 2049 x 2049
    n = S + 1; out = h.astype('f8'); edge = np.zeros((n, n)); over = np.zeros((n, n))
    for kind in ('track', 'road', 'highway'):
        for k, (c, w, _) in ROADS.items():
            if c != kind: continue
            q = np.array(roads[k]); _, _, al, _, a = nearest_on([q], n, H + .5)
            d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = np.arange(0, d[-1] + 4, 4.)
            mid = nd.map_coordinates(out, [np.interp(s, d, q[:, 1]) + H, np.interp(s, d, q[:, 0]) + H], order=1, mode='nearest')
            mid = nd.gaussian_filter1d(mid, {'highway': 9, 'road': 5, 'track': 2}[kind], mode='nearest'); level = np.interp(al, s, mid)
            if kind == 'highway':
                top = level + .62 - .02 * np.minimum(a, 4.4)                     # crowned, falling two in a hundred
                cut = bank(top - np.interp(a, *DITCH), out, a, 7.2, .62)
                ease = np.interp(a, [4.2, 11.5], [0, 1]); ease = ease * ease * (3 - 2 * ease)      # where a way comes in the ditch is filled and it climbs to the highway
                out = cut * (1 - over) + (top * (1 - ease) + out * ease) * over; edge = np.maximum(edge, np.interp(a, [3.8, 5, 11, 13], [0, 1, 1, 0]))
            elif kind == 'road':
                out = bank(level + .16 - np.interp(a, *SIDE), out, a, 3.8, .45); edge = np.maximum(edge, np.interp(a, [2, 2.8, 6.5, 8], [0, 1, 1, 0])); over = np.maximum(over, np.interp(a, [0, w / 2 + 1, w / 2 + 3.6], [1, 1, 0]))
            else: out = out * (1 - np.interp(a, [0, 1.6, 4], [.8, .8, 0])) + (level - .05) * np.interp(a, [0, 1.6, 4], [.8, .8, 0]); over = np.maximum(over, np.interp(a, [0, w / 2 + .6, w / 2 + 3], [1, 1, 0]))
    return (out + (nd.gaussian_filter(out, .7) - out) * edge).astype('f4')


def strips(arable, ways, orient, narrow=True, first=0):
    """The ploughland cut as the old furrows still show it: blocks between the ways, strips along the furrows."""
    A, C = orient['a'], orient['c']; seeds = np.array([(x + rng.uniform(-60, 60), z + rng.uniform(-60, 60)) for x in range(90, S, 185) for z in range(90, S, 185)])
    Z, X = np.mgrid[0:S, 0:S].astype('f4'); im = np.zeros((S, S), 'i4'); im[np.clip(seeds[:, 1].astype(int), 0, S - 1), np.clip(seeds[:, 0].astype(int), 0, S - 1)] = np.arange(1, len(seeds) + 1)
    # blocks do not reach over a road
    cost = nd.distance_transform_edt(im == 0, return_indices=True)[1]; block = im[cost[0], cost[1]]
    lab, _ = nd.label(~ways); block = block + lab * 10000; block[~arable] = 0
    ids, inv = np.unique(block, return_inverse=True); inv = inv.reshape(block.shape); area = np.bincount(inv.ravel())
    v = np.where(C > .15, C, 0); c2 = np.bincount(inv.ravel(), (v * np.cos(2 * A)).ravel()); s2 = np.bincount(inv.ravel(), (v * np.sin(2 * A)).ravel()); ang = (.5 * np.arctan2(s2, c2)) % np.pi
    # neighbours that run nearly the same way run the same way
    field = np.zeros((S, S), 'i4'); crop = np.zeros((S, S), 'u1'); row = np.zeros((S, S), 'f4'); count = first
    kinds = ['rye', 'oats', 'potato', 'clover', 'fallow', 'flax', 'grass', 'stubble', 'hay']; share = np.array([.27, .23, .10, .11, .10, .07, .06, .02, .04])
    for b in range(1, len(ids)):
        if ids[b] == 0 or area[b] < 60: continue
        sl = np.s_[:, :]; jj, ii = np.nonzero(inv == b); a = ang[b]; u = -ii * np.sin(a) + jj * np.cos(a); lo = u.min(); w = []
        while sum(w) < u.max() - lo + 1: w.append((rng.uniform(15, 27) if rng.random() < .62 else rng.uniform(30, 58)) * (1 if narrow else 1.7))
        k = np.searchsorted(np.cumsum(w), u - lo); last = ''
        for i in range(k.max() + 1):
            m = k == i
            if not m.any(): continue
            p = share.copy(); p[[kinds.index(last)] if last in kinds else []] *= .1; c = kinds[rng.choice(len(kinds), p=p / p.sum())] if narrow else 'mown' if rng.random() < CUT else 'hay'; last = c; count += 1
            field[jj[m], ii[m]] = count; crop[jj[m], ii[m]] = CROP[c]; row[jj[m], ii[m]] = a
    return field, crop, row


def edges(field):
    e = np.zeros(field.shape, bool); e[:, 1:] |= field[:, 1:] != field[:, :-1]; e[1:] |= field[1:] != field[:-1]
    return nd.distance_transform_edt(~e).astype('f4')


def cover(farwood, F, m, R):
    """What the German sheet of April 1944 shows for 8 km around, one point for 8 m: wood, meadow, ways, houses."""
    z = np.load(farwood); half = lambda a: a.reshape(1024, 2, 1024, 2).mean((1, 3)); wood = nd.gaussian_filter(half(z['wood'].astype('f4')), .7)
    G = nd.zoom(F, 1024 / 513, order=1); low = nd.gaussian_filter(G, 60) - nd.gaussian_filter(G, 2); gy, gx = np.gradient(nd.gaussian_filter(G, 2), 8)
    wet = nd.gaussian_filter(((low > 1.2) & (np.hypot(gx, gy) < .03)).astype('f4'), 1.5) * (wood < .5)
    im = Image.new('L', (4096, 4096)); d = ImageDraw.Draw(im); q = R['highway']; way = [[(1827, -4096), (1200, -2790)] + [tuple(q[0]), tuple(q[-1])][::1 if q[0][1] < q[-1][1] else -1] + [(-1922, 4096)]] + FAR_WAYS
    for w in way: d.line([((x + 4096) / 2, (y + 4096) / 2) for x, y in w], fill=255, width=2)
    road = nd.distance_transform_edt(np.asarray(im) == 0)[::4, ::4] * 2
    town = half(z['town'].astype('f4')); town = nd.gaussian_filter(town * (road > 14), 1.2)
    return Image.fromarray((np.dstack([wood, wet, np.clip(road / 32, 0, 1), np.clip(town * 1.5, 0, 1)]) * 255).astype('u1'), 'RGBA')


def main(clean, roads, orient, far, farwood, out):
    os.makedirs(out, exist_ok=True); R = json.load(open(roads)); O = np.load(orient)
    h = heights(clean, R); h.tofile(out + '/height.f32'); print('height', h.shape, h.min(), h.max())
    r, which, al, side, exact = nearest_on([R[k] for k in ROADS]); names = list(ROADS); cls = np.array([''] + [ROADS[k][0] for k in names]); wid = np.array([0] + [ROADS[k][1] for k in names], 'f4')
    # where two ways meet the greater one goes through whole, the other one ends at its shoulder
    for c, w in ('road', 2.6), ('highway', 3.9):
        them = [k for k in names if ROADS[k][0] == c]; r2, w2, a2, s2, e2 = nearest_on([R[k] for k in them]); over = (e2 < w) & (r2 < w + 1.)
        r, exact, which = np.where(over, r2, r), np.where(over, e2, exact), np.where(over, np.array([0] + [names.index(k) + 1 for k in them])[w2], which)
    kind = cls[which]; half = wid[which] / 2
    margin = np.select([kind == 'highway', kind == 'road', kind == 'track'], [9.5, 4.6, 1.8]); ways = r < margin
    wood, marsh, meadow, garden = poly(WOOD), poly(MARSH), poly(MEADOW), poly(GARDENS)
    wob = nd.gaussian_filter(rng.normal(0, 1, (S, S)), 9); wob = wob / wob.std() * 5           # no edge of a meadow is a ruler's
    soft = lambda m: (nd.distance_transform_edt(m) - nd.distance_transform_edt(~m) + wob) > 0
    wood, marsh, meadow = soft(wood), soft(marsh), soft(meadow)
    arable = ~(wood | marsh | meadow | garden | ways)
    field, crop, row = strips(arable, ways, O)
    # the gardens: a strip behind every house, square to the highway; the near end is the kitchen garden, then potatoes, the rest rye, oats, flax
    q0, t, n, _, swing = street(R['highway']); Z, X = np.mgrid[0:S, 0:S] + .5 - H
    along = (X - q0[0]) * t[0] + (Z - q0[1]) * t[1]; off = (X - q0[0]) * n[0] + (Z - q0[1]) * n[1] - swing(along); left = off > 0; off = np.abs(off)
    lots = np.floor(along / PLOT).astype(int) + 200 * left; g = garden & ~ways
    here = np.unique(lots[g]); front = arable & (off < 62) & np.isin(lots, here); g |= front      # up to the fence: no rye between it and the house
    for l in here:
        m = g & (lots == l); z0, z1 = rng.uniform(62, 78), rng.uniform(92, 125); lo = off[m]
        c = np.where(lo < 14, CROP['grass'], np.where(lo < z0, CROP['yard'], np.where(lo < z1, CROP['garden'], CROP[rng.choice(['rye', 'oats', 'potato', 'orchard', 'flax', 'clover'], p=[.26, .2, .22, .14, .08, .1])])))
        crop[m] = c; field[m] = 200000 + l * 10 + np.where(lo < 14, 0, np.where(lo < z0, 1, np.where(lo < z1, 2, 3))); row[m] = np.arctan2(-t[0], t[1]) % np.pi
    hay = meadow & ~ways; f2, c2, r2 = strips(hay, ways, O, False, 100000); field[hay], crop[hay], row[hay] = f2[hay], c2[hay], r2[hay]      # cut piece by piece
    ids, back, many = np.unique(field, return_inverse=True, return_counts=True); crop[(many[back.reshape(field.shape)] < 180) & arable & ~front] = CROP['grass']      # nobody sows a corner of ten paces
    for x, z, a, b in YARDS_OF_GOD: m = (np.abs(X - x) < a) & (np.abs(Z - z) < b) & ~ways; crop[m] = CROP['grass']; field[m] = 300000 + int(abs(x))      # inside the fence of the church grass and graves
    crop[marsh & ~ways] = CROP['sedge']; crop[wood] = CROP['wood']; crop[ways] = 0; field[ways] = -1
    far_edge = edges(field)
    near = r < np.select([kind == 'highway', kind == 'road', kind == 'track'], [9.4, 4.4, 1.7])
    crop[near] = np.array([0] + [CROP[c] for c in cls[1:]], 'u1')[which][near]
    number = (np.abs(np.sin(field * 12.9898) * 43758.5453) % 1 * 255).astype('u1')
    bare = np.zeros((S, S), 'f4')
    for x, z in FARMS: bare = np.maximum(bare, np.clip(1.15 - np.hypot(X - x, Z - z) / 17, 0, 1))
    bare = np.clip(bare * (.75 + wob * .05), 0, 1); wet = nd.gaussian_filter(marsh.astype('f4'), 6)
    a = np.dstack([bare * 255, wet * 255, np.clip(exact / 16, 0, 1) * 255, nd.gaussian_filter(wood.astype('f4'), 2) * 255, ]).astype('u1')
    b = np.dstack([crop * 12, np.clip(far_edge / 10, 0, 1) * 255, row / np.pi * 255, number]).astype('u1')
    Image.fromarray(a, 'RGBA').save(out + '/ground_a.png'); Image.fromarray(b, 'RGBA').save(out + '/ground_b.png')
    # 8 km around
    f = np.load(far)['g'] - BASE; bad = ~np.isfinite(f); jj, ii = nd.distance_transform_edt(bad, return_distances=False, return_indices=True); f = f[jj, ii]; f = nd.gaussian_filter(f, .8)
    u = (np.arange(513) * 16 - 4096 + 4600) / 8 - .5; F = nd.map_coordinates(f, np.meshgrid(u, u, indexing='ij'), order=1); c = np.arange(513) * 16 - 4096; CX, CZ = np.meshgrid(c, c); m = np.maximum(np.abs(CX), np.abs(CZ))
    low = nd.minimum_filter(h, 17)
    at = (m == H); F[at] = low[np.clip(CZ[at] + H, 0, S), np.clip(CX[at] + H, 0, S)]; F[m < H] -= 2.
    F.astype('f4').tofile(out + '/far.f32')
    cover(farwood, F, m, R).save(out + '/far_cover.png')
    np.savez_compressed(out + '/work.npz', crop=crop, field=field, r=r, which=which, wood=wood, marsh=marsh, meadow=meadow, garden=garden)
    print({k: round(float((crop == v).mean()), 3) for k, v in CROP.items()})


CUT = .7               # share of the meadows mown by the 22nd of July
if __name__ == '__main__': main(*sys.argv[1:7])
