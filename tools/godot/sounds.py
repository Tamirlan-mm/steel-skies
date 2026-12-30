"""The sounds of the loader's work and of being hit, cut from real recordings, all CC0 or CC BY
(public/media/CREDITS.md). Every entry is a list of layers: recording, from, length (s),
speed (below 1 = bigger and heavier), dB, start in the mix, low cut and high cut (Hz).
usage: python3 tools/godot/sounds.py <folder with <freesound id>.wav> godot/assets/extra [only=<names that begin so>, or the names themselves ...]"""
import os, subprocess, sys
import numpy as np
SRC, OUT = sys.argv[1:3]
R = 44100
P = {
 # the block drops, the case leaves and lands in the bag
 'breech_open_1': [(640204, 0, .6, 1.25, -4, 0, 90, 9000), (718445, .56, .5, .80, 0, .01, 200, 9000), (210102, 10.40, 1.1, .55, -3, .06, 250, 9000), (640204, 0, .7, .8, -14, .30, 40, 900)],
 'breech_open_2': [(640204, 0, .6, 1.15, -4, 0, 90, 9000), (386698, .50, .5, .70, 0, .01, 200, 9000), (210102, 9.88, .9, .50, -1, .07, 250, 9000), (640204, 0, .7, .75, -14, .33, 40, 900)],
 'breech_open_3': [(640204, 0, .6, 1.20, -4, 0, 90, 9000), (718445, .56, .5, .72, 0, .01, 200, 9000), (585575, .06, 1.4, .72, -7, .05, 250, 8000), (640204, 0, .7, .85, -14, .28, 40, 900)],
 # sixteen kilograms drawn over the wooden rests
 'round_out_1': [(854481, 0, .6, .78, 0, 0, 90, 7000), (386698, .50, .4, .62, -6, .55, 120, 5000)],
 'round_out_2': [(854481, 0, .6, .70, 0, 0, 90, 6500), (585575, .06, .5, .60, -14, .02, 200, 6000), (718445, .56, .4, .60, -8, .62, 120, 5000)],
 'round_back_1': [(386698, .50, .4, .60, -3, 0, 100, 5000), (854481, 0, .6, .74, 0, .05, 90, 6500), (640204, 0, .5, 1.1, -10, .72, 60, 3000)],
 # into the chamber, and the block up behind it
 'ram_1': [(585575, .06, .5, .75, -12, 0, 200, 7000), (854481, 0, .6, 1.05, 0, .06, 100, 8000)],
 'ram_2': [(718445, .56, .3, .75, -8, 0, 200, 7000), (854481, 0, .6, 1.12, 0, .05, 100, 8000)],
 'shut_1': [(406197, .27, .7, 1.25, 0, 0, 70, 10000), (718445, .58, .4, .9, -4, .02, 300, 10000), (640204, 0, .5, 1.35, -5, .015, 60, 6000)],
 'shut_2': [(406197, .27, .7, 1.15, 0, 0, 70, 10000), (386698, .52, .4, .85, -4, .02, 300, 10000), (640204, 0, .5, 1.25, -5, .02, 60, 6000)],
 'shut_3': [(483191, 1.03, .7, 1.30, 0, 0, 70, 10000), (718445, .58, .4, .82, -5, .02, 300, 10000), (640204, 0, .5, 1.3, -6, .015, 60, 6000)],
 # the covers of the racks and boxes
 'lid_open_1': [(586544, 4.02, .9, .92, 0, 0, 120, 9000)],
 'lid_open_2': [(586544, 19.00, .9, .85, 0, 0, 120, 9000)],
 'lid_open_3': [(386698, .42, .8, .80, 0, 0, 120, 9000), (264063, 3.15, .6, .9, -10, .2, 200, 7000)],
 'lid_shut_1': [(586544, 28.40, .9, .85, 0, 0, 90, 9000)],
 'lid_shut_2': [(586544, 36.84, .9, .80, 0, 0, 90, 9000)],
 # the crew's own hatches: a hundredweight and more
 'hatch_1': [(488221, 4.02, 1.2, .72, 0, 0, 50, 8000), (640204, 0, .7, .7, -8, .01, 40, 900)],
 'hatch_2': [(406197, .24, 1.8, .72, 0, 0, 50, 8000), (640204, 0, .7, .65, -8, .01, 40, 900)],
 'hatch_3': [(483191, 1.00, 1.8, .70, 0, 0, 50, 8000), (640204, 0, .7, .7, -8, .01, 40, 900)],
 # a round strikes and the men sit in the bell
 'hit_in_1': [(640204, 0, .7, .62, -8, 0, 50, 5000), (244983, 0, 1.0, .55, 0, 0, 60, 9000), (585575, .05, 3.0, .50, -5, .005, 90, 7000)],
 'hit_in_2': [(640204, 0, .7, .56, -8, 0, 50, 5000), (329515, 0, 3.0, .52, 0, 0, 60, 8000), (244983, 0, 1.0, .72, -7, .003, 90, 9000)],
 'hit_in_3': [(640204, 0, .7, .68, -8, 0, 50, 5000), (212460, 4.80, 2.2, .45, 1, 0, 60, 9000), (585575, .05, 3.0, .70, 1, .004, 120, 7000)],
 # it comes through: the blow, then splinters all over the inside
 'pen_in_1': [(530209, .06, 1.5, .85, 0, 0, 30, 12000), (640204, 0, .7, .5, 0, 0, 25, 3000), (212460, 9.6, 1.4, 1.1, -5, .12, 500, 12000), (210102, 9.88, .8, 1.3, -10, .35, 600, 12000)],
 'pen_in_2': [(530209, .06, 1.5, .72, 0, 0, 30, 12000), (640204, 0, .7, .55, 0, 0, 25, 3000), (386698, .5, .5, 1.3, -6, .22, 500, 12000), (210102, 4.05, .8, 1.2, -6, .30, 600, 12000)],
 # hedges and bushes under the tracks
 'branch_1': [(636854, .60, .5, .80, 0, 0, 150, 12000), (770112, 12.0, 1.6, .80, -4, 0, 200, 9000)],
 'branch_2': [(636854, 6.90, .6, .72, 0, 0, 150, 12000), (770112, 13.85, 1.6, .78, -2, 0, 200, 9000)],
 'branch_3': [(636854, 10.52, .6, .75, 0, .05, 150, 12000), (853612, 15.7, 1.6, .85, 0, 0, 200, 9000)],
 'branch_4': [(636854, 20.88, .6, .68, 0, 0, 120, 12000), (770112, 17.2, 1.7, .75, 0, 0, 200, 9000)],
 'branch_5': [(636854, 2.28, .6, .70, 0, .02, 120, 12000), (770112, 19.6, 1.7, .75, 0, 0, 200, 9000)],
 # a track parts, and its links come down one after the other: hundredweights of cast steel
 'track_break_1': [(640204, 0, .7, .62, -5, 0, 60, 3500), (212460, 4.80, 2.2, .62, -1, 0, 140, 9000), (611673, 7.70, 1.2, .70, 0, .16, 160, 9000), (734608, 15.0, 1.6, .72, -4, .50, 200, 9000)],
 'track_break_2': [(640204, 0, .7, .68, -5, 0, 60, 3500), (212460, 9.60, 1.6, .66, -1, 0, 140, 9000), (611673, 25.4, 1.2, .66, 0, .20, 160, 9000), (734608, 16.2, 1.6, .68, -4, .55, 200, 9000)],
 'track_fall_1': [(611673, 7.70, 1.2, .70, 0, 0, 170, 9000), (640204, 0, .5, .75, -9, .01, 60, 2000)],
 'track_fall_2': [(611673, 9.20, 1.2, .64, 0, 0, 170, 9000), (640204, 0, .5, .80, -9, .01, 60, 2000)],
 'track_fall_3': [(611673, 11.0, 1.2, .74, 0, 0, 170, 9000), (640204, 0, .5, .70, -9, .01, 60, 2000)],
 'track_fall_4': [(611673, 22.6, 1.2, .68, 0, 0, 170, 9000), (640204, 0, .5, .76, -9, .01, 60, 2000)],
 'track_fall_5': [(611673, 32.1, 1.2, .72, 0, 0, 170, 9000), (640204, 0, .5, .78, -9, .01, 60, 2000)],
 'track_drag_1': [(611673, 3.20, 1.8, .62, 0, 0, 100, 7000)],
 'track_drag_2': [(734608, 7.10, 1.2, .62, 0, 0, 120, 7000)],
 # logs and trees under fire: a round goes through a wall or a stem
 'wood_hit_1': [(794523, 0, .9, .80, 0, 0, 60, 11000), (376035, 7.0, .5, .60, -7, .01, 60, 6000)],
 'wood_hit_2': [(675851, .22, .9, 1.05, 0, 0, 80, 11000), (794523, 0, .9, .62, -4, .01, 50, 7000)],
 'wood_hit_3': [(794523, 0, .9, .68, 0, 0, 60, 11000), (376035, 12.0, 1.0, .75, -5, .06, 80, 8000)],
 # a machine gun's bullet: a short hard blow and the crumbs of lead after it. Nobody has given away a recording of bullets
 # on armour; these are real blows on plate of 3, 6 and 16 mm (386111, 386129, 386108), taken faster: the thing that strikes is small
 'bullet_plate_1': [(386108, 0, .42, 1.45, 0, 0, 350, 14000), (275727, .5, .30, 1.3, -17, .02, 2500, 14000)],
 'bullet_plate_2': [(386108, 0, .40, 1.75, 0, 0, 400, 14000), (386111, 0, .25, 1.5, -9, .003, 900, 14000)],
 'bullet_plate_3': [(386129, 0, .40, 1.35, 0, 0, 350, 14000), (275727, 1.1, .30, 1.4, -16, .02, 2500, 14000)],
 'bullet_plate_4': [(386129, 0, .38, 1.65, 0, 0, 400, 14000), (386108, 0, .30, 1.2, -8, .002, 300, 9000)],
 'bullet_plate_5': [(386111, 0, .36, 1.25, 0, 0, 350, 14000), (386108, 0, .30, 1.3, -5, .001, 300, 9000)],
 'bullet_plate_6': [(386111, 0, .34, 1.55, 0, 0, 400, 14000), (275727, 1.9, .30, 1.2, -15, .02, 2500, 14000)],
 # and in there: what the plate itself carries. A hammer on a steel plate, taken with a microphone fixed to the plate
 'bullet_in_1': [(273975, .50, .8, 1.25, 0, 0, 120, 6500), (386108, 0, .3, 1.1, -11, 0, 200, 4000)],
 'bullet_in_2': [(273975, 4.81, .8, 1.40, 0, 0, 120, 6500), (386129, 0, .3, 1.0, -11, 0, 200, 4000)],
 'bullet_in_3': [(273975, 8.92, .8, 1.15, 0, 0, 120, 6500), (386111, 0, .3, 1.1, -12, 0, 200, 4000)],
 'bullet_in_4': [(273975, 15.70, .8, 1.35, 0, 0, 120, 6500), (386108, 0, .3, 1.3, -11, 0, 200, 4000)],
 'bullet_in_5': [(273975, 4.81, .8, 1.05, 0, 0, 140, 6500), (386108, 0, .3, .95, -12, 0, 200, 4000)],
 # the block of glass before a slit takes one: it cracks in its frame and does not fall out
 'bullet_glass_1': [(427788, 0, .31, 1.0, 0, 0, 500, 15000), (386129, 0, .25, 1.4, -8, 0, 400, 9000), (155620, 1.05, .5, 1.4, -13, .02, 2500, 15000)],
 'bullet_glass_2': [(367624, .03, .45, 1.25, 0, 0, 600, 15000), (386108, 0, .25, 1.5, -8, 0, 400, 9000)],
 'bullet_glass_3': [(155620, 6.70, .5, 1.3, 0, 0, 700, 15000), (386111, 0, .25, 1.4, -8, 0, 400, 9000)],
 # into the ground: a true bullet, the microphone stood by the place where it went in
 'bullet_earth_1': [(52357, .04, .55, 1.25, 0, 0, 90, 11000)],
 'bullet_earth_2': [(52357, .04, .50, 1.45, 0, 0, 100, 11000), (389630, .18, .3, 1.3, -9, 0, 60, 5000)],
 'bullet_earth_3': [(52357, .04, .60, 1.10, 0, 0, 80, 11000)],
 'bullet_earth_4': [(389630, .18, .3, 1.5, -2, 0, 70, 7000), (52357, .16, .45, 1.35, 0, 0, 200, 11000)],
 # into a log or a stem
 'bullet_wood_1': [(794523, 0, .5, 1.45, 0, 0, 150, 13000)],
 'bullet_wood_2': [(794523, 0, .45, 1.75, 0, 0, 180, 13000), (675851, .22, .3, 1.6, -8, .005, 300, 13000)],
 'bullet_wood_3': [(675851, .22, .5, 1.55, 0, 0, 150, 13000)],
 # a wall is torn open, a part of a roof comes down
 'timber_1': [(675851, 2.6, 1.9, .80, 0, 0, 50, 10000), (487142, 2.7, 2.6, .85, -3, .25, 45, 9000)],
 'timber_2': [(487142, 2.8, 3.2, .78, 0, 0, 45, 10000), (811116, .45, 1.9, .72, -5, .35, 40, 7000)],
 # the whole house
 'collapse_1': [(487142, 0, 6.6, .84, 0, 0, 35, 11000), (811116, .45, 2.2, .62, -4, 1.0, 30, 6000), (675967, 16.4, 4.6, .80, -6, 1.2, 35, 9000)],
 'collapse_2': [(675967, 22.6, 6.4, .82, -2, 0, 35, 10000), (487142, 1.4, 5.0, .74, 0, .5, 35, 10000), (811116, .45, 2.2, .55, -4, 1.4, 30, 6000)],
 # a stem gives way, and the crown comes to the ground
 'tree_crack_1': [(139952, .7, 1.3, .85, 0, 0, 70, 12000), (794523, 0, .9, .7, -6, 0, 60, 9000)],
 'tree_crack_2': [(515313, 2.6, 1.6, .85, 0, 0, 70, 12000), (675851, .22, .7, .8, -8, 0, 60, 9000)],
 'tree_fall_1': [(494071, 3.3, 2.4, .85, 0, 0, 40, 12000), (811116, .45, 1.6, .6, -9, .75, 30, 3000)],
 'tree_fall_2': [(515313, 2.4, 2.9, .75, 0, 0, 40, 12000), (494071, 4.2, 1.5, .70, -3, .5, 35, 9000)],
}
SLOW = {854481, 770112, 853612, 530209, 487142, 675967, 811116, 494071, 515313, 139952}
LONG = {487142, 675967, 811116, 494071, 515313, 139952}     # a crash dies away
ONLY = [a for a in sys.argv[3:] if a[0] != '-' and not a.startswith('only=')]
BEGIN = next((a[5:] for a in sys.argv if a.startswith('only=')), '')
P = {k: v for k, v in P.items() if k.startswith(BEGIN)}
_wav = {}


