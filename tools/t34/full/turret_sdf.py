"""Castings of full/turret.py as signed distance fields -> full/turret_npz/*.npz (v = x left, F forward, z up; mantlet: v from the gun axis at the trunnion).
usage: venv/bin/python full/turret_sdf.py <shell|cupola|mantlet> [voxel m] [target triangles]        (./full/rq.sh in front)"""
import sys,os,time,types
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT);sys.path[:0]=[ROOT+'/spec']
import numpy as np,spec as S
src=open('full/sdf.py').read().split('\nAZ=')[0];m_=types.ModuleType('s0');exec(src,m_.__dict__);globals().update({k:v for k,v in m_.__dict__.items() if not k.startswith('__')})
from scipy.ndimage import zoom
from scipy.interpolate import PchipInterpolator,RegularGridInterpolator
rng0=np.random.default_rng;f4=np.float32
def nz(shape,h,scale,seed,amp):
    n=[max(4,int(np.ceil(s*h/scale))+3) for s in shape];a=rng0(seed).standard_normal(n).astype(f4);z=zoom(a,[(s+2)/k for s,k in zip(shape,n)],order=3,grid_mode=True,mode='nearest');return amp*z[:shape[0],:shape[1],:shape[2]]
def rmax(a,b,r):
    """intersection with a round edge of radius r"""
    p,q=np.maximum(a+r,0),np.maximum(b+r,0);return np.sqrt(p*p+q*q)+np.minimum(np.maximum(a,b)+r,0)-r
# ------------------------------------------------------------ outlines of the shell (x, v from the turret axis)
WIDE=[(0,1.306),(.200,1.302),(.418,1.268),(.573,1.178),(.655,1.062),(.800,.610),(.975,.058),(1.000,-.165),(.968,-.422),(.872,-.910),(.795,-1.115),(.662,-1.270),(.470,-1.410),(.274,-1.460),(0,-1.474)]     # S.TURRET_PLAN_WIDE, rear corners 1 cm fuller after the photos of 340
ROOF=[(0,1.260),(.200,1.230),(.380,1.120),(.500,.930),(.607,.570),(.735,.150),(.828,-.216),(.818,-.417),(.690,-.860),(.560,-1.200),(.440,-1.345),(.250,-1.385),(0,-1.388)]
NOSE=list(S.TURRET_NOSE_PROFILE)
C0=-.10                                       # the outlines are star shaped round (0, C0)
PZ=S.TURRET_FOLD_Z;ZB=S.TURRET_BUSTLE_Z;ZK=S.TURRET_WIDE_Z;ZR=S.TURRET_ROOF_Z     # mould line, underside of the bustle (both 340, not the drawing), knee, roof edge
def polar(P,n=1440):
    """radius over the angle 0 (front) .. pi (rear) of a half outline"""
    P=np.array(P,float);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];t=np.linspace(0,s[-1],3000);x=PchipInterpolator(s,P[:,0])(t);v=PchipInterpolator(s,P[:,1])(t);a=np.arctan2(x,v-C0);r=np.hypot(x,v-C0);A=np.linspace(0,np.pi,n);o=np.argsort(a);R=np.interp(A,a[o],r[o])
    k=np.exp(-np.linspace(-2.5,2.5,61)**2);k/=k.sum();return A,np.convolve(np.r_[R[30:0:-1],R,R[-2:-32:-1]],k,'valid')
AN,RW=polar(WIDE);_,RR=polar(ROOF)
# the casting of 340 is not symmetrical: radial corrections (m) over the angle from the front towards the left [M silhouettes in 11, 12 (left, rear left), 09, 12 (rear right)]
_A=[-3.1416,-2.76,-2.41,-1.95,-1.45,-.85,-.50,-.28,1.15,1.5,2.2,2.76,3.1416];_LO=[.012,.006,-.013,-.010,0,0,-.010,0,.006,.014,.016,.022,.012];_HI=[.006,-.006,-.017,-.012,0,0,0,0,.010,.026,.020,.012,.006]
def rw_(a): return np.interp(np.abs(a),AN,RW)+np.interp(a,_A,_LO)
def rr_(a): return np.interp(np.abs(a),AN,RR)+np.interp(a,_A,_HI)
def corner(ang,z):
    """the two front corners: fuller above the bore, rounder below it than the drawing [M silhouettes: right corner in 05, left corner in 09]"""
    a=np.abs(ang);return np.interp(z,[1.76,1.80,1.86,1.92,1.96,2.02,2.08,2.14,2.20,2.30,2.42],[-.078,-.078,-.055,-.034,-.026,0,.022,.036,.040,.022,0])*np.exp(-((a-.46)/np.where(a<.46,.13,.22))**2)
