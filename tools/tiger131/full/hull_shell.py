"""Bare armour of Tiger 131: group 'hull' (outside plates, joints, welds, markings) and 'hull_inner' (everything of the shell seen from inside).
All section polygons are (F,z); plates are cut from solid stock, bevelled, sliced fine and then roughened, so no edge is ruler-straight."""
from lib import *
import spec as S
from mathutils.bvhtree import BVHTree
import time
nz=noise.noise
def lerp(a,b,t): return a+(b-a)*t
def ipt(P,F):
    """piecewise linear z(F) through points in any order"""
    P=sorted(P);f=[p[0] for p in P];z=[p[1] for p in P]
    return z[0]+(F-f[0])*(z[1]-z[0])/(f[1]-f[0]) if F<f[0] else z[-1]+(F-f[-1])*(z[-1]-z[-2])/(f[-1]-f[-2]) if F>f[-1] else float(np.interp(F,f,z))
A_=S.HULL_PROFILE;_t,_f=A_['driver_plate_top'],A_['driver_plate_foot'];_s=math.tan(math.radians(9));_c=math.cos(math.radians(9))
fo=lambda z:_f[0]+(_f[1]-z)*(_f[0]-_t[0])/(_t[1]-_f[1])                    # driver plate, outer face F(z)
fi=lambda z:fo(z)-S.T_DRIVER_PLATE/_c                                       # inner face
B_=A_['nose_top'];C_=A_['nose_bottom'];gl=lambda F:_f[1]+(F-_f[0])*(B_[1]-_f[1])/(B_[0]-_f[0])   # glacis top z(F)
R_=S.REAR_PLATE_FRAME;rp=lambda s,o=0:(R_[0]+R_[1]*s+R_[2]*o,R_[3]+R_[4]*s+R_[5]*o)               # rear plate: s down, o out -> (F,z)
fr=lambda z,o=0:rp((R_[3]+R_[5]*o-z)/-R_[4],o)[0]                                                  # F on the plane o=const at height z
under=lambda F:ipt(S.SPONSON_BOTTOM,F);flo=lambda F:ipt(S.SPONSON_FLOOR_IN,F)

