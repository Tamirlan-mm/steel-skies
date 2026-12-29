"""Carpentry in numpy: logs, boards, roofs, windows as triangles with uv in metres and a colour at every corner.
A Mesh is one model at one level (0 near, 1, 2 far). Canonical frame of a building: ridge along z, y up, metres.
A wall is seen from outside: u to the right, y up, out towards the looker."""
import zlib
import numpy as np

A = lambda *a: np.array(a, dtype=float)
UP = A(0, 1, 0)
WALLS = {'zp': (A(1, 0, 0), A(0, 0, 1)), 'zm': (A(-1, 0, 0), A(0, 0, -1)), 'xp': (A(0, 0, -1), A(1, 0, 0)), 'xm': (A(0, 0, 1), A(-1, 0, 0))}
unit = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
step = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))


class Mesh:
    def __init__(s, level, seed):
        s.l, s.seed, s.q, s.out = level, seed, {}, None
        r = np.random.default_rng([seed, 99]); s.wk = r.normal(size=(10, 3)); s.wp = r.uniform(0, 6.3, 10)

    def rng(s, *key): return np.random.default_rng([s.seed, zlib.crc32(repr(key).encode())])
    def wave(s, p, f=1.):
        """smooth chance over space, about -1..1, the same at every level"""
        return np.sin(np.asarray(p) @ (s.wk.T * f) + s.wp).sum(-1) / 3.2

    def put(s, part, P, N, UV, F, C):
        q = s.q.setdefault(part, [[], [], [], [], [], 0]); P = np.asarray(P, float).reshape(-1, 3); n = len(P)
        q[0].append(P); q[1].append(np.broadcast_to(np.asarray(N, float), (n, 3)) if np.ndim(N) == 1 else np.asarray(N, float).reshape(-1, 3)); q[2].append(np.asarray(UV, float).reshape(-1, 2))
        q[3].append(np.broadcast_to(np.asarray(C, float), (n, 3)) if np.ndim(C) <= 1 else np.asarray(C, float).reshape(-1, 3)); q[4].append(np.asarray(F, int).reshape(-1, 3) + q[5]); q[5] += n

    def quad(s, part, p, uv, c=(1, 1, 1), out=None):
        """four corners in a ring; out: roughly where it looks"""
        p = np.asarray(p, float); n = unit(np.cross(p[2] - p[0], p[3] - p[1])); f = [[0, 1, 2], [0, 2, 3]]
        if out is not None and n @ out < 0: n = -n; f = [[0, 2, 1], [0, 3, 2]]
        s.put(part, p, n, uv, f, c)

    def fan(s, part, p, uv, c, out):
        p = np.asarray(p, float); k = len(p); n = unit(sum(np.cross(p[i] - p[0], p[i + 1] - p[0]) for i in range(1, k - 1))); f = [[0, i, i + 1] for i in range(1, k - 1)]
        if n @ out < 0: n = -n; f = [[a, d, b] for a, b, d in f]
        s.put(part, p, n, uv, f, c)

    def grid(s, part, P, UV, C, N=None, out=None, two=False):
        """rows x columns of points; normals from the grid itself unless given; out: a direction, or a point array of directions, to look to"""
        P = np.asarray(P, float); j, k = P.shape[:2]; i = np.arange(j * k).reshape(j, k)
        a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); Q = P.reshape(-1, 3)
        fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]]); ref = N.reshape(-1, 3)[F].mean(1) if N is not None else np.broadcast_to(np.asarray(out, float), (j * k, 3))[F].mean(1) if np.ndim(out) == 1 else out.reshape(-1, 3)[F].mean(1)
        if (fn * ref).sum() < 0: F = F[:, ::-1]; fn = -fn
        good = np.linalg.norm(fn, axis=1) > 1e-9; F = F[good]; fn = fn[good]
        if N is None:
            N = np.zeros_like(Q)
            for q in range(3): np.add.at(N, F[:, q], fn)
            N = unit(N)
        s.put(part, Q, N.reshape(-1, 3), UV, F, C)

    # ---- sticks and boards
    def beam(s, part, a, b, side, w, t, c=(1, 1, 1), strip=None, faces='fblre', seg=1, ends=1., uv0=None, out=None):
        """a sawn piece from a to b, w wide along <side>, t thick; faces: front (side x length, or where <out> points) back left right ends"""
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); side = unit(side - d * (side @ d)); n = np.cross(side, d); out = s.out if out is None else out; side, n = (-side, -n) if out is not None and n @ out < 0 else (side, n); L = np.linalg.norm(b - a); r = s.rng('beam', np.round(a + b, 2).tolist(), w)
        k = r.integers(16) if strip is None else strip; u0 = r.uniform(0, 2) if uv0 is None else uv0; v0 = (k + .06) * .125; vh = min(w, .11); wb = w * ends; c = np.asarray(c, float)
        ts = np.linspace(0, 1, seg + 1); mid = a + (b - a) * ts[:, None]; ws = (w + (wb - w) * ts)[:, None] / 2; u = u0 + L * ts
        def side_(o, x, h, v, e):   # a long face: middle offset o, half extent x
            P = np.stack([mid + o - x, mid + o + x], 1); s.grid(part, P, np.stack([np.stack([u, np.full_like(u, v)], 1), np.stack([u, np.full_like(u, v + e)], 1)], 1), c, N=np.broadcast_to(h, P.shape))
        if 'f' in faces: side_(n * t / 2, side * ws, n, v0, vh)
        if 'b' in faces: side_(-n * t / 2, side * ws, -n, v0, vh)
        if 'l' in faces: side_(-side * ws, np.broadcast_to(n * t / 2, mid.shape), -side, v0, min(t, .11))
        if 'r' in faces: side_(side * ws, np.broadcast_to(n * t / 2, mid.shape), side, v0, min(t, .11))
        if 'e' in faces or 's' in faces: s.quad(part, [a - side * w / 2 - n * t / 2, a + side * w / 2 - n * t / 2, a + side * w / 2 + n * t / 2, a - side * w / 2 + n * t / 2], [[u0, v0], [u0, v0 + vh], [u0 + .03, v0 + vh], [u0 + .03, v0]], c * .9, -d)
        if 'e' in faces or 'g' in faces: s.quad(part, [b - side * wb / 2 - n * t / 2, b + side * wb / 2 - n * t / 2, b + side * wb / 2 + n * t / 2, b - side * wb / 2 + n * t / 2], [[u0, v0], [u0, v0 + vh], [u0 + .03, v0 + vh], [u0 + .03, v0]], c * .9, d)

    def pole(s, a, b, r0, r1=None, k=6, c=(1, 1, 1), bend=0., seg=1, caps='ab', part='boards', point=0.):
        """round wood from a to b; bend: how far the middle is out of line; point: length of a cut tip at b"""
        a, b = np.asarray(a, float), np.asarray(b, float); r1 = r0 if r1 is None else r1; d = unit(b - a); L = np.linalg.norm(b - a); q = s.rng('pole', np.round(a + b, 2).tolist())
        x = unit(np.cross(d, UP if abs(d[1]) < .9 else A(1, 0, 0))); y = np.cross(x, d); ts = np.linspace(0, 1, seg + 1); off = q.uniform(0, 6.28); way = np.cos(off) * x + np.sin(off) * y
        if point > 0: ts = np.append(ts * (1 - point / L), 1.)
        m = a + (b - a) * ts[:, None] + way * (bend * 4 * ts * (1 - ts))[:, None]; rr = r0 + (r1 - r0) * ts
        if point > 0: rr[-1] = r1 * .18
        th = np.arange(k + 1) / k * 2 * np.pi; D = np.cos(th)[:, None] * x + np.sin(th)[:, None] * y; wide = .25 if part == 'logs' else .125; st = q.integers(7 if part == 'logs' else 16)
        v = (st + .5) * wide + (.40 * wide) * (2 / np.pi) * np.arcsin(np.sin(th)); u = q.uniform(0, 2) + L * ts
        P = m[:, None] + D[None] * rr[:, None, None]; s.grid(part, P, np.stack(np.broadcast_arrays(u[:, None], v[None]), -1), np.asarray(c, float), N=np.broadcast_to(D, P.shape))
        for e, (i, w) in {'a': (0, -d), 'b': (-1, d)}.items():
            if e in caps and not (e == 'b' and point > 0): s.cap(part, m[i], w, x, y, rr[i], k, np.asarray(c, float), q)

    def cap(s, part, m, w, x, y, r, k, c, q):
        th = np.arange(k) / k * 2 * np.pi; D = np.cos(th)[:, None] * x + np.sin(th)[:, None] * y
        uv = A((q.integers(8) + .5) * .25, 1.875) + np.stack([np.cos(th), np.sin(th)], 1) * .112 if part == 'logs' else A(q.uniform(0, 2), (q.integers(16) + .5) * .125) + np.stack([np.cos(th), np.sin(th)], 1) * min(r, .05)
        s.fan(part, m + D * r, uv, c, w)

    def log(s, a, b, out, r, strip, c, arc=100., seg=6, long=1, stub=(0., 0.), u0=0., cap=True, squash=1.):
        """a log in a wall: the outer side only; stub: how far a whole round end stands out beyond a and b"""
        a, b = np.asarray(a, float), np.asarray(b, float); d = unit(b - a); L = np.linalg.norm(b - a); q = s.rng('log', np.round(a + b, 2).tolist()); c = np.asarray(c, float)
        th = np.linspace(-1, 1, seg + 1) * np.radians(arc); D = np.cos(th)[:, None] * out + np.sin(th)[:, None] * UP * squash; ts = np.linspace(0, 1, long + 1)
        if L > .02:
            m = a + (b - a) * ts[:, None] + (out * .012 + UP * .008) * np.sin(ts * L * 1.7 + q.uniform(0, 6))[:, None]; rr = r * (1 + .05 * np.sin(ts * L * 2.3 + q.uniform(0, 6)))
            v = (strip + .5 - .46 * th / np.radians(100)) * .25; shade = .30 + .70 * step(1.02, .62, np.abs(th) / np.radians(100)); P = m[:, None] + D[None] * rr[:, None, None]
            s.grid('logs', P, np.stack(np.broadcast_arrays((u0 + L * ts)[:, None], v[None]), -1), shade[None, :, None] * np.broadcast_to(c, P.shape), N=np.broadcast_to(unit(D), P.shape))
        for e, p, w in ((stub[0], a, -d), (stub[1], b, d)):
            if e <= 0: continue
            k = 8 if s.l == 0 else 4
            if s.l == 0:
                t = np.arange(k + 1) / k * 2 * np.pi; E = np.cos(t)[:, None] * out + np.sin(t)[:, None] * UP * squash; P = np.stack([p + E * r, p + w * e + E * r * .99]); vv = (strip + .5 - .42 * np.sin(t)) * .25
                s.grid('logs', P, np.stack(np.broadcast_arrays(A(u0, u0 + e)[:, None], vv[None]), -1), c, N=np.broadcast_to(unit(E), P.shape)); s.cap('logs', p + w * e, w, out, UP * squash, r * .99, k, c * .95, q)
            else:
                h = UP * r * squash * .80
                for sd in (1, -1): s.quad('logs', [p + out * sd * r * .85 - h, p + w * e + out * sd * r * .85 - h, p + w * e + out * sd * r * .85 + h, p + out * sd * r * .85 + h], [[u0, (strip + .9) * .25], [u0 + e, (strip + .9) * .25], [u0 + e, (strip + .1) * .25], [u0, (strip + .1) * .25]], c, out * sd)
                x0 = (q.integers(8) + .5) * .25; s.quad('logs', [p + w * e - out * r * .85 - h, p + w * e + out * r * .85 - h, p + w * e + out * r * .85 + h, p + w * e - out * r * .85 + h], [[x0 - .1, 1.975], [x0 + .1, 1.975], [x0 + .1, 1.775], [x0 - .1, 1.775]], c * .95, w)

    def stone(s, p, size, c, n=1, part='stone'):
        """a field stone: a lump with its flat faces"""
        q = s.rng('stone', np.round(np.asarray(p), 2).tolist()); t = (1 + 5 ** .5) / 2; v = unit(A([-1, t, 0], [1, t, 0], [-1, -t, 0], [1, -t, 0], [0, -1, t], [0, 1, t], [0, -1, -t], [0, 1, -t], [t, 0, -1], [t, 0, 1], [-t, 0, -1], [-t, 0, 1]))
        f = np.array([[0, 11, 5], [0, 5, 1], [0, 1, 7], [0, 7, 10], [0, 10, 11], [1, 5, 9], [5, 11, 4], [11, 10, 2], [10, 7, 6], [7, 1, 8], [3, 9, 4], [3, 4, 2], [3, 2, 6], [3, 6, 8], [3, 8, 9], [4, 9, 5], [2, 4, 11], [6, 2, 10], [8, 6, 7], [9, 8, 1]])
        g = v * (1 + q.uniform(-.16, .16, (12, 1))); P = g * np.asarray(size) + p; N = unit(g / np.asarray(size)); s.put(part, P, N, np.stack([P[:, 0] + P[:, 2] * .9 + q.uniform(0, 9), -P[:, 1] + P[:, 2] * .2], 1) * .55 + q.uniform(0, 2), f, np.asarray(c) * q.uniform(.75, 1.1))


    def slab(s, top, u, n, wide, deep, high, c):
        """a flat boulder for a doorstep: its top at <top>, an uneven outline"""
        q = s.rng('slab', np.round(top, 2).tolist()); k = 9 if s.l == 0 else 5 - s.l; th = np.arange(k + 1) / k * 2 * np.pi; r = q.uniform(.86, 1.08, k + 1); r[-1] = r[0]; e = lambda f, y: top + ((np.sign(np.cos(th)) * np.abs(np.cos(th)) ** .6 * r * f)[:, None] * u * wide / 2 + (np.sign(np.sin(th)) * np.abs(np.sin(th)) ** .6 * r * f)[:, None] * n * deep / 2) - UP * y
        R = [e(.0, -.012), e(.62, -.008), e(.92, .012), e(1.02, .05), e(1.08, high)]; P = np.stack(R if s.l == 0 else R[::2]); uv = np.stack([P @ u * .28, P @ n * .28 - P[..., 1] * .5], -1) + q.uniform(0, 1.6); s.grid('stone', P, uv, np.asarray(c), out=unit(P - top + UP * .6))


