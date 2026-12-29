"""The skins of the village out of CC0 Poly Haven photographs: textures.py <downloads> <out>.
Each download is a folder <name>/{c,n,arm,h}.jpg (2 k). What comes out: <tex>_{c,n,arm}.png, tileable, normal maps
the OpenGL way. Wood is laid in strips along u, so that a log or a board can take one strip for itself:
log 8 strips a 0.25 m (the last one holds sawn ends), logwall the same logs seen as a flat wall, wood 16 strips a 0.125 m."""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

SRC, OUT = sys.argv[1:3]
R = np.random.default_rng(1944)
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)


def pic(name, kind, size):
    i = Image.open(f'{SRC}/{name}/{kind}.jpg').convert('RGB')
    return np.asarray(i.resize((size, size), Image.LANCZOS), dtype=np.float32) / 255


class Skin:
    """colour (linear), normal (xyz, y up the picture), rough, ao: turned, cut and mixed together"""
    def __init__(s, c, n, r, a): s.c, s.n, s.r, s.a = c, n, r, a
    @classmethod
    def load(k, name, size):
        n = pic(name, 'n', size) * 2 - 1; m = pic(name, 'arm', size)
        return k(lin(pic(name, 'c', size)), n, m[..., 1], m[..., 0])
    @classmethod
    def plain(k, h, w, rough=.85):
        n = np.zeros((h, w, 3), np.float32); n[..., 2] = 1
        return k(np.ones((h, w, 3), np.float32), n, np.full((h, w), rough, np.float32), np.ones((h, w), np.float32))
    def each(s, f): return Skin(f(s.c), f(s.n), f(s.r), f(s.a))
    def turn(s):
        t = s.each(np.rot90); t.n = np.stack([-t.n[..., 1], t.n[..., 0], t.n[..., 2]], -1); return t
    def flip(s, x, y):
        t = s.each(lambda a: a[::-1 if y else 1, ::-1 if x else 1]); t.n = t.n * np.float32([-1 if x else 1, -1 if y else 1, 1]); return t
    def cut(s, y, x, h, w):
        """a piece that goes on over the edge"""
        H, W = s.r.shape; iy = (np.arange(h) + y) % H; ix = (np.arange(w) + x) % W
        return s.each(lambda a: a[iy][:, ix])
    def mix(s, t, m):
        q = m[..., None]; return Skin(s.c * (1 - q) + t.c * q, s.n * (1 - q) + t.n * q, s.r * (1 - m) + t.r * m, s.a * (1 - m) + t.a * m)
    def put(s, y, x, t):
        h, w = t.r.shape
        for a, b in ((s.c, t.c), (s.n, t.n), (s.r, t.r), (s.a, t.a)): a[y:y + h, x:x + w] = b
    def level(s, tone, keep=.5, contrast=1., blur=0):
        """the same grain in another tone: mean colour <tone>, <keep> of its own colour left"""
        g = s.c.mean(-1, keepdims=True); m = nd.gaussian_filter(g, (blur, blur, 0), mode='wrap') if blur else g.mean()
        own = s.c / np.clip(g, 1e-4, None); own = own / own.reshape(-1, 3).mean(0)
        s.c = np.clip((np.clip(g, 0, None) / m) ** contrast * np.float32(tone) * (1 - keep + keep * own), 0, .95).astype(np.float32); return s
    def save(s, name):
        n = s.n / np.linalg.norm(s.n, axis=-1, keepdims=True)
        im = lambda a: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))
        c = srgb(s.c)
        if getattr(s, 'alpha', None) is not None: c = np.concatenate([c, s.alpha[..., None]], -1)
        im(c).save(f'{OUT}/{name}_c.png'); im(n * .5 + .5).save(f'{OUT}/{name}_n.png')
        im(np.stack([s.a, s.r, np.zeros_like(s.r)], -1)).save(f'{OUT}/{name}_arm.png')
        print(name, s.r.shape, 'mean', np.round(srgb(s.c.reshape(-1, 3).mean(0)) * 255).astype(int), flush=True)


