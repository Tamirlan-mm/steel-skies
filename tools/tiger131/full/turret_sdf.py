"""Generates the two gun castings of full/turret.py (mantlet, muzzle brake) -> full/turret_npz/*.npz  (v = x left, F forward, z up).
usage: venv/bin/python full/turret_sdf.py <m|b|w|r|f> <voxel size> <target triangles>  (mantlet, brake, bent wall, roof plate).  All v are ahead of the turret axis, dz from the gun axis."""
import sys,os,time,types
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT)
src=open('sdf.py').read().split('\nAZ=')[0];m_=types.ModuleType('s0');exec(src,m_.__dict__);globals().update({k:v for k,v in m_.__dict__.items() if not k.startswith('__')})
from scipy.ndimage import zoom
TF,GZ=.282,2.215
rng0=np.random.default_rng
def nz(shape,h,scale,seed,amp):
    n=[max(4,int(np.ceil(s*h/scale))+3) for s in shape];a=rng0(seed).standard_normal(n).astype(np.float32);z=zoom(a,[(s+2)/k for s,k in zip(shape,n)],order=3,grid_mode=True,mode='nearest')
    return amp*z[:shape[0],:shape[1],:shape[2]]
def mantlet(h):
    ax,(X,V,Z)=grid((-.80,1.20,-.30),(.90,2.44,.30),h);rad=np.sqrt(X**2+Z**2);ang=np.arctan2(Z,X);sh=(len(ax[0]),len(ax[1]),len(ax[2]))
    # --- plate: x -.735..+.845, z +-.275; front 1.427 at the left sights, 1.445 on the coax side
    xc,hx=.055,.790;vf=np.interp(X,[-.735,-.45,.30,.845],[1.436,1.440,1.424,1.422]).astype(np.float32)
    zf=.55+.45*np.clip((Z+.22)/.36,0,1);vf=vf+.0165*np.clip((-X-.590)/.034,0,1)*zf+.0155*np.clip((X-.690)/.036,0,1)*(.45+.55*zf)      # both ends stand proud, with a sloped facet 4 cm wide that dies away downwards
    q0,q1=np.abs(X-xc)-(hx-.030),np.abs(Z)-(.275-.030);r2=np.sqrt(np.maximum(q0,0)**2+np.maximum(q1,0)**2)+np.minimum(np.maximum(q0,q1),0)-.030
    th=(vf-1.362)/2;a,b=r2+.0075,np.abs(V-(vf-th))-(th-.0075);d=np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-.0075
    # inner block that fills the front opening, with a round nose above and below
    core=np.maximum(np.maximum(np.abs(X-.05)-.600,np.abs(Z+.002)-.136),np.maximum(1.215-V,V-1.38));d=smin(d,core+.0*V,.010)
    d=smin(d,box(X,V,Z,(.789,1.3905,-.003),(.056,.0290,.272),.005),.010)          # the left end also hangs 6 mm lower
    # --- swelling round the gun: cone, ridge r .345 left / .33 right, second soft shoulder at r .43
    vt=1.514;k=np.where(X<0,(rad-.331)*.74+(V-vt)*.67,(rad-.345)*.80+(V-vt)*.60);k=k+.0016*np.clip((rad-.3535)/.0025,0,1);k2=(rad-.425)*.35+(V-1.452)*.94
    bul=smax(k,V-vt,.0018);bul=smin(bul,smax(k2,V-1.450,.010),.012)
    ledge=np.interp(X,[-.40,-.30,.30,.40],[-.262,-.228,-.228,-.262]).astype(np.float32);bul=smax(bul,np.maximum(1.385-V,(ledge-Z)*.9),.004);d=smin(d,bul,.010)
    d=smax(d,Z-.275,.006);d=smax(d,-.275-Z,.010)
    # flange: disc r .272, cut flat above and below; a thin step on its lower edge
    fl=smax(smax(rad-.272,V-1.532,.0025),np.abs(Z)-.2215,.003);d=smin(d,np.maximum(fl,1.42-V),.0015)
    gro=np.maximum(np.maximum(np.abs(rad-.2742)-.0013,1.5125-V),np.maximum(V-1.56,np.abs(Z)-.2215));d=smax(d,-gro,.001)
    d=smin(d,box(X,V,Z,(0,1.500,-.2235),(.165,.0215,.0035),.0015),.001)
    # weld, collar, straight sleeve, bevelled mouth
    sl=lathe_sd(rad,V,[(1.44,.176),(1.598,.176),(1.640,.1755),(1.668,.1745),(1.684,.169),(1.700,.160),(1.716,.1565),(1.74,.1558),(2.2865,.1553),(2.2866,.119)]);d=smin(d,sl,.006)
    wb=.0128*(1+.13*np.sin(ang*5+1)+.09*np.sin(ang*11))
    d=smin(d,np.maximum(np.maximum((np.maximum(rad-.1745,0)*.80+np.maximum(V-1.5315,0)*.60-.0165*(wb/.0128))*.92,1.50-V),.165-rad),.0022)      # body of the fillet weld; turret.py lays its scales on top
    # flange chewed by hits, left side only
    m=np.clip((rad-.206)/.006,0,1)*np.clip((.2715-rad)/.004,0,1)*np.clip((ang+.95)/.12,0,1)*np.clip((.78-ang)/.15,0,1)*np.clip((V-1.505)/.008,0,1)
    c=nz(sh,h,.0088,21,1.);c2=nz(sh,h,.024,22,1.);d=d+m*(np.clip(.9*c+.6*c2-.10,0,1.7)*.0078-np.clip(-c-.5,0,1)*.0040)
    # --- cast skin: long waves, lumps, sand; worst on the left between the ridge and the pad and low down (photo 01/12)
    n1,n2,n3=nz(sh,h,.17,1,.0010),nz(sh,h,.045,2,.00036),nz(sh,h,.012,3,.00044);n4=nz(sh,h,.024,8,1.)
    wing=np.clip((1.62-V)/.06,.12,1);left=np.clip((X-.33)/.05,0,1)*np.clip((.72-X)/.03,0,1);d=d+(n1+n2*(1+.5*left)+n3*(1+.8*left))*wing
    pm=left*np.clip((.10-Z)/.12,.15,1);d=d+pm*np.clip(n4-.70,0,1.4)*.0007+np.clip((X-.20)/.1,0,1)*np.exp(-((rad-.47)/.075)**2)*np.clip((1.50-V)/.03,0,1)*(nz(sh,h,.0085,18,.00050)+np.clip(nz(sh,h,.012,19,1.)-1.1,0,1.5)*.0007);flatw=np.clip((np.abs(X)-.44)/.05,0,1)*np.clip((1.47-V)/.03,0,1);d=d+flatw*np.clip(nz(sh,h,.028,14,1.)-1.25,0,1.2)*.0012+flatw*np.clip(-nz(sh,h,.034,15,1.)-1.35,0,1.)*-.0008
    fr=np.clip((V-1.36)/.03,0,1)*np.clip((1.56-V)/.02,0,1);right=np.clip((-.33-X)/.05,0,1);d=d+right*fr*np.clip(nz(sh,h,.030,12,1.)-.9,0,1.2)*.0013
    # shallow shell gouges above the sights and below them, shoulders of the lifted metal
    def scratch(d,p,q,w,dep):
        p,q=np.array(p),np.array(q);L=((q-p)**2).sum();t=np.clip(((X-p[0])*(q[0]-p[0])+(Z-p[1])*(q[1]-p[1]))/L,0,1);r=np.sqrt((X-p[0]-t*(q[0]-p[0]))**2+(Z-p[1]-t*(q[1]-p[1]))**2)
        return d+fr*dep*np.clip(1-r/w,0,1)*(.6+.4*np.sin(t*9))
    r_=rng0(4)
    for p,q,w,dep in [((.46,.035),(.55,.030),.006,.002),((.43,.02),(.49,.012),.007,.0024),((.52,-.10),(.66,-.112),.010,.0030),((.50,-.03),(.51,-.14),.012,.0016),((.40,.16),(.44,.045),.008,.0016),((-.50,.02),(-.505,-.10),.005,.0016),((-.40,-.08),(-.43,-.19),.012,.0014),((.62,-.20),(.70,-.17),.007,.0018),((-.62,.12),(-.58,-.02),.005,.0012)]: d=scratch(d,p,q,w,dep)
    for _ in range(46):
        x,z=r_.uniform(-.70,.82),r_.uniform(-.24,.24)
        if abs(x)<.30: continue
        a=r_.uniform(0,3.2);l=r_.uniform(.01,.05);d=scratch(d,(x,z),(x+l*np.cos(a),z+l*np.sin(a)),r_.uniform(.003,.008),r_.uniform(.0008,.0026))
    # nibbled top edge of plate and swelling
    for _ in range(74):
        x=r_.uniform(-.72,.83);w=r_.uniform(.004,.025);zt=.2765;v0=(1.436 if abs(x)>.24 else 1.512)+r_.uniform(-.012,.004);dp=r_.uniform(.004,.012)
        d=np.maximum(d,-(np.sqrt(((X-x)/w)**2+((Z-zt)/dp)**2+((V-v0)/r_.uniform(.012,.030))**2)-1)*.004)
    d=np.maximum(d,-((np.sqrt(((X-.857)/.034)**2+((V-1.404-.10*(Z-.002))/(.0265-.20*np.clip(Z-.002,-.05,.06)))**2+((Z-.002)/.050)**2)-1)*.020+nz(sh,h,.016,55,.0025)))          # lump shot out of the left edge (01/10), nearly a hand long
    d=np.maximum(d,1.3615+.012*np.clip((Z+.06)/.10,0,1)-V-np.where(X>.715,0,1))                      # back of the left end cut away: clear of the cheek at full elevation
    # coax: funnel in the plain plate
    r=np.sqrt((X+.453)**2+(Z-.070)**2);d=smax(d,-np.maximum(np.maximum(r-(.0190+np.clip(V-1.395,0,.12)*.64),1.395-V),V-1.50),.0025);d=smax(d,-np.maximum(np.maximum(r-.0190,1.19-V),V-1.50),.002)
    for x in(.440,.522):
        r=np.sqrt((X-x)**2+(Z-.068)**2);d=smax(d,-np.maximum(r-.0172,V-1.50),.0018)
    # shot craters: under the flange, and one in the weld; two long scoops and small nicks on the sleeve's belly
    for cx,cv,cz,cr in((.040,1.520,-.222,.027),(.062,1.505,-.240,.020),(.022,1.525,-.206,.016),(.004,1.585,-.196,.013)):
        k=np.sqrt((X-cx)**2+(Z-cz)**2+((V-cv)*.8)**2)-cr;d=smax(d,-(k+nz(sh,h,.012,int(cx*1000)+5,.0045)),.003)
    for v0,a0,lv,wv,tw in((2.137,-1.735,.044,.0135,.16),(1.954,-1.665,.054,.0125,.17)):
        u=(V-v0);t=rad*((ang-a0)+u*tw/.156*-1);k=(np.sqrt((t/wv)**2+(u/lv)**2+((rad-.1572)/.0085)**2)-1)*.006;d=smax(d,-(k+nz(sh,h,.010,int(v0*100),.0011)),.0012)
    for v0,a0,lv,wv,dp in((2.13,-1.18,.010,.005,.0035),(2.10,-1.13,.012,.004,.003),(2.02,-1.05,.024,.012,.0022),(1.87,-1.55,.010,.004,.0025),(2.25,.95,.0035,.0045,.004),(2.262,.90,.0035,.0045,.004),(2.262,2.25,.004,.0045,.004),(1.90,.1,.03,.003,.0012),(1.80,-.7,.02,.004,.0012)):
        k=(np.sqrt((rad*(ang-a0)/wv)**2+((V-v0)/lv)**2+((rad-.1558)/dp)**2)-1)*dp;d=smax(d,-k,.001)
    d=smax(d,-np.maximum(rad-.1178,1.20-V),.004)
    save('m',d,(ax[0][0],ax[1][0]+TF,ax[2][0]+GZ),h)