def looks_out(f):
    """within it every board turns its face away from the wall"""
    def g(m, w, *a, **k): m.out = w.n; f(m, w, *a, **k); m.out = None
    return g


class Wall:
    """a side of a box hx, hz: at(u, y, out)"""
    def __init__(s, key, hx, hz, cx=0., cz=0.):
        s.key = key; s.u, s.n = WALLS[key]; s.half = hx if key[0] == 'z' else hz; s.o = A(cx, 0, cz) + s.n * (hz if key[0] == 'z' else hx)
    def at(s, u, y, out=0.): return s.o + np.multiply.outer(np.asarray(u, float), s.u) + np.multiply.outer(np.asarray(y, float), UP) + np.multiply.outer(np.asarray(out, float), s.n)


def minus(a, b, holes):
    """what is left of a..b between the holes"""
    out = [(a, b)]
    for h0, h1 in holes: out = [q for x, y in out for q in ((x, min(y, h0)), (max(x, h1), y)) if q[1] - q[0] > .03]
    return out


def wood_tone(m, key, y, y0, y1, silver=1.):
    """an old log's own tone: silver in the open, brown under the eaves, green-black at the foot"""
    q = m.rng('tone', key); c = q.uniform(.74, 1.06) * A(1, q.uniform(.95, 1.), q.uniform(.86, .98)); up = step(y1 - .9, y1, y); low = step(y0 + .55, y0 - .1, y)
    return c * silver * (1 - up * A(.20, .30, .42)) * (1 - low * A(.40, .37, .46))


