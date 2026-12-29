"""What stands on a place: farms and gardens, trees, bushes, fences, poles.

    python tools/map/settle.py <folder with the masks of land.py>

Writes place.json: plants {kind: [x, z, height, turn]}, built [model, x, z, turn, scale, sink], horizon [x, y, z, height, kind],
stands [x, y, z, kind, variant, turn, slope along its x, along its z] (whole pieces of far wood, 64 m), beyond [model, x, y, z, turn]
(farms of the far land), the sun and where the tanks may start; kinds.bin, which kinds of ground there are in every 8 m; weeds.bin,
the weeds and the garden beds, by squares of 16 m. How many households and where: the sheets of 1931, 1939 and 1944.
"""
import json, sys
import numpy as np
from scipy import ndimage as nd
from malinava_lines import *

H, S = 1024, 2048
rng = np.random.default_rng(722)


class Place:
    def __init__(s, d):
        z = np.load(d + '/work.npz'); s.crop, s.r, s.which, s.field = z['crop'], z['r'], z['which'], z['field']; s.wood, s.marsh, s.meadow, s.garden = z['wood'], z['marsh'], z['meadow'], z['garden']
        s.h = np.fromfile(d + '/height.f32', 'f4').reshape(S + 1, S + 1); s.far = np.fromfile(d + '/far.f32', 'f4').reshape(513, 513)
        s.plants, s.built, s.weeds = {}, [], []; s.taken = np.zeros((S, S), bool)
    def at(s, m, x, z): return m[min(S - 1, max(0, int(z + H))), min(S - 1, max(0, int(x + H)))]
    def ok(s, x, z, road=2.): return max(abs(x), abs(z)) < H - 4 and s.at(s.r, x, z) > road and not s.at(s.taken, x, z)
    def take(s, x, z, r):
        i, j = int(x + H), int(z + H); r = int(np.ceil(r)); s.taken[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1] = True
    def plant(s, kind, x, z, tall, road=2.5, own=0.):
        if not s.ok(x, z, road): return False
        s.plants.setdefault(kind, []).append([round(x, 2), round(z, 2), round(tall, 2), round(rng.uniform(0, 6.283), 2)])
        if own: s.take(x, z, own)
        return True
    def weed(s, kind, x, z, tall, road=.4):
        if max(abs(x), abs(z)) < H - 4 and s.at(s.r, x, z) > road and not s.at(s.indoors, x, z): s.weeds.append((kind, x, z, tall, rng.uniform(0, 6.283)))
    def build(s, model, x, z, turn, r=0., scale=1., sink=0., road=0.):
        if r and not s.ok(x, z, road): return False
        s.built.append([model, round(x, 2), round(z, 2), round(turn, 4), scale, sink])
        if r: s.take(x, z, r)
        return True


def pick(*a): return a[rng.integers(len(a))]


def fence(p, model, a, b, gap=0.):
    """A run of three-metre stretches from a to b. A stretch has its post at the -x end only: one more closes the run, and stands before every gap."""
    a, b = np.array(a, float), np.array(b, float); L = np.hypot(*(b - a)); n = int(L / 3)
    if n < 1: return
    d = (b - a) / L; turn = np.arctan2(-d[1], d[0]); open_ = False
    for i in range(n + 1):
        q = a + d * (i + .5) * L / n
        gone = i == n or rng.random() < gap or p.at(p.r, *q) < 3.2 or p.at(p.taken, *q)
        if not gone: p.build(model, q[0], q[1], turn, scale=round(L / n / 3, 3))
        elif open_: q = a + d * i * L / n; p.build(model[:-2] + '_end' + model[-2:], q[0], q[1], turn)
        open_ = not gone


FARMHOUSE = {}          # what the last yards on either side of the street got: neighbours do not look alike


def house(rich, row):
    """A poor man's is small, thatched and bare, a rich one's boarded under iron; most are in between."""
    names = ['house_0', 'house_1', 'house_3', 'house_4'] + (['house_2', 'house_2'] if rich < .45 else []) + (['house_big_0'] if rich > .8 else []); last = FARMHOUSE.setdefault(row, [])
    m = pick(*[n for n in names if n not in last] or names); FARMHOUSE[row] = (last + [m])[-2:]; return m


