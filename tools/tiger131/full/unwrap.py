"""venv/bin/python full/unwrap.py <view> <photo,photo,...> <hull prefixes,...> [turret prefix]   photos seen straight on: the paint of a side, laid flat.
view: L R (side), N (nose), T (top), B (back).  Every texel is a real surface point of the model, looked up in each photo where it is visible -> paint/<view>_<photo>.png, 2 cm per pixel -> 1 cm"""
import sys;sys.path.insert(0,'spec');from asm import *;import proj;from PIL import Image;from mathutils.bvhtree import BVHTree
view,photos,hp=sys.argv[1],sys.argv[2].split(','),sys.argv[3].split(',');tp=sys.argv[4] if len(sys.argv)>4 else None
proj.CAM.update({k:v for k,v in json.load(open('spec/cam_in.json')).items() if k not in proj.CAM});S_=.01
v,t=soup(hp,skip=('hull_inner',));nh=len(t)
if tp: a,b=soup([tp],skip=('turret_inner',));t=np.concatenate([t,b+len(v)]);v=np.concatenate([v,a])
B=BVHTree.FromPolygons(v.tolist(),t.tolist());BH=BVHTree.FromPolygons(v.tolist(),t[:nh].tolist())
F0,F1,Z0,Z1,X0,X1=-3.3,3.6,.4,2.95,-1.9,1.9
if view in 'LR': s=1 if view=='L' else -1;U=np.arange(F0,F1,S_)[::-s];W=np.arange(Z0,Z1,S_)[::-1];O=lambda u,w:(Vector((s*4,-u,w)),Vector((-s,0,0)))     # as seen from that side
elif view in 'NB': s=1 if view=='N' else -1;U=np.arange(X0,X1,S_)[::s];W=np.arange(Z0,Z1,S_)[::-1];O=lambda u,w:(Vector((u,-s*8,w)),Vector((0,s,0)))
else: U=np.arange(X0,X1,S_)[::-1];W=np.arange(F0,F1,S_)[::-1];O=lambda u,w:(Vector((u,-w,5)),Vector((0,0,-1)))
P=np.full((len(W),len(U),3),np.nan);N=np.zeros_like(P);T=np.zeros(P.shape[:2],bool)
for i,w in enumerate(W):
    for j,u in enumerate(U):
        o,d=O(u,w);p,n,k,_=B.ray_cast(o,d)
        if p: P[i,j]=(p.x,-p.y,p.z);N[i,j]=(n.x,-n.y,n.z);T[i,j]=k>=nh
print('surface',np.isfinite(P[...,0]).mean().round(2),flush=True)
for ph in photos:
    k=[q for q in proj.CAM if ph in q][0];c=proj.CAM[k];f=[p for p in('../pack/tiger1_photo_pack/'+k,'../'+k,k.replace('t131/','')) if os.path.exists(p)][0];im=np.asarray(Image.open(f).convert('RGB')).astype('f4');sc=im.shape[1]/c['W'];yaw=abs(c.get('turretYawDeg') or 0)
    ok=np.isfinite(P[...,0])&(~T if yaw>5 else True);px=np.full(P.shape[:2]+(2,),np.nan);px[ok]=proj.project(k,P[ok]);C_=np.array(c['pos']);D=C_-P;L=np.linalg.norm(D,axis=-1);cs=np.abs((D*N).sum(-1))/L
    H,Wd=im.shape[:2];ok&=(px[...,0]>2)&(px[...,0]<c['W']-2)&(px[...,1]>2)&(px[...,1]<H/sc-2)&(cs>.12);tree=BH if yaw>5 else B;cv=V(*C_);out=np.zeros(P.shape[:2]+(4,),'u1')
    for i,j in zip(*np.nonzero(ok)):
        p=V(*P[i,j]);d=cv-p;l=d.length;d/=l
        if tree.ray_cast(p+d*.03,d,l-.05)[0]: continue
        out[i,j,:3]=im[int(px[i,j,1]*sc),int(px[i,j,0]*sc)];out[i,j,3]=255
    n='paint/%s_%s.png'%(view,ph.replace('/','').replace('ref','').replace('.jpg',''));Image.fromarray(out).save(n);print(n,round((out[...,3]>0).mean(),2),flush=True)
