"""hull agent's quick look at one module without rendering: bounding boxes, triangles, time.  hull_dbg.py <module> [name part]"""
import sys;sys.path.insert(0,'full')
from lib import *;import mats34,importlib,time
reset();M=mats34.make();t=time.time();m=importlib.import_module(sys.argv[1]);G=m.build(M);print('build %.1f'%(time.time()-t));check(G)
import collections
for g,L in G.items():
    D=collections.defaultdict(list)
    for o in L: D[o.name.split('.')[0]].append(o)
    for n,Q in sorted(D.items(),key=lambda k:-sum(ntris([o]) for o in k[1])):
        if len(sys.argv)>2 and sys.argv[2] not in n: continue
        c=np.array([list(v.co) for o in Q for v in o.data.vertices]);print(f'{g:11s}{n:20s} n{len(Q):3d} tris{ntris(Q):7d}  x {c[:,0].min():.3f} {c[:,0].max():.3f}  F {-c[:,1].max():.3f} {-c[:,1].min():.3f}  z {c[:,2].min():.3f} {c[:,2].max():.3f}')
