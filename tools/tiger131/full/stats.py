"""rq.sh venv/bin/python full/stats.py <module> [...]   size of every object of a module -> dry/st_<module>.json (for tuning the triangle budget)"""
from lib import *;import mats2,importlib,json,time
for name in sys.argv[1:]:
    t=time.time();reset();M=mats2.make();m=importlib.import_module(name);R=[]
    for g,L in m.build(M).items():
        for o in L:
            me=o.data;a=np.empty(len(me.polygons),'f4');me.polygons.foreach_get('area',a);R.append([g,o.name,ntris([o]),round(o.dimensions.length,4),round(float(a.sum()),6),me.materials[0].name if me.materials else '',o.get('lo'),1 if o.get('front') is not None else 0,o.get('w')])
    json.dump(R,open(f'dry/st_{name}.json','w'));print('ST',name,len(R),'objects',sum(r[2] for r in R),'tris',round(time.time()-t,1),flush=True)
