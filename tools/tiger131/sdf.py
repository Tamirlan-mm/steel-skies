# Cast parts as signed distance fields -> dense meshes (npz). Coordinates X(left+),F(forward),Z(up), metres.
import numpy as np, sys, time
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter, zoom
def grid(lo,hi,h):
    ax=[np.arange(a,b+h,h,dtype=np.float32) for a,b in zip(lo,hi)];return ax,np.meshgrid(*ax,indexing='ij',sparse=True)
smin=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1))
smax=lambda a,b,k:-smin(-a,-b,k)
def box(X,F,Z,c,s,r):
    q=[np.abs(v-cc)-(ss-r) for v,cc,ss in zip((X,F,Z),c,s)]
    out=np.sqrt(sum(np.maximum(v,0)**2 for v in q));return out+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r
def noise(shape,h,scale,seed,amp):
    rng=np.random.default_rng(seed);n=[max(4,int(np.ceil(s*h/scale))+3) for s in shape]
    a=rng.standard_normal(n).astype(np.float32);z=zoom(a,[s/k for s,k in zip(shape,n)],order=3,grid_mode=True,mode='nearest')
    z=z[:shape[0],:shape[1],:shape[2]];return amp*z
def lathe_sd(rad,F,prof):
    # prof: list (F,r) outer radius as function of F: approx distance with slope correction
    f,r=np.array(prof,dtype=np.float32).T;R=np.interp(F,f,r).astype(np.float32)
    g=np.gradient(np.interp(np.linspace(f[0],f[-1],800),f,r),(f[-1]-f[0])/799);G=np.interp(F,np.linspace(f[0],f[-1],800),g)
    d=(rad-R)/np.sqrt(1+G**2);return np.maximum(d,np.maximum(f[0]-F,F-f[-1])).astype(np.float32)
def save(name,vol,lo,h):
    v,f,n,_=marching_cubes(vol,0,spacing=(h,h,h));v+=np.array(lo);np.savez(name,v=v.astype(np.float32),f=f.astype(np.int32));print(name,len(v),len(f))
AZ=2.228
def mantlet(h):
    lo=(-.84,1.66,1.93);hi=(.84,2.72,2.53);ax,(X,F,Z)=grid(lo,hi,h)
    zc=(1.967+2.488)/2;rad=np.sqrt(X**2+(Z-AZ)**2);ang=np.arctan2(Z-AZ,X)
    # wings: slab with generously rounded corners in front view, softer front edge
    q0,q1=np.abs(X)-(.800-.030),np.abs(Z-zc)-(.2605-.030);r2=np.sqrt(np.maximum(q0,0)**2+np.maximum(q1,0)**2)+np.minimum(np.maximum(q0,q1),0)-.030
    a,b=r2+.013,np.abs(F-1.8075)-(.0225-.013);d=np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-.013
    # right-hand end pad: proud at the top, dying out half way down
    lift=.026*np.clip((Z-2.29)/.15,0,1)
    d=smin(d,box(X,F-lift,Z,(-.732,1.800,zc+.01),(.050,.030,.236),.006),.004)
    # left-hand end pad runs the full height, only just proud
    d=smin(d,box(X,F,Z,(.752,1.8105,zc),(.046,.0245,.249),.006),.003)
    # central swelling: a cone frustum coaxial with the gun, cut by the slab's top and by a ledge below
    k=np.where(X<0,(rad-.335)*.61+(F-1.930)*.79,(rad-.372)*.80+(F-1.930)*.60)
    bul=smax(smax(k,F-1.930,.010),np.maximum(1.79-F,2.000-Z),.006);d=smin(d,bul,.012)
    d=smax(d,Z-2.488,.006);d=smax(d,1.967-Z,.012)
    # flange plate: disc cut flat at the top and bottom
    fl=smax(smax(np.sqrt((X/1.03)**2+(Z-AZ)**2)-.281,F-1.943,.003),np.abs(Z-AZ-.004)-.220,.004);d=smin(d,np.maximum(fl,1.86-F),.003)
    # sleeve, then the lumpy weld that ties it to the flange
    sl=lathe_sd(rad,F,[(1.87,.205),(1.985,.204),(2.02,.199),(2.06,.194),(2.12,.190),(2.40,.178),(2.52,.171),(2.565,.166),(2.60,.158),(2.63,.147),(2.650,.134),(2.657,.127)])
    d=smin(d,sl,.010)
    rip=.0022*np.abs(np.sin(ang*38+(F-1.97)*90));d=smin(d,np.sqrt((rad-.209)**2+((F-1.966)*.9)**2)-(.0155+rip),.005)
    # bolts: hex base, pointed head
    for a in(0,45,135,180,225,315):
        a=np.deg2rad(a);bx,bz=.244*np.cos(a),AZ+.234*np.sin(a);r=np.sqrt((X-bx)**2+(Z-bz)**2)
        hx=np.maximum.reduce([np.abs((X-bx)*np.cos(t)+(Z-bz)*np.sin(t)) for t in(0,np.pi/3,2*np.pi/3)])
        head=np.maximum(hx-.024,F-1.962);cone=np.maximum(np.maximum((r-.0245+(F-1.958)*.72)/1.23,F-1.984),1.93-F)
        d=smin(d,smin(np.maximum(head,1.92-F),cone,.004),.003)
    # casting unevenness; the left wing is the rougher one
    n1,n2,n3=noise(d.shape,h,.16,1,.0009),noise(d.shape,h,.045,2,.00035),noise(d.shape,h,.017,3,.00022)
    wing=np.clip((2.0-F)/.06,.15,1);left=np.clip((X-.40)/.08,0,1);d=d+(n1+n2*(1+.4*left)+n3*(1+1.8*left))*wing
    # flange chewed up by the hits it took in Tunisia (vehicle left)
    m=np.clip((rad-.222)/.008,0,1)*np.clip((.274-rad)/.006,0,1)*np.clip((ang+1.05)/.2,0,1)*np.clip((.95-ang)/.2,0,1)*np.clip((F-1.915)/.01,0,1)
    c=noise(d.shape,h,.013,21,1.0);d=d+m*(np.clip(c,-.4,1.6)*.0034-.0004)
    # flame-cut nicks along the top edge
    rng=np.random.default_rng(5)
    for _ in range(34):
        x=rng.uniform(-.77,.77);w=rng.uniform(.004,.016);d=np.maximum(d,-(np.sqrt(((X-x)/w)**2+((Z-2.490)/.007)**2+((F-(1.829+(.09 if abs(x)<.23 else 0)))/.03)**2)-1)*.005)
    # coax port: deep plain countersink in a boss
    r=np.sqrt((X+.498)**2+(Z-2.30)**2);d=np.minimum(d,np.maximum(np.maximum(r-.075,F-1.79),1.70-F))
    d=smax(d,-np.maximum(np.maximum(r-(.021+(F-1.776)*.56),1.776-F),F-1.90),.003);d=smax(d,-np.maximum(r-.021,F-1.80),.002)
    for x in(.386,.468):
        r=np.sqrt((X-x)**2+(Z-2.298)**2);d=smax(d,-np.maximum(r-.0165,F-1.90),.003)
    # crater under the sleeve, two long shot scars along its underside
    for (cx,cz,cr) in((-.012,2.007,.028),(.012,1.992,.020)):
        k=np.sqrt((X-cx)**2+(Z-cz)**2+((F-1.955)*1.2)**2)-cr;d=smax(d,-(k+noise(d.shape,h,.012,int(cz*1000),.006)),.004)
    for F0,t0,r0 in((2.22,-1.05,.186),(2.47,-1.32,.174)):
        k=(np.sqrt((rad*(ang-t0)/.021)**2+((F-F0)/.062)**2+((rad-r0)/.011)**2)-1)*.008;d=smax(d,-(k+noise(d.shape,h,.012,int(F0*100),.0012)),.0015)
    # sleeve bore, gap round the barrel
    d=smax(d,-np.maximum(rad-.1215,2.30-F),.005)
    save('mantlet.npz',d,lo,h)