def noise(h, w, sy, sx, seed):
    a = nd.gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), (sy, sx), mode='wrap'); return ((a - a.mean()) / a.std()).astype(np.float32)


def longer(t, w, lap=160):
    """a strip made w long and endless: pieces of it laid one after another with soft joins"""
    h, W = t.r.shape
    if W < w + lap:
        a = longer_piece(t, w + lap)
    else: a = t.cut(0, 0, h, w + lap) if W != w else t.cut(0, 0, h, w + lap)
    b = a.each(lambda q: q[:, :w].copy()); m = np.zeros((h, w), np.float32); m[:, :lap] = np.linspace(1, 0, lap) ** 1
    tail = a.each(lambda q: np.concatenate([q[:, w:w + lap], q[:, lap:w]], 1)); return b.mix(tail, m)


def longer_piece(t, w):
    h, W = t.r.shape; out = t.cut(0, 0, h, w); x = W - 120
    while x < w:
        q = t.flip(False, R.random() < .5).cut(0, int(R.integers(W)), h, min(W, w - x)); n = q.r.shape[1]
        m = np.ones((h, n), np.float32); m[:, :min(120, n)] = np.linspace(0, 1, 120)[:n]
        old = out.each(lambda a: a[:, x:x + n].copy()); out.put(0, x, old.mix(q, m)); x += W - 120
    return out


# ---- wood: raw strips, grain along u, 1024 px a metre
def strips(high, n, seed):
    """n strips of old grey wood, <high> px, 2 m long"""
    global R; R = np.random.default_rng(seed)
    rough = Skin.load('rough_wood', 1024).turn()                 # here a metre across: cracks as in a log
    planks = Skin.load('old_planks_02', 2048).turn()             # 2 m, seven planks
    grey = Skin.load('wood_planks_grey', 1536).turn()            # 1.5 m, five planks
    out = []
    for i in range(n):
        k = i % 4
        if k in (0, 2): t = longer(rough.cut(int(R.integers(1024)), int(R.integers(1024)), high, 1024), 2048)
        elif k == 1:
            p = 2048 / 7; t = longer(planks.cut(int(p * int(R.integers(7)) + 14 + R.random() * max(0, p - 28 - high)) - 0, 0, high, 2048), 2048)
        else:
            p = 1536 / 5; t = longer(grey.cut(int(p * int(R.integers(5)) + 14 + R.random() * max(0, p - 28 - high)), 0, high, 1536), 2048)
        t = t.flip(R.random() < .5, R.random() < .5)
        # silver where the sun has it, brown where the rain does not reach
        tone = np.float32([.262, .240, .213]) * R.uniform(.82, 1.16) * np.float32([1 + R.uniform(-.03, .06), 1, 1 - R.uniform(-.02, .10)])
        t.level(tone, keep={0: .35, 2: .35, 1: .35, 3: .25}[k], contrast={0: .8, 2: .8, 1: 1., 3: .75}[k])
        t.c *= (1 + .10 * noise(high, 2048, 14, 260, int(R.integers(1 << 30))))[..., None]
        t.n[..., :2] *= 1.15; t.r = np.clip(t.r * .3 + .62, 0, 1); out.append(t)
    return out


