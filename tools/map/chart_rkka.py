"""The commander's map of the Red Army: a sheet 1:50 000 in the manner of the RKKA survey sheets of the thirties, drawn anew.

    python tools/map/chart_rkka.py <folder with the 1 km laser grids of tile.py> <out folder>

Nothing of a scan is in it: ways, woods, houses and names come from malinava_lines.py (the played square) and malinava_far.py
(traced by hand), the contours from the laser survey of today at the levels of the old sheet, every 4 sazhens = 8.535 m.
"""
import json, math, os, sys
import numpy as np
from scipy import ndimage as nd
from shapely.geometry import LineString, Polygon, Point
from shapely.prepared import prep
import sheet as S, land_chart as L, grids
from sheet import cairo, line, fill, wipe, write, walk, offset, resample, smooth, path
from malinava_far import *
import malinava_far as F, malinava_lines as M
PPM = float(os.environ.get('PPM', 22)); PW, PH = 266., 256.; g = grids.SOVIET; R = np.random.default_rng(6)
(la0, la1), (lo0, lo1) = L.LAT, L.LON
s = S.Sheet(PW, PH, PPM, g, 50000, (0, 0), (0, 0), 0.255, ['black', 'brown', 'blue', 'green', 'tint'])
x0, y0 = s.deg(la1, lo0); s.M[0, 2] += 27. - x0; s.M[1, 2] += 37. - y0       # the north-west corner's place on the paper
C = {k: s.deg(*v) for k, v in dict(nw=(la1, lo0), ne=(la1, lo1), se=(la0, lo1), sw=(la0, lo0)).items()}; print('corners', C, 'affine off by %.2f m' % s.err)
K, BR, BL, GR, TI = (s.cx[i] for i in ('black', 'brown', 'blue', 'green', 'tint')); BUTT, ROUND = cairo.LINE_CAP_BUTT, cairo.LINE_CAP_ROUND
frame = [C['nw'], C['ne'], C['se'], C['sw']]; P = lambda l: s.pts(l)
for c in (K, BR, BL, GR, TI): c.save(); path(c, frame, True); c.clip()
W = L.ways(); town = L.built(); ptown = prep(town)
jit = lambda a: (R.random() - .5) * 2 * a
hand = lambda p, a=.02, step=.5: [(x + jit(a), y + jit(a)) for x, y in resample(p, step)]                     # a line drawn by hand

# ---- woods: a pale ground, a net of darker spots, a line round the edge
wood = [Polygon(p).buffer(0) for p in WOODS]; hole = [Polygon(p).buffer(0) for p in HOLES + CLEARED]; from shapely.ops import unary_union
wood.append(Polygon(M.WOOD[0]).buffer(0)); wood = unary_union(wood).difference(unary_union(hole + [LineString(q).buffer(19, cap_style=2) for q in GLADES]))
cut = [LineString(q).buffer(26, cap_style=2) for q in W['high']]; wood = wood.difference(unary_union(cut + [LineString(q).buffer(17) for q in RAIL])).buffer(-3).buffer(3)
for q in wood.geoms:
    for c in (TI, GR):
        c.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); c.new_path()
        for r in [q.exterior] + list(q.interiors): path(c, P(smooth(list(r.coords)[:-1], True)), True)
        if c is TI: c.set_source_rgba(0, 0, 0, 1); c.fill()
        else:
            c.save(); c.clip(); a, b = s.at(q.bounds[0], q.bounds[1]); a2, b2 = s.at(q.bounds[2], q.bounds[3]); a, a2, b, b2 = max(a, 26) - 2, min(a2, 216) + 2, max(b, 36) - 2, min(b2, 226) + 2; d = .30
            xs = np.arange(min(a, a2), max(a, a2), d); ys = np.arange(min(b, b2), max(b, b2), d * .866)
            c.set_source_rgba(0, 0, 0, 1)
            for j, y in enumerate(ys):
                u = xs + (j % 2) * d / 2 + R.normal(0, .055, len(xs)); v = y + R.normal(0, .055, len(xs)); r = np.clip(R.normal(.090, .022, len(xs)), .04, .14)
                for X, Y, rr in zip(u, v, r): c.new_sub_path(); c.arc(X, Y, rr, 0, 6.283)
                c.fill()
            c.restore(); c.new_path()
            for r in [q.exterior] + list(q.interiors): path(c, P(smooth(list(r.coords)[:-1], True)), True)
            c.set_source_rgba(0, 0, 0, .95); c.set_line_width(.26); c.stroke()
