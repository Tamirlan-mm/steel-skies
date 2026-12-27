"""python full/openair.py <all prefixes,...>   where to stand the reflection cameras: the point with the most air round it in each compartment -> last line JSON {name:[x,F,z]}"""
import sys,json;from asm import *;from embreex import rtcore_scene as rs;from embreex.mesh_construction import TriangleMesh
v,t=soup(sys.argv[1].split(','));s=rs.EmbreeScene();TriangleMesh(s,v[t].astype('f4'));nr=160;i=np.arange(nr)+.5;ph=np.arccos(1-2*i/nr);th=np.pi*(1+5**.5)*i;D=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1).astype('f4')
BOX=dict(turret=((-.75,-.45,2.05),(.75,.75,2.55)),front=((-.80,1.45,1.15),(.80,2.35,1.70)),engine=((-.60,-2.1,1.45),(.60,-.75,1.85)));out={}
for n,(a,b) in BOX.items():
    g=np.stack(np.meshgrid(*[np.arange(a[k],b[k],.03) for k in range(3)],indexing='ij'),-1).reshape(-1,3).astype('f4');q=g*np.array([1,-1,1],'f4');near=np.full(len(g),9.);mean=np.zeros(len(g))
    for d in D: h=s.run(q,np.broadcast_to(d,(len(q),3)).copy(),query='DISTANCE');h=np.minimum(h,3);near=np.minimum(near,h);mean+=np.minimum(h,1)/nr
    k=np.argmax(np.minimum(near,.2)*2+mean);out[n]=[round(float(x),3) for x in g[k]];print(n,out[n],'nearest',round(float(near[k]),3),'mean',round(float(mean[k]),2))
print(json.dumps(out))
