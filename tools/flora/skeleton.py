"""How trees grow: stems, limbs and twigs of every species, in metres, foot at the origin.

A Plant is a list of branches (points, radii, sway, how young the bark is) and a list of places for the twig cards.
Two ways of growing: `leader` trees (birch, spruce, pine, aspen, alder) are laid out limb by limb by the habit of the species;
`crown` trees (lime, maple, ash, oak, willow, fruit) grow towards the light in the space of their crown, lump by lump."""
import math
import numpy as np
from scipy.spatial import cKDTree

UP = np.array([0., 1., 0.])
unit = lambda v: np.asarray(v, float) / max(1e-9, float(np.linalg.norm(v)))


def rot(d, ang, ax):
    ax = unit(ax); c, s = math.cos(ang), math.sin(ang); return d * c + np.cross(ax, d) * s + ax * (ax @ d) * (1 - c)


class Plant:
    def __init__(s, h, seed): s.h, s.g, s.br, s.tw, s.lump = h, np.random.default_rng(seed), [], [], None
    def u(s, a, b): return float(s.g.uniform(a, b))
    def n(s, k): return float(s.g.normal(0, k))
    def branch(s, pts, rad, lev, sway, young=1.0):
        pts = np.asarray(pts, float); n = len(pts); s.br.append(dict(p=pts, r=np.broadcast_to(np.asarray(rad, float), (n,)).copy(), lev=lev, sway=np.broadcast_to(np.asarray(sway, float), (n,)).copy(), young=np.broadcast_to(np.asarray(young, float), (n,)).copy())); return s.br[-1]
    def twig(s, p, d, tag, size=1., sway=.3, up=None): s.tw.append((np.asarray(p, float), unit(d), tag, size, sway, unit(UP if up is None else up)))
    def grow(s, p, d, L, n, wander=.1, pull=0., bend=None, lift=0.):
        """From p along d; pull: how it turns to the ground (-) or the sky (+) as it goes, bend: the same but stronger to the tip."""
        q = [np.asarray(p, float)]; d = unit(d); w = s.g.normal(0, wander, 3)
        for i in range(n):
            t = (i + 1) / n; d = unit(d + w / n * 2 + s.g.normal(0, wander, 3) / math.sqrt(n) + UP * (pull + (bend or 0) * t * 2 + lift * max(0, t - .6) * 5) / n); q.append(q[-1] + d * L / n)
        return np.array(q)
    def at(s, b, t):
        k = min(max(t, 0), .9999) * (len(b['p']) - 1); i = int(k); f = k - i; P = b['p']; return P[i] + (P[i + 1] - P[i]) * f, unit(P[i + 1] - P[i]), b['r'][i] * (1 - f) + b['r'][i + 1] * f, b['sway'][i] * (1 - f) + b['sway'][i + 1] * f


def stem(s, top, r0, lean=.03, wobble=.01, n=13, flare=1.45, young=lambda t: 1., power=.85, base=(0, 0), r1=.012, kink=0):
    h = top; t = np.linspace(0, 1, n) ** 1.1; w = np.cumsum(s.g.normal(0, h * wobble, (n, 2)), 0) * (t[:, None] ** .6); a = s.u(0, 6.28); P = np.zeros((n, 3)); P[:, 1] = t * h; P[:, 0] = base[0] + w[:, 0] + math.cos(a) * lean * h * t ** 1.5; P[:, 2] = base[1] + w[:, 1] + math.sin(a) * lean * h * t ** 1.5
    P[:, [0, 2]] -= P[0, [0, 2]] - np.array(base); r = r0 * (1 - t) ** power + r1; r = r * (1 + (flare - 1) * np.exp(-P[:, 1] / (r0 * 2.2)))
    P = np.concatenate([[P[0] - [0, .5, 0]], [P[0]], [P[0] + (P[1] - P[0]) * min(.5, r0 * 1.2 / max(.1, P[1, 1]))], [P[0] + (P[1] - P[0]) * min(.8, r0 * 3.5 / max(.1, P[1, 1]))], P[1:]]); q = lambda y: r0 * np.clip(1 - y / h, 0, 1) ** power + r1; r = q(P[:, 1]) * (1 + (flare - 1) * np.exp(-np.maximum(0, P[:, 1]) / (r0 * 2.0)))
    return s.branch(P, r, 0, [(max(0, y) / s.h) ** 2 * .5 for y in P[:, 1]], [young(max(0, y) / s.h) for y in P[:, 1]])


