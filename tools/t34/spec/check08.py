"""The test nobody tuned for: photo 08 of No. 340 (commons.wikimedia.org, File:T-34-85_‘340’_–_Kubinka_Tank_Museum_(24122537478).jpg,
1920 px wide) arrived after the model was finished. The sizes stay as they are, the turret and gun keep the angles found on the
other photos; only the camera is solved for. What is left over is the error of the model (and of my reading, 1 px = 4 mm).
  python tools/t34/spec/check08.py"""
import json,os,sys,numpy as np
from scipy.optimize import least_squares
R=os.path.dirname(os.path.abspath(__file__))+'/'
sys.path.insert(0,R+'obs'); import params as Q
p=json.load(open(R+'obs/solved.json')); p={k:(v[0] if isinstance(v,(list,tuple)) else v) for k,v in p.items() if not isinstance(v,dict)}
W,H=1920,1280
O=[('L_hub1','pt',961.2,858.1),('L_hub2','pt',1168.2,865.0),('L_hub3','pt',1373.0,867.1),('L_hub4','pt',1530.2,870.7),('L_hub5','pt',1673.5,874.1),('L_idler','pt',776.0,807.6),
('R_flbendo','pt',459,693),('R_flbendi','pt',506,693),('R_fltipo','pt',392,754),('R_fltipi','pt',437,759),('L_flbendo','pt',733,663),
('L_drumf','L',1538.4),('L_drumf','T',608.4),('L_drumf','B',687),('L_drumr','R',1749.8)]
def rot(w):
    t=np.linalg.norm(w)+1e-12;k=w/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def proj(q,X):
    Y=np.atleast_2d(np.array(X,float))*[1,-1,1];d=(Y-q[:3])@rot(q[3:6]).T;z=np.where(-d[:,2]>.02,-d[:,2],.02);f=np.exp(q[6]);u=f*d[:,0]/z;v=-f*d[:,1]/z;r=(u*u+v*v)/f/f;k=1+q[7]*r
    return np.stack([W/2+u*k,H/2+v*k],1)
def res(q,o,p=p):
    g=Q.POINT(o[0],p)
    if o[1]=='pt': return proj(q,g)[0]-np.array(o[2:4])
    c,n,r=g;n=np.array(n,float);a=np.cross(n,[0,0,1.] if abs(n[2])<.9 else [1.,0,0]);a/=np.linalg.norm(a);b=np.cross(n,a);t=np.linspace(0,6.2832,181)[:,None]
    P=proj(q,np.array(c)+r*(np.cos(t)*a+np.sin(t)*b));return np.array([{'L':P[:,0].min(),'R':P[:,0].max(),'T':P[:,1].min(),'B':P[:,1].max()}[o[1]]-o[2]])
def look(P,t):
    b=P-t;b=b/np.linalg.norm(b);r=np.cross([0,0,1.],b);r/=np.linalg.norm(r);u=np.cross(b,r);M=np.array([r,u,b]);a=np.arccos(np.clip((np.trace(M)-1)/2,-1,1));v=np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]]);return a*v/(2*np.sin(a)+1e-9)
best=None
for a in (30,45,60,75):
  for d in (8,12):
    for f in (1500,2400):
        P=np.array([d*np.sin(np.radians(a)),-d*np.cos(np.radians(a)),1.3]);q0=np.r_[P,look(P,np.array([0,0,1.2])),np.log(f),0]
        r=least_squares(lambda q:np.r_[np.concatenate([res(q,o) for o in O]),q[7]*50],q0,loss='soft_l1',x_scale=np.r_[1,1,1,.1,.1,.1,.1,.1],max_nfev=200)
        if best is None or r.cost<best.cost: best=r
q=best.x
pp={**p,'yaw':-2.267641727335422,'elev':17.046514327129238}
OO=O+[('C_muzzle','pt',70.3,143.8),('C_cup','L',1098.5),('C_cup','R',1277),('L_port','pt',1129,515),('C_lid','T',370.5)]
def bar(q):
    a,b=[proj(q,X)[0] for X in Q.POINT('C_bore',pp)]; return np.array([a[1]+(500-a[0])/(b[0]-a[0])*(b[1]-a[1])-333.7])
F=lambda q:np.concatenate([res(q,o,pp) for o in OO]+[bar(q)])
r=least_squares(F,q,loss='soft_l1',x_scale=np.r_[1,1,1,.1,.1,.1,.1,.1],max_nfev=400);q=r.x
C=q[:3]*[1,-1,1]; fpx=np.exp(q[6]); E=[]
for o in OO:
    g=Q.POINT(o[0],pp); c=np.array(g if o[1]=='pt' else g[0],float); mm=np.linalg.norm(c-C)/fpx*1000; e=res(q,o,pp); E.append(np.linalg.norm(e)*mm); print(f"{o[0]+' '+o[1]:16s} {str(np.round(e,1).tolist()):16s} px  {E[-1]:5.0f} mm")
print('barrel at 500',bar(q).round(1)); E=np.array(E); print('readings',len(F(q)),'median mm',np.median(E).round(1),'90 %',np.percentile(E,90).round(1),'max',E.max().round(1)); print('pos',C.round(3),'f',round(fpx),'k',q[7].round(4))
