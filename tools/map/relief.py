"""The land of Malinava as it lay in 1944, out of the laser survey of today.

    python tools/map/relief.py <folder with the 1 km grids of tile.py> <out.npz>

Latvia's own laser points (LGIA, CC BY 4.0, some three to the square metre) hold everything
the plough, the drains and the building of seventy years have done. What is
younger than the war goes: the drain trenches, the banks of today's roads, yards, house
platforms and ponds. What is older stays, down to the old strips of the fields.
"""
import sys
import numpy as np
from scipy import ndimage as nd
CE, CN, HALF, PAD = 668000, 208300, 1024, 128


def mosaic(folder, e0, n0, e1, n1, step=1, key='ground'):
    out = np.full(((n1 - n0) // step, (e1 - e0) // step), np.nan, 'f4')
    for e in range(e0 // 1000, (e1 - 1) // 1000 + 1):
        for n in range(n0 // 1000, (n1 - 1) // 1000 + 1):
            try: a = np.load(f'{folder}/{e}_{n}.npz')[key].astype('f4')
            except FileNotFoundError: continue
            if step > 1:
                k = 1000 // step * step; b = a[:k, :k].reshape(k // step, step, k // step, step)
                with np.errstate(all='ignore'): a = np.nanmedian(np.where(np.isfinite(b), b, np.nan), (1, 3))
            # this tile's cells inside the picture
            E = e * 1000 + (np.arange(a.shape[1]) + .5) * step; N = n * 1000 + (np.arange(a.shape[0]) + .5) * step
            i = ((E - e0) // step).astype(int); j = ((N - n0) // step).astype(int)
            u = (i >= 0) & (i < out.shape[1]); v = (j >= 0) & (j < out.shape[0])
            out[np.ix_(j[v], i[u])] = a[np.ix_(v, u)]
    return out[::-1]            # north up: row = south


def heal(a, hole, coarse=(64, 16, 4, 2)):
    """Fill `hole` from its rim, smooth as a stretched skin (relaxation from coarse to fine)."""
    a = np.where(hole | ~np.isfinite(a), np.nan, a); hole = ~np.isfinite(a)
    w = (~hole).astype('f4'); v = np.where(hole, 0, a).astype('f8'); out = v.copy(); left = hole.copy()
    for s in (3, 6, 12, 25, 50, 100):
        k = nd.gaussian_filter(w, s); g = nd.gaussian_filter(v, s) / np.maximum(k, 1e-9)
        m = left & (k > .12); out[m] = g[m]; left &= ~m
    if left.any(): out[left] = np.nanmean(a)
    big = nd.binary_dilation(hole, iterations=2)
    for i in range(400):          # let it settle, only the patch moves
        n = .25 * (np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)); out[hole] = n[hole]
    return out.astype('f4')


def younger(g, build, roads, yards):
    """What the last eighty years did, as a mask: narrow and deep, or narrow and high, or built over."""
    disk = lambda r: (lambda y, x: x * x + y * y <= r * r)(*np.mgrid[-r:r + 1, -r:r + 1])
    s = nd.gaussian_filter(g, .8)
    small = lambda f, r: nd.zoom(f(nd.zoom(s, .5, order=1), footprint=disk(r)), 2, order=1)[:s.shape[0], :s.shape[1]]
    pit = small(nd.grey_closing, 6) - s; hump = s - small(nd.grey_opening, 6)
    m = (pit > .34) | (hump > .45)
    m = nd.binary_opening(m, iterations=1); lab, n = nd.label(m); size = nd.sum(m, lab, range(1, n + 1)); m = np.isin(lab, 1 + np.flatnonzero(size > 18))
    m = nd.binary_dilation(m, disk(4))
    m |= nd.binary_dilation(build, disk(6)) | roads | yards
    return m