# ---- trees with one leader

def birch(h, seed, wide=.20, low=.16, weep=1., twin=False, thin=1., peak=.30, dome=.75):
    """Silver birch: slender, limbs rising steeply and arching over, long thin twigs hanging in curtains; light through the crown."""
    s = Plant(h, seed); stems = [(h, .0085 * h * (1 if not twin else .85), (0, 0), .04)]
    if twin: stems = [(h, .0078 * h, (-.12, .05), .07), (h * .9, .0066 * h, (.16, -.06), .10)]
    skip = [(s.u(0, 6.28), s.u(.3, .8)) for _ in range(2)]
    for q, (H, r0, base, lean) in enumerate(stems):
        st = stem(s, H, r0, lean, .010, 14, 1.35, lambda t: np.clip((t - .05) / .10, 0, 1), .92, base); n = int(46 * thin * (H / h)); turn = s.u(0, 6.28); out = base if twin else (0, 0)
        for i in range(n):
            t = (i + s.u(0, .8)) / n; y = low + (.975 - low) * t ** .92; p, d, r, sw = s.at(st, (np.interp(y * H, st['p'][:, 1], np.arange(len(st['p'])))) / (len(st['p']) - 1)); turn += 2.4 + s.n(.35)
            if twin and math.cos(turn) * base[0] + math.sin(turn) * base[1] < -.06 and y > .4: turn += 2.2
            # widest a third up the crown, never even
            f = (1 - ((t - peak) / (1.02 - peak)) ** 2 if t > peak else 1 - ((peak - t) / (peak + .20)) ** 2); L = h * wide * max(.10, f) ** dome * s.u(.62, 1.18) * (1.15 if t < .6 else 1.); 
            if any(abs((turn - a + math.pi) % 6.283 - math.pi) < .5 and abs(t - b) < .10 for a, b in skip): L *= .45
            tilt = math.radians(np.interp(t, [0, .3, 1], [62, 48, 24]) + s.n(8)); d0 = np.array([math.sin(tilt) * math.cos(turn), math.cos(tilt), math.sin(tilt) * math.sin(turn)]); P = s.grow(p, d0, L, 8, .22, .25, -.55 * weep * min(1.3, L / 2.6)); rr = min(r * .55, .010 + .0105 * L); b = s.branch(P, rr * (1 - np.linspace(0, 1, 9)) ** .8 + .004, 1, sw + .28 * np.linspace(0, 1, 9) * min(1, L / 2), np.clip(1.25 - rr * 0, 0, 1)); k = max(3, int(L * 3.6)); sg = 1
            for j in range(k):
                u = .22 + .78 * (j + s.u(-.3, .3)) / k; p1, d1, r1, w1 = s.at(b, u); sg = -sg; o = unit(np.cross(d1, UP)) * sg; dd = unit(d1 * s.u(.5, .9) + o * s.u(.5, 1.) + UP * s.u(-.2, .45)); l = (.35 + .30 * L * (1 - .55 * u)) * s.u(.6, 1.25); Q = s.grow(p1, dd, l, 4, .25, -.1, -1.0 * weep); c = s.branch(Q, np.linspace(min(r1 * .6, .007), .0022, 5), 2, w1 + .16 * np.linspace(0, 1, 5))
                m = max(1, int(round(l * 2.6)))
                for a in range(m):
                    p2, d2, _, w2 = s.at(c, (a + s.u(.3, 1.)) / m); s.twig(p2, d2 + UP * s.u(-.1, .3) + s.g.normal(0, .35, 3), 'spray', s.u(.8, 1.1), w2 + .08)
                # curtains: more towards the skirts of the crown
                for a in range(1 + (s.u(0, 1) < .75 * weep) + (l > .8)):
                    if s.u(0, 1) < .92 * weep * np.interp(t, [0, .75, 1], [1, .75, .25]): p2, d2, _, w2 = s.at(c, s.u(.35, 1.)); s.twig(p2, d2 * .35 - UP * 1.0 + s.g.normal(0, .12, 3), 'strand', s.u(.75, 1.15), w2 + .16)
            p2, d2, _, w2 = s.at(b, 1.); s.twig(p2 - d2 * .15, d2, 'spray', s.u(.9, 1.15), w2 + .06)
        p2, d2, _, w2 = s.at(st, 1.)
        for a in range(4): s.twig(p2 - UP * s.u(.1, .7), d2 + s.g.normal(0, .35, 3), 'spray', s.u(.8, 1.), w2 + .1)
    s.tight = 1.0; return s


