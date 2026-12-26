import numpy as np, json
from scipy.optimize import least_squares
W,H=1920,1310
# world: X left(+), F forward, Z up. returns pixel
def R(rx,ry,rz):
    cx,sx,cy,sy,cz,sz=np.cos(rx),np.sin(rx),np.cos(ry),np.sin(ry),np.cos(rz),np.sin(rz)
    return np.array([[cz,-sz,0],[sz,cz,0],[0,0,1]])@np.array([[cy,0,sy],[0,1,0],[-sy,0,cy]])@np.array([[1,0,0],[0,cx,-sx],[0,sx,cx]])
def cam(p):
    # p: yaw(azimuth of camera), pitch, roll, tx,ty,dist, f(px)
    yaw,pit,roll,ax,az,d,f=p
    # view dir from camera to target; camera sits at azimuth yaw from forward toward vehicle right (-X)
    fw=-np.array([-np.sin(yaw)*np.cos(pit),np.cos(yaw)*np.cos(pit),np.sin(pit)])
    up=np.array([0,0,1.]);r=np.cross(fw,up)
    # handedness: axes X left,F fwd,Z up : X x F = ? left x forward = down -> left-handed; fix sign
    r=-r;r/=np.linalg.norm(r);u=np.cross(fw,r);u=u if u[2]>0 else -u
    r2=np.cos(roll)*r+np.sin(roll)*u;u2=-np.sin(roll)*r+np.cos(roll)*u
    tgt=np.array([ax,0.8,az]);return tgt-fw*d,r2,u2,fw,f
def proj(p,P):
    c,r,u,fw,f=cam(p);q=np.atleast_2d(P)-c;z=q@fw
    return np.stack([W/2+f*(q@r)/z,H/2-f*(q@u)/z],1)
if __name__=='__main__':
    wh=[(883,1078,261,337),(899,1095,373,451),(924,1124,494,574),(946,1149,615,698)]
    corners=[(-1.57,'b',757,758),(1.57,'b',1600,745)]
    th=np.linspace(0,2*np.pi,72)
    def res(v,full=False):
        p=v[:7];hx,a0,Fs,zb,zt,rr=v[7:];e=[]
        for i,w in enumerate(wh):
            c=a0-1.03*(3-i);P=np.stack([np.full_like(th,-hx),c+rr*np.cos(th),0.51+rr*np.sin(th)],1);q=proj(p,P)
            e+=[q[:,1].min()-w[0],q[:,1].max()-w[1],q[:,0].min()-w[2],q[:,0].max()-w[3]]
        for x,_,u,vv in corners: e+=list(proj(p,[x,Fs,zb])[0]-(u,vv))
        e+=list(proj(p,[1.57,Fs,zt])[0]-(1591,626))+[proj(p,[-1.57,Fs,zt])[0][0]-753, (proj(p,[0.,Fs,zt])[0][1]-622)*.3]
        e+=list(proj(p,[0,5.286,2.195])[0]-(1572,566))
        e+=[(hx-1.72)/.02,(a0-1.5)/.15,(Fs-2.45)/.15,(zt-1.80)/.05,(zb-1.33)/.08,(rr-.343)/.004]
        return np.array(e)
    best=None
    for y in(.5,.7,.9):
        for d in(12,20,30):
            s=least_squares(res,[y,.05,0,0,1.5,d,220*d,1.72,1.5,2.45,1.33,1.8,.343],x_scale=[.1,.05,.05,.3,.3,5,1000,.05,.1,.1,.05,.05,.005],loss='soft_l1',f_scale=3,max_nfev=400)
            if best is None or s.cost<best.cost: best=s
    print('cost',best.cost);print(np.round(best.x,4));print(np.round(res(best.x),1))
    json.dump(list(best.x),open('cam.json','w'));print('cam pos',cam(best.x[:7])[0])
