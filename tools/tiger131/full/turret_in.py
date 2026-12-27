"""Turret interior of Tiger 131 without the gun: ring, beams, floor, legs, crew stations, wall stowage, electrics.
Groups: turret_in, platform, traverse_wheel, elev_wheel.  Own coordinates (x,v,w): F=S.TURRET_F+v, z=S.TURRET_Z0+w."""
from lib import *
import lib,build as _B
import spec as S
sin,cos,pi=math.sin,math.cos,math.pi
rad=math.radians
P=lambda x,v,w: V(x,S.TURRET_F+v,S.TURRET_Z0+w)          # point
D=lambda x,v,w: Vector((x,-v,w))                         # direction
UP=Vector((0,0,1))
ELEV_C=(.187,.551,-.175);TRAV_C=(.490,.689,.330)
_f=lambda q:(q[0],S.TURRET_F+q[1],S.TURRET_Z0+q[2])
PIVOTS={'elev_wheel':(_f(ELEV_C),(1,0,0)),'traverse_wheel':(_f(TRAV_C),(0,0,1))}
M=None;G={}
def pol(a,r,w=0): a=rad(a);return P(r*sin(a),-r*cos(a),w)      # a = degrees from straight back, + toward the vehicle's left
def inw(a): a=rad(a);return D(-sin(a),cos(a),0)                # from the wall toward the turret axis
def WF(a,r,w): return frame(pol(a,r,w),inw(a))                 # wall frame: +X = viewer's left, Y into the room, Z up
def fr(p,out,up=UP): return frame(p,out,up)
def flat(L):
    for o in L:
        if isinstance(o,(list,tuple)): yield from flat(o)
        else: yield o
def add(g,*L): G.setdefault(g,[]).extend(flat(L))
T=lambda *L: add('turret_in',*L)
PF=lambda *L: add('platform',*L)
# ---- fast versions of the two slow bpy.ops helpers (same result, no scene update); swapped in only while build() runs
def _sm(o,ang=30):
    me=o.data;me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if ang<180: me.set_sharp_from_angle(angle=rad(ang))
def _bevel(o,w,seg=2,ang=30):
    bm=bmesh.new();bm.from_mesh(o.data);e=[x for x in bm.edges if x.is_manifold and x.calc_face_angle(0)>rad(ang)]
    if e: bmesh.ops.bevel(bm,geom=e,offset=w,offset_type='OFFSET',segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
    bm.to_mesh(o.data);bm.free()
# ---- shape helpers
def bx(F_,c,s,mat,bev=.0015,seg=2,n='box'): return boxo(n,F_@Matrix.Translation(Vector(c)),s,mat if isinstance(mat,bpy.types.Material) else M[mat],min(bev,min(s)*.45),seg)
def pr(F_,poly,h0,h1,mat,bev=.0015,seg=2,n='plate',smooth=30): return prism(n,poly,h0,h1,F_,M[mat],bev,seg,smooth)
def cyl(p,ax,r,h,mat,ch=None,seg=28,n='cyl',r2=None):
    ch=min(r,h)*.12 if ch is None else ch;r2=r if r2 is None else r2;return lathe(n,[(0,0),(0,r-ch),(ch*.6,r-ch*.2),(ch,r),(h-ch,r2),(h-ch*.4,r2-ch*.2),(h,r2-ch),(h,0)],Vector(p),ax,M[mat],seg,40)
def lat(p,ax,prof,mat,seg=36,n='lathe',smooth=32,closed=False): return lathe(n,prof,Vector(p),ax,M[mat],seg,smooth,closed)
def rrect(w,h,r,n=5,cx=0,cy=0):
    out=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(n+1): a=rad(a0+90*k/n);out.append((cx+sx*(w/2-r)+r*cos(a),cy+sy*(h/2-r)+r*sin(a)))
    return out
def circ(r,n=32,cx=0,cy=0,a0=0): return [(cx+r*cos(a0+2*pi*k/n),cy+r*sin(a0+2*pi*k/n)) for k in range(n)]
def ribbon(pts,wd,w,t,mat,smooth=True,step=.008,n='strap',bev=None,closed=False,side=0):
    """flat bar / strap / sheet swept along pts: width w along wd, thickness t across; side=+1/-1 puts the thickness on one side only"""
    Q=smooth_path(pts,step,closed) if smooth else [Vector(p) for p in pts];wd=Vector(wd).normalized();m=len(Q);bm=bmesh.new();R=[];b=min(t,w)*.3 if bev is None else bev
    sec=[(-w/2+b,-t/2),(w/2-b,-t/2),(w/2,-t/2+b),(w/2,t/2-b),(w/2-b,t/2),(-w/2+b,t/2),(-w/2,t/2-b),(-w/2,-t/2+b)]
    for i,p in enumerate(Q):
        a=Q[(i-1)%m] if closed or i else Q[0];c=Q[(i+1)%m] if closed or i<m-1 else Q[-1];d=(c-a).normalized();nn=d.cross(wd).normalized();ww=nn.cross(d).normalized()
        k=1
        if not smooth and 0<i<m-1:                       # mitre at sharp folds
            e=(Q[i+1]-p).normalized();k=1/max(.45,d.dot(e))
        R.append([bm.verts.new(p+ww*x+nn*(y*k+side*t/2)) for x,y in sec])
    for A_,B_ in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for j in range(8): bm.faces.new((A_[j],A_[(j+1)%8],B_[(j+1)%8],B_[j]))
    if not closed: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,M[mat]);_sm(o,35);return o
