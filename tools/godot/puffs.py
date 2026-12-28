"""Sixteen puffs of smoke, each a small cloud in three dimensions with the light worked out
from six sides, so that the game can light it from wherever the sun stands.

    python tools/godot/puffs.py        -> godot/assets/extra/puff_a.bin, puff_b.bin (lossless webp)

a: light from the right, the left, above; how thick.  b: from below, from the eye, from behind;
the core, for fire and for how the edges wear away.
"""
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../godot/assets/extra')
N, T = 144, 256
rng = np.random.default_rng(131)
g = (np.arange(N) + .5) / N * 2 - 1
Z, Y, X = np.meshgrid(g, g, g, indexing='ij')
k = np.fft.fftfreq(N) * N
kz, ky, kx = np.meshgrid(k, k, np.fft.rfftfreq(N) * N, indexing='ij')
K = np.sqrt(kx ** 2 + ky ** 2 + kz ** 2); K[0, 0, 0] = 1


def soften(v, px): return np.fft.irfftn(np.fft.rfftn(v) * np.exp(-(K * 2 * np.pi / N * px) ** 2 / 2), s=v.shape, axes=(0, 1, 2))


def noise(slope, low, high=60):
    f = np.fft.rfftn(rng.standard_normal((N, N, N)))
    v = np.fft.irfftn(f * K ** -slope * (K >= low) * np.exp(-(K / high) ** 2), s=(N, N, N), axes=(0, 1, 2))
    return (v / v.std()).astype(np.float32)


def puff():
    # billows: folds of a smooth field, rounded outward and creased inward, over a lumpy ball
    warp = [noise(3.2, 1, 8) * .10 for _ in range(3)]
    r = np.sqrt((X + warp[0]) ** 2 + (Y + warp[1]) ** 2 + (Z + warp[2]) ** 2)
    big = 1 - np.abs(noise(2.7, 2, 14)) * .9
    small = 1 - np.abs(noise(2.4, 6, 40)) * .9
    d = .58 - r + big * .20 + small * .085
    d = np.clip(d * 7, 0, 1) ** 1.15
    d *= np.clip((1 - np.sqrt(X ** 2 + Y ** 2)) * 6, 0, 1)      # never cut by the tile
    return d.astype(np.float32)


def lit(d, axis, back, dens):
    s = np.flip(d, axis) if back else d
    c = np.cumsum(s, axis) - s * .5
    t = np.exp(-c * dens * 2 / N)
    t = np.flip(t, axis) if back else t
    # light that has gone round corners: smoke is bright all through, not only on its skin
    return .62 * t + .38 * soften(t, 5)


A = np.zeros((T * 4, T * 4, 4), np.uint8); B = A.copy()
for i in range(16):
    d = puff()
    step = d * 6.0 * 2 / N
    view = np.exp(-(np.cumsum(step, 0) - step * .5)) * (1 - np.exp(-step))      # z = 0 is nearest the eye
    alpha = view.sum(0)
    def side(axis, back): return (view * lit(d, axis, back, 3.2)).sum(0) / np.maximum(alpha, 1e-4)
    a = [side(2, True), side(2, False), side(1, False), alpha]      # rows go down, so "above" is the low end of y
    b = [side(1, True), side(0, False), side(0, True), np.clip(d.sum(0) * 2 / N / .9, 0, 1)]
    y, x = i // 4 * T, i % 4 * T
    for out, q in ((A, a), (B, b)):
        for c in range(4):
            v = Image.fromarray(np.clip(q[c], 0, 1).astype(np.float32)).resize((T, T), Image.BICUBIC)
            out[y:y + T, x:x + T, c] = np.clip(np.asarray(v) * 255 + .5, 0, 255)
os.makedirs(OUT, exist_ok=True)
for n, im in (('a', A), ('b', B)):
    # colour goes on past the edge of the puff, or its rim would be black
    im[..., :3] = np.where(im[..., 3:] < 6, 128, im[..., :3]) if n == 'a' else im[..., :3]
    f = f'{OUT}/puff_{n}.bin'; Image.fromarray(im, 'RGBA').save(f, 'WEBP', lossless=True, exact=True, method=4); print(f, os.path.getsize(f))
