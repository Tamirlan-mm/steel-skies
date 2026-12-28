"""Ghosts of the sun in a German telescope of 1943: which pairs of glass surfaces throw
one, where it lies, how big and how bright it is.

The British who took the TZF 9b of Tiger 131 apart found its lenses bloomed (that is what the
(T) in its name says) and its two engraved plates not. So a lens throws back about 1.5 % at
every surface, a single layer of 1943, which is an estimate, and a plate the 4.3 % of bare glass.

Paraxial ray matrices, every path with two reflections (Hullin, Eisemann, Seidel, Lee 2011;
Lee and Eisemann 2013). For one path the light that enters the front glass at the height y
under the angle t leaves for the eye at  ye = A y + B t,  ue = C y + D t.  The rays that get
through are those inside the front opening AND inside the eye's pupil, so on the picture a
ghost is the overlap of two discs whose middles move in step with the sun:
    disc of the opening:  middle D t,          radius |C| Y
    disc of the pupil:    middle t det / A,    radius |C / A| P

The prescription of the TZF 9b is not published. This is a plain erecting telescope with its
known figures: 2.5 times, field 24 degrees, 6 mm of exit beam, plates in the first image.
Usage: python3 ghosts.py
"""
import math

BARE = ((1.52 - 1) / (1.52 + 1)) ** 2        # 4.3 % at a surface between air and glass
COATED = 0.015
PLATES = (4, 5, 6, 7)                         # places of the two plates in the list of surfaces
Y, FIELD = 7.5, 12.0                          # half opening of the front glass, mm; half field, degrees
FO, FR = 120.0, 90.0                          # objective, erecting lenses, mm
MAG = 2.5


def lens(f, bend, t, n=1.6):
    """Two radii of a thin lens of the power 1/f; bend -1..1 says which side is the rounder."""
    k = 1.0 / (f * (n - 1.0))
    c1, c2 = k * (1 + bend) / 2, -k * (1 - bend) / 2
    return [(c1, 1.0, n, t), (c2, n, 1.0, None)]


def build(gap=130.0, fe=93.0):
    """Surfaces from the front: curvature, index before and after, way to the next, half opening."""
    s = []

    def put(part, gap, clear):
        for i, (c, a, b, t) in enumerate(part):
            s.append([c, a, b, t if i == 0 else gap, clear])

    flat = lambda t: [(0.0, 1.0, 1.52, t), (0.0, 1.52, 1.0, None)]
    img = FO * math.tan(math.radians(FIELD))
    put(flat(8.0), 12.0, 14.0)                          # the outer window
    put(lens(FO, 0.35, 6.0), FO - 8.0, 12.0)             # objective
    put(flat(3.0), 1.0, img)                            # plate with the triangle: here lies the field stop
    put(flat(3.0), FR - 8.0, img)                       # plate with the ring
    put(lens(FR, -0.4, 6.0), 60.0, 34.0)                 # erecting pair
    put(lens(FR, 0.4, 6.0), gap, 34.0)
    put(lens(fe, -0.3, 6.0), 6.0, 32.0)          # eyepiece of two
    put(lens(fe, 0.3, 6.0), 0.0, 32.0)
    return s


def tuned():
    """The eyepiece put where the light leaves it parallel, and as strong as 2.5 times asks."""
    def bisect(f, lo, hi):
        a = f(lo)
        for _ in range(60):
            mid = (lo + hi) / 2
            if (f(mid) > 0) == (a > 0): lo = mid
            else: hi = mid
        return lo
    def gap(fe):
        return bisect(lambda g: path(build(g, fe))[0][2], 60.0, 260.0)
    fe = bisect(lambda x: abs(path(build(gap(x), x))[0][3]) - MAG, 50.0, 200.0)
    return build(gap(fe), fe)


def mul(a, b):
    return (a[0] * b[0] + a[1] * b[2], a[0] * b[1] + a[1] * b[3], a[2] * b[0] + a[3] * b[2], a[2] * b[1] + a[3] * b[3])


