"""Skeleton of spec.py drawn as thin lines on the solved photos (no Blender, 1 s).
venv/bin/python full/skel.py [key part ...]  -> out/skel/<photo>.jpg      options: --crop x0,y0,x1,y1 --scale 2 --bright 1.4 --only hull,run,turret,gun,fit --out file.jpg"""
import sys,os,json,argparse,importlib,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(R);sys.path[:0]=['full','spec']
import spec as S;from ray import Cam;from PIL import Image,ImageDraw,ImageEnhance
a=argparse.ArgumentParser();a.add_argument('keys',nargs='*');a.add_argument('--crop');a.add_argument('--scale',type=float,default=1);a.add_argument('--bright',type=float,default=1.);a.add_argument('--only');a.add_argument('--out');A=a.parse_args()
COL=dict(hull=(255,60,60),fend=(255,170,0),run=(0,210,255),turret=(80,255,80),gun=(255,255,0),fit=(255,80,255),drum=(255,255,255))
def ring(o,n,r,k=72):
    n=np.array(n,float);n/=np.linalg.norm(n);u=np.cross(n,[0,0,1.] if abs(n[2])<.9 else [0,1.,0]);u/=np.linalg.norm(u);v=np.cross(n,u);t=np.linspace(0,2*np.pi,k+1);return np.array(o)+r*(np.cos(t)[:,None]*u+np.sin(t)[:,None]*v)
gl=lambda x,z:(x,S.NOSE[0]-(z-S.NOSE[1])*np.tan(np.radians(60)),z)                  # point on the glacis
rp=lambda x,z:(x,S.REAR_KNEE[0]+(z-S.REAR_KNEE[1])*(S.DECK_REAR[0]-S.REAR_KNEE[0])/(S.DECK_REAR[1]-S.REAR_KNEE[1]),z)   # on the upper rear plate
def lines(yaw,elev,right_drums=2):
    L=[];add=lambda c,P:L.append((c,np.array(P,float)))
    N,GT,DR,RK,BR,BF=S.HULL_PROFILE
    for s in(1,-1):
        lx,rx,sx=s*S.HULL_LOW_X,s*S.HULL_ROOF_X,s*S.SPONSON_X;sf,sr=S.SPONSON_FRONT,S.SPONSON_REAR
        add('hull',[(rx,*GT),(sx,*sf[1:]),(sx,*sr[1:]),(rx,*DR),(rx,*GT)]);add('hull',[(lx,*N),(lx,*BF),(lx,*BR),(lx,*RK)]);add('hull',[(sx,*sf[1:]),gl(lx,S.SPONSON_Z),(lx,*N)]);add('hull',[(sx,*sr[1:]),rp(lx,S.SPONSON_Z),(lx,*RK)])
        ff,fr=S.FENDER_FRONT,S.FENDER_REAR;o=s*S.FENDER_X[1];fi=s*S.FENDER_FRONT_X[0]
        add('fend',[(o,*ff[0]),(o,*ff[1]),(o,*ff[2]),(fi,*ff[2]),(fi,*ff[1]),(o,*ff[1])]);add('fend',[(o,*ff[0]),(o,*fr[0]),(o,*fr[1]),(s*S.FENDER_REAR_X[0],*fr[1]),(s*S.FENDER_REAR_X[0],*fr[0]),(o,*fr[0])])
        for f in S.WHEEL_F: add('run',ring((s*1.405,f,S.WHEEL_Z),(1,0,0),S.WHEEL_R));add('run',ring((s*1.45,f,S.WHEEL_Z),(1,0,0),.012,12))
        add('run',ring((s*1.424,*S.IDLER),(1,0,0),.012,12));add('run',ring((s*1.33,*S.IDLER),(1,0,0),S.IDLER_D/2));add('run',ring((s*1.33,*S.SPROCKET),(1,0,0),S.SPROCKET_D/2))
        add('run',[(s*S.TRACK_X[1],S.WHEEL_F[-1],S.GROUND_Z),(s*S.TRACK_X[1],S.WHEEL_F[0],S.GROUND_Z)])
        for (f,z) in S.ARM_AXIS: add('run',ring((s*(S.HULL_LOW_X+.02),f,z),(1,0,0),.05,24))
        add('fit',ring((s*S.EXHAUST_X,S.EXHAUST_F,S.EXHAUST_Z),(0,1,0),.05,24))
    for a_,b_ in((N,N),(GT,GT),(RK,RK),(BR,BR),(BF,BF),(DR,DR)): w=S.HULL_ROOF_X if a_ in(GT,DR) else S.HULL_LOW_X;add('hull',[(w,*a_),(-w,*b_)])
    for x,f,z in S.DRUM_C:
        for e in(-.5,.5): add('drum',ring((x,f+e*S.DRUM_L,z),(0,1,0),S.DRUM_D/2))
        for t in(.05,1.6,3.2,4.7): add('drum',[(x+S.DRUM_D/2*np.cos(t),f+e*S.DRUM_L,z+S.DRUM_D/2*np.sin(t)) for e in(-.5,.5)])
    h=[gl(x,z) for x,z in S.DRIVER_HATCH];add('fit',h+h[:1]);x0,x1,z0,z1=S.MG_HOOD;h=[gl(x0,z0),gl(x0*.93+x1*.07,(z0+z1)/2),gl((x0+x1)/2,z1),gl(x1*.93+x0*.07,(z0+z1)/2),gl(x1,z0)];add('fit',h+h[:1]);add('fit',ring(gl(*S.MG_C),(0,.5,.866),.02,16))
    n=np.radians(S.REAR_UP_DEG);add('fit',ring(rp(*S.REAR_HATCH_C),(0,-np.cos(n),np.sin(n)),S.REAR_HATCH_D/2))
    y=np.radians(yaw);T=lambda P:[(x*np.cos(y)+v*np.sin(y),S.TURRET_F+v*np.cos(y)-x*np.sin(y),z) for x,v,z in P]
    add('turret',ring((0,S.TURRET_F,S.TURRET_Z0),(0,0,1),S.TURRET_COLLAR_R))
    def fz(v): return S.TURRET_FOLD_Z if v<.74 else np.interp(v,[.74,.96,1.15,1.25],[S.TURRET_FOLD_Z,1.953,2.04,2.08])
    for s in(1,-1):
        from numpy import interp
        W=S.TURRET_PLAN_WIDE;D=[(W[i][0]+(W[i+1][0]-W[i][0])*t,W[i][1]+(W[i+1][1]-W[i][1])*t) for i in range(len(W)-1) for t in np.linspace(0,1,6)[:-1]]+[W[-1]]
        add('turret',T([(s*x,v,fz(v)) for x,v in D]));add('turret',T([(s*x,v,S.TURRET_BUSTLE_Z) for x,v in W if v<-.7]));add('turret',T([(s*x,v,S.TURRET_ROOF_Z) for x,v in ((.0,.59),)+S.TURRET_PLAN_ROOF+((0,-1.385),)]))
        add('turret',T(ring((s*.95,S.PORT_C[0],S.PORT_C[1]),(1,0,0),.045,20)))
    add('turret',T(ring((*S.CUPOLA_C,2.68),(0,0,1),S.CUPOLA_R)));add('turret',T(ring((*S.CUPOLA_C,S.TURRET_ROOF_Z),(0,0,1),S.CUPOLA_R)));add('turret',T(ring((*S.LOADER_C,S.TURRET_ROOF_Z+.03),(0,0,1),S.LOADER_R)))
    for v in S.VENTS_C: add('turret',T(ring((*v,S.TURRET_ROOF_Z+.03),(0,0,1),S.VENT_R)))
    e=np.radians(elev);G=lambda s,h=0,x=S.GUN_X:(x,S.TRUNNION_V+s*np.cos(e)-h*np.sin(e),S.GUN_Z+s*np.sin(e)+h*np.cos(e));mz=S.MUZZLE_F-S.TURRET_F-S.TRUNNION_V
    add('gun',T([G(0),G(mz)]));nr=(0,np.cos(e),np.sin(e));add('gun',T(ring(G(mz),nr,.058,24)));add('gun',T(ring(G(S.SLEEVE_FRONT_V-S.TRUNNION_V),nr,.13,24)));add('gun',T(ring((0,S.TRUNNION_V,S.GUN_Z),(1,0,0),.02,12)))
    return L
