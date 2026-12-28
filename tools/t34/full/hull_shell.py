"""Bare armour of the T-34-85 (No. 340): groups hull (plates as real thick plates, joints, coarse welds, roof with the ring opening, belly, splash strips, MG bulge casting),
hull_inner (closed white lining), lid_driver, lid_floor (escape hatch), hull_mg (ball, armoured mask, DT barrel).  Sizes and sources: spec/hull.md.  Tools here are shared with hull_fit.py."""
from lib import *
import spec as S
nz=noise.noise
X_,F_,Z_=Vector((1,0,0)),Vector((0,-1,0)),Vector((0,0,1))        # vehicle left, forward, up in Blender space
# ------------------------------------------------------------------ plates as cut stock: a plate is a convex block between planes
def pl(p,n,off=0):
    """half-space: point p (x,F,z), outward normal n (x,F,z); off moves the plane outwards"""
    n=V(*n).normalized();return (V(*p)+n*off,n)
def pl2(a,b,off=0,side=1):
    """plane through the profile points a,b (F,z), seen from the vehicle's left, solid below/behind; side flips the outward normal"""
    d=(b[0]-a[0],b[1]-a[1]);n=(0,d[1]*side,-d[0]*side);return pl((0,a[0],a[1]),n,off)
def flipped(P,off=0): return (P[0]+P[1]*off,-P[1])                 # the other side of a plane, moved by off along its normal
def inset(P,t): return (P[0]-P[1]*t,P[1])
def clip(name,planes,mat=None,size=4.2):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=2*size)
    for co,no in planes:
        g=list(bm.verts)+list(bm.edges)+list(bm.faces);bmesh.ops.bisect_plane(bm,geom=g,dist=1e-6,plane_co=co,plane_no=no,clear_outer=True)
        e=[x for x in bm.edges if x.is_boundary]
        if e: bmesh.ops.holes_fill(bm,edges=e,sides=0)
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if len(bm.faces)<4: raise SystemExit('clip left nothing: '+name)
    return obj(name,bm,mat)
def cyl(p,axis,r,h0,h1,seg=64,r1=None): return lathe('cut',[(h0,0),(h0,r),(h1,r1 or r),(h1,0)],Vector(p),Vector(axis),None,seg,None)
def slice_(o,ax,step):
    bm=bmesh.new();bm.from_mesh(o.data);lo=min(v.co[ax] for v in bm.verts);hi=max(v.co[ax] for v in bm.verts);n=[0,0,0];n[ax]=1;k=max(1,round((hi-lo)/step));rest=list(bm.faces)
    for i in range(1,k):
        co=[0,0,0];co[ax]=lo+(hi-lo)*i/k;E=set();W=set()
        for f in rest: E.update(f.edges);W.update(f.verts)
        r=bmesh.ops.bisect_plane(bm,geom=list(W)+list(E)+rest,dist=1e-5,plane_co=co,plane_no=n);rest=[f for f in r['geom'] if isinstance(f,bmesh.types.BMFace) and max([v.co[ax] for v in f.verts])>co[ax]+1e-4]
    bm.to_mesh(o.data);bm.free();return o
def forge(o,wav=.0009,edge=.0010,sc=2.6):
    """rolled plate is not flat and a cut edge is not straight: low waves everywhere, tremble on the edges"""
    me=o.data;bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    for v in bm.verts:
        F=v.link_faces;k=len(F)>1 and min(F[0].normal.dot(f.normal) for f in F[1:])<.97;p=v.co;d=wav*nz(p*sc)+wav*.5*nz(p*9)
        if k: d+=edge*nz(p*38)+edge*.6*nz(p*120)
        v.co=p+v.normal*d
    bm.to_mesh(me);bm.free();sm(o,32);return o
def plate(o,bev=.0035,steps=(.05,.05,.05),wav=.0009,edge=.0010,seg=2):
    if bev: bevel(o,bev,seg)
    for ax in(0,1,2):
        if steps[ax]: slice_(o,ax,steps[ax])
    return forge(o,wav,edge)
def flamecut(o,co,no,tol=.004,size=.006,amp=.0011,across=None,seed=0):
    """drag lines of the cutting torch on every face lying in the plane (co,no): ripples that run through the thickness (direction `across`)"""
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update();no=Vector(no).normalized();sel=lambda f:abs(f.normal.dot(no))>.96 and abs((f.calc_center_median()-co).dot(no))<tol
    for it in range(5):
        E=list({e for f in bm.faces if sel(f) for e in f.edges if e.calc_length()>size*1.6})
        if not E: break
        bmesh.ops.subdivide_edges(bm,edges=E,cuts=1,use_grid_fill=True);bm.normal_update()
    A=Vector(across).normalized() if across is not None else no.orthogonal().normalized();T=no.cross(A).normalized();W={v for f in bm.faces if sel(f) for v in f.verts};s=seed*3.1
    for v in W:
        t=v.co.dot(T);a=v.co.dot(A);v.co+=no*amp*(nz(Vector((t*130+a*14,s,a*8)))+.7*nz(Vector((t*46+a*5,s+5,a*3)))+.35*nz(Vector((t*300,a*40,s))))
    bm.to_mesh(o.data);bm.free();sm(o,34);return o
def join(name,L):
    L=[o for o in L if o]
    if len(L)>1:
        bpy.ops.object.select_all(action='DESELECT')
        for o in L: o.select_set(True)
        bpy.context.view_layer.objects.active=L[0];bpy.ops.object.join()
    L[0].name=name;return L[0]
_weld=weld
def weld(name,pts,w,mat,seed=0,closed=False,curve=False,k=.19): return _weld(name,pts,w,mat,abs(int(seed)),closed,max(.0014,w*k),curve)
def coarse(name,pts,w,mat,n,nrm,seed=0,closed=False):
    """the thick hand weld of a T-34 joint: n runs lying side by side across the seam, `nrm` = away from the plates"""
    P=[Vector(p) for p in pts];nrm=Vector(nrm).normalized();o=[]
    for i in range(n):
        q=(i-(n-1)/2)*w/n*.82;L=[]
        for j,p in enumerate(P):
            d=(P[min(j+1,len(P)-1)]-P[max(j-1,0)]).normalized();s=d.cross(nrm).normalized();L.append(p+s*q+nrm*(-abs(q)*.35))
        o.append(weld(f'{name}_{i}',L,w/n*1.35,mat,seed*7+i,closed,k=.20))
    return o