def spruce(h, seed, wide=.175, low=.05, comb=1., old=True, narrow=1.):
    """Norway spruce: whorls, limbs hanging and turning up at the tips, curtains of twigs under them, branches to the ground in the open."""
    s = Plant(h, seed); st = stem(s, h, .0105 * h + .012 if old else .0075 * h + .006, .008, .003, 13, 1.5, lambda t: 0., .95, r1=.008); n = int(h * 2.1) if old else int(h * 5.6); young = 0. if old else 1.; turn = s.u(0, 6.28); lean = s.u(0, 6.28)
    for i in range(n):
        t = i / n; y = low + (.985 - low) * t ** .95 + young * s.n(.012); k = 5 if t < .85 else 4; turn += .55 + s.n(.2)
        for a in range(k):
            tu = turn + a * 6.283 / k + s.n(.22); L = h * wide * narrow * (1 - t) ** .74 * s.u(.72, 1.14) * (1 + .10 * math.cos(tu - lean)) + .12
            if t < .12: L *= s.u(.55, 1.)
            if s.u(0, 1) < .06: L *= .5
            yy = y + s.n(.006); p, d, r, sw = s.at(st, np.interp(yy * h, st['p'][:, 1], np.arange(len(st['p']))) / (len(st['p']) - 1)); up = np.interp(t, [0, .25, .7, 1], [-.40, -.20, .12, .8]) + s.n(.07); d0 = unit([math.cos(tu), up, math.sin(tu)]); P = s.grow(p, d0, L, 7, .07, np.interp(t, [0, .6, 1], [-.30, -.22, .1]) * min(1, L / 2), None, .22 if t < .8 else .05); rr = min(r * .5, .008 + .0085 * L); b = s.branch(P, rr * (1 - np.linspace(0, 1, 8)) ** .85 + .003, 1, sw + .16 * np.linspace(0, 1, 8) * min(1, L / 2), 0.)
            tip = 1. if old else min(1., .30 + (1 - t) * 1.9) # a thin leader above the last whorls
            side = unit(np.cross(d0, UP)); q = max(1, int(round(L / (.36 if old else .155))))
            for j in range(q):
                u = (j + .5) / q; u = .10 + .90 * u; p1, d1, _, w1 = s.at(b, u); ln = (.55 + .45 * (1 - u)) * min(1., .45 + L * .35) * (1 - .22 * young)
                for sg in (-1, 1):
                    if s.u(0, 1) < .08: continue
                    dd = unit(d1 * s.u(.8, 1.2) + side * sg * s.u(.45, .85) + UP * (s.u(-.30, .02) * comb + young * s.u(-.25, .50))); s.twig(p1, dd, 'spray', ln * tip * s.u(.78, 1.05), w1 + .06, UP + side * sg * .3 + s.g.normal(0, .15, 3))
                if comb and L > .7 and u > .2:
                    for _ in range(1 + (s.u(0, 1) < .55 * comb)): s.twig(p1 + d1 * s.u(-.15, .15) + side * s.u(-.18, .18) * L * (1 - u), -UP + d1 * .15 + s.g.normal(0, .08, 3), 'comb', s.u(.75, 1.2) * min(1.1, .5 + L * .24), w1 + .12, side * (1 if s.u(0, 1) < .5 else -1) + s.g.normal(0, .3, 3))
            p1, d1, _, w1 = s.at(b, .99); s.twig(p1 - d1 * .25 * tip, d1 + UP * .12, 'spray', min(1., .5 + L * .3) * tip, w1 + .05, UP)
    p1, d1, _, w1 = s.at(st, 1.)
    for a in range(4): s.twig(p1 - UP * (.35 + .1 * a) * (1 - .62 * young), UP + s.g.normal(0, .12 - .06 * young, 3), 'spray', .55 - .28 * young, w1, unit([math.cos(a * 1.57), .1, math.sin(a * 1.57)]))
    if old and low > .1:
        for i in range(12): # dead snags on the bare stem
            y = s.u(.05, low); tu = s.u(0, 6.28); p, d, r, sw = s.at(st, np.interp(y * h, st['p'][:, 1], np.arange(len(st['p']))) / (len(st['p']) - 1)); P = s.grow(p, [math.cos(tu), -.25, math.sin(tu)], s.u(.5, 1.6), 4, .15, -.1); s.branch(P, np.linspace(.014, .003, 5), 2, sw, 0.)
    s.tight = 1.0; return s


