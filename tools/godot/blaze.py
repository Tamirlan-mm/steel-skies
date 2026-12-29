"""What a burning tank sounds like, cut from real recordings (public/media/CREDITS.md); nothing in it is
reckoned. Those who heard it tell of small arms cartridges crackling first, then the rounds one by one,
dull behind the armour. No free recording of a burning tank or of its rounds was found, so others stand in:
cook_1..4       a cartridge bursts in its rack: mortar bombs, blasting and the tyres of a burning car, a
                balloon burner for the powder that roars off, scrap iron for the bits on the walls
powder_1..2     many charges at once: the burner of a hot air balloon, slowed, and trees bursting into flame
crack_1..3      cartridges of the machine guns: firecrackers
burst_1..2      high explosive on the plates, heard inside: blasting without its top, iron and pebbles on steel
blast_1..3      the rounds go up together, near: a water tower, a factory and land mines blown up, a charge in
                a hollow tree, the echo, and what comes down again
blast_far_1..2  the same from far away: the factory, a charge in a wood, a quarry, dynamite in the mountains
mot_blaze.bin   the fire itself, a loop of 16 s, bare 16-bit samples at 32 kHz: a burning forest and a bonfire
Every entry: how loud its loudest 0.4 s is and its peak (dB), then the layers: recording, from, length (s),
speed (below 1 = bigger and heavier), dB, start in the mix, low cut and high cut (Hz), and if need be fade in
and fade out (s). A layer starts where it strikes; one that has a fade in starts where it is cut.
usage: python3 tools/godot/blaze.py <folder with <id>.wav, .mp3 or .flac> godot/assets/extra"""
import glob, os, subprocess, sys
import numpy as np
SRC, OUT = sys.argv[1:3]
R = 44100
GAS, POPS, FIRE, TREES = 'aporee_61868', 'aporee_35304', 'aporee_32724', 'nps_maple_torch'
# birds sing over the balloon from 3000 Hz up: it is cut below them, and the hiss comes from the trees
P = {
 'cook_1': (-13, -1, [(426164, .0, 1.5, 1.0, 0, 0, 45, 1300), (855898, 0, 1.2, .85, -7, 0, 70, 1500), (GAS, 178.40, 1.3, .85, -15, .03, 150, 2000, .06, 1.3), (587443, 15.30, .9, .9, -25, .22, 500, 6000, .01, .5)]),
 'cook_2': (-12.5, -1, [(426163, .04, 1.8, 1.05, 0, 0, 45, 1300), (768370, 5.15, 1.6, 1.0, -4, 0, 60, 1800), (GAS, 281.45, 1.6, .85, -14, .04, 150, 2000, .08, 1.6), (587443, 2.42, .8, .85, -26, .30, 500, 6000, .01, .5)]),
 'cook_3': (-13, -1, [(843101, 46.22, 1.0, .72, 0, 0, 40, 6000), (855898, 0, 1.2, .72, -4, 0, 70, 3000), (GAS, 194.80, 1.4, .80, -14, .02, 150, 2000, .05, 1.4), (587443, 10.80, .8, .9, -26, .26, 500, 6000, .01, .5)]),
 'cook_4': (-13, -1, [(73005, .12, 2.1, 1.2, 0, 0, 45, 5000), (843101, 37.70, .7, .60, -4, 0, 60, 6000), (GAS, 157.25, 1.2, .85, -17, .05, 150, 2000, .05, 1.2), (587443, 8.05, .8, .95, -26, .18, 500, 6000, .01, .5)]),
 'powder_1': (-10.5, -1, [(GAS, 281.43, 3.2, .74, 0, 0, 45, 2200, .28, 2.9), (GAS, 195.4, 5.4, 1.25, -2, 0, 600, 3000, .35, 2.9), (TREES, 20.5, 4.3, 1.0, -8, .05, 1500, 11000, .3, 2.9), (FIRE, 22.0, 4.2, 1.0, -5, .1, 900, 9000, .3, 3.0), (855898, 0, 1.2, .60, -4, 0, 40, 600)]),
 'powder_2': (-10, -1, [(GAS, 290.95, 3.3, .74, 0, 0, 45, 2200, .10, 2.4), (GAS, 171.0, 5.2, 1.25, -2, .1, 600, 3000, .5, 2.6), (TREES, 27.5, 4.4, 1.0, -8, .1, 1500, 11000, .5, 2.8), (FIRE, 40.0, 4.3, 1.0, -5, .1, 900, 9000, .5, 2.8), (768370, 5.15, 1.8, .70, -5, 0, 40, 600)]),
 'crack_1': (-22, -1, [(POPS, 230.05, 1.96, 1.3, 0, 0, 900, 11000, None, .24), (POPS, 276.50, .9, 1.6, -5, .50, 1100, 11000)]),
 'crack_2': (-22, -1, [(POPS, 234.05, 2.0, 1.3, 0, 0, 900, 11000), (POPS, 223.10, .8, 1.6, -3, 1.05, 1100, 11000)]),
 'crack_3': (-22, -1, [(POPS, 281.45, 2.1, 1.35, 0, 0, 900, 11000, None, .24), (POPS, 270.95, 1.2, 1.6, -4, .30, 1100, 11000)]),
 'burst_1': (-10, -1, [(73005, .12, 2.0, .82, 0, 0, 22, 900), (768370, 5.15, 1.7, .75, -5, 0, 35, 1500), (587443, 8.05, 1.3, .62, -17, .03, 150, 4000, None, .8), (275727, 1.45, 1.3, .60, -12, .06, 300, 6000)]),
 'burst_2': (-10.5, -1, [(426163, .04, 1.6, .72, 0, 0, 22, 900), (855898, 0, 1.2, .62, -5, 0, 35, 600), (587443, 15.25, 1.2, .60, -19, .04, 150, 4000, None, .8), (275727, .15, 1.0, .50, -11, .05, 300, 6000)]),
 # the burst, the weight under it, its echo, then iron and earth raining down
 'blast_1': (-13, -3, [(866989, 181.0, 4.6, .85, 0, 0, 25, 9000, None, 2.8), (73005, .12, 3.5, .70, -6, 0, 20, 500), (475780, 3.35, 8.0, .95, -9, .05, 20, 900, .05, 5), (251401, .80, 8.0, .95, -12, .75, 80, 2500, .3, 4),
             (587443, 8.05, 1.9, .62, -14, 1.55, 120, 5000), (587443, 15.25, 1.5, .70, -18, 2.7, 200, 5000), (381645, 20.10, 3.0, .72, -12, 1.9, 60, 4000)]),
 'blast_2': (-13, -3, [(165808, 2.10, 4.8, .80, -3, 0, 25, 7000, None, 2.5), (125937, 9.95, 3.45, .75, 0, 0, 20, 4000, None, 2), (530163, .60, 6.6, .85, -13, .7, 120, 6000, .3, 2), (475780, 2.3, 7.0, .85, -6, .05, 20, 500, .05, 4),
             (587443, 4.60, 2.2, .60, -15, 1.9, 120, 5000), (381645, 28.10, 2.8, .70, -12, 2.4, 60, 4000)]),
 'blast_3': (-13, -3, [(530163, 0, 7.3, .80, 0, 0, 30, 9000, None, 8.6), (73005, .12, 3.5, .60, 1, 0, 20, 600), (475780, 3.35, 8.0, .80, -4, .1, 20, 700, .1, 5), (251401, .16, 8.0, .82, -9, .35, 80, 2500, .2, 4),
             (587443, 2.40, 1.6, .58, -18, 1.4, 120, 5000), (587443, 10.75, 1.2, .62, -23, 2.9, 200, 5000)]),
 'blast_far_1': (-15, -3, [(160798, 0, 2.2, .70, 0, 0, 25, 1800, None, 2.4), (125937, 9.95, 3.45, .75, -5, 0, 35, 2500, None, 2.8), (251401, .80, 8.0, .85, -2, .12, 60, 2500, .12, 4), (475780, 3.35, 8.0, .85, -11, .02, 20, 300, .02, 5)]),
 'blast_far_2': (-16, -3, [(256296, .40, 4.9, .72, 0, 0, 25, 900), (82682, 6.95, 5.0, .75, -1, 0, 20, 1200), (251401, .90, 7.5, .80, -7, .9, 60, 1500, .4, 4)]),
}
# the fire: recording, from, speed, dB, low cut and high cut, where in the turn it closes on itself (s)
TURN, OVER, LOW = 16, 2.0, 32000
BLAZE = [('nps_maple_noon', 34.0, 1.0, 0, 42, 2500, 0), ('nps_maple_torch', 15.0, 1.0, -7, 150, 6000, 5.5), (FIRE, 24.0, .85, -11, 500, 12000, 11), ('nps_maple_torch', 37.5, 1.0, -9, 900, 9000, 8)]
_wav = {}


