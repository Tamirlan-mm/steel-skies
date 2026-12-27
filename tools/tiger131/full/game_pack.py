"""python full/game_pack.py <work folder> <game pack folder>     lays the files of <work>/pub2k and pub4k out the way src/vehicles/tiger131/pack.js asks for them:
tank.json, geometry, reduced meshes, shade, proxy and probes at the top, the pictures in 2k/ and 4k/"""
import sys,os,json,shutil
W,T=sys.argv[1].replace('\\','/').rstrip('/'),sys.argv[2].replace('\\','/').rstrip('/');A,B=W+'/pub4k',W+'/pub2k';man=json.load(open(A+'/tank.json',encoding='utf8'));sets=man['sets'];n=[0,0]
def put(a,b):
    os.makedirs(os.path.dirname(b),exist_ok=True);shutil.copyfile(a,b);n[0]+=1;n[1]+=os.path.getsize(b)
for s,info in sets.items():
    put(f'{A}/{s}.json',f'{T}/{s}.json')
    if not info.get('light'): put(f'{A}/{s}_mid.json',f'{T}/{s}_mid.json')
    for src,d in((B,'2k'),(A,'4k')):
        for k in 'cno'+('l' if info.get('light') else ''): put(f'{src}/{s}_{k}.webp',f'{T}/{d}/{s}_{k}.webp')
        g=f'{W}/layers/{s}_g.webp'      # lamps, day and open hatches apart: light.py layers
        if info.get('light') and os.path.exists(g): put(g,f'{T}/{d}/{s}_g.webp')
def layers(s):      # scale of each of the three layers in <set>_g.webp (light.py layers)
    f=f'{W}/d4/{s}_layers.json';return dict(layers=[round(v,5) for v in json.load(open(f))['scale']]) if os.path.exists(f) and os.path.exists(f'{W}/layers/{s}_g.webp') else {}
probes=man.get('probes') or {}
for f in probes.values(): put(f'{A}/{f}',f'{T}/{f}')
for f in('shade.json','grain.webp'): put(f'{A}/{f}',f'{T}/{f}')
put(f'{W}/lod/proxy.json',f'{T}/proxy.json')
json.dump(dict(sets={s:{**{k:v for k,v in i.items() if k in('light','probe')},**(layers(s) if i.get('light') else {})} for s,i in sets.items()},probes=probes,ground=man['ground'],lamps=man.get('lamps',[]),lids=man.get('lids',{}),files=sorted(os.path.relpath(os.path.join(d,f),T).replace(os.sep,'/') for d,_,F in os.walk(T) for f in F if f!='tank.json')),open(T+'/tank.json','w'));print('GAME PACK',T,n[0],'files',round(n[1]/1e6,1),'MB')