C=json.load(open('spec/cam_in.json'));keys=[k for k in C if k.startswith('kubinka') and(not A.keys or any(a in k for a in A.keys))];os.makedirs('out/skel',exist_ok=True)
if __name__=='__main__':
  for k in keys:
    c=Cam(k);im=Image.open('photos/'+k).convert('RGB');s=A.scale;x0,y0,x1,y1=[int(v) for v in A.crop.split(',')] if A.crop else(0,0,*im.size);im=ImageEnhance.Brightness(im.crop((x0,y0,x1,y1)).resize((int((x1-x0)*s),int((y1-y0)*s)))).enhance(A.bright);d=ImageDraw.Draw(im)
    is35='_35_' in k
    for col,P in lines(0 if is35 else c.yaw,7.9 if is35 else c.j.get('gunElevDeg',0)):
        if A.only and col not in A.only.split(','): continue
        Q=[]
        for a_,b_ in zip(P,P[1:]):     # cut long lines so lens curvature shows
            m=max(1,int(np.linalg.norm(b_-a_)/.3));Q+=[a_+(b_-a_)*t for t in np.linspace(0,1,m+1)[:-1]]
        Q.append(P[-1]);q=[c.px(p) for p in Q if -(np.array(p)-c.pos)@c.b>.1];d.line([((x-x0)*s,(y-y0)*s) for x,y in q],fill=COL[col],width=1)
    o=A.out or 'out/skel/'+k.replace('/','_');im.save(o,quality=90);print('SAVED',o,im.size)