def pine(h, seed, clear=.52, wide=.19, flat=.6, lean=.03, old=False):
    """Scots pine: a bare stem turning orange, crown high up, limbs crooked, needles in separate cushions with sky between."""
    s = Plant(h, seed); st = stem(s, h * .97, .0098 * h, lean, .009, 14, 1.25, lambda t: np.clip((t - .30) / .16, 0, 1), .75, r1=.03); n = int(17 * (1 - clear) / .48 + 5); turn = s.u(0, 6.28)
    for i in range(n):
        t = (i + s.u(0, .6)) / n; y = clear + (.985 - clear) * t ** .9; turn += 2.3 + s.n(.5); f = math.sin(math.pi * min(1, .28 + t * .60)) ** .7; L = h * wide * f * s.u(.55, 1.2) * (1 if t < .85 else flat + .2); p, d, r, sw = s.at(st, np.interp(y * h, st['p'][:, 1], np.arange(len(st['p']))) / (len(st['p']) - 1))
        tilt = math.radians(np.interp(t, [0, .5, 1], [86, 66, 34]) + s.n(9)); d0 = np.array([math.sin(tilt) * math.cos(turn), math.cos(tilt), math.sin(tilt) * math.sin(turn)]); P = s.grow(p, d0, L, 8, .42, -.15 * (1 - t), .55); rr = min(r * .6, .016 + .019 * L); b = s.branch(P, rr * (1 - np.linspace(0, 1, 9)) ** .7 + .006, 1, sw + .14 * np.linspace(0, 1, 9), 1.); k = max(2, int(L * 2.2)); sg = 1
        for j in range(k):
            u = .34 + .66 * (j + s.u(-.3, .3)) / k; p1, d1, r1, w1 = s.at(b, u); sg = -sg; o = unit(np.cross(d1, UP)) * sg; dd = unit(d1 * s.u(.5, 1.) + o * s.u(.5, 1.) + UP * s.u(.0, .7)); l = (.35 + .26 * L * (1 - .5 * u)) * s.u(.65, 1.2); Q = s.grow(p1, dd, l, 4, .35, .3, .4); c = s.branch(Q, np.linspace(min(r1 * .65, .014), .004, 5), 2, w1 + .06 * np.linspace(0, 1, 5), 1.); m = max(1, int(round(l * 2.6)))
            for a in range(m + 1):
                p2, d2, _, w2 = s.at(c, .3 + .7 * a / m)
                for _ in range(2): s.twig(p2, d2 * .7 + UP * s.u(.2, .9) + s.g.normal(0, .5, 3), 'spray', s.u(.72, 1.05), w2 + .05, UP + s.g.normal(0, .5, 3))
        p2, d2, _, w2 = s.at(b, 1.)
        for _ in range(3): s.twig(p2, d2 + UP * .4 + s.g.normal(0, .4, 3), 'spray', s.u(.8, 1.1), w2 + .05, UP + s.g.normal(0, .5, 3))
    p2, d2, _, w2 = s.at(st, 1.)
    for a in range(9): s.twig(p2 - UP * s.u(0, .8), UP + s.g.normal(0, .7, 3), 'spray', s.u(.8, 1.), w2)
    for i in range(int(14 if not old else 9)): # dead stubs below the crown
        y = s.u(clear * .45, clear); tu = s.u(0, 6.28); p, d, r, sw = s.at(st, np.interp(y * h, st['p'][:, 1], np.arange(len(st['p']))) / (len(st['p']) - 1)); P = s.grow(p, [math.cos(tu), s.u(-.3, .2), math.sin(tu)], s.u(.3, 1.5), 4, .3, -.1); s.branch(P, np.linspace(.018, .004, 5), 2, sw, .4)
    s.tight = 1.0; return s


