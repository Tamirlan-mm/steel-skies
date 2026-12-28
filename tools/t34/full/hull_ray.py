"""hull agent: photo pixels -> coordinates on a known plane of the hull, through a solved camera.
 ray(photo)(plane,px,py): plane 'g[,h]' glacis -> (x,s) | 'l'/'r' side -> (F,s) | 'k' upper rear -> (x,s) | 'z=1.17' -> (x,F) | 'F=..' -> (x,z) | 'x=..' -> (F,z);   s = metres down the slope from the roof edge, h = height over the plate"""
import json,math,sys,os,numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','spec'));import spec as S
def cams():
    C=json.load(open('spec/cameras.json'))
    if os.path.exists('spec/cam_in.json'): C.update(json.load(open('spec/cam_in.json')))
    return C
class Cam:
    def __init__(s,k):
        C=cams();k=[q for q in C if k in q][0];q=C[k];s.n=k;s.q=q;s.p=np.array(q['pos'],float);s.R=np.array([q['r'],q['u'],q['b']],float)
    def proj(s,P):
        d=s.R@(np.array(P,float)-s.p);u,v=d[0]/-d[2],-d[1]/-d[2];k=1+s.q.get('k1',0)*(u*u+v*v);return s.q['cx']+s.q['f']*u*k,s.q['cy']+s.q['f']*v*k
    def ray(s,x,y):
        a,b=(x-s.q['cx'])/s.q['f'],(y-s.q['cy'])/s.q['f'];u,v=a,b
        for _ in range(20): k=1+s.q.get('k1',0)*(u*u+v*v);u,v=a/k,b/k
        return s.R.T@np.array([u,-v,-1.])
    def hit(s,n,c,x,y): d=s.ray(x,y);n=np.array(n,float);return s.p+d*((np.dot(n,np.array(c,float)-s.p))/np.dot(n,d))
    def on(s,pl,x,y):
        nm,_,h=pl.partition(',');h=float(h or 0)
        if nm=='g': a,b=S.GLACIS_TOP,S.NOSE
        if nm=='k': a,b=S.DECK_REAR,S.REAR_KNEE
        if nm in 'gk' and nm:
            d=np.array([b[0]-a[0],b[1]-a[1]]);d/=np.hypot(*d);n=np.array([-d[1],d[0]]) if nm=='g' else np.array([d[1],-d[0]]);P=s.hit((0,*n),(0,a[0]+n[0]*h,a[1]+n[1]*h),x,y);return P[0],(P[1]-a[0])*d[0]+(P[2]-a[1])*d[1]
        if nm in 'lr' and nm:
            e=1 if nm=='l' else -1;d=np.array([S.SPONSON_X-S.HULL_ROOF_X,S.SPONSON_Z-S.HULL_ROOF_Z]);d/=np.hypot(*d);n=np.array([-d[1],d[0]]);P=s.hit((e*n[0],0,n[1]),(e*(S.HULL_ROOF_X+n[0]*h),0,S.HULL_ROOF_Z+n[1]*h),x,y);return P[1],(e*P[0]-S.HULL_ROOF_X)*d[0]+(P[2]-S.HULL_ROOF_Z)*d[1]
        ax,v=nm.split('=');i='xFz'.index(ax);n=[0,0,0];n[i]=1;c=[0,0,0];c[i]=float(v);P=s.hit(n,c,x,y);return tuple(P[j] for j in range(3) if j!=i)
if __name__=='__main__':      # hull_ray.py photo plane x,y [name] x,y [name] ...
    C=Cam(sys.argv[1]);pl=sys.argv[2]
    for a in sys.argv[3:]: n,_,p=a.rpartition(':');print(n,p,pl,'  '.join('%.3f'%v for v in C.on(pl,*map(float,p.split(',')))))
