"""Trees, orchard trees and hedge bushes for the Godot game.

    python tools/godot/trees.py <folder with the leaf sprays>

The sprays are cut from ambientCG leaf scans (CC0) by tools/flora/sprays.py: four
twigs to a picture. Here they are hung on a skeleton: stem, limbs, branches. Three
levels of every tree share the skeleton, so a tree does not change its shape on the
way in. Writes godot/assets/flora.
"""
import json, os, shutil, sys
import numpy as np
from PIL import Image
from glb import write_glb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
OUT = ROOT + '/godot/assets/flora'
SRC = sys.argv[1]
UP = np.array([0., 1., 0.])
unit = lambda v: v / max(1e-9, np.linalg.norm(v))

# height the mesh is built at, clear stem, crown half width and centre (shares of the height)
KINDS = {
    'oak': dict(h=20., clear=.16, wide=.34, mid=.58, tall=.44, stem=.42, limbs=20, sub=6, angle=(35, 80), card=2.1, spray='oak'),
    'poplar': dict(h=22., clear=.08, wide=.13, mid=.54, tall=.5, stem=.33, limbs=34, sub=4, angle=(14, 30), card=1.7, spray='poplar'),
    'fruit': dict(h=5.5, clear=.24, wide=.44, mid=.62, tall=.4, stem=.13, limbs=11, sub=4, angle=(35, 75), card=1.0, spray='fruit'),
}


class Mesh:
    def __init__(s): s.p, s.n, s.uv, s.uv2, s.c, s.ix = [], [], [], [], [], []
    def add(s, p, n, uv, uv2, c, ix):
        k = len(s.p); s.p += list(p); s.n += list(n); s.uv += list(uv); s.uv2 += list(uv2); s.c += list(c); s.ix += [[a + k for a in t] for t in ix]
    def out(s): return dict(pos=np.array(s.p, 'f4'), nor=np.array(s.n, 'f4'), uv=np.array(s.uv, 'f4'), uv2=np.array(s.uv2, 'f4'), col=np.array(s.c, 'f4'), ix=np.array(s.ix, 'u4'))


def tube(m, pts, rad, sides, sway):
    """A bent, tapering stem. uv: once round, metres along."""
    pts = np.asarray(pts); run = 0.; P, N, U, W, C = [], [], [], [], []
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]); a = unit(np.cross(d, [0.31, 0.2, 0.93])); b = np.cross(d, a)
        if i: run += np.linalg.norm(p - pts[i - 1])
        for k in range(sides + 1):
            t = 2 * np.pi * k / sides; n = a * np.cos(t) + b * np.sin(t); P.append(p + n * rad[i]); N.append(n); U.append([k / sides * max(1, round(rad[0] * 5)), run * .5]); W.append([0, sway[i]]); C.append([1, 1, 1])
    q = sides + 1
    m.add(P, N, U, W, C, [t for i in range(len(pts) - 1) for k in range(sides) for t in ([i * q + k, i * q + q + k, i * q + k + 1], [i * q + k + 1, i * q + q + k, i * q + q + k + 1])])


def card(m, at, d, side, size, uv, crown, sway, rng, fine):
    """One twig: its stem end at `at`, growing along d."""
    mid, half = crown; face = unit(np.cross(side, d)); u0, v0, u1, v1 = uv; phase = rng.random()
    if fine: cols, rows, fold, droop = [0, .5, 1], [0, .5, 1], .16, .14
    else: cols, rows, fold, droop = [0, 1], [0, 1], 0, 0
    P, N, U, W, C = [], [], [], [], []
    for r in rows:
        for c in cols:
            p = at + d * r * size + side * (c - .5) * size + face * (abs(c - .5) * 2 * fold * size) - UP * droop * size * r * r
            o = (p - mid) / half; deep = np.clip(np.linalg.norm(o), 0, 1.15)
            P.append(p); N.append(unit(unit(o + UP * .25) * .8 + face * (.35 if np.dot(face, o) >= 0 else -.35)))
            U.append([u0 + (u1 - u0) * c, 1 - (v0 + (v1 - v0) * r)]); W.append([phase, sway + .15 * r]); C.append([.28 + .72 * deep ** 2.2 / 1.15 ** 2.2 * (.75 + .25 * np.clip(o[1] + .6, 0, 1)), phase, 0])
    q = len(cols)
    m.add(P, N, U, W, C, [t for i in range(len(rows) - 1) for k in range(q - 1) for t in ([i * q + k, i * q + q + k, i * q + k + 1], [i * q + k + 1, i * q + q + k, i * q + q + k + 1])])