def brake(h):
    ax,(X,V,Z)=grid((-.17,4.66,-.17),(.17,5.35,.17),h);rad=np.sqrt(X**2+Z**2)
    p=[(4.690,.060),(4.692,.0690),(4.698,.0708),(4.7485,.0752),(4.7500,.0728),(4.7530,.0728),(4.7545,.0752),(4.800,.0760),(4.840,.0785),(4.870,.0830),(4.900,.0905),(4.930,.1015),(4.960,.1160),(4.985,.1285),(5.003,.1365),(5.017,.1405),(5.030,.1420),(5.043,.1413),(5.055,.1382),(5.068,.1318),(5.080,.1250),(5.093,.1205),(5.108,.1188),(5.14,.1188),(5.22,.1205),(5.248,.1202),(5.266,.1170),(5.282,.1105),(5.297,.1000),(5.308,.0880),(5.316,.0735),(5.320,.0600)]
    d=lathe_sd(rad,V,p)
    ins=np.maximum(rad-np.interp(V,[4.90,5.02,5.055],[.050,.108,.104]).astype(np.float32),np.maximum(4.905-V,V-5.056));d=smax(d,-ins,.007)
    ins=np.maximum(rad-.0995,np.maximum(5.098-V,V-5.262));d=smax(d,-ins,.012)
    hw=np.interp(V,[4.893,5.022],[.030,.0655]).astype(np.float32);win=smax(np.maximum(4.893-V,V-5.022),np.abs(Z)-hw,.012);d=smax(d,-np.maximum(win,.040-np.abs(X)),.006)
    win=smax(np.maximum(5.105-V,V-5.2585),np.abs(Z)-.0600,.018);d=smax(d,-np.maximum(win,.040-np.abs(X)),.006)
    d=smax(d,-(rad-np.interp(V,[4.6,5.262,5.2621,5.290,5.2901,5.33],[.0500,.0500,.0520,.0520,.0538,.0545]).astype(np.float32)),.0022)      # bore with two stepped rings at the mouth
    d=smin(d,box(X,V,Z,(0,4.778,.0775),(.012,.020,.005),.003),.002);d=np.minimum(d,np.maximum(np.sqrt(X**2+(V-4.776)**2)-.0085,np.abs(Z-.0845)-.005))
    for a in(.785,2.356,3.927,5.498,.0):
        u=np.abs(X*np.cos(a)+Z*np.sin(a))-.0055;w=X*-np.sin(a)+Z*np.cos(a);d=smax(d,-np.maximum(np.maximum(u,np.abs(V-4.738)-.013),.0705-w),.0015)
    sh=(len(ax[0]),len(ax[1]),len(ax[2]));d=d+nz(sh,h,.06,9,.0005)+nz(sh,h,.02,10,.00018)
    save('b',d,(ax[0][0],ax[1][0]+TF,ax[2][0]+GZ),h)
