"""A printed map sheet: the inks drawn one by one as vectors, then printed on paper as a press of the time did it.

Millimetres of the paper everywhere; Sheet.at() turns metres of the game into them.
"""
import math, os, tempfile
import numpy as np
from scipy import ndimage as nd
import grids
HERE = os.path.dirname(os.path.abspath(__file__))
if 'FONTCONFIG_FILE' not in os.environ:             # our own free faces beside those of the system
    f = tempfile.NamedTemporaryFile('w', suffix='.conf', delete=False)
    f.write(f'<?xml version="1.0"?><!DOCTYPE fontconfig SYSTEM "fonts.dtd"><fontconfig><dir>{HERE}/fonts</dir><dir>{HERE}/../../godot/ui/desk/fonts</dir><include ignore_missing="yes">/etc/fonts/fonts.conf</include><cachedir>{tempfile.gettempdir()}/chart_fonts</cachedir></fontconfig>')
    f.close(); os.environ['FONTCONFIG_FILE'] = f.name
import cairo
NORMAL, SLANT = cairo.FONT_SLANT_NORMAL, cairo.FONT_SLANT_ITALIC
FACES = {'village': ('Inter SemiBold', NORMAL, 0, .727), 'farm': ('Inter ExtraBold', SLANT, 0, .727), 'light': ('Inter', NORMAL, 0, .727), 'italic': ('FreeSerif', SLANT, 1, .66), 'river': ('FreeSerif', SLANT, 1, .66), 'digits': ('Inter SemiBold', NORMAL, 0, .727),
         'latin': ('Old Standard TT', NORMAL, 1, .7), 'plain': ('Old Standard TT', NORMAL, 0, .7), 'plain_i': ('Old Standard TT', SLANT, 0, .7), 'title': ('Oranienbaum', NORMAL, 0, .7), 'jost': ('Jost', NORMAL, 0, .7), 'heer': ('Barlow Medium', NORMAL, 0, .7), 'heer_light': ('Barlow', NORMAL, 0, .7), 'grot': ('FreeSans', NORMAL, 0, .729), 'grot_b': ('FreeSans', NORMAL, 1, .729), 'hand': ('Marck Script', NORMAL, 0, .62), 'note': ('Bad Script', NORMAL, 0, .73)}


class Sheet:
    def __init__(s, w, h, ppm, g, scale, zero, at, turn, inks):
        """w, h mm; ppm pixels a mm; the grid g; `zero` in game metres stands at `at` mm; `turn` degrees clockwise from the grid's north to the sheet's up."""
        s.w, s.h, s.ppm, s.g, s.scale = w, h, ppm, g, scale; s.W, s.H = int(round(w * ppm)), int(round(h * ppm))
        e0, n0 = grids.grid(g, *zero); c, d = math.cos(math.radians(turn)), math.sin(math.radians(turn)); k = 1000. / scale
        # the game's frame and the army's grid differ by a turn and a hair of scale: a plain affine holds within half a metre
        q = np.array([(x, z) for x in (-5000, 0, 5000) for z in (-5000, 0, 5000)], 'f8'); e, n = grids.grid(g, q[:, 0], q[:, 1])
        X = at[0] + k * ((e - e0) * c - (n - n0) * d); Y = at[1] - k * ((e - e0) * d + (n - n0) * c); A = np.c_[q, np.ones(9)]
        s.M = np.linalg.lstsq(A, np.c_[X, Y], rcond=None)[0].T; s.err = float(np.abs(A @ s.M.T - np.c_[X, Y]).max()) / k
        s.k = k; s.surf = {}; s.cx = {}
        for i in inks:
            s.surf[i] = cairo.ImageSurface(cairo.FORMAT_A8, s.W, s.H); c_ = s.cx[i] = cairo.Context(s.surf[i]); c_.scale(ppm, ppm); c_.set_line_join(cairo.LINE_JOIN_ROUND)

    def at(s, x, z): a = s.M; return a[0, 0] * x + a[0, 1] * z + a[0, 2], a[1, 0] * x + a[1, 1] * z + a[1, 2]
    def pts(s, l): return [s.at(*p[:2]) for p in l]
    def grid(s, e, n): return s.at(*[float(v) for v in grids.ungrid(s.g, e, n)])
    def deg(s, la, lo): return s.at(*[float(v) for v in grids.undegrees(s.g, la, lo)])
    def ink(s, i): q = s.surf[i]; q.flush(); return np.ndarray((s.H, q.get_stride()), 'u1', q.get_data())[:, :s.W]