def tree(kind, seed):
    K = KINDS[kind]; h = K['h']; rng = np.random.default_rng(seed)
    uvs = [c['uv'] for c in json.load(open(f"{SRC}/{K['spray']}.json"))['cards']]
    mid = np.array([0, h * K['mid'], 0]); half = np.array([h * K['wide'], h * K['tall'], h * K['wide']]); crown = (mid, half)
    bark = [Mesh() for _ in range(3)]; leaf = [Mesh() for _ in range(3)]
    n = 9; bend = np.cumsum(rng.normal(0, h * .008, (n, 3)) * [1, 0, 1], 0); top = K['mid'] + K['tall'] * .82
    stem = np.array([[0, h * top * i / (n - 1), 0] for i in range(n)]) + bend; stem[0] = [0, -.4, 0]
    rad = np.array([K['stem'] * (1 - i / (n - 1)) ** .8 + .03 for i in range(n)]); rad[0] *= 1.5
    sw = [(p[1] / h) ** 2 * .5 for p in stem]
    for l, s in enumerate((12, 7, 4)): tube(bark[l], stem[::(1, 2, 4)[l]], rad[::(1, 2, 4)[l]], s, sw[::(1, 2, 4)[l]])
    limbs = K['limbs']; turn = rng.random() * 6.28; ends = []
    for i in range(limbs):
        t = (i + rng.random() * .7) / limbs; y = K['clear'] + (top - K['clear'] - .03) * t ** .85
        f = y / top * (n - 1); a = int(min(n - 2, f)); at = stem[a] + (stem[a + 1] - stem[a]) * (f - a); turn += 2.4 + rng.normal(0, .3)
        lo, hi = K['angle']; tilt = np.radians(hi + (lo - hi) * t + rng.normal(0, 6)); d = np.array([np.sin(tilt) * np.cos(turn), np.cos(tilt), np.sin(tilt) * np.sin(turn)])
        # as long as the crown allows
        o = (at - mid) / half; e = d / half; A, B, C = e @ e, 2 * o @ e, o @ o - 1; disc = max(0, B * B - 4 * A * C); L = max(h * .05, (-B + np.sqrt(disc)) / (2 * A) * rng.uniform(.74, 1.02))
        k = 6; pts = [at]; q = d.copy()
        for j in range(1, k): q = unit(q + rng.normal(0, .12, 3) + UP * .07); pts.append(pts[-1] + q * L / (k - 1))
        pts = np.array(pts); r0 = min(.42 * K['stem'], .022 * L + .02) * (1.1 - .5 * t); rr = [r0 * (1 - j / (k - 1)) ** .8 + .012 for j in range(k)]; sway = [.1 + .5 * (p[1] / h) ** 2 + .25 * j / k for j, p in enumerate(pts)]
        tube(bark[0], pts, rr, 6, sway); tube(bark[1], pts[::2], rr[::2], 4, sway[::2])
        for j in range(K['sub'] + 1):
            u = .3 + .7 * (j / K['sub']); g = u * (k - 1); b = int(min(k - 2, g)); p0 = pts[b] + (pts[b + 1] - pts[b]) * (g - b); along = unit(pts[b + 1] - pts[b])
            if j == K['sub']: ends.append((p0, along, sway[-1])); continue
            out = unit(np.cross(along, rng.normal(0, 1, 3))); dd = unit(along * .75 + out * .85 + UP * .15); LL = L * rng.uniform(.18, .36) * (1.2 - .6 * u); p1 = p0 + dd * LL
            tube(bark[0], [p0, (p0 + p1) / 2 + rng.normal(0, .03, 3) * LL, p1], [r0 * .38, r0 * .25, .01], 4, [sway[b], sway[b] + .05, sway[b] + .1])
            ends.append((p1, dd, sway[b] + .1)); ends.append(((p0 + p1) / 2, unit(dd + out * .5), sway[b] + .08))
    size = K['card']
    for i, (p, d, w) in enumerate(ends):
        for c in range(3):
            o = unit((p - mid) / half); dd = unit(d + rng.normal(0, .55, 3) + o * .35); s = unit(np.cross(dd, unit(rng.normal(0, 1, 3) + o * .5))); z = size * rng.uniform(.8, 1.25); uv = uvs[rng.integers(len(uvs))]
            card(leaf[0], p - dd * z * .25, dd, s, z, uv, crown, w, rng, True)
            if c == 0: card(leaf[1], p - dd * z * .4, dd, s, z * 1.75, uv, crown, w, rng, False)
            if c == 1 and i % 2 == 0: card(leaf[1], p - dd * z * .4, dd, s, z * 1.6, uv, crown, w, rng, False)
            if c == 0 and i % 4 == 0: card(leaf[2], p - dd * z * .9, dd, s, z * 3.1, uv, crown, w, rng, False)
    return bark, leaf