def yard(p, x, z, f, side, rich, street, row=0):
    """A farmyard: f is the way it faces (towards the road), the house in front, gable to the road and its door to the yard, the rest
    behind it. `side`: which way the yard opens. In the models a house has its door at +x, a shed or a barn at +z."""
    f = np.array(f, float); s = np.array([-f[1], f[0]]) * side; at = lambda a, b: (x + s[0] * a - f[0] * b, z + s[1] * a - f[1] * b)
    turn = np.arctan2(f[0], f[1]); j = lambda v=.05: rng.normal(0, v); inward = turn + (np.pi if side > 0 else 0)          # +x of a model looks into the yard
    m = house(rich, row); p.build(m, *at(-7.4 if m == 'house_big_0' else -7, 0), inward + j(.03), 6)
    if rng.random() < .93:
        m = pick('shed_0', 'shed_0', 'shed_1'); w = turn - pick(0, np.pi / 2) * side + j(); q = at(-6 + j(1), 25 + j(2)); p.build(m, *q, w, 6)
        if m == 'shed_0' and rng.random() < .4: p.build('leanto_0', q[0] - np.sin(w) * 4.3 + np.cos(w) * 3, q[1] - np.cos(w) * 4.3 - np.sin(w) * 3, w + np.pi)
    if rng.random() < .8: p.build('barn_1' if rich > .5 and rng.random() < .5 else 'barn_0', *at(8 + j(1), 19 + j(3)), turn + np.pi / 2 * side + j(), 5)
    if rich > .55: p.build(pick('hay_shed_0', 'hay_shed_0', 'rija_0'), *at(3 + j(2), 46 + j(4)), turn + j(), 9)
    if rng.random() < .85: p.build(pick('bath_0', 'bath_1'), *at(j(6), (72 if street else 40) + rng.uniform(0, 25)), turn + j(.3), 4)
    if rng.random() < (.4 if street else .95): p.build('well_0', *at(3.5 + j(.6), 6 + j(1)), turn - np.pi / 2 + j(.2), 2); p.take(*at(3.5, 9.5), 2)          # the butt of the sweep swings towards the back of the yard
    if rng.random() < .8: p.build('woodpile_0', *at(pick(-2.6, 10.5) + j(.3), rng.uniform(5, 14)), turn + np.pi / 2 + j(.05), 1.5)
    if rng.random() < .8: p.build('privy_0', *at(rng.uniform(4, 11), rng.uniform(30, 37)), turn + np.pi / 2 * pick(-1, 1) + j(.1), 1.2)
    if rng.random() < .55: p.build('kennel_0', *at(rng.uniform(-2.4, 0), rng.uniform(-3, 9)), inward - np.pi / 2 + j(.3), 1)
    if rng.random() < .25: p.build('cart_0', *at(rng.uniform(1, 9), rng.uniform(9, 30)), turn + rng.uniform(0, 6.28), 2)
    if rng.random() < .22: p.build('hives_0', *at(rng.uniform(-11, 11), rng.uniform(52, 66)), turn + np.pi + j(.2), 2)
    return at


def village(p, plot, a, b):
    a, b = np.array(a, float), np.array(b, float); d = (b - a) / np.hypot(*(b - a)); n = np.array([-d[1], d[0]]); L = np.hypot(*(b - a)); homes = 0
    for side in (1, -1):
        for i in range(int(L / plot)):
            q = a + d * (i + .5) * plot; e = lambda t, o: tuple(q + d * t + n * side * o)
            if not p.at(p.garden, *e(0, 22)) or min(p.at(np.where(p.which == p.at(p.which, *e(0, 1)), 99, p.r), *e(t, o)) for t in (-9, 0, 9) for o in (14, 24, 36)) < 7: continue
            homes += 1; front = 15.5 + rng.uniform(-1.5, 3); f = tuple(-n * side); at = yard(p, *e(rng.uniform(-1, 1), front + 4), f, pick(1, -1), rng.random(), True, side)
            m = pick('picket_0', 'picket_0', 'poles_0', 'pales_0', 'wattle_0'); gate = m != 'poles_0' and rng.random() < .7; w = 2.1 if gate else 2.8
            fence(p, m, e(-plot / 2, 11.5), e(-w, 11.5), .02); fence(p, m, e(w, 11.5), e(plot / 2, 11.5), .02)
            if gate and p.at(p.r, *e(0, 11.5)) > 3.2: p.build('gate_0', *e(0, 11.5), np.arctan2(-d[1], d[0]) + (np.pi if side > 0 else 0))
            fence(p, 'poles_0', e(-plot / 2, 11.5), e(-plot / 2, rng.uniform(70, 120)), .08)
            for _ in range(rng.integers(3, 9)): p.plant('fruit', *e(rng.uniform(-14, 14), rng.uniform(50, 118)), rng.uniform(3.2, 5.8), own=2)
            for _ in range(rng.poisson(1.1)): p.plant(pick('lime', 'birch', 'maple', 'birch', 'ash'), *e(rng.uniform(-15, 15), pick(12.8, 30, 48, 60) + rng.uniform(0, 3)), rng.uniform(9, 19), own=2)
            for _ in range(rng.poisson(1.6)): p.plant(pick('lilac', 'lilac', 'currant', 'currant', 'raspberry'), *e(rng.uniform(-14, 14), pick(13, 14, 34, 55, 70)), rng.uniform(1.2, 3.2), own=1)
    return homes