# ---------------------------------------------------------------- the bent wall, modelled unrolled: s = way along the outside from the left front corner round the rear, z, d = out of the plate
R_,AL,AR=1.160,np.deg2rad(14.5),np.deg2rad(20);VF=1.350
LL=(VF-R_*np.sin(AL))/np.cos(AL);LA=R_*(np.pi+AL+AR);LR=(VF-R_*np.sin(AR))/np.cos(AR);ST=LL+LA+LR
def path(s):
    """outer face at s: x,v and outward normal nx,nv"""
    s=np.asarray(s,dtype=np.float64);ph=AL-np.clip(s-LL,0,LA)/R_;x,v=R_*np.cos(ph),R_*np.sin(ph);a=np.clip(LL-s,None,None);l=np.maximum(LL-s,0);r=np.maximum(s-LL-LA,0)
    return x-l*np.sin(AL)+r*np.sin(AR),v+l*np.cos(AL)+r*np.cos(AR),np.cos(ph),np.sin(ph)
sL=lambda v:(VF-v)/np.cos(AL)
sR=lambda v:ST-(VF-v)/np.cos(AR)
sA=lambda deg:LL+R_*(AL-np.deg2rad(deg))       # deg: 0 = left, -90 = rear, -180 = right
zroof=lambda v:2.647-np.maximum(v-.325,0)*np.tan(np.deg2rad(9))
EDGE=[(1.270,0.0),(1.3085,.100),(1.3190,.178),(1.3335,.261),(1.3480,.328),(1.3535,.362),(1.3560,.385),(1.3555,.405),(1.3515,.430),(1.3440,.455),(1.3310,.486),(1.3000,.568),(1.2575,.668),(1.2380,.703),(1.19,.815)]
def n2(ns,nz_,h,scale,seed,ax=1.):
    """2D noise on the unrolled plate, sd 1; ax>1 stretches it along s"""
    n=(int(ns*h/scale/ax)+4,int(nz_*h/scale)+4);a=rng0(seed).standard_normal(n).astype(np.float32);z=zoom(a,((ns+2)/n[0],(nz_+2)/n[1]),order=3,grid_mode=True,mode='nearest');return z[:ns,:nz_][:,:,None]