def leader(h, seed, wide=.2, low=.2, r=.009, limbs=26, tilt=(68, 50, 26), peak=.35, lift=.2, sub=2.4, per=2.0, cards=2, young=(.1, .2), wander=.25, droop=0., bark1=1., lean=.03, stems=1, size=1.):
    """A deciduous tree with one stem right to the top (aspen, alder, young wood)."""
    s = Plant(h, seed); holes = [(s.u(0, 6.28), s.u(.1, .9)) for _ in range(3)]
    for q in range(stems):
        a0 = q * 6.283 / stems + s.u(0, 1); base = (0, 0) if stems == 1 else (.22 * math.cos(a0), .22 * math.sin(a0)); H = h * (1 if q == 0 else s.u(.78, .95)); st = stem(s, H, r * H, lean if stems == 1 else .10, .010, 13, 1.35, lambda t: np.clip((t - young[0]) / max(1e-3, young[1] - young[0]), 0, 1), .85, base); n = int(limbs * (1 if stems == 1 else .75)); turn = s.u(0, 6.28)
        for i in range(n):
            t = (i + s.u(0, .8)) / n; y = low + (.97 - low) * t ** .95; turn += 2.4 + s.n(.4); p, d, r0, sw = s.at(st, np.interp(y * H, st['p'][:, 1], np.arange(len(st['p']))) / (len(st['p']) - 1)); f = 1 - ((t - peak) / (1.02 - peak)) ** 2 if t > peak else 1 - .45 * ((peak - t) / peak) ** 2; L = h * wide * max(.12, f) ** .8 * s.u(.6, 1.2)
            if any(abs((turn - a + math.pi) % 6.283 - math.pi) < .55 and abs(t - b) < .10 for a, b in holes): L *= .5
            ti = math.radians(np.interp(t, [0, .5, 1], tilt) + s.n(8)); d0 = np.array([math.sin(ti) * math.cos(turn), math.cos(ti), math.sin(ti) * math.sin(turn)]); P = s.grow(p, d0, L, 7, wander, lift, -droop); rr = min(r0 * .55, .010 + .012 * L); b = s.branch(P, rr * (1 - np.linspace(0, 1, 8)) ** .8 + .005, 1, sw + .2 * np.linspace(0, 1, 8) * min(1, L / 2), bark1); k = max(2, int(L * sub)); sg = 1
            for j in range(k):
                u = .28 + .72 * (j + s.u(-.3, .3)) / k; p1, d1, r1, w1 = s.at(b, u); sg = -sg; o = unit(np.cross(d1, UP)) * sg; dd = unit(d1 * s.u(.5, .9) + o * s.u(.5, 1.) + UP * s.u(-.15, .6)); l = (.30 + .30 * L * (1 - .5 * u)) * s.u(.6, 1.25); Q = s.grow(p1, dd, l, 4, .3, .15, -droop); c = s.branch(Q, np.linspace(min(r1 * .6, .009), .003, 5), 2, w1 + .08 * np.linspace(0, 1, 5), bark1); m = max(1, int(round(l * per)))
                for a in range(m + 1):
                    p2, d2, _, w2 = s.at(c, .25 + .75 * a / m)
                    for _ in range(cards): s.twig(p2, d2 * .8 + UP * s.u(-.1, .5) + s.g.normal(0, .5, 3), 'spray', s.u(.78, 1.12) * size, w2 + .07)
            p2, d2, _, w2 = s.at(b, 1.)
            for _ in range(cards): s.twig(p2 - d2 * .1, d2 + s.g.normal(0, .35, 3), 'spray', s.u(.85, 1.1) * size, w2 + .06)
        p2, d2, _, w2 = s.at(st, 1.)
        for a in range(6): s.twig(p2 - UP * s.u(0, .8), UP + s.g.normal(0, .45, 3), 'spray', s.u(.8, 1.) * size, w2)
    s.tight = 1.0; return s


