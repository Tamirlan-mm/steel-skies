"""What a blow on the armour does to the ears, made by reckoning: no recording is used.
bell_1..3   a thick plate struck from outside, heard within: the bending modes of a plate a metre
            and a half by one, 8 cm thick, welded in at its edges, so that the high ones die at once
rip_1..3    a round comes through: the crack, the thump of the air, splinters rattling on steel
burst_1..2  high explosive on the plates or beside them: one deep blow, then splinters "like peas"
ears.bin    the ringing afterwards, 4 to 6 kHz, not the same in both ears: a loop of 4 s, bare 16-bit
            samples for two sides at 32 kHz
usage: python3 tools/godot/ears.py godot/assets/extra"""
import os, subprocess, sys
import numpy as np
OUT = sys.argv[1]
R = 44100


def mp3(name, y):
    y = np.tanh(y / np.abs(y).max() * 1.6) / np.tanh(1.6) * .94
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', '112k', '-f', 'mp3', f'{OUT}/snd_{name}.bin'], input=y.astype(np.float32).tobytes(), check=True)


def band(y, low, high):
    F = np.fft.rfft(y); f = np.fft.rfftfreq(len(y), 1 / R)
    return np.fft.irfft(F / np.sqrt(1 + (low / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / high) ** 6), len(y))


def plate(rng, a, b, thick, long, t60):
    """struck at a place of its own: that sets which modes sound"""
    n = int(long * R); t = np.arange(n) / R; y = np.zeros(n)
    x0, y0, x1, y1 = rng.uniform(.18, .82, 4)
    base = .4535 * 5400 * thick
    for i in range(1, 9):
        for k in range(1, 7):
            f = base * ((i / a) ** 2 + (k / b) ** 2) * rng.uniform(.97, 1.03)
            if f > 9000: continue
            g = np.sin(i * np.pi * x0) * np.sin(k * np.pi * y0) * np.sin(i * np.pi * x1) * np.sin(k * np.pi * y1)
            fall = 6.91 / (t60 * (300 / f) ** .62)
            y += g * np.sqrt(f / base) / (1 + (f / 5200) ** 2) * np.sin(2 * np.pi * f * t + rng.uniform(0, .6)) * np.exp(-fall * t)
    return y / np.abs(y).max()


def click(rng, n, ms, low, high):
    """a blow of so many thousandths of a second"""
    t = np.arange(n) / R
    y = band(rng.standard_normal(n) * np.exp(-t / (ms / 1000)), low, high)
    return y / np.abs(y).max()


rng = np.random.default_rng(34)
for i, (a, b, thick, t60) in enumerate([(1.5, 1.0, .080, 1.9), (1.9, .85, .080, 1.6), (1.3, 1.1, .100, 2.1)]):
    n = int(2.6 * R)
    y = plate(rng, a, b, thick, 2.6, t60) * .75 + click(rng, n, 1.6, 300, 14000) * 1.0
    t = np.arange(n) / R
    y += np.sin(2 * np.pi * (62 - 14 * np.minimum(t, .3)) * t) * np.exp(-t / .11) * .8      # the hull itself gives
    y[-R // 4:] *= np.linspace(1, 0, R // 4) ** 2
    mp3(f'bell_{i + 1}', y)
for i in range(3):
    n = int(2.0 * R); t = np.arange(n) / R
    y = click(rng, n, 2.4, 200, 16000) * 1.5 + click(rng, n, 28, 40, 900) * 1.1 + plate(rng, 1.5, 1.0, .08, 2.0, .9) * .5
    for k in range(rng.integers(26, 40)):          # splinters and scale on the far wall and the floor
        at = int((.012 + rng.exponential(.16)) * R); m = min(int(.09 * R), n - at)
        if m < 200: continue
        s = np.arange(m) / R; f = rng.uniform(1900, 7600)
        y[at:at + m] += (np.sin(2 * np.pi * f * s) + .6 * np.sin(2 * np.pi * f * 1.53 * s)) * np.exp(-s / rng.uniform(.004, .018)) * rng.uniform(.05, .32) * np.exp(-at / R / .5)
    y[-R // 4:] *= np.linspace(1, 0, R // 4) ** 2
    mp3(f'rip_{i + 1}', y)
for i in range(2):
    n = int(2.2 * R); t = np.arange(n) / R
    f = 44 - 6 * i; y = np.sin(2 * np.pi * (f * t + 26 * .05 * (1 - np.exp(-t / .05)))) * np.exp(-t / .24) * 1.5
    y += click(rng, n, 55, 30, 500) * 1.2 + click(rng, n, 2.0, 200, 5000) * .7 + plate(rng, 1.7, 1.0, .08, 2.2, 1.1) * .3
    for k in range(rng.integers(30, 46)):
        at = int((.05 + rng.exponential(.12)) * R); m = min(int(.06 * R), n - at)
        if m < 200: continue
        q = np.arange(m) / R; f = rng.uniform(900, 3200)
        y[at:at + m] += np.sin(2 * np.pi * f * q) * np.exp(-q / rng.uniform(.003, .010)) * rng.uniform(.04, .20)
    y[-R // 4:] *= np.linspace(1, 0, R // 4) ** 2
    mp3(f'burst_{i + 1}', y)
# the ringing: a few high notes that beat against each other, over a narrow hiss. Whole turns
# in four seconds, so that the loop has no seam
r, long = 32000, 4; n = r * long; t = np.arange(n) / r; sides = []
for notes, mid in [([(4630, .50, 0), (4630.75, .28, 1), (5710, .34, 2), (5711.25, .16, .5)], 5000), ([(4410, .42, .3), (4411, .24, 2), (5480, .30, 1), (5480.5, .20, 0)], 4750)]:
    y = sum(g * np.sin(2 * np.pi * round(f * long) / long * t + p) for f, g, p in notes)
    F = np.zeros(n // 2 + 1, complex); f = np.fft.rfftfreq(n, 1 / r)
    F[1:] = np.exp(2j * np.pi * rng.random(n // 2)) * np.exp(-((f[1:] - mid) / 420) ** 2)
    h = np.fft.irfft(F, n); y += h / np.abs(h).max() * .8
    sides.append(y / np.abs(y).max() * (20000 if not sides else 15000))
np.stack(sides, 1).astype('<i2').tofile(f'{OUT}/ears.bin')
for k in ['snd_bell_1', 'snd_bell_2', 'snd_bell_3', 'snd_rip_1', 'snd_rip_2', 'snd_rip_3', 'snd_burst_1', 'snd_burst_2', 'ears']: print(k, os.path.getsize(f'{OUT}/{k}.bin') // 1024, 'KB')