def seg2(S,Z,p,q):
    p,q=np.array(p),np.array(q);L=((q-p)**2).sum()+1e-12;t=np.clip(((S-p[0])*(q[0]-p[0])+(Z-p[1])*(q[1]-p[1]))/L,0,1);return np.sqrt((S-p[0]-t*(q[0]-p[0]))**2+(Z-p[1]-t*(q[1]-p[1]))**2),t*np.sqrt(L)
def pn(an,seed,k0=2,k1=16,p=.9):
    """noise round a circle, sd about 1"""
    r=rng0(seed);q=0;v=0
    for k in range(k0,k1+1): a=k**-p;q=q+a*np.cos(k*an+r.uniform(0,6.283));v+=a*a/2
    return q/np.sqrt(v)
def seam(d,S,Z,D,pts,w,hgt,seed,worn=.5):
    """old weld ground and painted over: irregular lumpy ridge along a polyline"""
    r=rng0(seed);k=0;lo=np.array(pts).min(0)-.05;hi=np.array(pts).max(0)+.05;i=(S[:,0,0]>lo[0])&(S[:,0,0]<hi[0]);j=(Z[0,:,0]>lo[1])&(Z[0,:,0]<hi[1])
    if not i.any() or not j.any(): return d
    ii,jj=np.where(i)[0],np.where(j)[0];sl=(slice(ii[0],ii[-1]+1),slice(jj[0],jj[-1]+1));Ss,Zs=S[sl[0]],Z[:,sl[1]];best=None;al=0
    for p,q in zip(pts,pts[1:]):
        a,t=seg2(Ss,Zs,p,q);t=t+k;k+=np.hypot(q[0]-p[0],q[1]-p[1])
        if best is None: best,al=a,t
        else: al=np.where(a<best,t,al);best=np.minimum(best,a)
    ph=r.uniform(0,6);wob=1+.12*np.sin(al*61+ph)+.10*np.sin(al*143+2*ph)+.10*np.sin(al*29+3*ph);hh=hgt*(.88-.22*worn+.10*np.sin(al*37+ph)+.10*np.sin(al*97)+worn*.72*np.abs(np.sin(al*330+1.2*np.sin(al*61+ph))))
    st_=n2(al.shape[0],al.shape[1],Zs[0,1,0]-Zs[0,0,0],.0095,seed+500);st2=n2(al.shape[0],al.shape[1],Zs[0,1,0]-Zs[0,0,0],.022,seed+700);hh=hh*np.clip(.90+.17*st_+.12*st2,.45,1.4);wob=wob*np.clip(1+.12*st2+.05*st_,.7,1.4)
    e=np.sqrt((best/(w/2*wob))**2+(D/np.maximum(hh,.0004))**2)-1;f=e*np.maximum(hh,.0006)*.7;d[sl]=smin(d[sl],f.astype(np.float32),.0022);return d
