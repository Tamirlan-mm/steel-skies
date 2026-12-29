"""The grids of the place: today's Latvian one (LKS-92) that the game is laid in, the Soviet and the German one of the war.

All three are transverse Mercator (Gauss-Krueger), each on an ellipsoid of its own and from a zero of its own.
"""
import numpy as np

CE, CN = 668000., 208300.                      # the game's zero in LKS-92: x east, z south
GRS80 = (6378137.0, 1 / 298.257222101)
BESSEL = (6377397.155, 1 / 299.1528128)        # both armies counted on it: the Soviet system of 1932 and the Heeresgitter


def tm(lat, lon, ell, lon0, k, e0, n0):
    """Latitude, longitude (degrees) to east, north. Series to the sixth power, a tenth of a millimetre within a zone."""
    a, f = ell; e2 = f * (2 - f); ep = e2 / (1 - e2); p = np.radians(lat); l = np.radians(np.asarray(lon) - lon0); e4 = e2 * e2; e6 = e4 * e2
    N = a / np.sqrt(1 - e2 * np.sin(p) ** 2); T = np.tan(p) ** 2; C = ep * np.cos(p) ** 2; A = l * np.cos(p)
    M = a * ((1 - e2 / 4 - 3 * e4 / 64 - 5 * e6 / 256) * p - (3 * e2 / 8 + 3 * e4 / 32 + 45 * e6 / 1024) * np.sin(2 * p) + (15 * e4 / 256 + 45 * e6 / 1024) * np.sin(4 * p) - 35 * e6 / 3072 * np.sin(6 * p))
    x = k * N * (A + (1 - T + C) * A ** 3 / 6 + (5 - 18 * T + T * T + 72 * C - 58 * ep) * A ** 5 / 120)
    y = k * (M + N * np.tan(p) * (A * A / 2 + (5 - T + 9 * C + 4 * C * C) * A ** 4 / 24 + (61 - 58 * T + T * T + 600 * C - 330 * ep) * A ** 6 / 720))
    return x + e0, y + n0


def back(e, n, ell, lon0, k, e0, n0):
    """The way back, by Newton's steps on tm()."""
    la = np.degrees((np.asarray(n, 'f8') - n0) / k / 6367500.); lo = lon0 + np.degrees((np.asarray(e, 'f8') - e0) / k / 6378000. / np.cos(np.radians(la)))
    for _ in range(6):
        x, y = tm(la, lo, ell, lon0, k, e0, n0); h = 1e-5
        xa, ya = tm(la + h, lo, ell, lon0, k, e0, n0); xo, yo = tm(la, lo + h, ell, lon0, k, e0, n0)
        a, b, c, d = (xa - x) / h, (xo - x) / h, (ya - y) / h, (yo - y) / h; D = a * d - b * c; r, s = e - x, n - y
        la = la + (r * d - s * b) / D; lo = lo + (s * a - r * c) / D
    return la, lo


def lks(x, z): return back(CE + np.asarray(x, 'f8'), CN - np.asarray(z, 'f8'), GRS80, 24., .9996, 5e5, -6e6)


def game(lat, lon):
    e, n = tm(lat, lon, GRS80, 24., .9996, 5e5, -6e6); return e - CE, CN - n


# The datum of an old sheet against today's: metres to add to east and north, measured on the printed sheets
# themselves at crossroads that still stand. Over nine kilometres it does not change.
SOVIET = dict(ell=BESSEL, lon0=27., zone=5, add=(14., -40.))
GERMAN = dict(ell=BESSEL, lon0=27., zone=5, add=(288., 385.))


def grid(g, x, z):
    """Metres of the game to the full numbers of an army's grid: east (with the zone in front), north."""
    la, lo = lks(x, z); e, n = tm(la, lo, g['ell'], g['lon0'], 1., g['zone'] * 1e6 + 5e5, 0.); return e + g['add'][0], n + g['add'][1]


def ungrid(g, e, n):
    la, lo = back(np.asarray(e, 'f8') - g['add'][0], np.asarray(n, 'f8') - g['add'][1], g['ell'], g['lon0'], 1., g['zone'] * 1e6 + 5e5, 0.); return game(la, lo)


def degrees(g, x, z):
    """Latitude and longitude as that army's own sheet counts them."""
    return back(*grid(g, x, z), g['ell'], g['lon0'], 1., g['zone'] * 1e6 + 5e5, 0.)


def undegrees(g, lat, lon): return ungrid(g, *tm(lat, lon, g['ell'], g['lon0'], 1., g['zone'] * 1e6 + 5e5, 0.))
