"""What the kill cam shows behind the armour: engine, gearbox, tanks, racks, breech, men, rounds.

    <python with numpy, scipy, skimage and bpy> tools/godot/guts.py

Every module is made to the size of the box the damage is reckoned with (sim/internals.gd), so
what is drawn stands where the round really meets it. Drawn from the general layout of the
machines, not measured parts: the T-34's own inside comes with its museum model.
Colour in the vertices, their fourth number is how much light gets to them.
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import write_glb

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../godot/assets/t34'))
V = lambda *a: np.array(a, float)
STEEL, DARK, CAST, ALU, BRASS, COPPER, GREEN, RED, BLACK, IVORY, RUBBER = [V(*c) / 255 for c in ((122, 120, 116), (52, 52, 54), (84, 86, 82), (150, 150, 146), (172, 138, 66), (150, 92, 60), (74, 82, 52), (128, 44, 34), (30, 30, 32), (196, 188, 160), (26, 25, 24))]


# ---- plain parts: lists of (points, normals, triangles, colour)

def lathe(prof, a, axis, col, seg=28):
    """prof: (how far along, radius); a: where it starts."""
    a = V(*a); ax = V(*axis); ax /= np.linalg.norm(ax); u = np.cross(ax, V(0, 1, 0) if abs(ax[1]) < .9 else V(1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(ax, u)
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False); ring = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w; P = []; N = []; I = []
    for (l0, r0), (l1, r1) in zip(prof[:-1], prof[1:]):
        if abs(l1 - l0) + abs(r1 - r0) < 1e-7: continue
        n = ring * (l1 - l0) - ax * (r1 - r0); n /= np.linalg.norm(n, axis=1, keepdims=True); b = len(P) * seg
        P += [a + ax * l0 + ring * r0, a + ax * l1 + ring * r1]; N += [n, n]
        i = np.arange(seg); j = (i + 1) % seg; I += [np.stack([b + i, b + j, b + seg + j], 1), np.stack([b + i, b + seg + j, b + seg + i], 1)]
    P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I)
    return P, N, _outward(P, N, I), np.tile(col, (len(P), 1))


def _outward(P, N, I):
    f = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); flip = (f * N[I].mean(1)).sum(1) < 0; I = I.copy(); I[flip] = I[flip][:, ::-1]; return I


def cyl(a, b, r, col, seg=24, bev=None, r2=None):
    a, b = V(*a), V(*b); L = np.linalg.norm(b - a); r2 = r if r2 is None else r2; e = min(.006, L * .3, r * .3) if bev is None else bev
    return lathe([(0, 0), (0, r - e), (e, r), (L - e, r2), (L, r2 - e), (L, 0)], a, b - a, col, seg)


def box(c, h, col, e=.01, rot=None, k=3):
    """A box with rounded edges."""
    c, h = V(*c), np.maximum(V(*h), 1e-4); e = min(e, h.min() * .9); P = []; N = []; I = []; g = np.concatenate([-1 + 0 * np.arange(1), [0], [1]]); q = np.linspace(0, 1, k)
    s = np.concatenate([-(h[0] - e) - e * np.sin((1 - q) * np.pi / 4)[:0], []])
    for ax in range(3):
        for sg in (-1, 1):
            u, v = (ax + 1) % 3, (ax + 2) % 3; t = np.concatenate([np.linspace(-np.pi / 4, 0, k), np.linspace(0, np.pi / 4, k)]); edge = np.concatenate([-np.ones(k), np.ones(k)])
            A, B = np.meshgrid(np.arange(2 * k), np.arange(2 * k), indexing='ij'); d = np.zeros((2 * k, 2 * k, 3)); d[..., ax] = sg; d[..., u] = np.tan(t)[A]; d[..., v] = np.tan(t)[B]; d /= np.linalg.norm(d, axis=2, keepdims=True)
            p = np.zeros_like(d); p[..., ax] = sg * (h[ax] - e); p[..., u] = edge[A] * (h[u] - e); p[..., v] = edge[B] * (h[v] - e); p += d * e
            b = sum(len(x) for x in P); i = (A[:-1, :-1] * 2 * k + B[:-1, :-1]).ravel() + b; I += [np.stack([i, i + 1, i + 2 * k + 1], 1), np.stack([i, i + 2 * k + 1, i + 2 * k], 1)]; P.append(p.reshape(-1, 3)); N.append(d.reshape(-1, 3))
    P, N, I = np.concatenate(P), np.concatenate(N), np.concatenate(I); I = _outward(P, N, I)
    if rot is not None: P, N = P @ rot.T, N @ rot.T
    return P + c, N, I, np.tile(col, (len(P), 1))


def tube(pts, r, col, seg=12, n=8):
    """A pipe through the points, bent softly."""
    p = np.array(pts, float); q = [p[0]]
    for i in range(1, len(p) - 1):
        a, b, c = p[i - 1], p[i], p[i + 1]; m = min(np.linalg.norm(a - b), np.linalg.norm(c - b)) * .45; s, e = b + (a - b) / np.linalg.norm(a - b) * m, b + (c - b) / np.linalg.norm(c - b) * m
        q += [(1 - t) ** 2 * s + 2 * t * (1 - t) * b + t * t * e for t in np.linspace(0, 1, n)]
    q = np.array(q + [p[-1]]); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); u = np.cross(d[0], V(.3, 1, .2)); u /= np.linalg.norm(u); P = []; N = []
    t = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    for i in range(len(q)):
        u = u - d[i] * (u @ d[i]); u /= np.linalg.norm(u); w = np.cross(d[i], u); nn = np.cos(t)[:, None] * u + np.sin(t)[:, None] * w; P.append(q[i] + nn * r); N.append(nn)
    i, j = np.meshgrid(np.arange(len(q) - 1), np.arange(seg), indexing='ij'); a = (i * seg + j).ravel(); b = (i * seg + (j + 1) % seg).ravel(); I = np.concatenate([np.stack([a, b, b + seg], 1), np.stack([a, b + seg, a + seg], 1)])
    P, N = np.concatenate(P), np.concatenate(N); return P, N, _outward(P, N, I), np.tile(col, (len(P), 1))


def join(parts):
    P = []; N = []; I = []; C = []; b = 0
    for p, n, i, c in parts: P.append(p); N.append(n); I.append(i + b); C.append(c); b += len(p)
    return [np.concatenate(P), np.concatenate(N), np.concatenate(I), np.concatenate(C)]


def turned(parts, R, at=(0, 0, 0)): return [(p @ R.T + V(*at), n @ R.T, i, c) for p, n, i, c in parts]
def rot(axis, deg): a = np.radians(deg); c, s = np.cos(a), np.sin(a); return {'x': np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), 'y': np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]), 'z': np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]])}[axis]


# ---- machinery, each in its own box: half sizes in, middle at nought

def v12(h):
    x, y, z = h; L = z * .82; o = []; bank = 30; H = y * 1.0
    o += [box((0, -y * .52, 0), (x * .40, y * .30, L), CAST, .03), box((0, -y * .86, 0), (x * .27, y * .13, L * .92), DARK, .03)]
    for i in range(7): o.append(box((0, -y * .50, -L * .96 + i * L * .32), (x * .43, y * .24, .012), CAST, .006))          # ribs of the crankcase
    for s in (-1, 1):
        R = rot('z', -s * bank); b = [box((0, H * .42, 0), (x * .185, H * .40, L * .93), ALU, .02), box((0, H * .86, 0), (x * .20, H * .10, L * .95), CAST, .025), box((0, H * 1.0, 0), (x * .13, H * .055, L * .93), ALU, .02)]
        for i in range(6):
            zc = -L * .78 + i * L * .312
            b += [cyl((0, H * 1.04, zc), (0, H * 1.075, zc), .028, DARK, 14)]
            for q in (-1, 1): b += [cyl((q * x * .165, H * .95, zc + L * .11), (q * x * .165, H * .985, zc + L * .11), .010, STEEL, 6, .002), cyl((q * x * .165, H * .95, zc - L * .05), (q * x * .165, H * .985, zc - L * .05), .010, STEEL, 6, .002)]
            b += [cyl((s * x * .17, H * .70, zc), (s * x * .32, H * .66, zc), .030, COPPER * .7, 14), tube([(-s * x * .18, H * .72, zc), (-s * x * .28, H * .74, zc), (-s * x * .30, H * .60, zc)], .022, ALU)]
        b += [cyl((s * x * .34, H * .66, -L * .98), (s * x * .34, H * .66, L * .88), .050, COPPER * .62, 20, .012)]
        o += turned(b, R, (0, -y * .40, 0))
        o += [box((s * x * .52, -y * .60, L * .30), (x * .10, y * .15, L * .22), CAST, .02), box((s * x * .50, -y * .62, -L * .45), (x * .12, y * .07, .05), DARK, .015)]
    # in the V: the injection pump or the carburettors, and twelve pipes from it
    o += [box((0, y * .20, 0), (x * .085, y * .11, L * .46), STEEL, .015), cyl((0, y * .12, L * .46), (0, y * .12, L * .92), .022, STEEL)]
    for i in range(12):
        s = 1 if i % 2 else -1; zc = -L * .40 + i * L * .073; ze = -L * .78 + (i // 2) * L * .312
        o.append(tube([(s * x * .05, y * .30, zc), (s * x * .10, y * .52, zc), (s * x * .24, y * .62, ze), (s * x * .36, y * .50, ze)], .0055, COPPER, 6, 5))
    o += [cyl((0, -y * .42, -L), (0, -y * .42, -z), min(y * .52, x * .62), DARK, 40), cyl((0, -y * .42, -z * .985), (0, -y * .42, -z), .09, STEEL, 24)]
    for i in range(24): a = i / 24 * 2 * np.pi; r = min(y * .52, x * .62); o.append(box((np.cos(a) * r * .78, -y * .42 + np.sin(a) * r * .78, -z * .97), (r * .20, .005, .02), STEEL, .002, rot('z', np.degrees(a))))
    o += [cyl((x * .30, -y * .30, L * .95), (x * .30, -y * .30, z * .99), .075, DARK), cyl((-x * .24, -y * .55, L * .95), (-x * .24, -y * .55, z * .97), .095, ALU), cyl((0, -y * .1, L * .9), (0, -y * .1, z * .96), .06, STEEL)]
    o += [tube([(-x * .24, -y * .55, z * .9), (-x * .62, -y * .50, z * .84), (-x * .72, y * .30, z * .60)], .028, RUBBER), tube([(x * .20, y * .1, z * .80), (x * .55, y * .2, z * .86), (x * .74, y * .52, z * .55)], .030, RUBBER)]
    return o


def gears(h):
    x, y, z = h; o = [box((0, 0, 0), (x * .34, y * .58, z * .62), CAST, .05), box((0, y * .55, 0), (x * .22, y * .10, z * .40), ALU, .03), cyl((0, -y * .1, z * .5), (0, -y * .1, z), .13, DARK)]
    for i in range(5): o.append(box((-x * .26 + i * x * .13, 0, 0), (.010, y * .62, z * .66), CAST, .005))
    for s in (-1, 1):
        o += [cyl((s * x * .34, 0, 0), (s * x * .44, 0, 0), .10, STEEL), cyl((s * x * .44, 0, 0), (s * x * .70, 0, 0), min(y * .66, z * .8), DARK, 40), cyl((s * x * .47, 0, 0), (s * x * .67, 0, 0), min(y * .69, z * .84), STEEL * .8, 40, .01), cyl((s * x * .70, 0, 0), (s * x * .99, 0, 0), .11, CAST)]
        for i in range(12): a = i / 12 * 2 * np.pi; o.append(cyl((s * x * .70, np.cos(a) * y * .5, np.sin(a) * y * .5), (s * x * .72, np.cos(a) * y * .5, np.sin(a) * y * .5), .013, STEEL, 6, .002))
        o.append(tube([(s * x * .30, y * .5, -z * .3), (s * x * .5, y * .85, -z * .2), (s * x * .8, y * .7, z * .4)], .014, DARK))
    return o


def cooler(h):
    x, y, z = h; o = []
    for s in (-1, 1):
        o += [box((s * x * .5, 0, 0), (x * .46, y * .62, z * .92), DARK, .01), cyl((s * x * .5 - x * .46, y * .55, z * .8), (s * x * .5 + x * .46, y * .55, z * .8), y * .34, CAST), cyl((s * x * .5 - x * .46, -y * .55, -z * .8), (s * x * .5 + x * .46, -y * .55, -z * .8), y * .34, CAST)]
        for i in range(46): o.append(box((s * x * .5 - x * .44 + i * x * .88 / 45, 0, 0), (.0022, y * .72, z * .86), COPPER * .8, .001, k=2))
    return o


def upright(h):
    """The Tiger's cooler: it stands across the side bay, its core towards the fans behind it."""
    x, y, z = h; o = [box((0, 0, 0), (x * .92, y * .80, z * .80), DARK, .006), cyl((-x * .97, y * .88, 0), (x * .97, y * .88, 0), z * .92, CAST), cyl((-x * .97, -y * .88, 0), (x * .97, -y * .88, 0), z * .92, CAST)]
    for s in (-1, 1): o.append(box((s * x * .95, 0, 0), (x * .05, y * .88, z * .95), CAST, .008))
    for i in range(60): o.append(box((-x * .90 + i * x * 1.8 / 59, 0, 0), (.0022, y * .79, z * .86), COPPER * .8, .001, k=2))
    for i in range(5): o.append(cyl((-x * .9, -y * .6 + i * y * .3, z * .88), (x * .9, -y * .6 + i * y * .3, z * .88), .008, BRASS, 8))
    return o + [cyl((x * .55, y * .95, 0), (x * .55, y * 1.12, 0), .035, STEEL)]


