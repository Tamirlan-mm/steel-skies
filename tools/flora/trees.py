"""Trees and bushes of the kit: skeleton, cards, levels, far pictures.

  python trees.py <cards folder> <out folder> <parts folder> <kind> ...      each kind leaves <parts>/<kind>.npz and .json for pack.py
"""
import json, os, sys, time
import numpy as np
from PIL import Image
import skeleton as S
from dress import *

def prune(p, y):
    """Shoots from the foot of an orchard tree are cut away."""
    y *= p.h; p.tw = [t for t in p.tw if t[0][1] > y]; p.br = [b for b in p.br if not b['lev'] or b['p'][:, 1].max() > y]; return p


# kind: cards, barks (old, young), the plants, far cell, class
b, sp, pi, ld, cr, sh = S.birch, S.spruce, S.pine, S.leader, S.crown, S.shrub
TREES = {
    'birch': dict(cards='birch', bark=('birch', 'birchw'), high=19, make=[lambda h: b(h, 3, peak=.36, dome=.62), lambda h: b(h, 11, wide=.235, low=.14, weep=1.15, peak=.46, dome=.5), lambda h: b(h, 23, wide=.165, low=.30, weep=.85, dome=.65), lambda h: b(h, 41, twin=True, wide=.20, low=.14, peak=.42, dome=.55)], natural=(14, 24), opt=dict(twig=(.30, .23, .21), hang=1.1)),
    'spruce': dict(cards='spruce', bark=('spruce', None), high=22, make=[lambda h: sp(h, 5), lambda h: sp(h, 17, wide=.145, low=.10), lambda h: sp(h, 29, wide=.205, low=.03)], natural=(16, 28), leaf=18500, opt=dict(fronts='up', thin=True, fold=.12, droop=.06, along=.8)),
    'sprucelet': dict(cards='spruce', bark=('spruce', None), high=3.6, make=[lambda h: sp(h, 7, wide=.24, low=.02, comb=0, old=False), lambda h: sp(h, 8, wide=.31, low=.02, comb=0, old=False)], natural=(1.5, 7), opt=dict(fronts='up', leaf=8000, bark=1500, mid=1100, midbark=300, far=110, fold=.12, droop=.03), cell=(128, 256)),
    'pine': dict(cards='pine', bark=('pine', 'pinew'), high=21, make=[lambda h: pi(h, 4), lambda h: pi(h, 15, clear=.40, wide=.24, old=True), lambda h: pi(h, 33, clear=.60, wide=.155, lean=.05)], natural=(15, 27), opt=dict(droop=-.04, fold=.14)),
    'lime': dict(cards='lime', bark=('lime', None), high=19, make=[lambda h: cr(h, 6, clear=.10, wide=.32, mid=.55, tall=.45, egg=.10, r=.0185, lumps=60, fork=.16, forks=4, spread=.40, step=.018), lambda h: cr(h, 20, clear=.11, wide=.36, mid=.54, tall=.45, egg=.16, r=.020, lumps=56, fork=.18, forks=3, spread=.5), lambda h: cr(h, 31, clear=.13, wide=.28, mid=.565, tall=.435, egg=.10, r=.0165, lumps=58, fork=.2, forks=3, spread=.35)], natural=(15, 25), opt=dict(thin=True, far=212, farbark=88)),
    'maple': dict(cards='maple', bark=('maple', None), high=18, make=[lambda h: cr(h, 8, clear=.15, wide=.38, mid=.58, tall=.41, r=.021, lumps=44, forks=3, spread=.55), lambda h: cr(h, 27, clear=.18, wide=.34, mid=.60, tall=.40, r=.019, lumps=46, forks=2, spread=.45)], natural=(13, 22), opt=dict(thin=True, far=212, farbark=88)),
    'ash': dict(cards='ash', bark=('maple', None), high=20, make=[lambda h: cr(h, 9, clear=.22, wide=.29, mid=.61, tall=.39, r=.018, lumps=52, forks=3, spread=.42, fork=.28), lambda h: cr(h, 22, clear=.18, wide=.31, mid=.59, tall=.41, r=.020, lumps=54, forks=3, spread=.45, fork=.24)], natural=(15, 25), opt=dict(thin=True, far=212, farbark=88)),
    'oak': dict(cards='oak', bark=('oak', None), high=18, make=[lambda h: cr(h, 12, clear=.13, wide=.46, mid=.58, tall=.42, r=.030, lumps=68, n_att=8000, step=.0185, lump=(.06, .12), forks=4, spread=.85, crook=.2, fork=.17), lambda h: cr(h, 25, clear=.18, wide=.40, mid=.60, tall=.40, r=.026, lumps=68, n_att=8000, step=.0185, forks=3, spread=.7, crook=.2), lambda h: cr(h, 37, clear=.12, wide=.52, mid=.57, tall=.42, r=.033, lumps=68, n_att=8000, step=.0185, lump=(.06, .12), forks=4, spread=1., crook=.22, fork=.16), lambda h: cr(h, 49, clear=.24, wide=.35, mid=.63, tall=.37, r=.022, lumps=60, n_att=7400, step=.0185, forks=3, spread=.55, crook=.18, fork=.28)], natural=(13, 24), opt=dict(thin=True, leaf=17500, mid=2500, far=212, farbark=88)),
    'aspen': dict(cards='aspen', bark=('aspen', 'aspenw'), high=19, make=[lambda h: ld(h, 7, wide=.19, low=.32, r=.0095, limbs=36, tilt=(70, 50, 25), young=(.12, .24), sub=4.2), lambda h: ld(h, 18, wide=.21, low=.24, r=.0095, limbs=34, tilt=(72, 54, 28), young=(.10, .22), sub=4.0)], natural=(13, 24), opt=dict(thin=True)),
    'alder': dict(cards='alder', bark=('alder', None), high=14, make=[lambda h: ld(h, 9, wide=.21, low=.14, r=.0100, limbs=40, tilt=(80, 58, 30), sub=4.0), lambda h: ld(h, 22, wide=.24, low=.08, r=.0080, limbs=26, tilt=(66, 48, 26), stems=3, sub=3.4, lean=.09)], natural=(8, 20), opt=dict(thin=True)),
    'willow': dict(cards='willow', bark=('willow', None), high=15, make=[lambda h: cr(h, 10, clear=.10, wide=.46, mid=.56, tall=.43, r=.034, lumps=46, forks=4, spread=.75, fork=.13, crook=.16, droop=.15), lambda h: cr(h, 24, clear=.12, wide=.40, mid=.57, tall=.43, r=.030, lumps=42, forks=2, spread=.6, fork=.16, crook=.16, droop=.15, lean=.08)], natural=(9, 19), opt=dict(thin=True, far=212, farbark=88)),
    'pollard': dict(cards='willow', bark=('willow', None), high=7, make=[lambda h: S.pollard(h, 5, n=40), lambda h: S.pollard(h, 6, trunk=2.2, r=.42, n=46)], natural=(4.5, 8.5), opt=dict(leaf=12000, bark=3000, mid=1500, far=140, farbark=230), cell=(256, 256)),
    'poplar': dict(cards='poplar', bark=('aspen', None), high=22, make=[lambda h: cr(h, 13, clear=.14, wide=.27, mid=.57, tall=.43, r=.024, lumps=70, n_att=8200, step=.0175, forks=3, spread=.35, fork=.2), lambda h: ld(h, 17, wide=.11, low=.07, r=.013, limbs=84, tilt=(26, 20, 12), sub=3.6, lift=.5, peak=.45)], natural=(16, 28), opt=dict(thin=True, leaf=16500, far=212, farbark=88)),
    'fruit': dict(cards='apple', bark=('fruit', None), high=5, make=[lambda h: cr(h, 14, clear=.20, wide=.52, mid=.63, tall=.37, r=.026, lumps=26, lump=(.09, .16), forks=4, spread=.9, crook=.24, fork=.2, n_att=2600, step=.036, twig_r=.0052, size=.85, reach=.25), lambda h: prune(cr(h, 26, clear=.22, wide=.56, mid=.63, tall=.37, r=.028, lumps=24, lump=(.10, .17), forks=3, spread=1.1, crook=.26, fork=.22, n_att=2400, step=.04, twig_r=.005, size=.85, reach=.25), .30)], natural=(3.2, 6.5), opt=dict(thin=True, leaf=13000, bark=4000, mid=1500, far=140, farbark=150), cell=(256, 256)),
    'cherry': dict(cards='cherry', bark=('fruit', None), high=4.4, make=[lambda h: cr(h, 16, clear=.18, wide=.40, mid=.61, tall=.40, r=.020, lumps=24, lump=(.09, .16), forks=4, spread=.6, crook=.16, fork=.18, n_att=2400, step=.038, twig_r=.005, size=.82, reach=.25), lambda h: S.shrub(h, 28, wide=.40, stems=15, lean=(2, 33), size=.86, r=.022, bare=.10, sub=5.2, cards=3)], natural=(2.8, 6), opt=dict(thin=True, leaf=11000, bark=3200, mid=1300, far=130, farbark=120), cell=(256, 256)),
}
SM = dict(leaf=7000, bark=1500, mid=560, midbark=60, far=64)
BUSHES = {
    'bush': dict(cards='hedge', bark=('fruit', None), high=2.6, make=[lambda h: sh(h, 21, wide=.50, stems=20, lean=(3, 42), arch=.15, r=.017, sub=3.8, cards=3, bare=.06), lambda h: sh(h, 22, wide=.62, stems=20, lean=(4, 52), arch=.2, r=.016, sub=4, cards=3, bare=.06, round_=.72), lambda h: sh(h, 23, wide=.45, stems=17, lean=(3, 34), arch=.1, r=.018, sub=3.8, cards=3, bare=.08)], natural=(1.2, 3.4), opt=dict(SM, leaf=8000)),
    'lilac': dict(cards='lilac', bark=('fruit', None), high=3.2, make=[lambda h: sh(h, 1, wide=.40, stems=34, lean=(1, 34), arch=.05, r=.020, sub=3.4, cards=3, size=.9, round_=.72), lambda h: sh(h, 2, wide=.46, stems=32, lean=(1, 40), r=.019, sub=3.4, cards=3, size=.9, round_=.70)], natural=(2, 4.2), opt=dict(SM, leaf=9500, mid=640, far=72)),
    'sallow': dict(cards='sallow', bark=('willow', None), high=3.2, make=[lambda h: sh(h, 3, wide=.55, stems=26, lean=(4, 50), arch=.15, r=.022, sub=3.4, round_=.72, cards=3), lambda h: sh(h, 4, wide=.62, stems=22, lean=(5, 55), arch=.15, r=.016, sub=3.6, round_=.7, cards=3)], natural=(1.6, 5), opt=dict(SM, leaf=8500)),
    'hazel': dict(cards='hazel', bark=('fruit', None), high=3.6, make=[lambda h: sh(h, 5, wide=.42, stems=18, lean=(3, 36), arch=.25, r=.024, sub=2.5, cards=2), lambda h: sh(h, 6, wide=.5, stems=15, lean=(4, 42), arch=.25, r=.02, sub=2.7, cards=3)], natural=(2, 5), opt=dict(SM, leaf=8000)),
    'thicket': dict(cards=('birch', 'aspen'), bark=('fruit', None), high=3.2, make=[lambda h: thick(h, 5), lambda h: thick(h, 6)], natural=(1.5, 5), opt=dict(SM, leaf=8000)),
    'juniper': dict(cards='juniper', bark=('spruce', None), high=2.4, make=[lambda h: sh(h, 7, wide=.20, stems=24, lean=(0, 9), r=.018, sub=9, cards=2, bare=.02, size=.72, round_=.55, foot=.45), lambda h: sh(h, 8, wide=.36, stems=28, lean=(1, 26), r=.016, sub=9, cards=2, bare=.03, size=.70, round_=.6, foot=.35)], natural=(1, 4.5), opt=dict(SM, leaf=7000, droop=-.05)),
    'currant': dict(cards='currant', bark=('fruit', None), high=1.15, make=[lambda h: sh(h, 9, wide=.55, stems=20, lean=(4, 48), arch=.2, r=.008, sub=5, cards=2, size=.7), lambda h: sh(h, 10, wide=.65, stems=20, lean=(5, 58), arch=.4, r=.007, sub=6, cards=2, size=.62)], natural=(.8, 1.5), opt=dict(SM, leaf=5000, bark=700, mid=320, far=36), cell=(128, 128)),
    'raspberry': dict(cards='raspberry', bark=('fruit', None), high=1.5, make=[lambda h: sh(h, 11, wide=.62, stems=20, lean=(1, 16), arch=.5, r=.006, sub=4.5, cards=2, size=.72, foot=.9), lambda h: sh(h, 12, wide=.75, stems=22, lean=(1, 18), arch=.6, r=.006, sub=5, cards=2, size=.7, foot=.95)], natural=(1.1, 1.9), opt=dict(SM, leaf=5000, bark=700, mid=320, far=36), cell=(128, 128)),
}


