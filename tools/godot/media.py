"""Ground photographs, sky, sounds and leaf cards for the Godot game.

    python tools/godot/media.py <cache dir>

Everything is CC0 (Poly Haven, ambientCG) or already in public/media (see its
CREDITS.md). Writes godot/assets/{tex,sky,sfx}; that folder is not in git.
"""
import json, os, shutil, sys, urllib.request
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, 'godot', 'assets')
MEDIA = os.path.join(ROOT, 'public', 'media')
CACHE = sys.argv[1]
PH = 'https://dl.polyhaven.org/file/ph-assets/'
SKY = 'kloofendal_48d_partly_cloudy_puresky'
# name in the game -> Poly Haven asset
GROUND = {
    'grass': 'leafy_grass', 'meadow': 'aerial_grass_rock', 'dry': 'withered_grass', 'soil': 'farm_soil',
    'forest': 'forest_leaves_02', 'road': 'gravel_road', 'mud': 'brown_mud_03', 'rock': 'rock_face_03',
}
WALLS = ['stone_wall', 'roof_slates_02', 'clay_roof_tiles', 'weathered_planks', 'brick_wall_006', 'plastered_stone_wall']


def fetch(url, name):
    p = os.path.join(CACHE, name)
    if not os.path.exists(p):
        q = urllib.request.Request(url, headers={'User-Agent': 'asset-fetch/1.0'})
        with urllib.request.urlopen(q, timeout=120) as r, open(p + '.part', 'wb') as f: shutil.copyfileobj(r, f)
        os.rename(p + '.part', p)
    return p


def read_hdr(path):
    with open(path, 'rb') as f:
        while f.readline().strip(): pass
        _, h, _, w = f.readline().split(); h, w = int(h), int(w)
        d = np.frombuffer(f.read(), np.uint8)
    out = np.empty((h, w, 4), np.uint8); i = 0; raw = d.tobytes()
    for y in range(h):
        i += 4
        for c in range(4):
            x = 0; row = out[y, :, c]
            while x < w:
                n = raw[i]
                if n > 128: row[x:x + n - 128] = raw[i + 1]; x += n - 128; i += 2
                else: row[x:x + n] = d[i + 1:i + 1 + n]; x += n; i += 1 + n
    return out


def write_hdr(path, px):
    h, w = px.shape[:2]
    m = px.max(2); e = np.where(m > 1e-32, np.floor(np.log2(np.maximum(m, 1e-32))) + 1, -128)
    k = np.where(m > 1e-32, 256.0 / 2.0 ** e, 0)
    b = np.concatenate([np.clip(px * k[..., None], 0, 255), (e + 128)[..., None]], 2).astype(np.uint8)
    with open(path, 'wb') as f:
        f.write(f'#?RADIANCE\nFORMAT=32-bit_rle_rgbe\n\n-Y {h} +X {w}\n'.encode())
        for y in range(h):  # literal runs only: the engine repacks it anyway
            f.write(bytes([2, 2, w >> 8, w & 255]))
            for c in range(4):
                r = b[y, :, c]
                for x in range(0, w, 128): s = r[x:x + 128]; f.write(bytes([len(s)])); f.write(s.tobytes())


def sky():
    """The panorama without its sun's own glare in the ambient light: the sun is a lamp of its own."""
    b = read_hdr(fetch(f'{PH}HDRIs/hdr/4k/{SKY}_4k.hdr', SKY + '.hdr')).astype(np.float32)
    px = (b[..., :3] + 0.5) * np.exp2(b[..., 3:] - 136.0) * (b[..., 3:] > 0)
    y = px @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    r, c = np.unravel_index(np.argmax(y), y.shape); h, w = y.shape
    th = (r + 0.5) / h * np.pi; ph = (c + 0.5) / w * 2 * np.pi
    # the way the engine unrolls a panorama: u = atan2(x, -z) / 2pi + .5
    a = ph - np.pi; d = [float(np.sin(th) * np.sin(a)), float(np.cos(th)), float(-np.sin(th) * np.cos(a))]
    print('sun towards', [round(v, 4) for v in d], 'elevation', round(90 - np.degrees(th), 1), 'peak', y.max(), 'mean upper', y[:h // 2].mean())
    part = px * (1 - np.minimum(1.0, 40.0 / np.maximum(y, 1e-6)))[..., None]; omega = (np.pi / h) * (2 * np.pi / w) * np.sin((np.arange(h) + .5) / h * np.pi)[:, None, None]
    sun = (part * omega).sum((0, 1)) / np.pi; print('sun lamp', sun.round(2)); px -= part
    dome = (px * omega * np.clip(np.cos((np.arange(h) + .5) / h * np.pi), 0, 1)[:, None, None]).sum((0, 1)) / np.pi; print('sky on flat ground', dome.round(3))
    os.makedirs(OUT + '/sky', exist_ok=True); write_hdr(OUT + '/sky/noon.hdr', px)
    json.dump({'dir': d, 'sun': sun.tolist(), 'dome': dome.tolist()}, open(OUT + '/sky/noon.json', 'w'))


def ground():
    os.makedirs(OUT + '/tex', exist_ok=True)
    for k, a in GROUND.items():
        got = {}
        for m, names in (('c', ('diff', 'diffuse', 'col_1', 'coll1', 'col_01', 'diff_1')), ('n', ('nor_gl',)), ('h', ('disp', 'height')), ('r', ('rough',))):
            for q in names:
                try: got[m] = fetch(f'{PH}Textures/jpg/2k/{a}/{a}_{q}_2k.jpg', f'{a}_{m}.jpg'); break
                except Exception as e: err = e
            else: print('missing', a, m, err)
        c = Image.open(got['c']).convert('RGB').resize((2048, 2048)); n = Image.open(got['n']).convert('RGB').resize((2048, 2048))
        one = lambda m, v: np.asarray(Image.open(got[m]).convert('L').resize((2048, 2048))) if m in got else np.full((2048, 2048), v, np.uint8)
        # colour + height, and slope + roughness: two pictures a ground
        Image.fromarray(np.dstack([np.asarray(c), one('h', 128)])).save(f'{OUT}/tex/{k}_ch.png', compress_level=1)
        Image.fromarray(np.dstack([np.asarray(n)[..., :2], one('r', 220)])).save(f'{OUT}/tex/{k}_nr.png', compress_level=1)
        print(k, a, sorted(got), 'mean', np.asarray(c).reshape(-1, 3).mean(0).round(), flush=True)
    for w in WALLS:
        for m, names in (('c', ('diff', 'diffuse', 'col_1')), ('n', ('nor_gl',)), ('arm', ('arm',))):
            for q in names:
                try: Image.open(fetch(f'{PH}Textures/jpg/2k/{w}/{w}_{q}_2k.jpg', f'{w}_{m}.jpg')).convert('RGB').save(f'{OUT}/tex/{w}_{m}.png', compress_level=1); break
                except Exception as e: err = e
            else: print('missing', w, m, err)


def sounds():
    os.makedirs(OUT + '/sfx', exist_ok=True)
    for f in os.listdir(MEDIA + '/sfx'):
        if f.endswith('.mp3') and not f.startswith('plane'): shutil.copyfile(f'{MEDIA}/sfx/{f}', f'{OUT}/sfx/{f}')


if __name__ == '__main__':
    os.makedirs(CACHE, exist_ok=True)
    sky(); ground(); sounds()
