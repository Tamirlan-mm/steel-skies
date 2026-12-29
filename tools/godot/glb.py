"""A small .glb writer: a list of (name, {pos, nor, ix, uv, uv2, col}) becomes one mesh and one node each.
small: colours in bytes, short indices."""
import json, os, struct
import numpy as np


def write_glb(path, meshes, small=False):
    js = {'asset': {'version': '2.0', 'generator': 'steel-skies'}, 'scene': 0, 'scenes': [{'nodes': []}], 'nodes': [], 'meshes': [], 'accessors': [], 'bufferViews': [], 'buffers': [{}], 'materials': [{'name': os.path.basename(path)[:-4]}]}
    blob = bytearray()

    def acc(a, kind, comp, target):
        while len(blob) % 4: blob.append(0)
        js['bufferViews'].append({'buffer': 0, 'byteOffset': len(blob), 'byteLength': a.nbytes, 'target': target}); blob.extend(a.tobytes())
        e = {'bufferView': len(js['bufferViews']) - 1, 'componentType': comp, 'count': len(a) if kind != 'SCALAR' else a.size, 'type': kind}
        if kind == 'VEC3' and target == 34962: e['min'] = a.min(0).tolist(); e['max'] = a.max(0).tolist()
        js['accessors'].append(e); return len(js['accessors']) - 1

    f = lambda a: np.ascontiguousarray(a, dtype='<f4')
    for name, m in meshes:
        if not len(m['ix']): continue
        at = {'POSITION': acc(f(m['pos']), 'VEC3', 5126, 34962), 'NORMAL': acc(f(m['nor']), 'VEC3', 5126, 34962)}
        if m.get('uv') is not None: at['TEXCOORD_0'] = acc(f(m['uv']), 'VEC2', 5126, 34962)
        if m.get('uv2') is not None: at['TEXCOORD_1'] = acc(f(m['uv2']), 'VEC2', 5126, 34962)
        if m.get('col') is not None and small: at['COLOR_0'] = acc(np.ascontiguousarray((np.concatenate([m['col'][:, :3], np.ones((len(m['col']), 1))], 1).clip(0, 1) * 255 + .5).astype('u1')), 'VEC4', 5121, 34962); js['accessors'][-1]['normalized'] = True
        elif m.get('col') is not None: at['COLOR_0'] = acc(f(np.concatenate([m['col'], np.ones((len(m['col']), 1))], 1) if m['col'].shape[1] == 3 else m['col']), 'VEC4', 5126, 34962)
        js['meshes'].append({'name': name, 'primitives': [{'attributes': at, 'indices': acc(np.ascontiguousarray(m['ix'], dtype='<u2').reshape(-1), 'SCALAR', 5123, 34963) if small and len(m['pos']) < 65535 else acc(np.ascontiguousarray(m['ix'], dtype='<u4').reshape(-1), 'SCALAR', 5125, 34963), 'material': 0}]})
        js['nodes'].append({'name': name, 'mesh': len(js['meshes']) - 1}); js['scenes'][0]['nodes'].append(len(js['nodes']) - 1)
    while len(blob) % 4: blob.append(0)
    js['buffers'][0]['byteLength'] = len(blob)
    t = json.dumps(js, separators=(',', ':')).encode(); t += b' ' * (-len(t) % 4)
    with open(path, 'wb') as o:
        o.write(struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(t) + 8 + len(blob)) + struct.pack('<II', len(t), 0x4E4F534A) + t + struct.pack('<II', len(blob), 0x004E4942) + blob)
