"""
Draws the spec.py skeleton as coloured lines over each solved photo -> check/skel_*.jpg
Run:  tools/tiger131/venv/bin/python -I tools/tiger131/spec/skeleton_overlay.py [key ...]
Lines are drawn as if the tank were glass (nothing is hidden by what stands in front), but only the sides that face the camera.
cyan hull edges | blue roof items | green lower hull, tow plates | orange skirts, mudguards | pink wheels | red sprocket, idler | white track pins, ground |
yellow turret | magenta gun, mantlet, holes | lime cupola, bin
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import proj, spec as S
from PIL import Image, ImageDraw
SCR = '../'
PACK = SCR + 'pack/tiger1_photo_pack/'
OUT = os.path.join(HERE, 'check')
C = dict(hull=(0,255,255), roof=(70,150,255), low=(0,230,90), skirt=(255,150,0), wheel=(255,110,200), drive=(255,40,40), track=(255,255,255),
         tur=(255,240,0), gun=(255,0,255), cup=(160,255,0))

def circle(c, r, plane, n=49, a0=0, a1=360):
    """plane 'x': circle in (F,z) at x=c[0]; plane 'z': circle in (x,F) at z=c[2]"""
    t = np.radians(np.linspace(a0, a1, n)); o = np.zeros_like(t)
    d = {'x': (o, r*np.cos(t), r*np.sin(t)), 'z': (r*np.cos(t), r*np.sin(t), o), 'F': (r*np.cos(t), o, r*np.sin(t))}[plane]
    return np.array(c, float) + np.stack(d, 1)

def seg(a, b, n=24):
    a, b = np.array(a, float), np.array(b, float); return a + np.linspace(0, 1, n)[:, None]*(b - a)

def poly(P, closed=False):
    P = [np.array(p, float) for p in P]
    if closed: P.append(P[0])
    return np.vstack([seg(P[i], P[i+1]) for i in range(len(P)-1)])

def turret(key, P, gun=False):
    """(x, v, w) -> frame, with this photo's yaw (+ = gun to vehicle left) and gun elevation, about TURRET_F of spec.py"""
    c = proj._k(key); P = np.atleast_2d(np.array(P, float)).copy(); z = S.TURRET_Z0 + P[:, 2]; x, v = P[:, 0], P[:, 1]
    if gun:
        e = math.radians(c['gunElevDeg'] or 0); dv, dz = v - S.TRUNNION_V, z - S.GUN_Z
        v = S.TRUNNION_V + dv*math.cos(e) - dz*math.sin(e); z = S.GUN_Z + dv*math.sin(e) + dz*math.cos(e)
    y = math.radians(c['turretYawDeg'] or 0)
    return np.stack([x*math.cos(y) + v*math.sin(y), S.TURRET_F - x*math.sin(y) + v*math.cos(y), z], 1)