def thick(h, seed):
    """A handful of young birches and aspens come up together."""
    s = S.shrub(h, seed, wide=.8, stems=13, lean=(1, 14), r=.017, sub=5.0, cards=3, bare=.06, foot=.8, arch=.05, size=.8, round_=.75); return s


def main():
    cards, out, parts = sys.argv[1:4]; os.makedirs(parts, exist_ok=True); os.makedirs(out, exist_ok=True)
    for kind in sys.argv[4:]:
        o = {**TREES, **BUSHES}[kind]; ck = o['cards'] if isinstance(o['cards'], str) else o['cards'][0]; C = Cards(cards, ck); bk = []
        for x in (o['bark'][0], o['bark'][1] or o['bark'][0]):
            c = np.asarray(Image.open(f'{out}/bark_{x}_c.png').convert('RGB').resize((512, 512), Image.LANCZOS)); n = np.asarray(Image.open(f'{out}/bark_{x}_n.png').convert('RGB').resize((512, 512), Image.LANCZOS)); bk.append(Pic(np.dstack([c, np.full(c.shape[:2], 255, np.uint8)]), n, True, 1.))
        arrays, infos, far = {}, [], []; w, h = o.get('cell', (256, 512) if kind in TREES else (256, 256)); V = len(o['make'])
        for v, f in enumerate(o['make']):
            t0 = time.time(); p = f(o['high']); L, pics, info = build(p, C, bk, {**o.get('opt', {}), **({'leaf': o['leaf']} if 'leaf' in o else {})}); tr = p.br[0]; info['stem'] = float(np.interp(1.3, tr['p'][:, 1], tr['r'])) if kind in TREES else .03; info['h'] = p.h; far.append(impostor(L[0], pics, info, (w, h)))
            for l in range(3):
                for part, leafy in (('leaf', True), ('bark', False)):
                    m = mesh(L[l], leafy)
                    for a, x in m.items(): arrays[f'{kind}_{v}_{part}_{l}/{a}'] = x
            print(f"{kind}_{v} h {p.h} r {info['stem']:.2f} twigs {len(p.tw)} near {info['near']} mid {info['mid']} far {info['far']} wide {info['half_width']:.1f} hides {info['hides_per_m']:.2f} through {info['through']:.2f} {time.time() - t0:.0f} s", flush=True); infos.append(info)
        # the far pictures, a row a tree
        col = np.concatenate([np.dstack([f[0], f[1]]) for f in far]); nrm = np.concatenate([np.dstack([f[2], f[3]]) for f in far]); im = lambda x: Image.fromarray((x.clip(0, 1) * 255 + .5).astype(np.uint8)); im(col).save(f'{out}/{kind}_card_c.png'); im(nrm).save(f'{out}/{kind}_card_n.png')
        for v, f in enumerate(far):
            for a, x in quad(f[4], f[5], (V - v - 1) / V, (V - v) / V).items(): arrays[f'{kind}_{v}_card_3/{a}'] = x
        np.savez(f'{parts}/{kind}.npz', **arrays); json.dump(dict(kind=kind, cards=ck, bark=o['bark'], natural=o['natural'], high=o['high'], twig=o.get('opt', {}).get('twig', (.55, .5, .48)), cls='tree' if kind in TREES else 'bush', plants=infos), open(f'{parts}/{kind}.json', 'w'), indent=1, default=float)


if __name__ == '__main__': main()
