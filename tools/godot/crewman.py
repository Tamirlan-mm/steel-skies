"""The commander who stands in his cupola, from the hips up: godot/data/man_*.bin.
The body is MakeHuman's base mesh with its male shape (assets CC0 1.0); clothes, headgear and pose are made here:
a German in the black field jacket and field cap with headphones, a Soviet one in overalls and the padded helmet.
No badges of any kind. The pose is that of data/anatomy_*.json (commander_out), so that what is seen is what is hit.
usage: <python with bpy> crewman.py <folder with base.obj, caucasian-male-young.target, universal-male-young-....target, default_weights.mhw> <godot/data> [tiger | t34]"""
import json, math, os, struct, sys
import numpy as np
import bpy, bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SRC, OUT = sys.argv[1:3]

# ---- the body
V, faces, joints, eyes, g = [], [], {}, [], ''
for l in open(f'{SRC}/base.obj'):
    w = l.split()
    if not w: continue
    if w[0] == 'v': V.append([float(x) for x in w[1:4]])
    elif w[0] == 'g': g = w[1]
    elif w[0] == 'f':
        f = [int(x.split('/')[0]) - 1 for x in w[1:]]
        if g == 'body': faces.append(f)
        elif g in ('helper-l-eye', 'helper-r-eye'): eyes.append(f)
        elif g.startswith('joint-'): joints.setdefault(g[6:], set()).update(f)
V = np.array(V)
for t in ('caucasian-male-young', 'universal-male-young-averagemuscle-averageweight'):
    for l in open(f'{SRC}/{t}.target'):
        w = l.split()
        if len(w) == 4 and w[0].isdigit(): V[int(w[0])] += [float(x) for x in w[1:]]
V *= .1
J = {k: V[list(v)].mean(0) for k, v in joints.items()}
W = json.load(open(f'{SRC}/default_weights.mhw'))['weights']


def weight(*names):
    w = np.zeros(len(V))
    for k, q in W.items():
        if any(k.startswith(n) for n in names) and k.endswith(SIDE):
            for i, x in q: w[i] += x
    return np.clip(w, 0, 1)


def turn(a, b):
    """the least turn that brings one way onto the other"""
    q = Vector(a).normalized().rotation_difference(Vector(b).normalized())
    return np.array(q.to_matrix())


def make(tank):
    global SIDE
    P = V.copy()
    pose = json.load(open(f'{OUT}/anatomy_{tank}.json'))['poses']['commander_out']
    part = lambda n: [q for q in pose if q[0] == 'crew_commander_' + n]
    head = np.mean([part('head')[0][3], part('head')[0][4]], 0)
    # the middle of his head on the middle of theirs
    H = V[[i for f in faces for i in f]]; H = H[H[:, 1] > J['head'][1]]
    shift = head - np.array([0, (H[:, 1].max() + J['head'][1]) / 2, (H[:, 2].max() + H[:, 2].min()) / 2])
    for SIDE, s in (('.L', 'l'), ('.R', 'r')):
        sh, el, wr = J[s + '-shoulder'], J[s + '-elbow'], J[s + '-hand']
        a = part('arm_' + s)
        A, B, C = [np.array(x) - shift for x in (a[0][3], a[0][4], a[1][4])]
        # his own bones, along the ways the pose has
        up = weight('upperarm', 'lowerarm', 'wrist', 'finger', 'metacarpal'); low = weight('lowerarm', 'wrist', 'finger', 'metacarpal'); hand = weight('wrist', 'finger', 'metacarpal')
        d1 = B - A; d2 = C - B
        R1 = turn(el - sh, d1); e2 = sh + R1 @ (el - sh)
        R2 = turn(R1 @ (wr - el), d2) @ R1
        w2 = e2 + R2 @ (wr - el)
        flat = d2 / np.linalg.norm(d2); flat = np.array([flat[0] * .6, -.05, flat[2]])
        R3 = turn(R2 @ (wr - el), flat) @ R2
        p1 = sh + (V - sh) @ R1.T; p2 = e2 + (V - el) @ R2.T; p3 = w2 + (V - wr) @ R3.T
        lo = low[:, None]; ha = hand[:, None]
        arm = p1 * (1 - lo) + (p2 * (1 - ha) + p3 * ha) * lo
        P = P * (1 - up[:, None]) + arm * up[:, None]
    P += shift
    base = head[1]
    ok = lambda f: P[f][:, 1].min() > base - .52
    # which part each point belongs to, by the body as it stood
    neck = J['neck'][1] if 'neck' in J else J['head'][1] - .1
    top = H[:, 1].max(); chin = J['jaw'][1] if 'jaw' in J else J['head'][1]
    hands = sum(weight_side('wrist', 'finger', 'metacarpal', side=q) for q in ('.L', '.R'))
    return P, shift, ok, neck, top, hands