def log_walls(m, hx, hz, y0, n, h, holes, end=.2, cross=(), tone=1., crossx=(), r=None):
    """n courses of logs h high on a box hx, hz (to the middle of the logs), notched at the corners; holes: {wall: [(u0, u1, y0, y1)]};
    cross: places along z where the ends of an inner wall come through the long sides. Returns the height of the wall."""
    top = y0 + (n + .5) * h; r = r or h * .535
    if m.l == 2:
        for k in WALLS:
            w = Wall(k, hx, hz); us = np.linspace(-w.half - r * .8, w.half + r * .8, 2); ys = A(y0 - .05, y0 + .45, top - .75, top - .45, top); dim = A(.74, .74, .72, .46, .34); P = w.at(us[None].repeat(5, 0), ys[:, None].repeat(2, 1), np.full((5, 2), r * .8)); q = m.rng('far', k)
            c = getattr(m, 'dim', {}).get(k, 1.) * np.stack([tone * wood_tone(m, 'mean', y, y0, top) / m.rng('tone', 'mean').uniform(.74, 1.06) * .9 for y in ys]) * dim[:, None]; m.grid('logwall', P, np.stack(np.broadcast_arrays(us[None] + q.uniform(0, 2), -(ys[:, None] - y0) * .25 / h), -1), np.broadcast_to(c[:, None], P.shape), out=w.n)
            for sd in (-1, 1):
                a = w.at(sd * (w.half + r * .8), 0, 0); b = a + w.u * sd * (end + r * .2); t = A(0, y0, 0); T = A(0, top - h * .5, 0); uv = [[0, 0], [end, 0], [end, -(top - y0) * .25 / h], [0, -(top - y0) * .25 / h]]
                for o in (1, ): m.quad('logwall', [a + t + w.n * o * r * .8, b + t + w.n * o * r * .8, b + T + w.n * o * r * .8, a + T + w.n * o * r * .8], uv, c[2] * .85, w.n * o)
                m.quad('logwall', [b + t - w.n * r * .8, b + t + w.n * r * .8, b + T + w.n * r * .8, b + T - w.n * r * .8], uv, c[2] * .8, w.u * sd)
        return top
    for k in WALLS:
        w = Wall(k, hx, hz); long = k[0] == 'x'; hs = holes.get(k, [])
        for i in range(-1 if long else 0, n):
            y = y0 + (i + .5 + (.5 if long else 0)) * h; rr = r * m.rng('r', k, i).uniform(.94, 1.05); q = m.rng('l', k, i)
            if i < 0: y = y0 + h * .32; rr = r * .8
            cut = sorted((a, b) for a, b, c, d in hs if y > c - h * .25 and y < d + h * .25); c = wood_tone(m, (k, i), y, y0, top) * tone; strip = q.integers(7); u0 = q.uniform(0, 2); W = w.half
            for a, b in minus(-W, W, cut):
                L = b - a; m.log(w.at(a, y), w.at(b, y), w.n, rr, strip, c, seg=5 if m.l == 0 else 3, long=max(1, round(L / 2.1)) if m.l == 0 else 1, u0=u0 + a, stub=(end + r + q.uniform(-.03, .04) if a == -W else 0, end + r + q.uniform(-.03, .04) if b == W else 0))
            if long:
                for z in cross:
                    u = -z if k == 'xp' else z
                    if any(a - .15 < u < b + .15 for a, b in cut) or i >= n - 1: continue
                    yy = y0 + (i + 1.5) * h if i >= 0 else y0 + .5 * h; m.log(w.at(u, yy, r * .3), w.at(u, yy, r * .31), w.u, rr * .97, strip, c, stub=(0, r * .7 + end * .8 + q.uniform(-.03, .03)), u0=u0)
        doors = [(a, b) for a, b, c, d in hs if c < y0 + .5]          # nothing to be seen through the chinks
        for a, b in minus(-w.half, w.half, doors): m.quad('boards', w.at(A(a, b, b, a), A(y0 - .02, y0 - .02, top, top), -.03), [[a, 0], [b, 0], [b, 2], [a, 2]], (.10, .09, .08), w.n)
        for a, b in doors:
            d = max(q[3] for q in hs if q[0] == a); m.quad('boards', w.at(A(a, b, b, a), A(d, d, top, top), -.03), [[a, 0], [b, 0], [b, 2], [a, 2]], (.10, .09, .08), w.n)
    return top


def footing(m, hx, hz, y1, out=.10, deep=.6, tone=(1, 1, 1), lumps=1., cx=0., cz=0., holes={}, corners=True):
    """field stones in lime under the walls, down into the ground for a slope"""
    tone = np.asarray(tone, float)
    for k in WALLS:
        w = Wall(k, hx + out, hz + out, cx, cz); W = w.half; n = {0: max(3, int(W * 2 / .7)), 1: 3, 2: 1}[m.l]; q = m.rng('foot', k)
        for a, b in minus(-W, W, holes.get(k, [])):
            us = np.linspace(a, b, n + 1); ys = {0: A(-deep, .0, y1 * .5, y1), 1: A(-deep, 0, y1), 2: A(-.3, y1)}[m.l]; P = w.at(us[None].repeat(len(ys), 0), ys[:, None].repeat(len(us), 1), .05 * (1 - ys / y1)[:, None].repeat(len(us), 1))
            if m.l == 0: P += w.n * (m.wave(P, 2.2) * .02)[..., None]
            low = .62 + .38 * step(-.05, .3, ys) if m.l < 2 else np.full(2, .84); m.grid('stone', P, np.stack(np.broadcast_arrays(us[None] + W * 1.3 * (k[0] == 'x'), -ys[:, None]), -1) * 1.25, (low[:, None, None] * tone) * np.ones(P.shape), out=w.n)
            if m.l < 2: m.quad('stone', [w.at(a, y1, .0), w.at(b, y1, .0), w.at(b, y1, -out - .06), w.at(a, y1, -out - .06)], [[a, 0], [b, 0], [b, .2], [a, .2]], tone * .8, UP)
        if m.l == 0 and lumps:
            for i in range(int(W * 2 / .8 * lumps)):
                u = q.uniform(-W, W); r = q.uniform(.10, .20)
                if any(a - .2 < u < b + .2 for a, b in holes.get(k, [])): continue
                m.stone(w.at(u, q.uniform(.02, max(.05, y1 - r * .7)), -.03), A(r, r * .75, r) * .95, tone * q.uniform(.8, 1.15) * A(1, q.uniform(.85, 1), q.uniform(.8, 1)))
    if m.l == 0 and corners:
        for sx in (1, -1):
            for sz in (1, -1): m.stone(A(cx + sx * (hx + out * .3), y1 * .42, cz + sz * (hz + out * .3)), A(.23, y1 * .60, .23), tone * .95)


# ---- roofs
class Roof:
    """over a rectangle X (half span with the eaves) by L (half length with the overhang); ye the top of the covering at the eaves, yr at the
    ridge, t its thickness; hip: height above which the ends are hipped (None a plain gable, ye a full hip)"""
    def __init__(s, X, L, ye, yr, t, hip=(None, None), soft=.02, roll=0., slope=1.05, cx=0., cz=0.):
        s.X, s.L, s.ye, s.yr, s.t, s.hip, s.c, s.roll, s.k2, s.cx, s.cz = X, L, ye, yr, t, hip, soft, roll, slope, cx, cz; H = yr - ye; s.k = np.sqrt((H + soft) ** 2 - soft ** 2) / X
        s.cos = 1 / np.sqrt(1 + s.k ** 2)
    def side(s, x): x = np.abs(np.asarray(x, float)); return s.yr + s.c - np.sqrt((s.k * x) ** 2 + s.c ** 2) + s.roll * step(.42, .30, x)
    def end(s, y, e):
        h = s.hip[e]; y = np.asarray(y, float); return np.full(y.shape, s.L) if h is None else np.minimum(s.L, s.L - (y - h) / s.k2)
    def top(s, x, z):
        x = np.asarray(x, float) - s.cx; z = np.asarray(z, float) - s.cz; y = s.side(x)
        for e, sg in ((0, 1), (1, -1)):
            if s.hip[e] is not None: y = np.minimum(y, s.hip[e] + (s.L - sg * z) * s.k2)
        return y
    def under(s, x, z): return s.top(x, z) - s.t / s.cos


