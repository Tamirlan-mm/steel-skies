"""Sprays: a branchlet with its scanned leaves, photographed from above into one
quarter of an atlas (colour + coverage, normal + height). Trees are dressed with
them. Runs on Blender's python (bpy), Cycles, no light: only the surface itself.

  python sprays.py <leaf folder> <src folder> <out folder> <species> [size]
"""
import json, os, sys, math
import numpy as np
from PIL import Image
from scipy import ndimage as nd
import bpy

LEAF, SRC, OUT, KEY = sys.argv[1:5]
SIZE = int(sys.argv[5]) if len(sys.argv) > 5 else 1024
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(abs(hash(KEY)) % 1 if False else sum(ord(c) * 31 ** i for i, c in enumerate(KEY)) % (2 ** 31))
R = lambda a, b: float(rng.uniform(a, b))


# ----------------------------------------------------------------- the pieces
def lib():
    return json.load(open(LEAF + '/leaves.json'))


def pieces_ph(asset, boxes):
    """Twig pieces out of a Poly Haven twig atlas: (x0, y0, x1, y1, foot x, foot y, turn) in 1/1000."""
    b = f'{SRC}/ph/{asset}/{asset}_twig_'
    d = np.asarray(Image.open(b + 'diff_4k.jpg').convert('RGB'), np.float32) / 255
    a = np.asarray(Image.open(b + 'alpha_4k.png').convert('L'), np.float32) / 255
    n = np.asarray(Image.open(b + 'nor_gl_4k.jpg').convert('RGB'), np.float32) / 127.5 - 1
    out = []
    for x0, y0, x1, y1, fx, fy, turn in boxes:
        h, w = a.shape
        s = 1.0 * max(x1 - x0, y1 - y0) / 1000
        L = int(s * 2.4 * w)
        o = np.zeros((L, L, 7), np.float32)
        sy, ey, sx, ex = int(y0 * h / 1000), int(y1 * h / 1000), int(x0 * w / 1000), int(x1 * w / 1000)
        A = a[sy:ey, sx:ex]
        lab, k = nd.label(A > 0.4)
        # only what hangs together with the piece, not a neighbour's needle
        if k > 1:
            ar = nd.sum(A > 0.4, lab, range(1, k + 1)); big = int(np.argmax(ar)) + 1
            near = nd.binary_dilation(lab == big, iterations=14)
            A = A * near
        i = nd.distance_transform_edt(A < 0.5, return_distances=False, return_indices=True)
        C = d[sy:ey, sx:ex][i[0], i[1]]
        N = n[sy:ey, sx:ex]
        oy, ox = L // 2 - (int(fy * h / 1000) - sy), L // 2 - (int(fx * w / 1000) - sx)
        o[oy:oy + ey - sy, ox:ox + ex - sx] = np.dstack([C, A, N])
        if turn:
            o = nd.rotate(o, turn, reshape=False, order=1, axes=(1, 0))
            c, q = math.cos(math.radians(turn)), math.sin(math.radians(turn))
            nx, ny = o[..., 4] * c - o[..., 5] * q, o[..., 4] * q + o[..., 5] * c
            o[..., 4], o[..., 5] = nx, ny
        # the foot is now the centre; keep the square above it
        half = L // 2
        o = o[0:half, half // 2:half // 2 + half]
        ys = np.where(o[..., 3].max(1) > 0.4)[0]
        top = max(0, ys.min() - 4) if len(ys) else 0
        q = half - top
        o = o[top:, max(0, half // 2 - q // 2):max(0, half // 2 - q // 2) + q]
        out.append((o, q / w))   # length in the atlas' own units (1 = 1000/1000)
    return out


def atlas(pics):
    """pics: [(rgb01, a, normal -1..1)] squares -> one picture, uv rects"""
    n = math.ceil(math.sqrt(len(pics)))
    T = 512
    C = np.zeros((n * T, n * T, 4), np.float32); N = np.zeros((n * T, n * T, 3), np.float32); N[..., 2] = 1
    rect = []
    for k, (c, a, nr) in enumerate(pics):
        y, x = (k // n) * T, (k % n) * T
        i = nd.distance_transform_edt(a < 0.5, return_distances=False, return_indices=True)
        c = c[i[0], i[1]]
        rs = lambda im: np.asarray(Image.fromarray((im.clip(0, 1) * 255).astype(np.uint8)).resize((T, T), Image.LANCZOS), np.float32) / 255
        C[y:y + T, x:x + T, :3] = rs(c); C[y:y + T, x:x + T, 3] = rs(a)
        N[y:y + T, x:x + T] = rs(nr * 0.5 + 0.5) * 2 - 1
        rect.append((x / (n * T), 1 - (y + T) / (n * T), 1 / n))
    return C, N, rect


# ------------------------------------------------------------------ the shape
class Mesh:
    def __init__(s): s.v, s.f, s.uv, s.t = [], [], [], []

    def grid(s, P, rect, tint, flip=False):
        """P: (rows, cols, 3), v runs up the rows"""
        r, c = P.shape[:2]
        b = len(s.v)
        x, y, w = rect
        e = 0.004 * w
        for i in range(r):
            for j in range(c):
                s.v.append(P[i, j])
                u = j / (c - 1)
                if flip: u = 1 - u
                s.uv.append((x + e + u * (w - 2 * e), y + e + i / (r - 1) * (w - 2 * e)))
                s.t.append(tint)
        for i in range(r - 1):
            for j in range(c - 1):
                a = b + i * c + j
                s.f.append((a, a + 1, a + c + 1, a + c))


def unit(v): return v / max(1e-9, np.linalg.norm(v))


def leaf(m, p, d, n, L, rect, tint, wide=1.0, fold=0.18, curl=0.25):
    """p foot, d to the tip, n up side"""
    d = unit(d); n = unit(n - d * np.dot(n, d)); s = np.cross(d, n)
    rows, cols = 6, 5
    P = np.zeros((rows, cols, 3))
    for i in range(rows):
        t = i / (rows - 1)
        drop = -curl * t * t * L
        for j in range(cols):
            u = (j / (cols - 1) - 0.5) * wide
            P[i, j] = p + d * (t * L * (1 - 0.1 * curl)) + s * (u * L) + n * (drop + abs(u) * fold * L * math.sin(math.pi * min(1, t * 1.1 + 0.05)))
    m.grid(P, rect, tint, rng.random() < 0.5)


def stem(m, pts, r0, r1, tint):
    pts = [np.asarray(p, float) for p in pts]
    n = 6
    b = len(m.v)
    for i, p in enumerate(pts):
        d = unit(pts[min(i + 1, len(pts) - 1)] - pts[max(0, i - 1)])
        a = unit(np.cross(d, [0, 0, 1.0]) if abs(d[2]) < 0.95 else np.array([1.0, 0, 0])); c = np.cross(d, a)
        r = r0 + (r1 - r0) * i / (len(pts) - 1)
        for k in range(n):
            an = 2 * math.pi * k / n
            m.v.append(p + (a * math.cos(an) + c * math.sin(an)) * r); m.uv.append((k / n, i * 0.3)); m.t.append(tint)
    for i in range(len(pts) - 1):
        for k in range(n):
            q = (k + 1) % n
            m.f.append((b + i * n + k, b + i * n + q, b + (i + 1) * n + q, b + (i + 1) * n + k))


def curve(p, d, L, n, bend=0.25, up=0.0, zz=0.0):
    """a twig: starts at p along d, wanders in the plane of the spray"""
    pts = [np.asarray(p, float)]
    d = unit(np.asarray(d, float))
    w = R(-1, 1) * bend / n * 2
    for i in range(n):
        a = w + R(-1, 1) * bend / n
        c, s = math.cos(a), math.sin(a)
        d = unit(np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c, d[2] + zz / n]))
        d = unit(d + np.array([0, up / n, 0]))
        pts.append(pts[-1] + d * (L / n))
    return pts


def at(pts, t):
    k = t * (len(pts) - 1); i = min(int(k), len(pts) - 2); f = k - i
    return pts[i] * (1 - f) + pts[i + 1] * f, unit(pts[i + 1] - pts[i])


def side(d, ang, s):
    c, q = math.cos(ang * s), math.sin(ang * s)
    return np.array([d[0] * c - d[1] * q, d[0] * q + d[1] * c, d[2]])


def tilt(sig):
    """a leaf's upper side: to the sky (the camera), give or take"""
    return unit(np.array([rng.normal(0, sig), rng.normal(0, sig), 1.0]))


def shade(z):  # the lower leaf of the spray sees less sky
    return float(np.clip(0.80 + z * 2.2, 0.55, 1.0)) * R(0.86, 1.1)


# --- broadleaf: main twig, side twigs, leaves along them ---------------------
def broad(L, S, cfg):
    g = lambda k, d: cfg.get(k, d)
    n = cfg['rects']
    main = curve((0, 0, 0), (R(-.1, .1), 1, 0), cfg['len'], 8, g('bend', .35))
    stem(S, main, g('r', .006), .0018, 1)
    ns = g('sides', 9); sg = 1 if R(0, 1) < .5 else -1
    twigs = [(main, g('main0', .45), g('mainleaves', 10))]
    for i in range(ns):
        t = g('t0', .08) + (g('t1', .92) - g('t0', .08)) * (i + R(-.25, .25)) / max(1, ns - 1)
        t = min(max(t, .03), .97)
        p, d = at(main, t); sg = -sg
        ln = cfg['side'] * (1 - g('taper', .55) * t) * R(.75, 1.15)
        z = R(-.35, .35)
        tw = curve(p, side(d, math.radians(R(*g('ang', (38, 66)))), sg) + np.array([0, 0, z]), ln, 5, g('bend', .35), g('droop', 0), 0)
        stem(S, tw, g('r', .006) * .5, .0012, 1)
        twigs.append((tw, g('from', .15), g('leaves', 9)))
    for tw, t0, k in twigs:
        k = max(2, int(round(k * R(.8, 1.2)))); sg = 1
        for i in range(k + 1):
            u = (i + R(-.3, .3)) / k
            t = t0 + (1 - t0) * min(1, max(0, u)) ** g('cluster', .8)
            p, d = at(tw, min(t, .999)); sg = -sg
            a = math.radians(R(*g('leafang', (30, 75)))) * (0.25 if i == k else 1)
            kind = n[int(rng.integers(len(n)))]
            ln = cfg['leaf'] * R(.7, 1.15) * (1 - .25 * (t < .4))
            up = tilt(g('tilt', .45))
            dd = side(d, a, sg) + np.array([0, 0, R(-.45, .2)])
            pp = p + np.array([0, 0, R(-.01, .015)])
            pet = g('petiole', .12) * ln
            q = pp + unit(dd) * pet
            stem(S, [pp, q], .0009, .0008, 1.3)
            leaf(L, q, dd, up, ln, kind, (shade(q[2] + R(-.02, .03)), R(0, 1), 0), g('wide', 1), g('fold', .22), R(.05, .45))


# --- conifers: shoots scanned whole, laid along the branch ---------------------
def conifer(L, S, cfg):
    g = lambda k, d: cfg.get(k, d)
    main = curve((0, 0, 0), (R(-.05, .05), 1, 0), cfg['len'], 8, g('bend', .15))
    stem(S, main, g('r', .008), .002, .9)
    big, small = cfg['big'], cfg['small']
    def shoot(p, d, piece, sc, up):
        rect, ln = piece
        leaf(L, p, d, up, ln * sc, rect, (shade(p[2]), R(0, 1), 0), 1.0, R(-.12, .12), R(-.05, .25))
    ns = g('sides', 14); sg = 1
    for i in range(ns):
        t = g('t0', .05) + (.95 - g('t0', .05)) * i / (ns - 1)
        p, d = at(main, t); sg = -sg
        ln = cfg['side'] * (1 - g('taper', .6) * t) * R(.8, 1.15) * (0.55 + .45 * min(1, t / .15))
        tw = curve(p, side(d, math.radians(R(*g('ang', (42, 62)))), sg) + np.array([0, 0, R(-.25, .15)]), ln, 5, .2)
        stem(S, tw, .0035, .0015, .9)
        k = max(1, int(round(ln / g('step', .13))))
        for j in range(k):
            q, e = at(tw, (j + R(0, .4)) / k)
            s2 = 1 if j % 2 else -1
            shoot(q + np.array([0, 0, R(-.02, .02)]), side(e, math.radians(R(5, g('sang', 30))), s2) + np.array([0, 0, R(-.2, .1)]), small[int(rng.integers(len(small)))] if j < k - 1 and R(0, 1) < .45 else big[int(rng.integers(len(big)))], R(.75, 1.05) * g('sc', 1), tilt(.25))
        q, e = at(tw, .97)
        shoot(q, e, big[int(rng.integers(len(big)))], R(.8, 1.05) * g('sc', 1), tilt(.2))
    for j in range(g('along', 6)):
        q, e = at(main, (j + .5) / g('along', 6))
        shoot(q + np.array([0, 0, .02]), side(e, math.radians(R(-14, 14)), 1), big[int(rng.integers(len(big)))], R(.7, .95) * g('sc', 1), tilt(.2))
    q, e = at(main, .96)
    shoot(q, e, big[0], 1.0 * g('sc', 1), tilt(.1))


# --- bare twigs of winter -------------------------------------------------------
def bare(L, S, cfg):
    def go(p, d, ln, r, lev):
        tw = curve(p, d, ln, 6, .5)
        stem(S, tw, r, r * .45, R(.8, 1.1))
        if lev == 0: return
        k = cfg['kids'][-lev]; sg = 1 if R(0, 1) < .5 else -1
        for i in range(k):
            t = .12 + .86 * (i + R(0, .6)) / k
            q, e = at(tw, min(t, .98)); sg = -sg
            go(q, side(e, math.radians(R(22, 52)), sg) + np.array([0, 0, R(-.3, .3)]), ln * R(.32, .6) * (1.05 - .5 * t), max(r * .5, .0011), lev - 1)
    go((0, 0, 0), (0, 1, 0), cfg['len'], cfg['r'], len(cfg['kids']))


# --- a date palm's frond: the card is a strip, foot down --------------------------
def frond(L, S, cfg):
    H = 4.0
    stem(S, [(0, 0, 0), (0, H * .5, 0), (0, H * .985, 0)], .032, .004, 1.5)
    k = 66
    dry = cfg.get('dry', 0)
    for i in range(k):
        t = .16 + .84 * i / (k - 1)
        ln = .43 * (math.sin(math.pi * min(1, .22 + t * .78)) ** .55) * R(.85, 1.08) + .05
        for sg in (-1, 1):
            if R(0, 1) < cfg.get('gap', .04): continue
            a = math.radians((62 - 38 * t + R(-9, 9)) * (1 if not dry else R(.5, 1.1)))
            d = np.array([sg * math.sin(a), math.cos(a), R(-.1, .25)])
            p = np.array([0, H * t * .985, R(0, .012)])
            w = R(.022, .034)
            d = unit(d); s = np.cross(d, [0, 0, 1.0])
            P = np.zeros((6, 3, 3))
            for r in range(6):
                q = r / 5; ww = w * (math.sin(math.pi * min(1, .12 + q * .88)) ** .6 if r < 5 else .05)
                for j in range(3):
                    P[r, j] = p + d * (q * ln) + s * ((j - 1) * .5 * ww) + np.array([0, 0, (.25 * w if j != 1 else 0) - cfg.get('hang', .06) * q * q * ln])
            L.grid(P, cfg['rects'][int(rng.integers(len(cfg['rects'])))], (R(.72, 1.08), R(0, 1), 0))


# ---------------------------------------------------------------------- species
def species():
    """-> list of (generator, cfg, frame width m), pictures, leaf colour, stem colour (sRGB)"""
    B = lib()
    pics, rects = [], {}
    def use(k, idx=None):
        out = []
        for j, l in enumerate(B[k]['leaves']):
            if idx is not None and j not in idx: continue
            im = np.asarray(Image.open(f"{LEAF}/{l['f']}.png"), np.float32) / 255
            nr = np.asarray(Image.open(f"{LEAF}/{l['f']}_n.png"), np.float32) / 127.5 - 1
            pics.append((im[..., :3], im[..., 3], nr)); out.append(len(pics) - 1)
        return out
    def ph(asset, boxes):
        out = []
        for o, ln in pieces_ph(asset, boxes):
            o = np.stack([np.asarray(Image.fromarray(o[..., c]).resize((512, 512), Image.LANCZOS)) for c in range(7)], -1)
            pics.append((o[..., :3], o[..., 3], o[..., 4:7])); out.append((len(pics) - 1, ln))
        return out
    FIR = [(305, 400, 640, 776, 484, 773, 0), (635, 452, 958, 830, 789, 828, 0), (652, 40, 938, 370, 808, 368, 0), (190, 45, 430, 312, 305, 310, 0)]
    FIRS = [(540, 95, 590, 228, 558, 228, 0), (497, 258, 632, 400, 540, 398, 0), (388, 287, 461, 380, 433, 378, 0)]
    K = KEY
    twig = (.30, .24, .19)
    if K == 'oak':
        r = use('oak'); a = dict(rects=r, len=.84, side=.46, sides=14, leaves=15, mainleaves=20, leaf=.122, cluster=.66, bend=.4, petiole=.05, tilt=.36)
        return [(broad, a, 1.22)] * 2 + [(broad, {**a, 'sides': 15, 'ang': (45, 80)}, 1.22), (broad, {**a, 'len': .74, 'sides': 12, 'leaves': 17}, 1.16)], pics, (.36, .45, .19), twig
    if K == 'beech':
        r = use('beech'); a = dict(rects=r, len=.92, side=.5, sides=16, leaves=16, mainleaves=20, leaf=.092, cluster=1, bend=.25, tilt=.28, leafang=(35, 60), petiole=.1)
        return [(broad, a, 1.2)] * 3 + [(broad, {**a, 'ang': (50, 78)}, 1.2)], pics, (.30, .43, .18), twig
    if K == 'poplar':
        r = use('poplar') + use('birch', [1]); a = dict(rects=r[:1] * 3 + r[1:], len=.84, side=.36, sides=17, leaves=14, mainleaves=22, leaf=.082, cluster=1, bend=.2, ang=(24, 48), tilt=.55, leafang=(30, 85), petiole=.5, wide=1.08)
        return [(broad, a, 1.06)] * 4, pics, (.31, .43, .21), (.42, .38, .30)
    if K == 'birch':
        r = use('birch'); a = dict(rects=[r[1], r[1], r[0]], len=.88, side=.44, sides=20, leaves=20, mainleaves=26, leaf=.058, cluster=1, bend=.35, ang=(22, 52), droop=.3, tilt=.5, petiole=.35, r=.004)
        return [(broad, a, 1.1)] * 4, pics, (.34, .46, .20), (.33, .20, .16)
    if K == 'fruit':
        r = use('elm'); a = dict(rects=r, len=.58, side=.32, sides=13, leaves=13, mainleaves=17, leaf=.082, cluster=.75, bend=.4, tilt=.42, petiole=.25, wide=1.25)
        return [(broad, a, .86)] * 4, pics, (.33, .44, .21), (.34, .30, .26)
    if K == 'hedge':
        o = use('oak', [0, 3, 4]); h = use('hazel', [0, 1, 3, 5]); e = use('elm', [1, 4]); hb = use('hornbeam')
        haw = dict(rects=o, len=.56, side=.31, sides=19, leaves=17, mainleaves=26, leaf=.056, cluster=.9, bend=.45, tilt=.42, petiole=.2)
        haz = dict(rects=h, len=.62, side=.36, sides=12, leaves=9, mainleaves=13, leaf=.102, cluster=1, bend=.3, tilt=.4, petiole=.15)
        return [(broad, haw, .8), (broad, {**haw, 'sides': 21}, .8), (broad, haz, .86), (broad, {**haz, 'rects': e + hb, 'leaf': .08, 'sides': 14, 'leaves': 11, 'wide': 1.2}, .84)], pics, (.32, .43, .19), (.33, .28, .23)
    if K == 'spruce':
        b, s = ph('fir_tree_01', FIR), ph('fir_tree_01', FIRS)
        a = dict(big=b, small=s, len=.95, side=.46, sides=15, sc=.62, step=.1, bend=.12)
        return [(conifer, a, 1.2)] * 3 + [(conifer, {**a, 'side': .36, 'ang': (30, 48)}, 1.12)], pics, (.22, .32, .17), (.36, .25, .17)
    if K == 'pine':
        b = ph('pine_tree_01', [(35, 40, 222, 443, 135, 440, 0)]) + ph('pine_tree_01', [(650, 340, 945, 522, 655, 474, 82)])
        a = dict(big=b, small=b, len=.62, side=.34, sides=9, sc=.62, step=.16, bend=.4, ang=(30, 58), sang=40, along=3)
        return [(conifer, a, .95)] * 4, pics, (.29, .37, .23), (.45, .29, .19)
    if K == 'scrub':
        s = ph('fir_tree_01', FIRS[:1]); q = use('sprig')
        tam = dict(big=s, small=s, len=.6, side=.34, sides=17, sc=.52, step=.05, bend=.45, ang=(18, 42), sang=34, r=.004, along=8)
        salt = dict(rects=q, len=.5, side=.28, sides=16, leaves=9, mainleaves=13, leaf=.08, cluster=.9, bend=.6, tilt=.6, petiole=0, leafang=(15, 50))
        return [(conifer, tam, .8), (conifer, {**tam, 'ang': (24, 50)}, .8), (broad, salt, .72), (broad, {**salt, 'sides': 15}, .72)], pics, (.40, .42, .29), (.42, .33, .25)
    if K == 'bare':
        use('oak', [0])
        a = dict(len=.95, r=.0055, kids=(10, 7, 4)); 
        return [(bare, a, 1.1), (bare, {**a, 'kids': (12, 7, 3)}, 1.1), (bare, {**a, 'len': .8, 'kids': (9, 6, 4)}, 1.0), (bare, {**a, 'kids': (11, 8, 3)}, 1.1)], pics, (.3, .3, .3), (.27, .19, .16)
    if K == 'palm':
        r = use('slim', [2, 3])
        a = dict(rects=r)
        return [(frond, a, 1.0), (frond, {**a, 'gap': .1}, 1.0), (frond, {**a, 'gap': .05, 'hang': .3}, 1.0), (frond, {**a, 'dry': 1, 'gap': .22, 'hang': .6}, 1.0)], pics, (.37, .42, .27), (.50, .46, .30)
    raise SystemExit('no such species ' + K)


# ------------------------------------------------------------------------ render
def image(name, arr, raw=True):
    h, w = arr.shape[:2]
    im = bpy.data.images.new(name, w, h, alpha=True, float_buffer=True)
    im.colorspace_settings.name = 'Non-Color'
    px = np.ones((h, w, 4), np.float32); px[..., :arr.shape[2]] = arr
    im.pixels.foreach_set(px[::-1].ravel()); im.pack() if False else None
    im.update()
    return im


def build(L, S, Cimg, Nimg, stemcol):
    for o in list(bpy.data.objects):
        if o.type == 'MESH': bpy.data.objects.remove(o)
    obs = []
    for nm, m in (('leaf', L), ('stem', S)):
        if not m.v: continue
        me = bpy.data.meshes.new(nm)
        me.from_pydata([tuple(map(float, v)) for v in m.v], [], m.f)
        uv = me.uv_layers.new(name='uv')
        vi = np.zeros(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', vi)
        uv.data.foreach_set('uv', np.asarray(m.uv, np.float32)[vi].ravel())
        t = np.asarray([(x if isinstance(x, tuple) else (x, .5, 0)) + (1,) for x in m.t], np.float32)
        at_ = me.color_attributes.new('tint', 'FLOAT_COLOR', 'POINT'); at_.data.foreach_set('color', t.ravel())
        me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
        o = bpy.data.objects.new(nm, me); bpy.context.collection.objects.link(o); obs.append(o)
    return obs


def material(kind, what, Cimg, Nimg, stemcol, height):
    m = bpy.data.materials.new(kind + what); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; n.clear()
    out = n.new('ShaderNodeOutputMaterial'); em = n.new('ShaderNodeEmission')
    alpha = None
    if kind == 'leaf':
        c = n.new('ShaderNodeTexImage'); c.image = Cimg; c.interpolation = 'Cubic'; alpha = c.outputs['Alpha']
    if what == 'c':
        tn = n.new('ShaderNodeVertexColor'); tn.layer_name = 'tint'; sp = n.new('ShaderNodeSeparateColor'); l.new(tn.outputs[0], sp.inputs[0])
        mul = n.new('ShaderNodeVectorMath'); mul.operation = 'SCALE'; l.new(sp.outputs[0], mul.inputs['Scale'])
        if kind == 'leaf':
            # leaf to leaf: a little yellower or bluer
            hue = n.new('ShaderNodeHueSaturation'); mr = n.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .478; mr.inputs['To Max'].default_value = .512
            l.new(sp.outputs[1], mr.inputs[0]); l.new(mr.outputs[0], hue.inputs['Hue']); l.new(c.outputs['Color'], hue.inputs['Color']); l.new(hue.outputs[0], mul.inputs[0])
        else: mul.inputs[0].default_value = stemcol
        l.new(mul.outputs[0], em.inputs[0])
    else:
        g = n.new('ShaderNodeNewGeometry')
        if kind == 'leaf':
            t = n.new('ShaderNodeTexImage'); t.image = Nimg; nm = n.new('ShaderNodeNormalMap'); nm.uv_map = 'uv'; nm.inputs[0].default_value = 1.2
            l.new(t.outputs[0], nm.inputs[1]); N = nm.outputs[0]
        else: N = g.outputs['Normal']
        # Cycles hands the normal already turned to the viewer
        s = n.new('ShaderNodeSeparateXYZ'); l.new(N, s.inputs[0])
        pz = n.new('ShaderNodeSeparateXYZ'); l.new(g.outputs['Position'], pz.inputs[0])
        cb = n.new('ShaderNodeCombineColor')
        for i in range(2):
            a = n.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = .5; a.inputs[2].default_value = .5; l.new(s.outputs[i], a.inputs[0]); l.new(a.outputs[0], cb.inputs[i])
        z = n.new('ShaderNodeMapRange'); z.inputs['From Min'].default_value = -height; z.inputs['From Max'].default_value = height; l.new(pz.outputs[2], z.inputs[0]); l.new(z.outputs[0], cb.inputs[2])
        l.new(cb.outputs[0], em.inputs[0])
    if alpha is not None:
        tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader')
        th = n.new('ShaderNodeMath'); th.operation = 'GREATER_THAN'; th.inputs[1].default_value = .5; l.new(alpha, th.inputs[0])
        l.new(th.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(em.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], out.inputs[0])
    else: l.new(em.outputs[0], out.inputs[0])
    return m


def main():
    for o in list(bpy.data.objects): bpy.data.objects.remove(o)
    todo, pics, col, stemcol = species()
    # bring every scan to the living leaf's colour: same mean, its own detail
    norm = []
    for c, a, nr in pics:
        w = a > .5; mean = c[w].mean(0)
        t = np.asarray(col)
        norm.append(((t * (c / mean) ** .85).clip(0, 1), a, nr))
    C, N, rect = atlas(norm)
    conv = lambda x: (rect[x[0]], x[1]) if isinstance(x, tuple) else rect[x]
    ci = image('C', C); ni = image('N', N * .5 + .5)
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 24; sc.cycles.use_denoising = False
    sc.cycles.transparent_max_bounces = 64; sc.cycles.max_bounces = 0; sc.cycles.pixel_filter_type = 'BOX' if False else 'BLACKMAN_HARRIS'
    sc.render.film_transparent = True; sc.view_settings.view_transform = 'Raw'; sc.display_settings.display_device = 'sRGB'
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGBA'; sc.render.image_settings.color_depth = '8'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('THREADS', '4'))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); bpy.context.collection.objects.link(cam); sc.camera = cam
    cam.data.type = 'ORTHO'; cam.location = (0, 0, 5)
    palm = KEY == 'palm'
    rx, ry = (SIZE // 2, SIZE * 2) if palm else (SIZE, SIZE)
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = rx, ry, 100
    outC = Image.new('RGBA', (2 * SIZE, 2 * SIZE)); outN = Image.new('RGB', (2 * SIZE, 2 * SIZE))
    meta = {'cards': []}
    for k, (gen, cfg, W) in enumerate(todo):
        L, S = Mesh(), Mesh()
        cfg = {a: ([conv(x) for x in b] if a in ('rects', 'big', 'small') else b) for a, b in cfg.items()}
        gen(L, S, cfg)
        if not palm:  # stand it upright: its middle over its foot
            for _ in range(2):
                mid = np.asarray(L.v or S.v).mean(0); an = math.atan2(mid[0], mid[1]); ca, sa = math.cos(an), math.sin(an)
                for m in (L, S): m.v = [np.array([v[0] * ca - v[1] * sa, v[0] * sa + v[1] * ca, v[2]]) for v in m.v]
        obs = build(L, S, ci, ni, stemcol)
        z = max(.02, float(np.percentile(np.abs(np.asarray(L.v or S.v)[:, 2]), 97)))
        # frame: foot at the bottom centre
        if palm: cam.data.ortho_scale = 4.0; cam.location = (0, 2.0, 5); W, H = 1.0, 4.0
        else:
            v = np.asarray(L.v + S.v); top = float(np.percentile(v[:, 1], 99.6)); wide = float(np.percentile(np.abs(v[:, 0]), 99.4)) * 2
            W = H = max(top + .02, wide); cam.data.ortho_scale = W; cam.location = (0, W / 2 - .01, 5)
        res = {}
        for what in ('c', 'n'):
            for o in obs:
                o.data.materials.clear(); o.data.materials.append(material(o.name.split('.')[0], what, ci, ni, stemcol, z))
            sc.render.filepath = f'{OUT}/_{KEY}_{what}.png'
            bpy.ops.render.render(write_still=True)
            res[what] = np.asarray(Image.open(sc.render.filepath), np.float32) / 255
        a = res['c'][..., 3]
        i = nd.distance_transform_edt(a < .35, return_distances=False, return_indices=True)
        c = res['c'][..., :3][i[0], i[1]]; nn = res['n'][..., :3][i[0], i[1]]
        # under the empty part the mean colour, so far mips do not darken
        far = nd.distance_transform_edt(a < .35); f = np.clip((far - 12) / 40, 0, 1)[..., None]
        m = c[a > .5].mean(0); c = c * (1 - f) + m * f; nn = nn * (1 - f) + np.array([.5, .5, .5]) * f
        px, py = ((k * rx, 0) if palm else ((k % 2) * SIZE, (k // 2) * SIZE))
        outC.paste(Image.fromarray((np.dstack([c, a]).clip(0, 1) * 255 + .5).astype(np.uint8)), (px, py))
        outN.paste(Image.fromarray((nn.clip(0, 1) * 255 + .5).astype(np.uint8)), (px, py))
        T = 2 * SIZE
        meta['cards'].append({'uv': [px / T, 1 - (py + ry) / T, (px + rx) / T, 1 - py / T], 'w': W, 'h': H, 'cover': float((a > .5).mean()), 'z': z})
        print(KEY, k, 'leaves', len(L.f) // 20, 'cover %.2f' % (a > .5).mean(), 'size %.2f' % W, flush=True)
    outC.save(f'{OUT}/{KEY}_c.png'); outN.save(f'{OUT}/{KEY}_n.png'); json.dump(meta, open(f'{OUT}/{KEY}.json', 'w'), indent=1)
    for w in 'cn': os.remove(f'{OUT}/_{KEY}_{w}.png')


main()