def path(s, i=None, j=None, relief=0.0):
    """Matrix from the front to the eye, and the matrices at every surface met on the way."""
    m, met = (1.0, 0.0, 0.0, 1.0), []
    go = lambda d: (1.0, d, 0.0, 1.0)

    def through(k):                                     # y' = y, u' = (n1 u - (n2 - n1) c y) / n2
        c, a, b = s[k][:3]
        return (1.0, 0.0, -(b - a) * c / b, a / b)

    def back(k):                                        # against the light: the indices change places
        c, a, b = s[k][:3]
        return (1.0, 0.0, -(a - b) * -c / a, b / a)

    order = list(range(len(s)))
    if i is None:
        for k in order:
            met.append((k, m))
            m = mul(through(k), m)
            m = mul(go(s[k][3]), m)
        return mul(go(relief), m), met
    for k in range(j):
        met.append((k, m))
        m = mul(go(s[k][3]), mul(through(k), m))
    met.append((j, m))
    m = mul((1.0, 0.0, -2.0 * -s[j][0], 1.0), m)          # thrown back by the far one, the way now counted backwards
    for k in range(j - 1, i, -1):
        m = mul(go(s[k][3]), m)
        met.append((k, m))
        m = mul(back(k), m)
    m = mul(go(s[i][3]), m)
    met.append((i, m))
    m = mul((1.0, 0.0, -2.0 * s[i][0], 1.0), m)           # and forward again by the near one
    for k in range(i + 1, len(s)):
        m = mul(go(s[k - 1][3]), m)
        met.append((k, m))
        m = mul(through(k), m)
    return mul(go(s[-1][3] + relief), m), met


def main():
    s = tuned()
    m, _ = path(s)
    relief = -m[1] / m[3]                                # the eye where the opening is pictured
    m, met = path(s, relief=relief)
    mag = m[3]
    print("magnification %.2f, eye %.0f mm behind the glass, beam %.1f mm, power left %.4f" % (mag, relief, 2 * Y * abs(m[0]), m[2]))
    n = len(s)
    back_ = [BARE if k in PLATES else COATED for k in range(n)]
    through = math.prod(1 - r for r in back_)
    print("%d surfaces, %.0f %% of the light gets through" % (n, 100 * through))
    pup = Y * abs(m[0])                                  # the eye's pupil is narrower by day
    P = 1.5
    sun = 6.8e-5 * mag * mag                              # solid angle of the sun as the eye gets it
    L_SUN, L_SKY = 1.6e9, 5000.0
    out, veil = [], 0.0
    for i in range(n):
        for j in range(i + 1, n):
            q, met = path(s, i, j, relief)
            A, B, C, D = q
            t = math.radians(6.0)
            # how much of the beam gets by all the openings, sun at 6 degrees and all over the field
            def part(t, step=61):
                ok = 0
                for a in range(step):
                    y = Y * (2 * a / (step - 1) - 1)
                    if abs(A * y + B * t) <= P and all(abs(g[0] * y + g[1] * t) <= s[k][4] for k, g in met):
                        ok += 1
                return ok / step
            full = sum(part(math.radians(x), 41) for x in range(-24, 25, 2)) / 25
            r1, r2 = abs(C) * Y, abs(C / A) * P
            c1, c2 = D, (A * D - B * C) / A
            size = max(min(r1, r2), math.radians(0.27 * abs(mag)))
            bright = L_SUN * back_[i] * back_[j] * sun * (part(t) * (Y / P) ** 2 if r1 > r2 else 1) / (math.pi * size * size)
            f = math.radians(FIELD) * abs(mag)
            at = c2 if r2 < r1 else c1
            veil += back_[i] * back_[j] * min(1.0, full * 2)
            if part(t) > 0:
                out.append((bright / L_SKY, i, j, c1 / mag, r1 / f, c2 / mag, r2 / f, [round(part(math.radians(x)), 2) for x in (0, 4, 8, 11, 14, 18, 22)]))
    out.sort(reverse=True)
    print("veil of an evenly bright field: %.3f of its light" % veil)
    print(" times the sky | surfaces | opening: middle, radius | pupil: middle, radius (sun, field radii) | part let through, sun at 0 4 8 11 14 18 22")
    for o in out[:26]:
        print("%9.1f  %2d-%-2d   %7.2f %6.2f   %7.2f %6.2f   %s" % o)


if __name__ == "__main__":
    main()
