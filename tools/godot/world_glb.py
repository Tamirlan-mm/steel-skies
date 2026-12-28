"""python tools/godot/world_glb.py <work folder from world.mjs> [godot project folder]
The old map and the T-34 as files Godot reads: assets/map/* and assets/t34/*."""
import base64, json, os, sys
import numpy as np
from PIL import Image
from glb import write_glb

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '../..'))
W = sys.argv[1]; G = sys.argv[2] if len(sys.argv) > 2 else ROOT + '/godot'
MAP, TK = G + '/assets/map', G + '/assets/t34'
for d in (MAP, TK): os.makedirs(d, exist_ok=True)
f32 = lambda s, n=None: np.frombuffer(base64.b64decode(s), '<f4').reshape(-1, n) if n else np.frombuffer(base64.b64decode(s), '<f4')


def mesh(g):
    p = f32(g['pos'], 3); n = f32(g['nor'], 3); ix = np.frombuffer(base64.b64decode(g['ix']), '<u4').reshape(-1, 3)
    return dict(pos=p, nor=n, ix=ix, uv=f32(g['uv'], g['uvN'])[:, :2] if g.get('uv') else None, col=f32(g['col'], g['colN'])[:, :3] if g.get('col') else None)


def world():
    w = json.load(open(W + '/world.json'))
    for f in ('height.f32', 'far.f32'): open(f'{MAP}/{f}', 'wb').write(open(f'{W}/{f}', 'rb').read())
    for f in ('ground_a', 'ground_b'):
        a = np.frombuffer(open(f'{W}/{f}.rgba', 'rb').read(), np.uint8).reshape(2048, 2048, 4); Image.fromarray(a, 'RGBA').save(f'{MAP}/{f}.png')
    houses = []
    for k in sorted({k.split(':')[1] for k in w['geo'] if k.startswith('house:')}):
        for part in ('walls', 'roof', 'trim', 'ruin', 'rubble'): houses.append((f'{k}_{part}', mesh(w['geo'][f'house:{k}:{part}'])))
    write_glb(MAP + '/houses.glb', houses)
    write_glb(MAP + '/small.glb', [(k.replace('+', '_'), mesh(w['geo'][k])) for k in ('rocks', 'fence-posts', 'fence-rails', 'telegraph-poles', 'hedge-banks') if k in w['geo']])
    for k in ('c', 'n', 'r'):
        if w['pic'].get('trim_' + k): open(f'{MAP}/trim_{k}.png', 'wb').write(base64.b64decode(w['pic']['trim_' + k]))
    place = {}
    for k, i in w['inst'].items():
        if k.startswith('trees') or k == 'groundcover': continue
        m = f32(i['m'], 16); c = f32(i['c'], 3) if i['c'] else np.ones((i['n'], 3), 'f4')
        place[k.replace('+', '_')] = np.concatenate([m[:, [0, 1, 2, 4, 5, 6, 8, 9, 10, 12, 13, 14]], c], 1).round(4).tolist()
    keep = ('kind', 'species', 'role', 'x', 'y', 'z', 'r', 'h', 'arch', 'yaw', 's', 'tint')
    json.dump({'seed': w['seed'], 'features': w['features'], 'place': place, 'props': [{k: p[k] for k in keep if p.get(k) is not None} for p in w['props']]}, open(MAP + '/map.json', 'w'))
    return w


def t34():
    t = json.load(open(W + '/t34.json')); parts, meta = [], {}
    for k, g in t['geo'].items():
        e = g['extra']; m = mesh(g); mat = e['mat']
        kind = 'marks' if 'marking' in mat else 'belt' if 'belt' in mat else 'track' if mat == 'track' else 'rust' if 'rust' in mat else 'tyre' if 'rubber' in mat else 'wood' if mat == '' else 'steel' if 'crown' in mat else 'paint'
        if e['flat']:  # the old game shades these by the face: give each triangle its own normal
            tri = m['pos'][m['ix'].reshape(-1)].reshape(-1, 3, 3); fn = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]); fn /= np.maximum(np.linalg.norm(fn, axis=1, keepdims=True), 1e-9)
            src = m['ix'].reshape(-1)
            m = dict(pos=m['pos'][src], nor=np.repeat(fn, 3, 0).astype('f4'), ix=np.arange(len(src), dtype='u4').reshape(-1, 3), uv=None, col=m['col'][src] if m['col'] is not None else None)
        else: src = None
        pick = lambda a: a if src is None else a[src]
        if g.get('belt'): m['uv'] = pick(f32(g['belt'], 2))
        if g.get('spin'): s = pick(f32(g['spin'], 3)); m['uv'] = s[:, :2]; m['uv2'] = np.stack([1 / s[:, 2], s[:, 2] * 0], 1)
        if g.get('mkuv'): m['uv'] = pick(f32(g['mkuv'], 2))
        parts.append((f"{e['frame']}_{kind}{'_spin' if g.get('spin') else ''}_{len(parts)}", m))
    write_glb(TK + '/t34.glb', parts)
    json.dump({'spec': t['spec'], 'at': t['at'], 'hullBox': t['hullBox'], 'turretBox': t['turretBox'], 'path': {'perim': t['path']['perim'], 'samples': t['path']['samples'], 'data': f32(t['path']['data']).round(5).tolist()}}, open(TK + '/t34.json', 'w'))
    print('t34', sum(len(m['ix']) for _, m in parts), 'triangles', [n for n, _ in parts])


def preview(w):
    H = np.frombuffer(open(W + '/height.f32', 'rb').read(), '<f4').reshape(1025, 1025)
    A = np.asarray(Image.open(MAP + '/ground_a.png')).astype('f4')[::2, ::2] / 255; B = np.asarray(Image.open(MAP + '/ground_b.png')).astype('f4')[::2, ::2]
    gy, gx = np.gradient(H[:1024, :1024]); s = np.clip(0.75 - gx * 1.2 - gy * 1.2, 0.2, 1.3)[..., None]
    crop = (B[..., 0] / 40).round().astype(int); pal = np.array([[80, 115, 50], [190, 170, 90], [170, 150, 100], [105, 80, 60], [115, 115, 65], [75, 105, 50]])
    im = pal[np.clip(crop, 0, 5)] * (1 - 0.5 * A[..., 3:]) * 1.0
    im = np.where(A[..., 2:3] * 16 < 2.8, [190, 170, 130], im) * s; im = np.clip(im, 0, 255).astype(np.uint8)
    for p in w['props']:
        x, z = int(p['x'] + 512), int(p['z'] + 512); r = 2 if p['kind'] in ('tree', 'grove') else 5 if p['kind'] == 'house' else 1
        im[max(0, z - r):z + r, max(0, x - r):x + r] = (30, 60, 25) if r == 2 else (200, 60, 50) if r == 5 else (150, 150, 150)
    Image.fromarray(im).save(W + '/preview.png'); print('heights', H.min(), H.max())


w = world(); t34(); preview(w)
