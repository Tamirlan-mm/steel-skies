"""The commander's map of the Wehrmacht: a cut of the "Deutsche Heereskarte" 1:100 000, sheet 317 Dünaburg, issue of April 1944, drawn anew.

    python tools/map/chart_heer.py <folder with the 1 km laser grids of tile.py> <out folder>

Ways, woods and villages from malinava_lines.py and malinava_far.py, the farms of 1944 and the names off the sheet by hand, the contours
from the laser survey, every 10 m with 5 m lines between. The kilometre lines are the Deutsches Heeresgitter, two kilometres apart.
"""
import json, math, os, sys
import numpy as np
from scipy import ndimage as nd
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import unary_union
from shapely.prepared import prep
import sheet as S, land_chart as L, grids
from sheet import cairo, line, fill, wipe, write, walk, offset, resample, smooth, path
from malinava_far import *
import malinava_far as F, malinava_lines as M
PPM = float(os.environ.get('PPM', 38)); PW, PH = 160., 143.; g = grids.GERMAN; R = np.random.default_rng(17)
(la0, la1), (lo0, lo1) = L.LAT, L.LON
s = S.Sheet(PW, PH, PPM, g, 100000, (0, 0), (0, 0), 0.255, ['black', 'grey', 'brown', 'blue', 'green'])
q0 = [(float(a), float(b)) for a, b in (grids.undegrees(grids.SOVIET, la1, lo0), grids.undegrees(grids.SOVIET, la1, lo1), grids.undegrees(grids.SOVIET, la0, lo1), grids.undegrees(grids.SOVIET, la0, lo0))]      # the same land as on the other side's sheet
x0, y0 = s.at(*q0[0]); s.M[0, 2] += 13.5 - x0; s.M[1, 2] += 23.5 - y0
frame = [s.at(*p) for p in q0]; nw, ne, se, sw = (np.array(p) for p in frame); print('corners', frame, 'affine off by %.2f m' % s.err)
K, GY, BR, BL, GR = (s.cx[i] for i in ('black', 'grey', 'brown', 'blue', 'green')); ROUND = cairo.LINE_CAP_ROUND
P = lambda l: s.pts(l); jit = lambda a: (R.random() - .5) * 2 * a
hand = lambda p, a=.012, step=.4: [(x + jit(a), y + jit(a)) for x, y in resample(p, step)]
for c in (K, GY, BR, BL, GR): c.save(); path(c, frame, True); c.clip()
W = L.ways(); town = L.built()

# ---- woods: flat green, small round trees in black
wood = unary_union([Polygon(p).buffer(0) for p in WOODS + [M.WOOD[0]]]).difference(unary_union([Polygon(p).buffer(0) for p in HOLES] + [LineString(q).buffer(14, cap_style=2) for q in GLADES] + [LineString(q).buffer(34) for q in W['high'] + RAIL])).buffer(-6).buffer(6); pw = prep(wood)
for q in wood.geoms:
    if q.area < 3000: continue
    GR.set_fill_rule(cairo.FILL_RULE_EVEN_ODD); GR.new_path()
    for r in [q.exterior] + list(q.interiors): path(GR, P(smooth(list(r.coords)[:-1], True)), True)
    GR.set_source_rgba(0, 0, 0, 1); GR.fill()
    for r in [q.exterior] + list(q.interiors):
        for x, y, a in walk(P(list(r.coords)), .27): K.new_path(); K.arc(x, y, .042, 0, 6.283); K.set_source_rgba(0, 0, 0, .9); K.fill()
bogs = unary_union([Polygon(p).buffer(0) for p in BOGS] + [LineString(q).buffer(20, cap_style=2) for q in MARSH]).buffer(30).buffer(-30).buffer(-4).simplify(6); pb = prep(bogs)
def tree(c, X, Y, r): c.new_path(); c.arc(X, Y, r, 0, 6.283); c.set_line_width(.075); c.set_source_rgba(0, 0, 0, 1); c.stroke()
a, b, a2, b2 = nw[0] - 1, nw[1] - 1, se[0] + 1, se[1] + 1; inv = np.linalg.inv(s.M[:, :2])
for y in np.arange(b, b2, 1.15):
    for x in np.arange(a, a2, 1.3):
        X, Y = x + jit(.5), y + jit(.42); u, v = inv @ (np.array((X, Y)) - s.M[:, 2]); p = Point(u, v)
        if pw.contains(p): tree(K, X, Y, .19 + jit(.03)) if R.random() < .8 else tree(K, X, Y, .10)
        elif pb.contains(p) and R.random() < .35: tree(K, X, Y, .15)