def rrect(w,h,r,n=5,cx=0,cy=0):
    o=[]
    for x,y,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)): o+=[(cx+x+r*math.cos(math.radians(a+90*i/n)),cy+y+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return o
def oval(w,h,n=40): return [(w/2*math.cos(2*math.pi*i/n),h/2*math.sin(2*math.pi*i/n)) for i in range(n)]
def stadium(l,r,n=14):
    """slot outline: straight length l between the two half circles, along the first coordinate"""
    return [(l/2+r*math.cos(t),r*math.sin(t)) for t in np.linspace(-math.pi/2,math.pi/2,n)]+[(-l/2+r*math.cos(t),r*math.sin(t)) for t in np.linspace(math.pi/2,3*math.pi/2,n)]
def mat4(o,x,y,z): M=Matrix((x,y,z)).transposed().to_4x4();M.translation=Vector(o);return M
def sdf_mesh(name,fn,lo,hi,h,M,mat,tris=None):
    """marching cubes of fn(X,Y,Z) in the local frame M; normals outward"""
    from skimage.measure import marching_cubes
    ax=[np.arange(a,b+h,h,dtype=np.float32) for a,b in zip(lo,hi)];X,Y,Z=np.meshgrid(*ax,indexing='ij',sparse=True);d=fn(X,Y,Z,h).astype(np.float32)
    v,f,_,_=marching_cubes(np.pad(d,1,constant_values=.05),0,spacing=(h,)*3);v=v-h+np.array(lo);R=np.array(M.to_3x3());v=v@R.T+np.array(M.translation)
    if np.linalg.det(R)>0: f=f[:,::-1]
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype(np.float32).ravel());me.loops.add(3*len(f));me.loops.foreach_set('vertex_index',f.astype(np.int32).ravel());me.polygons.add(len(f));me.polygons.foreach_set('loop_start',np.arange(0,3*len(f),3,dtype=np.int32));me.update();me.validate()
    o=link(bpy.data.objects.new(name,me),mat)
    if tris and len(f)>tris: m=o.modifiers.new('d','DECIMATE');m.ratio=tris/len(f);apply(o,m)
    bm=bmesh.new();bm.from_mesh(o.data)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces);bm.to_mesh(o.data)
    bm.free();sm(o,60);return o
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def noise3(shape,h,scale,seed,amp):
    from scipy.ndimage import zoom
    rng=np.random.default_rng(seed);n=[max(4,int(np.ceil(s*h/scale))+3) for s in shape];a=rng.standard_normal(n).astype(np.float32)
    return amp*zoom(a,[s/k for s,k in zip(shape,n)],order=3,grid_mode=True,mode='nearest')[:shape[0],:shape[1],:shape[2]]
def rough(shape,h,seed,a1=.0009,a2=.0005,a3=.0003): return noise3(shape,h,.12,seed,a1)+noise3(shape,h,.035,seed+1,a2)+noise3(shape,h,.011,seed+2,a3)
# ------------------------------------------------------------------ the planes of the hull (all from spec.py)
RX,RZ,SX,SZ,LX=S.HULL_ROOF_X,S.HULL_ROOF_Z,S.SPONSON_X,S.SPONSON_Z,S.HULL_LOW_X;BZ=S.HULL_FLOOR_Z
G=pl2(S.NOSE,S.GLACIS_TOP);NL=pl2(S.BELLY_FRONT,S.NOSE);RU=pl2(S.DECK_REAR,S.REAR_KNEE);RL=pl2(S.REAR_KNEE,S.BELLY_REAR)
SL=pl((RX,0,RZ),(RZ-SZ,0,SX-RX));SR=pl((-RX,0,RZ),(-(RZ-SZ),0,SX-RX));TOP=pl((0,0,RZ),(0,0,1));BOT=pl((0,0,BZ),(0,0,-1));LL=pl((LX,0,0),(1,0,0));LR=pl((-LX,0,0),(-1,0,0))
RV=.019      # the upper rear plate laps over the side plates' ends, only this much of their edge shows (kubinka/12: 18-20 mm above and below the shelf)
tG,tN,tS,tL,tU,tR=S.T_GLACIS,S.T_NOSE_LOW,S.T_SIDE_UP,S.T_SIDE_LOW,S.T_REAR_UP,S.T_REAR_LOW
up=lambda z,off=0:pl((0,0,z),(0,0,1),off);dn=lambda z:pl((0,0,z),(0,0,-1));fw=lambda F:pl((0,F,0),(0,1,0));bk=lambda F:pl((0,F,0),(0,-1,0));lt=lambda x:pl((x,0,0),(1,0,0));rt=lambda x:pl((x,0,0),(-1,0,0))
_g=(S.NOSE[0]-S.GLACIS_TOP[0],S.NOSE[1]-S.GLACIS_TOP[1]);_l=math.hypot(*_g);gd=(_g[0]/_l,_g[1]/_l);gn=(-gd[1],gd[0])       # (F,z) down the glacis and out of it
def GP(x,s,h=0): return V(x,S.GLACIS_TOP[0]+gd[0]*s+gn[0]*h,S.GLACIS_TOP[1]+gd[1]*s+gn[1]*h)                     # point on the glacis: x, s metres down from the roof edge, h proud
GN=V(0,*gn);GU=-V(0,*gd);GM=lambda x,s,h=0:mat4(GP(x,s,h),X_,GN,GU)                                                     # frame: x left, y out of the plate, z up the slope
sG=lambda z:(z-S.GLACIS_TOP[1])/gd[1]
_r=(S.REAR_KNEE[0]-S.DECK_REAR[0],S.REAR_KNEE[1]-S.DECK_REAR[1]);_l=math.hypot(*_r);rd=(_r[0]/_l,_r[1]/_l);LEN_RU=_l;rn=(rd[1],-rd[0])
RN,RD=V(0,*rn),V(0,*rd)
def RP(x,s,h=0): return V(x,S.DECK_REAR[0]+rd[0]*s+rn[0]*h,S.DECK_REAR[1]+rd[1]*s+rn[1]*h)                       # the same on the upper rear plate
RM=lambda x,s,h=0:mat4(RP(x,s,h),-X_,RN,-RD)
sR=lambda z:(z-S.DECK_REAR[1])/rd[1]
_s=(SX-RX,SZ-RZ);_l=math.hypot(*_s);sd=(_s[0]/_l,_s[1]/_l);sn=(-sd[1],sd[0]);LEN_S=_l
def SP(side,F,s,h=0): return V(side*(RX+sd[0]*s+sn[0]*h),F,RZ+sd[1]*s+sn[1]*h)                                      # on the slanting side plate, side=+1 left -1 right, s down from the roof edge
SNV=lambda side:Vector((side*sn[0],0,sn[1]));SUV=lambda side:Vector((-side*sd[0],0,-sd[1]))
SM=lambda side,F,s,h=0:mat4(SP(side,F,s,h),F_,SNV(side),SUV(side))                                                      # frame: x forward, y out, z up the slope
Fglac=lambda z:S.GLACIS_TOP[0]+(z-S.GLACIS_TOP[1])*_g[0]/_g[1]
# hatches in the glacis
_h=S.DRIVER_HATCH;HX0,HX1=_h[1][0],_h[0][0];HXC=(HX0+HX1)/2;HW=HX1-HX0;HS1=sG(_h[2][1]);HS0=.290;HH=HS1-HS0;HSC=(HS0+HS1)/2   # lid: width and lower edge [B5][M 09], hinge line [R 33]
MGX=S.MG_C[0];MGF,MGZ=2.114,1.316;TILT=math.radians(25)      # middle and lean of the ring, fitted to its rim in kubinka/09 and 11 together (rms 0.6 px)
MGO=V(MGX-.014,MGF,MGZ);MGN=V(0,math.cos(TILT),math.sin(TILT));MGU=V(0,-math.sin(TILT),math.cos(TILT));MGM=mat4(MGO,X_,MGN,MGU)      # face of the bulge: x left, y out, z up
# escape hatch and other holes of the belly, [R 40] fig. 24
EH=(-.40,2.06,.56,.38);WELLS=[(f+.09) for f in S.WHEEL_F[1:]]
def arcslot(c,r,a0,a1,w,n=16):
    A=[a0+(a1-a0)*i/n for i in range(n+1)];o=[(c[0]+(r+w)*math.cos(a),c[1]+(r+w)*math.sin(a)) for a in A]+[(c[0]+r*math.cos(a1)+w*math.cos(a1+t),c[1]+r*math.sin(a1)+w*math.sin(a1+t)) for t in np.linspace(0,math.pi,9)[1:-1]]
    return o+[(c[0]+(r-w)*math.cos(a),c[1]+(r-w)*math.sin(a)) for a in A[::-1]]+[(c[0]+r*math.cos(a0)+w*math.cos(a0+math.pi+t),c[1]+r*math.sin(a0)+w*math.sin(a0+math.pi+t)) for t in np.linspace(0,math.pi,9)[1:-1]]