def wall(h):
    s_=np.arange(-.045,ST+.045,h);z_=np.arange(1.82,2.668,h);d_=np.arange(-.0915,.112,h);S,Z,D=[a.astype(np.float32) for a in np.meshgrid(s_,z_,d_,indexing='ij',sparse=True)];ns,nzz=len(s_),len(z_)
    x,v,nx,nv=path(s_);v0=v.astype(np.float32)[:,None,None];V=(v[:,None,None]+nv[:,None,None]*D).astype(np.float32)          # true v of every voxel
    zr=zroof(V);bmp=np.minimum(2.5345,2.5345-(V-1.198)*.62)+0*S;zr=np.where((V>1.178)&(V<1.262),np.maximum(zr,bmp),zr).astype(np.float32);left=S<LL+LA/2
    vm=np.interp(Z-1.832,[e[1] for e in EDGE],[e[0] for e in EDGE]).astype(np.float32)
    zb=np.interp(V,[.600,.622,.77,.9],[1.8368,1.910,1.934,1.937]).astype(np.float32)
    # face skin: rolling scale, long waves, pits, the rough fields near the hatch and low down
    g=lambda c,z,rs,rz:np.exp(-((S-c)/rs)**2-((Z-z)/rz)**2)
    face=n2(ns,nzz,h,.30,1)*.0011+n2(ns,nzz,h,.075,2,2.)*.00028+n2(ns,nzz,h,.020,3,2.5)*.00022
    rough=np.clip(.25+g(sA(-157),2.15,.30,.22)+.9*g(sA(-40),2.42,.16,.16)+.8*g(sL(.62),2.05,.35,.14)+.7*g(sR(.72),2.02,.35,.13)+.5*g(sA(-170),2.50,.25,.12),0,1.2)
    p1,p2=n2(ns,nzz,h,.011,5,2.2),n2(ns,nzz,h,.022,6,1.6);face=face-rough*(np.clip(p1-1.05,0,1)*.0013+np.clip(p2-1.3,0,1)*.0010)
    r_=rng0(11);cr=np.zeros((ns,nzz,1),np.float32)
    def gouge(a,z,l,w,ang,dep,lip=.35):
        nonlocal cr
        q=(a+l*np.cos(ang),z+l*np.sin(ang));i0,i1=np.searchsorted(s_,[min(a,q[0])-3*w,max(a,q[0])+3*w]);sl=slice(max(i0,0),i1);r,t=seg2(S[sl],Z,(a,z),q);cr[sl]+=-dep*np.exp(-(r/w)**2*1.4)+lip*dep*np.exp(-((r-1.7*w)/(.55*w))**2)
    for _ in range(95):
        a=r_.uniform(.05,ST-.05);
        gouge(a,r_.uniform(1.86,2.60),r_.uniform(0,.05)*r_.random(),r_.uniform(.0025,.008),r_.normal(0,.5),r_.uniform(.0004,.0015))
    for v_,z,l,w,an,dp in((.750,2.072,.035,.007,-.55,.0026),(.70,2.04,.035,.014,.5,.0032),(.62,2.31,.02,.006,-.8,.002),(.25,2.55,.04,.006,.1,.002)): gouge(sR(v_) if v_>.4 else sA(-170),z,l,w,an,dp)
    for v_,z,l,w,an,dp in((.98,2.30,.06,.008,2.7,.003),(.74,2.02,.05,.007,.1,.002),(.45,2.12,.06,.004,.4,.0016)): gouge(sL(v_),z,l,w,an,dp)
    f=(D-face-cr)
    d=smax(f,-.080-D,.004);nib=n2(ns,nzz,h,.018,7)*.0016+n2(ns,nzz,h,.05,8)*.0012                                  # nib: hand-cut edges
    d=smax(d,(Z-zr+.0015)*.985+nib*.22,.0030);d=smax(d,(zb-Z)*.97+nib*.6,.0035);d=smax(d,(V-vm)*.93+nib*.35,.0022)
    d=smax(d,-np.maximum(np.maximum(-.0385+0*D-(-D)*-1,zr-.0275-Z),-1),.001) if 0 else smax(d,-np.maximum(np.maximum(D+.0385,zr-.0275-Z),V-1.092),.0012)       # ledge the roof plate lies in
    # --- the two front bars go through slots in the cheeks: weld outlines (three sides show) and the bar ends, a little proud
    for sv,sg in((sR,-1),(sL,1)):
        for v0_,v1_,z0_,z1_,sd in((1.098,1.222,2.362,2.60,31),(1.142,1.256,1.90,2.064,33)):
            top=z1_>2.5;pts=[(sv(v0_),z1_ if top else z0_),(sv(v0_),(z0_ if top else z1_)+.0),(sv(v1_),z0_ if top else z1_),(sv(v1_),z1_ if top else z0_)];pts=[(a,np.clip(b,1.945,2.522)) for a,b in pts]
            d=seam(d,S,Z,D,pts,.0235,.0047,sd+(sg>0)*50+top,.80)      # upper mark open at the top, lower one open at the bottom
    # built-up strips along the lower edge (old brackets burnt off, 01/08: two runs; big: one long)
    for a,b,z0_,z1_,sd in((sR(.385),sR(.575),1.945,1.974,41),(sR(.628),sR(.768),1.947,1.972,42),(sL(.36),sL(.72),1.930,1.958,43)):
        n=6
        for k in range(3): z=z0_+(z1_-z0_)*k/2;d=seam(d,S,Z,D,[(a+(k%2)*.004,z),((a+b)/2,z+.003*np.sin(k*3+sd)),(b-(k%2)*.006,z-.001)],.0165,.0050,sd*7+k,.5)
        d=seam(d,S,Z,D,[(a,z0_),(a+.001,z1_)],.016,.0044,sd*9,.4)
    d=seam(d,S,Z,D,[(sR(.385),1.94),(sR(.383),1.86)],.017,.0040,77,.4);d=seam(d,S,Z,D,[(sL(.36),1.93),(sL(.363),1.86)],.017,.0040,78,.4)
    # --- vision ports: welded boss with a stepped round face and a slit; clear hole behind
    for c,z in((sL(.592),2.298),(sR(.458),2.299)):
        i=slice(*np.searchsorted(s_,[c-.15,c+.15]));Si=S[i];r=np.sqrt((Si-c)**2+(Z-z)**2);an=np.arctan2(Z-z,Si-c)
        prof=np.interp(r,[0,.0605,.0615,.0640,.082,.0945,.0985,.12],[.0465,.0465,.0440,.0420,.0330,.0170,-.002,-.03]).astype(np.float32)
        b=np.maximum((D-prof)*.72,-.02-D);di=smin(d[i],b,.0012);rip=.0004*np.abs(np.sin(an*31+2.6*np.sin(3*an)+1.5*np.sin(7*an)))*(.7+.3*pn(an,5))+n2(d[i].shape[0],d[i].shape[1],h,.0070,611)*.0006
        w=np.sqrt((r-.1015-.003*np.sin(an*4+1))**2+(D-.001)**2*1.25)-(.0122*np.clip(1+.17*pn(an,3,1,9)+.03*pn(an,4,10,30,.2),.55,1.5)+rip);di=smin(di,w,.006)
        q=np.sqrt(np.maximum(np.abs(Si-c)-.0565,0)**2+np.maximum(np.abs(Z-z)-.0003,0)**2)-.0038;di=np.maximum(di,-q);di=np.maximum(di,-np.maximum(r-.085,D+.012));d[i]=di
    # --- trunnion bosses
    for c,z,sg in((sL(1.180),2.215,1),(sR(1.180),2.215,-1)):
        i=slice(*np.searchsorted(s_,[c-.16,c+.16]));Si=S[i];r=np.sqrt((Si-c)**2+(Z-z)**2);an=np.arctan2(Z-z,Si-c)
        prof=np.interp(r,[0,.0215,.0225,.073,.0765,.084,.0915,.0945,.12],[.099,.099,.0480,.0470,.0455,.0375,.0230,-.002,-.03]).astype(np.float32);b=np.maximum((D-prof)*np.where(r<.030,.35,.70),-.03-D)
        hd=np.maximum(np.sqrt(np.maximum(r-.0335,0)**2+np.maximum(np.abs(D-.0885)-.0085,0)**2)-.0025,-1.);hd=np.where((r<.0335)&(np.abs(D-.0885)<.0085),np.maximum(r-.036,np.abs(D-.0885)-.011),hd)
        stem=np.maximum(r-np.interp(D,[.045,.052,.066,.078],[.030,.0245,.0225,.0255]).astype(np.float32),np.maximum(D-.085,.03-D))
        bd=np.maximum((D-np.interp(r,[0,.073,.0765,.084,.0915,.0945,.12],[.0475,.0470,.0455,.0375,.0230,-.002,-.03]).astype(np.float32))*.70,-.03-D)
        di=smin(d[i],bd,.0012);di=smin(di,smin(stem,hd,.002),.003);rip=.0004*np.abs(np.sin(an*30+2.6*np.sin(2*an)+1.5*np.sin(5*an)))*(.7+.3*pn(an,15))+n2(d[i].shape[0],d[i].shape[1],h,.0070,612)*.0006
        w=np.sqrt((r-.0985-.003*np.sin(an*3+2))**2+(D-.001)**2*1.25)-(.0122*np.clip(1+.17*pn(an,13,1,9)+.03*pn(an,14,10,30,.2),.55,1.5)+rip);di=smin(di,w,.006)
        for a in((.56,.56+np.pi) if sg<0 else (.7,.7+np.pi)):
            di=smax(di,-np.maximum(np.sqrt((Si-c-.058*np.cos(a))**2+(Z-z-.058*np.sin(a))**2)-.0062,.030-D),.0008)
        if sg>0:                                                                                       # left one was hit on top: a torn bright flat (01/10)
            k=.0395-.85*(Z-z-.070)*.9-D+.05;k=np.minimum((D*.55+(Z-z)*.835)-.083,D-.0065);di=np.where(r<.128,smax(di,k+nz((di.shape[0],nzz,len(d_)),h,.013,51,.0030),.003),di)
        d[i]=di
    # --- holes: escape hatch (round, tapered) and pistol port
    c,z=sA(-135),2.292;i=slice(*np.searchsorted(s_,[c-.33,c+.33]));Si=S[i];r=np.sqrt((Si-c)**2+(Z-z)**2);cut=r-np.where(D>-.050,.2815+D*.0,.2615-(D+.05)*-.30);ntc=np.maximum(np.maximum(np.abs(Si-c)-.062,np.abs(Z-z+.245)-.055),-.030-D);d[i]=smax(d[i],-np.minimum(cut,ntc),.003)
    c,z=sA(-45),2.229;i=slice(*np.searchsorted(s_,[c-.2,c+.2]));r=np.sqrt((S[i]-c)**2+(Z-z)**2);d[i]=smax(d[i],-(r-.110),.003)
    MP['w']=lambda q:(lambda x,v,a,b:np.stack([x+a*q[:,2],v+b*q[:,2]+TF,q[:,1]],1))(*path(q[:,0]));save('w',d,(s_[0],z_[0],d_[0]),h)
