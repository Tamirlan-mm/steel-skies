"""The baking painter (snap.c) for Python: heaps of triangles in, pictures of them out."""
import ctypes, os, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.exists(HERE + '/libsnap.so') or os.path.getmtime(HERE + '/libsnap.so') < os.path.getmtime(HERE + '/snap.c'):
    subprocess.check_call(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-w', '-shared', '-fPIC', HERE + '/snap.c', '-o', HERE + '/libsnap.so', '-lm'])
LIB = ctypes.CDLL(HERE + '/libsnap.so')


class CTex(ctypes.Structure):
    _fields_ = [('w', ctypes.c_int), ('h', ctypes.c_int), ('c', ctypes.c_void_p), ('n', ctypes.c_void_p)]


unit = lambda v: v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))


class Pic:
    """A picture on a surface with all its smaller sizes. c: RGBA uint8, n: RGB uint8 or None."""
    def __init__(s, c, n=None, repeat=False, own=0.0):
        s.repeat, s.own, s.levels = repeat, own, []
        c = np.asarray(c, np.float32); n = None if n is None else np.asarray(n, np.float32)
        while True:
            s.levels.append((np.ascontiguousarray(c.round().clip(0, 255).astype(np.uint8)), None if n is None else np.ascontiguousarray(n.round().clip(0, 255).astype(np.uint8))))
            h, w = c.shape[:2]
            if min(h, w) < 4 or h % 2 or w % 2: break
            a = c[..., 3:4] + 1e-3; q = lambda x: x.reshape(h // 2, 2, w // 2, 2, -1).mean((1, 3))
            A = q(a); c = np.concatenate([q(c[..., :3] * a) / A, q(c[..., 3:4])], 2)
            if n is not None: n = q(n * a) / A


class Geo:
    """Triangles with everything the painter wants; also what the game's meshes are made of."""
    def __init__(s): s.P, s.N, s.UV, s.C, s.T, s.M, s.n = [], [], [], [], [], [], 0
    def add(s, P, N, UV, C, T, mat=-1):
        P = np.asarray(P, np.float32).reshape(-1, 3); k = len(P); T = np.asarray(T, np.int32).reshape(-1, 3)
        N = np.broadcast_to(np.asarray(N, np.float32), (k, 3)); UV = np.zeros((k, 2), np.float32) if UV is None else np.asarray(UV, np.float32)
        C = np.asarray(C, np.float32); C = np.broadcast_to(C if C.shape[-1] == 4 else np.concatenate([C, np.ones(C.shape[:-1] + (1,), np.float32)], -1), (k, 4))
        s.P.append(P); s.N.append(N); s.UV.append(UV); s.C.append(C); s.T.append(T + s.n); s.M.append(np.full(len(T), mat, np.int32)); s.n += k
    def join(s, g, R=None, at=(0, 0, 0), scale=1.0, mats=None):
        if not g.n: return
        P, N, UV, C, T, M = g.flat()
        if R is not None: P, N = P @ R.T, N @ R.T
        s.P.append((P * scale + np.asarray(at)).astype(np.float32)); s.N.append(N.astype(np.float32)); s.UV.append(UV); s.C.append(C); s.T.append(T + s.n); s.M.append(M if mats is None else np.asarray(mats)[M]); s.n += len(P)
    def flat(s):
        if len(s.P) != 1: s.P, s.N, s.UV, s.C, s.T, s.M = ([np.concatenate(x).astype(t)] if x else [np.zeros((0, d), t)] for x, d, t in ((s.P, 3, 'f4'), (s.N, 3, 'f4'), (s.UV, 2, 'f4'), (s.C, 4, 'f4'), (s.T, 3, 'i4'), (s.M, 1, 'i4')))
        return s.P[0], s.N[0], s.UV[0], s.C[0], s.T[0], s.M[0].reshape(-1)
    @property
    def tris(s): return sum(len(t) for t in s.T)


def turn(az, el=0.0):
    """World to the eye's axes (x right, y up, z to the eye); the eye stands at `az` (0: on +z, pi/2: on +x), `el` above."""
    ca, sa, ce, se = np.cos(az), np.sin(az), np.cos(el), np.sin(el)
    f = np.array([sa * ce, se, ca * ce]); r = np.array([ca, 0, -sa]); u = np.cross(f, r)
    return np.stack([r, u, f])


def _c(a, t): return a.ctypes.data_as(ctypes.POINTER(t))
F, I = ctypes.c_float, ctypes.c_int


def raw(P, N, UV, C, T, M, pics, W, H, cut=.5, seed=0, depth_only=False):
    """P already in the picture's points (y down, z to the eye)."""
    P, N, UV, C, T, M = (np.ascontiguousarray(x, t) for x, t in ((P, 'f4'), (N, 'f4'), (UV, 'f4'), (C, 'f4'), (T, 'i4'), (M, 'i4')))
    Z = np.full((H, W), -1e9, 'f4'); oC = oN = oE = None
    if not depth_only: oC, oN, oE = np.zeros((H, W, 4), 'f4'), np.zeros((H, W, 3), 'f4'), np.zeros((H, W), 'f4')
    lev = [l for p in pics for l in p.levels]; tx = (CTex * max(1, len(lev)))()
    for i, (c, n) in enumerate(lev): tx[i] = CTex(c.shape[1], c.shape[0], c.ctypes.data, None if n is None else n.ctypes.data)
    k = max(1, len(pics)); first, cnt, rep, own = (np.zeros(k, t) for t in ('i4', 'i4', 'i4', 'f4')); q = 0
    for i, p in enumerate(pics): first[i], cnt[i], rep[i], own[i] = q, len(p.levels), p.repeat, p.own; q += len(p.levels)
    LIB.paint(I(W), I(H), I(len(T)), _c(P, F), _c(N, F), _c(UV, F), _c(C, F), _c(T, I), _c(M, I), I(len(pics)), tx, _c(first, I), _c(cnt, I), _c(rep, I), _c(own, F), F(cut), I(seed), _c(Z, F), oC is not None and _c(oC, F) or None, oN is not None and _c(oN, F) or None, oE is not None and _c(oE, F) or None)
    return Z, oC, oN, oE


def shot(g, pics, box, size, az=0.0, el=0.0, ss=4, cut=.5):
    """box: (x0, y0, x1, y1) in the eye's axes, metres; size: (w, h) -> colour (rgb not multiplied, cover), normal, depth in metres, extra"""
    P, N, UV, C, T, M = g.flat(); R = turn(az, el); p = P @ R.T; n = N @ R.T; w, h = size; W, H = w * ss, h * ss
    kx, ky = W / (box[2] - box[0]), H / (box[3] - box[1])
    q = np.stack([(p[:, 0] - box[0]) * kx, (box[3] - p[:, 1]) * ky, p[:, 2] * (kx + ky) / 2], 1)
    Z, c, nn, e = raw(q, n * [1, -1, 1], UV, C, T, M, pics, W, H, cut)
    a = c[..., 3]; m = lambda x: x.reshape(h, ss, w, ss, -1).mean((1, 3)); A = m(a); D = np.maximum(A, 1e-6)
    z = np.where(a > 0, Z / ((kx + ky) / 2), 0)
    n1 = m(nn * a[..., None]); n1 = n1 / np.maximum(1e-6, np.linalg.norm(n1, axis=2, keepdims=True)); n1[A[..., 0] <= 0] = (0, 0, 1)
    return dict(c=m(c[..., :3] * a[..., None]) / D, a=A[..., 0], n=n1, z=(m(z * a) / D)[..., 0], e=(m(e * a) / D)[..., 0])


def sky(g, pics, Q, dirs=40, res=512, bias=.1, soft=.4, seed=1, down=.25, normals=None):
    """The share of the sky each point of Q sees through the heap (leaves let some through)."""
    P, N, UV, C, T, M = g.flat(); out = np.zeros(len(Q), 'f4'); tot = 0.; i = np.arange(dirs) + .5
    y = 1 - (1 + down) * i / dirs; ph = i * 2.399963
    for k in range(dirs):
        d = np.array([np.sqrt(max(0, 1 - y[k] ** 2)) * np.cos(ph[k]), y[k], np.sqrt(max(0, 1 - y[k] ** 2)) * np.sin(ph[k])]); r = np.cross([.3, .2, .93] if abs(d[1]) > .9 else [0, 1, 0], d); r /= np.linalg.norm(r); R = np.stack([r, np.cross(d, r), d])
        p = P @ R.T; lo, hi = p.min(0), p.max(0); s = (res - 4) / max(hi[0] - lo[0], hi[1] - lo[1], 1e-6)
        tr = lambda x: np.ascontiguousarray(np.stack([(x[:, 0] - lo[0]) * s + 2, (hi[1] - x[:, 1]) * s + 2, x[:, 2] * s], 1), 'f4')
        Z, *_ = raw(tr(p), N, UV, C, T, M, pics, res, res, depth_only=True)
        w = .35 + .65 * max(0, d[1]); q = tr(Q @ R.T); tot += w
        LIB.see(I(res), I(res), _c(Z, F), I(len(Q)), _c(q, F), F(bias * s), F(soft * s), F(w), _c(out, F))
    return out / tot


def bleed(c, a, lim=.35, far=24):
    """Colour under the empty part: the nearest covered point, then the mean, so small sizes keep the hue."""
    from scipy import ndimage as nd
    if not (a > lim).any(): lim = a.max() * .5
    d, i = nd.distance_transform_edt(a <= lim, return_indices=True); o = c[i[0], i[1]]; f = np.clip((d - 6) / far, 0, 1)[..., None]
    return o * (1 - f) + c[a > lim].mean(0) * f


def png(p, x): Image.fromarray((np.asarray(x).clip(0, 1) * 255 + .5).astype(np.uint8)).save(p)


# ---- pieces of plants

def frame(d, hint=(0, 0, 1)):
    """Axes across a direction."""
    d = np.asarray(d, float); d = d / max(1e-9, np.linalg.norm(d)); h = np.asarray(hint, float); s = np.cross(d, h)
    if np.linalg.norm(s) < 1e-3: s = np.cross(d, [1., 0, 0.02])
    s /= np.linalg.norm(s); return d, s, np.cross(s, d)


def tube(g, pts, rad, sides, col, mat=-1, uv=(1., 1.), extra=1.0, cap=False):
    """A bent stem. uv: times round, per metre along."""
    pts = np.asarray(pts, float); n = len(pts); rad = np.broadcast_to(np.asarray(rad, float), (n,)); d = np.gradient(pts, axis=0) if n > 2 else np.repeat(pts[-1:] - pts[:1], n, 0); d = unit(d)
    a = np.cross(d[0], [.31, .2, .93]); a /= np.linalg.norm(a); P, N, U = [], [], []; run = 0.; t = 2 * np.pi * np.arange(sides + 1) / sides
    for i in range(n):
        a = a - d[i] * (a @ d[i]); a /= max(1e-9, np.linalg.norm(a)); b = np.cross(d[i], a)
        if i: run += np.linalg.norm(pts[i] - pts[i - 1])
        nn = np.outer(np.cos(t), a) + np.outer(np.sin(t), b); P.append(pts[i] + nn * rad[i]); N.append(nn); U.append(np.stack([t / (2 * np.pi) * uv[0], np.full(sides + 1, run * uv[1])], 1))
    q = sides + 1; i, k = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij'); v = (i * q + k).ravel(); T = np.concatenate([np.stack([v, v + q, v + 1], 1), np.stack([v + 1, v + q, v + q + 1], 1)])
    c = np.asarray(col, float); c = np.repeat(c, q, 0) if c.ndim == 2 else c
    c4 = np.concatenate([np.broadcast_to(c, (n * q, 3)), np.full((n * q, 1), extra)], 1)
    g.add(np.concatenate(P), np.concatenate(N), np.concatenate(U), c4, T, mat)


def blade(g, p, d, up, L, W, rect, mat, col=(1, 1, 1), rows=4, cols=3, fold=.15, curl=.2, extra=1.0, gravity=0.0, flip=False, twist=0.0):
    """A leaf's picture (rect u0 v0 u1 v1, foot down) on a bent sheet from p along d; up: its upper side; W: width of the sheet."""
    d, s, n = frame(d, up); s = -s; n = n if n @ np.asarray(up, float) >= 0 else -n; s = np.cross(d, n)
    t = np.linspace(0, 1, rows); u = np.linspace(-.5, .5, cols); P = np.zeros((rows, cols, 3)); q = np.asarray(p, float).copy(); dd = d.copy(); nn = n.copy()
    for i in range(rows):
        if i:
            a = -curl / (rows - 1) * (.4 + 1.2 * t[i]); dd = dd * np.cos(a) + nn * np.sin(a) - np.array([0, 1, 0]) * gravity / (rows - 1); dd /= np.linalg.norm(dd); nn = np.cross(s, dd) if np.cross(s, dd) @ nn > 0 else -np.cross(s, dd)
            q = q + dd * L / (rows - 1)
        ss = s * np.cos(twist * t[i]) + nn * np.sin(twist * t[i])
        P[i] = q + ss * (u[:, None] * W) + nn * (np.abs(u)[:, None] * 2 * fold * W * np.sin(np.pi * min(1, t[i] * .95 + .05)))
    u0, v0, u1, v1 = rect; uu = u + .5; uu = 1 - uu if flip else uu
    UV = np.stack([np.tile(u0 + (u1 - u0) * uu, rows), np.repeat(v0 + (v1 - v0) * t, cols)], 1)
    i, k = np.meshgrid(np.arange(rows - 1), np.arange(cols - 1), indexing='ij'); v = (i * cols + k).ravel(); T = np.concatenate([np.stack([v, v + cols, v + 1], 1), np.stack([v + 1, v + cols, v + cols + 1], 1)])
    g.add(P.reshape(-1, 3), nn, UV, np.concatenate([np.asarray(col, float)[:3], [extra]]), T, mat)


def hairs(g, p, d, L, W, col, extra=1.0, side=None):
    """Many thin blades at once (needles, awns): one triangle pair each, tapering. p, d: (n, 3); L, W: (n,)"""
    n = len(p); d = unit(np.asarray(d, float)); s = np.cross(d, side if side is not None else np.random.default_rng(1).normal(0, 1, (n, 3))); s = unit(s); L = np.broadcast_to(L, (n,))[:, None]; W = np.broadcast_to(W, (n,))[:, None]
    P = np.stack([p - s * W / 2, p + s * W / 2, p + d * L * .7 + s * W * .45, p + d * L, p + d * L * .7 - s * W * .45], 1).reshape(-1, 3)
    N = np.repeat(unit(np.cross(s, d)), 5, 0); i = np.arange(n)[:, None] * 5; T = np.concatenate([i + [0, 1, 2], i + [0, 2, 4], i + [4, 2, 3]])
    c = np.asarray(col, float); c = np.repeat(np.broadcast_to(c, (n, 3)), 5, 0); g.add(P, N, None, np.concatenate([c, np.full((n * 5, 1), extra)], 1), T, -1)