def wedge(h):
    """The Tiger's upper tank: deep in front, a hand's breadth behind."""
    x, y, z = h; P = box((0, 0, 0), (x * .97, y * .97, z * .97), GREEN * .9, .035); p, n, i, c = P; p = p.copy(); k = np.clip((p[:, 2] + z) / (2 * z), 0, 1); p[:, 1] = y - (y - p[:, 1]) * (.16 + .84 * k)
    o = [(p, n, i, c), cyl((0, y * .95, z * .45), (0, y * 1.12, z * .45), .055, STEEL), cyl((0, y * 1.02, z * .45), (0, y * 1.09, z * .45), .068, DARK, 8, .006)]
    for q in (-.5, .5): o.append(box((q * x, y * .97, 0), (.022, .010, z * .97), DARK, .004))
    return o


def tank(h):
    x, y, z = h; o = [box((0, -y * .03, 0), (x * .95, y * .90, z * .97), GREEN * .9, .05), cyl((0, y * .8, z * .55), (0, y * .99, z * .55), .055, STEEL), cyl((0, y * .84, z * .55), (0, y * .93, z * .55), .068, DARK, 8, .006)]
    for q in (-.55, 0, .55): o.append(box((0, -y * .03, q * z), (x * .975, y * .925, .022), DARK, .012))
    for q in (-.28, .28): o.append(box((0, -y * .03, q * z), (x * .962, y * .912, .006), GREEN * .75, .004))
    o.append(tube([(x * .5, -y * .7, z * .97), (x * .4, -y * .6, z * 1.0), (-x * .3, -y * .2, z * .99)], .012, COPPER)); return o