def xprism(poly,x0,x1):
    """(F,z) polygon from x0 to x1 as a cutter"""
    bm=bmesh.new();A=[bm.verts.new(V(x0,*p)) for p in poly];B=[bm.verts.new(V(x1,*p)) for p in poly];n=len(poly);bm.faces.new(A);bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj('cut',bm)
def zprism(poly,z0,z1):
    bm=bmesh.new();A=[bm.verts.new(V(*p,z0)) for p in poly];B=[bm.verts.new(V(*p,z1)) for p in poly];n=len(poly);bm.faces.new(A);bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj('cut',bm)
# ------------------------------------------------------------------ armour
ZT=RZ-.002      # side plates end a hair under the roof plate's top
def shell(M):
    m=M['green'];w=M['green'];O=[]
    # glacis: 45 mm, reaches over the front edges of the side plates, so that its own edge shows as a band on the side; stepped in under the sponsons
    g=clip('glacis',[G,flipped(inset(G,tG)),SL,SR,inset(NL,0),up(RZ),dn(.55)],m)
    for sx in(1,-1): cut(g,clip('c',[up(SZ-.001),lt(2.4) if sx>0 else rt(-2.4),rt(LX) if sx>0 else lt(-LX),dn(.3),fw(3.4),bk(1)]))
    # driver's opening: 25 mm smaller all round than the lid; MG opening behind the bulge
    cut(g,prism('c',rrect(HW-.085,HH-.085,.060),-.2,.2,GM(HXC,HSC),None,0,0,0),prism('c',oval(.30,.42),-.2,.2,GM(MGX,sG(MGZ)-.03),None,0,0,0))
    for sx in(1,-1): cut(g,cyl(GP(sx*.778,1.254),GN,.052,-.012,.1,40),cyl(GP(sx*.778,1.254),GN,.030,-.1,.1,24))    # bosses of the track tensioners' armoured plugs
    bevel(g,.004,2)
    for a,st in((0,.045),(1,.04),(2,.045)): slice_(g,a,st)
    forge(g,.0011,.0012)
    for sx,P in((1,SL),(-1,SR)): flamecut(g,P[0],P[1],size=.007,amp=.0012,across=GN,seed=sx)
    O.append(g)
    # lower front plate
    n=clip('nose_low',[NL,flipped(inset(NL,tN)),inset(G,0.0),up(S.NOSE[1]-.004),lt(LX),rt(-LX),BOT],m);cut(n,clip('c',[inset(G,.002),flipped(inset(G,tG+.004)),lt(1.2),rt(-1.2),up(2),dn(.2)]))
    O.append(plate(n,.004,(.05,.05,.05)))
    # slanting sides
    for sx,P,nm in((1,SL,'l'),(-1,SR,'r')):
        lim=rt(0) if sx>0 else lt(0);o=clip('side_up_'+nm,[P,flipped(inset(P,tS)),inset(G,tG+.0015),RU,up(ZT),dn(SZ),lim],m);cut(o,clip('c',[inset(P,RV),flipped(inset(RU,tU+.002)),bk(-3.4),up(2),dn(.8),lim],m));bevel(o,.0035,2)
        for a,st in((0,.05),(1,.05),(2,.05)): slice_(o,a,st)
        forge(o,.0012,.0011);flamecut(o,RU[0],RU[1],size=.007,amp=.0013,across=P[1],seed=3+sx);O.append(o)
        # floor of the sponson (underside of the track recess)
        O.append(plate(clip('sponson_floor_'+nm,[inset(P,tS+.001) if 0 else inset(P,.012),up(SZ+S.T_SPONSON_FLOOR),dn(SZ-.0005),inset(G,tG+.002),inset(RU,.012),rt(LX-tL+.001) if sx>0 else lt(-(LX-tL+.001))],m),.002,(.08,.08,0),.0012))
        # vertical side
        sP,sIn=(LL,flipped(inset(LL,tL))) if sx>0 else (LR,flipped(inset(LR,tL)));o=clip('side_low_'+nm,[sP,sIn,inset(G,tG+.0015),inset(NL,tN+.0015),up(SZ-.0015),BOT,RU,inset(RL,.0)],m)
        cut(o,clip('c',[inset(sP,RV),flipped(inset(RU,tU+.002)),bk(-3.4),up(2),dn(RP(0,LEN_RU-.0005).z)],m))
        a,b=(LX-.2,LX+.2) if sx>0 else (-LX-.2,-LX+.2);C=[]
        for i,(af,az) in enumerate(S.ARM_AXIS):
            C.append(cyl(V(a,af,az),X_,.066 if i else .085,0,.4,40));dF,dz=S.WHEEL_F[i]-af-.020,S.WHEEL_Z-az+.100;r=math.hypot(dF,dz);a0=math.atan2(dz,dF)      # trunnion of the arm, see spec/running.md
            C.append(xprism(arcslot((af,az),r,a0-math.radians(20),a0+math.radians(20),.042),a,b));C.append(boxo('c',Matrix.Translation(V((a+b)/2,af+r*math.cos(a0+math.radians(20)),BZ+.02)),(.4,.080,.16),None,0))
        C+=[cyl(V(a,S.IDLER[0]-.072,S.IDLER[1]+.056),X_,.080,0,.4,40),cyl(V(a,S.FINAL_DRIVE[0],S.FINAL_DRIVE[1]),X_,.215,0,.4,64)]
        cut(o,*C);O.append(plate(o,.003,(0,.06,.06),.0012,.0009))
        # bump stops, arm keepers, idler crank, track pin cam and final drive housing stand in full/running.py
    # belly in two sheets, butt weld with a backing strip
    J=-.37
    for nm,A,t in(('belly_front',[bk(J+.0012)],S.T_FLOOR_FRONT),('belly_rear',[fw(J-.0012)],S.T_FLOOR_REAR)):
        o=clip(nm,[BOT,up(BZ+t),inset(NL,tN*.0+.040),inset(RL,.040),lt(LX-tL-.001),rt(-(LX-tL-.001))]+A,m);C=[]
        for f in WELLS:
            if (f>J)==(nm=='belly_front'):
                for sx in(1,-1): C.append(boxo('c',Matrix.Translation(V(sx*(LX-tL-.10),f,BZ)),(.19,.235,.2),None,0))
        if nm=='belly_front': C.append(zprism([(EH[0]+x,EH[1]+f) for x,f in rrect(EH[2],EH[3],.185,9)],.2,.6))
        else: C+=[cyl(V(.02,-2.17,.2),Z_,.135,0,.5,48)]
        cut(o,*C);O.append(plate(o,.002,(.07,.08,0),.0014,.0008))
    for f in WELLS:      # floor of each spring well, a pressed plate set 6 mm deep
        for sx in(1,-1): O.append(boxo('well_floor',Matrix.Translation(V(sx*(LX-tL-.10),f,BZ+.0125)),(.205,.250,.012),m,.002));O.append(weld('well',[V(sx*(LX-tL-.10)+a*.094,f+b*.116,BZ+.004) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))],.011,w,int(f*50)+sx,True,k=.42))
    O.append(coarse('belly_joint',[V(-LX+.05,J,BZ),V(LX-.05,J,BZ)],.024,w,2,-Z_,9)[0])
    for sx in(1,-1):
        O.append(weld('belly_side',[V(sx*(LX-tL-.004),2.38,BZ-.001),V(sx*(LX-tL-.004),-2.40,BZ-.001)],.016,w,11+sx,k=.36))
        for f in(.66,-1.18,-2.02):  # screwed drain plugs with a hexagon socket, [R 39]
            c=V(sx*.70,f,BZ+.004);q=lathe('drain_plug',[(0,.012),(0,.033),(.004,.036),(.012,.036),(.012,0),(.0045,0),(.004,.012)] if 0 else [(-.012,0),(-.012,.036),(.003,.036),(.005,.034),(.005,.013),(-.004,.013),(-.004,0)],c,-Z_,M['greenworn'],36,30);O.append(q)
            O.append(lathe('drain_ring',[(-.012,.037),(.0055,.037),(.0055,.052),(.003,.055),(-.012,.055)],c,-Z_,m,36,30,True))
    # covers bolted under the engine, the fan dome, the gearbox drain
    def cover(nm,poly,z,t,bolts):
        o=[zprism(poly,z-t,z)];o[0].name=nm;o[0].data.materials.append(m);bevel(o[0],.002,2);sm(o[0],30)
        for x,f in bolts: o+=hexbolt(nm+'_b',V(x,f,z-t),-Z_,M['greenworn'],.010)
        return o
    c=(.04,-.61);O+=cover('engine_cover',[(c[0]+x,c[1]+f) for x,f in rrect(.36,.44,.03)],BZ+.001,.010,[(c[0]+x*.155,c[1]+f) for x in(1,-1) for f in(-.195,-.065,.065,.195)]+[(c[0]+x,c[1]+f) for x in(-.05,.05) for f in(.195,-.195)])
    O+=cover('gearbox_cover',[(.02+.165*math.cos(t),-2.212+.165*math.sin(t)) for t in np.linspace(0,2*math.pi,48,False)],BZ+.001,.010,[(.02+.148*math.cos(t),-2.212+.148*math.sin(t)) for t in np.linspace(.26,.26+2*math.pi,8,False)])
    O.append(lathe('fan_dome',[(0,.0),(0,.150),(-.006,.176),(-.020,.196),(-.034,.200),(-.036,.198),(-.036,0)][::-1],V(.02,-1.70,BZ-.034),Z_,m,64,30) if 0 else lathe('fan_dome',[(.002,0),(.002,.205),(-.004,.205),(-.020,.194),(-.030,.170),(-.033,.12),(-.033,0)],V(0,-1.82,BZ),Z_,m,64,30))
    O.append(weld('fan_dome',ringpts(V(0,-1.82,BZ),Z_,.207,40),.010,w,14,True,k=.4))
    O.append(lathe('water_drain',[(-.004,.0),(-.004,.021),(.012,.021),(.012,.014),(.0,.014),(0,0)],V(.29,-.49,BZ),-Z_,M['greenworn'],24,30))
    O+=roof(M);O+=joints(M)
    return O