def cover(m, R, part, wall, bump=(.02, .010), tone=(1, 1, 1), rag=.02, under='boards', moss=0., edge=.75, soot=None, cell=.42):
    """the covering as a body: its top, its cut edge all round, and what is seen of it from below; wall = (hx, hz) of the walls below, or (hx, z0, z1)"""
    tone = np.asarray(tone, float); l = m.l; flat = bump[0] < .01; cell = 1.6 if flat else cell; bs = {0: A(0, .3, .65, 1) if flat else A(0, .03, .09, .2, .34, .48, .62, .76, .89, 1), 1: A(0, .5, 1) if flat else A(0, .07, .36, .70, 1), 2: A(0, 1) if flat else A(0, .5, 1)}[l]; xs = R.X * bs; ys = R.side(xs)
    for e in (0, 1):
        h = R.hip[e]
        if h is not None and R.ye + .02 < h < R.yr:        # a row of points right where the hip begins; one that is nearly there moves
            q = np.linspace(0, R.X, 2000); xh = np.interp(-h, -R.side(q), q); near = int(np.abs(xs - xh).argmin()); xs = np.sort(np.append(np.delete(xs, near) if abs(xs[near] - xh) < .12 and 0 < near < len(xs) - 1 else xs, xh))
    ys = R.side(xs); nz = {0: max(6, round(2 * R.L / cell)), 1: max(3, round(2 * R.L / (3 if flat else 1.5))), 2: 1 if flat else 3}[l]; nb = len(xs); sz = np.linspace(-1, 1, nz + 1); nh = lambda w: {0: max(4, round(w / .5)), 1: 4, 2: 1}[l] if not flat else {0: 4, 1: 2, 2: 1}[l]; grids = []
    size = 1.
    def tint(P, v): return tone * (1 + (.10 if l < 2 else .06) * m.wave(P, .9))[..., None] * (1 - np.clip(moss * (.55 + .6 * m.wave(P * A(1, .6, 1), .75)), 0, .75)[..., None] * A(.42, .22, .66)) * (1 if soot is None else (1 - .35 * step(.9, .2, np.hypot(P[..., 0] - soot[0], P[..., 2] - soot[1])))[..., None])
    for sd in (1, -1):
        zp, zm = R.end(ys, 0), R.end(ys, 1); Z = np.where(sz[None] > 0, sz[None] * zp[:, None], sz[None] * zm[:, None]); X = np.broadcast_to(xs[:, None] * sd, Z.shape); Y = np.broadcast_to(ys[:, None], Z.shape); run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))])
        grids.append([np.stack([X, Y, Z], -1), np.stack(np.broadcast_arrays(Z * sd, run[:, None]), -1), 'side'])
    for e, sg in ((0, 1), (1, -1)):
        h = R.hip[e]
        if h is None: continue
        j = [i for i in range(nb) if ys[i] >= h - .004]; ms = np.linspace(-1, 1, nh(2 * xs[j[-1]]) + 1); X = xs[j][:, None] * ms[None]; Z = np.broadcast_to(sg * R.end(ys[j], e)[:, None], X.shape); Y = np.broadcast_to(ys[j][:, None], X.shape)
        grids.append([np.stack([X, Y, Z], -1), np.stack([X * sg, (R.yr - Y) * np.hypot(1, 1 / R.k2)], -1), 'hip'])
    # one smooth skin: normals summed over what meets in a place
    key = lambda P: [tuple(q) for q in np.round(P.reshape(-1, 3), 3)]; acc = {}; geo = []
    for P, uv, kind in grids:
        j, k = P.shape[:2]; i = np.arange(j * k).reshape(j, k); a, b, c, d = i[:-1, :-1].ravel(), i[:-1, 1:].ravel(), i[1:, 1:].ravel(), i[1:, :-1].ravel(); F = np.concatenate([np.stack([a, b, c], 1), np.stack([a, c, d], 1)]); Q = P.reshape(-1, 3); fn = np.cross(Q[F[:, 1]] - Q[F[:, 0]], Q[F[:, 2]] - Q[F[:, 0]])
        if fn[:, 1].sum() < 0: F = F[:, ::-1]; fn = -fn
        g = np.linalg.norm(fn, axis=1) > 1e-7; F, fn = F[g], fn[g]; geo.append((F, key(P)))
        for f, n in zip(F, fn):
            for q in f: acc[geo[-1][1][q]] = acc.get(geo[-1][1][q], 0) + n
    O = A(R.cx, 0, R.cz)
    def shift(P, N): W = P + O; return W + N * (m.wave(W, 1.6) * bump[0] + (m.wave(W, 5.) * bump[1] if l == 0 else 0))[..., None]
    for (P, uv, kind), (F, ks) in zip(grids, geo):
        N = unit(np.array([acc.get(k, UP) for k in ks])); Q = shift(P.reshape(-1, 3), N); m.put(part, Q, N, uv, F, tint(Q, 0))
    # the rim, round once: right eave, far end, left eave, near end
    rim = []; push = lambda p, o: rim.append((p, o)); e0, e1 = R.end(A(R.ye), 0)[0], R.end(A(R.ye), 1)[0]
    zline = np.where(sz > 0, sz * e0, sz * e1); last = nb - 1
    for z in zline: push(A(R.X, ys[last], z), A(1, 0, 0))
    def gable(e, sg):
        h = R.hip[e]; j = [i for i in range(nb) if h is None or ys[i] <= h + .004]
        for i in reversed(j): push(A(sg * xs[i], ys[i], sg * R.L), A(0, 0, sg))
        if h is not None:
            x0 = xs[j[0]]
            for q in np.linspace(1, -1, nh(2 * x0) + 1): push(A(sg * q * x0, ys[j[0]], sg * R.L), A(0, 0, sg))
        for i in j: push(A(-sg * xs[i], ys[i], sg * R.L), A(0, 0, sg))
    gable(0, 1)
    for z in zline[::-1]: push(A(-R.X, ys[last], z), A(-1, 0, 0))
    gable(1, -1)
    # neighbours in the same place but looking another way keep their own corner
    ring = [rim[i] for i in range(len(rim)) if i == 0 or np.linalg.norm(rim[i][0] - rim[i - 1][0]) > 1e-4 or np.linalg.norm(rim[i][1] - rim[i - 1][1]) > .1]; ring.append(ring[0])
    P = np.array([p for p, o in ring]); O2 = np.array([o for p, o in ring]); N = unit(np.array([acc.get(k, UP) for k in key(P)])); T = shift(P, N); q = m.rng('rim'); jag = q.normal(size=(len(P), 2)) * rag * (l == 0) * np.where(np.abs(O2[:, :1]) > .5, 1., .35)
    jag[-1] = jag[0]; low = P + O - N * (R.t * (1 + jag[:, :1])); low -= unit(O2) * (.10 * R.t); mid = (T + low) / 2 + O2 * (.16 * R.t + jag[:, 1:]); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(T, axis=0), axis=1))]); eave = np.abs(O2[:, 0]) > .5
    rows = [T, mid, low] if l < 2 else [T, low]; nr = [unit(N * .8 + O2), unit(O2 + N * .1), unit(O2 - N * .7)] if l < 2 else [unit(O2 + N * .3), unit(O2 - N * .3)]; brk = np.flatnonzero((np.linalg.norm(np.diff(O2, axis=0), axis=1) > .1) | (np.linalg.norm(np.diff(T, axis=0), axis=1) < 1e-6)); cuts = [0, *(brk + 1), len(P)]
    for a, b in zip(cuts[:-1], cuts[1:]):
        if b - a < 2: continue
        G = np.stack([r[a:b] for r in rows]); uv = np.stack(np.broadcast_arrays(s[a:b][None], (np.arange(len(rows)) * R.t / (len(rows) - 1))[:, None]), -1); m.grid(part, G, uv, tone * edge * np.linspace(1, .8, len(rows))[:, None, None] * np.ones(G.shape), N=np.stack([r[a:b] for r in nr]))
        if part == 'thatch' and l == 0:        # loose straw ends hanging from the edge
            f = np.clip(np.linspace(0, 1, b - a), 0, 1); top = (mid[a:b] * .55 + low[a:b] * .45) + O2[a:b] * .012; g = np.abs(O2[a:b, :1]) > .5; end = low[a:b] - UP * (np.where(g, .20, .10) * q.uniform(.7, 1.3, (b - a, 1))) + O2[a:b] * np.where(g, .05, .01); m.grid('fringe', np.stack([top, end]), np.stack([np.stack([s[a:b], np.full(b - a, .07)], 1), np.stack([s[a:b], np.full(b - a, .97)], 1)]), np.array([.80, 1.])[:, None, None] * tone * np.ones((2, b - a, 3)), N=np.broadcast_to(unit(O2[a:b] + UP * .3), (2, b - a, 3)))
        # from the edge back to the wall, seen from below
        I = low[a:b].copy(); I[:, 0] = np.clip(I[:, 0], R.cx - wall[0], R.cx + wall[0]); I[:, 2] = np.clip(I[:, 2], *(wall[1:] if len(wall) > 2 else (R.cz - wall[1], R.cz + wall[1]))); I[:, 1] = R.under(I[:, 0], I[:, 2]) - .01; G = np.stack([low[a:b], I]); m.grid(under, G, np.stack([np.stack([s[a:b], np.zeros(b - a)], 1), np.stack([s[a:b], np.linalg.norm(I - low[a:b], axis=1)], 1)]), (.62, .56, .48) if l < 2 else (.45, .41, .36), out=-UP)
    return R


