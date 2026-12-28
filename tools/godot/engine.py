"""The engines, the tracks and the turret drive as loops that can go round for ever.

Both tanks have twelve cylinders with four strokes, so they fire revs / 10 times a second. Each
loop is that firing (every cylinder a little different, two banks) over the body of a real tank
recording (CC0, public/media/CREDITS.md), and then the whole is given the colour of the real
machine: the levels in seventeen bands half an octave apart, read off films of Tiger 131 running.
Only those figures are used, nothing of the films' sound.
usage: python3 tools/godot/engine.py <folder with <freesound id>.wav> public/media/sfx godot/assets/extra"""
import subprocess, sys
import numpy as np
SRC, SFX, OUT = sys.argv[1:4]
R = 32000
C = np.array([31.5 * 2 ** (k / 2) for k in range(17)])
# dB in the bands 32, 45, 63 ... 8064 Hz. Beats heard in the films: 71 a second (710 revs, standing),
# 91 (910), 132 (1320). Above that nothing was measured: the last row moved up with the firing.
TIGER = {
    710: [-28, -16, -1, 0, -10, -16, -6, -15, -18, -15, -12, -15, -17, -18, -20, -25, -30],
    1000: [-37, -20, -13, 0, -5, -9, -9, -13, -12, -9, -8, -6, -5, -8, -10, -12, -15],
    1400: [-43, -28, -18, -12, 0, -4, -5, -9, -9, -3, -4, -1, -2, -5, -6, -9, -16],
    2000: [-44, -32, -22, -14, -5, 0, -2, -5, -6, -3, -2, -1, -2, -5, -7, -10, -16],
    2700: [-45, -34, -25, -17, -9, -2, 0, -3, -4, -2, -1, 0, -1, -4, -6, -9, -15],
}
# no film of the T-34 was measured: the colour of the real tank recordings themselves
T34 = {
    600: [-34, -22, -4, -1, 0, -7, -11, -12, -10, -8, -6, -9, -8, -16, -20, -24, -30],
    950: [-36, -26, -12, 0, -2, -5, -6, -7, -6, -5, -5, -9, -9, -14, -18, -23, -30],
    1400: [-36, -28, -18, -10, 0, -4, -2, -4, -2, -3, -3, -8, -9, -13, -17, -22, -30],
    1900: [-38, -30, -22, -14, -6, 0, -1, -3, 0, -3, -3, -7, -8, -12, -16, -21, -29],
}
ROLL = [-60, -60, -60, -45, -30, -18, -9, -4, -3, -2, -4, -5, -5, -1, 0, -5, -18]        # close drive-by, the engine's part taken out
TURN = [-32, -22, -16, 0, -2, -8, -5, -5, -8, -11, -7, -8, -11, -14, -16, -19, -24]      # the turret going round


def read(p, a, n):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-ss', str(a), '-t', str(n), '-i', p, '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(float)


def ring(x, n):
    """n samples of x whose end runs into its beginning"""
    k = min(len(x) - n, n // 3); w = np.linspace(0, np.pi / 2, k); y = x[:n].copy()
    y[:k] = x[n:n + k] * np.cos(w) + x[:k] * np.sin(w)
    return y


def bands(x):
    S = np.abs(np.fft.rfft(x)) ** 2; f = np.fft.rfftfreq(len(x), 1 / R)
    b = np.array([S[(f >= c / 2 ** .25) & (f < c * 2 ** .25)].sum() for c in C]) + 1e-12
    return 10 * np.log10(b / b.max())


def colour(x, want, most=30):
    for _ in range(4):
        F = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / R)
        g = np.clip(np.array(want, float) - bands(x), -most, most); g -= g.mean()
        F *= 10 ** (np.interp(np.log2(np.maximum(f, 1)), np.log2(C), g) / 20); F[f < 22] = 0; F[f > 12000] = 0
        x = np.fft.irfft(F, len(x))
    return x


def firing(revs, n, cycles, seed, rough):
    """twelve strokes in two turns of the crank, as one ring of n samples"""
    g = np.random.default_rng(seed); each = 1 + g.normal(0, rough, 12); late = g.normal(0, .035, 12); y = np.zeros(n); step = n / cycles / 12
    t = np.arange(int(.03 * R)) / R; stroke = np.exp(-t / .0035) * np.sin(2 * np.pi * 95 * t + .4) + .5 * np.exp(-t / .0012) * g.normal(0, 1, len(t)) * .5
    for c in range(cycles):
        for k in range(12):
            a = int(((c * 12 + k) + late[k] + g.normal(0, .012)) * step); i = (a + np.arange(len(t))) % n
            y[i] += stroke * each[k] * (1 + (.10 if k % 2 else -.10)) * (1 + g.normal(0, .06))
    return y


def save(name, y, level=.16):
    y = y / np.sqrt((y ** 2).mean()) * level; y = np.tanh(y * 1.1) / 1.1
    (np.clip(y, -1, 1) * 32767).astype('<i2').tofile(f'{OUT}/mot_{name}.bin')


def show(name, y, want):
    b = bands(y); print(f'{name:12s} {len(y) / R:4.2f} s  off by', ' '.join('%3d' % round(v) for v in b - np.array(want)))


for who, table, body, rough in (('tiger', TIGER, (f'{SRC}/675211.wav', 20.0, 9.0), .10), ('t34', T34, (f'{SRC}/187676.wav', 0.0, 5.6), .17)):
    real = read(*body)
    for revs, want in table.items():
        cycles = round(3.4 * revs / 120); n = round(cycles * 120 / revs * R)
        f = firing(revs, n, cycles, revs, rough); f /= np.sqrt((f ** 2).mean())
        r = ring(real, n); r /= np.sqrt((r ** 2).mean())
        env = np.abs(f); w = np.zeros(n); k = int(.004 * R); w[:k] = np.hanning(k); env = np.fft.irfft(np.fft.rfft(env) * np.fft.rfft(w / w.sum()), n); env /= env.mean()
        y = colour(f + r * (.35 + .65 * env) * .8, want); save(f'{who}_{revs}', y); show(f'{who} {revs}', y, want)
x = colour(ring(read(f'{SFX}/tank_tracks.mp3', 0, 9), int(2.9 * R)), ROLL, 45); save('roll', x); show('tracks', x, ROLL)
x = colour(ring(read(f'{SRC}/438133.wav', 84, 9), int(6.5 * R)), TURN); save('turn', x); show('turret', x, TURN)