def plan_r(ang,z):
    """radius of the outer wall at angle and height (above the mould line)"""
    a=np.abs(ang);t=np.clip((z-ZK)/(ZR-ZK),-1,1.4);t=.5*(t+np.sqrt(t*t+.0064))-.04*np.exp(-np.maximum(t,0)*4);t=np.maximum(t,0);return rw_(ang)*(1-t)+rr_(ang)*t+corner(ang,z)
def fold_z(a2):
    """height of the mould line over the angle: S.TURRET_FOLD_Z, a little higher at the sides and the rear, wandering"""
    return PZ+.0045*np.sin(a2*5+.7)+.003*np.sin(a2*13+2)+.0018*np.sin(a2*41)+np.interp(a2,[-3.2,-2.2,-1.2,0,1.0,1.9,2.6,3.2],[.014,.010,.007,0,0,0,.014,.014])
def poly_sd(P,V,Z):
    """signed distance of a closed polygon (v,z)"""
    P=np.array(P,float);d=np.full(np.broadcast(V,Z).shape,9.);ins=np.zeros(d.shape,bool)
    for (a,b),(c,e) in zip(P,np.roll(P,-1,0)):
        L=(c-a)**2+(e-b)**2+1e-12;t=np.clip(((V-a)*(c-a)+(Z-b)*(e-b))/L,0,1);d=np.minimum(d,np.hypot(V-a-t*(c-a),Z-b-t*(e-b)));cr=((b>Z)!=(e>Z))&(V<(c-a)*(Z-b)/((e-b)+1e-12)+a);ins^=cr
    return np.where(ins,-d,d).astype(f4)
def wall_t(aa):
    """thickness of the wall over the angle from the front"""
    return np.interp(aa,[0,.45,.75,1.25,2.3,2.75,3.15],[.090,.090,.080,.075,.068,.053,.052])
def nose_poly(top=False):
    P=np.array(NOSE);s=np.r_[0,np.cumsum(np.hypot(*np.diff(P,axis=0).T))];t=np.linspace(0,s[-1],80);Q=np.stack([PchipInterpolator(s,P[:,0])(t),PchipInterpolator(s,P[:,1])(t)],1);return [(-4,1.45),(.960,1.45)]+[tuple(q) for q in Q]+([(.585,2.62),(-4,2.62)] if top else [(.30,ZR+.004),(-4,ZR+.004)])          # top: for the hollow, which is open up to the roof plate