for x, z in TREES[0] + [(x + jit(30), z + 30 + jit(20)) for x, z in TREES[0] if R.random() < .6]:
    X, Y = s.at(x, z); GR.set_line_width(.15); GR.set_source_rgba(0, 0, 0, .95); GR.new_sub_path(); GR.arc(X, Y, .24 + jit(.05), 0, 6.283); GR.stroke()

# ---- relief: every 4 sazhens a line, between them a thinner broken one, teeth where the bank is steep
h, o = L.relief_smooth(sys.argv[1], 19.); gz, gx = np.gradient(L.relief_smooth(sys.argv[1], 9.)[0], o[2]); gx, gz = np.nan_to_num(gx), np.nan_to_num(gz); slope = np.hypot(gx, gz)
near = prep(unary_union([LineString(l) for l in RIVER]).buffer(130).intersection(L.box(-1300, 1000, 3400, 3000)))
def teeth(q):
    """A bank: the line itself fat, teeth down the slope."""
    w = walk(q, 14.); st = np.array([L.sample(slope, o, x, z) for x, z, _ in w]); st = nd.maximum_filter1d(nd.gaussian_filter1d(st, 1.5), 5) if len(w) > 5 else st * 0
    for i, (x, z, a) in enumerate(w):
        lim = .10 if near.contains(Point(x, z)) else .19
        if st[i] < lim: continue
        gx_, gz_ = L.sample(gx, o, x, z), L.sample(gz, o, x, z); n = math.hypot(gx_, gz_) + 1e-6; X, Y = s.at(x, z); u, v = -gx_ / n, -gz_ / n; t = .30 + min(st[i] - lim, .3) * .9; fill(BR, [(X - v * .15, Y + u * .15), (X + v * .15, Y - u * .15), (X + u * t + jit(.05), Y + v * t + jit(.05))])
        if i + 1 < len(w): line(BR, [(X, Y), s.at(*w[i + 1][:2])], .27 + jit(.04), cap=ROUND)
for n in range(20, 48):                               # in half-steps of 2 sazhens = 4.267 m
    for q in L.contours(h, o, n * 4.2672):
        ln = float(np.hypot(*np.diff(q, axis=0).T).sum())
        if ln < (150 if n % 2 == 0 else 420): continue
        p = LineString(q).simplify(4.).coords[:]; p = P(smooth(p) if p[0] != p[-1] else smooth(p[:-1], True) + [smooth(p[:-1], True)[0]])
        if n % 2 == 0:
            line(BR, hand(p, .012, .35), .18 if n % 8 else .25, cap=ROUND); teeth([tuple(t) for t in q])
            if q[0][0] == q[-1][0] and ln < 2600:     # a tick down the slope on every small ring
                i = int(np.argmin(q[:, 1])); X, Y = s.at(*q[i]); gx_, gz_ = (L.sample(t, o, *q[i]) for t in (gx, gz)); m = math.hypot(gx_, gz_) + 1e-6; line(BR, [(X, Y), (X - gx_ / m * .75, Y - gz_ / m * .75)], .15, cap=ROUND)
        else: line(BR, hand(p, .012, .35), .11, (3.4, .45), a=.95)

# ---- water
for l in BROOKS: line(BL, hand(smooth(P(l)), .035), .17, cap=ROUND)
for l in DITCHES: line(BL, P(l), .16, cap=ROUND)
for l in RIVER:
    p = hand(smooth(P(l)), .05, .4); n = len(p)
    for i in range(0, n - 2, 3): line(BL, p[i:i + 5], .27 + .10 * math.sin(i * .21) + .1 * R.random(), cap=ROUND)
