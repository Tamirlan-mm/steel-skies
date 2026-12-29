"""The pictures as the game needs them: from the full-size ones the programs draw to no more than the eye can use.

  python lighten.py <full folder> <game's flora folder>        (last step, after pack.py wrote into <full folder>)

At 1440 lines and 60 degrees a pixel is 0.8 mm for every metre away. Sheets of leaves drawn at 0.4-1.0 mm a point are halved
(the same picture from 2.5 m on); the tall crops, already at 1.1-2.1 mm, and the weeds of thin stems (small sheets) keep their colour and only have the relief halved.
The cover (alpha over 0.4) of every halved picture is brought back to what it was, or thin twigs would vanish.
Only files that come out different are written."""
import glob, hashlib, io, json, os, shutil, sys
import numpy as np
from PIL import Image
from scipy import ndimage as nd

FULL, OUT = sys.argv[1:3]
KEEP = {'rye', 'oats', 'barley', 'flax', 'clover', 'meadow', 'sedge', 'reed', 'harvest', 'stand', 'nettle', 'parsley', 'hogweed', 'wormwood', 'thistle', 'fireweed', 'dill'}      # colour stays, relief halved
THIN = {'burdock', 'plantain', 'hemp', 'sunflower', 'beet', 'cabbage', 'potato'}      # stems a point wide: thin lines count for more, or the leaves would float
CARDS = set(sys.argv[3].split(',')) if len(sys.argv) > 3 else None                                      # which far pictures of trees to halve; none named: all


def half(x): h, w = x.shape[0] // 2, x.shape[1] // 2; return x[:h * 2, :w * 2].reshape(h, 2, w, 2, -1).mean((1, 3))


def colour(c, thin=False):
    c = c.astype('f8') / 255
    if c.shape[-1] == 3: return half(c)
    a = c[..., 3:]; k = half(a); rgb = half(c[..., :3] * (a + .004)) / (k + .004); want = float((a > .4).mean()); k = half(a ** 3) ** (1 / 3) if thin else k; v = np.sort(k.ravel()); t = float(np.clip(v[int((1 - want) * (len(v) - 1))], .08, .9))
    return np.dstack([rgb, np.interp(k, [0, t, 1], [0, .4, 1])])      # as much of it over the line as before, and what is solid stays solid


def put(x, path, cover=None, sheet=False):
    x = (x.clip(0, 1) * 255 + .5).astype(np.uint8) if x.dtype != np.uint8 else x.copy()
    if cover is not None: # far from anything drawn there is one flat tone: nothing to see, and much less to store
        if cover.shape != x.shape[:2]: cover = np.asarray(Image.fromarray(cover).resize((x.shape[1], x.shape[0]), Image.BOX))
        far = nd.distance_transform_edt(cover < 3) > 16; x[far] = [128, 128, 255][:3] + [255] * (x.shape[-1] - 3) if sheet else np.append(x[~far][:, :3].mean(0).astype(np.uint8), [0] * (x.shape[-1] - 3))
    b = io.BytesIO(); Image.fromarray(x).save(b, 'PNG', optimize=True); b = b.getvalue()
    if not os.path.exists(path) or open(path, 'rb').read() != b: open(path, 'wb').write(b); return True


def main():
    os.makedirs(OUT, exist_ok=True); kit = json.load(open(FULL + '/kit.json')); names = {q[f] for q in kit.values() for f in ('leaf', 'bark', 'bark_young', 'card') if q.get(f)}; new = []; was = now = 0; seen = OUT.rstrip('/') + '.sums.json'; sums = json.load(open(seen)) if os.path.exists(seen) else {}
    for k in sorted(names):
        two = [f'{FULL}/{k}_{x}.png' for x in 'cn']; sha = hashlib.sha1((b'4' if k in KEEP and k in ('nettle', 'parsley', 'hogweed', 'wormwood', 'thistle', 'fireweed', 'dill') else b'3' if k in THIN else b'2') + b''.join(open(p, 'rb').read() for p in two)).hexdigest(); outs = [f'{OUT}/{k}_{x}.png' for x in 'cn']
        if sums.get(k) == sha and all(map(os.path.exists, outs)): was += sum(map(os.path.getsize, two)); now += sum(map(os.path.getsize, outs)); continue
        sums[k] = sha
        c, n = (np.asarray(Image.open(f'{FULL}/{k}_{x}.png')) for x in 'cn'); a = c[..., 3] if c.shape[-1] == 4 and not k.startswith('bark_') else None; card = k.endswith('_card')
        bark = k.startswith('bark_'); do = not bark and k not in KEEP and (not card or CARDS is None or k[:-5] in CARDS)
        C = colour(c, k in THIN) if do else c; N = n if bark or (card and not do) else half(n.astype('f8') / 255)
        for x, y, s in ((C, 'c', False), (N, 'n', True)):
            p = f'{OUT}/{k}_{y}.png'; flat = a if not (card and s) else None
            if put(x, p, flat, s): new.append(os.path.basename(p))
            was += os.path.getsize(f'{FULL}/{k}_{y}.png'); now += os.path.getsize(p)
    json.dump(sums, open(seen, 'w'))
    for f in ('flora.glb', 'kit.json'):
        if not os.path.exists(f'{OUT}/{f}') or open(f'{OUT}/{f}', 'rb').read() != open(f'{FULL}/{f}', 'rb').read(): shutil.copy(f'{FULL}/{f}', OUT); new.append(f)
    for p in glob.glob(OUT + '/*.png'):
        if os.path.basename(p)[:-6] not in names: os.remove(p); print('no kind uses', os.path.basename(p))
    print(f'pictures {was / 1e6:.0f} -> {now / 1e6:.0f} MB, written', len(new))


main()
