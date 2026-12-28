"""What the instruments of the Tiger need to move: the figures of the counters, the two rings of
the course gyro, the ring of hours in the cupola, and where every pointer stands and by which
scale (the angles were read off the photographs of the panel when the model was built):
    python3 -I tools/godot/dials.py <folder with the Barlow Semi Condensed .woff files>
-> godot/assets/extra/dials.bin (a lossless webp), godot/data/dials.json
Barlow (Jeremy Tribby, OFL 1.1) stands in for the DIN letters of the makers."""
import json, math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__)); GAME = os.path.join(HERE, '../../godot')
FONTS = sys.argv[1]; SS = 3; N = 2048
FONT = {}


def font(w, px):
    k = (w, round(px))
    if k not in FONT: FONT[k] = ImageFont.truetype(f'{FONTS}/barlow-semi-condensed-latin-{w}-normal.woff', k[1])
    return FONT[k]


def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
INK, WHITE, PALE, BLACK, DARK = rgb('17171a'), rgb('e6e3d8'), rgb('c9c9c0'), rgb('0e0e10'), rgb('1c2023')
GREEN, RED, ORANGE, CREAM = rgb('3f7d76'), rgb('8c2a24'), rgb('b07a36'), rgb('d9d5c4')


class Sheet:
    """a square of the picture, laid out in millimetres from its middle, x to the right and y up"""
    def __init__(s, w, h, mm, ground):
        s.w, s.h, s.k = w, h, SS * w / mm; s.im = Image.new('RGB', (w * SS, h * SS), ground); s.d = ImageDraw.Draw(s.im)
    def p(s, x, y): return (s.w * SS / 2 + x * s.k, s.h * SS / 2 - y * s.k)
    def tick(s, a, r0, r1, w, c):
        q = math.radians(a); d = (math.sin(q), math.cos(q)); t = (d[1], -d[0])
        s.d.polygon([s.p(r * d[0] + e * t[0], r * d[1] + e * t[1]) for r, e in ((r0, -w / 2), (r1, -w / 2), (r1, w / 2), (r0, w / 2))], fill=c)
    def text(s, t, x, y, high, c, weight=500, wide=1.0):
        f = font(weight, high * s.k / .70); b = f.getbbox(t); w, h = b[2] - b[0], b[3] - b[1]
        m = Image.new('L', (w + 8, h + 8)); ImageDraw.Draw(m).text((4 - b[0], 4 - b[1]), t, font=f, fill=255)
        if wide != 1.0: m = m.resize((max(1, round(m.width * wide)), m.height), Image.LANCZOS)
        X, Y = s.p(x, y); s.im.paste(c, (round(X - m.width / 2), round(Y - m.height / 2)), m)
    def ring(s, r0, r1, c):
        (x0, y0), (x1, y1) = s.p(-r1, r1), s.p(r1, -r1); w = max(1, round((r1 - r0) * s.k)); s.d.ellipse((x0, y0, x1, y1), outline=c, width=w)
    def done(s, r=0.0, seed=1):
        """printed enamel is not a flat colour, and the rim of the case keeps the light off the edge"""
        a = np.asarray(s.im.resize((s.w, s.h), Image.LANCZOS), np.float32) / 255; g = np.random.default_rng(seed)
        n = sum(np.asarray(Image.fromarray(g.random((s.h // c + 2, s.w // c + 2)).astype(np.float32)).resize((s.w, s.h), Image.BICUBIC)) * k for c, k in ((3, .4), (17, .35), (90, .25)))
        a = a * (1 + (n - .5)[..., None] * .09)
        if r:
            y, x = np.mgrid[0:s.h, 0:s.w]; d = r - np.hypot(x + .5 - s.w / 2, y + .5 - s.h / 2) * SS / s.k
            a = a * (.35 + .65 * np.clip(d / 3.2 + .06, 0, 1) ** .55)[..., None]
        return Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8))


def polar(a, r): q = math.radians(a); return r * math.sin(q), r * math.cos(q)


# ---- where they stand. The sheet's frame: x left, F ahead, z up; the game's: x, y = z, z = F
g3 = lambda v: np.array([v[0], v[2], v[1]], float)
def stand(o, n, up=(0, 0, 1)):
    """origin; what is right, up and towards him for the man who looks at it"""
    n = g3(n); n /= np.linalg.norm(n); y = g3(up); y = y - n * y.dot(n); y /= np.linalg.norm(y); return g3(o), np.cross(y, n), y, n
PANEL = stand((.196, 2.364, 1.537), (.980, .009, .198), (-.195, -.150, .969))
def pp(u, v, h): o, r, y, n = PANEL; return (o + r * u / 1000 - y * v / 1000 + n * h / 1000, r, y, n)
GYRO = stand((1.004, 2.3000, 1.5690), (-.57, -.82, .0)); GW = .195 / 800 * .812          # the window in the pixels of its photograph
def gy(x, y, h): o, r, u, n = GYRO; return (o + r * (x - 447) * GW + u * (600 - y) * GW + n * h * .812, r, u, n)
CLOCK = stand((.780, .282 + .592, 1.832 + .2140), (-.62, -.78, .06))

SCALES = {
    'rev': [[0, 5], [300, 29], [500, 50], [1000, 97], [1500, 146], [2000, 192], [2500, 237], [3000, 284], [3500, 334]],
    'speed': [[0, 43], [20, 78], [40, 136], [60, 186], [80, 236]],
    'water': [[0, -46], [40, -15], [80, 16], [120, 47]],
    'oil': [[0, 225], [1, 273], [2, 331], [3, 381], [4, 424], [6, 464], [12, 503]],
}
atlas = Image.new('RGB', (N, N)); out = {}; rects = {}
def put(k, im, x, y): atlas.paste(im, (x, y)); rects[k] = [x / N, y / N, im.width / N, im.height / N]
def tell(k, at, r, **more): o, a, b, n = at; out[k] = {'at': o.round(5).tolist(), 'right': a.round(5).tolist(), 'up': b.round(5).tolist(), 'n': n.round(5).tolist(), 'r': r, **more}

# the faces and their figures are the model's own; what is told here is where the pointers stand and what they point at
tell('rev', pp(128, 78, 4.1), .0489, scale=SCALES['rev'], hand=[.0400, .0200, .0011, .0008], pale=1)
tell('speed', pp(238, 31.5, 5.1), .0339, scale=SCALES['speed'], hand=[.0290, .0100, .0009, .0006], pale=0)
out['speed']['drums'] = [{'n': 5, 'x': -8.0, 'step': 4.0, 'y': 11.85, 'w': 3.5, 'h': 5.0, 'last': 1000.0}, {'n': 3, 'x': -1.05, 'step': 5.7, 'y': -13.2, 'w': 5.0, 'h': 6.1, 'last': 100.0}]
tell('water', pp(314, 20, 18.6), .0233, scale=SCALES['water'], hand=[.0185, .0030, .0009, .0005], pale=1)
tell('oil', pp(237.5, 125.5, 3.6), .0248, scale=SCALES['oil'], hand=[.0205, .0085, .0013, .0006], pale=0)
# the turret clock beside the gunner: twelve hours, twelve is straight ahead. Under its glass the model has no dial, so this one is drawn
s = Sheet(700, 700, 88.0, CREAM)
for k in range(24): s.tick(15 * k, 28.6, 32.2 if k % 2 == 0 else 30.8, 1.3 if k % 2 == 0 else .8, INK)
for k in range(12): s.text(str(k or 12), *polar(30 * k, 35.8), 4.7, INK, 600)     # the case leaves 40 mm of it open
s.ring(27.9, 28.6, INK)
put('clock', s.done(44.0, 5), 900, 900); o, a, b, n = CLOCK; tell('clock', (o + n * .0074, a, b, n), .0440, pic=rects['clock'])
# the drums' figures, one under the other, and the first once more at the end
s = Sheet(52, 11 * 78, 4.0, BLACK)
for k in range(11): s.text(str(k % 10), 0, (5 - k) * 6.0, 4.3, WHITE)
put('drum', s.done(0, 6), 8, 560 + 344)
# "Frei": the gyro runs free
s = Sheet(160, 160, 19.6, CREAM); s.text('Frei', 0, 0, 5.6, INK); put('frei', s.done(9.8, 7), 1600, 900)
tell('frei', gy(720, 665, .0066), .0098 * .812)
# the gyro's two rings, unrolled: twelve hours, falling to the right as he sees them
for k, y, g, c, dy in (('order', 1850, rgb('97937f'), INK, 1), ('course', 1950, ORANGE, INK, -1)):
    s = Sheet(N, 96, 12 * 133, g)
    for q in range(48):
        x = (24 - q) * 133 / 4; big = q % 4 == 0
        for off in (0, -12 * 133, 12 * 133):
            X = x + off
            s.d.rectangle((*s.p(X - (4 if dy > 0 else 3.2) / 2, dy * (-36) + (12 if not (q % 2) else 8)), *s.p(X + (4 if dy > 0 else 3.2) / 2, dy * (-36) - (12 if not (q % 2) else 8))), fill=c)
            if big: s.text(str((q // 4) or 12), X, dy * 10, 38, c, 600)
    put(k, s.done(0, 8), 0, y)
out['order'] = {'half': 153, 'r': 275, 'hours': 133}
tell('window', gy(449, 407, .0046), .0, w=306 * GW, h=170 * GW, split=93 / 170)
tell('hair', gy(448, 406, .0056), .0, w=.0006, h=162 * GW)
tell('phases', gy(446, 589, .0096), .0, dots=[[(x - 446) * GW, (589 - y) * GW] for x, y in ((383, 600), (446, 566), (511, 601))], dot=.0022 * .812)
tell('warn', gy(150, 440, .0046), .0078 * .812)
# the ring in the cupola: hours painted on its flat under side, where the pointer on the roof stands
# (tiger1.info, Traverse-indicator: "numbers painted on the rotating ring"). Pale on dark is taken from
# the one pale figure left on the museum's ring; six strips of two hours each, true to size
R0, R1 = .3216, .3334; WIDE = 2 * math.pi * 327.5 / 6; TALL = (R1 - R0) * 1000; HIGH = round(N * TALL / WIDE)
rects['ring'] = []
for row in range(6):
    s = Sheet(N, HIGH, WIDE, rgb('2b2a28')); mid = -6 + 2 * row + 1          # the hour in the middle of the strip
    for q in range(-5, 6):
        X = q / 4 * WIDE / 2; big = q % 4 == 0; w = 1.1 if big else .7
        s.d.rectangle((*s.p(X - w / 2, TALL / 2), *s.p(X + w / 2, TALL / 2 - (3.4 if big else 2.2))), fill=WHITE)
    for k in (-1, 0, 1): s.text(str((mid + k) % 12 or 12), k * WIDE / 2, -1.6, 6.4, WHITE, 700)
    im = s.done(0, 9); atlas.paste(im, (0, row * (HIGH + 6))); rects['ring'].append([0, row * (HIGH + 6) / N, 1, HIGH / N])
out['ring'] = {'at': [.545, 1.832 + .7567, .282 - .422], 'r0': R0, 'r1': R1}
# a white corner for whatever has only its own colour
atlas.paste((255, 255, 255), (N - 64, 1000, N, 1064)); rects['white'] = [(N - 32) / N, 1032 / N, 0, 0]
out['frei']['pic'] = rects['frei']
out['pics'] = {k: rects[k] for k in ('drum', 'order', 'course', 'ring', 'white')}
atlas.save(os.path.join(GAME, 'assets/extra/dials.bin'), 'WEBP', lossless=True, method=4)
json.dump(out, open(os.path.join(GAME, 'data/dials.json'), 'w'), indent=1)
if len(sys.argv) > 2: atlas.save(sys.argv[2])
print({k: v.get('at') for k, v in out.items() if isinstance(v, dict)})
