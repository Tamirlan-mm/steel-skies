"""Photo pixel -> point of the tank, through a solved camera of spec/cam_in.json (frame of spec.py, HULL-true).
from full.ray import Cam;  c=Cam('kubinka/09_340_right_profile.jpg'); c.plane(px,py,(0,0,1),1.18) -> (x,F,z) on the plane n.X=d;  c.wall(px,py,[(x,F),...]) -> on a vertical wall over that plan line;  c.px((x,F,z)) -> pixel"""
import json,os,numpy as np
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
class Cam:
    def __init__(s,key):
        j=json.load(open(R+'/spec/cam_in.json'))[key];s.j=j;s.pos=np.array(j['pos']);s.r,s.u,s.b=[np.array(j[k]) for k in 'rub'];s.f=j['f'];s.k=j['k1'];s.c=(j.get('cx',j['W']/2),j.get('cy',j['H']/2));s.yaw=j.get('turretYawDeg',0)
    def ray(s,px,py):
        a,b=(px-s.c[0])/s.f,-(py-s.c[1])/s.f;u,v=a,b
        for _ in range(8): q=1+s.k*(u*u+v*v);u,v=a/q,b/q
        return s.r*u+s.u*v-s.b
    def plane(s,px,py,n,d): e=s.ray(px,py);n=np.array(n,float);return s.pos+e*(d-n@s.pos)/(n@e)
    def wall(s,px,py,line):
        e=s.ray(px,py);best=None
        for (x0,f0),(x1,f1) in zip(line,line[1:]):
            n=np.array([f1-f0,-(x1-x0),0.]);
            if abs(n@e)<1e-9: continue
            t=(n@np.array([x0,f0,0])-n@s.pos)/(n@e);P=s.pos+t*e;w=((P[0]-x0)*(x1-x0)+(P[1]-f0)*(f1-f0))/((x1-x0)**2+(f1-f0)**2)
            if t>0 and -.02<=w<=1.02 and(best is None or t<best[0]): best=(t,P)
        return None if best is None else best[1]
    def px(s,P): d=np.array(P)-s.pos;z=-(d@s.b);u,v=(d@s.r)/z,(d@s.u)/z;q=1+s.k*(u*u+v*v);return s.c[0]+s.f*u*q,s.c[1]-s.f*v*q
