"""What rounds leave on armour, drawn from measurements.

    python tools/godot/marks.py

The sizes come from photographs of struck armour, measured in calibres of the round:
the hole of a penetration 1.1-1.2, its chipped rim 1.7-1.8, the ring of burnt and
flaked paint 1.9-2.2; a round that stopped leaves a crater 1.2-1.4 across with a small
dark middle; a ricochet ploughs a gouge three times as long as wide, 0.9-1.0 wide,
rippled across, with a lip at its far end. Nothing here is a piece of a photograph.
Each picture: <kind>_<n>_{c,n,o} = colour + cover, normal, occlusion/roughness/metal.
"""
import os
import numpy as np
from PIL import Image

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../godot/assets/marks'))
N = 512
st = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
mix = lambda a, b, t: a + (b - a) * t[..., None]
BARE, FRESH, SOOT, RUST, PRIMER = (np.array(c, float) / 255 for c in ((150, 146, 140), (196, 192, 186), (22, 20, 19), (92, 58, 38), (104, 52, 38)))


def noise(rng, wide, tall=None, octaves=5):
    """Smooth value noise, `wide` cells across."""
    tall = tall or wide; out = np.zeros((N, N)); amp = 1; total = 0
    for o in range(octaves):
        a, b = int(tall * 2 ** o), int(wide * 2 ** o)
        if max(a, b) > N: break
        g = rng.random((a + 2, b + 2)); y = np.linspace(0, a, N, endpoint=False); x = np.linspace(0, b, N, endpoint=False)
        i, j = y.astype(int), x.astype(int); fy, fx = st(0, 1, y - i)[:, None], st(0, 1, x - j)[None]
        out += amp * ((g[i][:, j] * (1 - fx) + g[i][:, j + 1] * fx) * (1 - fy) + (g[i + 1][:, j] * (1 - fx) + g[i + 1][:, j + 1] * fx) * fy); total += amp; amp *= .55
    return out / total


def ragged(rng, ang, k, amp):
    """A radius that is not quite round: 1 +- amp."""
    r = np.ones_like(ang)
    for i in range(2, k): r += amp / i ** .7 * np.cos(i * ang + rng.random() * 6.28) * rng.uniform(.4, 1)
    return r