MW=.3615;OW=.370;OXC=.010;MR=.318      # half width of the moving mask, of the opening between the cheeks, their middle (x), radius of the mask [M 05, 09, 11; drawing .368]
def shell(h):
    ax=[np.arange(a,b,h) for a,b in((-1.045,1.045),(-1.525,1.31),(1.620,2.492))];X,V,Z=[a.astype(f4) for a in np.meshgrid(*ax,indexing='ij',sparse=True)];sh=tuple(len(a) for a in ax);print('grid',sh,flush=True)
    ang2=np.arctan2(X[:,:,0],V[:,:,0]-C0);rho=np.hypot(X[:,:,0],V[:,:,0]-C0)
    # wall: radial distance times the slope of the wall in plan and in height
    zz=ax[2];rw=rw_(ang2);rr=rr_(ang2);g=np.gradient(RW,AN)/RW;cp=1/np.sqrt(1+np.interp(np.abs(ang2),AN,g)**2)
    t=np.clip((zz-ZK)/(ZR-ZK),-1,1.4);t=np.maximum(.5*(t+np.sqrt(t*t+.0064))-.04*np.exp(-np.maximum(t,0)*4),0)
    low=np.clip((PZ-zz)/(PZ-ZB),0,1);sl=(rw-rr)/(ZR-ZK)
    swell=.020*np.exp(-((ang2-2.02)/.26)**2)                                        # the wall swells under the cupola, left only
    wall=np.empty(sh,f4)
    for k,z in enumerate(zz):
        tt=t[k];cz=1/np.sqrt(1+(sl*(1 if z>ZK else 0))**2);R=rw*(1-tt)+rr*tt+corner(ang2,z)-.020*low[k]**1.5+swell*np.clip((z-2.18)/.2,0,1);wall[:,:,k]=(rho-R)*cp*cz
    nose=poly_sd(nose_poly(),V[0,:,0][:,None],Z[0,0,:][None,:])[None];nose=nose+(.012*np.clip((-X-.42)/.20,0,1)).astype(f4)          # right cheek 12 mm further back [M 05]
    # skin: long hand-made waves, lumps, worm-like wrinkles of the sand mould
    w1,w2=nz(sh,h,.38,1,.0030),nz(sh,h,.10,2,.0010);r1=nz(sh,h,.019,3,1.);r2=nz(sh,h,.0125,4,1.);patch=np.clip(nz(sh,h,.22,5,1.)*.5+.75,.25,1.5);skin=w1+w2+patch*(-np.clip(.30-np.abs(r1),0,.30)*.0066+np.clip(r2,-.4,1.2)*.00050+.0003)
    body=rmax(wall,nose,.060);body=rmax(body,ZB+.016*nz(sh,h,.25,9,.25)-Z,.075)
    top=Z-(ZR-.0005);body=rmax(body,top,.022)                                         # rounded shoulder round the roof plate
    col=np.maximum(np.sqrt(X**2+V**2)-S.TURRET_COLLAR_R,np.maximum(S.TURRET_Z0-Z,Z-1.88));cv=np.where((V<.2),0,.0)
    body=smin(body,col+cv,.062);body=smax(body,(V-.985)+0*Z,.03) if 0 else body
    # facet of the traverse motor's housing on the left, just above the mould line
    xw=np.interp(V[0,:,0],[-.2,.058,.610,1.0],[1.0,.975,.800,.655]).astype(f4)[None,:,None];cosw=.948
    q1=np.maximum(np.abs(V-.435)-.122,0);q2=np.maximum(np.abs(Z-1.940)-.110,0);fb=rmax((X-xw-.008)*cosw,(np.sqrt(q1**2+q2**2)-.065).astype(f4),.030);fb=np.maximum(fb,.70-X);body=smin(body,fb+.016,.050)          # hardly to be seen on 340, only in the grazing light of photo 08
    # mould line: coarse proud ridge, a second faint one on the cheeks
    a2=ang2[:,:,None].astype(f4);zl=fold_z(a2).astype(f4)
    hr=.0064*(1+.22*np.sin(a2*23+1)+.25*np.sin(a2*57)+.18*np.sin(a2*131));hr=np.maximum(hr,.0036);surf=body;ridge=(np.sqrt(((Z-zl)/.0060)**2+(surf/(hr*.72))**2)-1)*.0035;keep=np.clip((1.30-V)/.05,0,1)*np.clip((np.abs(X)-.30)/.02,0,1)*np.ones(V.shape)
    skin=skin*np.clip(np.abs(Z-zl)/.012,.3,1)
    d=body-skin;d=smin(d,np.where(keep>0,ridge,1).astype(f4),.004)
    lip=.0055*np.clip((zl-Z)/.008,0,1)*np.clip((Z-zl+.10)/.09,0,1);d=d+lip.astype(f4)                               # the lower half is set back a little
    zc=np.interp(X,[-.8,-.45,.45,.8],[2.078,2.074,2.064,2.068]).astype(f4);rc=(np.sqrt(((Z-zc)/.0055)**2+(surf/.0028)**2)-1)*.0025;d=smin(d,np.where((V>.92)&(np.abs(X)>.37),rc,1).astype(f4),.003)
    # fins and cracks standing on and under the mould line
    r_=rng0(8);al=[r_.uniform(1.35,2.75) for _ in range(17)]+[r_.uniform(-2.9,-1.2) for _ in range(9)]+[2.55,2.62,2.70,2.42,2.32]
    for i,a in enumerate(al):
        up=i%3==0 or i>25;z0=PZ+(r_.uniform(.004,.02) if up else -r_.uniform(.010,.02));z1=z0+(r_.uniform(.03,.07) if up else -r_.uniform(.03,.085));w=r_.uniform(.0035,.0060);hh=r_.uniform(.0025,.0060);i0=np.argmin(np.abs(((ang2-a+np.pi)%(2*np.pi)-np.pi))+np.abs(surf[:,:,np.argmin(abs(zz-(z0+z1)/2))])*3);ix,iv=np.unravel_index(i0,ang2.shape);b=int(.10/h);sx=slice(max(0,ix-b),ix+b);sv=slice(max(0,iv-b),iv+b)
        da=((ang2[sx,sv]-a+np.pi)%(2*np.pi)-np.pi)*rho[sx,sv];da=da[:,:,None]+.006*np.sin((Z-z0)*70+i)+(Z-z0)*r_.uniform(-.25,.25);tz=np.maximum(np.abs(Z-(z0+z1)/2)-abs(z1-z0)/2,0);f=(np.sqrt((da/w)**2+(tz/.006)**2+(surf[sx,sv]/hh)**2)-1)*.003;d[sx,sv]=smin(d[sx,sv],f.astype(f4),.004)
    for i,(sg,v0) in enumerate([(1,v) for v in(.335,.270,.205,.140,.062,-.010,-.090)]+[(-1,v) for v in(.395,.327,.260,.195,.130,.065)]):          # row of upright beads under the mould line [M 05, 11, 09; the same on outside/26]
        sx=slice(int(np.searchsorted(ax[0],.80)),None) if sg>0 else slice(0,int(np.searchsorted(ax[0],-.80)));iv=int(np.argmin(np.abs(ax[1]-v0)));b=int(.05/h);sv=slice(iv-b,iv+b);r_=rng0(80+i);l=r_.uniform(.028,.050);zm=1.790+r_.uniform(-.012,.012)
        dv=V[:,sv]-v0+.004*np.sin(Z*90+i)+(Z-zm)*r_.uniform(-.12,.12);tz=np.maximum(np.abs(Z-zm)-l,0);hh=.0045*(1+.55*np.sin(Z*2*np.pi/.023+i*2));f=(np.sqrt((dv/.0058)**2+(tz/.008)**2+(surf[sx,sv]/hh)**2)-1)*.0035;d[sx,sv]=smin(d[sx,sv],f.astype(f4),.004)
    # gate stumps broken off: one big one low at the left rear corner, two flat ones
    for a,z,r,hh,sd in((2.23,1.838,.052,.014,1),(-2.50,1.845,.036,.008,2),(1.75,1.830,.030,.007,3)):
        i0=np.argmin(np.abs(ang2-a)+np.abs(surf[:,:,np.argmin(abs(zz-z))])*3);ix,iv=np.unravel_index(i0,ang2.shape);c=(ax[0][ix],ax[1][iv]);b=int(.14/h);sx=slice(max(0,ix-b),ix+b);sv=slice(max(0,iv-b),iv+b);sub=d[sx,sv].shape
        q=np.sqrt((X[sx]-c[0])**2+(V[:,sv]-c[1])**2+(Z-z)**2);f=np.maximum(surf[sx,sv]-hh-nz(sub,h,.016,60+sd,.0032),(q-r-nz(sub,h,.03,70+sd,.006))*.9);d[sx,sv]=smin(d[sx,sv],f.astype(f4),.004)
    # ---- inside: wall 75 mm at the sides, 90 mm in front, 52 mm at the rear
    aa=np.abs(ang2);T=wall_t(aa).astype(f4)[:,:,None]
    nosei=poly_sd(nose_poly(True),V[0,:,0][:,None],Z[0,0,:][None,:])[None]
    inn=rmax(rmax(wall+T,nosei+.085,.05),np.maximum(ZB+.048-Z,-1),.045);inn=np.minimum(inn,np.maximum(np.sqrt(X**2+V**2)-.850,Z-1.86));inn=np.maximum(inn,Z-(ZR-S.T_TURRET_ROOF+.012))
    # seat of the roof plate: the plate lies in the casting, 16 mm inside its edge
    rs=rr_(ang2)-.017+swell*.8;ro=((rho-rs)*cp).astype(f4)[:,:,None];ro=np.maximum(ro,V-(S.TURRET_ROOF_FRONT_V-.012));seat=np.maximum(ro,ZR-S.T_TURRET_ROOF-.002-Z);d=smax(d,-np.minimum(inn,seat),.004)
    # ---- front opening for the mantlet, open at the top under its cover plate
    tw=np.degrees(np.arctan2(Z-S.GUN_Z,np.maximum(V-S.TRUNNION_V,.02)));op=np.minimum(rmax(np.abs(X-OXC)-OW,np.maximum(1.80-Z,.690-V),.020),np.maximum(np.abs(X-OXC)-OW,np.maximum(.60-V,S.TURRET_COLLAR_R+.004-np.sqrt(X**2+V**2)))).astype(f4);d=smax(d,-op,.014)
    rim=np.abs(np.abs(X-OXC)-OW-.013+.004*np.sin(Z*61)*np.sin(Z*23+1));d=smin(d,((np.sqrt((rim/.011)**2+(surf/.0045)**2)-1)*.0045+np.where((V>.98)&(Z>1.80),0,1)).astype(f4),.005)          # the cheeks end in a small raised lip
    # holes: pistol ports, right-hand vision slit
    pv,pz=PORT
    for s in(1,-1):
        r=np.sqrt((V-pv)**2+(Z-pz)**2);d=np.maximum(d,-np.maximum(r-.0275,.60-s*X))
    lp=np.hypot(np.maximum(np.abs(V-SLIT[0])-SLIT[2]/2,0),np.maximum(np.abs(Z-SLIT[1]+.003)-.006,0));f=(np.sqrt(((lp-.0085)/.0075)**2+(surf/.0045)**2)-1)*.0045+np.where(X<-.5,0,1);d=smin(d,f.astype(f4),.004)
    r=np.maximum(np.abs(V-SLIT[0])-SLIT[2]/2,np.abs(Z-SLIT[1]+.0*V)-.0065);d=np.maximum(d,-np.maximum(r,.60+X))
    save('shell',d,(ax[0][0],ax[1][0],ax[2][0]),h)