def farms(p):
    ways = [np.array(q) for q in ROAD_POINTS]; allp = np.vstack(ways); rich = 0
    for x, z in FARMS:
        if max(abs(x), abs(z)) > H - 45: continue
        k = np.argmin(np.hypot(*(allp - (x, z)).T)); f = allp[k] - (x, z); far = np.hypot(*f); f = f / max(far, 1); 
        if far > 120: t = rng.uniform(0, 6.28); f = np.array([np.cos(t), np.sin(t)])
        if far < 24: x, z = np.array([x, z]) - f * (24 - far)
        w = rng.random() * .6 + .4; at = yard(p, x, z, f, pick(1, -1), w, False)
        for _ in range(rng.integers(2, 7)): p.plant(pick('lime', 'birch', 'maple', 'oak', 'ash', 'birch', 'spruce'), *at(*(rng.choice([-1, 1]) * rng.uniform(15, 24), rng.uniform(-8, 45))), rng.uniform(11, 22), own=2)
        u, v = pick(-1, 1) * 26, rng.uniform(5, 25)
        for i in range(rng.integers(4, 14)): p.plant('fruit', *at(u + (i % 3) * 5.5 * np.sign(u) + rng.normal(0, .5), v + (i // 3) * 5.5 + rng.normal(0, .5)), rng.uniform(3.2, 5.6), own=2)
        for _ in range(rng.poisson(2.5)): p.plant(pick('lilac', 'currant', 'raspberry', 'lilac'), *at(rng.uniform(-16, 16), rng.uniform(-9, 40)), rng.uniform(1.2, 3.2), own=1)
        if rng.random() < .55: p.plant('haystack', *at(pick(-1, 1) * rng.uniform(18, 27), rng.uniform(34, 52)), rng.uniform(4, 4.5), 4, 4)
        fence(p, 'poles_0', at(-17, -9), at(17, -9), .15); fence(p, 'poles_0', at(-17, -9), at(-17, 34), .12); fence(p, 'poles_0', at(17, -9), at(17, 34), .2)


def signs(p, R):
    """The name at both ends of the village, the Germans' arrows at the fork, a cross where the ways part, milk stands by the farm ways."""
    homes = [b for b in p.built if b[0].startswith('house') and p.at(p.r, b[1], b[2]) < 40]; ends = [min(homes, key=lambda b: b[2])[1:3], max(homes, key=lambda b: b[2])[1:3]]; ends[0][1] -= 25; ends[1][1] += 25
    s = along(R['highway'], 2., 6.2); t = along(R['highway'], 2., -6.2)
    for (x, z), sheet, face in ((ends[0], s, 1), (ends[1], t, -1)):          # each looks at who comes from outside
        k = np.argmin(np.hypot(sheet[:, 0] - x, sheet[:, 1] - z)); go = np.array([np.sin(sheet[k, 2]), np.cos(sheet[k, 2])]); go = go if (go[1] < 0) == (face > 0) else -go
        p.build('sign_0', sheet[k, 0], sheet[k, 1], np.arctan2(go[0], go[1]))
    k = np.argmin(np.hypot(s[:, 0] + 99, s[:, 1] + 62)); go = np.array([np.sin(s[k, 2]), np.cos(s[k, 2])]); go = go if go[1] > 0 else -go          # Duenaburg lies to the south
    p.build('sign_1', s[k, 0], s[k, 1], np.arctan2(-go[1], go[0])); p.build('cross_0', -118., -84., .9)
    ways = np.vstack([along(R[k], 3., 4.) for k in R if k != 'highway'])
    for x, z in FARMS:
        k = np.argmin(np.hypot(ways[:, 0] - x, ways[:, 1] - z))
        if np.hypot(ways[k, 0] - x, ways[k, 1] - z) < 60 and rng.random() < .4: p.build('milkstand_0', ways[k, 0], ways[k, 1], ways[k, 2] + np.pi / 2, 1, road=1.)


def along(q, step, off, start=0.):
    q = np.array(q, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; s = np.arange(start, d[-1], step); x, z = np.interp(s, d, q[:, 0]), np.interp(s, d, q[:, 1])
    gx, gz = np.gradient(x), np.gradient(z); L = np.hypot(gx, gz); return np.c_[x - gz / L * off, z + gx / L * off, np.arctan2(gx / L, gz / L)]


def waysides(p, R):
    # the Soviet sheet of 1931 draws the rows of trees along the highway, and draws none here
    for x, z, t in along(R['highway'], 48., 10.2): p.build('pole_0', x, z, t + np.pi / 2, .6)          # in the order of the wires
    for k, (c, w, _) in ROADS.items():
        if c == 'highway': continue
        for off in (w / 2 + 2.6, -w / 2 - 2.6):
            for x, z, t in along(R[k], 7., off, rng.uniform(0, 7)):
                v = rng.random()
                if v < .05: p.plant(pick('birch', 'lime', 'aspen', 'ash'), x, z, rng.uniform(8, 17), w / 2 + 1.2, 1)
                elif v < .14: p.plant(pick('sallow', 'bush', 'thicket'), x, z, rng.uniform(1.2, 2.8), w / 2 + 1.4, 1)


def wild(p):
    """The wood, the marshes with their willows, and what stands lonely on the balks."""
    z, x = np.mgrid[0:S, 0:S]; spots = lambda step: [(i + rng.uniform(0, step) - H, j + rng.uniform(0, step) - H) for i in np.arange(0, S, step) for j in np.arange(0, S, step)]
    into = nd.distance_transform_edt(p.wood)
    n1 = nd.gaussian_filter(rng.normal(0, 1, (S // 8, S // 8)), 5); n1 = np.kron(n1 / n1.std(), np.ones((8, 8)))
    for a, b in spots(4.6):
        if not p.at(p.wood, a, b): continue
        e = p.at(into, a, b); v = p.at(n1, a, b)
        if e < 9 and rng.random() < .4: p.plant(pick('thicket', 'sallow', 'juniper', 'thicket'), a, b, rng.uniform(1.5, 3.5)); continue
        p.plant(pick('pine', 'pine', 'pine', 'spruce', 'birch') if v > .2 else pick('spruce', 'birch', 'aspen', 'spruce', 'alder'), a, b, rng.uniform(13, 21) if e > 8 else rng.uniform(7, 16))
    wet = nd.gaussian_filter(rng.normal(0, 1, (S // 4, S // 4)), 4); wet = np.kron(wet / wet.std(), np.ones((4, 4)))
    for a, b in spots(5.):
        if p.at(p.marsh, a, b) and not p.at(p.wood, a, b):
            v = p.at(wet, a, b)
            if v > .75: p.plant('sallow', a, b, rng.uniform(1.4, 3.4))
            elif v > .45 and rng.random() < .16: p.plant(pick('alder', 'birch', 'alder', 'birch', 'pine'), a, b, rng.uniform(4, 11))
        elif p.at(p.meadow, a, b) and p.at(wet, a, b) > 1.5 and rng.random() < .3: p.plant(pick('sallow', 'sallow', 'alder'), a, b, rng.uniform(1.5, 4))
    e = np.zeros((S, S), bool); f = p.field; e[:, 1:] |= f[:, 1:] != f[:, :-1]; e[1:] |= f[1:] != f[:-1]; e &= ~p.garden & ~p.wood & ~p.marsh; jj, ii = np.nonzero(e)
    for k in rng.choice(len(jj), 520, replace=False):
        a, b = ii[k] - H + .5, jj[k] - H + .5; v = rng.random()
        if v < .28: p.plant(pick('birch', 'birch', 'oak', 'willow', 'aspen'), a, b, rng.uniform(7, 17), 5, 2)
        elif v < .8: p.plant(pick('sallow', 'thicket', 'juniper', 'bush'), a, b, rng.uniform(1, 2.6), 4)


def harvest(p):
    """Haycocks on the mown meadows, clover hung on racks to dry; the first shocks where rye has been cut."""
    for kind, crop, step, low, high in (('haycock', 9, 17., 1.25, 1.43), ('stook', 3, 9., 1.43, 1.64), ('hayrack', 7, 34., 2.3, 2.65)):
        some = p.field % 3 == 0          # not every field of clover has been mown
        for i in np.arange(0, S, step):
            for j in np.arange(0, S, step):
                a, b = i + rng.uniform(-3, 3) - H, j + rng.uniform(-3, 3) - H
                if p.at(p.crop, a, b) == crop and (crop != 7 or p.at(some, a, b)): p.plant(kind, a, b, rng.uniform(low, high), 4)


# height of each when it stands by itself
WILD = dict(nettle=(.7, 1.4), burdock=(.9, 1.6), wormwood=(.7, 1.4), parsley=(.7, 1.2), hogweed=(1., 1.7), thistle=(.7, 1.3), fireweed=(.9, 1.6), plantain=(.15, .4), sunflower=(1.3, 2.1), hemp=(1.5, 2.3), dill=(.7, 1.1),
            cabbage=(.28, .42), beet=(.32, .5), potato=(.45, .65), reed=(1.6, 2.7))


def clump(p, kind, x, z, n, wide, road=.4):
    for _ in range(n): p.weed(kind, x + rng.normal(0, wide), z + rng.normal(0, wide), rng.uniform(*WILD[kind]), road)


def weeds(p, R, models):
    """What nobody sows: nettles along the walls, burdock and wormwood by the fences, parsley and thistles by the ways and on the balks, reed in the wet."""
    p.indoors = np.zeros((S, S), bool); foot = {}
    for m, x, z, t, *_ in p.built:
        k = models.get(m)
        if not k or k['role'] in ('fence', 'pole', 'small') or max(abs(x), abs(z)) > H - 20: continue
        a, b = k['foot'][0] / 2, k['foot'][1] / 2; e, f = np.array([np.cos(t), -np.sin(t)]), np.array([np.sin(t), np.cos(t)]); g = np.mgrid[-a:a + .01:.5, -b:b + .01:.5].reshape(2, -1); q = np.array([[x], [z]]) + e[:, None] * g[0] + f[:, None] * g[1]
        p.indoors[(q[1] + H).astype(int), (q[0] + H).astype(int)] = True; foot[x, z] = (k['role'], a, b, e, f)
    for (x, z), (role, a, b, e, f) in foot.items():
        for _ in range(rng.poisson(1.2 if role == 'house' else 2.6)):
            u, v = (rng.uniform(-a, a), pick(-1, 1) * (b + rng.uniform(.5, 1.))) if rng.random() < a / (a + b) else (pick(-1, 1) * (a + rng.uniform(.5, 1.)), rng.uniform(-b, b))
            if (role == 'house' and u > a) or (role != 'house' and v > b): continue          # not before the door
            q = np.array([x, z]) + e * u + f * v; clump(p, pick('nettle', 'nettle', 'nettle', 'burdock', 'wormwood'), q[0], q[1], rng.integers(3, 14), .55)
    for m, x, z, *_ in p.built:
        k = models.get(m)
        if k and k['role'] == 'fence' and rng.random() < .16: clump(p, pick('nettle', 'nettle', 'burdock', 'parsley', 'wormwood', 'wormwood'), x, z, rng.integers(2, 8), .7)
    for k, (c, w, _) in ROADS.items():
        for side in (1, -1):
            for x, z, t in along(R[k], 5.5, side * (w / 2 + (1.9 if c == 'highway' else 1.1)), rng.uniform(0, 5)):
                v = rng.random()
                if v < .22: clump(p, 'plantain', x, z, rng.integers(2, 7), .7, w / 2 - .2)
                elif v < .52: clump(p, pick('parsley', 'parsley', 'wormwood', 'thistle', 'hogweed'), x, z, rng.integers(1, 5), .9, w / 2 + .5)
    e = np.zeros((S, S), bool); f = p.field; e[:, 1:] |= f[:, 1:] != f[:, :-1]; e[1:] |= f[1:] != f[:-1]; e &= ~p.garden & ~p.wood; jj, ii = np.nonzero(e)
    for k in rng.choice(len(jj), 2600, replace=False): clump(p, pick('thistle', 'wormwood', 'parsley', 'parsley', 'hogweed', 'nettle'), ii[k] - H + .5, jj[k] - H + .5, rng.integers(1, 6), .8)
    jj, ii = np.nonzero((p.crop == 4) & (nd.gaussian_filter(rng.normal(0, 1, (S, S)).astype('f4'), 7) > .05))
    for k in rng.choice(len(jj), 700, replace=False): clump(p, pick('thistle', 'wormwood', 'plantain'), ii[k] - H + .5, jj[k] - H + .5, rng.integers(1, 5), 1.2)
    into = nd.distance_transform_edt(p.wood); jj, ii = np.nonzero((into > 0) & (into < 6))
    for k in rng.choice(len(jj), 500, replace=False): clump(p, pick('fireweed', 'fireweed', 'nettle', 'parsley'), ii[k] - H + .5, jj[k] - H + .5, rng.integers(3, 12), 1.1)
    wet = nd.distance_transform_edt(p.marsh); spot = nd.gaussian_filter(rng.normal(0, 1, (S, S)).astype('f4'), 9); spot /= spot.std(); jj, ii = np.nonzero((wet > 9) & (spot > 1.75) & ~p.wood)
    for k in rng.choice(len(jj), min(len(jj), 14000), replace=False): p.weed('reed', ii[k] - H + rng.random(), jj[k] - H + rng.random(), rng.uniform(1.6, 2.7), 3)


def beds(p, d):
    """The kitchen garden behind every house: beds across it, one sowed with this, the next with that; sunflowers and dill between."""
    from PIL import Image
    b = np.asarray(Image.open(d + '/ground_b.png')); jj, ii = np.nonzero(p.crop == 10); g = {}
    for j, i in zip(jj, ii): g.setdefault((int(p.field[j, i]), b[j, i, 2] / 255 * np.pi), []).append((i - H + .5, j - H + .5))
    for (own, r), at in g.items():
        if len(at) < 30: continue
        at = np.array(at); go, off = np.array([np.cos(r), np.sin(r)]), np.array([-np.sin(r), np.cos(r)]); u, v = at @ go, at @ off; plan = {}
        for k in range(int(np.floor(v.min() / 1.25)), int(np.ceil(v.max() / 1.25)) + 1):
            w = (k + .25) * 1.25; bed = k // int(3 + own % 3); t = u.min() + rng.uniform(0, .4)          # the crest of the ridge the ground shows (ground.gdshader)
            while t < u.max():
                part = int((t - u.min()) // 13); kind = plan.setdefault((bed, part), pick('potato', 'potato', 'potato', 'cabbage', 'cabbage', 'beet', 'beet', 'beet', 'hemp', None, None)); x, z = go * t + off * w
                if p.at(p.crop, x, z) == 10 and p.at(p.field, x, z) == own and kind and rng.random() < .94:
                    kind = kind if rng.random() < .985 else pick('sunflower', 'dill'); p.weed(kind, x + rng.normal(0, .05), z + rng.normal(0, .05), rng.uniform(*WILD[kind]), 1)
                t += dict(cabbage=.62, beet=.34, potato=.42, hemp=.36, dill=.4).get(kind, .5) * rng.uniform(.9, 1.1)


def horizon(p, d):
    """The woods beyond. Near the map every tree by itself; farther off whole pieces of 64 m, and their edges along the rim."""
    from PIL import Image
    from skimage.measure import find_contours
    c = np.asarray(Image.open(d + '/far_cover.png')); wood = c[..., 0] > 128; out, stands = [], []; F = lambda x, z: nd.map_coordinates(p.far, [[(z + 4096) / 16], [(x + 4096) / 16]], order=1, mode='nearest')[0].item()
    n1 = nd.gaussian_filter(rng.normal(0, 1, (1024, 1024)), 12); n1 /= n1.std(); far = lambda x, z: max(abs(x), abs(z)); done = np.zeros((1024, 1024), bool); STRIP = H + 420
    kind = lambda v: 'sprucewood' if v > .45 else 'mixedwood' if v > -.6 else 'birchwood'
    def piece(x, z, k, v, t):
        e, f = np.array([np.cos(t), -np.sin(t)]), np.array([np.sin(t), np.cos(t)]); q = lambda a, b: F(x + e[0] * a + f[0] * b, z + e[1] * a + f[1] * b); sx, sz = (q(28, 0) - q(-28, 0)) / 56, (q(0, 28) - q(0, -28)) / 56
        stands.append([round(x, 1), round(q(0, 0) - .6, 1), round(z, 1), k, v, round(t, 3), round(sx, 3), round(sz, 3)])
    for i in range(0, 1024, 8):
        for j in range(0, 1024, 8):
            x, z = j * 8 + 32 - 4096, i * 8 + 32 - 4096
            if far(x, z) < STRIP + 32 or wood[i:i + 8, j:j + 8].mean() < .72: continue
            piece(x, z, kind(n1[i + 4, j + 4]), int(rng.integers(2)), rng.integers(4) * np.pi / 2); done[i:i + 8, j:j + 8] = True
    for q in find_contours(np.pad(nd.gaussian_filter(wood.astype(float), 1.1), 0), .5):
        q = q[:, ::-1] * 8 + 4 - 4096; L = np.r_[0, np.cumsum(np.hypot(*np.diff(q, axis=0).T))]; n = max(1, round(L[-1] / 58))
        if L[-1] < 40: continue
        for m in range(n):
            a, b = (np.array([np.interp(w, L, q[:, 0]), np.interp(w, L, q[:, 1])]) for w in (L[-1] * m / n, L[-1] * (m + 1) / n)); mid = (a + b) / 2; t = b - a; l = np.hypot(*t)
            if far(*mid) < STRIP or far(*mid) > 4050 or l < 16: continue
            o = np.array([t[1], -t[0]]) / l; g = lambda s: wood[min(1023, max(0, int((mid[1] + o[1] * s + 4096) / 8))), min(1023, max(0, int((mid[0] + o[0] * s + 4096) / 8)))]
            if g(14) and not g(-14): o = -o
            piece(*mid, kind(n1[min(1023, int((mid[1] + 4096) / 8)), min(1023, int((mid[0] + 4096) / 8))]), int(rng.integers(2, 4)), np.arctan2(-o[0], -o[1]))          # its -z looks out of the wood
            for s in range(2, 15, 4):
                for w in np.arange(-28, 29, 6): u = mid - o * s + t / l * w; done[min(1023, max(0, int((u[1] + 4096) / 8))), min(1023, max(0, int((u[0] + 4096) / 8)))] = True
    left = wood & ~done
    for step, m, a0, b0 in ((5.6, wood, H + 5, STRIP), (11., left, STRIP, 4090)):
        for i in np.arange(0, 8180, step):
            for j in np.arange(0, 8180, step):
                x, z = i + rng.uniform(0, step) - 4096, j + rng.uniform(0, step) - 4096; a, b = min(1023, int((z + 4096) / 8)), min(1023, int((x + 4096) / 8))
                if not m[a, b] or not a0 < far(x, z) < b0: continue
                v = n1[a, b] + rng.normal(0, .5); rim = not wood[max(0, a - 1):a + 2, max(0, b - 1):b + 2].all(); k = ('sallow' if rng.random() < .5 else 'sprucelet') if rim and rng.random() < .35 else 'pine' if v > .9 else 'spruce' if v > -.2 else 'birch' if v > -1.1 else 'aspen'
                out.append([round(x, 1), round(F(x, z) - .4, 1), round(z, 1), round({'sallow': rng.uniform(2, 5), 'sprucelet': rng.uniform(2, 6.5)}.get(k, rng.uniform(15, 24) * (.8 if rim else 1)), 1), k])
    return out, stands


def beyond(p, d):
    """The farms of the far land, out of the gardens the sheets show there: a house, a shed and a barn to each."""
    from PIL import Image
    from scipy.spatial import cKDTree
    g = np.asarray(Image.open(d + '/far_cover.png'))[..., 3] > 128; at, n = nd.label(g); out, trees = [], []; y = lambda x, z: float(p.far[int(round((z + 4096) / 16)), int(round((x + 4096) / 16))])
    for k, s in enumerate(nd.find_objects(at), 1):
        c = np.argwhere(at[s] == k) + (s[0].start, s[1].start); many = max(1, round(len(c) / 85)); yards = []
        for q in c[rng.permutation(len(c))]:
            if len(yards) < many and all(np.hypot(*(q - o)) > 5.5 for o in yards): yards.append(q)
        for q in yards:
            x, z = q[1] * 8 + 4 - 4096, q[0] * 8 + 4 - 4096; t = rng.uniform(0, 6.283); f = np.array([np.sin(t), np.cos(t)]); e = np.array([-f[1], f[0]])
            if max(abs(x), abs(z)) < H + 30 or max(abs(x), abs(z)) > 4040: continue
            for m, a, b, u in ((pick('house_0', 'house_1', 'house_3', 'house_4'), -7, 0, 0), (pick('shed_0', 'shed_0', 'hay_shed_0'), -6, 26, np.pi / 2), ('barn_0', 9, 20, 0)):
                w = (x + e[0] * a - f[0] * b, z + e[1] * a - f[1] * b); out.append([m, round(w[0], 1), round(y(*w) - .3, 1), round(w[1], 1), round(t + u, 2)])
            for _ in range(rng.integers(2, 7)):
                w = (x + rng.normal(0, 20), z + rng.normal(0, 20))
                if max(abs(w[0]), abs(w[1])) > H + 6: trees.append([round(w[0], 1), round(y(*w) - .5, 1), round(w[1], 1), round(rng.uniform(9, 18), 1), pick('birch', 'lime', 'maple', 'ash', 'oak')])
    # the Old Believers' prayer house of Bondariski stood on the rise to the north-east (56.00726 N 26.71565 E): seen from the northern end
    out.append(['prayer_0', 1390., round(y(1390, -1854) - .3, 1), -1854., -np.pi / 2]); return out, trees


# where two sides may come upon each other in a fight without a story: x, z of one and of the other
STARTS = [[-650, 890, -60, 430], [-790, -210, -330, 30], [690, -230, 95, 160], [430, -900, 190, -290], [660, 690, 60, 480], [-560, -760, -300, -170]]


STANDS_IN = {'house_big': 'house_0', 'hay_shed': 'shed_0', 'rija': 'shed_0', 'wattle': 'poles_0', 'church': 'church_1'}


def church(p, x, z, turn):
    """Orthodox, of St Elijah: built anew in 1942, gone since the fifties. A fence of stone posts and poles round it."""
    p.build('church_1', x, z, turn, 14); f = np.array([np.sin(turn), np.cos(turn)]); e = np.array([f[1], -f[0]]); c = [np.array([x, z]) + e * a + f * b for a, b in ((-17, -20), (17, -20), (17, 23), (-17, 23))]
    for a, b in zip(c, c[1:] + c[:1]): fence(p, 'churchpost_0', a, b, .04)
    for a, b in ((-14.5, -17), (-14.5, 1), (-14, 20), (14, 20), (1, 20.5)): p.plant(pick('lime', 'birch', 'lime', 'maple'), *(np.array([x, z]) + e * a + f * b), rng.uniform(12, 20), 1)          # open towards the highway


def pack(p, d, kit):
    """Weeds and beds by squares of 16 m: how many before each square (int32), then x, z, height, turn, 8 * kind + variant (float32)."""
    from PIL import Image
    k = np.asarray(Image.open(d + '/ground_b.png'))[..., 0] / 12 + .5; k = 1 << k.astype('i4'); k = np.bitwise_or.reduce(np.bitwise_or.reduce(k.reshape(S // 8, 8, S // 8, 8), axis=3), axis=1); k.astype('i4').tofile(d + '/kinds.bin')
    names = sorted({w[0] for w in p.weeds}); q = np.array([[x, z, h, t, names.index(k) * 8 + rng.integers(kit[k]['many'])] for k, x, z, h, t in p.weeds], 'f4'); n = S // 16
    c = ((q[:, 1] + H) // 16).astype(int).clip(0, n - 1) * n + ((q[:, 0] + H) // 16).astype(int).clip(0, n - 1); o = np.lexsort((q[:, 4], c)); first = np.r_[0, np.cumsum(np.bincount(c, minlength=n * n))].astype('i4')
    with open(d + '/weeds.bin', 'wb') as f: f.write(first.tobytes()); f.write(q[o].tobytes())
    print('weeds', {k: int((q[:, 4] // 8 == i).sum()) for i, k in enumerate(names)}); return names


if __name__ == '__main__':
    d = sys.argv[1]; p = Place(d); R = json.load(open(sys.argv[2])); axis = json.load(open(d + '/axis.json')); kit = json.load(open(sys.argv[3])); models = json.load(open(sys.argv[4]))['models'] if len(sys.argv) > 4 else {}
    ROAD_POINTS = list(R.values())
    church(p, -172, -118, -np.pi / 2)          # the altar looks east
    n = village(p, axis['plot'], *axis['axis']); farms(p); signs(p, R); waysides(p, R); wild(p); harvest(p); far, stands = horizon(p, d); weeds(p, R, models); beds(p, d)
    built = [[m] + b[1:] for b in p.built if (m := b[0] if b[0] in models else next((o for o in (b[0][:-1] + '0', STANDS_IN.get(b[0].rsplit('_', 1)[0])) if o in models), None))]
    farmland, more = beyond(p, d); far += more; farmland = [b for b in farmland if b[0] in models]
    json.dump(dict(name='Малинава', date='22.07.1944', sun=dict(azimuth=196, height=53), starts=STARTS, plants=p.plants, weeds=pack(p, d, kit), built=built, horizon=far, stands=stands, beyond=farmland), open(d + '/place.json', 'w'), separators=(',', ':'))
    print('households in the street', n, 'farms', len(FARMS), 'buildings and things', len(p.built), 'placed', len(built), 'beyond', len(farmland)); print({k: len(v) for k, v in p.plants.items()}, 'far', len(far), 'pieces of wood', len(stands))