def roof(h):
    x_=np.arange(-1.15,1.15,h);q_=np.arange(-1.15,1.13,h);d_=np.arange(-.034,.012,h*.75);hz=h*.75;X,Q,D=[a.astype(np.float32) for a in np.meshgrid(x_,q_,d_,indexing='ij',sparse=True)];nx,nq=len(x_),len(q_)
    v=np.where(Q<.325,Q,.325+(Q-.325)*np.cos(np.deg2rad(9)));off=.0425
    xl=np.where(v>.2904,1.1982-.2586*v-off/np.cos(AL),np.sqrt(np.maximum((R_-off)**2-v**2,1e-6)));xr=np.where(v>.3967,1.2345-.3640*v-off/np.cos(AR),np.sqrt(np.maximum((R_-off)**2-v**2,1e-6)))
    sl=np.where(v>.29,.966,np.clip(np.sqrt(np.maximum((R_-off)**2-v**2,1e-6))/(R_-off),.15,1));out=np.where(v<.2904,np.sqrt(X**2+v**2)-(R_-off),np.maximum((X-xl)*.966,(-X-xr)*.94));out=np.maximum(out,(v-1.094)).astype(np.float32)
    face=n2(nx,nq,h,.35,61)*.0010+n2(nx,nq,h,.06,62)*.00030+n2(nx,nq,h,.018,63)*.00014;r_=rng0(64)
    for _ in range(150):
        a,b=r_.uniform(-1,1),r_.uniform(-1.05,1.05);l,t=r_.uniform(0,.07)*r_.random(),r_.uniform(0,3.14);r,_t=seg2(X,Q,(a,b),(a+l*np.cos(t),b+l*np.sin(t)));w=r_.uniform(.002,.006);dp=r_.uniform(.0004,.0016);face=face-dp*np.exp(-(r/w)**2*1.4)+.3*dp*np.exp(-((r-1.7*w)/(.55*w))**2)
    d=smax(D-face,-.025-D,.002);d=smax(d,out+n2(nx,nq,h,.03,65)*.0012,.003)
    d=smax(d,-(np.sqrt((X-.545)**2+(Q+.422)**2)-.4245),.002)
    a,b=np.abs(X+.653)-.250+.1,np.abs(Q+.098)-.175+.1;d=smax(d,-(np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-.1),.002)
    d=smax(d,-(np.sqrt((X+.550)**2+(Q+.760)**2)-.1215),.002)
    def mp(q):
        g=np.deg2rad(9);u=q[:,1];f=np.maximum(u-.325,0);v=np.minimum(u,.325)+f*np.cos(g);z=2.647-f*np.sin(g);k=(u>.325);return np.stack([q[:,0],v+k*q[:,2]*np.sin(g)+TF,z+q[:,2]*np.where(k,np.cos(g),1)],1)
    MP['r']=mp;save('r',d,(x_[0],q_[0],d_[0]),h,(h,h,hz))