def ends(size, n):
    """sawn and axe-cut ends of logs: rings, checks that run out from the heart, grey with age"""
    R = np.random.default_rng(5); y, x = (np.mgrid[0:size, 0:size] + .5) / size * 2 - 1; out = Skin.plain(size, size * n)
    for i in range(n):
        cx, cy = R.uniform(-.16, .16, 2); dx, dy = x - cx, y - cy; d = np.hypot(dx, dy) * (1 + .035 * noise(size, size, 40, 40, 70 + i)); an = np.arctan2(dy, dx); rings = R.uniform(15, 22)
        ring = np.clip(np.sin(d ** .85 * rings * 2 * np.pi + 1.2 * noise(size, size, 60, 60, 90 + i)) * .5 + .5, 0, 1) ** 1.6
        g = .72 + .22 * ring + .07 * noise(size, size, 1.2, 1.2, 7 + i) - .16 * np.clip(d - .75, 0, 1); deep = np.zeros((size, size))
        for k in range(R.integers(4, 9)):          # one wide check to the bark, some fine ones
            a0 = R.uniform(-np.pi, np.pi); far = R.uniform(.35, .75) if k else 1.3; wide = R.uniform(.010, .020) if k else R.uniform(.035, .060); bend = R.normal() * .12
            q = (an - a0 - bend * d + np.pi) % (2 * np.pi) - np.pi; near = R.uniform(.05, .3) if k else .0; w = wide * np.clip((d - near) * 1.3, 0, 1) * np.clip((far - d) * 5, 0, 1)
            deep = np.maximum(deep, np.clip(1.25 - np.abs(q * d) / np.maximum(w, 1e-4), 0, 1) * (np.abs(q) < 1) * (w > .002))
        g = nd.gaussian_filter(g, .6) * (1 - .85 * nd.gaussian_filter(deep, .7)); grey = R.uniform(.25, .75); col = (np.float32([.235, .195, .145]) * (1 - grey) + np.float32([.185, .175, .160]) * grey) * R.uniform(.8, 1.15)
        h = nd.gaussian_filter(g, 1.); s = slice(i * size, (i + 1) * size); out.c[:, s] = np.clip(col * g[..., None] * 1.15, 0, 1); out.n[:, s, 0] = -nd.sobel(h, 1) * 1.6; out.n[:, s, 1] = nd.sobel(h, 0) * 1.6; out.r[:, s] = .9; out.a[:, s] = 1 - .7 * deep
    return out


def logs():
    s = strips(256, 7, 11); t = Skin.plain(2048, 2048); w = Skin.plain(2048, 2048)
    for i in range(7): t.put(i * 256, 0, s[i])
    t.put(7 * 256, 0, ends(256, 8)); t.save('log')
    # the same logs as a wall seen from afar: round, a dark gap with moss between them
    s.append(s[2].flip(True, True)); y = (np.arange(256) + .5) / 128 - 1; bow = np.clip(np.abs(y), 0, .97)
    for i in range(8):
        q = s[i].each(np.copy); jag = np.clip(1 + .05 * noise(256, 2048, 3, 120, 50 + i), .9, 1.1); b = np.clip(np.abs(y)[:, None] * jag, 0, .985)
        q.n[..., 1] += (-np.sign(y)[:, None] * b / np.sqrt(1 - b * b) * .62).astype(np.float32)
        shade = np.clip((1 - b) / .16, 0, 1) ** .8; lower = np.clip(1 - .28 * np.clip(y, 0, 1) ** 2, 0, 1)[:, None]
        q.c *= ((.16 + .84 * shade) * lower)[..., None].astype(np.float32); q.a = (q.a * (.25 + .75 * shade)).astype(np.float32); w.put(i * 256, 0, q)
    w.save('logwall')


def boards():
    s = strips(128, 16, 23); t = Skin.plain(2048, 2048); y = np.arange(128)
    edge = np.clip(np.minimum(y, 127 - y) / 3.5, 0, 1)[:, None].astype(np.float32)
    for i in range(16):
        s[i].c *= (.10 + .90 * edge)[..., None]; s[i].a *= .3 + .7 * edge
        s[i].n[..., 1] += np.where(y < 4, 1., np.where(y > 123, -1., 0))[:, None].astype(np.float32); t.put(i * 128, 0, s[i])
    t.save('wood')


