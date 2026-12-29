"""Pictures of single leaves, stem down, tip up, drawn from the botany: outline, teeth, veins, relief.
Every leaf is a 512 square, RGBA and normal. Scans (oak, hazel, maple, lilac) are cut by cut_scans.py."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd
from scipy.interpolate import PchipInterpolator

S = 1024


def noise(rng, size, cells):
    a = rng.random((cells + 3, cells + 3)); return nd.zoom(a, (size + 2) / cells * 1.0, order=3)[:size, :size] if False else np.asarray(Image.fromarray(a.astype('f4')).resize((size, size), Image.BICUBIC))


def outline(pts, teeth, asym, rng, polar=False):
    """pts: half outline (x, y) from the foot to the tip. teeth: (count, size, second count share)"""
    out = []
    for side in (1, -1):
        p = np.array(pts, float); seg = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; t = np.linspace(0, seg[-1], 900); x, y = PchipInterpolator(seg, p[:, 0])(t), PchipInterpolator(seg, p[:, 1])(t)
        x = x * (1 + asym * side); u = t / seg[-1]
        if teeth:
            n, a, dbl = teeth[:3]; blunt = len(teeth) > 3 and teeth[3]; dx, dy = np.gradient(x), np.gradient(y); l = np.hypot(dx, dy) + 1e-9; nx, ny = dy / l, -dx / l
            ph = u * n + rng.random(); saw = ph % 1; w = (np.sin(saw * np.pi) if blunt else saw ** 1.3 * (saw < .93) * 1.0)
            if dbl: s2 = (ph * dbl) % 1; w = w * .65 + .45 * s2 ** 1.2 * (s2 < .9)
            env = np.clip(u / .12, 0, 1) * np.clip((1 - u) / .06, 0, 1); x, y = x + nx * w * a * env, y + ny * w * a * env + (0 if blunt else w * a * .6 * env)
        q = np.stack([x * side, y], 1); out.append(q if side == 1 else q[::-1])
    return np.concatenate(out)


def picture(o):
    """o: dict(pts, teeth, veins, col, ...) -> RGBA float, normal float"""
    rng = np.random.default_rng(o.get('seed', 1)); poly = outline(o['pts'], o.get('teeth'), o.get('asym', 0) * rng.choice([-1, 1]), rng)
    lo, hi = poly.min(0), poly.max(0); size = max(hi[1] - min(0, lo[1]), 2 * np.abs(poly[:, 0]).max()) * 1.03; base = min(0, lo[1]) - size * .008
    px = lambda p: [(float((x / size + .5) * S), float(S - (y - base) / size * S)) for x, y in p]
    im = Image.new('L', (S, S)); ImageDraw.Draw(im).polygon(px(poly), fill=255); m = np.asarray(im, np.float32) / 255
    V = Image.new('L', (S, S)); d = ImageDraw.Draw(V); top = o['pts'][-1][1]; k = S / size
    # the middle rib and what leaves it
    bend = rng.normal(0, .02); mid = lambda t: (bend * np.sin(np.pi * t) * top, t * top); d.line(px([mid(t) for t in np.linspace(0, .97, 30)]), fill=255, width=max(3, int(o.get('rib', .016) * k)))
    hw = lambda y: np.interp(y, [p[1] for p in o['pts']][-len(o['pts']) + int(np.argmin([p[1] for p in o['pts']])):], [p[0] for p in o['pts']][int(np.argmin([p[1] for p in o['pts']])):])
    n, a0, a1 = o.get('veins', (7, 50, 35))
    for side in (1, -1):
        for i in range(n):
            t = o.get('v0', .02) + (.86 - o.get('v0', .02)) * (i + .25 * (side > 0) + rng.uniform(-.1, .1)) / n; t = max(.0, t); p = np.array(mid(t)); a = np.radians(a0 + (a1 - a0) * t); L = max(.02, o.get('vl', 1.15) * abs(hw(p[1] + .1 * top)) / max(.3, np.sin(a)));  pts = [p]
            for j in range(12): a -= np.radians(o.get('vcurl', 1.6)); pts.append(pts[-1] + np.array([np.sin(a) * side, np.cos(a)]) * L / 12)
            d.line(px(pts), fill=200, width=max(2, int(o.get('rib', .016) * .5 * k)))
            for j in range(3, 11, 3):
                b = a + np.radians(48); q = pts[j]; d.line(px([q, q + np.array([np.sin(b) * side, np.cos(b)]) * L * .22]), fill=110, width=max(1, int(o.get('rib', .016) * .25 * k)))
    v = np.asarray(V, np.float32) / 255; soft = nd.gaussian_filter(v, 2.5); dist = nd.distance_transform_edt(v < .3) / k
    h = np.minimum(dist, .09) ** .6 * .5 * o.get('puff', 1.0) - soft * .015 + noise(rng, S, 24) * .006; h = nd.gaussian_filter(h, 3)
    gy, gx = np.gradient(h * k); r = o.get('relief', 1.0) * 1.1; N = np.dstack([-gx * r, gy * r, np.ones_like(h)]); N /= np.linalg.norm(N, axis=2, keepdims=True)
    c = np.array(o['col'], np.float32); vein = np.array(o.get('vein', c * [1.35, 1.25, 1.3]), np.float32); C = np.ones((S, S, 3), np.float32) * c
    C *= (1 + (noise(rng, S, 5)[..., None] - .5) * .22 + (noise(rng, S, 40)[..., None] - .5) * .12); C *= 1 - .12 * np.exp(-dist / .02)[..., None] * (1 - soft[..., None]); C = C * (1 - soft[..., None] * .75) + vein * soft[..., None] * .75
    e = nd.distance_transform_edt(m > .5) / k; C = C * (1 + .10 * np.exp(-e / .012))[..., None]
    if o.get('spots'):
        q = noise(rng, S, 60) * noise(rng, S, 9); w = np.clip((q - np.quantile(q[m > .5], 1 - o['spots'])) * 14, 0, 1)[..., None]; C = C * (1 - w) + np.array([.33, .24, .10]) * w
    f = lambda x: np.asarray(Image.fromarray((x.clip(0, 1) * 255).astype(np.uint8)).resize((512, 512), Image.LANCZOS))
    return f(np.dstack([C, m])), f(N * .5 + .5)


# half outlines: (across, along), the whole leaf one long
SHAPES = {
    'birch': dict(pts=[(0, 0), (.10, .015), (.28, .09), (.375, .19), (.385, .27), (.32, .41), (.20, .60), (.10, .78), (.035, .91), (0, 1)], teeth=(17, .036, 3), veins=(7, 52, 42), col=(.30, .40, .15)),
    'birch2': dict(pts=[(0, 0), (.16, .01), (.33, .08), (.40, .17), (.38, .27), (.28, .43), (.16, .62), (.07, .80), (.025, .92), (0, 1)], teeth=(15, .04, 3), veins=(6, 55, 42), col=(.31, .42, .15)),
    'lime': dict(pts=[(0, .06), (.05, .015), (.17, -.01), (.32, .05), (.44, .19), (.47, .35), (.42, .54), (.29, .72), (.13, .86), (.04, .95), (0, 1.03)], teeth=(26, .022, 0), veins=(6, 62, 38), v0=0., col=(.25, .37, .14), asym=.10, vl=1.2),
    'aspen': dict(pts=[(0, 0), (.14, 0), (.33, .07), (.47, .24), (.50, .43), (.45, .63), (.31, .81), (.13, .93), (.03, .985), (0, 1)], teeth=(9, .045, 0, True), veins=(5, 60, 40), v0=0., col=(.29, .39, .19)),
    'alder': dict(pts=[(0, 0), (.10, .03), (.25, .17), (.36, .38), (.44, .60), (.45, .77), (.36, .92), (.20, .985), (.08, .975), (0, .955)], teeth=(20, .022, 2), veins=(7, 45, 38), col=(.20, .32, .11), relief=1.2),
    'alderg': dict(pts=[(0, 0), (.14, .02), (.29, .14), (.35, .32), (.34, .50), (.26, .70), (.14, .87), (.05, .96), (0, 1)], teeth=(14, .045, 3), veins=(10, 48, 40), col=(.25, .34, .17), relief=1.3),
    'willow': dict(pts=[(0, 0), (.035, .05), (.085, .18), (.105, .33), (.100, .50), (.075, .68), (.045, .83), (.015, .95), (0, 1)], teeth=(40, .007, 0), veins=(14, 45, 30), col=(.29, .39, .19), rib=.010, puff=.5),
    'sallow': dict(pts=[(0, 0), (.06, .04), (.15, .20), (.22, .42), (.25, .62), (.22, .78), (.13, .91), (.04, .98), (0, 1)], teeth=(14, .012, 0, True), veins=(8, 48, 38), col=(.30, .36, .22), relief=1.4),
    'apple': dict(pts=[(0, 0), (.13, .02), (.26, .14), (.325, .32), (.325, .50), (.27, .68), (.17, .84), (.06, .95), (0, 1)], teeth=(24, .018, 0), veins=(7, 50, 38), col=(.27, .37, .17), relief=1.1),
    'cherry': dict(pts=[(0, 0), (.08, .02), (.19, .15), (.26, .36), (.285, .55), (.24, .73), (.13, .88), (.04, .96), (0, 1)], teeth=(26, .02, 2), veins=(8, 52, 40), col=(.20, .32, .11), relief=.8),
    'leaflet': dict(pts=[(0, 0), (.05, .02), (.13, .15), (.175, .35), (.17, .55), (.12, .75), (.05, .91), (0, 1)], teeth=(16, .018, 0), veins=(8, 50, 40), col=(.23, .35, .14)),
    'raspberry': dict(pts=[(0, 0), (.14, .02), (.28, .15), (.34, .33), (.32, .52), (.23, .72), (.11, .88), (.03, .97), (0, 1)], teeth=(17, .038, 2), veins=(7, 48, 38), col=(.27, .39, .17), relief=1.6),
    'nettle': dict(pts=[(0, .02), (.12, 0), (.24, .07), (.275, .20), (.25, .38), (.18, .58), (.10, .77), (.035, .92), (0, 1)], teeth=(14, .055, 0), veins=(6, 45, 32), col=(.19, .30, .11), relief=1.5),
    'burdock': dict(pts=[(0, .10), (.08, .03), (.22, -.01), (.36, .07), (.43, .22), (.42, .40), (.35, .60), (.23, .79), (.10, .92), (0, 1)], teeth=(9, .022, 0, True), veins=(6, 60, 38), v0=0., col=(.27, .37, .17), relief=2.0, vein=(.42, .48, .30)),
    'dock': dict(pts=[(0, 0), (.06, .02), (.12, .12), (.14, .30), (.13, .52), (.10, .72), (.05, .90), (0, 1)], teeth=(12, .02, 0, True), veins=(9, 55, 40), col=(.26, .37, .14), relief=1.5),
    'plantain': dict(pts=[(0, 0), (.03, .02), (.04, .14), (.14, .28), (.26, .46), (.29, .62), (.23, .80), (.11, .94), (0, 1)], teeth=None, veins=(3, 22, 10), v0=.12, vcurl=-1.5, col=(.27, .38, .15), relief=1.6),
    'potato': dict(pts=[(0, 0), (.13, .02), (.26, .14), (.31, .32), (.29, .52), (.21, .72), (.09, .90), (0, 1)], teeth=None, veins=(6, 52, 36), col=(.21, .33, .11), relief=1.6),
    'clover': dict(pts=[(0, 0), (.09, .06), (.24, .25), (.33, .48), (.34, .68), (.25, .87), (.12, .97), (0, .98)], teeth=(20, .006, 0), veins=(9, 48, 40), col=(.23, .37, .13)),
    'beet': dict(pts=[(0, 0), (.08, .02), (.22, .10), (.30, .28), (.30, .50), (.24, .72), (.12, .91), (0, 1)], teeth=(7, .03, 0, True), veins=(6, 50, 36), col=(.17, .29, .10), relief=1.8, vein=(.45, .16, .20), rib=.03),
    'cabbage': dict(pts=[(0, 0), (.16, .02), (.36, .12), (.47, .32), (.49, .54), (.43, .76), (.27, .93), (.10, 1), (0, 1)], teeth=(10, .02, 0, True), veins=(5, 48, 30), col=(.33, .43, .33), relief=1.6, vein=(.55, .62, .50), rib=.035),
    'sunflower': dict(pts=[(0, .05), (.10, .0), (.28, .03), (.38, .17), (.37, .36), (.28, .58), (.15, .79), (.05, .94), (0, 1)], teeth=(12, .03, 0), veins=(6, 55, 35), v0=0., col=(.25, .37, .13), relief=1.6),
    'currant': dict(pts=[(0, .08), (.05, 0), (.17, -.02), (.33, .04), (.45, .14), (.53, .30), (.50, .40), (.38, .43), (.35, .48), (.36, .64), (.28, .80), (.15, .92), (0, 1)], teeth=(15, .045, 2), veins=(4, 62, 38), v0=0., col=(.24, .35, .13), relief=1.6),
    'gooseberry': dict(pts=[(0, .08), (.06, .02), (.22, .02), (.40, .10), (.50, .26), (.46, .36), (.30, .42), (.33, .58), (.30, .74), (.17, .86), (0, .94)], teeth=(8, .06, 0, True), veins=(3, 62, 38), v0=0., col=(.27, .38, .15)),
    'bract': dict(pts=[(0, 0), (.05, .03), (.09, .2), (.105, .5), (.10, .8), (.05, .96), (0, 1)], teeth=None, veins=(8, 40, 30), col=(.52, .56, .30), relief=.6),
    'petal': dict(pts=[(0, 0), (.08, .05), (.16, .3), (.2, .6), (.17, .85), (.08, .97), (0, .98)], teeth=None, veins=(3, 25, 15), col=(.82, .82, .78), relief=.5),
    'lance': dict(pts=[(0, 0), (.03, .04), (.07, .2), (.085, .4), (.075, .62), (.04, .84), (0, 1)], teeth=None, veins=(9, 45, 30), col=(.27, .38, .17), rib=.014),
}


def drawn(kind, n=3, **over):
    return [picture({**SHAPES[kind], 'seed': 11 + i * 7 + len(kind), **over}) for i in range(n)]


if __name__ == '__main__':
    import sys
    ks = list(SHAPES); W = Image.new('RGB', (9 * 210, (len(ks) + 8) // 9 * 210), (200, 205, 210))
    for i, k in enumerate(ks):
        c, n = drawn(k, 1)[0]; c = Image.fromarray(c).resize((200, 200), Image.LANCZOS); W.paste(c, ((i % 9) * 210, i // 9 * 210), c)
    W.save(sys.argv[1], quality=90)