def roof(M):
    m=M['green'];O=[];T=S.TURRET_F;Fr=-.555;o=clip('roof_plate',[TOP,dn(RZ-S.T_ROOF),inset(G,tG*0+.001),bk(Fr),inset(SL,tS+.002),inset(SR,tS+.002)],m)
    # the glacis reaches up to the roof plane: roof ends at the glacis' inner upper edge
    cut(o,clip('c',[G,flipped(inset(G,tG+.0015)),lt(1.4),rt(-1.4),up(2),dn(1)]),cyl(V(0,T,RZ-.1),Z_,S.RING_D/2,0,.3,128));O.append(plate(o,.0025,(.06,.06,0),.0009,.0008))
    # edge of the lower race ring stands in the opening (its teeth and balls belong to the turret), bolts all round from above
    O.append(lathe('ring_seat',[(0,S.RING_D/2-.0005),(0,S.RING_D/2+.075),(.010,S.RING_D/2+.075),(.0115,S.RING_D/2+.073),(.0115,S.RING_D/2-.0005)],V(0,T,RZ-.001),Z_,m,128,30,True))
    # covers over the spring wells and the tank fillers, two or three bolts each [R 41][B4]
    for sx in(1,-1):
        for f,l,wd in((1.02,.150,.085),(-.10,.150,.085)):
            c=(sx*.815 if f<.5 else sx*.800,f);P=[(c[0]+x,c[1]+y) for x,y in oval(wd,l)];q=zprism(P,RZ-.001,RZ+.010);q.name='well_cover';q.data.materials.append(m);bevel(q,.002,2);sm(q,30);O.append(q)
            for d in(1,-1): O+=hexbolt('well_cover_b',V(c[0],c[1]+d*l*.36,RZ+.0095),Z_,M['greenworn'],.012,rot=f+d)
        P=[(sx*.845,1.285),(sx*.690,1.285),(sx*.660,1.250),(sx*.700,1.145),(sx*.845,1.145)];q=zprism(P,RZ-.001,RZ+.011);q.name='filler_cover';q.data.materials.append(m);bevel(q,.0025,2);sm(q,30);O.append(q)
        for x,f in((.815,1.262),(.705,1.262),(.815,1.17)): O+=hexbolt('filler_cover_b',V(sx*x,f,RZ+.0105),Z_,M['greenworn'],.012,rot=x*9)
    return O