def save(name, col, cover, height, ao, rough, metal, metres=1.0):
    gy, gx = np.gradient(height); n = np.dstack([-gx, gy, np.full_like(gx, 1 / N * metres)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    e = np.minimum.reduce([np.arange(N), N - 1 - np.arange(N)]); edge = st(0, 14, np.minimum(e[:, None], e[None]))
    u8 = lambda a: (np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)
    Image.fromarray(np.dstack([u8(col), u8(cover * edge)])).save(f'{OUT}/{name}_c.png')
    Image.fromarray(u8(n * .5 + .5)).save(f'{OUT}/{name}_n.png'); Image.fromarray(u8(np.dstack([ao, rough, metal]))).save(f'{OUT}/{name}_o.png')


def field(span):
    a = (np.arange(N) + .5) / N * span - span / 2; x, y = np.meshgrid(a, -a); return x, y, np.hypot(x, y), np.arctan2(y, x)


def cracks(rng, x, y, r0, count, reach):
    """Thin branching cracks out of the rim."""
    d = np.full_like(x, 9.)
    for c in range(count):
        th = rng.random() * 6.28; p = np.array([np.cos(th), np.sin(th)]) * r0
        for s in range(9):
            q = p + np.array([np.cos(th), np.sin(th)]) * reach / 9 * rng.uniform(.6, 1.3); e = q - p; t = np.clip(((x - p[0]) * e[0] + (y - p[1]) * e[1]) / (e @ e), 0, 1)
            d = np.minimum(d, np.hypot(x - p[0] - e[0] * t, y - p[1] - e[1] * t) + .004 * s); p = q; th += rng.normal(0, .45)
    return st(.028, .008, d)


def pen(i):
    rng = np.random.default_rng(100 + i); x, y, r, a = field(4.4); n = noise(rng, 9); f = noise(rng, 34)
    hole = .575 * ragged(rng, a, 9, .035); rim = .875 * ragged(rng, a, 15, .13); burn = 1.05 * ragged(rng, a, 12, .16)
    inside = st(hole + .015, hole - .02, r); chip = st(rim + .02, rim - .03, r + (f - .5) * .1); ring = st(burn + .16, burn - .1, r + (n - .5) * .55); soot = st(2.0, .75, r + (n - .5) * .7) * .5
    crack = cracks(rng, x, y, .6, 2 + i % 2, rng.uniform(.6, 1.1)) * (1 - inside)
    h = -.55 * inside - chip * (1 - inside) * (.10 * st(rim, hole, r) + .07 * f) + .035 * st(.1, 0, np.abs(r - rim - .03)) - .03 * crack + ring * (f - .5) * .012
    col = mix(np.broadcast_to(SOOT, (N, N, 3)), PRIMER * .55, ring * st(.45, .62, f)); col = mix(col, BARE * (.75 + .5 * f)[..., None], chip); col = mix(col, FRESH, st(.07, .0, np.abs(r - hole - .06)) * .8); col = mix(col, SOOT * .3, np.maximum(inside, crack))
    metal = chip * (1 - inside) * .92; save(f'pen_{i}', col, np.maximum.reduce([inside, chip, ring * .93, soot, crack]), h, 1 - .95 * inside - .2 * chip * (1 - inside), .85 - .45 * chip * (1 - inside), metal, 4.4)


def scorch(i):
    """Round a hole that is a hole (view/breach.gd): burnt paint, flakes knocked off down to
    the steel, soot. The crater itself, 0.9-1.2 calibres from the middle, is a mesh."""
    rng = np.random.default_rng(150 + i); x, y, r, a = field(4.4); n = noise(rng, 9); f = noise(rng, 34); g = noise(rng, 70)
    ray = noise(rng, 30, 1)[0][((a / 6.2832 + .5) * (N - 1)).astype(int)]
    burn = 1.30 * ragged(rng, a, 13, .16); flake = 1.22 * ragged(rng, a, 16, .20)
    ring = st(burn + .2, burn - .12, r + (n - .5) * .6); off = st(flake + .03, flake - .03, r + (f - .5) * .34); far = st(.66, .70, f * .6 + g * .4) * st(1.9, 1.2, r + (n - .5) * .5)
    soot = st(2.05, .9, r * (1 + .35 * (ray - .5)) + (n - .5) * .7) * .55; crack = cracks(rng, x, y, 1.05, 1 + i, rng.uniform(.3, .6))
    col = mix(np.broadcast_to(SOOT, (N, N, 3)), PRIMER * .5, ring * st(.45, .62, f)); bare = np.maximum(off, far)
    col = mix(col, BARE * (.55 + .6 * g)[..., None], bare); col = mix(col, RUST * .8, off * st(.55, .7, n)); col = mix(col, SOOT * .3, crack)
    save(f'hole_{i}', col, np.maximum.reduce([bare * .96, ring * .9, soot, crack]), -bare * .012 - crack * .03 + ring * (f - .5) * .008, 1 - .1 * bare, .85 - .32 * bare, bare * .8, 4.4)


def dent(i):
    rng = np.random.default_rng(200 + i); x, y, r, a = field(3.6); n = noise(rng, 8); f = noise(rng, 30)
    rim = .65 * ragged(rng, a, 10, .07); flake = .92 * ragged(rng, a, 13, .17); d = r / rim; bowl = st(1.04, .96, d)
    core = st(.24, .1, r + (f - .5) * .08); ring = st(flake + .05, flake - .05, r + (n - .5) * .3); soot = st(1.6, .6, r + (n - .5) * .6) * .42
    turned = .5 + .5 * np.sin(r * 74 + f * 5)  # the nose of the round ground itself flat in there
    h = -.2 * bowl * np.clip(1 - d ** 2.4, 0, 1) - .08 * core + .05 * st(.12, 0, np.abs(d - 1.06)) + bowl * (f - .5) * .03
    col = mix(np.broadcast_to(SOOT, (N, N, 3)), PRIMER * .6, ring * st(.4, .6, f)); col = mix(col, BARE * (.8 + .35 * f)[..., None], bowl); col = mix(col, FRESH, st(.13, 0, np.abs(d - .98)) * .85 + bowl * turned * .15); col = mix(col, SOOT, core * .85)
    save(f'nonpen_{i}', col, np.maximum.reduce([bowl, ring * .95, soot]), h, 1 - .45 * bowl * np.clip(1 - d, 0, 1) - .5 * core, .84 - .44 * bowl, .94 * bowl * (1 - .7 * core), 3.6)


def gouge(i):
    """x along the way the round went (to the right), 6 calibres; y across, 2.4 calibres."""
    rng = np.random.default_rng(300 + i); a = (np.arange(N) + .5) / N; u, v = np.meshgrid(a * 6 - 3, -(a * 2.4 - 1.2)); n = noise(rng, 14, 6); f = noise(rng, 60, 24)
    s = np.clip((u + 1.5) / 3.0, -.2, 1.25); wide = .48 * np.sqrt(np.clip(4 * np.clip(s, 0, 1) ** .72 * (1 - np.clip(s, 0, 1) ** 1.9), 0, None)) * (1 + .1 * (noise(rng, 9, 1) - .5)) + 1e-4
    t = np.abs(v + .05 * np.sin(u * 1.3 + i)) / wide; inside = st(1.03, .94, t) * (s > 0) * (s < 1)
    rip = .5 + .5 * np.sin(u * 2 * np.pi / .3 + 2.2 * t ** 2 + f * 1.4); deep = np.clip(1 - t ** 2, 0, 1) * st(0, .35, s) * st(1.02, .8, s)
    lip = st(.17, .02, np.abs(t - 1.1)) * (s > .15) * (s < 1.04) * st(.1, .6, s) + st(.22, .02, np.hypot((u - 1.62) * 1.2, v * .8 - 0)) * .8
    flake = st(1.75, 1.2, t + (n - .5) * 1.3) * (s > -.05) * (s < 1.08); scr = st(.62, .75, noise(rng, 5, 110)) * st(2.7, 1.2, np.abs(u - .4) + (n - .5)) * st(.75, .2, np.abs(v)) * (s > .55)
    h = -.17 * deep * (.78 + .3 * rip) + .06 * np.clip(lip, 0, 1) + (f - .5) * .012 * flake
    col = mix(np.broadcast_to(SOOT * 1.6, (N, N, 3)), PRIMER * .62, st(.42, .6, f) * flake); col = mix(col, BARE * (.78 + .32 * rip + .2 * (f - .5))[..., None], inside); col = mix(col, FRESH, np.clip(np.clip(lip, 0, 1) * .75 + scr * .8 + inside * rip * .25, 0, 1))
    save(f'ricochet_{i}', col, np.clip(np.maximum.reduce([inside, flake * .9, np.clip(lip, 0, 1) * .9, scr * .8]), 0, 1), h, 1 - .35 * deep, .8 - .46 * np.clip(inside + lip, 0, 1), np.clip(.95 * inside + .9 * np.clip(lip, 0, 1) + .8 * scr, 0, 1), 3.6)


def chip(i):
    rng = np.random.default_rng(400 + i); x, y, r, a = field(4.); n = noise(rng, 7); f = noise(rng, 26); k = .62 * ragged(rng, a, 9, .16); lead = st(1.7, .3, r + (n - .5) * 1.3)
    b = st(k + .06, k - .08, r); h = -.14 * b * np.clip(1 - (r / k) ** 2, 0, 1); col = mix(np.broadcast_to(np.array([70, 70, 72]) / 255., (N, N, 3)), BARE * (.9 + .3 * f)[..., None], b); col = mix(col, FRESH, st(.14, 0, np.abs(r - k)) * .7)
    save(f'mg_{i}', col, np.maximum(b, lead * .7), h, 1 - .2 * b, .7 - .3 * b, .9 * np.maximum(b, lead * .5), 4.)


def blast(i):
    rng = np.random.default_rng(500 + i); x, y, r, a = field(2.); n = noise(rng, 6); f = noise(rng, 48); ray = noise(rng, 40, 1)[0][((a / 6.2832 + .5) * (N - 1)).astype(int)]
    s = st(1., .12, r * (1 + .5 * (ray - .5)) + (n - .5) * .5); hit = (st(.70, .78, f) * st(.95, .3, r)); col = mix(np.broadcast_to(SOOT, (N, N, 3)), BARE, hit)
    save(f'blast_{i}', col, np.maximum(s * .86, hit * .9), -hit * .02, 1 - .1 * s, .9 - .4 * hit, hit * .9, 2.)


os.makedirs(OUT, exist_ok=True)
for i in range(3): pen(i); scorch(i); dent(i); gouge(i); chip(i); blast(i)


def smoke():
    """Sixteen puffs to a sheet: red = lit from the right, green = lit from above, blue = depth, cover in alpha."""
    M = N // 1; sheet = np.zeros((4 * 256, 4 * 256, 4))
    for i in range(16):
        rng = np.random.default_rng(700 + i); x, y, r, a = field(2.2); n = noise(rng, 5); f = noise(rng, 14, octaves=5)
        h = np.clip(1 - r ** 2, 0, 1) ** .5 * (.45 + .9 * n) + (f - .5) * .5; h = np.clip(h, 0, 1.4)
        gy, gx = np.gradient(h * N / 5); L = np.sqrt(gx ** 2 + gy ** 2 + 1); cover = st(.12, .95, h * st(1.02, .45, r + (f - .5) * .45))
        t = np.dstack([.5 - gx / L * .5, .5 + gy / L * .5, .35 + .65 * np.clip(h, 0, 1), cover]); t = t[::2, ::2]
        j, k = divmod(i, 4); sheet[j * 256:j * 256 + 256, k * 256:k * 256 + 256] = t
    Image.fromarray((np.clip(sheet, 0, 1) * 255).astype(np.uint8)).save(OUT + '/smoke.png')
    rng = np.random.default_rng(900); x, y, r, a = field(2.); ray = noise(rng, 26, 1)[0][((a / 6.2832 + .5) * (N - 1)).astype(int)]
    g = np.clip(st(1, .0, r * (1 + 1.3 * (ray - .4))) ** 1.6 + st(.35, 0, r), 0, 1); Image.fromarray((np.dstack([g, g ** 1.5 * .8, g ** 3 * .55, g]) * 255).astype(np.uint8)).save(OUT + '/flash.png')


smoke()


def number(text):
    """The number on the enemy's turret: white paint laid on by brush, worn by weather and boots."""
    from PIL import ImageDraw, ImageFont
    f = ImageFont.truetype(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../godot/ui/PTSansNarrow-Bold.ttf'), 330)
    m = Image.new('L', (N, N // 2)); d = ImageDraw.Draw(m); d.text((N / 2, N / 4), text, 255, f, 'mm', stroke_width=5, stroke_fill=255)
    a = np.asarray(m) / 255.; rng = np.random.default_rng(1200); worn = noise(rng, 60)[:N // 2] * .5 + noise(rng, 11)[:N // 2] * .5; streak = noise(rng, 90, 3)[:N // 2]
    a = a * st(.30, .42, worn + .12) * (.82 + .18 * streak); c = np.array([.80, .79, .73]) * (.86 + .2 * worn)[..., None]
    Image.fromarray((np.clip(np.dstack([c, a]), 0, 1) * 255).astype(np.uint8)).save(OUT + '/number.png')


number('214')
