"""Clean-up of a baked light picture. Where a part is sunk into its neighbour (half a weld bead, a clamp in a wall) the texels lie inside metal and come out black, or lit through the armour from outside, and that
bleeds over the edge as shreds and blots.  Here every texel looks around: if most of what it sees are back sides, it lies inside something and takes the light of the nearest free spot that faces the same way.
Then the light is carried on into the empty space between the islands, so that no seam shows."""
import numpy as np,time,os
from scipy.spatial import cKDTree
from scipy.ndimage import distance_transform_edt
def soup_of(objs):
    P=[];T=[];k=0
    for o in objs:
        me=o.data;n=len(me.vertices);v=np.empty(n*3,'f4');me.vertices.foreach_get('co',v);M=np.array(o.matrix_world);t=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',t);P.append(v.reshape(-1,3)@M[:3,:3].T+M[:3,3]);T.append(t.reshape(-1,3)+k);k+=n
    return np.concatenate(P).astype('f4'),np.concatenate(T)
def buried(pos,nor,objs,rays=16,log=print):
    """share of back sides seen from each point > half"""
    from embreex import rtcore_scene as rs;from embreex.mesh_construction import TriangleMesh
    P,T=soup_of(objs);s=rs.EmbreeScene();TriangleMesh(s,P,T);a=P[T];N=np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]).astype('f4');del a
    i=np.arange(rays)+.5;z=1-i/rays*.94;r=np.sqrt(1-z*z);th=np.pi*(1+5**.5)*i;D=np.stack([r*np.cos(th),r*np.sin(th),z],1).astype('f4')
    h=np.where(np.abs(nor[:,2:3])<.9,np.array([[0,0,1]],'f4'),np.array([[1,0,0]],'f4'));tx=np.cross(h,nor);tx/=np.linalg.norm(tx,axis=1,keepdims=True)+1e-9;ty=np.cross(nor,tx);o=(pos+nor*.0004).astype('f4');bad=np.zeros(len(pos),'u1');act=np.arange(len(pos))
    for k,d in enumerate(D):
        w=(tx[act]*d[0]+ty[act]*d[1]+nor[act]*d[2]).astype('f4');p=s.run(o[act],w,query='INTERSECT');hit=p>=0;b=np.zeros(len(act),bool);b[hit]=(N[p[hit]]*w[hit]).sum(1)>0;bad[act]+=b
        if k==4: act=act[bad[act]>0]      # nothing suspicious in five directions: free
    return bad>rays*.5
def plan(cov,pos,nor,objs,f=None,log=print):
    """-> flat indices of buried texels, their four sources and weights, nearest covered texel for every empty one"""
    t0=time.time();c=np.flatnonzero(cov);P=pos.reshape(-1,3)[c];N=nor.reshape(-1,3)[c];N/=np.linalg.norm(N,axis=1,keepdims=True)+1e-9;b=buried(P,N,objs,log=log);log(f'light: {b.mean():.3f} of the texels lie inside something, {time.time()-t0:.0f} s')
    g=np.flatnonzero(~b);g=g[::max(1,len(g)//2500000)];k=lambda i:np.concatenate([P[i],N[i]*.03],1);bi=np.flatnonzero(b);d,j=cKDTree(k(g)).query(k(bi),4,workers=-1);w=1/(d+1e-3);w/=w.sum(1,keepdims=True)
    near=distance_transform_edt(~cov,return_distances=False,return_indices=True);near=(near[0]*cov.shape[1]+near[1]).ravel().astype('i4');log(f'light: sources found, {time.time()-t0:.0f} s')
    R=dict(bad=c[bi].astype('i4'),src=c[g[j]].astype('i4'),w=w.astype('f4'),near=near)
    if f: np.savez(f,**R)
    return R
def apply(a,R):
    s=a.shape;a=a.reshape(-1,s[-1]).astype('f4').copy();a[R['bad']]=(a[R['src']]*R['w'][...,None]).sum(1);return a[R['near']].reshape(s)