def wav(i):
    if i not in _wav:
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{SRC}/{i}.wav', '-ac', '1', '-ar', str(R), '-f', 'f32le', '-'], stdout=subprocess.PIPE, check=True).stdout
        _wav[i] = np.frombuffer(raw, np.float32).astype(float)
    return _wav[i]


def cut(i, a, n, speed, low, high):
    x = wav(i)[int(a * R):int((a + n) * R)]
    y = np.interp(np.arange(0, len(x) - 1, speed), np.arange(len(x)), x)
    if i not in SLOW:                           # a blow: it starts where it strikes, so that the layers strike together
        e = np.abs(y); y = y[max(0, int(np.argmax(e > e.max() * .3)) - int(.004 * R)):]
    n2 = len(y) + R // 4
    F = np.fft.rfft(y, n2); f = np.fft.rfftfreq(n2, 1 / R)
    F *= 1 / np.sqrt(1 + (low / np.maximum(f, 1)) ** 6) / np.sqrt(1 + (f / high) ** 6)
    y = np.fft.irfft(F, n2)[:len(y)]
    k = min(len(y) // 3, int((.6 if i in LONG else .12) * R)); y[-k:] *= np.cos(np.linspace(0, np.pi / 2, k)) ** 2
    e = min(44, len(y)); y[:e] *= np.linspace(0, 1, e)
    return y / max(1e-6, np.abs(y).max())


def write(name, y, rate='96k'):
    y = np.tanh(y / np.abs(y).max() * 1.25) / np.tanh(1.25) * .89
    p = f'{OUT}/snd_{name}.bin'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', str(R), '-ac', '1', '-i', '-', '-b:a', rate, '-f', 'mp3', p], input=y.astype(np.float32).tobytes(), check=True)
    return os.path.getsize(p)


os.makedirs(OUT, exist_ok=True); total = 0
for name, layers in P.items():
    if ONLY and name not in ONLY and name.rsplit('_', 1)[0] not in ONLY: continue
    mix = np.zeros(9 * R); end = 0
    for i, a, n, speed, db, at, low, high in layers:
        y = cut(i, a, n, speed, low, high); s = int(at * R); mix[s:s + len(y)] += y * 10 ** (db / 20); end = max(end, s + len(y))
    y = mix[:end]; total += write(name, y)
    if '-v' in sys.argv:
        e = np.abs(y); F = np.abs(np.fft.rfft(y)) ** 2; f = np.fft.rfftfreq(len(y), 1 / R); c = np.cumsum(F) / F.sum()
        print(f'{name:15s} {len(y) / R:4.2f} s  peak at {e.argmax() / R:.3f}  half the energy below {f[np.searchsorted(c, .5)]:5.0f} Hz, 90 % below {f[np.searchsorted(c, .9)]:5.0f}  rings {np.flatnonzero(e > e.max() * .1)[-1] / R:.2f} s')
print(len(P), 'sounds,', total // 1024, 'KB')