# ---- trees that spread: they grow to where there is light

def crown(h, seed, clear=.14, wide=.36, mid=.58, tall=.43, r=.021, lumps=46, lump=(.055, .115), step=.02, forks=3, fork=.2, spread=.5, egg=.0, young=(.0, .01), n_att=5200, cards=6, twig_r=.0062, size=1., droop=0., crook=.12, lean=.03, hollow=.42, tropism=.10, light=.5, side=None, reach=.16, tips=1.0):
    """egg > 0: broader below. lump: size range of the leafy cushions, shares of the height; hollow: how much of the inside is bare; light: gaps."""
    s = Plant(h, seed); g = s.g; C = np.array([0, h * mid, 0]); E = np.array([h * wide, h * tall, h * wide]); D = step * h
    # cushions on the crown's skin and some within
    L = []; i = 0; k = int(lumps * 1.3)
    while i < k:
        y = 1 - 2 * (i + .5) / k; a = i * 2.39996 + g.normal(0, .25); q = np.array([math.sqrt(max(0, 1 - y * y)) * math.cos(a), y, math.sqrt(max(0, 1 - y * y)) * math.sin(a)]); i += 1
        if y < -.75: continue
        rr = g.uniform(*lump) * h; w = 1 - egg * y; R = g.uniform(.66, 1.0) if g.random() < .85 else g.uniform(.35, .7); c = C + q * E * np.array([w, 1, w]) * R * (1 - .5 * rr / (h * wide)); 
        if side is not None: c = c + np.asarray(side) * h * max(0, y + .3)
        if c[1] - rr * .6 < clear * h: c[1] = clear * h + rr * g.uniform(.6, 1.1)
        L.append((c, rr))
    keep = [i for i in range(len(L)) if g.random() > light * .3]; L = [L[i] for i in keep]; w = np.array([q[1] ** 2 for q in L]); w /= w.sum(); idx = g.choice(len(L), n_att, p=w); o = g.normal(0, 1, (n_att, 3)); o /= np.linalg.norm(o, axis=1, keepdims=True); att = np.array([L[i][0] for i in idx]) + o * [1, .72, 1] * (np.array([L[i][1] for i in idx]) * g.uniform(.25, 1, n_att) ** .45)[:, None]
    att = att[att[:, 1] > clear * h * .9]; s.lump = np.array([q[0] for q in L]); s.lump_r = np.array([q[1] for q in L])
    # the bole and its first forks
    top = fork * h; nodes = [np.array([0., 0, 0])]; par = [-1]; a0 = s.u(0, 6.28); dirn = unit([math.cos(a0) * lean * 2, 1, math.sin(a0) * lean * 2])
    while nodes[-1][1] < top: nodes.append(nodes[-1] + unit(dirn + g.normal(0, .03, 3)) * D); par.append(len(nodes) - 2)
    base = len(nodes) - 1
    for f in range(forks):
        a = a0 + f * 6.283 / forks + s.n(.3); d = unit([math.cos(a) * spread, 1, math.sin(a) * spread]) if forks > 1 else UP; j = base - (f % 2) * min(2, base - 1); ln = h * s.u(.10, .20)
        for _ in range(int(ln / D)): d = unit(d + g.normal(0, crook, 3) + UP * .05); nodes.append(nodes[j] + d * D); par.append(j); j = len(nodes) - 1
    N = np.array(nodes); par = list(par); di, dk = reach * h, 1.9 * D; tries = 0
    while len(att) and len(N) < 9000 and tries < 400:
        tries += 1; T = cKDTree(N); dist, who = T.query(att); act = dist < di
        if not act.any(): 
            di *= 1.4; 
            if di > h: break
            continue
        v = (att[act] - N[who[act]]) / np.maximum(1e-6, dist[act])[:, None]; S = np.zeros_like(N); np.add.at(S, who[act], v); live = np.unique(who[act]); d = S[live] + np.maximum(1e-6, np.linalg.norm(S[live], axis=1))[:, None] * (UP * tropism + g.normal(0, crook, (len(live), 3))); d /= np.maximum(1e-6, np.linalg.norm(d, axis=1, keepdims=True)); new = N[live] + d * D
        ok = T.query(new)[0] > .45 * D; new, live = new[ok], live[ok]
        if not len(new): att = att[g.random(len(att)) > .15]; continue
        N = np.concatenate([N, new]); par += live.tolist(); att = att[cKDTree(new).query(att)[0] > dk]
    n = len(N); kids = [[] for _ in range(n)]
    for i in range(1, n): kids[par[i]].append(i)
    order = sorted(range(n), key=lambda i: -i); tip = np.zeros(n)
    for i in order: tip[i] = max(1, sum(tip[k] for k in kids[i]))
    R0 = r * h; e = math.log(max(2, tip[0])) / math.log(R0 / twig_r); rad = twig_r * tip ** (1 / e)
    # threads: the thickest child goes on, the others begin new branches
    dist = np.zeros(n)
    for i in range(1, n): dist[i] = dist[par[i]] + D
    todo = [(0, None)]; far = max(dist.max(), 1e-6)
    while todo:
        i, p0 = todo.pop(); th = [i]
        while kids[th[-1]]: 
            c = sorted(kids[th[-1]], key=lambda k: -rad[k]); th.append(c[0]); todo += [(k, th[-2]) for k in c[1:]]
        P = N[([p0] if p0 is not None else []) + th]; rr = rad[th]; rr = np.r_[min(rr[0] * 1.15, rad[p0] * .9), rr] if p0 is not None else rr
        for _ in range(2):
            if len(P) > 2: Q = P.copy(); Q[1:-1] = (P[:-2] + 2 * P[1:-1] + P[2:]) / 4; P = Q
        for _ in range(8 if p0 is None else 3):      # wood swells into a fork, it has no steps
            if len(rr) > 2: q = rr.copy(); q[1:-1] = (rr[:-2] + 2 * rr[1:-1] + rr[2:]) / 4; rr = q
        ids = np.array(([p0] if p0 is not None else []) + th); sw = .5 * (P[:, 1] / h) ** 2 + .22 * np.clip(dist[ids] / far - .3, 0, 1) + .10 * np.clip(1 - rr / .02, 0, 1); lev = 0 if p0 is None else 1 if rr[0] > .03 else 2; yg = np.clip((P[:, 1] / h - young[0]) / max(1e-3, young[1] - young[0]), 0, 1)
        if p0 is None:
            P = np.concatenate([[P[0] - [0, .5, 0]], [P[0]], [P[0] * .6 + P[1] * .4], P[1:]]); rr = np.r_[rr[0], rr[0], rr[0], rr[1:]]; sw = np.r_[0, sw[0], sw[0], sw[1:]]; yg = np.r_[yg[0], yg[0], yg[0], yg[1:]]; rr = rr * (1 + .50 * np.exp(-np.maximum(0, P[:, 1]) / (R0 * 1.3)))
        s.branch(P, rr, lev, sw, yg)
    # leaves on the thin wood
    thin = np.where(rad < twig_r * 1.9)[0]; thin = thin[(N[thin, 1] > clear * h * .8)]; mid_ = C
    for i in thin:
        d = unit(N[i] - N[par[i]]); end = not kids[i]; o = unit((N[i] - C) / E); w = .5 * (N[i][1] / h) ** 2 + .32
        for j in range(cards if end else int(tips * .75 * cards / 3 + g.random())):
            s.twig(N[i] - d * D * g.uniform(-.1, .9) + g.normal(0, .06, 3) * min(1, h / 12), d * (1. if end else .5) + o * .35 + UP * (g.uniform(-.1, .45) - droop) + g.normal(0, .5, 3), 'spray', s.u(.8, 1.12) * size, w)
    s.tight = 1.0; return s