def brake(h):
    lo=(-.17,4.70,AZ-.17);hi=(.17,5.31,AZ+.17);ax,(X,F,Z)=grid(lo,hi,h);rad=np.sqrt(X**2+(Z-AZ)**2)
    # locking ring, body, 30-degree flare to a ridge, front drum
    p=[(4.755,.066),(4.760,.0685),(4.790,.0755),(4.8255,.0755),(4.8265,.0725),(4.8295,.0725),(4.8305,.0750),(4.8745,.0750),(4.8755,.0738),(4.8775,.0738),(4.8785,.0750),(4.930,.0755),(4.950,.079),(4.975,.092),(5.000,.110),(5.025,.128),(5.040,.1375),(5.050,.1415),(5.066,.1424),(5.078,.140),(5.089,.133),(5.099,.123),(5.110,.1170),(5.14,.1165),(5.21,.1185),(5.232,.1180),(5.248,.1140),(5.262,.1055),(5.273,.092),(5.281,.075),(5.286,.058)]
    d=lathe_sd(rad,F,p)
    hw1=np.interp(F,[4.945,5.052],[.032,.060]).astype(np.float32)
    ins=np.maximum(rad-np.interp(F,[4.94,5.05,5.09],[.050,.108,.102]).astype(np.float32),np.maximum(4.940-F,F-5.092));d=smax(d,-ins,.006)
    ins=np.maximum(rad-.099,np.maximum(5.132-F,F-5.258));d=smax(d,-ins,.008)
    win=np.maximum(np.maximum(4.948-F,F-5.052),np.abs(Z-AZ)-hw1);d=smax(d,-np.maximum(win,.045-np.abs(X)),.007)
    win=smax(np.maximum(5.137-F,F-5.255),np.abs(Z-AZ)-.0585,.016);d=smax(d,-np.maximum(win,.045-np.abs(X)),.005)
    d=smax(d,-(rad-.0525),.003)
    # locking bolt on top, spanner notches in the ring
    d=smin(d,box(X,F,Z,(0,4.905,AZ+.078),(.013,.030,.006),.003),.002);d=np.minimum(d,np.maximum(np.sqrt(X**2+(F-4.888)**2)-.010,np.abs(Z-AZ-.087)-.006))
    for a in(.0,1.5708,3.1416,4.7124):
        u=np.abs(X*np.cos(a)+(Z-AZ)*np.sin(a))-.0065;v=X*-np.sin(a)+(Z-AZ)*np.cos(a);d=smax(d,-np.maximum(np.maximum(u,np.abs(F-4.812)-.011),.069-v),.0015)
    d=d+noise(d.shape,h,.05,9,.0004);save('brake.npz',d,lo,h)
t=time.time();q=float(sys.argv[1]) if len(sys.argv)>1 else .004
w=sys.argv[2] if len(sys.argv)>2 else 'mb'
if 'm' in w: mantlet(q)
if 'b' in w: brake(q*.6)
print('sdf',w,round(time.time()-t,1))
