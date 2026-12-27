"""Solved cameras for photos of Tiger 131. Run with:  <venv>/bin/python -I  (numpy only).

Frame, metres: x = vehicle LEFT positive, F = forward positive, z = up (the triple (x,F,z) is LEFT-handed: do not take cross products
in it without flipping x). The frame is tied to the HULL: top edge of the side plates level, first outer road wheel at F 2.2096.
Pixels: x right, y down, top-left CORNER of the image = (0,0), so the centre of pixel (i,j) is (i+.5, j+.5). Full-size pack files.

  project(key, pts)            Nx3 -> Nx2 px      (NaN behind the camera)
  ray(key, px)                 -> origin(3), unit directions Nx3
  hit(key, px, axis, value)    -> Nx3 where the ray meets the plane  x|F|z = value   (axis 0,1,2 or 'x','F','z')
  hit_plane(key, px, n, d)     -> Nx3 where the ray meets  n.(x,F,z) = d
  turret(key, pts, gun=False)  turret-local (x, v forward of the turret axis, z frame height) -> frame, using that photo's yaw/elevation
Import:  sys.path.insert(0,'tools/tiger131/spec'); import proj
"""
import json, os
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)) if '__file__' in globals() else 'tools/tiger131/spec'
CAM = json.load(open(os.path.join(HERE, 'cameras.json')))
AXIS_F, TRUNNION_V, GUN_Z = 0.298, 1.180, 2.214      # turret model that goes with the solved yaw/elevation
_AX = {'x': 0, 'F': 1, 'z': 2, 0: 0, 1: 1, 2: 2}

def _k(key):
    if key in CAM: return CAM[key]
    m = [k for k in CAM if key in k]
    if len(m) != 1: raise KeyError(key + ' -> ' + str(m))
    return CAM[m[0]]

def project(key, pts):
    c = _k(key); d = np.atleast_2d(np.asarray(pts, float)) - c['pos']
    B = np.array([c['r'], c['u'], c['b']]); q = d @ B.T; Z = np.where(q[:, 2] < -1e-6, -q[:, 2], np.nan)
    a, b = q[:, 0] / Z, q[:, 1] / Z; s = c['f'] * (1 + c['k1'] * (a * a + b * b))
    return np.stack([c['cx'] + s * a, c['cy'] - s * b], 1)

def ray(key, px):
    c = _k(key); p = np.atleast_2d(np.asarray(px, float)); X = (p[:, 0] - c['cx']) / c['f']; Y = (c['cy'] - p[:, 1]) / c['f']
    r = np.hypot(X, Y); u = r.copy()
    for _ in range(40): u = r / (1 + c['k1'] * u * u)
    s = np.where(r > 0, u / np.where(r > 0, r, 1), 1.)
    d = np.outer(X * s, c['r']) + np.outer(Y * s, c['u']) - np.array(c['b'])
    return np.array(c['pos'], float), d / np.linalg.norm(d, axis=1, keepdims=True)

def hit_plane(key, px, n, d):
    o, D = ray(key, px); n = np.asarray(n, float); return o + ((d - o @ n) / (D @ n))[:, None] * D

def hit(key, px, axis, value):
    return hit_plane(key, px, np.eye(3)[_AX[axis]], value)

def turret(key, pts, gun=False):
    c = _k(key); P = np.atleast_2d(np.asarray(pts, float)); y = np.radians(c['turretYawDeg'] or 0); e = np.radians(c['gunElevDeg'] or 0) if gun else 0.
    dv, dz = P[:, 1] - TRUNNION_V, P[:, 2] - GUN_Z; v = TRUNNION_V + dv * np.cos(e) - dz * np.sin(e) if gun else P[:, 1]; z = GUN_Z + dv * np.sin(e) + dz * np.cos(e) if gun else P[:, 2]
    return np.stack([P[:, 0] * np.cos(y) + v * np.sin(y), AXIS_F - P[:, 0] * np.sin(y) + v * np.cos(y), z], 1)

if __name__ == '__main__':
    g = np.array([[1.57, 2.52, 1.84], [1.77, 1.1796, .51], [0, .3, 2.2], [1.57, -2.4, 1.8], [-1.0, 3.3, 1.0]])
    for k in CAM:
        p = project(k, g); i = np.isfinite(p[:, 0]); e = [np.abs(hit(k, p[i][j:j+1], a, g[i][j][a])[0] - g[i][j]).max() for j in range(i.sum()) for a in (0, 1)]
        print(k, 'round trip max error m %.1e' % max(e), np.round(p[0], 1))
