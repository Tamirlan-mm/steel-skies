"""Inner side of the 8.8 cm gun of Tiger 131: breech, falling wedge, cradle, buffer, recuperator, recoil guard, bag, travel lock, coaxial MG 34, sight, trunnions.
Groups: breech (recoils), breech_wedge (falls straight down in the gun frame, drawn CLOSED as in the photos: lower by WEDGE_TRAVEL to open), gun_in (elevates).
Own frame: x left, s ahead of the breech rear face, h above the bore.  F = S.TURRET_F+S.BREECH_REAR_V+s, z = S.GUN_Z+h.  Castings come from full/gun_in_sdf.py."""
from lib import *
import lib,build as _B,random
import spec as S
sin,cos,pi=math.sin,math.cos,math.pi
rad=math.radians
F0=S.TURRET_F+S.BREECH_REAR_V;TR=S.TRUNNION_V-S.BREECH_REAR_V      # trunnion axis at s = TR
WEDGE_TRAVEL=.150
P=lambda x,s,h: V(x,F0+s,S.GUN_Z+h)
D=lambda x,s,h: Vector((x,-s,h))
LEFT,RIGHT,FWD,BACK,UP,DOWN=D(1,0,0),D(-1,0,0),D(0,1,0),D(0,-1,0),D(0,0,1),D(0,0,-1)
M=None;G={}
def flat(L):
    for o in L:
        if isinstance(o,(list,tuple)): yield from flat(o)
        else: yield o
def add(g,*L): L=list(flat(L));G.setdefault(g,[]).extend(L);return L
B=lambda *L: add('breech',*L)
C=lambda *L: add('gun_in',*L)
R_=lambda *L: add('turret_in',*L)      # fixed to roof and walls: travel lock, sight hanger, counterbalance (they stay put when the gun elevates)
# ---- fast versions of two slow helpers, swapped in only while build() runs
def _sm(o,ang=30):
    me=o.data;me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if ang<180: me.set_sharp_from_angle(angle=rad(ang))
def _bevel(o,w,seg=2,ang=30):
    bm=bmesh.new();bm.from_mesh(o.data);e=[x for x in bm.edges if x.is_manifold and x.calc_face_angle(0)>rad(ang)]
    if e: bmesh.ops.bevel(bm,geom=e,offset=w,offset_type='OFFSET',segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
    bm.to_mesh(o.data);bm.free()
# ---- shape helpers, all in (x,s,h)
mt=lambda m: m if isinstance(m,bpy.types.Material) else M[m]
FX=lambda x=0: frame(P(x,0,0),LEFT)          # local (s, x, h)
FZ=lambda h=0: frame(P(0,0,h),UP,FWD)        # local (x, h, s)
FS=lambda s=0: frame(P(0,s,0),BACK)          # local (x, -s, h)   seen from the crew: +X = vehicle left ... x keeps its sign
def side(poly,x0,x1,mat,bev=.002,seg=2,n='plate',smooth=30): return prism(n,poly,x0,x1,FX(),mt(mat),bev,seg,smooth)
def plan(poly,h0,h1,mat,bev=.002,seg=2,n='plate',smooth=30): return prism(n,poly,h0,h1,FZ(),mt(mat),bev,seg,smooth)
def face(poly,s0,s1,mat,bev=.002,seg=2,n='plate',smooth=30): return prism(n,poly,-s1,-s0,FS(),mt(mat),bev,seg,smooth)
def bx(c,d,mat,bev=.002,seg=2,rot=None,n='box'):
    Mx=Matrix.Translation(P(*c))
    if rot: Mx=Mx@rot
    return boxo(n,Mx,(d[0],d[1],d[2]),mt(mat),min(bev,min(d)*.45),seg)
RX=lambda a: Matrix.Rotation(rad(a),4,'X')          # + lifts the rear end, i.e. nose down
RZ=lambda a: Matrix.Rotation(rad(a),4,'Z')
RY=lambda a: Matrix.Rotation(rad(a),4,'Y')
def cyl(p,ax,r,h,mat,ch=None,seg=32,r2=None,n='cyl'):
    ch=min(r,h)*.12 if ch is None else ch;r2=r if r2 is None else r2;return lathe(n,[(0,0),(0,r-ch),(ch*.6,r-ch*.2),(ch,r),(h-ch,r2),(h-ch*.4,r2-ch*.2),(h,r2-ch),(h,0)],P(*p),ax,mt(mat),seg,40)
def lat(p,ax,prof,mat,seg=48,n='lathe',smooth=32,closed=False): return lathe(n,prof,P(*p),ax,mt(mat),seg,smooth,closed)
def tb(pts,r,mat,seg=14,step=.01,smooth=True,n='tube',**k): return tube(n,[P(*p) for p in pts],r,mt(mat),seg,step,smooth=smooth,**k)
def rrect(w,h,r,n=5,cx=0,cy=0):
    out=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(n+1): a=rad(a0+90*k/n);out.append((cx+sx*(w/2-r)+r*cos(a),cy+sy*(h/2-r)+r*sin(a)))
    return out
def circ(r,n=32,cx=0,cy=0,a0=0): return [(cx+r*cos(a0+2*pi*k/n),cy+r*sin(a0+2*pi*k/n)) for k in range(n)]
def arc(cx,cy,r,a0,a1,n=12): return [(cx+r*cos(rad(a0+(a1-a0)*k/n)),cy+r*sin(rad(a0+(a1-a0)*k/n))) for k in range(n+1)]
def hx(p,ax,mat='ivory',d=.012,washer=False,h=None,rot=0): return hexbolt('bolt',P(*p),ax,mt(mat),d,washer,h,rot)
def sc(p,ax,mat='bare',r=.005,h=.0025,rot=.4): return slotscrew('screw',P(*p),ax,mt(mat),r,h,rot)
def ribbon(pts,wd,w,t,mat,smooth=True,step=.008,n='strap',closed=False,bev=None):
    """flat bar swept along pts: width w along wd, thickness t across"""
    Q=smooth_path([P(*p) for p in pts],step,closed) if smooth else [P(*p) for p in pts];wd=Vector(wd).normalized();m=len(Q);bm=bmesh.new();R=[];b=min(t,w)*.25 if bev is None else bev
    sec=[(-w/2+b,-t/2),(w/2-b,-t/2),(w/2,-t/2+b),(w/2,t/2-b),(w/2-b,t/2),(-w/2+b,t/2),(-w/2,t/2-b),(-w/2,-t/2+b)]
    for i,p in enumerate(Q):
        a=Q[(i-1)%m] if closed or i else Q[0];c=Q[(i+1)%m] if closed or i<m-1 else Q[-1];d=(c-a).normalized();nn=d.cross(wd).normalized();ww=nn.cross(d).normalized();R.append([bm.verts.new(p+ww*x+nn*y) for x,y in sec])
    for A_,B_ in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for j in range(8): bm.faces.new((A_[j],A_[(j+1)%8],B_[(j+1)%8],B_[j]))
    if not closed: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,mt(mat));_sm(o,35);return o