def path(c, p, close=False):
    c.move_to(*p[0])
    for q in p[1:]: c.line_to(*q)
    if close: c.close_path()


def smooth(p, close=False):
    """Round the corners as a pen does (Chaikin, twice)."""
    for _ in range(2):
        q = [] if close else [p[0]]; n = len(p)
        for i in range(n if close else n - 1):
            a, b = p[i], p[(i + 1) % n]; q += [(.75 * a[0] + .25 * b[0], .75 * a[1] + .25 * b[1]), (.25 * a[0] + .75 * b[0], .25 * a[1] + .75 * b[1])]
        p = q if close else q + [p[-1]]
    return p


def line(c, p, w, dash=(), cap=cairo.LINE_CAP_BUTT, a=1., off=0.):
    c.set_line_width(w); c.set_dash(list(dash), off); c.set_line_cap(cap); c.set_source_rgba(0, 0, 0, a); path(c, p); c.stroke(); c.set_dash([])


def fill(c, p, a=1.): c.set_source_rgba(0, 0, 0, a); path(c, p, True); c.fill()


def wipe(c, p=None, w=0):
    """Take the ink away: along a line of width w, or inside a figure."""
    c.save(); c.set_operator(cairo.OPERATOR_CLEAR)
    if w: c.set_line_width(w); c.set_line_cap(cairo.LINE_CAP_BUTT); path(c, p); c.stroke()
    else: path(c, p, True); c.fill()
    c.restore()


def offset(p, d):
    """A line beside a line, d to the right of the way."""
    p = np.array(p, 'f8'); t = np.gradient(p, axis=0); t /= np.maximum(np.hypot(*t.T), 1e-9)[:, None]; return [tuple(q) for q in p + np.c_[-t[:, 1], t[:, 0]] * d]


def walk(p, step, start=0.):
    """Points each `step` along a line, with the way they look."""
    p = np.array(p, 'f8'); d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; out = []
    for s in np.arange(start, d[-1], step):
        i = min(np.searchsorted(d, s, 'right') - 1, len(p) - 2); f = (s - d[i]) / max(d[i + 1] - d[i], 1e-9); q = p[i] + f * (p[i + 1] - p[i]); out.append((q[0], q[1], math.atan2(p[i + 1][1] - p[i][1], p[i + 1][0] - p[i][0])))
    return out


def length(p): p = np.array(p, 'f8'); return float(np.hypot(*np.diff(p, axis=0).T).sum())


def resample(p, step): return [(x, y) for x, y, _ in walk(p, step)] + [tuple(p[-1])]


def write(c, face, text, x, y, cap, width=None, squeeze=1., bold=0., space=0., turn=0., shear=0., anchor=0., along=None):
    """Letters as outlines: `cap` height of a capital in mm; `width` spreads the word to it by spacing, `bold` thickens the stroke in mm.
    `along`: a line of points to set the letters on. Returns the width."""
    fam, sl, w, k = FACES[face]; c.select_font_face(fam, sl, w); size = cap / k; c.set_font_size(size); adv = [c.text_extents(t).x_advance * squeeze for t in text]; n = len(text)
    if width is not None and n > 1:
        if width < sum(adv) - .02 * cap * n: q = (width + .02 * cap * n) / sum(adv); squeeze *= q; adv = [a * q for a in adv]      # a tight place: narrower letters, not letters over one another
        space = (width - sum(adv)) / (n - 1)
    total = sum(adv) + space * (n - 1); q = -anchor * total; al = walk(along, .05) if along is not None else None; c.set_source_rgba(0, 0, 0, 1)
    if al is not None: space = max((len(al) * .05 - sum(adv)) / max(n - 1, 1), 0.); q = 0.
    for t, a in zip(text, adv):
        c.save()
        if al is not None: u = al[min(max(int((q + a / 2) / .05), 0), len(al) - 1)]; c.translate(u[0], u[1]); c.rotate(u[2]); c.translate(-a / 2, 0)
        else: c.translate(x, y); c.rotate(turn); c.translate(q, 0)
        c.transform(cairo.Matrix(squeeze, 0, -shear, 1, 0, 0)); c.move_to(0, 0); c.text_path(t); c.restore()
        if bold: c.set_line_width(bold); c.set_dash([]); c.stroke_preserve()
        c.fill(); q += a + space
    return total


