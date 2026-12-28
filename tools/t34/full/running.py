"""Running gear of No. 340: wheel, idler, sprocket, link_horn, link, arm_l, arm_r (each modelled ONCE at the origin) and 'running' = what stands still on the hull side.
Local axes: wheels, idler, sprocket: axle = x, outer side towards +x, turned half round for the right side. Links: x = vehicle left on BOTH sides, y = to the next pin, z = into the loop, origin = the link's own pin.
Arms: vehicle axes, origin on the arm's axle at x = ARM_X; + turn about Blender x lifts the wheel on both sides (see spec/running.md).
Castings are signed distance fields meshed with marching cubes, kept in full/cache_running/."""
from lib import *
import spec as S,hashlib,inspect
from skimage.measure import marching_cubes
from scipy.ndimage import zoom as _zoom
X_=Vector((1,0,0));O_=Vector((0,0,0))
G_=.042                 # half gap between the two tyres of a wheel [M 340: outer tyre edge 1.417, hub plug 1.451]
ARM_X=.990              # middle plane of the swing arms
IDL=S.IDLER;SPR=S.SPROCKET;XH=S.HULL_LOW_X;XT=S.WHEEL_X
# ------------------------------------------------------------------ distance field tools (metres, Blender local axes)
smin=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1))
smax=lambda a,b,k:-smin(-a,-b,k)
def rb(P,lo,hi,r=0):
    """rounded box from corner to corner"""
    q=[np.abs(v-(a+b)/2)-((b-a)/2-r) for v,a,b in zip(P,lo,hi)];o=np.sqrt(sum(np.maximum(v,0)**2 for v in q));m=q[0]
    for v in q[1:]: m=np.maximum(m,v)
    return o+np.minimum(m,0)-r
def poly2(A,B,P,r=0):
    """exact signed distance to a polygon in the plane of two broadcast arrays, corners rounded by r (polygon is given at full size)"""
    P=np.array(P,float);n=len(P);A,B=np.broadcast_arrays(A,B);d=np.full(A.shape,1e9,np.float32);s=np.ones(A.shape,np.float32)
    if r:                                    # shrink first, grow after
        ar=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n));P=P if ar>0 else P[::-1];Q=[]
        for i in range(n):
            a,b,c=P[i-1],P[i],P[(i+1)%n];u=(b-a)/np.linalg.norm(b-a);v=(c-b)/np.linalg.norm(c-b);n1=np.array([-u[1],u[0]]);n2=np.array([-v[1],v[0]]);k=n1+n2;Q.append(b+k*r/(k@n1))
        P=np.array(Q)
    for i in range(n):
        a,b=P[i],P[i-1];e=b-a;wx,wy=A-a[0],B-a[1];t=np.clip((wx*e[0]+wy*e[1])/(e@e),0,1);d=np.minimum(d,(wx-e[0]*t)**2+(wy-e[1]*t)**2)
        c1,c2,c3=B>=a[1],B<b[1],e[0]*wy>e[1]*wx;s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)-r
def lump(shape,h,scale,seed,amp):
    rng=np.random.default_rng(seed);n=[max(4,int(np.ceil(s*h/scale))+3) for s in shape];z=_zoom(rng.standard_normal(n).astype(np.float32),[s/k for s,k in zip(shape,n)],order=3,grid_mode=True,mode='nearest');return amp*z[:shape[0],:shape[1],:shape[2]]
def cast(name,fn,lo,hi,h,mat,maxtris=0,smooth=180):
    """mesh of fn(x,y,z)<0; cached by the source text of fn"""
    key=hashlib.md5((inspect.getsource(fn)+inspect.getsource(poly2)+inspect.getsource(lump)+repr((lo,hi,h,maxtris,S.ARM_R,S.WHEEL_Z,S.ARM_AXIS[0][1],S.IDLER_D,S.SPROCKET_D))).encode()).hexdigest()[:10];os.makedirs('full/cache_running',exist_ok=True);f=f'full/cache_running/{name}_{key}.npz'
    if not os.path.exists(f):
        ax=[np.arange(a,b+h,h,dtype=np.float32) for a,b in zip(lo,hi)];P=np.meshgrid(*ax,indexing='ij',sparse=True);vol=np.array(np.broadcast_to(fn(*P,h),[len(a) for a in ax]),np.float32)
        for a in range(3):
            for e in(0,-1): vol[tuple(e if i==a else slice(None) for i in range(3))]=np.maximum(vol[tuple(e if i==a else slice(None) for i in range(3))],h*.5)
        v,t,_,_=marching_cubes(vol,0,spacing=(h,)*3);v=v+np.array(lo);q=v[t];vs=np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum()
        if vs<0: t=t[:,::-1]
        if maxtris and len(t)>maxtris:          # thinned once, then kept
            me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],t.tolist());me.update();q=link(bpy.data.objects.new(name,me),mat);m=q.modifiers.new('d','DECIMATE');m.ratio=maxtris/len(t);apply(q,m);me=q.data
            me.calc_loop_triangles();v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);t=np.empty(len(me.loop_triangles)*3,'i4');me.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);bpy.data.objects.remove(q,do_unlink=True)
        np.savez_compressed(f+f'.{os.getpid()}.npz',v=v.astype('f4'),t=t.astype('i4'));os.replace(f+f'.{os.getpid()}.npz',f)
    d=np.load(f);me=bpy.data.meshes.new(name);n=len(d['t']);me.vertices.add(len(d['v']));me.vertices.foreach_set('co',d['v'].ravel());me.loops.add(3*n);me.loops.foreach_set('vertex_index',d['t'].ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,3*n,3,dtype='i4'));me.polygons.foreach_set('loop_total',np.full(n,3,'i4'));me.update();me.validate()
    o=link(bpy.data.objects.new(name,me),mat);sm(o,smooth);return o