for x, z in TREES[0]: X, Y = s.at(x, z); tree(K, X, Y, .17)

# ---- relief
h, o = L.relief_smooth(sys.argv[1], 32.); gz, gx = np.gradient(h, o[2])
for n in range(16, 42):
    for q in L.contours(h, o, n * 5.):
        ln = float(np.hypot(*np.diff(q, axis=0).T).sum())
        if ln < (420 if n % 2 == 0 else 900): continue
        p = LineString(q).simplify(7.).coords[:]; p = P(smooth(p) if p[0] != p[-1] else smooth(p[:-1], True) + [smooth(p[:-1], True)[0]])
        if n % 2 == 0: line(BR, hand(p, .008, .3), .105 if n % 10 else .16, cap=ROUND)
        else: line(BR, hand(p, .008, .3), .075, (1.1, .28))

# ---- water, bog, meadow
for l in BROOKS + DITCHES: line(BL, hand(smooth(P(l)), .02), .15, cap=ROUND)
for l in RIVER: line(BL, hand(smooth(P(l)), .03, .3), .27, cap=ROUND)
for q in getattr(bogs, 'geoms', [bogs]):
    if q.area < 4000: continue
    (X, Y), (X2, Y2) = s.at(*q.bounds[:2]), s.at(*q.bounds[2:])
    for i, y in enumerate(np.arange(math.floor(min(Y, Y2) / .29) * .29, max(Y, Y2) + .2, .29)):
        x = min(X, X2) - 1.; l = LineString([tuple(inv @ (np.array((x + t, y)) - s.M[:, 2])) for t in (0, abs(X2 - X) + 2)])
        for m in L.parts(q.intersection(l)):
            if m.length < 40: continue
            (u, v), (u2, v2) = s.at(*m.coords[0]), s.at(*m.coords[-1]); u, u2 = min(u, u2) + jit(.3), max(u, u2) + jit(.3); line(GY, [(u, y), (u2, y)], .055)
            c = u + R.random() * 1.2
            while c < u2 - .3 and i % 2 == 0: w = .4 + R.random() * .5; line(BL, [(c, y + .1), (min(c + w, u2), y + .1)], .10, cap=ROUND); c += w + 1. + R.exponential(1.1)
for l in MEADOW:
    if S.length(P(l)) > 2.:
        for x, y, a in walk(P(l), .30): GY.set_source_rgba(0, 0, 0, 1); GY.new_path(); GY.arc(x, y, .045, 0, 6.283); GY.fill()
for x, z in GRASS[0]:
    X, Y = s.at(x, z)
    for d in (-.11, .11): line(GY, [(X + d, Y - .2), (X + d, Y + .2)], .06)

# ---- ways: the made-up road with its ditches, gravel roads as two lines, country roads one, field ways broken
rough = unary_union([LineString(q) for q in F.GRAVEL_ROUGH]).buffer(90); GRAVEL = F.GRAVEL_1944 + [list(m.coords) for l in W['solid'] for m in L.parts(LineString([p[:2] for p in l]).intersection(rough)) if m.length > 220]
def out_of_town(l): return [list(q.coords) for q in L.parts(LineString([p[:2] for p in l]).difference(town)) if q.length > 12]
for l in W['solid']:
    t = LineString([p[:2] for p in l])
    for q in out_of_town([tuple(c) for c in t.segmentize(40).coords]):
        q = LineString(q)
        for part in L.parts(q.difference(unary_union([LineString(t) for t in GRAVEL]).buffer(38))): line(K, hand(smooth(P(part.coords)), .006), .15)
for l in W['dash']:
    for q in out_of_town(l): line(K, hand(smooth(P(q)), .006), .11, (.75, .3))
for l in GRAVEL + W['high']:
    big = l in W['high']; p = [resample(smooth(P(q)), .4) for q in out_of_town(l)]
    for q in p:
        if big: wipe(K, q, 1.0)
        line(K, q, .86 if big else .43)
    for q in p: wipe(K, q, .68 if big else .24)
    if big:
        for q in p: line(K, q, .52); wipe(K, q, .16)
