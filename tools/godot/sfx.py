"""The pieces a made-up sound is put together from; used by ears.py and blaze.py."""
import subprocess
import numpy as np
R = 44100


def mp3(out, name, y):
    y = np.tanh(y / np.abs(y).max() * 1.6) / np.tanh(1.6) * .94
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', '112k', '-f', 'mp3', f'{out}/snd_{name}.bin'], input=y.astype(np.float32).tobytes(), check=True)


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