def cartridge(L, d, base, axis, nose=GREEN * .6, band=True):
    """A whole round: brass case with its neck, and the shell in it."""
    b, a = V(*base), V(*axis); r = d / 2
    return [lathe([(0, 0), (0, r * 1.16), (L * .012, r * 1.18), (L * .02, r * 1.05), (L * .03, r * 1.12), (L * .48, r * 1.05), (L * .56, r * .80), (L * .635, r * .775), (L * .635, 0)], b, a, BRASS, 20),
            lathe([(L * .635, r * .72), (L * .65, r * .78), (L * .67, r * .78), (L * .68, r * .745), (L * .80, r * .745), (L * .90, r * .56), (L * .97, r * .24), (L, r * .05), (L, 0)], b, a, nose, 20)] + ([lathe([(L * .648, r * .75), (L * .652, r * .79), (L * .664, r * .79), (L * .668, r * .75)], b, a, COPPER, 20)] if band else [])


def rack(h, cal, L=.92, fit=None):
    x, y, z = h; d = cal * 1.28; o = []; nx, ny = fit or (max(1, int(2 * x * .96 / d)), max(1, int(2 * y * .94 / d))); nz = 1 if fit else max(1, int(round(2 * z / (L + .04)))); L = L if fit else min(L, 2 * z / nz - .02)
    for k in range(nz):
        for i in range(nx):
            for j in range(ny):
                zc = L / 2 - z if fit else -z + (k + .5) * 2 * z / nz; s = 1 if k % 2 == 0 else -1
                o += cartridge(L, cal, ((i - (nx - 1) / 2) * 2 * x / nx, (j - (ny - 1) / 2) * 2 * y / ny, zc - s * L / 2), (0, 0, s), [GREEN * .6, BLACK, IVORY * .45][(i * 2 + j + k) % 3])
        for q in (-.32, .32):
            for j in range(ny + 1): o.append(box((0, min(y - .006, max(-y + .006, -y + j * 2 * y / ny)), -z + (k + .5 + q * .9) * 2 * z / nz), (x * .99, .006, .016), GREEN * .8, .003))
            for s in (-1, 1): o.append(box((s * (x - .006), 0, -z + (k + .5 + q * .9) * 2 * z / nz), (.006, y * .99, .016), GREEN * .8, .003))
    return o