def noise(shape, sigma, seed, amp=1.):
    """Even noise of one size, unit spread."""
    r = np.random.default_rng(seed); k = max(1, int(sigma / 1.5)); a = r.standard_normal((shape[0] // k + 3, shape[1] // k + 3), 'f4'); a = nd.gaussian_filter(a, sigma / k); a /= a.std()
    return (nd.zoom(a, k, order=1)[:shape[0], :shape[1]] if k > 1 else a[:shape[0], :shape[1]]) * amp


def press(a, ppm, seed, spread=.02, rough=.16, gaps=.0, shift=(0., 0.)):
    """One ink on paper: the edge swollen and ragged by the grain, thin places in the solid, the plate a little off. a: 0..255 -> 0..1"""
    a = a.astype('f4') / 255.; s = max(spread * ppm, .45); a = nd.gaussian_filter(a, s)
    n = noise(a.shape, .035 * ppm + .5, seed) * rough + noise(a.shape, .15 * ppm, seed + 1) * rough * .35
    a = np.clip((a - .40 + n * .5 * np.clip(a * (1 - a) * 4, 0, 1)) * 3.2 + .5, 0, 1); a *= a > .02
    if gaps: a *= 1 - gaps * np.clip(noise(a.shape, .03 * ppm + .4, seed + 2) - 1.25, 0, 1.) * 1.6
    if shift != (0., 0.): a = nd.shift(a, (shift[1] * ppm, shift[0] * ppm), order=1)
    return a


def aged(im, ppm, seed, folds_x, folds_y, wear=1., linen=0., back=(196, 190, 172), dirt=(112, 88, 60), radius=1.5, dirty=1.):
    """What the war did to the print: folded, rubbed through at the folds, taken with oily hands. im 0..1 float, changed in place.
    linen: millimetres of cloth left round the paper; returns the picture, its height field in mm (for a normal map) and the cut-out of the sheet."""
    H, W, _ = im.shape; r = np.random.default_rng(seed); x = np.arange(W, dtype='f4') / ppm; y = np.arange(H, dtype='f4') / ppm; w, h = W / ppm, H / ppm
    height = np.zeros((H // 8 + 1, W // 8 + 1), 'f4'); X8, Y8 = x[::8][:height.shape[1]], y[::8][:height.shape[0]]
    X8 = np.pad(X8, (0, height.shape[1] - len(X8)), 'edge'); Y8 = np.pad(Y8, (0, height.shape[0] - len(Y8)), 'edge')
    worn = np.zeros((H, W), 'f4'); dust = np.zeros((H, W), 'f4')
    for fs, axis in ((folds_x, 1), (folds_y, 0)):
        for i, f in enumerate(fs):
            n = H if axis == 1 else W; wob = nd.gaussian_filter1d(r.standard_normal(n), 30 * ppm / 4) * 30 * .28 + nd.gaussian_filter1d(r.standard_normal(n), .4 * ppm) * .10                  # a crease is never quite straight
            t = x if axis == 1 else y; hard = np.clip(.62 + nd.gaussian_filter1d(r.standard_normal(n), 5 * ppm) * np.sqrt(5 * ppm) * .55, .15, 1.) * (1.1 if i == len(fs) // 2 else .85)
            lo, hi = max(int((f - 7) * ppm), 0), min(int((f + 7) * ppm), len(t)); d = (t[lo:hi][None] - f) - wob[:, None].astype('f4'); a = np.exp(-(d / .20) ** 2) * hard[:, None]; b = np.exp(-(np.abs(d) / 1.7)) * .16 * hard[:, None]
            if axis == 1: worn[:, lo:hi] = np.maximum(worn[:, lo:hi], a); dust[:, lo:hi] += b
            else: worn[lo:hi] = np.maximum(worn[lo:hi], a.T); dust[lo:hi] += b.T
            s = 1 if i % 2 else -1; T = X8 if axis == 1 else Y8; g = s * .55 * np.exp(-np.abs(T - f) / 5.); height += g[None] if axis == 1 else g[:, None]
    for a in folds_x:                                          # where two folds cross the paper goes first
        for b in folds_y: j, i, q = int(b * ppm), int(a * ppm), int(3 * ppm); Y, X = np.ogrid[-q:q, -q:q]; c = np.exp(-((X / ppm) ** 2 + (Y / ppm) ** 2) / r.uniform(.25, 1.1)); s_ = worn[j - q:j + q, i - q:i + q]; s_[:] = np.maximum(s_, c[:s_.shape[0], :s_.shape[1]] * 1.2)
    n = noise((H, W), .09 * ppm, seed + 3); worn = np.clip((worn - .36 + n * .20) * 2.6, 0, 1) * wear; bare = np.array(back, 'f4') / 255
    edge = np.minimum(np.minimum(x[None], w - x[None]), np.minimum(y[:, None], h - y[:, None]))
    dust += dirty * (.17 * np.exp(-edge / 4.) + .08 * np.exp(-edge / 24.))
    big = noise((H, W), 16 * ppm, seed + 4); dust *= 1 + .35 * np.clip(big, -1, 1.6); dust += .035 * dirty * np.clip(big - .3, 0, 2)
    spots = np.zeros((H // 4 + 1, W // 4 + 1), 'f4'); yy, xx = np.mgrid[:spots.shape[0], :spots.shape[1]].astype('f4') * 4 / ppm
    for _ in range(26):                                        # thumbs: they hold a sheet by its edges and low down
        k = r.integers(0, 4); cx, cy = [(r.uniform(2, 14), r.uniform(.35 * h, h - 8)), (w - r.uniform(2, 14), r.uniform(.35 * h, h - 8)), (r.uniform(15, w - 15), h - r.uniform(1, 11)), (r.uniform(.2 * w, .8 * w), r.uniform(.3 * h, .8 * h))][k]
        a = r.uniform(0, 3.14); u = (xx - cx) * math.cos(a) + (yy - cy) * math.sin(a); v = -(xx - cx) * math.sin(a) + (yy - cy) * math.cos(a); d = np.hypot(u / r.uniform(8, 11), v / r.uniform(5.5, 7.5)); p = 1 / (1 + np.exp(np.minimum((d - 1) * r.uniform(5, 11), 50)))
        ridge = .5 + .5 * np.sin(np.hypot(u - 2, v * 1.25) * 11.5 + noise(spots.shape, 5, int(r.integers(1e6))) * .9); spots += p * (.6 + .4 * ridge) * dirty * r.uniform(.06, .20) * (.45 if k == 3 else 1)
    dust += nd.zoom(spots, 4, order=1)[:H, :W]; del spots, yy, xx
    cx, cy, R = w * .83, h * .16, 21.; a = np.hypot(x[None] - cx, (y[:, None] - cy)) + noise((H, W), 9 * ppm, seed + 8) * 2.6; dust += dirty * .11 * np.exp(-((a - R) / .55) ** 2) + .035 * (a < R)              # a mug stood here
    n = noise((H, W), .5 * ppm, seed + 5); dust = np.clip(dust * (1 + .10 * n), 0, .75); col = np.array(dirt, 'f4') / 255
    for c in range(3): im[..., c] = im[..., c] * (1 - worn) + worn * bare[c] * (1 + .05 * n); im[..., c] *= 1 - dust * (1 - col[c])
    keep = np.clip(edge * ppm + .5, 0, 1); q = np.hypot(np.maximum(radius - np.minimum(x[None], w - x[None]), 0), np.maximum(radius - np.minimum(y[:, None], h - y[:, None]), 0)); keep = np.where(q > radius, 0., keep)
    height += noise(height.shape, 9 * ppm / 8, seed + 9) * .22 + noise(height.shape, 2.2 * ppm / 8, seed + 10) * .02
    if not linen: return im, height, keep
    m = int(round(linen * ppm)); H2, W2 = H + 2 * m, W + 2 * m; Y, X = np.arange(H2, dtype='f4')[:, None] / ppm, np.arange(W2, dtype='f4')[None] / ppm; p = 2 * math.pi / .34          # cloth: threads over and under
    j1, j2 = noise((1, W2), .6 * ppm, seed + 11), noise((H2, 1), .6 * ppm, seed + 12); cloth = .5 + .25 * np.sin(X * p + j1) * np.sign(np.sin(Y * p / 2 + 1)) + .25 * np.sin(Y * p + j2); cloth = cloth * .22 + .78 + noise((H2, W2), .8 * ppm, seed + 13) * .02
    out = np.empty((H2, W2, 3), 'f4'); e = np.minimum(np.minimum(X, W2 / ppm - X), np.minimum(Y, H2 / ppm - Y)); g = np.clip(.35 * np.exp(-e / 1.6) + .22 + .1 * noise((H2, W2), 7 * ppm, seed + 14), 0, .8)
    for c in range(3): out[..., c] = np.array((214, 208, 190))[c] / 255 * cloth * (1 - g * (1 - col[c]))
    k = np.zeros((H2, W2), 'f4'); k[m:-m, m:-m] = keep; sh = nd.gaussian_filter(k, .35 * ppm); out *= (1 - .28 * (sh * (1 - k)))[..., None]
    im *= (1 + (cloth[m:-m, m:-m, None] - .89) * .16)          # the weave shows through the paper
    out[m:-m, m:-m] = out[m:-m, m:-m] * (1 - keep[..., None]) + im * keep[..., None]; b = m // 8; height = np.pad(height, b, mode='edge')
    ragged = np.clip((e * ppm + noise((H2, W2), .25 * ppm, seed + 15) * .9 - .8), 0, 1); return out, height, ragged


def paper(H, W, ppm, col, seed, tone=(1, 1.05, 1.35)):
    """Bare stock: grain, clouds, a few hairs and specks of the pulp."""
    from PIL import Image, ImageDraw
    r = np.random.default_rng(seed); g = noise((H, W), .05 * ppm, seed + 1) * .005 + noise((H, W), .35 * ppm, seed + 2) * .003 + noise((H, W), 9 * ppm, seed + 3) * .008; im = np.empty((H, W, 3), 'f4')
    for i in range(3): im[..., i] = col[i] / 255 * (1 + g * tone[i])
    f = Image.new('L', (W, H), 0); d = ImageDraw.Draw(f); n = W * H / ppm ** 2
    for _ in range(int(n * .013)): x, y = r.random(2) * (W, H); a = r.random() * 6.28; l = r.exponential(.5) * ppm; b = a + r.normal(0, .7); d.line([(x, y), (x + math.cos(a) * l, y + math.sin(a) * l), (x + math.cos(a) * l + math.cos(b) * l * .6, y + math.sin(a) * l + math.sin(b) * l * .6)], fill=int(r.integers(20, 90)), width=1)
    for _ in range(int(n * .004)): x, y = r.random(2) * (W, H); q = r.random() * .05 * ppm + .5; d.ellipse([x - q, y - q, x + q, y + q], fill=int(r.integers(60, 230)))
    im *= (1 - nd.gaussian_filter(np.asarray(f, 'f4') / 255, .6) * .3)[..., None]; return im


def printed(s, im, col, inks, seed):
    """Every ink over the paper, light through all of them: (colour, strength, thin places, the plate's shift, spread, roughness)."""
    for i, (n, (c, amt, gap, sh, spread, rough)) in enumerate(inks.items()):
        a = press(s.ink(n), s.ppm, seed + i * 7, spread=spread, rough=rough, gaps=gap, shift=sh)
        if n == 'tint': a *= .82 + .1 * noise(a.shape, 5 * s.ppm, 77)
        if n == 'black': a *= 1 - .035 * np.clip(noise(a.shape, .5 * s.ppm, 78) + noise(a.shape, 12 * s.ppm, 79) * .5, 0, 2)        # here and there the roller was dry
        for k in range(3): im[..., k] *= 1 - a * amt * (1 - min(c[k] / col[k], 1.))
    return np.clip(im, 0, 1)


def describe(s, out, name, border, size, km, **more):
    """chart.json: game metres -> 0..1 on the picture, and -> the army's grid in metres (both plain affines)."""
    import json
    q = np.array([(x, z) for x in (-5000, 0, 5000) for z in (-5000, 0, 5000)], 'f8'); e, n = grids.grid(s.g, q[:, 0], q[:, 1]); G = np.linalg.lstsq(np.c_[q, np.ones(9)], np.c_[e, n], rcond=None)[0].T
    w, h = s.w + 2 * border, s.h + 2 * border; u = [[s.M[0, 0] / w, s.M[0, 1] / w, (s.M[0, 2] + border) / w], [s.M[1, 0] / h, s.M[1, 1] / h, (s.M[1, 2] + border) / h]]
    json.dump(dict(mm=[w, h], scale=s.scale, uv=u, grid=[[float(v) for v in r] for r in G], km=km, **more), open(f'{out}/{name}.json', 'w'), indent=1)


def save(name, im, height, ppm, mask, quality=90):
    """The picture and a small map of its bumps, each written beside and then put in place (assets are hard links)."""
    from PIL import Image
    a = np.empty(im.shape[:2] + (4,), 'u1'); a[..., :3] = np.clip(im * 255 + .5, 0, 255); a[..., 3] = mask * 255; p = Image.fromarray(a); p.save(name + '.tmp.webp', quality=quality, method=4); os.replace(name + '.tmp.webp', name + '.webp')
    gy, gx = np.gradient(height, 8 / ppm); n = np.dstack([-gx, gy, np.ones_like(gx)]); n /= np.linalg.norm(n, axis=2, keepdims=True); q = Image.fromarray(((n * .5 + .5) * 255 + .5).astype('u1')); q.thumbnail((1024, 1024)); q.save(name + '_n.tmp.png'); os.replace(name + '_n.tmp.png', name + '_n.png'); return p.size