def sweep(sec,path,mat,n='pressed',smooth=40):
    """closed section [(u,h)] carried along the plan path [(x,s)]; u points to the left of the walking direction"""
    m=len(path);k=len(sec);bm=bmesh.new();R=[]
    for i,(x,s) in enumerate(path):
        a=path[max(i-1,0)];b=path[min(i+1,m-1)];dx,ds=b[0]-a[0],b[1]-a[1];l=math.hypot(dx,ds);nx,ns=-ds/l,dx/l
        R.append([bm.verts.new(P(x+nx*u,s+ns*u,h)) for u,h in sec])
    for A_,B_ in zip(R,R[1:]):
        for j in range(k): bm.faces.new((A_[j],A_[(j+1)%k],B_[(j+1)%k],B_[j]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,mt(mat));_sm(o,smooth);return o
def cushion(F_,poly,h,mat='leather',puff=.35,seed=0,crease=0):
    N_=len(poly);cx=sum(a for a,b in poly)/N_;cy=sum(b for a,b in poly)/N_;lev=[(0,.965),(h*.12,.992),(h*.34,1.0),(h*.60,.997),(h*.80,.975),(h*.92,.935),(h*.98,.87),(h,.74),(h*(1+puff*.10),.55),(h*(1+puff*.16),.33),(h*(1+puff*.18),.13)];bm=bmesh.new();R=[]
    for y,k in lev: R.append([bm.verts.new(F_@Vector((cx+(a-cx)*k,y+(noise.noise(Vector((a*14+seed,b*14,k*3)))*crease if y>h*.7 else 0),cy+(b-cy)*k))) for a,b in poly])
    for A_,B_ in zip(R,R[1:]):
        for j in range(N_): bm.faces.new((A_[j],A_[(j+1)%N_],B_[(j+1)%N_],B_[j]))
    bm.faces.new(R[0]);c=bm.verts.new(F_@Vector((cx,h*(1+puff*.18),cy)))
    for j in range(N_): bm.faces.new((R[-1][j],R[-1][(j+1)%N_],c))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('cushion',bm,mt(mat));_sm(o,60)
    return [o,tube('welt',[F_@Vector((cx+(a-cx)*1.004,h*.72,cy+(b-cy)*1.004)) for a,b in poly],.0018,mt(mat),6,.02,True)]
def chain(pts,mat='bare',L=.013,r=.0011):
    """small oval links along a path"""
    Q=smooth_path([P(*p) for p in pts],.002);out=[];acc=0;k=0;bm=bmesh.new()
    for a,b in zip(Q,Q[1:]):
        acc+=(b-a).length
        if acc<L*.62: continue
        acc=0;k+=1;d=(b-a).normalized();u=d.orthogonal().normalized();w=d.cross(u);q=(u*cos(k*pi/2+.3)+w*sin(k*pi/2+.3));nn=d.cross(q);R=[]
        for i in range(12):
            t=2*pi*i/12;c=b+d*cos(t)*L*.5+q*sin(t)*L*.27;o_=(d*cos(t)+q*sin(t)*1.6).normalized();R.append([bm.verts.new(c+(o_*cos(j*pi/3)+nn*sin(j*pi/3))*r) for j in range(6)])
        for i in range(12):
            for j in range(6): bm.faces.new((R[i][j],R[i][(j+1)%6],R[(i+1)%12][(j+1)%6],R[(i+1)%12][j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('chain',bm,mt(mat));_sm(o,60);return o
def split(v,f,F_):
    """cut the triangles along the line where the scalar field F_ is 0, so that two paints meet in a clean line; returns v,f,sign per face"""
    a=F_(v);a=np.where(np.abs(a)<1e-7,1e-7,a);A=a[f]>0;n=A.sum(1);mix=(n==1)|(n==2);keep=f[~mix];sk=A[~mix][:,0];T=f[mix];At=A[mix];lone=np.where(n[mix]==1,At.argmax(1),(~At).argmax(1));r=np.arange(len(T));a0,b0,c0=T[r,lone],T[r,(lone+1)%3],T[r,(lone+2)%3]
    E=np.concatenate([np.sort(np.stack([a0,b0],1),1),np.sort(np.stack([a0,c0],1),1)]);U,inv=np.unique(E,axis=0,return_inverse=True);inv=inv.reshape(-1);t=np.clip(a[U[:,0]]/(a[U[:,0]]-a[U[:,1]]),.04,.96)[:,None];nv=v[U[:,0]]*(1-t)+v[U[:,1]]*t
    p=len(v)+inv[:len(T)];q=len(v)+inv[len(T):];s0=At[r,lone];return np.concatenate([v,nv]),np.concatenate([keep,np.stack([a0,p,q],1),np.stack([p,b0,c0],1),np.stack([p,c0,q],1)]),np.concatenate([sk,s0,~s0,~s0])
def casting(k,mats,field=None):
    """npz mesh in the gun frame; field(points) > 0 -> second material"""
    d=np.load(ROOT+f'/full/gun_in_npz/{k}.npz');v,f=d['v'].astype(float),d['f'];mi=np.zeros(len(f),bool)
    fs=field if isinstance(field,(list,tuple)) else [field] if field else [];mi=np.zeros(len(f),int)
    for q,F_ in enumerate(fs):
        tag=len(v);old=f;v,f,m_=split(v,f,F_);n=len(old)
        # carry the earlier index over: every new face lies in one old face, found through the same order
        a_=F_(v[:tag]);a_=np.where(np.abs(a_)<1e-7,1e-7,a_);nn=(a_[old]>0).sum(1);mx=(nn==1)|(nn==2);mi=np.concatenate([mi[~mx],mi[mx],mi[mx],mi[mx]]);mi=np.where(m_,q+1,mi)
    W=np.stack([v[:,0],-(F0+v[:,1]),S.GUN_Z+v[:,2]],1)
    me=bpy.data.meshes.new(k);me.from_pydata(W.tolist(),[],f.tolist());o=link(bpy.data.objects.new(k,me))
    for m in mats: me.materials.append(M[m])
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();me.calc_loop_triangles()
    me.polygons.foreach_set('material_index',mi.astype(np.int32));me.polygons.foreach_set('use_smooth',[True]*len(f));me.set_sharp_from_angle(angle=rad(38));me.update();return o
def scale_marks(p0,p1,out,up,n,l,mat='ink',long=5):
    a,b=P(*p0),P(*p1);o_=Vector(out).normalized();u=Vector(up).normalized();L=[]
    for i in range(n):
        q=a.lerp(b,i/(n-1));k=l if i%long else l*1.7;o=boxo('decal_tick',frame(q+u*k*.5,o_,u),(.0007,.0004,k),mt(mat),0);o['lo']=0;L.append(o)
    return L
def nut_ring(p,ax,r,h,mat,n=24,dep=.004,wid=.42,ri=None):
    """ring nut with n spanner notches"""
    a=Vector(ax).normalized();u=a.orthogonal().normalized();w=a.cross(u);bm=bmesh.new();pr=[]
    for i in range(n):
        for f_,rr in((0,r),(1-wid-.08,r),(1-wid,r-dep),(.92,r-dep)): t=2*pi*(i+f_)/n;pr.append((t,rr))
    R=[]
    for z,k in((0,-.0015),(.0015,0),(h-.0015,0),(h,-.0015)): R.append([bm.verts.new(P(*p)+a*z+(u*cos(t)+w*sin(t))*(q+k)) for t,q in pr])
    ri=ri or r*.7;I=[[bm.verts.new(P(*p)+a*z+(u*cos(t)+w*sin(t))*ri) for t,q in pr] for z in(0,h)];m=len(pr)
    for A_,B_ in((R[0],R[1]),(R[1],R[2]),(R[2],R[3]),(R[3],I[1]),(I[1],I[0]),(I[0],R[0])):
        for j in range(m): bm.faces.new((A_[j],A_[(j+1)%m],B_[(j+1)%m],B_[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('ringnut',bm,mt(mat));_sm(o,30);return o
# =============================================================== recoiling mass
def breech():
    def fld(v):
        x,s,h=v.T;ax=np.abs(x);nn=np.array([noise.noise(Vector((a*60,b*60,c*60))) for a,b,c in v[::1]]) if 0 else np.sin(x*210+h*170)*np.sin(h*230+s*190)
        cc=np.hypot(x,h+.0035)-.0820;ch=np.maximum(ax-.0625,-.0035-h);ope=np.minimum(cc,ch)-.0098*np.exp(-np.maximum(s,0)/.0085)-.0008;sl=np.minimum(np.maximum(ax-.0735,np.abs(s-.168)-.0772),np.maximum(ax-.0812,np.abs(s-.148)-.0575))
        cav=-np.minimum(np.maximum(ope,s-.246)-.0012,sl-np.where(h<.115,.0024,.0012));bore=np.minimum(np.minimum(.0625-np.hypot(x,h),s-.2),.45-s);return np.maximum(np.maximum(cav,bore),np.minimum(.0800-np.hypot(x,h),.0165-np.abs(s-.2585)))+nn*.0003
    def pan0(v):
        x,s,h=v.T;return np.minimum(np.minimum(-.1335-x+np.sin(h*47)*.0006,.3035-s+np.sin(h*61+1)*.0008),np.minimum(h+.1572,x+.1600))
    B(casting('breech',('ivory','bare','patina'),(fld,pan0)))
    # pins for the travel lock, both sides
    for q in(-1,1): B(lat((q*.150,.368,.113),D(q,0,0),[(0,0),(0,.0165),(.012,.0165),(.0125,.0135),(.018,.0135),(.0185,.0172),(.0315,.0172),(.033,.0157),(.033,.0085),(.0305,.0075),(.0305,0)],'bare',32))
    # right side: cocking pin with its chain, boss, hole
    B(lat((-.1525,.143,.050),RIGHT,[(0,0),(0,.0085),(.010,.0085),(.0105,.0072),(.014,.0072),(.0145,.0088),(.034,.0088),(.0352,.0076),(.0352,.0050),(.0343,.0042),(.0343,.0018),(.0352,0)],'bare',28))
    B(tb([(-.164,.143,.050),(-.164,.134,.054),(-.164,.128,.050),(-.164,.131,.043),(-.164,.140,.0425)],.0016,'bare',6,.003));B(chain([(-.1642,.1335,.0428),(-.167,.127,.025),(-.172,.121,.003)],L=.012))
    B(lat((-.1525,.181,-.006),RIGHT,[(0,0),(0,.0125),(.0025,.0125),(.0030,.0088),(.0065,.0082),(.0088,.0055),(.0092,0)],'bare',28));B(cyl((-.1530,.206,.053),RIGHT,.0046,.0012,'black',.0002,16))
    o=B(tb([(-.1541,.03,.089),(-.1541,.095,.090)],.0006,'black',5,.02))
    # spring drum (closing spring) with its clamp band and lever
    cx,ch=.097,-.121;Rr=.0835
    B(lat((-.1515,cx,ch),RIGHT,[(0,0),(0,Rr-.004),(.0015,Rr-.0015),(.004,Rr),(.0285,Rr),(.031,Rr-.002),(.0325,Rr-.007),(.036,Rr-.0075),(.036,0)],'bare',96,smooth=28))
    B(lat((-.1870,cx,ch),RIGHT,[(0,0),(0,Rr-.006),(.0005,Rr-.0015),(.0025,Rr+.0005),(.0140,Rr+.0005),(.0150,Rr-.0005),(.0160,Rr+.0010),(.0405,Rr+.0010),(.0450,Rr-.0006),(.0478,Rr-.0035),(.0492,Rr-.0080),(.0490,Rr-.0120),(.0480,.055),(.0478,.030),(.0478,0)],'bare',96,smooth=30))
    B(lat((-.2345,cx+.002,ch-.001),RIGHT,[(0,0),(0,.0245),(.0085,.0245),(.0105,.0228),(.0108,.0135),(.0085,.0128),(.0085,0)],'bare',40))
    s6=prism('six',[(cx+.002+(.0092+.0022*cos(6*2*pi*k/60))*cos(2*pi*k/60),ch-.001+(.0092+.0022*cos(6*2*pi*k/60))*sin(2*pi*k/60)) for k in range(60)],-.2460,-.2405,FX(),mt('toolsteel'),.0008);B(s6);B(cyl((-.2458,cx+.002,ch-.001),RIGHT,.0024,.0012,'black',.0004,12))
    B(tb([(-.2375,cx-.030,ch+.006),(-.2415,cx-.034,ch+.030),(-.2415,cx-.022,ch+.043),(-.2415,cx-.010,ch+.035),(-.2375,cx-.012,ch+.022)],.0034,'bare',10,.004));B(cyl((-.2345,cx-.019,ch+.032),RIGHT,.0050,.007,'bare'),bx((-.2385,cx-.028,ch+.008),(.007,.012,.026),'toolsteel',.002))
    a0,a1=-152,-268;band=[(-.1885,cx+(Rr+.0045)*cos(rad(a0+(a1-a0)*k/14)),ch+(Rr+.0045)*sin(rad(a0+(a1-a0)*k/14))) for k in range(15)]
    band=[(-.1885,cx-.066,ch-.086)]+band[1:]+[(-.1865,cx+.012,ch+.092),(-.1845,cx+.026,ch+.104)];B(ribbon(band,RIGHT,.0135,.0075,'bare',step=.006))
    B(cyl((-.1555,cx+.015,ch+.114),RIGHT,.0112,.030,'bare'),cyl((-.1860,cx+.015,ch+.114),RIGHT,.0050,.006,'bare'))
    for q in(-1,1): B(tb([(-.1845,cx+.024,ch+.103+q*.004),(-.1845,cx+.034,ch+.108+q*.009),(-.1845,cx+.044,ch+.107+q*.007)],.0040,'bare',8,.004))
    B(bx((-.185,cx-.071,ch-.092),(.018,.013,.016),'bare',.002))
    # operating lever with its ball
    B(cyl((-.199,cx+.066,ch-.052),RIGHT,.0165,.020,'bare'),ribbon([(-.209,cx+.066,ch-.052),(-.211,cx+.088,ch-.072),(-.214,cx+.118,ch-.095),(-.216,cx+.150,ch-.108)],RIGHT,.012,.017,'toolsteel'),tb([(-.216,cx+.146,ch-.107),(-.217,cx+.215,ch-.132)],.0072,'toolsteel'))
    B(lat((-.217,cx+.205,ch-.128),D(-.01,.93,-.36),[(0,0),(.001,.008),(.004,.0125),(.012,.0165),(.020,.0165),(.028,.0125),(.031,.007),(.032,0)],'bare',28))
    # cover strip on the rear face, latch and small bracket in front, black stop under the ring, identity dots
    B(face(rrect(.0265,.128,.002,2,-.1405,-.086),-.0030,.0015,'toolsteel',.0008));B(sc((-.133,-.0028,-.032),BACK),sc((-.133,-.0028,-.140),BACK))
    B(bx((-.1605,.285,-.088),(.018,.024,.036),'toolsteel'),cyl((-.168,.283,-.071),UP,.0045,.012,'bare'),hx((-.169,.285,-.095),RIGHT,'bare',.006))
    B(bx((-.1650,.290,-.137),(.024,.020,.020),'toolsteel',.003),side([(.292,-.128),(.322,-.123),(.300,-.147)],-.178,-.171,'toolsteel',.0015),cyl((-.176,.295,-.136),RIGHT,.0055,.005,'bare'))
    B(bx((.030,.040,-.1645),(.052,.030,.014),'black',.004))
    for x,h in((.109,-.010),(-.112,.046)): B(cyl((x,.0003,h),BACK,.0030,.0007,'black',.0002,12))
    # shaft of the extractor, end caps
    B(lat((.1530,.086,-.114),LEFT,[(0,0),(0,.021),(.004,.0205),(.005,.0135),(.012,.0130),(.0135,.0115),(.0135,0)],'bare',36));B(hx((.1660,.086,-.114),LEFT,'bare',.010))
    for q in(-1,1):   # two extractor arms with claws at the chamber
        B(side([(.2345,-.075),(.2420,-.075),(.2425,-.010),(.2405,.020),(.2440,.0225),(.2440,.0290),(.2350,.0290),(.2325,.010)],*sorted((q*.0590,q*.0720)),'bare',.0012),cyl((q*.0640,.2382,-.066),D(q,0,0),.0045,.013,'bare'))
    # left lug: block with bronze shoes sliding in the guard, hole for the recuperator rod
    B(cut(bx((.206,.372,-.028),(.066,.066,.086),'ivory',.004),cyl((.224,.30,-.026),FWD,.0205,.2,'ivory')));B(bx((.2425,.372,-.084),(.034,.062,.0135),'brass',.002),bx((.226,.372,-.080),(.020,.050,.040),'ivory',.003))
    B(lat((.224,.334,-.026),BACK,[(0,0),(0,.029),(.013,.029),(.015,.027),(.015,.0145),(.022,.0145),(.0235,.013),(.0235,0)],'bare',6))
    for s_ in(.350,.394): B(sc((.2585,s_,-.084),LEFT,'bare',.0045))
    # buffer rod through the slotted lug: collar, big nut facing the crew, bolt in its middle
    ny,nh,ns=-.232,-.003,.3030;B(lat((ny,ns+.020,nh),FWD,[(0,0),(0,.0365),(.004,.0375),(.034,.0345),(.036,.0268),(.070,.0268),(.070,0)],'ivory',48))
    B(lat((ny,ns+.0850,nh),FWD,[(0,0),(0,.0262),(.002,.0272),(.066,.0272),(.068,.0262),(.068,.0215),(.200,.0215),(.200,0)],'toolsteel',40))
    B(prism('nut',[(ny+.0425*cos(k*pi/3),nh+.0425*sin(k*pi/3)) for k in range(6)],-(ns+.0260),-ns,FS(),M['ivory'],.0022,2));B(tube('groove',[P(ny+.0178*cos(t),ns-.0002,nh+.0178*sin(t)) for t in [2*pi*k/28 for k in range(28)]],.0009,M['toolsteel'],6,.02,True))
    B(hx((ny,ns+.0004,nh),BACK,'ivory',.0185,h=.013,rot=.22))
    for a in(55,122,235,302): B(cyl((ny+.0275*cos(rad(a)),ns+.0002,nh+.0275*sin(rad(a))),BACK,.0026,.0007,'black',.0002,12))
    # piston rod of the recuperator, same way on the left
    B(cyl((.224,.400,-.026),FWD,.0275,.014,'ivory'))
    B(tb([(.224,.335,-.026),(.224,.62,-.026)],.0170,'bare',28,smooth=False))
    # barrel root going into the cradle
    B(lat((0,.655,0),FWD,[(0,0),(0,.1150),(.52,.1150),(.52,0)],'bare',72))
def wedge():
    W=lambda *L: add('breech_wedge',*L);W(casting('wedge',('bare',)))
    W(cyl((0,.2408,0),FWD,.0296,.0032,'toolsteel',.0006,48),cyl((0,.2436,0),FWD,.0034,.0008,'brass',.0002,16))
    for a in(45,165,285): W(sc((.0205*cos(rad(a)),.2437,.0205*sin(rad(a))),FWD,'bare',.0042,.0012,a))
    for q in(-1,1): W(bx((q*.052,.168,-.1535),(.018,.050,.012),'toolsteel',.003))
    W(lat((0,.168,-.1490),DOWN,[(0,0),(0,.020),(.004,.020),(.006,.018),(.006,.009),(.003,.008),(.003,0)],'toolsteel',32))
# =============================================================== cradle
def cradle():
    # rear plate with the opening round the ring
    out=[(-.268,.151),(-.262,.158),(.255,.158),(.290,.128),(.300,.110),(.300,-.080),(.270,-.115),(.190,-.130),(.120,-.165),(.040,-.182),(-.040,-.182),(-.120,-.165),(-.190,-.142),(-.265,-.100),(-.290,-.075),(-.290,.130)]
    p=face(out,.600,.624,'ivory',.004,3);cut(p,cyl((0,.5,0),FWD,.1625,.2,'ivory',.001,72),cyl((.224,.5,-.026),FWD,.0705,.2,'ivory',.001,48),cyl((-.232,.5,-.003),FWD,.0632,.2,'ivory',.001,48));C(p)
    for x,h in((-.268,.105),(.268,.105),(-.205,.140),(.205,.140),(-.268,-.078),(.165,-.118),(-.165,-.128)): C(hx((x,.601,h),BACK,'ivory',.014,rot=x*9))
    # box behind the plate: sides, bottom, top plate with sloped edges
    t=plan([(-.226,.590),(.226,.590),(.214,.945),(.150,.975),(-.150,.975),(-.214,.945)],.146,.160,'ivory',.003)
    cs=[prism('c',rrect(.030,.190,.0145,6,q*.142+.0,.868),.10,.20,FZ(),M['ivory'],0) for q in(1,-1)];cut(t,*cs);C(t)
    for q in(1,-1):
        C(side([(.592,.150),(.940,.150),(.985,.110),(.985,-.120),(.900,-.200),(.592,-.200)],*sorted((q*.2115,q*.2235)),'ivory',.003))
        w=q*.142;R_=[(w+.017*cos(a_),.868+(.080 if sin(a_)>0 else -.080)+.017*sin(a_)) for a_ in [2*pi*k/28 for k in range(28)]]
        C(tube('rim',[P(x,s,.1605) for x,s in R_],.0028,M['ivory'],8,.02,True));C(plan(rrect(.040,.21,.01,3,w,.868),.118,.124,'black',.001))
        C(ribbon([(w,.930,.120),(w,.905,.150),(w,.880,.178),(w,.872,.205)],LEFT,.014,.010,'black'),cyl((w-.010,.872,.205),LEFT,.012,.020,'black'))
    C(plan([(-.213,.77),(.213,.77),(.213,.90),(-.213,.90)],-.206,-.194,'ivory',.003))
    # tube round the barrel up to the mantlet, collar with bolts
    C(lat((0,.940,0),FWD,[(0,.1205),(0,.188),(.012,.192),(.030,.192),(.034,.176),(.190,.176),(.196,.200),(.262,.200),(.270,.192),(.270,.1205)],'ivory',72,closed=True))
    for k in range(12): a=2*pi*(k+.5)/12;C(hx((.184*cos(a),.9405,.184*sin(a)),BACK,'ivory',.011,rot=k))
    # traverse/elevation lock of the frame: handwheel 5 on its bearing, cross link, two posts
    hs=.752;C(plan([(-.062,.739),(.056,.739),(.056,.815),(-.062,.815)],.158,.168,'ivory',.003),weld('w',[P(-.062,.739,.1605),P(.056,.739,.1605)],.007,M['ivory'],3))
    C(side([(.765,.166),(.765,.196)]+arc(.790,.196,.025,180,0,10)+[(.815,.166)],-.052,.046,'black',.003),cyl((-.003,.800,.190),BACK,.0165,.034,'black'))
    lob=[((.0355+.0035*cos(6*t))*cos(t)-.003,.190+(.0355+.0035*cos(6*t))*sin(t)) for t in [2*pi*k/96 for k in range(96)]];C(face(lob,hs-.016,hs+.020,'black',.0035,3),cyl((-.003,hs-.015,.190),BACK,.0165,.0065,'black'),cyl((-.003,hs-.0205,.190),BACK,.0070,.003,'bare'))
    C(text('t5','5',frame(P(-.003,hs-.0163,.1655),BACK),.014,M['inkwhite'],.0006));
    for q in(1,-1): r=text('decal_fr','_____',frame(P(-.003,hs-.0162,.1655-.0055*q-.0+.003),BACK),.007,M['inkred'],.0004);r['lo']=0;C(r)
    for a0,a1 in((20,70),(110,160)): C(tb([(-.003+.0235*cos(rad(a0+(a1-a0)*k/8)),hs-.0163,.190+.0235*sin(rad(a0+(a1-a0)*k/8))) for k in range(9)],.0009,'inkred',5,.004))
    C(ribbon([(-.225,.915,.208),(-.05,.915,.210),(.10,.915,.210),(.232,.915,.208)],FWD,.018,.008,'black'))
    for x in(-.142,.142,.06): C(cyl((x,.915,.200),UP,.0075,.020,'black'),hx((x,.915,.219),UP,'black',.007))
    for q in(1,-1):
        C(bx((q*.238,.915,.170),(.056,.060,.034),'black',.004),bx((q*.238,.915,.150),(.070,.078,.012),'ivory',.003),cyl((q*.238,.915,.186),UP,.0165,.020,'black'),cyl((q*.238,.915,.204),UP,.011,.012,'black'),ribbon([(q*.238,.915,.211),(q*.245,.888,.212),(q*.262,.862,.200)],UP,.012,.007,'black'))
        C(bx((q*.222,.915,.118),(.026,.060,.060),'ivory',.004))
    # two red oil cups, the wire going in beside them, nameplates of bolts along the edge
    for x in(-.010,-.105): C(lat((x,.640,.159),UP,[(0,0),(0,.0085),(.003,.0085),(.004,.0060),(.010,.0060),(.012,.0045),(.0135,0)],'red',20))
    C(tb([(-.165,.681,.160),(-.172,.684,.1685),(-.208,.698,.175),(-.250,.715,.198),(-.264,.724,.232),(-.244,.724,.285),(-.232,.716,.322)],.0040,'greycable',10),lat((-.165,.681,.158),UP,[(0,0),(0,.010),(.004,.010),(.005,.007),(.009,.0065),(.009,0)],'ivory',20))
    # rear left corner: signal lamp box beside a round flange, on the front end of the guard arm
    lx,ls,lh=.3035,.622,.102;C(bx((lx,ls,lh),(.0215,.032,.056),'black',.003),face(rrect(.0105,.031,.005,6,lx,lh),ls-.0185,ls-.0150,'lensred',.0014),bx((lx,ls-.0165,lh+.0205),(.014,.002,.004),'black',.0006),bx((lx,ls-.0165,lh-.0205),(.014,.002,.004),'black',.0006))
    C(lat((.2745,.628,lh-.002),BACK,[(0,0),(0,.0275),(.005,.0275),(.007,.0255),(.020,.0235),(.022,.0215),(.022,0)],'ivory',36),cyl((.2745,.608,lh-.002),BACK,.0090,.003,'black'),bx((.285,.640,lh-.002),(.060,.020,.066),'ivory',.004),bx((.262,.625,lh-.002),(.040,.10,.040),'ivory',.004))
    for h in(-.030,.030): C(hx((lx-.004,ls-.0145,lh+h*1.02),BACK,'ivory',.0045))
# =============================================================== recoil buffer, recuperator, lower cylinder
def cylinders():
    x,h=-.232,-.003
    C(lat((x,.4660,h),FWD,[(0,.0445),(0,.0560),(.002,.0582),(.024,.0590),(.024,.0445)],'ivory',72,closed=True),nut_ring((x,.4895,h),FWD,.0645,.0115,'ivory',34,.0024,.26,.046));C(lat((x,.480,h),FWD,[(0,.0282),(0,.0465),(.004,.0465),(.004,.0282)],'black',48,closed=True),lat((x,.474,h),FWD,[(0,.0282),(0,.034),(.0015,.036),(.008,.036),(.008,.0282)],'black',40,closed=True))
    for a in range(8): C(boxo('flat',frame(P(x+.0570*cos(a*pi/4+.2),.478,h+.0570*sin(a*pi/4+.2)),LEFT*cos(a*pi/4+.2)+UP*sin(a*pi/4+.2),FWD),(.020,.0040,.017),M['ivory'],.0012))
    for a in range(0,360,60): C(cyl((x+.041*cos(rad(a+20)),.4805,h+.040*sin(rad(a+20))),BACK,.0030,.0010,'black',.0003,12))
    C(lat((x,.500,h),FWD,[(0,0),(0,.0590),(.004,.0615),(.074,.0625),(.108,.0660),(.111,.0680),(.130,.0680),(.133,.0660),(.139,.0605),(.505,.0580),(.512,.050),(.512,0)],'ivory',72))
    C(tb([(x-.040,.535,h-.042),(x-.034,.545,h-.049)],.006,'ivory',8));s=text('decal_ba','braun ark',frame(P(x-.0560,.725,h+.020),D(-1,0,.36)),.017,M['ink'],.0006);s['lo']=0;C(s)
    # brackets that hold the buffer in the cradle
    C(lat((x,.920,h),FWD,[(0,.0555),(0,.068),(.003,.071),(.030,.071),(.033,.068),(.033,.0555)],'ivory',48,closed=True),bx((-.222,.936,h-.02),(.022,.032,.10),'ivory',.004))
    # recuperator on the left: flat cast end cover with a cross-shaped eye and two bolts, collar
    x,h=.224,-.026
    C(lat((x,.523,h),FWD,[(0,.0172),(0,.0672),(.0025,.0700),(.0735,.0700),(.0745,.0820),(.0775,.0843),(.0935,.0843),(.0970,.0820),(.0985,.0700),(.470,.0690),(.478,.060),(.478,.0172)],'ivory',72,closed=True))
    C(lat((x,.519,h),FWD,[(0,.0172),(0,.0260),(.002,.0280),(.006,.0280),(.006,.0172)],'ivory',32,closed=True))
    cp=[(-.0060,.0195),(.0060,.0195),(.0060,.0060),(.0195,.0060),(.0195,-.0060),(.0060,-.0060),(.0060,-.0195),(-.0060,-.0195),(-.0060,-.0060),(-.0195,-.0060),(-.0195,.0060),(-.0060,.0060)]
    Fm=frame(P(x+.0290,.5232,h+.0330),BACK)@Matrix.Rotation(rad(12),4,'Y');C(prism('cross',cp,-.001,.0085,Fm,M['ivory'],.0014));C(cyl((x+.029,.5150,h+.033),BACK,.0048,.0030,'black',.0004,16))
    C(face([(x+.0300,h-.004),(x+.0590,h-.004),(x+.0560,h-.030),(x+.0420,h-.048),(x+.0300,h-.052)],.5165,.5240,'ivory',.0018))
    for dx,dz in((.0445,-.0140),(.0400,-.0330)): C(hx((x+dx,.5168,h+dz),BACK,'ivory',.0115,rot=dx*30))
    C(bx((x+.0240,.518,h-.026),(.0100,.016,.074),'ivory',.0025))
    C(lat((x,.930,h),FWD,[(0,.0685),(0,.080),(.003,.083),(.030,.083),(.033,.080),(.033,.0685)],'ivory',48,closed=True),bx((.222,.946,h),(.022,.032,.11),'ivory',.004))
    # lower cylinder below the barrel (seen in the breech photo)
    x,h=-.088,-.202
    C(lat((x,.446,h),FWD,[(0,0),(0,.034),(.003,.038),(.012,.0440),(.016,.0545),(.018,.0575),(.031,.0575),(.034,.0545),(.036,.0500),(.205,.0500),(.207,.0545),(.285,.0545),(.288,.0515),(.288,0)],'ivory',64))
    for a in(-60,0,60,120,180,240): C(hx((x+.0510*cos(rad(a)),.4625,h+.0510*sin(rad(a))),BACK,'ivory',.0065,rot=a))
    C(bx((x-.010,.690,h-.055),(.035,.050,.020),'ivory',.004),cyl((x-.010,.690,h-.064),DOWN,.010,.014,'ivory'))
    for s_ in(.625,.715): C(bx((x,s_,h+.052),(.070,.028,.030),'ivory',.004))
    # trigger safety box on its bracket
    C(plan([(-.274,.606),(-.158,.606),(-.158,.520),(-.176,.500),(-.246,.500),(-.262,.520)],.0990,.1045,'ivory',.0018))
    for x0 in(-.176,-.256): C(side([(.512,.1000),(.604,.1000),(.604,.052),(.590,.052)],x0-.003,x0+.003,'ivory',.0012))
    C(weld('w',[P(-.166,.5985,.1055),P(-.272,.5985,.1055)],.006,M['ivory'],5))
    bxx,bs,bh=-.2135,.5425,.1280;C(bx((bxx,bs,bh),(.062,.115,.0445),'black',.0035,3),bx((bxx,bs,bh+.0220),(.0645,.118,.0045),'black',.0016))
    for a in(-.0255,.0255):
        for s_ in(.4935,.5915): C(sc((bxx+a,s_,bh+.0242),UP,'bare',.0036,.0022,a*30+s_*9))
    C(lat((-.1965,bs-.0570,bh-.0015),BACK,[(0,0),(0,.0118),(.0025,.0118),(.003,.0092),(.0085,.0092),(.0105,.0075),(.0115,.0035),(.0118,0)],'redknob',32),bx((-.2310,bs-.0580,bh-.001),(.0225,.0045,.038),'black',.0014))
    f=text('decal_tl','_',frame(P(-.1965,bs-.0578,bh+.0160),BACK),.016,M['inkred'],.0004);f['lo']=0;C(f);C(cyl((-.2440,bs-.024,bh+.006),RIGHT,.0085,.012,'black'),bx((-.2465,bs+.020,bh-.002),(.007,.030,.022),'black',.002))
    C(ribbon([(-.182,.515,.124),(-.176,.500,.123),(-.173,.482,.112),(-.172,.470,.098),(-.172,.462,.090)],D(.2,.1,1),.010,.006,'black'),lat((-.172,.466,.092),D(.15,-.85,-.35),[(0,0),(0,.0065),(.008,.0075),(.012,.0070),(.013,0)],'bakelite',20))
    C(tb([(-.248,.596,.121),(-.262,.630,.128),(-.285,.665,.120),(-.301,.690,.103),(-.294,.700,.084),(-.262,.700,.088),(-.228,.705,.097)],.0040,'hose',10))
# =============================================================== recoil guard, rails, cartridge bag
def press_sec(h0,h1,t=.0045,r=.0115,out=1):
    """pressed sheet with a rolled bead along both edges, open side away from the breech"""
    a=[(0,h0+r*2)]+[(r*1.0+ -r*cos(rad(k))+0,h0+r-r*sin(rad(k))) for k in range(0,181,20)]+[(2*r,h0+r*1.35),(2*r-t,h0+r*1.35)]+[(r-(r-t)*cos(rad(k)),h0+r-(r-t)*sin(rad(k))) for k in range(180,-1,-20)]+[(t,h0+r*2)]
    b=[(t,h1-r*2)]+[(r-(r-t)*cos(rad(k)),h1-r+(r-t)*sin(rad(k))) for k in range(0,181,20)]+[(2*r-t,h1-r*1.35),(2*r,h1-r*1.35)]+[(r-r*cos(rad(k)),h1-r+r*sin(rad(k))) for k in range(180,-1,-20)]+[(0,h1-r*2)]
    return [(q*out,h) for q,h in a+b]
RB=-.634      # inner face of the rear cross bar (spec v -0.630)
XL=.279       # inner face of the left guard
def guard():
    pathL=[(XL,-.262),(XL,-.30),(XL,-.36),(XL,-.42),(XL,-.48),(XL,-.53),(XL,RB+.075)]+[(XL-.075+.075*cos(rad(a)),RB+.075-.075*sin(rad(a))) for a in range(10,91,10)]+[(x,RB) for x in(.16,.10,.04,-.02,-.08,-.14)]+[(-.195,RB)]+[(-.195-.075*sin(rad(a)),RB+.075-.075*cos(rad(a))) for a in range(10,91,10)]+[(-.270,RB+.105)]
    o=sweep([(.0045-u,h) for u,h in press_sec(-.158,.057,out=1)],pathL,'ivory');C(o);wobble(o,.0012,5,3)
    # recoil scale: recess frame, steel bar, slider, hexagon end; stencil
    y=-.0555
    C(tube('bead',[P(XL-.001,s,h) for s,h in rrect(.205,.037,.012,4,-.412,y)],.0032,M['ivory'],8,.02,True))
    C(side([(-.503,y-.011),(-.345,y-.011),(-.340,y-.0165),(-.324,y-.0165),(-.316,y),(-.324,y+.0165),(-.340,y+.0165),(-.345,y+.011),(-.503,y+.011)],XL-.0115,XL-.004,'toolsteel',.0012))
    C(prism('nut',circ(.0098,6,-.331,y),XL-.0122,XL-.0110,FX(),M['black'],.0002),bx((XL-.0125,-.385,y),(.004,.040,.0155),'goldbrown',.001),bx((XL-.0130,-.448,y),(.0045,.022,.0175),'bare',.001));C(sc((XL-.0112,-.490,y),RIGHT,'bare',.0052,.002))
    C(scale_marks((XL-.0118,-.480,y-.0095),(XL-.0118,-.355,y-.0095),RIGHT,UP,26,.0035,'ink'))
    t=text('decal_ba','braun ark',frame(P(XL-.0008,-.405,-.106),RIGHT),.021,M['ink'],.0006);t['lo']=0;C(t)
    # leather pad on the rear bar, screwed
    Fp=frame(P(-.02,RB+.001,-.058),FWD);C(cushion(Fp,[(.0725,-.072)]+[(.0725*cos(rad(a)),.012+.066*sin(rad(a))) for a in range(0,181,12)]+[(-.0725,-.072)]+[(-.0725+.145*k/8,-.072) for k in range(1,8)],.020,'leatherred',.25,1,.002))
    C(tube('stitch',[Fp@Vector((a*.90,.0212,-.002+(b)*.90)) for a,b in [(.0725,-.070)]+[(.0725*cos(rad(a)),.012+.066*sin(rad(a))) for a in range(0,181,12)]+[(-.0725,-.070)]],.0007,M['canvas'],5,.01))
    # flange between sheet and casting
    fl=side([(-.268,.066),(-.252,.066),(-.252,-.246),(-.268,-.246)],.264,.306,'ivory',.003);C(fl)
    for h in(.045,.005,-.035,-.125,-.165,-.205): C(hx((.2955,-.267,h),BACK,'ivory',.010,rot=h*50))
    C(weld('w',[P(.2795,-.2695,.040),P(.2795,-.2695,-.140)],.006,M['ivory'],9))
    # casting: wall, rising top edge, slide channel for the lug, arm to the cradle
    top=[(-.255,.060),(-.215,.066),(-.17,.073),(-.10,.084),(0,.103),(.13,.129),(.22,.146),(.30,.154),(.46,.157),(.600,.157)]
    w=side(top+[(.600,.082),(.49,.083),(.365,.094),(.325,.090),(.300,.080),(.287,.058),(.290,.036),(.299,.020),(.312,-.012),(.300,-.080),(.285,-.092),(.055,-.100),(.040,-.106),(.036,-.118),(.036,-.246),(-.255,-.246)],.2850,.2930,'ivory',.0025);C(w)
    C(ribbon([(.2745,s,h-.004) for s,h in top],LEFT,.034,.0085,'ivory',step=.02));C(ribbon([(.2865,s,h-.0125) for s,h in top[:-1]],LEFT,.010,.012,'ivory',step=.02))
    C(side([(-.250,.036),(.285,.036),(.297,.020),(.308,-.012),(.297,-.078),(.283,-.0905),(.050,-.0985),(.034,-.106),(.034,-.244),(-.250,-.244)],.2915,.2965,'ivory',.0028))      # thicker lower half outside
    C(side([(-.250,.024),(.075,.026),(.258,.026),(.262,.036),(.262,.040),(-.250,.034)],.2660,.2860,'ivory',.002))                       # upper rib
    C(side([(-.250,-.058),(.262,-.058),(.262,-.074),(-.250,-.074)],.2610,.2860,'ivoryworn',.0022),side([(-.250,-.093),(.262,-.093),(.262,-.0975),(.050,-.0985),(.036,-.106),(.036,-.128),(-.250,-.128)],.2610,.2860,'ivoryworn',.0022))
    C(side([(-.248,-.0735),(.260,-.0735),(.260,-.0935),(-.248,-.0935)],.2800,.2856,'toolsteel',.0008));C(side([(-.250,.026),(-.238,.026),(-.238,-.060),(-.250,-.060)],.268,.286,'ivory',.002))
    C(side([(-.250,.034),(-.250,.062),(-.166,.0735),(-.166,.0345)],.2680,.2860,'ivory',.0035))                                       # raised end field, then the deep trough
    for s_ in(-.236,-.207): C(bx((.2700,s_,.0685+(s_+.236)*.2),(.024,.017,.020),'ivory',.0030),cyl((.2700,s_,.0785+(s_+.236)*.2),UP,.0045,.003,'ivory'))
    C(ribbon([(.2790,s_,h) for s_,h in((-.166,.0385),(-.06,.0395),(.02,.0405),(.10,.0405),(.255,.0400))],LEFT,.013,.0050,'ivory',step=.02))
    # block with nut, stud and counter plate; web above it; small plate with three marks
    C(bx((.2690,.005,.0455),(.035,.034,.039),'ivory',.0035,3),prism('nut',[(.2655+.0165*cos(k*pi/3+.25),.0465+.0165*sin(k*pi/3+.25)) for k in range(6)],-.0320,-.0210,FS(),M['ivory'],.0015),cyl((.2655,.031,.0465),FWD,.0100,.0280,'black',.0008),bx((.2690,.0560,.0455),(.035,.011,.037),'ivory',.0020),cyl((.2655,.060,.0465),FWD,.0062,.013,'bare',.0008))
    C(side([(-.004,.062),(.006,.062),(.006,.0975),(-.004,.0955)],.2650,.2860,'ivory',.0020),bx((.2835,.059,.0830),(.0050,.044,.017),'ivory',.0010))
    for s_ in(.033,.046,.059): C(cyl((.2811,s_+.013,.0835),RIGHT,.0017,.0008,'black',.0002,8))
    for h0,up,x,sd in((-.0738,1,.2609,3),(-.0932,-1,.2609,8)):      # rust along both lips of the slide channel, ragged patches (flat marks for the texture)
        n=150;w=[max(0,noise.noise(Vector((k*.085,sd*3.1,0)))*.011+noise.noise(Vector((k*.31,sd,2)))*.007+noise.noise(Vector((k*.9,sd,5)))*.003+.0022-.0035*(k/n)) for k in range(n+1)];q=[-.249+.300*k/n for k in range(n+1)];k=0
        while k<n:
            e=k
            while e<n and w[e]>.0004: e+=1
            if e-k>3: o=side([(q[i_],h0) for i_ in range(k,e)]+[(q[i_],h0+up*w[i_]) for i_ in range(e-1,k-1,-1)],x,x+.0030,'rusty',0);o['lo']=0;C(o)
            k=max(e,k)+1
    # opening gear of the semi-automatic: bracket plate with an arched field, curved cam rail, three stop blocks, latch, tray with a pin
    pl=side(rrect(.240,.128,.008,4,-.087,-.180),.2625,.2850,'ivory',.0022);cut(pl,prism('c',[(-.200,-.1475),(-.200,-.1185)]+arc(-.004,-.1355,.0170,90,0,6)+[(.0130,-.1475)],.2,.2665,FX(),M['ivory'],0),prism('c',rrect(.064,.034,.012,6,-.037,-.1935),.2,.2690,FX(),M['ivory'],0),prism('c',[(-.156,-.1815),(-.153,-.1745),(-.112,-.1690),(-.120,-.1765)],.2,.2760,FX(),M['ivory'],0));C(pl)
    for a,b,h0,h1 in((-.167,-.119,-.1480,-.1285),(-.055,-.005,-.1500,-.1275)): C(side([(a,h0),(a,h1),(b,h1),(b,h0)],.2545,.2675,'ivory',.0018))
    C(side([(-.1165,-.149),(-.1165,-.1295),(-.0575,-.1295),(-.0575,-.149)],.2600,.2675,'ivory',.0012),lat((.2604,-.108,-.1395),RIGHT,[(0,.0042),(.0014,.0038),(.0024,.0022),(.0027,0)],'ivory',16))
    for a in(-.1705,-.0585): C(cyl((.2622,a,-.147),UP,.0016,.010,'ivory',.0003,10))
    C(cyl((.2695,-.0375,-.1835),RIGHT,.0078,.0030,'ivory',.0010,24),tube('trayrim',[P(.2632,a,b) for a,b in rrect(.0665,.0365,.013,5,-.037,-.1935)],.0022,M['ivory'],8,.02,True))
    for s_ in(-.198,.0235):
        for h in(-.1420,-.1880,-.2320): C(lat((.2632,s_,h),RIGHT,[(0,.0056),(.0018,.0056),(.0026,.0048),(.0028,0)],'ivory',20))
    cam=[(-.232,-.236),(-.218,-.212),(-.200,-.188),(-.184,-.168),(-.170,-.1575),(-.152,-.1525),(-.10,-.1530),(-.04,-.1555),(.0125,-.1580)]
    C(ribbon([(.2550,s_,h) for s_,h in cam],LEFT,.0205,.0060,'ivory',step=.006));C(ribbon([(.2522,s_,h+.0036) for s_,h in cam[4:]],LEFT,.0125,.0016,'bare',step=.01))
    C(side([(-.233,-.240),(-.214,-.208),(-.196,-.185),(-.180,-.168),(-.166,-.1600),(-.160,-.166),(-.163,-.190),(-.186,-.226),(-.200,-.2395)],.2585,.2650,'ivory',.0016))
    C(tb([(.2624,-.092,-.170),(.2622,-.085,-.182),(.2622,-.084,-.196),(.2622,-.089,-.208),(.2626,-.083,-.214)],.0011,'ivory',6,.004))
    C(bx((.2770,-.134,-.1755),(.004,.044,.014),'black',.001))
    for a,b in((-.163,-.112),(-.054,-.003)): C(bx((.2720,(a+b)/2,-.2420),(.016,b-a,.014),'ivory',.0018))
    C(bx((.274,.018,-.2465),(.016,.014,.010),'bare',.002))
    # outer side: torsion spring housing and ring pull of the latch
    C(cyl((.297,-.150,-.190),FWD,.0135,.120,'ivory'),cyl((.297,-.162,-.190),FWD,.0060,.150,'bare'),tb([(.2945,-.03,-.150),(.306,-.03,-.150),(.312,-.03,-.160)],.0025,'bare',8,.004),tube('ring',[P(.312,-.03+.013*cos(t),-.173+.013*sin(t)) for t in [2*pi*k/20 for k in range(20)]],.0018,M['bare'],8,.02,True))
    # hose clipped to the outside of the guard
    C(tb([(.292,.222,.1165),(.300,.214,.1165),(.3045,.208,.106),(.3045,.206,.085),(.3045,.210,.063),(.3045,.232,.036),(.3045,.251,.005),(.3045,.259,-.030),(.3050,.254,-.085),(.3065,.232,-.16),(.308,.205,-.235),(.310,.185,-.30)],.0036,'greycable',10))
    for q in((.3035,.207,.070),(.3045,.2565,-.060)): C(bx((q[0]-.002,q[1],q[2]),(.016,.022,.010),'ivory',.0025),sc((q[0]+.0058,q[1]-.0072,q[2]),LEFT,'ivory',.0030))
    # right side: bent tube rail with clamp and arm to the cradle
    rail=[(-.294,-.612,-.100),(-.290,-.55,-.112),(-.283,-.49,-.123),(-.264,-.36,-.138),(-.262,-.23,-.140),(-.266,-.16,-.142),(-.277,-.10,-.151),(-.289,-.04,-.178),(-.295,.02,-.202),(-.295,.085,-.209),(-.296,.15,-.188),(-.300,.22,-.150),(-.306,.29,-.112),(-.310,.345,-.088)]
    C(tb(rail,.0210,'ivory',28,.012))
    C(lat((-.294,-.606,-.099),BACK,[(0,0),(0,.031),(.004,.034),(.012,.034),(.016,.031),(.016,0)],'ivory',36),bx((-.268,-.620,-.066),(.052,.020,.070),'ivory',.004));C(weld('w',[P(-.294+.024*cos(t),-.604,-.099+.024*sin(t)) for t in [2*pi*k/16 for k in range(16)]],.006,M['ivory'],11,True))
    C(bx((-.309,.349,-.0880),(.050,.066,.080),'ivory',.010,3),bx((-.3330,.350,-.0880),(.008,.046,.078),'ivory',.0035),bx((-.292,.349,-.0880),(.030,.084,.062),'ivory',.006))
    for h in(-.0635,-.1110): C(lat((-.3365,.345,h),RIGHT,[(0,0),(0,.0125),(.0015,.0135),(.0070,.0135),(.0090,.0115),(.0095,0)],'ivory',28))
    C(cyl((-.2950,.390,-.052),BACK,.0115,.010,'ivory'))
    C(side([(.355,-.055),(.420,-.050),(.590,-.040),(.590,-.120),(.520,-.128),(.355,-.128)],-.2980,-.2820,'ivory',.004))
    # toothed elevation arc on the cradle, right
    Rt=.7655;a0,a1=4.6,20.0;PT=1.48;n=int((a1-a0)/PT);pt=lambda r,a:(TR-r*cos(rad(a)),-r*sin(rad(a)));T_=[]
    for k in range(n):
        a=a0+k*PT
        for f_,r in((.04,Rt-.0105),(.30,Rt),(.60,Rt),(.86,Rt-.0105)): T_.append(pt(r,a+f_*PT))
    inn=[pt(Rt-.030,a0+(a1-a0)*k/16) for k in range(16,-1,-1)];C(side(T_+inn,-.385,-.341,'black',.0008,1))
    web=[pt(Rt-.020,a0-.4+(a1-a0+.6)*k/16) for k in range(17)];C(side(web+[(.458,-.232),(.480,-.118),(.492,-.043)],-.395,-.384,'ivory',.003));C(side(web+[(.520,-.300),(.600,-.190),(.600,-.045),(.500,-.040)],-.343,-.332,'ivory',.003))
    for s_,h in((.470,-.058),(.468,-.090)): C(hx((-.3945,s_,h),RIGHT,'ivory',.011,rot=s_*30))
    C(bx((-.313,.600,-.085),(.155,.034,.080),'ivory',.005));C(bx((-.363,.455,-.0415),(.062,.070,.012),'ivory',.003),bx((-.316,.500,-.078),(.036,.150,.058),'ivory',.005))
def bag():
    """canvas cartridge bag hung between the rails; the open top slopes down at the front"""
    rim=[(.262,-.600,-.185),(.262,-.45,-.186),(.262,-.33,-.196),(.262,-.25,-.232),(.260,-.16,-.292),(.255,-.075,-.345),(.225,-.040,-.366),(.12,-.030,-.372),(0,-.016,-.374),(-.12,-.016,-.372),(-.228,-.022,-.360),(-.258,-.060,-.335),(-.262,-.14,-.272),(-.262,-.23,-.214),(-.262,-.33,-.190),(-.262,-.45,-.180),(-.262,-.590,-.176),(-.235,-.618,-.176),(-.12,-.622,-.182),(0,-.622,-.184),(.12,-.622,-.184),(.238,-.620,-.184)]
    Q=smooth_path([P(*p) for p in rim],.022,True);n=len(Q);C(tube('bagrim',Q,.0085,M['leather'],10,.02,True,smooth=False));bot=-.650-.0
    cen=P(0,-.33,0);lev=16;bm=bmesh.new();R=[]
    for sgn in(0,1):
        for k in range(lev+1):
            f_=(k/lev) if not sgn else 1-k/lev;ring=[]
            for i,q in enumerate(Q):
                z=q.z+(S.GUN_Z+bot-q.z)*f_;d=Vector((q.x,q.y+.33+F0-F0,0))-Vector((cen.x,cen.y+.33,0));tp=1-.10*f_-.16*max(0,f_-.86)/.14;a=i/n*2*pi
                w=1+.030*sin(pi*f_)+.020*f_*noise.noise(Vector((q.x*7,q.y*7,f_*2.4)))*2+.010*noise.noise(Vector((q.x*22,q.y*22,f_*7)))
                p=Vector((cen.x+(q.x-cen.x)*tp*w,cen.y+(q.y-cen.y)*tp*w,z+.012*noise.noise(Vector((q.x*9,q.y*9,3)))*f_))
                if sgn: v=Vector((q.x-cen.x,q.y-cen.y,0)).normalized();p-=v*.0035;p.z+=.0035 if f_>.98 else 0
                ring.append(bm.verts.new(p))
            R.append(ring)
    for A_,B_ in zip(R,R[1:]):
        if A_ is R[lev]: continue
        for j in range(n): bm.faces.new((A_[j],A_[(j+1)%n],B_[(j+1)%n],B_[j]))
    for j in range(n): bm.faces.new((R[0][j],R[-1][j],R[-1][(j+1)%n],R[0][(j+1)%n]))
    for r in(R[lev],R[lev+1]):
        c=bm.verts.new(sum((v.co for v in r),Vector())/n+Vector((0,0,.004)));[bm.faces.new((r[j],r[(j+1)%n],c)) for j in range(n)]
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('bag',bm,M['canvas']);_sm(o,60);C(o)
    # seams, and the forked lugs with straps that carry it
    for i in(int(n*.27),int(n*.42)): C(tube('seam',[R_[i].co if 0 else p for p in [Vector(v) for v in SEAM(Q[i],cen,bot)]],.0028,M['canvas'],6,.02))
    for x,s,h0,q,k in((.284,-.392,-.146,1,1.25),(-.264,-.215,-.158,-1,1.6),(-.287,-.505,-.140,-1,1.6)):
        for d in(-.0095*k,.0095*k): C(ribbon([(x,s+d,h0+.012),(x-q*.001*k,s+d,h0-.010*k),(x-q*.003*k,s+d,h0-.032*k)],LEFT,.017*k,.0052*k,'ivory',step=.02))
        a=x-q*.003*k;zc=h0-.025*k;C(cyl((a,s-.018*k,zc),FWD,.0045*k,.036*k,'ivory'),cyl((a,s-.0125*k,zc),BACK,.0098*k,.007*k,'ivory'),cyl((a,s+.0125*k,zc),FWD,.0098*k,.007*k,'ivory'),bx((x,s,h0+.004),(.022*k,.034*k,.010),'ivory',.003))
        z1=(-.186-(.0 if q>0 else -.008)) if s<-.33 else -.213;C(ribbon([(a+.0065*k,s,zc),(a,s,zc+.0065*k),(a-.0065*k,s,zc),(q*.2535,s,z1),(q*.2535,s,z1-.013),(q*.262,s,z1-.017),(q*.2715,s,z1-.010),(q*.272,s,z1)],FWD,.013,.0030,'black',step=.004,closed=True))
def SEAM(q,cen,bot): return [Vector((cen.x+(q.x-cen.x)*(1-.10*f+.004),cen.y+(q.y-cen.y)*(1-.10*f+.004),q.z+(S.GUN_Z+bot-q.z)*f)) for f in(.02,.2,.4,.6,.8,.95)]
# =============================================================== travel lock at the roof (plate 1)
def lock():
    """hooks folded forward (gun free), as in 01/18 and 03/06; for the locked state turn the two hooks by -HOOK deg about (s,h)=(.345,.318)"""
    s0,sh,hh=.262,.345,.318;HOOK=72;top=.4040
    for q in(1,-1):
        x=q*.115;R_(cut(bx((x,.330,.3765),(.076,.092,.054),'black',.007,3),cyl((x-.1,sh+.052,.340),LEFT,.018,.2,'black')) if 0 else bx((x,.330,.3765),(.076,.092,.054),'black',.007,3),bx((x,.330,top-.004),(.092,.108,.010),'black',.003))
        for dx in(-.031,.031): R_(hx((x+dx*1.25,.288,top-.0095),DOWN,'black',.010))
        R_(lat((x-.050 if q>0 else x-.032,sh,hh),LEFT,[(0,0),(0,.026),(.003,.0295),(.030,.0305),(.034,.034),(.048,.034),(.052,.0305),(.079,.0295),(.082,.026),(.082,0)],'black',40))
        R_(side([(sh-.026,.356),(sh-.0285,hh),(sh+.0285,hh),(sh+.034,.356)],*sorted((q*.090,q*.140)),'black',.004,3))
        R_(cyl((q*.196-(.0 if q>0 else .012),sh,hh),LEFT,.021,.012,'black'),hx((q*.2075,sh,hh),D(q,0,0),'black',.013,h=.006),tb([(x+q*.018,.300,.352),(x+q*.020,.289,.338),(x+q*.020,.288,.324),(x+q*.014,.292,.312)],.0052,'black',10,.005))
        R_(cyl((q*.060,sh,hh),D(q,0,0),.0135,.150,'bare'))
        # hook with the open claw for the lock pin of the ring
        hk=[(.318,.322),(.325,.342),(.345,.349),(.366,.342),(.373,.318),(.376,.265),(.388,.210),(.402,.170),(.398,.148),(.380,.132),(.352,.1225)]+arc(.368,.113,.0190,150,300,10)+[(.390,.0905),(.398,.080),(.388,.070),(.365,.064)]+arc(.362,.113,.0500,-80,-190,10)+[(.322,.152),(.340,.182),(.345,.215),(.332,.258)]
        ca,sa=cos(rad(HOOK)),sin(rad(HOOK));hk=[(sh+(a-sh)*ca-(b-hh)*sa,hh+(a-sh)*sa+(b-hh)*ca) for a,b in hk];R_(side(hk,*sorted((q*.158,q*.180)),'black',.0045,3))
    # flat bridge between the boxes with plate 1
    c=Vector((0,.3275,.3560));t=rad(34);R_(side([(.316,.392),(.306,.381),(.3215,.334),(.332,.326),(.350,.330),(.350,.392)],-.082,.082,'black',.004,3))
    for q in(1,-1): R_(weld('w',[P(q*.0815,.3095,.380),P(q*.0815,.3225,.336)],.006,M['black'],8+q))
    n=D(0,-.955,-.312);up=D(0,-.312,.955);F_=frame(P(.004,.3132,.3590),n,up);R_(prism('pl',rrect(.022,.031,.002,2),-.001,.0014,F_,M['red'],.0003),prism('pl',rrect(.0185,.0275,.002,2),.0002,.0019,F_,M['black'],.0003),text('t1','1',F_@Matrix.Translation((0,.0021,0)),.024,M['inkwhite'],.0006))
    # rod across behind it, ball ends, cranked hand lever on the loader's side, small stay
    y=.2935;w=.2720;R_(tb([(.124,y,w),(-.250,y,w)],.0080,'black',16,smooth=False),tb([(-.250,y,w),(-.276,y+.001,w-.001),(-.298,y+.004,w-.012),(-.310,y+.008,w-.032),(-.314,y+.010,w-.050)],.0080,'black',16))
    for x in(.122,-.255): R_(lat((x-.013,y,w),LEFT,[(0,0),(.001,.010),(.005,.0145),(.013,.0165),(.021,.0145),(.025,.010),(.026,0)],'black',24),hx((x,y,w+.0145),UP,'black',.010),tb([(x,y+.006,w+.004),(x*.985,sh-.012,hh-.012)],.0062,'black',10))
    R_(tb([(-.045,.318,.332),(-.030,.300,.312),(-.034,.291,.300),(-.056,.290,.299),(-.066,.302,.310),(-.058,.322,.334)],.0045,'black',10))
# =============================================================== TZF 9b with hanger
def sight():
    ex,ez,es=(.5055,.4445),.105,.453
    for x in ex:
        ax=D(0,-1,.03);C(lat((x,es+.052,ez-.0015),ax,[(0,0),(0,.0225),(.010,.0235),(.012,.0262),(.016,.0262),(.0175,.0245),(.030,.0245),(.032,.0275),(.044,.0280),(.050,.0268),(.0520,.0240),(.0505,.0185),(.044,.0165),(.041,.0163),(.041,0)],'black',48));C(lat((x,es+.0125,ez-.0003),ax,[(0,0),(0,.0158),(.0008,.0150),(.0020,.009),(.0025,0)],'glass',36))
        for k in range(20): a=2*pi*k/20;C(bx((x+.0247*cos(a),es+.028,ez-.0006+.0247*sin(a)),(.0018,.011,.0018),'black',.0004,1,RY(-math.degrees(a))))
    # prism housing, binocular bridge, tubes to the holes in the mantlet
    C(bx((.475,.535,.100),(.118,.070,.056),'black',.010,3),bx((.475,.548,.1335),(.075,.045,.014),'black',.004),bx((.475,.600,.094),(.105,.070,.066),'black',.012,3))
    for x0,x1 in((.5055,.522),(.4445,.440)): C(lat((x0,.630,.094),(P(x1,1.412,.068)-P(x0,.630,.094)),[(0,0),(0,.0270),(.012,.0285),(.040,.0285),(.044,.0245),(.300,.0245),(.303,.0275),(.330,.0275),(.334,.0230),(.560,.0220),(.780,.0190),(.782,0)],'black',36))
    C(bx((.478,.536,.030),(.114,.042,.078),'black',.005,3))
    # range drive under the eyepieces: drum with scale window, caps, worn copper parts
    C(cyl((.428,.505,.046),LEFT,.0185,.072,'black'),cyl((.500,.505,.046),LEFT,.0150,.010,'blackworn'),cyl((.418,.505,.046),LEFT,.0205,.011,'black'),bx((.474,.520,.066),(.090,.050,.022),'black',.004),bx((.520,.512,.040),(.040,.040,.034),'black',.004),bx((.520,.4905,.038),(.024,.005,.012),'blackworn',.001))
    C(bx((.4045,.520,.040),(.040,.030,.026),'blackworn',.004),cyl((.387,.515,.040),RIGHT,.0135,.024,'black'));C(tb([(.533,.520,.018),(.540,.497,-.012),(.515,.495,-.030),(.470,.495,-.034),(.430,.495,-.024),(.424,.518,.004)],.0024,'black',10))
    for x,h in((.5320,.066),(.5325,.036),(.4700,.018)): C(lat((x,.4975,h),BACK,[(0,0),(0,.0092),(.007,.0092),(.0085,.0080),(.0085,0)],'black',20))
    C(cyl((.506,.498,.004),BACK,.0105,.010,'black'),cyl((.4685,.4925,.046),BACK,.0060,.004,'glass'),bx((.490,.512,.010),(.055,.030,.030),'black',.004))
    s_=text('decal_tz','TZF 9b',frame(P(.475,.4995,.129),BACK),.0065,M['inkwhite'],.0004);s_['lo']=0
    C(face(rrect(.044,.011,.001,2,.475,.1295),.4990,.5005,'black',.0004),s_)
    # brow pad: half horseshoe, soft
    pd=[(.541,.462,.079),(.5475,.460,.100),(.542,.457,.128),(.523,.455,.150),(.498,.454,.160),(.4745,.454,.1625),(.451,.454,.160),(.426,.455,.150),(.407,.457,.128),(.4015,.460,.100),(.408,.462,.079)]
    Q=smooth_path([P(*p) for p in pd],.006);n=len(Q);bm=bmesh.new();R=[]
    for i,p in enumerate(Q):
        d=(Q[min(i+1,n-1)]-Q[max(i-1,0)]).normalized();b=BACK;o_=b.cross(d).normalized();f_=i/(n-1);e=min(1,(.30+min(f_,1-f_)*7));up=1+.18*sin(pi*f_)
        R.append([bm.verts.new(p+(o_*cos(t)*.0195*up+b*sin(t)*.0215)*e*(1+.03*noise.noise(p*40))) for t in [2*pi*k/20 for k in range(20)]])
    for A_,B_ in zip(R,R[1:]):
        for j in range(20): bm.faces.new((A_[j],A_[(j+1)%20],B_[(j+1)%20],B_[j]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('browpad',bm,M['leather']);_sm(o,60);C(o)
    C(ribbon([(.549,.478,.079),(.556,.476,.100),(.550,.474,.131),(.527,.472,.156),(.474,.471,.168),(.421,.472,.156),(.398,.474,.131),(.392,.476,.100),(.399,.478,.079)],BACK,.018,.003,'black'),bx((.475,.500,.166),(.030,.060,.012),'black',.002),bx((.557,.495,.100),(.010,.050,.016),'black',.002))
    # hanger: V plate with flanges, label, forked end, pin on a chain, two roof blocks
    sh=.545;pl=[(.534,.347),(.418,.347),(.416,.300),(.424,.272),(.458,.219),(.497,.219),(.530,.272),(.536,.300)];R_(face(pl,sh-.003,sh+.003,'black',.0012))
    for q in(1,-1):
        X=lambda x:.4765+q*(x-.4765);R_(ribbon([(X(.5375),sh,.372),(X(.5375),sh,.300),(X(.531),sh,.274),(X(.4985),sh,.221),(X(.4945),sh,.205),(X(.4945),sh,.178)],BACK,.026,.0065,'black',step=.01))
        R_(weld('w',[P(X(.533),sh-.0035,.345),P(X(.533),sh-.0035,.300)],.004,M['black'],13+q))
        R_(bx((X(.578),.553,.350),(.033,.040,.046),'black',.004),bx((X(.578),.568,.322),(.026,.044,.030),'black',.005),bx((X(.578),.553,.374),(.048,.056,.010),'ivory',.003),hx((X(.578),.5335,.352),BACK,'black',.014,h=.006),cyl((X(.5925),.553,.354),D(q,0,0),.0095,.018,'black'),cyl((min(X(.533),X(.563)),.551,.358),LEFT,.0085,.030,'black'))
        R_(weld('w',[P(X(.555),.526,.371),P(X(.601),.526,.371)],.007,M['ivory'],15+q))
    R_(face([(.516,.3275),(.5095,.335),(.4435,.335),(.437,.3275),(.437,.3015),(.4435,.294),(.5095,.294),(.516,.3015)],sh-.0052,sh-.0028,'alu',.0006));[R_(text('ta',a,frame(P(.4765,sh-.0053,h),BACK),q,M['ink'],.0004)) for a,h,q in(('Achtung!',.3275,.0092),('Erst Zurrungen',.3135,.0082),('lösen dann richten',.3015,.0076))]
    for x in(.5045,.4485): R_(sc((x,sh-.0051,.325),BACK,'brass',.0036,.0016,x*40))
    R_(bx((.4765,.543,.181),(.030,.046,.026),'black',.004),cyl((.452,.543,.190),LEFT,.0062,.052,'blackworn'),cyl((.444,.543,.190),LEFT,.0082,.010,'blackworn'));R_(chain([(.4985,.538,.283),(.4990,.537,.255),(.5010,.537,.225),(.5080,.537,.205),(.5080,.541,.192)],'toolsteel',.012,.0012))
    # rear support of the sight on the cradle arm
    C(bx((.475,.664,.052),(.090,.050,.030),'black',.004),bx((.385,.690,.045),(.120,.026,.022),'black',.004),bx((.318,.690,.045),(.050,.040,.030),'ivory',.004),hx((.345,.676,.045),BACK,'black',.010))
# =============================================================== coaxial MG 34 (131 shows only its mount)
def mg():
    x0,z0=-.453,.070;c=lambda p:(x0+p[0],p[1],z0+p[2])
    # barrel jacket with its slots
    j=lat(c((0,.800,0)),FWD,[(0,.0155),(0,.0225),(.030,.0225),(.034,.0200),(.560,.0200),(.564,.0225),(.590,.0225),(.594,.0205),(.600,.0170),(.612,.0170),(.6145,.0150),(.6145,.0085),(.560,.0085),(.560,.0155)],'black',36,closed=True)
    bm=bmesh.new()
    for k in range(9):
        for r in range(4):
            a=pi/4*(1+2*r)+(pi/4 if k%2 else 0);R_=Matrix.Translation(P(*c((0,.862+k*.056,0))))@Matrix.Rotation(a,4,'Y')@Matrix.Translation((0,0,.019));v=[bm.verts.new(R_@Vector((px,py,z))) for z in(-.007,.007) for px,py in rrect(.0095,.036,.0045,4)];m=len(v)//2
            bm.faces.new(v[:m]);bm.faces.new(v[m:])
            for i in range(m): bm.faces.new((v[i],v[(i+1)%m],v[m+(i+1)%m],v[m+i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);boolean(j,obj('c',bm,None));_sm(j,32);C(j);C(lat(c((0,.79,0)),FWD,[(0,0),(0,.0105),(.60,.0088),(.60,0)],'toolsteel',20))
    # receiver, feed cover, sights, buffer cap, grip, trigger, cocking handle
    sec=[(.0255,-.024),(.0255,.010),(.0185,.0235),(-.0185,.0235),(-.0255,.010),(-.0255,-.024),(-.0175,-.0315),(.0175,-.0315)]
    C(face([(x0+a,z0+b) for a,b in sec],.470,.806,'black',.0025),bx(c((0,.700,.0275)),(.060,.150,.022),'black',.006),bx(c((.006,.700,.0405)),(.026,.120,.006),'black',.002),bx(c((0,.590,.0270)),(.030,.070,.010),'black',.003))
    C(cyl(c((0,.781,.030)),FWD,.0085,.030,'black'),cyl(c((-.034,.777,.030)),LEFT,.0045,.068,'bare'),bx(c((0,.770,.0455)),(.020,.030,.008),'black',.002))
    C(lat(c((0,.474,.000)),BACK,[(0,0),(0,.0245),(.012,.0245),(.014,.0268),(.040,.0268),(.044,.0240),(.066,.0225),(.070,.0195),(.070,0)],'black',36))
    for k in range(18): a=2*pi*k/18;C(bx(c((.0268*cos(a),.447,.0268*sin(a))),(.0030,.022,.0030),'black',.0008,1,RY(-math.degrees(a))))
    C(side([(.522,z0-.030),(.566,z0-.030),(.560,z0-.060),(.542,z0-.128),(.508,z0-.128),(.514,z0-.080)],x0-.0135,x0+.0135,'bakebrown',.0055,3),cyl((x0-.0142,.535,z0-.084),LEFT,.0050,.0284,'bare',.0008,18),cyl((x0-.0142,.545,z0-.046),LEFT,.0040,.0284,'bare',.0008,18),ribbon([c((0,.560,-.040)),c((0,.590,-.052)),c((0,.612,-.050)),c((0,.620,-.030))],LEFT,.012,.003,'black'),side([(.572,z0-.030),(.582,z0-.030),(.578,z0-.050),(.584,z0-.066),(.575,z0-.062),(.569,z0-.048)],x0-.004,x0+.004,'bare',.001))
    C(bx(c((-.0290,.660,.002)),(.006,.180,.012),'toolsteel',.0015),cyl(c((-.030,.636,.002)),RIGHT,.0065,.042,'black'),cyl(c((-.070,.636,.002)),RIGHT,.0090,.014,'black'))
    # rivets, seams, cover latch, safety catch, ejection cover, barrel release
    for s_ in(.492,.520,.566,.606,.645,.690,.735,.785):
        for q in(1,-1): C(cyl(c((q*.0248,s_,-.018 if s_>.6 else -.012)),D(q,0,0),.0026,.0013,'black',.0005,12))
    for q in(1,-1): C(cyl(c((q*.0293,.632,.0300)),D(q,0,0),.0050,.0050,'black',.0010,18),bx(c((q*.0255,.560,.0065)),(.0030,.120,.0050),'black',.0008),bx(c((q*.0258,.778,-.008)),(.0040,.030,.024),'black',.0010))
    C(bx(c((0,.6225,.0375)),(.034,.013,.012),'black',.003),tb([c((.018,.622,.036)),c((.030,.615,.040)),c((.034,.604,.041))],.0032,'bare',8,.004),bx(c((.006,.700,.0442)),(.012,.100,.0030),'black',.0008),bx(c((0,.752,.0325)),(.056,.004,.014),'black',.0010))
    C(cyl(c((.0250,.572,-.026)),LEFT,.0060,.0045,'black'),bx(c((.0290,.566,-.030)),(.0035,.016,.0060),'bare',.0010));f=text('decal_mg','F',frame(P(*c((.0137,.560,-.050))),LEFT),.006,M['bare'],.0004);f['lo']=0;C(f)
    C(lat(c((-.0250,.800,-.006)),RIGHT,[(0,0),(0,.0085),(.003,.0085),(.0045,.0070),(.0045,0)],'black',20),tb([c((-.026,.720,-.026)),c((-.026,.650,-.026))],.0024,'bare',8),bx(c((0,.485,.0215)),(.022,.020,.006),'black',.0015))
    st=text('decal_ms','MG 34',frame(P(*c((-.012,.548,.0236))),UP,FWD),.0055,M['bare'],.0003);st['lo']=0;C(st)
    # belt feed on the left, belt with rounds, canvas bag in its frame
    C(bx(c((.0435,.705,.012)),(.040,.095,.020),'black',.003))
    for k in range(13):
        t=k/12;a=rad(200-150*t) if k<7 else 0;y=.030+.0135*k if k<5 else .0845+.020*sin((k-4)*.36);h=.016-.0002*k if k<5 else .015-(k-4)*.0135;p=c((y,.680,h));C(lat(p,FWD,[(0,0),(0,.0062),(.0015,.0062),(.0020,.0050),(.0035,.0060),(.046,.0056),(.051,.0044),(.057,.0043),(.057,.0040),(.070,.0022),(.076,0)],'brass',14),tube('link',[P(p[0]+.0068*cos(q),.700,p[2]+.0068*sin(q)) for q in [2*pi*i/12 for i in range(12)]],.0009,M['toolsteel'],5,.02,True))
    bc=c((.092,.700,-.150));bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=(.074,.150,.185),verts=bm.verts);bm.transform(Matrix.Translation(P(*bc)));o=obj('mgbag',bm,M['canvas']);bevel(o,.014,3);grid(o,.014);wobble(o,.007,16,2);wobble(o,.002,50,4);_sm(o,60);C(o)
    C(ribbon([(bc[0]+a,bc[1]+b,bc[2]+.080) for a,b in((-.039,-.077),(.039,-.077),(.039,.077),(-.039,.077))],UP,.014,.004,'black',False,closed=True,bev=.0008) if 0 else tube('frame',[P(bc[0]+a,bc[1]+b,bc[2]+.086) for a,b in rrect(.080,.156,.014,4)],.0042,M['black'],8,.02,True),bx((bc[0]-.040,bc[1],bc[2]+.105),(.008,.040,.060),'black',.002))
    # mount: ball in the mantlet, long cradle with fork and spring, adjusting spindles, hand lever, rods of the pedal trigger
    C(lat(c((0,1.165,0)),FWD,[(0,.0245),(0,.050),(.010,.058),(.040,.062),(.060,.058),(.070,.052),(.110,.052),(.114,.048),(.114,.0245)],'black',40,closed=True))
    for q in(1,-1): C(side([(.560,z0-.050),(.560,z0-.028),(.600,z0-.020),(.800,z0-.016),(.840,z0+.008),(1.170,z0+.012),(1.170,z0-.030),(.850,z0-.046),(.640,z0-.058)],x0+q*.0325-.0035,x0+q*.0325+.0035,'black',.0015))
    for s_ in(.575,.820,1.02,1.13): C(cyl(c((-.045,s_,-.038 if s_<.9 else -.010)),LEFT,.0058,.090,'black'),hx(c((.0445,s_,-.038 if s_<.9 else -.010)),LEFT,'black',.009),hx(c((-.0445,s_,-.038 if s_<.9 else -.010)),RIGHT,'black',.009))
    C(lat(c((0,.830,0)),FWD,[(0,.0225),(0,.033),(.004,.036),(.018,.036),(.022,.033),(.022,.0225)],'black',36,closed=True),bx(c((0,.700,-.052)),(.058,.200,.012),'black',.003))
    C(lat(c((.066,.470,-.060)),D(0,.92,.16),[(0,0),(.002,.010),(.007,.0165),(.016,.0190),(.026,.0165),(.032,.011),(.036,.0085),(.060,.0085),(.062,.0165),(.090,.0175),(.094,.014),(.150,.0135),(.155,.018),(.176,.018),(.180,.010),(.300,.0095),(.300,0)],'black',28))
    C(bx(c((.050,.660,-.040)),(.045,.034,.034),'black',.004),bx(c((0,.930,-.055)),(.074,.060,.040),'black',.005),bx(c((0,.8,.050)),(.056,.012,.060),'black',.003),bx(c((0,1.060,.016)),(.080,.090,.016),'black',.003))
    C(tb([c((-.040,.585,-.060)),c((-.046,.640,-.110)),c((-.048,.700,-.165)),c((-.050,.700,-.215))],.0045,'black',8),tb([c((.030,.575,-.056)),c((-.040,.585,-.060))],.0045,'black',8),bx(c((-.046,.640,-.110)),(.014,.022,.022),'black',.003),bx(c((-.048,.700,-.170)),(.014,.022,.022),'black',.003))
    C(bx(c((0,.606,-.060)),(.066,.006,.052),'grey',.001),tb([c((.022,.846,.026)),c((.058,.85,.040)),c((.092,.845,.050))],.003,'bare',8))
# =============================================================== trunnions, sealing frame, counterbalance
def trunnions():
    for q,xe in((1,S.TRUNNION_CAP_X[0]),(-1,-S.TRUNNION_CAP_X[1])):
        L=xe-.170;C(lat((q*.170,TR,0),D(q,0,0),[(0,0),(0,.080),(.060,.080),(.075,.066),(.100,.060),(L-.300,.060),(L-.290,.052),(L-.245,.052),(L-.243,.047),(L-.12,.047),(L-.105,.0335),(L-.002,.0335),(L,.0315),(L,0)],'ivory',48))
        xb=xe-.180;C(lat((q*(xb-.050),TR,0),D(q,0,0),[(0,.0468),(0,.050),(.004,.062),(.020,.0755),(.040,.0820),(.050,.0830),(.060,.0820),(.080,.0755),(.096,.062),(.100,.050),(.100,.0468)],'black',56,closed=True),lat((q*(xb-.058),TR,0),D(q,0,0),[(0,.0466),(0,.0535),(.006,.0535),(.008,.0495),(.108,.0495),(.110,.0535),(.116,.0535),(.116,.0466)],'brass',48,closed=True))
        C(lat((q*(xb-.075),TR-.034,.034),D(0,-.7,.7),[(0,0),(0,.0095),(.006,.0095),(.007,.006),(.014,.006),(.016,.0045),(.0175,0)],'red',18))
        for a in range(6): C(hx((q*.235,TR+.070*cos(a*pi/3+.3),.070*sin(a*pi/3+.3)),D(q,0,0),'ivory',.011,rot=a))
def frame2():
    """rectangular sealing frame round the opening, plates 2; rubber strip on its front"""
    xl,xr,ht,hb=.706,-.572,.196,-.205;s0=.985
    for x0,x1,h0,h1 in((xl-.034,xl,hb,ht),(xr,xr+.034,hb,ht)): C(bx(((x0+x1)/2,s0+.006,(h0+h1)/2),(x1-x0,.010,h1-h0),'ivory',.002));q=1 if x0>0 else -1;C(bx(((x1 if q>0 else x0)-q*.004,s0+.040,(h0+h1)/2),(.009,.078,h1-h0),'ivory',.002),bx(((x0 if q>0 else x1)+q*.002,s0+.030,(h0+h1)/2),(.0045,.050,h1-h0-.03),'rubber',.001))
    for h,d in((ht,1),(hb,-1)): C(bx(((xl+xr)/2,s0+.006,h-d*.016),(xl-xr-.066,.0095,.032),'ivory',.002),bx(((xl+xr)/2,s0+.040,h-d*.004),(xl-xr,.078,.0085),'ivory',.002),bx(((xl+xr)/2,s0+.031,h-d*.0345),(xl-xr-.07,.050,.0045),'rubber',.001))
    for i,x in enumerate((xl-.022,xl-.022,xl-.022,xr+.020,xr+.020,xr+.020)): h=(.09,0,-.10)[i%3];C(sc((x,s0+.0012,h),BACK,'ivory',.008,.0035,i))
    for x in(.50,.30,.10,-.10,-.30,-.50): C(sc((x+.03,s0+.0012,ht-.013),BACK,'ivory',.007,.0035,x*9),sc((x+.03,s0+.0012,hb+.013),BACK,'ivory',.007,.0035,x*5))
    for x in(xl-.017,xr+.017):
        F_=frame(P(x,s0+.0010,ht-.030),BACK);C(prism('pl',rrect(.024,.036,.002,2),0,.0012,F_,M['red'],.0003),prism('pl',rrect(.0205,.0325,.002,2),.0004,.0016,F_,M['white'],.0003),text('t2','2',F_@Matrix.Translation((0,.0018,0)),.028,M['ink'],.0006))
    for a,b in(((xl-.034,ht-.032),(xl-.034,hb+.032)),((xr+.034,ht-.032),(xr+.034,hb+.032))): C(weld('w',[P(a[0],s0+.001,a[1]+.032),P(a[0],s0+.001,a[1])],.006,M['ivory'],21))
    # sheet angles that carry the frame on the cradle and the trunnion tubes
    for q,x in((1,.40),(1,.60),(-1,-.40)): C(bx((x,s0+.050,hb+.10),(.040,.012,.200),'ivory',.003),bx((x,s0+.095,hb+.150),(.040,.100,.012),'ivory',.003))
    for q in(1,-1): C(bx((q*.268,s0+.030,-.02),(.100,.012,.330),'ivory',.004),hx((q*.292,s0+.0235,.075),BACK,'ivory',.015),hx((q*.292,s0+.0235,-.115),BACK,'ivory',.015))
def balance():
    """counterbalance on the right wall: roof blocks, yoke plate, double lever, rod and spring cylinder, black arm from the trunnion side; all turret-fixed"""
    n0=len(G.get('turret_in',[]))      # drawn .061 too high first, set down at the end (01/18 has the gun raised, these parts stay with the turret)
    # yoke plate with two edge flanges, hanging on a pin between two blocks on the roof
    R_(face([(-.655,.040),(-.735,.040),(-.735,.080),(-.722,.120),(-.722,.262),(-.730,.292),(-.614,.292),(-.622,.262),(-.640,.150),(-.655,.090)],.940,.952,'black',.003,3))
    R_(side([(.938,.036),(.975,.036),(.980,.10),(.968,.240),(.938,.290)],-.729,-.721,'black',.002),side([(.938,.036),(.975,.036),(.980,.09),(.976,.12),(.938,.125)],-.664,-.656,'black',.002))
    R_(cyl((-.585,.963,.276),RIGHT,.0135,.175,'black'),*[bx((x,.963,.280),(.036,.050,.056),'black',.006,3) for x in(-.592,-.746)],*[bx((x,.966,.341),(.034,.046,.074),'ivory',.003) for x in(-.592,-.746)],*[hx((x,.9385,.274),BACK,'black',.017,rot=20*x) for x in(-.592,-.746)],hx((-.7630,.963,.276),RIGHT,'black',.016),hx((-.5752,.963,.276),LEFT,'black',.016))
    # pivot with its nuts, double lever, pin of the rod
    R_(cyl((-.645,.958,.056),RIGHT,.0115,.115,'bare'),hx((-.752,.958,.056),RIGHT,'black',.020),hx((-.650,.958,.056),LEFT,'black',.020),cyl((-.6655,.958,.056),RIGHT,.0215,.0545,'black',.002))
    for x0 in(-.6835,-.7475): R_(side([(.934,.066),(.945,.080),(.971,.080),(.986,.066),(.997,-.040),(.997,-.150),(.982,-.172),(.944,-.172),(.934,-.160),(.930,-.070)],x0-.0045,x0+.0045,'black',.0025,3))
    R_(cyl((-.676,.960,-.095),RIGHT,.0100,.080,'bare'),hx((-.7520,.960,-.095),RIGHT,'black',.017),hx((-.679,.960,-.095),LEFT,'black',.017),cyl((-.687,.958,-.153),RIGHT,.0080,.057,'black',.001))
    R_(face([(-.745,.035),(-.686,.035),(-.686,-.158),(-.745,-.158)],.9915,.9970,'black',.001))
    a,b=P(-.7170,.962,-.095),P(-.820,.552,-.057);d=(b-a).normalized();L=(b-a).length;c0=a+d*.125
    R_(lat_p('eye',a+LEFT*.0225,RIGHT,[(0,0),(0,.026),(.002,.028),(.043,.028),(.045,.026),(.045,0)]),tube('rod',[a+d*.004,c0+d*.03],.0215,M['toolsteel'],32,smooth=False),lat_p('neck',a+d*.030,d,[(0,0),(0,.026),(.002,.028),(.022,.028),(.024,.026),(.024,0)]))
    R_(lat_p('cyl',c0,d,[(0,0),(0,.030),(.003,.040),(.012,.049),(.016,.0530),(.030,.0530),(.034,.0500),(L-.185,.0500),(L-.181,.0530),(L-.149,.0530),(L-.143,.046),(L-.135,.036),(L-.127,.034),(L-.125,0)],64))
    e=c0+d*(L-.145);R_(bx3(e+RIGHT*.020,(.050,.030,.060)));k0=c0+d*.10
    for q in(.09,.19): f=frame(c0+d*q,d);R_(lat_p('band',c0+d*(q-.011),d,[(0,.0495),(0,.0520),(.001,.0530),(.021,.0530),(.022,.0520),(.022,.0495)],48,True),bx3(c0+d*q+RIGHT*.050+UP*.004,(.030,.024,.044)),hexbolt('bolt',c0+d*q+UP*.0515,UP,M['black'],.012))
    # arm from the trunnion side to the lever, two nuts at its upper end
    R_(face([(-.500,.108),(-.522,.118),(-.548,.100),(-.600,.040),(-.645,-.008),(-.690,-.020),(-.690,-.125),(-.653,-.115),(-.590,-.082),(-.530,-.044),(-.498,.010)],.990,1.006,'black',.005,3),face([(-.655,.030),(-.690,.030),(-.690,-.118),(-.668,-.118)],.985,1.020,'black',.004))
    for q in(0,1): R_(hx((-.520+q*-.006,.9915,.088-q*.062),BACK,'black',.015,rot=q*25))
    # brake or oil canister with a red cap standing on the arm
    ax=D(-.13,0,-1).normalized();t=P(-.6255,.978,.143)
    R_(lat_p('can',t,ax,[(0,0),(0,.016),(.004,.022),(.020,.030),(.030,.034),(.034,.0355),(.092,.0365),(.095,.040),(.112,.040),(.116,.034),(.150,.031),(.156,.024),(.156,0)],48),lathe('cap',[(0,0),(0,.0165),(.0015,.0175),(.012,.0175),(.016,.013),(.017,0)],t+ax*.002,-ax,M['red'],24))
    e1=ax.cross(D(0,1,0)).normalized();e2=ax.cross(e1)
    for k in range(5): R_(hexbolt('bolt',t+ax*.0956+e1*.0385*cos(k*2*pi/5+.3)+e2*.0385*sin(k*2*pi/5+.3),-ax,M['black'],.0045))
    for o in G['turret_in'][n0:]: o.data.transform(Matrix.Translation((0,0,-.061)))
def lat_p(n,p,ax,prof,seg=36,closed=False): return lathe(n,prof,p,ax,M['black'],seg,32,closed)
def bx3(p,d): return boxo('box',Matrix.Translation(p),d,M['black'],.004,2)
PARTS=('breech','wedge','cradle','cylinders','guard','bag','lock','sight','mg','trunnions','frame2','balance')
def build(M_):
    global M;M=M_
    if 'patina' not in M:
        import mats2;M['ivoryworn']=mats2.coat('ivoryworn','d3cba0','b59a62',cast=.06,wear=1.5,primer='8a5526',bare='4a4540',dust=.05,dirt=.75,dirtc='6b4a22',rough=(.36,.55),spot=1.05,streak=.5);M['lensred']=mats2.coat('lensred','4a1212','5a1616',cast=0,wear=0,dust=.1,dirt=.3,dirtc='1c0808',rough=(.10,.18));M['patina']=mats2.coat('patina','97938a','8e6a3c',cast=.06,wear=1.4,primer='a0672c',bare='c9c5bd',dust=.02,dirt=.45,dirtc='42301f',rough=(.24,.46),spot=1.5,streak=.9,metal=.60)
        for n_ in M['patina'].node_tree.nodes:
            if n_.type=='TEX_NOISE' and abs(n_.inputs['Scale'].default_value-2.3)<.01: n_.inputs['Scale'].default_value=11.0
        s_,c_,r_,m_e,o_=mats2.SOCK['patina'];co=s_.n('TexCoord').outputs['Object'];sr=mats2.srgb;bs=o_.inputs[0].links[0].from_node;m1=s_.mr(s_.noise(co,7.5,7,.66),.42,.64);m2=s_.mr(s_.noise(s_.n('Mapping',i={0:co,'Location':(3,1,7)}).outputs[0],9,6,.60),.53,.64);m3=s_.mr(s_.noise(s_.n('Mapping',i={0:co,'Location':(9,4,2)}).outputs[0],17,7,.72),.50,.68)
        c_=s_.mix(s_.m('MULTIPLY',m2,.60),c_,sr('4f5054'));c_=s_.mix(s_.m('MULTIPLY',m1,.80),c_,sr('7a5c2e'));c_=s_.mix(s_.m('MULTIPLY',m3,.45),c_,sr('7c4c22'));k_=s_.m('SUBTRACT',1,s_.m('MULTIPLY',s_.m('MAXIMUM',m1,m3),.60));m_e=s_.m('MULTIPLY',m_e,k_);xy=s_.n('SeparateXYZ',i={0:co});s0=s_.m('SUBTRACT',s_.m('MULTIPLY',xy.outputs[1],-1),F0);h0=s_.m('SUBTRACT',xy.outputs[2],S.GUN_Z);jit=s_.m('MULTIPLY',s_.m('SUBTRACT',s_.noise(co,16,6,.7),.5),.09)
        ed=s_.m('MAXIMUM',s_.mr(s_.m('ADD',s0,jit),.006,.036,1,0),s_.mr(s_.m('ADD',s_.m('SUBTRACT',h0,s_.m('MULTIPLY',s0,.085)),jit),.104,.134));c_=s_.mix(s_.m('MULTIPLY',ed,.92),c_,sr('a9a7a3'));r_=s_.m('SUBTRACT',r_,s_.m('MULTIPLY',ed,.08));m_e=s_.m('MAXIMUM',m_e,s_.m('MULTIPLY',ed,.92));s_.t.links.new(r_,bs.inputs['Roughness']);s_.t.links.new(c_,bs.inputs['Base Color']);s_.t.links.new(m_e,bs.inputs['Metallic']);mats2.SOCK['patina']=(s_,c_,r_,m_e,o_)
        M['rusty']=mats2.coat('rusty','7a4c24','a8803f',cast=.3,wear=1.6,primer='5a3318',bare='4a4540',dust=.02,dirt=.6,dirtc='2e1a10',rough=(.55,.8),spot=1.4,streak=.6);M['bakebrown']=mats2.coat('bakebrown','2c1a13','38221a',cast=0,wear=.4,primer='5a3a2a',bare='6a5444',dust=.1,dirt=.35,dirtc='120a08',rough=(.22,.36),grain=.5)
        M['greycable']=mats2.coat('greycable','8d8e88','7d7e78',cast=0,wear=.2,primer='6a6a66',bare='6a6a66',dust=.1,dirt=.4,rough=(.5,.65));M['blackworn']=mats2.coat('blackworn','232427','2e2826',cast=.08,wear=2.3,primer='7a4a34',bare='9a5e40',dust=.12,dirt=.3,rough=(.36,.5),spot=.8);M['leatherred']=mats2.coat('leatherred','452723','56322b',cast=.3,wear=.5,primer='5a4136',bare='6c5142',dust=.12,dirt=.4,dirtc='1a0f0c',rough=(.36,.5));M['lens']=mats2.flat('lens','4c5a60',.06)
    G.clear();sv=(lib.sm,_B.sm,lib.bevel,_B.bevel,globals().get('bevel'));lib.sm=_B.sm=_sm;lib.bevel=_B.bevel=_bevel;globals()['bevel']=_bevel
    import time
    try:
        for n in PARTS:
            t=time.time();globals()[n]()
            if os.environ.get('GI_T'): print('  %-10s %.1f s'%(n,time.time()-t),{g:ntris(L) for g,L in G.items()},flush=True)
    finally: lib.sm,_B.sm,lib.bevel,_B.bevel=sv[:4];globals()['bevel']=sv[4]
    return {g:list(L) for g,L in G.items() if L}