def chest(h, cal):
    """Bins under the floor, two of them with the lid off."""
    x, y, z = h; o = []; n = 3
    for i in range(n):
        for k in range(2):
            c = V((i - 1) * 2 * x / n, 0, (k - .5) * z); q = (x / n * .95, y * .96, z * .48); open_ = (i + k) % 2 == 0; o.append(box(c - V(0, q[1] * .93, 0), (q[0], q[1] * .07, q[2]), GREEN * .8, .008))
            for s in (-1, 1): o += [box(c + V(s * q[0] * .97, 0, 0), (q[0] * .03, q[1], q[2]), GREEN * .85, .004), box(c + V(0, 0, s * q[2] * .98), (q[0], q[1], q[2] * .02), GREEN * .85, .004)]
            d = cal * 1.28; m = int(2 * q[0] * .93 / d)
            for a in range(m):
                for b in range(2): o += cartridge(q[2] * 1.86, cal * .98, c + V((a - (m - 1) / 2) * d, -q[1] * .75 + d * (.5 + b), -q[2] * .93), (0, 0, 1), [GREEN * .6, BLACK][(a + b) % 2])
            if not open_: o += [box(c + V(0, q[1] * .97, 0), (q[0] * .99, q[1] * .04, q[2] * .99), GREEN, .006), box(c + V(0, q[1] * 1.0, 0), (.05, .012, .012), DARK, .005)]
    return o