def joints(M):
    """all visible seams between the big plates, laid by hand in several runs"""
    m=M['green'];O=[];e=.004
    for sx,nm in((1,'l'),(-1,'r')):
        # band of the glacis edge against the side plate: a run on its rear edge, a thin one on its front edge
        P=SL if sx>0 else SR;a=inset(G,tG)
        def onside(s,gi): # point on the side plate at depth s where the glacis plane moved in by gi cuts it
            p=SP(1,0,s);z=p.z;F0=Fglac(z)-gi/gn[0];return V(sx*p.x,F0,z)
        L=[onside(s,tG) for s in np.linspace(.01,LEN_S-.004,26)];O+=coarse('glacis_side_'+nm,L,.030,m,3,SNV(sx),20+sx)
        L=[onside(s,.0) for s in np.linspace(.01,LEN_S-.004,26)];O.append(weld('glacis_edge_'+nm,L,.013,m,24+sx))
        O.append(weld('side_roof_'+nm,[V(sx*(RX-tS/sn[0]*1.0+.004),Fglac(RZ)-.075,RZ),V(sx*(RX-tS/sn[0]+.004),-.55,RZ)],.016,m,28+sx,k=.24))
        O.append(weld('sponson_floor_'+nm,[V(sx*(LX+.003),Fglac(SZ)-.08,SZ-.004),V(sx*(LX+.003),S.SPONSON_REAR[1]+.03,SZ-.004)],.016,m,30+sx,k=.34))
        O.append(weld('sponson_edge_'+nm,[V(sx*(SX-.026),Fglac(SZ)-.08,SZ-.002),V(sx*(SX-.026),S.SPONSON_REAR[1]+.03,SZ-.002)],.013,m,32+sx,k=.4))
        # vertical side against glacis and lower front plate, seen in the track recess and past the idler
        zz=np.linspace(SZ-.01,S.NOSE[1]+.03,18);O+=coarse('glacis_low_'+nm,[V(sx*(LX+.001),Fglac(z)-tG/gn[0],z) for z in zz],.024,m,2,X_*sx,34+sx)
        nn=(S.NOSE[0]-S.BELLY_FRONT[0])/(S.NOSE[1]-S.BELLY_FRONT[1]);tn=tN*math.hypot(1,nn);O+=coarse('nose_side_'+nm,[V(sx*(LX+.001),S.BELLY_FRONT[0]+(z-S.BELLY_FRONT[1])*nn-tn,z) for z in np.linspace(S.NOSE[1]-.05,BZ+.01,14)],.022,m,2,X_*sx,36+sx)
    # glacis to roof, nose joint, belly to lower front plate
    fr=S.GLACIS_TOP[0];O+=coarse('glacis_roof',[V(x,fr-tG/gn[1]*0-.050,RZ+.001) for x in np.linspace(-RX+.03,RX-.03,40)],.026,m,2,Z_,40)
    O+=coarse('nose',[V(x,S.NOSE[0]-.006,S.NOSE[1]-.004) for x in np.linspace(-LX+.006,LX-.006,40)],.026,m,2,V(0,.8,-.45),42)
    O.append(weld('belly_nose',[V(-LX+.01,S.BELLY_FRONT[0]-.055,BZ-.001),V(LX-.01,S.BELLY_FRONT[0]-.055,BZ-.001)],.018,m,44,k=.22))
    # splash strips: under and above the driver's hatch, beside the ring on both side plates [R 32][R 37][M 09]
    def strip(nm,x0,x1,s,wd,h,sd_):
        o=prism(nm,[(x0,-wd/2),(x1,-wd/2),(x1-.012,wd/2),(x0+.012,wd/2)],-.002,h,GM(0,s),m,.004,2);grid(o,.05);wobble(o,.0015,9,sd_);sm(o,30);r=[(x0,s+wd/2),(x1,s+wd/2),(x1-.012,s-wd/2),(x0+.012,s-wd/2)]
        return [o,weld(nm,[GP(x,q,.002) for x,q in r],.013,m,sd_,True)]
    O+=strip('splash_low',-.070,.458,HS1+.052,.036,.028,50)+strip('splash_top',-.285,.335,.036,.050,.024,51)
    for sx in(1,-1):
        q=[(-.36,.0),(.36,.0),(.325,.062),(-.325,.062)];o=prism('ring_guard',q,-.002,.020,mat4(SP(sx,S.TURRET_F-.02,.066),F_,SNV(sx),SUV(sx)),m,.004,2);O.append(o)
        O.append(weld('ring_guard',[SP(sx,S.TURRET_F-.02+a,.066-b,.001) for a,b in q],.012,m,52+sx,True))
    return O
# ------------------------------------------------------------------ MG bulge, ball and mask
def mg_bulge(M):
    """casting welded on the glacis; local frame MGM: y = 0 is the ring's seat on the front face"""
    O=[];Gi=MGM.inverted();co=Gi@GP(MGX,sG(MGZ));nn=(MGM.to_3x3().inverted()@GN).normalized();up_=(MGM.to_3x3().inverted()@Z_).normalized();fwd=(MGM.to_3x3().inverted()@F_).normalized()
    foot=MGM.inverted()@V(MGX,0,S.MG_HOOD[2])
    def f(X,Y,Z,h):
        hg=(X-co.x)*nn.x+(Y-co.y)*nn.y+(Z-co.z)*nn.z                      # height over the glacis
        z=Y*up_.y+Z*up_.z;yy=Y*fwd.y+Z*fwd.z                                # true height and forward distance from the ball
        t=np.clip(-yy/.50,0,1.2);R=.188-.016*t**1.5;d=(np.sqrt(X*X+(z+.004*t)**2)-R)*.96
        wz=np.clip((.03-z)/.170,0,1);hw=.187+.062*wz                                   # flanks run out to the foot
        q=smax(np.abs(X)-hw*(1-.20*t),z-.0,.05);q=smax(q,-(z+.150),.018);d=smin(d,q,.030)
        d=smax(d,Y-.004,.022)                                                                  # front face with a round rim
        d=smin(d,smax(np.abs(hg-.004)-.012,d-.030,.012),.030)                                   # soft foot
        d=np.maximum(d,-(hg+.012))
        d=d+rough(d.shape,h,31,.0016,.0008,.0004)
        d=smax(d,-np.maximum(np.sqrt(X*X+Z*Z)-.1610,-(Y+.016)),.003)                              # seat of the ring
        d=smax(d,-(np.sqrt((X-.014)**2+Z*Z+(Y+.015)**2)-.0960),.003);d=smax(d,-np.maximum(np.sqrt((X-.014)**2+Z*Z)-.086,Y+.04),.014)   # socket and the way in
        return smax(d,-np.maximum(np.sqrt((X-.014)**2+(z-.004)**2)-.112,yy+.055),.024)      # hollow behind the ball: room for the gun's receiver and its pan magazine
    O.append(sdf_mesh('mg_bulge',f,(-.315,-.66,-.22),(.315,.03,.32),.0042,MGM,M['greenforge'],60000))
    # weld round the foot: walk round the casting on the glacis
    B=rays(O);P=[]
    for k in range(60):
        a=2*math.pi*k/60;c=GM(MGX,sG(MGZ)-.06,.016);d=(c.to_3x3()@Vector((math.cos(a),0,math.sin(a)))).normalized();r=B.ray_cast(c.translation+d*.6,-d)
        if r[0]: P.append(r[0]-GN*.012)
    O+=[weld('mg_bulge',P,.024,M['green'],61,True,True,.15),weld('mg_bulge2',[p+((p-GM(MGX,sG(MGZ)-.06).translation).normalized())*.011-GN*.003 for p in P],.017,M['green'],62,True,True,.17)]
    # horseshoe ring with four countersunk screws, a slot next to each other quarter
    a0,a1=math.radians(29-34),math.radians(235+34);n=44;pts=[(.1575*math.cos(a0+(a1-a0)*i/n),.1575*math.sin(a0+(a1-a0)*i/n)) for i in range(n+1)];pin=[(.0800*math.cos(a0+(a1-a0)*i/n)-.007,.0800*math.sin(a0+(a1-a0)*i/n)) for i in range(n,-1,-1)]
    ring=prism('mg_ring',[(-x,z) for x,z in pts+pin],-.0155,.000,MGM,M['greenforge'],.0015,2);O.append(ring)
    for d in(29,97,167,235):
        a=math.radians(d);O+=slotscrew('mg_ring_s',MGM@Vector((-.1370*math.cos(a),-.0010,.1370*math.sin(a))),MGN,M['greenforge'],.0110,.0004,d)
    # turned seat of the ball, seen from inside: the bore for receiver and magazine, a cone, then the lip round the ball; ends at the inner plane of the glacis
    c=MGM.translation+X_*.014+Z_*.004;seat=lathe('mg_seat',[(-.300,.1085),(-.300,.1125),(-.0520,.1125),(-.0140,.0840),(-.0140,.0725),(-.0250,.0715),(-.0620,.1030),(-.0680,.1085)],c,F_,M['greenforge'],96,34,closed=True)
    cut(seat,prism('c',[(-.4,-.5),(.4,-.5),(.4,.5),(-.4,.5)],-.6,-.0125,GM(MGX,sG(MGZ),0),None));O.append(seat)
    return O
