"""Fast preview: same options as pv.py, several pictures in one run separated by //
  ./full/rq.sh venv/bin/python full/look.py <module[,module]> <out.jpg> --photo .. --side [options] // <module> <out2.jpg> --cam ...
A module is built only when its own file (or lib, spec, mats2, its npz files) changed since the last build by anybody; every group is then one joined mesh, so ten
modules load in seconds instead of minutes.  Use it instead of pv.py.  The words 'problems:' come from check() of the last build."""
import sys,os,re,json,types,importlib,traceback,hashlib,glob,fcntl,io,contextlib,time
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));sys.path[:0]=[R+'/full',R+'/spec'];os.chdir(R)
import bpy,numpy as np
from mathutils import Matrix
real=importlib.import_module;D=R+'/full/.built/';os.makedirs(D,exist_ok=True)
MOD=('hull_shell','hull_fit','rear','running','turret','gun_in','turret_in','front_in','bay_in','engine')
def src(n):
    for d in('full/','spec/',''):
        if os.path.exists(d+n+'.py'): return d+n+'.py'
def deps(n,seen):
    f=src(n)
    if not f or n in seen: return
    seen[n]=open(f,'rb').read()
    for l in re.findall(r'^\s*(?:import|from)\s+([\w, ]+)',seen[n].decode(),re.M):
        for w in re.findall(r'\w+',l.split(' import ')[0].replace(' as ',' ')): deps(w,seen)
def key(n):
    s={};deps(n,s);h=hashlib.sha1(b'2')
    for k in sorted(s): h.update(s[k])
    for f in sorted(glob.glob(f'full/{n}_npz/*.npz')+(glob.glob('full/cache_mgdome.npz') if n=='hull_fit' else [])): h.update(f'{f}{os.stat(f).st_size}{int(os.stat(f).st_mtime)}'.encode())
    return h.hexdigest()[:12]
def store(n,k):
    import lib,mats2
    t=time.time();lib.reset();M=mats2.make();base={m.name for m in bpy.data.materials};r=real(n);G=r.build(M);b=io.StringIO()
    with contextlib.redirect_stdout(b): CHECK(G)
    groups=[]
    for g,L in G.items():
        L=[o for o in L if o and o.type=='MESH']
        if not L: continue
        bpy.context.view_layer.update()
        for o in L:
            if o.data.users>1: o.data=o.data.copy()
        if len(L)>1:
            with bpy.context.temp_override(active_object=L[0],object=L[0],selected_objects=L,selected_editable_objects=L): bpy.ops.object.join()
        L[0].name=g;L[0].data.name=g;groups.append((g,L[0]))
    for m in bpy.data.materials: m['src']=m.name if m.name in base else ''
    J=dict(groups=[g for g,_ in groups],names=[o.name for _,o in groups],check=b.getvalue(),layout={g:[[list(q) for q in x] for x in L] for g,L in (r.layout() if hasattr(r,'layout') else {}).items()},pivots={a:[list(v[0]),list(v[1])] for a,v in getattr(r,'PIVOTS',{}).items()})
    tmp=f'{D}{n}.{os.getpid()}.blend';bpy.data.libraries.write(tmp,{o for _,o in groups},fake_user=False);json.dump(J,open(tmp+'.json','w'))
    for f in glob.glob(f'{D}{n}@*'): os.remove(f)
    os.replace(tmp,f'{D}{n}@{k}.blend');os.replace(tmp+'.json',f'{D}{n}@{k}.json');print('BUILT',n,'in %.0f s'%(time.time()-t),flush=True)
def ensure(n):
    with open(D+n+'.lock','w') as f:
        fcntl.flock(f,fcntl.LOCK_EX);k=key(n)
        if not os.path.exists(f'{D}{n}@{k}.json'): store(n,k)
    return k
def load(n):
    k=ensure_[n];J=json.load(open(f'{D}{n}@{k}.json'));m=types.ModuleType(n)
    def build(M):
        old=set(bpy.data.materials)
        with bpy.data.libraries.load(f'{D}{n}@{k}.blend',link=False) as (s,t): t.objects=list(J['names'])
        for o in t.objects: bpy.context.scene.collection.objects.link(o)
        for q in [q for q in bpy.data.materials if q not in old]:
            b=bpy.data.materials.get(q.get('src') or '')
            if b and b in old: q.user_remap(b);bpy.data.materials.remove(q)
        return {g:[o] for g,o in zip(J['groups'],t.objects)}
    m.build=build;m.text=J['check']
    if J['layout']: m.layout=lambda:{g:[Matrix(x) for x in L] for g,L in J['layout'].items()}
    m.PIVOTS={a:(tuple(v[0]),tuple(v[1])) for a,v in J['pivots'].items()};return m
if __name__=='__main__':
    sets=[[]]
    for x in sys.argv[1:]:
        if x=='//': sets.append([])
        else: sets[-1].append(x)
    sets=[s for s in sets if s];import lib;CHECK=lib.check;ensure_={}
    for s in sets:
        L=s[0].split(',')
        for i,x in enumerate(s):
            if x=='--with': L+=s[i+1].split(',')
            elif x.startswith('--with='): L+=x[7:].split(',')
        for n in L:
            if n in MOD and n not in ensure_:
                ensure_[n]=ensure(n);j=json.load(open(f'{D}{n}@{ensure_[n]}.json'));print(n,j['check'].strip()[-1500:],flush=True)
    importlib.import_module=lambda n,*a: load(n) if n in ensure_ else real(n,*a)
    lib.check=lambda G:[];code=compile(open('full/pv.py').read(),'full/pv.py','exec')
    for s in sets:
        sys.argv=['pv.py']+s
        try: exec(code,{'__name__':'__main__'})
        except BaseException: traceback.print_exc()