def ridge_sticks(m, R, every=1.05, r=.026, long=1.05, c=(.95, .93, .9), rail=True):
    """what holds a thatched ridge: poles along it and pairs of sticks crossed over it"""
    if m.l == 2: return
    q = m.rng('sticks'); a, b = -R.end(A(R.yr), 1)[0] + .25, R.end(A(R.yr), 0)[0] - .25; k = 5 if m.l == 0 else 3; o = A(R.cx, 0, R.cz)
    for z in np.linspace(a, b, max(2, round((b - a) / every)) + 1):
        for sd in (1, -1):
            x = q.uniform(.75, 1.) * long * .8; z0 = z + q.normal() * .05; p = A(sd * x, R.side(x) + .045, z0 + q.normal() * .06); t = A(0, R.side(0) + .06, z0 + sd * .03); d = unit(t - p); m.pole(p + o, t + d * q.uniform(.12, .30) + o, r * q.uniform(.85, 1.15), r * .8, k, np.asarray(c) * q.uniform(.75, 1.))
    if rail:
        for sd in (1, -1): m.pole(A(sd * .30, R.side(.30) + .035, a - .1) + o, A(sd * .32, R.side(.32) + .035, b + .1) + o, r * 1.2, r, k, np.asarray(c) * .9, bend=.03, seg=6 if m.l == 0 else 2)


def cap_boards(m, R, w=.2, c=(1, 1, 1), part='boards'):
    """two boards over the ridge"""
    if m.l == 2: return
    a, b = -R.end(A(R.yr), 1)[0], R.end(A(R.yr), 0)[0]; o = A(R.cx, 0, R.cz); g = 8 if m.l == 0 else 2; x = w * .5 * R.cos
    for sd in (1, -1): p = A(sd * x, R.side(x) + .03 + .012 * (sd > 0), 0) + o; m.beam(part, p + A(0, 0, a - .02), p + A(0, 0, b + .02), A(sd * R.cos, -R.k * R.cos, 0), w, .025, c, seg=g, faces='fblre' if m.l == 0 else 'fb')


def rafters(m, R, wall, every=1.0, r=.055, c=(.8, .72, .62)):
    """their tails under the eaves"""
    if m.l: return
    q = m.rng('rafter')
    for z in np.arange(-wall[1] + .15, wall[1], every):
        for sd in (1, -1): x1 = R.X - .10; x0 = wall[0] - .25; o = r + .005; m.pole(A(R.cx + sd * x0, R.under(R.cx + sd * x0, 0) - o, z + R.cz), A(R.cx + sd * x1, R.under(R.cx + sd * x1, 0) - o, z + R.cz + q.normal() * .02), r, r * .85, 5, c, caps='b')


def butts(m, R, part='shingle', w=.32, c=(1, 1, 1)):
    """the lowest row of shingles, piece by piece"""
    if m.l: return
    q = m.rng('butt')
    for sd in (1, -1):
        d = A(sd * R.cos, -R.k * R.cos, 0); n = A(sd * R.k * R.cos, R.cos, 0); z = -R.L
        while z < R.L - .02:
            g = min(w * q.uniform(.7, 1.2), R.L - z); e = q.uniform(.015, .06); p = A(R.cx + sd * R.X, R.ye, R.cz + z) + n * .008; u = q.uniform(0, 4); t = .02
            m.quad(part, [p - d * .12, p - d * .12 + A(0, 0, g - .006), p + d * e + A(0, 0, g - .006), p + d * e], [[u, .02], [u + g, .02], [u + g, .14 + e], [u, .14 + e]], np.asarray(c) * q.uniform(.7, 1.05), n); m.quad(part, [p + d * e, p + d * e + A(0, 0, g - .006), p + d * e - n * t + A(0, 0, g - .006), p + d * e - n * t], [[u, .1], [u + g, .1], [u + g, .12], [u, .12]], np.asarray(c) * .55, d); z += g


def thatched(m, R, wall, moss=.6, bump=(.04, .015), rag=.07, edge=(.82, .79, .75), beams=None, poles=True, cell=.42):
    """straw over everything: the body, the ridge, the rafters; boards at the gables"""
    cover(m, R, 'thatch', wall, bump=bump, rag=rag, moss=moss * .5, cell=cell); poles and ridge_sticks(m, R); rafters(m, R, beams or (wall[0] - .1, wall[-1] - .1))


def pent(m, part, a, b, d, t=.05, c=(1, 1, 1), under='boards', boards=0.):
    """a roof of one slope: a and b its upper corners, d the way down; boards: width of single boards laid down the slope, near only"""
    a, b, d = (np.asarray(q, float) for q in (a, b, d)); u = b - a; W, L = np.linalg.norm(u), np.linalg.norm(d); n = unit(np.cross(u, d)); n = n if n[1] > 0 else -n; c = np.asarray(c, float); k = {0: 4, 1: 2, 2: 1}[m.l]; f = np.linspace(0, 1, k + 1); q = m.rng('pent', np.round(a, 2).tolist())
    P = a + u * f[None, :, None] + d * f[:, None, None]; along = part in ('boards', 'paint'); uv = np.stack(np.broadcast_arrays(f[:, None] * L, f[None] * W) if along else np.broadcast_arrays(f[None] * W, f[:, None] * L), -1); m.grid(part, P, uv, c * (1. if not boards else .88 if m.l else .5), out=UP); m.grid(under, P - n * t, np.stack(np.broadcast_arrays(f[:, None] * L, f[None] * W), -1), (.55, .5, .43), out=-UP)
    for p, v, o in ((a, u, -d), (a + d, u, d), (a, d, -u), (b, d, u)): m.quad('boards' if part in ('shingle', 'thatch') else part, [p, p + v, p + v - n * t, p - n * t], [[0, .02], [np.linalg.norm(v), .02], [np.linalg.norm(v), .02 + t], [0, .02 + t]], c * .7, o)
    if boards and m.l == 0:
        k = round(W / boards)
        for i in range(k): p = a + u * (i + .5) / k + n * (.014 + .022 * (i % 2)); m.beam('boards', p, p + d * (1 + q.uniform(0, .04)), u, W / k * 1.12, .022, c * q.uniform(.7, 1.05), faces='flrg', out=UP)