def arcsheet(a0,a1,r,w0,w1,t,mat,n='sheet',da=2.5,poly=None,bev=None):
    """curved sheet standing round the turret axis between angles a0..a1; w0/w1 numbers or functions of the angle"""
    f0=w0 if callable(w0) else (lambda a:w0);f1=w1 if callable(w1) else (lambda a:w1);k=max(2,int(abs(a1-a0)/da));bm=bmesh.new();R=[]
    for i in range(k+1):
        a=a0+(a1-a0)*i/k;b=t*.35;l,h=f0(a),f1(a);R.append([bm.verts.new(pol(a,q,z)) for q,z in((r,l+b),(r,h-b),(r+b,h),(r+t-b,h),(r+t,h-b),(r+t,l+b),(r+t-b,l),(r+b,l))])
    for A_,B_ in zip(R,R[1:]):
        for j in range(8): bm.faces.new((A_[j],A_[(j+1)%8],B_[(j+1)%8],B_[j]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,M[mat]);_sm(o,40);return o
def cushion(F_,poly,h,mat='seatleather',puff=.35,n='cushion',crease=0,seed=0,step=.045):
    """upholstered pad: outline poly in the XZ plane of F_, bottom at Y=0, soft top at Y=h, with a stitched welt round the seam"""
    N_=len(poly);cx=sum(a for a,b in poly)/N_;cy=sum(b for a,b in poly)/N_;lev=[(0,.965),(h*.12,.992),(h*.34,1.0),(h*.60,.997),(h*.80,.975),(h*.92,.935),(h*.98,.87),(h*1.0,.74),(h*(1+puff*.10),.55),(h*(1+puff*.16),.33),(h*(1+puff*.18),.13)]
    lk=[k for y,k in lev][::-1];ly=[y for y,k in lev][::-1];lev=lev[:7]+[(float(np.interp(k,lk,ly)),k) for k in np.arange(.835,.03,-step)]
    bm=bmesh.new();R=[]
    def pt(a,b,k,y):
        q=F_@Vector((cx+(a-cx)*k,y,cy+(b-cy)*k))
        if y<h*.7: return q
        e=min(1,(1-k)/.22);n=(F_.to_3x3()@Vector((0,1,0)));g=noise.noise(q*13+Vector((seed,0,0)))*.0008+noise.noise(q*70+Vector((0,seed,0)))*.0004
        return q+n*e*(g+(crease(q,k) if callable(crease) else noise.noise(Vector((q.x*9+seed,q.y*26,q.z*26)))*crease))
    for y,k in lev: R.append([bm.verts.new(pt(a,b,k,y)) for a,b in poly])
    for A_,B_ in zip(R,R[1:]):
        for j in range(N_): bm.faces.new((A_[j],A_[(j+1)%N_],B_[(j+1)%N_],B_[j]))
    bm.faces.new(R[0]);c=bm.verts.new(sum((v.co for v in R[-1]),Vector())/N_)
    for j in range(N_): bm.faces.new((R[-1][j],R[-1][(j+1)%N_],c))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,M[mat]);_sm(o,60)
    w=tube('welt',[F_@Vector((cx+(a-cx)*1.004,h*.72,cy+(b-cy)*1.004)) for a,b in poly],.0023,M[mat],6,.02,True)
    w2=tube('welt',[F_@Vector((cx+(a-cx)*1.006,h*.34,cy+(b-cy)*1.006)) for a,b in poly],.0017,M[mat],6,.02,True)      # double welt with the stitches between, photo 03/24
    P_=smooth_path([Vector((cx+(a-cx)*1.0035,h*.53,cy+(b-cy)*1.0035)) for a,b in poly],.0045,True);bm=bmesh.new()
    for a,b in list(zip(P_,P_[1:]))[::2]:
        d=(b-a)*.40;m_=(a+b)/2;u=Vector((-d.z,0,d.x)).normalized()*.0007;v_=Vector((0,.0006,0));q=[[bm.verts.new(F_@(m_+d*e+x)) for x in(u,v_,-u,-v_)] for e in(-1,1)]
        for j in range(4): bm.faces.new((q[0][j],q[0][(j+1)%4],q[1][(j+1)%4],q[1][j]))
        bm.faces.new(q[0]);bm.faces.new(q[1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);t=obj('stitch',bm,M['goldbrown']);t['lo']=0;return [o,w,w2,t]
def radcrease(x0,v0,seed,amp=.0016):
    """fine creases running out from the hollow of a used seat"""
    rng=np.random.default_rng(seed);L=[]
    for _ in range(11):
        a=rng.uniform(0,2*pi);r0=rng.uniform(.012,.05);r1=r0+rng.uniform(.035,.085);b=a+rng.uniform(-.35,.35);L.append(([Vector((x0+r0*cos(a),v0+r0*sin(a))),Vector((x0+(r0+r1)/2*cos((a+b)/2+rng.uniform(-.08,.08)),v0+(r0+r1)/2*sin((a+b)/2))),Vector((x0+r1*cos(b),v0+r1*sin(b)))],amp*rng.uniform(.5,1.2),rng.uniform(.0035,.0055)))
    return folds(L)
def folds(seg):
    def f(p,k):
        c=Vector((p.x,-p.y-S.TURRET_F));z=0
        for q,h,w in seg:
            d=9;m=0
            for i,(a,b) in enumerate(zip(q,q[1:])):
                e=b-a;t=max(0,min(1,(c-a).dot(e)/e.dot(e)));r=(a+e*t-c).length
                if r<d: d=r;m=(i+t)/(len(q)-1)
            z+=h*exp(-(d/w)**2)*min(1,.35+2.2*m,.35+2.2*(1-m))*(1+.35*noise.noise(Vector((c.x*60,c.y*60,3))))
        return z
    return f
def wob(o,amp,scale,seed,d):
    """like lib.wobble, but every vertex moves along the same direction d: both skins of a thin sheet stay parallel"""
    d=Vector(d).normalized();k=Vector((seed,seed*.7,0))
    for v in o.data.vertices: v.co+=d*amp*noise.noise((v.co-d*v.co.dot(d))*scale+k)
    o.data.update();return o
def hb(p,ax,mat='bare',d=.012,washer=True,h=None,rot=0): return hexbolt('bolt',p,ax,M[mat],d,washer,h,rot)
def ss(p,ax,mat='bare',r=.006,h=.003,rot=.4): return slotscrew('screw',p,ax,M[mat],r,h,rot)
def rv(p,ax,mat='grey',r=.004): return rivet('rivet',p,ax,M[mat],r)
def dome(p,ax,r,h,mat,seg=12,n='stud'): return lathe(n,[(0,r),(h*.45,r*.86),(h*.82,r*.5),(h,0)],Vector(p),ax,M[mat],seg,180)
FONT=next((f for f in('fonts/crosextra/Carlito-Bold.ttf','fonts/dejavu/DejaVuSans.ttf') if os.path.exists(f)),None)
FONTB=next((f for f in('fonts/liberation/LiberationSans-Bold.ttf','fonts/dejavu/DejaVuSans-Bold.ttf') if os.path.exists(f)),FONT)
FONTR=next((f for f in('fonts/crosextra/Carlito-Regular.ttf',) if os.path.exists(f)),FONT)
def ink(F_,s,size,mat='ink',width=None,off=.0004,n='txt',font=None):
    o=text(n,s,F_@Matrix.Translation((0,off,0)),size,M[mat],.0005,font or FONT,width=width);o['lo']=0;return o
def label(F_,s,size,w,h,width=None):
    """black stencil straight on the paint (photos 03/08 and 03/17)"""
    return [onwall(ink(F_,s,size*1.06,width=width,off=0,font=FONTB))]
RWALL=1.0774                                              # painted wall measured by rays: 1.0779 +-.0007
def weldout(o):
    """lettering comes with loose caps and sides: join them, then turn all faces outward"""
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=2e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
def onwall(o,r=RWALL,t=None):
    """bend a flat mark onto the round wall: its lowest skin lies at radius r"""
    q=[(math.atan2(v.co.x,v.co.y+S.TURRET_F),math.hypot(v.co.x,v.co.y+S.TURRET_F)) for v in o.data.vertices];fr=Vector(o['front']);d_=[v.co.dot(fr) for v in o.data.vertices];lo=min(d_)
    for v,(a,b),e in zip(o.data.vertices,q,d_): k=r-min(.0006,e-lo);v.co.x=k*sin(a);v.co.y=k*cos(a)-S.TURRET_F
    o.data.update();return o
def stencil(F_,s_,size,width,seed=0,font=None):
    """hand-cut stencil lettering: every letter on its own slightly wandering base line, bridges of bare paint across the strokes, ragged edges"""
    rng=np.random.default_rng(seed);o=text('txt',s_,Matrix(),size,M['ink'],.0004,font or FONTR,width=width);bm=bmesh.new();bm.from_mesh(o.data);seen=set();isl=[]
    for v in bm.verts:
        if v in seen: continue
        st=[v];seen.add(v);c=[]
        while st:
            a=st.pop();c.append(a)
            for e in a.link_edges:
                b=e.other_vert(a)
                if b not in seen: seen.add(b);st.append(b)
        isl.append(c)
    cuts=[]
    for c in isl:
        xs=[v.co.x for v in c];zs=[v.co.z for v in c];dz=rng.normal(0,size*.012);sh=rng.normal(0,.05);z0=min(zs)
        for v in c: v.co.z+=dz;v.co.x+=(v.co.z-z0)*sh*.6
        if max(xs)-min(xs)>size*.16: cuts.append(((min(xs)+max(xs))/2+rng.uniform(-.06,.06)*size,min(xs),max(xs)))
    w=size*.017
    for x,a,b in cuts:
        for e in(-w,w): bmesh.ops.bisect_plane(bm,geom=[*[v for v in bm.verts if a-.0005<v.co.x<b+.0005],*[q for q in bm.edges if all(a-.0005<v.co.x<b+.0005 for v in q.verts)],*[q for q in bm.faces if all(a-.0005<v.co.x<b+.0005 for v in q.verts)]],plane_co=(x+e,0,0),plane_no=(1,0,0))
        bmesh.ops.delete(bm,geom=[q for q in bm.faces if abs(q.calc_center_median().x-x)<w],context='FACES')
    for v in bm.verts: v.co.x+=.00035*noise.noise(Vector((v.co.x*900,v.co.z*900,seed)));v.co.z+=.00035*noise.noise(Vector((v.co.z*900,v.co.x*900,seed+5)))
    bm.to_mesh(o.data);bm.free();o.data.transform(F_@Matrix.Translation((0,.0003,0)));o['lo']=0;o['front']=tuple((F_.to_3x3()@Vector((0,1,0))).normalized());return o
def plate_no(F_,s,w=.030,h=.026,dark=True,size=None):
    """German numbered plate: thin red frame, black field with white figure or the other way round"""
    o=[bx(F_,(0,.0006,0),(w,.0014,h),'red',.0004),bx(F_,(0,.0010,0),(w-.004,.0014,h-.004),'black' if dark else 'paper',.0003)];o.append(ink(F_,s,size or h*.62,'inkwhite' if dark else 'ink',off=.0019));return o
def hinge(F_,L,r,mat,k=3,leaf=.018,t=.002,pin=True):
    """barrel hinge, axis = local X, centred on the origin; leaves lie in the XZ plane to both sides"""
    o=[];w=L/k
    for i in range(k):
        x=-L/2+w*(i+.5);o.append(cyl(F_@Vector((x-w/2+.0006,0,0)),F_.to_3x3()@Vector((1,0,0)),r,w-.0012,mat,.0006,14));s=1 if i%2 else -1
        o.append(bx(F_,(x,-r+t/2,s*(leaf/2+r*.3)),(w-.0012,t,leaf),mat,.0006))
    if pin: o.append(cyl(F_@Vector((-L/2-.002,0,0)),F_.to_3x3()@Vector((1,0,0)),r*.5,L+.004,'bare',.0005,10))
    return o
def wing(p,ax,mat='bare',r=.006,span=.034,rot=0):
    """wing screw"""
    F_=fr(Vector(p),ax)@Matrix.Rotation(rot,4,'Y');o=[cyl(p,ax,r,.012,mat,.001,16)]
    for s in(-1,1): o.append(pr(F_,[(s*r*.4,-.0045),(s*span*.32,-.006),(s*span*.5,.004),(s*span*.47,.013),(s*span*.36,.014),(s*r*.4,.006)][::s],-.0012+.006,.0012+.006,mat,.0008))
    for q in o[1:]: pass
    return o
def latch(F_,mat='ivory',s=1.0):
    """toggle latch on a box front: base plate with three rivets, bail wire, lever loop; centre at the origin"""
    o=[bx(F_,(0,.0012*s,.020*s),(.020*s,.0022,.030*s),mat,.0006),bx(F_,(0,.0035*s,-.012*s),(.015*s,.0045*s,.026*s),mat,.0012)]
    ax=F_.to_3x3()@Vector((0,1,0));o+=flat([rv(F_@Vector((x*s,.0022*s,z*s)),ax,mat,.0026*s) for x,z in((-.006,.030),(.006,.030),(0,.018))])
    o.append(cyl(F_@Vector((-.011*s,.006*s,.004*s)),F_.to_3x3()@Vector((1,0,0)),.0028*s,.022*s,mat,.0005,12))
    o.append(tube('bail',[F_@Vector((x*s,y*s,z*s)) for x,y,z in((-.0085,.006,.002),(-.0085,.008,-.014),(-.006,.0085,-.028),(0,.0085,-.031),(.006,.0085,-.028),(.0085,.008,-.014),(.0085,.006,.002))],.0014*s,M[mat],8,.006));return o
def clipc(p,ax,along,r,mat='ivory'):
    """little cable clip: saddle over the cable with one screw; p = foot on the surface, ax = away from it"""
    ax=Vector(ax).normalized();al=Vector(along).normalized();sd=ax.cross(al).normalized();p=Vector(p)
    q=[p-sd*(r+.001),p-sd*(r+.0008)+ax*r,p-sd*r*.7+ax*r*1.8,p+ax*(2*r+.0009),p+sd*r*.7+ax*r*1.8,p+sd*(r+.0008)+ax*r,p+sd*(r+.001)+ax*.0008,p+sd*(r+.012)+ax*.0008]
    return [ribbon(q,al,.010,.0014,mat,False)]+ss(p+sd*(r+.0068)+ax*.0014,ax,mat,.0034,.0018)
def cab(n,pts,r,mat,seg=8): return tube(n,pts,r,mat,min(seg,8),.014)
def spring(p0,p1,r,wr,turns,mat='bare'):
    p0,p1=Vector(p0),Vector(p1);a=(p1-p0).normalized();u=a.orthogonal().normalized();v_=a.cross(u);k=int(turns*14);return tube('spring',[p0.lerp(p1,i/k)+(u*cos(2*pi*turns*i/k)+v_*sin(2*pi*turns*i/k))*r for i in range(k+1)],wr,M[mat],7,smooth=False)
def hosep(pts,r,mat='bare',pitch=.0055,n='conduit'):
    """flexible steel conduit: a ribbed tube"""
    Q=smooth_path(pts,pitch/4);return tube(n,Q,(lambda L:(lambda t:r*(1-.10*(1+cos(2*pi*t*L/pitch))/2)))(sum((b-a).length for a,b in zip(Q,Q[1:]))),M[mat],14,smooth=False)
roofw=lambda v: .7882 if v<S.TURRET_ROOF_BEND[0] else .7882-math.tan(rad(S.TURRET_ROOF_BEND[1]))*(v-S.TURRET_ROOF_BEND[0])
def rooff(x,v,up=(0,1,0)):
    """frame on the roof underside: Y points down into the room, Z = `up` (x,v,w direction)"""
    a=rad(S.TURRET_ROOF_BEND[1]) if v>S.TURRET_ROOF_BEND[0] else 0;return frame(P(x,v,roofw(v)),D(0,-sin(a),-cos(a)),D(*up))
def wallpt(x,v):
    """inner wall: nearest point and inward normal on the spec polygon"""
    pts=S.TURRET_WALL_INNER;best=None
    for a,b in zip(pts,pts[1:]):
        A_=Vector((a[0],a[1]));B_=Vector((b[0],b[1]));d=B_-A_
        if d.length<1e-6: continue
        t=max(0,min(1,(Vector((x,v))-A_).dot(d)/d.dot(d)));q=A_+d*t;l=(q-Vector((x,v))).length
        if best is None or l<best[0]:
            nn=Vector((-d.y,d.x)).normalized();nn=-nn if nn.dot(-q)<0 else nn;best=(l,q,nn)
    return best[1],best[2]
def WS(x,v,w,off=0):
    q,n_=wallpt(x,v);off+=.0018;return frame(P(q.x+n_.x*off,q.y+n_.y*off,w),D(n_.x,n_.y,0))
WF0=S.PLATFORM_TOP_Z-S.TURRET_Z0                         # turntable floor top, w = -0.787
RP=S.PLATFORM_R
# =============================================================== support ring, toothed ring, guard, clamps
def ring():
    ro,ri,tw=S.SUPPORT_RING;prof=[(tw-.030,ro),(tw-.0005,ro),(tw,ro-.003),(tw,ri+.005),(tw-.0015,ri+.0015),(tw-.005,ri),(tw-.0115,ri),(tw-.014,ri+.003),(tw-.0165,ri+.03),(tw-.030,ri+.075)]
    o=lat(P(0,0,0),UP,prof,'ivory',288,'ring',30,True);T(o)
    # seal carrier: rounded ivory casting just inside the ring edge, black sealing groove between
    T(lat(P(0,0,0),UP,[(.052,.938),(.050,.9005),(.054,.897),(.118,.897),(.1235,.8985),(.126,.902),(.126,.930),(.1235,.9335),(.119,.9345),(.052,.9385)],'ivory',288,'sealring',30,True))
    T(lat(P(0,0,0),UP,[(.110,.9335),(.1185,.9335),(.1185,.9415),(.110,.9415)],'hose',192,'groove',30,True))
    # toothed ring, 204 teeth, red primer: seen from below and at the pinions
    n=S.TOOTHED_RING[0];bm=bmesh.new();A=[];B=[];w0,w1=-.054,.012
    for k in range(n):
        for f,r in((.0,.9292),(.18,.9285),(.36,.9085),(.62,.9085),(.80,.9285)):
            a=2*pi*(k+f)/n;A.append(bm.verts.new(P(r*sin(a),-r*cos(a),w0)));B.append(bm.verts.new(P(r*sin(a),-r*cos(a),w1)))
    m=len(A);C=[bm.verts.new(P(.9455*sin(2*pi*k/m),-.9455*cos(2*pi*k/m),w0)) for k in range(m)];E_=[bm.verts.new(P(.9455*sin(2*pi*k/m),-.9455*cos(2*pi*k/m),w1)) for k in range(m)]
    for i in range(m):
        j=(i+1)%m
        for q in((A[i],A[j],B[j],B[i]),(C[j],C[i],E_[i],E_[j]),(A[j],A[i],C[i],C[j]),(B[i],B[j],E_[j],E_[i])): bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('toothed_ring',bm,M['red']);_sm(o,25);T(o)
    T(lat(P(0,0,0),UP,[(.0125,.930),(.050,.915),(.0505,.940),(.0125,.944)],'red',144,'race',30,True))
    # guard: segments of ivory sheet with a lower lip, flat cover strips over the joints; open where pinions reach the teeth
    gaps=[(51.5,61.5),(74,88)];clampa=[math.degrees(math.atan2(x,-v)) for x,v in CLAMPS];cuts=sorted([a for a in clampa]+[-180,180]+[q for g in gaps for q in g]);g0=-.060;g1=.066
    rng=np.random.default_rng(5)
    for a,b in zip(cuts,cuts[1:]):
        if any(abs(a-g[0])<.1 and abs(b-g[1])<.1 for g in gaps) or b-a<1.5: continue
        da=.15;pr_=[(.8935,g1),(.8925,.0),(.8925,g0+.004),(.8945,g0+.0005),(.900,g0),(.922,g0),(.922,g0+.0018),(.900,g0+.0018),(.8955,g0+.003),(.8945,g0+.006),(.8945,.0),(.8955,g1)];k=max(3,int((b-a)/1.6));bm=bmesh.new();R=[]
        for i in range(k+1):
            t=a+da+(b-a-2*da)*i/k;e=.0011*noise.noise(Vector((t*.11,3,0)))+.0008*noise.noise(Vector((t*.4,9,0)));R.append([bm.verts.new(pol(t,r+e*(1 if z>g0+.01 else .3),z)) for r,z in pr_])
        for X,Y in zip(R,R[1:]):
            for j in range(len(pr_)): bm.faces.new((X[j],X[(j+1)%len(pr_)],Y[(j+1)%len(pr_)],Y[j]))
        bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('guard',bm,M['ivory']);_sm(o,40);T(o)
        for t in np.linspace(a+2.2,b-2.2,max(2,int((b-a)/11))):
            for w in(.052,): T(ss(pol(t,.8936,w),inw(t),'ivory',.0052,.0026,rng.uniform(0,3)))
    for i,a in enumerate(clampa):
        if any(g[0]-3<a<g[1]+3 for g in gaps): continue
        f=WF(a,.8925,0);T(bx(f,(0,.0012,.004),(.092,.0022,.118),'ivory',.0008))
        for x in(-.037,.037):
            for z in(-.042,.004,.050): T(ss(f@Vector((x,.0022,z)),inw(a),'ivory',.0055,.0026,rng.uniform(0,3)))
    # flat straps standing on the guard here and there
    for a in(-150,-112,-66,-20,33,112,152): f=WF(a,.8922,0);T(bx(f,(0,.0020,-.002),(.026,.0032,.122),'ivory',.0008))
    # 24 bolts, pairs joined by locking tabs with bent corners; the four in front are flush
    R=S.SUPPORT_RING_BOLTS[1]
    for k in range(24):
        a=7.5+15*k
        if 157<a<203: T(cyl(pol(a,R,tw-.004),UP,.013,.0045,'ivory',.0008));continue
        a=(a+180)%360-180
        if any(abs(a-q)<w for q,w in((52,5),(67,4),(82,9),(-157,3),(-142,3),(-127,3))): continue      # under gearbox, elevation box
        T(hb(pol(a,R,tw-.0005),UP,'ivory',.0175,False,.0155,rng.uniform(0,1)),cyl(pol(a,R,tw-.0005),UP,.0205,.0030,'ivory',.0008,24))
    for k in range(-5,6):
        a=15*k+(0 if k%2==0 else 0)
        if k%2: continue
        a0=a
        if any(abs(a0-q)<w for q,w in((52,8),(67,8),(82,12))): continue
        poly=[]
        for s in np.linspace(-9.4*0-5.4*1.72,5.4*1.72,9): poly.append((s,1))
        f=[(R+.019,poly),(R-.019,poly[::-1])];pts=[]
        for r,q in f:
            for s,_ in q: pts.append(pol(a0+s,r,tw+.0032))
        T(slab('locktab',pts,.0036,M['ivory'],.0006))
    # nine sealing clamps
    for i,(x,v) in enumerate(CLAMPS):
        a=math.degrees(math.atan2(x,-v));f=WF(a,.918,tw);r=lambda X,Y,Z: f@Vector((X,Y,Z))
        T(bx(f,(0,.010,-.010),(.062,.034,.034),'ivory',.004,3),bx(f,(0,-.006,.0105),(.070,.050,.008),'ivory',.002),bx(f,(0,.022,-.036),(.054,.010,.044),'ivory',.003,3))
        T(cyl(r(0,.004,.013),UP,.0155,.010,'ivory',.002),hb(r(0,.004,.0225),UP,'ivory',.0195,False,.015,rng.uniform(0,1)),cyl(r(0,.004,.036),UP,.0065,.011,'ivory',.0015,18))
        T(ss(r(.022,.0265,-.006),inw(a),'ivory',.0052,.003,1),ss(r(-.022,.0265,-.006),inw(a),'ivory',.0052,.003,.2))
    a=math.degrees(math.atan2(.245,.899));T(plate_no(WF(a,.8905,.034),'14',.030,.024,False,.017))
CLAMPS=[(.322,.867),(-.559,.739),(-.889,.241),(-.889,-.243),(-.650,-.655),(-.238,-.899),(.245,-.899),(.718,-.594),(.902,.241)]
def fseam(name,A,B,out,bulge,mat,seed=0,pitch=.0058,rip=.0017,step=.0016,n=7,wander=.07,sink=.004):
    """broad flat seam (copy of turret.seam) between two edge lines with crescent ripples and restarts (same hand as hull_shell.seam)"""
    nz=noise.noise;A=[Vector(p) for p in A];B=[Vector(p) for p in B];S_=[0]
    for i in range(len(A)-1): S_.append(S_[-1]+((A[i+1]+B[i+1])/2-(A[i]+B[i])/2).length)
    k=max(3,int(S_[-1]/step));w=(A[0]-B[0]).length;rng=np.random.default_rng(seed+11);bm=bmesh.new();R=[];j=0;ph=0;gap=rng.uniform(.08,.2);amp=1;last=0;sd=Vector((seed*3.7,seed*1.3,seed*.9))
    for i in range(k+1):
        s=S_[-1]*i/k
        while j<len(S_)-2 and s>S_[j+1]: j+=1
        t=(s-S_[j])/max(1e-9,S_[j+1]-S_[j]);a=A[j].lerp(A[j+1],t);b=B[j].lerp(B[j+1],t);o_=out(t+j);c=(a+b)/2;d=b-a
        if s-last>gap: last=s;gap=rng.uniform(.08,.24);amp=rng.uniform(.75,1.25);ph+=rng.uniform(.3,.8)
        ph+=S_[-1]/k/pitch*(1+.5*nz(c*40+sd));e=min(1,(min(i,k-i)+1)*step/(w*.45));e=math.sqrt(max(0,1-(1-e)**2)) if e<1 else 1
        a=a+d*(wander*(nz(c*21+sd)+.6*nz(c*70+sd))+(1-e)*.5);b=b+d*(wander*(nz(c*21-sd)+.6*nz(c*70-sd))-(1-e)*.5);row=[]
        for q in range(n+1):
            u=q/n;v=2*u-1;r=1-v*v;f=(ph+.75*r+.35*nz(a.lerp(b,u)*45+sd))%1;edge=min(1,r*3.2);row.append(bm.verts.new(a.lerp(b,u)+o_*(bulge*amp*r**.75+rip*edge*((1-f)**1.3*1.25-.45)+rip*.8*edge*nz(a.lerp(b,u)*85+sd))))
        R.append(row+[bm.verts.new(b-o_*sink),bm.verts.new(a-o_*sink)])
    m=n+3
    for X,Y in zip(R,R[1:]):
        for q in range(m): bm.faces.new((X[q],X[(q+1)%m],Y[(q+1)%m],Y[q]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('weld_'+name,bm,mat,180);o['w']=w;return o
# =============================================================== roof beams
def beams():
    lo=lambda v: .728-(v+1.08)*(.072/2.043)
    for s in(-1,1):
        rng=np.random.default_rng(7+s);vs=np.linspace(.965,-1.055,86);bot=[(v,lo(v)+rng.uniform(-.0009,.0009)) for v in vs];top=[(-1.055,.7925),(.325,.7925),(.965,roofw(.965)+.0025)]
        if s>0: top=[(-1.055,.7925),(-.735,.7925),(-.722,.752),(-.128,.752),(-.115,.7925),(.325,.7925),(.965,roofw(.965)+.0025)]     # cut out below the cupola ring
        pts=[P(s*.215,v,w) for v,w in bot+top[::1]];o=slab('roofbeam',pts,.020,M['ivory'],0)
        if min(abs(v.co.x) for v in o.data.vertices)<.2: o.data.transform(Matrix.Translation((s*.020,0,0)))
        _bevel(o,.0016,2);_sm(o,30);T(o)
        for side,x in((0,s*.2145),(1,s*.2355)):
            segs=[[(-1.04,),(.325,),(.955,)]] if s<0 else [[(-1.04,),(-.74,)],[(-.11,),(.325,),(.955,)]]
            for i,q in enumerate(segs):      # flat hand-laid band of about 25 mm with fine ripples, 03/05 and 03/06
                e=s*(1 if side else -1);xf=s*(.2350 if side else .2150);vs=[v for v, in q];n_=max(2,int(abs(vs[-1]-vs[0])/.05));vs=[v for a_,b_ in zip(vs,vs[1:]) for v in np.linspace(a_,b_,max(2,int(abs(b_-a_)/.05)))[:-1]]+[vs[-1]];o_=D(e*.72,0,-.69).normalized()
                T(fseam('beam',[P(xf+e*.0185,v,roofw(v)+.0002) for v in vs],[P(xf,v,roofw(v)-.0165) for v in vs],lambda t:o_,.0020,M['ivory'],11*side+i+s+3,pitch=.0056,rip=.0012,step=.0021,n=5))
    # spot-welded sheet over the cut-out, commander's side
    f=fr(P(.2352,-.425,.735),D(1,0,0));o=bx(f,(0,.0016,.006),(.660,.0022,.074),'ivory',.0006);grid(o,.03);wobble(o,.0012,9,2);T(o)
    for x in np.linspace(-.31,.31,11):
        for z in(-.034,.034): T(lat(f@Vector((x,.0024,z)),D(1,0,0),[(0,.0045),(.0007,.004),(.0002,.0022),(0,0)],'ivory',12,'spot',180))
    # right beam, loader's face: hinge and clamp, stencil, plate 3
    f=fr(P(-.2352,-.342,.735),D(-1,0,0));T(stencil(f,'Dichtstopfen  bezw  M G',.0265,.222,3))
    f=fr(P(-.2352,-.163,.7315),D(-1,0,0))@Matrix.Rotation(rad(3),4,'Y');Q=smooth_path([Vector((-a,b,0)) for a,b in((-.0068,.0135),(.0010,.0142),(.0072,.0132),(.0040,.0085),(-.0008,.0030),(.0045,.0022),(.0082,-.0035),(.0066,-.0110),(.0005,-.0142),(-.0070,-.0112))],.0011);bm=bmesh.new();L=[]
    for i,q in enumerate(Q):
        d=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized();n_=Vector((-d.y,d.x,0));h=.00125+.0004*noise.noise(Vector((i*.4,3,1)));L.append([bm.verts.new(f@Vector((*(q+n_*e*h).xy,.0004)).xzy) for e in(-1,1)])
    for A_,B_ in zip(L,L[1:]): bm.faces.new((A_[0],A_[1],B_[1],B_[0]))
    o=obj('three',bm,M['ink']);o['lo']=0;o['front']=(-1,0,0);T(o)
    for a,b,k in(((-.0165,-.0195),(-.0160,.0200),1),((-.0168,.0198),(.0172,.0192),2),((.0165,.0202),(.0162,-.0200),3),((.0172,-.0192),(-.0170,-.0198),4)):      # brushed red frame, uneven line
        a,b=Vector(a),Vector(b);d=(b-a).normalized();n_=Vector((-d.y,d.x));bm=bmesh.new();L=[]
        for i in range(25):
            q=a.lerp(b,i/24);h=.0011+.0006*noise.noise(Vector((i*.35,k*3,1)));o_=.0005*noise.noise(Vector((i*.2,k*5,4)));L.append([bm.verts.new(f@Vector((*(q+n_*(o_+e*h)),0)).xzy) for e in(-1,1)])
        for A_,B_ in zip(L,L[1:]): bm.faces.new((A_[0],A_[1],B_[1],B_[0]))
        o=obj('redline',bm,M['red']);o['lo']=0;o['front']=(-1,0,0);o.data.transform(Matrix.Translation((-.0003,0,0)));T(o)
    f=fr(P(-.2352,-.020,.735),D(-1,0,0));T(bx(f,(0,.003,.028),(.062,.0055,.050),'ivory',.0015),hinge(f@Matrix.Translation((0,.0085,-.004)),.066,.0052,M and 'ivory',4,.020,.003))
    T(ribbon([f@Vector((0,y,z)) for y,z in((.010,-.010),(.013,-.026),(.030,-.044),(.052,-.046),(.066,-.030),(.066,-.010),(.050,.006),(.028,.006))],f.to_3x3()@Vector((1,0,0)),.044,.0030,'ivory'))
    T(wing(f@Vector((0,.060,.000)),D(0,0,1),'ivory',.005,.030,.5))
    # oval weld plugs in the roof beside the beam
    for x,v in((-.3790,-.131),(-.330,-.62),(-.322,.001)):
        T(weld('plug',[P(x+.0150*cos(t),v+.0190*sin(t),.7898) for t in np.linspace(0,2*pi,15)[:-1]],.0052,M['ivory'],int(abs(x*100)),True,.0020));o=lat(P(x,v,.7905),D(0,0,-1),[(-.001,0),(-.001,.0165),(.0026,.0150),(.0020,.0100),(.0034,.0060),(.0030,0)],'bare',18,'plugfill',180);T(o)
# =============================================================== turntable floor
DENTS=((-.559,-.32,.07,.0035),(-.600,-.17,.05,.0030),(-.417,-.376,.035,.0045),(-.47,-.10,.05,.0025),(.552,-.19,.06,.0025),(-.33,.14,.05,.002))
def zf(x,v): return -sum(h*max(0,1-((x-a)**2+(v-b)**2)/r/r)**2 for a,b,r,h in DENTS)+.0022*noise.noise(Vector((x*3.1,v*3.1,1)))+.0016*noise.noise(Vector((x*8,v*8,5)))*(1.6 if x<-.24 else .8)
def _inside(poly,x,y):
    c=False
    for (a,b),(d,e) in zip(poly,poly[1:]+poly[:1]):
        if (b>y)!=(e>y) and x<(d-a)*(y-b)/(e-b)+a: c=not c
    return c
def _edge(poly,x,y):
    q=Vector((x,y));m=9
    for a,b in zip(poly,poly[1:]+poly[:1]):
        a,b=Vector(a),Vector(b);d=b-a;t=max(0,min(1,(q-a).dot(d)/max(1e-9,d.dot(d))));m=min(m,(a+d*t-q).length)
    return m
def studs(poly,ang,keep,mat='floorstud',pitch=.0143,m=.009,name='studs'):
    """raised round studs of the tread plate on their own grid, one light object"""
    c,s=cos(rad(ang)),sin(rad(ang));bm=bmesh.new();n=int(1.1/pitch);ring=[(cos(2*pi*k/6),sin(2*pi*k/6)) for k in range(6)]
    for i in range(-n,n):
        for j in range(-n,n):
            x=(i*c-j*s)*pitch+.003;v=(i*s+j*c)*pitch+.002
            if x*x+v*v>.7**2 or not _inside(poly,x,v) or _edge(poly,x,v)<m or not keep(x,v): continue
            z=WF0+zf(x,v);h=.0019*(1-.45*max(0,noise.noise(Vector((x*5,v*5,8)))))*(1-.35*max(0,noise.noise(Vector((x*60,v*60,2)))));x+=.0006*noise.noise(Vector((x*90,v*90,4)));L=[]
            for r,q in((.0039,-.0004),(.0023,h)): L.append([bm.verts.new(P(x+r*a,v+r*b,z+q)) for a,b in ring])
            bm.faces.new(L[-1]);bm.faces.new(L[0][::-1])
            for A_,B_ in zip(L,L[1:]):
                for k in range(6): bm.faces.new((A_[k],A_[(k+1)%6],B_[(k+1)%6],B_[k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.normal.z<-.9],context='FACES_ONLY');o=obj(name,bm,M[mat]);_sm(o,180);o['lo']=0;return o      # no hidden undersides
def fplate(poly,t,mat,z=0,e=.05,name='floorplate',lim=RP):
    """floor sheet that follows the dents of zf()"""
    bm=bmesh.new();vs=[bm.verts.new((x,v,0)) for x,v in poly];ed=[bm.edges.new((a,b)) for a,b in zip(vs,vs[1:]+vs[:1])];n=int(1.5/e)
    xs=[p[0] for p in poly];ys=[p[1] for p in poly]
    for x in np.arange(min(xs),max(xs),e):
        for y in np.arange(min(ys),max(ys),e):
            if _inside(poly,x,y) and _edge(poly,x,y)>e*.45: bm.verts.new((x,y,0))
    from mathutils.geometry import delaunay_2d_cdt
    co=[Vector((v.co.x,v.co.y)) for v in bm.verts];k=len(poly);R=delaunay_2d_cdt(co,[(i,(i+1)%k) for i in range(k)],[list(range(k))],1,1e-6);bm.free();bm=bmesh.new()
    top=[bm.verts.new(P(p.x,p.y,WF0+z+zf(p.x,p.y))) for p in R[0]];bot=[bm.verts.new(P(p.x,p.y,WF0+z+zf(p.x,p.y)-t)) for p in R[0]];cnt={}
    for f in R[2]:
        bm.faces.new([top[i] for i in f]);bm.faces.new([bot[i] for i in f[::-1]])
        for a,b in zip(f,f[1:]+f[:1]): q=(min(a,b),max(a,b));cnt[q]=cnt.get(q,0)+1
    for (a,b),c_ in cnt.items():
        if c_==1: bm.faces.new((top[a],top[b],bot[b],bot[a]))
    for v in [v for v in bm.verts if not v.link_faces]: bm.verts.remove(v)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,M[mat]);_bevel(o,.0008,1,50);_sm(o,35);return o
DOORX=-.233
LEGS_=[S.LEGS[0],S.LEGS[1],(-.344,-.589)]          # rear right foot 18 mm further out than spec.py: photo 03/23
def floor():
    r=.694;k1=Vector((-.367,.52));d=(k1-Vector((DOORX,.29))).normalized();t=.2
    while (Vector((DOORX,.29))+d*t).length<r: t+=.0005
    q=Vector((DOORX,.29))+d*t;ae=math.atan2(q.y,q.x)
    arc=lambda a0,a1,n,rr: [(rr*cos(a0+(a1-a0)*i/n),rr*sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
    door=[(DOORX-.0015,-.289),(DOORX-.0015,.289)]+arc(ae,2*pi-ae,60,r-.0015);main=[(DOORX+.0015,.291),(DOORX+.0015,-.291)]+[(x+.003,v) for x,v in arc(-ae,ae,90,r)]
    mo=fplate(main,.004,'floorsteel');do=fplate(door,.003,'floorsteel',.0002,.028,'floordoor');PF(mo,do)
    hyd=lambda x,v: .15<x<.485 and abs(v)<.15
    foot=[Vector(p) for p in LEGS_];strip=(Vector((-.333,-.575)),Vector((-.10,-.195)))
    def keep(x,v):
        p=Vector((x,v))
        if p.length<.215 or hyd(x,v): return False
        if min((p-f).length for f in foot)<.075: return False
        a,b=strip;t=max(0,min(1,(p-a).dot(b-a)/(b-a).dot(b-a)));return (a+(b-a)*t-p).length>.034
    PF(studs(main,33,keep));PF(studs(door,16,lambda x,v: not(abs(x+.636)<.062 and abs(v)<.087) and min((Vector((x,v))-f).length for f in foot)>.07))
    # rim: angle section with the flat top flange, rivets, notches
    zr=WF0+.0008;o=lat(P(0,0,0),UP,[(zr-.0365,RP-.005),(zr-.0365,RP-.0008),(zr-.0355,RP),(zr-.0012,RP),(zr,RP-.0015),(zr,.6965),(zr-.0012,.6955),(zr-.0045,.6955),(zr-.005,.6975),(zr-.005,RP-.005)],'floorsteel',180,'rim',30,True);wobble(o,.0014,3,4);PF(o)
    PF(lat(P(0,0,0),UP,[(zr-.0052,.640),(zr-.0052,.700),(zr-.011,.700),(zr-.011,.640)],'grey',120,'rimsupport',30,True))
    for a in np.arange(4,364,12.4):
        x,v=.7135*cos(rad(a)),.7135*sin(rad(a))
        if min((Vector((x,v))-f).length for f in foot)>.075: PF(rv(P(x,v,zr-.0004),UP,'floorsteel',.0062))
    for a in(168,196,232,120): x,v=.727*cos(rad(a)),.727*sin(rad(a));PF(lat(P(x,v,zr-.0002),UP,[(0,.009),(.0012,.0085),(.0012,.006),(-.002,.0045),(-.002,0)],'floorsteel',16,'notch'))
    # rivets over the ribs and round the door
    L=[]
    for a in(20,65,110,155-20,-20,-65,-100): L+=[(p*cos(rad(a)),p*sin(rad(a))) for p in np.arange(.27,.68,.085)]
    L+=[(DOORX+.020,v) for v in np.arange(-.25,.26,.10)]+[(DOORX-.022,v) for v in np.arange(-.27,.28,.09)]
    L+=[(x,s*v) for s in(-1,1) for x,v in((-.285,.345),(-.325,.41),(-.36,.475))]+[(.67*cos(rad(a)),.67*sin(rad(a))) for a in range(136,226,9)]
    L+=[(x,v) for v in(-.23,.23) for x in np.arange(-.34,-.62,-.085)]
    for x,v in L:
        if keep(x,v) or x<DOORX: PF(rv(P(x,v,WF0+zf(x,v)-.0003),UP,'floorsteel',.0068))
    # hinges, handle, lock plates of the loader's door
    for v in(-.166,.166): PF(hinge(fr(P(DOORX,v,WF0+.0045),UP,D(-1,0,0)),.082,.0062,'floorsteel',3,.020,.0025),*[ss(P(DOORX+s*.018,v+q,WF0+.0022),UP,'floorsteel',.0045,.002,q*50) for s in(-1,1) for q in(-.027,.027)])
    f=fr(P(-.636,0,WF0+zf(-.636,0)),UP,D(0,1,0));o=pr(f,rrect(.110,.160,.030),-.004,.0016,'floorsteel',.001);cut(o,pr(f,rrect(.066,.118,.033,8),-.02,.02,'floorsteel',0));PF(o)
    PF(pr(f,rrect(.072,.124,.035,8),-.030,-.0275,'floorsteel',.0008));o=pr(f,rrect(.070,.122,.0345,8),-.029,-.003,'floorsteel',0);cut(o,pr(f,rrect(.0662,.1182,.033,8),-.05,.02,'floorsteel',0));PF(o)
    PF(tube('handle',[f@Vector((0,y,z)) for y,z in((-.012,-.062),(-.007,-.050),(-.004,-.036),(-.0035,0),(-.004,.036),(-.007,.050),(-.012,.062))],.0062,M['floorsteel'],14));PF([ss(f@Vector((x,.0014,z)),UP,'floorsteel',.0045,.002,x*40) for x in(-.043,.043) for z in(-.066,.066)])
    # small square plates with one bolt: mounting points for stowage
    for x,v,a in((-.133,-.511,33),(.139,-.526,33),(-.045,.232,20),(.29,-.40,33),(.05,-.60,10)):
        f=fr(P(x,v,WF0+zf(x,v)),UP,D(sin(rad(a)),cos(rad(a)),0));PF(bx(f,(0,.0022,0),(.040,.005,.040),'floorsteel',.001),dome(f@Vector((0,.0045,0)),UP,.0075,.005,'floorsteel',16))
    # flat plates under the leg feet
    for x,v in LEGS_:
        R=Vector((x,v)).normalized();a=math.atan2(R.y,R.x);o=[];n_=[(.050,-.075),(.050,.075)];tt=lambda p,q:(R.x*p-R.y*q,R.y*p+R.x*q)
        poly=[tt(.605,-.045),tt(.697*cos(.10)*1.0,-.697*sin(.108))]+[(.7285*cos(a+z),.7285*sin(a+z)) for z in np.linspace(-.115,.115,9)]+[tt(.697*cos(.10),.697*sin(.108)),tt(.605,.045)]
        PF(fplate(poly,.003,'grey',.0024,.03,'footplate'))
    # underside: hub ring, radial ribs, frame of the door
    PF(lat(P(0,0,0),UP,[(WF0-.0035,.175),(WF0-.0035,.215),(WF0-.040,.215),(WF0-.045,.210),(WF0-.045,.181),(WF0-.040,.175)],'grey',72,'hubring',30,True))
    for a in(20,65,110,-20,-65,-100,135,-135):
        c=D(cos(rad(a)),sin(rad(a)),0);f=frame(P(0,0,WF0),D(-sin(rad(a)),cos(rad(a)),0),UP);sx=1 if (f.to_3x3()@Vector((1,0,0))).dot(c)>0 else -1;L_=.672
        if a in(135,-135): L_=.50
        PF(pr(f,[(sx*.210,-.004),(sx*L_,-.004),(sx*L_,-.030),(sx*.50,-.036),(sx*.210,-.043)][::sx],-.003,.003,'grey',.001))
    f=fr(P(DOORX-.020,0,WF0),D(1,0,0));PF(bx(f,(0,0,-.018),(.56,.005,.030),'grey',.001),bx(f,(0,.038,-.020),(.57,.005,.034),'grey',.001))
    for v in(-.23,0.12,.23): f=fr(P(-.45,v,WF0),D(0,1,0));PF(bx(f,(0,0,-.016),(.43,.005,.026),'grey',.001))
# =============================================================== hub dome, conduit cover, junction unit
def hub():
    z0=WF0+.001;fl=lat(P(0,0,0),UP,[(z0,.166),(z0,.206),(z0+.003,.2055),(z0+.004,.203),(z0+.004,.172),(z0+.003,.166)],'grey',96,'hubflange',30,True);PF(fl)
    for a in range(12,372,36): PF(ss(P(.196*cos(rad(a)),.196*sin(rad(a)),z0+.004),UP,'grey',.0052,.0026,a))
    # quarter dome open toward the gunner: cut plane normal (+x,+v)
    nrm=Vector((.56,.83));tn=Vector((-nrm.y,nrm.x));bm=bmesh.new();R=[];Rz,Rr=.150,.176;nu,nv=36,16
    def sph(r,rz,u,v):          # u along the arch 0..pi, v from the cut edge 0 back to the rim 1
        # great circles through the two feet of the arch
        th=u;off=.055;ph=(pi/2+.32)-v*(pi/2+.32);x=cos(th);y=sin(th)*cos(ph);z=sin(th)*sin(ph);return x,y,z
    pts={}
    for t_,sgn in((0,1),(.0025,-1)):
        for i in range(nu+1):
            for j in range(nv+1):
                u=pi*i/nu;ph=(pi/2+.06)*(1-j/nv);a=cos(u);b=-sin(u)*cos(ph);h=sin(u)*sin(ph);rr=Rr-t_;q=tn*(a*rr)+nrm*(b*rr);pts[t_>0,i,j]=bm.verts.new(P(q.x,q.y,z0+.003+max(0,h)*(Rz-t_)))
    for s_ in(False,True):
        for i in range(nu):
            for j in range(nv):
                q=(pts[s_,i,j],pts[s_,i+1,j],pts[s_,i+1,j+1],pts[s_,i,j+1])
                try: bm.faces.new(q)
                except ValueError: pass
    for i in range(nu):
        for j in(0,nv): bm.faces.new((pts[False,i,j],pts[False,i+1,j],pts[True,i+1,j],pts[True,i,j]))
    bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0002);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('hubdome',bm,M['grey']);_sm(o,40);PF(o)
    # stiffening edge of the opening
    e=[];ph=pi/2+.06
    for i in range(3,34): u=pi*i/36;q=tn*(cos(u)*.1755)+nrm*(-sin(u)*cos(ph)*.1755);e.append(P(q.x,q.y,z0+.003+sin(u)*sin(ph)*.1495))
    PF(tube('domeedge',e,.0022,M['grey'],8,smooth=False))
    # folded conduit cover from the rear right leg, flaring into the dome
    a,b=Vector((-.333,-.562)),Vector((-.118,-.214));d=(b-a).normalized();f=frame(P(a.x,a.y,WF0+.001),UP,D(d.x,d.y,0));L=(b-a).length
    X=1 if (f.to_3x3()@Vector((1,0,0))).dot(D(-1,0,0))>0 else -1        # local X side facing the loader
    sec=[(-.020,0),(-.020,.017),(-.015,.022),(.013,.022),(.018,.017),(.018,.003),(.036,.003),(.036,.0005),(.0155,.0005),(.0155,.016),(.012,.0195),(-.014,.0195),(-.0175,.016),(-.0175,0)]
    bm=bmesh.new();A=[bm.verts.new(f@Vector((X*x,y,.02))) for x,y in sec];B=[bm.verts.new(f@Vector((X*x,y,L*.86))) for x,y in sec];n=len(sec);bm.faces.new(A);bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('conduitcover',bm,M['grey']);_bevel(o,.0008,1);_sm(o,30);grid(o,.03);wobble(o,.0012,14,3);PF(o)
    for z in(.045,.135,.225,.315): PF(hb(f@Vector((X*.027,.0030,z)),UP,'alu',.0075,False,.0045,z*9))
    s0=[(-.032,.0),(-.032,.031),(.032,.031),(.032,.0)];s1=[(-.050,0),(-.050,.092),(.050,.092),(.050,0)];bm=bmesh.new();A=[bm.verts.new(f@Vector((X*x,y,L*.80))) for x,y in s0];B=[bm.verts.new(f@Vector((X*x,y,L+.075))) for x,y in s1];C=[bm.verts.new(f@Vector((X*x*.93,max(0,y-.0025) if y else 0,L*.80))) for x,y in s0];E_=[bm.verts.new(f@Vector((X*x*.95,max(0,y-.0025) if y else 0,L+.075))) for x,y in s1]
    for i in range(3): bm.faces.new((A[i],A[i+1],B[i+1],B[i]));bm.faces.new((C[i+1],C[i],E_[i],E_[i+1]));bm.faces.new((A[i+1],A[i],C[i],C[i+1]));bm.faces.new((B[i],B[i+1],E_[i+1],E_[i]))
    for i in(0,3): bm.faces.new((A[i],B[i],E_[i],C[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('duct',bm,M['grey']);_bevel(o,.0010,2);_sm(o,30);PF(o)
    PF(weld('duct',[f@Vector((X*x,y,z)) for x,y,z in((-.050,.004,L+.018),(-.048,.055,L+.030),(-.042,.088,L+.052),(.042,.088,L+.052),(.048,.055,L+.030),(.050,.004,L+.018))],.006,M['grey'],3,step=.0016))
    # current-collector unit under the dome: bright turned body, terminal cap, red knob
    c=P(0,0,WF0);PF(lat(c,UP,[(-.030,0),(-.030,.140),(-.004,.140),(.0008,.137),(.0024,.110),(.030,.108),(.034,.104),(.034,.080),(.052,.078),(.055,.074),(.055,.030),(.066,.028),(.068,.024),(.068,0)],'bare',64,'collector'))
    for a_ in range(6): PF(hb(P(.092*cos(a_*pi/3+.3),.092*sin(a_*pi/3+.3),WF0+.034),UP,'bare',.008,True,None,a_))
    PF(cyl(P(.070,.055,WF0+.030),UP,.006,.022,'bare'),lat(P(.070,.055,WF0+.050),UP,[(0,.006),(.003,.011),(.012,.012),(.016,.009),(.017,0)],'redknob',20,'knob'))
    PF(tube('lead',[P(.03,.02,WF0+.062),P(.05,-.02,WF0+.085),P(.10,-.06,WF0+.06),P(.150,-.075,WF0+.03),P(.185,-.08,WF0+.030)],.0045,M['hose'],10))
# =============================================================== three legs
def legfoot(x,v,mat='grey',yaw=None):
    """flanged foot with collar and two bolts across the radius"""
    R=Vector((x,v)).normalized();t=Vector((-R.y,R.x));z=WF0+.0045;f=fr(P(x,v,z),UP,D(R.x,R.y,0));o=[]
    poly=[(cos(q)*(.045 if abs(cos(q))<.75 else .045),sin(q)*.045) for q in np.linspace(0,2*pi,29)[:-1]]
    hull=[(.066+.019*cos(q),.019*sin(q)) for q in np.linspace(-1.05,1.05,7)]+[(.043*cos(q),.043*sin(q)) for q in np.linspace(.85,2.29,9)]+[(-.066+.019*cos(q),.019*sin(q)) for q in np.linspace(pi-1.05,pi+1.05,7)]+[(.043*cos(q),.043*sin(q)) for q in np.linspace(pi+.85,pi+2.29,9)]
    o.append(pr(f,hull,0,.012,mat,.0025,3));o.append(lat(P(x,v,z+.011),UP,[(0,.039),(.006,.036),(.022,.034),(.026,.031),(.026,0),(0,0)],mat,6,'collar',20));o.append(weld('foot',[P(x+.030*cos(q),v+.030*sin(q),z+.036) for q in np.linspace(0,2*pi,25)[:-1]],.009,M[mat],2,True,.0025))
    for s in(-1,1): o+=hb(f@Vector((s*.066,.012,0)),UP,mat,.0145,True,.011,s+.2)
    return o
def radial(a,L): return [pol(a,r,w) for r,w in L]
def legs():
    # rear right (rows: blue-grey below, ivory above the joint)
    a=math.degrees(math.atan2(-.335,.573));low=[(.682,WF0+.02),(.688,-.725),(.708,-.655),(.726,-.590),(.730,-.538),(.784,-.440),(.811,-.360),(.825,-.270),(.832,-.170),(.834,-.082)];top=[(.834,-.084),(.836,.02),(.840,.10),(.862,.152),(.905,.176),(.960,.170),(1.010,.150),(1.030,.137)]
    PF(legfoot(-.344,-.589),tube('leg',radial(a,low),.026,M['grey'],28,.014),tube('leg',radial(a,top),.0257,M['ivory'],28,.012))
    PF(lat(pol(a,.8335,-.112),D(*(Vector(((sin(rad(a))*.02),-cos(rad(a))*.02,1)).normalized())),[(0,.0268),(.001,.0285),(.022,.0290),(.024,.0268)],'grey',28,'joint',30,True))
    f=frame(pol(a,1.012,.1305),UP,inw(a)*-1);PF(pr(f,[(-.055,-.052),(.055,-.052),(.062,-.03),(.062,.040),(.045,.056),(-.045,.056),(-.062,.040),(-.062,-.03)],0,.012,'ivory',.002));PF([hb(f@Vector((x,.012,z)),UP,'ivory',.014,True,None,x) for x in(-.044,.044) for z in(-.034,.036)])
    # "Ersatzlauf" along the tube, wrapped round it, seen from the loader's side
    Q=smooth_path(radial(a,low),.004);n0=min(range(len(Q)),key=lambda i:abs(Q[i].z-S.TURRET_Z0+.25));side=D(-cos(rad(a)),-sin(rad(a)),0);side=side if side.x<0 else -side
    o=text('txt','Ersatzlauf',Matrix(),.032,M['ink'],.0005,FONTB,width=.112);bm=bmesh.new();bm.from_mesh(o.data);[bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,z),plane_no=(0,0,1)) for z in np.arange(-.03,.04,.004)];bm.to_mesh(o.data);bm.free();xs=[v.co.x for v in o.data.vertices];ys=[v.co.z for v in o.data.vertices];x1=max(xs);zc=(max(ys)+min(ys))/2
    for v in o.data.vertices:
        t=max(0,min(len(Q)-2.001,n0-(x1-v.co.x)/.004));k=int(t);c=Q[k].lerp(Q[k+1],t-k);d=(Q[max(0,k-3)]-Q[min(len(Q)-1,k+3)]).normalized();u=(side*.60+inw(a)*.80);u=(u-d*u.dot(d)).normalized();w_=u.cross(d);q=-(v.co.z-zc)/.0262;r=.0262+(v.co.y+.0003)*.6;v.co=c+(u*cos(q)-w_*sin(q)*1.0)*r
    if (Q[0]-Q[-1]).z>0: pass
    weldout(o);o['lo']=0;PF(o)
    for r,w,l in((.836,-.125,.95),(.722,-.565,.66)): PF(barrelclamp(a,r,w,l))
    # flexible conduit up the leg with two clips
    cb=[pol(a+3.4,.655,WF0+.030),pol(a+4.6,.668,WF0+.028),pol(a+5.2,.690,WF0+.06),pol(a+4.6,.724,-.62),pol(a+3.8,.738,-.545),pol(a+2.8,.812,-.42),pol(a+2.4,.846,-.32),pol(a+2.2,.862,-.22),pol(a+2.0,.872,-.10),pol(a+2.0,.874,.04),pol(a+2.2,.880,.10),pol(a+2.4,.893,.128)]
    T(hosep(cb,.0125));e=pol(a+2.4,.893,.128);T(lat(e-UP*.010,UP,[(0,.0125),(0,.0165),(.022,.0165),(.026,.0140),(.028,.0060),(.028,0)],'alu',24,'conduitend'))
    # thin grey cable on beside the yellow sleeve to the junction box, photo 03/08
    T(tube('greycable',[e+UP*.014,pol(a+2.9,.905,.170),pol(-25.5,.965,.172),pol(-22.0,1.030,.182),pol(-21.55,1.050,.230),pol(-21.70,1.054,.300),pol(-21.95,1.052,.390),pol(-22.6,1.045,.428),pol(-24.3,1.035,.440),pol(-24.9,1.035,.452)],.0036,M['cablegrey'],10,.012));add('platform')
    for r,w,r2 in((.733,-.60,.698),(.868,-.15,.832)): PF(ribbon([pol(a+q,rr,w) for q,rr in((-2.2,r2+.012),(-1.0,r2+.034),(1.0,r+.008),(1.9,r+.0145),(2.9,r+.013),(3.3,r))],UP,.020,.0014,'grey'))
    # front right: S-bend up to the flange below the bridge tube
    x0,v0=S.LEGS[1];x1,v1=-.373,.648;zt=WF0+.5505;PF(legfoot(x0,v0),tube('leg',[P(x0,v0,WF0+.02),P(x0,v0,WF0+.10),P(x0,v0,WF0+.17),P(x0+(x1-x0)*.12,v0+(v1-v0)*.12,WF0+.21),P(x0+(x1-x0)*.5,v0+(v1-v0)*.5,WF0+.30),P(x0+(x1-x0)*.88,v0+(v1-v0)*.88,WF0+.39),P(x1,v1,WF0+.43),P(x1,v1,WF0+.48),P(x1,v1,zt-.004)],.026,M['grey'],28,.012))
    f=fr(P(x1,v1,zt-.012),UP,D(1,0,0));PF(pr(f,rrect(.104,.150,.022),0,.012,'grey',.002),weld('legtop',[P(x1+.029*cos(q),v1+.029*sin(q),zt-.0145) for q in np.linspace(0,2*pi,25)[:-1]],.010,M['grey'],6,True,.0028));PF([hb(f@Vector((x,-.0002,z)),-UP,'grey',.0125,True,None,z) for x in(-.037,.037) for z in(-.060,.060)])
    # left leg: up outside the hydraulic box and out over the ring
    x0=S.LEGS[0][0];PF(legfoot(x0,0),tube('leg',[P(x0,0,WF0+.02),P(x0,0,-.62),P(.664,0,-.54),P(.700,0,-.43),P(.758,0,-.32),P(.800,0,-.23),P(.815,0,-.14),P(.818,0,-.04)],.026,M['grey'],28,.014))
    PF(tube('leg',[P(.818,0,-.042),P(.820,0,.05),P(.826,0,.115),P(.850,0,.158),P(.892,0,.172),P(.935,0,.158),P(.965,0,.138)],.0257,M['ivory'],28,.012),lat(P(.8175,0,-.066),UP,[(0,.0268),(.001,.0285),(.022,.029),(.024,.0268)],'grey',28,'joint',30,True))
    f=frame(P(.968,.004,.1305),UP,D(1,0,0));PF(pr(f,rrect(.100,.088,.016),0,.012,'ivory',.002),*[hb(f@Vector((x,.012,z)),UP,'ivory',.014,True,None,x) for x,z in((-.036,-.030),(.036,-.030),(-.036,.030),(.036,.030))])
    # grey terminal box on the inside of the left leg
    f=fr(P(.7355,0,-.300),D(-1,0,-.62));PF(bx(f,(0,.016,0),(.090,.040,.150),'grey',.004,3),bx(f,(0,.0375,0),(.096,.005,.156),'grey',.0018),*[ss(f@Vector((x,.040,z)),f.to_3x3()@Vector((0,1,0)),'bare',.0045,.0025,x*60) for x in(-.040,.040) for z in(-.070,.070)])
def barrelclamp(a,r,w,s):
    """hinged spring clamp for the spare MG barrel: blue-grey strip outside, orange-red lining, wing screw"""
    side=D(-cos(rad(a)),-sin(rad(a)),0);side=side if side.x<0 else -side;o=[];c=pol(a,r,w);up=(pol(a,r+.03,w+.07)-c).normalized() if w<-.3 else UP;ou=(-inw(a)*.75+side*.66) if w>-.3 else (inw(a)*.42+side*.90);ou=(ou-up*ou.dot(up)).normalized()
    f=frame(c,ou,up);sx=1 if (f.to_3x3()@Vector((1,0,0))).dot(side)>0 else -1;q=lambda x,y:f@Vector((sx*x*s,y*s,0));X=f.to_3x3()@Vector((0,0,1));wd=.044*s
    path=[(.004,.024),(-.020,.040),(-.030,.062),(-.026,.088),(-.008,.108),(.010,.128),(.016,.152),(.012,.186)];o.append(ribbon([q(*p) for p in path],X,wd,.0028,'grey'));o.append(ribbon([q(*p) for p in((.010,.030),(-.013,.043),(-.0225,.063),(-.0185,.085),(-.001,.104),(.016,.125),(.0212,.150))],X,wd*.94,.0030,'copper' if 0 else 'red'))
    p2=[(.018,.024),(.034,.034),(.040,.050),(.034,.070),(.022,.084),(.020,.100),(.030,.120),(.034,.150),(.030,.186)];o.append(ribbon([q(*p) for p in p2],X,wd,.0028,'grey'));o.append(ribbon([q(*p) for p in((.022,.030),(.0305,.038),(.0345,.051),(.029,.068),(.0165,.083),(.0145,.101),(.0245,.122),(.0285,.150))],X,wd*.94,.0028,'red'))
    o.append(cyl(q(.011,.022)-X*(wd/2+.003),X,.0052,wd+.006,'grey',.001,14));o.append(pr(f,[(sx*u*s,z) for u,z in((-.016,-wd*.42),(.036,-wd*.42),(.036,wd*.42),(-.016,wd*.42))],.012*s,.022*s,'grey',.002))
    for y in(.118,.150): o+=flat([rv(q(.036 if y>.13 else .031,y),(q(1,0)-q(0,0)).normalized(),'bare',.0042)])
    ax=(q(1,0)-q(0,0)).normalized();o.append(cyl(q(.006,.178),ax,.0042*s,.052*s,'bare',.001,12));o+=flat([wing(q(.040,.178),ax,'grey',.006*s,.036*s,.7),hb(q(.008,.178),-ax,'bare',.009*s,False,.007*s)]);return o
# =============================================================== bridge under the gun, elevation box, elevation gear
def handwheel(c,ax,R,rr,mat,spokes=4,hub=.030,drop=0,phase=0,flatsp=True,g='turret_in',hubh=.03):
    """rim, flat tapered spokes and hub about axis ax; drop = hub offset along the axis"""
    c=Vector(c);ax=Vector(ax).normalized();u=ax.orthogonal().normalized();w=ax.cross(u);o=[tube('rim',[c+(u*cos(t)+w*sin(t))*R for t in np.linspace(0,2*pi,73)[:-1]],rr,M[mat],18,closed=True,smooth=False)]
    for k in range(spokes):
        t=phase+2*pi*k/spokes;d=u*cos(t)+w*sin(t);sd=ax.cross(d);a=c+ax*drop+d*hub*.7;b=c+d*(R-rr*.35);n=9;bm=bmesh.new();L=[]
        for i in range(n):
            f_=i/(n-1);p=a.lerp(b,f_)+ax*(-drop*0+drop*.0);p=a+(b-a)*f_;wd=.013-.0035*sin(pi*f_)+(.003 if f_<.12 or f_>.9 else 0);th=.0045;L.append([bm.verts.new(p+sd*x*wd+ax*y*th) for x,y in((-.85,-1),(.85,-1),(1,-.6),(1,.6),(.85,1),(-.85,1),(-1,.6),(-1,-.6))])
        for A_,B_ in zip(L,L[1:]):
            for j in range(8): bm.faces.new((A_[j],A_[(j+1)%8],B_[(j+1)%8],B_[j]))
        bm.faces.new(L[0]);bm.faces.new(L[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);q=obj('spoke',bm,M[mat]);_sm(q,40);o.append(q)
    o.append(lat(c+ax*(drop-hubh/2),ax,[(0,0),(0,hub*.80),(.002,hub*.9),(hubh*.3,hub),(hubh*.7,hub),(hubh-.002,hub*.9),(hubh,hub*.78),(hubh,0)],mat,32,'wheelhub'));return o
def trimr(o,r,w0,w1):
    """cut away what stands outside radius r between heights w0 and w1"""
    cut(o,lathe('c',[(w0,r),(w0,1.6),(w1,1.6),(w1,r)],P(0,0,0),UP,None,180,30,True));return o
def bridge():
    a=P(.098,.550,-.175);b=P(-.518,.638,-.175);d=(b-a).normalized();q=lambda t:a.lerp(b,t);n=d.cross(UP).normalized()
    # main tube, cone, open sleeve
    o=lat(a,d,[(-.012,0),(-.012,.030),(-.006,.041),(.004,.045),(.300,.045),(.345,.0505),(.392,.0625),(.415,.0675),(.425,.0685),(.608,.0685),(.608,.0615),(.400,.0585),(.380,.050),(.380,0)],'grey',56,'bridge');
    cutc=frame(q(.86)+Vector((0,0,.020)),-n if n.y<0 else n);rear=n if n.y>0 else -n
    c=lathe('c',[(0,0),(0,.052),(.12,.066),(.12,0)],q(.855)+Vector((0,0,.012)),rear,None,40,32);cut(o,c);PF(o)
    PF(weld('br',[q(.665)+(UP*cos(t)+rear*sin(t))*.0655 for t in np.linspace(0,2*pi,31)[:-1]],.010,M['grey'],5,True,.003))
    PF(lat(b-d*.016,d,[(0,.060),(0,.093),(.002,.095),(.014,.095),(.016,.093),(.016,.060)],'grey',48,'brflange',32,True),[hb(p-d*.016,-d,'grey',.0125,True,None,i) for i,p in enumerate(ringpts(b,d,.082,8,.2))])
    # split collar near the box, stiffening block and leg pad below
    PF(lat(q(.905),d,[(0,.067),(0,.076),(.002,.078),(.026,.078),(.028,.076),(.028,.067)],'grey',48,'collar'))
    f=frame(P(-.373,.648,WF0+.549),UP,D(1,0,0));PF(pr(f,rrect(.104,.150,.020),0,.013,'grey',.002),bx(f,(0,.020,0),(.070,.030,.118),'grey',.004),weld('pad',[f@Vector((x,.014,z)) for x,z in((-.036,-.060),(.036,-.060),(.036,.060),(-.036,.060))],.009,M['grey'],8,True,.003))
    # shaft and vertical worm housing inside the sleeve opening
    PF(cyl(q(.60),d,.013,.12,'bare'),lat(q(.735),d,[(0,.013),(0,.020),(.003,.022),(.030,.022),(.034,.019),(.050,.019),(.054,.025),(.066,.025),(.066,0)],'black',28,'coupling'))
    c=q(.895);f=frame(c+Vector((0,0,-.005)),UP,D(1,0,0));PF(bx(f,(0,.005,0),(.092,.050,.096),'grey',.008,3),lat(c+Vector((0,0,.030)),UP,[(0,.052),(.006,.054),(.014,.050),(.030,.052),(.045,.056),(.060,.053),(.085,.055),(.115,.058),(.130,.060),(.168,.060),(.172,.055),(.172,0)],'grey',40,'wormhousing',50))
    PF([hb(f@Vector((x,.030,z)),UP,'grey',.009,False,None,x*90) for x in(-.037,.037) for z in(-.039,.039)])
    # pinion for the toothed arc under the cradle
    c=P(-.452,.530,.025);n=16;bm=bmesh.new();A=[];B=[]
    for k in range(n):
        for f_,r in((0,.0405),(.22,.0405),(.38,.0515),(.62,.0515),(.80,.0405)): t=2*pi*(k+f_)/n;A.append(bm.verts.new(c+D(0,cos(t)*r,sin(t)*r)));B.append(bm.verts.new(c+D(.050,cos(t)*r,sin(t)*r)))
    bm.faces.new(A);bm.faces.new(B)
    for i in range(len(A)): j=(i+1)%len(A);bm.faces.new((A[i],A[j],B[j],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('pinion',bm,M['bare']);_bevel(o,.0010,1,40);_sm(o,30);T(o,cyl(P(-.545,.530,.025),D(1,0,0),.026,.150,'bare'),hb(P(-.4115,.530,.025),D(1,0,0),'bare',.016))
    # lower tube to the ring (carries the gunner's seat)
    pts=[(.120,.545,-.196),(.128,.505,-.232),(.142,.440,-.285),(.172,.365,-.322),(.225,.312,-.331),(.38,.266,-.331),(.60,.201,-.331),(.725,.164,-.331),(.785,.146,-.318),(.810,.139,-.275),(.812,.139,-.20),(.812,.138,-.02),(.814,.137,.09),(.826,.134,.145),(.858,.128,.180),(.905,.120,.186),(.960,.112,.166),(.985,.110,.142)]
    PF(tube('seattube',[P(*p) for p in pts],.025,M['grey'],26,.012));dd=D(.38-.225,.266-.312,0).normalized();PF(lat(P(.205,.318,-.331),dd,[(0,.025),(.001,.0285),(.003,.0295),(.040,.0295),(.042,.0285),(.043,.025)],'grey',32,'seatcollar',32,True))
    PF(weld('elbow',[P(.114,.548,-.200)+(D(.12,-.75,-.64).normalized().orthogonal().normalized()*cos(t)+D(.12,-.75,-.64).normalized().cross(D(.12,-.75,-.64).normalized().orthogonal().normalized())*sin(t))*.0275 for t in np.linspace(0,2*pi,19)[:-1]],.009,M['grey'],15,True,.003))
    f=frame(P(.985,.110,.1305),UP,D(1,0,0));T(slab('ringplate',[P(x,v,.142) for x,v in((.925,.045),(1.040,.045),(1.036,.176),(.935,.186))],.0118,M['ivory'],.002),[hb(P(x,v,.142),UP,'ivory',.0145,True,None,x*9) for x,v in((1.014,.068),(1.006,.156),(.948,.164))])
    # ---- elevation box on the ring, right front
    f=frame(P(-.535,0,0),D(1,0,0));sx=1 if (f.to_3x3()@Vector((1,0,0))).dot(D(0,1,0))>0 else -1
    side=[(.380,.184),(.672,.184),(.672,-.096),(.711,-.135),(.711,-.205),(.656,-.263),(.574,-.263),(.380,-.073)]
    PF(trimr(pr(f,[(sx*v,w) for v,w in side],-.015,0,'grey',.003,3),.884,-.40,.1290))
    for v,w in((.525,.147),(.448,.104),(.422,.022),(.655,.005),(.432,-.055),(.505,-.145),(.690,-.150),(.688,-.205),(.640,-.240),(.590,-.240),(.655,-.082)): PF(hb(P(-.5345,v,w),D(1,0,0),'grey',.0135,True,.010,v*30))
    PF(lat(P(-.5345,.532,.025),D(1,0,0),[(0,.112),(.004,.112),(.006,.110),(.006,.088),(.016,.084),(.018,.081),(.018,.060),(.026,.056),(.028,.053),(.028,.030),(.0285,0)],'grey',64,'boxboss'),[hb(p,D(1,0,0),'grey',.0085,False,None,i) for i,p in enumerate(ringpts(P(-.5285,.532,.025),D(1,0,0),.100,6,.3))])
    body=[(.396,.128),(.664,.128),(.664,-.075),(.640,-.120),(.600,-.165),(.560,-.165),(.396,-.030)]
    f2=frame(P(-.550,0,0),D(-1,0,0));s2=1 if (f2.to_3x3()@Vector((1,0,0))).dot(D(0,1,0))>0 else -1;PF(trimr(pr(f2,[(s2*v,w) for v,w in body],-.001,.205,'grey',.016,4),.884,-.40,.1290))
    # broad chamfered cover toward the loader, with its seam
    PF(trimr(slab('boxcover',[P(-.752,.372,.060),P(-.752,.700,.060),P(-.868,.665,-.052),P(-.868,.352,-.052)],.004,M['grey'],.0012),.882,-.40,.1290),trimr(slab('boxcover2',[P(-.560,.372,.0635),P(-.560,.700,.0635),P(-.754,.700,.0585),P(-.754,.372,.0585)],.0035,M['grey'],.001),.882,-.40,.1290))
    PF(weld('boxseam',[P(-.752,.372,.060),P(-.752,.458,.060)],.006,M['grey'],4,step=.002))
    PF(lat(P(-.700,.4030,.030),D(0,-1,.25),[(0,.034),(.020,.034),(.023,.031),(.023,.022),(.026,.021),(.034,.021),(.036,.019),(.036,0)],'grey',30,'oilcap'),hb(P(-.700,.3665,.039),D(0,-1,.25),'grey',.018,False,.010))
    top=[(-.585,.375),(-.585,.765),(-.745,.765),(-.925,.545),(-.925,.375)];PF(slab('boxtop',[P(x,v,.1485) for x,v in top],.0165,M['grey'],.0025),[hb(P(x,v,.148),UP,'grey',.0165,True,.012,x*8) for x,v in((-.640,.735),(-.735,.725),(-.800,.655),(-.885,.560),(-.895,.410),(-.780,.405))])
    PF(trimr(bx(frame(P(-.66,.57,.10),D(1,0,0)),(0,0,0),(.30,.14,.075),'grey',.006),.884,-.40,.1290))
    f=fr(P(-.62,.505,.147),UP,D(0,1,0));PF(bx(f,(.0,.017,-.03),(.030,.034,.012),'grey',.003),bx(f,(0,.017,.03),(.030,.034,.012),'grey',.003))
def elevwheel():
    c=P(*ELEV_C);ax=D(1,0,0);W=lambda *L: add('elev_wheel',*L);R=.1235-.0115
    W(handwheel(c,ax,R,.0115,'black',4,.027,-.010,pi/4+.12,hubh=.034),hb(c+ax*.006,ax,'bare',.014,True))
    k=c+D(0,cos(2.2)*R,sin(2.2)*R);W(cyl(k-ax*.004,ax,.0075,.022,'bare'),lat(k+ax*.018,ax,[(0,.006),(0,.0125),(.003,.0145),(.020,.0155),(.045,.0165),(.064,.0155),(.074,.012),(.0775,.006),(.078,0)],'gripwood',24,'grip',60),cyl(k+ax*.0955,ax,.0065,.005,'bare'))
    # trigger: curved black bar on the gunner's side of the rim, pivoted at the hub
    pts=[c+ax*.016+D(0,cos(t)*r,sin(t)*r) for t,r in[(t,R-.004) for t in np.linspace(.35,2.9,20)]];W(ribbon(pts,ax,.012,.005,'black',False,n='trigger'))
    for t in(.35,2.9): W(ribbon([c+ax*.016+D(0,cos(t)*r,sin(t)*r) for r in(R-.003,.075,.03)],ax,.012,.005,'black',False,n='trigger'))
    # fixed hub bearing at the bridge end, brackets and firing switch box with lamp
    PF(lat(P(.090,.551,-.175),ax,[(0,.046),(.004,.060),(.016,.062),(.020,.058),(.026,.040),(.046,.036),(.050,.031),(.072,.030),(.074,.026),(.074,0)],'grey',40,'wheelbearing'),[hb(p,ax,'grey',.0085,True,None,i) for i,p in enumerate(ringpts(P(.1095,.551,-.175),ax,.050,6,.2))])
    f=fr(P(.085,.548,-.2905),D(0,-1,0));PF(bx(f,(0,0,0),(.062,.052,.066),'grey',.007,3),bx(f,(0,.0275,.002),(.050,.006,.052),'grey',.002),[ss(f@Vector((x,.030,z)),D(0,-1,0),'bare',.0038,.002,x*70) for x in(-.020,.020) for z in(-.020,.022)])
    PF(bx(f,(0,-.010,.043),(.074,.056,.006),'grey',.0015),lat(P(.085,.520,-.3235),D(0,-.35,-1),[(-.001,0),(-.001,.011),(.004,.013),(.010,.0125),(.016,.009),(.019,.004),(.0195,0)],'redknob',20,'lampcap',60),lat(P(.1155,.548,-.290),ax,[(0,.010),(.006,.010),(.008,.008),(.016,.0075),(.018,.006),(.018,0)],'bare',16,'gland'))
    from gun_in import TRIG;ar=lambda a:P(TRIG[0],S.TRUNNION_V-TRIG[1]*cos(rad(a)),S.GUN_Z-S.TURRET_Z0-TRIG[1]*sin(rad(a)))
    T(tube('trigcable',[ar(a) for a in np.linspace(41.7,65.6,13)]+[P(-.012,.893,-.275),P(.020,.858,-.315),P(.075,.770,-.340),P(.135,.655,-.338),P(.168,.590,-.322),P(.160,.555,-.299),P(.128,.548,-.290)],.0050,M['wire'],10))      # its gun half (gun_in) slides inside the upper arc
    # rising bracket behind the wheel that carries the trigger pivot
    PF(tube('trigbar',[P(.134,.578,-.162),P(.138,.602,-.146),P(.145,.625,-.095),P(.150,.622,-.040),P(.150,.592,.005),P(.150,.560,.020)],.0075,M['black'],12))
# =============================================================== hydraulic traverse gearbox on the floor
def hydro():
    H=WF0+.183;ax=D(1,0,0);X0,X1=.168,.468;f=frame(P(X0,0,WF0),ax);s=1 if (f.to_3x3()@Vector((1,0,0))).dot(D(0,1,0))>0 else -1
    # housing: round top, straight sides, foot rail; flat raised valve block toward the commander
    prof=[(-.105,.004),(.105,.004),(.105,.030),(.098,.040)]+[(.128*cos(t),.183+.128*sin(t)) for t in np.linspace(-.72,pi+.72,40)]+[(-.098,.040),(-.105,.030)]
    o=pr(f,[(s*v,z) for v,z in prof],.012,X1-X0-.012,'grey',.007,3);PF(o)
    for x in(.180,.300,.445): PF(lat(P(x,0,H),ax,[(0,.126),(.002,.1315),(.012,.1315),(.014,.126)],'grey',72,'band',30,True))
    # valve block with two hexagon plugs each, rear side
    fb=frame(P(.318,-.080,H),D(0,-1,0));PF(bx(fb,(0,.030,.052),(.190,.062,.074),'grey',.016,4),bx(fb,(0,.034,-.080),(.170,.058,.060),'grey',.014,4))
    for x,z,r in((-.050,.060,.022),(.042,.060,.022),(-.045,-.078,.020),(.040,-.078,.018)): PF(lat(fb@Vector((x,.058,z)),D(0,-1,0),[(0,r+.006),(.010,r+.004),(.013,r+.001),(.013,0)],'grey',28,'boss'),lathe('hex',[(0,0),(0,r*.95),(.012,r*.95),(.014,r*.82),(.014,0)],fb@Vector((x,.070,z)),D(0,-1,0),M['bare'],6,20))
    for x,v in((.255,.012),(.362,.030),(.300,-.045)): PF(lat(P(x,v,H+.118),UP,[(0,.022),(.010,.020),(.013,.016),(.013,0)],'grey',24,'topboss',50),hb(P(x,v,H+.130),UP,'grey',.011,True,None,x*9))
    # lifting eye, filler plug, round inspection cover
    PF(cyl(P(.330,.0,H+.124),UP,.013,.016,'grey'),tube('eye',[P(.330+.020*cos(t),0,H+.160+.020*sin(t)) for t in np.linspace(0,2*pi,25)[:-1]],.0055,M['grey'],12,closed=True,smooth=False))
    # end covers with bolt circles
    for x,sg in((X0,-1),(X1,1)):
        a=ax*sg;c=P(x-sg*.012,0,H);R_=.131 if sg<0 else .140;PF(lat(c,a,[(0,.120),(.001,R_-.002),(.003,R_),(.011,R_),(.013,R_-.002),(.014,.106),(.018,.102),(.022,.100),(.022,0)],'grey',72,'endcover'),[hb(p,a,'grey',.0095,True,None,i*.7) for i,p in enumerate(ringpts(c+a*.0128,a,R_-.014,10,.16))])
    # four feet with bolts
    for x in(.205,.435):
        for v in(-1,1): g_=frame(P(x,v*.108,WF0+.003),UP,D(0,v,0));PF(pr(g_,[(-.032,-.012),(.032,-.012),(.030,.030)]+[(.024*cos(t),.036+.024*sin(t)) for t in np.linspace(.1,pi-.1,9)]+[(-.030,.030)],0,.017,'grey',.004,3),hb(P(x,v*.142,WF0+.0195),UP,'grey',.0145,True,.011,x*5))
    # left end: motor flange, small valve body and inclined shaft housing up to the domed bevel box
    c=P(X1+.009,0,H-.010);PF(lat(c,ax,[(0,.096),(.020,.096),(.024,.092),(.024,.066),(.060,.060),(.064,.057),(.110,.055),(.116,.050),(.116,0)],'grey',48,'leftend'),[hb(p,ax,'grey',.0085,True,None,i) for i,p in enumerate(ringpts(c+ax*.0235,ax,.081,6,.5))])
    # right end toward the hub: black tapering casting with a D-shaped end plate
    bm=bmesh.new();secs=[(.146,.098,.098),(.120,.094,.090),(.108,.074,.072),(.060,.066,.064),(-.010,.058,.056),(-.060,.054,.046),(-.066,.050,.042)];R=[]
    for x,ry,rz in secs:
        R.append([bm.verts.new(P(x,ry*(abs(cos(t))**.75)*(1 if cos(t)>0 else -1),H+rz*(abs(sin(t))**.75)*(1 if sin(t)>0 else -1))) for t in np.linspace(0,2*pi,41)[:-1]])
    for A_,B_ in zip(R,R[1:]):
        for j in range(40): bm.faces.new((A_[j],A_[(j+1)%40],B_[(j+1)%40],B_[j]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('rightend',bm,M['black']);_sm(o,35);PF(o)
    PF([hb(p,-ax,'black',.0085,True,None,i) for i,p in enumerate(ringpts(P(.1205,0,H),-ax,.084,8,.2))])
    f=frame(P(-.0655,0,H),-ax);s=1 if (f.to_3x3()@Vector((1,0,0))).dot(D(0,1,0))>0 else -1
    PF(pr(f,[(s*.066*cos(t),max(-.040,.066*sin(t))) for t in np.linspace(-.65,pi+.65,30)],-.002,.010,'black',.0025),lat(P(-.075,0,H+.010),-ax,[(0,.026),(.004,.025),(.006,.020),(.006,0)],'black',30,'cap'),[ss(P(-.0752,v,H+w),-ax,'copper',.0065,.003,v*50) for v,w in((-.042,.024),(.042,.024),(0,.050))])
    PF(bx(frame(P(-.028,0,H-.050),UP),(0,.0,0),(.090,.014,.100),'black',.003),pr(frame(P(.058,0,H+.062),D(-.12,0,1),D(1,0,0)),rrect(.086,.086,.012),-.004,.0035,'black',.0015),[ss(P(.058+x,v,H+.0660-.12*x*0),UP,'black',.004,.002,v*60) for x in(-.034,.034) for v in(-.034,.034)])
    # selector lever with ball knob, T-handle on a flat link
    b=P(.150,.060,H+.070);e=P(-.020,.258,H+.160);PF(tube('lever',[b,b.lerp(e,.5),e],.0065,M['black'],12),lat(e-(e-b).normalized()*.004,(e-b),[(0,.006),(.003,.012),(.010,.0165),(.017,.0175),(.024,.0165),(.031,.012),(.035,.005),(.0355,0)],'black',24,'ballknob',60),lat(b-UP*.03,UP,[(0,.018),(.036,.018),(.040,.014),(.040,0)],'black',24,'leverboss'))
    b=P(.135,-.070,H+.066);e=P(-.030,-.128,H+.054);d=(e-b).normalized();PF(ribbon([b,b.lerp(e,.5),e],D(0,0,1).cross(d),.012,.006,'black',False),lat(b-UP*.03,UP,[(0,.016),(.034,.016),(.037,.012),(.037,0)],'black',24,'leverboss'));t=D(-.36,-.93,0).normalized()
    PF(cyl(e-t*.030,t,.0085,.052,'black'),lat(e+t*.016,t,[(0,.008),(.002,.0125),(.030,.0135),(.033,.018),(.040,.0205),(.046,.018),(.048,.010),(.048,0)],'black',24,'thandle',50))
    # inclined black shaft housing to the domed bevel box beside the commander's gearbox
    a=P(.560,0,H-.010);b=P(BEV[0],BEV[1],BEV[2]-.070);d=(b-a).normalized();PF(lat(P(.540,0,H-.010),UP*1.0,[(-.052,.030),(-.045,.046),(.045,.046),(.052,.030),(.052,0),(-.052,0)],'black',30,'bevel',30,True))
    T(lat(a+d*.02,d,[(0,0),(0,.036),(.012,.040),(.020,.036),(.022,.028),((b-a).length-.055,.028),((b-a).length-.050,.036),((b-a).length-.03,.036),((b-a).length-.03,0)],'black',32,'inclinedshaft'),[hb(p,-d,'black',.007,False,None,i) for i,p in enumerate(ringpts(a+d*.0205,d,.034,4))])
    PF(tube('drain',[P(.440,-.125,WF0+.052),P(.452,-.160,WF0+.050),P(.460,-.185,WF0+.030),P(.462,-.200,WF0+.006)],.007,M['bare'],12))
BEV=(.700,.080,.010)                                      # domed bevel box between commander's gearbox and the inclined shaft, photo 03/07
# =============================================================== pedals
def pedals():
    C=Vector((.363,.428));e1=Vector((.949,.316));e2=Vector((-.316,.949));z0=WF0+.001;q=lambda X,Y,w=0: P(*(C+e1*X+e2*Y),z0+w)      # X to the left, Y forward
    fz=frame(q(0,0),UP,(q(0,1)-q(0,0)));sX=1 if (fz.to_3x3()@Vector((1,0,0))).dot(q(1,0)-q(0,0))>0 else -1;loc=lambda X,Y:(sX*X,Y)
    base=[(.170,-.150),(.225,-.100),(.180,.080),(.140,.128),(-.125,.150),(-.185,.100),(-.185,-.120),(-.150,-.150)];hole=[(.140,-.085),(.170,-.060),(.135,.075),(.105,.105),(-.105,.105),(-.135,.075),(-.135,-.070),(-.115,-.090)]
    o=pr(fz,[loc(*p) for p in base],0,.004,'grey',.001);cut(o,pr(fz,[loc(*p) for p in hole],-.01,.02,'grey',0));PF(trimr(o,.7265,-.80,-.70))
    for x,v in((.516,.346),(.411,.312),(.310,.278),(.396,.574),(.315,.543),(.231,.516)): PF(hb(P(x,v,z0+.004),UP,'grey',.0115,True,None,x*9))
    # shell walls: front, left, right plates with big rounded holes; rolled vertical corners
    def wall(p0,p1,h0,h1,holes=(),t=.004):
        a,b=q(*p0),q(*p1);d=(b-a);L=d.length;d.normalize();f=frame(a,d.cross(UP),UP);s=1 if (f.to_3x3()@Vector((1,0,0))).dot(d)>0 else -1;o=pr(f,[(0,.002),(s*L,.002),(s*L,h1),(0,h0)],0,t,'grey',.0012)
        for cx,cz,w_,h_,r in holes: cut(o,pr(f,rrect(w_,h_,r,8,s*cx,cz),-.02,.03,'grey',0))
        PF(o)
    wall((.205,-.085),(.150,.118),.185,.265,[(.112,.115,.118,.130,.050)]);wall((-.165,.120),(-.165,-.100),.265,.185,[(.115,.115,.130,.120,.048)]);wall((.140,.126),(-.155,.126),.275,.275,[(.150,.150,.150,.120,.045)]);wall((-.155,-.118),(.185,-.118),.165,.165)
    for (x,y),h in(((.146,.123),.270),((-.161,.123),.270),((-.161,-.110),.176),((.196,-.104),.176)): PF(tube('corner',[q(x,y,.003),q(x,y,h/2),q(x,y,h)],.0085,M['grey'],14))
    # two studded treadles: left one level, right one tipped forward
    def treadle(x0,x1,y0,y1,w0,w1,seed):
        pv=[(y0,w0),((y0+y1)/2-.004,(w0+w1)/2+.008),(y1,w1)];a=lambda X,i:q(X,pv[i][0],pv[i][1]);pts=[a(x0,0),a(x1,0),a(x1,1),a(x0,1)]
        for k in(0,1):
            g=[a(x0,k),a(x1,k),a(x1,k+1),a(x0,k+1)];n=(g[1]-g[0]).cross(g[3]-g[0]);g=g if n.z>0 else g[::-1];PF(slab('treadle',g,.004,M['floorsteel'],.001));n=n.normalized()*(1 if n.z>0 else -1);bm=bmesh.new()
            for i in range(1,int((x1-x0)/.015) if x1>x0 else int((x0-x1)/.015)):
                for j in range(1,8):
                    fx=i*.015/abs(x1-x0);p=a(x0,k).lerp(a(x1,k),fx).lerp(a(x0,k+1).lerp(a(x1,k+1),fx),j/8);u=n.orthogonal().normalized();v_=n.cross(u);R=[[bm.verts.new(p+n*h+(u*cos(t)+v_*sin(t))*r) for t in np.linspace(0,2*pi,9)[:-1]] for r,h in((.0034,-.0005),(.0031,.0008),(.0018,.0016))]
                    bm.faces.new(R[2]);bm.faces.new(R[0][::-1])
                    for A_,B_ in zip(R,R[1:]):
                        for m in range(8): bm.faces.new((A_[m],A_[(m+1)%8],B_[(m+1)%8],B_[m]))
            bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('studs',bm,M['floorstud']);_sm(o,180);o['lo']=0;PF(o)
        PF(weld('treadle',[a(x0,1),a(x1,1)],.006,M['grey'],seed,step=.002))
    treadle(.128,-.012,-.095,.150,.205,.262,1);treadle(-.018,-.140,-.080,.128,.235,.190,2)
    # cross shaft, brackets, end arm, link rod to the hydraulic box
    PF(cyl(q(.185,.030,.175),q(-1,0,0)-q(0,0,0),.012,.385,'grey'),*[lat(q(x,.030,.175),q(-1,0,0)-q(0,0,0),[(0,.012),(0,.020),(.002,.021),(.016,.021),(.018,.020),(.018,.012)],'grey',24,'bearing') for x in(.150,.055,-.075,-.160)])
    a=q(-.196,.030,.175);b=q(-.200,.020,.240);PF(ribbon([a,b],q(-1,0,0)-q(0,0,0),.012,.022,'black',False),cyl(b,q(-1,0,0)-q(0,0,0),.0065,.034,'bare'),lat(b+(q(-1,0,0)-q(0,0,0))*.024,q(-1,0,0)-q(0,0,0),[(-.008,.012),(-.006,.014),(.006,.014),(.008,.012),(.008,0),(-.008,0)],'black',20,'eye2',30,True))
    c=b+(q(-1,0,0)-q(0,0,0))*.024;e=P(.300,.128,WF0+.268);d=(e-c).normalized();PF(tube('linkrod',[c,c.lerp(e,.5),e],.0055,M['black'],12),lathe('nut',[(0,0),(0,.010),(.010,.010),(.010,0)],c+d*.030,d,M['bare'],6,20),lathe('nut',[(0,0),(0,.010),(.010,.010),(.010,0)],e-d*.045,d,M['bare'],6,20),lat(e,D(1,0,0),[(-.010,.013),(.010,.013),(.012,.010),(.012,0),(-.012,0),(-.012,.010)],'black',20,'eye2',30,True))
    PF(lat(P(.300,.128,WF0+.215),UP,[(0,.020),(.012,.020),(.016,.014),(.044,.012),(.050,.012),(.050,0)],'grey',24,'valvestem'))
    spring_=spring(q(-.176,.040,.150),q(-.180,-.030,.030),.0085,.0014,16,'bare');PF(spring_)
    # small MG pedal on its own arm
    p=q(-.096,-.075,.262);PF(tube('mgarm',[q(-.150,.030,.182),q(-.150,-.010,.215),q(-.125,-.045,.245),q(-.096,-.075,.256)],.0075,M['black'],12),pr(frame(p,q(0,-.35,1)-q(0,0,0),q(0,1,0)-q(0,0,0)),rrect(.052,.075,.012),0,.006,'black',.0015),*[bx(frame(p,q(0,-.35,1)-q(0,0,0),q(0,1,0)-q(0,0,0)),(0,.007,z),(.044,.003,.005),'black',.0008) for z in(-.026,-.013,0,.013,.026)])
    # shield plate ahead of the pedals: foot upright, main part leaning forward up to the ring (photos 03/19 and 03/07)
    Lf=[(.556,.500,-.712),(.556,.499,-.600),(.558,.504,-.545),(.602,.640,-.368),(.603,.7230,-.172)];Rt=[(.298,.682,-.716),(.298,.683,-.580),(.298,.686,-.540),(.297,.787,-.342),(.296,.8640,-.150)]
    bm=bmesh.new();R=[];nn=12;nq=P(0,0,0)-P(.45,.89,0);nq.normalize()
    for k in range(nn+1):
        t=k/nn;c=[P(*a).lerp(P(*b),t)-nq*.022*sin(pi*t) for a,b in zip(Lf,Rt)];R.append([bm.verts.new(p) for p in c]+[bm.verts.new(p-nq*.0030) for p in c[::-1]])
    for A_,B_ in zip(R,R[1:]):
        for j in range(10): bm.faces.new((A_[j],A_[(j+1)%10],B_[(j+1)%10],B_[j]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('legshield',bm,M['grey']);grid(o,.05);wob(o,.0030,6,2,nq);dent(o,P(.42,.71,-.42),.09,.006,nq);_sm(o,35);PF(o)
    on=lambda t,s,h=0: P(*Lf[s]).lerp(P(*Rt[s]),t)-nq*(.022*sin(pi*t)-h)
    PF(ribbon([on(.10,1,.001),on(.10,1,.012)+UP*.004,q(.135,.112,.283),q(.105,.075,.280)],q(1,0,0)-q(0,0,0),.058,.0035,'grey',True,.004,n='shieldtie'),bx(frame(on(.10,1,.002),nq),(0,.001,.004),(.058,.004,.036),'grey',.001),hb(on(.05,1,.005),nq,'grey',.008),hb(q(.112,.085,.283),UP,'grey',.008))
    for t,a in((.22,.095),(.72,-.095)): p=on(t,0,.0)+UP*.045;PF(cyl(p,(q(a,.124,.055)-p).normalized(),.0105,(q(a,.124,.055)-p).length+.004,'grey',.0005,16),lat(p-nq*.002,nq,[(0,0),(0,.019),(.004,.019),(.005,.016),(.005,0)],'grey',20),hb(p-nq*.0032,-nq,'grey',.009))
    PF([ss(on(t,3,.0012),nq,'grey',.0055,.0028,t*9) for t in(.06,.5,.94)])
# =============================================================== seats of the gunner and the loader
DSEAT=[(-.112,.158),(0,.161),(.112,.158),(.166,.128),(.189,.070),(.183,.006),(.155,-.062),(.108,-.118),(.052,-.152),(0,-.160),(-.052,-.152),(-.108,-.118),(-.155,-.062),(-.183,.006),(-.189,.070),(-.166,.128)]
def dpoly(k=1,sy=1,step=.022): return [(p.x*k,p.y*k*sy) for p in smooth_path([Vector((x,y,0)) for x,y in DSEAT],step,True)]
from math import exp
def comcrease(x0,v0):
    """the commander's seat as in 03/18: nearly flat, only a few faint pressed lines (the deep folds of 03/24 came with later use)"""
    L=[([(300,470),(470,455),(640,472)],.0005,.0060),([(250,560),(420,585),(560,578)],.0004,.0070),([(360,330),(520,318),(660,350)],.0004,.0070),([(700,430),(760,520),(770,600)],.0004,.0060),([(240,400),(262,480),(250,560)],.0003,.0060)]
    return folds([([Vector((x0+(a-482)/462*.178,v0+(b-395)/345*.135)) for a,b in q],h,w) for q,h,w in L])
def seatpan(F_,k,sy,h,mat='seatleather',crease=None,ps=.022,step=.045,puff=.30):
    """pressed steel pan with a rolled edge and four slots, cushion on top; origin = underside centre, Y up"""
    po=dpoly(k,sy,ps);o=pr(F_,po,0,.0025,'grey',.0008)
    for x in(-.081,.081):
        for y in(-.055,.075): cut(o,pr(F_,rrect(.012,.038,.0058,5,x*k,y*k),-.01,.02,'grey',0))
    e=tube('panrim',[F_@Vector((a*1.004,.009,b*1.004)) for a,b in po],.0030,M['grey'],8,.02,True);w=[]
    bm=bmesh.new();q=[(F_@Vector((a*1.004,.001,b*1.004)),F_@Vector((a*1.004,.0105,b*1.004)),F_@Vector((a*.990,.0105,b*.990)),F_@Vector((a*.990,.001,b*.990))) for a,b in po];V_=[[bm.verts.new(p) for p in r] for r in q]
    for A_,B_ in zip(V_,V_[1:]+V_[:1]):
        for j in range(4): bm.faces.new((A_[j],A_[(j+1)%4],B_[(j+1)%4],B_[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);l=obj('panlip',bm,M['grey']);_sm(l,30)
    return [o,e,l]+cushion(F_@Matrix.Translation((0,.0022,0)),[(a*.975,b*.975) for a,b in po],h,mat,puff,crease=crease or .0010,step=step)
def gunseat():
    x,v,w=S.SEAT_GUNNER;ty=rad(5);tz=rad(-10);fw=D(sin(tz),cos(tz),0).normalized();up=(UP*cos(ty)+fw*-sin(ty)*-1).normalized();F_=frame(P(x,v,w-.060),up,fw);T(seatpan(F_,1.0,1.0,.050,crease=radcrease(x,v,5),ps=.014,step=.030))
    # underside: channel, two toothed clamp jaws on the tube
    c=P(.560,.2125,-.331);d=D(.38-.225,.266-.312,0).normalized();sd=d.cross(UP).normalized()
    f=frame(c,UP,d);T(bx(f,(0,.0185,0),(.110,.0050,.150),'grey',.0015))
    for s in(-1,1): fz=frame(c+d*s*.052,d);T(pr(fz,[(-.052,.018),(.052,.018),(.046,-.010),(.034,-.034),(-.034,-.034),(-.046,-.010)],-.004,.004,'grey',.0015),hb(c+d*s*.052+sd*.036-UP*.022,-d*s*-1,'bare',.010,True),)
    T(cyl(c-d*.075+sd*.036-UP*.022,d,.006,.150,'bare'),bx(f,(0,-.034,0),(.066,.006,.120),'grey',.002))
    for s in(-1,1): T(bx(frame(P(x,v,w-.061)+D(0,0,0)+sd*s*.066,UP,d),(0,-.004,0),(.026,.011,.215),'grey',.002))
    # back rest: black clamp on the vertical tube, arm, curved pad
    c=P(.812,.138,-.055);T(lat(c-UP*.040,UP,[(0,.0255),(0,.037),(.003,.040),(.077,.040),(.080,.037),(.080,.0255)],'black',36,'clamp',30,True))
    for s in(-1,1): fz=frame(c+D(-.018,-.042,0)+D(.70,-.71,0)*0,D(.71,-.71,0));
    ff=frame(c,D(-.45,-.89,0));T(bx(ff,(0,.047,0),(.030,.034,.078),'black',.003),*[hb(ff@Vector((.0145,.050,z)),ff.to_3x3()@Vector((1,0,0)),'bare',.010,True) for z in(-.022,.022)],tube('clampbar',[ff@Vector((.014,.050,0)),ff@Vector((.050,.054,-.004)),ff@Vector((.070,.056,-.014))],.0055,M['black'],10))
def loadseat():
    x,v,w=S.SEAT_LOADER;fw=D(0,-1,0);F_=frame(P(x,v,w-.056),UP,fw*-1);T(seatpan(F_,1.018,.93,.046,crease=radcrease(x,v,9),ps=.014,step=.030))       # straight edge toward the front? round end faces the back rest
    # pivot box, S tube, post
    c=P(x,v-.012,w-.088);f=frame(c,UP,D(0,1,0));T(bx(f,(0,.028,0),(.076,.005,.170),'grey',.0015),*[bx(f,(s*.036,-.006,0),(.005,.066,.170),'grey',.0015) for s in(-1,1)],*[bx(f,(0,-.004,s*.082),(.070,.060,.006),'grey',.0015) for s in(-1,1)],cyl(P(x,v-.012-.100,w-.092),D(0,1,0),.0215,.200,'grey'),hb(P(x,v-.112,w-.092),D(0,-1,0),'grey',.012))
    T(tube('seattube',[P(x,v+.060,w-.092),P(x,.205,w-.092),P(x,.262,w-.088),P(x,.312,w-.062),P(x,.338,w-.015),P(x,.343,.05-.20),P(x,.343,-.08),P(x,.343,.02),P(x,.343,.150)],.0175,M['grey'],22,.010))
    f=frame(P(x,.343,.080),D(0,-1,0));T(bx(f,(0,-.002,.010),(.050,.046,.190),'grey',.005,3),bx(f,(0,.0,.108),(.044,.050,.010),'grey',.003),[hb(P(x+s*.0,.3655,z),D(0,1,0),'grey',.012,True) for s in(0,) for z in(.02,.115)],lat(P(x,.343,-.022),UP,[(0,.0176),(.001,.021),(.010,.021),(.012,.0176)],'grey',24,'ring2',30,True))
    T(bx(frame(P(-.558,.362,.070),D(1,0,0)),(0,0,0),(.052,.060,.150),'grey',.003))
    # curved back pad on a steel tray with rivets
    zc=.112;R=.30;pad=[]
    def pt(a,h,z): return P(x+(R+0)*sin(a)*1.0,.262+.052+ (R-R*cos(a))*-1.0*1.0-h*1.0+.0,z)
    bm=bmesh.new();nu,nz=22,12;half=.1035;W_=[]
    prof=[(-.056,0),(-.056,.020),(-.054,.034),(-.046,.044),(-.030,.049),(0,.051),(.030,.049),(.046,.044),(.054,.034),(.056,.020),(.056,0)]
    for i in range(nu+1):
        a=-half/R+2*half/R*i/nu;e=min(i,nu-i)/nu;k=min(1,(max(0,e)*8+.18))**.55;ring=[]
        for z,h in prof: ring.append(bm.verts.new(P(x+(R-h)*sin(a),.300-(R-(R-h*k)*cos(a))*1.0+ (0) ,zc+z*(.90+.10*k))))
        W_.append(ring)
    for A_,B_ in zip(W_,W_[1:]):
        for j in range(len(prof)): bm.faces.new((A_[j],A_[(j+1)%len(prof)],B_[(j+1)%len(prof)],B_[j]))
    bm.faces.new(W_[0]);bm.faces.new(W_[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('backpad',bm,M['seatleather']);_sm(o,50);T(o,[tube('welt',[P(x+(R-.0475)*sin(a),.300-(R-(R-.0475)*cos(a)),zc+z) for a in np.linspace(-half/R*.93,half/R*.93,16)],.0020,M['seatleather'],6,.012) for z in(-.0405,.0405)])
    tr=[P(x+R*sin(a),.3005-(R-R*cos(a)),zc) for a in np.linspace(-half/R*1.0,half/R*1.0,15)];T(ribbon(tr,UP,.110,.0025,'grey',False,n='tray'))
    T(bx(frame(P(x,.312,zc),D(0,-1,0)),(0,0,0),(.056,.022,.070),'grey',.003))
    for s in(-1,1):
        for z in(-.044,.044): T([rv(P(x+R*sin(s*a),.3022-(R-R*cos(a)),zc+z),D(0,1,0),'grey',.004) for a in(.09,.17,.25,.32)])
# =============================================================== loose things on the turntable
def floorstuff():
    zf0=WF0
    # commander's footrest loop: from the leg box under the gunner's seat
    w=-.366;pts=[(.600,-.030),(.690,-.030),(.690,.0785),(.300,.0785),(.290,-.030),(.42,-.030)]
    pts=[(.660,-.028,w),(.58,-.029,w),(.46,-.030,w),(.36,-.030,w),(.312,-.026,w),(.292,.002,w),(.290,.024,w),(.292,.046,w),(.312,.074,w),(.36,.078,w),(.46,.078,w),(.58,.078,w),(.655,.078,w),(.682,.062,w),(.690,.036,w),(.692,.018,w),(.686,-.010,w)]
    PF(tube('footloop',[P(*p) for p in pts],.0125,M['grey'],18,.010,True))
    PF(bx(frame(P(.690,.024,w),D(1,0,0)),(0,-.006,0),(.085,.010,.060),'grey',.002),lat(P(.7015,0,w-.030),UP,[(0,.0265),(.001,.031),(.059,.031),(.060,.0265)],'grey',32,'loopclamp',30,True))
    # wedge-shaped box on the inside of the left leg, photo 03/07 and 03/19
    f=frame(P(0,-.066,0),D(0,-1,0));s=1 if (f.to_3x3()@Vector((1,0,0))).dot(D(1,0,0))>0 else -1
    PF(pr(f,[(s*x,z) for x,z in((.772,-.100),(.556,-.100),(.556,-.148),(.772,-.262))],-.036,.036,'grey',.004,3),bx(frame(P(.664,-.066,-.0985),UP,D(0,1,0)),(0,0,0),(.226,.0055,.084),'grey',.0016))
    o=bx(frame(P(.664,-.066,-.0957),UP,D(0,1,0)),(0,0,0),(.190,.0008,.056),'black',.0002);PF(o);PF([ss(P(x,v,-.0960),UP,'grey',.004,.002,x*80) for x in(.565,.763) for v in(-.098,-.034)])
    # funnel socket on a small square plate
    c=P(.297,-.600,WF0+.002);f=frame(c,UP,D(.45,.9,0));PF(bx(f,(0,.0025,0),(.088,.005,.088),'grey',.001),lat(c+UP*.004,UP,[(0,.0225),(.046,.0225),(.048,.0245),(.056,.0245),(.058,.0225),(.066,.024),(.106,.0375),(.108,.0375),(.108,.0355),(.068,.0215),(.050,.0195),(.012,.0195),(.012,0),(0,0)],'grey',40,'funnel',30),weld('fun',[c+UP*.006+(D(cos(t),sin(t),0))*.0245 for t in np.linspace(0,2*pi,21)[:-1]],.006,M['grey'],3,True,.002),[ss(f@Vector((a*.034,.005,b*.034)),UP,'bare',.0042,.002,a) for a,b in((1,1),(-1,1),(1,-1),(-1,-1))])
    # open angle frame that held the gun spares box
    a=Vector((.026,.176));b=Vector((.224,.258));e=(b-a).normalized();g_=Vector((-e.y,e.x));L1,L2=.205,.245;Cn=[a,a+e*L1,a+e*L1+g_*L2,a+g_*L2]
    for p,q_ in zip(Cn,Cn[1:]+Cn[:1]):
        d=(q_-p).normalized();i=Vector((-d.y,d.x));o1=slab('angle',[P(p.x,p.y,WF0+.0275),P(q_.x,q_.y,WF0+.0275),P(q_.x,q_.y,WF0+.0005),P(p.x,p.y,WF0+.0005)],.003,M['grey'],.0008);p2,q2=p+i*.026+d*.0,q_+i*.026-d*.0;p3=p+d*.027+i*.026;q3=q_-d*.027+i*.026;PF(o1,slab('angle',[P(p.x,p.y,WF0+.0045),P(q_.x,q_.y,WF0+.0045),P(q3.x,q3.y,WF0+.0045),P(p3.x,p3.y,WF0+.0045)],.0035,M['grey'],.0008))
        for t in(.28,.72): s_=p.lerp(q_,t)+i*.014;PF(hb(P(s_.x,s_.y,WF0+.0045),UP,'grey',.007,False,.004,t*9))
    # spring clamp with orange-red lining standing on the floor
    a=Vector((-.118,.302));u=Vector((.82,.57));n_=Vector((-.57,.82));X=D(n_.x,n_.y,0);q=lambda s,h: P(*(a+u*s),WF0+.003+h);o1=[(-.004,0),(.0,.012),(.006,.050),(.018,.066),(.034,.062),(.042,.048),(.052,.044),(.066,.058)];PF(ribbon([q(-.050,.0015),q(-.02,.0015),q(-.004,.004),q(.0,.018),q(.004,.048),q(.016,.066),q(.034,.063),q(.043,.048),q(.054,.044),q(.068,.060)],X,.040,.0026,'grey'),ribbon([q(.0035,.020),q(.0075,.046),q(.0175,.0625),q(.032,.0595),q(.041,.0445),q(.0535,.0405)],X,.037,.0026,'red'))
    PF(ribbon([q(.120,.0015),q(.10,.0015),q(.084,.004),q(.078,.018),q(.074,.048)],X,.040,.0026,'grey'),*[hb(q(s,.003),UP,'grey',.007,False,.004) for s in(-.036,.108)],cyl(q(.040,.052)-X*.0,D(u.x,u.y,0),.0035,.045,'bare'),wing(q(.083,.052),D(u.x,u.y,0),'grey',.005,.026,.4))
    # ---- jerrycan lying in its angle rack behind the hub
    c=P(0,-.470,WF0);f=frame(c,UP,D(0,1,0));hx,hy=.243,.182;t=.0035
    for sx_ in(-1,1):
        PF(bx(f,(sx_*hx,.017,0),(t,.034,2*hy),'grey',.0008),bx(f,(sx_*(hx-.014),.003,0),(.028,t,2*hy),'grey',.0008),bx(f,(0,.017,sx_*hy),(2*hx,.034,t),'grey',.0008),bx(f,(0,.0032,sx_*(hy-.014)),(2*hx,t,.028),'grey',.0008))
        for sy_ in(-1,1):
            PF(bx(f,(sx_*(hx-.001),.100,sy_*(hy-.014)),(t,.200,.028),'grey',.0008),bx(f,(sx_*(hx-.014),.100,sy_*(hy-.0008)),(.028,.200,t),'grey',.0008),bx(f,(sx_*(hx-.0042),.100,sy_*(hy-.016)),(.0035,.170,.020),'red',.0008),bx(f,(sx_*(hx-.016),.100,sy_*(hy-.0042)),(.020,.170,.0035),'red',.0008))
    PF(bx(f,(0,.196,hy),(2*hx,.014,t),'grey',.0008),bx(f,(0,.196,-hy),(2*hx,.014,t),'grey',.0008),ribbon([f@Vector((x,y,0)) for x,y in((-hx,.10),(-hx+.003,.160),(-hx+.012,.1775),(0,.1795),(hx-.012,.1775),(hx-.003,.160),(hx,.10))],f.to_3x3()@Vector((0,0,1)),.028,.0016,'canvas',False),*bucklestrap(f@Vector((.10,.1810,0)),f))
    can=pr(f@Matrix.Translation((0,.0085,0)),rrect(.466,.342,.045,7),0,.163,'grey',.020,4)
    X_=[]
    for k in(0,1):
        Y=.1705 if k else .0075
        for s in(-1,1): X_.append([(-.150,s*.095),(-.045,s*.022),(.045,-s*.022),(.150,-s*.095)])
    for X in X_[2:]: PF(tube('canx',[f@Vector((x,.1698,z)) for x,z in X],.0095,M['grey'],10,.02,flat=.42))
    PF(can,pr(f,rrect(.110,.075,.012),.168,.1735,'grey',.003,2),weld('canseam',[f@Vector((a,.090,b)) for a,b in rrect(.4665,.3425,.045,7)],.005,M['grey'],9,True,.003))
    for z in(-.055,0,.055): PF(tube('canhandle',[f@Vector((x,.090+z*.75,-.171-y)) for x,y in((-.095,-.004),(-.088,.022),(-.070,.032),(.010,.032),(.030,.022),(.037,-.004))],.0085,M['grey'],12,.012))
    PF(lat(f@Vector((.135,.090,-.168)),f.to_3x3()@Vector((0,0,-1)),[(0,.034),(.018,.034),(.022,.031),(.024,.036),(.036,.036),(.040,.031),(.040,0)],'grey',30,'canlid'),bx(f,(.105,.090,-.205),(.070,.030,.008),'grey',.002),cyl(f@Vector((.170,.070,-.190)),f.to_3x3()@Vector((0,1,0)),.004,.040,'bare'))
    # ---- tall guard with wire mesh, rear left: lens-shaped plan, sheet outside, mesh bulging toward the hub, top leaning to the rear
    h0,h1=-.635,.018;sh=lambda w: ((w-h0)/.65*-.045,(w-h0)/.65*-.165)
    out=[(.700*sin(rad(a)),-.700*cos(rad(a))) for a in np.linspace(51.5,31.5,13)];inn=[(p.x,p.y) for p in smooth_path([Vector((*q,0)) for q in(out[-1],(.350,-.545),(.366,-.474),(.408,-.430),(.462,-.402),(.500,-.378),(.522,-.352))],.012)]
    def R(q,w,off=0): s=sh(w);return P(q[0]+s[0],q[1]+s[1],w)
    ws=[h0,-.42,-.20,h1];o_=lambda k:[(x*k,y*k) for x,y in out]
    bm=bmesh.new();A=[[bm.verts.new(R(q,w)) for q in out] for w in ws];B=[[bm.verts.new(R(q,w)) for q in o_(1.0034)] for w in ws]
    for i in range(3):
        for j in range(len(out)-1): bm.faces.new((A[i][j],A[i][j+1],A[i+1][j+1],A[i+1][j]));bm.faces.new((B[i][j+1],B[i][j],B[i+1][j],B[i+1][j+1]))
        for j in(0,-1): bm.faces.new((A[i][j],B[i][j],B[i+1][j],A[i+1][j]))
    for i in(0,-1):
        for j in range(len(out)-1): bm.faces.new((A[i][j],A[i][j+1],B[i][j+1],B[i][j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('guardsheet',bm,M['grey']);_sm(o,40);PF(o)
    ring_=out[:-1]+inn+[(.520,-.400)]                      # front end open, shelves cut back a little
    for w in(h0+.003,h0+.205,h0+.400,h1-.003): PF(slab('shelf',[R(q,w) for q in ring_],.0018,M['grey'],.0005))
    for w,h in((h0+.007,.014),(h0+.205,.011),(h0+.400,.011),(h1-.008,.016)): PF(ribbon([R(q,w) for q in inn],UP,h,.003,'grey',False,n='frame'))
    X_=(R(out[0],h1)-R(out[0],h0)).normalized()
    for q,ww in((inn[1],.014),(inn[-1],.022),(out[0],.016)): PF(ribbon([R(q,h0),R(q,h1)],(Vector((q[0]-.44,-(q[1]+.49),0))).cross(UP),ww,.003,'grey',False,n='frame'))
    for w in(h0+.004,h1-.004): PF(ribbon([R(inn[-1],w),R((.536,-.392),w),R(out[0],w)],UP,.014,.003,'grey',False,n='frame'))
    nn=len(inn)
    for i in range(1,4*(nn-1)-1):
        k=i/4;j=int(k);q=[inn[j][c]+(inn[j+1][c]-inn[j][c])*(k-j) for c in(0,1)]
        if i%2: PF(tube('mesh',[R(q,w) for w in(h0+.008,h1-.012)],.0008,M['bare'],4,smooth=False))
    for w in np.arange(h0+.014,h1-.016,.0070): PF(tube('mesh',[R(q,w) for q in inn],.0008,M['bare'],4,smooth=False))
    for q in(out[1],out[-2]):
        d=D(q[0],q[1],0).normalized();b=R((q[0]*.985,q[1]*.985),h0+.05);g=P(q[0]*.985,q[1]*.985,WF0+.0045)
        PF(ribbon([b,R((q[0]*.985,q[1]*.985),h0),g,g-d*.034],d.cross(UP),.028,.0035,'grey',False),hb(g-d*.022+UP*.0015,UP,'grey',.007))
    PF([ss(R((q[0]*1.0036,q[1]*1.0036),w),D(q[0],q[1],0).normalized(),'grey',.0045,.0025,w*30) for q in(out[1],out[-2]) for w in(h0+.03,h0+.205,h0+.40,h1-.03)])
def bucklestrap(p,f):
    Z=f.to_3x3()@Vector((0,0,1));X=f.to_3x3()@Vector((1,0,0));Y=f.to_3x3()@Vector((0,1,0));q=lambda x,z,y=0:p+X*x+Z*z+Y*y
    return [tube('buckle',[q(-.013,-.019,.001),q(.013,-.019,.001),q(.013,.019,.001),q(-.013,.019,.001)],.0021,M['bare'],8,.004,True),tube('tongue',[q(-.013,0,.002),q(.0,.0,.0045),q(.015,0,.002)],.0016,M['bare'],8),ribbon([q(.012,0,.001),q(.05,.001,.0016),q(.09,.002,.0012)],Z,.026,.0014,'canvas')]
# =============================================================== commander: traverse gearbox, auxiliary handwheel, azimuth drive
GB=(.839,-.134);GA=math.degrees(math.atan2(.839,.134))      # gearbox axis, 80.9 deg from straight back
def gq(t,r,w):
    """gearbox coordinates: t along the ring toward the front, r from the turret axis, w up"""
    a=rad(GA);return P(r*sin(a)+t*cos(a),-r*cos(a)+t*sin(a),w)
def gearbox():
    er=(gq(0,1,0)-gq(0,0,0));et=(gq(1,0,0)-gq(0,0,0));c=lambda w:gq(0,.850,w);K='black'
    T(lat(c(0),UP,[(.146,0),(.146,.122),(.150,.1275),(.156,.130),(.306,.130),(.310,.1325),(.3175,.1335),(.3175,0)],K,96,'gbbody',28))
    T(lat(c(0),UP,[(.066,.050),(.068,.058),(.074,.062),(.146,.1235),(.1465,0),(.066,0)],K,72,'gbcone',40),lat(c(0),UP,[(-.112,0),(-.112,.066),(-.108,.0725),(.030,.0745),(.034,.071),(.036,.056),(.070,.054),(.070,0)],K,64,'pinionguard',40))
    for i in range(8): a=rad(22.5+45*i);d=er*cos(a)+et*sin(a);T(slab('rib',[c(.0)+d*.052+UP*.040,c(0)+d*.0725+UP*.036,c(0)+d*.126+UP*.146,c(0)+d*.085+UP*.146],.006,M[K],.0015))
    # pinion behind the guard, meshing with the toothed ring
    n=14;bm=bmesh.new();A=[];B=[]
    for k in range(n):
        for f_,r in((0,.0610),(.22,.0610),(.38,.0765),(.62,.0765),(.80,.0610)): t=2*pi*(k+f_)/n;v=er*cos(t)*r+et*sin(t)*r;A.append(bm.verts.new(c(-.050)+v));B.append(bm.verts.new(c(.008)+v))
    bm.faces.new(A);bm.faces.new(B)
    for i in range(len(A)): j=(i+1)%len(A);bm.faces.new((A[i],A[j],B[j],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('pinion',bm,M['bare']);_bevel(o,.0010,1,40);_sm(o,30);T(o)
    # lid: scalloped rim with six lugs, dished top, raised cast lettering, off-centre boss with cap
    f=frame(c(.3172),UP,et);s=1 if (f.to_3x3()@Vector((1,0,0))).dot(er)>0 else -1;lug=[15,75,135,195,255,315];poly=[]
    for k in range(180):
        t=2*k;r=.1365
        for l in lug: q=abs((t-l+180)%360-180);r=max(r,.1365+.0145*(max(0,1-(q/7.5)**2))**.6 if q<7.5 else 0)
        poly.append((s*r*cos(rad(t)),r*sin(rad(t))))
    T(pr(f,poly,0,.0135,K,.003,3,'gblid'),lat(c(.3305),UP,[(-.002,0),(-.002,.129),(.0015,.127),(.006,.115),(.014,.070),(.0165,.052),(.0165,0)],K,96,'gbdome',60))
    for l in lug: T(hb(c(.3303)+(er*cos(rad(l))+et*sin(rad(l)))*.1395,UP,K,.0125,True,.009,l))
    b=c(0)+et*-.012+er*-.018
    T(lat(b,UP,[(.340,.0605),(.352,.0575),(.360,.0555),(.363,.0525),(.363,.0465),(.3605,.0455),(.3605,.0375),(.366,.0365),(.3675,.034),(.3675,0),(.340,0)],K,64,'gbboss',40),[ss(b+(er*cos(rad(q))+et*sin(rad(q)))*.0505+UP*.3630,UP,K,.0042,.0022,q) for q in(20,110,200,290)])
    # raised foundry letters round the inner side: strokes only, the wording is not readable on any photo
    rng=np.random.default_rng(4)
    for k in range(13):
        a=rad(118+k*6.8);d=er*cos(a)+et*sin(a);tg=UP.cross(d);p=c(.3385)+d*.103
        for _ in range(2):
            x,y=rng.uniform(-.0025,.0025),rng.uniform(-.003,.003);v=[(0,1),(1,0),(.7,.7),(.7,-.7)][rng.integers(4)];e=(d*v[0]+tg*v[1])*.0042;q=p+d*y+tg*x;T(tube('letter',[q-e,q+e],.0010,M[K],6,smooth=False))
    # flanged base plate on the ring with six bolts and two webs
    pts=[gq(t,r,.1455) for t,r in((-.172,.938),(-.176,1.040),(-.150,1.072),(.150,1.072),(.176,1.046),(.176,.938),(.110,.912),(-.110,.912))];T(slab('gbplate',pts,.0155,M[K],.003))
    for t,r in((-.140,1.045),(-.140,.962),(.140,1.045),(.140,.962),(-.046,1.046),(.046,1.046)): T(hb(gq(t,r,.1452),UP,K,.018,True,.013,t*30))
    for t in(-.085,.085): T(slab('gbweb',[gq(t*.62,.940,.300),gq(t*1.12,1.060,.150),gq(t*1.12,1.060,.143),gq(t*.6,.930,.143)],.009,M[K],.002))
    # upper worm: horizontal tube on the wall side, coupling and shaft to the gunner's wheel
    y,w=.905,.272;T(lat(gq(-.128,y,w),et,[(0,0),(0,.034),(.004,.037),(.020,.037),(.024,.033),(.205,.033),(.210,.038),(.226,.040),(.230,.037),(.230,.026),(.244,.024),(.247,.020),(.247,0)],K,40,'upperworm',40),bx(frame(gq(.085,.900,.262),et),(0,0,0),(.082,.090,.080),K,.010,3))
    T([hb(gq(.1005,y+.029*cos(q),w+.029*sin(q)),et,K,.007,False,None,q) for q in np.arange(.4,6,pi/2)])
    a=gq(.118,y,w);e=P(.866,.594,.2885);d=(e-a).normalized();T(ujoint(a,et,d,.016,K));L=(e-a).length
    T(lat(a+d*.050,d,[(0,0),(0,.0165),(.003,.0185),(.180,.0185),(.183,.0165),(.183,.0125),(L-.110,.0125),(L-.110,0)],K,24,'traverseshaft'),ujoint(e-d*.056,d,D(0,1,0),.0155,K))
    # lower worm: thick tube on the front with a square flange to the domed bevel box
    y0=.955;t0=.128;w=.176;dirn=-er;p=gq(t0,y0,w);L=.955-.768
    T(lat(p,dirn,[(0,0),(0,.044),(.004,.049),(L-.010,.049),(L,.053),(L,0)],K,48,'lowerworm',40));f=frame(p+dirn*L,dirn);T(bx(f,(0,.006,0),(.118,.013,.112),K,.005,3),bx(f,(0,.0195,0),(.114,.012,.108),K,.005,3),[hb(f@Vector((x,.0255,z)),dirn,K,.011,True,None,x*90) for x in(-.044,.044) for z in(-.041,.041)])
    q=P(BEV[0],BEV[1],BEV[2]);T(tube('bevneck',[p+dirn*(L+.02),q],.045,M[K],36,smooth=False))
    T(lat(P(BEV[0],BEV[1],0),UP,[(BEV[2]-.080,0),(BEV[2]-.080,.058),(BEV[2]-.076,.062),(BEV[2]-.066,.064),(BEV[2]-.060,.078),(BEV[2]-.046,.080),(BEV[2]-.043,.077),(BEV[2]-.040,.0705),(BEV[2]+.006,.0705),(BEV[2]+.030,.068),(BEV[2]+.048,.060),(BEV[2]+.060,.049),(BEV[2]+.066,.0425),(BEV[2]+.074,.0415),(BEV[2]+.080,.041),(BEV[2]+.083,.038),(BEV[2]+.083,0)],K,64,'beveldome',40))
    T([ss(P(BEV[0]+.034*cos(q),BEV[1]+.034*sin(q),BEV[2]+.083),UP,'bare',.0036,.0018,q) for q in np.arange(.5,6.5,pi/2)],[hb(P(BEV[0]+.072*cos(q),BEV[1]+.072*sin(q),BEV[2]-.0605),-UP,K,.007,False,None,q) for q in np.arange(.2,6.3,pi/3)])
    for q in np.linspace(-2.6,-.6,13): T(lat(P(BEV[0]+.0793*cos(q),BEV[1]+.0793*sin(q),BEV[2]-.053),D(cos(q),sin(q),0),[(-.002,.0035),(.0012,.0028),(.0016,0),(-.002,0)],'bare',8,'pry'))
    f=frame(P(BEV[0]-.066,BEV[1]-.012,BEV[2]+.012),D(-1,.1,0));T(ribbon([f@Vector((-.024,-.004,0)),f@Vector((-.024,.050,0)),f@Vector((.024,.050,0)),f@Vector((.024,-.004,0))],f.to_3x3()@Vector((0,0,1)),.016,.0035,'bare',False,n='guardloop'))
    # ---- bearing block, chain cowl and handwheel facing the commander
    wc=gq(-.208,.862,.405);nr=-et                                       # wheel faces the rear
    f=frame(gq(-.075,.862,.3325),UP,et);T(bx(f,(0,.012,0),(.150,.026,.070),K,.004,3),bx(f,(0,.058,-.012),(.086,.092,.092),K,.006,3));sd=1 if (f.to_3x3()@Vector((1,0,0))).dot(er)>0 else -1
    T([hb(f@Vector((x*sd,.0245,z)),UP,K,.013,True,None,z) for x in(-.060,) for z in(-.022,.022)],bx(f,(sd*-.060,.012,.0),(.040,.022,.098),K,.005,3))
    g=frame(gq(-.120,.862,.408),nr);T(bx(frame(gq(-.080,.862,.4365),UP,et),(0,.001,.005),(.026,.003,.044),'black',.001),bx(frame(gq(-.080,.862,.4365),UP,et),(0,.0012,.005),(.038,.002,.056),K,.001))
    # cowl: long oval round both chain wheels
    s=1 if (g.to_3x3()@Vector((1,0,0))).dot(er)>0 else -1;ov=[];A=Vector((0,0));B=Vector((s*.118,-.112));R1,R2=.046,.040;d=(B-A);L=d.length;d.normalize();n=Vector((-d.y,d.x))
    for i in range(17): q=pi/2+pi*i/16;p=A+(d*cos(q)+n*sin(q))*R1;ov.append((p.x,p.y))
    for i in range(17): q=-pi/2+pi*i/16;p=B+(d*cos(q)+n*sin(q))*R2;ov.append((p.x,p.y))
    T(pr(g,ov,.004,.040,K,.004,3,'chaincowl'),[ss(g@Vector((x,.040,z)),nr,K,.0045,.0024,x*99) for x,z in((s*-.032,.018),(s*.030,.026),(s*.060,-.090),(s*.144,-.130),(s*.078,-.035))])
    T(lat(gq(-.150,.862,.405),nr,[(0,.0),(0,.034),(.006,.036),(.016,.034),(.020,.026),(.030,.024),(.034,.0),],K,40,'wheelneck',50),lathe('nut',[(0,0),(0,.026),(.012,.026),(.012,0)],gq(-.170,.862,.405),nr,M['bare'],6,20))
    T(handwheel(wc,nr,.1115,.0135,K,4,.030,-.016,.35,hubh=.040),hb(wc+nr*.004,nr,'bare',.013))
    h=wc-er*.093+UP*.062;T(cyl(h+nr*.004,nr,.0085,.030,'bare'),lat(h+nr*.018,nr,[(0,0),(0,.0120),(.002,.0130),(.020,.0126),(.022,.0115),(.022,0)],K,24,'collar3',40),lat(h+nr*.0395,nr,[(0,0),(0,.0100),(.002,.0108),(.020,.0116),(.040,.0120),(.054,.0112),(.060,.0085),(.062,.0045),(.0622,0)],'gripwood',28,'grip',60))
def ujoint(p,a,b,r,mat):
    """universal joint: two forks and a cross; p = start, a = incoming, b = outgoing direction"""
    a=Vector(a).normalized();b=Vector(b).normalized();c=Vector(p)+a*r*1.5;u=a.orthogonal().normalized();v=b.cross(u).normalized();o=[lat(p,a,[(-.004,0),(-.004,r),(r*.6,r),(r*.7,r*.9),(r*.7,0)],mat,20,'uj'),lat(c+b*r*.8,b,[(0,0),(0,r*.9),(r*.1,r),(r*.9,r),(r*.9,0)],mat,20,'uj')]
    for s in(-1,1): o+=[boxo('ujf',frame(c-a*r*.35+u*s*r*.72,u,a),(r*1.0,r*.42,r*1.9),M[mat],.0012),boxo('ujf',frame(c+b*r*.35+v*s*r*.72,v,b),(r*1.0,r*.42,r*1.9),M[mat],.0012)]
    return o+[cyl(c-u*r*1.06,u,r*.36,r*2.12,'bare',.0005,12),cyl(c-v*r*1.06,v,r*.36,r*2.12,'bare',.0005,12)]
def azimuth():
    a=56.4;er=-inw(a);et=UP.cross(er);c1=pol(a,1.008,0);c0=pol(a,.883,0);d=.125
    def egg(R1,R2):
        q=math.asin((R1-R2)/d);o=[]
        for i in range(25): t=-(pi/2-q)+(pi-2*q)*i/24;t=-(pi/2+q*-1)+(pi-2*q*1)*i/24*1.0;o.append((c1-c0,t))
        out=[]
        for i in range(21): t=(-(pi/2+0))+pi*i/20;out.append((d+R1*cos(t),R1*sin(t)))
        for i in range(15): t=pi/2+pi*i/14;out.append((R2*cos(t),R2*sin(t)))
        return out
    f=frame(pol(a,.883,.1315),UP,et);s=1 if (f.to_3x3()@Vector((1,0,0))).dot(er)>0 else -1;m=lambda L:[(s*x,y) for x,y in L]
    T(pr(f,m(egg(.0575,.043)),0,.010,'black',.002,2,'azbase'),pr(f,m(egg(.0545,.040)),.009,.047,'black',.0015,2,'azbox'),pr(f,m(egg(.0565,.042)),.0465,.050,'black',.0015,2,'azlid'))
    T([hb(f@Vector((s*x,.050,y)),UP,'black',.007,False,.004,x*70) for x,y in((.004,.024),(.004,-.024),(.060,.034),(.060,-.034))])
    hp=[(.062*cos(t),.062*sin(t)) for t in np.linspace(pi/2,3*pi/2,20)]+[(.050,-.062),(.050,.062)];T(pr(frame(pol(a,.883,.060),UP,et),[(s*x,y) for x,y in hp],0,.0035,'ivory',.001,2,'pinioncover'),pr(frame(pol(a,.883,.0465),UP,et),[(s*x,y) for x,y in hp[:20]]+[(s*.058*cos(t),.058*sin(t)) for t in np.linspace(3*pi/2,pi/2,20)],0,.0145,'ivory',.0008,2,'pinionlip'),[ss(pol(a,.883,.0634)+er*.030+et*q_,UP,'ivory',.0055,.003,q_*90) for q_ in(-.048,.048)])
    # pinion shaft down to the toothed ring
    T(lat(pol(a,.883,0),UP,[(-.052,0),(-.052,.012),(-.050,.0135),(.110,.0135),(.112,.020),(.132,.021),(.132,0)],'black',24,'azshaft'),cyl(pol(a,.8695,.070),inw(a),.005,.004,'black',.001,12))
    n=11;bm=bmesh.new();A=[];B=[]
    for k in range(n):
        for f_,r in((0,.0270),(.22,.0270),(.38,.0405),(.62,.0405),(.80,.0270)): t=2*pi*(k+f_+.5)/n+rad(a);v=D(sin(t)*r,-cos(t)*r,0);A.append(bm.verts.new(pol(a,.883,-.046)+v));B.append(bm.verts.new(pol(a,.883,-.018)+v))
    bm.faces.new(A);bm.faces.new(B)
    for i in range(len(A)): j=(i+1)%len(A);bm.faces.new((A[i],A[j],B[j],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('pinion',bm,M['bare']);_bevel(o,.0010,1,40);_sm(o,30);T(o)
    # jointed shaft up to the front of the cupola
    p=pol(a,1.008,.1825);b=P(.8515,-.5840,.752);d_=(b-p-UP*.045).normalized();T(lat(p-UP*.003,UP,[(0,.022),(.004,.020),(.006,.014),(.022,.014),(.022,0),(0,0)],'black',24,'azgland'),ujoint(p+UP*.018,UP,d_,.0125,'black'));q=p+UP*.045;L=(b-q).length
    T(lat(q+d_*.012,d_,[(0,0),(0,.0125),(.003,.0140),(.150,.0140),(.153,.0095),(L-.030,.0095),(L-.030,0)],'black',20,'azrod'),ujoint(b-d_*.024,d_,UP,.0115,'black'),cyl(b+UP*.012,UP,.0075,.030,'black'))
def coaming():
    """curved ivory sheet standing on the ring behind the commander, high at the seat, low at the gearbox"""
    h=lambda a: .130+(.185 if a<44 else .185-.075*min(1,(a-44)/20))*(min(1,(1-((a-68.5)/3.0)**2)**.5) if 68.5<a<71.5 else (1 if a<=68.5 else .02))
    r=.944;T(arcsheet(22.5,71.45,r,.1285,h,.0024,'ivory','coaming',.8));T(tube('coamedge',[pol(a,r+.0012,h(a)) for a in np.linspace(22.5,70.8,60)],.0021,M['ivory'],8,smooth=False))
    for a in(26,40,52.5,64): f=WF(a,r-.0012,0);T(bx(f,(0,.009,.1355),(.030,.022,.0035),'ivory',.0008),bx(f,(0,-.0004,.150),(.030,.0035,.030),'ivory',.0008),ss(f@Vector((0,.012,.137)),UP,'ivory',.0055,.003,a),[rv(f@Vector((x,.0012,.156)),inw(a),'ivory',.003) for x in(-.008,.008)])
    # "Fernglas" box: open-topped, front cut away
    a=65;f=WF(a,.941,.1305);w,h_,d=.130,.090,.035;t=.0016
    T(bx(f,(0,.001,h_/2),(w,t,h_),'ivory',.0005),bx(f,(0,d/2,.001),(w,d,t),'ivory',.0005),*[bx(f,(s*(w/2-t/2),d/2,h_/2),(t,d,h_),'ivory',.0005) for s in(-1,1)],pr(f,[(-w/2,0),(w/2,0),(w/2,h_),(.045,h_),(.036,.058),(-.036,.058),(-.045,h_),(-w/2,h_)][::1],d-t,d,'ivory',.0005),ink(f@Matrix.Translation((0,d,.026)),'Fernglas',.026,width=.092))
def comseat():
    x,v,w=S.SEAT_COMMANDER;w=.150                                     # cushion top; 03/24 and the published pivot height both ask for more than spec.py's .094
    vc=-.740;K='black';top=.520
    pts=[P(a,b,.1425) for a,b in((.430,-.700),(.430,-.960),(.550,-.930),(.550,-.700))];T(slab('complate',pts,.0125,M[K],.002),[hb(P(a,b,.1425),UP,K,.0145,True,None,a*50) for a,b in((.450,-.730),(.450,-.930),(.530,-.905),(.530,-.735))])
    T(cyl(P(x,vc,.055),UP,.021,.420,K,.002),slab('comweb',[P(x+.004,vc-.010,.142),P(x+.004,vc-.010,.500),P(x+.004,-.830,.500),P(x+.004,-.835,.240),P(x+.004,-.850,.195),P(x+.004,-.885,.165),P(x+.004,-.930,.148),P(x+.004,-.930,.142)],.008,M[K],.0015))
    def block(cw,big):
        """hinge block with side plates, pin, torsion spring"""
        f=frame(P(x,vc+.012,cw),D(0,1,0));o=[bx(f,(s*.036,.020,0),(.007,.092,.074),K,.003,3) for s in(-1,1)]+[bx(f,(0,-.018,0),(.070,.012,.070),K,.002)]
        pv=P(x,-.648 if not big else -.700,cw);X=D(1,0,0);o+=[cyl(pv-X*.052,X,.009,.104,'bare'),spring(pv-X*.026,pv+X*.026,.0145,.0024,9,'bare')]+list(flat([hb(pv+X*s*.050,X*s,K,.013,True) for s in(-1,1)]))+list(flat([hb(f@Vector((s*.0395,y,z)),X*(s if (f.to_3x3()@Vector((1,0,0))).x>0 else -s),K,.0075,False) for s in(-1,1) for y,z in((-.012,.024),(-.012,-.024),(.028,.024))]));return o
    T(block(.105,False),block(.473,True),bx(frame(P(x,-.695,.105),D(0,1,0)),(0,0,0),(.066,.090,.060),K,.004))
    # upper box around the column head, release lever with black rubber grip toward the gun
    T(bx(frame(P(x,-.775,.470),UP,D(0,1,0)),(0,0,0),(.086,.060,.100),'grey',.003,3),[bx(frame(P(x+s*.047,-.770,.482),UP,D(0,1,0)),(0,0,0),(.007,.092,.128),K,.002) for s in(-1,1)],bx(frame(P(x,-.830,.482),UP,D(0,1,0)),(0,0,0),(.096,.092,.007),K,.002),[cyl(P(x-.053,-.775+b,.512),D(1,0,0),.0055,.106,K) for b in(-.040,.030)],[spring(P(x+s*.036,-.812,.5145),P(x+s*.036,-.748,.5145),.0065,.0016,10,'black') for s in(-1,1)],[hb(P(x+s*.0502,-.775+b,.500),D(s,0,0),K,.008,False,None,b*99) for s in(-1,1) for b in(-.034,.024)])
    a=P(x-.045,-.735,.498);T(tube('release',[a+D(.04,0,0),a,a+D(-.030,.010,-.004),a+D(-.052,.034,-.012)],.0065,M[K],12),lat(a+D(-.046,.028,-.010),D(-.86,.42,-.16),[(0,0),(0,.0125),(.004,.0155),(.050,.0170),(.082,.0170),(.094,.0135),(.099,.006),(.100,0)],'black',24,'rubbergrip',60))
    # lower pad on its pan with support arm, straight edge in front
    tl=rad(3);up=D(0,-sin(tl),cos(tl));fw=D(0,cos(tl),sin(tl));k=1.0;poly=[(a*1.0,b*1.0) for a,b in dpoly(1.0)]
    F_=frame(P(x,-.4765,w-.058),up,fw);T(seatpan(F_,1.006,1.0,.048,'seatleather',comcrease(x,-.4765),.014,.045,.12));f=frame(P(x,-.56,w-.060),D(1,0,0))
    for s in(-1,1): T(ribbon([P(x+s*.030,-.665,.104),P(x+s*.030,-.630,.090),P(x+s*.030,-.540,w-.074),P(x+s*.030,-.470,w-.066),P(x+s*.030,-.360,w-.063)],D(1,0,0),.026,.006,K,True,.01,'padarm'))
    # upper pad, hanging as a back rest: rounded triangle, wide at the hinge
    tri=[(-.098,.112),(0,.115),(.098,.112),(.116,.090),(.114,.056),(.088,-.022),(.060,-.088),(.032,-.112),(0,-.117),(-.032,-.112),(-.060,-.088),(-.088,-.022),(-.114,.056),(-.116,.090)]
    po=[(p.x,p.y) for p in smooth_path([Vector((a,b,0)) for a,b in tri],.018,True)];an=UPA;dn=D(0,cos(an),-sin(an)).normalized();n=D(0,sin(an),cos(an)).normalized();c=P(x,-.700,.470)+dn*.126
    F_=frame(c,n,-dn);T(pr(F_,po,-.003,0,K,.0008),tube('panrim',[F_@Vector((a,.004,b)) for a,b in po],.0032,M[K],8,.02,True),cushion(F_@Matrix.Translation((0,-.0004,0)),[(a*.975,b*.975) for a,b in po],.044,'seatleather',.10,crease=.0004,seed=4))
    for s in(-1,1): T(ribbon([P(x+s*.030,-.700,.473),c-dn*.110-n*.006+X0(s),c-dn*.060-n*.0045+X0(s),c+dn*.030-n*.0045+X0(s)],D(1,0,0),.026,.006,K,True,.01,'padarm'))
UPA=rad(60)
def X0(s): return D(.030*s,0,0)
def shield():
    """black flash shield below the left roof beam, measured in 03/05, 03/07 and 03/24 (it had not been fitted when 03/18 was taken): stiff sheet with one sharp fold at w .576, a panel of
    the rear lower half pressed out toward the commander with a mitred corner, two battens with staples on the commander's side, a glued join, pale cut edge.  The photos put the fold at x .26;
    it stands 5 cm further out here because the recoil guard sweeps through x .30 when the gun is depressed to 8 deg."""
    x0=.2400;V0,V1=-.605,-.010;fold=.576;vo,vi,wo,wi,dp=-.308,-.343,.506,.474,.0150;K='shieldblack'
    low=lambda v: float(np.interp(v,[-.605,-.56,-.49,-.40,-.30,-.20,-.09,-.045,-.010],[.180,.176,.190,.198,.206,.204,.212,.232,.300]))+.0045*noise.noise(Vector((v*17,2,3)))+.0020*noise.noise(Vector((v*48,5,3)))
    prof=[(-.722,.000),(-.713,.012),(-.690,.040),(-.665,.0712),(-fold-.0012,.0880),(-fold,.0884),(-fold+.0012,.0881),(-.506,.0840),(-.300,.0750),(-.05,.0725)]
    def X_(v,w):
        x=x0+float(np.interp(-w,[p[0] for p in prof],[p[1] for p in prof]))-.008*min(1,max(0,(-.40-v)/.20))*min(1,max(0,(.62-w)/.15))
        k=min(1,max(0,(vo-v)/(vo-vi)),max(0,(wo-w)/(wo-wi)));x+=dp*k*(1-.75*min(1,max(0,(.42-w)/.20)))
        x+=.0013*noise.noise(Vector((v*5,w*5,2)))+.0007*noise.noise(Vector((v*16,w*16,7)))+.00035*noise.noise(Vector((v*42,w*42,1)))
        for a,b,r,h in((-.36,.35,.07,.0035),(-.12,.40,.05,.0020),(-.50,.25,.07,-.004),(-.345,.548,.017,.0016),(-.385,.545,.020,-.0015),(-.425,.550,.018,.0016),(-.470,.546,.022,-.0014),(-.52,.552,.02,.0012),(-.075,.505,.05,.0015),(-.39,.215,.045,.006),(-.23,.24,.04,-.004)): d=((v-a)**2+(w-b)**2)/r/r;x+=h*(1-d)**2 if d<1 else 0
        return max(x,.3105+.0004*noise.noise(Vector((v*20,w*20,5)))) if w<.666 else x
    vs=sorted([*np.linspace(V0,vi,24)]+[*np.linspace(vi,vo,6)][1:]+[*np.linspace(vo,V1,25)][1:]);n=len(vs)-1;iv=[i for i,v in enumerate(vs) if vi-1e-6<=v<=vo+1e-6]
    wa=[.722,.713,.702,.690,.678,.665,.645,.620,.598,fold+.0012,fold,fold-.0012,.560,.542,.524]+[*np.linspace(wo,wi,6)]+[.455,.432,.408,.384,.360,.336];jw=[j for j,w in enumerate(wa) if wi-1e-6<=w<=wo+1e-6];nl=9;m=len(wa)+nl-1
    ws=lambda v: wa+[wa[-1]+(low(v)-wa[-1])*k/nl for k in range(1,nl+1)];bm=bmesh.new();A=[[P(X_(v,w),v,w) for w in ws(v)] for v in vs];B=[]
    for i in range(n+1):
        a=[]
        for j in range(m+1):
            nn=(A[min(n,i+1)][j]-A[max(0,i-1)][j]).cross(A[i][min(m,j+1)]-A[i][max(0,j-1)]).normalized();a.append(A[i][j]+(nn if nn.x>0 else -nn)*.0025)
        B.append(a)
    A=[[bm.verts.new(p) for p in r] for r in A];B=[[bm.verts.new(p) for p in r] for r in B]
    for i in range(n):
        for j in range(m):
            q=((i,j),(i+1,j),(i+1,j+1),(i,j+1));dg=i in iv[:-1] and j in jw[:-1] and iv[-1]-i-1==j-jw[0]                      # mitre of the pressed panel: split those quads along it
            for L_ in(A,B):
                if dg: bm.faces.new([L_[a][b] for a,b in(q[0],q[1],q[3])]);bm.faces.new([L_[a][b] for a,b in(q[1],q[2],q[3])])
                else: bm.faces.new([L_[a][b] for a,b in q])
        for j in(0,m): bm.faces.new((A[i][j],B[i][j],B[i+1][j],A[i+1][j]))
    for j in range(m):
        for i in(0,n): bm.faces.new((A[i][j],A[i][j+1],B[i][j+1],B[i][j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('shield',bm,M[K]);_sm(o,9);T(o)
    # battens on the commander's side, held by staples (03/07 in front, 03/24 behind)
    for vc,wd in((-.150,.033),(-.412,.036)):
        W_=[w for w in ws(vc) if w<.704 and w>low(vc)+.012];T(ribbon([P(X_(vc,w)+.0036,vc,w) for w in W_],D(0,1,0),wd,.0022,K,False,n='shieldbatten'))
        for w in(.50,.42,.33,.25): t=boxo('staple',frame(P(X_(vc,w)+.0050,vc-wd*.46,w),D(1,0,0)),(.0022,.0012,.0090),M['bare'],0);t['lo']=0;T(t)
    for v in(-.560,-.330,-.060): T(ribbon([P(x0-.0030,v,.752),P(x0-.0005,v,.730),P(X_(v,.712)-.0014,v,.712),P(X_(v,.690)-.0014,v,.690)],D(0,1,0),.034,.0030,K,False,n='shieldtab'),hb(P(x0+.0010,v,.742),D(1,0,0),K,.0085,True,None,v*9))
    pt=lambda v,w,o_=-.0002: P(X_(v,w)+o_,v,w)
    def line(q,r,mat,o_=-.0002): t=tube('scratch',[pt(*a,o_) for a in q],r,M[mat],5,.004);t['lo']=0;T(t)
    # glued join from the fold down to the corner of the panel, pale rubbed edges of the panel, pale cut edge all round
    line([(vo+.0010*sin(w*90),w) for w in np.linspace(fold-.002,wo,8)],.0008,'shieldedge');line([(vo-.001,w) for w in np.linspace(wo,.330,14)],.0006,'shieldedge');line([(vi,w) for w in np.linspace(wi,.345,12)],.0005,'shieldedge')
    e=tube('shieldedge',[P(X_(v,low(v))+.0014,v,low(v)-.0002) for i,v in enumerate(vs)]+[P(X_(V1,w)+.0014,V1+.0002,w) for w in ws(V1)[::-1][1:]],.0011,M['shieldedge'],5,.006);e['lo']=0;T(e)
    # V-shaped bare scratch at the front, 03/05, and fine scuffs
    for q in(((-.075,.497),(-.059,.479),(-.049,.472)),((-.023,.535),(-.032,.500),(-.049,.472)),((-.049,.472),(-.048,.458),(-.047,.447))): line(q,.0009,'shieldedge')
    rng=np.random.default_rng(4)
    for k in range(26):
        v,w,a,l=rng.uniform(-.58,-.05),rng.uniform(.34,.56),rng.uniform(-.5,.9)+(1.5 if k%4==0 else 0),rng.uniform(.008,.035);line([(v+l*t*cos(a),w+l*t*sin(a)+.0015*sin(t*3+k)) for t in(0,.5,1)],.0003,'shieldscuff',-.0001 if k%2 else .0026)
    # ivory sheet under the roof beam with its stepped lower edge, 03/05
    e=[(-.603,.670),(-.547,.668),(-.470,.665),(-.420,.655),(-.375,.640),(-.327,.6335),(-.200,.637),(-.020,.643),(.060,.652),(.090,.690)];o=slab('beamlip',[P(.2135,v,w) for v,w in[(-.603,.735)]+e+[(.090,.735)]],.0030,M['ivory'],.0006);grid(o,.03);wob(o,.0030,7,4,D(1,0,0));_sm(o,35);T(o,[rv(P(.2100,v,w),D(-1,0,0),'ivory',.0040) for v,w in((-.45,.688),(-.24,.660),(-.05,.668))])
# =============================================================== gunner: traverse wheel, clock, vision ports, tubes, lamps, circuit board
def travwheel():
    K='black';x,v=TRAV_C[:2];X0=.866;L=X0-x;c=lambda w:P(x,v,w)
    # fixed dish cover with rolled edge, boss and cap
    T(lat(c(0),UP,[(.2460,.1290),(.2450,.1375),(.2470,.1400),(.2505,.1405),(.2520,.1380),(.2565,.1340),(.2600,.1240),(.2660,.0620),(.2670,.0400),(.3220,.0400),(.3240,.0385),(.3245,.0365),(.3380,.0350),(.3410,.0325),(.3430,.0200),(.3435,0),(.3330,0),(.3330,.030),(.2620,.030),(.2575,.090),(.2556,.1240),(.2505,.1312)],K,96,'dish',32,True))
    T([ss(P(x+.0285*cos(q),v+.0285*sin(q),.3402),UP,'bare',.0035,.0018,q) for q in np.arange(.5,6.5,pi/2)],lat(c(.3425),UP,[(0,.012),(.0025,.011),(.003,0),(0,0)],'bare',20))
    for s in(-1,1): T(slab('dishweb',[P(x-.004,v+s*.036,.324),P(x-.004,v+s*.036,.262),P(x-.004,v+s*.118,.2575),P(x-.004,v+s*.112,.2615),P(x-.004,v+s*.050,.2690),P(x-.004,v+s*.043,.279)],.008,M[K],.0015))
    # horizontal arm: round tube of 66, cone to the box, end boss with a small flange
    a=P(x-.004,v,.2885);dr=D(1,0,0);T(lat(a,dr,[(0,0),(0,.0335),(L-.093,.0335),(L-.047,.0425),(L-.030,.0425),(L-.030,0)],K,40,'arm',40),bx(frame(P(x-.036,v,.2905),D(-1,0,0)),(0,.004,0),(.050,.016,.060),K,.004,3),[hb(P(x-.0475,v+p,.2905+q),D(-1,0,0),K,.007,False,.004) for p in(-.018,.018) for q in(-.022,.022)])
    # gear box: cube with flanged cover outward and to the commander
    f=frame(P(X0,v,.2885),D(0,-1,0));T(bx(f,(0,0,0),(.086,.118,.087),K,.005,3),bx(f,(0,.0610,0),(.070,.009,.070),K,.003),[hb(f@Vector((p,.0655,q)),D(0,-1,0),K,.010,True) for p in(-.024,.024) for q in(-.024,.024)],lat(f@Vector((0,.064,0)),D(0,-1,0),[(0,.0),(0,.020),(.012,.020),(.016,.017),(.030,.017),(.030,0)],K,28))
    T(bx(frame(P(X0+.043,v,.2885),dr),(0,.0035,0),(.116,.009,.094),K,.003),[ss(P(X0+.0512,v+p,.2885+q),dr,'bare',.0045,.0022,p*99) for p in(-.047,.047) for q in(-.036,.036)],bx(frame(P(X0-.01,v,.3315),UP),(0,.002,0),(.050,.006,.050),K,.002))
    T(lat(P(X0-.018,v+.022,.3305),UP,[(0,0),(0,.0095),(.004,.0095),(.006,.006),(.006,0)],K,16))
    # pedestal: plate with four bolts, cast web, arch toward the arm, ribs
    T(bx(frame(P(X0-.083,v+.012,.1285),UP),(0,.0045,0),(.160,.011,.114),K,.003),[hb(P(X0-.083+p,v+.012+q,.1385),UP,'bare' if (p>0)==(q>0) else K,.012,True,None,p*300) for p in(-.066,.066) for q in(-.044,.044)])
    f=frame(P(0,v,0),D(0,-1,0));s=1 if (f.to_3x3()@Vector((1,0,0))).dot(dr)>0 else -1;q=[(X0-.004,.134),(X0-.150,.134),(X0-.151,.205)]+[(X0-.151-.040*(1-cos(t)),.205+.034*sin(t)) for t in np.linspace(.2,pi/2,7)]+[(X0-.236,.246),(X0-.236,.272),(X0-.020,.272),(X0+.030,.258),(X0+.004,.240)]
    T(pr(f,[(s*a_,b_) for a_,b_ in q],-.022,.022,K,.004,3,'pedestal'),bx(frame(P(X0-.080,v,.209),D(0,-1,0)),(0,.0,0),(.008,.092,.150),K,.002),bx(frame(P(X0-.012,v,.193),D(0,-1,0)),(0,.0,0),(.008,.086,.122),K,.002))
    T([cyl(P(X0-.045,v-.0215,w),D(0,-1,0),.0065,.0025,K,.001,14) for w in(.205,.245)]);F_=frame(P(X0-.130,v-.0222,.253),D(0,-1,0));T(ink(F_,'021 B2766-1',.0145,K,off=.0002))
    # the wheel proper: shallow sheet disc with index holes, handle and clutch lever below
    A=lambda *o: add('traverse_wheel',*o)
    A(lat(c(0),UP,[(.2465,0),(.2465,.030),(.2500,.108),(.2515,.121),(.2495,.1225),(.2470,.108),(.2430,.030),(.2430,0)],K,72,'wheeldisc',32),lat(c(.2440),-UP,[(-.004,0),(-.004,.017),(.004,.017),(.008,.0125),(.016,.0125),(.017,.0115),(.017,0)],'bare',6,'hubnut',20),cyl(c(.236),-UP,.024,.004,K,.001,24))
    for k in range(24): q=2*pi*k/24;A(cyl(P(x+.1125*cos(q),v+.1125*sin(q),.2507),-UP,.0045,.0032,'bare',.0006,10))
    h=P(x+.095,v-.020,0);A(lat(h,-UP,[(-.2515,0),(-.2515,.0215),(-.2465,.0215),(-.2435,.0190),(-.2400,.0170),(-.2370,.0195),(-.2330,.0195),(-.2310,.0150),(-.1500,.0152),(-.1470,.0135),(-.1465,0)],'gripwood',32,'griphandle',40))
    u=D(.35,-.94,0).normalized();q=lambda s,w:h+u*s+UP*w;A(ribbon([q(.004,.1455),q(.018,.1440),q(.0225,.152),q(.030,.178),q(.036,.200),q(.044,.214),q(.050,.218)],u.cross(UP),.013,.0035,K,True,.006,'clutchlever'),cyl(q(.018,.1495)-u.cross(UP)*.011,u.cross(UP),.0032,.022,'bare'),bx(frame(q(.010,.150),u),(0,0,0),(.018,.018,.009),K,.002))
    # fixed shaft with collar and key from the wheel hub up into the dish
    T(cyl(c(.2400),UP,.0140,.0900,'bare'),lat(c(.2468),UP,[(0,.0135),(0,.0235),(.0015,.0245),(.0080,.0245),(.0095,.0235),(.0095,.0135)],K,32,'shaftcollar',30,True),bx(frame(c(.2590),UP),(.0145,0,0),(.0050,.0120,.0045),'bare',.0008))
def clock():
    """traverse clock beside the pedestal: ivory twelve-hour dial in a square black casting, driven from the box above"""
    n=D(-.62,-.78,.06).normalized();c=P(.780,.592,.2140);f=frame(c,n);K='black';w=.104
    T(pr(f,rrect(w,w,.020,5),-.034,.006,K,.004,3,'clockcase'),lat(c+n*.004,n,[(0,.040),(0,.0505),(.008,.0505),(.0105,.0485),(.0110,.0455),(.0080,.0445),(.0040,.0440),(.0040,.0400)],K,56,'bezel',30,True))
    T(cyl(c+n*.0035,n,.0445,.0030,'dial',.0004,56),[hb(f@Vector((a,.006,b)),n,K,.0065,False,.0035,a*300) for a in(-.0425,.0425) for b in(-.0425,.0425)])
    d=lambda t,r,h=.0068: f@Vector((-r*sin(t),h,r*cos(t)))
    for k in range(24):
        t=2*pi*k/24;L_=.0055 if k%2==0 else .0035;o=ribbon([d(t,.0310),d(t,.0310+L_)],n,.0004,.0013 if k%2==0 else .0008,'ink',False,n='tick');o['lo']=0;T(o)
        if k%2==0: T(ink(f@Matrix.Translation((-.0388*sin(t),.0066,.0388*cos(t))),str(k//2 or 12),.0085,off=.0002))
    o=lat(c+n*.0064,n,[(0,.0301),(0,.0308),(.0004,.0308),(.0004,.0301)],'ink',48,'dialring',30,True);o['lo']=0;T(o)
    t=rad(22);pt=[(-.0045,-.010),(-.0062,0),(-.0050,.006),(-.0012,.0285),(.0012,.0285),(.0050,.006),(.0062,0),(.0045,-.010)];T(pr(f@Matrix.Rotation(-t,4,'Y'),pt,.0082,.0100,K,.0005,2,'hand'),cyl(c+n*.007,n,.0065,.005,K,.0015,20),cyl(c+n*.0125,n,.0445,.0015,'glass',.0003,48))
    # worm housing on top, coupling and lever link to the gear box
    X=f.to_3x3()@Vector((1,0,0));Z=f.to_3x3()@Vector((0,0,1));p=c-n*.014+Z*.052;T(lat(p-X*.058,X,[(0,0),(0,.013),(.003,.0165),(.040,.018),(.108,.018),(.113,.015),(.113,0)],K,28,'worm',40),ss(p+X*.0555,X,'bare',.009,.002),bx(f,(0,-.030,-.058),(.070,.030,.020),K,.003))
    a=p-X*.060;b=P(.866,.612,.275);T(ujoint(a,-X,(b-a).normalized(),.0075,K),tube('clockrod',[a-X*.018,a-X*.026+UP*.012,(a+b)/2+D(.02,-.025,.0),b+D(0,-.012,-.012)],.0055,M[K],12),lat(b+D(0,-.030,-.014),D(0,1,0),[(0,0),(0,.011),(.022,.011),(.022,0)],K,20))
    T(bx(frame(P(.788,.612,.140),UP,D(-.62,-.78,0)),(0,0,0),(.076,.014,.060),K,.003),hb(P(.752,.602,.147),UP,'bare',.010),hb(P(.812,.575,.147),UP,'bare',.010))
def visionport(side):
    """direct vision block in the side wall, seen from inside; every size read in 03/06 (crop 0,120,170,260) with the solved camera: thick welded pad 145 x 232, round body 172, back plate, black
    face 190 x 92 with a window 115 x 52, short flap bar with two holes above, bar and hinge rod below, octagonal thumb wheels set back at 45 deg"""
    x,v,w=S.VISION_PORT_L if side>0 else S.VISION_PORT_R;v-=.042 if side>0 else 0;f=WS(x,v,w)@Matrix.Translation((0,-.008,0));R3=f.to_3x3();Y=R3@Vector((0,1,0));X=R3@Vector((1,0,0));K='black';at=lambda a,b,c:f@Vector((a,b,c))
    cz=-.0150;pc=.0130
    # pad: flame-cut plate, welded all round, corners uneven, saw cuts of the cutting torch along the upper edge
    pp=[(p.x,p.y) for p in smooth_path([Vector((pc+a+.0010*sin(i*2.1),cz+b+.0012*sin(i*1.3),0)) for i,(a,b) in enumerate(rrect(.150,.240,.020,4))],.009,True)];pad=pr(f,pp,-.012,.0245,'ivory',.0045,2,'pad');grid(pad,.022);wob(pad,.0016,26,3,Y);cut(pad,prism('c',[(-.050,-.052),(.062,-.052),(.062,.024),(-.050,.024)],-.03,.05,f,None));T(pad)
    wl=f@Matrix.Translation((-.042,0,.0085));o=lat(wl.translation,Y,[(-.010,0),(-.010,.090),(.0078,.0960),(.0092,.0900),(.0094,0)],'ivory',72,'portwall',20);cut(o,prism('c',[(-.066,-.052),(.066,-.052),(.066,.024),(-.066,.024)],-.02,.09,f,None));T(o)      # wall plate closing the round bore of the armour beside the pad
    T(fseam('padweld',[at(pc+(a-pc)*1.20,.0085,cz+(b-cz)*1.09) for a,b in pp]+[at(pc+(pp[0][0]-pc)*1.20,.0085,cz+(pp[0][1]-cz)*1.09)],[at(a,.0215,b) for a,b in pp]+[at(pp[0][0],.0215,pp[0][1])],lambda t:Y,.0050,M['ivory'],7,pitch=.0070,rip=.0024,step=.0028,n=6))
    rng=np.random.default_rng(5)
    for k in range(15): T(bx(f@Matrix.Translation((pc-.058+k*.0083+rng.uniform(-.001,.001),.0215,cz+.1115+rng.uniform(-.002,.002)))@Matrix.Rotation(rad(rng.uniform(-14,14)),4,'Y'),(0,0,0),(.0036,.0060,rng.uniform(.007,.012)),'ivory',.0012,1,'cutmark'))
    # round body with a flat rim, square back plate with a bolt in each corner
    o=lat(at(pc,0,cz),Y,[(.010,0),(.010,.084),(.0360,.086),(.0400,.0835),(.0410,.080),(.0410,0)],K,56,'portbody',40);cut(o,prism('c',[(-.066,-.052),(.066,-.052),(.066,.024),(-.066,.024)],-.02,.09,f,None));T(o)      # open to the slit in the armour
    bp=pr(f,[(p,q-.006) for p,q in rrect(.232,.122,.010,3)],.0385,.0480,K,.0030,2,'backplate');cut(bp,prism('c',[(-.066,-.052),(.066,-.052),(.066,.024),(-.066,.024)],0,.09,f,None));T(bp,[hb(at(q*.1000,.0480,z),Y,K,.0120,True,.0060,q+z*40) for q in(-1,1) for z in(.0390,-.0510)])
    # housing round the glass, open behind
    zt,zb,hw=.0105,-.0415,.0575;ft,fb,fw=.0325,-.0595,.0950
    for z0,z1 in((zt,ft-.001),(fb+.001,zb)): T(bx(f,(0,.0655,(z0+z1)/2),(fw*1.92,.0420,z1-z0),K,.0025,2))
    for q in(-1,1): T(bx(f,(q*(hw+.0165),.0655,(zt+zb)/2),(.0330,.0420,zt-zb+.002),K,.0020,2))
    T(bx(f,(0,.0600,(zt+zb)/2),(2*hw-.001,.0420,zt-zb-.001),'visglass',.0015))
    # face plate: ends slanted back, bevelled edge, bright frame of the block in the window
    fp=[(-.095,ft-.010),(-.085,ft),(.066,ft),(.097,ft-.017),(.097,fb+.010),(.087,fb),(-.085,fb),(-.095,fb+.010)];o=pr(f,fp[::-1],.0830,.0920,K,.0028,3,'faceplate');cut(o,prism('c',[(-hw,zb),(hw,zb),(hw,zt),(-hw,zt)],.05,.12,f,None));T(o)
    for z in(zt-.0016,zb+.0016): T(bx(f,(0,.0835,z),(2*hw-.0006,.0120,.0030),'alu',.0007))
    for q in(-1,1): T(bx(f,(q*(hw-.0019),.0835,(zt+zb)/2),(.0036,.0120,zt-zb-.0008),'alu',.0007))
    for q in(-1,1):                                          # slanted cheeks with the thumb wheels: flat octagon with hollowed sides, screw in a countersink
        d=(X*q*.72+Y*.69).normalized();c=at(q*.1185,.0660,cz);e=frame(c,d);o=pr(e,[(-.030,-.045),(.024,-.036),(.024,.036),(-.030,.045)] if q>0 else [(.030,-.045),(.030,.045),(-.024,.036),(-.024,-.036)],-.0240,.0030,K,.0040,3,'ear')
        T(o);n8=[]
        for k in range(8):
            for j,rr in((-1,.0322),(1,.0322),(2.5,.0300)): t=rad(22.5+45*k)+(j*rad(7.5) if j<2 else rad(22.5));n8.append((rr*cos(t),rr*sin(t)))
        W_=pr(e,n8,.0130,.0290,K,.0030,3,'thumbwheel');cut(W_,lathe('c',[(-.0060,0),(-.0060,.0068),(.0002,.0092),(.01,.0092),(.01,0)],c+d*.0290,d,None,24));T(cyl(c+d*.002,d,.0105,.0125,'bare',.0008,20),W_,lat(c+d*.0225,d,[(0,0),(0,.0066),(.0022,.0062),(.0030,.0045),(.0030,0)],'brass',20,'wheelscrew'),ss(c+d*.0250,d,'bare',.0040,.0014,.7+q))
    # flap bar above with its two holes and end screws, bar and hinge rod below
    T(bx(f,(-.0100,.1140,.0470),(.1440,.0320,.0235),K,.0022,2,'flapbar'),[lat(at(a,.1300,.0470),Y,[(0,0),(0,.0034),(.0008,.0034),(.0008,0)],'hose',12) for a in(-.046,.027)],[ss(at(q*.0720-.0100,.1140,.0470),X*q,'bare',.0055,.0020,q) for q in(-1,1)],bx(f,(-.0100,.0890,.0370),(.120,.0200,.0110),K,.0020),dome(at(-.018,.105,.0590),UP,.0060,.0026,K))
    T(bx(f,(.0080,.1020,-.0550),(.1230,.0220,.0180),K,.0020,2,'lowbar'),ss(at(.0700,.1020,-.0550),X,'bare',.0055,.0020,.4),cyl(at(-.0740,.0960,-.0715),X,.0052,.1480,K,.0010,14),[bx(f,(q*.0600,.0920,-.0680),(.0170,.0200,.0200),K,.0030) for q in(-1,1)],[cyl(at(-.0790 if q<0 else .0640,.0960,-.0715),X,.0085,.0130,K,.0015,16) for q in(-1,1)])
    F_=f@Matrix.Translation((.0775,.0922,-.0205));T(bx(F_,(0,.0004,0),(.0270,.0012,.0500),'red',.0003),bx(F_,(0,.0008,0),(.0226,.0012,.0456),'black',.0003))
    for mt_,fo,wd,sz,h in(('inkwhite',FONTB,.0190,.0520,.0016),('black',FONTR,.0148,.0500,.0019)): o=text('txt','8',F_@Matrix.Translation((0,h,0)),sz,M[mt_],.0004,fo,width=wd);o['lo']=0;T(o)      # white figure with a dark core
def visionL(): visionport(1)
def visionR(): visionport(-1)
def tubesAtem():
    """breathing-tube holders under the roof: two beside the gunner, one for the loader"""
    for i,(x,v0,v1) in enumerate(((.77,.318,.663),(.86,.318,.663),(-.5065,.324,.666))):
        r=.031;a=P(x,v0,roofw(v0)-r-.0135);b=P(x,v1,roofw(v1)-r-.010);d=(b-a).normalized();dn=-(UP-d*UP.dot(d)).normalized();T(lat(a,d,[(0,.0285),(0,.0305),(.0010,.031),(.338,.031),(.341,.0300),(.341,0),(.339,0),(.339,.0290),(.02,.0290),(.02,.0285)],'ivory',48,'atem',30))
        T(lat(a,-d,[(-.012,.0312),(-.012,.0332),(.0012,.0334),(.0032,.0322),(.0045,.0270),(.0052,0),(.0030,0),(.0030,.0300),(.0006,.0312)],'ivory',48,'atemlid',30))
        sd=d.cross(dn).normalized();h=frame(a-dn*.0355-d*.004,-d,-dn);T(hinge(h,.034,.0032,'ivory',3,.011,.0016),bx(frame(a+dn*.036-d*.001,dn,d),(0,0,0),(.012,.006,.016),'ivory',.001),cyl(a+dn*.0385-d*.012-sd*.009,sd,.0022,.018,'bare'))
        q=(dn+D(-1 if x>0 else 1,0,0)*.62).normalized();F_=frame(a+d*.170+q*.0312,q,q.cross(d)*(1 if x>0 else -1));T(ink(F_,'Atemschlauch',.028,width=.158,font=FONTB)) if x>0 else None
        for t in(.055,.285):                                # straps to the roof
            c=a+d*t;v_=(v0+(v1-v0)*t/.345);T(ribbon([c+sd*.050-dn*(-.0+.0) +UP*((roofw(v_)-.0012)-(c.z-S.TURRET_Z0)),c+sd*.034+UP*((roofw(v_)-.0012)-(c.z-S.TURRET_Z0)),c+sd*.0318-dn*.012,c+sd*.0318],d,.020,.0022,'ivory',False),ribbon([c-sd*.050+UP*((roofw(v_)-.0012)-(c.z-S.TURRET_Z0)),c-sd*.034+UP*((roofw(v_)-.0012)-(c.z-S.TURRET_Z0)),c-sd*.0318-dn*.012,c-sd*.0318],d,.020,.0022,'ivory',False),[ss(c+sd*s*.043+UP*((roofw(v_)-.0023)-(c.z-S.TURRET_Z0)),D(0,0,-1),'ivory',.0045,.0025,s) for s in(-1,1)])
    # bent rod across the rear ends, black tube loop below
    r_=lambda v:roofw(v)-.0065;T(tube('rodframe',[P(.908,.358,r_(.358)),P(.86,.356,r_(.356)),P(.77,.353,r_(.353)),P(.705,.351,r_(.351)),P(.688,.346,r_(.346)-.003),P(.679,.336,r_(.336)-.012),P(.675,.325,r_(.325)-.014),P(.672,.314,r_(.314)-.006),P(.671,.308,.7885)],.0052,M['ivory'],12),lat(P(.671,.308,.7900),-UP,[(-.002,0),(-.002,.0150),(.0025,.0150),(.0035,.0135),(.0035,0)],'ivory',24,'rodfoot'),lat(P(.908,.358,r_(.358)+.006),-UP,[(-.002,0),(-.002,.0130),(.010,.0120),(.012,.0100),(.012,0)],'ivory',24,'rodfoot'))
    T(tube('hoseloop',[P(.892,.435,.704),P(.902,.442,.680),P(.905,.465,.645),P(.899,.515,.618),P(.890,.565,.621),P(.881,.605,.645),P(.873,.630,.672),P(.862,.648,.690)],.0060,M['hose'],14))
def lamps():
    """roof lamps: loader's complete, commander's complete; the gunner's place has only the empty bracket and the loose wire, as in 131"""
    for x,v,ang,k_ in((-.622,.438,3,.76),(.697,.060,20,1)):
        n0=len(G['turret_in'])
        t=rad(roofang(v));f=rooff(x,v,(cos(rad(ang)),sin(rad(ang)),0));A=f.to_3x3()@Vector((0,0,1));Y=f.to_3x3()@Vector((0,1,0));X=f.to_3x3()@Vector((1,0,0));at=lambda a,b,c:f@Vector((a,b,c))
        T(bx(f,(0,.0028,0),(.030,.0045,.186),'ivory',.001),[weld('lampw',[at(-.013,.001,s*.0935),at(.013,.001,s*.0935)],.006,M['ivory'],4) for s in(-1,1)],[ss(at(0,.005,s*.082),Y,'ivory',.0055,.003,s) for s in(-1,1)])
        c=at(0,.0290,-.070);T(lat(c,A,[(0,0),(0,.0165),(.003,.0205),(.012,.0205),(.013,.0225),(.017,.0225),(.018,.0195),(.122,.0195),(.123,.0225),(.127,.0225),(.128,.0205),(.137,.0205),(.140,.0165),(.140,0)],'alu',36,'lamptube',30),[bx(f,(0,.0085,s*.058),(.018,.010,.014),'alu',.002) for s in(-1,1)])
        T(lat(at(0,.0295,-.050),A,[(0,.0190),(0,.0215),(.100,.0215),(.100,.0190)],'alu',36,'shade',30,True),bx(f,(0,.0480,0),(.022,.007,.074),'alu',.002),bx(f,(0,.0515,0),(.016,.0022,.066),'glass',.0006),[bx(f,(s*.0165,.040,z),(.0065,.012,.0022),'black',.0004) for s in(-1,1) for z in np.linspace(-.030,.030,7)],[ss(at(s*.0125,.0470,z),Y,'bare',.0028,.0014,z*200) for s in(0,) for z in(-.0415,.0415)])
        T(cyl(at(.0,.029,-.073),-A,.0085,.012,'black'),cyl(at(.018,.034,-.060),X,.0055,.010,'black'))
        if k_!=1:                                            # loader's lamp: smaller, dark holder with a chromed shutter, 01/18
            S_=f@Matrix.Diagonal((k_,k_,k_,1))@f.inverted()
            for o in G['turret_in'][n0:]:
                o.data.transform(S_)
                if o.data.materials[0]==M['alu'] and not o.name.startswith('shade'): o.data.materials[0]=M['black']
    # empty bracket of the gunner's lamp and the wire with a bare end
    f=rooff(.700,.500,(.95,-.31,0));at=lambda a,b,c:f@Vector((a,b,c));T(bx(f,(0,.0195,0),(.026,.0030,.150),'ivory',.0008),[bx(f,(0,.010,s*.073),(.026,.022,.0030),'ivory',.0008) for s in(-1,1)],[lat(at(0,.002,z),f.to_3x3()@Vector((0,1,0)),[(-.004,.0095),(.002,.0095),(.0035,.0060),(.0170,.0060),(.0170,0)],'ivory',16) for z in(-.040,.040)])
    rf=lambda v:roofw(v)-.0055;pts=[(.942,.335,.772),(.930,.365,.762),(.912,.405,.758),(.885,.440,rf(.44)-.002),(.850,.462,rf(.462)),(.790,.482,rf(.482)),(.742,.500,rf(.50)-.001),(.715,.515,rf(.515)-.004),(.690,.535,.708),(.655,.548,.694),(.622,.548,.700),(.602,.540,.722),(.604,.533,.738),(.616,.530,.7385)];T(cab('lampwire',[P(*p) for p in pts],.0032,M['yellowcable'],8),tube('wireend',[P(.614,.5305,.738),P(.626,.533,.7355),P(.638,.539,.7345)],.0013,M['wire'],6))
    T(clipc(P(.716,.515,roofw(.515)-.001),D(0,-sin(rad(9)),-cos(rad(9))),D(1,-.6,0).normalized(),.0045),[tube('stub',[P(.930+.006*i,.320,.776),P(.905+.004*i,.318+.012*i,.768-.004*i),P(.890-.006*i,.325+.016*i,.766-.007*i)],.0014,M['wire'],6) for i in range(3)],lat(P(.950,.325,.7905),-UP,[(0,0),(0,.034),(.004,.034),(.007,.030),(.0135,.029),(.0155,.026),(.016,0)],'ivory',32,'junction'),[ss(P(.950+.022*cos(q),.325+.022*sin(q),.7752),-UP,'bare',.0035,.0016,q) for q in(.4,.4+pi)])
def roofang(v): return S.TURRET_ROOF_BEND[1] if v>S.TURRET_ROOF_BEND[0] else 0
def handles():
    for a,b in(((.310,.112),(.340,0)),((.880,.037),(.820,-.065)),((-.800,.150),(-.800,.270))):
        z=.7885;d=.085;A=Vector((a[0],a[1]));B=Vector((b[0],b[1]));u=(B-A).normalized();q=lambda s,w:P(A.x+u.x*s,A.y+u.y*s,w);L=(B-A).length;T(tube('grab',[q(0,z+.004),q(0,z-.030),q(.001,z-.060),q(.010,z-d+.012),q(.026,z-d+.0075),q(L/2,z-d+.0065),q(L-.026,z-d+.0075),q(L-.010,z-d+.012),q(L-.001,z-.060),q(L,z-.030),q(L,z+.004)],.0075,M['ivory'],14),[weld('hw',ringpts(q(s,z+.0008),-UP,.0095,12),.007,M['ivory'],3+i,True,.003) for i,s in enumerate((0,L))])
def smoketriggers():
    for x,v,ang in((.279,.011,90),(.910,-.158,57)):
        f=rooff(x,v,(-sin(rad(ang)),cos(rad(ang)),0));at=lambda a,b,c:f@Vector((a,b,c));Y=f.to_3x3()@Vector((0,1,0));Z=f.to_3x3()@Vector((0,0,1));X=f.to_3x3()@Vector((1,0,0));s=1 if X.dot(D(-x if ang!=90 else 1,-v if ang!=90 else 0,0))>0 else -1
        T(pr(frame(at(-.0675,0,0),X,Y),[(-.024,.0015),(.024,.0015),(.024,.034),(.016,.045),(-.024,.045)],0,.135,'black',.002,2,'trigbox'),bx(f,(0,.0025,0),(.182,.0030,.034),'black',.0008),[hb(at(p,.004,0),Y,'black',.0085,False,.005,p*9) for p in(-.080,.080)])
        for sd in(-1,1): e=frame(at(0,.021,sd*.0242),Z*sd,-Y);o=ink(e,'Nebelkerzen',.0205,'inkred',width=.100);T(o) if (Z*sd).dot(D(-x,-v,0) if ang!=90 else D(1,0,0))>0 else None
        T([bx(f,(p,.0480,0),(.014,.008,.012),'black',.002) for p in(-.045,-.015,.015,.045)],bx(f,(0,.0455,0),(.128,.002,.030),'black',.0008),cyl(at(.0675,.020,.006),X,.0085,.014,'black'))
def circuit():
    """black circuit board under the roof beside the gunner"""
    v=.190;f=WS(1.02,v,.5765,.030);at=lambda a,b,c:f@Vector((a,b,c));R3=f.to_3x3();Y=R3@Vector((0,1,0));X=R3@Vector((1,0,0));K='black';W,H=.289,.313;Bl='grey'
    q=lambda n_,o:n_
    T(pr(f,rrect(W,H,.004,2),0,.0055,K,.0008,2,'board'))
    for s in(-1,1): T(bx(f,(s*.125,-.0135,.108),(.025,.0300,.210),'ivory',.0015),bx(f,(s*.125,-.016,-.110),(.025,.026,.060),'ivory',.0015))
    T(bx(f,(0,-.0085,-.225),(.060,.008,.210),'ivory',.0015),bx(f,(0,-.017,.187),(.235,.006,.022),'ivory',.0015),[hb(at(a,.0055,c),Y,K,.009,True,None,a*77) for a in(-.125,.125) for c in(-.143,.143)])
    # emergency battery box
    T(pr(f,rrect(.150,.084,.010,4,0,.104),.004,.044,Bl,.004,3,'battery'),pr(f,rrect(.154,.088,.010,4,0,.104),.026,.030,Bl,.001,2),bx(f,(0,.0445,.126),(.052,.0015,.016),'alu',.0004),ink(f@Matrix.Translation((0,.0452,.126)),'Notbatterie',.0085,width=.042),[ss(at(s*.064,.044,.080),Y,'bare',.0042,.002,s) for s in(-1,1)])
    # round junction boxes beside it, socket left, switch right
    for s in(-1,1): T(lat(at(s*.112,.0045,.052),Y,[(0,0),(0,.0215),(.014,.0205),(.018,.0180),(.0195,.0090),(.0195,0)],'bakelite',32),ss(at(s*.112,.0242,.052),Y,'bare',.0050,.002,s),bx(f,(s*.112,.011,.076),(.014,.012,.012),'bakelite',.002))
    T(lat(at(.108,.0045,-.006),Y,[(0,0),(0,.0230),(.010,.0230),(.013,.0205),(.013,.0140),(.009,.0135),(.009,.0060),(.013,.0055),(.013,0)],K,32,'socket'),[ss(at(.108+a,.0145,-.006+c),Y,K,.003,.0012,1) for a,c in((-.0175,0),(.0175,0))])
    T(lat(at(-.108,.0045,-.006),Y,[(0,0),(0,.0225),(.006,.0225),(.009,.0200),(.011,.0130),(.016,.0120),(.019,.0095),(.019,0)],'white',32,'rotary'),bx(f@Matrix.Translation((-.108,.025,-.006))@Matrix.Rotation(.5,4,'Y'),(0,0,0),(.0055,.010,.024),K,.0012))
    T(bx(f,(0,.0075,-.003),(.076,.006,.036),'white',.0015),bx(f,(0,.0125,-.003),(.050,.010,.022),'white',.002),bx(f,(0,.0180,-.003),(.030,.0025,.010),K,.0005),bx(f,(.006,.0205,-.003),(.009,.010,.008),K,.0015),[ss(at(s*.032,.0105,-.003),Y,'bare',.0035,.0014,s) for s in(-1,1)])
    # two intercom boxes at the bottom with their plugs, cables bunched in the middle
    for s in(-1,1): intercom(f@Matrix.Translation((s*.098,.0045,-.106)),s)
    for s in(-1,1): T(cab('boardwire',[at(s*.062,.022,-.100),at(s*.040,.024,-.104),at(s*.020,.020,-.122),at(s*.010,.014,-.150),at(s*.009,.010,-.200)],.0045,M['hose'],10),cab('boardwire',[at(s*.112,.018,.030),at(s*.120,.013,.016),at(s*.118,.012,-.030),at(s*.112,.015,-.052)],.0032,M['yellowcable'],8),cab('boardwire',[at(s*.112,.012,.080),at(s*.114,.014,.105),at(s*.104,.012,.140),at(s*.070,.008,.166),at(s*.03,.004,.180)],.0032,M['yellowcable'],8))
    T(cab('boardwire',[at(.036,.010,0),at(.055,.010,.008),at(.075,.010,.004),at(.088,.010,-.004)],.003,M['yellowcable'],8),cab('boardwire',[at(-.036,.010,0),at(-.055,.010,-.010),at(-.075,.010,-.008),at(-.088,.010,-.004)],.003,M['yellowcable'],8),tape(at,(-.0,.0135,-.158)))
    # "Rohr u. Wiegenbuch": flat document box under the board, toward the rear
    g=f@Matrix.Translation((.092,.012,-.232));T(bx(g,(0,.016,0),(.165,.048,.105),'ivory',.0025,2),bx(g,(0,.017,.046),(.169,.051,.018),'ivory',.0015),ink(g@Matrix.Translation((0,.040,.014)),'Rohr u.',.021,width=.074),ink(g@Matrix.Translation((0,.040,-.014)),'Wiegenbuch',.021,width=.110),bx(g,(0,.0415,-.040),(.018,.003,.016),'ivory',.0008))
def tape(at,c): return [lat(at(*c)+UP*.012,-UP,[(0,.0045),(0,.0140),(.024,.0145),(.026,.0135),(.026,.0045)],'black',20,'tape',40,True)]
def intercom(f,s):
    """intercom box: rounded cast case, slotted face plate, two screws, plug toward the middle"""
    at=lambda a,b,c:f@Vector((a,b,c));R3=f.to_3x3();Y=R3@Vector((0,1,0));X=R3@Vector((1,0,0))
    T(pr(f,rrect(.066,.108,.009,4),0,.038,'grey',.004,3,'intercom'),pr(f,rrect(.0675,.1095,.009,4),.026,.0285,'grey',.0008),bx(f,(0,.0385,.004),(.010,.003,.052),'black',.001),[ss(at(0,.038,c),Y,'bare',.0050,.0022,c*60) for c in(-.044,.044)],[bx(f,(a,.002,c),(.017,.0035,.014),'grey',.001) for a,c in((-.040,.044),(.040,-.044))],[ss(at(a,.0035,c),Y,'bare',.0036,.0018,a*99) for a,c in((-.0415,.044),(.0415,-.044))])
    T(lat(at(-s*.031,.018,.006),-X*s,[(0,0),(0,.0115),(.006,.0115),(.007,.0095),(.020,.0095),(.022,.0070),(.030,.0060),(.030,0)],'black',20,'plug'),bx(f,(0,.0386,-.030),(.026,.0012,.007),'alu',.0003))
def mgplug():
    """black sealing plug for the MG opening, carried in a yoke under the roof right of the right beam (01/18)"""
    a=P(-.4200,.268,.7275);b=P(-.4095,.705,.6735);d=(b-a).normalized();K='black';T(lat(a-d*.02,d,[(0,0),(0,.0190),(.003,.0205),(.385,.0205),(.388,.0245),(.420,.0245),(.424,.0215),(.462,.0200),(.466,.0170),(.466,0)],K,32,'mgplug',35))
    for t,h in((.022,.052),(.402,.040)):
        c=a+d*t;f=frame(c,-d);wz=roofw(S.TURRET_F*0+(-c.y-S.TURRET_F))+S.TURRET_Z0-c.z;T(pr(f,[(-h,wz-.006),(-h,wz-.024),(-.030,-.012),(-.022,-.030),(0,-.036),(.022,-.030),(.030,-.012),(h,wz-.024),(h,wz-.006)],-.005,.005,K,.002,2,'yoke'),bx(f,(0,0,wz-.0035),(2*h+.016,.030,.007),'ivory',.0015),[hb(f@Vector((s*(h-.012),.005,wz-.016)),-d,K,.010,False,None,s) for s in(-1,1)])
    p=a-d*.022;T(bx(frame(p-d*.055+UP*.012,d),(0,0,0),(.032,.120,.036),K,.004,3),cyl(p-d*.020,d,.013,.022,'bare'))
def smokecable():
    """black cable of the smoke dischargers: roof junction, along the left beam, along the edge between roof and cross beam, down the front corner on the left, round the roof edge with a loop on the right"""
    w=lambda v:roofw(v)-.0065-.0155*(.960<v<1.034);L=[(.262,-.050),(.268,.10),(.272,.24),(.270,.40),(.268,.56),(.262,.70),(.256,.85),(.252,.945),(.250,.968),(.251,1.000),(.253,1.030),(.257,1.045),(.268,1.070)];r=.0045
    T(cab('smokecable',[P(x,v,w(v)) for x,v in L]+[P(.300,1.083,w(1.083)),P(.40,1.0855,w(1.085)-.001),P(.56,1.0845,w(1.084)),P(.70,1.081,w(1.08)-.001),P(.760,1.066,w(1.066)-.001),P(.790,1.044,w(1.044)-.002)],r,M['black'],10))
    T(cab('smokepipe',[P(.780,1.050,w(1.05)-.002),P(.825,1.028,w(1.028)-.002),P(.8465,.985,w(.985)-.008),P(.8530,.9690,.630),P(.8530,.9690,.560),P(.8525,.9690,.440),P(.8530,.9690,.350),P(.8590,.9690,.318),P(.8755,.9690,.310)],r+.0012,M['ivory'],10),lathe('gland',[(-.004,0),(-.004,.0125),(.004,.0125),(.0045,.0155),(.016,.0155),(.0175,.013),(.0175,0)],P(.8650,.9690,.310),D(-1,0,0),M['ivory'],6,20),lat(P(.8680,.9690,.310),D(-1,0,0),[(-.004,0),(-.004,.021),(.003,.021),(.004,.0195),(.004,0)],'ivory',28))
    T(cab('smokecable',[P(.262,1.058,w(1.058)),P(.235,1.078,w(1.078)),P(.180,1.0845,w(1.084)),P(.10,1.0850,w(1.085)-.001),P(-.10,1.0855,w(1.085)),P(-.24,1.0850,w(1.085)-.001),P(-.42,1.0850,w(1.085)),P(-.56,1.083,w(1.083)-.001),P(-.605,1.062,w(1.062)-.001),P(-.632,1.034,w(1.032)),P(-.655,1.005,w(1.005)-.001),P(-.672,.985,w(.985)-.001),P(-.700,.965,w(.965)-.002),P(-.742,.925,w(.925)-.010),P(-.772,.900,w(.90)-.004),P(-.768,.872,w(.872)-.003),P(-.758,.862,w(.862)-.012),P(-.772,.850,w(.85)-.018),P(-.800,.835,w(.835)-.006),P(-.832,.785,w(.785)-.003),P(-.862,.715,w(.715)-.003),P(-.892,.640,w(.64)-.004),P(-.905,.600,w(.60)-.022),P(-.918,.580,w(.58)-.050),P(-.934,.576,w(.576)-.062)],r,M['black'],10),lathe('gland',[(-.006,0),(-.006,.0125),(.004,.0125),(.0045,.0155),(.016,.0155),(.0175,.013),(.0175,0)],P(-.926,.578,w(.578)-.057),D(1,-.25,.15).normalized(),M['ivory'],6,20))
    for v in(.06,.20,.34,.48,.62,.78,.92): t=rad(roofang(v));x=float(np.interp(v,[q[1] for q in L],[q[0] for q in L]));T(clipc(P(x,v,roofw(v)-.0010),D(0,-sin(t),-cos(t)),D(0,cos(t),-sin(t)),r))
    for x in(.615,.404,.242,.078,-.102,-.2395,-.4045,-.568): v=1.0845;T(clipc(P(x,v,roofw(v)-.0012),D(0,-sin(rad(9)),-cos(rad(9))),D(1,0,0),r))      # clips measured in 01/18
    for p,d in((P(-.672,.985,roofw(.985)-.0165),D(-.79,-.61,0)),(P(-.816,.812,roofw(.812)-.001),D(-.48,-.87,0)),(P(-.877,.678,roofw(.678)-.001),D(-.37,-.92,0))): T(clipc(p,D(0,-sin(rad(9)),-cos(rad(9))),d,r))
    for w_ in(.600,.500,.390): T(clipc(P(.8600,.9690,w_),D(-1,0,0),UP,r+.0012))
    # thin black cable from the yoke of the plug along the roof, 01/18
    pts=[(-.400,.330),(-.385,.352),(-.360,.378),(-.318,.405),(-.293,.445),(-.284,.52),(-.279,.70),(-.274,.93)];T(cab('plugcable',[P(x,v,roofw(v)-.0045) for x,v in pts],.0032,M['black'],8));[T(clipc(P(-.279,v,roofw(v)-.001),D(0,-sin(rad(9)),-cos(rad(9))),D(0,1,-.15),.0032)) for v in(.56,.78)]
# ====PART-END
# =============================================================== rear wall, hatch, ports from inside, wall stowage, ventilator, cupola inside
def acr(a,r,w,x): return pol(a-math.degrees(x/r),r,w)                  # x = viewer's left along the wall
def strip(a,w0=.128,w1=.789,t=.0100,wd=.025):
    f=WF(a,1.0735,0);T(bx(f,(0,0,(w0+w1)/2),(wd,.0112,w1-w0),'ivory',.0012),[ss(f@Vector((0,.0054,w)),inw(a),'ivory',.0045,.0022,w*50) for w in(w0+.035,w1-.03)])
def hstrip(a0,a1,w,h=.022,r=1.0665,t=.003):
    r=1.0762 if r>1.066 else r if r<1.06 else 1.0735
    T(ribbon([pol(a,r,w) for a in np.linspace(a0,a1,max(3,int((a1-a0)/1.5)))],UP,h,t,'ivory',False,n='hstrip'))
def ibox(a,rf,w0,w,h,d,lines=(),size=.018,lz=.70,lid=.022,tz=.36,latchs=1.0,lugs=None,seed=0,tw=(None,None)):
    """folded sheet box on the wall: overlapping lid with a turned edge, toggle latch, stencil; rf = radius of its front"""
    f=WF(a,rf,w0);at=lambda x,y,z:f@Vector((x,y,z));rng=np.random.default_rng(seed)
    b=bx(f,(0,-d/2,h/2-.002),(w-.004,d,h-.004),'ivory',.0025,3,'wallbox');grid(b,.022);wobble(b,.0007,9,seed);dent(b,at(rng.uniform(-.05,.05),0,rng.uniform(.03,.08)),.045,.0016,D(0,0,0)+inw(a)*-1);_sm(b,35)
    l=bx(f,(0,-d/2+.0008,h-lid/2),(w,d+.0044,lid),'ivory',.0020,2,'boxlid');T(b,l)
    T(cyl(at(-w/2+.004,-d+.004,h-.003),f.to_3x3()@Vector((1,0,0)),.0035,w-.008,'ivory',.0006,10),bx(f,(0,-d-.006,h*.5),(w*.5,.016,.03),'ivory',.001))
    F_=f@Matrix.Translation((0,.0002,h-lid-.012));T(latch(F_@Matrix.Translation((0,0,.0)),'ivory',latchs),bx(f,(0,.0028,h-lid*.45),(.018*latchs,.003,.016),'ivory',.0008))
    n=len(lines)
    for i,s in enumerate(lines): T(ink(f@Matrix.Translation((0,.0004,h*tz+(n-1)*size*.61-i*size*1.22)),s,size*1.17,width=tw[i],font=FONTB))
    for x in(-w/2+.006,w/2-.006):
        for z in(.02,h*.5): T(dome(at(x,0,z),inw(a),.0026,.0008,'ivory',10))
    if lugs:
        for s in(-1,1):
            for z in lugs[1]: q=at(s*(w/2+.008),-d+.006,z);T(bx(f,(s*(w/2+.007),-d+.004,z),(.022,.0028,.022),'ivory',.0008),hb(at(s*(w/2+.010),-d+.005,z),inw(a),'ivory',.0075,False,.004,z*99))
    return f
def rearwall():
    for a in(-27.7,-21.2,-16.5,-7.0,4.5,20.2,33.0): strip(a,w0=.128 if a not in(-16.5,) else .60)
    ibox(4.15,.965,.455,.192,.190,.102,('1 Fernhörer','1 Mikrofon'),.0225,tz=.255,seed=1,tw=(.129,.113));ibox(18.45,.965,.455,.192,.190,.102,('1 Fernhörer','1 Mikrofon'),.0225,tz=.255,seed=2,tw=(.129,.113));hstrip(9.6,13.0,.592,.030,1.050);hstrip(9.7,12.9,.592,.012,1.047)
    ibox(2.05,.955,.190,.160,.147,.112,('Leuchtmunition',),.0205,tz=.235,tw=(.138,),lugs=(1,(.030,.118)),latchs=.95,seed=3);ibox(20.9,.955,.180,.160,.147,.112,('Leuchtmunition',),.0205,tz=.235,tw=(.138,),lugs=(1,(.030,.118)),latchs=.95,seed=4)
    # small stencils on their yellower patches, strap and key strips
    T(label(WF(-12.35,1.0755,.497),'M.P. Munition',.0185,.126,.024,.117),label(WF(11.85,1.0755,.341),'Steckschlüssel',.0125,.100,.018,.097))
    hstrip(-15.3,-3.8,.455,.024);hstrip(-12.4,-3.9,.4585,.018,1.0635,.0022);T([ss(pol(a,1.0625,.458),inw(a),'ivory',.004,.002,a) for a in(-12.0,-4.3)])
    hstrip(8.2,16.6,.302,.024);hstrip(10.0,14.4,.302,.019,1.0635,.0020);T([ribbon([pol(a-.25,1.0628,.302),pol(a-.1,1.0555,.302),pol(a+.1,1.0555,.302),pol(a+.25,1.0628,.302)],UP,.017,.0015,'ivory',False) for a in(10.8,11.7,12.6,13.5)])
    # box with two spare vision blocks held by a strap
    for az_ in(-7.85,30.2): spareblocks(az_)
def spareblocks(az_):
    """open ivory box with two spare vision blocks (03/08, 03/17); the one behind the commander's shield is seen in 03/05, without the strap"""
    f=WF(az_,.962,.537);at=lambda x,y,z:f@Vector((x,y,z));w,h=.165,.155
    T(bx(f,(0,-.112,h/2),(w,.003,h),'ivory',.0008),[bx(f,(s*(w/2-.001),-.062,h/2),(.0025,.100,h),'ivory',.0008) for s in(-1,1)],bx(f,(0,-.062,.001),(w,.100,.0025),'ivory',.0008),bx(f,(0,-.075,h),(w,.075,.0025),'ivory',.0008),bx(f,(0,-.112,h+.008),(w,.003,.018),'ivory',.0008))
    for s in(-1,1):
        c=s*.0425
        for x,z,ww,hh in((c-.0345,h/2+.001,.012,.149),(c+.0345,h/2+.001,.012,.149)): T(bx(f,(x,-.002,z),(ww,.010,hh),'grey',.002))
        for z in(.0095,h-.0065): T(bx(f,(c,-.002,z),(.080,.010,.016),'grey',.002))
        T(bx(f,(c,-.052,h/2+.001),(.074,.090,.143),'grey',.002),bx(f,(c,-.0052,h/2),(.060,.006,.126),'glass',.0006),bx(f,(c,-.0092,h/2),(.062,.003,.130),'black',.0004))
    if az_<0: T(ribbon([at(-w/2-.004,-.060,.092),at(-w/2-.0032,-.004,.088),at(-w/2+.004,.0052,.086),at(0,.0058,.085),at(w/2-.004,.0052,.086),at(w/2+.0032,-.004,.088),at(w/2+.004,-.060,.092)],UP,.013,.0020,'ivory',False,n='blockstrap'),ink(f@Matrix.Translation((0,.0070,.085)),'2 Schutzgläser',.0095,width=.066),hb(at(-w/2-.004,-.040,.091),f.to_3x3()@Vector((-1,0,0)),'ivory',.007,False))
def mprail():
    """rail for the machine pistol: pressed channel with a fork on top, felt pads and a hinged foot"""
    a=-17.75;f=WF(a,1.0295,0);at=lambda x,y,z:f@Vector((x,y,z));w0,w1=.160,.654;W=.047
    T(bx(f,(0,-.0012,(w0+w1-.085)/2),(W,.0028,w1-.085-w0),'ivory',.001,2,'mpfront'),[bx(f,(s*(W/2-.0013),-.024,(w0+w1)/2),(.0026,.048,w1-w0),'ivory',.001,2,'mpside') for s in(-1,1)],bx(f,(0,-.043,.62),(W-.004,.0028,.075),'ivory',.001))
    for x in(-.0175,.0175): T(bx(f,(x,-.0012,w1-.046),(.012,.0028,.092),'ivory',.001))
    T(bx(f,(0,-.0012,w1-.050),(.0065,.0028,.070),'ivory',.001),cyl(at(-W/2,-.026,w1-.018),f.to_3x3()@Vector((1,0,0)),.0035,W,'ivory',.0006,12),bx(f,(0,-.020,w1-.052),(.042,.026,.006),'ivory',.001))
    pad='grey';T(bx(f,(0,.0022,w1-.075),(W+.002,.0060,.018),pad,.0018,2),bx(f,(0,.0022,.205),(W+.001,.0055,.036),pad,.0018,2),dome(at(0,0,.385),inw(a),.0045,.0018,'ivory'),dome(at(0,0,.172),inw(a),.0035,.0014,'ivory'))
    e=f@Matrix.Translation((0,.0004,.381))@Matrix.Rotation(rad(-90),4,'Y');T(ink(e,'M.P.',.026,width=.050,font=FONTB))
    # hinged foot, let down over the ring
    X=f.to_3x3()@Vector((1,0,0));p=at(0,.004,.176);d=(inw(a)*.90-UP*.43).normalized();n=X.cross(d).normalized();n=n if n.z>0 else -n;T(cyl(p-X*.026,X,.0055,.052,'ivory',.0008,14),slab('mpfoot',[p+X*.023+n*.002,p-X*.023+n*.002,p-X*.0225+d*.094+n*.002,p+X*.0225+d*.094+n*.002],.0045,M['ivory'],.0015),bx(frame(p+d*.054+n*.007,n,d),(0,0,0),(.043,.012,.072),pad,.004,3),ribbon([p+X*.0215+n*.0035,p+X*.0215+d*.092+n*.0035,],X.cross(d),.012,.0022,'ivory',False),ribbon([p-X*.0215+n*.0035,p-X*.0215+d*.092+n*.0035],X.cross(d),.012,.0022,'ivory',False))
def box5c():
    """junction box 5c with its glands, grey conduits, yellow main sleeve"""
    a=-25.55;f=WF(a,1.000,.452);at=lambda x,y,z:f@Vector((x,y,z));X=f.to_3x3()@Vector((1,0,0));Y=inw(a);w,h=.158,.160;K='filter'
    T(bx(f,(0,-.0705,h/2-.004),(w+.010,.0035,h+.026),'ivory',.001),pr(f,rrect(w-.006,h-.006,.012,5,0,h/2),-.069,-.020,K,.002,2,'case5c'),pr(f,rrect(w,h,.014,5,0,h/2),-.022,0,K,.004,4,'lid5c'))
    T([dome(at(x,0,z),Y,.0075 if i<2 else .003,.0016,K,16) for i,(x,z) in enumerate(((.058,.020),(-.058,.022),(0,h-.012)))])
    gl=[]
    for i in range(5):
        for side in(0,1):                                # 0 = on top, 1 = on the side toward the hatch
            t=(-.054+.027*i) if side==0 else (.020+.030*i);p=at(-t,-.046,h-.003) if side==0 else at(w/2-.003,-.046,t);ax=UP if side==0 else X
            T(lat(p,ax,[(0,0),(0,.0105),(.006,.0105),(.006,.0098),(.012,.0098),(.012,0)],K,20,'gland'),lathe('glandnut',[(.0115,0),(.0115,.0122),(.022,.0122),(.0235,.0105),(.0235,.0070),(.020,.0070),(.020,0)],p,ax,M['black' if (i+side)%3==0 else K],6,20));gl.append((side,p+ax*.021,ax))
    top=[g for g in gl if g[0]==0];sid=[g for g in gl if g[0]==1]
    # connector below
    T(lat(at(.012,-.040,.002),-UP,[(0,0),(0,.0185),(.007,.0185),(.007,.0165),(.016,.0165),(.016,.0135),(.012,.0130),(.012,0)],'alu',24,'conn'),[cyl(at(.012+.0075*cos(q),-.040+.0075*sin(q),-.008),-UP,.0014,.013,'brass',.0003,8) for q in np.arange(0,6.2,pi/3)],[lathe('n',[(0,0),(0,.0095),(.012,.0095),(.012,0)],at(x,-.045,.001),-UP,M[K],6,20) for x in(.052,-.050,-.028)])
    # yellow sleeve over the top and down between box and rail, then round the rear wall on the ring
    r=.011;S0=[at(.070,-.052,h+.032),at(.040,-.050,h+.0375),at(-.010,-.048,h+.0385),at(-.055,-.046,h+.034)]
    L_=S0+[pol(-20.15,1.030,.600),pol(-19.75,1.035,.560),pol(-19.80,1.037,.500),pol(-20.65,1.040,.455),pol(-21.1,1.043,.424),pol(-21.0,1.047,.330),pol(-20.6,1.050,.255),pol(-19.8,1.052,.205),pol(-18.6,1.053,.172),pol(-16.5,1.055,.158),pol(-12,1.057,.1565),pol(-7.2,1.059,.158),pol(-1,1.059,.166),pol(6,1.059,.1575),pol(13,1.058,.152),pol(24,1.056,.1475),pol(34,1.055,.1460),pol(46,1.055,.1455),pol(57,1.056,.1450),pol(68,1.056,.1445)]+[pol(74.5,1.0635,.150),pol(80,1.0635,.185),pol(86,1.0640,.230),pol(93,1.063,.262),pol(98,1.062,.300),pol(100.5,1.061,.340)]
    T(tube('mainsleeve',L_,r,M['yellowcable'],16,.012))
    for a_ in(-12.3,1.0,13.5,27,40.5,51,63): T(ribbon([pol(a_,1.0745,.1335),pol(a_,1.0700,.146),pol(a_,1.0675,.165),pol(a_,1.055,.1700),pol(a_,1.0440,.163),pol(a_,1.0425,.150),pol(a_,1.0425,.1325)],inw(a_).cross(UP),.014,.0018,'ivory',False,n='sleeveclip'))
    # wires rising from the top glands into the sleeve, one to the ventilator junction
    J=P(-.374,-.824,.7625)
    for i,(s_,p,ax) in enumerate(top): q=at(-.020+.018*i-.01,-.048,h+.034);T(tube('wire',[p,p+ax*.010,(p+q)/2+ax*.010+Y*.005,q],.0033,M['yellowcable' if i%2 else 'hose'],8,.006))
    T(tube('fanwire',[top[4][1]+UP*0,top[4][1]+UP*.020+Y*.012,at(-.054,-.020,h+.045),at(-.058,-.012,h+.080),J+D(-.006,-.004,-.030),J+D(-.004,0,-.012)],.0030,M['yellowcable'],8,.008))
    # grey conduits from the side glands up and over to the top
    for i,(s_,p,ax) in enumerate(sid):
        e=at(.072-.012*i*.4,-.055+.004*i,h+.030+.006*(i%3));m=p+ax*(.040+.006*i)+UP*(.02);n_=p+ax*(.050+.004*i)+UP*((h-.02)*.55-(.020+.030*i)*.35)
        if i==4: T(tube('wire',[p,p+ax*.012,p+ax*.030+UP*.010,e+ax*.012-UP*.012,e],.0030,M['yellowcable'],8,.006))
        elif i==3: T(tube('sidewire',[p,p+ax*.016,p+ax*.020-UP*.004],.0075,M['hose'],10,.006))
        else: T(hosep([p-ax*.004,p+ax*.014,m,n_+ax*.008,e+ax*.030-UP*.020,e+ax*.006,e-ax*.010],.0052,'grey',.0052))
def fan():
    """turret ventilator: flange with six nuts, cage of ribs and rings, closed motor pot, cable to a roof box"""
    x,v=S.TURRET_FAN[:2];c=lambda w:P(x,v,w);K='filter';B_=[(.1010,.7690),(.1015,.7600),(.1005,.7480),(.0975,.7360),(.0925,.7250),(.0850,.7150),(.0745,.7068),(.0620,.7010),(.0480,.6970)]
    T(lat(c(0),UP,[(.7895,.098),(.7895,.1250),(.7850,.1268),(.7760,.1268),(.7735,.1252),(.7730,.1160),(.7690,.1090),(.7670,.1035),(.7660,.0985),(.7800,.0960)],K,72,'fanflange',35,True))
    for k in range(6):
        q=rad(60*k-12);p=P(x+.1135*sin(q),v+.1135*cos(q),0);u=D(sin(q),cos(q),0);T(lat(p+UP*(.7735),-UP,[(-.004,0),(-.004,.0165),(.0025,.0165),(.0035,.0150),(.0035,0)],K,24,'fanwasher'),hb(p+UP*.7702,-UP,'black',.0150,True,.0125,k*20),lat(p+UP*.7585,-UP,[(-.004,0),(-.004,.0068),(.005,.0065),(.0065,.0050),(.0065,0)],'black',16,'fanstud'))
    n=32
    for k in range(n):
        q=2*pi*k/n;u=D(sin(q),cos(q),0);T(ribbon([c(w)+u*(r-.0015) for r,w in B_],UP.cross(u),.0078,.0062,K,True,.012,'fanrib'))
    for (r0,w0),(r1,w1) in(((.1010,.7690),(.1015,.7635)),((.1000,.7500),(.0985,.7425)),((.0925,.7250),(.0865,.7175)),((.0660,.7025),(.0470,.6968))):
        d=Vector((r1-r0,w1-w0)).normalized();n_=Vector((-d.y,d.x))*(1 if -d.y>0 else -1);A=Vector((r0,w0));E=Vector((r1,w1));T(lat(c(0),UP,[(q.y,q.x) for q in(A+n_*.0024,E+n_*.0024,E-n_*.0036,A-n_*.0036)],K,64,'fanring',30,True))
    T(lat(c(0),UP,[(.7000,0),(.7000,.0470),(.6950,.0480),(.6900,.0452),(.6600,.0452),(.6545,.0440),(.6515,.0405),(.6500,.0350),(.6500,0)],K,56,'fanmotor',35),lat(c(0),UP,[(.700,0),(.700,.036),(.775,.042),(.7785,.042),(.7785,0)],'black',36,'fancore'),lat(c(.6502),-UP,[(-.002,.005),(.003,.0045),(.004,0),(-.002,0)],'bare',12))
    for k in range(5): q=2*pi*k/5+.3;u=D(sin(q),cos(q),0);T(slab('blade',[c(.735)+u*.044,c(.750)+u*.044+UP.cross(u)*.045,c(.752)+u*.086+UP.cross(u)*.040,c(.738)+u*.092],.0015,M['black'],.0004))
    d=D(.342,.940,0).normalized();f=frame(c(.6740)+d*.0450,d);T(bx(f,(0,.0004,0),(.036,.0030,.019),'alu',.0004),[ss(f@Vector((s*.0155,.0018,.006)),d,'bare',.0020,.0008,s) for s in(-1,1)],[(lambda o:(o.__setitem__('lo',0),o)[1])(bx(f,(.002*(i%2),.0019,.006-.0040*i),(.024-.006*(i%2),.0003,.0014),'ink',0)) for i in range(4)])
    J=P(-.374,-.824,.7625);g=frame(J,D(.3,.9,0));T(bx(g,(0,0,.004),(.040,.028,.034),K,.004,3),bx(frame(P(-.392,-.815,.7885),-UP,D(.3,.9,0)),(0,.001,0),(.060,.004,.046),'ivory',.001),cyl(J+D(.022,0,0),D(1,0,0),.0085,.010,K),hosep([c(.664)+D(.0460,-.008,0),c(.660)+D(.066,-.012,0),c(.662)+D(.100,-.026,0),c(.682)+D(.128,-.042,0),c(.722)+D(.140,-.056,0),J+D(-.020,-.002,-.004)],.0052,'grey',.006),cyl(c(.664)+D(.040,-.007,0),D(.98,-.16,0),.0075,.013,K))
    T(tube('wireloop',[J+D(-.012,.012,.012),J+D(-.026,.024,.018),J+D(-.044,.020,.020),J+D(-.040,.002,.015),J+D(-.020,-.004,.010)],.0028,M['yellowcable'],8,.006),tube('wireloop',[J+D(-.016,.010,.004),J+D(-.034,.020,.004),J+D(-.050,.014,.008),J+D(-.044,-.002,.006),J+D(-.020,-.006,.002)],.0028,M['yellowcable'],8,.006))
def plugring():
    """split ring with a thumb lever under the roof by the MP rail: holds the plug of the pistol port"""
    a=-14.6;c=pol(a,.985,.738);y=inw(a);f=frame(c,(y*.92-UP*.10).normalized());X=f.to_3x3()@Vector((1,0,0));Z=f.to_3x3()@Vector((0,0,1));Y=f.to_3x3()@Vector((0,1,0));p=lambda t,r:c+X*r*cos(t)+Z*r*sin(t)
    T(ribbon([p(rad(100+q),.0275) for q in np.linspace(12,338,30)],Y,.024,.0055,'ivory',False,n='splitring'),bx(f,(.012,-.012,.040),(.044,.034,.030),'ivory',.004,3),bx(f,(-.048,-.004,.004),(.034,.018,.024),'ivory',.004,3),bx(f,(.040,-.004,.004),(.026,.016,.018),'ivory',.004,3),hb(c+X*.053+Y*0,X,'ivory',.011,True),cyl(c-X*.064+Z*.010,-X,.007,.016,'ivory'))
    T(pr(f,[(-.034,.020),(-.026,.050),(-.044,.068),(-.056,.058),(-.052,.030),(-.046,.014)],-.006,.006,'ivory',.003,3,'thumblever'),weld('ringweld',[c+X*q+UP*.047-Y*.012 for q in(-.012,.012,.034)],.008,M['ivory'],8))
def hatchin():
    """escape hatch from inside: locking bar in two bent guides, screws with paddle handles"""
    a=-46.6;f=WF(a,1.0765,0);at=lambda x,y,z:f@Vector((x,y,z));Y=inw(a);wc=.465
    bar=pr(f,rrect(.080,.463,.004,2,.012,.4515),.030,.055,'ivory',.003,3,'lockbar');sl=prism('c',rrect(.021,.122,.0103,8,.004,.4400),0,.09,f,None);boolean(bar,sl);_sm(bar,35);T(bar)
    T(bx(f,(.004,.0480,.4400),(.0226,.004,.1236),'rustbrown',.0005),bx(f,(.004,.0300,.4400),(.030,.004,.132),'black',.001))
    rng=np.random.default_rng(6);zz=np.linspace(.232,.572,116)          # rust weeping along the left edge of the bar and in the slot, 03/08
    def stain(X0,S_,YF,amp,sd,zz):                                             # ragged strip on the front face from X0 inward
        bm=bmesh.new();L=[]
        for z in zz:
            h=max(.0003,amp*(.55+.9*noise.noise(Vector((z*23,sd,1)))+.55*noise.noise(Vector((z*95,sd,5)))));L.append([bm.verts.new(at(X0,YF,z)),bm.verts.new(at(X0+S_*h,YF,z))])
        for A_,B_ in zip(L,L[1:]): bm.faces.new((A_[0],A_[1],B_[1],B_[0]))
        o=obj('ruststain',bm,M['rustbrown']);o['lo']=0;o['front']=tuple(f.to_3x3()@Vector((0,1,0)));T(o)
        if o.data.polygons[0].normal.dot(Vector(o['front']))<0: o.data.flip_normals()
    bm=bmesh.new();L=[]                                                       # left side face of the bar: tan stain all over, dark brown run along its rear edge (03/08)
    for z in zz:
        h=max(.0008,.0038+.0045*noise.noise(Vector((z*23,2.,1)))+.0030*noise.noise(Vector((z*95,2.,5))));L.append([bm.verts.new(at(x,y,z)) for x,y in((.0523,.0302),(.0523,.0335+h),(.0523,.0522),(.0514,.0545),(.0499-h*.15,.0554))])
    for A_,B_ in zip(L,L[1:]):
        for k in range(4): bm.faces.new((A_[k],A_[k+1],B_[k+1],B_[k])).material_index=min(k,1)
    o=obj('ruststain',bm,M['rustbrown']);o.data.materials.append(M['ivoryrust']);o['lo']=0;o['front']=tuple(f.to_3x3()@Vector((.7,.7,0)));T(o);stain(.0145,1,.0553,.0030,7.,np.linspace(.384,.500,50));stain(-.0065,-1,.0553,.0022,11.,np.linspace(.384,.470,40))
    for w0,w1 in((.566,.640),(.224,.298)):               # bent guides: wide U of 10 mm sheet, welded to the lid
        q=[(-.108,-.004),(-.106,.020),(-.090,.0535),(-.066,.0625),(-.012,.0635),(.042,.0625),(.066,.0535),(.082,.020),(.084,-.004)];T(ribbon([at(x,y,(w0+w1)/2) for x,y in q],UP,w1-w0,.0095,'ivory',True,.006,'guide',.002))
        for x in(-.112,.088): T(weld('gweld',[at(x,.004,w0),at(x,.004,w1)],.013,M['ivory'],9),weld('gweld',[at(x+(.006 if x<0 else -.006),.012,w1+.002),at(x+(.02 if x<0 else -.02),.045,w1+.002)],.008,M['ivory'],11))
    for (p,q_) in((P(-.728,-.6365,.6065),0),(P(-.7015,-.668,.259),1)):
        e0,e1=((-.778,-.579,.643),(-.678,-.694,.570)) if q_==0 else ((-.739,-.629,.312),(-.664,-.707,.206));A=P(*e0);B=P(*e1);c=(A+B)/2;u=(B-A).normalized();n=(Y-u*Y.dot(u)).normalized();L=(B-A).length+.012;g=frame(c,n,u);k=[(-.0085,-L/2+.004),(0,-L/2),(.0085,-L/2+.004),(.0165,-.03),(.0175,0),(.0165,.03),(.0085,L/2-.004),(0,L/2),(-.0085,L/2-.004),(-.0165,.03),(-.0175,0),(-.0165,-.03)]
        d=(c-at(0,0,c.z-S.TURRET_Z0)).dot(Y);T(pr(g,k,-.0065,.0065,'ivory',.004,3,'paddle'),lat(c-n*.001,-Y,[(0,0),(0,.0105),(d-.052,.0105),(d-.052,.018),(d-.040,.018),(d-.040,.0100),(d-.020,.0100),(d-.020,0)],'ivory',24,'handscrew'),dome(c+n*.006,n,.0085,.003,'ivory'))
def rightwall():
    T(label(WF(-63.15,1.0755,.6185),'Gasmaske',.0290,.146,.040,.128));f=WF(-66.35,1.0755,.392)@Matrix.Rotation(rad(90),4,'Y');T(label(f,'Feldflasche',.0270,.158,.038,.106))
    # hook strap for the water bottle
    a=-65.7;g=WF(a,1.0745,.501);at=lambda x,y,z:g@Vector((x,y,z));T(bx(g,(0,.0008,0),(.050,.0040,.025),'ivory',.001),tube('bottleloop',[at(-.018,0,.0),at(-.018,.018,-.002),at(-.012,.034,-.004),at(0,.040,-.005),at(.012,.034,-.004),at(.018,.018,-.002),at(.018,0,.0)],.0032,M['ivory'],10),[rv(at(s*.022,.0028,.007),inw(a),'ivory',.0026) for s in(-1,1)])
    # three leather straps for the gas mask on a flat bar, ahead of the label
    hstrip(-84.5,-69.2,.655,.024);T([rv(pol(q,1.0648,.655),inw(q),'ivory',.0035) for q in(-83.8,-77,-69.8)]);strip(-76.8,.128,.789);strip(-91.0,.128,.789);strip(-105.0,.128,.789)
    for i,q in enumerate((-82.6,-78.9,-73.0)):
        h_=.074 if i!=1 else .115;T(ribbon([pol(q,1.0615,.655+h_*.62),pol(q+.1,1.0520,.655+h_*.30),pol(q,1.0590,.655),pol(q-.15,1.0500,.655-h_*.35),pol(q+.1,1.0580,.655-h_*.60)],inw(q).cross(UP),.022,.0028,'leather',True,.008,'maskstrap'),rv(pol(q,1.0575,.655),inw(q),'bare',.0035))
    # frame for the MG bipod with a belt, near the roof; cartridge-bag label under it
    a=-91.5;f=WF(a,1.058,.560);fr_=[(-.190,-.080),(.190,-.080),(.190,.080),(-.190,.080)]
    for (x0,z0),(x1,z1) in zip(fr_,fr_[1:]+fr_[:1]):
        L=abs(x1-x0)+abs(z1-z0);T(bx(f,((x0+x1)/2,.0005,(z0+z1)/2),(.003,.022,L) if x0==x1 else (L,.022,.003),'ivory',.0008),bx(f,((x0+x1)/2-(.008 if x0>0 and x0==x1 else -.008 if x0==x1 else 0),-.010,(z0+z1)/2+(0 if x0==x1 else (.008 if z0<0 else -.008))),(.018,.0025,L) if x0==x1 else (L,.0025,.018),'ivory',.0008))
    for x in(-.140,.140): T(bx(f,(x,-.0125,.075),(.025,.0045,.310),'ivory',.001),[ss(f@Vector((x,-.0100,z)),inw(a),'ivory',.004,.002,z*60) for z in(-.070,.070,.150,.215)])
    T(ribbon([f@Vector((x,y,0.012)) for x,y in((-.194,-.004),(-.190,.014),(-.100,.019),(0,.0175),(.110,.0185),(.190,.014),(.194,-.004))],UP,.030,.0028,'leather',True,.01,'bipodbelt'),bucklestrap(f@Vector((.060,.0205,.012)),f@Matrix.Rotation(rad(90),4,'Y')))
    hstrip(-103,-73.0,.437,.024);T([ribbon([pol(q-.5,1.0640,.437),pol(q-.35,1.0560,.437),pol(q+.35,1.0560,.437),pol(q+.5,1.0640,.437)],UP,.020,.0016,'ivory',False) for q in(-99,-94,-88,-82)]);T(label(WF(-83.2,1.0755,.400),'M.G.-Patronensäcke',.0180,.166,.028,.148))
    # shell extractor holder
    a=-60.6;g=WF(a,1.0745,.268);at=lambda x,y,z:g@Vector((x,y,z));T(bx(g,(0,.001,0),(.130,.0050,.032),'ivory',.001),ribbon([at(.047,.002,0),at(.047,.050,0),at(.040,.078,0),at(.022,.0945,0),at(0,.099,0),at(-.022,.0945,0),at(-.040,.078,0),at(-.047,.050,0),at(-.047,.002,0)],UP,.026,.0028,'ivory',True,.006,'extractloop'),[ss(at(s*.057,.0035,0),inw(a),'ivory',.005,.0025,s) for s in(-1,1)])
def mpport():
    """pistol port beside the commander, inner side: plug with six slotted nuts, hub with a black locking arm"""
    a=45.0;f=WF(a,1.0765,.397);at=lambda x,y,z:f@Vector((x,y,z));Y=inw(a)
    T(lat(at(0,0,0),Y,[(-.004,0),(-.004,.1240),(.006,.1235),(.0095,.1200),(.0100,.1080),(.0165,.1040),(.0185,.0980),(.0190,.0700),(.0230,.0560),(.0260,.0400),(.0265,0)],'ivory',64,'portplug',30),weld('pw',[at(.1265*cos(q),.003,.1265*sin(q)) for q in np.linspace(0,2*pi,60,endpoint=False)],.010,M['ivory'],5,True,.004))
    for k in range(6):
        q=pi/3*k;c=at(.151*cos(q),0,.151*sin(q));T(lat(c,Y,[(-.004,0),(-.004,.0300),(.005,.0300),(.007,.0285),(.007,0)],'ivory',28,'nutseat'),lathe('castnut',[(.006,0),(.006,.0250),(.026,.0250),(.0280,.0235),(.0280,0)],c,Y,M['ivory'],6,20),cyl(c+Y*.027,Y,.0135,.0075,'ivory',.001,18))
        nx=frame(c+Y*.027,Y,f.to_3x3()@Vector((0,0,1)))
        for j in range(6):                               # six crown teeth with slots between
            t0,t1=rad(60*j+9.5),rad(60*j+50.5);T(pr(nx,[(r*cos(t),r*sin(t)) for r,t in [(.0205,t0+(t1-t0)*m/5) for m in range(6)]]+[(.0128*cos(t),.0128*sin(t)) for t in (t1,(t0+t1)/2,t0)],-.001,.0125,'ivory',.0014,2,'crown'))
        T(cyl(c+Y*.030,Y,.0112,.0135,'ivory',.0015,18))
    # arm: hub, flat black lever to the front with a ball, triangular catch
    T(cyl(at(0,.022,0),Y,.0270,.012,'ivory',.004,32),pr(f,rrect(.094,.062,.008,4,.030,.066),.008,.034,'ivory',.004,3,'portboss'))
    T(bx(f,(-.128,.020,.106),(.046,.044,.052),'black',.004,3),[bx(f,(-.128,.044,.106+s_*.017),(.040,.022,.009),'black',.002) for s_ in(-1,1)],cyl(at(-.128,.046,.080),UP,.0055,.052,'bare'))
    T(pr(f,[(-.036,.080),(-.052,.070),(-.128,.090),(-.136,.106),(-.128,.122),(-.110,.128)],.0345,.0445,'black',.0025,3,'portarm'),tube('ballstem',[at(-.112,.040,.106),at(-.116,.062,.108),at(-.118,.078,.112)],.0070,M['black'],14),lathe('ball',[(0,0)]+[(.0185-.0185*cos(t),.0185*sin(t)) for t in np.linspace(.2,pi-.2,14)]+[(.037,0)],at(-.1175,.070,.1105),Y,M['black'],24,80),hb(at(-.052,.0445,.078),Y,'black',.008))
    # hook strap with plate 9 and the ring for the plug, right of the port; labels round it
    b=56.8;g=WF(b,1.0735,0);G_=lambda x,y,z:g@Vector((x,y,z));T(ribbon([G_(0,.030,.786),G_(0,.012,.772),G_(0,.0035,.755),G_(0,.0030,.700),G_(0,.0030,.580),G_(0,.0045,.565)],g.to_3x3()@Vector((1,0,0)),.034,.0032,'ivory',False,n='plugstrap'),ribbon([G_(.036*cos(q),.034+.032*sin(q),.560) for q in np.linspace(0,2*pi,28,endpoint=False)],UP,.022,.0030,'ivory',False,closed=True,n='plugring'),plate_no(g@Matrix.Translation((0,.0046,.665)),'9',.028,.036,False,.032),label(WF(b+3.1,1.0755,.475),'Dichtstopfen',.0165,.104,.024,.090))
    b=66.0;g=WF(b,1.0745,.560)@Matrix.Rotation(rad(-34),4,'Y');G_=lambda x,y,z:g@Vector((x,y,z));T(bx(g,(-.010,.0012,0),(.150,.0042,.024),'ivory',.001),bx(g,(.053,.0012,-.045),(.024,.0042,.075),'ivory',.001),[ss(G_(x,.0033,z),inw(b),'ivory',.004,.002,x*90) for x,z in((.053,-.002),(.053,-.070),(-.075,0))],ink(g@Matrix.Translation((-.014,.0036,0)),'Leuchtpistole',.0165,width=.100),ribbon([G_(-.078,0,.0),G_(-.082,.030,-.004),G_(-.074,.052,-.006),G_(-.060,.056,-.006)],g.to_3x3()@Vector((0,0,1)),.020,.0022,'ivory',True,.006,'pistolclip'))
    T(label(WF(34.5,1.0755,.690),'Gasmaske',.0240,.124,.034,.108),label(WF(29.4,1.0755,.330)@Matrix.Rotation(rad(90),4,'Y'),'Feldflasche',.0240,.136,.032,.120));a=29.4;g=WF(a,1.0745,.425);at2=lambda x,y,z:g@Vector((x,y,z));T(bx(g,(0,.0008,0),(.050,.0040,.025),'ivory',.001),tube('bottleloop',[at2(-.018,0,.0),at2(-.018,.018,-.002),at2(-.012,.034,-.004),at2(0,.040,-.005),at2(.012,.034,-.004),at2(.018,.018,-.002),at2(.018,0,.0)],.0032,M['ivory'],10))
    hstrip(29.8,41.0,.640,.024);T([ribbon([pol(q,1.0615,.640+.045),pol(q+.1,1.0520,.640+.022),pol(q,1.0590,.640),pol(q-.15,1.0500,.640-.026),pol(q+.1,1.0580,.640-.045)],inw(q).cross(UP),.022,.0028,'leather',True,.008,'maskstrap') for q in(32.0,38.6)])
def visblock(f,Y,az,C):
    """one of the five vision blocks as in 03/18: steel box frame with corner screws round the slit, a two-leaf rubber bar above and below, clamp with ball lever, ivory end legs"""
    at=lambda x,y,z:f@Vector((x,y,z));X=f.to_3x3()@Vector((1,0,0));K='browrubber';rng=np.random.default_rng(int(az)+3);W,z0,z1=.170,-.069,.069
    T(bx(f,(0,-.0200,.0590),(W,.0400,.0200),K,.0025,2,'blockframe'),bx(f,(0,-.0200,-.0345),(W,.0400,.0690),K,.0025,2,'blockframe'),[bx(f,(q*.0745,-.0200,.0240),(.0210,.0400,.0520),K,.0020,2,'blockframe') for q in(-1,1)])
    T([bx(f,(0,.0012,z),(W-.004,.0040,.0045),K,.0010) for z in(.0660,-.0660)],[bx(f,(q*.0820,.0012,0),(.0045,.0040,.132),K,.0010) for q in(-1,1)])                 # raised rim of the frame
    T([hexbolt('bolt',at(q*.0715,0,z),Y,M['bare' if rng.random()<.35 else K],.0070,True,.0038,rng.uniform(0,1)) for q in(-1,1) for z in(-.0545,.0565)])
    # glass with its steel edge, daylight through the slit behind it
    T(bx(f,(0,-.0160,.0240),(.1290,.0610,.0530),'visglass',.0015,2,'visglass'),[bx(f,(0,-.0030,.0240+q*.0245),(.1270,.0060,.0040),K,.0008) for q in(-1,1)],[bx(f,(q*.0625,-.0030,.0240),(.0040,.0060,.0500),K,.0008) for q in(-1,1)])
    # rubber bars: each of two leaves, centre joint pressed back to the frame, sharp folds, thin skirt along the frame
    for up,zc,yc,tilt in((1,.0600,.0215,8),(0,-.0415,.0290,-6)):
        for q in(-1,1):
            g=f@Matrix.Translation((q*.0010,yc,zc))@Matrix.Rotation(rad(-q*10),4,'Z')@Matrix.Rotation(rad(tilt),4,'X');g0=frame(g@Vector((0,0,0)),g.to_3x3()@Vector((1,0,0)),UP);L_=.0660+rng.uniform(-.002,.002)
            # section across the leaf (depth toward the face, height)
            yv=g.to_3x3()@Vector((0,1,0));zv=g.to_3x3()@Vector((0,0,1));xv=g.to_3x3()@Vector((1,0,0))*q;o_=g.translation;h=.0150
            sec=[(-.0190,-h),(.0120,-h),(.0190,-h+.0070),(.0190,h-.0105),(.0105,h),(-.0190,h)];bm=bmesh.new();R=[]
            for t in np.linspace(0,1,9):
                e=.0010*noise.noise(Vector((t*4+az,q*3,up*5)));R.append([bm.verts.new(o_+xv*(.0014+t*L_)+yv*(a+e+(.0016*sin(t*7+az) if a>.01 else 0))+zv*(b+.0008*noise.noise(Vector((t*6,az+b*90,q))))) for a,b in sec])
            for A_,B_ in zip(R,R[1:]):
                for m in range(6): bm.faces.new((A_[m],A_[(m+1)%6],B_[(m+1)%6],B_[m]))
            bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('brow',bm,M[K])
            if az==288 and up and (xv.dot(D(0,1,0))>0):              # torn leaf on the left block of 03/18
                for t,d_ in((.40,.017),(.52,.022),(.63,.012)): cut(o,boxo('c',Matrix.Translation(o_+xv*(L_*t)+yv*.022-zv*.006)@Matrix((xv,yv,zv)).transposed().to_4x4()@Matrix.Rotation(rad(35+t*40),4,'Y'),(.012,d_*1.6,.022),None,0))
            _bevel(o,.0012,2,25);_sm(o,28);T(o)
            T(bx(Matrix.Translation(o_+xv*(L_*.5)-yv*.0165-zv*(.0170 if up else -.0170))@Matrix((g.to_3x3()@Vector((1,0,0)),yv,zv)).transposed().to_4x4(),(0,0,0),(L_+.004,.0060,.0045),K,.0009,2,'browskirt'))      # skirt fold that shows as a long rib beside the slit
            T(rv(o_+xv*(L_*.10)+yv*.0186+zv*.003,yv,K,.0026))
    # clamp: lug over the frame, cross cylinder behind it, lever with ball toward smaller azimuth
    s_=1 if X.dot(C(az-20,.312,0)-C(az,.312,0))>0 else -1
    T(pr(f,[(-.0200,.0560),(.0200,.0560),(.0165,.0830),(.0090,.0925),(-.0090,.0925),(-.0165,.0830)],-.0420,.0040,K,.0030,3,'clamplug'),cyl(at(0,.0030,.0750),Y,.0145,.0080,K,.0020,24),cyl(at(0,.0105,.0750),Y,.0060,.0030,K,.0010,16),cyl(at(0,-.0470,.0930),Y,.0195,.0360,K,.0040,28),cyl(at(0,-.0130,.0930),Y,.0125,.0050,K,.0015,20))
    h=at(0,-.0250,.0950);e=X*s_*.96+UP*.20-Y*.10;T(tube('clamplever',[h,h+e*.030,h+e*.066],lambda t:.0052-.0014*t,M[K],12,.008),lathe('ball',[(0,0)]+[(.0088-.0088*cos(t),.0088*sin(t)) for t in np.linspace(.3,pi-.3,11)]+[(.0176,0)],h+e*.062,e.normalized(),M['blackgloss'],20,80))
    # ivory end legs: flat strip bent out from the cupola wall, stepped foot with one screw below the frame, black stop on the inside
    for q in(-1,1):
        o=pr(f,[(q*a,b) for a,b in((.0870,-.1040),(.0900,-.1075),(.1230,-.1075),(.1270,-.1030),(.1270,-.0560),(.1215,-.0480),(.1215,.0850),(.0870,.0850))][::q],-.0040,.0015,'ivory',.0012,2,'blockleg');T(o)
        T(pr(f,[(q*a,b) for a,b in((.0870,-.0640),(.0905,-.0640),(.0905,.0850),(.0870,.0850))][::q],-.0400,-.0030,'ivory',.0010,2,'legside'),ribbon([at(q*.1045,-.0012,.0840),at(q*.1045,-.0055,.0960),at(q*.1045,-.0160,.1040),at(q*.1045,-.0360,.1080)],X,.0345,.0055,'ivory',False,n='legtop'),bx(f,(q*.1050,-.0220,.0300),(.0300,.0380,.0400),'ivory',.0020),ss(at(q*.1075,.0013,-.0880),Y,'ivory',.0052,.0022,rng.uniform(0,3)),lat(at(q*.1075,.0030,-.0880),Y,[(0,.0022),(.0006,.0018),(.0006,0),(0,0)],'black',10))
        T(bx(f,(q*.0700,-.0020,-.0850),(.0320,.0300,.0330),K,.0030,3,'stop'))
def crossbeam():
    """what sits on the beam above the sealing frame: two square blocks with a deep socket, six bolts (01/18, 03/06)"""
    v=1.0955;n=D(0,-1,0)
    for x,w in((.264,.6130),(-.155,.6130)):      # centres, side 39 mm, 30 mm proud, round hole 21 mm: measured in 01/18
        f=fr(P(x,v,w),n);o=bx(f,(0,.0135,0),(.0390,.0330,.0390),'ivory',.0028,3,'sockblock');cut(o,lathe('c',[(-.034,0),(-.034,.0103),(.01,.0103),(.01,0)],f@Vector((0,.030,0)),n,None,28));T(o,lathe('sockbore',[(-.0040,0),(-.0040,.01045),(.0282,.01045),(.0282,.0098),(-.0020,.0098),(-.0020,0)],f@Vector((0,0,0)),n,M['black'],28),weld('sock',[f@Vector((a,.0010,b)) for a,b in rrect(.0405,.0405,.005,2)],.0055,M['ivory'],4,True,.0025))
    for x in(.692,.405,.166,-.079,-.306,-.5375): T(hb(P(x,v+.0008,.6015),n,'ivory',.0160,True,.0060,x*7))      # low bolt heads, painted over
    # ridge strip along the lower edge, slightly bent
    T(ribbon([P(x,v-.0030,.5790+.0012*noise.noise(Vector((x*6,1,2)))) for x in np.linspace(.730,-.560,40)],UP,.012,.0080,'ivory',False,n='beamridge'))
def cupolain():
    """inside of the cupola: bolts of the base ring, five vision blocks with rubber brow blocks and clamp levers, five pads, azimuth ring"""
    cx,cv=S.CUPOLA_X,S.CUPOLA_V;C=lambda az,r,w:P(cx+r*sin(rad(az)),cv+r*cos(rad(az)),w);inn=lambda az:D(-sin(rad(az)),-cos(rad(az)),0)
    for az in(36,108,180,252,324):                       # scalloped lands of the base ring, with their bolts, and the leather pads
        bm=bmesh.new();n=14;R=[];rin=lambda t:.3505-.0305*min(1,max(0,(1-abs(t))*4.2))**.6
        for i in range(n+1):
            t=-1+2*i/n;z=az+t*16.5;R.append([bm.verts.new(C(z,r,w)) for r,w in((.3500,.7860),(.3500,.8160),(rin(t)+.002,.8160),(rin(t),.8140),(rin(t),.7875),(rin(t)+.0015,.7860))])
        for A_,B_ in zip(R,R[1:]):
            for j in range(6): bm.faces.new((A_[j],A_[(j+1)%6],B_[(j+1)%6],B_[j]))
        bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=.0002);bmesh.ops.dissolve_degenerate(bm,dist=.0002,edges=bm.edges);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('land',bm,M['ivory']);_sm(o,30);T(o)
        for e in(-12,12): T(hb(C(az+e,.3370,.7862),-UP,'ivory',.0215,True,.014,az+e),cyl(C(az+e,.3370,.8155),UP,.0070,.0022,'bare',.0006,14))
        # head pad standing well into the opening on its ivory sheet bracket, measured in 03/18
        f=frame(C(az,.3090,.8965),inn(az));p=bx(f,(0,.0205,0),(.084,.043,.178),'padleather',.0125,4,'pad');grid(p,.02);wobble(p,.0012,11,int(az));_sm(p,60);T(p,tube('padseam',[f@Vector((x,.0050,z)) for x,z in rrect(.0852,.1792,.0135,4)],.0014,M['padleather'],6,.012,True))
        T(bx(f,(0,-.0010,0),(.080,.0030,.172),'ivory',.0008),[bx(f,(q_*.0385,-.0215,-.004),(.0030,.0440,.150),'ivory',.0008) for q_ in(-1,1)],bx(f,(0,-.0215,.069),(.074,.0440,.0030),'ivory',.0008),bx(f,(0,-.0425,-.004),(.110,.0035,.120),'ivory',.0010),[ss(f@Vector((q_*.0480,-.0405,z)),inn(az),'ivory',.0050,.0022,z*50+q_) for q_ in(-1,1) for z in(-.045,.038)])
    for az in(0,72,144,216,288): visblock(frame(C(az,.3120,.8760),inn(az)),inn(az),az,C)
    # azimuth ring: toothed outside, on three bearings, pointer in front; pinion on the jointed shaft
    n=160;ro,rt,ri=.3335,.3385,.3215;c0=P(cx,cv,0);bm=bmesh.new();A=[];B=[];w0,w1=.7580,.7690
    for k in range(n):
        for f_,r in((0,ro),(.25,ro),(.42,rt),(.66,rt),(.86,ro)): t=2*pi*(k+f_)/n;A.append(bm.verts.new(P(cx+r*sin(t),cv+r*cos(t),w0)));B.append(bm.verts.new(P(cx+r*sin(t),cv+r*cos(t),w1)))
    m=len(A);E0=[bm.verts.new(P(cx+ri*sin(2*pi*k/m),cv+ri*cos(2*pi*k/m),w0)) for k in range(m)];E1=[bm.verts.new(P(cx+ri*sin(2*pi*k/m),cv+ri*cos(2*pi*k/m),w1)) for k in range(m)]
    for i in range(m):
        j=(i+1)%m
        for q in((A[i],A[j],B[j],B[i]),(E0[j],E0[i],E1[i],E1[j]),(A[j],A[i],E0[i],E0[j]),(B[i],B[j],E1[j],E1[i])): bm.faces.new(q)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('azimuthring',bm,M['ivory']);_sm(o,25);T(o)
    for az in(36,156,276): T(bx(frame(C(az,.3350,.7795),UP,inn(az)),(0,0,0),(.034,.020,.046),'ivory',.003),cyl(C(az,.3395,.7520),UP,.0095,.024,'bare',.0015,20),lat(C(az,.3215,.7535),UP,[(0,0),(0,.0075),(.004,.0075),(.0045,.004),(.030,.004),(.030,0)],'bare',16),bx(frame(C(az,.3280,.7540),UP,inn(az)),(0,0,0),(.022,.004,.036),'ivory',.001))
    T(slab('pointer',[C(-1.5,.3440,.7735),C(1.5,.3440,.7735),C(.9,.3230,.7735),C(0,.3120,.7735),C(-.9,.3230,.7735)],.0022,M['ivory'],.0005),bx(frame(C(0,.3440,.7800),UP,inn(0)),(0,0,0),(.022,.014,.012),'ivory',.001))
    for k in range(12): o=bx(frame(C(30*k,.3275,.7577),-UP,inn(30*k)),(0,.0002,0),(.0022 if k%3 else .004,.0005,.010),'inkwhite',0);o['lo']=0;T(o)
    q=P(.8515,-.5840,.752);u=(P(cx,cv,.752)-q);u=u.normalized();n=10;bm=bmesh.new();A=[];B=[]
    for k in range(n):
        for f_,r in((0,.0085),(.25,.0085),(.42,.0135),(.66,.0135),(.86,.0085)): t=2*pi*(k+f_)/n;A.append(bm.verts.new(q+D(r*sin(t),r*cos(t),.0035)));B.append(bm.verts.new(q+D(r*sin(t),r*cos(t),.0195)))
    bm.faces.new(A);bm.faces.new(B)
    for i in range(len(A)): j=(i+1)%len(A);bm.faces.new((A[i],A[j],B[j],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);T(obj('azpinion',bm,M['bare']),bx(frame(q+UP*.026,UP,u),(0,0,0),(.034,.012,.050),'ivory',.003),cyl(q+UP*.018,UP,.006,.022,'bare'))
    # tube arm of the scissors telescope along the right side of the ring, bolted to two lands, photo 03/07
    a_=P(.306,-.132,.7535);b_=P(.243,-.348,.7500);u=(b_-a_).normalized();o_=D(-1,-.10,0).normalized();e_=C(-91,.3430,.7560)
    T(tube('scopearm',[a_-u*.004,a_.lerp(b_,.33)+UP*-.001,a_.lerp(b_,.66)-UP*.001,b_+u*.010],.0165,M['black'],26,.012))
    for p_,az in((a_,-37),(b_,-88)): q_=C(az,.3420,.7700);T(ribbon([p_+UP*.004,p_.lerp(q_,.5)+UP*.004,q_],u,.040,.0090,'black',True,.012,'armlug'),bx(frame(C(az,.3400,.7775),UP,inn(az)),(0,0,0),(.042,.024,.040),'black',.004,3),hb(C(az,.3250,.7650),-UP,'black',.010,True,None,az))
    c=b_+u*.004+o_*.030+UP*.045;y_=D(-.35,.93,0).normalized();T(cyl(c-UP*.036,UP,.0215,.062,'black',.003,28),lat(c-UP*.036,-UP,[(-.002,.0125),(-.002,.0195),(.002,.0195),(.002,.0125)],'bare',24,'lip',30,True),cyl(c-UP*.012+y_*.018,y_,.0065,.024,'black'),lat(c-UP*.012+y_*.038,y_,[(0,0),(0,.009),(.010,.009),(.010,0)],'black',16),pr(frame(c-UP*.012+y_*.046,y_),[(-.034,.004),(-.030,.009),(0,.0055),(.030,.009),(.034,.004),(.034,-.004),(.030,-.009),(0,-.0055),(-.030,-.009),(-.034,-.004)],-.005,.005,'black',.003,3,'teeknob'))
# ====PART-END
# ===============================================================
PARTS=['ring','beams','floor','hub','legs','bridge','elevwheel','hydro','pedals','gunseat','loadseat','floorstuff',
 'gearbox','azimuth','coaming','comseat','shield','travwheel','clock','visionL','visionR','tubesAtem','lamps','handles','smoketriggers','circuit','mgplug','smokecable','rearwall','mprail','box5c','fan','plugring','hatchin','rightwall','mpport','cupolain','crossbeam','clearance']
def mats_():
    """own materials: leather, trodden steel floor, worn black sheet, dark turned wood, vision glass, rust"""
    import mats2 as Q;c=lambda n,*a,**k: M.__setitem__(n,Q.coat(n,*a,**k))
    c('seatleather','3a403f','343a39',cast=.03,wear=.35,primer='6b6450',bare='857a5e',dust=.05,dustc='6a6c60',dirt=.35,dirtc='191d1a',rough=(.52,.60),streak=0)
    c('padleather','2a2c2d','242627',cast=.03,wear=.35,primer='6b6450',bare='857a5e',dust=.05,dustc='6a6c60',dirt=.35,dirtc='151617',rough=(.46,.58),streak=0)      # head pads round the cupola: charcoal, not the grey-green of the seats (03/18)
    for k_ in('seatleather','padleather'):
        s_,_,_,_,_=Q.SOCK[k_];bp=next(n for n in s_.t.nodes if n.type=='BUMP');co=next(n for n in s_.t.nodes if n.type=='TEX_COORD').outputs['Object']      # pebbled leather grain, 2 mm
        vo=s_.n('TexVoronoi',feature='DISTANCE_TO_EDGE',i={'Vector':co,'Scale':520.0}).outputs[0];s_.t.links.new(s_.m('ADD',bp.inputs['Height'].links[0].from_socket,s_.m('MULTIPLY',s_.mr(vo,0,.16),.00006)),bp.inputs['Height'])
    c('floorsteel','44484b','3e4245',cast=.03,wear=1.3,primer='3a3b3b',bare='9c9b96',dust=.10,dustc='6b6962',dirt=.55,dirtc='1f1f1c',rough=(.36,.50),spot=.35)
    c('floorstud','4c5053','44484b',cast=0,wear=.6,primer='4a4b4b',bare='b0afa9',dust=.05,dustc='6b6962',dirt=.45,dirtc='1f1f1c',rough=(.30,.42),spot=.2)
    c('shieldblack','2b2c31','25262a',cast=.02,wear=1.3,primer='4c4b4a',bare='6f6a60',dust=.06,dustc='5c5a55',dirt=.25,dirtc='141416',rough=(.42,.56),spot=.12,streak=.03)
    c('shieldedge','8d8069','75695a',cast=0,wear=.4,primer='6a5f50',bare='a19680',dust=.05,dirt=.4,rough=(.55,.7),streak=0);c('shieldscuff','4c4c50','45464b',cast=0,wear=.2,primer='5a5a5c',bare='6a6a68',dust=.05,dirt=.2,rough=(.5,.65),streak=0)
    c('browrubber','26282a','1f2123',cast=.04,wear=1.2,primer='3a3b3c',bare='5a5b5c',dust=.14,dustc='55534d',dirt=.2,dirtc='121212',rough=(.48,.70),spot=.2,streak=0)
    c('grey','4a5157','42494e',cast=.05,wear=1.0,primer='7c4636',dust=.14,dustc='7d786c',dirt=.55,dirtc='242423',rough=(.34,.5),spot=.2)
    c('cablegrey','85877f','777a74',cast=.03,wear=.6,primer='5a5b58',bare='5a5b58',dust=.12,dirt=.35,rough=(.45,.62),streak=0)
    c('gripwood','2b1b12','22150e',cast=.02,wear=.8,primer='4a3120',bare='6a4c33',dust=.08,dirt=.45,dirtc='140c08',rough=(.42,.62),streak=0,grain=1.3)
    c('ivoryrust','c9bd8c','9a6a34',cast=.06,wear=1.5,primer='7a4420',bare='4a3a30',dust=.04,dirt=.7,dirtc='6b4520',rough=(.36,.58),spot=1.0,streak=.6)
    c('rustbrown','4a3a24','665238',cast=.2,wear=1.4,primer='43331f',bare='3a3028',dust=.02,dirt=.6,dirtc='2a190f',rough=(.6,.85),spot=1.2,streak=.4)
    # bare metal where the crew stood: patches measured in 03/23 and 03/24, rim edge; stud tops shine everywhere
    for n,k in(('floorsteel',.62),('floorstud',1.0)):
        s,col,r,me,out=Q.SOCK[n];co=s.n('TexCoord').outputs['Object'];xy=s.n('SeparateXYZ',i={0:co});flat2=s.n('CombineXYZ',i={0:xy.outputs[0],1:xy.outputs[1],2:0.0}).outputs[0];p=None
        for x,v,R0 in((-.560,-.320,.17),(-.577,-.170,.15),(-.430,-.376,.09),(-.480,.060,.08),(.552,-.200,.12),(.450,-.235,.09)):
            d=s.n('VectorMath',operation='DISTANCE',i={0:flat2,1:(x,-(v+S.TURRET_F),0)}).outputs['Value'];q=s.mr(d,R0*.25,R0*1.25,1,0);p=q if p is None else s.m('MAXIMUM',p,q)
        p=s.m('MULTIPLY',p,s.mr(s.m('ADD',s.m('MULTIPLY',s.noise(co,24,6,.70),.6),s.m('MULTIPLY',s.noise(co,95,5,.7),.4)),(.49 if n=='floorsteel' else .42),.62))
        if n=='floorstud':
            nz=s.n('SeparateXYZ',i={0:s.n('NewGeometry').outputs['Normal']}).outputs[2];p=s.m('MAXIMUM',s.m('MULTIPLY',p,.95),s.m('MULTIPLY',s.mr(nz,.80,.97),s.mr(s.noise(co,9,4,.6),.38,.62,.25,.85)))
        p=s.m('MULTIPLY',p,k);b=out.inputs[0].links[0].from_node;col=s.mix(p,col,Q.srgb('a5a39c'));r=s.m('SUBTRACT',r,s.m('MULTIPLY',p,.10));me=s.m('MAXIMUM',me,s.m('MULTIPLY',p,.92 if n=='floorsteel' else .45))
        L=s.t.links.new;L(col,b.inputs['Base Color']);L(r,b.inputs['Roughness']);L(me,b.inputs['Metallic']);Q.SOCK[n]=(s,col,r,me,out)
    m=Q.flat('visglass','9fb078',.03);b=m.node_tree.nodes['Principled BSDF'] if 'Principled BSDF' in m.node_tree.nodes else next(q for q in m.node_tree.nodes if q.type=='BSDF_PRINCIPLED');b.inputs['Transmission Weight'].default_value=1.0;b.inputs['IOR'].default_value=1.52;M['visglass']=m
def clearance():
    """nothing on the turntable passes r .729 below z 1.065 or r .753 below z 1.30"""
    for o in G['platform']:
        if o.type!='MESH' or o.name.split('.')[0] in('rim','leg','notch','studs','conduit','floorplate','floormain'): continue
        q=[(v,math.hypot(v.co.x,v.co.y+S.TURRET_F)) for v in o.data.vertices if v.co.z<1.30];d=max([r-(.729 if v.co.z<1.070 else .753) for v,r in q],default=0)
        if d<=.0004 or d>.045: continue
        if o.data.users>1: o.data=o.data.copy()
        c=sum((v.co for v in o.data.vertices),Vector())/len(o.data.vertices)
        if max(o.dimensions)<.05: u=Vector((c.x,c.y+S.TURRET_F,0)).normalized();o.data.transform(Matrix.Translation(-u*d));continue
        for v,r in q:
            L_=.729 if v.co.z<1.070 else .753
            if r>L_: v.co.x*=L_/r;v.co.y=(v.co.y+S.TURRET_F)*L_/r-S.TURRET_F
def build(M_):
    global M;M=M_;mats_();G.clear();sv=(lib.sm,_B.sm,lib.bevel,_B.bevel);lib.sm=_B.sm=_sm;lib.bevel=_B.bevel=_bevel
    import time;col=bpy.context.scene.collection
    try:
        for n in PARTS:
            t=time.time();globals()[n]()
            for L in G.values():
                for o in L:
                    if o.name in col.objects: col.objects.unlink(o)
            if os.environ.get('TI_T'): print('  %-12s %.1f s'%(n,time.time()-t),{g:ntris(L) for g,L in G.items()},flush=True)
    finally: lib.sm,_B.sm,lib.bevel,_B.bevel=sv
    for g_,L in G.items():
        for o in L:
            col.objects.link(o)
            if g_=='turret_in' and o.name.split('.')[0]=='txt' and o.get('lo')==0 and o.get('front'):      # painted lettering: only the visible side
                n=Vector(o['front']);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.delete(bm,geom=[q for q in bm.faces if q.normal.dot(n)<.3],context='FACES');bm.to_mesh(o.data);bm.free()
    return {g:list(L) for g,L in G.items() if L}
