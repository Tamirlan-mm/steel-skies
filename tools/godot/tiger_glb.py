"""The Tiger 131 pack of the web game -> files Godot imports.

  python tools/godot/tiger_glb.py [godot project folder] [folder with the bakes, or -] [engine]

public/media/tiger131/v2/<set>.json (geometry, see src/vehicles/tiger131/decode.worker.js)
With "engine" only the engine room is made: it came later and has a pack and a list (engine.json) of its own.
-> assets/tiger/<set>.glb, one mesh per group in the model's rest place, and
   assets/tiger/tiger.json: frames, hinges, where the wheels and links sit.
The 4K pictures are copied as they are; where the workshop's bakes (<set>_color.png ...) and light layers
(<set>_g.webp, <set>_layers.json) are at hand, those are taken: they went through no lossy file. Axes stay the game's: x left, y up, z ahead.
"""
import base64, gzip, json, os, shutil, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from glb import write_glb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
PACK = ROOT + '/public/media/tiger131/v2'
OUT = (sys.argv[1] if len(sys.argv) > 1 else ROOT + '/godot') + '/assets/tiger'
BAKES = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] != '-' else None
ROOM = 'engine' in sys.argv[3:]
Image.MAX_IMAGE_PIXELS = None
OUTSIDE = ['hull', 'fit', 'rear', 'run', 'turret']
INSIDE = ['turin', 'liner', 'front', 'bay']


def unzig(b, k, n):
    z = b[k:k + n].astype(np.uint16) | (b[k + n:k + 2 * n].astype(np.uint16) << 8)
    d = (z >> 1) ^ (0 - (z & 1)).astype(np.uint16)
    return np.cumsum(d.astype(np.uint32), dtype=np.uint32).astype(np.uint16)


def group(b, g):
    n, m, k = g['v'], g['t'] * 3, g['at']
    c = [unzig(b, k + 2 * n * i, n).astype(np.float64) for i in range(7)]
    k += 14 * n
    lo, sz = g['lo'], g['size']
    p = np.stack([lo[0] + c[0] * sz[0] / 65535, lo[2] + c[2] * sz[2] / 65535, -(lo[1] + c[1] * sz[1] / 65535)], 1)
    a, q = c[3] / 32767.5 - 1, c[4] / 32767.5 - 1
    w = 1 - np.abs(a) - np.abs(q)
    neg = w < 0
    a2 = np.where(neg, (1 - np.abs(q)) * np.where(a >= 0, 1, -1), a)
    q2 = np.where(neg, (1 - np.abs(a)) * np.where(q >= 0, 1, -1), q)
    nr = np.stack([a2, w, -q2], 1); nr /= np.linalg.norm(nr, axis=1, keepdims=True)
    uv = np.stack([c[5] / 65535, 1 - c[6] / 65535], 1)
    d = b[k:k + m].astype(np.int64) | (b[k + m:k + 2 * m].astype(np.int64) << 8) | (b[k + 2 * m:k + 3 * m].astype(np.int64) << 16)
    # index = highest so far - d, where highest so far is one past the largest index yet
    ix = np.empty(m, np.int64); hi = 0; dl = d.tolist()
    for i, x in enumerate(dl):
        v = hi - x
        ix[i] = v
        if v >= hi: hi = v + 1
    assert ix.min() >= 0 and ix.max() < n, g['name']
    return p.astype('<f4'), nr.astype('<f4'), uv.astype('<f4'), ix.reshape(-1, 3).astype('<u4')


FROM, SIGN = [0, 2, 1, 3], [1, 1, -1, 1]
def place(rows):  # 4x4 row matrices of the model frame -> 12 numbers: x, y, z axis, origin
    out = []
    for m in rows:
        t = [[SIGN[r] * SIGN[c] * m[FROM[r] * 4 + FROM[c]] for c in range(4)] for r in range(4)]
        out.append([round(t[r][c], 6) for c in range(4) for r in range(3)])
    return out


POOL = ThreadPoolExecutor(8); WAIT = []
def keep(src, f): WAIT.append(POOL.submit(lambda: Image.open(src).convert('RGB').save(f, lossless=True, quality=10, method=1)))


def main():
    os.makedirs(OUT, exist_ok=True)
    tank = json.load(open(PACK + '/tank.json'))
    meta = {'sets': {}, 'lids': tank['lids'], 'lamps': tank['lamps'], 'roll': {}, 'parts': {}}
    for s in ['engine'] if ROOM else OUTSIDE + INSIDE:
        d = json.load(open(f'{PACK}/{s}.json')); b = np.frombuffer(gzip.decompress(base64.b64decode(d['b64'])), np.uint8)
        meshes = []
        for g in d['groups']:
            p, n, uv, ix = group(b, g); meshes.append((g['name'], dict(pos=p, nor=n, uv=uv, ix=ix)))
            q = {'set': s, 'frame': g.get('frame', 'hull')}
            if g.get('layout'): q['at'] = place(g['layout'])
            if g.get('pivot'): (x, f, z), (ax, af, az) = g['pivot']; q['hinge'] = [[x, z, f], [ax, az, af]]
            meta['parts'][g['name']] = q
        write_glb(f'{OUT}/{s}.glb', meshes)
        meta['roll'].update((d.get('extra') or {}).get('_ROLL') or {})
        meta['sets'][s] = {'inside': bool(d.get('inside')), **tank['sets'][s]}
        for k in 'cno' + ('g' if d.get('inside') else ''):
            raw = BAKES and f'{BAKES}/{s}_{dict(c="color", n="normal", o="orm").get(k)}.png'
            if BAKES and k == 'g': shutil.copyfile(f'{BAKES}/{s}_g.webp', f'{OUT}/{s}_g.webp'); meta['sets'][s]['layers'] = json.load(open(f'{BAKES}/{s}_layers.json'))['scale']
            elif BAKES: keep(raw, f'{OUT}/{s}_{k}.webp')
            else: shutil.copyfile(f'{PACK}/4k/{s}_{k}.webp', f'{OUT}/{s}_{k}.webp')
        print(s, sum(len(m[1]['ix']) for m in meshes), 'triangles', flush=True)
    if ROOM:
        for w in WAIT: w.result()
        # its light goes into the small pack as it was baked
        shutil.copyfile(OUT + '/engine_g.webp', OUT + '/../extra/light_engine.bin')
        return json.dump({k: meta[k] for k in ('sets', 'parts')}, open(OUT + '/engine.json', 'w'))
    sh = json.load(open(PACK + '/shade.json'))
    for k in ('hull', 'turret'):
        t = sh[k]; raw = gzip.decompress(base64.b64decode(t['b64'])); open(f'{OUT}/shade_{k}.bin', 'wb').write(raw)
        meta['shade_' + k] = {'size': t['size'], 'lo': t['lo'], 'hi': t['hi']}
    shutil.copyfile(PACK + '/grain.webp', OUT + '/grain.webp')
    for w in WAIT: w.result()
    json.dump(meta, open(OUT + '/tiger.json', 'w'))


main()