def hull_mg(M):
    """ball, thin dished shield standing 5 cm off the ring (one looks past its edge at the ball, kubinka/11), square snout, DT barrel"""
    m=M['greenforge'];O=[];A=mat4(MGM@Vector((.014,-.015,0)),X_,F_,Z_)          # ball frame: x left, y forward, z up
    by=-.0255;bx=.008;td=math.radians(18);sd,cd=math.sin(td),math.cos(td);dc=(-.037,.0606,.0103);nd=(-.1436,.9619,.2329);Rc=.1836;fe=2.307+A.translation.y      # barrel's place, dish: middle of the rim, radius of the sphere; front end of the snout
    def f(X,Y,Z,h):
        x,y,z=X-dc[0],Y-dc[1],Z-dc[2];yn=x*nd[0]+y*nd[1]+z*nd[2];rr=np.sqrt(np.maximum(x*x+y*y+z*z-yn*yn,0));r=np.sqrt(rr*rr+(yn+.1421)**2)-Rc;d=smax(smax(np.abs(r+.0055)-.0055,rr-.1165,.005),-yn-.02,.002)      # shield, 11 mm thick
        xb=np.abs(X-bx);sn=smax(smax(xb-.0365,Z-by-.031+.35*np.maximum(Y-fe+.03,0),.018),by-.054-Z+.25*np.maximum(fe-.05-Y,0),.010);sn=smax(sn,Y-fe,.005);sn=np.maximum(sn,-(r+.010));sn=np.maximum(sn,-.02-Y);d=smin(d,sn,.022)
        d=d+rough(d.shape,h,71,.0008,.0006,.0004);rb=np.sqrt((X-bx)**2+(Z-by)**2);d=smax(d,-(rb-.0165),.002);d=smax(d,-(np.sqrt((X+.0549-.149*(Y-.093))**2+(Z-.0384-.242*(Y-.093))**2)-.0098),.002);return d
    O.append(sdf_mesh('mg_mask',f,(-.170,.02,-.125),(.100,fe+.010,.150),.0026,A,m,42000))
    dn_=(A.to_3x3()@Vector((0,cd,sd))).normalized();O.append(lathe('mg_ball',[(-.064,0),(-.064,.026),(-.058,.037),(-.043,.054),(-.023,.0645),(0,.0685),(.023,.0645),(.040,.0555),(.050,.0480),(.0885,.0470),(.0885,0)],A.translation-Z_*.006,(A@Vector((dc[0]*.8,.0885*cd*1.1,.0885*sd*1.1))-A.translation).normalized(),M['trackmetal'],56,34))
    O.append(lathe('mg_ball_ring',[(-.004,.0460),(-.004,.0540),(.006,.0550),(.008,.0460)],A@Vector((dc[0]*.65,.066,.024)),dn_,M['greenworn'],40,34,True))
    b=A@Vector((bx,0,by));e=2.520+b.y;O.append(lathe('mg_barrel',[(-.10,0),(-.10,.0140),(e-.085,.0140),(e-.084,.0128),(e-.048,.0126),(e-.046,.0140),(e-.004,.0142),(e,.0130),(e,.0042),(e-.030,.0042),(e-.030,0)],b,F_,M['gunsteel'],32,30))
    return O
