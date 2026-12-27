"""python full/all.py <out folder> [px] [set,set,...]     bakes the sets side by side (JOBS at a time, default 4), then the light of the inside sets. Logs in <out>/log. DEV=GPU THREADS=6
LAYERS=<folder>: only the three light layers the game mixes (lamps, day, open hatches) for the inside sets -> <folder>/<set>_g.webp"""
import sys,os,subprocess,time
out=sys.argv[1];px=sys.argv[2] if len(sys.argv)>2 else '4096';OUTS=['hull','fit','rear','run','turret'];INS=['liner','turin','front','bay','engine'];want=sys.argv[3].split(',') if len(sys.argv)>3 else OUTS+INS;J=int(os.environ.get('JOBS','4'));os.makedirs(out+'/log',exist_ok=True);t0=time.time()
def run(jobs,n):
    live={};bad=[]
    while jobs or live:
        while jobs and len(live)<n: k,c=jobs.pop(0);live[k]=(subprocess.Popen([sys.executable]+c,stdout=open(f'{out}/log/{k}.log','w'),stderr=subprocess.STDOUT),time.time())
        for k,(p,t) in list(live.items()):
            if p.poll() is not None: del live[k];print(k,'ok' if p.returncode==0 else f'FAILED {p.returncode}',round(time.time()-t),'s, total',round(time.time()-t0),flush=True);bad+=[k]*(p.returncode!=0)
        time.sleep(1)
    return bad
GL=os.environ.get('LAYERS');
if not os.environ.get('LIGHT') and not GL: run([(s,['full/bake2.py',s,px,f'{out}/{s}']) for s in want],J)
have=[s for s in OUTS+INS if os.path.exists(f'{out}/{s}.npz')];
if any(s in INS for s in want):      # the small pictures the light bake reads, made once before several processes ask for them
    from PIL import Image as I;I.MAX_IMAGE_PIXELS=None
    for s in have:
        for k in('color','orm'):
            f=f'{out}/{s}_{k}_s512.png'
            if not os.path.exists(f) or os.path.getmtime(f)<os.path.getmtime(f'{out}/{s}_{k}.png'): I.open(f'{out}/{s}_{k}.png').convert('RGB').resize((512,512),I.LANCZOS).save(f)
pre=','.join(f'{out}/{s}' for s in have)
if GL:
    os.makedirs(GL,exist_ok=True);S=[s for s in want if s in INS and s in have];E=lambda l:{**os.environ,'LAYER':l};LJ=int(os.environ.get('LJOBS','2'));J3=[(s,l) for s in S for l in('lamps','day','hatch')];live=[];bad=0
    while J3 or live:
        while J3 and len(live)<LJ:
            s,l=J3.pop(0);live.append((s,l,subprocess.Popen([sys.executable,'full/light.py','bake',s,os.environ.get('LPX','2048'),os.environ.get('SPP','192'),f'{out}/{s}',pre],stdout=open(f'{out}/log/{s}_{l}.log','w'),stderr=subprocess.STDOUT,env=E(l))))
        for q in live[:]:
            if q[2].poll() is not None: live.remove(q);bad+=q[2].returncode!=0;print(q[0],q[1],'ok' if not q[2].returncode else 'FAILED',round(time.time()-t0),flush=True)
        time.sleep(.5)
    for s in S: subprocess.run([sys.executable,'full/light.py','layers',f'{out}/{s}',f'{GL}/{s}_g.webp'],check=not bad)
    print('READY',round(time.time()-t0));sys.exit(bad)
run([(s+'_light',['full/light.py','bake',s,os.environ.get('LPX','2048'),os.environ.get('SPP','256'),f'{out}/{s}',pre]) for s in want if s in INS and s in have],int(os.environ.get('LJOBS','2')));print('READY',round(time.time()-t0),flush=True)
