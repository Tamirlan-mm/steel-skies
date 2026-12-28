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
flat = lambda v: np.vstack(v).round(5).ravel().tolist()
json.dump({'bay bay_in lids': {str(k): flat(v) for k, v in out.items()}, 'turin turret_in seat': {'1': flat(seat)}, 'turin platform hatch': {'1': flat(hatch)}, 'front front_in given': {'1': flat(given)}}, open(sys.argv[2], 'w'))