BELLY_DRAINS=((-.593,2.322),(.360,-1.910),(-.360,-1.910));BELLY_COVERS=((.300,-1.420),(-.300,-1.420));BELLY_HOLE_R=.125   # tiger1.info, Engine Access
# ------------------------------------------------------------------ plate making
def ext(name,poly,x0,x1,mat):
    """(F,z) polygon extruded across the vehicle from x0 to x1"""
    bm=bmesh.new();P=[bm.verts.new(V(x0,*p)) for p in poly];Q=[bm.verts.new(V(x1,*p)) for p in poly];n=len(poly);bm.faces.new(P);bm.faces.new(Q)
    for i in range(n): bm.faces.new((P[i],P[(i+1)%n],Q[(i+1)%n],Q[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat)
def flat(name,poly,z0,z1,mat):
    """(x,F) polygon extruded from z0 to z1; z may be functions of (x,F)"""
    f=lambda z,p:z(*p) if callable(z) else z;bm=bmesh.new();P=[bm.verts.new(V(*p,f(z0,p))) for p in poly];Q=[bm.verts.new(V(*p,f(z1,p))) for p in poly];n=len(poly);bm.faces.new(P);bm.faces.new(Q)
    for i in range(n): bm.faces.new((P[i],P[(i+1)%n],Q[(i+1)%n],Q[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat)
def loft(name,secs,mat):
    bm=bmesh.new();R=[[bm.verts.new(p) for p in s] for s in secs];n=len(R[0]);bm.faces.new(R[0]);bm.faces.new(R[-1])
    for a,b in zip(R,R[1:]):
        for i in range(n): bm.faces.new((a[i],a[(i+1)%n],b[(i+1)%n],b[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat)
def cyl(p,axis,r0,r1,h0,h1,seg=64):
    return lathe('cut',[(h0,0),(h0,r0),(h1,r1),(h1,0)],Vector(p),Vector(axis),None,seg,None)
def slice_(o,ax,step,off=0):
    """cut every face crossing the planes ax=const, so that a plate gets vertices to bend"""
    bm=bmesh.new();bm.from_mesh(o.data);lo=min(v.co[ax] for v in bm.verts);hi=max(v.co[ax] for v in bm.verts);n=[0,0,0];n[ax]=1;k=max(1,round((hi-lo)/step));rest=list(bm.faces)
    for i in range(1,k):
        c=lo+(hi-lo)*(i+off*math.sin(i*2.4))/k;co=[0,0,0];co[ax]=c
        E=set();W=set()
        for f in rest: E.update(f.edges);W.update(f.verts)
        r=bmesh.ops.bisect_plane(bm,geom=list(W)+list(E)+rest,dist=1e-5,plane_co=co,plane_no=n)
        rest=[f for f in r['geom'] if isinstance(f,bmesh.types.BMFace) and max([v.co[ax] for v in f.verts])>c+1e-4]
    bm.to_mesh(o.data);bm.free();return o
def forge(o,wav=.0007,edge=.0011,sc=2.6,keep=None):
    """rolled plate is not flat and a flame-cut edge is not straight: low waves everywhere, tremble on every edge"""
    me=o.data;me.update();bm=bmesh.new();bm.from_mesh(me);bm.normal_update()
    for v in bm.verts:
        F_=v.link_faces;k=0
        if len(F_)>1:
            n0=F_[0].normal
            if min(n0.dot(f.normal) for f in F_[1:])<.97: k=1
        p=v.co;d=wav*nz(p*sc)+wav*.5*nz(p*9)
        if k: d+=edge*nz(p*38)+edge*.55*nz(p*120)
        v.co=p+v.normal*d*(keep(p) if keep else 1)
    bm.to_mesh(me);bm.free();sm(o,32);return o
def plate(o,bev=.0035,steps=(.02,.02,.03),wav=.0007,edge=.0011,seg=2,**k):
    if bev: bevel(o,bev,seg)
    for ax in(0,1,2):
        if steps[ax]: slice_(o,ax,steps[ax])
    return forge(o,wav,edge,**k)
def lump(p,r,seed=0,sq=(1,1,1),sub=2,am=.28):
    """irregular little ball, tool for shot marks"""
    bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1);s=Vector((seed*7.3,seed*1.7,seed*3.1))
    for v in bm.verts: v.co=Vector(p)+Vector([v.co[i]*sq[i]*r for i in range(3)])*(1+am*nz(v.co*1.4+s)+am*.5*nz(v.co*3.4+s))
    return obj('lump',bm)
def scars(o,L):
    """shot marks, gouges: L=[(point, outward normal, radius, depth, seed, (stretch along vehicle, stretch up), rim)]; the mesh is refined round each mark only"""
    from mathutils.kdtree import KDTree
    bm=bmesh.new();bm.from_mesh(o.data);bm.verts.ensure_lookup_table();VS=list(bm.verts);kd=KDTree(len(VS))
    for i,v in enumerate(VS): kd.insert(v.co,i)
    kd.balance()
    for p,n,r,dp,sd,st,rim in L:
        p=Vector(p);n=Vector(n).normalized();u=V(0,1,0) if abs(n.y)<.8 else Vector((1,0,0));u=(u-n*u.dot(n)).normalized();w=n.cross(u);R_=r*max(st)*1.7;S3=Vector((sd*3.3,sd*1.1,sd*2.7))
        loc={VS[i] for _,i,_ in kd.find_range(p,R_+.055)}
        for it in range(6):
            E={e for v in loc if v.is_valid for e in v.link_edges};E=[e for e in E if e.calc_length()>max(.0016,r*.38) and ((e.verts[0].co+e.verts[1].co)/2-p).length<R_+e.calc_length()*.5 and max(abs((q.co-p).dot(n)) for q in e.verts)<.02]
            if not E: break
            g=bmesh.ops.subdivide_edges(bm,edges=E,cuts=1,use_grid_fill=True);loc.update(x for x in g['geom'] if isinstance(x,bmesh.types.BMVert))
        for v in loc:
            if not v.is_valid: continue
            d=v.co-p;h=d.dot(n)
            if abs(h)>.006: continue
            a=d.dot(u)/st[0];b=d.dot(w)/st[1];q=math.hypot(a,b)/r*(1+.35*nz(v.co*(.9/r)+S3)+.15*nz(v.co*(2.6/r)+S3))
            if q<1: v.co-=n*dp*(1-q*q)**.65*(1+.4*nz(v.co*(1.5/r)-S3))
            if q<1.7: v.co+=n*dp*rim*math.exp(-((q-1.13)/.2)**2)*(1+.8*nz(v.co*(1.1/r)))
    bm.to_mesh(o.data);bm.free();sm(o,34);return o
def crust(o,sel,size,fn):
    """fine skin on some faces only (flame-cut or hammered edges): refine the faces chosen by sel(face), then move their vertices by fn(co) along the normal"""
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update()
    for it in range(5):
        F=[f for f in bm.faces if sel(f)];E=list({e for f in F for e in f.edges if e.calc_length()>size*1.5})
        if not E: break
        bmesh.ops.subdivide_edges(bm,edges=E,cuts=1,use_grid_fill=True);bm.normal_update()
    W={v:v.normal.copy() for f in bm.faces if sel(f) for v in f.verts if all(sel(g) for g in v.link_faces)}
    for v,n in W.items(): v.co+=n*fn(v.co)
    bm.to_mesh(o.data);bm.free();sm(o,34);return o
def melt(o,P,size=.0028,it=7):
    """soften shot bites: P=[(centre, radius)]; refine there, then let the sharp boolean rims flow, with a little tremble"""
    bm=bmesh.new();bm.from_mesh(o.data);near=lambda c:any((c-p).length<r for p,r in P)
    for _ in range(6):
        E=[e for e in bm.edges if near((e.verts[0].co+e.verts[1].co)/2) and e.calc_length()>size*1.5]
        if not E: break
        bmesh.ops.subdivide_edges(bm,edges=E,cuts=1,use_grid_fill=True)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
    for _ in range(it): bmesh.ops.smooth_vert(bm,verts=[v for v in bm.verts if any((v.co-p).length<r*.93 for p,r in P)],factor=.5,use_axis_x=True,use_axis_y=True,use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        if any((v.co-p).length<r*.8 for p,r in P): v.co+=v.normal*(.0009*nz(v.co*95)+.0005*nz(v.co*240))
    bm.to_mesh(o.data);bm.free();sm(o,38);return o
def join(L,name=None):
    C=bpy.context.scene.collection.objects;[C.link(o) for o in L if o.name not in C]
    bpy.ops.object.select_all(action='DESELECT')
    for o in L: o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]
    if len(L)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active;o.select_set(False)
    if name: o.name=name
    return o
def weldpaint():
    """hull paint for the weld seams without worn edges: on 'cast' every ripple counted as a sharp edge and turned primer brown"""
    import mats2,camo
    return bpy.data.materials.get('weldpaint') or mats2.coat('weldpaint',camo.SAND,camo.OLIVE,camo=.64,cast=.15,wear=.35,spot=.15,dust=.5,dirt=.22,dirtc='6e5a3c')
def seam(name,A,B,out,bulge,mat,seed=0,pitch=.010,rip=.0011,step=.0026,n=9,wander=.10,sink=.005,closed=False,blob=1.,ends=True):
    """broad hand-laid seam between the two edge lines A and B (polylines with the same number of points): crescent ripples, restarts, wandering edges"""
    if mat is not None and mat.name=='cast': mat=weldpaint()
    A=[Vector(p) for p in A];B=[Vector(p) for p in B]
    if closed: A.append(A[0]);B.append(B[0])
    M=[(a+b)/2 for a,b in zip(A,B)];S_=[0]
    for a,b in zip(M,M[1:]): S_.append(S_[-1]+(b-a).length)
    step*=1.3;k=max(3,int(S_[-1]/step));w=sum((a-b).length for a,b in zip(A,B))/len(A);rng=np.random.default_rng(seed+11);bm=bmesh.new();R=[];j=0;ph=0;gap=rng.uniform(.08,.2);amp=1;last=0;sd=Vector((seed*3.7,seed*1.3,seed*.9));N=(k if closed else k+1)
    for i in range(N):
        s=S_[-1]*i/k
        while j<len(S_)-2 and s>S_[j+1]: j+=1
        t=(s-S_[j])/max(1e-9,S_[j+1]-S_[j]);a=A[j].lerp(A[j+1],t);b=B[j].lerp(B[j+1],t);o_=out(t+j) if callable(out) else Vector(out);c=(a+b)/2;d=b-a
        if s-last>gap: last=s;gap=rng.uniform(.08,.24);amp=rng.uniform(.75,1.25);ph+=rng.uniform(.3,.8)
        ph+=S_[-1]/k/pitch*(1+.5*nz(c*40+sd));e=1 if closed or not ends else min(1,(min(i,N-1-i)+1)*step/(w*.45));e=math.sqrt(max(0,1-(1-e)**2)) if e<1 else 1
        a=a+d*(wander*(nz(c*21+sd)+.6*nz(c*70+sd))+(1-e)*.5);b=b+d*(wander*(nz(c*21-sd)+.6*nz(c*70-sd))-(1-e)*.5);row=[]
        for q in range(n+1):
            u=q/n;v=2*u-1;r=1-v*v;p=a.lerp(b,u);f=(ph+.75*r+.35*nz(p*45+sd))%1;edge=min(1,r*3.2)
            h=bulge*amp*r**.75+rip*edge*((1-f)**1.3*1.25-.45)+rip*blob*edge*nz(p*85+sd)
            row.append(bm.verts.new(p+o_*h))
        row+=[bm.verts.new(b-o_*sink),bm.verts.new(a-o_*sink)];R.append(row)
    m=n+3
    for X,Y in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for q in range(m): bm.faces.new((X[q],X[(q+1)%m],Y[(q+1)%m],Y[q]))
    if not closed: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('weld_'+name,bm,mat,180);o['w']=w;return o
def skin(name,poly,mat,holes=(),steps=(.035,.035,.035),wav=.0009,seed=0,t=.0028):
    """visible inner face of a plate: sheet along the 3D polygon `poly` (V points, counter-clockwise seen from inside the tank), holes = cutter solids"""
    poly=[Vector(p) for p in poly];no=Vector((0,0,0))
    for i in range(len(poly)): no+=poly[i].cross(poly[(i+1)%len(poly)])
    no.normalize()
    if no.dot(V(0,.3,1.6)-sum(poly,Vector())/len(poly))<0: no=-no;poly=poly[::-1]
    bm=bmesh.new();A=[bm.verts.new(p+no*t) for p in poly];B=[bm.verts.new(p-no*.0008) for p in poly];n=len(poly);bm.faces.new(A);bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    for c in holes: boolean(o,c)
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update();bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.dot(no)<-.9],context='FACES');bm.to_mesh(o.data);bm.free()
    for ax in(0,1,2):
        if steps[ax]: slice_(o,ax,steps[ax])
    bm=bmesh.new();bm.from_mesh(o.data);s=Vector((seed*5.1,seed*2.3,seed))
    for v in bm.verts:
        if v.normal.dot(no)>.5 or 1: v.co+=no*wav*(.6*nz(v.co*4+s)+.4*nz(v.co*17+s))
    bm.to_mesh(o.data);bm.free();sm(o,32);o['inner']=1;return o

# ------------------------------------------------------------------ outside
def front(M):
    """driver plate, glacis, nose, lower nose"""
    m,c=M['rolled'],M['cast'];O=[];zb=1.334
    def sec(x):
        a=abs(x);k=max(0,(a-S.RIDGE_LEVEL_X)/(S.RIDGE_END[0]-S.RIDGE_LEVEL_X));e=1 if a>1.488 else 0;zt=lerp(_t[1],S.RIDGE_END[2]-.002,k);F0=fo(zt)
        zc=lerp(zt,zt-.005,k);P=[(fo(zb),zb),(F0,zt),(F0-lerp(.047,.054,k),zc)]
        P+=[(2.448,1.801),(2.4355,1.778)] if e else [(2.462,1.8225),(2.4615,1.7955)]
        P+=[(fi(1.7955 if not e else 1.777),1.7955 if not e else 1.777),(fi(zb+.012)+.0,zb+.012)]
        return [V(x,*p) for p in P]
    d=loft('driver_plate',[sec(x) for x in(-1.57,-1.489,-1.487,-1.18,1.18,1.487,1.489,1.57)],m);ax=V(0,_c,math.sin(math.radians(9)));B=lambda x,z,o=0:V(x,fo(z),z)+ax*o   # point on the outer face, o out
    # visor: slit through the plate, narrow glass box towards the inside; axle holes; pockets of the side covers
    vz=(S.VISOR_SLIT_Z[0]+S.VISOR_SLIT_Z[1])/2+.004;fm=lambda x,z:frame(B(x,z),ax)
    cu=loft('cut',[[fm(S.VISOR_X,vz)@Vector((sx*w,y,sz*h)) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))] for y,w,h in((.02,.186,.030),(-.046,.172,.027),(-.048,.120,.038),(-.13,.120,.040))],None);boolean(d,cu)
    # ball mount: seat of the ball, wider on the outside
    cu=lathe('cut',[(-.13,0),(-.13,.104),(-.052,.104),(.02,.150),(.02,0)],B(S.MG_BALL_X,S.MG_BALL_Z),ax,None,72,None);boolean(d,cu)
    bevel(d,.0035,2)
    slice_(d,0,.021);slice_(d,2,.034);forge(d,.0009,.0013,2.4)
    # the two half-round hits in the top edge, their pushed-out lips, small nicks, fragment scars at the left end
    bite=[lump(B(.124,1.880),.0165,3,(1,1.6,1.15),3,.16),lump(B(.166,1.880),.0215,5,(1,1.5,1.0),3,.16),lump(B(.47,1.879),.007,6),lump(B(.53,1.878),.006,8),lump(B(-.31,1.879),.005,9),lump(B(-.92,1.8785),.006,2),lump(B(.88,1.878),.0055,12)];boolean(d,join(bite));melt(d,[(B(.146,1.876,-.008),.052),(B(.47,1.878,-.002),.014),(B(.53,1.877,-.002),.012)])
    rng=np.random.default_rng(4);L=[(B(x,z),ax,r,r*.34,i,(1.35,.8),.5) for i,(x,z,r) in enumerate(((.124,1.8565,.012),(.166,1.853,.015)))]   # metal pushed out below the hits
    for i in range(46):
        x=rng.uniform(.80,1.08) if i<20 else rng.uniform(1.36,1.545);z=rng.uniform(1.79,1.862) if i<20 else rng.uniform(1.50,1.825);r=rng.uniform(.003,.0075);L.append((B(x,min(z,1.866-max(0,x-1.18)*.08-r*1.5)),ax,r,r*rng.uniform(.25,.5),i,(rng.uniform(.8,1.6),1),.30))
    for i in range(24): x=rng.uniform(-1.5,1.5);z=rng.uniform(1.47,1.855);r=rng.uniform(.0025,.0055);L.append((B(x,min(z,1.860-max(0,abs(x)-1.18)*.08)),ax,r,r*.35,i+60,(rng.uniform(.8,2.2),1),.25))
    scars(d,L);crust(d,lambda f:abs(f.normal.x)>.93 and abs(f.calc_center_median().x)>1.566,.0048,lambda p:.0011*nz(p*62)+.0009*nz(p*150)-.0010*max(0,nz(p*28))-.0002);d['part']=1;O.append(d)
    O+=[lathe('lip',[(-.004,.0),(-.002,.0150*q),(.0022,.0172*q),(.0012,.0205*q),(-.004,.024*q)],B(x,z),ax,m,28,70) for x,z,q in()]
    # plugged sight holes: rough rings with a small pit
    for i,x in enumerate((.450,.556)):
        p=B(x,1.7535,-.0004);q=ringpts(p,ax,.0125,24);O.append(seam('sight%d'%i,[p+(a-p)*1.08 for a in q],[p+(a-p)*1.86 for a in q],ax,.0013,c,40+i,.0046,.0009,.0013,8,.22,.003,True,1.8));O.append(lathe('sightp%d'%i,[(-.003,0),(-.003,.0150),(.0002,.0147),(.0008,.0115),(.0009,.005),(.0008,0)],p,ax,m,36,60))
    # glacis: lies between the side plates, its rear edge let into the driver plate
    gn=Vector((0,(_f[1]-B_[1])/(B_[0]-_f[0]),1)).normalized();gn=V(0,math.sin(math.atan2(_f[1]-B_[1],B_[0]-_f[0])),math.cos(math.atan2(_f[1]-B_[1],B_[0]-_f[0])));t=S.T_GLACIS;dn=lambda F,q:(F-gn[1]*-1*-q*1.0,gl(F)-gn.z*q)
    dn=lambda F,q:(F-abs(gn.y)*q,gl(F)-gn.z*q);SF=3.3145;xw=.8985
    g=ext('glacis',[dn(2.572,0),dn(SF,0),dn(SF,t),dn(2.572,t)],-xw,xw,m);O.append(plate(g,.0025,(.02,.03,0),.0008,.0010))
    # nose: carries the glacis on a ledge; its lower end runs on to the outer face of the lower nose
    no=Vector((C_[0]-B_[0],C_[1]-B_[1],0)).normalized();ni=(-abs(no.y),abs(no.x))   # inward normal in (F,z)
    ni=(-math.cos(math.radians(25)),math.sin(math.radians(25)));q0=dn(SF+.004,0);q1=dn(SF+.004,t+.001);iN=lambda z:(B_[0]+ni[0]*.1)+(z-(B_[1]+ni[1]*.1))*math.tan(math.radians(25))
    lb=A_['lower_nose_to_belly'];ls=(C_[1]-lb[1])/(C_[0]-lb[0]);z=.64
    for _ in range(30): z=lb[1]+(iN(z)-lb[0])*ls
    J=(iN(z),z);zi=dn(3.249,t+.001)[1]
    n=ext('nose',[B_,q0,q1,(iN(zi),zi),J,C_],-xw,xw,m);O.append(plate(n,.004,(.02,.03,.035),.0009,.0014))
    L=S.HULL_INNER_POLY;ln=ext('lower_nose',[(J[0]-.003,J[1]-.0015),(lb[0]+.012,lb[1]+.005),(L[4][0]+.002,L[4][1]-.004),(iN(L[3][1])+.004,L[3][1]-.002)],-xw,xw,m);O.append(plate(ln,.003,(.03,.04,0),.0008,.001))
    # ---- seams
    O.append(seam('foot',[B(x,1.4565) for x in(-.965,-.3,.3,.965)],[V(x,_f[0]+.0165,gl(_f[0]+.0165)) for x in(-.965,-.3,.3,.965)],(V(0,.75,.66)),.0022,c,1,.0085,.0013,.0026,7))
    e=.0002;ws=[(-.945,3.297),(-.5,3.302),(0,3.309),(.4,3.316),(.875,3.321)];W=[]   # skewed seam behind the glacis edge
    W.append(seam('gn',[V(x,F+.0055,gl(F+.0055)) for x,F in ws],[V(x,F-.0075,gl(F-.0075)+.0004) for x,F in ws],gn,.0011,c,9,.0085,.0007,.0026,6,.05,.009,blob=1.0))
    O+=W
    # paint rubbed off the crest of that seam and off the front edge: short bright dashes
    T=rays([o for o in O if o.name.startswith(('glacis','nose','weld_gn'))]);bm=bmesh.new();vv={};dx,dF=.0030,.0014
    def vt(i,j,f0):
        k=(i,round(j+f0/dF))
        if k not in vv: h=T.ray_cast(V(-.95+i*dx,k[1]*dF,1.45),Vector((0,0,-1)),.4);vv[k]=bm.verts.new((h[0] if h[0] else V(-.95+i*dx,k[1]*dF,1.31))+Vector((0,0,.0003)))
        return vv[k]
    for lin,hw,th in((lambda x:float(np.interp(x,[w[0] for w in ws],[w[1] for w in ws])),.0026,-.26),):
        for i in range(14,620):
            x=-.95+i*dx
            if not -.88<x<.86 or nz(Vector((x*46,hw*900,3.3)))+.5*nz(Vector((x*9,1.7,hw*500)))<th: continue
            f0=round(lin(-.95+round(i/8)*8*dx)/dF)*dF
            for j in range(-5,5):
                if abs((j+.5)*dF)<hw*(1+.9*nz(Vector((x*70,j*.4,7)))) :
                    Q=[vt(i,j,f0),vt(i+1,j,f0),vt(i+1,j+1,f0),vt(i,j+1,f0)]
                    try: bm.faces.new(Q)
                    except ValueError: pass
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bm.normal_update();bmesh.ops.reverse_faces(bm,faces=[f for f in bm.faces if f.normal.z<0]);o=obj('decal_rub',bm,M['bare'],180);o['lo']=0;O.append(o)
    for s in(1,-1):   # glacis edge to the side plates, ground down
        O.append(seam('gs%d'%s,[V(s*.889,F,gl(F)) for F in(2.62,3.0,3.352)],[V(s*.909,F,gl(F)-.0008) for F in(2.62,3.0,3.352)],gn,.0006,c,20+s,.011,.0010,.003,6,.12))
        nn=V(0,math.cos(math.radians(25)),-math.sin(math.radians(25)));fN=lambda z:B_[0]-(B_[1]-z)*math.tan(math.radians(25))
        O.append(seam('ns%d'%s,[V(s*.8885,fN(z)-.0005,z) for z in(1.262,1.0,.70)],[V(s*.9006,fN(z)+.0125,z-.002) for z in(1.262,1.0,.70)],(nn+Vector((-s*.9,0,0))).normalized(),-.0021,c,25+s,.010,.0003,.0034,6,.03,blob=.5))
    O.append(seam('nl',[V(x,C_[0]-.030-.012,C_[1]-.0205) for x in(-.89,0,.89)][:0] or [V(x,J[0]+.012,J[1]+.012*ls) for x in(-.89,0,.89)],[V(x,J[0]-.016,J[1]-.016*ls) for x in(-.89,0,.89)],V(0,.454,-.891),.0015,c,30,.012,.0014,.0036,7))
    return O
def sides(M):
    m,c=M['rolled'],M['cast'];O=[];sideplates={}
    ztop=S.ROOF_Z
    for s in(1,-1):
        # ---- superstructure side
        zr=under(-2.36);P=[(fi(1.334)-.0025,1.334),(2.145,1.334),(.324,1.211),(fr(zr,-.0015),zr),(fr(ztop,-.0015),ztop),(2.4185,ztop),(fi(1.772)-.0025,1.774)]
        o=ext('side_%s'%('l' if s>0 else 'r'),P,s*S.SUPER_X_IN,s*S.SUPER_X_OUT,m)
        boolean(o,boxo('c',Matrix.Translation(V(s*1.4805,0,1.85)),(.1,8,.1052),None,0))                       # seat of roof plate and grilles: 40 wide, 25 deep, whole length
        r=ext('c',[(fr(1.0,-.0805)-0,1.0),(fr(1.9,-.0805),1.9),(-3,1.9),(-3,1.0)],s*1.40,s*1.5245,None);boolean(o,r) # notch for the rear plate
        plate(o,.003,(0,.026,.033),.0009,.0012)
        rng=np.random.default_rng(7 if s>0 else 3);sc=[]
        big=[] if s>0 else [(1.022,1.72,.015),(1.152,1.485,.013),(1.222,1.475,.010),(1.282,1.482,.014),(.892,1.49,.012)]     # bullet scars of the right side
        for i,(F,z,q) in enumerate(big): sc.append((V(s*1.5700,F,z),(s,0,0),q,q*.42,i+2,(1.25,1),.32))
        for i in range(28): r=rng.uniform(.0025,.006);sc.append((V(s*1.5700,rng.uniform(-2.2,2.3),rng.uniform(1.38,1.80)),(s,0,0),r,r*rng.uniform(.2,.4),i+20,(rng.uniform(.9,4.5),1),.25))
        scars(o,sc);O.append(o);sideplates[s]=o
        # ---- lower side with tow plate in front and tow lug behind
        T=S.TOW_PLATE_FRONT;arc=lambda c0,r,a0,a1,n:[(c0[0]+r*math.cos(math.radians(lerp(a0,a1,i/n))),c0[1]+r*math.sin(math.radians(lerp(a0,a1,i/n)))) for i in range(n+1)]
        fc=(3.3445,gl(3.3445)-.0465);P=[(2.612,gl(2.612)-.0012),(3.336,gl(3.336)-.0012)]+arc(fc,.0455,80,2,7)+[(3.3925,1.20),(3.4015,1.05)]
        # the tow plate ends just below the shackle eye; behind it the plate follows the final-drive drum as a disc (photos 01/04, 01/08)
        SC=(S.SPROCKET_F,S.SPROCKET_Z);RD=.3875;zn=.888;P+=arc((3.4105-.030,zn+.030),.030,0,-90,7)+[(3.300,zn-.0005),(3.2895,zn-.002),(3.2835,zn-.0065)]+arc(SC,RD,9.0,-122.4,54)
        P+=[(-2.110,.487),(fr(.645,.004),.645),rp(1.205,.036),rp(1.05,.036),rp(.958,.0375),rp(.950,.041),rp(.9455,.049),rp(.9435,.070),rp(.940,.0845),rp(.930,.0945),rp(.915,.1005)]
        P+=[rp(.832+.099*math.cos(a),.0265+.099*math.sin(a)) for a in np.linspace(math.radians(56),math.radians(180),15)]
        P+=[(fr(1.122,-.02),1.1215),(-1.2,flo(-1.2)-.026)]+[(F,flo(F)-.0255) for F in(-.718,.324,1.442,2.485)]+[(2.487,1.3325),(2.612,1.3325)]
        o=ext('lower_%s'%('l' if s>0 else 'r'),P,s*S.LOWER_X_IN,s*S.LOWER_X_OUT,m);X=Vector((s,0,0))
        boolean(o,cyl(V(s*.93,*S.SHACKLE_BOLT),X,.0265,.0265,-.06,.06,40));q=rp(.832,.028);boolean(o,cyl(V(s*.93,*q),X,.036,.036,-.06,.06,40))
        boolean(o,cyl(V(s*.93,S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z),X,.100,.100,-.06,.06,72));boolean(o,cyl(V(s*.93,S.IDLER_CRANK_F,S.IDLER_CRANK_Z),X,.100,.100,-.06,.06,72))
        boolean(o,cyl(V(s*.954,S.SPROCKET_F,S.SPROCKET_Z),X,.312,.312,0,.05,96));boolean(o,cyl(V(s*.954,S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z),X,.162,.162,0,.05,72))   # shallow machined bed of the final drive
        g=arc(SC,.361,7,-126,48)+[(q_[0],q_[1]) for q_ in arc(SC,.46,-126,7,30)];boolean(o,ext('c',g,s*.880,s*.9235,None))   # its inboard edge is stepped back
        hl=[(SC,RD),(SC,.361),(S.SHACKLE_BOLT,.0265),(q,.036),((S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z),.10),((S.IDLER_CRANK_F,S.IDLER_CRANK_Z),.10),((S.SPROCKET_F,S.SPROCKET_Z),.312),((S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z),.162)];plate(o,.0035,(0,.029,.034),.0009,.0014,keep=lambda p:.12 if any(abs(math.hypot(-p.y-c[0],p.z-c[1])-r)<.006 for c,r in hl) else 1);crust(o,lambda f:abs(f.normal.x)<.35 and (f.calc_center_median().y<-3.15 and f.calc_center_median().z>.92 or f.calc_center_median().y>2.31) and abs(f.calc_center_median().x)>.9,.0052,lambda p:.0008*nz(Vector((p.x*9,p.y*230,p.z*230)))+.0007*nz(p*70));O.append(o)
        # hull side below: interlocked tabs of the nose and rear plates, weld round each
        def slot(nm,cF,cz,ang,hl,hw,sd):
            d=(math.sin(math.radians(ang)),math.cos(math.radians(ang)));e=(d[1],-d[0]);Q=[]
            for k in range(28):
                a=2*math.pi*k/28;ca,sa=math.cos(a),math.sin(a);l=(hl-hw)*(1 if sa>=0 else -1);Q.append((ca,sa,l))
            f=lambda w:[V(s*.9602,cF+e[0]*ca*(hw+w)+d[0]*(l+sa*(hw+w)),cz+e[1]*ca*(hw+w)+d[1]*(l+sa*(hw+w))) for ca,sa,l in Q]
            O.append(seam(nm+str(s),f(-.006),f(.006),X,.0026,c,sd,.0056,.0017,.0013,8,.12,.004,True,1.0))
        slot('tabn',3.249,1.1475,25,.099,.045,50+s);slot('tabr',fr(.93,-.096),.93,-9,.115,.031,60+s);slot('tabu',2.545,1.385,-9,.05,.03,64+s) if 0 else None
        # ---- scalloped flange iron: horizontal leg with rivets, vertical leg cut in arches
        tooth=[2.069,1.912,1.741,1.587,(1.430,1.326),1.163,1.004,.840,.680,.520,.365,(.262,.150),-.010,-.170,-.330,-.490,-.650,-.810,-.970,-1.130,(-1.232,-1.340),-1.500,-1.660,-1.820,-1.980,-2.140]
        top=.094;E=[];cen=[];prev=None;E+=[(2.290,.018),(2.262,.030),(2.215,.052),(2.170,.066)]
        prev=2.170
        for t_ in tooth:
            a,b=t_ if isinstance(t_,tuple) else (t_+.012,t_-.012);w=prev-a
            if prev!=2.170: cen.append((prev+a)/2)
            n=11 if prev!=2.170 else 3
            for k in range(1,n):
                u=k/n;h=math.sin(math.pi*u)**.62;E.append((prev-w*u,top-.040*h if prev!=2.170 else lerp(.066,top,u)))
            E+=[(a,top),(b,top)] if a-b>.03 else [(a,top-.002),((a+b)/2,top),(b,top-.002)];prev=b
        E+=[(-2.185,.075),(-2.235,.040),(-2.262,.018)];Fk=[p[0] for p in E];cen=[2.138]+cen[0:] if 0 else [2.142,1.990]+cen
        P=[(F,under(F)-d) for F,d in E]+[(F,under(F)-.002) for F in(-2.262,-1.2,-.4,.324,1.0,1.6,2.145,2.29)];o=ext('flange_v%d'%s,P,s*.9585,s*.9735,m);bevel(o,.002,1);sm(o,40);O.append(o)
        wx=lambda F:1.046+.006*math.cos(2*math.pi*min(abs(F-q) for q in cen)/.16)+.002*nz(Vector((F*9,s,0)));Fh=[2.29-i*(2.29+2.262)/190 for i in range(191)]
        for k,(a,b) in enumerate(((2.29,.324),(.324,-2.262))):
            L=[F for F in Fh if b<F<a];L=[a]+L+[b];L=[2.29,2.145]+[F for F in L if F<2.145] if k==0 else L
            P=[(s*.9590,F) for F in(L[0],L[-1])];Q=[(s*wx(F),F) for F in L[::-1]]
            o=flat('flange_h%d%d'%(s,k),[(s*.9590,L[0])]+([(s*.9590,2.145)] if k==0 else [])+[(s*.9590,L[-1])]+[(s*wx(F),F) for F in L[::-1]],lambda x,F:under(F)-.0145,lambda x,F:under(F)+.0015,m);bevel(o,.002,1);sm(o,40);O.append(o)
        Fs=Fh[1:-1];O.append(seam('fh%d'%s,[V(s*(wx(F)-.002),F,under(F)-.0125) for F in Fs],[V(s*(wx(F)+.013),F,under(F)+.0005) for F in Fs],Vector((s*.7,0,-.7)),.0012,c,70+s,.013,.0016,.0050,4,.16))
        Q=[p for p in E[2:-2]];O.append(seam('fv%d'%s,[V(s*.9725,F,under(F)-d+.002) for F,d in Q],[V(s*.9605,F,under(F)-d-.0095) for F,d in Q],Vector((s*.75,0,-.65)),.0010,c,74+s,.012,.0012,.0050,4,.14))
        O.append(seam('fc%d'%s,[V(s*.9725,F,under(F)-.024) for F in(2.27,2.145,.324,-2.25)],[V(s*.984,F,under(F)-.0142) for F in(2.27,2.145,.324,-2.25)],Vector((s*.7,0,-.7)),-.002,c,78+s,.03,.0002,.03,3,.02,.003))
        for F in cen: O+=rivet('rv',V(s*1.026,F,under(F)-.0140),V(0,0,-1),m,.0150)
        # ---- sponson floor plate, its front support bar, and the seams below
        P=[(F,flo(F)-.025) for F in(2.4935,1.442,.324,-.718)]+[(fr(1.12,-.082),flo(-2.33)-.025)];Q=[(F,flo(F)) for F in(2.4905,1.442,.324,-.718)]+[(fr(1.14,-.082),flo(-2.33))]
        o=ext('sponson_%s'%('l' if s>0 else 'r'),P+Q[::-1],s*.9275,s*1.512,m);boolean(o,boxo('c',Matrix.Translation(V(s*1.60,2.45,1.32)),(.16,.50,.0290),None,0)) if 0 else None
        O.append(plate(o,.002,(.05,.05,0),.0008,.0008))
        O.append(plate(ext('sp_bar%d'%s,[(2.422,1.3350),(2.489,1.3350),(2.489,1.3585),(2.422,1.3540)],s*.978,s*1.489,m),.003,(.03,0,0),.0006,.001))
        O.append(seam('sb%d'%s,[V(s*x,2.4245,1.3365) for x in(.985,1.485)],[V(s*x,2.407,1.3510) for x in(.985,1.485)],V(0,-.6,-.8),.001,c,80+s,.010,.0012,.004,5))
        FF=(2.40,2.145,.324,-2.33);O.append(seam('su%d'%s,[V(s*1.530,F,under(F)+.0006) for F in FF],[V(s*1.4915,F,under(F)+.0006+max(0,(F-2.145)*.066)) for F in FF],V(0,0,-1),-.0030,c,84+s,.013,.0016,.0064,5,.05,.02))
        # ---- side plate to driver plate: 33 mm seam, dressed nearly flush; V notch closed with weld at the top
        zz=(1.775,1.72,1.62,1.52,1.42,1.338);O.append(seam('front%d'%s,[V(s*1.5703,fi(z)+.0165,z) for z in zz],[V(s*1.5703,fi(z)-.0225,z) for z in zz],X,.0007,c,90+s,.0085,.0009,.0022,12,.14,.006,blob=2.0))
        O.append(seam('notch%d'%s,[V(s*x,2.451-.002*k,1.7995+.006*k) for k,x in enumerate((1.566,1.545,1.52,1.49))],[V(s*x,2.4165,1.8000+.0055*k) for k,x in enumerate((1.566,1.545,1.52,1.49))],(V(0,0,1)),-.010,c,94+s,.009,.0024,.0022,9,.06,.022,blob=1.8,ends=False))
        # ---- front end of the lower side under the glacis step
        O+=boltplate(M,s)
        # ---- tarpaulin loops
        for F in((-.796,-1.623) if s>0 else (-.855,-1.674)): O+=taploop(M,s,F,1.7775)
    # rear corner: coarse vertical seam on the rear face, 40-45 wide; and the seam plate / tow lug
    rn=V(0,R_[2],R_[5]);q=lambda x,s_,o:V(x,*rp(s_,o))
    for s in(1,-1):
        ss=(.012,.2,.4,.6,.722);O.append(seam('rear%d'%s,[q(s*(1.503-.004*k%.007),a,.0005) for k,a in enumerate(ss)],[q(s*1.5455,a,.0005) for a in ss],rn,.0026,c,100+s,.0080,.0024,.0014,13,.05,.007,blob=.8))
        O.append(seam('rlug%d'%s,[q(s*.898,a,.026) for a in(.755,.9,1.05,1.20)],[q(s*.872,a,.0) for a in(.755,.9,1.05,1.20)],(rn+Vector((-s,0,0))).normalized(),.002,c,104+s,.0105,.0018,.0028,8,.07))
        Fz=(1.352,1.395,1.504);O.append(seam('rtab%d'%s,[q(s*x,a,.0004) for x,a in((1.50,.600),(1.385,.600),(1.365,.62),(1.365,.728))],[q(s*x,a,.0004) for x,a in((1.50,.588),(1.379,.588),(1.352,.615),(1.352,.728))],rn,.0012,c,106+s,.009,.0012,.003,5,.14))
    return O,sideplates
def boltplate(M,s):
    """thin angular plate inside the tow plates that covers the ends of the final-drive bolts: 5 round recesses with nuts"""
    k=1.022e-3;pt=lambda x,y:(S.SPROCKET_F+(394-x)*k,S.SPROCKET_Z-(y-535)*k);P=[pt(*p) for p in((94,445),(86,488),(82,540),(97,703),(133,733))]
    P+=[(S.SPROCKET_F+.328*math.cos(math.radians(a)),S.SPROCKET_Z+.328*math.sin(math.radians(a))) for a in np.linspace(-41,-88,8)]+[pt(558,857),pt(556,851),pt(201,671)]
    o=ext('boltplate%d'%s,P,s*.9005,s*.884,M['rolled']);X=Vector((-s,0,0));O=[]
    for x,y in((119,540),(141,645),(202,733),(292,791),(398,811)):
        p=V(s*.884,*pt(x,y));boolean(o,cyl(p,X,.023,.023,-.010,.02,28));O+=hexbolt('bpn',p-X*.0102,X,M['cast'],.0165,False,.011,rot=x)
    bevel(o,.0025,2);slice_(o,2,.03);forge(o,.0006,.0010);return [o]+O
def taploop(M,s,F,z):
    X=Vector((s,0,0));p=V(s*1.5700,F,z);T=Matrix.Translation;o=[boxo('tarpb',T(p+X*.0012),(.0034,.045,.012),M['rolled'],.0008,1)];y=Vector((0,1,0));r=.0016;R=.0042
    P=[p+y*-.0123+X*.001,p+y*-.0123+X*(.0162-R)]+[p+y*(-.0123+R-R*math.cos(a))+X*(.0162-R+R*math.sin(a)) for a in(.5,1.05,1.571)]
    P=P+[Vector((v.x,2*p.y-v.y,v.z)) for v in P[::-1]];o.append(tube('tarpl',P,r*1.1,M['rolled'],8,smooth=False));o.append(weld('tarp',[p+y*-.024+Vector((0,0,-.0065)),p+y*.024+Vector((0,0,-.0065))],.0045,M['cast'],int(F*100)&63,step=.0018));o.append(weld('tarp',[p+y*-.024+Vector((0,0,.0065)),p+y*.024+Vector((0,0,.0065))],.0045,M['cast'],int(F*70)&63,step=.0018));return o
def rearbelly(M):
    m,c=M['rolled'],M['cast'];O=[];kn=A_['rear_knee'];zc=1.120
    P=[(kn[0]+.0,kn[1]+.0),rp(0),(A_['rear_lip_front'][0]-.0035,1.8465),(A_['rear_lip_front'][0],1.796),(-2.3945,1.796),(fr(.655,-.0796),.655)]
    o=ext('rear_plate',P,-1.5235,1.5235,m)
    for s in(1,-1): boolean(o,boxo('c',Matrix.Translation(V(s*(.8985+.5),-2.3,zc-.4)),(1.0,1,.8),None,0))
    for s in(1,-1): boolean(o,cyl(V(s*S.EXHAUST_X,fr(1.155,0),1.155),V(0,-1,0),.080,.080,-.2,.1,56))
    q=rp(S.STARTER_PORT[1]);boolean(o,cyl(V(S.STARTER_PORT[0],*q),V(0,-1,0),.062,.062,-.2,.1,48))
    plate(o,.0035,(.028,0,.034),.0009,.0014);rng=np.random.default_rng(12);scars(o,[(V(x,*rp(s_)),V(0,R_[2],R_[5]),r,r*.35,i,(st,1),.25) for i,(x,s_,r,st) in enumerate([(rng.uniform(-1.45,1.45),rng.uniform(.03,1.1),rng.uniform(.003,.007),rng.uniform(.8,3)) for _ in range(20)])]);O.append(o)
    b=A_['belly_rear'];L=S.HULL_INNER_POLY;o=ext('rear_lower',[(kn[0]+.0012,kn[1]+.0035),(b[0]-.004,b[1]+.0035),(L[5][0],L[5][1]),(fr(.6555,-.0796)+.0008,.6565)],-.8985,.8985,m);O.append(plate(o,.003,(.03,.04,0),.0009,.0013))
    o=boxo('belly',Matrix.Translation(V(0,(lb0:=(A_['lower_nose_to_belly'][0]+.0)+b[0])/2,.5045)),(1.797,A_['lower_nose_to_belly'][0]-b[0]-.004,.025),m,0)
    U=V(0,0,1)
    for x,F in BELLY_DRAINS: boolean(o,cyl(V(x,F,.49),U,.030,.030,-.02,.05,32));boolean(o,cyl(V(x,F,.4915),U,.043,.030,-.002,.0125,32))
    for x,F in BELLY_COVERS: boolean(o,cyl(V(x,F,.492),U,BELLY_HOLE_R,BELLY_HOLE_R,-.01,.05,96));boolean(o,cyl(V(x,F,.492),U,.1575,.1575,-.01,.0125,96))
    O.append(plate(o,.002,(.085,.085,0),.0010,.0008))
    for x,F in BELLY_DRAINS: O.append(lathe('drain',[(0,0),(0,.026),(.009,.0365),(.013,.0365),(.022,.027),(.022,0)],V(x,F,.4945),U,c,36,30));O+=[lathe('drainh',[(0,0),(0,.0085),(-.0035,.0085),(-.0045,.0072),(-.0045,0)][::-1],V(x,F,.4945),U,m,4,20)]
    for k,(x,F) in enumerate(BELLY_COVERS):   # engine access covers: 310 disc over a 250 opening, let in flush, 8 bolts on 275
        d=lathe('belly_cover%d'%k,[(.0126,0),(.0126,.1545),(.0010,.1550),(-.0006,.1530),(-.0008,.10),(-.0008,0)],V(x,F,.492),U,m,120,30)
        for a in range(8): boolean(d,cyl(V(x+.1375*math.cos(math.radians(22.5+45*a)),F+.1375*math.sin(math.radians(22.5+45*a)),.492),U,.0125,.0125,-.02,.0080,24))
        sm(d,30);O.append(d)
        for a in range(8): O+=hexbolt('bellyb',V(x+.1375*math.cos(math.radians(22.5+45*a)),F+.1375*math.sin(math.radians(22.5+45*a)),.5001),-U,c,.0115,False,.0072,rot=a*1.3+k)
    # seams: rear plate to lower plate, belly edges
    X=(-.89,0,.89);O.append(seam('rk',[V(x,*rp(1.196,.0013)) for x in X],[V(x,kn[0]+.019,kn[1]-.0165) for x in X],V(0,-.86,-.5),.0032,c,110,.0095,.0011,.0028,8,.07,.006))
    O.append(seam('bf',[V(x,2.708,.4925) for x in X],[V(x,2.675,.492) for x in X],V(0,0,-1),.001,c,111,.013,.0014,.0045,6));O.append(seam('br',[V(x,-2.092,.492) for x in X],[V(x,-2.122,.4965) for x in X],V(0,-.2,-1).normalized(),.001,c,112,.013,.0014,.0045,6))
    for s in(1,-1): O.append(seam('be%d'%s,[V(s*.900,F,.4920) for F in(2.66,0,-2.08)],[V(s*.870,F,.4920) for F in(2.66,0,-2.08)],V(0,0,-1),.002,c,113+s,.014,.0015,.008,4))
    return O
def roof(M):
    m,c=M['rolled'],M['cast'];O=[];x1=1.5085;fg=S.DECK_INLET_F[0]+.004;fh=S.DECK_HATCH[1]+.004;xh=S.DECK_HATCH[0]-.001;z=S.ROOF_Z
    pl=[(-x1,2.4600),(x1,2.4600),(x1,fg),(xh,fg),(xh,fh),(-xh,fh),(-xh,fg),(-x1,fg)];o=flat('roof',pl,S.ROOF_IN_Z,z,m);U=V(0,0,1);tc=V(0,S.TURRET_F,z)
    boolean(o,lathe('c',[(-.05,0),(-.05,1.030),(-.0255,1.0215),(-.004,1.0105),(.02,1.0105),(.02,0)],tc,U,None,160,None))
    for s in(1,-1): boolean(o,cyl(V(s*S.HATCH_X,S.HATCH_F,z),U,S.HATCH_OPENING_R+.012,S.HATCH_OPENING_R,-.026,-.0125,96));boolean(o,cyl(V(s*S.HATCH_X,S.HATCH_F,z),U,S.HATCH_OPENING_R,S.HATCH_OPENING_R,-.013,.02,96))
    boolean(o,cyl(V(*S.VENT_FRONT,z),U,.1165,.1165,-.05,.05,80))
    lk=V(S.TURRET_F*0+1.118*math.sin(math.radians(45)),S.TURRET_F+1.118*math.cos(math.radians(45)),z);boolean(o,cyl(lk,U,.0315,.0315,-.05,.05,40))
    for s in(1,-1): boolean(o,cyl(V(s*S.HEADLAMP_CABLE[0],S.HEADLAMP_CABLE[1],z),U,.012,.012,-.05,.05,20))
    plate(o,.0020,(.036,.036,0),.0009,.0009)
    rng=np.random.default_rng(21);L=[]
    for i in range(34): r=rng.uniform(.0025,.0055);L.append((V(rng.uniform(-1.4,1.4),rng.uniform(1.45,2.38),z),U,r,r*.22,i,(rng.uniform(.6,1),rng.uniform(1,6)) if i%2 else (rng.uniform(1,6),rng.uniform(.6,1)),.2))
    scars(o,L);O.append(o)
    # seating ring: 135 wide, 10 mm on the roof, its inner part hangs through the hole; 24 bolts from below
    r=lathe('seat_ring',[(.010,S.SEAT_RING_R_OUT),(-.0004,S.SEAT_RING_R_OUT),(-.0004,1.0095),(-.0250,.9925),(-.0250,.951),(.0045,.950),(.010,.9555)],tc,U,m,192,30,True)
    a=math.radians(45);boolean(r,cyl(V(S.TURRET_X+1.118*math.sin(a),S.TURRET_F+1.118*math.cos(a),z),U,.0315,.0315,-.05,.05,40))
    for an,rr,d in((34,1.050,.014),(47,1.035,.022)): a=math.radians(an);boolean(r,cyl(V(rr*math.sin(a),S.TURRET_F+rr*math.cos(a),z),U,d/2,d/2,-.05,.05,20))
    bevel(r,.0012,2);sm(r,30);O.append(r);q=ringpts(tc,U,1.0855,120);O.append(seam('ring',q,[tc+(p-tc)*(1.0940/1.0855)+U*0 for p in q],U,.0018,c,120,.0085,.0011,.0055,4,.1,.004,True))
    # seams: roof into the side plates (dished, 40 wide), roof behind the ridge
    for s in(1,-1): O.append(seam('rs%d'%s,[V(s*1.4870,F,z-.0004) for F in(2.436,1,fg+.012)],[V(s*1.5335,F,z-.0004) for F in(2.436,1,fg+.012)],U,-.0018,c,122+s,.0125,.0017,.0040,8,.028,.012))
    O.append(seam('rf',[V(x,2.4625,z+.0035) for x in(-1.485,0,1.485)],[V(x,2.4360,z) for x in(-1.485,0,1.485)],V(0,-.25,1).normalized(),.0012,c,125,.011,.0015,.0042,6,.10,.012))
    for s in(1,-1): O.append(seam('rr%d'%s,[V(s*x,fg+.004,z-.012) for x in(.56,1.49)],[V(s*x,fg+.024,z) for x in(.56,1.49)],V(0,-.4,.9).normalized(),-.001,c,127+s,.011,.0013,.0036,5))
    return O
def marks(M,plates):
    """Balkenkreuz and unit sign: thin flakes of paint that follow the plate, edges worn"""
    O=[];st=.0021
    def paint(nm,s,F0,F1,z0,z1,fn,seed,st=st):
        T=rays([plates[s]]+plates.get('w%d'%s,[]));nF=int((F1-F0)/st);nZ=int((z1-z0)/st);cells={}
        for i in range(nF):
            for j in range(nZ):
                F,z=F0+(i+.5)*st,z0+(j+.5)*st;p=Vector((F,z,seed));w=.0011
                k=fn(F+w*nz(p*90)+w*nz(p*260),z+w*nz(p*90+Vector((5,5,5)))+w*nz(p*260+Vector((5,5,5))))
                if k and nz(p*60)*.55+nz(p*170)*.45>-.46: cells.setdefault(k,[]).append((i,j))
        for k,L in cells.items():
            bm=bmesh.new();vv={}
            def vt(i,j):
                if (i,j) not in vv:
                    q=V(s*1.66,F0+i*st,z0+j*st);h=T.ray_cast(q,Vector((-s,0,0)),.2);vv[i,j]=bm.verts.new((h[0] if h[0] else V(s*1.57,F0+i*st,z0+j*st))+Vector((s*.0003,0,0)))
                return vv[i,j]
            Z=set(L);U_=set()
            for i,j in L:
                if (i,j) in U_: continue
                def flat(q):   # a bigger flake only where the plate under it is plain
                    P=[vt(i,j).co,vt(i+q,j).co,vt(i+q,j+q).co,vt(i,j+q).co];h=T.ray_cast(V(s*1.66,F0+(i+q/2)*st,z0+(j+q/2)*st),Vector((-s,0,0)),.2)[0]
                    return h and abs(sum(p.x for p in P)/4-h.x-s*.0003)<.00012 and max(p.x for p in P)-min(p.x for p in P)<.0004
                q=next(q for q in(8,4,2,1) if q==1 or (i%q==0 and j%q==0 and all((i+a,j+b) in Z and (i+a,j+b) not in U_ for a in range(q) for b in range(q)) and flat(q)));U_.update((i+a,j+b) for a in range(q) for b in range(q))
                f=[vt(i,j),vt(i+q,j),vt(i+q,j+q),vt(i,j+q)];bm.faces.new(f)
            for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
            bm.normal_update()
            if sum(f.normal.x for f in bm.faces)*s<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
            o=obj('decal_%s_%s_%d'%(nm,k,s),bm,M[k],180);o['lo']=0;O.append(o)
    for s,c in((1,S.CROSS_CENTRE_L),(-1,S.CROSS_CENTRE_R)):
        def cross(F,z,c=c):
            a,b=abs(F-c[1]),abs(z-c[2])
            if a>.1335 or b>.1325: return None
            if a<.031 or b<.031: return 'ink'
            return 'white' if min(a,b)<.0625 else None
        paint('cross',s,c[1]-.137,c[1]+.137,c[2]-.137,c[2]+.137,cross,s)
        def sign(F,z):   # parallelogram, top leans forward; red stripe behind its front edge; small 1 behind it
            if 1.7225<=z<=1.7765:
                u=F-(2.389+(z-1.7225)*.60)
                if 0<=u<=.0935: return 'inkred' if .062<=u<=.0775 else 'white'
            f,h=F-2.358,z-1.695
            if 0<=h<=.0455 and -.0048<=f<=.0048: return 'white'
            if .0048<=f<=.012 and .033+.55*(f-.0048)<h<.0455-.30*(f-.0048): return 'white'
            return None
        paint('sign',s,2.346,2.520,1.690,1.782,sign,s+4,.0015)
    return O

# ------------------------------------------------------------------ inside
def inner(M):
    iv,gr=M['ivory'],M['grey'];O=[];FW=-.7185;xs=S.SUPER_X_IN;xl=S.LOWER_X_IN;zr=S.ROOF_IN_Z;U=V(0,0,1);e=.0
    ax=V(0,_c,math.sin(math.radians(9)));IB=lambda x,z,o=0:V(x,fi(z),z)-ax*o;Bo=lambda x,z,o=0:V(x,fo(z),z)+ax*o    # IB: on the inner face of the driver plate, o into the tank
    tc=V(0,S.TURRET_F,S.ROOF_Z);hat=[V(s*S.HATCH_X,S.HATCH_F,zr) for s in(1,-1)];ven=V(*S.VENT_FRONT,zr);a=math.radians(45);lk=V(1.118*math.sin(a),S.TURRET_F+1.118*math.cos(a),zr)
    # roof underside, crew room / engine room
    c=lambda p,r,seg=72:cyl(p,U,r,r,-.05,.05,seg)
    O.append(skin('in_roof',[V(xs,fi(zr),zr),V(-xs,fi(zr),zr),V(-xs,FW,zr),V(xs,FW,zr)][::1],iv,[c(V(0,S.TURRET_F,zr),1.0215,160),c(hat[0],S.HATCH_OPENING_R+.012,96),c(hat[1],S.HATCH_OPENING_R+.012,96),c(ven,.1165),c(lk,.0315,40)],(.05,.05,0),.0010,1))
    fg=S.DECK_INLET_F[0]+.004;fh=S.DECK_HATCH[1]+.004;xh=S.DECK_HATCH[0]-.001
    O.append(skin('in_roof_e',[V(*p,zr) for p in((xs,FW-.012),(-xs,FW-.012),(-xs,fg),(-xh,fg),(-xh,fh),(xh,fh),(xh,fg),(xs,fg))],gr,[],(.06,.06,0),.0008,2))
    # lips of the hatch openings: brown seal land on the bevel, ivory rim
    for i,h in enumerate(hat):
        R=S.HATCH_OPENING_R;O.append(lathe('in_hatchlip%d'%i,[(-.0010,R+.0165),(-.0016,R+.0100),(.0100,R-.0012),(.0245,R-.0014),(.0252,R+.0006)],h,U,M['rubber'],96,40));O.append(lathe('in_hatchrim%d'%i,[(-.0002,R+.034),(-.0065,R+.032),(-.0070,R+.018),(-.0008,R+.0125)],h,U,iv,96,40))
    O.append(lathe('in_ventring',[(.0005,.1375),(-.0120,.1370),(-.0128,.1040),(.024,.1035),(.0245,.1165)],ven,U,iv,72,40))
    # driver plate inside
    zf=lambda x:flo(fi(1.37))
    y0=1.3465;P=[IB(-xs,zr),IB(xs,zr),IB(xs,flo(2.489)),IB(xl,flo(2.489)),IB(xl,y0),IB(-xl,y0),IB(-xl,flo(2.489)),IB(-xs,flo(2.489))]
    vz=(S.VISOR_SLIT_Z[0]+S.VISOR_SLIT_Z[1])/2+.004;fm=frame(Bo(S.VISOR_X,vz),ax);hv=lambda:loft('cut',[[fm@Vector((sx*.120,y,sz*.040)) for sx,sz in((-1,-1),(1,-1),(1,1),(-1,1))] for y in(-.05,-.14)],None)
    O.append(skin('in_front',P[::-1],iv,[hv(),cyl(Bo(S.MG_BALL_X,S.MG_BALL_Z),ax,.104,.104,-.14,-.05,72)],(.03,0,.03),.0011,3))
    # walls of the visor box and of the ball seat
    O.append(open_box('in_visorbox',fm,.1180,.0378,-.103,-.049,M['black']));O.append(lathe('in_ballseat',[(-.1035,.1075),(-.1030,.1030),(-.0515,.1030),(-.049,.1045)],Bo(S.MG_BALL_X,S.MG_BALL_Z),ax,iv,72,40))
    O.append(skin('in_front_lip',[V(xl+.03,fi(y0)-.004,y0-.0005),V(xl+.03,fo(1.334)-.02,1.3338),V(-xl-.03,fo(1.334)-.02,1.3338),V(-xl-.03,fi(y0)-.004,y0-.0005)],gr,[],(.06,0,0),.0006,4))
    dn=lambda F,q:(F-.1734*q,gl(F)-.98485*q);t=S.T_GLACIS;O.append(skin('in_glacis',[V(-xl,*dn(3.253,t)),V(xl,*dn(3.253,t)),V(xl,*dn(2.62,t)),V(-xl,*dn(2.62,t))][::-1],gr,[],(.05,.05,0),.0010,5))
    L=S.HULL_INNER_POLY
    O.append(skin('in_nose',[V(-xl,*L[2]),V(xl,*L[2]),V(xl,*L[3]),V(-xl,*L[3])],gr,[],(.05,0,.05),.0010,6));O.append(skin('in_nose2',[V(-xl,*L[3]),V(xl,*L[3]),V(xl,*L[4]),V(-xl,*L[4])],gr,[],(.05,.05,0),.0010,7))
    O.append(skin('in_floor',[V(-xl,*L[4]),V(xl,*L[4]),V(xl,*L[5]),V(-xl,*L[5])],gr,[cyl(V(x,F,.517),U,.030,.030,-.02,.02,32) for x,F in BELLY_DRAINS]+[cyl(V(x,F,.517),U,BELLY_HOLE_R-.0006,BELLY_HOLE_R-.0006,-.02,.02,72) for x,F in BELLY_COVERS],(.07,.07,0),.0012,8))
    O.append(skin('in_rear2',[V(-xl,*L[5]),V(xl,*L[5]),V(xl,*L[6]),V(-xl,*L[6])],gr,[],(.06,.04,0),.0010,9))
    FR=lambda z:ipt([(L[6][1],L[6][0]),(L[7][1],L[7][0])],z);zs=flo(-2.32)
    h=[cyl(V(s*S.EXHAUST_X,FR(1.155),1.155),V(0,-1,0),.080,.080,-.05,.05,56) for s in(1,-1)]+[cyl(V(S.STARTER_PORT[0],FR(rp(.975)[1]),rp(.975)[1]),V(0,-1,0),.062,.062,-.05,.05,48)]
    O.append(skin('in_rear',[V(x,FR(z),z) for x,z in((-xl,L[6][1]),(xl,L[6][1]),(xl,zs),(xs,zs),(xs,zr),(-xs,zr),(-xs,zs),(-xl,zs))],gr,h,(.045,0,.045),.0010,10))
    for x,z,r in((S.EXHAUST_X,1.155,.080),(-S.EXHAUST_X,1.155,.080),(S.STARTER_PORT[0],rp(.975)[1],.062)):   # raw holes in the rear wall keep their red primer
        bm=bmesh.new();n=56;Q=[[bm.verts.new(V(x+(r-.0010)*math.cos(a),FR(z+r*math.sin(a))+.0022-d,z+(r-.0010)*math.sin(a))) for a in(2*math.pi*k/n for k in range(n))] for d in(0,.02,.046)]
        for A,B2 in zip(Q,Q[1:]):
            for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B2[(k+1)%n],B2[k]))
        bm.normal_update();c0=V(x,FR(z),z)
        for f in bm.faces:
            m_=f.calc_center_median()
            if f.normal.dot(Vector((c0.x-m_.x,0,c0.z-m_.z)))<0: f.normal_flip()
        O.append(obj('in_port',bm,M['red'],60))
    for s in(1,-1):
        nm='l' if s>0 else 'r';fl=lambda P:P if s>0 else P[::-1]
        # upper side walls, sponson floors: ivory in the crew room, grey behind the firewall
        O.append(skin('in_side_'+nm,fl([V(s*xs,F,z) for F,z in((fi(1.39),1.383),(fi(zr),zr),(FW,zr),(FW,flo(FW)),(.324,flo(.324)),(1.442,flo(1.442)))]),iv,[],(0,.05,.04),.0011,11+s))
        O.append(skin('in_side_e_'+nm,fl([V(s*xs,F,z) for F,z in((FW-.012,flo(FW)),(FW-.012,zr),(FR(zr),zr),(FR(zs),zs))]),gr,[],(0,.06,.05),.0010,14+s))
        for k,(a,b,mt) in enumerate(((2.489,1.442,iv),(1.442,.324,iv),(.324,FW,iv),(FW-.012,FR(zs),gr))): O.append(skin('in_spf%d_%s'%(k,nm),fl([V(s*.927,a,flo(a)),V(s*.927,b,flo(b)),V(s*xs,b,flo(b)),V(s*xs,a,flo(a))])[::-1],mt,[],(.05,.05,0),.0009,17+k+s))
        # lower hull side
        zt=lambda F:flo(F)-.0255;P=[(L[2][0],L[2][1]),(L[3][0],L[3][1]),(L[4][0],L[4][1]),(L[5][0],L[5][1]),(L[6][0],L[6][1]),(FR(zs-.0255),zs-.0255),(FW,zt(FW)),(.324,zt(.324)),(1.442,zt(1.442)),(2.487,zt(2.487)),(2.489,1.334),(2.62,1.334),(2.62,dn(2.62,t)[1])]
        X=Vector((s,0,0));O.append(skin('in_low_'+nm,fl([V(s*xl,*p) for p in P]),gr,[cyl(V(s*xl,S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z),X,.100,.100,-.05,.05,72),cyl(V(s*xl,S.IDLER_CRANK_F,S.IDLER_CRANK_Z),X,.100,.100,-.05,.05,72)],(0,.05,.05),.0011,22+s))
        # the fat bead on the edge of the sponson floor (its lower side is the paint line) and all corner beads
        FF=(2.276,1.442,.324,FW+.004);O.append(seam('in_sp%d'%s,[V(s*.9235,F,flo(F)+.0024) for F in FF],[V(s*.8968,F,flo(F)-.0275) for F in FF],Vector((-s*.74,0,.67)),.0040,iv,130+s,.0050,.0007,.0014,8,.06,.012,blob=.30))
        FF=(FW-.014,-1.5,FR(zs)-.003);O.append(seam('in_spe%d'%s,[V(s*.9335,F,flo(F)+.0004) for F in FF],[V(s*.8930,F,flo(F)-.0350) for F in FF],Vector((-s*.72,0,.69)),.0070,gr,134+s,.0125,.0017,.0042,8,.07,.012))
        def corner(n_,P,a,b,w,mt,sd,bg=.004,**k): O.append(seam(n_+str(s),[p+a*w for p in P],[p+b*w for p in P],(a+b).normalized(),bg*(.55 if mt is iv else 1),mt,sd,**{**(dict(pitch=.0064,rip=.0012,step=.0017,n=6,wander=.10,sink=.004) if mt is iv else dict(pitch=.010,rip=.0014,step=.0038,n=6,wander=.10,sink=.004)),**k}))
        XI=Vector((-s,0,0));D=V(0,0,-1);corner('in_rs',[V(s*xs,F,zr) for F in(2.43,1.0,FW+.002)],XI,D,.019,iv,140+s);corner('in_rse',[V(s*xs,F,zr) for F in(FW-.014,fg)],XI,D,.016,gr,142+s)
        corner('in_sf',[V(s*xs,fi(z),z) for z in(zr-.01,1.6,1.39)],XI,V(0,-1,0),.017,iv,144+s);corner('in_sb',[V(s*xs,F,flo(F)) for F in(2.47,1.442,.324,FW+.002)],XI,U,.015,iv,146+s,step=.0024,n=5);corner('in_sbe',[V(s*xs,F,flo(F)) for F in(FW-.014,FR(zs)+.01)],XI,U,.015,gr,148+s,step=.006,n=5)
        corner('in_sr',[V(s*xs,FR(z),z) for z in(zr-.03,1.5,zs+.01)],XI,V(0,1,0),.018,gr,150+s);corner('in_lr',[V(s*xl,FR(z),z) for z in(zs-.03,.9,.665)],XI,V(0,1,0),.018,gr,152+s)
        corner('in_lb',[V(s*xl,F,.517) for F in(2.62,0,-2.05)],XI,U,.018,gr,154+s,step=.0085,n=5);corner('in_ln',[V(s*xl,*p) for p in((3.235,1.24),(3.10,.955),(2.99,.713))],XI,V(0,-.9,-.42),.022,gr,156+s);corner('in_ln2',[V(s*xl,*p) for p in((2.975,.697),(2.635,.523))],XI,V(0,-.45,.89),.020,gr,158+s)
        corner('in_lg',[V(s*xl,*dn(F,t)) for F in(2.64,3.235)],XI,V(0,-.17,-.98),.016,gr,160+s)
        corner('in_ff',[IB(s*x,flo(2.489)+.0) for x in(.94,1.47)],V(0,-1,0),U,.016,iv,162+s)
        # flat bolts of the flange iron under the sponson edge, hammered over
        for i,F in enumerate((2.069,1.912,1.741,1.587,1.378,1.163,1.004,.840,.680,.520,.365,.206,-.010,-.170,-.330,-.490,-.650,-.810,-.970,-1.130,-1.286,-1.500,-1.660,-1.820,-1.980,-2.140)):
            p=V(s*xl,F,flo(F)-.025-.066);q=ringpts(p,XI,.0125,18);O.append(seam('in_fb%d_%d'%(s,i),[p+(v-p)*.80 for v in q],[p+(v-p)*1.55 for v in q],XI,.0026,gr,170+i,.0095,.0018,.0032,4,.12,.003,True));O.append(lathe('in_fbc',[(0,.0125),(.0016,.0108),(.0012,.004),(.0012,0)],p,XI,gr,16,50))
        # nuts and bolt ends of the final drive
        S0=(S.SPROCKET_F,S.SPROCKET_Z);S1=(S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z)
        for r,cc,A in((.280,S0,(72.5,90,175,157,-157.5)),(.130,S1,(80,122,150,210))):
            for d in A:
                a=math.radians(d);p=V(s*xl,cc[0]+r*math.cos(a),cc[1]+r*math.sin(a))
                if -p.y<3.12: O+=hexbolt('in_fdb',p+XI*.001,XI,gr,.019,True,rot=d)
        O+=gusset(M,s)
    # beads across: roof/front (three stacked runs), glacis, nose, floor, rear
    X3=(-1.47,-.5,.5,1.47)
    for k,(w0,w1,bg) in enumerate(((.0000,.0205,.0028),(.0020,.0110,.0042),(.0100,.0190,.0036))):
        d=(V(0,-1,0)*.55+V(0,0,-1)*.83).normalized();O.append(seam('in_rf%d'%k,[V(x,fi(zr)-.0205+.9*w0,zr-.0030-.55*w0) for x in X3],[V(x,fi(zr-w1)-.0205*(1-w1/.0205)-.0030,zr-.0010-w1) for x in X3],d,bg,iv,190+k,(.0066,.0058,.0061)[k],.0015,.0017,(9,6,6)[k],(.10,.26,.26)[k],.006,blob=1.7))
    X2=(-.88,0,.88);sm_=lambda n_,A,B,o_,bg,mt,sd,**k:O.append(seam(n_,A,B,o_,bg,mt,sd,**{**dict(pitch=.0105,rip=.0015,step=.0065,n=5,wander=.09),**k}))
    sm_('in_gl',[V(x,fo(1.334)-.0215,1.3335) for x in X2],[V(x,*dn(fo(1.334)+.026,t)) for x in X2],V(0,.5,-.86),.002,gr,195);sm_('in_ng',[V(x,*dn(3.225,t)) for x in X2],[V(x,3.249-.013,1.266-.026) for x in X2],V(0,-.72,-.69),.003,gr,196)
    sm_('in_nn',[V(x,2.996,.725) for x in X2],[V(x,2.958,.688) for x in X2],V(0,-.75,.66),.002,gr,197);sm_('in_nf',[V(x,2.650,.5295) for x in X2],[V(x,2.605,.517) for x in X2],V(0,-.2,1).normalized(),.002,gr,198)
    sm_('in_fr',[V(x,-2.034,.517) for x in X2],[V(x,-2.070,.5325) for x in X2],V(0,.3,1).normalized(),.002,gr,199);sm_('in_rr',[V(x,-2.196,.638) for x in X2],[V(x,-2.2155,.672) for x in X2],V(0,.9,.35).normalized(),.002,gr,200)
    # plugged sight holes, KFF 2 plate, seating ring from below, cross brace
    for i,(x,z,r) in enumerate(((.4520,1.7405,.0302),(.5565,1.7365,.0330))):      # both places and sizes from the solved photo 03/01: flush plugs inside a coarse crown of weld
        p=IB(x,z,.0030);q=ringpts(p,-ax,r,72);O.append(seam('in_plug%d'%i,[p+(v-p)*(.70+.05*nz(v*60)) for v in q],[p+(v-p)*(1.+.05*nz(v*45+ax*3)) for v in q],-ax,.0021,iv,205+i,.0075,.0017,.0011,9,.16,.003,True,blob=1.5));O.append(lathe('in_plugc',[(-.0040,r*.80),(-.0007,r*.78),(-.0005,r*.4),(-.0004,0)],p,-ax,iv,48,50))
    O+=kff(M)+brace(M,fi,flo)
    O.append(lathe('in_seatring',[(.0120,.9486),(.0040,.9486),(-.0250,.9496),(-.0262,.9515),(-.0262,.9915),(-.0250,.9935),(-.0010,1.0100)],tc,U,iv,192,35));q=ringpts(tc-U*.0255,U,1.0085,130);O.append(seam('in_ring',[tc-U*.0165+(p-tc+U*.0255)*(.9985/1.0085) for p in q],[tc-U*.0252+(p-tc+U*.0255)*(1.0255/1.0085) for p in q],V(0,0,-1),.0028,iv,210,.011,.0016,.0060,5,.08,.004,True))
    for i,p in enumerate(ringpts(tc-U*.0262,U,S.SEAT_RING_BOLTS[1],24,math.radians(7.5))): O+=hexbolt('in_srb',p,-U,iv,.0172,False,rot=i*.37)
    return O
