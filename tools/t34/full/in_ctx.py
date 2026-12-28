"""preview helper of the `inside` agent: finished groups of slow modules out of a cache (out/inside/ctx_<module>.pkl), read through pv.py as module in_ctx. CTX=hull_shell:hull_inner+lid_driver,turret:turret_inner"""
from lib import *
import pickle,importlib
def build(M):
    G={}
    for it in os.environ.get('CTX','').split(','):
        mod,gr=it.split(':');f=f'out/inside/ctx_{mod}.pkl';C=pickle.load(open(f,'rb')) if os.path.exists(f) else {}
        need=[g for g in gr.split('+') if g not in C]
        if need:
            R=importlib.import_module(mod).build(M)
            for g,L in R.items():
                C[g]=[]
                for o in L:
                    me=o.data;v=np.empty(len(me.vertices)*3,'f');me.vertices.foreach_get('co',v);C[g].append((o.name,v.reshape(-1,3),[tuple(p.vertices) for p in me.polygons],me.materials[0].name if me.materials and me.materials[0] else 'steelin'))
                    bpy.data.objects.remove(o,do_unlink=True)
            pickle.dump(C,open(f,'wb'))
        for g in gr.split('+'):
            G[g]=[]
            for n,v,f_,m in C[g]:
                me=bpy.data.meshes.new(n);me.from_pydata(v.tolist(),[],f_);o=bpy.data.objects.new(n,me);link(o,M.get(m) or M['steelin']);sm(o,35);G[g].append(o)
    return G
