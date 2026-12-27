"""venv/bin/python full/uvstat.py <prefix,...>   texel density of baked sets: islands, atlas fill, px per metre (area weighted percentiles)"""
import sys,json,numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
for p in sys.argv[1].split(','):
    J=json.load(open(p+'.json'));Z=np.load(p+'.npz');A=[];U=[];ni=0
    for g in J['groups']:
        v=Z[g+'|p'].astype('f8');u=Z[g+'|u'].astype('f8');t=Z[g+'|i'].reshape(-1,3).astype('i8');a=np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)/2;q=u[t];e1,e2=q[:,1]-q[:,0],q[:,2]-q[:,0];b=abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2
        k=np.unique(np.concatenate([np.round(v*2e4),np.round(u*65535)],1).astype('i8'),axis=0,return_inverse=True)[1].ravel();n=k.max()+1;m=len(t);G=coo_matrix((np.ones(3*m),(np.repeat(np.arange(m),3),m+k[t].ravel())),shape=(m+n,m+n));c=connected_components(G,False)[1][:m];ni+=len(np.unique(c));A.append(a);U.append(b)
    a=np.concatenate(A);b=np.concatenate(U);d=np.sqrt(b*J['res']**2/np.maximum(a,1e-12));o=np.argsort(d);w=np.cumsum(a[o])/a.sum();print(J['set'],J['res'],'area m2',round(a.sum(),1),'islands',ni,'fill',round(b.sum(),3),'px/m p10/50/90',[round(float(d[o][np.searchsorted(w,x)])) for x in(.1,.5,.9)],flush=True)
