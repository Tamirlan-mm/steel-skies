"""venv/bin/python full/aovol.py <out.json> <prefix,...>     sky visibility round the tank as a small 3D table (first-order: mean + direction), for soft shade under fenders, between wheels, under the hull.
Rays that reach the ground outside the tank's own footprint count as lit."""
import sys;from asm import *;from mathutils.bvhtree import BVHTree;import time,base64,gzip
out,pre=sys.argv[1],sys.argv[2].split(',');t0=time.time();v,t=soup(pre,skip=('hull_inner','turret_inner'));B=BVHTree.FromPolygons(v.tolist(),t.tolist());print('tris',len(t),round(time.time()-t0,1),flush=True)
lo=np.array([-2.05,-3.75,-.02]);hi=np.array([2.05,3.05,3.05]);n=(72,118,60);nr=80;i=np.arange(nr)+.5;ph=np.arccos(1-2*i/nr);th=np.pi*(1+5**.5)*i;D=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1);DV=[Vector(d) for d in D];R=np.zeros(n+(4,));bad=np.zeros(n,bool);cast=B.ray_cast
half=lambda y:1.95
for a in range(n[0]):
    x=lo[0]+(hi[0]-lo[0])*(a+.5)/n[0]
    for b in range(n[1]):
        y=lo[1]+(hi[1]-lo[1])*(b+.5)/n[1]
        for c in range(n[2]):
            z=lo[2]+(hi[2]-lo[2])*(c+.5)/n[2];p=Vector((x,y,z));vis=np.zeros(nr);back=0
            for k,d in enumerate(DV):
                h=cast(p,d,4)
                if h[0] is None:
                    if d.z<0:
                        s=(z-.01)/-d.z;gx,gy=x+d.x*s,y+d.y*s;vis[k]=.12 if abs(gx)<1.75 and -3.2<gy<2.6 else .85
                    else: vis[k]=1
                elif h[1].dot(d)>0: back+=1
            bad[a,b,c]=back>nr*.35;R[a,b,c,0]=vis.mean();R[a,b,c,1:]=(vis[:,None]*D).mean(0)*2
    if time.time()-t0>1500: raise SystemExit('too slow')
for _ in range(40):      # voxels inside solid parts take the mean of their free neighbours, so that they do not darken the surface
    if not bad.any(): break
    s=np.zeros_like(R);w=np.zeros(n)
    for ax in range(3):
        for st in(1,-1):
            ok=np.roll(~bad,st,ax);s+=np.roll(R,st,ax)*ok[...,None];w+=ok
    f=bad&(w>0);R[f]=(s[f]/w[f][:,None]);bad&=~f
q=np.concatenate([np.clip(R[...,:1],0,1)*255,np.clip(R[...,1:]*.5+.5,0,1)*255],-1).round().astype('u1');q=q.transpose(2,1,0,3)      # x fastest
json.dump(dict(size=n,lo=lo.tolist(),hi=hi.tolist(),b64=base64.b64encode(gzip.compress(q.tobytes(),9)).decode()),open(out,'w'));print('done',os.path.getsize(out),'mean',R[...,0].mean().round(3),round(time.time()-t0,1))