def bush(seed):
    """A clump of hedge one metre high and wide; the map stretches it."""
    rng = np.random.default_rng(seed); uvs = [c['uv'] for c in json.load(open(f'{SRC}/hedge.json'))['cards']]
    leaf = [Mesh() for _ in range(3)]; mid = np.array([0, .42, 0]); half = np.array([.56, .6, .56]); crown = (mid, half)
    for i in range(96):
        th = rng.random() * 6.28; y = rng.uniform(-.55, 1); r = np.sqrt(max(0, 1 - max(y, 0) ** 2)); o = np.array([r * np.cos(th), y, r * np.sin(th)]); p = mid + o * half * rng.uniform(.55, .82)
        d = unit(o * .7 + UP * .7 + rng.normal(0, .35, 3)); s = unit(np.cross(d, unit(o + rng.normal(0, .5, 3)) if i % 3 else rng.normal(0, 1, 3))); z = rng.uniform(.34, .52); uv = uvs[rng.integers(4)]
        card(leaf[0], p - d * z * .5, d, s, z, uv, crown, .15 * max(0, p[1]), rng, True)
        if i % 3 == 0: card(leaf[1], p - d * z * .8, d, s, z * 1.7, uv, crown, .1, rng, False)
        if i % 8 == 0: card(leaf[2], p - d * z * 1.1, d, s, z * 2.5, uv, crown, .1, rng, False)
    return leaf


def main():
    os.makedirs(OUT, exist_ok=True)
    parts = []
    for kind, n in (('oak', 4), ('poplar', 2), ('fruit', 2)):
        for v in range(n):
            bark, leaf = tree(kind, 10 + v * 7)
            for l in range(3): parts += [(f'{kind}_{v}_bark_{l}', bark[l].out()), (f'{kind}_{v}_leaf_{l}', leaf[l].out())]
            print(kind, v, 'triangles', [(len(b.ix), len(f.ix)) for b, f in zip(bark, leaf)])
    for v in range(3):
        leaf = bush(3 + v); parts += [(f'bush_{v}_leaf_{l}', leaf[l].out()) for l in range(3)]; print('bush', v, [len(f.ix) for f in leaf])
    write_glb(OUT + '/flora.glb', parts)
    for s in ('oak', 'poplar', 'fruit', 'hedge'):
        for k in 'cn': Image.open(f'{SRC}/{s}_{k}.png').save(f'{OUT}/{s}_{k}.png')
    b = os.path.dirname(SRC.rstrip('/')) + '/src/acg/Bark001'
    for f in os.listdir(b):
        if f.endswith(('.jpg', '.png')): print(f)
        if 'Color' in f: Image.open(f'{b}/{f}').convert('RGB').resize((1024, 1024)).save(OUT + '/bark_c.png')
        if 'NormalGL' in f: Image.open(f'{b}/{f}').convert('RGB').resize((1024, 1024)).save(OUT + '/bark_n.png')


main()
