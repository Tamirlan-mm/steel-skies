"""venv/bin/python full/pack2.py <in prefix> <outdir> [colour px] [normal px] [orm px]   -> <set>.json (geometry, base64 of gzip) + <set>_c/_n/_o.webp
Geometry bytes: per group, vertices sorted by first use. Position u16x3 in the group's box, normal i16x2 (octahedral), uv u16x2: each component as deltas, low bytes then high bytes; index as (highest so far - index)."""
import sys,json,gzip,base64,os,numpy as np
from PIL import Image;Image.MAX_IMAGE_PIXELS=None
src,dst=sys.argv[1:3];px=[int(v) for v in sys.argv[3:]]+[4096]*3;J=json.load(open(src+'.json'));Z=np.load(src+'.npz');n=J['set'];MID='_mid' if os.path.basename(os.path.dirname(os.path.abspath(src)))=='mid' else '';os.makedirs(dst,exist_ok=True);blob=bytearray();meta=[]
def planes(a):   # u16 columns -> delta -> split bytes
    o=b''
    for c in a.T: d=np.diff(c.astype('i4'),prepend=0).astype('i4')&0xffff;d=((d<<1)^(-(d>>15)))&0xffff;o+=(d&255).astype('u1').tobytes()+(d>>8).astype('u1').tobytes()
    return o
for g in J['groups']:
    p,no,u,i=(Z[f'{g}|{k}'] for k in 'pnui');lo=p.min(0);sz=np.maximum(p.max(0)-lo,1e-6);q=np.round((p-lo)/sz*65535).astype('u4')
    a=no/np.abs(no).sum(1,keepdims=True).clip(1e-9);e=a[:,:2].copy();m=a[:,2]<0;sg=np.where(a[:,:2]>=0,1,-1);e[m]=((1-np.abs(a[:,1::-1]))*sg)[m];oc=np.round((e*.5+.5)*65535).astype('u4');uv=np.round(np.clip(u,0,1)*65535).astype('u4')
    hi=np.maximum.accumulate(np.concatenate([[0],i[:-1].astype('i8')+1]));hi=np.maximum(hi,0);d=(hi-i.astype('i8'));assert d.min()>=0
    k=len(blob);blob+=planes(q)+planes(oc)+planes(uv);d=d.astype('u4')
    for s in(0,8,16): blob+=((d>>s)&255).astype('u1').tobytes()
    meta.append(dict(name=g,v=len(p),t=len(i)//3,at=k,lo=[round(float(x),6) for x in lo],size=[round(float(x),6) for x in sz],frame=J['frame'][g],**({'see':J['see'][g]} if J.get('see',{}).get(g) else {}),**({'layout':J['layout'][g]} if g in J['layout'] else {}),**({'pivot':J['pivots'][g]} if g in J['pivots'] else {})))
z=gzip.compress(bytes(blob),9);json.dump(dict(set=n,inside=J['inside'],groups=meta,extra={k:v for k,v in J['pivots'].items() if k[0]=='_'},b64=base64.b64encode(z).decode()),open(f'{dst}/{n}{MID}.json','w'))
if MID: print(n,'mid',os.path.getsize(f'{dst}/{n}{MID}.json'),'tris',sum(m['t'] for m in meta));sys.exit()
for key,s,w,ql in(('color','c',px[0],84),('normal','n',px[1],88),('orm','o',px[2],82)):
    im=Image.open(f'{src}_{key}.png').convert('RGB');im=im.resize((min(w,im.width),)*2,Image.LANCZOS) if im.width>w else im;im.save(f'{dst}/{n}_{s}.webp',quality=ql,method=5)
L=src+'_light.png'
if J['inside'] and os.path.exists(L) and os.path.getmtime(L)<os.path.getmtime(src+'.npz'): print('!!! baked light of',n,'is older than its geometry: bake it again');os.path.exists(f'{dst}/{n}_l.webp') and os.remove(f'{dst}/{n}_l.webp')
elif J['inside'] and os.path.exists(L): Image.open(src+'_light.png').convert('RGB').save(f'{dst}/{n}_l.webp',quality=90,method=5)
print(n,'geometry raw',len(blob),'->',os.path.getsize(f'{dst}/{n}.json'),{s:os.path.getsize(f'{dst}/{n}_{s}.webp') for s in 'cno'},'tris',sum(m['t'] for m in meta))