def shell(name,loops,mat,smooth=32,closed=True,caps=False):
    """skin through a list of equally long closed loops"""
    bm=bmesh.new();R=[[bm.verts.new(p) for p in L] for L in loops];n=len(loops[0])
    for A,B in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    if caps: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,smooth)
at=lambda x,r,a:Vector((x,r*math.cos(a),r*math.sin(a)))       # point on a wheel: angle from local +y towards +z
def lo(objs,r):
    for o in objs: o['lo']=r
    return objs
def hexnut(name,p,out,mat,af=.030,h=.016,dome=.008,washer=.0,rot=0,seg=20):
    """hexagon with chamfered corners and a domed or pointed top, standing on p"""
    p=Vector(p);a=Vector(out).normalized();u=a.orthogonal().normalized() if abs(a.x)<.9 else Vector((0,1,0));w=a.cross(u);R=af/math.sqrt(3);bm=bmesh.new();n=36 if af>.0225 else 24;L=[]
    def ring(z,f): L.append([bm.verts.new(p+a*z+(u*math.cos(t)+w*math.sin(t))*f(t-rot)) for t in(2*math.pi*k/n for k in range(n))])
    hx=lambda t:(af/2)/math.cos((t+math.pi/6)%(math.pi/3)-math.pi/6)
    if washer: ring(0,lambda t:washer);ring(.0022,lambda t:washer);ring(.003,lambda t:washer-.0012)
    ring(.0025 if washer else 0,hx);ring(h*.80,hx);ring(h*.93,lambda t:min(hx(t),af*.525));ring(h,lambda t:af*.46);b=af*.25
    ring(h+dome*.06,lambda t:b);ring(h+dome*.55,lambda t:b*.94);ring(h+dome*.85,lambda t:b*.68);ring(h+dome,lambda t:b*.25)
    for A,B in zip(L,L[1:]):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    bm.faces.new(L[0]);bm.faces.new(L[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,28)
# ------------------------------------------------------------------ paint that belongs to these parts only

# ------------------------------------------------------------------ road wheel: two pressed discs back to back, plain, ten large and six small-circle bolts
def nick(o,seed,R=S.WHEEL_R):
    """worn rubber: shoulders with torn-out bits, tread slightly wavy"""
    rng=np.random.default_rng(seed);cuts=[(rng.uniform(0,2*math.pi),rng.choice([-1,1]),rng.uniform(.006,.024),rng.uniform(.0015,.0055)) for _ in range(40)];xs=[v.co.x for v in o.data.vertices];x0=(min(xs)+max(xs))/2;hw=(max(xs)-min(xs))/2
    for v in o.data.vertices:
        r=math.hypot(v.co.y,v.co.z);a=math.atan2(v.co.z,v.co.y);k=max(0,min(1,(r-.36)/.04));p=Vector((v.co.x*26,v.co.y*26+seed,v.co.z*26));d=noise.noise(p)*.0013*k+noise.noise(p*.17)*.0010*k
        if r>R-.022:
            for c,sd,w,dp in cuts:
                q=abs((a-c+math.pi)%(2*math.pi)-math.pi)*r/w
                if q<1 and (v.co.x-x0)*sd>hw*.55: d-=dp*(1-q*q)*(.6+.8*noise.noise(p*5))
        s=(r+d)/r;v.co.y*=s;v.co.z*=s
    o.data.update();return o
def flip(prof): return [(-x,r) for x,r in prof]
def fil(P,r,n=5):
    """round the corners of an open polyline (x,r) by arcs of about r"""
    out=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        a,b,c=(np.array(q,float) for q in(a,b,c));u,v=a-b,c-b;lu,lv=np.linalg.norm(u),np.linalg.norm(v);k=min(r,lu*.45,lv*.45);p,q=b+u/lu*k,b+v/lv*k
        out+=[tuple((1-t)**2*p+2*t*(1-t)*b+t*t*q) for t in np.linspace(0,1,n)]
    return out+[P[-1]]
def tyre(M,seed,s):
    g=G_;P=[(.0030,.3438),(.0005,.3490),(.0004,.366),(.0014,.384),(.0034,.3965),(.0066,.4052),(.0118,.4106),(.0200,.4136),(.0340,.4148),(.055,.4152),(.075,.4152),(.095,.4152),(.116,.4148),(.130,.4136),(.1382,.4106),(.1434,.4052),(.1466,.3965),(.1486,.384),(.1496,.366),(.1495,.3490),(.1470,.3438)];P=[(g+x,r) for x,r in P]
    k=S.WHEEL_R/.4152;P=[(x,r if r<.36 else .36+(r-.36)*(S.WHEEL_R-.36)/(.4152-.36)) for x,r in P]
    o=lathe('tyre',P if s>0 else flip(P),O_,X_,M['rubber'],144,42,True);return nick(o,seed)
def half(M,s,seed):
    """one pressed disc with its steel band; s=+1 outer, -1 inner"""
    g=G_;f=(lambda P:P) if s>0 else flip
    band=[(g-.0025,.3312),(g+.0025,.3292),(g+.1475,.3292),(g+.1505,.3310),(g+.1525,.3340),(g+.1525,.3476),(g+.1505,.3496),(g+.1480,.3492),(g+.1468,.3450),(g+.0032,.3450),(g+.0020,.3492),(g-.0005,.3496),(g-.0025,.3476)]
    face=fil([(g+.1200,.3215),(g+.0230,.3215),(g+.0060,.302),(.0345,.268),(.0205,.230),(.0205,.095)],.017)
    back=fil([(.0125,.095),(.0125,.235),(.0265,.274),(g-.002,.309),(g+.0150,.3298),(g+.1200,.3298)],.017)
    o=[lathe('band',f(band),O_,X_,M['green'],128,32,True),lathe('disc',f(face+back),O_,X_,M['green'],128,32,True),tyre(M,seed,s)]
    o.append(thin(weld('rim',[at(s*(g+.1215),.3262,t) for t in np.linspace(0,2*math.pi,220,endpoint=False)],.011,M['green'],seed,True),.5))
    return o
def wheel(M):
    o=half(M,1,3)+half(M,-1,8);g=M['green'];c=M['greenforge'];rng=np.random.default_rng(5)
    # ten bolts through both discs on R .199, six in the hub flange on R .131
    for n,R,x0,ph in((10,.199,.0205,0.),(6,.131,.0205,0.)):
        for k in range(n):
            a=ph+2*math.pi*k/n;r=rng.uniform(0,1);p=at(x0,R,a);o.append(hexnut('nut',p,X_,g,.0295,.0165,.0010,.0185,r));o.append(lathe('stud',[(0,0),(0,.0098),(.0095,.0098),(.0115,.0080),(.0115,0)],p+X_*.0150,X_,g,16,40))
            o.append(hexnut('bolt',at(-x0,R,a),-X_,g,.0295,.0135,.0012,.0185,rng.uniform(0,1)))
    # hub: barrel, flange of the cap with five bolts, domed cap, red grease plug
    o.append(lathe('hub',fil([(-.1130,.040),(-.1130,.0935),(-.1080,.0985),(-.0340,.0985),(-.0195,.1130),(.0195,.1130),(.0340,.0985),(.1450,.0985),(.1450,.0400)],.003,4),O_,X_,c,72,32,True))
    cap=fil([(.1440,0),(.1440,.1100),(.1560,.1100),(.1565,.0770),(.1610,.0722),(.1740,.0700),(.1860,.0635),(.1965,.0510),(.2045,.0330),(.2082,.0150),(.2085,0)],.0045,4);cap[0]=(.1440,0);cap[-1]=(.2085,0);d=lathe('cap',cap,O_,X_,c,72,34)
    o.append(d);wobble(d,.0006,30,4)
    for k in range(5): o.append(hexnut('capbolt',at(.1565,.0970,2*math.pi*k/5+.3),X_,c,.0190,.0110,.0012,0,rng.uniform(0,1)))
    o.append(lathe('plugseat',[(.2060,0),(.2060,.0185),(.2105,.0175),(.2105,0)],O_,X_,c,24,40));o.append(hexnut('plug',Vector((.2095,0,0)),X_,M['red'],.0210,.0150,.0015,0,.2))
    # inner side: labyrinth cover with bolts, the arm's axle runs in here
    o.append(lathe('seal',fil([(-.1120,.052),(-.1120,.1080),(-.1210,.1080),(-.1250,.1010),(-.1250,.052)],.003,4),O_,X_,c,64,32,True))
    for k in range(8): o.append(hexnut('sealbolt',at(-.1210,.0985,2*math.pi*(k+.5)/8),-X_,c,.0140,.0090,.0010,0,rng.uniform(0,1)))
    return lo(o,.12)
# ------------------------------------------------------------------ idler: one casting, two rims, ten ribs and ten holes a side
def idler_sd(X,Y,Z,hh):
    A=np.abs(X);R=np.sqrt(Y*Y+Z*Z);T=np.arctan2(Z,Y);A,R,T=np.broadcast_arrays(A,R,T);p=2*math.pi/10;t=(T+p/2)%p-p/2;u=(T%p)-p/2
    rim=rb((A,R),(.0455,.2330),(.1720,S.IDLER_D/2),.004);rim=smin(rim,rb((A,R),(.1610,.2290),(.1720,.2480),.0035),.004)
    disc=rb((A,R),(.0455,.080),(.0580,.243),.003);disc=smin(disc,rim,.010)
    x=R*np.sin(u);y=R*np.cos(u)-.170;h=np.sqrt(x*x+y*y);disc=smin(disc,np.maximum(np.abs(h-.047)-.0055,np.abs(A-.0555)-.0095),.005);disc=smax(disc,.0415-h,.003)
    top=.147+(.080-.147)*np.clip((R-.100)/(.236-.100),0,1)**.82
    rib=smax(np.maximum(np.abs(R*np.sin(t))-.0045-.0025*np.clip((.09-A)/.04,0,1),np.maximum(R-.238,.095-R)),np.maximum((A-top)*.88,.050-A),.004)
    d=smin(disc,rib,.007);hub=rb((A,R),(-.02,-.1),(.1430,.1120),.004);d=smin(d,hub,.012);d=smax(d,.0480-R,.002)
    return d+(lump(d.shape,hh,.012,3,.00045)+lump(d.shape,hh,.05,4,.0007))*(.12+.88*np.clip((.236-R)/.012,0,1))      # the running rims are rubbed smooth
def idler(M):
    c=M['greenforge'];o=[cast('idler',idler_sd,(-.182,-.256,-.256),(.182,.256,.256),.0028,c,86000)]
    cap=fil([(.1415,0),(.1415,.1170),(.1520,.1170),(.1535,.0960),(.1590,.0930),(.1700,.0860),(.1790,.0660),(.1845,.0400),(.1865,.0170),(.1865,0)],.0045,4);cap[0]=(.1415,0);cap[-1]=(.1865,0);d=lathe('icap',cap,O_,X_,c,72,34);wobble(d,.0007,26,9);o.append(d);rng=np.random.default_rng(2)
    for k in range(10): o.append(hexnut('icapbolt',at(.1520,.1055,2*math.pi*(k+.5)/10),X_,c,.0190,.0115,.0012,0,rng.uniform(0,1)))
    o.append(lathe('iseat',[(.1840,0),(.1840,.0180),(.1885,.0170),(.1885,0)],O_,X_,c,24,40));o.append(hexnut('iplug',Vector((.1875,0,0)),X_,M['red'],.0210,.0130,.0015,0,.5))
    o.append(lathe('iseal',fil([(-.1420,.050),(-.1420,.1130),(-.1530,.1130),(-.1570,.1050),(-.1570,.050)],.003,4),O_,X_,c,64,32,True))
    for k in range(8): o.append(hexnut('isealbolt',at(-.1530,.1040,2*math.pi*k/8),-X_,c,.0140,.0090,.0010,0,rng.uniform(0,1)))
    return lo(o,.15)
# ------------------------------------------------------------------ sprocket: two discs with a wide rim, six rollers between them push the guide horns
RR,RW=.260,.045          # circle and radius of the rollers
def sprocket_sd(X,Y,Z,hh):
    A=np.abs(X);R=np.sqrt(Y*Y+Z*Z);T=np.arctan2(Z,Y);A,R,T=np.broadcast_arrays(A,R,T);p=2*math.pi/6;t=(T+p/2)%p-p/2;u=(T%p)-p/2
    rim=rb((A,R),(.0520,.2985),(.1600,S.SPROCKET_D/2),.005);rim=smin(rim,rb((A,R),(.1430,.2900),(.1600,.3150),.005),.006)
    d=smin(rim,rb((A+.012*np.clip((.215-R)/.10,0,1),R),(.1060,.070),(.1240,.305),.003),.016)
    x=R*np.sin(t);y=R*np.cos(t)                                       # sector of one roller
    boss=np.maximum(np.sqrt(x*x+(y-RR)**2)-.0420,np.maximum(A-.1420,.0480-A));d=smin(d,boss,.010)
    w=np.abs(x);q=np.clip((y-.090)/(.225-.090),0,1);rib=np.maximum(w-.0048-.0110*np.clip((q-.62)/.38,0,1)**2-.0035*np.clip((.135-A)/.03,0,1),np.maximum(.085-y,y-.228));crest=.1240+.0165*q**.8
    d=smin(d,np.maximum(rib,np.maximum(A-crest,.100-A)),.008)
    x2=R*np.sin(u);y2=R*np.cos(u)-.207;h=np.sqrt(x2*x2+y2*y2);d=smin(d,np.maximum(np.abs(h-.0590)-.0065,np.maximum(A-.1370,.1010-A)),.006);d=smax(d,.0520-h,.003)
    d=smin(d,rb((A,R),(-.02,-.1),(.1190,.0960),.004),.012);d=smax(d,.050-R,.002)
    return d+(lump(d.shape,hh,.012,13,.0005)+lump(d.shape,hh,.05,14,.0008))*(.12+.88*np.clip((.300-R)/.012,0,1))
def sprocket(M):
    c=M['greenforge'];o=[cast('sprocket',sprocket_sd,(-.168,-.323,-.323),(.168,.323,.323),.0033,c,105000)];rng=np.random.default_rng(6)
    for k in range(6):
        a=2*math.pi*k/6;p=at(0,RR,a);o.append(lathe('roller',fil([(-.0465,.018),(-.0465,.0400),(-.0425,RW),(.0425,RW),(.0465,.0400),(.0465,.018)],.003,4),p,X_,M['bare'],40,32,True))
        for s in(1,-1):
            o.append(lathe('rollerpin',[(.1400,0),(.1400,.0230),(.1475,.0230),(.1500,.0205),(.1500,.0090),(.1465,.0070),(.1465,0)],p,X_*s,c,28,30))
            q=at(s*.1455,RR-.0245,a);b=boxo('pinlock',Matrix.Translation(q)@Matrix.Rotation(a,4,'X'),(.007,.013,.052),c,.0015);o.append(b)
            for e in(1,-1): o.append(hexnut('lockbolt',at(s*.149,RR-.0245,a)+Vector((0,-math.sin(a),math.cos(a)))*.019*e,X_*s,c,.0125,.0075,.0010,0,rng.uniform(0,1)))
    cap=fil([(.1175,0),(.1175,.0870),(.1270,.0870),(.1280,.0590),(.1345,.0550),(.1450,.0410),(.1510,.0200),(.1520,0)],.0045,4);cap[0]=(.1175,0);cap[-1]=(.1520,0);o.append(lathe('scap',cap,O_,X_,c,60,34))
    for k in range(5): o.append(hexnut('scapbolt',at(.1270,.0725,2*math.pi*k/5+.9),X_,c,.0170,.0105,.0012,0,rng.uniform(0,1)))
    return lo(o,.15)
# ------------------------------------------------------------------ track links 500 x 172 (mm inside the fields): u = sideways, v = along from the link's middle, h = into the loop
EH=[(0,30),(93,147),(204,250)];EF=[(33,90),(150,201)]        # eyes of the horn link and of the flat link, |u|
def link_sd(X,Y,Z,hh,horn):
    U=np.abs(X*1000);v=Y*1000-86;W=np.abs(v);h=Z*1000;eyes=EH if horn else EF;hw=250 if horn else 246;f=h*0+U*0+W*0
    low=-18.6+f                                                       # crest of the outer walls
    if horn: low=np.where(U>226,-9.8-8.8*np.clip(W/80,0,1)**2,low)
    else: low=np.where(U>214,-18.6+18*np.clip((U-214)/26,0,1),low)
    d=rb((U,W),(-60,-60),(hw,62),6);pk=rb((U,W),(-60,-60),(hw-(11 if horn else 9),52),7)
    for a,b in eyes:
        a0=a if a else -40;d=smin(d,rb((U,W),(a0,-10),(b,84),6),6);pk=smin(pk,rb((U,W),((a+9) if a else -40,-10),(b-(11 if b==250 else 9),76),7),7)
    d=smax(d,np.maximum(h-17,low-h),2.5)                              # plate with full walls ...
    pk=smax(pk+np.clip((h+14)/22,0,1)*3,h-8,3.5);d=smax(d,-pk,2.5)    # ... hollowed from the ground side, walls a little tapered
    crest=-14.0+f
    rib=np.minimum(np.minimum(np.abs(U-140)-5,np.abs(U-86)-4),np.abs(U-32)-4) if horn else np.minimum(np.minimum(np.abs(U-40)-4.5,np.abs(U-81)-4.5),np.abs(U-192)-5)
    mid=W-4+(np.clip((U-140)/30,0,1)*4 if horn else 0);stub=np.where(U>140,-14+20*np.clip((U-140)/32,0,1),-14.) if horn else crest;end=U-(172 if horn else 240)
    r1=np.maximum(np.maximum(rib-np.clip((h+14)/22,0,1)*2,W-78),np.maximum(crest-h,h-12));r2=np.maximum(np.maximum(mid-np.clip((h+14)/22,0,1)*2,end),np.maximum(stub-h,h-12))
    d=smin(d,smin(r1,r2,4),4.5)
    if not horn:                                                       # holes for the grousers' bolts, with their bosses
        q=np.sqrt((U-192)**2+v*v);d=smin(d,np.maximum(q-15.5,np.maximum(-15.5-h,h-12)),5);d=smax(d,8-q,1.5)
    e=np.sqrt((W-86)**2+h*h)                                           # eyes round the pins
    eb=1e6+f
    for a,b in eyes: eb=np.minimum(eb,np.abs(U-(a+b)/2)-(b-a)/2) if a else np.minimum(eb,U-b)
    d=smin(d,smax(e-18.7,eb,2.5),4.0)
    if horn:
        P=[(-68,8),(-64,34),(-55,72),(-43,101),(-26,119),(-4,127),(16,125),(33,114),(46,94),(56,64),(64,32),(68,8)]
        hx=poly2(v+f[:1],h+f[:1],P,9);t=np.clip((h-17)/105,0,1);th=22.5-10.5*t**.8;fin=smax(hx,U-th,7);d=smin(d,fin,8)
        hx2=poly2(v+f[:1],h+f[:1],[(-50,-30),(-50,30),(-41,70),(-24,102),(0,112),(24,100),(40,64),(50,30),(50,-30)],8);cav=smax(hx2,U-np.where(h<17,23.5-np.clip((h-4)/13,0,1)*9.5,14-8.5*t),4);cav=smax(cav,-(np.maximum(W-4.5,np.maximum(-14-h,h-9))),2);d=smax(d,-cav,2)
    d=smax(d,11.5-e,.8)
    return (d+lump(d.shape,hh,.011,21 if horn else 22,.26)+lump(d.shape,hh,.040,23 if horn else 24,.45))/1000*.9
def linkh_sd(X,Y,Z,hh): return link_sd(X,Y,Z,hh,True)
def linkf_sd(X,Y,Z,hh): return link_sd(X,Y,Z,hh,False)
def pin(M,L,x0): return [lathe('pin',fil([(-L,0),(-L,.0095),(-L+.0025,.0109),(x0,.0109),(x0,.0152),(x0+.0075,.0152),(x0+.0098,.0125),(x0+.0102,0)],.0012,3),O_,X_,M['gunsteel'],20,38)]
def track_links(M):
    t=M['trackmetal'];a=cast('link_horn',linkh_sd,(-.2535,-.0215,-.022),(.2535,.1935,.1305),.0018,t,56000);b=cast('link',linkf_sd,(-.2495,-.0215,-.022),(.2495,.1935,.0205),.0018,t,46000)
    A,B=[a]+pin(M,.2425,.2512),[b]+pin(M,.2425,.2512)      # a pin's head stands to the vehicle's left, its tail sits 7 mm deep in the outer eye
    return lo(A,.045),lo(B,.045)
# ------------------------------------------------------------------ swing arm (left one; the right one is its mirror image)
def arm_sd(X,Y,Z,hh):
    L=S.ARM_R;wz=S.WHEEL_Z-S.ARM_AXIS[0][1];X,Y,Z=np.broadcast_arrays(X,Y,Z);A=np.abs(X)
    r0=np.sqrt(Y*Y+Z*Z);y1=math.sqrt(L*L-wz*wz);r1=np.sqrt((Y-y1)**2+(Z-wz)**2);d=np.maximum(r0-.0740,A-.0545);d=smin(d,np.maximum(r1-.0670,A-.0520),.004)
    q=np.clip((Y*y1+Z*wz)/(L*L),0,1);ds=np.abs(Z*y1-Y*wz)/L;hz=.058-.010*q;beam=np.maximum(np.maximum(ds-hz,A-.0390),np.maximum(-Y,Y-y1));pan=np.maximum(np.maximum(ds-hz+.017,.0265-A),np.maximum(.090-Y,Y-y1+.082));beam=smax(beam,-pan,.007);d=smin(d,beam,.014)
    ty,tz=y1+.020,wz+.100;r2=np.sqrt((Y-ty)**2+(Z-tz)**2);neck=np.maximum(rb((Y,Z),(y1-.040,wz),(y1+.052,tz+.012),.010),A-.0400);d=smin(d,smin(np.maximum(r2-.0460,A-.0480),neck,.010),.012)      # the finger that carries the trunnion
    return d+lump(d.shape,hh,.014,31,.0003)+lump(d.shape,hh,.06,32,.0007)
def arm(M):
    c=M['greenforge'];g=M['gunsteel'];wz=S.WHEEL_Z-S.ARM_AXIS[0][1];y1=math.sqrt(S.ARM_R**2-wz*wz);W=Vector((0,y1,wz));T=Vector((0,y1+.020,wz+.100));o=[cast('arm',arm_sd,(-.062,-.082,-.130),(.062,.532,.106),.0030,c,30000)]
    o.append(lathe('armaxle',fil([(-.1200,0),(-.1200,.0490),(.0640,.0490),(.0670,.0460),(.0670,0)],.002,3),O_,X_,g,40,34));o.append(lathe('armwash',[(.0535,.020),(.0535,.0610),(.0590,.0610),(.0605,.0595),(.0605,.020)],O_,X_,c,40,34,True))
    for k in range(3): o.append(hexnut('armbolt',at(.0670,.0290,2*math.pi*k/3+.5),X_,c,.0190,.0110,.0012,0,.3*k))
    o.append(lathe('wheelaxle',fil([(-.0590,0),(-.0590,.0480),(.1500,.0480),(.1500,0)],.002,3),W,X_,g,40,34))
    o.append(lathe('trunnion',fil([(-.1550,0),(-.1550,.0270),(-.1520,.0300),(.0500,.0300),(.0530,.0270),(.0530,0)],.002,3),T,X_,g,32,34));o.append(lathe('trunring',[(-.0560,.0290),(-.0560,.0430),(-.0470,.0430),(-.0470,.0290)],T,X_,g,32,34,True))
    return lo(o,.25)
# ------------------------------------------------------------------ what stands still: bump stops, arm keepers, pin cam, idler crank, final drive housing (left side, then mirrored)
def bump(M,F,z,two=False):
    """welded bracket with a rubber cushion under it; stops the arm at full travel"""
    c=M['green'];o=[];h=.082;w=.062 if not two else .120
    M4=frame(V(XH-.002,F,z+.022),V(1,0,0));o.append(boxo('bumpfoot',M4@Matrix.Translation((0,.006,.040)),(w*2+.012,.012,.118),c,.0025))
    o.append(boxo('bumptop',M4@Matrix.Translation((0,.052,.006)),(w*2,.096,.014),c,.003))
    for x in((-w+.007,w-.007) if not two else(-w+.007,0,w-.007)):
        P=[(.0,-.004),(.098,.006),(.098,.018),(.012,.094),(.0,.094)];Q=M4@Matrix.Translation((x,0,0))@Matrix(((0,1,0,0),(1,0,0,0),(0,0,1,0),(0,0,0,1)));o.append(prism('bumpcheek',P,-.006,.006,Q,c,.0025))
    for x in((0,) if not two else(-w/2,w/2)):
        p=M4@Vector((x,.053,-.0005));o.append(lathe('bumpcup',fil([(0,.0,),(0,.0430),(.0120,.0430),(.0120,.0370),(.0040,.0370),(.0040,0)],.0015,3),p,V(0,0,-1),c,36,34));o.append(lathe('bumprubber',fil([(.002,0),(.002,.0360),(.0160,.0385),(.0240,.0330),(.0270,.0200),(.0270,0)],.004,4),p,V(0,0,-1),M['rubber'],36,40))
    a,b,l,t=-w-.006,w+.006,-.019,.099;pt=[M4@Vector((x,.0035,z_)) for x,z_ in((a,l),(a,t),(b,t),(b,l))];o.append(thin(weld('bump',pt,.011,c,int(F*100)%97,True),.45));return o
def keeper(M,F,z):
    """post with a bolted plate that keeps the arm on its axle"""
    c=M['green'];o=[];M4=frame(V(XH-.002,F,z),V(1,0,0));o.append(boxo('post',M4@Matrix.Translation((0,.058,0)),(.050,.118,.075),c,.004))
    o.append(prism('keepplate',[(-.030,-.036),(.034,-.036),(.034,.036),(-.030,.036),(-.072,.026),(-.082,0),(-.072,-.026)],.1165,.1265,M4,c,.0025))
    for x,z_ in((-.012,.021),(-.012,-.021),(.018,0)): o.append(hexnut('keepbolt',M4@Vector((x,.1265,z_)),V(1,0,0),c,.0190,.0115,.0012,.0150,x*20))
    pt=[M4@Vector((x,.003,z_)) for x,z_ in((-.027,-.040),(-.027,.040),(.027,.040),(.027,-.040))];o.append(thin(weld('keep',pt,.010,c,int(F*77)%91,True),.45));return o
def cam(M):
    """'otboinyi kulak': two sloping faces that knock wandering track pins back [R 31, fig 19 no 2; B3 F -2.10..-2.32, z .86..1.13]"""
    c=M['green'];z0,z1=.868,1.128;P=[(XH-.004,-2.100),(XH+.006,-2.100),(XH+.043,-2.187),(XH+.043,-2.232),(XH+.006,-2.316),(XH-.004,-2.316)];o=[shell('cam',[[V(x,f,z) for x,f in P] for z in(z0,z1)],c,30,False,True)];bevel(o[0],.0035)
    o.append(thin(weld('cam',[V(XH+.001,-2.098,z0-.002),V(XH+.001,-2.098,z1),V(XH+.001,-2.318,z1),V(XH+.001,-2.318,z0-.002)],.013,c,4,True),.45));return o
CRANK=(IDL[0]-.072,IDL[1]+.056)          # axle of the idler's crank [E]
def teeth(name,x0,x1,dep,r0,r1,n,mat,phase=0):
    """flat ring with radial face teeth on its x1 side"""
    L=[]
    for r,x,z in((r0,x0,0),(r1,x0,0),(r1,x1,1),(r0,x1,1)): L.append([V(x+(dep*(1 if (k+phase)%2 else 0) if z else 0),CRANK[0]+r*math.cos(math.pi*k/n),CRANK[1]+r*math.sin(math.pi*k/n)) for k in range(2*n)])
    return shell(name,L,mat,20)
def crank(M):
    c=M['greenforge'];g=M['gunsteel'];C=V(0,*CRANK);I=V(0,*IDL);o=[lathe('crankseat',fil([(XH-.010,.070),(XH-.010,.1330),(XH+.020,.1330),(XH+.030,.1250),(XH+.030,.070)],.003,4),C,X_,c,72,32,True)]
    o.append(teeth('teeth_a',XH+.028,XH+.0335,.0055,.082,.120,40,g));o.append(teeth('teeth_b',XH+.0480,XH+.0350,.0055,.082,.120,40,g))
    o.append(thin(weld('crank',[C+Vector((XH+.001,.1360*math.cos(t),.1360*math.sin(t))) for t in np.linspace(0,2*math.pi,90,endpoint=False)],.015,c,6,True),.45))
    e=(I-C);L=e.length;u=e.normalized();w=Vector((0,-u.z,u.y));R0,R1=.124,.078;be=math.acos((R0-R1)/L) if R0-R1<L else 0;out=[C+(u*math.cos(t)+w*math.sin(t))*R0 for t in np.linspace(be,2*math.pi-be,48)]+[I+(u*math.cos(t)+w*math.sin(t))*R1 for t in np.linspace(-be,be,24)]
    k=shell('crankcheek',[[p+X_*(XH+x) for p in out] for x in(.0475,.0890)],c,30,False,True);bevel(k,.006,3);o.append(k)
    o.append(lathe('crankhub',fil([(XH+.086,0),(XH+.086,.0700),(XH+.0970,.0660),(XH+.0970,0)],.004,3),C,X_,c,48,32));o.append(hexnut('cranknut',C+X_*(XH+.0960),X_,g,.0550,.0150,.0030,.0360,.2))
    o.append(lathe('idleraxle',fil([(XH+.080,0),(XH+.080,.0660),(XH+.1000,.0620),(XH+.1100,.0480),(XT-.090,.0480),(XT-.090,0)],.003,3),I,X_,g,40,32));return o
def final_drive(M):
    """cast housing welded into side and rear plates: inner cone, wide band, weld groove, second band, bolted cover, seal towards the sprocket"""
    c=M['greenforge'];F,z=SPR;C=V(0,F,z);o=[];R=.350
    P=fil([(.630,0),(.630,.2300),(.658,.3340),(.668,R),(.8180,R),(.8290,.3390),(.8340,.3350),(.9150,.3350),(.9200,.3300),(.9200,0)],.010,5);P[0]=(.630,0);P[-1]=(.9200,0);h=lathe('fdhousing',P,C,X_,c,120,34)
    grid(h,.030);wobble(h,.0016,9,3);wobble(h,.0007,34,5);o.append(h)
    o.append(lathe('fdcover',fil([(.9180,.110),(.9180,.3260),(.9310,.3260),(.9330,.2930),(.9440,.2840),(.9660,.2300),(1.000,.1750),(1.0220,.1450),(1.0300,.1220),(1.0560,.1220),(1.0560,.110)],.006,4),C,X_,c,96,32,True))
    for k in range(28): t=2*math.pi*(k+.5)/28;o.append(hexnut('fdbolt',C+Vector((.9310,.3110*math.cos(t),.3110*math.sin(t))),X_,c,.0220,.0140,.0014,.0,t*3))
    o.append(lathe('fdshaft',fil([(1.020,0),(1.020,.0900),(1.1200,.0900),(1.1200,0)],.003,3),C,X_,M['gunsteel'],48,32))
    o.append(thin(weld('fdband',[C+Vector((.8280,.3410*math.cos(t),.3410*math.sin(t))) for t in np.linspace(0,2*math.pi,200,endpoint=False)],.016,c,15,True),.4))
    # seam where the housing runs into the lower rear plate
    a,b=np.array(S.REAR_KNEE),np.array(S.BELLY_REAR);u=(b-a)/np.linalg.norm(b-a);n=np.array([u[1],-u[0]]);cc=np.array((F,z));dd=(a-cc)@n
    if dd<0: n,dd=-n,-dd
    rr=lambda x:np.interp(x,[p[0] for p in P[1:-1]],[p[1] for p in P[1:-1]]);on=lambda x,s:V(x,*(cc+n*dd+u*s*math.sqrt(max(1e-6,rr(x)**2-dd*dd))))
    xs=[.913,.86,.80,.72,.668,.659,.652,.645,.638,.632];k=on(.632,-1);k2=on(.632,1);pt=[on(x,-1) for x in xs]+[k.lerp(k2,t) for t in np.linspace(0,1,9)[1:-1]]+[on(x,1) for x in xs[::-1]];o.append(thin(weld('fdrear',pt,.016,c,17),.45));return o
def thin(o,k):
    m=o.modifiers.new('d','DECIMATE');m.ratio=k;apply(o,m);sm(o,45);return o
def static(M):
    o=[];az=S.ARM_AXIS[0][1]
    for i,f in enumerate(S.WHEEL_F): o+=bump(M,f+(.125 if i else .150),.656,two=(i==0))      # the arm meets the cushion when the wheel stands at z .637 = static height of the manual (clearance 400) + 140 mm
    for i,(f,z) in enumerate(S.ARM_AXIS):
        if i<4: o+=keeper(M,f+.128,z)
    o+=cam(M)+crank(M)+final_drive(M);return o+mirrored(o)
def build(M):
    A,B=track_links(M);L=arm(M);R=mirrored(L)
    for q in R: q['lo']=.25
    return dict(wheel=wheel(M),idler=idler(M),sprocket=sprocket(M),link_horn=A,link=B,arm_l=L,arm_r=R,running=static(M))
# ------------------------------------------------------------------ track path and places
TI=.017                                   # running face of the link above the pin line
NL=72
def path(sag=.008):
    """closed line of the pins seen from the left, F to the left ... walk: sprocket top, forward over the wheels, idler, down, ground, back"""
    P=S.TRACK_PITCH;si,ss=np.array(IDL),np.array(SPR);ri,rs=math.hypot(S.IDLER_D/2+TI,P/2),math.hypot(S.SPROCKET_D/2+TI,P/2);W=S.WHEEL_F;zw=S.WHEEL_Z;zt=zw+S.WHEEL_R+TI;rw=S.WHEEL_R+TI+.002
    def tp(p,c,r,s): d=np.subtract(p,c);t=math.atan2(d[1],d[0])+s*math.acos(r/np.hypot(*d));return np.array(c)+r*np.array((math.cos(t),math.sin(t)))
    def tan2(c0,r0,c1,r1): d=np.subtract(c1,c0);L=np.hypot(*d);u=d/L;b=(r0-r1)/L;n=np.array([-u[1],u[0]]);k=u*b+n*math.sqrt(1-b*b);return np.array(c0)+k*r0,np.array(c1)+k*r1
    arc=lambda c,r,a0,a1,n=60:[(c[0]+r*math.cos(t),c[1]+r*math.sin(t)) for t in np.linspace(a0,a1,n)];ang=lambda p,c:math.atan2(p[1]-c[1],p[0]-c[0]);down=lambda a,b:b-2*math.pi if b>a else b
    p5,p1=np.array((W[4],zt)),np.array((W[0],zt));a=tp(p5,ss,rs,1);b=tp(p1,si,ri,-1);sup=[a,p5]+[np.array((f,zt)) for f in W[3:0:-1]]+[p1,b];pt=[]
    for p,q in zip(sup,sup[1:]):
        L=np.hypot(*(q-p))
        for s in np.linspace(0,1,40)[:-1]: v=p+(q-p)*s;pt.append((v[0],v[1]-sag*L*L*4*s*(1-s)))
    w1,w5=np.array((W[0],zw)),np.array((W[4],zw));c,d=tan2(si,ri,w1,rw);A=ang(b,si);pt+=arc(si,ri,A,down(A,ang(c,si)));D=down(0,ang(d,w1));pt+=arc(w1,rw,D,-math.pi/2,30);e,f=tan2(w5,rw,ss,rs);pt+=arc(w5,rw,-math.pi/2,down(0,ang(e,w5)),30);A=ang(f,ss);pt+=arc(ss,rs,A,down(A,ang(a,ss)));return np.array(pt)
def pins(start=0.):
    """72 pins at equal chords round the path -> [(F,z)], closing step"""
    C=path();Q=np.vstack([C,C[:1]]);L=np.r_[0,np.cumsum(np.hypot(*np.diff(Q,axis=0).T))];T=L[-1];at_=lambda s:np.array([np.interp(s%T,L,Q[:,0]),np.interp(s%T,L,Q[:,1])]);a,b=.165,.185
    for _ in range(40):
        P=(a+b)/2;s=start;out=[at_(s)]
        for _ in range(NL):
            u,v=s+P*.8,s+P*1.25
            for _ in range(36): m=(u+v)/2;u,v=(m,v) if np.hypot(*(at_(m)-out[-1]))<P else (u,m)
            s=(u+v)/2;out.append(at_(s))
        a,b=(P,b) if s-start<T else (a,P)
    return [tuple(p) for p in out[:NL]],P
def place(side,x,F,z,turn=0):
    """outer side towards +x in the part: the right one is turned half round the vertical, never mirrored; turn in degrees about the axle"""
    return Matrix.Translation(V(side*x,F,z))@(Matrix.Rotation(math.pi,4,'Z') if side<0 else Matrix())@Matrix.Rotation(math.radians(turn),4,'X')
START={1:.246,-1:.158}                    # where the first pin stands on the path (m) [M 09: horn links' eyes on the right side at F 1.827, 1.481, 1.141 ...]
def links():
    H=[];F=[]
    for s in(1,-1):
        P=[V(0,f,z) for f,z in pins(START[s])[0]]
        for i in range(NL):
            a,b=P[i],P[(i+1)%NL];y=(b-a).normalized();x=Vector((1,0,0));z=x.cross(y);m=Matrix((x,y,z)).transposed().to_4x4();m.translation=a+x*(s*XT)+y*((b-a).length-S.TRACK_PITCH)/2;(H if i%2==0 else F).append(m)
    return H,F
def layout():
    rng=np.random.default_rng(340);G={};G['wheel']=[place(s,XT,f,S.WHEEL_Z,rng.uniform(0,360)) for s in(1,-1) for f in S.WHEEL_F];G['idler']=[place(1,XT,*IDL,11),place(-1,XT,*IDL,24)];G['sprocket']=[]
    for s in(1,-1):                       # rollers stand midway between the horns
        P=pins(START[s])[0];c=[]
        for i in range(0,NL,2):
            f,z=(np.array(P[i])+np.array(P[(i+1)%NL]))/2
            if math.hypot(f-SPR[0],z-SPR[1])<.36 and f<SPR[0]: c.append(math.atan2(z-SPR[1],-(f-SPR[0])*s))
        ph=math.degrees(np.angle(np.mean(np.exp(6j*np.array(c)))))/6;G['sprocket'].append(place(s,XT,*SPR,ph+30))
    G['link_horn'],G['link']=links()
    for g,s in(('arm_l',1),('arm_r',-1)): G[g]=[Matrix.Translation(V(s*ARM_X,f,z)) for f,z in S.ARM_AXIS]
    return G
