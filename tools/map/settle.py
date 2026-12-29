"""What stands on a place: farms and gardens, trees, bushes, fences, poles.

    python tools/map/settle.py <folder with the masks of land.py>

Writes place.json: plants {kind: [x, z, height, turn]}, built [model, x, z, turn, scale, sink], horizon [x, y, z, height, kind],
beyond [model, x, y, z, turn] (farms of the far land), the sun and where the tanks may start. How many households and where: the sheets of 1931, 1939 and 1944.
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
        s.plants, s.built = {}, []; s.taken = np.zeros((S, S), bool)
    def at(s, m, x, z): return m[min(S - 1, max(0, int(z + H))), min(S - 1, max(0, int(x + H)))]
    def ok(s, x, z, road=2.): return max(abs(x), abs(z)) < H - 4 and s.at(s.r, x, z) > road and not s.at(s.taken, x, z)
    def take(s, x, z, r):
        i, j = int(x + H), int(z + H); r = int(np.ceil(r)); s.taken[max(0, j - r):j + r + 1, max(0, i - r):i + r + 1] = True
    def plant(s, kind, x, z, tall, road=2.5, own=0.):
        if not s.ok(x, z, road): return False
        s.plants.setdefault(kind, []).append([round(x, 2), round(z, 2), round(tall, 2), round(rng.uniform(0, 6.283), 2)])
        if own: s.take(x, z, own)
        return True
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
                elif v < .14: p.plant(pick('willow_bush', 'bush', 'scrub'), x, z, rng.uniform(1.2, 2.8), w / 2 + 1.4, 1)


def wild(p):
    """The wood, the marshes with their willows, and what stands lonely on the balks."""
    z, x = np.mgrid[0:S, 0:S]; spots = lambda step: [(i + rng.uniform(0, step) - H, j + rng.uniform(0, step) - H) for i in np.arange(0, S, step) for j in np.arange(0, S, step)]
    into = nd.distance_transform_edt(p.wood)
    n1 = nd.gaussian_filter(rng.normal(0, 1, (S // 8, S // 8)), 5); n1 = np.kron(n1 / n1.std(), np.ones((8, 8)))
    for a, b in spots(4.6):
        if not p.at(p.wood, a, b): continue
        e = p.at(into, a, b); v = p.at(n1, a, b)
        if e < 9 and rng.random() < .4: p.plant(pick('scrub', 'willow_bush', 'juniper', 'scrub'), a, b, rng.uniform(1.5, 3.5)); continue
        p.plant(pick('pine', 'pine', 'pine', 'spruce', 'birch') if v > .2 else pick('spruce', 'birch', 'aspen', 'spruce', 'alder'), a, b, rng.uniform(13, 21) if e > 8 else rng.uniform(7, 16))
    wet = nd.gaussian_filter(rng.normal(0, 1, (S // 4, S // 4)), 4); wet = np.kron(wet / wet.std(), np.ones((4, 4)))
    for a, b in spots(5.):
        if p.at(p.marsh, a, b) and not p.at(p.wood, a, b):
            v = p.at(wet, a, b)
            if v > .75: p.plant('willow_bush', a, b, rng.uniform(1.4, 3.4))
            elif v > .45 and rng.random() < .16: p.plant(pick('alder', 'birch', 'alder', 'birch', 'pine'), a, b, rng.uniform(4, 11))
        elif p.at(p.meadow, a, b) and p.at(wet, a, b) > 1.5 and rng.random() < .3: p.plant(pick('willow_bush', 'willow_bush', 'alder'), a, b, rng.uniform(1.5, 4))
    e = np.zeros((S, S), bool); f = p.field; e[:, 1:] |= f[:, 1:] != f[:, :-1]; e[1:] |= f[1:] != f[:-1]; e &= ~p.garden & ~p.wood & ~p.marsh; jj, ii = np.nonzero(e)
    for k in rng.choice(len(jj), 520, replace=False):
        a, b = ii[k] - H + .5, jj[k] - H + .5; v = rng.random()
        if v < .28: p.plant(pick('birch', 'birch', 'oak', 'willow', 'aspen'), a, b, rng.uniform(7, 17), 5, 2)
        elif v < .8: p.plant(pick('willow_bush', 'scrub', 'juniper', 'bush'), a, b, rng.uniform(1, 2.6), 4)


def harvest(p):
    """Haycocks on the mown meadows; the first shocks where rye has been cut."""
    for kind, crop, step in (('haycock', 9, 17.), ('stook', 3, 9.)):
        for i in np.arange(0, S, step):
            for j in np.arange(0, S, step):
                a, b = i + rng.uniform(-3, 3) - H, j + rng.uniform(-3, 3) - H
                if p.at(p.crop, a, b) == crop and p.at(nd_parts, a, b): p.plant(kind, a, b, rng.uniform(1.3, 2.0) if kind == 'haycock' else 1.5, 4)


def horizon(p, d):
    from PIL import Image
    c = np.asarray(Image.open(d + '/far_cover.png')); wood = c[..., 0] > 128; rim = wood & ~nd.binary_erosion(wood, iterations=2); out = []
    n1 = nd.gaussian_filter(rng.normal(0, 1, (1024, 1024)), 12); n1 /= n1.std(); y = lambda x, z: float(p.far[int(round((z + 4096) / 16)), int(round((x + 4096) / 16))])
    for step, m in ((26, wood & ~rim), (13, rim)):
        for i in np.arange(0, 8180, step):
            for j in np.arange(0, 8180, step):
                x, z = i + rng.uniform(0, step), j + rng.uniform(0, step); a, b = int(z / 8), int(x / 8); x -= 4096; z -= 4096
                if a > 1023 or b > 1023 or not m[a, b] or max(abs(x), abs(z)) < H + 6 or max(abs(x), abs(z)) > 4090: continue
                v = n1[a, b] + rng.normal(0, .5); out.append([round(x, 1), round(y(x, z) - .5, 1), round(z, 1), round(rng.uniform(14, 22) * (1.25 if step > 20 else 1), 1), 'pine' if v > .8 else 'spruce' if v > -.2 else 'birch' if v > -1.1 else 'aspen'])
    return out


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


def swap(kind, have):
    """Until every kind is grown, the nearest one that is there stands in for it."""
    if kind in have: return kind
    return {'spruce': 'poplar', 'pine': 'poplar', 'birch': 'poplar', 'aspen': 'poplar', 'alder': 'poplar', 'lime': 'oak', 'maple': 'oak', 'ash': 'oak', 'willow': 'oak'}.get(kind, None if kind in ('haycock', 'stook') else 'bush')


if __name__ == '__main__':
    d = sys.argv[1]; p = Place(d); R = json.load(open(sys.argv[2])); axis = json.load(open(d + '/axis.json')); kit = json.load(open(sys.argv[3])); models = json.load(open(sys.argv[4]))['models'] if len(sys.argv) > 4 else {}
    ROAD_POINTS = list(R.values()); nd_parts = np.ones((S, S), bool)
    church(p, -172, -118, -np.pi / 2)          # the altar looks east
    n = village(p, axis['plot'], *axis['axis']); farms(p); signs(p, R); waysides(p, R); wild(p); harvest(p); far = horizon(p, d)
    plants = {}
    for k, v in p.plants.items():
        w = swap(k, kit)
        if w: plants.setdefault(w, []).extend(v)
    built = [[m] + b[1:] for b in p.built if (m := b[0] if b[0] in models else next((o for o in (b[0][:-1] + '0', STANDS_IN.get(b[0].rsplit('_', 1)[0])) if o in models), None))]
    farmland, more = beyond(p, d); far += more; farmland = [b for b in farmland if b[0] in models]
    far = [q[:4] + [swap(q[4], kit)] for q in far]
    json.dump(dict(name='Малинава', date='22.07.1944', sun=dict(azimuth=196, height=53), starts=STARTS, plants=plants, built=built, horizon=far, beyond=farmland), open(d + '/place.json', 'w'), separators=(',', ':'))
    print('households in the street', n, 'farms', len(FARMS), 'buildings and things', len(p.built), 'placed', len(built), 'beyond', len(farmland)); print({k: len(v) for k, v in p.plants.items()}, 'far', len(far))