PORT=S.PORT_C                             # v, z of the round pistol ports
SLIT=(.179,2.148,.105)                     # v, z, length of the slit in the right wall [M]
def cupola(h):
    """cast body of the commander's cupola: round-shouldered cylinder, five slits with raised lips. Origin: cupola centre, z absolute"""
    R=S.CUPOLA_R;zt=S.CUPOLA_TOP_Z-.030;ax=[np.arange(-.43,.43,h),np.arange(-.43,.43,h),np.arange(ZR-.026,zt+.012,h)];X,V,Z=[a.astype(f4) for a in np.meshgrid(*ax,indexing='ij',sparse=True)];sh=tuple(len(a) for a in ax);rad=np.sqrt(X**2+V**2);an=np.arctan2(X,V)
    w=nz(sh,h,.16,31,.0014)+nz(sh,h,.045,32,.0006)+np.clip(.5-np.abs(nz(sh,h,.016,33,1.)),0,.5)*.0014
    out=rmax(rad-R+.012*np.clip((Z-ZR)/(zt-ZR),0,1),Z-zt,.034)-w*np.clip((zt+.002-Z)/.02,.2,1)
    lipz=ZR+.040;zs=ZR+.047
    for k in range(5):
        a=np.radians(SLA+72*k);u=X*np.cos(a)-V*np.sin(a);q=X*np.sin(a)+V*np.cos(a)
        lp=np.sqrt(np.maximum(np.abs(u)-.082,0)**2+np.maximum(np.abs(Z-zs)-.002,0)**2);f=np.maximum(np.sqrt((lp-.0165)**2+((rad-R+.004)*.9)**2)-.0095-nz(sh,h,.02,40+k,.0010),.05-q);out=smin(out,f,.008)
    d=out;inn=np.maximum(rad-S_RI,-1.);d=smax(d,-inn,.004);d=smax(d,ZR-.020-Z,.001)
    for k in range(5):
        a=np.radians(SLA+72*k);u=X*np.cos(a)-V*np.sin(a);q=X*np.sin(a)+V*np.cos(a);sl=np.maximum(np.abs(u)-.078-.0*q,np.abs(Z-zs)-(.0050+.0*q));d=np.maximum(d,-np.maximum(sl,.22-q))
        pk=np.maximum(np.maximum(np.abs(u)-.088,np.abs(Z-zs)-.026),np.maximum(.20-q,q-(R-.052)));d=np.maximum(d,-pk)                    # pocket for the glass block behind the slit
    save('cupola',d,(ax[0][0],ax[1][0],ax[2][0]),h)