MGP=MGM@Vector((.014,-.015,0))
# ------------------------------------------------------------------ driver's hatch
HINGE=(HS0+.026,.040)       # (s,h) of the hinge pin [R 33] section
def lid(M):
    m=M['greenforge'];g=M['green'];O=[];L=GM(HXC,HSC);hw,hh=HW/2,HH/2                      # local: x left, y out, z up the slope
    def f(X,Y,Z,h):
        rx=np.where(Z>0,.028,.080);qx,qz=np.abs(X)-(hw-rx),np.abs(Z)-(hh-rx);r2=np.sqrt(np.maximum(qx,0)**2+np.maximum(qz,0)**2)+np.minimum(np.maximum(qx,qz),0)-rx
        top=.034+.0075*np.clip((Z+.068)/.010,0,1)                                                  # upper half stands a little higher, low step in the middle [M 09]
        top=np.where(np.abs(X)>hw-.030,np.minimum(top,.0345),top)
        d=smax(smax(r2,Y-top,.016),.0-Y,.002)                                                    # flange lying on the glacis
        qx,qz=np.abs(X)-(hw-.050-.05),np.abs(Z)-(hh-.050-.05);r3=np.sqrt(np.maximum(qx,0)**2+np.maximum(qz,0)**2)+np.minimum(np.maximum(qx,qz),0)-.05
        d=np.minimum(d,smax(smax(r3,Y-.01,.002),-.041-Y,.004))                                   # plug that fills the opening
        d=np.maximum(d,-np.maximum(np.maximum(np.abs(X)-(hw-.035),hh-.030-Z),.012-Y)) if 0 else d
        d=d+rough(d.shape,h,81,.0010,.0005,.0003)
        for sx in(1,-1): d=smax(d,-np.maximum(np.maximum(np.abs(X-sx*.112)-.070,np.abs(Z-.120)-.018),-Y-.0),.002)      # windows of the two periscopes under their covers
        for k in(-2,-1,0,1,2): d=smax(d,-np.maximum(np.maximum(np.abs(X-k*.098)-.0268,np.abs(Z-(hh-.026))-.034),-(Y-.012)),.002)   # five hinge gaps
        return d
    O.append(sdf_mesh('driver_lid',f,(-hw-.012,-.05,-hh-.012),(hw+.012,.075,hh+.012),.0036,L,m,70000))
    # two armoured covers over the periscopes, rounded bonnets
    for sx in(1,-1):
        cx=sx*.1065-.006
        def c(X,Y,Z,h):
            x=X-cx;zc=Z-.112
            def body(g):                                                                             # bonnet shrunk by g: rounded back, sloping front, soft corners
                q=smax(smax(np.abs(zc-.004)-.066+g,Y-.119+g,.038),(Y-.070)*.70+(-zc-.056)*.714+g,.026);return smax(q,np.abs(x)-.1025+g,.018)
            d=np.maximum(np.maximum(body(0),-body(.011)),.036-Y);return d+rough(d.shape,h,91+sx,.0007,.0006,.0003)
        O.append(sdf_mesh('visor_cover',c,(cx-.112,.030,.040),(cx+.112,.128,.192),.0030,L,m,16000))
        O.append(boxo('visor_prism',L@Matrix.Translation((cx,.030,.120)),(.120,.050,.026),M['glass'],.002))
        O.append(lathe('visor_pin',[(-.060,0),(-.060,.006),(-.057,.0085),(.057,.0085),(.060,.006),(.060,0)],L@Vector((cx,.060,.1775)),X_,M['greenworn'],16,30))
        # heads of the latch screws near the lower corners
        O.append(lathe('lid_screw',[(-.004,0),(-.004,.0275),(.0008,.0275),(.0018,.026),(.0020,0)],L@Vector((sx*(hw-.072),.0338,-hh+.070)),GN,g,32,40));O.append(weld('lid_screw',ringpts(L@Vector((sx*(hw-.072),.0330,-hh+.070)),GN,.0285,20),.005,g,95+sx,True))
        # ---- inside: latch with its handle
        q=L@Vector((sx*(hw-.072),-.041,-hh+.070));st=M['greenworn'];O.append(lathe('lid_latch_boss',[(0,0),(0,.026),(.012,.026),(.014,.023),(.030,.023),(.032,.020),(.032,0)],q,-GN,st,28,30))
        O.append(prism('lid_latch',[(-.030,-.052),(.030,-.052),(.026,.022),(-.026,.022)],-.066,-.050,mat4(q+GN*.041,X_,GN,GU),st,.003));O.append(tube('lid_latch_handle',[q-GN*.022+X_*0,q-GN*.026-X_*sx*.05+GU*.012,q-GN*.040-X_*sx*.105+GU*.020,q-GN*.050-X_*sx*.135+GU*.024],lambda t:.0085+.003*t,st,14))
        # lower prism boxes with the shutter drive
        O.append(boxo('prism_box',L@Matrix.Translation((cx,-.062,.106)),(.150,.050,.085),st,.004));O.append(boxo('prism_door',L@Matrix.Translation((cx,-.091,.106)),(.142,.008,.075),st,.002));O.append(boxo('prism_glass',L@Matrix.Translation((cx,-.064,.0625)),(.120,.030,.004),M['glass'],.001))
        O.append(tube('shutter_lever',[L@Vector((sx*(hw-.062),-.050,.053)),L@Vector((sx*(hw-.062),-.085,.038)),L@Vector((sx*(hw-.066),-.120,-.002))],.0065,st,12));O.append(lathe('shutter_grip',[(0,0),(0,.0095),(.045,.0105),(.050,.008),(.050,0)],L@Vector((sx*(hw-.066),-.115,.004)),(L.to_3x3()@Vector((0,-.65,-.75))),M['black'],16,30))
        O.append(tube('shutter_sector',[L@Vector((sx*(hw-.062)+.0,-.045,.088)),L@Vector((sx*(hw-.062),-.095,.073)),L@Vector((sx*(hw-.062),-.100,.023)),L@Vector((sx*(hw-.062),-.045,.000))],.004,st,8))
        O.append(prism('hinge_leaf',[(0,0),(1,0)],0,1,L,g) if 0 else lathe('prism_hook',[(0,0),(0,.007),(.018,.007),(.020,.005),(.020,0)],L@Vector((cx,-.095,.078)),-GN,st,14,30))
    # hinge knuckles that belong to the lid (between those of the hull) and the pin
    for k in(-2,-1,0,1,2):
        o=lathe('lid_knuckle',[(-.0245,.011),(-.0245,.0205),(-.0225,.0225),(.0225,.0225),(.0245,.0205),(.0245,.011)],GP(HXC+k*.098,*HINGE),X_,g,28,30,True);p=boxo('lid_knuckle',mat4(GP(HXC+k*.098,HINGE[0]+.022,HINGE[1]-.008),X_,GN,GU),(.048,.030,.040),g,.004);O+=[o,p]
    st=M['greenworn']
    # self-locking catch in the middle with its triangular ring handle
    q=lambda x,y,z:L@Vector((x,y,z));O.append(boxo('lid_catch',L@Matrix.Translation((0,-.057,-hh+.095)),(.044,.034,.080),st,.004));O.append(lathe('lid_catch_pin',[(0,0),(0,.010),(.040,.010),(.043,.007),(.043,0)],q(0,-.057,-hh+.058),-GU,M['bare'],16,30))
    O.append(tube('lid_ring',[q(.0,-.078,-hh+.125),q(.040,-.080,-hh+.195),q(.032,-.080,-hh+.208),q(-.032,-.080,-hh+.208),q(-.040,-.080,-hh+.195)],.0055,st,12,closed=True))
    # forehead pad over the glass, lever of the counterweight with its hand grip
    O.append(boxo('lid_pad',L@Matrix.Translation((0,-.060,.030)),(.300,.036,.034),M['leather_seat'],.010,3))
    O.append(prism('lid_lever',[(-.07,-.041),(.08,-.041),(.195,-.085),(.242,-.115),(.242,-.150),(.205,-.150),(.08,-.105),(-.07,-.075)],-.007,.007,mat4(L@Vector((hw-.040,0,0)),GU,X_,GN),st,.002))
    O.append(tube('lid_grip',[q(hw-.040,-.125,.205),q(hw-.060,-.170,.185),q(hw-.070,-.215,.170)],.011,M['black'],14))
    return O