def pollard(h, seed, trunk=2.6, r=.33, n=26):
    """A willow by a farm, cut back at head height every few years: a thick knobbly bole and a mop of straight rods."""
    s = Plant(h, seed); st = stem(s, trunk, r * .75, .05, .02, 7, 1.15, lambda t: 0., .30, r1=r * .32); st['p'][-1][1] -= .1; top = st['p'][-1]
    s.branch([top - UP * .35, top - UP * .1, top + UP * .12, top + UP * .26], [r * .85, r * 1.28, r * 1.1, r * .3], 0, .02, 0.)
    for i in range(n):
        a = i * 2.4 + s.n(.3); tilt = math.radians(6 + 74 * ((i + .5) / n) ** .8 + s.n(5)); d = np.array([math.sin(tilt) * math.cos(a), math.cos(tilt), math.sin(tilt) * math.sin(a)]); L = (h - trunk) * s.u(.8, 1.05) * (1 - .15 * (i / n)); P = s.grow(top + d * r * .7, d, L, 7, .12, .15, -.15); b = s.branch(P, np.linspace(.026, .005, 8), 1, np.linspace(.03, .5, 8), 1.); k = int(L * 3.4); sg = 1
        for j in range(k):
            u = .16 + .84 * (j + s.u(0, .6)) / k; p1, d1, _, w1 = s.at(b, u); sg = -sg; o = unit(np.cross(d1, UP + s.g.normal(0, .6, 3))) * sg; s.twig(p1, d1 * .9 + o * s.u(.3, .8) + UP * .1, 'spray', s.u(.75, 1.05), w1 + .06)
        p1, d1, _, w1 = s.at(b, 1.); s.twig(p1 - d1 * .2, d1, 'spray', 1., w1 + .05)
    s.tight = 1.0; return s


