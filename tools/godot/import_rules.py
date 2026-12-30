"""How the engine should store every picture and mesh of godot/assets.

    python tools/godot/import_rules.py && godot --headless --path godot --import

Those files are not in git, so neither are their .import files: this writes them.
"""
import glob, os

A = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../godot/assets'))
PIC = {'compress/mode': 2, 'mipmaps/generate': 'true', 'detect_3d/compress_to': 0, 'compress/normal_map': 2, 'roughness/mode': 1}


THIN = {'rye', 'oats', 'barley', 'flax', 'clover', 'meadow', 'sedge', 'reed', 'dill', 'parsley', 'fireweed'}      # sheets of thin stalks


def rule(f):
    d, n = f.split('/', 1); stem, ext = os.path.splitext(n)
    if ext == '.glb': return 'scene', {'meshes/ensure_tangents': 'false' if d in ('village', 'flora') or n == 'guts.glb' else 'true', 'meshes/generate_lods': 'false' if d in ('flora', 'village') else 'true', 'meshes/create_shadow_meshes': 'true', 'meshes/light_baking': 0, 'animation/import': 'false'}
    if ext == '.hdr': return 'texture', {**PIC, 'mipmaps/generate': 'false'}
    if ext not in ('.png', '.webp'): return None, None
    if n.split('/')[-1].startswith('ground_'): return 'texture', {**PIC, 'compress/mode': 0, 'mipmaps/generate': 'false', 'process/fix_alpha_border': 'false'}      # numbers, not colours
    if n.split('/')[-1].startswith('chart_'): return 'texture', {**PIC, 'compress/mode': 0 if stem.endswith(('_n', '_hand')) else 1, 'compress/lossy_quality': 0.95, 'compress/normal_map': 0, 'roughness/mode': 0}      # print a hair wide: block packing eats it
    if n.endswith('far_cover.png'): return 'texture', {**PIC, 'compress/mode': 0, 'process/fix_alpha_border': 'false'}
    if d == 'flora' and (stem.endswith('_card_n') or stem == 'stand_n'): return 'texture', {**PIC, 'compress/high_quality': 'true', 'process/fix_alpha_border': 'false'}      # normal, depth and share of the sky: four numbers, not a normal map
    if stem.endswith('_n') and d != 'tex': return 'texture', {**PIC, 'compress/normal_map': 1}
    if stem.endswith('_n'): return 'texture', {**PIC, 'compress/normal_map': 1}
    if d == 'flora' and stem.endswith('_c') and not stem.startswith('bark_'): return 'texture', {**PIC, 'mipmaps/preserve_alpha_test_coverage': 'true' if stem[:-2] in THIN else 'false', 'mipmaps/alpha_test_threshold': 0.4}
    if d in ('tiger', 't34') and stem.endswith('_g'): return 'texture', {**PIC, 'compress/mode': 0}      # three lights in one picture: any block packing smears one over the other
    if d in ('tiger', 't34') and stem.endswith('_c'): return 'texture', {**PIC, 'compress/high_quality': 'true'}
    return 'texture', dict(PIC)


for p in sorted(glob.glob(A + '/**/*.*', recursive=True)):
    if p.endswith('.import'): continue
    kind, want = rule(os.path.relpath(p, A).replace(os.sep, "/"))
    if not kind: continue
    q = p + '.import'; lines = open(q).read().split('\n') if os.path.exists(q) else ['[remap]', '', f'importer="{kind}"', 'type="CompressedTexture2D"' if kind == 'texture' else 'type="PackedScene"', '', '[deps]', '', f'source_file="res://assets/{os.path.relpath(p, A).replace(os.sep, "/")}"', '', '[params]', '']
    have = {l.split('=')[0]: i for i, l in enumerate(lines) if '=' in l and l.index('=') > 0}
    for k, v in want.items():
        if k in have: lines[have[k]] = f'{k}={v}'
        else: lines.append(f'{k}={v}')
    t = '\n'.join(lines)
    if not os.path.exists(q) or open(q).read() != t: open(q, 'w').write(t); print('set', os.path.relpath(p, A).replace(os.sep, "/"))