# ---- boards on a surface
def planks(m, w, u0, u1, y0, top, out, upright=True, wide=(.13, .19), gap=.004, part='boards', c=(1, 1, 1), t=.025, holes=(), bot=None, jit=.008, lose=0., back=True, key='', vary=.12, long=1.4, far=(.92, .62), ends=True):
    """boards on a wall w from u0 to u1, y0 up to top(u): upright or laid level. Far levels get one sheet with the same outline."""
    top = top if callable(top) else (lambda q, f=top: np.full(np.shape(q), f, float)); c = np.asarray(c, float); q = m.rng('planks', w.key, key, round(u0, 2), round(y0, 2))
    peak = [x for x in np.linspace(u0, u1, 101)]; hs = top(np.array(peak)); tm = float(hs.max()); high = np.flatnonzero(hs > tm - .02); mid = peak[high[0]]; mid2 = peak[high[-1]]; own = lambda: c * q.uniform(1 - vary, 1.) * A(1, q.uniform(.96, 1), q.uniform(.92, 1))
    if m.l > 0 or gap < 0:
        n = 2 if m.l == 1 else 1; us = np.unique(np.concatenate([np.linspace(u0, mid, n + 1), np.linspace(mid2, u1, n + 1)])) if u0 + .01 < mid2 and mid < u1 - .01 and tm - hs.min() > .1 else A(u0, u1); vs = np.linspace(0, 1, 4 if m.l == 1 else 3 if tm - y0 > 1.6 else 2); H = top(us); Y = y0 + (H - y0)[None] * vs[:, None]; U = np.broadcast_to(us[None], Y.shape); P = w.at(U, Y, np.full(Y.shape, out + t)); m.grid(part, P, np.stack([Y, U], -1) if upright else np.stack([U, -Y], -1), c * (1 - vary / 2) * far[m.l - 1], out=w.n); return
    gap = gap if upright else 0.
    if back and upright: m.fan(part, w.at(A(u0, u1, u1, mid2, mid - .001, u0), A(y0, y0, float(top(A(u1))[0]), tm, tm, float(top(A(u0))[0])), out - .015), [[0, 0], [1, 0], [1, 1], [.6, 1], [.5, 1], [0, 1]], c * .10, w.n)
    if upright:
        u = u0
        while u < u1 - .02:
            b = min(q.uniform(*wide), u1 - u); a0, a1 = u, u + b - gap; u += b
            if u1 - u < .03: a1 = u1; u = u1
            if q.random() < lose: continue
            lo = y0 if bot is None else y0 + q.uniform(-bot, bot); ya, yb = top(A(a0, a1)); seg = [(lo, None)]; k = q.integers(16); o = out + q.normal() * jit; s0 = q.uniform(0, 2); col = own()
            spans = [(lo, 99.)]
            for h in holes:
                if a1 > h[0] and a0 < h[1]: spans = [v for x, y in spans for v in ((x, min(y, h[2])), (max(x, h[3]), y)) if v[1] - v[0] > .03]
            for x, y in spans:
                p = [w.at(a0, x, o + t), w.at(a1, x, o + t), w.at(a1, min(yb, y), o + t), w.at(a0, min(ya, y), o + t)]; v = (k + .06) * .125; vv = v + min(b, .11); sc = 2.0 if part == 'paint' else 1.
                if min(ya, y) <= x + .01 and min(yb, y) <= x + .01: continue
                ha, hb = min(ya, y) - x, min(yb, y) - x; e = min(.3 / max(ha, hb, .01), .3); g = A(0, e, 1 - e, 1) if max(ha, hb) > .7 else A(0, 1)        # points a hand from the ends, so that the dark under the eaves stays there
                m.grid(part, np.stack([w.at(np.full(len(g), a0), x + ha * g, o + t), w.at(np.full(len(g), a1), x + hb * g, o + t)]), np.stack([np.stack([s0 + x + ha * g, 0 * g + v], 1), np.stack([s0 + x + hb * g, 0 * g + vv], 1)]), col, out=w.n); lowq = [w.at(a0, x, o), w.at(a1, x, o), p[1], p[0]]; m.quad(part, lowq, [[0, v], [0, vv], [.03, vv], [.03, v]], col * .6, -UP)
                for e, (i, j) in ((-1, (0, 3)), (1, (1, 2))): m.quad(part, [p[i], p[j], p[j] - w.n * t, p[i] - w.n * t], [[s0 + x, v], [s0 + y if y < 9 else s0 + ya, v], [s0 + y if y < 9 else s0 + ya, v + .025], [s0 + x, v + .025]], col * .7, w.u * e)
    else:
        y = y0; us = np.linspace(u0, u1, 201)
        while y < tm - .02:
            b = min(q.uniform(*wide), tm - y); ok = us[top(us) > y + .01]
            if len(ok) < 2: break
            ok2 = us[top(us) > y + b]; a0, a1 = ok[0], ok[-1]; b0, b1 = (ok2[0], ok2[-1]) if len(ok2) > 1 else (mid - .01, mid + .01); y2 = y + b - gap; col = own(); k = q.integers(16); s0 = q.uniform(0, 2); o = out + q.normal() * jit * .5; v = (k + .94) * .125; vv = v - min(b, .11)
            cut = [(h[0], h[1]) for h in holes if y2 > h[2] + .02 and y < h[3] - .02]; joint = q.uniform(a0, a1) if a1 - a0 > 4 else None; cut += [] if joint is None else [(joint - .002, joint + .002)]
            for x0, x1 in minus(a0, a1, sorted(cut)):
                t0 = b0 if x0 == a0 else x0; t1 = b1 if x1 == a1 else x1; g = max(1, round((x1 - x0) / long)); f = np.linspace(0, 1, g + 1); e = .22 / max(x1 - x0, .01); f = np.concatenate([[0, e], f[1:-1], [1 - e, 1]]) if ends and e < .3 else f; g = len(f) - 1; P = np.stack([w.at(x0 + (x1 - x0) * f, y, o + t + .010), w.at(t0 + (t1 - t0) * f, y2, o + t)]); m.grid(part, P, np.stack([np.stack([s0 + x0 + (x1 - x0) * f, np.full(g + 1, v)], 1), np.stack([s0 + t0 + (t1 - t0) * f, np.full(g + 1, vv)], 1)]), np.stack([np.tile(col * 1.04, (g + 1, 1)), np.tile(col * .70, (g + 1, 1))]), out=w.n); Q = P[0][[0, -1]]; m.grid(part, np.stack([Q, Q - w.n * (t + .010)]), [[[0, v], [1, v]], [[0, v + .02], [1, v + .02]]], col * .5, out=-UP)
            y += b


def facet(k, r, n=8, cx=0., cz=0.):
    """one side of an n-sided tower, r from the axis to its middle"""
    a = k * 2 * np.pi / n; w = Wall('zp', r, r); w.key, w.u, w.n, w.half = f'f{k}', A(np.cos(a), 0, -np.sin(a)), A(np.sin(a), 0, np.cos(a)), r * np.tan(np.pi / n); w.o = A(cx, 0, cz) + w.n * r; return w


def boarded(m, walls, y0, top, c, holes={}, corner=(.86, .85, .80), wide=(.155, .185), part='paint', cw=.17, long=9., **kw):
    """level boards on the given walls with a corner board at both ends of each; holes: {key: [(wall, u, y, W, H)]} as for cuts"""
    for w in walls:
        W = w.half; X = W + .045 * (m.l == 2); planks(m, w, -X, X, y0, top, .02, False, wide=wide, part=part, c=c, jit=.004, vary=.08, key='b', long=long, far=(.87, .92), holes=holes.get(w.key, ()), **kw)
        if m.l == 0: m.quad('boards', w.at(A(-W, W, W, -W), A(y0, y0, top, top), -.14), [[0, 0], [1, 0], [1, 1], [0, 1]], (.05, .05, .05), w.n)
        if corner is not None and m.l < 2:
            for sd in (1, -1): m.beam('paint', w.at(sd * (W + .03 - cw / 2), y0, .05), w.at(sd * (W + .03 - cw / 2), top, .05), w.u, cw, .03, corner, faces='flr' if m.l == 0 else 'f', out=w.n)


def lathe(m, part, cx, cz, prof, k, c, flat=False, turn=0., wrap=1., out=None):
    """turned or many-sided shapes: prof is a list of (radius, height); flat: every side keeps its own face"""
    r, y = np.array(prof, float).T; a = (np.arange(k + 1) + turn) / k * 2 * np.pi; D = np.stack([np.sin(a), 0 * a, np.cos(a)], 1); P = A(cx, 0, cz) + D[None] * r[:, None, None] + UP * y[:, None, None]; run = np.concatenate([[0], np.cumsum(np.hypot(np.diff(r), np.diff(y)))])
    if not flat: m.grid(part, P, np.stack(np.broadcast_arrays((a / 2 / np.pi * wrap)[None], -run[:, None]), -1), c, out=D[None].repeat(len(r), 0) + UP * .05); return
    for i in range(k):
        w = 2 * r * np.sin(np.pi / k); m.grid(part, P[:, i:i + 2], np.stack([np.stack([-w / 2, -run], 1), np.stack([w / 2, -run], 1)], 1) + A(.25, 0), c, out=unit(D[i] + D[i + 1]) + UP * .05 if out is None else out)


def onion(m, cx, cz, y, r, h, c, neck=.2, part='tin'):
    """a small dome with its point; returns the height of the tip"""
    k = {0: 14, 1: 8, 2: 5}[m.l]; f = [(neck, 0), (.62, .05), (.90, .16), (1., .30), (.93, .43), (.70, .57), (.42, .69), (.22, .80), (.10, .91), (.04, 1.)]; f = f if m.l == 0 else f[::3] if m.l == 1 else [f[0], f[3], f[6], f[-1]]
    lathe(m, part, cx, cz, [(r * a if i else neck * r * 1.6, y + h * b) for i, (a, b) in enumerate(f)], k, c, wrap=round(6 * r)); return y + h


def cross(m, cx, cz, y, h, c=(.55, .44, .18), n=A(0, 0, 1)):
    """the cross of the Russian churches, eight-ended"""
    n = np.asarray(n, float); u = np.cross(UP, n); o = A(cx, 0, cz); t = .045 if m.l < 2 else .07; q = 'fblr' if m.l == 0 else 'fb'; bar = lambda a, b, s: m.beam('tin', a, b, s, t, .03, c, faces=q, uv0=.1)
    bar(o + UP * (y - .1), o + UP * (y + h), u)
    if m.l < 2: m.stone(o + UP * (y + .02), A(.07, .07, .07), c, part='tin')
    for f, w in ((.78, .17), (.60, .32)) if m.l < 2 else ((.62, .32), ): bar(o + UP * (y + h * f) - u * w * h, o + UP * (y + h * f) + u * w * h, UP)
    if m.l < 2: bar(o + UP * (y + h * .33) - u * .17 * h, o + UP * (y + h * .23) + u * .17 * h, UP)


