"""All parts into one flora.glb, one kit.json, and the card pictures beside them.

  python pack.py <parts folder> <cards folder> <out folder>
"""
import glob, json, os, shutil, sys
import numpy as np
from glb import write_glb

PARTS, CARDS, OUT = sys.argv[1:4]
LEV = {'tree': [55, 190, 420], 'bush': [32, 110, 240]}
TINT = {}
# crop_colour() of land.gdshaderinc: the carpet has to end in the colour the ground goes on with
LAND = {1: (.268, .200, .076), 2: (.172, .178, .062), 5: (.125, .165, .058), 6: (.046, .078, .022), 7: (.070, .118, .032), 8: (.150, .150, .056), 12: (.108, .132, .046)}


def main():
    os.makedirs(OUT, exist_ok=True); meshes, kit, tri = [], {}, {}
    for f in sorted(glob.glob(PARTS + '/*.json')):
        j = json.load(open(f)); k = j['kind']; z = np.load(f[:-5] + '.npz', allow_pickle=False); names = sorted({n.split('/')[0] for n in z.files})
        for n in names:
            m = {a: z[f'{n}/{a}'] for a in ('pos', 'nor', 'uv', 'uv2', 'col', 'ix') if f'{n}/{a}' in z.files}
            if len(m['ix']): meshes.append((n, m)); tri[n] = len(m['ix'])
        if 'kit' in j:
            kit[k] = j['kit']
            if 'field' in kit[k] and 'mean' in kit[k]: kit[k]['tint'] = [round(1 + (c * 1.08 / m - 1) * .85, 3) for c, m in zip(LAND[kit[k]['field']], kit[k]['mean'])]
        if 'kit' in j: [shutil.copy(p, OUT) for p in glob.glob(f'{PARTS}/{k}_*.png')]; continue
        for x in 'cn': shutil.copy(f"{CARDS}/{j['cards']}_{x}.png", OUT)
        P = j['plants']; H = j['high']; mean = lambda a: round(float(np.mean([p[a] / H for p in P])), 3); bush = j['cls'] == 'bush'
        kit[k] = dict(**{'class': j['cls']}, leaf=j['cards'], high=H, many=len(P), stem=0 if bush else round(float(np.mean([p['stem'] for p in P])), 3), egg=[mean('half_width'), mean('half_height'), mean('centre')], tint=TINT.get(k, [1, 1, 1]), far=j.get('levels') or LEV[j['cls']], bark='bark_' + j['bark'][0], bark_young='bark_' + j['bark'][1] if j['bark'][1] else '', twig=j['twig'],
                      hides=round(float(np.mean([p['hides_per_m'] for p in P])), 3), topples=not bush, natural=j['natural'], card=k + '_card', views=8)
        if bush: kit[k]['wide'] = round(float(np.mean([p['half_width'] for p in P])), 2)
    write_glb(OUT + '/flora.glb', meshes, small=True)
    for k, v in kit.items(): v['triangles'] = [[sum(tri.get(f'{k}_{i}_{p}_{l}', 0) for p in ('leaf', 'bark', 'card')) for l in range(4)] for i in range(v['many'])]
    json.dump(kit, open(OUT + '/kit.json', 'w'), indent=1); print(len(meshes), 'meshes', os.path.getsize(OUT + '/flora.glb') // 1024, 'KB', list(kit))


main()
