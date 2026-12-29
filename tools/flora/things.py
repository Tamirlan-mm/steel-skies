"""What the harvest leaves standing: stooks of rye, haycocks, the stack with its pole, the drying rack; and stubble.

  python things.py <out folder> <parts folder> [kind ...]
One sheet for all of them (harvest_c/_n.png), drawn with leaf.gdshader (sway is nought)."""
import json, os, sys
import numpy as np
from crops import *

TOP = 1.13
HIGH = {'stook': 1.55, 'haycock': 1.35, 'haystack': 4.3, 'hayrack': 2.5}


def straws(g, r, n, W, H, L, w, cols, flat=.35, curve=.9, thick=.05):
    """A heap of dry stalks lying every way, filling W x H and running over its edges, so that the picture mirrors well."""
    for _ in range(n):
        a = r(0, 6.283); d = np.array([math.cos(a), math.sin(a) * flat - .12, 0]); p = np.array([r(-.6, .6) * W, r(-.1, 1.1) * H, r(0, thick)]); q = [p]; d = d / np.linalg.norm(d); b = r.n(curve)
        for i in range(5): c, s = math.cos(b / 5), math.sin(b / 5); d = np.array([d[0] * c - d[1] * s, d[0] * s + d[1] * c, r.n(.08)]); q.append(q[-1] + d * L / 5 * r(.7, 1.2))
        c = np.asarray(r.pick(cols)) * r(.72, 1.15); ribbon(g, q, np.array([.7, 1, 1, 1, .8, .2]) * w * r(.5, 1.2), c, face=[r.n(.3), r.n(.3), 1])


def sheaf(g, r, H=1.35, n=240, rad=.115):
    """A bound sheaf of rye: spread at the foot, drawn in by its band, the ears nodding out at the top."""
    tie = .52 * H
    for i in range(n):
        a = i * 2.39996; k = math.sqrt((i + .5) / n); o = np.array([math.cos(a), 0, math.sin(a)]); foot = o * rad * 1.25 * k; mid = o * rad * .70 * k + UP * tie; h = H * r(.86, 1.02); top = o * rad * (1.25 + .4 * r(0, 1)) * k + UP * (h - .10); c = mixc((.62, .52, .30), (.74, .62, .38), r(0, 1)) * r(.8, 1.1)
        q = np.array([foot, foot * .45 + mid * .55 - UP * tie * .05, mid, mid * .5 + top * .5 + o * .012 * k, top]); tube(g, q, [.0019, .0019, .0017, .0015, .0011], 3, c); ear(g, r, q[-1], unit(q[-1] - q[-2] + o * .1), r(.09, .12), (.71, .60, .39), .040, (.77, .66, .44), rows=9, wide=.0085, bend=r(.8, 2.4))
    for z in (-.012, .012): t = np.linspace(0, 6.283, 18); tube(g, np.stack([np.cos(t) * rad * .74, np.full(18, tie + z), np.sin(t) * rad * .74], 1), [.012] * 18, 5, (.60, .50, .28))