bog = unary_union([LineString(q).buffer(17, cap_style=2) for q in MARSH] + [Polygon(p).buffer(0) for p in BOGS]).buffer(22, join_style=2).buffer(-22, join_style=2).buffer(-5).simplify(4); dry = prep(unary_union([LineString(l).buffer(14) for l in W['high'] + RAIL]))
for q in getattr(bog, 'geoms', [bog]):
    if q.area < 1500: continue
    a, b, a2, b2 = q.bounds; (X, Y), (X2, Y2) = s.at(a, b), s.at(a2, b2); lo, hi = min(Y, Y2) - .2, max(Y, Y2) + .2
    for y in np.arange(math.floor(lo / .56) * .56, hi, .56):
        x = min(X, X2) - 1.5; p = [np.linalg.solve(s.M[:, :2], np.array((x + t, y)) - s.M[:, 2]) for t in (0, abs(X2 - X) + 3)]; m = q.intersection(LineString(p))
        for l in L.parts(m):
            if l.length < 26: continue
            (u, v), (u2, v2) = (s.at(*c) for c in (l.coords[0], l.coords[-1])); u, u2 = min(u, u2) + jit(.35), max(u, u2) + jit(.35); c = u
            while c < u2 - .4:                                # broken here and there, as the pen was lifted
                n = min(u2, c + 1.8 + R.exponential(2.6)); yy = y + jit(.03)
                if not dry.contains(Point(l.interpolate(.5, True))): line(BL, [(c, yy), ((c + n) / 2, yy + jit(.03)), (n, yy + jit(.03))], .145 + jit(.03), cap=ROUND)
                c = n + .16 + R.random() * .3

# ---- meadows: dots round them, two strokes in them
pw = prep(wood)
for l in MEADOW:
    for x, y, a in walk(P(l), .44): K.set_source_rgba(0, 0, 0, 1); K.arc(x + jit(.02), y + jit(.02), .1 + jit(.018), 0, 6.283); K.fill()
for x, z in GRASS[0]:
    X, Y = s.at(x, z)
    for d in (-.19, .21): line(K, [(X + d + jit(.02), Y - .42 + jit(.05)), (X + d + jit(.02), Y + .42 + jit(.05))], .125 + jit(.02), cap=ROUND)
for x, z in CUT_SIGNS[0]:
    X, Y = s.at(x, z); line(K, [(X - .2, Y - .5), (X - .14, Y + .35), (X + .28, Y + .3)], .11, cap=ROUND)

# ---- ways
def out_of_town(l): return [list(q.coords) for q in L.parts(LineString([p[:2] for p in l]).difference(town)) if q.length > 12]
for l in W['solid']:
    for q in out_of_town(l): line(K, hand(smooth(P(q)), .012), .30, cap=BUTT)
for l in W['dash']:
    for q in out_of_town(l): line(K, hand(smooth(P(q)), .012), .28, (2.05, .62), cap=BUTT)
for l in W['field']:
    for q in out_of_town(l): line(K, P(q), .16, (1.1, .5), cap=BUTT)
for l in W['high']:
    for q in out_of_town(l):
        p = smooth(P(q))
        for d, w in ((.25, .25), (-.32, .30), (.455, .10)): line(K, offset(resample(p, 1.), d), w)
# trees along the highway south of the village
ps = [q for q in resample(P(W['high'][0]), .1)]; zs = [s.at(0, 1600)[1], s.at(0, 2900)[1]]
for i, (x, y, a) in enumerate(walk(P(W['high'][0]), 1.35)):
    if zs[0] < y < zs[1]:
        for d in (-1.0, 1.0): X, Y = x - math.sin(a) * d, y + math.cos(a) * d; K.new_path(); K.arc(X, Y, .17, 0, 6.283); K.set_line_width(.085); K.set_source_rgba(0, 0, 0, 1); K.stroke()
