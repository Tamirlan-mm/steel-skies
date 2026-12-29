"""The houses of Malinava: models.py <out folder> [name ...]. Writes village.glb and kit.json (see kit.py for the carpentry).
A name on the command line builds only that one, into <out>/one/."""
import json, os, sys, time
import numpy as np
for p in ('/home/user/steel-skies/tools/godot', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'godot')): sys.path.insert(0, p)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glb import write_glb
from kit import *
from atlas import onto

SKINS = {   # size: metres a tile covers
    'logs': dict(tex='log', size=2.0, normal=1.2), 'logwall': dict(tex='logwall', size=2.0, normal=1.0), 'boards': dict(tex='wood', size=2.0, normal=1.1),
    'paint': dict(tex='paint', size=1.0, normal=.8, rough=.9), 'thatch': dict(tex='thatch', size=2.5, normal=1.3), 'fringe': dict(tex='fringe', size=1.0, normal=.6, two_sided=True, alpha=True),
    'shingle': dict(tex='shingle', size=3.2, normal=1.2), 'stone': dict(tex='stone', size=2.3, normal=1.2), 'brick': dict(tex='brick', size=1.7, normal=1.1), 'glass': dict(tex='glass', size=1.0, normal=.5, rough=1.0),
    'tin': dict(tex='tin', size=2.0, normal=1.0), 'lime': dict(tex='lime', size=1.0, normal=.8), 'signs': dict(tex='signs', size=1.0, normal=.6), 'far': dict(tex='far', size=1.0, normal=1.0)}
WHITE, BLUE, GREEN, OCHRE, RED, GREY = A(.86, .85, .80), A(.27, .40, .46), A(.23, .33, .24), A(.62, .42, .20), A(.40, .16, .11), A(.62, .60, .56)
MODELS = {}


def model(name, role, seed, **k):
    def f(g): MODELS[name] = dict(make=g, role=role, seed=seed, **k); return g
    return f


def roof_over(hx, hz, top, pitch, ox, oz, t, hip=(None, None), r=.13, **k):
    """a roof that sits on walls hx, hz (to the middle of the logs) with top at <top>; hip as a share of the height"""
    tan = np.tan(np.radians(pitch)); X = hx + r + ox; ye = top + .04 + t * np.hypot(1, tan) - tan * ox; yr = ye + tan * X
    return Roof(X, hz + r + oz, ye, yr, t, tuple(None if h is None else ye + h * (yr - ye) for h in hip), **k)


def barge(m, R, ends=(0, 1), w=.17, part='boards', c=(1, 1, 1), carved=None, out=.02):
    """boards along the slanting edges of a gable"""
    if m.l == 2: return
    for e in ends:
        z = (R.L + out) * (1 if e == 0 else -1); n = A(0, 0, 1 if e == 0 else -1); xs = np.linspace(0, R.X, 200); x1 = 0 if R.hip[e] is None else np.interp(-R.hip[e], -R.side(xs), xs)
        for sd in (1, -1):
            a, b = A(R.cx + sd * R.X * 1.01, R.side(R.X) - .02, R.cz + z), A(R.cx + sd * x1, R.side(x1) + .03, R.cz + z); d = unit(b - a); s = A(-d[1], d[0], 0); s = s if s[1] > 0 else -s; m.beam(part, a - s * w * .32, b - s * w * .32, s, w, .025, c, faces='fblre' if m.l == 0 else 'fb')
            if carved is not None: lace(m, a - s * w * .6 - n * .004, b - s * w * .6 - n * .004, -s, n, .06, .06, 'paint', carved, .02, 'saw', .13, under=False)


def gable_boards(m, hx, hz, top, R, ends='zp zm', upright=True, part='boards', c=(1, 1, 1), out=.10, holes=(), **k):
    for key in ends.split():
        w = Wall(key, hx, hz); sg = 1 if key == 'zp' else -1; W = hx + .10
        planks(m, w, -W, W, top - .06, lambda u, sg=sg: np.maximum(R.under(np.asarray(u) * sg, sg * (hz + .12)) + R.t * .35, top - .05), out, upright, part=part, c=c, holes=holes if key == 'zp' else (), key=key, **k)


def cuts(ws):
    """holes for the logs from a list of (wall, u, y, W, H)"""
    h = {}
    for k, u, y, W, H in ws: h.setdefault(k, []).append((u - W / 2, u + W / 2, y, y + H))
    return h


def done(m, R, hx, hz, top, door, kind='log'):
    m.box = [(0, top / 2, 0, hx + .12, top / 2, hz + .12, kind)]; m.info = dict(eaves=R.ye, ridge=R.yr, door=door, top=top)


# ---- dwellings: the gable to the street (+z), the door on the yard side (+x)

def carved_house(m, hx, hz, n, front, side, far, u, shut, frame, leaf, pitch=43, straw=False, crown='carved', cross=(.15, -2.35), open_=1.15, c=(1, 1, 1), stack=(.32, .4)):
    """the Slutiški house: carved window surrounds, stones in lime. front, side, far: windows (u, y, W, H) to the street, the yard, the back; u: place of the door"""
    y0, h, r = .46, .235, .125; ws = [('zp', *w) for w in front] + [('xp', *w) for w in side] + [('xm', *w) for w in far]; dr = ('xp', u, y0 + .06, .88, 1.86); hip = (.55, .55) if straw else (None, None); plain = shut is None
    top = log_walls(m, hx, hz, y0, n, h, cuts(ws + [dr]), cross=cross); footing(m, hx, hz, y0, lumps=.6); R = roof_over(hx, hz, top, pitch, .56 if straw else .46, .48 if straw else .42, .30 if straw else .08, hip, soft=.12 if straw else .01, roll=.05 if straw else 0)
    for k, x, v, a, b in ws: f = k != 'xm'; window(m, Wall(k, hx, hz), x, v, a, b, r + .01, frame, shut=shut if f else None, crown=crown if f else 'board', apron=f and crown == 'carved', room=0 if k == 'zp' else None)
    w = Wall('xp', hx, hz); door(m, w, *dr[1:], r + .01, leaf, frame, open_=open_, hinge=1, part='paint', fpart='paint'); steps(m, w, u, y0, r, 1.3, 2, stone=True)
    v = top + .72; gable_boards(m, hx, hz, top, R, 'zp', False, holes=[(-.2, .2, v, v + .52)], wide=(.16, .21), c=c); gable_boards(m, hx, hz, top, R, 'zm', True); window(m, Wall('zp', hx, hz), 0, v, .40, .52, .125, frame, crown='board', panes=(2, 2), casing=.09, room=3)
    for k in ('zp', 'zm'): w = Wall(k, hx, hz); f = k == 'zp'; lace(m, w.at(-hx - .16, top + .05, .125), w.at(hx + .16, top + .05, .125), -UP, w.n, .07 if f else 0, .10, 'paint' if f else 'boards', frame if f else (.8, .75, .7), .025, 'saw')
    if straw: thatched(m, R, (hx + .1, hz + .1), .45)
    else: cover(m, R, 'shingle', (hx + .1, hz + .1), bump=(.018, .004), rag=.03, moss=.18, soot=stack, cell=.8); butts(m, R); cap_boards(m, R); rafters(m, R, (hx, hz)); barge(m, R, carved=frame, part='paint', c=frame)
    chimney(m, *stack, R.yr - .7, R.yr + .78); done(m, R, hx, hz, top, (hx, -u))


@model('house_0', 'house', 4, ridge_sag=.05, lean=(.006, -.003), settle=.04)
def house_0(m):
    """two windows to the street, blue shutters, shingles"""
    W, H, y = .74, 1.06, 1.24; carved_house(m, 2.65, 5.15, 11, [(-1.12, y, W, H), (1.12, y, W, H)], [(-3.75, y, W, H), (-1.75, y, W, H), (3.75, y, W * .9, H * .95)], [(2.75, y, W, H), (-3.4, y, W * .8, H * .8)], .95, BLUE, WHITE, BLUE * 1.05)


@model('house_3', 'house', 15, ridge_sag=.08, lean=(-.007, .004), settle=.05)
def house_3(m):
    """three narrow windows to the street, dull green shutters, a boarded gable once painted ochre"""
    W, H, y = .64, 1.04, 1.24; carved_house(m, 2.95, 5.5, 11, [(x, y, W, H) for x in (-1.75, 0, 1.75)], [(-4.2, y, W, H), (-2.3, y, W, H)], [(3.0, y, W, H), (-3.4, y, W * .8, H * .8)], .30, A(.30, .38, .27), A(.80, .78, .70), A(.22, .155, .11), 41, cross=(.95, -1.6), open_=0., c=(.95, .82, .60), stack=(-.35, .9))


@model('house_4', 'house', 17, ridge_sag=.15, lean=(.010, .005), settle=.08, bulge=.03)
def house_4(m):
    """the same people a generation earlier: thatch with half hips, red-brown shutters and bare frames"""
    W, H, y = .70, .98, 1.22; carved_house(m, 2.6, 5.6, 10, [(-1.08, y, W, H), (1.08, y, W, H)], [(-4.1, y, W, H), (-2.1, y, W, H), (4.0, y, W * .85, H * .9)], [(3.2, y, W, H)], .75, A(.25, .125, .09), A(.60, .55, .47), A(.25, .125, .09), 45, straw=True, crown='gable', cross=(.05, -2.0), open_=.5, stack=(.25, .8))


@model('shed_0', 'shed', 21, ridge_sag=.14, lean=(-.012, .004), settle=.09, bulge=.03, turn=True)
def shed_0(m):
    """a cattle shed under thatch: two low doors, slits for windows, a high stone footing"""
    hx, hz, y0, n, h = 3.1, 6.3, .52, 9, .24; r = .13; ws = [('xp', -4.6, 1.6, .52, .34), ('xp', 1.2, 1.6, .52, .34), ('xp', 5., 1.6, .52, .34), ('xm', -3.2, 1.6, .5, .32), ('xm', 2.6, 1.6, .5, .32)]; ds = [('xp', -2.4, .10, 1.5, 1.95), ('xp', 3.1, .10, 1.05, 1.8)]
    top = log_walls(m, hx, hz, y0, n, h, cuts(ws + ds), cross=(1.0, ), tone=.92, end=.18); footing(m, hx, hz, y0, out=.14, holes={'xp': [(u - W / 2, u + W / 2) for k, u, y, W, H in ds]}, lumps=1.4); R = roof_over(hx, hz, top, 45, .62, .40, .30, soft=.12, roll=.05); w = Wall('xp', hx, hz)
    for k, u, v, a, b in ws: window(m, Wall(k, hx, hz), u, v, a, b, r + .01, GREY, GREY, panes=(2, 1), casing=.08, room=3, part='boards')
    door(m, w, *ds[0][1:], r + .01, (.86, .80, .72), (.8, .74, .66), open_=1.9, double=True); door(m, w, *ds[1][1:], r + .01, (.80, .75, .68), (.8, .74, .66), open_=0., hinge=-1)
    gable_boards(m, hx, hz, top, R, c=(.86, .84, .80), lose=.03, jit=.014, bot=.05, gap=.012); cover(m, R, 'thatch', (hx + .1, hz + .1), bump=(.045, .016), rag=.07, moss=.75); ridge_sticks(m, R); rafters(m, R, (hx, hz)); barge(m, R, w=.14, c=(.8, .77, .73), out=.0)
    done(m, R, hx, hz, top, (hx, 2.4))