def paint():
    """old oil paint on wood, white: its colour comes with the mesh"""
    s = strips(256, 4, 31); t = Skin.plain(1024, 1024)
    for i in range(4): t.put(i * 256, 0, s[i].cut(0, 300, 256, 1024))
    t = longer(t, 1024, 100) if False else t
    p = lin(pic('wood_peeling_paint_weathered', 'c', 1024)); bare = p[..., 0] - p[..., 2]; bare = (bare - np.quantile(bare, .80)) / (np.quantile(bare, .97) - np.quantile(bare, .80))
    bare = np.clip(bare + .25 * noise(1024, 1024, 40, 90, 5) - .15, 0, 1).astype(np.float32); g = t.c.mean(-1); g = g / nd.gaussian_filter(g, 30, mode='wrap')
    coat = Skin((np.float32([.70, .685, .64]) * (np.clip(g, .3, 1.3) ** .35 * (1 + .05 * noise(1024, 1024, 60, 60, 6)))[..., None]).astype(np.float32), t.n * np.float32([.5, .5, 1]), np.full_like(t.r, .55), t.a)
    t.c *= 1.35; q = coat.mix(t, bare); d = nd.gaussian_filter(bare, 1.); q.n[..., 0] += nd.sobel(d, 1) * .35; q.n[..., 1] -= nd.sobel(d, 0) * .35; q.save('paint')


def tile_y(t, keep, lap):
    """an endless piece out of the middle of a picture, over v"""
    y0, y1 = keep; h = y1 - y0; a = t.each(lambda q: q[y0:y1 - lap].copy()); m = np.zeros((h - lap, t.r.shape[1]), np.float32)
    m[:lap] = (np.linspace(1, 0, lap)[:, None]) ; tail = t.each(lambda q: np.concatenate([q[y1 - lap:y1], q[y0 + lap:y1 - lap]], 0)); return a.mix(tail, m)


def fit(t, size):
    def f(a):
        if a.ndim == 2: return np.asarray(Image.fromarray(a.astype(np.float32)).resize((size, size), Image.LANCZOS))
        return np.stack([np.asarray(Image.fromarray(a[..., i].astype(np.float32)).resize((size, size), Image.LANCZOS)) for i in range(a.shape[-1])], -1)
    return t.each(f)


def thatch():
    """rye straw some ten to thirty years on the roof: grey, brown in the wet hollows, moss"""
    a = fit(tile_y(Skin.load('reed_roof_04', 2048), (230, 2030), 260), 2048); b = fit(tile_y(Skin.load('reed_roof_03', 2048), (560, 2040), 220), 2048)
    c = Skin.load('thatch_roof_angled', 1024).cut(0, 0, 2048, 2048)
    a.level([.205, .180, .145], keep=.35, contrast=1.55, blur=60); b.level([.162, .143, .106], keep=.8, contrast=1.6, blur=60); c.level([.150, .138, .121], keep=.25, contrast=1.3, blur=60)
    m = np.clip(.42 + .30 * noise(2048, 2048, 120, 90, 3), 0, .85); t = a.mix(b, m); m = np.clip(.30 + .22 * noise(2048, 2048, 60, 40, 4), 0, .7); t = t.mix(c, m)
    t.n[..., :2] *= 1.7; t.r = np.clip(t.r * .2 + .78, 0, 1)
    cush = np.clip(noise(2048, 2048, 9, 7, 21) * .5 + noise(2048, 2048, 34, 26, 22) * .6 + noise(2048, 2048, 150, 150, 23) * .45 - 1.42, 0, 1); q = cush[..., None]; g = t.c.mean(-1, keepdims=True)
    t.c = (t.c * (1 - q) + np.float32([.105, .115, .040]) * (.55 + g / g.mean() * .55) * q).astype(np.float32); d = nd.gaussian_filter(cush, 2.) * 3; t.n[..., 0] -= nd.sobel(d, 1) * .6; t.n[..., 1] += nd.sobel(d, 0) * .6; t.a = np.clip(t.a * .7 + .3, 0, 1)
    t.c *= (1 + .08 * noise(2048, 2048, 160, 160, 9))[..., None]; t.save('thatch')