def breech(h, cal):
    x, y, z = h; r = cal; o = [box((0, 0, -z * .10), (r * 1.35, r * 1.55, z * .22), STEEL * .85, .02), box((0, -r * .1, -z * .12), (r * .85, r * 1.62, z * .10), STEEL, .008), cyl((0, 0, z * .10), (0, 0, z * .99), r * 1.05, STEEL * .8, 32), cyl((0, 0, z * .30), (0, 0, z * .98), r * 1.32, GREEN, 32)]
    o += [lathe([(0, r * 1.0), (0, r * .52), (.05, r * .50), (.05, 0)], (0, 0, -z * .322), (0, 0, 1), STEEL * 1.1, 28)]
    for s in (-1, 1): o += [cyl((s * r * .62, r * 1.75, -z * .15), (s * r * .62, r * 1.75, z * .97), r * .48, GREEN * .95), cyl((s * r * .62, r * 1.75, -z * .24), (s * r * .62, r * 1.75, -z * .15), r * .24, STEEL)]
    o += [box((x * .62, 0, -z * .30), (.007, y * .72, z * .42), GREEN, .005), box((-x * .62, -y * .28, -z * .30), (.007, y * .40, z * .42), GREEN, .005), tube([(x * .62, y * .66, -z * .7), (x * .62, y * .60, -z * .96), (0, y * .60, -z * .99), (-x * .62, y * .60, -z * .96), (-x * .62, y * .05, -z * .7)], .014, GREEN)]
    o += [box((0, -y * .80, -z * .62), (x * .46, .008, z * .34), GREEN * .8, .006), cyl((-r * 1.35, -r * .5, -z * .12), (-r * 1.75, -r * .5, -z * .12), .022, DARK), tube([(-r * 1.65, -r * .5, -z * .12), (-r * 1.75, r * .6, -z * .16), (-r * 1.9, r * 1.1, -z * .2)], .012, STEEL), cyl((-r * 1.9, r * 1.1, -z * .2), (-r * 2.25, r * 1.1, -z * .2), .017, BLACK)]
    o += [cyl((x * .80, y * .05, z * .1), (x * .80, y * .05, z * .9), .040, BLACK), cyl((x * .80, y * .05, z * .0), (x * .80, y * .05, z * .1), .030, RUBBER)]; return o      # the sight beside it


def wheel(c, r, axis, col=DARK):
    a = V(*axis); a /= np.linalg.norm(a); u = np.cross(a, V(0, 1, 0) if abs(a[1]) < .9 else V(1, 0, 0)); u /= np.linalg.norm(u); w = np.cross(a, u); c = V(*c); t = np.linspace(0, 2 * np.pi, 33)
    o = [tube([c + (np.cos(q) * u + np.sin(q) * w) * r for q in t], .010, col, 10, 2), cyl(c - a * .02, c + a * .025, .028, STEEL)] + [tube([c, c + (np.cos(q) * u + np.sin(q) * w) * r], .007, STEEL, 8, 2) for q in (0, 2.09, 4.19)]
    return o + [cyl(c + u * r, c + u * r + a * -.085, .014, BLACK, 14)]


def slew(h): x, y, z = h; return [box((0, -y * .2, z * .3), (x * .42, y * .72, z * .42), CAST, .03), cyl((0, -y * .9, z * .3), (0, -y * .6, z * .3), .10, STEEL, 20), cyl((-x * .1, y * .1, -z * .1), (-x * .1, y * .1, -z * .75), y * .55, BLACK), cyl((x * .55, 0, z * .3), (x * .55, 0, -z * .5), y * .6, GREEN), box((x * .55, y * .7, z * .1), (.05, .02, .05), DARK, .008)] + wheel((x * .1, y * .55, -z * .80), min(y * 1.0, .11), (0, .35, 1))
def lift(h): x, y, z = h; return [box((0, -y * .2, z * .35), (x * .32, y * .7, z * .35), CAST, .025), tube([(0, 0, z * .1), (x * .2, y * .2, -z * .35), (x * .2, y * .2, -z * .6)], .018, STEEL)] + [box((-x * .55, np.sin(a) * y * .95 - y * .2, z * .5 - np.cos(a) * y * .6), (.016, .016, .035), STEEL, .004, rot('x', -np.degrees(a))) for a in np.linspace(-.9, .9, 9)] + wheel((x * .2, y * .2, -z * .72), min(y * 1.0, .12), (0, .2, 1))


# ---- rounds as they fly, one calibre thick, nose to +z, the tip at nought