def shrub(h, seed, wide=.5, stems=14, cards=2, lean=(6, 42), size=1., bare=.12, arch=0., sub=3.0, r=.016, round_=.8, tag='spray', foot=.22):
    """Many stems from one foot."""
    s = Plant(h, seed); W = wide * h
    for i in range(stems):
        a = i * 2.39996 + s.n(.35); f = ((i + .5) / stems) ** .6; tilt = math.radians(lean[0] + (lean[1] - lean[0]) * f + s.n(4)); L = h * (1 - (1 - round_) * f) * s.u(.80, 1.05) / math.cos(tilt * .55) * .92; p = np.array([math.cos(a), 0, math.sin(a)]) * W * foot * f; d = np.array([math.sin(tilt) * math.cos(a), math.cos(tilt), math.sin(tilt) * math.sin(a)]); P = s.grow(p - UP * .08, d, L, 7, .18, .1, -arch); b = s.branch(P, np.linspace(r, r * .25, 8), 1, .28 * np.linspace(0, 1, 8) ** 1.5 * min(1.5, h / 2), 0.); k = max(3, int(L * sub)); sg = 1
        for j in range(k):
            u = bare + (1 - bare) * (j + s.u(0, .7)) / k; p1, d1, _, w1 = s.at(b, u); sg = -sg; o = unit(np.cross(d1, UP + s.g.normal(0, .5, 3))) * sg; out = unit(np.array([p1[0], .1, p1[2]]) + s.g.normal(0, .05, 3))
            for _ in range(cards): s.twig(p1, d1 * s.u(.3, .8) + o * s.u(.3, .9) + out * .6 + s.g.normal(0, .3, 3), tag, s.u(.75, 1.1) * size, w1 + .05)
        p1, d1, _, w1 = s.at(b, 1.); s.twig(p1 - d1 * .2 * size, d1, tag, size, w1 + .05)
    s.tight = 1.0; return s
