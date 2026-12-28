"""The outer skin of the armour, which the sim strikes (sim/tank.gd struck): the same plates one
sees, without the nuts, brackets and rods, thinned to a few thousand triangles.

  godot --headless --path godot --script ../tools/godot/shape.gd -- <folder>
  <python with bpy, numpy, scipy> tools/godot/shape.py <folder>      -> godot/data/shape_<tank>.bin

File: for hull, turret, gun in turn: int32 number of triangles, then their corners as float32,
metres, in the frame of that part. Thinning is checked by rays against what it was made from."""
import sys, glob, os, struct
import numpy as np
import bpy, bmesh
from mathutils.bvhtree import BVHTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

SRC, OUT = sys.argv[1], os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../godot/data")
KEEP = {("tiger", "hull"): 30000, ("tiger", "turret"): 20000, ("tiger", "gun"): 7000,
        ("t34", "hull"): 30000, ("t34", "turret"): 24000, ("t34", "gun"): 8000}


def pieces(a, tank):
    u, inv = np.unique(np.round(a * 20000).astype(np.int64), axis=0, return_inverse=True)
    f = inv.reshape(-1, 3)
    e = np.vstack([f[:, [0, 1]], f[:, [1, 2]]])
    n, l = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(u),) * 2), directed=False)
    of = l[f[:, 0]]
    good = np.zeros(len(f), bool)
    for c in range(n):
        m = of == c
        v = a.reshape(-1, 3, 3)[m].reshape(-1, 3)
        d = np.sort(v.max(0) - v.min(0))
        if np.linalg.norm(d) < .36 or d[1] < .12: continue              # nuts and brackets; rods
        if tank == "t34" and d[2] > 5 and d[0] < .15: continue           # the shelves over the tracks
        good |= m
    f = f[good]
    good_f = (f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])
    return u / 20000., f[good_f]


def thin(v, f, want):
    if len(f) <= want: return v, f
    me = bpy.data.meshes.new("m"); me.from_pydata(v.tolist(), [], f.tolist()); me.update()
    o = bpy.data.objects.new("o", me); bpy.context.scene.collection.objects.link(o)
    q = o.modifiers.new("p", "DECIMATE"); q.decimate_type = "DISSOLVE"; q.angle_limit = .03
    q = o.modifiers.new("t", "TRIANGULATE")
    r = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); n = len(r.polygons)
    if n > want:
        q = o.modifiers.new("d", "DECIMATE"); q.ratio = want / n
        r = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    r.calc_loop_triangles()
    return np.array([p.co[:] for p in r.vertices]), np.array([t.vertices[:] for t in r.loop_triangles])


def compare(v, f, w, g, tank, part):
    a, b = BVHTree.FromPolygons(v.tolist(), f.tolist()), BVHTree.FromPolygons(w.tolist(), g.tolist())
    rng = np.random.default_rng(3); lo, hi = v.min(0), v.max(0); mid, half = (lo + hi) / 2, (hi - lo) / 2
    off, only = [], 0; n = 6000
    for i in range(n):
        y = rng.uniform(0, 2 * np.pi); up = rng.uniform(-.05, .35)
        d = np.array([np.sin(y) * np.cos(up), -np.sin(up), np.cos(y) * np.cos(up)])
        o = mid + rng.uniform(-1, 1, 3) * half - d * 12
        p, q = a.ray_cast(o.tolist(), d.tolist())[3], b.ray_cast(o.tolist(), d.tolist())[3]
        if (p is None) != (q is None): only += 1
        elif p is not None: off.append(abs(p - q))
    off = np.array(off) * 1000
    print("%s %-6s %6d -> %5d tris; off by: half %.2f mm, 95 of 100 %.1f mm, 99 of 100 %.1f mm; met by one only %d of %d" % (tank, part, len(f), len(g), np.median(off), np.percentile(off, 95), np.percentile(off, 99), only, n), flush=True)


for tank in ("tiger", "t34"):
    with open(os.path.join(OUT, "shape_%s.bin" % tank), "wb") as o:
        for part in ("hull", "turret", "gun"):
            a = np.concatenate([np.fromfile(p, "<f4").reshape(-1, 3) for p in sorted(glob.glob("%s/%s_%s_*.f32" % (SRC, tank, part)))])
            v, f = pieces(a, tank)
            w, g = thin(v, f, KEEP.get((tank, part), 1 << 30))
            compare(v, f, w, g, tank, part)
            o.write(struct.pack("<i", len(g))); o.write(w[g].astype("<f4").tobytes())
    print(tank, os.path.getsize(os.path.join(OUT, "shape_%s.bin" % tank)) // 1024, "KB")