for l in RAIL:
    p = resample(smooth(P(l)), .4); wipe(K, p, .75); line(K, p, .46); q = np.array(p)
    for i, (x, y, a) in enumerate(walk(p, 2.9)): wipe(K, [(x, y), (x + math.cos(a) * 1.7, y + math.sin(a) * 1.7)], .17)
    for i, (x, y, a) in enumerate(walk(p, .24)):
        if (i // 34) % 4 == 3: continue
        for d in (-1, 1): line(K, [(x - math.sin(a) * .34 * d, y + math.cos(a) * .34 * d), (x - math.sin(a) * .54 * d, y + math.cos(a) * .54 * d)], .06)

# ---- villages: solid blocks, gardens an outline; farms a small square with a black half
F.STREET['outer'] = 84; F.STREET['inner'] = 10
def black(polys):
    for q in polys: p = P(q); fill(K, p); line(K, p + p[:1], .05)
def outline(polys):
    for q in polys: p = P(q); line(K, p + p[:1], .07)
outline(F.MAL_GARDENS + NORTH_ROW); black(L.street())
for q in NORTH_ROW: p = P(q); fill(K, [p[0], p[1], ((p[1][0] + p[2][0]) / 2, (p[1][1] + p[2][1]) / 2), ((p[0][0] + p[3][0]) / 2, (p[0][1] + p[3][1]) / 2)])
black([L.house(*q) for q in MAL_HOUSES])
for v in VILLAGES.values(): outline(v['h']); black(v['s']); black([L.house(x, z, w * 1.1, d * 1.1, t) for x, z, w, d, t in v['r']])
def farm(x, z, a):
    X, Y = s.at(x, z); r = .27; c, d = math.cos(a), math.sin(a); f = lambda u, v: (X + (u * c - v * d) * r, Y + (u * d + v * c) * r); p = [f(-1, -1), f(1, -1), f(1, 1), f(-1, 1)]; wipe(K, p); wipe(GR, p); line(K, p + p[:1], .085); fill(K, [f(-1, 0), f(1, 0), f(1, 1), f(-1, 1)] if R.random() < .5 else [f(0, -1), f(1, -1), f(1, 1), f(0, 1)])
seen = []
for x, z in F.FARMS_1944 + M.FARMS + [tuple(np.mean(a, 0)) for v in VILLAGES.values() for a, b in v['y']]:
    if town.contains(Point(x, z)) or any(math.hypot(x - a, z - b) < 85 for a, b in seen): continue
    seen.append((x, z)); farm(x, z, R.uniform(-.5, .5))
for l in W['high'] + W['solid'] + W['dash']:
    for q in L.parts(LineString([p[:2] for p in l]).intersection(town)): wipe(K, P(q.coords), .2)

# ---- grid, heights, names
e0, n0 = grids.grid(g, 0, 0); E = [e for e in range(int(e0 // 1000) - 8, int(e0 // 1000) + 9) if e % 2 == 0]; N = [n for n in range(int(n0 // 1000) - 8, int(n0 // 1000) + 9) if n % 2 == 0]; G = lambda e, n: s.grid(e * 1000., n * 1000.)
for e in E: line(K, [G(e, N[0]), G(e, N[-1])], .10)
for n in N: line(K, [G(E[0], n), G(E[-1], n)], .10)
def letters(text, x, y, cap, width=None, face='jost', bold=.09, halo=True, **k):
    if halo:                                            # the lettering plate had the lines scraped away round the words
        K.save(); K.push_group(); write(K, face, text, x, y, cap, width=width, bold=bold, **k); m = K.pop_group(); K.restore(); K.save(); K.set_operator(cairo.OPERATOR_DEST_OUT)
        for a in range(8): K.save(); K.translate(math.cos(a * .785) * .13, math.sin(a * .785) * .13); K.set_source(m); K.paint_with_alpha(.8); K.restore()
        K.restore()
    write(K, face, text, x, y, cap, width=width, bold=bold, **k)
for k, x, z, t in HEIGHTS_DE:
    X, Y = s.at(x, z)
    if not (nw[0] < X < se[0] - 4 and nw[1] < Y < se[1]): continue
    if k == 't': p = [(X - .42, Y + .3), (X + .42, Y + .3), (X, Y - .46)]; wipe(K, p); line(K, p + p[:1], .1)
    K.new_path(); K.arc(X, Y, .09, 0, 6.283); K.set_source_rgba(0, 0, 0, 1); K.fill(); letters(t, X + (.6 if X < se[0] - 5 else -.6), Y + .4, 1.05, face='italic', bold=.03, space=.03, anchor=0 if X < se[0] - 5 else 1)
for x, z in F.KIRCHE_DE: X, Y = s.at(x, z); line(K, [(X - .5, Y), (X + .5, Y)], .26); line(K, [(X, Y - .5), (X, Y + .5)], .26)
for t, x, z, x2, k in NAMES_DE:
    if not k: continue
    X, Y = s.at(x, z); X2, _ = s.at(x2, z)
    if X > se[0] - 2 or Y > se[1] + 1: continue
    letters(t, X, Y, (0, 1.2, 1.42, 1.72)[k], width=X2 - X if len(t) > 3 else None, bold=.10 if k == 3 else .06)
for t, l in (('Liksnjanka', [(-4300, 2060), (-3950, 2170), (-3650, 2420)]), ('Kleini', [(-520, -2050), (-330, -1650)])): write(K, 'italic', t, 0, 0, 1.2, along=smooth(P(l)))
for c in (K, GY, BR, BL, GR): c.restore()

# ---- frame
inside = lambda v, a, b: [q for q, w in v if a < w < b]; E_ = inside([(e, G(e, N[3])[0]) for e in E], nw[0] + .5, se[0] - .5); N_ = inside([(n, G(E[2], n)[1]) for n in N], nw[1] + 2.2, sw[1] - .5)
def ring(d): return [(nw[0] - d, nw[1] - d), (ne[0] + d, ne[1] - d), (se[0] + d, se[1] + d), (sw[0] - d, sw[1] + d)]
SQ = cairo.LINE_CAP_SQUARE; A, B = 4.1, 4.75; line(K, ring(0) + ring(0)[:1], .10, cap=SQ)
for d in (A, B): line(K, ring(d) + ring(d)[:1], .07, cap=SQ)
line(K, ring(5.65) + ring(5.65)[:1], .75, cap=SQ)
for p in frame: sx, sy = (-1 if p[0] < 60 else 1), (-1 if p[1] < 60 else 1); line(K, [p, (p[0] + sx * A, p[1])], .07); line(K, [p, (p[0], p[1] + sy * A)], .07)
def bars(a, b, m, n_, k0=0):
    a, b = np.array(a), np.array(b)
    for i in range(m):
        p, q = a + (b - a) * i / m, a + (b - a) * (i + 1) / m; o_ = np.array(n_) * (B - A) / 2; line(K, [p, p + 2 * o_], .07)
        if i % 2 == k0: line(K, [p + o_ * 1.35, q + o_ * 1.35], .34)
bars((nw[0], nw[1] - A), (ne[0], ne[1] - A), 9, (0, -1)); bars((sw[0], sw[1] + A), (se[0], se[1] + A), 9, (0, 1)); bars((nw[0] - A, nw[1]), (sw[0] - A, sw[1]), 5, (-1, 0)); bars((ne[0] + A, ne[1]), (se[0] + A, se[1]), 5, (1, 0))
for e in E:
    for top in (True, False):
        y = nw[1] if top else sw[1]; a, b = G(e, N[0]), G(e, N[-1]); x = a[0] + (b[0] - a[0]) * (y - a[1]) / (b[1] - a[1])
        if not nw[0] + .5 < x < se[0] - .5: continue
        d = -A if top else A; line(K, [(x, y), (x, y + d)], .10); w = 0.; Y = y - 1.0 if top else y + 2.75
        if e in (E_[0], E_[-1]): w = write(K, 'grot', '%d' % (e // 100), x + .2, Y - .55, 1.05, bold=.03)
        write(K, 'grot', '%02d' % (e % 100), x + .3 + w, Y, 1.75, bold=.05)
for n in N:
    for left in (True, False):
        x = nw[0] if left else ne[0]; a, b = G(E[0], n), G(E[-1], n); y = a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
        if not nw[1] + 2.2 < y < sw[1] - .5: continue
        d = -A if left else A; line(K, [(x, y), (x + d, y)], .10); X = x - 3.9 if left else x + 1.4; w = 0.
        if n in (N_[0], N_[-1]): w = write(K, 'grot', '%d' % (n // 100), X - (.2 if left else 1.2), y - .95, .95, bold=.03); X = X - (.2 if left else 1.2) + w + .05
        write(K, 'grot', '%02d' % (n % 100), X, y - .4, 1.7, bold=.05)
def dms(v): d = int(v + 1e-9); return d, int(round((v - d) * 60))
for (x, y), la, lo in ((nw, la1, lo0), (ne, la1, lo1), (se, la0, lo1), (sw, la0, lo0)):
    up, lf = y < 60, x < 60; X = x - A + .25 if lf else x + .3; a, b = dms(la); c, d = dms(lo)
    write(K, 'plain_i', f"{a}°{b:02d}'", X, y - .35 if up else y + 1.4, 1.05, squeeze=.84); write(K, 'plain_i', f"{c}°{d}'" + (' ö. L. v. Greenwich' if up and lf else ''), X if lf else x - 1.6, y - 2.55 if up else y + 3.6, 1.05, squeeze=.84)

# ---- margins
mid = (nw[0] + ne[0]) / 2; T = nw[1] - 6.1; Q = lambda *a, **k: write(K, *a, **k)
Q('grot_b', 'Deutsche Heereskarte', mid, T - 6.6, 3.5, anchor=.5, squeeze=.82); Q('jost', 'Nicht für die Öffentlichkeit bestimmt!', mid, T - 3.6, 1.35, anchor=.5, bold=.07, space=.04)
w = Q('grot', 'Großblatt 1:100000', nw[0] - 1, T - 2.0, 1.95, squeeze=.9, bold=.05); Q('grot', '(1 cm Karte)', nw[0] - 1 + w + 1, T - 2.0, 1.25, squeeze=.95, bold=.03)
w = Q('grot', 'Nr. 317 Dünaburg', ne[0] + 1, T - 2.0, 1.95, anchor=1, squeeze=.88, bold=.05); Q('jost', 'Truppenausgabe Nr. 1, IV. 44', ne[0] + 1, T - 5.6, 1.15, anchor=1, bold=.05); Q('jost', 'Ausschnitt Malinava', nw[0] - 1, T - 5.6, 1.3, bold=.06)
C_ = sw[1] + 6.1; Q('grot', '1:100000', mid - 9, C_ + 3.8, 1.75, anchor=.5, bold=.08, space=.05); Q('jost', '(1 cm der Karte = 1 km der Natur)', mid - 3.2, C_ + 3.8, 1.05, bold=.05)
x, y = mid - 25.5, C_ + 7.0; line(K, [(x, y), (x + 60, y)], .08); line(K, [(x, y + .4), (x + 60, y + .4)], .16)
for i in range(7): line(K, [(x + i * 10, y - .55), (x + i * 10, y + .4)], .09)
for i in range(10): line(K, [(x + i, y - .25), (x + i, y + .4)], .06)
for t, u in (('m 1000', 0), ('500', 5), ('0', 10), ('1', 20), ('2', 30), ('3', 40), ('4', 50), ('5 km', 60)): Q('jost', t, x + u, y - .95, 1.0, anchor=1 if len(t) > 5 else .5, bold=.05)
Q('jost', 'Herausgegeben vom OKH/GenStdH', mid, C_ + 11.4, 1.6, anchor=.5, bold=.12, space=.08); Q('jost', 'Chef des Kriegskarten- und Vermessungswesens', mid, C_ + 13.9, 1.45, anchor=.5, bold=.02, space=.05); Q('jost', '1944', mid, C_ + 16.3, 1.45, anchor=.5, bold=.02)
x, y = nw[0] - 1, C_ + 3.6; Q('jost', 'Grundmaterial:', x, y, 1.15, bold=.08)
for i, t in enumerate(('Blätter der Eul 100', 'Berichtigungsmaterial:', 'Luftbilder vom X. 43')): Q('jost', t, x, y + 1.9 + i * 1.9, 1.0, bold=.08 if i == 1 else .03)
x, y = ne[0] + 11.5, C_ + 11.6; line(K, [(x, y), (x + 31, y), (x + 31, y + 3), (x, y + 3), (x, y)], .28); Q('jost', 'Gitter: Deutsches Heeresgitter (Potsdam)', x + 15.5, y + 2, 1.12, anchor=.5, bold=.10)
# the needle's own error, so that a compass can be laid on the sheet
x, y = ne[0] + 11.5, C_ - 5.5; Q('jost', 'Ostwärtige Nadelabweichung', x, y, 1.1, bold=.07); Q('jost', 'für Mitte 1944 in Strich  . . . . . .  52', x, y + 2., 1., bold=.03); Q('jost', 'Jährliche Zunahme ostwärts  . . . .  2,0', x, y + 4., 1., bold=.03)

for d in (1.2, 3.2): line(K, [(x + 24.0, y + d), (x + 24.6, y + d)], .1)                      # the sign of the Strich
x, y = ne[0] + 17, C_ + 9.; line(K, [(x, y), (x, y - 5.6)], .1); line(K, [(x, y), (x + 2.2, y - 5.2)], .1); fill(K, [(x, y - 6.2), (x - .3, y - 5.3), (x + .3, y - 5.3)]); fill(K, [(x + 2.45, y - 5.8), (x + 1.85, y - 5.1), (x + 2.4, y - 4.9)])
tree(K, x, y + .25, .25); Q('jost', 'Gitter-N.', x - .6, y - 5.4, .9, anchor=1, bold=.03); Q('jost', 'Magn.-N.', x + 2.9, y - 5.2, .9, bold=.03)
# the key at the side: every sign drawn as in the map
x, y = ne[0] + 11.0, nw[1] - 5.; X = x + 11.6; Q('jost', 'Zeichenerklärung:', x + 14, y, 1.5, anchor=.5, bold=.10, space=.18); y += 3.2
def key(t, f, dy=2.35):
    global y
    f(y - .4); Q('jost', t, X, y, 1.02, bold=.05, space=.04); y += dy
def chaussee(v): p = [(x, v), (x + 10, v)]; line(K, p, .86); wipe(K, p, .68); line(K, p, .52); wipe(K, p, .16)
def gravel(v): p = [(x, v), (x + 10, v)]; line(K, p, .43); wipe(K, p, .24)
def rails(v):
    p = [(x, v), (x + 10, v)]; line(K, p, .46)
    for i in range(4): wipe(K, [(x + .8 + i * 2.6, v), (x + 2.3 + i * 2.6, v)], .17)
    wipe(K, [(x + 1.4, v - .5), (x + 3.2, v - .5), (x + 3.2, v + .5), (x + 1.4, v + .5)]); line(K, [(x + 1.4, v - .5), (x + 3.2, v - .5), (x + 3.2, v + .5), (x + 1.4, v + .5), (x + 1.4, v - .5)], .1)
key('Vervollkommnete Chausseen', chaussee); key('Kies- und verbesserte Landwege', gravel); key('Hauptlandwege', lambda v: line(K, [(x, v), (x + 10, v)], .15)); key('Feld- und Waldwege', lambda v: line(K, [(x, v), (x + 10, v)], .11, (.75, .3)))
key('Winterwege', lambda v: [line(K, [(x, v + d), (x + 10, v + d)], .08, (.08, .25)) for d in (-.15, .15)]); y += .7; key('Eingleisige Eisenbahnen', rails); y += .7
def sign(f): return lambda v: f(x + 8.8, v)
def cross(u, v): line(K, [(u - .5, v), (u + .5, v)], .28); line(K, [(u, v - .5), (u, v + .5)], .28)
def tri(u, v): p = [(u - .5, v + .4), (u + .5, v + .4), (u, v - .5)]; line(K, p + p[:1], .1); K.new_path(); K.arc(u, v + .08, .09, 0, 6.283); K.fill()
def yard(u, v): line(K, [(u - .3, v - .3), (u + .3, v - .3), (u + .3, v + .3), (u - .3, v + .3), (u - .3, v - .3)], .09); fill(K, [(u - .3, v), (u + .3, v), (u + .3, v + .3), (u - .3, v + .3)])
def well(u, v): tree(K, u, v, .3); K.new_path(); K.arc(u, v, .08, 0, 6.283); K.fill()
def grave(u, v): line(K, [(u - .55, v - .35), (u + .55, v - .35), (u + .55, v + .35), (u - .55, v + .35), (u - .55, v - .35)], .09); line(K, [(u, v - .22), (u, v + .22)], .08); line(K, [(u - .14, v - .06), (u + .14, v - .06)], .08)
def mill(u, v): line(K, [(u, v + .6), (u, v - .1)], .2); line(K, [(u - .4, v - .5), (u + .4, v + .2)], .08); line(K, [(u + .4, v - .5), (u - .4, v + .2)], .08)
for t, f in (('Kirche', cross), ('Friedhof', grave), ('Einzelgehöft', yard), ('Windmühle', mill), ('Brunnen', well), ('Trig. Punkt', tri)): key(t, sign(f), 2.15)
y += .8
def patch(kind):
    def f(v):
        p = [(x + 2.6, v - 1.1), (x + 10, v - 1.1), (x + 10, v + 1.1), (x + 2.6, v + 1.1)]; line(K, p + p[:1], .08)
        if kind != 'bog' and kind != 'grass': fill(GR, p)
        for i in range(5):
            for j in range(2):
                u, w = x + 3.5 + i * 1.4 + (j % 2) * .5, v - .5 + j * 1.0
                if kind == 'fir' or kind == 'mix' and (i + j) % 2: fill(K, [(u - .22, w + .28), (u + .22, w + .28), (u, w - .38)])
                elif kind in ('leaf', 'mix'): tree(K, u, w, .2)
                elif kind == 'grass': line(GY, [(u - .1, w - .2), (u - .1, w + .2)], .07); line(GY, [(u + .1, w - .2), (u + .1, w + .2)], .07)
        if kind == 'bog':
            for i in range(7): line(GY, [(x + 2.8, v - .9 + i * .3), (x + 9.8, v - .9 + i * .3)], .055)
            for i in range(6): line(BL, [(x + 3.2 + i * 1.1, v - .5 + (i % 3) * .6), (x + 3.8 + i * 1.1, v - .5 + (i % 3) * .6)], .11)
    return f
for t, k in (('Nadelwald', 'fir'), ('Mischwald', 'mix'), ('Laubwald', 'leaf'), ('Wiese', 'grass'), ('Sumpf, schwer betretbar', 'bog')): key(t, patch(k), 3.15)
y += .8; Q('jost', 'Höhenlinien:', x + 14, y, 1.25, anchor=.5, bold=.09, space=.12); y += 2.4
for t, w, d in (('100 m', .16, ()), ('50 m', .16, ()), ('10 m', .105, ()), ('5 m', .075, (1.1, .28))): line(BR, [(x, y - .4), (x + 10, y - .4)], w, d); Q('jost', t, X, y, 1.0, bold=.04); y += 1.85
y += .9; Q('jost', 'Abkürzungen:', x + 14, y, 1.25, anchor=.5, bold=.09, space=.12); y += 2.2
ab = (('Bhf.', 'Bahnhof'), ('Br.', 'Brücke'), ('Fö.', 'Försterei'), ('G. V.', 'Gemeindeverwaltung'), ('Gut', 'Gutshof'), ('Hp.', 'Haltepunkt'), ('Kap.', 'Kapelle'), ('Lgr.', 'Lehmgrube'), ('M.', 'Mühle'), ('Sch.', 'Schule'), ('S.', 'See'), ('W. W.', 'Waldwärter'))
for i, (a, b) in enumerate(ab): Q('jost', a, x + 7, y, .95, anchor=1, bold=.05); Q('jost', '=  ' + b, x + 8, y, .95, bold=.02); y += 1.62

# ---- printing
PAPER = (221., 219., 209.); im = S.paper(s.H, s.W, PPM, PAPER, 30, (1, 1.03, 1.12))
im = S.printed(s, im, PAPER, dict(green=((181, 192, 108), .92, .12, (.06, -.05), .02, .4), blue=((66, 146, 142), .9, .2, (-.05, .05), .015, .4), brown=((128, 72, 58), .88, .15, (.05, .05), .012, .4), grey=((52, 52, 52), .62, .1, (0., 0.), .010, .4), black=((40, 40, 41), .97, .10, (0., 0.), .012, .42)), 60)
out = sys.argv[2]
if os.environ.get('RAW'):
    np.save(os.environ['RAW'] + '.npy', (im * 255).astype('u1')); json.dump(dict(M=s.M.tolist(), ppm=PPM, w=PW, h=PH), open(f'{out}/chart_heer_flat.json', 'w')); sys.exit()
s.surf.clear(); s.cx.clear(); im, height, mask = S.aged(im, PPM, 21, [PW / 3, PW * 2 / 3], [PH / 2], wear=.95, back=(205, 202, 192), dirt=(116, 100, 78), radius=.6, dirty=.75)
print(S.save(f'{out}/chart_heer', im, height, PPM, mask)); S.describe(s, out, 'chart_heer', 0., None, 2000, side='heer')