def fringe():
    """straw ends hanging over the eaves, with alpha; 1 m wide, 0.5 m high, roots at the top"""
    h, w = 512, 1024; al = np.zeros((h, w), np.float32); r = np.random.default_rng(8); t = Skin.plain(h, w); t.c[:] = np.float32([.05, .043, .032])
    for i in range(1500):          # back to front, the later ones lie on top and are brighter
        f = i / 1500; x0 = r.uniform(0, w); L = h * (r.uniform(.12, .55) if i % 7 else r.uniform(.5, .97)); lean = r.normal() * .10; b = r.normal() * .10; wd = r.uniform(1.3, 2.6); g = r.uniform(.55, 1.2) * (.45 + .55 * f); hue = r.uniform(0, 1)
        yy = np.arange(int(L)); xx = x0 + lean * yy + b * yy * yy / h; col = (np.float32([.235, .195, .135]) * (1 - hue) + np.float32([.185, .170, .145]) * hue) * g
        for k in range(-3, 4):
            cov = np.clip(wd - abs(k) + .5, 0, 1); xi = (np.round(xx).astype(int) + k) % w
            if cov < .5: continue
            al[yy, xi] = 1; round_ = k / wd; t.c[yy, xi] = col * (1 - .5 * round_ * round_) * np.linspace(.75, 1.05, len(yy))[:, None]; t.n[yy, xi, 0] = round_ * .7
    t.r[:] = .95; t.c = nd.gaussian_filter(t.c, (1, .6, 0)); t.alpha = nd.gaussian_filter(al, .5); t.save('fringe')


def shingle():
    t = Skin.load('grey_roof_01', 2048).level([.178, .172, .162], keep=.35, contrast=.95); m = np.clip(.5 + .35 * noise(2048, 2048, 200, 30, 12), 0, 1)[..., None]
    t.c *= (1 - m * np.float32([.05, .09, .15])).astype(np.float32); t.n[..., :2] *= 1.2; t.r = np.clip(t.r * .3 + .6, 0, 1); t.save('shingle')


def stone():
    """field stones split and laid in lime: every stone has a colour of its own"""
    t = Skin.load('rock_wall_12', 2048); g = t.c.mean(-1); warm = nd.gaussian_filter(t.c[..., 0] / np.clip(t.c[..., 2], 1e-3, None), 2); soft = nd.gaussian_filter(g, 5, mode='wrap')
    rock = soft < np.quantile(soft, .56); rock = nd.binary_opening(rock, iterations=5); lab, n = nd.label(rock); pal = np.float32([[.30, .20, .16], [.22, .21, .20], [.27, .25, .23], [.17, .165, .165], [.33, .25, .20], [.24, .22, .185]])
    r = np.random.default_rng(3); tone = np.concatenate([np.ones((1, 3)), pal[r.integers(len(pal), size=n)] * r.uniform(.8, 1.35, (n, 1))]).astype(np.float32)
    m = nd.gaussian_filter(rock.astype(np.float32), 2.5); d = g / np.clip(nd.gaussian_filter(g, 24, mode='wrap'), 1e-3, None)
    lime = np.float32([.235, .212, .175]) * (d ** .8)[..., None] * (1 + .10 * noise(2048, 2048, 30, 30, 2))[..., None]; near = nd.distance_transform_edt(lab == 0, return_distances=False, return_indices=True)
    col = tone[lab[near[0], near[1]]] * .82 * (np.clip(d, .3, 2) ** 1.25)[..., None]; q = m[..., None]; t.c = np.clip(lime * (1 - q) + col * q, 0, .9).astype(np.float32); t.r = np.clip(t.r * .4 + .55, 0, 1); t.save('stone')


def brick():
    t = Skin.load('mixed_brick_wall', 1024); g = t.c.mean(-1); hue = t.c / np.clip(g, 1e-3, None)[..., None]; red = np.clip((hue[..., 0] - 1.12) * 4, 0, 1); lime = np.clip((g - .22) * 5, 0, 1)
    base = np.float32([.225, .098, .062]) * (np.clip(g / .11, .55, 1.5) ** .55)[..., None]; own = t.c * np.float32([1.05, .9, .8]); c = base * .75 + own * .25
    c = c * (1 - lime[..., None]) + np.float32([.33, .29, .25]) * np.clip(g / .3, .6, 1.2)[..., None] * lime[..., None]; seam = pic('mixed_brick_wall', 'h', 1024)[..., 0]
    m = np.clip((np.quantile(seam, .30) - seam) * 9, 0, 1)[..., None]; t.c = (c * (1 - m) + np.float32([.25, .225, .19]) * m).astype(np.float32); t.save('brick')


