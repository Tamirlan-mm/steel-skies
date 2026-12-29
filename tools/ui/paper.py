"""The stuff of the commander's table: the web of the paper, the wear of single sheets, two table tops, two photographs.
paper.py <raw> [name ...]    writes godot/ui/desk/tex/*.webp; no name: all of them

<raw> holds what is not made here and is not kept in the repository:
  rough_wood_*.jpg, fine_grained_wood_*.jpg   Diffuse and nor_gl 4k, Rough 2k, polyhaven.com, CC0
  hall_front.png, hall_t34.png                our own hangar, taken from the game
Every sheet is grown from its own seed, so no stain is met twice. Lengths are in mm.
"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as nd

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'godot', 'ui', 'desk', 'tex')
NEUTRAL = .80            # this grey in a sheet's wear means: the colour of the paper as it is
STEEP = 1.2              # and a slope of one in the picture of its relief stands this far off the middle


def noise(r, h, w, s):
    n = nd.gaussian_filter(r.normal(0, 1, (h, w)).astype('f4'), s, mode='wrap')
    return n / n.std()


def fbm(r, h, w, s, k=5):
    """Clouds whose biggest are `s` px. The big ones are grown small and blown up."""
    a = np.zeros((h, w), 'f4')
    for i in range(k):
        q = s / 2 ** i
        z = max(1, int(q / 4))
        n = noise(r, -(-h // z), -(-w // z), q / z)
        if z > 1: n = nd.map_coordinates(n, np.meshgrid(np.arange(h) * n.shape[0] / h, np.arange(w) * n.shape[1] / w, indexing='ij'), order=1, mode='grid-wrap')
        a += n * .55 ** i
    return a / a.std()


def fibres(r, h, w, px, n, length, wide=1, layers=8, wrap=True):
    """Short bent threads lying every way. Drawn in layers, because a thread in PIL hides what it crosses."""
    out = np.zeros((h, w), 'f4')
    for _ in range(layers):
        im = Image.new('L', (w, h), 128)
        d = ImageDraw.Draw(im)
        for _ in range(n // layers):
            x, y, t = r.uniform(0, w), r.uniform(0, h), r.uniform(0, 6.283)
            L, bend, v = r.lognormal(np.log(length), .5) * px, r.normal(0, .5), int(128 + r.normal(0, 48))
            s = np.linspace(0, 1, 6)
            a = t + bend * s
            q = np.stack([x + np.cumsum(np.cos(a)) * L / 6, y + np.cumsum(np.sin(a)) * L / 6], 1)
            for ox in ((0, -w, w) if wrap and (q[:, 0].min() < 0 or q[:, 0].max() > w) else (0,)):
                for oy in ((0, -h, h) if wrap and (q[:, 1].min() < 0 or q[:, 1].max() > h) else (0,)):
                    d.line([(a_ + ox, b_ + oy) for a_, b_ in q], fill=v, width=wide)
        out += np.asarray(im, 'f4') - 128
    return out / out.std()


def save(a, name, q=86):
    f = os.path.join(OUT, name + '.webp')
    Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype('u1')).save(f, quality=q, method=6)
    print(name, a.shape, os.path.getsize(f) // 1024, 'KB')


def normal(z, px, mode='nearest'):
    """Height in mm -> how steep it is to the right and upwards; paper is never steep, so it is written large."""
    dx = nd.sobel(z, 1, mode=mode) / 8 * px
    dy = nd.sobel(z, 0, mode=mode) / 8 * px
    return np.stack([.5 - dx * STEEP, .5 + dy * STEEP, np.ones_like(z)], -1)


# ---- the web of the paper: one tile for all, light and height at once

def web():
    r = np.random.default_rng(1944)
    n, px = 1536, 14.0                                   # 110 mm across
    a = .62 * fibres(r, n, n, px, 52000, 1.5) + .45 * fibres(r, n, n, px, 15000, 2.6, 2) + .35 * noise(r, n, n, .8) + .16 * fbm(r, n, n, 1.8 * px, 4)
    a = np.tanh(a / a.std() * .55)
    save(.5 + .42 * a, 'web', 80)


# ---- the wear of a sheet

def crease(r, z, tone, px, p, q, deep, wide=.5):
    """One sharp fold line from p to q that fades out at its ends, up on one side and down on the other."""
    h, w = z.shape
    y, x = np.mgrid[0:h, 0:w].astype('f4') / px
    d = np.array(q, 'f4') - p
    L = np.hypot(*d); d /= L
    along = ((x - p[0]) * d[0] + (y - p[1]) * d[1]) / L
    off = (x - p[0]) * -d[1] + (y - p[1]) * d[0]
    off = off + nd.gaussian_filter1d(r.normal(0, 1, 512), 14)[np.clip((along * 511), 0, 511).astype(int)] * .8
    fade = np.clip(1 - np.abs(along * 2 - 1), 0, 1) ** .7
    z += deep * fade * (np.exp(-np.abs(off) / wide) + .55 * np.exp(-np.abs(off) / 2.6) * (off > 0))
    tone *= 1 - .035 * fade * np.exp(-(off / .35) ** 2) * np.sign(deep)


def thumb(r, h, w, px, at, turn):
    """A greasy finger: the ridges of the skin where it pressed, nothing between."""
    y, x = np.mgrid[0:h, 0:w].astype('f4') / px
    x, y = x - at[0], y - at[1]
    x, y = x * np.cos(turn) + y * np.sin(turn), y * np.cos(turn) - x * np.sin(turn)
    warp = fbm(r, h, w, 4 * px, 3)
    d = np.hypot(x / 7.2, y / 10.0)
    ridge = .5 + .5 * np.cos(6.283 * (np.hypot(x, (y - 2.5) * .72) / .56 + .8 * warp))
    press = np.clip(1.15 - d + .18 * fbm(r, h, w, 3 * px, 3), 0, .4) / .4
    return press * (.30 + .70 * ridge) * np.clip(.65 + .35 * noise(r, h, w, 1.2 * px), 0, 1)


def rust_of_clip(r, h, w, px, at, turn):
    """Where a clip sat through a wet summer."""
    s = 4
    im = Image.new('L', (w, h)); d = ImageDraw.Draw(im)
    def arc(cx, cy, rad, a0, a1): t = np.linspace(a0, a1, 24); return [(cx + rad * np.cos(v), cy + rad * np.sin(v)) for v in t]
    p = [(-3.4, 8)] + arc(0, -11, 3.4, np.pi, 2 * np.pi) + arc(.4, 12, 3.0, 0, np.pi) + arc(0, -6, 2.6, np.pi, 2 * np.pi) + [(2.6, 7)]
    q = [((x * np.cos(turn) - y * np.sin(turn) + at[0]) * px, (x * np.sin(turn) + y * np.cos(turn) + at[1]) * px) for x, y in p]
    d.line(q, fill=255, width=int(1.1 * px), joint='curve')
    a = np.asarray(im, 'f4') / 255
    a = .75 * nd.gaussian_filter(a, .22 * px) + .5 * nd.gaussian_filter(a, .9 * px)
    return a * np.clip(.55 + .4 * fbm(r, h, w, 2.5 * px, 4), 0, 1.2)


def sheet(name, seed, size=(148, 210), folds=(), dirt=1., tide=0, thumbs=(), clip=None, creases=26, fox=26, corner=None):
    r = np.random.default_rng(seed)
    px = 1240 / min(size)
    w, h = int(size[0] * px), int(size[1] * px)
    y, x = np.mgrid[0:h, 0:w].astype('f4') / px
    grey = np.ones((h, w), 'f4') + .014 * fbm(r, h, w, 5 * px, 3) + .020 * dirt * fbm(r, h, w, 45 * px, 4)
    warm = np.zeros((h, w), 'f4')                       # how far it has gone brown; 1 is a good deal
    z = np.zeros((h, w), 'f4')

    edge = np.minimum(np.minimum(x, size[0] - x), np.minimum(y, size[1] - y))
    near = np.clip(edge + 1.6 * fbm(r, h, w, 9 * px, 4) + 1.0 * fbm(r, h, w, 40 * px, 2), 0, None)
    warm += dirt * (.55 * np.exp(-near / 3.4) + .46 * np.exp(-near / 15.0))
    grey *= 1 - .10 * dirt * np.exp(-np.clip(edge + .5 * fbm(r, h, w, 3 * px, 3), 0, None) / .8)       # dirt sits on the very rim
    if corner:                                          # hands turn a page by one corner
        d = np.hypot(x - corner[0] * size[0], y - corner[1] * size[1]) + 5 * fbm(r, h, w, 14 * px, 4)
        grey *= 1 - .10 * dirt * np.exp(-np.clip(d, 0, None) / 17); warm += .18 * np.exp(-np.clip(d, 0, None) / 24)

    for _ in range(tide):                               # water has stood here once: a pale lake with a brown shore
        cx, cy, rad = r.uniform(.15, .85) * size[0], r.choice([r.uniform(-.02, .12), r.uniform(.88, 1.02)]) * size[1], r.uniform(20, 34)
        f = np.hypot(x - cx, (y - cy) * r.uniform(.8, 1.2)) + 5.5 * fbm(r, h, w, 16 * px, 5) - rad
        warm += .10 * (f < 0) + .50 * np.exp(-(np.clip(f, -99, 0) / 1.1) ** 2) * (f <= 0) + .30 * np.exp(-(f / .25) ** 2) * (f > 0) + .10 * np.exp(-np.clip(-f, 0, None) / 6) * (f < 0)

    for kind, at, deep in folds:
        c = at * (size[1] if kind == 'h' else size[0])
        n = w if kind == 'h' else h
        wave = nd.gaussian_filter1d(r.normal(0, 1, n), 5 * px); wave = .22 * wave / wave.std()
        d = (y - c - wave[None, :]) if kind == 'h' else (x - c - wave[:, None])
        rough = fbm(r, h, w, 1.1 * px, 3); long_ = fbm(r, h, w, 24 * px, 3)
        z += deep * (.16 * np.exp(-np.abs(d) / .55) + .10 * np.exp(-np.abs(d) / 2.4) + .03 * rough * np.exp(-(d / 1.2) ** 2))
        warm += .34 * dirt * np.exp(-(d / (.55 + .20 * long_.clip(-1, 1))) ** 2) + .17 * dirt * np.exp(-np.abs(d) / 2.6) * (.7 + .3 * long_)
        grey *= 1 - .055 * np.exp(-(d / .28) ** 2) * np.clip(.8 + .4 * rough, 0, 1.4)
        rub = np.exp(-(d / .42) ** 2) * np.clip((rough + .5 * long_ - .55) * 1.6, 0, 1)              # the top of the fold has lost its skin
        grey *= 1 + .16 * rub; warm -= .30 * rub
        for _ in range(26):                             # little creases run off the fold
            t, L, g = r.uniform(0, n / px), r.exponential(5) + 2, r.normal(0, .9)
            p = (t, c) if kind == 'h' else (c, t)
            q = (t + L * np.sin(g), c + L * np.cos(g) * r.choice([-1, 1])) if kind == 'h' else (c + L * np.cos(g) * r.choice([-1, 1]), t + L * np.sin(g))
            bump(z, grey, r, px, p, q, r.uniform(.02, .06) * r.choice([-1, 1]))

    for _ in range(creases):                            # carried in a pocket
        p = (r.uniform(0, size[0]), r.uniform(0, size[1])); t, L = r.uniform(0, 6.283), r.exponential(16) + 6
        bump(z, grey, r, px, p, (p[0] + L * np.cos(t), p[1] + L * np.sin(t)), r.uniform(.05, .20) * r.choice([-1, 1]))
    z += .035 * fbm(r, h, w, 9 * px, 3)

    im = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(im)                                     # splinters of wood in the pulp
    for _ in range(int(size[0] * size[1] / 38)):
        a, b, t, L = r.uniform(0, w * 2), r.uniform(0, h * 2), r.uniform(0, 6.283), r.lognormal(-.7, .55) * px * 2
        d.line([(a, b), (a + L * .5 * np.cos(t), b + L * .5 * np.sin(t)), (a + L * np.cos(t + .25), b + L * np.sin(t + .25))], fill=int(np.clip(r.lognormal(3.9, .6), 20, 210)), width=int(r.choice([1, 1, 2, 2, 3])))
    shive = np.asarray(im.resize((w, h), Image.BOX), 'f4') / 255
    grey *= 1 - .55 * shive; warm += .7 * shive

    sc = Image.new('L', (w * 2, h * 2), 0); d = ImageDraw.Draw(sc)                                     # rubbed against other papers and buttons
    for _ in range(int(70 * dirt)):
        a, b, t, L = r.uniform(0, w * 2), r.uniform(0, h * 2), r.uniform(0, 6.283), r.exponential(6) * px * 2
        for k in range(r.integers(1, 5)): d.line([(a + k * 5, b + r.uniform(-5, 5)), (a + k * 5 + L * np.cos(t), b + L * np.sin(t))], fill=int(r.uniform(15, 90)), width=int(r.integers(1, 4)))
    smear = np.asarray(sc.resize((w, h), Image.BOX), 'f4') / 255
    grey *= 1 - .16 * dirt * (nd.gaussian_filter(smear, .5) * np.clip(.5 + .5 * noise(r, h, w, 1.6), 0, 1))
    spot = np.clip(fbm(r, h, w, 11 * px, 5) - 1.55, 0, 1.2)                                            # where something greasy lay
    grey *= 1 - .055 * dirt * spot; warm += .20 * dirt * spot
    for _ in range(fox):                                # rust brown freckles
        cx, cy, s = r.uniform(0, size[0]), r.uniform(0, size[1]), r.lognormal(-1.1, .5)
        g = np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * s * s)); warm += r.uniform(.15, .5) * g
    for at, turn in thumbs: k = thumb(r, h, w, px, at, turn); grey *= 1 - .085 * k; warm += .12 * k
    rust = rust_of_clip(r, h, w, px, *clip) if clip else 0

    a = grey[..., None] * (1 - np.clip(warm, -.3, 1.6)[..., None] * np.array([.070, .165, .310], 'f4'))
    if clip: a = a * (1 - np.clip(rust, 0, 1)[..., None] * np.array([.34, .60, .80], 'f4'))
    save(a * NEUTRAL, name, 92)
    z2 = nd.gaussian_filter(z, .8)[::2, ::2]
    save(normal(z2, px / 2), name + '_n', 97)


def bump(z, grey, r, px, p, q, deep):
    """A crease worked on only where it lies."""
    h, w = z.shape
    m = 4
    x0, x1 = int(max(0, (min(p[0], q[0]) - m) * px)), int(min(w, (max(p[0], q[0]) + m) * px))
    y0, y1 = int(max(0, (min(p[1], q[1]) - m) * px)), int(min(h, (max(p[1], q[1]) + m) * px))
    if x1 - x0 < 8 or y1 - y0 < 8: return
    crease(r, z[y0:y1, x0:x1], grey[y0:y1, x0:x1], px, (p[0] - x0 / px, p[1] - y0 / px), (q[0] - x0 / px, q[1] - y0 / px), deep)


# ---- the table tops

def wood(raw, src, name, tint, contrast, n=2560):
    a = np.asarray(Image.open(f'{raw}/{src}_Diffuse.jpg').convert('RGB').resize((n, n), Image.LANCZOS), 'f4') / 255
    g = a.mean(-1, keepdims=True); m = g.mean()
    hue = a / np.maximum(g, .02); hue = 1 + (hue / hue.mean((0, 1)) - 1) * .6                          # its own stains stay, the general colour is ours
    a = np.array(tint, 'f4') * (g / m) ** contrast * hue
    save(a, name, 80)
    k = 2048
    nm = np.asarray(Image.open(f'{raw}/{src}_nor_gl.jpg').convert('RGB').resize((k, k), Image.LANCZOS), 'f4') / 255
    ro = np.asarray(Image.open(f'{raw}/{src}_Rough.jpg').convert('L').resize((k, k), Image.LANCZOS), 'f4') / 255
    save(np.dstack([nm[..., 0], nm[..., 1], ro]), name + '_n', 80)


# ---- the photographs: 130 x 90 mm with a white border, printed in some town on the way

def photo(raw, src, name, seed, box):
    r = np.random.default_rng(seed)
    w, h, b = 1430, 990, 62
    iw, ih = w - 2 * b, h - 2 * b
    im = Image.open(f'{raw}/{src}').convert('RGB').crop(box).resize((iw, ih), Image.LANCZOS)
    a = (np.asarray(im, 'f4') / 255) ** 2.2
    g = a @ np.array([.22, .42, .36], 'f4')              # the film sees blue brighter and red darker than the eye
    g *= 1.0 + 2.2 * np.clip(g - .55, 0, 1)
    y, x = np.mgrid[0:ih, 0:iw].astype('f4'); u, v = x / iw * 2 - 1, (y / ih * 2 - 1) * ih / iw
    rr = np.hypot(u, v)
    g = g * .93 + .10 * nd.gaussian_filter(np.clip(g, 0, 1.5), 9) + .05 * nd.gaussian_filter(np.clip(g - .4, 0, 2), 40)     # light spreads in the emulsion
    s0, s1 = nd.gaussian_filter(g, 1.15), nd.gaussian_filter(g, 3.2)                                                          # an old lens is soft at the corners
    k = np.clip(rr * 1.05 - .35, 0, 1)
    g = s0 * (1 - k) + s1 * k
    g *= 1 - .42 * np.clip(rr / 1.15, 0, 1) ** 2.6
    e = np.log10(np.clip(g, 1e-4, 9) / .17)              # exposure off the middle, in tens
    d = 1 / (1 + np.exp(-(e + .13) * 3.9))               # the print: hard, with a short toe
    grain = .75 * noise(r, ih, iw, .95) + .55 * noise(r, ih, iw, 1.9)
    d += grain * .034 * (.35 + 2.4 * d * (1 - d))
    d = .055 + .885 * np.clip(d, 0, 1)
    d *= 1 + .012 * fbm(r, ih, iw, 260, 3)
    rgb = np.array([.105, .092, .080]) + d[..., None] * (np.array([.90, .865, .79]) - np.array([.105, .092, .080]))
    a = np.ones((h, w, 3), 'f4') * np.array([.915, .89, .825]); a *= 1 + .010 * fbm(r, h, w, 60, 4)[..., None]
    edge = np.minimum(np.minimum(*np.mgrid[0:h, 0:w][::-1]), np.minimum(w - np.mgrid[0:h, 0:w][1], h - np.mgrid[0:h, 0:w][0])).astype('f4')
    a *= 1 - (np.exp(-np.clip(edge + 6 * fbm(r, h, w, 60, 4), 0, None) / 16) * .55)[..., None] * np.array([.08, .14, .24])
    m = np.zeros((h, w), 'f4'); m[b:b + ih, b:b + iw] = 1; m = nd.gaussian_filter(m, .9)[..., None]  # the mask of the frame is not razor sharp
    full = np.zeros_like(a); full[b:b + ih, b:b + iw] = rgb
    full[:b], full[b + ih:], full[:, :b], full[:, b + iw:] = full[b:b + 1], full[b + ih - 1:b + ih], full[:, b:b + 1], full[:, b + iw - 1:b + iw]
    a = a * (1 - m) + full * m
    for _ in range(46):                                  # dust on the negative, white on the print
        cx, cy, s = r.integers(b, w - b), r.integers(b, h - b), r.uniform(.5, 1.5)
        q = a[cy - 5:cy + 6, cx - 5:cx + 6]; yy, xx = np.mgrid[-5:6, -5:6]; q += ((np.exp(-(xx ** 2 + yy ** 2) / (2 * s * s)) * .55)[..., None] * (np.array([.9, .87, .8]) - q))[:q.shape[0], :q.shape[1]]
    sc = Image.new('L', (w * 2, h * 2)); dr = ImageDraw.Draw(sc)
    for _ in range(11):
        cx, cy, t, L = r.uniform(0, w * 2), r.uniform(0, h * 2), r.uniform(-.5, .5) + 1.57 * r.integers(0, 2), r.exponential(170) + 40
        dr.line([(cx, cy), (cx + L * np.cos(t), cy + L * np.sin(t))], fill=int(r.uniform(40, 150)), width=int(r.integers(1, 3)))
    k = np.asarray(sc.resize((w, h), Image.BOX), 'f4')[..., None] / 255
    a = a * (1 - .5 * k) + np.array([.86, .83, .76]) * .5 * k
    save(a, name, 90)


def main():
    raw, names = sys.argv[1], sys.argv[2:]
    os.makedirs(OUT, exist_ok=True)
    jobs = {
        'web': web,
        # folded once across and kept in a paybook; the clip has rusted through at the upper left
        'sheet_a': lambda: sheet('sheet_a', 502, folds=[('h', .497, 1.)], tide=1, thumbs=[((127, 176), -.5)], clip=((11, 9), .10), corner=(.97, .93)),
        # folded in four, carried in a breast pocket
        'sheet_b': lambda: sheet('sheet_b', 41, folds=[('h', .503, -1.), ('v', .49, .8)], dirt=1.05, thumbs=[((128, 150), -.7), ((19, 190), .4)], corner=(.95, .97), creases=34),
        # folded in three like a letter
        'sheet_c': lambda: sheet('sheet_c', 452, folds=[('h', .335, 1.), ('h', .668, -.9)], dirt=.85, thumbs=[((131, 187), -.4)], tide=1, corner=(.98, .9), creases=18),
        # hardly touched: out of the pad an hour ago
        'sheet_d': lambda: sheet('sheet_d', 340, dirt=.55, thumbs=[((126, 192), -.6)], creases=9, fox=12),
        'table_de': lambda: wood(raw, 'fine_grained_wood', 'table_de', [.150, .105, .072], 1.15),
        'table_ru': lambda: wood(raw, 'rough_wood', 'table_ru', [.235, .195, .150], 1.05),
        'photo_de': lambda: photo(raw, 'hall_front.png', 'photo_de', 131, (170, 62, 1130, 702)),
        'photo_ru': lambda: photo(raw, 'hall_t34.png', 'photo_ru', 345, (170, 62, 1130, 702)),
    }
    for n in names or jobs: jobs[n]()


if __name__ == '__main__': main()