def round_ap(): L = 4.0; return [lathe([(0, 0), (0, .30), (.03, .40), (.35, .46), (.38, .5), (2.6, .5), (2.95, .475), (3.30, .40), (3.65, .27), (3.9, .11), (L, .0)], (0, 0, -L), (0, 0, 1), BLACK * 1.3, 40)] + [lathe([(q, .49), (q + .01, .525)] + [(q + .03 + i * .04 + d, r) for i in range(4) for d, r in ((0, .525), (.01, .508), (.03, .508), (.04, .525))] + [(q + .2, .525), (q + .21, .49)], (0, 0, -L), (0, 0, 1), COPPER, 40) for q in (.55, .95)] + [lathe([(-.02, .0), (-.02, .16), (.02, .18)], (0, 0, -L), (0, 0, 1), RED, 20)]
def round_he(): L = 4.6; return [lathe([(0, 0), (0, .38), (.05, .43), (.42, .5), (2.7, .5), (3.2, .455), (3.7, .33), (4.05, .20), (4.06, .20)], (0, 0, -L), (0, 0, 1), IVORY * .55, 40), lathe([(4.06, .20), (4.1, .215), (4.3, .17), (4.5, .10), (L, .06), (L, 0)], (0, 0, -L), (0, 0, 1), BRASS, 30), lathe([(.55, .49), (.56, .525), (.80, .525), (.81, .49)], (0, 0, -L), (0, 0, 1), COPPER, 40)]
def round_apcr(): L = 3.2; return [lathe([(0, 0), (0, .36), (.05, .5), (.55, .5), (.62, .34), (1.45, .30), (1.52, .5), (1.80, .5), (2.1, .42), (2.6, .26), (3.05, .09), (L, 0)], (0, 0, -L), (0, 0, 1), BLACK * 1.4, 40), lathe([(.2, .49), (.21, .525), (.42, .525), (.43, .49)], (0, 0, -L), (0, 0, 1), COPPER, 40)]


# ---- men

SKIN, CLOTH, LEATHER, PAD = 0, 1, 2, 3