def lid_frame(M):
    """parts of the driver's hatch that stay on the hull: hinge bar with six knuckles, bevelled landing, spring counterweight under the roof"""
    g=M['green'];O=[];s0=HINGE[0]
    bar=prism('hinge_bar',[(-HW/2+.012,-.004),(HW/2-.012,-.004),(HW/2-.020,.040),(-HW/2+.020,.040)],-.002,.036,GM(HXC,s0-.026),g,.006,3);O+=[bar,weld('hinge_bar',[GP(HXC-HW/2+.02,s0-.068,.002),GP(HXC+HW/2-.02,s0-.068,.002)],.020,g,97)]
    for k in range(6):
        x=HXC+(k-2.5)*.098;O.append(lathe('hinge_eye',[(-.0225,.011),(-.0225,.0205),(-.0205,.0225),(.0205,.0225),(.0225,.0205),(.0225,.011)],GP(x,*HINGE),X_,g,28,30,True));O.append(boxo('hinge_eye',mat4(GP(x,s0-.016,HINGE[1]-.012),X_,GN,GU),(.043,.026,.034),g,.003))
    O.append(lathe('hinge_pin',[(-HW/2+.010,0),(-HW/2+.010,.009),(-HW/2+.013,.0105),(HW/2-.013,.0105),(HW/2-.010,.009),(HW/2-.010,0)],GP(HXC,*HINGE),X_,M['greenworn'],20,30))
    # spring balance [R 33]: tube 19 hangs in a bracket under the roof, rod goes to the lever of the lid
    a=GM(HXC,HSC)@Vector((HW/2-.040,-.132,.223));x=a.x;b=Vector((x,-(-a.y-.30),RZ-.075));b=V(x,Fglac(RZ)-.36,RZ-.078);d=(b-a).normalized();st=M['greyblue_in'];L_=(b-a).length
    O.append(lathe('balance_tube',[(L_-.30,0),(L_-.30,.036),(L_-.292,.040),(L_-.03,.040),(L_-.028,.047),(L_+.030,.047),(L_+.034,.042),(L_+.034,0)],a,d,st,32,30));O.append(lathe('balance_rod',[(.018,0),(.018,.010),(L_+.13,.010),(L_+.133,.008),(L_+.133,0)],a,d,M['bare'],16,30))
    O.append(lathe('balance_eye',[(-.011,.0075),(-.011,.018),(.011,.018),(.011,.0075)],a+d*.0,X_,M['bare'],20,30,True));O.append(lathe('balance_pin',[(-.016,0),(-.016,.0072),(.016,.0072),(.016,0)],a,X_,M['bare'],14,30))
    for q in(1,-1): O.append(boxo('balance_bracket',Matrix.Translation(b+X_*q*.054+Z_*.022),(.010,.060,.078),st,.002));O.append(lathe('balance_trunnion',[(0,0),(0,.010),(.016,.010),(.016,0)],b+X_*q*.045,X_*q,M['bare'],16,30))
    O.append(boxo('balance_bracket',Matrix.Translation(b+Z_*.053),(.118,.060,.010),st,.002));O.append(lathe('balance_knob',[(0,0),(0,.006),(.030,.006),(.030,.022),(.046,.024),(.050,.018),(.050,0)],a+d*(L_-.285)-Z_*.036,-Z_,M['black'],20,30))
    # rubber apron and forehead pad on the glacis' inner side above the opening
    O.append(prism('forehead_pad',rrect(.300,.060,.020),-tG-.034,-tG+.001,GM(HXC,HS0-.055),M['leather_seat'],.008,3))
    return O
# ------------------------------------------------------------------ escape hatch in the floor (hinged, opens downwards)
def lid_floor(M):
    g=M['green'];x,f,wx,wf=EH;O=[];z=BZ+.002;o=zprism([(x+a,f+b) for a,b in rrect(wx-.008,wf-.008,.181,9)],z,z+.018);o.name='floor_lid';o.data.materials.append(g);bevel(o,.002,2);sm(o,30);O.append(o);st=M['greenworn']
    for a,b in((.17,.12),(-.17,.12),(.17,-.12),(-.17,-.12)):
        c=V(x+a,f+b,z+.018);d=Vector((a,-b,0)).normalized();O.append(prism('floor_dog',stadium(.055,.013),0,.010,mat4(c+d*.030+Z_*.018,d,Z_,d.cross(Z_)),st,.002));O+=hexbolt('floor_dog_n',c+d*.012+Z_*.028,Z_,M['bare'],.012);O.append(lathe('floor_dog_s',[(0,0),(0,.0085),(.020,.0085),(.020,0)],c+d*.012,Z_,st,16,30))
    O.append(tube('floor_handle',[V(x+.10,f-.02,z+.03),V(x+.10,f+.05,z+.05),V(x+.02,f+.065,z+.055),V(x+.02,f-.075,z+.055),V(x+.10,f-.06,z+.05)],.006,st,12,closed=True));O.append(boxo('floor_catch',Matrix.Translation(V(x+.17,f,z+.028)),(.09,.035,.028),st,.003))
    return O
def floor_frame(M):
    x,f,wx,wf=EH;P=[(x+a,f+b) for a,b in rrect(wx+.09,wf+.09,.215,9)];o=zprism(P,BZ+S.T_FLOOR_FRONT-.001,BZ+S.T_FLOOR_FRONT+.014);o.name='floor_frame';o.data.materials.append(M['white_in']);cut(o,zprism([(x+a,f+b) for a,b in rrect(wx-.030,wf-.030,.175,9)],.3,.6));bevel(o,.002,1);sm(o,30);O=[o]
    for a in(.06,-.06): O.append(lathe('floor_hinge',[(-.03,0),(-.03,.013),(.03,.013),(.03,0)],V(x-wx/2-.030,f+a,BZ+S.T_FLOOR_FRONT+.022),F_,M['greenworn'],18,30))
    return O
# ------------------------------------------------------------------ white lining: nobody looks through
def lining(M):
    """thin closed skin 2 mm inside all armour faces; open at the hatches, the ring, the deck and the rear hatch"""
    def solid(e):
        e=e+.0005;A=clip('hull_lining',[inset(G,tG+e),inset(NL,tN+e),inset(RL,tR+e),inset(RU,tU+e),up(RZ-S.T_ROOF-e),dn(BZ+.021+e),lt(LX-tL-e),rt(-(LX-tL-e))],M['greyblue_in'])
        B=clip('c',[inset(G,tG+e),inset(RU,tU+e),inset(SL,tS+e),inset(SR,tS+e),up(RZ-S.T_ROOF-e),dn(SZ+S.T_SPONSON_FLOOR+e)]);boolean(A,B,'UNION');return A
    a=solid(0);cut(a,solid(.0025));C=[prism('c',rrect(HW-.080,HH-.080,.060),-.3,.2,GM(HXC,HSC),None,0,0,0),prism('c',oval(.30,.42),-.2,.2,GM(MGX,sG(MGZ)-.03),None,0,0,0),cyl(V(0,S.TURRET_F,RZ-.2),Z_,S.RING_D/2+.001,0,.4,128),
        clip('c',[up(2),dn(RZ-.035),fw(-.56),bk(-3),lt(.86),rt(-.86)]),zprism([(EH[0]+x,EH[1]+f) for x,f in rrect(EH[2]-.02,EH[3]-.02,.18,9)],.3,.6),
        cyl(RP(0,sR(S.REAR_HATCH_C[1]),-.3),RN,S.REAR_HATCH_D/2-.02,0,.5,64)]
    for sx in(1,-1):
        C.append(cyl(RP(sx*S.EXHAUST_X,sR(S.EXHAUST_Z+.12),-.3),RN,.085,0,.5,40));C.append(cyl(V(sx*(LX-.4),*S.FINAL_DRIVE[:2]),X_*sx,.20,0,.6,48))
    cut(a,*C);sm(a,20);return [a]
PIVOTS={'lid_driver':((HXC,-GP(0,*HINGE).y,GP(0,*HINGE).z),(-1,0,0)),'hull_mg':((MGP.x,-MGP.y,MGP.z),(-1,0,0)),'lid_floor':((EH[0]-EH[2]/2-.030,EH[1],BZ+S.T_FLOOR_FRONT+.022),(0,1,0))}
from in_common import fast,park
@fast
def build(M):
    G={}
    for n,f in(('hull',lambda M:shell(M)+mg_bulge(M)+lid_frame(M)+floor_frame(M)),('hull_inner',lining),('lid_driver',lid),('lid_floor',lid_floor),('hull_mg',hull_mg)): G[n]=f(M);park()
    return G
