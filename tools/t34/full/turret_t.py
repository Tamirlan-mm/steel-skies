"""quick build test: prints time and check"""
from lib import *;import mats34,time,traceback
reset();M=mats34.make();t=time.time()
import spec as S,turret;G=turret.build(M);print('build %.1f s'%(time.time()-t));check(G)
import numpy as np
if '-b' in sys.argv:
    for g,L in G.items():
        for o in L:
            v=np.array([tuple(q.co) for q in o.data.vertices]);m=(-v[:,1]>S.TURRET_F+.98)&(v[:,2]<1.74)
            if m.any(): print(g,o.name,m.sum(),v[m].min(0).round(3),v[m].max(0).round(3))
