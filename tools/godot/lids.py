"""Which corner of the Tiger's stowage belongs to which cover. The covers of the racks and
the lids of the four side boxes are part of one big mesh, and so are his seat, the hatch in the turret floor and the
rounds beside the driver; this finds them as joined pieces and writes their corners' places, for lids.gd to turn into
a table by corner number.
usage: python3 -I tools/godot/lids.py godot/assets/tiger <out.json>"""
import json, struct, sys
import numpy as np

CT = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


def pieces(path, node, keep):
    """places of the corners of every joined piece of one mesh; keep(P) says where to look"""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; g = json.loads(b[20:20 + n]); raw = b[28 + n:]

    def acc(i):
        a = g['accessors'][i]; v = g['bufferViews'][a['bufferView']]; t = np.dtype(CT[a['componentType']]); c = {'SCALAR': 1, 'VEC3': 3}[a['type']]
        st = v.get('byteStride') or t.itemsize * c; o = v.get('byteOffset', 0) + a.get('byteOffset', 0)
        r = np.frombuffer(raw, np.uint8, count=st * (a['count'] - 1) + t.itemsize * c, offset=o)
        return np.lib.stride_tricks.as_strided(r, (a['count'], t.itemsize * c), (st, 1)).copy().view(t).reshape(a['count'], c)

    pr = g['meshes'][next(x['mesh'] for x in g['nodes'] if x.get('name') == node)]['primitives'][0]
    P = acc(pr['attributes']['POSITION']); I = acc(pr['indices']).reshape(-1, 3).astype(np.int64)
    U, inv = np.unique(np.round(P, 5), axis=0, return_inverse=True); T = inv.ravel()[I]; T = T[keep(P)[I].any(1)]
    lab = np.arange(len(U))
    while True:                                   # the smallest number in reach spreads over every joined piece
        m = lab[T].min(1); new = lab.copy()
        for k in range(3): np.minimum.at(new, T[:, k], m)
        new = new[new]
        if (new == lab).all(): break
        lab = new
    used = np.zeros(len(U), bool); used[T.ravel()] = True
    order = np.argsort(lab, kind='stable'); s = lab[order]; cut = np.flatnonzero(np.r_[True, s[1:] != s[:-1]])
    return [U[order[a:e]] for a, e in zip(cut, np.r_[cut[1:], len(s)]) if used[order[a]]]


out = {}; seen = []
floor = lambda f: float(np.interp(f, [-2.34, -.718, .324, 1.442, 2.492], [1.147, 1.201, 1.236, 1.312, 1.382]))
RACK = {'rf': (.423, 1.22), 'rr': (-.5, .297)}
for q in pieces(sys.argv[1] + '/bay.glb', 'bay_in', lambda P: (P[:, 0] < -.70) & (P[:, 1] > .7)):
    lo, hi = q.min(0), q.max(0); mid = (lo + hi) / 2; who = 0
    for j, (f0, f1) in enumerate(RACK.values()):
        zs = max(floor(f0), floor(f1)) + .022; h = (1.788 - zs) / 4
        if lo[0] > -.985 and hi[0] < -.955 and lo[2] > f0 - .004 and hi[2] < f1 + .004 and lo[1] > zs - .006 and hi[1] < 1.7925:
            who = 1 + 4 * j + min(3, max(0, int((mid[1] - zs + .006) / h)))
    for j, (f0, f1, top) in enumerate(((.385, 1.326, 1.230), (-.664, .306, 1.190))):
        if lo[0] > -.906 and hi[0] < -.733 and lo[2] > f0 and hi[2] < f1 and lo[1] > top - .030 and hi[1] < top + .012 and hi[1] > top - .0045:
            who = 9 + j
        if lo[0] > -.906 and f0 < lo[2] and hi[2] < f1 and hi[2] - lo[2] > .8 and lo[1] > top - .042 and hi[1] < top + .012: who = 9 + j      # the lip along the edge
    if who:
        out.setdefault(who, []).append(q); seen.append((who, len(q), lo.round(4).tolist(), hi.round(4).tolist()))