def even(prof, tile, step=3):
    """The outline cut so that every fold of the mirrored picture falls on a ring of points: rows evenly along it, a fold after every `step`."""
    p = np.asarray(prof, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; k = max(1, round(d[-1] / tile)) * step; t = np.linspace(0, d[-1], k + 1); return np.stack([np.interp(t, d, p[:, 0]), np.interp(t, d, p[:, 1])], 1)


def lathe(m, c, prof, r, sides, tile, lump=.0, sq=(1., 1.), top=True, turn=0., at=(0, 0, 0)):
    """A heap: prof = [(height, radius)...]; the cell c mirrored over it, one picture every `tile` metres."""
    u0, v0, u1, v1 = c['uv']; e = .004; u0, v0, u1, v1 = u0 + e, v0 + e, u1 - e, v1 - e; ph = r.g.uniform(0, 6.28, 4); prof = even(prof, tile); n = len(prof); sides = 2 * max(1, round(2 * math.pi * max(p[1] for p in prof) / tile / 2)) * max(2, round(sides / 6)); P = np.zeros((n, sides + 1, 3)); UV = np.zeros((n, sides + 1, 2)); R0 = max(p[1] for p in prof); around = max(2, 2 * round(2 * math.pi * R0 / tile / 2)); run = 0
    for i, (y, q) in enumerate(prof):
        if i: run += math.hypot(y - prof[i - 1][0], q - prof[i - 1][1])
        for k in range(sides + 1):
            a = k / sides * 6.28319; z = q * (1 + lump * (math.sin(a * 2 + ph[0] + y) * .5 + math.sin(a * 3 + ph[1] - y * 1.7) * .4 + math.sin(a * 5 + ph[2] + y * 3) * .25)); P[i, k] = [math.cos(a) * z * sq[0], y, math.sin(a) * z * sq[1]]; f = lambda x: 1 - abs(x % 2 - 1); UV[i, k] = [u0 + (u1 - u0) * f(k / sides * around + turn), v0 + (v1 - v0) * f(i / 3 + 1)]
    du, dv = np.gradient(P, axis=1), np.gradient(P, axis=0); du[:, 0] = du[:, -1] = (P[:, 1] - P[:, -2]) / 2; N = unit(np.cross(dv, du)); N *= np.sign((N * (P * [1, 0, 1] + UP * .01)).sum(-1, keepdims=True) + 1e-9); q = sides + 1; i, k = np.meshgrid(np.arange(n - 1), np.arange(sides), indexing='ij'); v = (i * q + k).ravel(); T = np.concatenate([np.stack([v, v + 1, v + q], 1), np.stack([v + 1, v + q + 1, v + q], 1)]); m.add(P.reshape(-1, 3) + at, N.reshape(-1, 3), UV, T, .5); return P + at, N


def fringe(m, cells, r, P, N, n, size, ymin=.0, down=.5):
    """Loose wisps over a heap, so that its edge is hay and not a line."""
    i = r.g.integers(0, P.shape[0], n); k = r.g.integers(0, P.shape[1], n)
    for a, b in zip(i, k):
        p, q = P[a, b], N[a, b]
        if p[1] < ymin: continue
        d = unit(q * .7 + r.v(.5) - UP * down * r(0, 1)); c = r.pick(cells); s = size * r(.6, 1.2); h = Geo(); blade(h, p - q * .04 * s, d, q + r.v(.4), s, s * c['w'] / c['h'], c['uv'], 0, (1, 1, 1), 2, 2, 0, .4); A, B, U, _, T, _ = h.flat(); m.add(A, B * np.sign(B[:, 1:2] + .2) * .5 + q * .7, U, T, r(0, 1))


def pole(m, c, a, b, r0, r1, sides=6):
    h = Geo(); tube(h, [a, (np.asarray(a, float) + b) / 2, b], [r0, (r0 + r1) / 2, r1], sides, (1, 1, 1), uv=(1., .9)); P, N, UV, _, T, _ = h.flat(); u = c['uv']; UV = np.stack([u[0] + (u[2] - u[0]) * (.05 + .9 * np.abs(UV[:, 0] % 2 - 1)), u[1] + (u[3] - u[1]) * (.05 + .9 * np.abs(UV[:, 1] % 2 - 1))], 1); m.add(P, N, UV, T, .5)


def sheet(r):
    sh = Shelf(2048); hay = [(.60, .60, .40), (.69, .65, .45), (.73, .67, .48), (.53, .56, .35), (.64, .56, .40)]
    g = Geo(); straws(g, r, 11000, 1.2, 1.2, .38, .0046, hay, thick=.10); shade(g, [], .6, bias=.004, soft=.02, res=1100, dirs=18, front=(0, .35, .94)); s = shot(g, [], (-.55, .05, .55, 1.15), (1024, 1024)); sh.paste('hay', s['c'], np.ones_like(s['a']), s['n'], 1.1, 1.1)
    for i in range(3):
        g = Geo(); sheaf(g, r, 1.35 * r(.96, 1.03)); sh.bake(f'sheaf{i}', g, .64, 1.42, 464, 1024 if i == 9 else 1024, much=.75) if i < 2 else None
    for i in range(3): # wisps
        g = Geo()
        for _ in range(34): o = np.array([r.n(.35), 1, r.n(.3)]); q = arc(r, (r.n(.05), 0, 0), o, r(.25, .5), 6, r(-.2, .8), .5); ribbon(g, q, np.array([1, 1, 1, .9, .7, .5, .1]) * .0065, np.asarray(r.pick(hay)) * r(.75, 1.15), face=[r.n(.4), 0, 1])
        sh.bake(f'wisp{i}', g, .5, .5, 256, 256, much=.3)
    g = Geo() # weathered wood
    for i in range(60): x = -.05 + .1 * i / 60; ribbon(g, [[x + r.n(.0005), y, r(0, .002)] for y in np.linspace(-.05, 1.05, 6)], [.0025 * r(.6, 1.6)] * 6, np.array([.43, .39, .34]) * r(.55, 1.15), face=[r.n(.5), 0, 1])
    s = shot(g, [], (-.045, 0, .045, .9), (128, 256)); sh.paste('wood', s['c'], np.ones_like(s['a']), s['n'], .09, .9); return sh


def sheaves(m, sh, r, p, lean, yaw, size=1., n=3, solid=True):
    """One sheaf: crossing pictures round a core. lean: the vector its top moves by."""
    for i in range(n): k = Low(); upright(k, sh.cells[f'sheaf{int(r(0, 2))}'], 0, 0, yaw + i * math.pi / n, 3, size, (0, 0), i / n); P = k.P[0]; y = P[:, 1:2] / 1.35; m.add(P + np.asarray(p) + np.asarray(lean) * y * [1, 0, 1] - UP * (np.linalg.norm(lean) ** 2 * .35 * y), k.N[0], k.UV[0], k.T[0] , i / n)


def stook(sh, r, v):
    m = Low(); n = 9 - v % 2
    for i in range(n): # a ring of sheaves set against one another
        a = i * 6.283 / n + r.n(.1); o = np.array([math.cos(a), 0, math.sin(a)]); sheaves(m, sh, r, o * .46, -o * r(.30, .36), a + 1.57)
    c = sh.cells['sheaf0']; # the cap: one sheaf broken open over them, ears down
    for i in range(9): a = i * 6.283 / 9 + r.n(.15); o = np.array([math.cos(a), 0, math.sin(a)]); h = Geo(); u = c['uv']; blade(h, UP * r(1.50, 1.56) - o * .08, o * .75 - UP * .35, UP + o * .4, .74, .50, (u[0], u[1] + (u[3] - u[1]) * .5, u[2], u[3]), 0, (1, 1, 1), 3, 2, 0, .8); P, N, UV, _, T, _ = h.flat(); m.add(P, N * .6 + UP * .6, UV, T, .5)
    return m


def cock(sh, r, v, plain=False):
    m = Low(); H = r(1.2, 1.4); W = r(.82, .95); prof = [(-.05, W * .90), (.12, W), (.38, W * 1.0), (.68, W * .90), (.93, W * .70), (1.10, W * .46), (1.20, W * .22), (1.23, .02)]; P, N = lathe(m, sh.cells['hay'], [(y * H / 1.3, q) for y, q in prof], r, 14, 1.1, .10, (1, r(.86, 1.05)), turn=int(r(0, 2))); w = [sh.cells[f'wisp{i}'] for i in range(3)]; fringe(m, w, r, P[1:], N[1:], 8 if plain else 60, .42, down=.9); return m


def stack(sh, r, v, plain=False):
    m = Low(); H = r(3.6, 4.0); W = r(1.55, 1.8); prof = [(-.05, W * .90), (.25, W * .94), (.9, W * .99), (1.5, W), (2.1, W * .95), (2.7, W * .77), (3.2, W * .52), (3.6, W * .24), (3.8, W * .07)]; P, N = lathe(m, sh.cells['hay'], [(y * H / 3.8, q) for y, q in prof], r, 18, 1.15, .07, (1, r(.9, 1.05)), turn=int(r(0, 2))); w = [sh.cells[f'wisp{i}'] for i in range(3)]; fringe(m, w, r, P[1:], N[1:], 14 if plain else 120, .5, down=1.1); l = np.array([r.n(.05), 0, r.n(.05)]); pole(m, sh.cells['wood'], (0, 0, 0), UP * (H + r(.45, .7)) + l * 2, .055, .035)
    for i in range(4): a = i * 1.57 + r.n(.3); o = np.array([math.cos(a), 0, math.sin(a)]); pole(m, sh.cells['wood'], UP * (H - .05) + o * .10, o * W * 1.02 + UP * H * .52, .022, .014, 4) # hung poles hold the top
    return m


def rack(sh, r, v):
    """Zārds: posts and rails; loaded with hay (0, 1) or bare (2)."""
    m = Low(); L = 4.6; W = .95; H = 2.3
    for x in np.linspace(-L / 2, L / 2, 4):
        for z in (-1, 1): pole(m, sh.cells['wood'], (x + r.n(.04), -.1, z * W), (x + r.n(.05), H + r(.05, .25), -z * .10), .050, .036)
    for k, t in enumerate((.22, .48, .74)):
        for z in (-1, 1): pole(m, sh.cells['wood'], (-L / 2 - .35, t * H + r.n(.03), z * W * (1 - t * 1.05) + z * .05), (L / 2 + .35, t * H + r.n(.03), z * W * (1 - t * 1.05) + z * .05), .034, .026, 5)
    pole(m, sh.cells['wood'], (-L / 2 - .4, H * .985, 0), (L / 2 + .4, H * .985, 0), .036, .028, 5)
    if v < 2:
        w = [sh.cells[f'wisp{i}'] for i in range(3)]; c = sh.cells['hay']; n = 11; u0, v0, u1, v1 = c['uv']; e = .004
        prof = np.array([(-W * 1.06, .42), (-W * 1.12, .70), (-W * .90, 1.15), (-W * .62, 1.65), (-W * .30, 2.15), (0, 2.42), (W * .30, 2.15), (W * .62, 1.65), (W * .90, 1.15), (W * 1.12, .70), (W * 1.06, .42)]); prof = even(prof[:, ::-1], 1.1)[:, ::-1]; n = len(prof); k = 12; ph = r.g.uniform(0, 6.28, 4); P = np.zeros((n, k + 1, 3)); UV = np.zeros((n, k + 1, 2)); f = lambda x: 1 - abs(x % 2 - 1)
        for i in range(n):
            for j in range(k + 1): x = (j / k - .5) * L * .97; q = 1 + .10 * math.sin(x * 1.9 + ph[0] + i * .5) + .07 * math.sin(x * 4.1 + ph[1] - i); end = 1 - .10 * (abs(j / k - .5) * 2) ** 6; P[i, j] = [x + .05 * math.sin(i * 1.7 + ph[2]), prof[i, 1] * end * (.97 + .03 * q), prof[i, 0] * q * end]; UV[i, j] = [u0 + e + (u1 - u0 - 2 * e) * f(j / 3), v0 + e + (v1 - v0 - 2 * e) * f(i / 3)]
        N = unit(np.cross(np.gradient(P, axis=1), np.gradient(P, axis=0))); N *= np.sign((N * (P - UP * .8) * [0, 1, 1]).sum(-1, keepdims=True) + 1e-9); q = k + 1; i, j = np.meshgrid(np.arange(n - 1), np.arange(k), indexing='ij'); t = (i * q + j).ravel(); m.add(P.reshape(-1, 3), N.reshape(-1, 3), UV, np.concatenate([np.stack([t, t + 1, t + q], 1), np.stack([t + 1, t + q + 1, t + q], 1)]), .5); fringe(m, w, r, P, N, 130, .48, down=1.4)
        for z in (0, k): # the open ends
            for i in range(9): fringe(m, w, r, P[1 + i:2 + i, z:z + 1], np.broadcast_to(np.array([1. if z else -1., 0, 0]), (1, 1, 3)), 3, .55, down=1.2)
    return m


MAKE = {'stook': (stook, 3), 'haycock': (cock, 3), 'haystack': (stack, 2), 'hayrack': (rack, 3)}


def orient(d):
    """Faces turned the way their normals look."""
    P, N, T = d['pos'], d['nor'], d['ix'].astype('i4'); g = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); f = (g * N[T].mean(1)).sum(1) < 0; T[f] = T[f][:, [0, 2, 1]]; d['ix'] = T.astype('u4'); return d