@model('barn_0', 'barn', 33, ridge_sag=.05, lean=(.008, .006), settle=.05)
def barn_0(m):
    """a granary (klēts): the gable stands out over the door on two posts, corners on boulders"""
    hx, hz, y0, n, h = 2.15, 2.5, .46, 10, .225; r = .12; dr = ('zp', 0, y0 + .10, .95, 1.75); m.dim = dict(zp=.45); top = log_walls(m, hx, hz, y0, n, h, cuts([dr]), end=.18, tone=.96); fr = 1.35; w = Wall('zp', hx, hz); wood = A(.9, .84, .76); fine = m.l == 0
    footing(m, hx, hz, y0, lumps=1.5, tone=(.92, .9, .86)); door(m, w, *dr[1:], r + .01, (.9, .85, .77), (.85, .79, .7), brace=False); R = roof_over(hx, hz + fr / 2, top, 45, .55, .38, .28, soft=.12, roll=.05, cz=fr / 2)
    fl = y0 + .06; nb = 8 if fine else 1
    for i in range(nb): z = hz + r + (i + .5) * (fr - .1) / nb; m.beam('boards', A(-hx - .1, fl, z), A(hx + .1, fl, z), A(0, 0, 1), (fr - .1) / nb - .008, .05, (.92, .87, .8), faces='fblre' if m.l < 2 else 'f', out=UP)
    for sd in (1, -1):
        x = sd * (hx - .02); z = hz + fr; m.pole(A(x, fl - .02, z), A(x, top - .02, z), .085, .08, 8 if fine else 4, (.95, .9, .82)); m.beam('boards', A(x, top + .02, hz - .2), A(x, top + .02, z + .25), A(1, 0, 0), .17, .16, wood, faces='fblre' if m.l < 2 else 'lr'); m.l < 2 and m.stone(A(x, .16, z), A(.24, .27, .24), (.95, .93, .9))
        if m.l < 2: m.beam('boards', A(x, fl + .82, hz + r), A(x, fl + .82, z), UP, .10, .05, wood)
        if fine:
            m.beam('boards', A(x, top - .55, z), A(x - sd * .5, top - .05, z), A(0, 0, 1), .09, .08, wood)
            for k in range(6): m.beam('boards', A(x, fl, hz + r + .15 + k * .2), A(x, fl + .8, hz + r + .15 + k * .2), A(0, 0, 1), .09, .025, (.92, .87, .8))
    m.beam('boards', A(-hx - .25, top + .10, hz + fr), A(hx + .25, top + .10, hz + fr), UP, .16, .15, wood, seg=2); W = Wall('zp', hx, hz + fr); steps(m, W, 0, y0, -.06, 1.1, 1, stone=True); m.beam('boards', A(-hx - .1, fl - .11, hz + fr - .05), A(hx + .1, fl - .11, hz + fr - .05), UP, .15, .13, wood * .9)
    planks(m, W, -hx - .2, hx + .2, top + .16, lambda u: R.under(np.asarray(u), hz + fr) + .08, .02, True, c=(.95, .92, .88), key='front'); gable_boards(m, hx, hz, top, R, 'zp zm' if m.l < 2 else 'zm')
    cover(m, R, 'thatch', (hx + .1, -hz - .1, hz + .1), bump=(.03, .014), rag=.06, moss=.45); ridge_sticks(m, R); rafters(m, R, (hx, hz + fr / 2)); barge(m, R, w=.15, c=(.85, .82, .78), out=.0)
    done(m, R, hx, hz, top, (0, hz))


def board_roof(m, R, w=.19, c=(1, 1, 1), moss=0., poles=True):
    """boards down the slope, every other one lying over its neighbours, held by two poles"""
    if m.l: return
    q = m.rng('broof'); L = 2 * R.L; n = int(L / (w * .82)); c = np.asarray(c, float)
    for sd in (1, -1):
        d = A(sd * R.cos, -R.k * R.cos, 0); nn = A(sd * R.k * R.cos, R.cos, 0)
        for i in range(n):
            z = -R.L + (i + .5) * L / n; o = .012 + (.024 if i % 2 else 0); a = A(R.cx + sd * .01, R.yr, R.cz + z) + nn * o - d * (.05 if sd > 0 else .0); b = A(R.cx + sd * R.X, R.ye, R.cz + z) + nn * o + d * q.uniform(.02, .10)
            m.beam('boards', a, b, A(0, 0, sd), w * q.uniform(.92, 1.05), .022, c * q.uniform(.72, 1.05) * (1 - moss * q.uniform(0, .8) * A(.35, .18, .6)), faces='flrg' if 0 < i < n - 1 else 'fblrg', seg=2)
        if poles:
            for f in (.12, .72): p = A(R.cx + sd * R.X * f, R.side(R.X * f), R.cz) + nn * .085; m.pole(p + A(0, 0, -R.L - .12), p + A(0, 0, R.L + .10), .045, .035, 6, c * .85, bend=.02, seg=4)


@model('bath_0', 'bath', 44, ridge_sag=.05, lean=(-.014, .008), settle=.08)
def bath_0(m):
    """a black bathhouse: low, no chimney, a board roof; the door in the gable under a deep overhang"""
    hx, hz, y0, n, h = 1.75, 2.45, .22, 8, .235; r = .125; dr = ('zp', -.35, y0 + .10, .78, 1.5); m.dim = dict(zp=.6); top = log_walls(m, hx, hz, y0, n, h, cuts([dr, ('xp', .9, 1.05, .42, .40)]), end=.2, tone=.80, cross=(.9, )); w = Wall('zp', hx, hz)
    footing(m, hx, hz, y0, lumps=1.6); door(m, w, *dr[1:], r + .01, (.75, .70, .62), (.72, .66, .58), open_=.55, hinge=-1); window(m, Wall('xp', hx, hz), .9, 1.05, .42, .40, r + .01, GREY, GREY, panes=(2, 2), casing=.07, room=3, part='boards')
    R = roof_over(hx, hz + .45, top, 36, .42, .30, .07, soft=.01, cz=.45); cover(m, R, 'boards', (hx + .1, -hz - .1, hz + .1), bump=(.012, .004), rag=.0, tone=A(.60, .58, .54) * (.84 if m.l else 1), moss=.35); board_roof(m, R, c=(.80, .79, .74), moss=.5); gable_boards(m, hx, hz, top, R, c=(.72, .69, .64), gap=.010)
    if m.l < 2:
        for sd in (1, -1): m.beam('boards', A(sd * hx, top + .03, hz), A(sd * hx, top + .03, hz + 1.15), A(1, 0, 0), .14, .14, (.8, .75, .68))
    if m.l == 0: m.beam('boards', A(-1.5, .42, hz + .45), A(-.95, .42, hz + .45), A(0, 0, 1), .28, .05, (.9, .86, .8)); [m.pole(A(x, -.1, hz + .45), A(x, .41, hz + .45), .05, .05, 6, (.8, .75, .7)) for x in (-1.4, -1.05)]
    steps(m, w, dr[1], y0, r, .9, 1, stone=True); done(m, R, hx, hz, top, (dr[1], hz))


@model('house_1', 'house', 7, ridge_sag=.16, lean=(-.008, .004), settle=.08, bulge=.03)
def house_1(m):
    """the long house of Latgale under thatch: half hips, plain white frames, two doors to the yard, the store behind the second"""
    hx, hz, y0, n, h = 2.85, 6.2, .40, 10, .24; r = .13; W, H, y = .72, .98, 1.18; ws = [('zp', -1.2, y, W, H), ('zp', 1.2, y, W, H), ('xp', -4.7, y, W, H), ('xp', -2.6, y, W, H), ('xm', 3.2, y, W, H), ('xm', -4.4, 1.4, .42, .36)]; d1, d2 = ('xp', -.55, y0 + .05, .90, 1.80), ('xp', 3.7, y0 + .05, .86, 1.72)
    top = log_walls(m, hx, hz, y0, n, h, cuts(ws + [d1, d2]), cross=(1.35, -1.9), tone=.94); footing(m, hx, hz, y0, lumps=1.2); R = roof_over(hx, hz, top, 45, .60, .50, .30, (.52, .52), soft=.12, roll=.05)
    for k, u, v, a, b in ws: big = b > .5; window(m, Wall(k, hx, hz), u, v, a, b, r + .01, WHITE if big else GREY, crown='board' if big else None, casing=.11 if big else .08, panes=(2, 3) if big else (2, 1), part='paint' if big else 'boards', room=None if big else 3)
    w = Wall('xp', hx, hz); door(m, w, *d1[1:], r + .01, (.80, .74, .66), (.8, .74, .66), open_=.35, hinge=-1); door(m, w, *d2[1:], r + .01, (.74, .69, .62), (.8, .74, .66)); [steps(m, w, d[1], y0, r, 1.1, 1, stone=True) for d in (d1, d2)]
    gable_boards(m, hx, hz, top, R, c=(.88, .85, .80), jit=.01); thatched(m, R, (hx + .1, hz + .1), .55); barge(m, R, w=.14, c=(.82, .79, .75), out=0); chimney(m, -.25, 1.2, R.yr - .7, R.yr + .62, .46, .46)
    if m.l == 0: m.beam('boards', A(hx + .55, .46, 3.6), A(hx + .55, .46, 1.9), A(1, 0, 0), .26, .05, (.9, .86, .8)); [m.beam('boards', A(hx + .55, -.1, z), A(hx + .55, .44, z), A(1, 0, 0), .2, .06, (.8, .76, .7)) for z in (3.4, 2.1)]
    done(m, R, hx, hz, top, (hx, .55))


@model('house_2', 'house', 9, ridge_sag=.18, lean=(.022, -.010), settle=.14, bulge=.04)
def house_2(m):
    """a poor one: low, two small windows, thatch down to the lintels, a clay chimney, sunk at one corner"""
    hx, hz, y0, n, h = 2.25, 3.7, .24, 9, .23; r = .122; W, H, y = .56, .70, 1.02; ws = [('zp', -.85, y, W, H), ('zp', .9, y, W, H), ('xp', -2.1, y, W, H), ('xm', 1.5, y, W, H)]; dr = ('xp', 1.15, y0 + .05, .82, 1.62)
    top = log_walls(m, hx, hz, y0, n, h, cuts(ws + [dr]), cross=(-.35, ), tone=.84, end=.22); footing(m, hx, hz, y0, lumps=1.6, tone=(.9, .88, .84)); R = roof_over(hx, hz, top, 46, .58, .42, .30, (.62, .62), soft=.14, roll=.08)
    for k, u, v, a, b in ws: window(m, Wall(k, hx, hz), u, v, a, b, r + .01, (.70, .66, .60), (.8, .78, .72), panes=(2, 2), casing=.09, part='boards', crown=None, room=1)
    w = Wall('xp', hx, hz); door(m, w, *dr[1:], r + .01, (.70, .65, .58), (.72, .66, .58), open_=0., brace=False); steps(m, w, dr[1], y0, r, .9, 1, stone=True); gable_boards(m, hx, hz, top, R, c=(.76, .73, .68), jit=.016, gap=.01, lose=.04)
    thatched(m, R, (hx + .1, hz + .1), .7, (.05, .02), .09); chimney(m, .2, -.5, R.yr - .6, R.yr + .42, .42, .42, lime=True, c=(.62, .56, .48)); done(m, R, hx, hz, top, (hx, -1.15))


@model('house_big_0', 'house', 13, sagless=True)
def house_big_0(m):
    """a well-to-do house of the 1930s: boarded and painted, three windows to the street, a glazed veranda, an iron roof"""
    wall, iron = A(.62, .50, .30), A(.27, .165, .135); hx, hz, y0, top = 3.7, 5.9, .62, 3.55; W, H, y = .86, 1.35, 1.38; ws = [('zp', u, y, W, H) for u in (-2.25, 0, 2.25)] + [('xp', u, y, W, H) for u in (-4.4, 2.6, 4.6)] + [('xm', u, y, W, H) for u in (-4., -.6, 3.6)] + [('zm', 0, y, W, H)]
    footing(m, hx, hz, y0, out=.06, lumps=.0, tone=(.95, .92, .88), corners=False); boarded(m, [Wall(k, hx, hz) for k in WALLS], y0, top, wall, cuts(ws)); R = roof_over(hx, hz, top, 38, .55, .50, .07, r=.05, soft=.01)
    for k, u, v, a, b in ws: window(m, Wall(k, hx, hz), u, v, a, b, .07, WHITE, crown='gable' if k == 'zp' else 'board', panes=(2, 3), casing=.13)
    v = top + .55; g = dict(c=wall * .96, part='paint', out=.03, far=(.95, .85)); gable_boards(m, hx, hz, top, R, 'zp', True, holes=[(-.45, .45, v, v + 1.05)], **g); gable_boards(m, hx, hz, top, R, 'zm', True, **g); window(m, Wall('zp', hx, hz), 0, v, .9, 1.05, .08, WHITE, crown='board', panes=(3, 2), casing=.11, room=0)
    for k in ('zp', 'zm'): w = Wall(k, hx, hz); m.beam('paint', w.at(-hx - .06, top - .02, .07), w.at(hx + .06, top - .02, .07), UP, .14, .05, WHITE, faces='flr' if m.l == 0 else 'f', out=w.n)
    cover(m, R, 'tin', (hx + .05, hz + .05), bump=(.004, 0.), rag=0, tone=iron, edge=.7, under='paint'); barge(m, R, (0, 1), .16, 'paint', WHITE); chimney(m, .5, 1.6, R.yr - .8, R.yr + .75, .55, .55); chimney(m, -.6, -2.6, R.yr - .9, R.yr + .65, .5, .5)
    # the veranda on the yard side: boards to the breast, glass above in small panes, a door in its short side
    x1, vz, vh = hx + 2.0, -.6, 2.95; d = 1.7; c = wall * .98; F = [Wall('xp', x1 - hx, d, hx, vz), Wall('zp', 1., d, hx + 1., vz), Wall('zm', 1., d, hx + 1., vz)]; footing(m, 1., d, y0, out=.03, lumps=0, cx=hx + 1., cz=vz, corners=False)
    for i, w in enumerate(F):
        w.o = A(x1, 0, vz) if i == 0 else w.o; w.half = d if i == 0 else 1.; U = w.half; boarded(m, [w], y0, 1.5, c, {}, cw=.10); k = 6 if i == 0 else 3
        if i == 1: door(m, w, .42, y0 + .03, .84, 2.02, .06, GREEN * 1.3, WHITE, part='paint', fpart='paint', brace=False, casing=.09, room=False, hinge=1); steps(m, w, .42, y0, .05, 1.3, 2, stone=True); U0, U1, k = -1., -.12, 2
        else: U0, U1 = -U, U
        m.quad('glass', w.at(A(U0, U1, U1, U0), A(1.5, 1.5, 2.72, 2.72), .02), [[.504, .49], [.745, .49], [.745, .01], [.504, .01]], (.8, .8, .8), w.n)
        if m.l < 2:
            for u in np.linspace(U0, U1, k + 1): m.beam('paint', w.at(u, 1.5, .03), w.at(u, 2.72, .03), w.u, .07, .05, WHITE, faces='flr' if m.l == 0 else 'f', out=w.n)
        for v in ((1.52, 2.35, 2.70) if m.l == 0 else (1.52, 2.70)): m.beam('paint', w.at(U0, v, .035), w.at(U1, v, .035), UP, .07, .05, WHITE, faces='flr' if m.l == 0 else 'f', out=w.n)
        planks(m, w, -U, U, 2.72, vh, .02, False, part='paint', c=c, key='v', far=(.95, .95))
    pent(m, 'tin', A(hx, vh + .62, vz - d - .25), A(hx, vh + .62, vz + d + .25), A(2.28, -.68, 0), .05, iron, 'paint'); m.box = [(0, top / 2, 0, hx + .05, top / 2, hz + .05, 'log'), (hx + 1., vh / 2, vz, 1., vh / 2, d, 'board')]; m.info = dict(eaves=R.ye, ridge=R.yr, door=(hx + 1.42, vz + d), top=top)


