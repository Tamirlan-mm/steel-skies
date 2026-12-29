"""The two range scales of the TSh-16, drawn as a picture of distances (0 on a line, white 2 thousandths off it): godot/ui/tsh16.png.
Left half the scale of the gun, right half that of the machine gun; each 20 thousandths wide (1/6000 of a circle), from 11 below its
zero stroke to 41 above it, 24 dots to a thousandth.
What stands where, how long the strokes are and on which side the figures: the manual of 1944 for the TSh-15
(https://www.wio.ru/tank/manual/t34manual9-6.htm, figure 182) and a photograph through a TSh-16
(https://sukhoiru.frmbb.ru/viewtopic.php?id=618&p=8), measured on its chevrons, 8 thousandths apart. The heights are what the game's own
rounds drop, so that the hair shows the range they are laid for.
usage: python3 tools/godot/tsh16.py godot/ui/tsh16.png <speed of the round, m/s> <speed of the bullet>"""
import sys
import numpy as np
from PIL import Image

K, W, LO, HI, FAR = 24, 20, -11, 41, 2.0
MIL = 6000 / (2 * np.pi)
high = lambda metres, v: 9.8 * metres / (2 * v * v) * MIL
arc = lambda cx, cy, rx, ry, a, b, n=9: [(cx + rx * np.cos(t), cy + ry * np.sin(t)) for t in np.radians(np.linspace(a, b, n))]
# engraved letters: lines in a box one high
FONT = {
    '0': (.52, [arc(.26, .74, .26, .26, 0, 180) + arc(.26, .26, .26, .26, 180, 360) + [(.52, .74)]]),
    '1': (.26, [[(0, .74), (.2, 1), (.2, 0)]]),
    '2': (.52, [arc(.26, .74, .26, .26, 170, -20) + [(0, 0), (.52, 0)]]),
    '3': (.52, [[(.02, 1), (.5, 1), (.22, .6)] + arc(.24, .3, .27, .3, 90, -150)]),
    '4': (.56, [[(.4, 0), (.4, 1), (0, .3), (.56, .3)]]),
    '5': (.52, [[(.48, 1), (.08, 1), (.04, .58)] + arc(.24, .32, .27, .32, 110, -140)]),
    '6': (.52, [[(.4, 1), (.05, .45)] + arc(.26, .28, .26, .28, 150, 510, 17)]),
    '8': (.52, [arc(.26, .76, .22, .24, -90, 270, 15), arc(.26, .26, .26, .26, 90, 450, 15)]),
    'Б': (.52, [[(.48, 1), (0, 1), (0, 0), (.28, 0)] + arc(.28, .28, .24, .28, -90, 90) + [(0, .56)]]),
    'Р': (.50, [[(0, 0), (0, 1), (.24, 1)] + arc(.24, .74, .26, .26, 90, -90) + [(0, .48)]]),
    '-': (.30, [[(0, .5), (.3, .5)]]),
    'О': (.58, [arc(.29, .68, .29, .32, 0, 180) + arc(.29, .32, .29, .32, 180, 360) + [(.58, .68)]]),
    'Г': (.46, [[(0, 0), (0, 1), (.46, 1)]]),
    'Д': (.68, [[(0, -.16), (0, 0), (.68, 0), (.68, -.16)], [(.1, 0), (.22, 1), (.56, 1), (.56, 0)]]),
    'Т': (.56, [[(0, 1), (.56, 1)], [(.28, 1), (.28, 0)]]),
}


def word(text, x, y, h, side):
    """side: -1 the word ends at x, 0 it stands about it, 1 it begins there"""
    gap = .22
    wide = sum(FONT[c][0] for c in text) + gap * (len(text) - 1); at = x - h * wide * (1 - side) / 2; out = []
    for c in text:
        out += [[(at + px * h, y + py * h) for px, py in line] for line in FONT[c][1]]; at += (FONT[c][0] + gap) * h
    return out


def patch(lines):
    d = np.full(((HI - LO) * K, W * K), FAR); ys = HI - (np.arange(d.shape[0]) + .5) / K; xs = (np.arange(d.shape[1]) + .5) / K - W / 2
    for line in lines:
        for (ax, ay), (bx, by) in zip(line, line[1:]):
            i = np.flatnonzero((ys > min(ay, by) - FAR) & (ys < max(ay, by) + FAR)); j = np.flatnonzero((xs > min(ax, bx) - FAR) & (xs < max(ax, bx) + FAR))
            if not len(i) or not len(j): continue
            X, Y = np.meshgrid(xs[j], ys[i]); dx, dy = bx - ax, by - ay
            t = np.clip(((X - ax) * dx + (Y - ay) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
            s = np.ix_(i, j); d[s] = np.minimum(d[s], np.hypot(X - ax - t * dx, Y - ay - t * dy))
    return d


if __name__ == '__main__':
    shell, bullet = float(sys.argv[2]), float(sys.argv[3]); gun, mg = [], []
    for r in [0, 2, 4, 6, 8] + list(range(10, 53)):
        y = high(r * 100, shell); half = 2.0 if r % 2 == 0 else 1.2; gun.append([(-half, y), (half, y)])
        if r % 4 == 0: gun += word(str(r), -3.1, y - .9, 1.8, -1)
        elif r % 2 == 0: gun += word(str(r), 3.1, y - .9, 1.8, 1)
    for k, r in enumerate((0, 4, 6, 8, 10, 12, 15)):
        y = high(r * 100, bullet); mg.append([(-2, y), (2, y)]); mg += word(str(r), 3.1 if k % 2 else -3.1, y - .9, 1.8, 1 if k % 2 else -1)
    gun += word('БР-ОГ', 0, -9.4, 4, 0); mg += word('ДТ', 0, -9.4, 4, 0)
    pic = np.hstack([patch(gun), patch(mg)]); Image.fromarray((pic / FAR * 255).round().astype(np.uint8)).save(sys.argv[1], optimize=True)
    print(pic.shape, 'at 1000 m:', round(high(1000, shell), 2), 'and', round(high(1000, bullet), 2), 'thousandths')