# the left side: its rack covers stand open in the model, four leaves folded into a stack on the sill
STACK = {'lf': (.423, 1.22, (1.3090, 1.3172, 1.3279, 1.3362)), 'lr': (-.697, .100, (1.2544, 1.2626, 1.2735, 1.2815))}
for q in pieces(sys.argv[1] + '/bay.glb', 'bay_in', lambda P: (P[:, 0] > .70) & (P[:, 1] > 1.1) & (P[:, 1] < 1.4)):
    lo, hi = q.min(0), q.max(0); mid = (lo + hi) / 2; who = 0
    for j, (f0, f1, ys) in enumerate(STACK.values()):
        if lo[0] > .838 and hi[0] < .9885 and lo[2] > f0 - .004 and hi[2] < f1 + .004 and lo[1] > ys[0] - .012 and hi[1] < ys[3] + .022:
            if mid[0] > .972 and mid[1] < ys[0] + .0035: continue        # the hinge at the wall stays
            who = 11 + 4 * j + int(np.argmin([abs(mid[1] - y) for y in ys]))
    for j, (f0, f1, top) in enumerate(((.385, 1.326, 1.230), (-.682, .306, 1.190))):
        if lo[0] > .733 and hi[0] < .906 and lo[2] > f0 and hi[2] < f1 and lo[1] > top - .030 and hi[1] < top + .012 and hi[1] > top - .0045: who = 19 + j
        if hi[0] < .906 and lo[0] > .70 and f0 < lo[2] and hi[2] < f1 and hi[2] - lo[2] > .8 and lo[1] > top - .042 and hi[1] < top + .012: who = 19 + j
    if who:
        out.setdefault(who, []).append(q); seen.append((who, len(q), lo.round(4).tolist(), hi.round(4).tolist()))
# the hatch in the turret floor, on the loader's side: everything west of its hinge line and inside the rim
hatch = []
for q in pieces(sys.argv[1] + '/turin.glb', 'platform', lambda P: P[:, 0] < -.22):
    lo, hi = q.min(0), q.max(0)
    if hi[0] < -.2325 and lo[1] > 1.008 and hi[1] < 1.062 and np.hypot(q[:, 0], q[:, 2] - .282).max() < .6955: hatch.append(q); seen.append((98, len(q), lo.round(4).tolist(), hi.round(4).tolist()))
print('hatch', sum(map(len, hatch)), 'corners in', len(hatch), 'pieces')
# the gunner's pedals on their shaft, set 18 degrees askew: the left one is fast to it and takes the arm of the rod along, the right
# one sits on it by friction, the small one fires the machine gun
E1, E2, AT = np.array([.949, .316]), np.array([-.316, .949]), np.array([.363, .710]); feet = {2: [], 3: [], 4: [], 5: []}
for q in pieces(sys.argv[1] + '/turin.glb', 'platform', lambda P: (np.hypot(P[:, 0] - .363, P[:, 2] - .710) < .33) & (P[:, 1] > 1.2) & (P[:, 1] < 1.35)):
    d = q[:, [0, 2]] - AT; a, b, h = d @ E1, d @ E2, q[:, 1]; box = lambda x0, x1, y0, y1, z0, z1: a.min() > x0 and a.max() < x1 and b.min() > y0 and b.max() < y1 and h.min() > z0 and h.max() < z1
    who = 2 if box(-.013, .130, -.097, .153, 1.244, 1.310) or box(-.208, -.188, .005, .043, 1.215, 1.290) else 3 if box(-.142, -.016, -.082, .130, 1.230, 1.283) else \
        4 if box(-.161, -.068, -.114, .037, 1.220, 1.328) else 5 if box(-.236, -.147, -.268, .036, 1.268, 1.320) else 0
    if who: feet[who].append(q); seen.append((90 + who, len(q), q.min(0).round(4).tolist(), q.max(0).round(4).tolist()))
