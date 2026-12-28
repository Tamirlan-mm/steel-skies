"""Joint solve of several photos of the same tank: cameras + the shared sizes at once, with the drawings as soft priors.
venv/bin/python full/bundle.py [photo keys]   observations in spec/obs/*.py (dict OBS[key]=[...]). Writes cameras to spec/cam_in.json and prints every size with its shift from the prior and its uncertainty."""
import os;os.environ.setdefault('OMP_NUM_THREADS','1');os.environ.setdefault('OPENBLAS_NUM_THREADS','1')
import sys,os,json,glob,numpy as np
from scipy.optimize import least_squares
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(R)
from PIL import Image
G={'np':np};exec(open('spec/obs/params.py').read(),G);PRI=G['PRI'];POINT=G['POINT'];OBS={};START={}
for f in sorted(glob.glob('spec/obs/p*_*.py')):
    if f.endswith('params.py'): continue
    g={};exec(open(f).read(),g);OBS[g['KEY']]=g['O'];START[g['KEY']]=g
keys=[k for k in OBS if len(sys.argv)<2 or any(a in k for a in sys.argv[1:])]
names=list(PRI);n=len(names);P0=np.array([PRI[k][0] for k in names]);SG=np.array([PRI[k][1] for k in names])
def rot(w):
    t=np.linalg.norm(w)+1e-12;k=w/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
def look(p,t,roll=0):
    b=p-t;b/=np.linalg.norm(b);r=np.cross([0,0,1.],b);r/=np.linalg.norm(r)+1e-9;u=np.cross(b,r);M=np.array([r,u,b]);a=np.arccos(np.clip((np.trace(M)-1)/2,-1,1));v=np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]]);return a*v/(2*np.sin(a)+1e-9)
SZ={k:Image.open('photos/'+k).size for k in keys}
ncam=10   # pos3 rot3 logf cx cy k1
def project(c,X,W,H):   # X (n,3) vehicle (x,F,z)
    d=(X*[1,-1,1]-c[:3])@rot(c[3:6]).T;z=np.where(-d[:,2]>.02,-d[:,2],.02);u,v=d[:,0]/z,-d[:,1]/z;f=np.exp(c[6]);k=1+c[9]*(u*u+v*v);return np.stack([W/2+c[7]*W+f*u*k,H/2+c[8]*W+f*v*k],1)
TH=np.linspace(0,2*np.pi,73)[:-1]
def circle(o,ax,r):     # points of a circle, ax = unit normal in (x,F,z)
    ax=np.array(ax,float);ax/=np.linalg.norm(ax);a=np.cross(ax,[0,0,1.] if abs(ax[2])<.9 else [0,1.,0]);a/=np.linalg.norm(a);b=np.cross(ax,a);return np.array(o)+r*(np.cos(TH)[:,None]*a+np.sin(TH)[:,None]*b)
def ext(q,i,sgn):       # smooth extreme of coordinate i of the projected circle (parabola through the 3 samples round the max)
    v=q[:,i]*sgn;k=int(np.argmax(v));a,b,c=v[k-1],v[k],v[(k+1)%len(v)];return sgn*(b+(a-c)**2/(8*(2*b-a-c)+1e-9))
def cam_res(k,p,c,full=False):
    """residuals of one photo: all 3D points are projected in one go"""
    W,H=SZ[k];sc=W/1920;S_=START[k];out=[np.array([c[7]/S_.get('CROPX',.004),c[8]/S_.get('CROP',.01),c[9]/.06,(c[6]-np.log(S_.get('f',W)))/.8])];rep=[];Xs=[];kinds=[]
    for o in OBS[k]:
        P=POINT(o[0],p)
        X=np.array([P]) if o[1]=='pt' else np.array(P) if o[1]=='line' else circle(*P)
        Xs.append(X)
    U=project(c,np.concatenate(Xs),W,H);i=0
    for o,X in zip(OBS[k],Xs):
        q2=U[i:i+len(X)];i+=len(X);nm,kind=o[0],o[1]
        if kind=='pt': r=(q2[0]-np.array(o[2:4]))/sc;s=o[4] if len(o)>4 else 1.
        elif kind=='line': t=q2[1]-q2[0];t=t/(np.linalg.norm(t)+1e-9);e=np.array(o[2:4])-q2[0];r=np.array([(e[0]*t[1]-e[1]*t[0])/sc]);s=o[4] if len(o)>4 else 1.
        else: i_,sg=dict(L=(0,-1),R=(0,1),T=(1,-1),B=(1,1))[kind];r=np.array([(ext(q2,i_,sg)-o[2])/sc]);s=o[3] if len(o)>3 else 1.
        out.append(r/s);rep.append((k,nm+'' if kind=='pt' else nm+'.'+kind,float(np.hypot(*r)) if len(r)==2 else abs(float(r[0])),r,s))
    return rep if full else np.concatenate(out)