@looks_out
def louvre(m, w, u, y, W, H, out, frame, c=(.35, .34, .30), casing=.12):
    """the opening of a belfry: a white frame, slanting boards, dark behind"""
    a, b, top = u - W / 2, u + W / 2, y + H; at = w.at; f = np.asarray(frame, float)
    m.quad('boards', at(A(a - casing, b + casing, b + casing, a - casing) if m.l == 2 else A(a, b, b, a), A(y, y, top, top), out + (.02 if m.l else -.06)), [[0, 0], [1, 0], [1, 1], [0, 1]], (.04, .04, .04) if m.l < 2 else (.16, .16, .15), w.n)
    if m.l == 0:
        n = int(H / .17)
        for i in range(n): v = y + (i + .5) * H / n; m.quad('paint', at(A(a, b, b, a), A(v - .065, v - .065, v + .065, v + .065), A(out + .02, out + .02, out - .05, out - .05)), [[0, 0], [W, 0], [W, .12], [0, .12]], c, w.n + UP)
    if m.l < 2:
        for sd, x in ((-1, a), (1, b)): m.beam('paint', at(x + sd * casing / 2, y - .02, out + .02), at(x + sd * casing / 2, top + .02, out + .02), w.u, casing, .035, f, faces='flre' if m.l == 0 else 'f')
        for v in (y - .05, top + casing / 2): m.beam('paint', at(a - casing, v, out + .025), at(b + casing, v, out + .025), UP, casing, .05, f, faces='flre' if m.l == 0 else 'f')


def lace(m, a, b, down, n, h, base, part='paint', c=(1, 1, 1), t=.02, kind='saw', every=.12, under=True):
    """a board with a carved lower edge from a to b; near only the pattern is cut, further off it is a plain band"""
    a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); d = (b - a) / L; k = max(2, int(round(L / every))); s0 = .3
    if m.l: us = np.linspace(0, L, 3 if m.l == 1 else 2); hs = np.full(len(us), base + h * .5)
    else:
        f = {'saw': A(0, 1), 'wave': A(.05, .75, 1, .75), 'drop': A(0, .55, 1, .55)}[kind]; us = np.append((np.arange(k)[:, None] + np.arange(len(f)) / len(f)).ravel(), k) / k * L; hs = base + h * np.append(np.tile(f, k), f[0])
    P = np.stack([a + d * us[:, None], a + d * us[:, None] + down * hs[:, None]]); uv = np.stack([np.stack([us + s0, us * 0 + .02], 1), np.stack([us + s0, hs + .02], 1)]); m.grid(part, P + n * t, uv, c, out=n)
    if m.l == 0 and under: m.grid(part, np.stack([P[1], P[1] + n * t]), np.stack([uv[1], uv[1] + A(0, .02)]), np.asarray(c) * .7, N=np.broadcast_to(down, (2, len(us), 3)))


# ---- windows and doors
@looks_out
def window(m, w, u, y, W, H, out, frame=(1, 1, 1), sash=(.95, .95, .92), shut=None, crown=None, apron=False, panes=(2, 3), casing=.13, room=None, part='paint', ajar=None):
    """glass W x H with its sill at y: a lined hole, a sash with bars, a casing on the wall; crown: 'carved', 'gable' or 'board'; shut: colour of the open shutters"""
    q = m.rng('win', w.key, round(u, 2), round(y, 2)); a, b, top = u - W / 2, u + W / 2, y + H; f = np.asarray(frame, float); sh = np.asarray(sash, float); at = w.at; C = casing; room = q.integers(4) if room is None else room; gx = lambda r: (room * .25 + .004 + A(0, .242, .242, 0), (.5 * r) + A(.496, .496, .004, .004))
    deep = out - .10 if m.l == 0 else out - .02
    if m.l == 2:
        o = out + .045; m.quad(part, at(A(a - C, b + C, b + C, a - C), A(y - C, y - C, top + C * 1.25, top + C * 1.25), o), [[0, 0], [1, 0], [1, 1], [0, 1]], f * .85, w.n); U, V = gx(1); m.quad('glass', at(A(a, b, b, a), A(y, y, top, top), o + .03), np.stack([U, V], 1), (.8, .8, .8), w.n)
        if shut is not None:
            for sd in (-1, 1): e = u + sd * (W / 2 + C + W * .24); m.quad(part, at(e + A(-1, 1, 1, -1) * W * .23, A(y, y, top, top), o), [[0, 0], [.4, 0], [.4, 1], [0, 1]], np.asarray(shut, float) * .85, w.n)
        return
    U, V = gx(0 if m.l == 0 else 1); m.quad('glass', at(A(a, b, b, a), A(y, y, top, top), deep), np.stack([U, V], 1), (1, 1, 1), w.n)
    fr = out + .035
    if m.l == 0:
        for p0, p1, n in (((a, y), (a, top), w.u), ((b, top), (b, y), -w.u), ((a, top), (b, top), -UP), ((b, y), (a, y), UP)): m.quad(part, [at(*p0, fr), at(*p1, fr), at(*p1, deep), at(*p0, deep)], [[0, 0], [1, 0], [1, .12], [0, .12]], sh * .62, n)
        bar = lambda p, r, wd, th, cc=sh, o=deep + .012: m.beam(part, at(*p, o), at(*r, o), w.u if p[0] == r[0] else UP, wd, th, cc, faces='flr')
        for x in (a + .025, b - .025): bar((x, y), (x, top), .05, .03)
        for v in (y + .03, top - .025): bar((a, v), (b, v), .055, .03)
        for i in range(1, panes[0]): bar((a + W * i / panes[0], y), (a + W * i / panes[0], top), .055 if panes[0] == 2 else .03, .03)
        for i in range(1, panes[1]): bar((a, y + H * i / panes[1]), (b, y + H * i / panes[1]), .024, .022)
    fc = 'flre' if m.l == 0 else 'f'; o = out + .02
    for sd, x in ((-1, a), (1, b)): m.beam(part, at(x + sd * C / 2, y - .02, o), at(x + sd * C / 2, top + .02, o), w.u, C, .035, f * q.uniform(.9, 1), faces=fc)
    m.beam(part, at(a - C, top + C * .45, o + .004), at(b + C, top + C * .45, o + .004), UP, C * .95, .04, f, faces=fc)
    m.beam(part, at(a - C - .03, y - .05, o + .02), at(b + C + .03, y - .05, o + .02), UP, .06, .085, f * .95, faces='flre' if m.l == 0 else 'fl')
    if crown and m.l == 0:
        u0, u1 = a - C - .05, b + C + .05; us = np.linspace(0, 1, 21); v = np.abs(us * 2 - 1); z = top + C * .92
        rise = {'carved': .07 + .13 * np.exp(-(v / .30) ** 2) + .07 * np.exp(-((v - .62) / .13) ** 2) + .025 * np.cos(us * 40), 'gable': .05 + .20 * (1 - v) * (v < .82) + .02, 'board': np.full(21, .05)}[crown]; P = np.stack([at(u0 + (u1 - u0) * us, z, o), at(u0 + (u1 - u0) * us, z + rise, o)]); uv = np.stack([np.stack([us, us * 0], 1), np.stack([us, rise], 1)]) * .9
        m.grid(part, P + w.n * .03, uv, f * .97, out=w.n); m.grid(part, np.stack([P[1], P[1] + w.n * .03]), np.stack([uv[1], uv[1] + A(0, .03)]), f * .8, N=np.broadcast_to(UP, (2, 21, 3))); m.beam(part, at(u0 - .02, z + .01, o + .025), at(u1 + .02, z + .01, o + .025), UP, .035, .075, f, faces='flre')
        if crown == 'gable':
            for sd in (-1, 1): m.beam(part, at(u + sd * (u1 - u0) * .52, z + .05, o + .035), at(u, z + .30, o + .035), UP, .035, .06, f, faces='flre')
    elif crown: m.quad(part, at(A(a - C, b + C, u + W * .3, u - W * .3), A(top + C * .9, top + C * .9, top + C + .10, top + C + .10), o + .02), [[0, 0], [1, 0], [.8, .2], [.2, .2]], f * .95, w.n)
    if apron: lace(m, at(a - C, y - .08, o - .01), at(b + C, y - .08, o - .01), -UP, w.n, .10, .05, part, f * .95, .022, 'drop', (W + 2 * C) / 5)
    if shut is not None:
        for sd, x in ((-1, a - C), (1, b + C)):
            t = q.uniform(.03, .30); dv = w.u * sd * np.cos(t) + w.n * np.sin(t); wd = W * .5; p = at(x, 0, o + .03) + dv * (wd / 2 + .01); nn = unit(w.n - dv * (w.n @ dv)); cs = np.asarray(shut, float) * q.uniform(.85, 1); m.beam(part, p + UP * y, p + UP * top, dv, wd, .025, cs, faces='fblr' if m.l == 0 else 'f')
            if m.l == 0:
                for v0, v1 in ((y + .02, y + .08), (y + H * .5 - .03, y + H * .5 + .03), (top - .08, top - .02)): e = p + nn * .02; m.beam(part, e - dv * wd / 2 + UP * (v0 + v1) / 2, e + dv * wd / 2 + UP * (v0 + v1) / 2, UP, v1 - v0, .018, cs * .97, faces='flr')
                for e in (-1, 1): m.beam(part, p + nn * .02 + dv * e * (wd / 2 - .03) + UP * y, p + nn * .02 + dv * e * (wd / 2 - .03) + UP * top, dv, .06, .016, cs * .97, faces='flr')


