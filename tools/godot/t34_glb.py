"""The museum T-34-85 out of its workshop (tools/t34) -> files Godot imports.

  python tools/godot/t34_glb.py <folder with the bakes> [godot project folder] [set, only this one: museum.json stays as it is]

<set>.npz/.json (geometry), <set>_color/_normal/_orm.png, for the inside sets <set>_g.webp with
<set>_layers.json, and shade.json (full/aovol.py)
-> assets/t34/<set>.glb, one mesh per group in the model's rest place, its pictures, and
   assets/t34/museum.json: frames, hinges, where the wheels and links sit, the sky tables.
The model has x left, z up, y to the rear, and its ground at 0.065; the game x left, y up, z ahead.
"""
import base64, gzip, json, os, shutil, sys
import numpy as np
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
from scipy.ndimage import median_filter
from glb import write_glb

Image.MAX_IMAGE_PIXELS = None
SRC = sys.argv[1]
OUT = (sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../godot')) + '/assets/t34'
SETS = ['hull', 'fit', 'run', 'turret', 'cup', 'liner', 'turin', 'cab', 'bay', 'engine']
ONLY = sys.argv[3] if len(sys.argv) > 3 else ''
if ONLY: SETS = [ONLY]
GAME = np.array([[1, 0, 0], [0, 0, 1], [0, -1, 0]], float)      # model -> game
ROLL = {'wheel': .415, 'idler': .25, 'sprocket': .315}
NOTE = 'made by tools/godot/t34_glb.py'


def place(m):  # 4x4 row matrix of the model frame -> 12 numbers: x, y, z axis, origin
    m = np.array(m, float).reshape(4, 4); r = GAME @ m[:3, :3] @ GAME.T; t = GAME @ m[:3, 3]
    return [round(float(v), 6) for v in np.concatenate([r.T.ravel(), t])]


POOL = ThreadPoolExecutor(8); WAIT = []
def keep(src, f): WAIT.append(POOL.submit(lambda: (src if isinstance(src, Image.Image) else Image.open(src)).convert('RGB').save(f, lossless=True, quality=10, method=1)))


def main():
    os.makedirs(OUT, exist_ok=True)
    meta = {'note': NOTE, 'sets': {}, 'parts': {}, 'roll': ROLL}
    for s in SETS:
        if not os.path.exists(f'{SRC}/{s}.npz'): continue
        J = json.load(open(f'{SRC}/{s}.json')); Z = np.load(f'{SRC}/{s}.npz'); meshes = []
        for g in J['groups']:
            uv = Z[g + '|u'].astype(float); uv[:, 1] = 1 - uv[:, 1]
            meshes.append((g, dict(pos=Z[g + '|p'] @ GAME.T, nor=Z[g + '|n'] @ GAME.T, uv=uv, ix=Z[g + '|i'].reshape(-1, 3))))
            q = {'set': s, 'frame': J['frame'].get(g, 'hull')}
            if g in J['layout']: q['at'] = [place(m) for m in J['layout'][g]]
            if g in J['pivots']: (x, f, z), (ax, af, az) = J['pivots'][g]; q['hinge'] = [[x, z, f], [ax, az, af]]
            meta['parts'][g] = q
        write_glb(f'{OUT}/{s}.glb', meshes)
        meta['sets'][s] = {'inside': bool(J.get('inside'))}
        # nothing is thrown away here: the engine packs them once, a second loss before it shows as squares
        for a, b in (('color', 'c'), ('normal', 'n'), ('orm', 'o')): keep(f'{SRC}/{s}_{a}.png', f'{OUT}/{s}_{b}.webp')
        if J.get('inside') and os.path.exists(f'{SRC}/{s}_g.webp'):
            shutil.copyfile(f'{SRC}/{s}_g.webp', f'{OUT}/{s}_g.webp'); meta['sets'][s]['layers'] = json.load(open(f'{SRC}/{s}_layers.json'))['scale']
        f = f'{SRC}/{s}_light_lamps.npy'
        if not J.get('inside') and os.path.exists(f):      # the lamps on the armour's own inner sides
            L = median_filter(np.load(f).astype('f4') @ np.array([.2126, .7152, .0722], 'f4'), 3); k = float(np.percentile(L[L > .02], 99.5))
            keep(Image.fromarray((np.sqrt(np.clip(L / k, 0, 1)) * 255).round().astype('u1')), f'{OUT}/{s}_g.webp'); meta['sets'][s]['glow'] = k
        print(s, sum(len(m[1]['ix']) for m in meshes), 'triangles', 'glow %.4f' % meta['sets'][s]['glow'] if 'glow' in meta['sets'][s] else '', flush=True)
    if not ONLY and os.path.exists(f'{SRC}/shade.json'):
        for k, t in json.load(open(f'{SRC}/shade.json')).items():
            open(f'{OUT}/shade_{k}.bin', 'wb').write(gzip.decompress(base64.b64decode(t['b64']))); meta['shade_' + k] = {'size': t['size'], 'lo': t['lo'], 'hi': t['hi']}
    for w in WAIT: w.result()
    if not ONLY: json.dump(meta, open(OUT + '/museum.json', 'w'))


main()
