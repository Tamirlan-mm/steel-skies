"""The land for both sheets: our exact square in the middle, the traced lines round it, the relief."""
import math
import numpy as np
from scipy import ndimage as nd
from skimage import measure
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union, linemerge
import malinava_far as F, malinava_lines as M, relief
BOX = box(-1024, -1024, 1024, 1024)
LAT, LON = (55 + 57 / 60, 56 + 2 / 60), (26 + 37 / 60, 26 + 46 / 60)      # what the sheets show


def parts(g): return [] if g.is_empty else [g] if g.geom_type == 'LineString' else [q for q in getattr(g, 'geoms', []) if q.geom_type == 'LineString']


def outside(lines, ends):
    """The traced ways without our square; their ends pulled onto the ends of our own ways at its edge."""
    out = []
    for l in lines:
        for q in parts(LineString([p[:2] for p in l]).difference(BOX)):
            if q.length < 25: continue
            p = np.array(q.segmentize(30.).coords)
            for rev in (False, True):
                p = p[::-1] if rev else p
                if max(abs(p[0])) < 1024.5 and min(1024.5 - abs(p[0])) < 2 and ends:
                    e = min(ends, key=lambda t: math.hypot(t[0] - p[0][0], t[1] - p[0][1])); d = np.array(e) - p[0]
                    if np.hypot(*d) < 75: s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; p = p + d * np.clip(1 - s / 320, 0, 1)[:, None] ** 2 * (3 - 2 * np.clip(1 - s / 320, 0, 1)[:, None])
                p = p[::-1] if rev else p
            out.append([tuple(t) for t in p])
    return out


def ways():
    ends = [p for n, (c, w, l) in M.ROADS.items() for p in (l[0], l[-1]) if max(abs(p[0]), abs(p[1])) > 1023]
    solid = [l for n, (c, w, l) in M.ROADS.items() if c == 'road' and n != 'hill']; dash = [l for n, (c, w, l) in M.ROADS.items() if n == 'hill' or c == 'track' and not n.startswith('field')]
    high = M.ROADS['highway'][2]
    return dict(high=[F.HIGHWAY[0][:-1] + high + F.HIGHWAY[1][1:], F.HIGHWAY[2]], solid=solid + outside(F.ROADS, ends) + F.ROADS_EAST, dash=dash + outside(F.TRACKS, ends), field=[l for n, (c, w, l) in M.ROADS.items() if n.startswith('field')])


def relief_smooth(folder, sigma=30., cell=8):
    """Heights of the laser survey on a coarse grid, the small things rubbed out as a surveyor of 1913 left them out. Metres over the Baltic."""
    a = relief.mosaic(folder, 663000, 203000, 673000, 214000, cell); w = np.isfinite(a).astype('f4'); v = np.where(w > 0, a, 0).astype('f4'); s = sigma / cell
    k = nd.gaussian_filter(w, s); h = nd.gaussian_filter(v, s) / np.maximum(k, 1e-6); h[k < .02] = np.nan
    return h, (663000 - relief.CE + cell / 2, relief.CN - 214000 + cell / 2, cell)       # x, z of the first cell's middle


def contours(h, o, level):
    return [np.c_[q[:, 1] * o[2] + o[0], q[:, 0] * o[2] + o[1]] for q in measure.find_contours(h, level)]


def sample(h, o, x, z):
    """One height between four cells."""
    u, v = (x - o[0]) / o[2], (z - o[1]) / o[2]; i, j = min(max(int(u), 0), h.shape[1] - 2), min(max(int(v), 0), h.shape[0] - 2); u, v = u - i, v - j
    return float((h[j, i] * (1 - u) + h[j, i + 1] * u) * (1 - v) + (h[j + 1, i] * (1 - u) + h[j + 1, i + 1] * u) * v)


def street():
    """The black band of houses along the village street, and the gardens."""
    l = LineString(M.ROADS['highway'][2]); q = F.STREET; out = []
    for side, k in ((q['west'], 1), (q['east'], -1)):
        for a, b in side:
            c = max(parts(l.intersection(box(-3000, a, 3000, b))), key=lambda t: t.length); c = c if c.coords[0][1] < c.coords[-1][1] else LineString(list(c.coords)[::-1])
            A, B = (c.parallel_offset(d, 'right' if k > 0 else 'left') for d in (q['inner'], q['outer'])); A, B = list(A.coords), list(B.coords)
            A = A if A[0][1] < A[-1][1] else A[::-1]; B = B if B[0][1] < B[-1][1] else B[::-1]; out.append(A + B[::-1])
    return out


def house(x, z, w, d, turn):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn)); return [(x + u * w / 2 * c - t * d / 2 * s, z + u * w / 2 * s + t * d / 2 * c) for u, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def built():
    """Every village as one body, the streets in it: where a road loses its line."""
    out = [unary_union([Polygon(p).buffer(0) for p in street()] + [Polygon(p).buffer(0) for p in F.MAL_GARDENS]).buffer(14).buffer(-14)]
    for v in F.VILLAGES.values():
        if v['s']: out.append(unary_union([Polygon(p).buffer(0) for p in v['s'] + v['h']]).buffer(16).buffer(-15))
    return unary_union(out)