@looks_out
def door(m, w, u, y, W, H, out, c=(1, 1, 1), frame=(1, 1, 1), open_=0., hinge=1, part='boards', fpart='boards', casing=.12, brace=True, room=True, double=False, up=False, lit=.12, deep=2.4):
    """a plank door in its frame; open_ in radians to the outside, behind it a dark room"""
    q = m.rng('door', w.key, round(u, 2)); a, b, top = u - W / 2, u + W / 2, y + H; at = w.at; c = np.asarray(c, float); f = np.asarray(frame, float); o = out + .02
    if m.l == 2:
        c = c * getattr(m, 'dim', {}).get(w.key, 1.); f = f * getattr(m, 'dim', {}).get(w.key, 1.); m.quad(fpart, at(A(a - casing, b + casing, b + casing, a - casing), A(y, y, top + casing, top + casing), out + .045), [[0, 0], [1, 0], [1, 1], [0, 1]], f * .8, w.n); m.quad(part, at(A(a, b, b, a), A(y, y, top, top), out + .075), [[y, a], [y, b], [top, b], [top, a]], c * (.8 - .72 * (open_ > .5)), w.n); return
    if room and (open_ > .02 or m.l == 0):
        D = deep; k = lit
        for p, n, z in (((A(a, a, a, a)), w.u, 1), ((A(b, b, b, b)), -w.u, 1)): m.quad('boards', at(p, A(y, top, top, y), A(o, o, -D, -D)), [[0, 0], [2, 0], [2, 2], [0, 2]], np.array([[.35] * 3, [.3] * 3, [.03] * 3, [.05] * 3]) * k * 3, n)
        m.quad('boards', at(A(a, b, b, a), y + .02, A(o, o, -D, -D)), [[0, 0], [0, 1], [2, 1], [2, 0]], np.array([[1.] * 3, [1.] * 3, [.10] * 3, [.10] * 3]) * k * 3, UP); m.quad('boards', at(A(a, b, b, a), top, A(o, o, -D, -D)), [[0, 0], [0, 1], [2, 1], [2, 0]], (.03, .03, .03), -UP); m.quad('boards', at(A(a, b, b, a), A(y, y, top, top), -D), [[0, 0], [1, 0], [1, 1], [0, 1]], (.05, .045, .04), w.n)
    fc = 'flre' if m.l == 0 else 'f'
    for sd, x in ((-1, a), (1, b)): m.beam(fpart, at(x + sd * casing / 2, y - .02, o), at(x + sd * casing / 2, top, o), w.u, casing, .05, f, faces=fc)
    m.beam(fpart, at(a - casing, top + casing / 2, o + .003), at(b + casing, top + casing / 2, o + .003), UP, casing, .05, f, faces=fc)
    if m.l == 0: m.beam('boards', at(a, y - .03, o - .06), at(b, y - .03, o - .06), UP, .10, .20, (.8, .74, .66), faces='flr')
    leaves = [(hinge, W, open_)] if not double else [(-1, W / 2, open_), (1, W / 2, open_ * .82)]
    for hg, wd, an in leaves:
        p = at(u + hg * W / 2, 0, o - .005); dv = -w.u * hg * np.cos(an) + w.n * np.sin(an); nn = w.n * np.cos(an) + w.u * hg * np.sin(an); n = max(2, round(wd / .17))
        if m.l: m.quad(part, [p + UP * (y + .02), p + dv * wd + UP * (y + .02), p + dv * wd + UP * (top - .01), p + UP * (top - .01)], [[y, 0], [y, wd], [top, wd], [top, 0]], c * .92, nn); m.quad(part, [p + UP * (y + .02), p + dv * wd + UP * (y + .02), p + dv * wd + UP * (top - .01), p + UP * (top - .01)], [[y, 0], [y, wd], [top, wd], [top, 0]], c * .6, -nn); continue
        for i in range(n):
            e = p + dv * wd * (i + .5) / n; m.beam(part, e + UP * (y + .02 + q.uniform(0, .015)), e + UP * (top - .012 - q.uniform(0, .01)), dv, wd / n - .004, .03, c * q.uniform(.82, 1.04), faces='fblre')
        s_ = -1 if an > .3 else 1
        for v in (y + .28, top - .28): m.beam(part, p + dv * .04 + nn * .032 * s_ + UP * v, p + dv * (wd - .05) + nn * .032 * s_ + UP * v, UP, .12, .03, c * .9, faces='fblre')
        if brace: m.beam(part, p + dv * .06 + nn * .032 * s_ + UP * (y + .34), p + dv * (wd - .07) + nn * .032 * s_ + UP * (top - .34), UP, .11, .028, c * .88, faces='fblre')
        for v in (y + .28, top - .28): m.beam('tin', p + nn * .02 + UP * v, p + dv * wd * .6 + nn * .02 + UP * v, UP, .035, .008, (.10, .085, .075), faces='f', uv0=.1)
        m.beam('tin', p + dv * (wd - .10) + nn * .045 + UP * (y + H * .47), p + dv * (wd - .10) + nn * .045 + UP * (y + H * .47 + .16), dv, .02, .03, (.10, .085, .075), faces='flr', uv0=.1)


def chimney(m, x, z, y0, y1, w=.5, d=.5, lime=False, c=(1, 1, 1)):
    """bricks, two rows standing out near the top, a black hole"""
    part = 'lime' if lime else 'brick'; c = np.asarray(c, float); k = 1.4 if not lime else 1.; q = m.rng('chim', round(z, 2))
    def box(a, b, w, d, cc, cap=True):
        for i, key in enumerate(('zp', 'xp', 'zm', 'xm')):
            e = Wall(key, w / 2, d / 2, x, z); h = e.half; ys = A(a, (a + b) / 2, b) if m.l == 0 and b - a > .6 else A(a, b); us = A(-h, h); m.grid(part, e.at(us[None].repeat(len(ys), 0), ys[:, None].repeat(2, 1), np.zeros((len(ys), 2))), np.stack(np.broadcast_arrays(us[None] * k + i * .37, -ys[:, None] * k), -1), cc, out=e.n)
        if cap: m.quad(part, [A(x - w / 2, b, z - d / 2), A(x + w / 2, b, z - d / 2), A(x + w / 2, b, z + d / 2), A(x - w / 2, b, z + d / 2)], [[0, 0], [w * k, 0], [w * k, d * k], [0, d * k]], cc * .8, UP)
    if m.l == 2: box(y0, y1, w * 1.04, d * 1.04, c * .92)
    else:
        box(y0, y1 - .30, w, d, c, False); box(y1 - .30, y1 - .16, w + .10, d + .10, c * .95); box(y1 - .16, y1, w + .02, d + .02, c * .8)
        for sx in (1, -1): m.quad(part, [A(x - w / 2 - .05, y1 - .30, z - d / 2 - .05), A(x + w / 2 + .05, y1 - .30, z - d / 2 - .05), A(x + w / 2 + .05, y1 - .30, z + d / 2 + .05), A(x - w / 2 - .05, y1 - .30, z + d / 2 + .05)], [[0, 0], [1, 0], [1, 1], [0, 1]], c * .4, -UP); break
    r = .5 * w - .13; m.quad('tin', [A(x - r, y1 + .004, z - r), A(x + r, y1 + .004, z - r), A(x + r, y1 + .004, z + r), A(x - r, y1 + .004, z + r)], [[.1, .1], [.2, .1], [.2, .2], [.1, .2]], (.01, .01, .01), UP)


def steps(m, w, u, y1, out, wide=1.2, n=2, part='boards', c=(.95, .9, .82), stone=False):
    if m.l == 2: return
    for i in range(n):
        h = y1 * (n - i) / (n + 1) if n > 1 else y1 * .5; o = out + .16 + i * .27; p = w.at(u, h, o)
        if stone: m.slab(w.at(u, h, o + .04 * i), w.u, w.n, wide * (.62 + .22 * i), .36, h + .25, A(.62, .59, .56))
        else:
            m.beam(part, p - w.u * wide / 2, p + w.u * wide / 2, w.n, .27, .045, c, faces='fblre' if m.l == 0 else 'fl')
            if m.l == 0:
                for sd in (-1, 1): m.beam(part, w.at(u + sd * (wide / 2 - .08), -.3, o), w.at(u + sd * (wide / 2 - .08), h, o), w.u, .1, .1, np.asarray(c) * .8, faces='fblr')
