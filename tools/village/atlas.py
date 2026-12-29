"""One picture for everything that stands further than 60 m: every material of the kit as a strip that repeats sideways, so that levels 1 and 2 of a
model are one mesh with one material. `python atlas.py <village> <work>` draws far_c/_n/_arm.png and far.json (where each strip lies); models.py
lays the meshes on it with onto()."""
import json, os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); W, HIGH, GUT, WIDE = 1024, 4096, 12, 8.      # WIDE: metres across the picture, about
# strip: picture, metres of one tile, normal strength, metres of height, pitch of its rows (0: may be moved freely), turned a quarter
STRIPS = {'logwall': ('logwall', 2., 1., 3.2, .25, 0), 'logs': ('log', 2., 1.2, 2.3, 2., 0), 'boards': ('wood', 2., 1.1, 4.2, .125, 0), 'boards|': ('wood', 2., 1.1, 3.6, 0, 1), 'paint': ('paint', 1., .8, 3.9, .125, 0),
          'paint|': ('paint', 1., .8, 3.2, 0, 1), 'thatch': ('thatch', 2.5, 1.3, 5.7, 0, 0), 'shingle': ('shingle', 3.2, 1.2, 4.7, 0, 0), 'tin': ('tin', 2., 1., 4.7, 0, 0), 'stone': ('stone', 2.3, 1.2, 1.55, 0, 0), 'brick': ('brick', 1.7, 1.1, 2.2, 0, 0), 'lime': ('lime', 1., .8, 2.2, 0, 0)}
CARDS = {'glass': (0, 384, 384, .5), 'signs': (384, 640, 640, .6)}      # whole pictures side by side in the lowest strip: x, width, height of the whole, normal strength
lin = lambda a: np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4)
srgb = lambda a: np.where(a <= .0031308, a * 12.92, 1.055 * np.clip(a, 1e-9, None) ** (1 / 2.4) - .055)


def draw(village, work):
    from PIL import Image
    def load(tex):
        d = next(d for d in (village, work) if os.path.exists(f'{d}/{tex}_c.png')); a = [np.asarray(Image.open(f'{d}/{tex}_{k}.png').convert('RGB'), np.float32) / 255 for k in ('c', 'n', 'arm')]; a[0] = lin(a[0]); a[1] = a[1] * 2 - 1; return a
    def fit(a, w, h): return np.stack([np.asarray(Image.fromarray(a[..., i]).resize((w, h), Image.BOX)) for i in range(3)], -1)
    def turned(a): c, n, r = (np.roll(np.rot90(q, 1), 0, 0) for q in a); return c, np.stack([-n[..., 1], n[..., 0], n[..., 2]], -1), r        # the picture and what its normals mean
    low = 384; ppm = (HIGH - low - GUT * (2 * len(STRIPS) + 2)) / sum(s[3] for s in STRIPS.values()); out = [np.zeros((HIGH, W, 3), np.float32) for _ in 'cna']; out[1][..., 2] = 1; made = []
    for name, (tex, size, bump, high, pitch, turn) in STRIPS.items():
        a = load(tex); a = turned(a) if turn else a; n = max(1, round(WIDE / size)); tw, th = round(W / n), round(size * ppm); c, nn, r = (fit(q, tw, th) for q in a); nn[..., :2] *= bump; H = round(high * ppm); gain = float(np.clip(.95 / np.quantile(c, .998), 1., 1.5)); made.append((float(c.mean()), name, [np.clip(c * gain, 0, 1), nn, r], n, th, H, gain))
    y = 0; lay = {}
    for _, name, a, n, th, H, gain in sorted(made, key=lambda q: q[0]):         # dark next to dark, so that the small mip levels do little harm
        rows = np.arange(-GUT, H + GUT) % th; xs = np.arange(W)
        for o, q in zip(out, a): o[y:y + len(rows)] = q[rows][:, (xs * q.shape[1] * n / W).astype(int) % q.shape[1]]
        lay[name] = dict(n=n, size=STRIPS[name][1], y=y + GUT, scale=th / STRIPS[name][1], high=H / (th / STRIPS[name][1]), pitch=STRIPS[name][4], gain=gain); y += len(rows)
    for name, (x, w, h, bump) in CARDS.items():
        a = load(name); a = [fit(q, w, h)[:HIGH - y] for q in a]; a[1][..., :2] *= bump; lay[name] = dict(card=[x / W, y / HIGH, w / W, h / HIGH])
        for o, q in zip(out, a): o[y:y + len(q), x:x + w] = q
    out[1] /= np.linalg.norm(out[1], axis=-1, keepdims=True); pics = {'c': srgb(out[0]), 'n': out[1] * .5 + .5, 'arm': out[2]}
    for k, q in pics.items(): Image.fromarray((np.clip(q, 0, 1) * 255 + .5).astype(np.uint8)).save(f'{village}/far_{k}.png', optimize=True)
    json.dump(lay, open(HERE + '/far.json', 'w'), indent=0); print('far', f'{ppm:.0f} px a metre', y, {k: round(v['gain'], 2) for k, v in lay.items() if 'gain' in v})


def onto(parts, lay={}):
    """the parts of one level as one mesh on the shared picture; every island of the uv moves whole tiles, or rows, until it lies inside its strip"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    lay = lay or json.load(open(HERE + '/far.json')); pos, nor, uvs, col, ix, at = [], [], [], [], [], 0
    for part, p in parts.items():
        F, uv, c = p['ix'], np.array(p['uv'], float), np.array(p['col'], float); n = len(uv)
        if 'card' in lay[part]: x, y, w, h = lay[part]['card']; new = uv * [w, h] + [x, y]
        else:
            e = np.concatenate([F[:, :2], F[:, 1:]]); k, lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), False); lo = np.full((k, 2), 1e9); hi = -lo; np.minimum.at(lo, lab, uv); np.maximum.at(hi, lab, uv); d = hi - lo; new = np.zeros((n, 2)); s = lay[part]; r = lay.get(part + '|')
            turn = (d[:, 1] > s['high']) & (d[:, 0] <= r['high']) if r else np.zeros(k, bool)
            for t, q in ((False, s), (True, r)):
                i = turn[lab] == t
                if not i.any(): continue
                u, v = (uv[:, 1], -uv[:, 0]) if t else (uv[:, 0], uv[:, 1]); vl = -hi[:, 0] if t else lo[:, 1]; dv = d[:, 0] if t else d[:, 1]; a = vl % q['size']; b = np.where(a + dv <= q['high'], a, vl % q['pitch'] if q['pitch'] else 0.); b = np.where(b + dv <= q['high'], b, 0.); f = np.minimum(1, q['high'] / np.maximum(dv, 1e-6))
                new[i] = np.stack([u / q['size'] / q['n'], (q['y'] + (b[lab] + (v - vl[lab]) * f[lab]) * q['scale']) / HIGH], 1)[i]; c[i] = c[i] / q['gain']
        pos.append(p['pos']); nor.append(p['nor']); uvs.append(new); col.append(np.clip(c, 0, 1)); ix.append(F + at); at += n
    return dict(pos=np.concatenate(pos), nor=np.concatenate(nor), uv=np.concatenate(uvs), col=np.concatenate(col), ix=np.concatenate(ix))


if __name__ == '__main__': draw(*sys.argv[1:3])