def tin():
    """sheet iron laid in standing seams 0.5 m apart, once painted; 2 m wide; pale, the colour comes with the mesh"""
    N = 2048; s = fit(Skin.load('rusty_metal_sheet', 1024), N); g = s.c.mean(-1); g = g / nd.gaussian_filter(g, 40, mode='wrap'); r = np.random.default_rng(4); x = np.arange(N); c = np.ones((N, N, 3), np.float32) * np.float32([.47, .47, .455]) * (np.clip(g, .4, 1.8) ** .30)[..., None]
    n = np.zeros((N, N, 3), np.float32); n[..., 2] = 1; rust = np.clip(noise(N, N, 90, 14, 31) * .6 + noise(N, N, 14, 3, 32) * .5 + noise(N, N, 260, 200, 33) * .4 - .85, 0, 1) * .55
    for k in range(4):
        d = x - (256 + 512 * k); n[..., 0] += np.where((d >= -7) & (d < 0), -1.4, np.where((d >= 0) & (d < 7), 1.4, 0)).astype(np.float32); c *= (1 - .55 * np.exp(-((d - 9) / 6.) ** 2) - .25 * np.exp(-((d + 9) / 6.) ** 2))[None, :, None].astype(np.float32); w = (x > 256 + 512 * (k - 1)) & (x <= 256 + 512 * k) if k else (x <= 256) | (x > 1792); c[:, w] *= r.uniform(.90, 1.04)
        for y0 in r.integers(0, 900) + np.array([60, 1080]): q = np.ix_(np.arange(y0, y0 + 5) % N, np.flatnonzero(w)); n[q + (1, )] += .9; c[np.ix_(np.arange(y0 + 5, y0 + 11) % N, np.flatnonzero(w))] *= .65; rust[np.ix_(np.arange(y0 + 6, y0 + 90) % N, np.flatnonzero(w))] += np.linspace(.22, 0, 84)[:, None] * np.clip(noise(84, int(w.sum()), 40, 4, 60 + k) + .3, 0, 1)
    q = np.clip(rust, 0, 1)[..., None].astype(np.float32); c = c * (1 - q) + np.float32([.22, .125, .075]) * (np.clip(g, .4, 1.6) ** .5)[..., None] * q; h = nd.gaussian_filter(noise(N, N, 60, 60, 1), 3) * 6; n[..., 0] -= nd.sobel(h, 1) / 12; n[..., 1] += nd.sobel(h, 0) / 12
    Skin(c.astype(np.float32), n, (.45 + .45 * q[..., 0]).astype(np.float32), np.ones((N, N), np.float32)).save('tin')


def lime():
    """whitewash over rough plaster, grey where the rain got at it"""
    t = Skin.load('white_rough_plaster', 1024); g = t.c.mean(-1); g = g / nd.gaussian_filter(g, 60, mode='wrap'); m = np.clip((np.quantile(g, .06) - g) / .12, 0, 1)[..., None]; w = np.clip(.5 + .4 * noise(1024, 1024, 160, 90, 12), 0, 1)[..., None]
    t.c = (np.float32([.56, .54, .49]) * (np.clip(g, .4, 1.5) ** .45)[..., None] * (1 - .30 * w) * (1 - m) + np.float32([.27, .24, .20]) * m).astype(np.float32); t.n[..., :2] *= .8; t.save('lime')