SLA=44.;S_RI=.318                      # first slit (deg from the front towards the left), inner radius of the body
def mantlet(h):
    """moving mask: cylinder shield round the trunnion with the long cast sleeve. x absolute, v and z from the gun axis at the trunnion"""
    ax=[np.arange(a,b,h) for a,b in((-.460,.460),(-.02,.665),(-.352,.352))];X,V,Z=[a.astype(f4) for a in np.meshgrid(*ax,indexing='ij',sparse=True)];sh=tuple(len(a) for a in ax);GX=S.GUN_X
    rx=np.sqrt(V**2+Z**2);th=np.arctan2(Z,V);rad=np.sqrt((X-GX)**2+Z**2);hw=MW
    side=np.abs(X-OXC)-hw;arc=rx-MR;d=rmax(arc,side,.012)
    wing=rmax(rx-MR-.017,np.maximum(np.abs(Z-.020)-.090,.12-V),.010);wing=rmax(wing,np.abs(X-OXC)-(hw-.030),.012);d=smin(d,wing,.010)          # proud band on both sides of the sleeve, sharp lower edge [M 05, 09, outside/26]
    # sleeve: thick at the root, straight, rolled mouth
    sl=lathe_sd(rad,V,[(.10,.222),(.24,.216),(.30,.204),(.36,.190),(.44,.178),(.53,.171),(.585,.167),(.615,.159),(.633,.147),(.643,.131),(.6465,.112)]);d=smin(d,sl,.055)
    # shoulders that carry the four bolts beside the sleeve
    for bx,bz in BOLTS:
        r=np.sqrt((X-bx)**2+(Z-bz)**2);d=smin(d,np.maximum(np.maximum(r-.030,V-.338),.20-V),.022)
    r=np.sqrt((V-.512)**2+(Z-.006)**2);d=smin(d,np.maximum(np.maximum(r-.017,GX-X),rad-.177),.008);d=smax(d,-np.maximum(np.maximum(np.abs(r-.0125)-.0018,GX-X),.1745-rad),.002)          # plug in the left flank of the sleeve [M 11]
    for sg in(1,-1): q=np.sqrt(((X*sg-.215+.35*(Z+.205))/.010)**2+((Z+.205)/.034)**2+((rx-MR)/.006)**2);d=smin(d,((q-1)*.006).astype(f4),.004)                                   # founder's mark low on the mask [M 05, outside/26]
    n=nz(sh,h,.17,51,.0016)+nz(sh,h,.05,52,.0007)+np.clip(.5-np.abs(nz(sh,h,.018,53,1.)),0,.5)*.0017;d=d-n
    for bx,bz in BOLTS:
        r=np.sqrt((X-bx)**2+(Z-bz)**2);d=smax(d,-np.maximum(r-.0235,.330-V),.004)
    # two shallow scars of the mould boxes on the sleeve's flanks
    d=smin(d,(np.sqrt((Z/.0050)**2+((rad-sl_r(V))/.0012)**2)-1)*.0012+np.where((V>.38)&(V<.62)&(X>GX),0,1.),.002)
    # hollow behind, bore for the barrel, sight and coax openings
    inn=np.maximum(rx-.232,np.abs(X-OXC)-(hw-.045));d=smax(d,-inn,.004);d=smax(d,(-np.sin(np.radians(74))*V-np.cos(np.radians(74))*Z).astype(f4),.012) if 0 else smax(d,(-(V*np.cos(np.radians(16))+Z*np.sin(np.radians(16)))).astype(f4),.012);d=smax(d,(-(V*np.cos(np.radians(22))-Z*np.sin(np.radians(22)))).astype(f4),.012)
    d=smax(d,-(rad-BORE_R),.004)
    r=np.sqrt((X-COAX[0])**2+(Z-COAX[1])**2);d=smax(d,-(r-np.interp(V,[.0,.29,.31,.37],[.0165,.0165,.0165,.030]).astype(f4)),.002)
    r=np.sqrt((X-SIGHT[0])**2+(Z-SIGHT[1])**2);d=smax(d,-(r-np.interp(V,[.0,.27,.285,.36],[.0200,.0200,.0215,.034]).astype(f4)),.002)
    save('mantlet',d,(ax[0][0],ax[1][0],ax[2][0]),h)