def figure(pose, nation):
    """A man out of rounded volumes that run into one another. Hips at nought, facing +z."""
    st = pose == 'load'; S = lambda q: [(s, V(s * q[0], q[1], q[2])) for s in (-1, 1)]; caps = []; k = .028
    def cap(a, b, r, r2=None, g=CLOTH): caps.append((V(*a), V(*b), r, r if r2 is None else r2, g))
    lean = V(0, 0, .07) if st else V(0, 0, 0); top = lambda x, y, z: V(x, y, z) + lean * (y / .5)
    cap(top(-.055, .02, 0), top(.055, .02, 0), .128); cap(top(0, .14, -.005), top(0, .24, -.01), .132); cap(top(-.06, .36, -.015), top(.06, .36, -.015), .125); cap(top(-.12, .46, -.02), top(.12, .46, -.02), .070)
    cap(top(0, .50, -.01), top(0, .60, .01), .052, .050, SKIN); cap(top(-.055, .515, -.01), top(.055, .515, -.01), .052)
    look = V(0, .03, .0) if pose == 'look' else V(0, 0, 0); hd = top(0, .705, .025)
    cap(hd + V(0, .025, -.012), hd + V(0, .02, .012), .088, .086, SKIN); cap(hd + V(0, -.055, .035), hd + V(0, -.02, .04), .052, .06, SKIN); cap(hd + V(0, -.015, .098), hd + V(0, .015, .094), .010, .008, SKIN)
    for s in (-1, 1):
        if st: hip, knee, ank = V(s * .095, -.03, .0), V(s * .13, -.42, .10 if s > 0 else .02), V(s * .14, -.80, -.02 if s > 0 else -.10)
        else: hip, knee, ank = V(s * .095, -.03, .03), V(s * .15, .05, .43), V(s * .15, -.34, .40)
        cap(hip, knee, .088, .062); cap(knee, ank + V(0, .06, 0), .060, .047); cap(ank + V(0, .12, 0), ank, .054, .046, LEATHER); cap(ank + V(0, -.035, -.03), ank + V(s * .01, -.045, .13), .040, .036, LEATHER)
        sh = top(s * .175, .47, -.02)
        if pose == 'load': el, wr = V(s * .25, .27, .16), V(s * .10, .30 + s * .05, .40)
        elif pose == 'look': el, wr = V(s * .27, .26, .10), V(s * .13, .50, .24)
        else: el, wr = V(s * .24, .20, .10), V(s * .15, .20 + (.05 if s > 0 else 0), .36)
        cap(sh, el, .056, .045); cap(el, wr, .045, .034); w = (wr - el) / np.linalg.norm(wr - el); cap(wr + w * .02, wr + w * .075, .033, .028, SKIN); cap(wr + w * .03 + V(-s * .03, .012, 0), wr + w * .075 + V(-s * .035, .02, 0), .012, .010, SKIN)
    if nation == 'su':       # the padded helmet: rolls along the crown, ear flaps, goggles
        cap(hd + V(0, .040, -.022), hd + V(0, .036, .008), .103, .098, PAD)
        for q in (-.055, 0, .055): cap(hd + V(q, .125 - abs(q) * .5, -.075), hd + V(q, .128 - abs(q) * .5, .045), .018, .018, PAD)
        for s in (-1, 1): cap(hd + V(s * .086, -.03, .0), hd + V(s * .090, .02, -.005), .032, .034, PAD); cap(hd + V(s * .070, -.075, .03), hd + V(s * .085, -.03, .01), .018, .022, PAD); cap(hd + V(s * .035, .070, .083), hd + V(s * .036, .072, .087), .026, .026, LEATHER)
    else:                    # the field cap and the headphones
        cap(hd + V(0, .075, -.045), hd + V(0, .083, .035), .080, .070, PAD); cap(hd + V(0, .112, -.05), hd + V(0, .118, .035), .040, .034, PAD)
        for s in (-1, 1): cap(hd + V(s * .088, -.005, -.005), hd + V(s * .102, -.005, -.005), .036, .034, LEATHER); cap(hd + V(s * .098, .02, -.01), hd + V(s * .060, .130, -.012), .009, .009, LEATHER)
        cap(hd + V(0, .147, -.012) + V(-.06, -.012, 0), hd + V(.06, .135, -.012), .009, .009, LEATHER)
    from skimage.measure import marching_cubes
    lo = np.min([np.minimum(a, b) - max(r, q) for a, b, r, q, g in caps], 0) - .03; hi = np.max([np.maximum(a, b) + max(r, q) for a, b, r, q, g in caps], 0) + .03; e = .0055
    n = np.ceil((hi - lo) / e).astype(int); ax = [np.arange(n[i], dtype=np.float32) * e + lo[i] for i in range(3)]; X, Y, Z = np.meshgrid(*ax, indexing='ij')
    def dist(X, Y, Z, each=False):
        D = {}; 
        for a, b, r, q, g in caps:
            d = b - a; L = d @ d + 1e-12; t = np.clip(((X - a[0]) * d[0] + (Y - a[1]) * d[1] + (Z - a[2]) * d[2]) / L, 0, 1); v = np.sqrt((X - a[0] - d[0] * t) ** 2 + (Y - a[1] - d[1] * t) ** 2 + (Z - a[2] - d[2] * t) ** 2) - r - (q - r) * t; kk = k if g == CLOTH else .012
            if g in D: h = np.clip(.5 + .5 * (D[g] - v) / kk, 0, 1); D[g] = D[g] * (1 - h) + v * h - kk * h * (1 - h)
            else: D[g] = v
        D[CLOTH] = D[CLOTH] + .0035 * np.sin(X * 61 + Y * 38 + 1.3 * np.sin(Z * 47)) * np.sin(Y * 83 + Z * 52 + np.sin(X * 71)) + .002 * np.sin(Y * 170 + X * 90)      # creases
        D[CLOTH] = np.minimum(D[CLOTH], np.maximum(np.abs(Y - .085 - Z * .02) - .021, D[CLOTH] - .007))      # the belt
        return D if each else np.minimum.reduce(list(D.values()))
    F = dist(X, Y, Z); P, I, _, _ = marching_cubes(F, 0.0, spacing=(e, e, e)); P = P + lo; del F, X, Y, Z
    P, I = thin(P, I, 15000); d = .003; N = np.stack([dist(*(P + V(*q)).T) - dist(*(P - V(*q)).T) for q in ((d, 0, 0), (0, d, 0), (0, 0, d))], 1); N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
    D = dist(*P.T, each=True); g = np.argmin(np.stack([D[i] for i in range(4)], 1), 1); cloth, pad = (V(50, 54, 40) / 255, V(28, 27, 26) / 255) if nation == 'su' else (V(34, 34, 37) / 255, V(38, 38, 41) / 255)
    C = np.stack([V(196, 146, 116) / 255, cloth, V(44, 30, 21) / 255, pad])[g]; belt = (np.abs(P[:, 1] - .085 - P[:, 2] * .02) < .021) & (np.abs(P[:, 0]) < .2) & (P[:, 2] < .18) & (P[:, 2] > -.18) & (g == CLOTH); C[belt] = V(52, 34, 22) / 255
    I = _outward(P, N, I); return P, N, I, C


def thin(P, I, want):
    import bpy
    m = bpy.data.meshes.new('m'); m.from_pydata(P.tolist(), [], I.tolist()); o = bpy.data.objects.new('m', m); bpy.context.scene.collection.objects.link(o); q = o.modifiers.new('d', 'DECIMATE'); q.ratio = min(1, want / len(I)); q.use_collapse_triangulate = True
    e = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); p = np.empty(len(e.vertices) * 3, np.float32); e.vertices.foreach_get('co', p); e.calc_loop_triangles(); i = np.empty(len(e.loop_triangles) * 3, np.int32); e.loop_triangles.foreach_get('vertices', i)
    bpy.data.objects.remove(o); return p.reshape(-1, 3).astype(float), i.reshape(-1, 3)