def lines(key):
    c = proj._k(key); cx, cF, cz = c['pos']; H = S.HULL_PROFILE; L = []
    add = lambda col, P: L.append((C[col], np.asarray(P, float)))
    s = 1 if cx > 0 else -1; front, rear = cF > 2.7, cF < -2.6
    F3 = lambda x, p: (x, p[0], p[1])
    X, W = S.SUPER_X_OUT, S.LOWER_X_OUT
    # --- hull side
    top = [(s*X, S.RIDGE_END[1], S.RIDGE_END[2]), (s*X, 2.462, S.ROOF_Z), (s*X, H['rear_plate_at_roof'][0], S.ROOF_Z)]
    add('hull', poly(top)); add('hull', poly([F3(s*X, p) for p in S.SPONSON_BOTTOM]))
    add('hull', seg((s*X, H['rear_plate_at_roof'][0], S.ROOF_Z), F3(s*X, S.SPONSON_BOTTOM[-1])))
    if front:
        a, b = H['driver_plate_top'], H['driver_plate_foot']; R = S.RIDGE_LEVEL_X
        add('hull', poly([S.RIDGE_END[:1] + S.RIDGE_END[1:], (R, *a), (-R, *a), (-X, S.RIDGE_END[1], S.RIDGE_END[2])]))
        add('hull', seg((X, *b), (-X, *b)))
        for q in (1, -1): add('hull', seg((q*X, S.RIDGE_END[1], S.RIDGE_END[2]), (q*X, *b)))
        add('low', seg((W, *H['nose_top']), (-W, *H['nose_top']))); add('low', seg((W, *H['nose_bottom']), (-W, *H['nose_bottom'])))
        for q in (1, -1):
            add('low', poly([F3(q*S.LOWER_X_IN, p) for p in S.TOW_PLATE_FRONT]))
            for x in (.81, 1.05): add('low', circle((q*x, *S.SHACKLE_BOLT), .030, 'x', 17))
            f = [(q*S.FENDER_F_INNER[0], *S.FENDER_F_INNER[1:]), (q*S.FENDER_F_OUTER[0], *S.FENDER_F_OUTER[1:]), (q*S.FENDER_F_REAR[0], *S.FENDER_F_REAR[1:])]
            add('skirt', poly(f)); add('skirt', seg((q*S.FENDER_FOLD_X, 3.350, 1.273), (q*S.FENDER_FOLD_X, 2.640, 1.436)))
            for x in S.FENDER_HINGES_X: add('skirt', circle((q*x, 2.710, 1.437), .015, 'F', 9))
        t = math.tan(math.radians(9)); pl = lambda z, o=0: 2.593 - (z - 1.442)*t + o/math.cos(math.radians(9))
        a = np.radians(np.linspace(0, 360, 49)); r = S.MG_BALL_R
        z = S.MG_BALL_Z + r*np.sin(a)*math.cos(math.radians(9)); add('gun', np.stack([S.MG_BALL_X + r*np.cos(a), pl(z), z], 1))
        x0, x1, z0, z1 = S.VISOR_SHUTTER; add('gun', poly([(x0, pl(z0, .065), z0), (x1, pl(z0, .065), z0), (x1, pl(z1, .03), z1), (x0, pl(z1, .03), z1)], True))
    else:
        a = H['driver_plate_foot']; add('hull', seg((s*X, S.RIDGE_END[1], S.RIDGE_END[2]), (s*X, *a)))
    # --- skirts
    E = (S.SKIRT_EDGE_FRONT_L, S.SKIRT_EDGE_REAR_L) if s > 0 else (S.SKIRT_EDGE_FRONT_R, S.SKIRT_EDGE_REAR_R)
    add('skirt', seg((s*S.SKIRT_X_OUT, *E[0]), (s*S.SKIRT_X_OUT, *E[1])))
    for f, z in zip(S.SKIRT_BOLTS_F, S.SKIRT_BOLTS_Z): add('skirt', circle((s*S.SKIRT_BOLT_X, f, z), .018, 'x', 9))
    hz, lp = S.FENDER_R_HINGE, S.FENDER_R_LIP
    add('skirt', poly([(s*1.55, *hz), (s*1.78, *lp), (s*1.00, *lp), (s*.97, *hz)], True))
    # --- roof
    if cz > S.ROOF_Z - .4:
        for q in (1, -1):
            add('roof', circle((q*S.HATCH_X, S.HATCH_F, S.ROOF_Z), S.HATCH_LID_R_BOTTOM, 'z')); add('roof', circle((q*S.HATCH_X, S.HATCH_F, S.ROOF_Z + S.HATCH_LID_T), S.HATCH_LID_R_TOP, 'z'))
        x, f = S.VENT_FRONT; add('roof', circle((x, f, S.ROOF_Z + .03), S.VENT_FRONT_R, 'z')); add('roof', circle((x, f, S.ROOF_Z + S.VENT_FRONT_H - .01), S.VENT_FRONT_R - .04, 'z'))
        x0, x1, f0, f1 = S.JACK_BLOCK; add('roof', poly([(x0, f1, 1.917), (x1, f1, 1.917), (x1, f1, 1.842), (x0, f1, 1.842)], True))
    if s < 0:
        x, f0, f1, d = S.ANTENNA_TUBE; add('roof', circle((x, f0, 1.855), d/2, 'F', 17)); add('roof', seg((x, f0, 1.855 + d/2), (x, f1, 1.855 + d/2)))
        x, f = S.ANTENNA_FOOT; add('roof', seg((x, f, S.ROOF_Z), (x, f, S.ROOF_Z + .085)))
    x, f, z = S.CROSS_CENTRE_L if s > 0 else S.CROSS_CENTRE_R
    add('roof', poly([(x, f - .1335, z), (x, f + .1335, z)])); add('roof', poly([(x, f, z - .1325), (x, f, z + .1325)]))
    # --- rear plate
    if rear:
        add('hull', seg((X, *H['rear_plate_lip_top']), (-X, *H['rear_plate_lip_top']))); add('low', seg((W, *H['rear_knee']), (-W, *H['rear_knee'])))
        for q in (1, -1): add('low', poly([F3(q*W, S.SPONSON_BOTTOM[-1]), F3(q*W, H['rear_knee']), F3(q*W, H['belly_rear'])]))
        a, b, cc, d, e, g = S.REAR_PLATE_FRAME; R = lambda x, s_, o: (x, a + b*s_ + cc*o, d + e*s_ + g*o)
        x, s_, r = S.STARTER_PORT; tt = np.radians(np.linspace(0, 360, 33)); add('roof', [R(x + r*math.cos(t), s_ + r*math.sin(t), 0) for t in tt])
        for q in (1, -1):
            for x in (.155, .616):
                for sv in (.44, .61, .78): add('roof', [R(q*x + .02*math.cos(t), sv + .02*math.sin(t), .01) for t in tt[::4]])
    # --- running gear on the camera's side
    pitched = key.startswith('ref')            # moving tank: its wheels are pitched against the hull (cameras.md)
    wz = lambda f: (0.503 - 0.0140*(f - 0.665)) if pitched else S.AXLE_Z
    wf = -0.008 if pitched else 0.
    for i, f in enumerate(S.WHEEL_STATIONS_F):
        row = S.WHEEL_ROWS[0] if i % 2 == 0 else S.WHEEL_ROWS[1]
        add('wheel', circle((s*row[3], f + wf, wz(f)), S.WHEEL_DISC_R, 'x')); add('wheel', circle((s*row[3], f + wf, wz(f)), S.WHEEL_R, 'x'))
    for r, x in ((S.SPROCKET_TIP_R, S.SPROCKET_RING_X[0]), (S.SPROCKET_RING_BOLTS[1], 1.560)): add('drive', circle((s*x, S.SPROCKET_F, S.SPROCKET_Z), r, 'x'))
    add('drive', circle((s*1.52, S.SPROCKET_F, S.SPROCKET_Z), S.SPROCKET_CAP_BOLTS[1], 'x'))
    add('drive', circle((s*S.IDLER_CAP_BOLTS[2], S.IDLER_F, S.IDLER_Z), S.IDLER_CAP_BOLTS[1], 'x')); add('drive', circle((s*S.IDLER_X[1], S.IDLER_F, S.IDLER_Z), S.IDLER_R, 'x'))
    if not pitched:
        for f, z in S.TRACK_PINS_96: add('track', circle((s*1.750, f, z), .014, 'x', 9))
        add('track', seg((s*1.67, 2.27, S.GROUND_Z), (s*1.67, -1.55, S.GROUND_Z)))
    # --- turret
    if c.get('turretYawDeg') is not None:
        T = lambda P, g=False: turret(key, P, g)
        w = np.array(S.TURRET_WALL_OUTER); roof = lambda v: S.TURRET_WALL_H - max(0, v - S.TURRET_ROOF_BEND[0])*math.tan(math.radians(S.TURRET_ROOF_BEND[1]))
        side = lambda v, l: (S.TURRET_CHEEK_LEFT[2] - S.TURRET_CHEEK_LEFT[3]*v) if l else -(S.TURRET_CHEEK_RIGHT[2] - S.TURRET_CHEEK_RIGHT[3]*v)
        up = [(x, v) for x, v in w[1:-1]]; up = [(side(1.239, 1), 1.239)] + [(side(.325, 1), .325)] + up + [(side(1.239, 0), 1.239)]
        lo = [(side(1.286, 1), 1.286)] + up[2:-1] + [(side(1.286, 0), 1.286)]
        add('tur', T(poly([(x, v, roof(v)) for x, v in up]))); add('tur', T(poly([(x, v, S.TURRET_FRONT_RAISE_W if v > S.TURRET_FRONT_RAISE_V else 0.) for x, v in lo])))
        for l in (1, 0): add('tur', T(poly([(side(v, l), v, q) for v, q in S.TURRET_FRONT_EDGE_VW])))
        cu = (S.CUPOLA_X, S.CUPOLA_V); add('cup', T(circle((*cu, S.TURRET_WALL_H), S.CUPOLA_R_BASE, 'z'))); add('cup', T(circle((*cu, S.TURRET_WALL_H + S.CUPOLA_H), S.CUPOLA_R_TOP, 'z')))
        a = [math.degrees(math.atan2(-v, x)) for x, v in S.BIN_CORNERS]; bw = S.BIN_BOTTOM_Z - S.TURRET_Z0
        arc = lambda r, x, h: circle((0, 0, h), r, 'z', 25, -90 - math.degrees(math.asin(x/r)), -90 + math.degrees(math.asin(x/r)))
        for h in (bw, bw + S.BIN_H[1]): add('cup', T(arc(S.BIN_R_OUT, S.BIN_CORNERS[1][0], h)))
        for q in (1, -1):
            o, i = S.BIN_CORNERS[1], S.BIN_CORNERS[0]
            add('cup', T(poly([(q*i[0], i[1], bw), (q*o[0], o[1], bw), (q*o[0], o[1], bw + S.BIN_H[1]), (q*i[0], i[1], bw + S.BIN_H[0])])))
        gw = S.GUN_W; x0, x1, z0, z1 = S.MANTLET_OUTLINE; V = S.MANTLET_FRONT_V
        add('gun', T(seg((0, S.TRUNNION_V, gw), (0, S.MUZZLE_V, gw)), True))
        m = circle((0, S.MUZZLE_V, gw), .110, 'F', 33); add('gun', T(m, True)); add('gun', T(circle((0, S.MUZZLE_V, gw), .047, 'F', 33), True))
        add('gun', T(poly([(x0, V, gw + z0), (x1, V, gw + z0), (x1, V, gw + z1), (x0, V, gw + z1)], True), True))
        for h in S.SIGHT_HOLES + [S.COAX_HOLE]: add('gun', T(circle(h, .012, 'F', 13), True))
        for q, x in enumerate(S.TRUNNION_CAP_X): add('gun', T(circle((x, S.TRUNNION_V, gw), .033, 'x', 25), True))
        for h, yy in ((S.ESCAPE_HATCH, 1),):
            d = np.array([h[0], h[1]])/math.hypot(h[0], h[1]); t = np.radians(np.linspace(0, 360, 41)); r = h[3]
            u = r*np.cos(t); ang = np.arcsin(u/1.16); b0 = math.atan2(h[1], h[0]); add('tur', T(np.stack([1.16*np.cos(b0 + ang), 1.16*np.sin(b0 + ang), h[2] + r*np.sin(t)], 1)))
        for h in (S.VISION_PORT_L, S.VISION_PORT_R): add('tur', T(circle(h, .012, 'x', 9)))
    return L

def draw(key, shift=None, out=None, crop=None, scale=None):
    p = SCR + key if key.startswith('ref') else PACK + key
    im = Image.open(p).convert('RGB'); box = crop or (0, 0, *im.size); k = scale or max(1., 1900/im.width)
    im = im.crop(box); im = im.resize((int(im.width*k), int(im.height*k)), Image.LANCZOS); d = ImageDraw.Draw(im)
    for col, P in lines(key):
        q = (proj.project(key, P) - np.array(box[:2]))*k
        for a, b in zip(q[:-1], q[1:]):
            if np.isfinite([*a, *b]).all() and max(abs(a).max(), abs(b).max()) < 2e4: d.line([tuple(a), tuple(b)], fill=col, width=2 if im.width > 2500 else 1)
    n = out or os.path.join(OUT, 'skel_' + ('big' if key.startswith('ref') else key[:2] + '_' + key.split('/')[1][:2]) + '.jpg')
    im.save(n, quality=90); return n, im.size

if __name__ == '__main__':
    want = sys.argv[1:]
    for key in proj.CAM:
        if not want or any(w in key for w in want): print(*draw(key))