sl_r=lambda V:np.interp(V,[.36,.44,.53,.585,.62],[.190,.178,.171,.167,.157]).astype(f4)
BORE_R=.1015;COAX=(-.316,-.010);SIGHT=(.334,-.002);BOLTS=[(S.GUN_X+.170,-.137),(S.GUN_X-.166,-.137),(S.GUN_X+.166,.124),(S.GUN_X-.170,.124)]
def save(k,vol,lo,h):
    import bpy,bmesh
    v,f,_,_=marching_cubes(vol,0,spacing=(h,)*3);v=v+np.array(lo);n0=len(f);me=bpy.data.meshes.new('m');me.from_pydata(v.tolist(),[],f.tolist());o=bpy.data.objects.new('m',me);bpy.context.scene.collection.objects.link(o);del vol
    from scipy.sparse import coo_matrix;from scipy.sparse.csgraph import connected_components
    c=connected_components(coo_matrix((np.ones(len(f)*2),(np.r_[f[:,0],f[:,1]],np.r_[f[:,1],f[:,2]])),shape=(len(v),)*2),False)[1];big=np.bincount(c).argmax();bm=bmesh.new();bm.from_mesh(me);bm.verts.ensure_lookup_table();bad=np.where(c!=big)[0]
    if len(bad): bmesh.ops.delete(bm,geom=[bm.verts[i] for i in bad],context='VERTS')
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    if TT<n0:
        m=o.modifiers.new('d','DECIMATE');m.ratio=TT/n0
        with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier='d')
    me=o.data;me.calc_loop_triangles();a=np.zeros(len(me.vertices)*3,f4);me.vertices.foreach_get('co',a);b=np.zeros(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',b)
    np.savez_compressed(f'full/turret_npz/{k}{SFX}.npz',v=a.reshape(-1,3),f=b.reshape(-1,3));print(k,'tris',n0,'->',len(b)//3,flush=True)
if __name__=='__main__':
    k=sys.argv[1];D=dict(shell=(.0060,385000),cupola=(.0036,70000),mantlet=(.0036,90000))[k];H=float(sys.argv[2]) if len(sys.argv)>2 else D[0];TT=int(sys.argv[3]) if len(sys.argv)>3 else D[1];SFX=sys.argv[4] if len(sys.argv)>4 else '';t0=time.time();dict(shell=shell,cupola=cupola,mantlet=mantlet)[k](H);print('sdf',k,round(time.time()-t0,1),'s')