def wav(i, rate=R):
    if (i, rate) not in _wav:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', glob.glob(f'{SRC}/{i}.*')[0], '-vn', '-ac', '1', '-ar', str(rate), '-f', 'f32le', '-'], stdout=subprocess.PIPE, check=True).stdout
        _wav[i, rate] = np.frombuffer(raw, np.float32)
    return _wav[i, rate]


def slowed(x, speed): return np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)


def sieve(y, low, high, rate=R):
    F = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / rate)
    return np.fft.irfft(F / np.sqrt(1 + (low / np.maximum(f, .1)) ** 6) / np.sqrt(1 + (f / high) ** 6), len(y))


def cut(i, a, n, speed, low, high, rise=None, fall=.12):
    y = slowed(wav(i)[int(a * R):int((a + n) * R)].astype(float), speed)
    if rise is None:                            # a blow: it starts where it strikes, so that the layers strike together
        e = np.abs(y); y = y[max(0, int(np.argmax(e > e.max() * .3)) - int(.004 * R)):]
    y = sieve(np.append(y, np.zeros(R // 4)), low, high)[:len(y)]
    k = min(len(y), int(fall * R)); y[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    e = max(44, int((rise or 0) * R)); y[:e] *= np.sin(np.linspace(0, np.pi / 2, e)) ** 2
    return y / np.abs(y).max()


def loud(y, rate=R, s=.4):
    c = np.cumsum(np.append(0, y ** 2)); n = min(int(s * rate), len(y)); return 10 * np.log10((c[n:] - c[:-n]).max() / n)


def level(y, want, peak, rate=R, s=.4):
    """made so loud, and what stands above the peak is bent over; also how far it stood above, dB"""
    top = 10 ** (peak / 20); y = y / np.abs(y).max(); a, b = -30., 30.
    while b - a > .01:
        g = (a + b) / 2; a, b = (g, b) if loud(top * np.tanh(y * 10 ** (g / 20)), rate, s) < want else (a, g)
    return top * np.tanh(y * 10 ** (a / 20)), a


def write(name, y, rate='112k'):
    p = f'{OUT}/snd_{name}.bin'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', rate, '-f', 'mp3', p], input=y.astype(np.float32).tobytes(), check=True)
    return os.path.getsize(p)


def ring(i, a, speed, low, high, at):
    """a piece as long as the turn, its end laid over its beginning; slow swells evened out"""
    n, x = TURN * LOW, int(OVER * LOW)
    y = slowed(wav(i, LOW)[int((a - .5) * LOW):int((a + (TURN + OVER) * speed + .6) * LOW)].astype(float), speed); y = sieve(y, low, high, LOW)[int(.5 * LOW / speed):][:n + x]
    k = int(1.5 * LOW); c = np.cumsum(np.append(0, np.pad(y ** 2, (k // 2, k - k // 2), 'reflect'))); y = y / ((c[k:] - c[:-k])[:len(y)] / k) ** .4
    w = np.linspace(0, np.pi / 2, x); y[:x] = y[:x] * np.sin(w) + y[n:] * np.cos(w); y = np.roll(y[:n], int(at * LOW))
    y /= y.std(); return 9 * np.tanh(y / 9)     # no single snap that one would know again at every turn


os.makedirs(OUT, exist_ok=True); total = 0
for name, (want, peak, layers) in P.items():
    mix = np.zeros(20 * R); end = 0
    for i, a, n, speed, db, at, low, high, *fades in layers:
        y = cut(i, a, n, speed, low, high, *fades); s = int(at * R); mix[s:s + len(y)] += y * 10 ** (db / 20); end = max(end, s + len(y))
    y, over = level(mix[:end], want, peak); size = write(name, y); total += size
    if '-v' in sys.argv: print(f'{name:12s} {len(y) / R:5.2f} s {size // 1024:4d} KB  {over:5.1f} dB over')
y, over = level(sum(ring(i, a, speed, low, high, at) * 10 ** (db / 20) for i, a, speed, db, low, high, at in BLAZE), -16, -2, LOW, TURN)
(y * 32767).astype('<i2').tofile(f'{OUT}/mot_blaze.bin')
print(len(P), 'sounds,', total // 1024, 'KB; the loop', os.path.getsize(f'{OUT}/mot_blaze.bin') // 1024, 'KB')