print('pedals', {k: (len(v), sum(map(len, v))) for k, v in feet.items()}, 'pieces, corners'); assert [len(feet[k]) for k in (2, 3, 4, 5)] == [3, 2, 7, 5]
# the rounds beside the driver: the game draws its own there
given = []
for q in pieces(sys.argv[1] + '/front.glb', 'front_in', lambda P: (P[:, 0] > 1.2) & (P[:, 2] > 1.5) & (P[:, 1] > 1.4)):
    lo, hi = q.min(0), q.max(0)
    for x in (1.296, 1.420):
        for y in (1.542, 1.651):
            if np.hypot(q[:, 0] - x, q[:, 1] - y).max() < .0575 and lo[2] > 1.55 and hi[2] < 2.46 and (hi[0] - lo[0] > .05): given.append(q); seen.append((97, len(q), lo.round(4).tolist(), hi.round(4).tolist()))
print('beside the driver', sum(map(len, given)), 'corners in', len(given), 'pieces')
# the loader's seat hangs on a pipe and swings aside about it
seat = []
for q in pieces(sys.argv[1] + '/turin.glb', 'turret_in', lambda P: (P[:, 0] < -.36) & (P[:, 0] > -.80) & (P[:, 1] > 1.44) & (P[:, 1] < 1.96)):
    lo, hi = q.min(0), q.max(0)
    if lo[1] < 1.44 or lo[2] < .13 or hi[2] > .68 or lo[0] < -.80 or hi[0] > -.36: continue
    if hi[1] < 1.63 or (lo[0] > -.61 and hi[0] < -.55 and lo[1] < 1.52 and hi[1] < 1.97): seat.append(q); seen.append((99, len(q), lo.round(4).tolist(), hi.round(4).tolist()))
print('seat', sum(map(len, seat)), 'corners in', len(seat), 'pieces')
for w in sorted(out): print(w, sum(map(len, out[w])), 'corners in', len(out[w]), 'pieces')
if '-v' in sys.argv:
    for r in sorted(seen, key=lambda r: (r[0], -r[1])): print(*r)
# what the instruments move: the hand of the turret clock, its glass (drawn as a lid over the dial, so the game leaves it out),
# the ring of hours in the cupola with its marks, the recoil slide, the lens of the driver's lamp, and the belt that never moved
near = lambda q, c, d: np.abs((q.min(0) + q.max(0)) / 2 - c).max() < d
inside = sys.argv[1] + '/turin.glb'
some = pieces(inside, 'turret_in', lambda P: (np.abs(P - (.772, 2.05, .867)).max(1) < .07) | ((np.hypot(P[:, 0] - .545, P[:, 2] + .14) < .345) & (np.abs(P[:, 1] - 2.594) < .012)))
hand = [q for q in some if len(q) == 48 and near(q, (.7732, 2.0545, .8686), .002)]
pane = [q for q in some if len(q) == 143 and near(q, (.7717, 2.0468, .8636), .002)]
ring = [q for q in some if len(q) == 1867 or (len(q) < 60 and abs(q[:, 1].mean() - 2.5897) < .0015 and np.ptp(q[:, 1]) < .003 and np.hypot(q[:, 0] - .545, q[:, 2] + .14).max() < .3385)]
tape = pieces(inside, 'gun_in', lambda P: (np.abs(P - (.265, 2.1605, -.251)).max(1) < .02) | (np.abs(P - (-.386, 2.246, 1.0)).max(1) < .075))
slide = [q for q in tape if near(q, (.2645, 2.1605, -.251), .0015) and np.ptp(q[:, 1]) > .004]
belt = [q for q in tape if len(q) in (127, 120) and q[:, 0].max() < -.33]
lens = [q for q in pieces(sys.argv[1] + '/front.glb', 'front_in', lambda P: np.abs(P - (.2406, 1.4305, 2.0732)).max(1) < .02) if len(q) == 154]
# the four pointers of the panel as they were built, standing still for ever: the game has its own
OLD = ((.2193, 1.4513, 2.2428), (.2156, 1.4794, 2.1266), (.2296, 1.4800, 2.0631), (.2342, 1.3779, 2.1527))
still = [q for q in pieces(sys.argv[1] + '/front.glb', 'front_in', lambda P: (np.abs(P - (.222, 1.44, 2.16)) < (.03, .09, .15)).all(1)) if len(q) == 8 and any(near(q, c, .0012) for c in OLD) and np.linalg.norm(np.ptp(q, axis=0)) > .02]
# and the figures the two counters of the speedometer stood on
def on_panel(q):
    n = np.array([.980, .198, .009]); n /= np.linalg.norm(n); y = np.array([-.195, .969, -.150]); y -= n * y.dot(n); y /= np.linalg.norm(y); d = q - (.196, 1.537, 2.364)
    return d @ np.cross(y, n) * 1000, -(d @ y) * 1000, d @ n * 1000
