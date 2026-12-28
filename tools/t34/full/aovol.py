"""venv/bin/python full/aovol.py <out.json> <hull prefixes,...> <turret prefixes,...>     sky visibility round the tank as two small 3D tables (first order: mean + direction):
one of the hull without its turret, one of the turret with gun alone, in its own frame.  The page multiplies them through the turret angle, so the soft shade under the turret moves with it.
Hull table: rays that reach the ground outside the tank's own footprint count as lit.  Turret table: everything it does not cover itself is free."""
import sys;from asm import *;import time,base64,gzip
from embreex import rtcore_scene as rs;from embreex.mesh_construction import TriangleMesh
nr=128;i=np.arange(nr)+.5;ph=np.arccos(1-2*i/nr);th=np.pi*(1+5**.5)*i;D=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1).astype('f4')
def table(pre,lo,hi,n,ground):
    v,t=soup(pre,skip=('hull_inner','turret_inner','lid_driver','lid_floor','cupola_lid','loader_lid','deck_hatch','rear_hatch'));s=rs.EmbreeScene();TriangleMesh(s,v[t].astype('f4'));lo,hi=np.array(lo),np.array(hi)
    g=np.stack(np.meshgrid(*[lo[k]+(hi[k]-lo[k])*(np.arange(n[k])+.5)/n[k] for k in range(3)],indexing='ij'),-1).reshape(-1,3).astype('f4');N=len(g);R=np.zeros((N,4));back=np.zeros(N)
    for d in D:
        h=s.run(g,np.broadcast_to(d,(N,3)).copy(),query='INTERSECT',output=True);hit=(h['primID']>=0)&(h['tfar']<4);back+=hit&((h['Ng']@d)>0);vis=np.where(hit,0,1.)
        if ground and d[2]<0:
            q=(g[:,2]-.065)/-d[2];x,y=g[:,0]+d[0]*q,g[:,1]+d[1]*q;vis=np.where(hit,0,np.where((abs(x)<1.5)&(y>-3.1)&(y<3.0),.12,.85))
        R[:,0]+=vis/nr;R[:,1:]+=vis[:,None]*d*2/nr
    R=R.reshape(*n,4);bad=(back>nr*.35).reshape(n)
    for _ in range(40):      # voxels inside solid parts take the mean of their free neighbours, so that they do not darken the surface
        if not bad.any(): break
        S=np.zeros_like(R);w=np.zeros(n)
        for ax in range(3):
            for st in(1,-1): ok=np.roll(~bad,st,ax);S+=np.roll(R,st,ax)*ok[...,None];w+=ok
        f=bad&(w>0);R[f]=(S[f]/w[f][:,None]);bad&=~f
    q=np.concatenate([np.clip(R[...,:1],0,1)*255,np.clip(R[...,1:]*.5+.5,0,1)*255],-1).round().astype('u1').transpose(2,1,0,3)      # x fastest
    return dict(size=n,lo=lo.tolist(),hi=hi.tolist(),b64=base64.b64encode(gzip.compress(q.tobytes(),9)).decode())
if __name__=='__main__':
    out,a,b=sys.argv[1],sys.argv[2].split(','),sys.argv[3].split(',');t0=time.time()
    J=dict(hull=table(a,(-2.05,-3.75,-.02),(2.05,3.05,2.35),(82,136,52),True),turret=table(b,(-2.2,-3.7,1.1),(2.2,2.0,3.05),(80,104,36),False));json.dump(J,open(out,'w'));print('done',os.path.getsize(out),round(time.time()-t0,1))