def weight_side(*n, side):
    global SIDE
    SIDE = side
    return weight(*n)


def mesh_of(co, fs):
    used = sorted({i for f in fs for i in f}); at = {i: k for k, i in enumerate(used)}
    m = bpy.data.meshes.new('m'); m.from_pydata([co[i] for i in used], [], [[at[i] for i in f] for f in fs]); m.validate()
    return m, np.array(used)


def grown(co, fs, off, iters=1, smooth=0):
    """a garment: those faces, moved out along their normals by off(point as it stood, normal), smoothed"""
    m, used = mesh_of(co, fs); bm = bmesh.new(); bm.from_mesh(m)
    for _ in range(smooth): bmesh.ops.smooth_vert(bm, verts=[v for v in bm.verts if not v.is_boundary], factor=.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    d = [off(used[v.index], v.normal) for v in bm.verts]
    for v, k in zip(bm.verts, d): v.co += v.normal * k
    bm.to_mesh(m); bm.free(); return m


def tube(line, r, n=8, closed=False):
    pts, fs = [], []; line = [np.array(p, float) for p in line]; N = len(line)
    for i, p in enumerate(line):
        d = line[(i + 1) % N if closed else min(i + 1, N - 1)] - line[i - 1 if closed or i else 0]; d /= np.linalg.norm(d) + 1e-9
        u = np.cross(d, [0, 0, 1] if abs(d[2]) < .9 else [1, 0, 0]); u /= np.linalg.norm(u); v = np.cross(d, u)
        rr = r[i] if hasattr(r, '__len__') else r
        pts += [p + (u * math.cos(a) + v * math.sin(a)) * rr for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
    for i in range(N if closed else N - 1):
        k = (i + 1) % N
        fs += [[i * n + j, i * n + (j + 1) % n, k * n + (j + 1) % n, k * n + j] for j in range(n)]
    if not closed: fs += [list(range(n))[::-1], [(N - 1) * n + j for j in range(n)]]
    m = bpy.data.meshes.new('t'); m.from_pydata(pts, [], fs); return m


def disc(c, d, r, h):
    """an ear cup: a low rounded cylinder about c along d"""
    c = np.array(c); d = np.array(d) / np.linalg.norm(d)
    return tube([c + d * x for x in (-h / 2, -h / 2 + h * .1, h / 2 - h * .25, h / 2)], [r * .92, r, r, r * .72], 20)


def subdivided(m, n):
    ob = bpy.data.objects.new('o', m); bpy.context.scene.collection.objects.link(ob)
    if n: ob.modifiers.new('s', 'SUBSURF').levels = n
    e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()); r = bpy.data.meshes.new_from_object(e)
    bpy.data.objects.remove(ob); return r


rng = np.random.default_rng(3)
WAVE = [(rng.normal(size=3) * f, rng.uniform(0, 6.3)) for f in (22, 26, 35, 45, 60, 75)]
def cloth(p, much=1.0):
    """folds: long soft waves"""
    return much * sum(math.sin(float(np.dot(k, p)) + a) / (1 + i * .6) for i, (k, a) in enumerate(WAVE)) * .0022


def build(tank):
    P, shift, ok, neck, top, hands = make(tank)
    o = V                                     # as it stood: the regions are told by it
    fs = [f for f in faces if ok(f)]
    y = o[:, 1]; h = o[y > J['head'][1]]
    hz = (h[:, 2].max() + h[:, 2].min()) / 2; tall = top - J['head'][1]
    rel = lambda i: np.array([o[i, 0], (o[i, 1] - J['head'][1]) / tall, o[i, 2] - hz])     # 0 at the joint of the head .. 1 at the crown
    out = []
    ger = tank == 'tiger'
    collar = neck + .012
    skin = lambda f: all(y[i] > collar - .05 for i in f) or all(hands[i] > .35 for i in f)
    face = [f for f in fs if skin(f)]
    m, used = mesh_of(P, [f for f in face if not all(hands[i] > .35 for i in f)]); out.append((m, 'skin', 0, used))
    m, used = mesh_of(P, [f for f in face if all(hands[i] > .35 for i in f)]); out.append((m, 'skin', 0, used))
    m, used = mesh_of(P, eyes); out.append((m, 'eye', 0, used))
    body = [f for f in fs if all(y[i] < collar + .004 for i in f) and not all(hands[i] > .6 for i in f)]
    def jacket(i, n):
        c = P[i]; near = abs(o[i, 0]) < .17
        return .013 + (.004 if hands[i] < .05 else .002) + cloth(c * 1.0, 1.0 if near else 1.35) + (.004 if y[i] > collar - .035 else 0)
    out.append((grown(P, body, jacket, smooth=3), 'jacket', 1, None))
    # the collar lies over the edge
    nk = np.array([P[i] for f in fs for i in f if collar - .02 < y[i] < collar + .012 and abs(o[i, 0]) < .1])
    cx, cz = nk[:, 0].mean(), nk[:, 2].mean(); rx, rz = np.abs(nk[:, 0] - cx).max(), np.abs(nk[:, 2] - cz).max(); cy = nk[:, 1].mean()
    A = np.linspace(.16 * math.pi, 1.84 * math.pi, 40) + math.pi / 2           # open at the throat (+z)
    pts, q = [], []
    for a in A:
        ux, uz = math.cos(a), math.sin(a); fr = max(0., uz)
        for rad, up in ((1.10, -.012), (1.12, .024 - .012 * fr), (1.17, .030 - .014 * fr), (1.30, .006 - .02 * fr), (1.52 + .12 * fr, -.026 - .035 * fr)):
            pts.append([cx + ux * (rx * rad + .004), cy + up, cz + uz * (rz * rad + .004)])
    n = 5; q = [[i * n + j, i * n + j + 1, (i + 1) * n + j + 1, (i + 1) * n + j] for i in range(len(A) - 1) for j in range(n - 1)]
    m = bpy.data.meshes.new('c'); m.from_pydata(pts, [], q); out.append((m, 'jacket', 1, None))
    # what he has on his head. The skull: a smooth shell about it
    ears = [np.mean([P[i] for f in fs for i in f if J['head'][1] + .25 * tall < y[i] < J['head'][1] + .60 * tall and o[i, 0] * s > np.abs(h[:, 0]).max() - .012], 0) for s in (1, -1)]
    hp = np.array([P[i] for f in fs for i in f if y[i] > J['head'][1] + .55 * tall]); cx, cz = hp[:, 0].mean(), (hp[:, 2].max() + hp[:, 2].min()) / 2
    rx, rz = (hp[:, 0].max() - hp[:, 0].min()) / 2 , (hp[:, 2].max() - hp[:, 2].min()) / 2
    brow = P[:, 1][(np.abs(o[:, 0]) < .02) & (o[:, 2] > hz + .07) & (y > J['head'][1] + .60 * tall) & (y < J['head'][1] + .66 * tall)].mean()
    if ger:
        # the field cap: a band, turned-up flaps in front and behind, a soft crown, a short peak
        N = 48; pts, q = [], []
        prof = [(1.03, -.004), (1.10, -.004), (1.115, .030), (1.10, .046), (1.05, .049), (1.06, .066), (1.03, .088), (.90, .103), (.62, .109), (.25, .108), (.0, .107)]
        for a in np.linspace(0, 2 * math.pi, N, endpoint=False):
            ux, uz = math.cos(a), math.sin(a)
            for j, (rad, up) in enumerate(prof):
                tilt = -.012 * (1 - uz) * (1 if j < 5 else .6) + (.007 * uz if j > 5 else 0) + (.010 * math.exp(-(ux / .35) ** 2) * (1 if uz > 0 else .2) if j in (3, 4) else 0)
                wob = .0025 * math.sin(a * 5 + j) if j > 4 else 0
                pts.append([cx + ux * (rx * rad + .003) + wob, brow + .010 + up + tilt, cz + uz * (rz * rad + .003)])
        n = len(prof); q = [[i * n + j, ((i + 1) % N) * n + j, ((i + 1) % N) * n + j + 1, i * n + j + 1] for i in range(N) for j in range(n - 1)]
        m = bpy.data.meshes.new('k'); m.from_pydata(pts, [], q); out.append((m, 'cap', 1, None))
        pts, q = [], []; K = 17
        for a in np.linspace(.17 * math.pi, .83 * math.pi, K):
            ux, uz = math.cos(a), math.sin(a); s = math.sin((a / math.pi - .17) / .66 * math.pi)
            for r_, up in ((0, 0), (.5, -.007), (1, -.020), (1, -.0235), (.5, -.0105), (0, -.004)):
                pts.append([cx + ux * (rx * 1.09 + .003 + .012 * r_ * s), brow + .010 + up * (.4 + .6 * s) + .007 * uz * 0, cz + uz * (rz * 1.09 + .003) + .058 * r_ * s])
        n = 6; q = [[i * n + j, (i + 1) * n + j, (i + 1) * n + (j + 1) % n, i * n + (j + 1) % n] for i in range(K - 1) for j in range(n)]
        m = bpy.data.meshes.new('p'); m.from_pydata(pts, [], q); out.append((m, 'cap', 1, None))
        arc = [[cx + math.cos(a) * (rx * 1.13 + .016), ears[0][1] + .012 + max(0, math.sin(a)) * (brow + .124 - ears[0][1] - .012), ears[0][2] + .006] for a in np.linspace(0, math.pi, 25)]
        out.append((tube(arc, .0065, 8), 'leather', 0, None))
        for e, s in zip(ears, (1, -1)):
            out.append((disc([cx + s * (rx * 1.02 + .017), e[1], e[2] + .004], [s, 0, 0], .034, .022), 'rubber', 1, None))
            out.append((disc([cx + s * (rx * 1.02 + .031), e[1], e[2] + .004], [s, 0, 0], .024, .010), 'metal', 1, None))
        throat = [[cx + math.cos(a) * (.062), cy + .018 + .012 * math.sin(a), cz - .012 + math.sin(a) * .066] for a in np.linspace(0, 2 * math.pi, 28, endpoint=False)]
        out.append((tube(throat, .006, 6, True), 'leather', 0, None))
    else:
        # the padded helmet: over skull, ears and nape, with three rolls along the crown and one across the brow
        def covered(i):
            x, t, z = rel(i)
            return t > (.68 if z > .05 else .68 - (.05 - z) / .05 * .75 if z > 0 else -.12) and y[i] > J['head'][1] - .035
        sc = [f for f in fs if all(covered(i) for i in f)]
        def pad(i, n):
            x, t, z = rel(i); k = .013
            crown = np.clip((t - .72) / .14, 0, 1)
            k += .016 * crown * max(math.exp(-((x - c) / .013) ** 2) for c in (-.052, 0, .052))
            k += .010 * math.exp(-((t - .74) / .05) ** 2) * np.clip((z - .02) / .04, 0, 1)
            k += .006 * np.clip((.45 - t) / .2, 0, 1)
            return k
        out.append((grown(P, sc, pad, smooth=6), 'canvas', 1, None))
        for e, s in zip(ears, (1, -1)):
            out.append((disc([e[0] + s * .016, e[1] - .004, e[2]], [s, -.08, .05], .043, .026), 'canvas', 1, None))
            out.append((disc([e[0] + s * .031, e[1] - .004, e[2]], [s, -.08, .05], .030, .012), 'leather', 1, None))
        jaw = P[(np.abs(o[:, 0]) < .012) & (y > J['head'][1] - .09) & (o[:, 2] > hz + .035) & (y < J['head'][1] + .1 * tall)]
        low = jaw[jaw[:, 1].argmin()]
        strap = []
        for a in np.linspace(0, math.pi, 21):
            x = math.cos(a); strap.append([cx + x * (abs(ears[0][0] - cx) + .010) * (1 if abs(x) > .7 else .72 + .28 * abs(x) / .7), ears[0][1] - .02 - math.sin(a) * (ears[0][1] - .02 - low[1] + .010), ears[0][2] + .012 + math.sin(a) * (low[2] - ears[0][2] - .035)])
        out.append((tube(strap, .0065, 8), 'leather', 0, None))
        goggles = [[cx + math.cos(a) * (rx + .027), brow + .040 + .004 * math.cos(4 * a), cz + math.sin(a) * (rz + .024)] for a in np.linspace(0, 2 * math.pi, 40, endpoint=False)]
        out.append((tube(goggles, .005, 6, True), 'leather', 0, None))
        for s in (1, -1):
            c = np.array([cx + s * .034, brow + .043, cz + rz + .021]); out.append((disc(c, [s * .35, .25, 1], .030, .016), 'metal', 1, None)); out.append((disc(c + np.array([s * .003, .002, .008]), [s * .35, .25, 1], .0245, .006), 'glass', 1, None))
    return out, P, dict(brow=brow, cx=cx, cz=cz, rz=rz)


# linear colour, roughness
STUFF = {'skin': ((.50, .29, .20), .55), 'eye': ((.62, .58, .52), .15), 'jacket': (None, .9), 'cap': ((.016, .017, .019), .92), 'canvas': ((.020, .021, .024), .85),
         'leather': ((.045, .026, .016), .55), 'rubber': ((.013, .013, .013), .6), 'metal': ((.10, .10, .095), .4), 'glass': ((.03, .035, .035), .08)}
JACKET = {'tiger': (.021, .022, .024), 't34': (.060, .062, .036)}

for tank in [t for t in ('tiger', 't34') if len(sys.argv) < 4 or sys.argv[3] == t]:
    list_, P, at = build(tank)
    pos, nor, col, rough, tri = [], [], [], [], []; n0 = 0
    for m, what, sub, used in list_:
        if used is not None:
            a = m.attributes.new('was', 'FLOAT_VECTOR', 'POINT'); a.data.foreach_set('vector', V[used].astype(np.float32).ravel())
        m = subdivided(m, sub); m.calc_loop_triangles()
        bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); bm.free(); m.calc_loop_triangles()
        c = np.array([v.co for v in m.vertices]); nn = np.array([v.normal for v in m.vertices]); T = np.array([t.vertices for t in m.loop_triangles])
        rgb, ro = STUFF[what]; rgb = np.tile(np.array(rgb or JACKET[tank]), (len(c), 1)); r = np.full(len(c), ro)
        if what == 'skin':
            w = np.zeros(len(c) * 3); m.attributes['was'].data.foreach_get('vector', w); w = w.reshape(-1, 3)
            t = (w[:, 1] - J['head'][1]) / (V[[i for f in faces for i in f]][:, 1].max() - J['head'][1]); z = w[:, 2]; x = np.abs(w[:, 0]); front = z > J['head'][2] + .05
            le = J['l-eye']; mo = V[[i for i in joints.get('mouth', joints['jaw'])]].mean(0)
            brows = np.exp(-(((w[:, 1] - le[1] - .021 + (x - .03) * .12) / .005) ** 2)) * (x > .012) * (x < .056) * front
            socket = np.exp(-(((w[:, 1] - le[1]) / .014) ** 2 + ((x - abs(le[0])) / .02) ** 2)) * front
            beard = np.clip((.30 - t) / .10, 0, 1) * np.clip((z - J['head'][2]) / .05, 0, 1) * (w[:, 1] > J['head'][1] - .06)
            ruddy = np.exp(-(((w[:, 1] - le[1] + .035) / .02) ** 2 + ((x - .042) / .02) ** 2)) * front + np.exp(-(((w[:, 1] - le[1] + .04) / .015) ** 2 + (x / .014) ** 2)) * front
            rgb = rgb * (1 - .72 * brows - .30 * socket)[:, None] * (1 - beard[:, None] * np.array([.42, .30, .20])) * (1 + ruddy[:, None] * np.array([.10, -.12, -.12]))
        if what == 'eye':
            for s in (1, -1):
                k = c[:, 0] * s > at['cx'] * s; q = c[k]; mid = q.mean(0); d = np.hypot(q[:, 0] - mid[0], q[:, 1] - mid[1]) + (q[:, 2] < mid[2]) * 1.0
                rgb[np.flatnonzero(k)[d < .0062]] = (.055, .06, .05); rgb[np.flatnonzero(k)[d < .0028]] = (.004,) * 3
        pos.append(c); nor.append(nn); col.append(rgb); rough.append(r); tri.append(T + n0); n0 += len(c)
    pos, nor, col, rough, tri = [np.concatenate(q) for q in (pos, nor, col, rough, tri)]
    # his own shadow on himself: how much of the sky each place sees
    tree = BVHTree.FromPolygons(pos.tolist(), tri.tolist()); D = rng.normal(size=(128, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    ao = np.zeros(len(pos))
    for i, (p, n) in enumerate(zip(pos, nor)):
        d = np.where((D @ n)[:, None] < 0, -D, D); w = np.abs(D @ n)
        ao[i] = sum(wi for di, wi in zip(d, w) if tree.ray_cast(Vector(p + n * .002), Vector(di), .25)[0] is None) / w.sum()
    # normals smoothed over the seams are left alone; the colours go as they are, the shade beside them
    print(tank, len(pos), 'points', len(tri), 'triangles', pos.min(0).round(3), pos.max(0).round(3), 'shade', ao.mean().round(2))
    srgb = np.where(col <= .0031308, col * 12.92, 1.055 * np.maximum(col, 1e-6) ** (1 / 2.4) - .055)
    rgba = np.c_[srgb * 255, rough * 255].round().clip(0, 255).astype(np.uint8)
    blob = struct.pack('<II', len(pos), len(tri)) + pos.astype('<f4').tobytes() + (nor * 127).round().astype(np.int8).tobytes() + (ao * 255).astype(np.uint8).tobytes() + rgba.tobytes() + tri[:, ::-1].astype('<u2').tobytes()
    assert len(pos) < 65536
    open(f'{OUT}/man_{tank}.bin', 'wb').write(blob); print(len(blob) // 1024, 'KB')
