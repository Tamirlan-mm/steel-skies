"""venv/bin/python full/manifest.py <pubdir> [folder of the bakes]   writes tank.json (which sets exist, photo cameras in viewer terms) and the comparison photos with their lens distortion taken out"""
import sys,json,os,numpy as np
from PIL import Image
pub=sys.argv[1];D=sys.argv[2] if len(sys.argv)>2 else 'd2';C=json.load(open('spec/cameras.json'));ORDER=['hull','fit','rear','run','turret','liner','turin','front','bay','engine','demo','old'];PROBE=dict(turin='turret',liner='turret',front='front',bay='turret',engine='engine',demo='turret')
sets={}
for n in ORDER:
    if os.path.exists(f'{pub}/{n}.json') and os.path.exists(f'{pub}/{n}_c.webp'):
        L=next((q for q in(f'{D}/{n}_light.json',f'glb/{n}_light.json') if os.path.exists(q)),'');sets[n]=dict(light=round(json.load(open(L))['scale'],4),probe=PROBE.get(n)) if os.path.exists(f'{pub}/{n}_l.webp') else {}
W='https://commons.wikimedia.org/wiki/File:'
PH=[('ref/big1920.jpg','На ходу, справа спереди',1,[60,120,1720,1100],{},f'Фото: Simon Q, <a href="https://www.flickr.com/photos/simononly/7527948486/">Flickr</a>, CC BY-NC 2.0, кадр обрезан.'),
 ('01_exterior_museums/04_bovington_tiger131_hall_01.jpg','Зал, слева спереди',0,None,{},f'Фото: <a href="{W}Panzerkampfwagen_VI_in_the_Bovington_Tank_Museum_01.jpg">Wikimedia Commons</a>, CC BY-SA 3.0, искажения объектива убраны.'),
 ('01_exterior_museums/10_bovington_tiger131_detail_04.jpg','Зал, левый борт',0,None,{},f'Фото: <a href="{W}The_Tank_Museum_(2318).jpg">Wikimedia Commons</a>, CC BY-SA 4.0, искажения объектива убраны.'),
 ('01_exterior_museums/09_bovington_tiger131_detail_03.jpg','Зал, левый борт сзади',0,None,{},f'Фото: <a href="{W}The_Tank_Museum_(2306).jpg">Wikimedia Commons</a>, CC BY-SA 4.0, искажения объектива убраны.')]
out=[]
for i,(k,name,sun,crop,lids,cr) in enumerate(PH):
    q=C[k];p='../pack/tiger1_photo_pack/'+k;p=p if os.path.exists(p) else '../'+k
    if not os.path.exists(p): print('no photo',k);continue
    im=np.asarray(Image.open(p).convert('RGB'));H,Wd=im.shape[:2];X,Y=np.meshgrid(np.arange(Wd)+.5,np.arange(H)+.5);u,v=(X-Wd/2)/q['f'],(Y-H/2)/q['f'];s=1+q['k1']*(u*u+v*v)
    x=np.clip(q['cx']+q['f']*u*s,0,Wd-1).astype(int);y=np.clip(q['cy']+q['f']*v*s,0,H-1).astype(int);f=f'photo{i}.jpg';Image.fromarray(im[y,x]).save(f'{pub}/{f}',quality=88)
    out.append(dict(name=name,file=f,size=[Wd,H],crop=crop or [0,0,Wd,H],f=q['f'],pos=q['pos'],r=q['r'],u=q['u'],b=q['b'],yaw=q['turretYawDeg'] or 0,elev=q['gunElevDeg'] or 0,sun=sun,lids=1 if sun else 0,credit=cr))
probes={k:f'probe_{k}.json' for k in('turret','front','engine') if os.path.exists(f'{pub}/probe_{k}.json')}
cfg=json.load(open('full/view_cfg.json')) if os.path.exists('full/view_cfg.json') else {}
lids=dict(lid_driver=[0,100],lid_radio=[0,100],deck_hatch=[0,-72])       # [angle shut, angle open]; the two turret lids are modelled open
f=[p for p in(f'{pub}/turret.json',) if os.path.exists(p)]
if f:
    g={x['name']:x for x in json.load(open(f[0]))['groups']};V=lambda q:np.array([q[0],-q[1],q[2]],float);ph,t=map(V,g['cupola_lid']['pivot']);n=ph-V((.545,.282-.422,ph[2]));sg=np.sign(np.cross(t,-n)[2]);lids.update(cupola_lid=[-106.*sg,0],loader_lid=[-90.,0])
cfg.setdefault('lids',lids)
lamps=[dict(p=[d['at'][0],d['at'][2],d['at'][1]],I=[round(d['W']/12.566*c*(.5 if 'fill' in d['name'] else 1),4) for c in d['rgb']],r=d['r']) for d in json.load(open('full/lamps.json'))['lamps'] if 'to' not in d]      # the bulbs inside: the page adds their shine
json.dump(dict(sets=sets,lamps=lamps,photos=out,probes=probes,ground=.010,**cfg),open(f'{pub}/tank.json','w'),ensure_ascii=False);print(list(sets),list(probes),{f:round(os.path.getsize(f'{pub}/{f}')/1e6,2) for f in sorted(os.listdir(pub))},'TOTAL MB',round(sum(os.path.getsize(f'{pub}/{f}') for f in os.listdir(pub))/1e6,1))