def open_box(name,Mx,hw,hh,y0,y1,mat):
    """four walls of a rectangular hole, seen from inside the hole"""
    c=[(-1,-1),(1,-1),(1,1),(-1,1)];bm=bmesh.new();R=[[bm.verts.new(Mx@Vector((a*hw,y,b*hh))) for a,b in c] for y in(y0,y1)]
    for i in range(4): bm.faces.new((R[0][i],R[0][(i+1)%4],R[1][(i+1)%4],R[1][i]))
    bm.normal_update();ce=Mx@Vector((0,(y0+y1)/2,0))
    for f in bm.faces:
        if f.normal.dot(ce-f.calc_center_median())<0: f.normal_flip()
    return obj(name,bm,mat,30)
def gusset(M,s):
    """30 mm support arm between driver plate, sponson floor and lower side, with the crewman's grab handle"""
    iv,gr=M['ivory'],M['grey'];zs=flo(2.489);F0=lambda z:fi(z)-.0022;x0,x1=.9005,.9305;O=[]
    top=zs+.300;bz=zs-.170;b=.230;t=math.radians(19);E=[]
    # rear edge: 230 deep below, R150 concave, then 19 deg up to the top
    zf=lambda F:zs+.012
    pts=[(F0(top)-.062,top),(F0(zs+.13)-.062-.105,zs+.118)];c=(F0(zs)-b-.012,zs+.150)
    arc=[(c[0]+.150*math.sin(a),c[1]-.150*math.cos(a)) for a in np.linspace(math.radians(66),math.radians(4),7)];pts=[pts[0]]+arc
    up=[(F0(zs),zs)]+[(F0(top),top)]+pts+[(F0(zs)-b,zs+.0005)];lo=[(F0(zs),zs),(F0(zs)-b,zs),(F0(zs)-b-.0,bz+.05),(F0(zs)-b+.02,bz),(F0(1.3465)-.004,bz),(F0(1.3465)-.004,1.330),(F0(1.3465)-.004,1.345)]
    o=ext('in_gus%d'%s,up,s*x0,s*x1,iv);O.append(plate(o,.003,(0,.03,.03),.0007,.0010));O.append(plate(ext('in_gusl%d'%s,lo,s*(x0-.0026),s*(x1-.012),gr),.003,(0,.03,.03),.0007,.0010))
    # foot bent outboard against the front plate, 120 wide with a R150 scallop
    n=11;P=[(.930,zs+.006),(1.050,zs+.006)];h=.292;P+=[(1.050-(math.sqrt(max(0,.150**2-(z-(zs+.152))**2))-.062 if abs(z-(zs+.152))<.1365 else 0),z) for z in np.linspace(zs+.012,zs+.294,17)]+[(1.050,zs+.298),(.930,zs+.298)]
    bm=bmesh.new();ax=V(0,_c,math.sin(math.radians(9)));A=[bm.verts.new(V(s*x,fi(z)-.0022,z)) for x,z in P];B=[bm.verts.new(V(s*x,fi(z)-.0322,z)) for x,z in P];m=len(P);bm.faces.new(A);bm.faces.new(B)
    for i in range(m): bm.faces.new((A[i],A[(i+1)%m],B[(i+1)%m],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);O.append(plate(obj('in_gusf%d'%s,bm,iv),.004,(.03,0,.03),.0006,.0010))
    XI=Vector((-s,0,0));e=.0145
    O.append(seam('in_gw%d'%s,[V(s*x0,fi(z)-.017,z) for z in(top-.01,zs+.02)],[V(s*(x0-.016),fi(z)-.0015,z) for z in(top-.01,zs+.02)],(XI+V(0,-1,0)).normalized(),.003,iv,220+s,.0095,.0016,.003,7,.1));K=[V(s*x,fi(z)-.002,z) for x,z in P[2:-2]]
    O.append(seam('in_gw2%d'%s,[p+V(0,-.022,0)+Vector((-s*.002,0,0)) for p in K],[p+Vector((s*.016,0,0)) for p in K],(Vector((s,0,0))+V(0,-1,0)).normalized(),.002,iv,224+s,.0095,.0015,.0034,6,.1))
    q=[(F0(zs)-.02,zs),(F0(zs)-b+.01,zs)];O.append(seam('in_gw3%d'%s,[V(s*(x0-.0005),F,z+.011) for F,z in q],[V(s*(x0-.0032),F,z-.011) for F,z in q],XI,.0022,iv,226+s,.0095,.0016,.003,7,.1))
    # handle: 16 mm rod, 168 long, 70 off the gusset, 50 in front of the driver plate (03/03 and 03/04 agree)
    y=lambda z:fi(z)-.050;z0=zs+.042;z1=z0+.168;c=.020;H=[(0,z0),(.070-c,z0)]+[(.070-c+c*math.sin(a),z0+c-c*math.cos(a)) for a in(.5,1.05,1.571)]+[(.070-c+c*math.cos(a),z1-c+c*math.sin(a)) for a in(0,.5,1.05,1.571)]+[(0,z1)]
    O.append(tube('in_handle%d'%s,[V(s*(x0+.004-d),y(z),z) for d,z in H],.008,iv,14,smooth=False))
    for z in(z0,z1): p=V(s*x0,y(z),z);r=ringpts(p,XI,.0085,14);O.append(seam('in_hw',r,[p+(v-p)*1.75+Vector((s*.001,0,0)) for v in r],XI,.0032,iv,230+s,.006,.0011,.0024,4,.1,.003,True))
    # short ivory tube with a red cap, growing out of the foot of the gusset: points to the rear, up and a little inboard
    d=Vector((-s*.20,.86,.47)).normalized();e_=V(s*.866,2.385,1.448 if s>0 else 1.426);O.append(lathe('in_stub%d'%s,[(-.105,0),(-.105,.0150),(-.030,.0150),(-.0295,.0142),(-.0280,.0142),(-.0275,.0156),(-.0012,.0156),(.0002,.0145),(.0002,0)],e_,d,iv,32,40))
    q=ringpts(e_-d*.092,d,.0155,16);O.append(lathe('in_knob%d'%s,[(-.001,0),(-.001,.0122),(.0035,.0140),(.0062,.0136),(.0074,.0110),(.0068,.004),(.0070,0)],e_,d,M['red'],28,45));return O
def kff(M):
    """base plate of the deleted KFF 2 periscope under the roof: three round holes, cut corner, bolts"""
    iv=M['ivory'];zr=S.ROOF_IN_Z;f1=fi(zr)-.043;f0=2.175;P=[(.112,f1),(.655,f1),(.655,f0),(.170,f0),(.112,f0+.058)];o=flat('in_kff',P,zr-.0135,zr+.0005,iv)
    for x in(.267,.428,.578): boolean(o,cyl(V(x,f1-.087,zr),V(0,0,1),.0575,.0560,-.03,.03,56))
    plate(o,.0025,(.03,.03,0),.0007,.0006);O=[o]
    for x in(.267,.428,.578): O.append(lathe('in_kffh',[(.0132,.0560),(.0130,.0),],V(x,f1-.118,zr-.0145),V(0,0,1),iv,56,40)) if 0 else None
    for x,F in((.140,2.324),(.180,2.236)): O+=hexbolt('in_kffb',V(x,F,zr-.0133),V(0,0,-1),iv,.0115,False,rot=x*9)
    X=[(.655,f0),(.172,f0),(.112,f0+.060)];O.append(seam('in_kffr',[V(x,F+.0010,zr-.0058) for x,F in X],[V(x-.004*k,F-.0135,zr-.0004) for k,(x,F) in enumerate(X)],V(0,-.35,-.94),.0024,iv,236,.0050,.0019,.0012,8,.12))   # rough bead along its rear edge
    for k,(a,b) in enumerate((((.403,2.178),(.387,2.126)),((.382,2.105),(.352,2.061)),((.179,2.102),(.139,2.040)))): d=.004;O.append(seam('in_tack%d'%k,[V(a[0]+d,a[1],zr-.0005),V(b[0]+d,b[1],zr-.0005)],[V(a[0]-d,a[1],zr-.0005),V(b[0]-d,b[1],zr-.0005)],V(0,0,-1),.0022,iv,240+k,.007,.0012,.0028,5,.2))   # left-over tack welds on the roof
    X=[(x,f1) for x in(.12,.65)];O.append(seam('in_kffw',[V(x,F+.0,zr-.009) for x,F in X],[V(x,F+.011,zr-.0005) for x,F in X],V(0,.6,-.8),.002,iv,235,.009,.0013,.003,5));return O
def brace(M,fi,flo):
    """16 mm frame across roof and sponsons behind the hatches; big opening in the right-hand sponson closed by a bolted panel"""
    iv,gr=M['ivory'],M['grey'];F1,F0=S.CROSS_BRACE_F[1],S.CROSS_BRACE_F[0];zr=S.ROOF_IN_Z;zf=flo(F0);O=[];xs=S.SUPER_X_IN
    # half outline from the drawings: shallow roof beam, rounded knee, leg slanting down to the lower hull side
    H=[(1.489,zr-.0008),(1.489,zf+.0015),(.9335,zf+.0015),(.9335,zf-.0345),(.8995,zf-.0345),(.8995,.985),(.880,.965),(.8985-.030,.965)]
    knee=[(.868,.975),(.812,1.300),(.766,1.560)]+[(.766-.030*k-.012*k*k*.35,1.560+.052*math.sin(k*.52)*1.35) for k in(1,2,3)]+[(.560,1.640),(.36,1.658),(0,1.668)]
    half=H[:6]+[(.876,.985)]+knee[1:];P=half+[(-x,z) for x,z in half[::-1][1:]]
    fm=lambda P,a,b,nm,mt:(lambda bm:(lambda A,B:([bm.faces.new(A),bm.faces.new(B)]+[bm.faces.new((A[i],A[(i+1)%len(P)],B[(i+1)%len(P)],B[i])) for i in range(len(P))],bmesh.ops.recalc_face_normals(bm,faces=bm.faces),obj(nm,bm,mt))[2])([bm.verts.new(V(x,a,z)) for x,z in P],[bm.verts.new(V(x,b,z)) for x,z in P]))(bmesh.new())
    zc=1.262   # paint line on the legs
    o=fm(P,F0,F1,'in_brace',iv);YA=V(0,1,0)
    for s in(1,-1):
        for x in(.706,.548): boolean(o,cyl(V(s*x,1.395,1.722),YA,.0435,.0435,-.05,.05,40))
    op=[(-x,z) for x,z in((1.392,1.762),(.842,1.762),(.800,1.735),(.815,1.62),(.880,1.440),(.905,1.420),(1.392,1.420),(1.412,1.440),(1.412,1.742))];boolean(o,fm(op,1.35,1.45,'c',None))
    lo=o.copy();lo.data=o.data.copy();bpy.context.scene.collection.objects.link(lo);lo.name='in_brace_low';lo.data.materials.clear();lo.data.materials.append(gr)
    boolean(o,boxo('c',Matrix.Translation(V(0,1.395,zf-.0335-.5)),(1.8,.2,1.0),None,0));boolean(lo,boxo('c',Matrix.Translation(V(0,1.395,zf-.0335+.5)),(3.2,.2,1.0),None,0))
    O+=[plate(o,.0022,(.035,0,.035),.0009,.0010),plate(lo,.0022,(0,0,.035),.0008,.0010)]
    q=[(-x,z) for x,z in((1.440,1.779),(.835,1.779),(.772,1.748),(.782,1.62),(.852,1.420),(.885,1.396),(1.440,1.396))];p=fm(q,F0-.0012,F0-.0045,'in_brpanel',iv);bevel(p,.001,1);grid(p,.035);wobble(p,.0014,5,2);sm(p,35);O.append(p)   # closing panel on the rear face
    for x,z in((-1.425,1.765),(-1.23,1.7655),(-1.03,1.7655),(-.845,1.7655),(-.790,1.690),(-.822,1.560),(-.865,1.432),(-1.03,1.4085),(-1.23,1.4085),(-1.425,1.4085),(-1.4255,1.53),(-1.4255,1.65)): O+=hexbolt('in_brb',V(x,F0-.0043,z),V(0,-1,0),iv,.0085,True,rot=x*7)
    for s in(1,-1):   # scalloped angle strips on the side walls, before and behind the brace
        for d,F in((1,F1),(-1,F0)):
            n=40;zz=np.linspace(zf+.008,zr-.010,n);wv=lambda z:.060+.0145*math.sin((z-zf)/(zr-zf)*math.pi*2*3.5);P=[(F+d*.0005,zz[0])]+[(F+d*wv(z),z) for z in zz]+[(F+d*.0005,zz[-1])]
            a=ext('in_brang',P,s*(xs+.0004),s*(xs-.0095),iv);bevel(a,.0018,1);sm(a,40);O.append(a);a=fm([(s*(xs-.0005),zz[0])]+[(s*(xs-wv(z+.02)*.0-wv(z)),z) for z in zz]+[(s*(xs-.0005),zz[-1])],F-d*.0004,F+d*.0095,'in_brang2',iv);bevel(a,.0018,1);sm(a,40);O.append(a)
            K=[V(s*xs,F+d*wv(z),z) for z in zz[1:-1]];O.append(seam('in_brw',[p-V(0,d*.001,0)+Vector((-s*.0080,0,0)) for p in K],[p+V(0,d*.010,0)+Vector((-s*.0008,0,0)) for p in K],(Vector((-s,0,0))+V(0,d,0)).normalized(),.0012,iv,240+s+d*3,.010,.0013,.0046,4,.12))
    XX=(-1.38,-.6,0,.6,1.38)
    for d,F in((1,F1),(-1,F0)): O.append(seam('in_brr%d'%d,[V(x,F,zr-.012) for x in XX],[V(x,F+d*.013,zr-.0005) for x in XX],(V(0,d,0)+V(0,0,-1)).normalized(),.0025,iv,250+d,.010,.0014,.0045,5))
    for s in(1,-1):
        for d,F in((1,F1),(-1,F0)): O.append(seam('in_brf',[V(s*x,F,zf+.013) for x in(.945,1.41)],[V(s*x,F+d*.013,flo(F+d*.013)+.0008) for x in(.945,1.41)],(V(0,d,0)+V(0,0,1)).normalized(),.0022,iv,254+s+3*d,.010,.0014,.0045,5));O.append(seam('in_brl',[V(s*(xl_:=.8995)-s*.011,F,z) for z in(zf-.045,.99)],[V(s*.8990,F+d*.012,z) for z in(zf-.045,.99)],(V(0,d,0)+Vector((-s,0,0))).normalized(),.002,gr,260+s+3*d,.010,.0014,.0045,5))
    return O
# ------------------------------------------------------------------ speed
class quick:
    """while this module builds, finished parts stay out of the scene: every bpy operator re-evaluates the whole scene, which made the build time grow with the square of the part count.  Same meshes, same results; everything is put back at the end."""
    def __enter__(s):
        import build as B_,lib as L_
        s.tmp=bpy.data.scenes.new('quick');s.col=s.tmp.collection.objects;s.new=[];s.old=[];ap=B_.apply
        def link_(o,mat=None):
            s.new.append(o)
            if mat: o.data.materials.append(mat)
            return o
        def sm_(o,ang=30):
            me=o.data
            if ang>=180: me.shade_smooth();return
            a=me.attributes.get('sharp_edge');n=len(me.edges);k=np.zeros(n,bool)
            if a: a.data.foreach_get('value',k)
            me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(ang))
            if k.any():
                a=me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge','BOOLEAN','EDGE');q=np.zeros(n,bool);a.data.foreach_get('value',q);a.data.foreach_set('value',q|k)
        def apply_(o,m):
            L=[o]+([m.object] if getattr(m,'object',None) else []);[s.col.link(q) for q in L]
            with bpy.context.temp_override(scene=s.tmp,view_layer=s.tmp.view_layers[0],object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=m.name)
            [s.col.unlink(q) for q in L]
        for md in(B_.__dict__,L_.__dict__,globals()):
            for n,f in(('link',link_),('sm',sm_),('apply',apply_)):
                if n in md: s.old.append((md,n,md[n]));md[n]=f
        return s
    def __exit__(s,*a):
        for md,n,f in s.old[::-1]: md[n]=f
        have=set(bpy.data.objects);C=bpy.context.scene.collection.objects
        for o in s.new:
            try:
                if o in have and o.name not in C: C.link(o)
            except ReferenceError: pass
        bpy.data.scenes.remove(s.tmp)
def build(M):
    with quick(): return build_(M)
def build_(M):
    t=time.time();H=front(M);t1=time.time();sd,pl=sides(M);H+=sd;t2=time.time();H+=rearbelly(M)+roof(M);t3=time.time()
    for s in(1,-1): pl['w%d'%s]=[o for o in H if o.name.startswith('weld_front%d'%s) or (s>0 and o.name=='weld_front1')]
    H+=marks(M,pl);t4=time.time();I=inner(M);print('hull_shell seconds front %.0f sides %.0f rear+roof %.0f marks %.0f inner %.0f'%(t1-t,t2-t1,t3-t2,t4-t3,time.time()-t4),flush=True)
    return {'hull':[o for o in H if o],'hull_inner':[o for o in I if o]}
