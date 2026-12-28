"""Find where a photo was taken, so that a render can be laid over it.
  venv/bin/python full/solve.py <photo relative to the pack> <points.txt> [f_px_guess] [px,pF,pz guess]
points.txt: one point per line `x F z  px py  [name]` (vehicle frame of spec.py; full-size photo pixels, top-left origin). At least 6 points, spread over the picture and in depth.
Prints the error of every point and, if the median is under 1 % of the width, saves the camera to spec/cam_in.json (used by pv.py --photo)."""
import sys,json,os,numpy as np
from scipy.optimize import least_squares
from PIL import Image
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(R);key=sys.argv[1];P_='photos/'+key;W,H=Image.open(P_ if os.path.exists(P_) else '../'+key).size
L=[l.split('#')[0].split() for l in open(sys.argv[2])];L=[l for l in L if len(l)>=5];A=np.array([[float(v) for v in l[:5]] for l in L]);N=[' '.join(l[5:]) for l in L];X,U=A[:,:3],A[:,3:]
def rot(w):   # Rodrigues, in the right-handed space (x,-F,z)
    t=np.linalg.norm(w)+1e-12;k=w/t;K=np.array([[0,-k[2],k[1]],[k[2],0,-k[0]],[-k[1],k[0],0]]);return np.eye(3)+np.sin(t)*K+(1-np.cos(t))*K@K
Y=X*[1,-1,1]
def proj(q):
    B=rot(q[3:6]);d=(Y-q[:3])@B.T;z=np.where(-d[:,2]>.02,-d[:,2],.02);f=np.exp(q[6]);return np.stack([W/2+f*d[:,0]/z,H/2-f*d[:,1]/z],1)
def look(p,t):
    b=p-t;b/=np.linalg.norm(b);r=np.cross([0,0,1.],b);r/=np.linalg.norm(r)+1e-9;u=np.cross(b,r);M=np.array([r,u,b]);a=np.arccos(np.clip((np.trace(M)-1)/2,-1,1));v=np.array([M[2,1]-M[1,2],M[0,2]-M[2,0],M[1,0]-M[0,1]]);return a*v/(2*np.sin(a)+1e-9)
c=Y.mean(0);best=None;fg=float(sys.argv[3]) if len(sys.argv)>3 else 0;starts=[np.array([float(v) for v in sys.argv[4].split(',')])*[1,-1,1]] if len(sys.argv)>4 else []
for a in np.linspace(0,2*np.pi,16,endpoint=False):
    for e in(-.2,.25,.8):
        for d in(.7,1.6,4): starts.append(c+d*np.array([np.cos(a)*np.cos(e),np.sin(a)*np.cos(e),np.sin(e)]))
for p in starts:
    for f in([fg] if fg else [W*.7,W*1.3]):
        q0=np.r_[p,look(p,c),np.log(f)]
        try: r=least_squares(lambda q:np.r_[((proj(q)-U)/W*100).ravel(),(q[6]-np.log(fg or W))*.4],q0,loss='soft_l1',max_nfev=60)
        except Exception: continue
        if best is None or r.cost<best.cost: best=r
q=best.x;E=np.linalg.norm(proj(q)-U,axis=1);B=rot(q[3:6]);back=lambda v:[float(v[0]),float(-v[1]),float(v[2])]
for n,e,u,p in zip(N,E,U,proj(q)): print(f'{e:7.1f} px  photo {u[0]:.0f},{u[1]:.0f}  model {p[0]:.0f},{p[1]:.0f}  {n}')
print('camera at (x,F,z)',[round(v,3) for v in back(q[:3])],'f',round(float(np.exp(q[6]))),'px, W',W,'median error',round(float(np.median(E)),1),'px')
if np.median(E)<W*.01:
    import fcntl;lk=open('spec/.cam.lock','w');fcntl.flock(lk,fcntl.LOCK_EX)
    j=json.load(open('spec/cam_in.json')) if os.path.exists('spec/cam_in.json') else {};j[key]=dict(W=W,H=H,f=float(np.exp(q[6])),k1=0,cx=W/2,cy=H/2,pos=back(q[:3]),r=back(B[0]),u=back(B[1]),b=back(B[2]),medianPx=float(np.median(E)),nPts=len(X));json.dump(j,open('spec/cam_in.json','w'),indent=1);print('SAVED')
else: print('NOT saved: over 1 % of the width. Check the worst points, or give a better start.')