def bars(h):
    """the two 100 mm bars above and below the mantlet, flame cut, chewed front top edge"""
    ax,(X,V,Z)=grid((-.87,1.08,1.925),(.95,1.27,2.552),h);sh=tuple(len(a) for a in ax);n1=nz(sh,h,.040,71,.0005);n2_=nz(sh,h,.007*2.2,72,.0003);xl=1.1982-.2586*V;xr=1.2345-.3640*V;d=None;r_=rng0(73)
    for v0,v1,z0,z1,tl,ins in((1.100,1.219,2.440,2.5365,-.045,.071),(1.146,1.252,1.9385,2.035,.03,.071)):
        c=(v0+v1)/2+(Z-(z0+z1)/2)*-tl;b=smax(np.abs(V-c)-(v1-v0)/2,np.abs(Z-(z0+z1)/2)-(z1-z0)/2,.0045);b=smax(b,np.maximum((X-xl+ins)*.967,(-X-xr+ins)*.94),.004)
        if z1>2.4:
            for _ in range(34):
                x=r_.uniform(-.79,.88);w=r_.uniform(.004,.024);dp=r_.uniform(.0015,.0045);b=np.maximum(b,-(np.sqrt(((X-x)/w)**2+((Z-z1-.001)/dp)**2+((V-1.214)/r_.uniform(.010,.030))**2)-1)*.004)
            for x,w,dp in((.30,.022,.009),(.62,.03,.006),(-.02,.03,.005)): b=np.maximum(b,-(np.sqrt(((X-x)/w)**2+((Z-z1-.001)/dp)**2+((V-1.212)/.028)**2)-1)*.005)
            for x,w,dp in((-.62,.010,.013),(-.55,.016,.010),(-.38,.007,.012),(-.33,.013,.008),(.05,.009,.011),(.33,.008,.012),(.47,.014,.009),(.71,.007,.012)): b=np.maximum(b,-np.maximum(np.maximum(np.abs(X-x)-w*np.clip(1+(Z-z1)/.03,.3,1.2),z1-dp-Z),1.2045+.4*np.abs(X-x)-V))      # flakes knocked out of the front top edge (big1920)
        d=b if d is None else np.minimum(d,b)
    save('f',(d+n1+n2_).astype(np.float32),(ax[0][0],ax[1][0]+TF,ax[2][0]),h)
