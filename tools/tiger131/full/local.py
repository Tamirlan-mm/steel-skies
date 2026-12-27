"""python full/local.py <work folder>     everything after full/all.py in one go, side by side on the processor: probes (graphics card), shade tables, reduced meshes, web pack in <work>/pub4k and pub2k, tank.json, page
STEPS=probe,shade,lod,pack,page (default all). Bakes are read from <work>/d4"""
import sys,os,subprocess,time,json,base64,shutil,urllib.request
W=sys.argv[1].replace('\\','/').rstrip('/');D=W+'/d4';t0=time.time();S=os.environ.get('STEPS','probe,shade,lod,pack,page').split(',');OUTS=['hull','fit','rear','run','turret'];INS=['liner','turin','front','bay','engine'];py=sys.executable;e=dict(os.environ,PYTHONUTF8='1');os.makedirs(W+'/log',exist_ok=True)
have=[s for s in OUTS+INS if os.path.exists(f'{D}/{s}.npz')];pre=','.join(f'{D}/{s}' for s in have);j=lambda L:','.join(f'{D}/{s}' for s in L if s in have)
def go(name,*c,env=e): return name,subprocess.Popen([py,*c],stdout=open(f'{W}/log/{name}.log','w'),stderr=subprocess.STDOUT,env=env)
def wait(L):
    for n,p in L:
        c=p.wait();print(n,'ok' if not c else f'FAILED {c}: '+open(f'{W}/log/{n}.log',encoding='utf8',errors='replace').read()[-400:],round(time.time()-t0),flush=True)
P4,P2=W+'/pub4k',W+'/pub2k'
for p in(P4,P2): os.makedirs(p,exist_ok=True)
L=[]
if 'shade' in S: L.append(go('shade','full/aovol.py',W+'/shade.json',j(OUTS[:4]),j(OUTS[4:])))
if 'lod' in S: L.append(go('lod','full/lod2.py',D,W+'/lod','8'))
if 'pack' in S:
    for s in have: L+=[go('p4_'+s,'full/pack2.py',f'{D}/{s}',P4),go('p2_'+s,'full/pack2.py',f'{D}/{s}',P2,'2048','2048','2048')]
if 'probe' in S:
    AT=json.loads(subprocess.run([py,'full/openair.py',pre],capture_output=True,text=True,env=e,check=True).stdout.splitlines()[-1]);print('reflections taken at',AT,flush=True)
    for n,at in AT.items(): wait([go('probe_'+n,'full/light.py','probe','probe_'+n,','.join(map(str,at)),'128','512',W,pre,env=dict(e,DEV='GPU'))])
wait(L)
if 'lod' in S: wait([go('mid_'+s,'full/pack2.py',f'{W}/lod/mid/{s}',P4) for s in OUTS if os.path.exists(f'{W}/lod/mid/{s}.npz')])
if 'page' in S:
    for k in('c','diff'),('n','nor_gl'),('arm','arm'):
        f=f'{W}/concrete_floor_damaged_01_{k[0]}.webp'
        if not os.path.exists(f):
            from PIL import Image;import io
            q=urllib.request.Request(f'https://dl.polyhaven.org/file/ph-assets/Textures/jpg/2k/concrete_floor_damaged_01/concrete_floor_damaged_01_{k[1]}_2k.jpg',headers={'User-Agent':'Mozilla/5.0'});Image.open(io.BytesIO(urllib.request.urlopen(q).read())).convert('RGB').save(f,quality=88)
    b=open('hdr/hangar.hdr','rb').read()
    for p in(P4,P2):
        json.dump(dict(bytes=len(b),b64=base64.b64encode(b).decode()),open(p+'/hangar.json','w'))
        for f in('shade.json','probe_turret.json','probe_front.json','probe_engine.json','concrete_floor_damaged_01_c.webp','concrete_floor_damaged_01_n.webp','concrete_floor_damaged_01_arm.webp'): os.path.exists(W+'/'+f) and shutil.copy(W+'/'+f,p)
        shutil.copy('tank/index.html',p);shutil.copy('tank/grain.webp',p);wait([go('manifest_'+p[-2:],'full/manifest.py',p,D)])
for p in(P4,P2): print(p,round(sum(os.path.getsize(p+'/'+f) for f in os.listdir(p))/1e6,1),'MB',len(os.listdir(p)),'files')
print('READY',round(time.time()-t0))
