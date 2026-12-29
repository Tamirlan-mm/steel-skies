"""What a burning tank sounds like, made by reckoning: no recording is used. Those who heard it
tell of small arms cartridges crackling first, then the rounds one by one, dull behind the armour.
cook_1..4     a cartridge bursts in its rack: a short blow inside a steel box, powder that roars off, bits on the walls
powder_1..2   many charges at once: a gush that swells and stands out of the hatches like a blow lamp
crack_1..3    cartridges of the machine guns, like peas in a hot pan
mot_blaze.bin the fire itself: a loop of 6 s, bare 16-bit samples at 32 kHz
usage: python3 tools/godot/blaze.py godot/assets/extra"""
import os, sys
import numpy as np
sys.argv = sys.argv if len(sys.argv) > 1 else sys.argv + ['godot/assets/extra']
from sfx import R, band, click, mp3, plate
OUT = sys.argv[1]
rng = np.random.default_rng(61)


def fades(y, last=.25):
    k = int(last * R); y[-k:] *= np.linspace(1, 0, k) ** 2; return y


for i in range(4):
    n = int(rng.uniform(1.5, 2.1) * R); t = np.arange(n) / R
    f = rng.uniform(58, 82)
    y = np.sin(2 * np.pi * (f * t + 18 * .03 * (1 - np.exp(-t / .03)))) * np.exp(-t / .13) * 1.3
    y += click(rng, n, rng.uniform(9, 20), 60, 1500) * 1.3 + click(rng, n, 1.5, 300, 5000) * .45 + plate(rng, 1.7, 1.0, .08, n / R, 1.0)[:n] * .28
    gas = band(rng.standard_normal(n), 130, 1500); gas /= np.abs(gas).max()
    y += gas * np.clip(t / .03, 0, 1) * np.exp(-t / rng.uniform(.18, .42)) * .8
    for k in range(rng.integers(3, 11)):
        at = int((.04 + rng.exponential(.25)) * R); m = min(int(.07 * R), n - at)
        if m < 200: continue
        q = np.arange(m) / R; g = rng.uniform(1100, 4200)
        y[at:at + m] += np.sin(2 * np.pi * g * q) * np.exp(-q / rng.uniform(.005, .02)) * rng.uniform(.04, .18)
    mp3(OUT, f'cook_{i + 1}', fades(y))
for i in range(2):
    n = int(4.2 * R); t = np.arange(n) / R
    env = np.clip(t / .35, 0, 1) ** 1.5 * np.exp(-np.maximum(t - .9, 0) / 1.1)
    low = band(rng.standard_normal(n), 45, 420); hiss = band(rng.standard_normal(n), 500, 5200)
    beat = 1 + .35 * band(rng.standard_normal(n), 3, 24) / .02 / 3
    y = (low / np.abs(low).max() * 1.2 + hiss / np.abs(hiss).max() * .55) * env * np.clip(beat, .3, 1.8)
    y += click(rng, n, 30, 40, 600) * .8
    mp3(OUT, f'powder_{i + 1}', fades(y, .6))
for i in range(3):
    n = int(1.6 * R); y = np.zeros(n); at = 0
    for k in range(rng.integers(5, 12)):
        at += int(rng.exponential(.13) * R) + 300; m = min(int(.08 * R), n - at)
        if m < 800: break
        y[at:at + m] += click(rng, m, rng.uniform(1.2, 3), 350, 6000) * rng.uniform(.35, 1)
    mp3(OUT, f'crack_{i + 1}', fades(y))
# the fire: whole turns of noise, so that the loop has no seam
r, long = 32000, 6; n = r * long; f = np.fft.rfftfreq(n, 1 / r)
def ring(low, high, slope):
    F = np.exp(2j * np.pi * rng.random(len(f))) * (np.maximum(f, 5) / 100) ** -slope / np.sqrt(1 + (low / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / high) ** 4)
    F[0] = 0; F[-1] = 0; y = np.fft.irfft(F, n); return y / y.std()
flap = np.fft.irfft(np.exp(2j * np.pi * rng.random(len(f))) * ((f > .4) & (f < 9)), n); flap /= flap.std()
y = ring(35, 260, .5) * (1 + .38 * np.clip(flap, -2, 2)) + ring(400, 2600, .4) * .28 * (1 + .25 * np.clip(np.roll(flap, 900), -2, 2))
for k in range(130):
    at = rng.integers(0, n); m = rng.integers(60, 420); s = rng.standard_normal(m) * np.exp(-np.arange(m) / (m / 5)) * rng.uniform(1.0, 4.5)
    y[np.arange(at, at + m) % n] += s
y = np.tanh(y / 5.5); (y / np.abs(y).max() * 26000).astype('<i2').tofile(f'{OUT}/mot_blaze.bin')
for k in sorted(os.listdir(OUT)):
    if k.startswith(('snd_cook', 'snd_powder', 'snd_crack', 'mot_blaze')): print(k, os.path.getsize(f'{OUT}/{k}') // 1024, 'KB')