MP={}
def save(k,vol,lo,h,sp=None):
    import bpy
    v,f,_,_=marching_cubes(vol,0,spacing=sp or (h,)*3);v=v+np.array(lo);v=MP[k](v) if k in MP else v;n0=len(f);me=bpy.data.meshes.new('m');me.from_pydata(v.tolist(),[],f.tolist());o=bpy.data.objects.new('m',me);bpy.context.scene.collection.objects.link(o)
    import bmesh;bm=bmesh.new();bm.from_mesh(me);isl=[];seen=set()   # keep the biggest piece only
    for a in bm.verts:
        if a.index in seen: continue
        st=[a];seen.add(a.index);L=[a]
        while st:
            c=st.pop()
            for e in c.link_edges:
                w=e.other_vert(c)
                if w.index not in seen: seen.add(w.index);st.append(w);L.append(w)
        isl.append(L)
    isl.sort(key=len);isl=isl if k!='f' else [[],[]] if 0 else isl;keep=2 if k=='f' else 1;bmesh.ops.delete(bm,geom=[x for L in isl[:-keep] for x in L],context='VERTS');bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free()
    if TT[k]<n0:
        m=o.modifiers.new('d','DECIMATE');m.ratio=TT[k]/n0
        with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier='d')
    me=o.data;me.calc_loop_triangles();V_=np.zeros(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V_);F_=np.zeros(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',F_)
    np.savez_compressed(OUT[k],v=V_.reshape(-1,3),f=F_.reshape(-1,3));print(k,'tris',n0,'->',len(F_)//3,flush=True)
if __name__=='__main__':
    NAME=dict(m='mantlet',b='brake',w='wall',r='roof',f='bars')
    # usage: turret_sdf.py <letter> <h> <target tris> [suffix]
    k=sys.argv[1];TT={k:int(sys.argv[3])};sfx=sys.argv[4] if len(sys.argv)>4 else '';OUT={k:f'full/turret_npz/{NAME[k]}{sfx}.npz'};t=time.time();dict(m=mantlet,b=brake,w=wall,r=roof,f=bars)[k](float(sys.argv[2]));print('sdf',k,round(time.time()-t,1))