def signs():
    """lettered boards, one above the other; the letters are drawn with DejaVu Sans Bold"""
    from PIL import ImageDraw, ImageFont
    F = lambda s: ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', s); im = Image.new('RGB', (1024, 1024), (205, 200, 186)); w = ImageDraw.Draw(im); ink = (28, 27, 25)
    w.rectangle((18, 18, 1005, 236), outline=ink, width=9); w.text((512, 126), 'MAĻINOVA', font=F(150), fill=ink, anchor='mm')
    for y, s, way in ((268, 'Dünaburg 13 km', 1), (462, 'Rositten 74 km', -1)): w.rectangle((0, y, 860, y + 176), fill=(196, 178, 128)); w.text((430 - 34 * way, y + 88), s, font=F(78), fill=ink, anchor='mm'); x = 790 if way > 0 else 70; w.polygon([(x, y + 40), (x + 52 * way, y + 88), (x, y + 136)], fill=ink)
    c = lin(np.asarray(im, np.float32) / 255); g = 1 + .10 * noise(1024, 1024, 4, 160, 3) + .10 * noise(1024, 1024, 120, 120, 4); wear = np.clip(noise(1024, 1024, 6, 40, 5) * .6 + noise(1024, 1024, 60, 60, 6) * .5 - 1.35, 0, 1)[..., None]
    wear = wear * (1 - .9 * nd.gaussian_filter(nd.grey_dilation((c.mean(2) < .1).astype(np.float32), 9), 2))[..., None]        # the letters stay readable
    s = Skin.plain(1024, 1024); s.c = np.clip(c * g[..., None] * (1 - wear) + np.float32([.20, .175, .145]) * wear, 0, 1).astype(np.float32); h = nd.gaussian_filter(noise(1024, 1024, 4, 160, 3), 1) * 3; s.n[..., 1] += (nd.sobel(h, 0) / 12).astype(np.float32); s.r[:] = .6; s.save('signs')


def glass():
    """what a man sees of a window by day: the dark room, a half curtain, the sash. 1 m; upper row the panes alone, lower row with
    the bars in it. Four rooms of 0.25 x 0.5 m each."""
    t = Skin.plain(1024, 1024, .12); r = np.random.default_rng(6); t.c[:] = (.012, .013, .014)
    for i in range(4):
        x0 = i * 256; y, x = np.mgrid[0:512, 0:256]; u = x / 256; v = y / 512; c = np.ones((512, 256, 3)) * (.010 + .012 * v[..., None]) * np.float32([1, 1.02, 1.0])
        if i < 3:
            fold = .5 + .5 * np.sin(u * 2 * np.pi * r.uniform(7, 11) + 2 * np.sin(u * 9 + i)); cloth = np.float32([.42, .41, .38]) * (.45 + .55 * fold[..., None]); lace = ((x // 10 + y // 10) % 2 == 0) & (v > .92)
            top = [.48, .55, .06][i] + .006 * np.sin(u * 40); side = np.abs(u - .5) > ([0, 0, .27][i] + .05 * v if i == 2 else -1); m = (v > top) & (v < .96) & side; c[m] = cloth[m] * .55
        if i == 3: c += (np.exp(-((u - .3) / .10) ** 2 - ((v - .78) / .09) ** 2) * .05)[..., None] * np.float32([1, .35, .2])      # a pot of geranium on the sill
        t.c[0:512, x0:x0 + 256] = c; d = c.copy(); bar = (np.abs(u - .5) < .032) | (np.abs(v - .34) < .014) | (np.abs(v - .67) < .014) | (np.minimum(u, 1 - u) < .055) | (np.minimum(v, 1 - v) < .03); d[bar] = (.52, .50, .46); t.c[512:, x0:x0 + 256] = d
        t.r[512:, x0:x0 + 256][bar] = .6
    w = nd.gaussian_filter(r.normal(size=(1024, 1024)), 40, mode='wrap'); w /= w.std(); t.n[..., 0] = -nd.sobel(w, 1) * .10; t.n[..., 1] = nd.sobel(w, 0) * .10; t.save('glass')


if __name__ == '__main__':
    todo = sys.argv[3:] or ['logs', 'boards', 'paint', 'thatch', 'fringe', 'shingle', 'stone', 'brick', 'tin', 'lime', 'signs', 'glass']
    for f in todo: globals()[f]()
