"""Barks: CC0 scans brought to the colour of the living species, and two drawn ones (the white of the birch, the green-grey of the aspen).

  python barks.py <src folder> <out folder>          1024 square, once round and as many metres high as `kit.json` says; tile both ways
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

SRC, OUT = sys.argv[1], sys.argv[2]; N = 1024
os.makedirs(OUT, exist_ok=True)
load = lambda p: np.asarray(Image.open(p).convert('RGB').resize((N, N), Image.LANCZOS), np.float32) / 255
acg = lambda k: (load(f'{SRC}/acg/{k}/{k}_2K-JPG_Color.jpg'), load(f'{SRC}/acg/{k}/{k}_2K-JPG_NormalGL.jpg'))
ph = lambda k: (load(f'{SRC}/ph/{k}/{k}_diff_2k.jpg'), load(f'{SRC}/ph/{k}/{k}_nor_gl_2k.jpg'))
wrap = lambda x, s: nd.gaussian_filter(x, (s, s, 0) if x.ndim == 3 else s, mode='wrap')


def noise(rng, cx, cy):
    """Tiling noise, cx by cy cells."""
    a = rng.random((cy, cx)); a = np.pad(a, 2, mode='wrap'); y = np.arange(N) / N * cy + 2; x = np.arange(N) / N * cx + 2; g = np.meshgrid(y, x, indexing='ij'); return nd.map_coordinates(a, g, order=3)


def tone(c, mean, contrast=1.0, sat=1.0, flat=80):
    """The scan's own detail round a new mean colour; big stains (moss, lamps) taken out."""
    l = c.mean(2, keepdims=True); c = l + (c - l) * sat; low = wrap(c, flat); c = c / np.maximum(low, .02); return (np.array(mean) * np.maximum(c, 0) ** contrast).clip(0, 1)


def slopes(h, k):
    gy, gx = np.gradient(np.pad(h, 1, mode='wrap')); gy, gx = gy[1:-1, 1:-1], gx[1:-1, 1:-1]; n = np.dstack([-gx * k, gy * k, np.ones_like(h)]); return n / np.linalg.norm(n, axis=2, keepdims=True) * .5 + .5


def save(k, c, n):
    Image.fromarray((c.clip(0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/bark_{k}_c.png'); Image.fromarray((n.clip(0, 1) * 255 + .5).astype(np.uint8)).save(f'{OUT}/bark_{k}_n.png'); print(k, c.mean((0, 1)).round(2))


def white(k, base, pink, dark, seed, lent=420, marks=16, green=0.):
    """Smooth bark of a birch or an aspen: 1 m high, once round (about 0.7 m): bands of thin peel, corky dashes, black diamonds where twigs were."""
    r = np.random.default_rng(seed); bands = nd.gaussian_filter1d(noise(r, 3, 40), 1, axis=0, mode='wrap') * .5 + noise(r, 4, 10) * .5; c = np.ones((N, N, 3), 'f4') * np.array(base)
    c *= (1 - .16 * (bands - .5) - .10 * (noise(r, 5, 90) - .5) - .07 * (noise(r, 60, 120) - .5))[..., None]; w = np.clip((noise(r, 4, 26) - .62) * 5, 0, 1)[..., None] * .5; c = c * (1 - w) + np.array(pink) * w
    if green: w = np.clip((noise(r, 3, 4) - .35) * 1.6, 0, 1)[..., None] * green; c = c * (1 - w) + np.array([.36, .40, .27]) * w
    h = noise(r, 6, 60) * .25; yy, xx = np.mgrid[0:N, 0:N]; dash = np.zeros((N, N), 'f4')
    for _ in range(lent):
        x, y, L, t = r.integers(N), r.integers(N), abs(r.normal(0, 26)) + 6, r.uniform(.8, 2.4); X = (np.arange(int(-L), int(L) + 1)); 
        for dy in range(-3, 4): dash[(y + dy + (np.sin(X / L * 2 + x) * 1.5).astype(int)) % N, (x + X) % N] = np.maximum(dash[(y + dy) % N, (x + X) % N], np.clip(t - abs(dy), 0, 1) * (1 - (np.abs(X) / (L + 1)) ** 3) * r.uniform(.5, 1))
    dash = wrap(dash, .8); cork = np.zeros((N, N), 'f4')
    for _ in range(marks):
        x, y, a, b = r.integers(N), r.integers(N), r.uniform(28, 95), r.uniform(18, 60); dx = (xx - x + N / 2) % N - N / 2; dy = (yy - y + N / 2) % N - N / 2
        # a lozenge with drooping corners, like a moustache under a twig's scar
        e = np.abs(dx) / a + np.abs(dy - np.abs(dx) * r.uniform(.2, .5)) / b * (1.2 + .6 * (dy < 0)); cork = np.maximum(cork, np.clip((1.05 - e + (noise(r, 40, 40) - .5) * .7) * 4, 0, 1))
    m = np.clip(dash * .8 + cork, 0, 1)[..., None]; rough = noise(r, 60, 80); c = c * (1 - m) + np.array(dark) * (.6 + .9 * rough[..., None]) * m
    h = h + dash * .5 - cork * .4 + cork * rough * 2.2 - (bands * 6 % 1 < .06) * .12; save(k, c, slopes(wrap(h, 1.0), 2.2))


def main():
    c, n = acg('Bark001'); l = c.mean(2); deep = np.clip((l - .16) / .30, 0, 1)[..., None]
    r = np.random.default_rng(5); patch = np.clip((noise(r, 11, 13) * .7 + noise(r, 34, 26) * .3 + (l - l.mean()) * .8 - .52) * 5, 0, 1)[..., None]                  # white skin left on the plates
    save('birch', (np.array([.115, .10, .09]) * (1 - deep) + (np.array([.36, .34, .315]) * (1 - patch) + np.array([.66, .645, .61]) * patch) * deep) * (.8 + .5 * l[..., None]), n)
    white('birchw', (.80, .785, .75), (.80, .68, .58), (.12, .10, .09), 3)
    save('oak', tone(c, (.37, .345, .30), 1.05, .6), n)
    white('aspenw', (.53, .535, .475), (.50, .49, .40), (.17, .155, .135), 8, 160, 22, .28); save('aspen', tone(c, (.27, .255, .225), 1.0, .5), n)
    c, n = ph('pine_bark'); save('pine', tone(c, (.36, .285, .235), 1.0, .8), n)
    c, n = acg('Bark004'); save('spruce', tone(c, (.36, .295, .255), 1.0, .75), n); q = tone(c, (.56, .385, .265), .8, .7); w = np.clip((noise(r, 9, 14) - .5) * 3, 0, 1)[..., None] * .5; save('pinew', q * (1 - w) + q * np.array([1.12, 1.0, .82]) * w, (n - .5) * [.6, .6, 1] + .5)
    c, n = acg('Bark012'); save('lime', tone(c, (.36, .33, .29), 1.05, .45), n)
    c, n = ph('tree_bark_03'); save('maple', tone(c, (.40, .37, .32), 1.0, .35), n)
    c, n = ph('bark_brown_02'); save('alder', tone(c, (.27, .245, .215), 1.0, .4, 50), n)
    c, n = ph('bark_willow_02'); save('willow', tone(c, (.39, .35, .29), 1.0, .6), n)
    c, n = ph('sakura_bark'); save('fruit', tone(c, (.33, .28, .245), 1.2, .6), n)


main()