def split(q): return dict(zip(names,q[:n])),[q[n+i*ncam:n+(i+1)*ncam] for i in range(len(keys))]
def resid(q,full=False):
    p,cs=split(q);L=[cam_res(k,p,c,full) for k,c in zip(keys,cs)]
    return sum(L,[]) if full else np.concatenate([(q[:n]-P0)/SG,G['EXTRA'](p)]+L)
def jac(q):
    p,cs=split(q);base=[cam_res(k,p,c) for k,c in zip(keys,cs)];e0=G['EXTRA'](p);off=np.cumsum([n+len(e0)]+[len(b) for b in base]);J=np.zeros((off[-1],len(q)));J[np.arange(n),np.arange(n)]=1/SG
    for a in range(n):
        h=1e-5 if names[a] not in('yaw','elev') else 1e-3;p2=dict(p);p2[names[a]]+=h;J[n:off[0],a]=(G['EXTRA'](p2)-e0)/h
        for i,k in enumerate(keys): J[off[i]:off[i+1],a]=(cam_res(k,p2,cs[i])-base[i])/h
    for i,k in enumerate(keys):
        for a in range(ncam):
            h=1e-6;c=cs[i].copy();c[a]+=h;J[off[i]:off[i+1],n+i*ncam+a]=(cam_res(k,p,c)-base[i])/h
    return J
q0=[P0]
for k in keys:
    s=START[k];p=np.array(s['POS'],float)*[1,-1,1];q0.append(np.r_[p,look(p,np.array(s.get('LOOK',(0,0,1.3)),float)*[1,-1,1]),np.log(s.get('f',SZ[k][0])),0,0,0])
q=np.concatenate(q0)
for i,k in enumerate(keys):
    p0=dict(zip(names,P0));best=None;c0=q[n+i*ncam:n+(i+1)*ncam]
    for df in(0,.5,-.4):
        c1=c0.copy();c1[6]+=df;c1[:3]=c0[:3]*np.exp(df)
        def fun(c): return cam_res(k,p0,c)
        r=least_squares(fun,c1,loss='soft_l1',f_scale=4.,max_nfev=80,x_scale='jac')
        if best is None or r.cost<best.cost: best=r
    q[n+i*ncam:n+(i+1)*ncam]=best.x;print('start',k,'cost',round(best.cost,1))
r=least_squares(resid,q,jac=jac,loss='soft_l1',f_scale=2.0,max_nfev=60,x_scale='jac');q=r.x
J=r.jac;C=np.linalg.pinv(J.T@J);sd=np.sqrt(np.diag(C))[:n]
print('cost',r.cost)
print('SIZES  name  prior -> solved  (shift mm)  +-mm')
for i,nm in enumerate(names):
    if abs(q[i]-P0[i])>.0005 or sd[i]<SG[i]*.8: print(f'  {nm:10s} {P0[i]:8.3f} -> {q[i]:8.3f}  ({(q[i]-P0[i])*1000:+6.0f})  +-{sd[i]*1000:4.0f}  (prior +-{SG[i]*1000:.0f})')
rep=resid(q,True)
back=lambda v:[float(v[0]),float(-v[1]),float(v[2])]
j=json.load(open('spec/cam_in.json')) if os.path.exists('spec/cam_in.json') else {}
for i,k in enumerate(keys):
    e=np.array([a[2] for a in rep if a[0]==k]);W,H=SZ[k];c=q[n+i*ncam:n+(i+1)*ncam];B=rot(c[3:6]);print(f'== {k}: median {np.median(e):.2f} px, 90% {np.percentile(e,90):.1f}, n {len(e)}; pos {np.round(back(c[:3]),3)} f {np.exp(c[6]):.0f} cx {c[7]*W:+.1f} cy {c[8]*W:+.1f} k1 {c[9]:+.4f}')
    for a in rep:
        if a[0]==k and (a[2]>2.5*a[4] or '-v' in sys.argv): print(f'     {a[1]:22s} off',np.round(a[3],1),'sigma',a[4])
    j[k]=dict(W=W,H=H,f=float(np.exp(c[6])),k1=float(c[9]),cx=float(W/2+c[7]*W),cy=float(H/2+c[8]*W),pos=back(c[:3]),r=back(B[0]),u=back(B[1]),b=back(B[2]),medianPx=float(np.median(e)),nPts=len(e),turretYawDeg=float(q[names.index('yaw')])if 'yaw' in names else 0,gunElevDeg=float(q[names.index('elev')]) if 'elev' in names else 0)
json.dump(j,open('spec/cam_in.json','w'),indent=1);json.dump({nm:[float(q[i]),float(sd[i])] for i,nm in enumerate(names)},open('spec/obs/solved.json','w'),indent=0)