@model('shed_1', 'shed', 23, ridge_sag=.16, lean=(.010, -.006), settle=.10, bulge=.03, turn=True)
def shed_1(m):
    """stable of logs with an open bay for the cart beside it, one thatched roof over both"""
    hx, hz, y0, n, h = 2.75, 3.3, .34, 10, .235; r = .125; bay = 3.7; dr = ('xp', .9, .12, 1.25, 1.95); ws = [('xp', -1.7, 1.6, .5, .34), ('xm', 0, 1.6, .5, .34)]; top = log_walls(m, hx, hz, y0, n, h, cuts([dr] + ws), tone=.88); grey = A(.86, .81, .74); zz = hz + bay
    footing(m, hx, hz, y0, lumps=1.4, holes={'xp': [(.27, 1.53)]}); door(m, Wall('xp', hx, hz), *dr[1:], r + .01, (.82, .77, .7), (.8, .74, .66), open_=.8, hinge=1); [window(m, Wall(k, hx, hz), u, v, a, b, r + .01, GREY, GREY, panes=(2, 1), casing=.08, room=3, part='boards') for k, u, v, a, b in ws]
    R = roof_over(hx, hz + bay / 2, top, 44, .58, .42, .30, (None, .55), soft=.12, roll=.05, cz=bay / 2)
    for x in (hx - .02, -hx + .02):
        for z in (hz + .25 + bay * .5, zz) if m.l < 2 else (zz, ): m.pole(A(x, -.4, z), A(x, top, z), .095, .085, 8 if m.l == 0 else 4 - m.l // 2, grey, caps='')
        m.beam('boards', A(x, top + .02, hz), A(x, top + .02, zz + .3), A(1, 0, 0), .18, .17, grey, faces='fblre' if m.l == 0 else 'fbl', seg=3 if m.l == 0 else 1)
    m.beam('boards', A(-hx - .3, top + .12, zz), A(hx + .3, top + .12, zz), UP, .18, .17, grey, seg=2 if m.l == 0 else 1)
    planks(m, Wall('xm', hx, hz), hz, zz + .08, .06, top, -.02, True, c=(.82, .79, .74), key='back', gap=.012, back=False, jit=.012); planks(m, Wall('xp', -hx + .06, hz), -zz, -hz, .06, top, .0, True, c=(.42, .40, .37), key='in', back=False)
    m.quad('boards', [A(-hx, top - .2, hz + .03), A(hx, top - .2, hz + .03), A(hx, top + .11, hz + .03), A(-hx, top + .11, hz + .03)], [[0, 0], [0, 5.5], [.3, 5.5], [.3, 0]], (.30, .28, .25), A(0, 0, 1)); m.quad('boards', [A(-hx, top + .1, hz), A(hx, top + .1, hz), A(hx, top + .1, zz), A(-hx, top + .1, zz)], [[0, 0], [5, 0], [5, 4], [0, 4]], (.13, .115, .095), -UP); planks(m, Wall('zp', hx, zz), -hx - .1, hx + .1, top + .18, lambda u: R.under(np.asarray(u), zz) + .08, .02, True, c=(.86, .83, .78), key='front', gap=.012); gable_boards(m, hx, hz, top, R, 'zm', c=(.84, .81, .76))
    thatched(m, R, (hx + .1, -hz - .1, hz + .1), .8, (.045, .016), beams=(hx, hz + bay / 2)); barge(m, R, w=.14, c=(.8, .77, .73), out=0); m.box = [(0, top / 2, 0, hx + .12, top / 2, hz + .12, 'log'), (-hx, top / 2, hz + bay / 2, .06, top / 2, bay / 2, 'board')]; m.info = dict(eaves=R.ye, ridge=R.yr, door=(hx, -.9), top=top)


@model('barn_1', 'barn', 35, ridge_sag=.08, lean=(-.008, .004), settle=.07, turn=True)
def barn_1(m):
    """a double granary: two doors on a gallery along the front, shingles"""
    hx, hz, y0, n, h = 2.2, 4.0, .48, 10, .23; r = .123; g = 1.35; ds = [('xp', -1.95, y0 + .1, .92, 1.75), ('xp', 1.95, y0 + .1, .92, 1.75)]; m.dim = dict(xp=.5); top = log_walls(m, hx, hz, y0, n, h, cuts(ds), cross=(0, ), tone=.92); footing(m, hx, hz, y0, lumps=1.5, tone=(.92, .9, .86)); wood = A(.88, .83, .76); fl = y0 + .06; fine = m.l == 0
    for i, d in enumerate(ds): door(m, Wall('xp', hx, hz), *d[1:], r + .01, (.86, .8, .72), wood, open_=.5 * i, hinge=-1)
    R = roof_over(hx + g / 2, hz, top, 42, .42, .42, .09, soft=.02, cx=g / 2); X = hx + r + g - .1; nb = 8 if fine else 1
    for i in range(nb): x = hx + r + (i + .5) * (g - .12) / nb; m.beam('boards', A(x, fl, -hz - .1), A(x, fl, hz + .1), A(1, 0, 0), (g - .12) / nb - .008, .05, (.9, .85, .78), out=UP)
    m.beam('boards', A(X, fl - .11, -hz - .1), A(X, fl - .11, hz + .1), UP, .15, .13, wood * .9)
    for z in np.linspace(-hz + .05, hz - .05, 5):
        m.pole(A(X, fl - .02, z), A(X, top - .02, z), .08, .075, 7 if fine else 3, wood, caps=''); m.l < 2 and m.stone(A(X, .16, z), A(.22, .26, .22), (.95, .93, .9))
        if fine: [m.beam('boards', A(X, top - .42, z), A(X, top - .04, z + s * .38), A(1, 0, 0), .07, .07, wood) for s in (1, -1) if abs(z + s * .38) < hz]
    m.beam('boards', A(X, top + .06, -hz - .35), A(X, top + .06, hz + .35), UP, .17, .16, wood, seg=3 if fine else 1); steps(m, Wall('xp', X, hz), 0, y0, -.02, 1.2, 1, stone=True)
    for key, sg in (('zp', 1), ('zm', -1)): planks(m, Wall(key, hx, hz), *((-hx - .1, X + .05) if sg > 0 else (-X - .05, hx + .1)), top - .17, lambda u, sg=sg: np.maximum(R.under(np.asarray(u) * sg, sg * hz) + .05, top - .03), .10, True, c=(.88, .85, .80), key='g')
    for s in (1, -1): x = A(hx, X + .05, X + .05, hx); y = np.r_[top - .17, top - .17, R.under(x[2:], np.full(2, s * hz)) + .04]; m.quad('boards', np.stack([x, y, np.full(4, s * (hz + .07))], 1), np.stack([y, x], 1), (.62, .59, .54), A(0, 0, -s))      # the gables seen from the gallery
    x, z = np.meshgrid(A(hx - .02, hx + g / 2 + .25), np.linspace(-hz - .1, hz + .1, 5)); m.l < 2 and m.grid('boards', np.stack([x, R.under(x, z) - .012, z], -1), np.stack([z, x], -1), (.34, .32, .29), out=-UP)      # the roof seen from the gallery
    planks(m, Wall('xp', hx, hz), -hz, hz, top - .04, float(np.min(R.under(np.full(5, hx), np.linspace(-hz, hz, 5)))) + .05, .03, True, c=(.70, .67, .62), key='a')     # boards over the front wall, up to the roof
    cover(m, R, 'shingle', (hx + .1, hz + .1), bump=(.02, .005), rag=.03, moss=.45, cell=.8, tone=(.9, .9, .88)); butts(m, R); cap_boards(m, R); rafters(m, R, (hx + g / 2, hz)); barge(m, R, c=(.85, .82, .78)); done(m, R, hx, hz, top, (hx, -1.95))


@model('hay_shed_0', 'shed', 37, ridge_sag=.14, lean=(.020, .012), settle=.08, turn=True)
def hay_shed_0(m):
    """a hay shed: boards on posts with gaps to let the wind through, hay to the beams, one leaf of the gate open"""
    hx, hz, top = 2.6, 4.1, 2.75; grey = A(.84, .80, .74); fine = m.l == 0; R = roof_over(hx, hz, top, 45, .55, .42, .28, soft=.12, roll=.06, r=.06); gate = (-1.1, 1.1, 0, 2.35)
    for x in (hx - .1, -hx + .1):
        for z in np.linspace(-hz + .1, hz - .1, 4):
            if m.l < 2: m.pole(A(x, -.3, z), A(x, top, z), .09, .085, 6 if fine else 3, grey * .8, caps='')
            fine and m.stone(A(x, .02, z), A(.24, .20, .24), (.9, .88, .85))
    for k in WALLS:
        w = Wall(k, hx, hz); hs = [gate] if k == 'xp' else []
        if m.l == 0: planks(m, w, -w.half - .03, w.half + .03, .10, top + .06, .0, True, (.12, .18), .032, c=(.88, .85, .80), holes=hs, bot=.06, jit=.010, lose=.035, back=False)
        else: planks(m, w, -w.half - .03, w.half + .03, .08, top + .06, .0, True, c=(.70, .67, .62), key='w')
        if m.l and hs: a, b, y0, y1 = gate; m.quad('boards', w.at(A(a, b, b, a), A(.06, .06, y1, y1), .035), [[0, 0], [0, 2.2], [2.2, 2.2], [2.2, 0]], (.10, .085, .06), w.n)
        if fine: [m.beam('boards', w.at(-w.half, v, -.05), w.at(w.half, v, -.05), UP, .12, .06, grey * .7, faces='fb', out=w.n) for v in ((.45, 1.6) if not hs else ())]
    if fine:        # hay to the beams on both sides of the floor
        for z0, z1 in ((-hz + .12, -1.25), (1.25, hz - .12)): zm, zd = (z0 + z1) / 2, (z1 - z0) / 2; [m.grid('thatch', w.at(u := np.linspace(-w.half, w.half, 6)[None].repeat(4, 0), v := np.array([0, .9, 1.8, 2.45])[:, None].repeat(6, 1), -.06 * v + .05 * m.wave(w.at(u, v), 3.)), np.stack([u, -v], -1), (.86, .80, .52), out=w.n) for w in (Wall(k, hx - .12, zd, 0, zm) for k in WALLS)]
        u = np.linspace(-hx, hx, 9); [m.grid('boards', np.stack([np.stack([u, 0 * u + top - .02, 0 * u + z], 1), np.stack([u, np.maximum(R.under(u, z), top), 0 * u + z], 1)]), np.stack([np.stack([u, 0 * u], 1), np.stack([u, 0 * u + 1], 1)]), (.10, .09, .075), out=A(0, 0, np.sign(z))) for z in (hz - .12, -hz + .12)]      # the dark under the roof
        m.quad('boards', [A(-hx, top, -hz), A(hx, top, -hz), A(hx, top, hz), A(-hx, top, hz)], [[0, 0], [5, 0], [5, 8], [0, 8]], (.13, .115, .095), -UP); m.quad('boards', [A(-hx, .02, -hz), A(hx, .02, -hz), A(hx, .02, hz), A(-hx, .02, hz)], [[0, 0], [1, 0], [1, 1], [0, 1]], (.18, .15, .11), UP); w = Wall('xp', hx, hz); q = m.rng('gate')
        for hg, an in ((-1, .06), (1, 1.75)):
            p = w.at(hg * 1.1, 0, .05); dv = -w.u * hg * np.cos(an) + w.n * np.sin(an); nn = w.n * np.cos(an) + w.u * hg * np.sin(an); [m.beam('boards', p + dv * 1.1 * (i + .5) / 7 + UP * .10, p + dv * 1.1 * (i + .5) / 7 + UP * (2.32 + q.normal() * .01), dv, .15, .025, grey * q.uniform(.8, 1.1)) for i in range(7)]; [m.beam('boards', p + nn * -.03 + UP * v, p + dv * 1.08 + nn * -.03 + UP * v, UP, .12, .03, grey * .9) for v in (.5, 1.9)]
    gable_boards(m, hx, hz, top, R, 'zp zm', out=.0, c=(.86, .83, .78), gap=.02, lose=.05, jit=.012, back=False); thatched(m, R, (hx, hz), .7, (.045, .018)); barge(m, R, w=.13, c=(.8, .77, .73), out=0)
    m.box = [(0, top / 2, 0, hx + .04, top / 2, hz + .04, 'thin')]; m.info = dict(eaves=R.ye, ridge=R.yr, door=(hx, 0), top=top)


@model('rija_0', 'barn', 41, ridge_sag=.22, lean=(.006, .004), settle=.10, bulge=.04, turn=True)
def rija_0(m):
    """a threshing barn: the great thatched roof hipped at both ends, wide gates in the middle, the drying room at one end"""
    hx, hz, y0, n, h = 3.75, 8.1, .30, 10, .245; r = .135; gate = ('xp', 1.0, .12, 2.7, 2.22); back = ('xm', -1.0, .12, 2.7, 2.22); dr = ('xp', -5.9, y0 + .04, .85, 1.6); ws = [('xp', -4.2, 1.7, .40, .30), ('xm', 5.2, 1.7, .40, .30), ('zm', .4, 1.7, .40, .30)]
    top = log_walls(m, hx, hz, y0, n, h, cuts([gate, back, dr] + ws), cross=(3.1, -3.0), tone=.86, end=.22); footing(m, hx, hz, y0, lumps=.5, holes={k: [(u - 1.3, u + 1.3)] for k, u, y, W, H in (gate, back)}, tone=(.92, .9, .86)); R = roof_over(hx, hz, top, 46, .72, .62, .32, (.16, .16), soft=.14, roll=.07)
    c = A(.80, .76, .70); door(m, Wall('xp', hx, hz), *gate[1:], r + .02, c, c, open_=1.35, double=True); door(m, Wall('xm', hx, hz), *back[1:], r + .02, c * .95, c, open_=.0, double=True); door(m, Wall('xp', hx, hz), *dr[1:], r + .01, c * .95, c, brace=False)
    for k, u, v, a, b in ws: window(m, Wall(k, hx, hz), u, v, a, b, r + .01, GREY * .8, GREY * .7, panes=(1, 1), casing=.08, room=3, part='boards')
    gable_boards(m, hx, hz, top, R, c=(.8, .77, .72)); thatched(m, R, (hx + .1, hz + .1), .7, (.05, .018), cell=.55); done(m, R, hx, hz, top, (hx, -1.0))


@model('bath_1', 'bath', 47, ridge_sag=.07, lean=(.012, .006), settle=.06)
def bath_1(m):
    """a bathhouse with a front room of boards and a pipe, under thatch"""
    hx, hz, y0, n, h = 1.8, 1.9, .24, 9, .225; r = .12; f = 1.7; ws = [('xp', .2, 1.15, .45, .45), ('xm', 0, 1.15, .4, .4)]; top = log_walls(m, hx, hz, y0, n, h, cuts(ws), tone=.84, end=.18); footing(m, hx, hz + f / 2, y0, lumps=1.4, cz=f / 2); R = roof_over(hx, hz + f / 2, top, 44, .42, .34, .24, soft=.10, roll=.05, cz=f / 2)
    [window(m, Wall(k, hx, hz), u, v, a, b, r + .01, GREY, GREY, panes=(2, 2), casing=.07, room=3, part='boards') for k, u, v, a, b in ws]; w = Wall('zp', hx, hz + f); c = A(.86, .82, .76); planks(m, w, -hx - .06, hx + .06, .16, lambda u: np.maximum(R.under(np.asarray(u), hz + f) + .08, top), -.02, True, c=c, holes=[(-.95, -.15, .2, 1.95)], key='f', gap=.006, far=(.92, .80))
    for k, s in (('xp', -1), ('xm', 1)): planks(m, Wall(k, hx, hz), *sorted((s * (hz + r), s * (hz + f + .02))), .16, top + .02, -.02, True, c=c * .97, key='s', gap=.006, far=(.92, .80))
    door(m, w, -.55, .2, .8, 1.74, .02, c * .85, c, open_=.25, hinge=-1, casing=.08, lit=.07); steps(m, w, -.55, .24, .02, .9, 1, stone=True); gable_boards(m, hx, hz, top, R, 'zm', c=c * .95); thatched(m, R, (hx + .1, -hz - .1, hz + f + .02), .75, (.035, .015)); barge(m, R, w=.13, c=(.8, .77, .73), out=0)
    k = {0: 8, 1: 5, 2: 3}[m.l]; m.pole(A(.5, R.yr - .7, .3), A(.5, R.yr + .55, .3), .085, .085, k, (.42, .34, .28), part='tin', caps='b'); m.box = [(0, top / 2, f / 2, hx + .10, top / 2, hz + f / 2 + .06, 'log')]; m.info = dict(eaves=R.ye, ridge=R.yr, door=(-.55, hz + f), top=top)


@model('leanto_0', 'shed', 53, lean=(.02, .0), settle=.05, turn=True)
def leanto_0(m):
    """a lean-to of boards for wood and tools: its high side goes against a wall or a fence, the front is half open"""
    hx, hz = 1.15, 1.75; c = A(.84, .80, .74); y1, y2 = 2.35, 1.85; f = lambda x: y1 + (y2 - y1) * (np.asarray(x) + hx) / (2 * hx)
    for x in (-hx, hx):
        for z in (-hz, 0, hz) if m.l < 2 else (-hz, hz): m.beam('boards', A(x, -.3, z), A(x, f(x), z), A(1, 0, 0), .11, .11, c * .85, faces='fblr')
    for k in ('zp', 'zm'): sg = 1 if k == 'zp' else -1; planks(m, Wall(k, hx, hz), -hx, hx, .06, lambda u, sg=sg: f(np.asarray(u) * sg), .05, True, c=c, gap=.012, back=False, jit=.01, far=(.92, .84)); planks(m, Wall('zm' if sg > 0 else 'zp', hx, -hz), -hx, hx, .06, lambda u, sg=sg: f(-np.asarray(u) * sg), -.04, True, c=c * .45, gap=-1, key='i')
    planks(m, Wall('xm', hx, hz), -hz, hz, .06, y1, .05, True, c=c, gap=.012, back=False, far=(.92, .84)); planks(m, Wall('xp', -hx, hz), -hz, hz, .06, y1, -.04, True, c=c * .45, gap=-1, key='i'); planks(m, Wall('xp', hx, hz), -.1, hz, .06, y2 - .05, .05, True, c=c * .97, gap=.012, back=False, key='fr', far=(.92, .84))
    pent(m, 'boards', A(-hx - .2, y1 + .10, -hz - .25), A(-hx - .2, y1 + .10, hz + .25), A(2 * hx + .5, (y2 - y1) * 1.25, 0), .04, c * .85, boards=.17); m.box = [(0, 1., 0, hx, 1., hz, 'thin')]; m.info = dict(eaves=y2, ridge=y1, door=(hx, .9), top=y2)


# ---- churches: the belfry and the door to the street (+z), the altar at -z

def skirt(m, w, top, c=WHITE, drop=.10):
    """a carved board under the eaves of one wall"""
    lace(m, w.at(-w.half, top, .05), w.at(w.half, top, .05), -UP, w.n, .08 if m.l == 0 else 0, drop, 'paint', c, .025, 'saw', .20, under=False)


@model('church_1', 'church', 101, sagless=True, far=[90, 350], note='A reconstruction, not a portrait: the wooden Orthodox church of St Elijah built in 1942 after V. M. Shervinsky and burnt in the 1950s; no picture of it is known. Form after his church in Kurshi (1927), made smaller; colours are a guess.')
def church_1(m):
    """boarded walls, iron roofs, a belfry on eight sides over the west porch, one onion on the nave, a low altar"""
    wall, iron, dome, base = A(.66, .55, .38), A(.50, .60, .50), A(.36, .47, .56), .55; four = lambda hx, hz, cz, keys='zp zm xp xm': [Wall(k, hx, hz, 0, cz) for k in keys.split()]
    def body(hx, hz, cz, top, ws, keys, pitch, hip, ox=.38, skirts=True, **k):
        footing(m, hx, hz, base, out=.07, lumps=.3, cz=cz, corners=False); W = four(hx, hz, cz, keys); boarded(m, W, base, top, wall, cuts(ws))
        for key, u, y, w, h in ws: window(m, Wall(key, hx, hz, 0, cz), u, y, w, h, .07, WHITE, crown='carved', apron=True, panes=(2, 4) if h > 1.5 else (2, 3), casing=.16, room=2)
        R = roof_over(hx, hz, top, pitch, ox, ox, .06, hip, r=.05, soft=.01, cz=cz, **k); cover(m, R, 'tin', (hx + .05, cz - hz - .05, cz + hz + .05), bump=(.004, .0), rag=0, tone=iron, edge=.7, under='paint'); [skirt(m, w, R.under(w.at(0, 0)[0] * 1.0, w.at(0, 0)[2]) - .02 if w.key[0] == 'x' else top) for w in W] if skirts and m.l < 2 else None; return R
    n = [(k, u, 1.75, .84, 1.85) for k in ('xp', 'xm') for u in (-2.75, 0, 2.75)]; R = body(3.5, 4.3, 0, 4.35, n, 'zp zm xp xm', 31, (0, 0)); body(2.15, 1.45, -5.75, 3.45, [('xp', 0, 1.75, .70, 1.25), ('xm', 0, 1.75, .70, 1.25)], 'zm xp xm', 31, (None, 0)); cz = 6.15
    body(2.15, 1.85, cz, 3.45, [('xp', 0, 1.75, .74, 1.3), ('xm', 0, 1.75, .74, 1.3)], 'zp xp xm', 33, (0, 0)); hx, hz, pz = 1.2, .95, 8.95; P = body(hx, hz, pz, 2.95, [], 'xp xm', 34, (None, None), .28)
    # the porch: a double door under a small gable
    w = Wall('zp', hx, hz, 0, pz); boarded(m, [w], base, 2.95, wall, {'zp': [(-.62, .62, 0, base + 2.12)]}); planks(m, w, -hx - .05, hx + .05, 2.93, lambda u: P.under(np.asarray(u), pz + hz) + .05, .02, False, wide=(.13, .15), part='paint', c=wall, key='g'); barge(m, P, (0, ), .15, 'paint', WHITE, WHITE)
    door(m, w, 0, base + .04, 1.2, 2.05, .06, GREEN * 1.5, WHITE, part='paint', fpart='paint', double=True, brace=False, casing=.13); steps(m, w, 0, base, .05, 1.9, 3, stone=True)
    # the belfry
    r = 1.58
    for i in range(8):
        w = facet(i, r, cz=cz); boarded(m, [w], 3.7, 7.15, wall, {w.key: [(-.33, .33, 5.35, 6.5)]} if i % 2 == 0 else {}, cw=.11, wide=(.14, .16)); m.l < 2 and skirt(m, w, 7.12)
        if i % 2 == 0: louvre(m, w, 0, 5.35, .62, 1.12, .05, WHITE)
    g = 1 / np.cos(np.pi / 8); e = (r + .36) * g; f = [(e, 7.10), (e * .80, 7.46), (e * .55, 8.25), (e * .30, 9.20), (.20, 9.95)]; lathe(m, 'tin', 0, cz, f if m.l == 0 else f[::2], 8, iron, True, .5); lathe(m, 'paint', 0, cz, [(e, 7.10), (r * g, 7.14)], 8, (.55, .54, .5), True, .5, out=-UP) if m.l < 2 else None
    k = {0: 12, 1: 6, 2: 4}[m.l]; lathe(m, 'paint', 0, cz, [(.20, 9.9), (.17, 10.3), (.24, 10.36)] if m.l < 2 else [(.20, 9.9), (.20, 10.36)], k, WHITE); t = onion(m, 0, cz, 10.34, .43, 1.15, dome, .4); cross(m, 0, cz, t - .05, .95); m.high = t + .9
    # the onion on its drum
    for i in range(8 if m.l < 2 else 4): w = facet(i, .56, 8 if m.l < 2 else 4); planks(m, w, -w.half, w.half, R.yr - .7, R.yr + .62, .0, True, part='paint', c=WHITE * .92, back=False, far=(.95, .9))
    lathe(m, 'tin', 0, 0, [(.88, R.yr + .58), (.70, R.yr + .70), (.34, R.yr + .80)] if m.l == 0 else [(.88, R.yr + .58), (.34, R.yr + .80)], 8, iron, True, .5); t = onion(m, 0, 0, R.yr + .76, .64, 1.55, dome, .35); cross(m, 0, 0, t - .05, .95)
    m.box = [(0, 2.17, 0, 3.55, 2.18, 4.35, 'board'), (0, 1.72, -5.75, 2.2, 1.73, 1.5, 'board'), (0, 1.72, cz, 2.2, 1.73, 1.9, 'board'), (0, 5.3, cz, 1.55, 1.85, 1.55, 'board'), (0, 1.47, pz, 1.25, 1.48, 1., 'board')]; m.info = dict(eaves=R.ye, ridge=R.yr, door=(0, pz + hz), top=4.35)


@model('prayer_0', 'church', 121, sagless=True, far=[90, 350], note='The Old Believers prayer house of Bondarishki (1920-30), after photographs of 2008-2015; sizes estimated from them, the paint as fresh as it may have been in 1944.')
def prayer_0(m):
    """one long body under one iron roof, brown-red boards, a square belfry out of the ridge over the door, a small cupola near the other end"""
    wall, iron, trim = A(.170, .088, .072), A(.25, .215, .20), A(.150, .088, .074); hx, hz, y0, top = 3.75, 7.9, .35, 3.45; W, H, y = .84, 1.45, 1.35; ws = [(k, u, y, W, H) for k in ('xp', 'xm') for u in (-5.9, -2.1, 1.9, 5.7)] + [('zp', 2.45, y, W, H)]
    footing(m, hx, hz, y0, out=.05, lumps=.4, corners=False); boarded(m, [Wall(k, hx, hz) for k in WALLS], y0, top, wall, cuts(ws), corner=trim); R = roof_over(hx, hz, top, 41, .38, .30, .06, r=.05, soft=.01)
    for k, u, v, a, b in ws: window(m, Wall(k, hx, hz), u, v, a, b, .07, trim * 1.15, sash=(.85, .84, .8), shut=trim, crown='gable', casing=.13, room=2)
    for k in ('xp', 'xm'):
        for u in (-4.0, -.1, 3.8) if m.l < 2 else (): w = Wall(k, hx, hz); m.beam('paint', w.at(u, .2, .10), w.at(u, top, .10), w.u, .20, .14, trim, faces='flr', out=w.n)
    gable_boards(m, hx, hz, top, R, 'zp zm', False, part='paint', c=wall, out=.03, wide=(.155, .185), far=(.95, .98), long=9.); cover(m, R, 'tin', (hx + .05, hz + .05), bump=(.004, 0), rag=0, tone=iron, edge=.7, under='paint'); barge(m, R, (0, 1), .15, 'paint', trim)
    # the belfry and its tent
    s, cz = .98, hz - 1.35; t = R.yr + 1.75; b = [Wall(k, s, s, 0, cz) for k in WALLS]; boarded(m, b, R.yr - 1.3, t, wall * 1.1, {k: [(-.27, .27, t - .95, t - .12)] for k in WALLS}, corner=trim, cw=.13); [louvre(m, w, 0, t - .95, .54, .83, .06, trim, c=trim, casing=.09) for w in b]
    g = 2 ** .5; e = (s + .32) * g; lathe(m, 'tin', 0, cz, [(e, t), (e * .62, t + .48), (e * .28, t + 1.12), (.09, t + 1.62)] if m.l < 2 else [(e, t), (.09, t + 1.62)], 4, iron, True, .5); m.l < 2 and lathe(m, 'paint', 0, cz, [(e, t), (s * g * .3, t + .01)], 4, trim * .7, True, .5, out=-UP); m.stone(A(0, t + 1.68, cz), A(.13, .14, .13), iron, part='tin') if m.l < 2 else None; cross(m, 0, cz, t + 1.75, 1.15, (.45, .46, .46))
    # the cupola
    n = 8 if m.l < 2 else 4; z = -hz + 2.6
    for i in range(n): w = facet(i, .58, n, 0, z); planks(m, w, -w.half, w.half, R.yr - .7, R.yr + .35, 0, True, part='paint', c=trim, back=False, far=(.95, .95))
    lathe(m, 'tin', 0, z, [(.86, R.yr + .32), (.74, R.yr + .62), (.48, R.yr + .90), (.12, R.yr + 1.05)] if m.l < 2 else [(.86, R.yr + .32), (.12, R.yr + 1.05)], n, iron, True, .5); m.stone(A(0, R.yr + 1.14, z), A(.14, .14, .14), iron, part='tin') if m.l < 2 else None; cross(m, 0, z, R.yr + 1.22, .95, (.45, .46, .46))
    # the porch: a small gable on two posts over a double door
    w = Wall('zp', hx, hz); door(m, w, 0, y0 + .04, 1.25, 2.1, .06, trim * 1.2, trim, part='paint', fpart='paint', double=True, brace=False); steps(m, w, 0, y0, .02, 1.8, 2, stone=True); P = Roof(1.45, .95, 2.72, 3.42, .05, soft=.01, cz=hz + .95); cover(m, P, 'tin', (1.45, hz, hz), bump=(.004, 0), rag=0, tone=iron, edge=.7, under='paint'); planks(m, Wall('zp', 1.3, hz + 1.7), -1.25, 1.25, 2.62, lambda u: P.under(np.asarray(u), hz + 1) + .01, 0, False, part='paint', c=wall, key='p', far=(.95, .95))
    for x in (1.15, -1.15): m.beam('paint', A(x, 0, hz + 1.65), A(x, 2.66, hz + 1.65), A(1, 0, 0), .15, .15, trim, faces='fblr'); m.l < 2 and m.beam('paint', A(x, 2.66, hz), A(x, 2.66, hz + 1.8), UP, .13, .12, trim, faces='fblr')
    m.box = [(0, top / 2, 0, hx + .05, top / 2, hz + .05, 'log'), (0, R.yr + .3, cz, s, 1.4, s, 'board')]; m.info = dict(eaves=R.ye, ridge=R.yr, door=(0, hz), top=top); m.high = t + 2.9


def church_post(m, x):
    lathe(m, 'lime', x, 0, [(.52, -.5), (.52, .28), (.46, .34), (.46, 1.42), (.56, 1.46), (.56, 1.56)] if m.l < 2 else [(.50, -.3), (.50, 1.56)], 4, (.88, .87, .82), True, .5); lathe(m, 'lime', x, 0, [(.60, 1.55), (.0, 1.86)], 4, (.42, .41, .38), True, .5)


@model('churchpost_end_0', 'fence', 111, far=[70, 300])
def churchpost_end_0(m): church_post(m, 0); m.box = [(0, .85, 0, .34, .85, .34, 'stone')]; m.info = dict(eaves=1.56, ridge=1.86)


@model('churchpost_0', 'fence', 111, far=[70, 300], length=3.0)
def churchpost_0(m):
    """one bay of the churchyard fence of the photograph of about 1930: a whitewashed post with a pyramid cap, one pole to the next"""
    church_post(m, -1.5); m.pole(A(-1.5, 1.05, 0), A(1.5, 1.02, .02), .05, .04, {0: 7, 1: 4, 2: 3}[m.l], (.8, .76, .7), bend=.03, seg=3 if m.l == 0 else 1, caps='')
    m.box = [(-1.5, .85, 0, .34, .85, .34, 'stone')]; m.info = dict(eaves=1.56, ridge=1.86)


# ---- fences: 3 m along x, a whole number of them makes a line

def stakes(m, x):
    q = m.rng('stake')
    for z in (.075, -.075) if m.l < 2 else (.07, ): m.pole(A(x, -.4, z), A(x + q.normal() * .03, 1.42 + q.uniform(-.06, .08), z * 1.15), .042, .032, {0: 6, 1: 4, 2: 3}[m.l], (.85, .82, .78), caps='b')


def end_post(m, H, r): m.box = [(0, H / 2, 0, r, H / 2, r, 'thin')]; m.info = dict(eaves=H, ridge=H)


@model('poles_end_0', 'fence', 51, far=[45, 160])
def poles_end_0(m): stakes(m, 0); end_post(m, 1.42, .10)


@model('poles_0', 'fence', 51, far=[45, 160])
def poles_0(m):
    """the pole fence of Latgale: long poles between pairs of stakes tied with withes"""
    q = m.rng('p'); k = {0: 6, 1: 4, 2: 3}[m.l]; stakes(m, -1.5)
    for i, y in enumerate((.28, .55, .80, 1.03, 1.25)):
        a, b = (-1.72, 1.74) if i % 2 else (-1.80, 1.66); r0, r1 = (.045, .030) if i % 2 else (.030, .045); m.pole(A(a, y + q.normal() * .02, q.uniform(-.02, .02)), A(b, y + q.normal() * .02, q.uniform(-.02, .02)), r0, r1, k, A(.95, .92, .88) * q.uniform(.75, 1.05), bend=q.uniform(-.03, .03), seg=4 if m.l == 0 else 1)
        if m.l == 0 and i:
            t = np.linspace(0, 2 * np.pi, 9); P = A(-1.5, y - .055, 0) + np.stack([.055 * np.cos(t) + .018 * np.sin(t), .014 * np.sin(2 * t), .125 * np.sin(t)], 1)
            for j in range(8): m.pole(P[j], P[j + 1], .009, .009, 4, (.55, .42, .30), caps='')
    m.box = [(0, .68, 0, 1.5, .68, .06, 'thin')]; m.info = dict(eaves=1.3, ridge=1.45)


def post(m, x, H, w=.12): m.beam('boards', A(x, -.4, -.09), A(x, H * .92, -.09), A(1, 0, 0), w, w, (.80, .76, .70), faces='fblrg' if m.l < 2 else 'fblr')


def pickets(m, H, w, gap, t, tip, c, part='boards', posts=.12, rails=(.32, 1.0), vary=.05, lean=.012, split=False, drop=.05, miss=0.):
    q = m.rng('pick'); c = np.asarray(c, float); dull = (.80, .76, .70); post(m, -1.5, H, posts)
    for y in rails: m.beam('boards', A(-1.56, y + q.normal() * .01, -.035), A(1.56, y + q.normal() * .01, -.035), UP, .085, .045, dull, faces='fblr' if m.l < 2 else 'fb')
    n = round(3. / (w + gap))
    if m.l == 2 and split:       # hardly any air between them: one sheet, darker by the gaps
        for o in (1, -1): m.grid(part, [[A(-1.5, .05, 0), A(1.5, .05, 0)], [A(-1.5, H * .97, 0), A(1.5, H * .97, 0)]], [[[0, 0], [0, 3]], [[H, 0], [H, 3]]], c * .64, N=np.tile(unit(A(0, .3, o)), (2, 2, 1)))
        n = 0
    elif m.l == 2: n = 11; w, gap = 3. / n * w / (w + gap), 3. / n * gap / (w + gap)       # broad ones with broad gaps: the same share of air
    for i in range(n):
        if q.random() < miss: continue
        x = -1.5 + (i + .5) * 3. / n; hh = H * q.uniform(1 - vary, 1); a = A(x, q.uniform(.02, drop + .02), 0); b = A(x + q.normal() * lean * (m.l < 2) * hh, hh, 0); col = c * q.uniform(.78, 1.05) * (.88 if split and m.l else 1); wd = w * q.uniform(.9, 1.05)
        if split and m.l == 0: m.pole(a, b, w * .48, w * .42, 5, col, bend=q.normal() * .012, caps='', point=tip); continue
        if m.l == 2: m.beam(part, a, b, A(1, 0, 0), w, t, col, faces='fb'); continue
        s = b - unit(b - a) * tip; m.beam(part, a, s, A(1, 0, 0), wd, t, col, faces='fblr' if m.l == 0 else 'fb'); e = A(wd / 2, 0, 0); z = A(0, 0, t / 2)
        for o in (1, -1): m.fan(part, [s - e + z * o, s + e + z * o, b + z * o], [[0, .02], [0, .10], [.1, .06]], col, A(0, 0, o))
        if m.l == 0:
            for o in (1, -1): m.quad(part, [s + e * o - z, s + e * o + z, b + z, b - z], [[0, 0], [0, .03], [.1, .03], [.1, 0]], col * .9, A(o, .5, 0))
    m.box = [(0, H / 2, 0, 1.5, H / 2, .05, 'thin')]; m.info = dict(eaves=H, ridge=H)


@model('picket_0', 'fence', 61, far=[45, 160])
def picket_0(m): pickets(m, 1.22, .085, .055, .022, .09, (1., .97, .92))


@model('picket_end_0', 'fence', 61, far=[45, 160])
def picket_end_0(m): post(m, 0, 1.22); end_post(m, 1.12, .09)


@model('pole_0', 'pole', 71, far=[80, 400], sagless=True)
def pole_0(m):
    """a telephone pole of the highway: tarred foot, two cross arms along z, white insulators; the wires go along x"""
    H = 7.6; k = {0: 10, 1: 6, 2: 4}[m.l]; m.pole(A(0, -.6, 0), A(.05, H, .03), .125, .080, k, (.62, .56, .49), seg=4 if m.l == 0 else 1, bend=.03, caps='b', part='logs'); m.wires = []
    if m.l < 2: m.pole(A(0, -.6, 0), A(.004, .9, .003), .130, .127, k, (.16, .14, .12), caps='')
    for y in (H - .28, H - .78):
        m.beam('boards', A(.10, y, -.75), A(.10, y, .75), UP, .085, .085, (.62, .57, .5), faces='fblre' if m.l < 2 else 'fblr')
        for z in (-.66, -.36, .36, .66):
            if m.l < 2: m.pole(A(.10, y + .02, z), A(.10, y + .13, z), .011, .011, 4, (.12, .10, .09), caps='', part='tin')
            for a, b, r0, r1 in ((.10, .155, .036, .040), (.155, .20, .030, .026)) if m.l == 0 else ((.10, .20, .036, .030), ): m.pole(A(.10, y + a, z), A(.10, y + b, z), r0, r1, 7 if m.l == 0 else 3, (1., 1., .97), part='lime', caps='ab' if m.l < 2 else '')
            m.wires.append([.10, round(y + .165, 3), z])
        if m.l == 0:
            for sd in (1, -1): m.beam('tin', A(.06, y - .02, sd * .42), A(.05, y - .40, sd * .06), UP, .035, .008, (.15, .12, .10), uv0=.1)
    m.box = [(0, H / 2, 0, .11, H / 2, .11, 'thin')]; m.info = dict(eaves=H, ridge=H)


@model('well_0', 'small', 81, sagless=True, far=[60, 260])
def well_0(m):
    """the well with a sweep (vinda): a forked post, the long arm with a stone at its butt, a rod with a bucket, a crib of logs"""
    k = {0: 8, 1: 5, 2: 3}[m.l]; q = m.rng('w'); s = .52; fine = m.l == 0
    for i in range(5 if m.l < 2 else 1):
        for sd in (1, -1):
            for ax in (0, 1):
                y = .09 + i * .17 + .085 * ax if m.l < 2 else .48; f = (lambda v: v) if ax == 0 else (lambda v: v[::-1]); p, d = A(sd * s, y, 0), A(0, 0, s + .14); m.beam('boards', f(p - d), f(p + d), UP, .19 if m.l < 2 else .92, .11, A(.86, .82, .76) * q.uniform(.8, 1.05), faces='fblre' if fine else 'fbl')
    m.quad('glass', [A(-s, .25, -s), A(s, .25, -s), A(s, .25, s), A(-s, .25, s)], [[.8, .1], [.85, .1], [.85, .15], [.8, .15]], (.5, .55, .55), UP); old = A(.88, .84, .78)
    base = A(-2.9, 0, .35); top = A(-2.86, 4.35, .33); m.pole(base - UP * .5, top, .13, .095, k, old, seg=3 if fine else 1, bend=.05, caps='b', part='logs')
    for sd in (1, -1): m.pole(top - UP * .02, top + A(.02, .55, sd * .16), .062, .045, max(3, k - 2), old)
    piv = top + A(0, .30, 0); tip = A(0, 6.75, 0); butt = piv - (tip - piv) * .62; m.pole(butt, tip, .105, .035, k, old * .95, seg=4 if fine else 2, bend=.10); m.pole(piv - A(0, 0, .24), piv + A(0, 0, .24), .022, .022, 4, (.3, .26, .22), caps='')
    m.stone(butt + unit(tip - butt) * .35 - UP * .2, A(.20, .17, .19), (.9, .88, .85)); m.pole(tip, A(.02, 1.32, 0), .017, .020, 5 if fine else 3, (.8, .76, .7), bend=.03, seg=2 if fine else 1); n = 10 if fine else 6; hoop = (.18, .16, .15)
    if m.l < 2:
        m.pole(A(.02, 1.32, 0), A(.02, 1.16, 0), .006, .006, 4, (.15, .13, .12), caps='', part='tin'); m.pole(A(.02, .86, 0), A(.02, 1.14, 0), .115, .135, n, (.75, .66, .54))
        for y in (.92, 1.08): g = .1155 + (y - .86) * .0714; m.pole(A(.02, y, 0), A(.02, y + .025, 0), g + .004, g + .006, n, hoop, caps='', part='tin')
    if fine: m.beam('boards', A(-.75, .97, .58), A(.75, .97, .58), A(0, 0, 1), .22, .04, (.9, .86, .8)); m.beam('boards', A(.9, .10, 1.2), A(2.3, .10, 1.2), A(0, 0, 1), .32, .20, (.7, .67, .6))
    m.box = [(0, .5, 0, s + .06, .5, s + .06, 'log'), (-2.88, 2.2, .34, .12, 2.2, .12, 'thin')]; m.info = dict(eaves=4.4, ridge=6.8)


@model('pales_0', 'fence', 63, far=[45, 160])
def pales_0(m):
    """the tall fence of a yard: split poles with cut points, close together"""
    pickets(m, 1.85, .10, .022, .05, .12, (.86, .83, .78), posts=.13, rails=(.45, 1.45), vary=.07, lean=.010, split=True)


@model('pales_end_0', 'fence', 63, far=[45, 160])
def pales_end_0(m): post(m, 0, 1.85, .13); end_post(m, 1.70, .09)


def rods(m): q = m.rng('w'); return q, (lambda: A(.66, .56, .44) * q.uniform(.62, 1.1))


def stake(m, x, q, tone, H=1.15): m.pole(A(x, -.3, 0), A(x + q.normal() * .02, H + q.uniform(.06, .24), 0), .026, .020, {0: 5, 1: 3, 2: 3}[m.l], tone(), caps='b' if m.l == 0 else '')


@model('wattle_end_0', 'fence', 65, far=[40, 140])
def wattle_end_0(m): q, tone = rods(m); stake(m, 0, q, tone); end_post(m, 1.25, .04)


@model('wattle_0', 'fence', 65, far=[40, 140])
def wattle_0(m):
    """willow and hazel rods woven round stakes"""
    q, tone = rods(m); H = 1.15; n = 6 if m.l < 2 else 3; [stake(m, -1.5 + i * 3 / n, q, tone) for i in range(n)]
    if m.l == 0:
        rows = 26; xs = np.linspace(-1.53, 1.53, 13)
        for r in range(rows):
            y = .05 + r * (H - .05) / rows; s = 1 if r % 2 else -1; z = s * .034 * np.cos((xs + 1.5) * np.pi / .5); yy = y + .012 * np.sin(xs * 2.1 + q.uniform(0, 6)); c = tone(); P = np.stack([xs, yy, z], 1); u0 = q.uniform(0, 2); v0 = (q.integers(16) + .5) * .125; ring = ((-.021, .004), (0, .020), (.021, .004))
            for o in (1, -1): G = np.stack([P + A(0, a, o * b) for a, b in ring]); m.grid('boards', G, np.stack([np.stack([u0 + xs, np.full(13, v0 + a)], 1) for a, b in ring]), c, N=np.stack([np.broadcast_to(unit(A(0, a * 40, o)), (13, 3)) for a, b in ring]))
    else:
        rows = 14 if m.l == 1 else 7; xs = np.linspace(-1.53, 1.53, 4 if m.l == 1 else 2); o1 = np.ones((len(xs), 1))        # every row light above and dark below, as rods lie over one another
        for r in range(rows):
            a, b = .03 + r * (H - .05) / rows, .03 + (r + 1) * (H - .05) / rows; c = tone() * A(.94, .98, 1.05); k = q.integers(16) * .125 + .02
            for o in (1, -1): m.grid('boards', np.stack([np.stack([xs, 0 * xs + y, 0 * xs + o * .02], 1) for y in (a, b)]), np.stack([np.stack([xs + r * .3, 0 * xs + v], 1) for v in (k, k + .08)]), np.stack([o1 * c * .32, o1 * c]), N=np.stack([o1 * unit(A(0, .1, o)), o1 * unit(A(0, 1., o))]))
    m.box = [(0, H / 2, 0, 1.5, H / 2, .05, 'thin')]; m.info = dict(eaves=H, ridge=H + .2)


@model('gate_0', 'small', 67, sagless=True, far=[60, 220], length=4.2)
def gate_0(m):
    """a yard gate in the line of the fence, 4.2 m along x: two leaves and a wicket under a narrow board roof"""
    c = A(.82, .78, .72); xs = (-2.1, .75, 2.1); H = 2.55; q = m.rng('g'); fine = m.l == 0
    for x in xs:
        m.beam('boards', A(x, -.5, 0), A(x + q.normal() * .01, H, 0), A(1, 0, 0), .20, .20, c * .9, faces='fblr')
        if fine: [m.beam('boards', A(x, H - .35, 0), A(x, H + .12, z), A(1, 0, 0), .08, .08, c * .8) for z in (.42, -.42)]
    m.beam('boards', A(-2.3, H + .06, 0), A(2.3, H + .06, 0), UP, .16, .18, c * .85, faces='fblre' if fine else 'fblr', seg=3 if fine else 1)
    for sg in (1, -1): pent(m, 'boards', A(-2.45, H + .52, 0), A(2.45, H + .52, 0), A(0, -.36, sg * .62), .04, c * .9, boards=.17)
    def leaf(x0, wd, an, hg):
        dv = A(hg * np.cos(an), 0, np.sin(an)); nn = A(-hg * np.sin(an), 0, np.cos(an)); p = A(x0, 0, 0); n = round(wd / .16)
        if m.l: [m.quad('boards', [p + UP * .12, p + dv * wd + UP * .12, p + dv * wd + UP * 2.2, p + UP * 2.2], [[0, 0], [0, wd], [2.1, wd], [2.1, 0]], c * .85, nn * s) for s in (1, -1)]; return
        for i in range(n): e = p + dv * wd * (i + .5) / n; m.beam('boards', e + UP * .12, e + UP * (2.22 + q.normal() * .01), dv, wd / n - .006, .028, c * q.uniform(.78, 1.08))
        for v in (.45, 1.85): m.beam('boards', p - nn * .035 + UP * v, p + dv * (wd - .04) - nn * .035 + UP * v, UP, .13, .04, c * .85); m.beam('tin', p + nn * .018 + UP * v, p + dv * wd * .7 + nn * .018 + UP * v, UP, .04, .008, (.12, .10, .09), faces='f', uv0=.1, out=nn)
        m.beam('boards', p - nn * .035 + UP * .5, p + dv * (wd - .06) - nn * .035 + UP * 1.8, UP, .11, .035, c * .8)
    leaf(-2.0, 1.32, -.28, 1); leaf(.65, 1.32, .0, -1); leaf(.85, 1.15, .0, 1); m.box = [(x, H / 2, 0, .1, H / 2, .1, 'thin') for x in xs]; m.foot = [4.2, .3]; m.info = dict(eaves=H, ridge=H + .5)


@model('woodpile_0', 'small', 73, sagless=True, far=[35, 140])
def woodpile_0(m):
    """split birch and alder stacked between stakes, a few boards on top"""
    q = m.rng('w'); L, H, D = 3.1, 1.25, .48; bark = A(.55, .50, .45); core = A(.80, .68, .50); back = lambda k, z, c: m.quad('boards', [A(-L / 2, 0, k * z), A(L / 2, 0, k * z), A(L / 2, H, k * z), A(-L / 2, H, k * z)], [[0, 0], [0, 3], [1, 3], [1, 0]], c, A(0, 0, k))
    for x in (-L / 2 - .05, L / 2 + .05):
        for z in (-.14, .14) if m.l < 2 else (0, ): m.pole(A(x, -.3, z), A(x, H + .16, z), .035, .03, 5 if m.l == 0 else 3, bark * 1.2, caps='b')
    for s in (1, -1): m.quad('boards', [A(s * L / 2, 0, -D / 2), A(s * L / 2, 0, D / 2), A(s * L / 2, H, D / 2), A(s * L / 2, H, -D / 2)], [[0, 0], [.48, 0], [.48, 1.2], [0, 1.2]], bark * .8, A(s, 0, 0))
    if m.l == 0:
        d = .128; ny = int(H / (d * .86)); nx = int(L / d); [back(s, D / 2 - .06, (.05, .045, .04)) for s in (1, -1)]
        for j in range(ny):
            for i in range(nx):
                x = -L / 2 + (i + .5 + .5 * (j % 2)) * L / nx * .97; y = .05 + (j + .5) * d * .86 + .02 * np.sin(x * 2); k = int(q.integers(3, 6)); th = np.sort((np.arange(k) + q.uniform(-.25, .25, k)) / k * 2 * np.pi); r = d * .56 * q.uniform(.85, 1.08, k); e = np.stack([np.cos(th) * r, np.sin(th) * r, 0 * th], 1); c = (core if q.random() < .4 else A(.62, .56, .47)) * q.uniform(.7, 1.1); uv = np.stack([np.cos(th), np.sin(th)], 1) * .055 + A((q.integers(8) + .5) * .25, 1.875)
                for s in (1, -1):
                    z = D / 2 + q.uniform(-.03, .035); m.fan('logs', e + A(x, y, s * z), uv, c, A(0, 0, s))
                    if z > D / 2 + .012: a = np.vstack([e, e[:1]]); t = np.linspace(0, .1, k + 1); m.grid('boards', np.stack([a + A(x, y, s * z), a + A(x, y, s * z - s * .07)]), np.stack([np.stack([t, 0 * t], 1), np.stack([t, 0 * t + .07], 1)]), c * .55, out=np.stack([a, a]))
    elif m.l == 1:       # fewer and bigger ends before the dark
        [back(s, D / 2 - .03, (.05, .045, .04)) for s in (1, -1)]; nx, ny = 17, 7; w, h = L / nx, H / ny
        for s in (1, -1):
            for j in range(ny):
                for i in range(nx): x = -L / 2 + (i + .5 + .25 * (j % 2 * 2 - 1)) * w; y = (j + .5) * h; u = (q.integers(8) + .5) * .25; e = A([-1, -.7], [.8, -1], [1, .6], [-.6, 1]) * .43 * q.uniform(.85, 1.1, (4, 1)); m.quad('logs', np.c_[e * [w, h] + [x, y], np.full(4, s * D / 2)], e * .14 + A(u, 1.875), (core if q.random() < .4 else A(.62, .56, .47)) * q.uniform(.7, 1.1), A(0, 0, s))
    else:       # field stones in the colour of wood
        for s in (1, -1): m.quad('stone', [A(-L / 2, 0, s * D / 2), A(L / 2, 0, s * D / 2), A(L / 2, H, s * D / 2), A(-L / 2, H, s * D / 2)], [[0, 0], [3.7, 0], [3.7, -1.5], [0, -1.5]], A(.42, .40, .34), A(0, 0, s))
    for i in range(3 if m.l < 2 else 1): z = (i - 1) * .21 if m.l < 2 else 0; m.beam('boards', A(-L / 2 - .12, H + .05 + .02 * (i % 2), z), A(L / 2 + .15, H + .06 + .02 * (i % 2), z + .02), A(0, 0, 1), .22 if m.l < 2 else .66, .028, A(.82, .79, .73) * q.uniform(.8, 1), faces='fblre' if m.l == 0 else 'fblr', out=UP)
    m.box = [(0, H / 2, 0, L / 2, H / 2, D / 2, 'log')]; m.info = dict(eaves=H, ridge=H + .1)


@model('privy_0', 'small', 75, lean=(.03, -.015), far=[50, 200])
def privy_0(m):
    """the little house behind the yard"""
    hx, hz = .56, .62; c = A(.84, .80, .74); y1, y2 = 2.28, 1.95; f = lambda z: y2 + (y1 - y2) * (np.asarray(z) + hz) / (2 * hz); w = Wall('zp', hx, hz)
    tops = {'zp': y1, 'zm': y2, 'xp': lambda u: f(-np.asarray(u)), 'xm': lambda u: f(u)}; [planks(m, Wall(k, hx, hz), -Wall(k, hx, hz).half - .02 - .03 * (m.l == 2), Wall(k, hx, hz).half + .02 + .03 * (m.l == 2), .05, tops[k], .0, True, c=c, gap=.006, holes=[(-.36, .36, .12, 1.88)] if k == 'zp' else (), far=(.92, .75)) for k in WALLS]
    door(m, w, 0, .14, .70, 1.72, .03, c * .92, c, casing=.07, brace=False, open_=.12, lit=.05, deep=1.05); m.l == 0 and m.quad('tin', w.at(A(0, .06, 0, -.06), A(1.46, 1.54, 1.62, 1.54), .10), [[.1, .1], [.15, .1], [.15, .15], [.1, .15]], (.01, .01, .01), A(0, 0, 1))
    pent(m, 'boards', A(-hx - .18, y1 + .11, hz + .28), A(hx + .18, y1 + .11, hz + .28), A(0, (y2 - y1) * 1.36, -2 * hz - .46), .035, c * .85, boards=.17); m.box = [(0, 1.05, 0, hx, 1.05, hz, 'thin')]; m.info = dict(eaves=y2, ridge=y1, top=y2)


@model('kennel_0', 'small', 77, sagless=True, far=[40, 150])
def kennel_0(m):
    """a dog's house of leftover boards"""
    hx, hz, top = .38, .52, .55; c = A(.82, .77, .70); R = Roof(hx + .12, hz + .12, top + .02, top + .40, .035, soft=.005)
    for k in WALLS:
        w = Wall(k, hx, hz); z = k[0] == 'z'; e = w.half + .025 * (m.l == 2); planks(m, w, -e, e, .06, (lambda u: R.under(np.asarray(u), 0) + .01) if z else top + .02, 0, not z, (.12, .16), c=c, back=False, holes=[(-.14, .14, .0, .44)] if k == 'zp' else (), jit=.003, far=(.95, .85))
        if m.l < 2: m.quad('boards', w.at(A(-w.half, w.half, w.half, -w.half), A(.06, .06, top, top), -.05), [[0, 0], [1, 0], [1, 1], [0, 1]], (.05, .045, .04), w.n)
        if m.l and k == 'zp': m.quad('boards', w.at(A(-.14, .14, .14, -.14), A(.06, .06, .44, .44), .035), [[0, 0], [.2, 0], [.2, .2], [0, .2]], (.05, .045, .04), w.n)
    cover(m, R, 'boards', (hx, hz), bump=(.004, 0), rag=0, tone=c * .8); m.box = [(0, .4, 0, hx, .4, hz, 'thin')]; m.info = dict(eaves=top, ridge=top + .4)


@model('hives_0', 'small', 79, sagless=True, far=[45, 160])
def hives_0(m):
    """three frame hives of the 1930s on legs, each in its own old paint, and an old log hive beside them; they look to +z"""
    q = m.rng('h')
    def crate(x, z, y0, y1, hx, hz, c): [m.quad('paint', w.at(A(-w.half, w.half, w.half, -w.half), A(y0, y0, y1, y1), 0), [[0, 0], [2 * w.half, 0], [2 * w.half, y1 - y0], [0, y1 - y0]], c, w.n) for w in (Wall(k, hx, hz, x, z) for k in WALLS)]
    for i, c in enumerate((A(.62, .66, .60), A(.66, .56, .34), A(.42, .52, .58))):
        x = -1.5 + i * 1.05 + q.normal() * .05; z = q.normal() * .1; crate(x, z, .34, .92, .25, .26, c); crate(x, z, .90, .99, .28, .29, c * .9); R = Roof(.33, .34, 1.0, 1.20, .03, soft=.004, cx=x, cz=z); cover(m, R, 'boards' if i == 1 else 'tin', (.27, .27), bump=(.003, 0), rag=0, tone=(.55, .55, .53))
        if m.l == 2: m.beam('boards', A(x, -.1, z), A(x, .34, z), A(1, 0, 0), .40, .36, (.20, .19, .17), faces='fblr'); continue
        for k, sg in (('zp', 1), ('zm', -1)): planks(m, Wall(k, .28, .28, x, z), -.28, .28, .97, lambda u, sg=sg, x=x, z=z, R=R: R.under(x + sg * np.asarray(u), z) + .01, .0, False, part='paint', c=c * .85, back=False)
        m.quad('tin', [A(x - .12, .40, z + .263), A(x + .12, .40, z + .263), A(x + .12, .42, z + .263), A(x - .12, .42, z + .263)], [[.1, .1], [.2, .1], [.2, .12], [.1, .12]], (.01, .01, .01), A(0, 0, 1)); m.beam('paint', A(x - .2, .375, z + .32), A(x + .2, .375, z + .32), A(0, 0, 1), .14, .02, c, out=UP); [m.beam('boards', A(x + a * .2, -.1, z + b * .2), A(x + a * .2, .34, z + b * .2), A(1, 0, 0), .05, .05, (.7, .66, .6), faces='fblr') for a in (1, -1) for b in (1, -1)]
    k = {0: 12, 1: 6, 2: 4}[m.l]; m.pole(A(1.75, .15, -.1), A(1.77, 1.35, -.1), .24, .21, k, (.72, .68, .62), part='logs'); m.stone(A(1.75, .05, -.1), A(.28, .13, .26), (.9, .88, .85)); lathe(m, 'thatch', 1.77, -.1, [(.36, 1.24), (.26, 1.45), (.04, 1.85)], k, (.8, .77, .72)); m.l == 0 and m.quad('tin', [A(1.73, .62, .135), A(1.79, .62, .135), A(1.79, .95, .130), A(1.73, .95, .130)], [[.1, .1], [.2, .1], [.2, .12], [.1, .12]], (.02, .018, .015), A(0, 0, 1))
    m.box = [(-.45, .55, 0, 1.35, .55, .3, 'thin'), (1.76, .75, -.1, .25, .75, .25, 'log')]; m.info = dict(eaves=1., ridge=1.85)


def wheel(m, p, r, n, c=(.70, .64, .55)):
    """a spoked wheel with its iron tyre; n the way of the axle, outwards"""
    p, n, c = np.asarray(p, float), np.asarray(n, float), np.asarray(c, float); u = unit(np.cross(UP, n)); v = np.cross(n, u); k = {0: 16, 1: 9, 2: 6}[m.l]; th = np.arange(k + 1) / k * 2 * np.pi; D = np.cos(th)[:, None] * u + np.sin(th)[:, None] * v; w = .035; s = np.stack([th * r, 0 * th], 1); e = s + A(0, .07)
    for rr, sg, part, cc in ((r, 1, 'tin', A(.20, .17, .15)), (r - .075, -1, 'boards', c * .7)): m.grid(part, np.stack([p + D * rr - n * w, p + D * rr + n * w]), np.stack([s, e]), cc, out=np.stack([D * sg] * 2))
    for sg in (1, -1): m.grid('boards', np.stack([p + D * (r - .075) + n * sg * w, p + D * (r - .006) + n * sg * w]), np.stack([s, e]), c, out=n * sg)
    ns = {0: 12, 1: 6, 2: 4}[m.l]
    for i in range(ns): a = (i + .3) * 2 * np.pi / ns; d = np.cos(a) * u + np.sin(a) * v; m.beam('boards', p + d * .06 + n * .02, p + d * (r - .07), np.cross(d, n), (.036, .06, .09)[m.l], .03, c * .95, faces='fblr' if m.l == 0 else 'fb')
    m.pole(p - n * .12, p + n * .17, .085, .065, {0: 8, 1: 5, 2: 4}[m.l], c * .8, caps='ab')


@model('cart_0', 'small', 83, sagless=True, far=[45, 180])
def cart_0(m):
    """a farm wagon with ladder sides, its shafts on the ground; along x, shafts to +x"""
    c = A(.76, .70, .62); fine = m.l == 0; k = 6 if fine else 3; nb = 5 if fine else 1
    for x, r in ((-.95, .47), (.95, .42)):
        for s in (1, -1): wheel(m, A(x, r, s * .62), r, A(0, 0, s))
        m.beam('boards', A(x, r, -.62), A(x, r, .62), UP, .10, .10, c * .8, faces='fblr'); m.l < 2 and m.beam('boards', A(x, .62, -.55), A(x, .62, .55), UP, .14, .12, c * .85)
    m.pole(A(-1.5, .52, 0), A(1.2, .50, 0), .05, .045, k, c * .85)
    for i in range(nb): z = (i - (nb - 1) / 2) * .78 / nb; m.beam('boards', A(-1.55, .71, z), A(1.5, .71, z), A(0, 0, 1), .78 / nb - .008, .03, c, faces='fblre' if fine else 'fblr', out=UP)
    for s in (1, -1):
        lo = lambda x: A(x, .74, s * .40); hi = lambda x: A(x, 1.28, s * .66); m.pole(lo(-1.62), lo(1.55), .035, .03, k, c * .9); m.pole(hi(-1.75), hi(1.7), .035, .03, k, c * .95, bend=.02, seg=2 if fine else 1)
        for x in np.linspace(-1.5, 1.45, 14 if fine else 7 if m.l == 1 else 3): m.pole(lo(x), hi(x + .02), .014 if fine else .02, .012 if fine else .02, 4 if fine else 3, c, caps='')
        m.pole(A(1.0, .45, s * .36), A(3.15, .06, s * .44), .034, .026, k, c * .92, bend=.05, seg=3 if fine else 1)
    fine and m.beam('boards', A(-1.58, .92, -.5), A(-1.58, .92, .5), UP, .3, .025, c * .9); m.box = [(0, .65, 0, 1.6, .65, .68, 'thin')]; m.info = dict(eaves=.75, ridge=1.3)


@model('milkstand_0', 'small', 85, sagless=True, far=[45, 160])
def milkstand_0(m):
    """the platform by the road from which the dairy's cart took the cans"""
    c = A(.84, .79, .72); fine = m.l == 0; n = 6 if fine else 1
    for x in (-.62, .62): [m.pole(A(x, -.3, z), A(x, .82, z), .055, .05, 6 if fine else 3, c * .85, caps='') for z in (-.32, .32)]; m.l < 2 and m.beam('boards', A(x, .80, -.42), A(x, .80, .42), UP, .10, .08, c * .85)
    for i in range(n): z = (i - (n - 1) / 2) * .86 / n; m.beam('boards', A(-.8, .87, z), A(.8, .87, z), A(0, 0, 1), .86 / n - .008, .035, c, faces='fblre' if fine else 'fblr', out=UP)
    m.l < 2 and m.beam('boards', A(-.7, .30, .52), A(.7, .30, .52), A(0, 0, 1), .24, .04, c * .9, out=UP); f = {0: [(.15, 0), (.165, .02), (.165, .42), (.10, .52), (.10, .58), (.125, .60), (.12, .64), (.03, .67), (.0, .68)], 1: [(.16, 0), (.165, .42), (.11, .55), (.11, .64), (0, .67)], 2: [(.16, 0), (.16, .42), (.11, .56), (.10, .65), (0, .66)]}[m.l]
    for x, z, s in ((-.42, -.05, 1.), (-.06, .10, .97), (.45, -.02, 1.)): lathe(m, 'tin', x, z, [(r * s, .89 + y * s) for r, y in f], {0: 12, 1: 6, 2: 4}[m.l], A(.40, .42, .43), wrap=.2)
    m.box = [(0, .45, 0, .8, .45, .43, 'thin')]; m.info = dict(eaves=.9, ridge=1.55)


def board(m, a, b, y0, y1, uv, z=.05):
    """a lettered board from x a to x b, its back of plain wood"""
    u0, v0, u1, v1 = uv; m.quad('signs', [A(a, y0, z), A(b, y0, z), A(b, y1, z), A(a, y1, z)], [[u0, v1], [u1, v1], [u1, v0], [u0, v0]], (1, 1, 1), A(0, 0, 1)); m.beam('boards', A(a, (y0 + y1) / 2, z - .015), A(b, (y0 + y1) / 2, z - .015), UP, y1 - y0, .026, (.7, .66, .6), faces='blre', out=A(0, 0, 1))


@model('sign_0', 'small', 87, sagless=True, far=[60, 220], note='The name is right (Maļinova), the form of the board is a guess.')
def sign_0(m):
    """the name of the place on two posts, black on white"""
    for x in (-.62, .62): m.beam('boards', A(x, -.5, 0), A(x, 2.12, 0), A(1, 0, 0), .09, .09, (.80, .77, .72))
    board(m, -.85, .85, 1.55, 1.95, (.008, .008, .992, .24)); m.box = [(0, 1.05, 0, .7, 1.05, .05, 'thin')]; m.info = dict(eaves=2.1, ridge=2.1)


@model('sign_1', 'small', 89, sagless=True, far=[60, 220], note='German arrow boards after the usual practice; that such a post stood here is a guess.')
def sign_1(m):
    """boards of the army's road: Duenaburg to +x, Rositten to -x"""
    m.pole(A(0, -.5, 0), A(.03, 2.65, 0), .055, .045, {0: 7, 1: 4, 2: 3}[m.l], (.82, .78, .7), caps='b'); board(m, -.30, .92, 2.10, 2.36, (.006, .264, .834, .431), .075); board(m, -.95, .27, 1.74, 2.00, (.006, .453, .834, .620), .075); m.box = [(0, 1.3, 0, .06, 1.3, .06, 'thin')]; m.info = dict(eaves=2.4, ridge=2.65)


@model('cross_0', 'small', 91, lean=(.02, .015), far=[60, 260], note='A wayside cross as the Orthodox and the Old Believers set them; a guess for this place.')
def cross_0(m):
    """oak, eight ends, a little roof"""
    c = A(.72, .68, .62); H = 3.1; out = A(0, 0, 1)
    for a, b, wd, t in ((A(0, -.5, 0), A(0, H, 0), .17, .13), (A(-.36, H - .38, .01), A(.36, H - .38, .01), .13, .12), (A(-.72, H - .88, .01), A(.72, H - .88, .01), .16, .12), (A(-.38, H - 1.62, .01), A(.38, H - 1.90, .01), .13, .12)): m.beam('boards', a, b, A(1, 0, 0) if a[0] == 0 else UP, wd, t, c, faces='fblre' if m.l < 2 else 'fblr', out=out)
    for sg in (1, -1): m.beam('boards', A(0, H + .16, 0), A(sg * .52, H - .20, 0), out, .34, .028, c * .9, out=UP)
    m.l == 0 and [m.stone(A(np.cos(t) * .28, .02, np.sin(t) * .26), A(.17, .13, .16), (.9, .88, .85)) for t in np.arange(5) * 1.26]; m.box = [(0, H / 2, 0, .1, H / 2, .08, 'thin')]; m.info = dict(eaves=H, ridge=H + .15, top=H)


# ---- out of the workshop
def warp(m, P, d):
    """age: a ridge that sags, a corner that has gone down, a lean, a belly in the wall"""
    if d.get('sagless') or d['role'] == 'fence': return P
    i = m.info; x, y, z = P.T.copy(); hx, hz = m.box[0][3], m.box[0][5]; f = lambda a, h: np.clip(1 - (a / h) ** 2, 0, 1); tall = step(i['top'] * .75, i['ridge'], y); l = d.get('lean', (0, 0)); up = np.maximum(y, 0); b = d.get('bulge', .015) * f(y - 1.4, 1.5)
    y2 = y - d.get('ridge_sag', 0) * f(z, hz * 1.12) * tall - d.get('settle', 0) * np.clip(.5 + .5 * x / hx, 0, 1.1) * np.clip(.5 - .5 * z / hz, 0, 1.1) * step(0, .5, y)
    return np.stack([x + l[0] * up + np.sign(x) * b * f(z, hz) * (np.abs(x) > hx * .8), y2, z + l[1] * up + np.sign(z) * b * f(x, hx) * (np.abs(z) > hz * .8)], 1)


def bake(parts, rays=64, reach=1.7, lift=.018):
    """how much of the sky a corner sees, straight into the colours"""
    from embreex import rtcore_scene as rs
    from embreex.mesh_construction import TriangleMesh
    tri = np.concatenate([p['pos'][p['ix']] for n, p in parts.items() if n != 'fringe'] + [A([[-40, 0, -40], [40, 0, 40], [40, 0, -40]], [[-40, 0, -40], [-40, 0, 40], [40, 0, 40]])]).astype(np.float32); sc = rs.EmbreeScene(); keep = TriangleMesh(sc, tri)
    i = np.arange(rays) + .5; ph = i * np.pi * (1 + 5 ** .5); r = np.sqrt(i / rays); loc = np.stack([r * np.cos(ph), r * np.sin(ph), np.sqrt(1 - i / rays)], 1)
    for n, p in parts.items():
        N = unit(p['nor']); t = unit(np.cross(N, np.where(np.abs(N[:, 1:2]) < .9, UP, A(1, 0, 0)))); b = np.cross(N, t); D = (loc[None, :, :1] * t[:, None] + loc[None, :, 1:2] * b[:, None] + loc[None, :, 2:] * N[:, None]).reshape(-1, 3).astype(np.float32); O = np.repeat(p['pos'] + N * lift, rays, 0).astype(np.float32)
        d = sc.run(O, D, query='DISTANCE'); hit = np.clip(1 - d / reach, 0, 1) ** .6; hit = hit * np.where(O[:, 1] + D[:, 1] * np.minimum(d, 99) < .02, .55, 1.); o = 1 - hit.reshape(-1, rays).mean(1)
        k = (.30 + .70 * np.clip(o, 0, 1) ** 1.15)[:, None]; p['col'] = np.clip(p['col'] * k ** A(.92, 1., 1.10), .004, 1)


def build(name):
    d = MODELS[name]; out = []; info = dict(role=d['role'], parts=[], far=d.get('far', [60, 250])); tris = []; f = lambda v: round(float(v), 3); t = d.get('turn')
    for l in range(3):
        m = Mesh(l, d['seed']); m.box = []; m.info = {}; d['make'](m); parts = {}
        for part, (P, N, UV, C, F, _) in m.q.items(): parts[part] = dict(pos=warp(m, np.concatenate(P), d), nor=np.concatenate(N), uv=np.concatenate(UV), col=np.concatenate(C).copy(), ix=np.concatenate(F))
        # lift: the sheets of the far levels must not lie in the dark of their own corner boards
        bake(parts, 64 if l == 0 else 96, lift=(.018, .10, .10)[l]); tris.append(sum(len(p['ix']) for p in parts.values())); 'V' in os.environ and print(l, {n: len(p['ix']) for n, p in parts.items()}); parts = {'far': onto(parts)} if l else parts
        for part, p in parts.items():
            if t: R = A([0, 0, 1], [0, 1, 0], [-1, 0, 0]); p['pos'] = p['pos'] @ R; p['nor'] = p['nor'] @ R         # +x comes to +z
            p['nor'] = unit(p['nor']); out.append((f'{name}__{part}__{l}', p)); info['parts'] += [part] * (part not in info['parts'])
        if l == 0:
            al = np.concatenate([p['pos'] for p in parts.values()]); bx = [((-b[2], b[1], b[0], b[5], b[4], b[3], b[6]) if t else b) for b in m.box]; info['boxes'] = [[f(v) for v in b[:6]] + [b[6]] for b in bx]; dr = m.info.get('door', (0, bx[0][5]))
            info.update(foot=getattr(m, 'foot', [f(2 * bx[0][3]), f(2 * bx[0][5])]), size=[f(v) for v in np.ptp(al, axis=0)], eaves=f(m.info['eaves']), ridge=f(m.info['ridge']), door=[f(-dr[1]), f(dr[0])] if t else [f(dr[0]), f(dr[1])]); info.update({k: d[k] for k in ('note', 'length') if k in d})
            if hasattr(m, 'wires'): info['wires'] = m.wires
            if hasattr(m, 'high'): info['high'] = f(m.high)
    info['tris'] = tris; return out, info


def main():
    out = sys.argv[1]; only = sys.argv[2:]; meshes = []; kit = {'materials': {k: {'tint': [1, 1, 1], 'rough': 1.0, 'two_sided': False, 'alpha': False, **v} for k, v in SKINS.items()}, 'models': {}}
    for n in only or MODELS: t = time.time(); a, i = build(n); meshes += a; kit['models'][n] = i; print(f"{n:14s} {i['tris']} foot {i['foot']} eaves {i['eaves']} ridge {i['ridge']} {time.time() - t:.1f}s", flush=True)
    used = {p for i in kit['models'].values() for p in i['parts']}; kit['materials'] = {k: v for k, v in kit['materials'].items() if k in used}
    d = out + ('/one' if only else ''); os.makedirs(d, exist_ok=True); write_glb(d + '/village.glb', meshes); json.dump(kit, open(d + '/kit.json', 'w'), separators=(',', ':')); print('glb', os.path.getsize(d + '/village.glb') // 1000, 'kB')


if __name__ == '__main__': main()