for l in RAIL:
    p = resample(smooth(P(l)), .5); line(K, p, .62)
    for i, (x, y, a) in enumerate(walk(p, 1.55)):
        if i % 2: X2, Y2 = x + math.cos(a) * 1.5, y + math.sin(a) * 1.5; wipe(K, [(x, y), (X2, Y2)], .36)
    for i, (x, y, a) in enumerate(walk(p, .3)):          # the bank it runs on
        if (i // 60) % 5 == 4: continue
        for d in (-1, 1): X, Y = x - math.sin(a) * .42 * d, y + math.cos(a) * .42 * d; line(K, [(X, Y), (X - math.sin(a) * .34 * d, Y + math.cos(a) * .34 * d)], .13)
# bridges and culverts, where a way goes over water
water = [LineString(l) for l in BROOKS + RIVER + DITCHES]
for l in W['solid'] + W['dash'] + W['high']:
    t = LineString([p[:2] for p in l])
    for w_ in water:
        i = t.intersection(w_)
        for q in ([i] if i.geom_type == 'Point' else getattr(i, 'geoms', [])):
            if q.geom_type != 'Point' or ptown.contains(q): continue
            d = t.project(q); a, b = t.interpolate(max(d - 15, 0)), t.interpolate(d + 15); (X, Y), (X1, Y1), (X2, Y2) = s.at(q.x, q.y), s.at(a.x, a.y), s.at(b.x, b.y); an = math.atan2(Y2 - Y1, X2 - X1); K.save(); K.translate(X, Y); K.rotate(an)
            wipe(K, [(-.42, -.3), (.42, -.3), (.42, .3), (-.42, .3)])
            for k in (-1, 1): line(K, [(-.62, k * .62), (-.32, k * .34), (.32, k * .34), (.62, k * .62)], .13, cap=ROUND)
            K.restore()

# ---- villages
def hatch(polys):
    for q in polys:
        p = P(q); K.save(); path(K, p, True); K.clip(); xs = [t[0] for t in p]; ys = [t[1] for t in p]; r = max(ys) - min(ys)
        for x in np.arange(min(xs) - r, max(xs) + r, .43): line(K, hand([(x, max(ys)), (x + r, min(ys))], .015, .8), .115)
        K.restore(); line(K, hand(p + [p[0]], .02, .6), .16)
def black(polys):
    for q in polys: p = P(q); fill(K, p); line(K, hand(p + [p[0]], .03, .35), .06)
hatch(F.MAL_GARDENS + NORTH_ROW); black(L.street())
for q in NORTH_ROW: p = P(q); fill(K, [p[0], p[1], ((p[1][0] + p[2][0]) / 2, (p[1][1] + p[2][1]) / 2), ((p[0][0] + p[3][0]) / 2, (p[0][1] + p[3][1]) / 2)])
black([L.house(*q) for q in MAL_HOUSES])
for q in MAL_YARDS: p = P(q); wipe(K, p); line(K, p + [p[0]], .16); m = [((a[0] + p[1][0]) / 2, (a[1] + p[1][1]) / 2) for a in p]; fill(K, m)
for v in VILLAGES.values():
    hatch(v['h']); black(v['s']); black([L.house(*q) for q in v['r']])
    for a, b in v['y']: p = P(a); wipe(K, p); line(K, p + [p[0]], .16); fill(K, P(b))
for x, z in M.FARMS:                                    # farms of the land reform
    if not ptown.contains(Point(x, z)) and all(math.hypot(x - q[0], z - q[1]) > 45 for q in MAL_HOUSES) and max(abs(x), abs(z)) > 700: black([L.house(x, z, 34, 26, R.integers(-30, 30))])
for l in W['high'] + W['solid'] + W['dash']:            # the streets stay white
    for q in L.parts(LineString([p[:2] for p in l]).intersection(town)): wipe(K, P(q.coords), .30 if l in W['high'] else .24)
for q in CEMETERIES:
    p = P(q); wipe(K, p); line(K, p + [p[0]], .14); cx, cy = np.mean(p, 0)
    for d in (-.55, .55): dx, dy = (p[1][0] - p[0][0]), (p[1][1] - p[0][1]); n = math.hypot(dx, dy); X, Y = cx + dx / n * d, cy + dy / n * d; line(K, [(X, Y - .35), (X, Y + .35)], .13); line(K, [(X - .22, Y - .1), (X + .22, Y - .1)], .13)
for a, b in ARROWS:                                      # which way the water runs
    (X, Y), (X2, Y2) = s.at(*a), s.at(*b); an = math.atan2(Y2 - Y, X2 - X); n = math.hypot(X2 - X, Y2 - Y); K.save(); K.translate(X, Y); K.rotate(an); line(K, [(0, 0), (n, 0)], .09); fill(K, [(n + .3, 0), (n - .75, -.3), (n - .5, 0), (n - .75, .3)])
    for t in np.arange(0, 1.6, .3): line(K, [(t, 0), (t - .35, -.3)], .13); line(K, [(t, 0), (t - .35, .3)], .13)
    K.restore()

# ---- the kilometre grid
e0, n0 = grids.grid(g, 0, 0); E = range(int(e0 // 1000) - 6, int(e0 // 1000) + 7); N = range(int(n0 // 1000) - 6, int(n0 // 1000) + 7)
G = lambda e, n: s.grid(e * 1000., n * 1000.)
for e in E: line(K, [G(e, N[0]), G(e, N[-1])], .175)
for n in N: line(K, [G(E[0], n), G(E[-1], n)], .175)

# ---- points of height, and the letters
AT = {t: (-1.2, .72) for t in ('133,5', '132,0', '130,5', '123,1', '134,2', '148,7')} | {'146,3': (-2.2, -1.3), '121,1': (.6, -1.3), '115,2': (-.4, -1.5), '116,2': (1.2, .9)}      # where the figure stands by its point
for k, x, z, t in HEIGHTS_RU:
    X, Y = s.at(x, z)
    if not (C['nw'][0] < X < C['se'][0] and C['nw'][1] < Y < C['se'][1]): continue
    if k == 'o':
        K.new_path(); K.arc(X, Y, .44, 0, 6.283); K.set_line_width(.17); K.set_source_rgba(0, 0, 0, 1); K.stroke(); K.arc(X, Y, .11, 0, 6.283); K.fill()
        for a in range(4): u, v = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2); fill(K, [(X + u * .46 - v * .16, Y + v * .46 + u * .16), (X + u * .46 + v * .16, Y + v * .46 - u * .16), (X + u * .82, Y + v * .82)])
    elif k == 't': wipe(K, [(X - .6, Y + .45), (X + .6, Y + .45), (X, Y - .75)]); line(K, [(X - .6, Y + .45), (X + .6, Y + .45), (X, Y - .75), (X - .6, Y + .45)], .19); K.arc(X, Y, .1, 0, 6.283); K.fill()
    else: wipe(K, [(X - .5, Y - .5), (X + .5, Y - .5), (X + .5, Y + .5), (X - .5, Y + .5)]); line(K, [(X - .5, Y - .5), (X + .5, Y - .5), (X + .5, Y + .5), (X - .5, Y + .5), (X - .5, Y - .5)], .19); K.arc(X, Y, .1, 0, 6.283); K.fill()
    dx, dy = AT.get(t, (1.35, .72)); write(K, 'farm', t, X + dx, Y + dy, 1.62, squeeze=.8, space=.05, bold=.06, anchor=1 if dx < 0 else 0)
for f, L_ in NAMES_RU.items():
    if f == 'river':
        for t, l in L_: write(K, 'river', t, 0, 0, 2.1, along=smooth(P(l)), bold=.05)
        continue
    for q in L_:
        X, Y = s.at(q[1], q[2]); X2, Y2 = s.at(q[3], q[2]); w = X2 - X; tilt = 0.
        if f == 'bold':
            write(K, 'village', q[0], X, Y, 2.36, width=w if q[4] or q[0] in ('Застенки', 'Мал.', 'Бол.') else None, turn=tilt, squeeze=.86, bold=.02)
            if q[4]: a, b = s.at(q[5], q[6]); write(K, 'digits', q[4], a, b, 1.55, anchor=.5, bold=.06, space=.12, turn=tilt)
        elif f == 'farm': write(K, 'farm', q[0], X, Y, 2.0, width=w, turn=tilt, squeeze=.8)
        elif f == 'italic': write(K, 'italic', q[0], X, Y, 2.15 if len(q[0]) > 3 else 1.9, width=w if len(q[0]) > 2 else None, turn=tilt, bold=.05)
        else: write(K, 'light', q[0], X, Y, 2.0, width=w, turn=tilt)
for c in (K, BR, BL, GR, TI): c.restore()

# ---- the frame: neat line, room for the numbers, the ladder of minutes, the thick line
nw, ne, se, sw = (np.array(C[k]) for k in ('nw', 'ne', 'se', 'sw'))
def ring(d): return [(nw[0] - d, nw[1] - d), (ne[0] + d, ne[1] - d), (se[0] + d, se[1] + d), (sw[0] - d, sw[1] + d)]
line(K, ring(0) + ring(0)[:1], .16, cap=cairo.LINE_CAP_SQUARE); A, B = 4.7, 6.1
for d in (A, B): line(K, ring(d) + ring(d)[:1], .15, cap=cairo.LINE_CAP_SQUARE)
line(K, ring(9.1) + ring(9.1)[:1], 2.0, cap=cairo.LINE_CAP_SQUARE); K.set_line_join(cairo.LINE_JOIN_MITER); line(K, ring(9.1) + ring(9.1)[:1] + ring(9.1)[1:2], 2.0); K.set_line_join(cairo.LINE_JOIN_ROUND)
for p in frame:                                          # the corner of the degrees runs out to the ladder
    sx, sy = (-1 if p[0] < 100 else 1), (-1 if p[1] < 100 else 1); line(K, [p, (p[0] + sx * A, p[1])], .14); line(K, [p, (p[0], p[1] + sy * A)], .14)
def ladder(a, b, m, n_):
    a, b = np.array(a), np.array(b)
    for i in range(m):
        if i % 2: continue
        p, q = a + (b - a) * i / m, a + (b - a) * (i + 1) / m; k = int(np.hypot(*(q - p)) / .72)
        for j in range(k + 1): t = p + (q - p) * j / k; line(K, [t, t + np.array(n_) * (B - A)], .15)
r = ring(A); ladder((nw[0], nw[1] - A), (ne[0], ne[1] - A), 9, (0, -1)); ladder((sw[0], sw[1] + A), (se[0], se[1] + A), 9, (0, 1)); ladder((nw[0] - A, nw[1]), (sw[0] - A, sw[1]), 5, (-1, 0)); ladder((ne[0] + A, ne[1]), (se[0] + A, se[1]), 5, (1, 0))
for e in E:                                               # the figures of the grid
    for top in (True, False):
        a, b = np.array(G(e, N[0])), np.array(G(e, N[-1])); y = nw[1] if top else sw[1]; x = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        if not nw[0] + 1 < x < se[0] - 1: continue
        d = -A if top else A; line(K, [(x, y), (x + (b[0] - a[0]) * d / (b[1] - a[1]), y + d)], .17); Y = y - 1.15 if top else y + 3.5
        ends = [q for q in E if nw[0] + 1 < G(q, N[6])[0] < se[0] - 1]
        if e in (ends[1], ends[-2]): write(K, 'digits', '%d' % (e // 100), x - 2.75, Y - .9, 1.5, squeeze=.85)
        write(K, 'digits', '%02d' % (e % 100), x + .35, Y, 2.35, squeeze=.86)
for n in N:
    for left in (True, False):
        a, b = np.array(G(E[0], n)), np.array(G(E[-1], n)); x = nw[0] if left else ne[0]; y = a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
        if not nw[1] + 1.5 < y < sw[1] - 1.5: continue
        d = -A if left else A; line(K, [(x, y), (x + d, y + (b[1] - a[1]) * d / (b[0] - a[0]))], .17); X = x - 4.35 if left else x + 1.5
        write(K, 'digits', '%02d' % (n % 100), X + (.6 if left else 0), y - .5, 2.35, squeeze=.86)
        ends = [q for q in N if nw[1] + 1.5 < G(E[6], q)[1] < sw[1] - 1.5]
        if n in (ends[1], ends[-2]): write(K, 'digits', '%d' % (n // 100), X - .1 if left else X - 1.3, y - 3.3, 1.35, squeeze=.8)
def dms(v): d = int(v + 1e-9); return d, int(round((v - d) * 60))
for k, sx, sy in (('nw', -1, -1), ('ne', 1, -1), ('se', 1, 1), ('sw', -1, 1)):
    x, y = C[k]; la, lo = (la1 if sy < 0 else la0), (lo0 if sx < 0 else lo1); d, m = dms(la)
    yy = y - 2.75 if sy < 0 else y + 1.75; d2, m2 = dms(lo)
    for i, t in enumerate((f"{d2}° {m2}'", f"{d}° {m}'")): write(K, 'latin', t, x + sx * 2.35, yy + i * 1.95, 1.12, anchor=.5, shear=.22, squeeze=.8)
xh, yh = s.at(1990, -4860); write(K, 'latin', 'в Режицу', xh + 2.2, nw[1] - 1.2, 1.35, shear=.22); xh, yh = s.at(-2260, 4740); write(K, 'latin', 'в Двинск', xh + 2.4, sw[1] + 3.1, 1.35, shear=.22)
mid = (nw[0] + ne[0]) / 2; write(K, 'latin', 'О—35—138—В, Г', G(E[6], N[6])[0] + 11.4, nw[1] - 1.2, 1.2, anchor=.5, shear=.22, squeeze=.86); write(K, 'latin', 'N—35—6—А, Б', G(E[6], N[6])[0] + 11.6, sw[1] + 3.3, 1.3, anchor=.5, shear=.22)

# ---- the margins
T = nw[1] - 10.1
write(K, 'latin', 'УПРАВЛЕНИЕ ВОЕННЫХ ТОПОГРАФОВ', mid, T - 14.6, 2.75, anchor=.5, space=.62, squeeze=.86); write(K, 'latin', 'Масштаб 1:50000 или 1 кл. в 2 см.', mid, T - 10.2, 2.35, anchor=.5, squeeze=.82, space=-.02, bold=.05)
w = write(K, 'title', 'N-35-6-А', mid - 5, T - 3.2, 5.1, anchor=.5, squeeze=.92, bold=.13, space=.12); write(K, 'plain', '(МАЛИНОВКА)', mid + w / 2 - 2.6, T - 3.5, 2.5, bold=.1, squeeze=.9)
write(K, 'latin', '1882 и 1913 г.г.', nw[0] + 4, T - 3.4, 2.7, squeeze=.72, bold=.06); write(K, 'plain', 'ЛАТВИЯ', ne[0] - 6, T - 3.6, 2.4, anchor=1, bold=.1, space=.1)
B_ = sw[1] + 10.1; x = mid - 34; write(K, 'digits', '1 : 50000', mid - 6, B_ + 3.9, 1.35, anchor=.5, space=.12)
k = 20.; y = B_ + 7.6; x0_ = x; x1 = x0_ + k                                           # the scale bar: a kilometre split in ten, then three whole ones
line(K, [(x0_, y), (x1 + 3 * k, y)], .13); line(K, [(x0_, y + .75), (x1 + 3 * k, y + .75)], .26); line(K, [(x0_, y), (x0_, y + .8)], .13); line(K, [(x1 + 3 * k, y), (x1 + 3 * k, y + .8)], .13)
for i in range(10):
    if i % 2 == 0: line(K, [(x0_ + i * 2, y + .4), (x0_ + i * 2 + 2, y + .4)], .6)
line(K, [(x1 + k, y + .4), (x1 + 2 * k, y + .4)], .6)
for t, q in (('Метр. 1000', x0_), ('500', x0_ + k / 2), ('0', x1), ('1', x1 + k), ('2', x1 + 2 * k), ('3 км.', x1 + 3 * k)): write(K, 'latin', t, q + (.5 if len(t) > 4 else 0), y - .75, 1.05, anchor=1 if 'Метр' in t else 0 if 'км' in t else .5, shear=.25)
write(K, 'latin', 'Сечение горизонталей через 8.535 метра', mid - 4, B_ + 12.9, 1.75, anchor=.5, shear=.27, space=.13, squeeze=.95)
# how steep: the way between two contours for each angle
x, y = mid + 58, B_ + 13.2; an = [.5, 1, 2, 3, 4, 5, 10, 15, 20, 30, 45]; X = [x + i * 2.7 for i in range(len(an))]; hh = lambda a, st: min(st / math.tan(math.radians(a)) / 50., 1e9)
for st, da in ((8.5344, ()), (4.2672, (1., .55))):
    p = [(X[i], y - hh(a, st)) for i, a in enumerate(an) if hh(a, st) < 14.]; p = smooth(p); line(K, [q for q in p if q[1] > B_ + .4], .15, da)
line(K, [(X[0], y), (X[-1], y)], .15); line(K, [(X[0], y), (X[0], y - 10.5)], .15)
for i, a in enumerate(an): line(K, [(X[i], y), (X[i], y - min(hh(a, 8.5344), 10.5))], .12); write(K, 'latin', '½°' if a < 1 else f'{a:g}°', X[i], y + 1.9, .95, anchor=.5, shear=.2)
# how the contours are counted
x, y = ne[0] + 13.2, nw[1] + 26.; TW = 26.5; write(K, 'latin', 'Объяснение счета', x + TW / 2, y - 5.6, 1.7, anchor=.5, squeeze=.75, bold=.05); write(K, 'latin', 'горизонталей', x + TW / 2, y - 3.2, 1.7, anchor=.5, squeeze=.75, bold=.05); write(K, 'latin', 'в метрах', x + TW / 2, y - 1.1, 1.25, anchor=.5)
c1, c2 = x + 7.6, x + 19.8; rows = list(range(22, 41)); H = 7 + len(rows) * 2.62
for a, w_ in ((0, .5), (.55, .13)): line(K, [(x, y + a), (x + TW, y + a)], w_)
line(K, [(x, y + 6.2), (x + TW, y + 6.2)], .14)
for a, w_ in ((x, .5), (c1, .14), (c2, .14), (x + TW, .5)): line(K, [(a, y), (a, y + H)], w_)
write(K, 'plain', 'Метр', x + 3.9, y + 3.9, 1.05, anchor=.5, bold=.05); write(K, 'plain', 'Саж.', (c2 + x + TW) / 2, y + 3.9, 1.05, anchor=.5, bold=.05)
for i, t in enumerate(('Изображение', 'горизонталей', 'на плане')): write(K, 'plain', t, (c1 + c2) / 2, y + 2.1 + i * 1.6, .95, anchor=.5, bold=.05)
for i, n in enumerate(rows):
    Y = y + 9 + i * 2.62; write(K, 'plain', ('%.2f' % (n * 4.2672)).replace('.', ','), x + 6.6, Y + .5, 1.02, anchor=1, bold=.06); write(K, 'plain', str(n * 2), (c2 + x + TW) / 2, Y + .5, 1.02, anchor=.5, bold=.06); line(K, [(c1 + 1.6, Y), (c2 - 1.6, Y)], .17 if n % 2 == 0 else .13, () if n % 2 == 0 else (2.4, .7))
y = sw[1] - 22; x += 2; p = [(x + .6, y), (x + 22, y), (x + 23, y + 17), (x, y + 17)]; line(K, p + p[:1], .15); line(K, smooth([(x + .2, y + 11), (x + 6, y + 13), (x + 11, y + 9), (x + 14, y + 12), (x + 22.6, y + 8.)]), .15)
write(K, 'latin', '1913 г.', x + 11.5, y + 5.5, 1.5, anchor=.5, shear=.25); write(K, 'latin', '1882 г.', x + 11.5, y + 16., 1.5, anchor=.5, shear=.25)
write(K, 'plain_i', 'Сводный лист из', x + 11.5, y - 8.6, 1.15, anchor=.5, bold=.05); write(K, 'plain_i', 'N—35—6—А, Б и О—35—138—В, Г', x + 11.5, y - 6.3, 1.05, anchor=.5, bold=.05, squeeze=.86)

# ---- printing
PAPER = (224., 216., 184.); im = S.paper(s.H, s.W, PPM, PAPER, 10)
im = S.printed(s, im, PAPER, dict(tint=((211, 208, 165), .9, 0., (.05, -.03), .026, .42), green=((166, 178, 102), .70, .2, (.05, -.03), .026, .42), blue=((90, 143, 152), .86, .25, (-.06, .05), .026, .42),
                                  brown=((156, 88, 56), .9, .25, (.07, .06), .026, .5), black=((42, 40, 37), .97, .14, (0., 0.), .022, .5)), 40)
out = sys.argv[2]
if os.environ.get('RAW'):                                # the clean print, to be held against the original
    np.save(os.environ['RAW'] + '.npy', (im * 255).astype('u1')); json.dump(dict(M=s.M.tolist(), ppm=PPM, w=PW, h=PH), open(f'{out}/chart_rkka_flat.json', 'w')); sys.exit()
LINEN = 4.; s.surf.clear(); s.cx.clear()
im, height, mask = S.aged(im, PPM, 3, [PW / 4, PW / 2, PW * 3 / 4], [PH / 3, PH * 2 / 3], linen=LINEN, dirty=.6)
print(S.save(f'{out}/chart_rkka', im, height, PPM, mask)); S.describe(s, out, 'chart_rkka', LINEN, None, 1000, side='rkka')