def printed(q):
    u, v, h = on_panel(q); return h.min() > 5.15 and h.max() < 5.35 and (228 < u.min() and u.max() < 248.5 and 17 < v.min() and v.max() < 22 or 233 < u.min() and u.max() < 252 and 42 < v.min() and v.max() < 47)
old = [q for q in pieces(sys.argv[1] + '/front.glb', 'front_in', lambda P: (np.abs(P - (.217, 1.472, 2.131)) < (.02, .03, .03)).all(1)) if printed(q)]
still += old
for k, v, n in (('hand', hand, 1), ('still', still, 12), ('pane', pane, 1), ('ring', ring, 13), ('slide', slide, 2), ('belt', belt, 26), ('lens', lens, 1)):
    print(k, len(v), 'pieces'); assert len(v) == n, (k, len(v), [(len(q), q.mean(0).round(4).tolist()) for q in v][:40])
# what the driver works: the clutch and the brake on their shaft, each with its return spring, the accelerator, the lever for ahead
# and astern (it slides past its letters), and the disc of the Olvar gearbox on which he sets the next gear
def within(q, lo, hi): return (q.min(0) >= lo).all() and (q.max(0) <= hi).all()
AX = np.array([1, .10, -.06]); AX /= np.linalg.norm(AX); HUB = np.array([.2505, 1.2150, 2.300])
def on_disc(q):
    d = q - HUB; h = d @ AX; r = np.linalg.norm(d - np.outer(h, AX), axis=1); return h.min() > -.0125 and h.max() < .0045 and r.max() < .0646
work = {k: [] for k in (3, 4, 5, 7, 8, 9, 10)}
for q in pieces(sys.argv[1] + '/front.glb', 'front_in', lambda P: (P[:, 0] > .17) & (P[:, 0] < .70) & (P[:, 1] > .60) & (P[:, 1] < 1.30) & (P[:, 2] > 2.20)):
    for k, x in ((3, .625), (4, .500)):
        if within(q, (x - .051, .61, 2.41), (x + .051, .91, 2.523)): work[k].append(q)
        if len(q) > 1000 and within(q, (x + .004, .65, 2.45), (x + .031, .705, 2.61)): work[k + 4].append(q)
    if within(q, (.319, .61, 2.36), (.393, .915, 2.482)): work[5].append(q)
    if within(q, (.228, .91, 2.299), (.257, 1.170, 2.346)): work[9].append(q)
    if on_disc(q): work[10].append(q)
print('the driver', {k: (len(v), sum(map(len, v))) for k, v in work.items()}, 'pieces, corners'); assert [len(work[k]) for k in (3, 4, 5, 7, 8, 9)] == [10, 10, 15, 1, 1, 6]
flat = lambda v: np.vstack(v).round(5).ravel().tolist()
json.dump({'bay bay_in lids': {str(k): flat(v) for k, v in out.items()}, 'turin turret_in seat': {'1': flat(seat), '2': flat(hand), '3': flat(ring), '4': flat(pane)}, 'turin gun_in slide': {'1': flat(slide), '2': flat(belt)}, 'turin platform hatch': {'1': flat(hatch), **{str(k): flat(v) for k, v in feet.items()}}, 'front front_in given': {'1': flat(given), '2': flat(still), '6': flat(lens), **{str(k): flat(v) for k, v in work.items()}}}, open(sys.argv[2], 'w'))