def main():
    out, parts = sys.argv[1:3]; r = R(77); sh = sheet(r); far = {}; todo = {}
    q = lambda x: (x.clip(0, 1) * 255 + .5).astype(np.uint8); pic = Pic(q(np.dstack([sh.c, sh.a])), q(sh.n)); small = {'stook': (208, 208), 'haycock': (208, 176), 'haystack': (208, 256), 'hayrack': (384, 208)}
    for k, (f, many) in MAKE.items():
        H = HIGH[k]
        for v in range(many):
            was = r.g.bit_generator.state; m = f(sh, r, v); todo[k, v] = [m]
            if k in ('haycock', 'haystack'): now = r.g.bit_generator.state; r.g.bit_generator.state = was; todo[k, v].append(f(sh, r, v, True)); r.g.bit_generator.state = now      # the same heap with hardly a wisp: crossed pictures throw stripes of shadow on each other
            P, N, UV, T = (np.concatenate(x) for x in (m.P, m.N, m.UV, m.T)); g = Geo(); g.add(P, unit(N), UV, np.ones(3), T, 0); W = max(np.ptp(P[:, 0]), np.ptp(P[:, 2])) * 1.03
            for a in range(2):
                s = shot(g, [pic], (-W / 2, 0, W / 2, H * TOP), small[k], az=a * math.pi / 2, ss=5); l = sky(g, [pic], P, 20, 400, .03, .1); far[k, v, a] = (s, W)
    for (k, v, a), (s, W) in far.items(): sh.paste(f'{k}{v}{a}', s['c'], s['a'], s['n'], W, HIGH[k] * TOP)
    size = sh.S; h = sh.trim(); sh.save(f'{out}/harvest')
    for k, (f, many) in MAKE.items():
        arrays = {}; H = HIGH[k]; tris = []
        for v in range(many):
            for l in range(len(todo[k, v]), 3):
                b = Low()
                for a in range(2): upright(b, sh.cells[f'{k}{v}{a}'], 0, 0, a * math.pi / 2, 3 if l == 1 else 2, ph=.5)
                if l == 1 and k != 'hayrack':
                    for a in range(2): upright(b, sh.cells[f'{k}{v}{a}'], 0, 0, a * math.pi / 2 + math.pi / 4, 3, ph=.5)
                todo[k, v].append(b)
            tris.append([m.tris for m in todo[k, v]])
            for l, m in enumerate(todo[k, v]):
                d = orient(m.mesh(H, dark=.5)); d['uv'][:, 1] *= size / h; d['uv2'][:] = 0
                for a, x in d.items(): arrays[f'{k}_{v}_leaf_{l}/{a}'] = x
        P = arrays[f'{k}_0_leaf_0/pos']; rad = float(np.abs(P[:, [0, 2]]).max()); kit = {'class': 'thing', 'leaf': 'harvest', 'high': H, 'many': many, 'stem': 0, 'egg': [round(rad / H, 3), .5, .5], 'wide': round(rad, 2), 'tint': [1, 1, 1], 'far': {'stook': [140, 420, 1400], 'haycock': [140, 420, 1400], 'haystack': [140, 420, 2600], 'hayrack': [280, 600, 1800]}[k], 'topples': False, 'crushes': True, 'hides': 4. if k != 'hayrack' else 3., 'natural': [H * .92, H * 1.06], 'tris': tris[0]}
        np.savez(f'{parts}/{k}.npz', **arrays); json.dump(dict(kind=k, kit=kit), open(f'{parts}/{k}.json', 'w'), indent=1, default=float); print(k, tris, 'sheet', size, 'x', h, flush=True)


if __name__ == '__main__': main()