def chair(at=(0, -.13, -.02)): x, y, z = at; return [box((x, y, z + .03), (.20, .035, .20), LEATHERC, .03), box((x, y + .26, z - .185), (.19, .14, .028), LEATHERC, .025), cyl((x, y - .03, z), (x, y - .30, z), .028, DARK), box((x, y - .05, z), (.16, .012, .16), DARK, .008), box((x - .13, y + .1, z - .20), (.012, .16, .010), DARK, .005), box((x + .13, y + .1, z - .20), (.012, .16, .010), DARK, .005)]
LEATHERC = V(58, 40, 28) / 255


def shaded(M, rays=40, far=.35):
    """How much of the light around reaches each point past its neighbours."""
    import bpy  # brings mathutils
    from mathutils.bvhtree import BVHTree
    from mathutils import Vector
    P, N, I, C = M; t = BVHTree.FromPolygons(P.tolist(), I.tolist()); rng = np.random.default_rng(3); d = rng.normal(size=(rays, 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); key = np.round(np.concatenate([P * 500, N * 8], 1)).astype(int); u, first, back = np.unique(key, axis=0, return_index=True, return_inverse=True); a = np.zeros(len(u))
    for i, f in enumerate(first):
        n = N[f]; o = Vector(P[f] + n * .002); q = d + n * 1.001; s = 0
        for r in q:
            h = t.ray_cast(o, Vector(r), far)
            s += 1 if h[0] is None else (h[3] / far) ** .7 * .8
        a[i] = s / rays
    return {'pos': P, 'nor': N, 'ix': I, 'col': np.concatenate([C, a[np.ravel(back)][:, None]], 1)}


def shard(seed):
    from scipy.spatial import ConvexHull
    r = np.random.default_rng(seed); p = r.normal(size=(14, 3)); p /= np.linalg.norm(p, axis=1, keepdims=True); p *= r.uniform(.45, 1, (14, 1)) * V(.8, .45, 1); h = ConvexHull(p); P = p[h.simplices].reshape(-1, 3); I = np.arange(len(P)).reshape(-1, 3); n = np.cross(P[I[:, 1]] - P[I[:, 0]], P[I[:, 2]] - P[I[:, 0]]); n *= np.sign((n * P[I[:, 0]]).sum(1))[:, None]; n /= np.linalg.norm(n, axis=1, keepdims=True); N = np.repeat(n, 3, 0); return P, N, _outward(P, N, I), np.tile(STEEL, (len(P), 1))


def make():
    T, G = 't34', 'tiger'; q = {
        f'{T}_engine': lambda: v12((.6, .384, .732)), f'{T}_transmission': lambda: gears((.9, .456, .335)), f'{T}_radiator': lambda: cooler((.9, .1, .366)), f'{T}_fuel': lambda: tank((.27, .161, .793)),
        f'{T}_ammoHull': lambda: rack((.188, .228, .976), .085), f'{T}_ammoFloor': lambda: chest((.75, .15, .629), .085), f'{T}_ammoTurret': lambda: rack((.644, .278, .341), .085, .92, (6, 2)), f'{T}_breech': lambda: breech((.368, .278, .576), .085),
        f'{T}_traverse': lambda: slew((.276, .113, .262)), f'{T}_elevation': lambda: lift((.23, .13, .236)),
        f'{G}_engine': lambda: v12((.5, .593, .645)), f'{G}_radiator': lambda: upright((.46, .31, .10)), f'{G}_fuel': lambda: wedge((.45, .206, .36)), f'{G}_fuelLow': lambda: tank((.155, .205, .46)),
        'round_AP': round_ap, 'round_HE': round_he, 'round_APCR': round_apcr, 'seat': chair, 'shard_0': lambda: [shard(1)], 'shard_1': lambda: [shard(2)], 'shard_2': lambda: [shard(5)]}
    for n in ('su', 'de'):
        for p in ('sit', 'look', 'load'): q[f'man_{n}_{p}'] = lambda p=p, n=n: [figure(p, n)]
    return q


def one(name):
    M = join(make()[name]()); return name, shaded(M, 40, .05 if name.startswith('shard') else 1.5 if name.startswith('round') else .30)


if __name__ == '__main__':
    from multiprocessing import get_context
    os.makedirs(OUT, exist_ok=True)
    with get_context('spawn').Pool(4) as p: got = p.map(one, list(make()), chunksize=1)
    write_glb(OUT + '/guts.glb', got)
    for n, m in got: print(f"{n:18s} {len(m['ix']):7d} tris  {np.round(m['pos'].min(0), 2)} .. {np.round(m['pos'].max(0), 2)}")
    print(os.path.getsize(OUT + '/guts.glb') // 1024, 'KB')
