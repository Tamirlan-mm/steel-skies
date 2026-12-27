"""Fighting compartment of the hull: torsion bars, struts, U-beams, tread plates, batteries, floor bins, side boxes, sponson racks with their folding covers,
slip-ring unit, shafts, firewall with everything on it. Groups: bay_in; round_ap, round_he (one round each, placed by layout())."""
from lib import *
import spec as S,mats2
import os as _os
FL=S.FLOOR_IN_Z;FW=S.FIREWALL_F_FRONT;TF=S.TURRET_F;CZ=S.CREW_FLOOR_Z;pi=math.pi
RECESS_COVERS=False              # the covers of the three recess openings were taken out in 1943 and are lost: 131 shows open holes (03/21). True = plates fitted
GEARBOX_REAR=1.150                # rear face of the gearbox as front_in builds it. The plan of the floor panels leaves the centre free up to F 1.30: set 1.30 here if the gearbox moves forward, the panels follow
SLIPRING_HEAD=False                # the platform passes through the slip ring: turret_in builds its turning half (z over 1.015, 'collector'). True shows the whole ring with the turret lifted out
CLOSED=dict(left_front=False,left_rear=False,right_front=True,right_rear=True)
if _os.environ.get('BAY_CLOSED'): CLOSED.update({k:True for k in _os.environ['BAY_CLOSED'].split(',')})      # 03/23 shows the left rear cover shut: BAY_CLOSED=left_rear for that comparison
FONT='fonts/liberation/LiberationSansNarrow-Bold.ttf'
FONT=FONT if _os.path.exists(FONT) else None
import build as _bl
def weldout(o):
    """lettering comes with loose caps and sides: join them, then turn all faces outward"""
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=2e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
def fsm(o,ang=30):
    """same result as build.sm, but on the mesh itself: thousands of small parts, and operators slow down with every object in the scene"""
    o.data.shade_smooth()
    if ang<180: o.data.set_sharp_from_angle(angle=math.radians(ang))
def boxo(n,Mx,size,mat,bev=.003,seg=2):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=size,verts=bm.verts)
    if bev: bmesh.ops.bevel(bm,geom=bm.edges[:],offset=bev,offset_type='OFFSET',segments=seg,profile=.5,affect='EDGES',clamp_overlap=True)
    bm.transform(Mx);bm.normal_update();bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,mat);fsm(o);return o
sm=fsm
# ------------------------------------------------------------------ small modelling kit
_weld=weld
def weld(n,P,w,mat,seed=0,**k): return _weld(n,P,w,mat,seed=abs(int(seed))+7,**k)
def B(n,x0,x1,F0,F1,z0,z1,mat,bev=.0015,seg=2): return boxo(n,Matrix.Translation(V((x0+x1)/2,(F0+F1)/2,(z0+z1)/2)),(abs(x1-x0),abs(F1-F0),abs(z1-z0)),mat,min(bev,abs(x1-x0)*.45,abs(F1-F0)*.45,abs(z1-z0)*.45) if bev else 0,seg)
def rrect(a0,a1,b0,b1,r,n=6):
    a0,a1=min(a0,a1),max(a0,a1);b0,b1=min(b0,b1),max(b0,b1);r=min(r,(a1-a0)/2-1e-5,(b1-b0)/2-1e-5);P=[]
    for cx,cy,t in((a1-r,b1-r,0),(a0+r,b1-r,pi/2),(a0+r,b0+r,pi),(a1-r,b0+r,1.5*pi)): P+=[(cx+r*math.cos(t+k*pi/2/n),cy+r*math.sin(t+k*pi/2/n)) for k in range(n+1)]
    return P
def circ(cx,cy,r,n=40): return [(cx+r*math.cos(2*pi*k/n),cy+r*math.sin(2*pi*k/n)) for k in range(n)]
def area(P): return sum(P[i][0]*P[(i+1)%len(P)][1]-P[(i+1)%len(P)][0]*P[i][1] for i in range(len(P)))/2
def offs(P,w):
    n=len(P);out=[]
    for i in range(n):
        a,b,c=Vector(P[i-1]),Vector(P[i]),Vector(P[(i+1)%n]);d=(b-a).normalized();e=(c-b).normalized();n1=Vector((-d.y,d.x));n2=Vector((-e.y,e.x));m=n1+n2
        m=n1 if m.length<1e-6 else m.normalized();k=max(.45,m.dot(n1));out.append(tuple(b+m*(w/k)))
    return out
MAPS={'Z':lambda a,b,h:V(a,b,h),'F':lambda a,b,h:V(a,h,b),'X':lambda a,b,h:V(h,a,b)}   # Z: (x,F) raised in z;  F: (x,z) pushed along F;  X: (F,z) pushed along x
def plate(n,outer,holes,h0,h1,ax,mat,bev=.001,smooth=30):
    """flat plate with holes and chamfered edges; ax a letter of MAPS or a frame matrix (local a, height h, b)"""
    f=MAPS[ax] if isinstance(ax,str) else (lambda a,b,h:ax@Vector((a,h,b)));h0,h1=min(h0,h1),max(h0,h1);L=[outer if area(outer)>0 else outer[::-1]]+[h if area(h)<0 else h[::-1] for h in holes];bm=bmesh.new();Et=[];Eb=[]
    for P in L:
        Q=offs(P,bev) if bev else P;m=len(P);R=[[bm.verts.new(f(a,b,h1)) for a,b in Q]]
        if bev: R+=[[bm.verts.new(f(a,b,h1-bev)) for a,b in P],[bm.verts.new(f(a,b,h0+bev)) for a,b in P]]
        R.append([bm.verts.new(f(a,b,h0)) for a,b in Q])
        for A,C in zip(R,R[1:]):
            for i in range(m): bm.faces.new((A[i],A[(i+1)%m],C[(i+1)%m],C[i]))
        for S_,E in((R[0],Et),(R[-1],Eb)): E+=[bm.edges.get((S_[i],S_[(i+1)%m])) for i in range(m)]
    for E in(Et,Eb): bmesh.ops.triangle_fill(bm,use_beauty=True,use_dissolve=False,edges=E)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,mat);sm(o,smooth);return o
def gsheet(n,P,us,vs,t,mat,smooth=40):
    """curved sheet: P(u,v)->Vector is the front face, thickness t behind it"""
    U,W=len(us),len(vs);G=[[P(u,v) for v in vs] for u in us];bm=bmesh.new();N_=[]
    for i in range(U):
        N_.append([])
        for j in range(W):
            a=G[min(i+1,U-1)][j]-G[max(i-1,0)][j];b=G[i][min(j+1,W-1)]-G[i][max(j-1,0)];N_[-1].append(a.cross(b).normalized())
    A=[[bm.verts.new(p) for p in r] for r in G];C=[[bm.verts.new(G[i][j]-N_[i][j]*t) for j in range(W)] for i in range(U)]
    for i in range(U-1):
        for j in range(W-1): bm.faces.new((A[i][j],A[i+1][j],A[i+1][j+1],A[i][j+1]));bm.faces.new((C[i][j],C[i][j+1],C[i+1][j+1],C[i+1][j]))
    rim=[(i,0) for i in range(U)]+[(U-1,j) for j in range(1,W)]+[(i,W-1) for i in range(U-2,-1,-1)]+[(0,j) for j in range(W-2,0,-1)]
    for (i,j),(k,l) in zip(rim,rim[1:]+rim[:1]): bm.faces.new((A[i][j],C[i][j],C[k][l],A[k][l]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,mat);sm(o,smooth);return o
def knots(a,b,step,extra=()):
    L=list(np.linspace(a,b,max(2,int(abs(b-a)/step)+1)))+[e for e in extra if min(a,b)<e<max(a,b)];L=sorted(set(round(float(x),5) for x in L));o=[L[0]]
    for x in L[1:]:
        if x-o[-1]>.0004: o.append(x)
    return o if b>a else o[::-1]
def ss(a,b,x): t=min(1,max(0,(x-a)/(b-a)));return t*t*(3-2*t)
def sweep(n,path,prof,mat,closed=False,smooth=30,plane='Z'):
    """profile [(sideways to the left of travel, up)] swept along a flat path [(x,F)] at absolute heights"""
    m=len(path);k=len(prof);R=[];bm=bmesh.new()
    for i in range(m):
        b=Vector(path[i]);a=Vector(path[i-1]) if i or closed else None;c=Vector(path[(i+1)%m]) if i<m-1 or closed else None;d=(b-a).normalized() if a is not None else None;e=(c-b).normalized() if c is not None else None;d=d or e;e=e or d
        n1=Vector((-d.y,d.x));n2=Vector((-e.y,e.x));q=(n1+n2).normalized();s=1/max(.4,q.dot(n1));R.append([bm.verts.new(MAPS[plane](b.x+q.x*u*s,b.y+q.y*u*s,z)) for u,z in prof])
    for A,C in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for j in range(k): bm.faces.new((A[j],A[(j+1)%k],C[(j+1)%k],C[j]))
    if not closed: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,mat);sm(o,smooth);return o
def Lprof(w,h,t,z,s=1,b=.0008): return [(s*0,z+b),(s*b,z),(s*(w-b),z),(s*w,z+b),(s*w,z+t-b),(s*(w-b),z+t),(s*(t+.002),z+t),(s*t,z+t+.002),(s*t,z+h-b),(s*(t-b),z+h),(s*b,z+h),(s*0,z+h-b)]
def split(o,z,above,below):
    """two-colour paint: ivory above the line z, blue-grey below"""
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],plane_co=(0,0,z),plane_no=(0,0,1));bm.to_mesh(o.data);bm.free();o.data.materials.clear();o.data.materials.append(above);o.data.materials.append(below)
    for p in o.data.polygons: p.material_index=1 if p.center.z<z else 0
    sm(o,30);return o
def hexh(n,x,F,z,axis,mat,af=.017,h=.008,rot=0,wash=True):
    """plain hex head with a chamfer and washer (cheap)"""
    a=Vector(axis).normalized();p=V(x,F,z);r=af/2/math.cos(pi/6);o=[]
    if wash: o.append(lathe(n,[(-.001,0),(-.001,af*.68),(.0018,af*.68),(.0024,af*.62),(.0024,0)],p,a,mat,20));p=p+a*.0022
    q=lathe(n,[(-.001,0),(-.001,r),(h*.8,r),(h,r*.86),(h,0)],p,a,mat,6,25);q.data.transform(Matrix.Translation(p)@Matrix.Rotation(rot,4,a)@Matrix.Translation(-p));return o+[q]
def pin_(n,p,axis,mat,r): return [lathe(n,[(-.001,r),(r*.30,r*.9),(r*.62,r*.55),(r*.68,0)],p,axis,mat,9,60)]
def screw(n,x,F,z,axis,mat,r=.005,rot=0): return slotscrew(n,V(x,F,z),V(*axis),mat,r,None,rot) if 0 else [lathe(n,[(-.001,0),(-.001,r),(r*.25,r),(r*.55,r*.75),(r*.62,r*.4),(r*.62,0)],V(x,F,z),axis,mat,14)]
UP=(0,0,1);FWD=Vector((0,-1,0));RWD=Vector((0,1,0));LEFT=Vector((1,0,0));RIGHT=Vector((-1,0,0))
def side(s): return LEFT*s
# ------------------------------------------------------------------ 1. torsion bars, bearings, struts, belly
def bars(M):
    g,b=M['grey'],M['bare'];out=[]
    for s,Fs in((1,S.TORSION_BARS_F_LEFT),(-1,S.TORSION_BARS_F_RIGHT)):
        for i,F in enumerate(Fs):
            z=S.TORSION_BAR_Z;r=.029 if i in(0,7) else S.TORSION_BAR_R;w=S.LOWER_X_IN;ax=side(-s);o0=V(s*w,F,z)
            # bar, thick splined ends, from the arm to the anchor on the other wall
            out.append(lathe('bar',[(.30,0),(.30,.0375),(.36,.0375),(.40,r),(1.695,r),(1.735,.040),(1.750,.0425),(1.790,.0425),(1.790,0)],o0,ax,g,28))
            # wall flange of the arm bearing: cast ring, step, flat on top with the grease bolt; hand weld round it
            out.append(lathe('armflange',[(-.004,.0),(-.004,.1055),(.030,.1055),(.036,.1025),(.050,.0995),(.052,.096),(.053,.084),(.060,.0825),(.076,.0825),(.0785,.080),(.0785,.0655),(.070,.0650),(.070,0)],o0,ax,g,56))
            out.append(weld('armflange',[p for p in ringpts(o0+ax*.003,ax,.112,40)],.017,g,seed=i*3+s,closed=True,step=.004))
            out+=hexh('greasebolt',s*(w-.032),F+.03*s,z+.1005,UP,g,.017,.012);out.append(lathe('oilring',[(0,.0635),(.004,.0655),(.004,.0615),(0,.0615)],o0+ax*.0785,ax,M['brass'],40,closed=True))
            # arm tube: big part, taper, inner bearing ring in the long strut
            out.append(lathe('armtube',[(.066,0),(.066,.0615),(.085,.0625),(.243,.0625),(.250,.060),(.250,.0535),(.255,.0525),(.366,.0480),(.366,0)],o0,ax,g,40))
            out.append(lathe('ring',[(.361,.049),(.361,.074),(.364,.077),(.468,.077),(.471,.074),(.471,.052),(.466,.050)],o0,ax,g,48,closed=True))
            out.append(lathe('ringbush',[(.466,.052),(.4725,.0515),(.4725,.0445),(.466,.044)],o0,ax,M['copper'],40,closed=True))
            out.append(lathe('armend',[(.36,0),(.36,.044),(.469,.044),(.471,.042),(.471,.0),],o0,ax,b,32));out+=screw('ringbolt',s*(w-.385),F-.03,z+.0705,(0,0,1),g,.007)
            # anchor on the opposite wall: oval plate, two bolts with tab washers, boss
            m=-s;c0=V(m*w,F,z);inx=side(-m);ov=[]
            for k in range(48):
                t=2*pi*k/48;e=abs(math.cos(t));ov.append((F+.1175*math.copysign(e**1.25,math.cos(t)),z+.074*math.copysign(abs(math.sin(t))**.92,math.sin(t))))
            out.append(plate('anchor',ov,[],m*w+m*.003,m*(w-.022),'X',g,.004));out.append(lathe('anchorboss',[(.018,0),(.018,.056),(.030,.0535),(.044,.051),(.047,.048),(.047,.0445),(.040,.043),(.040,0)],c0,inx,g,40))
            out.append(B('anchorlug',m*(w-.003),m*(w-.024),F-.006,F+.006,z+.070,z+.082,g,.002))
            for e in(-1,1): out+=hexh('anchorbolt',m*(w-.0240),F+e*.0905,z,inx,g,.030,.016,rot=.3*e+i);out.append(plate('tab',rrect(F+e*.0905-.021,F+e*.0905+.021,z-.030,z+.021,.006),[],m*(w-.021),m*(w-.0245),'X',g,.0006))
    return out
def struts(M):
    g,rd=M['grey'],M['red'];out=[];zt=.717;hz=S.TORSION_BAR_Z;CR=[.1496,.6646,1.1796,1.6946]
    for s in(1,-1):
        own=S.TORSION_BARS_F_LEFT if s>0 else S.TORSION_BARS_F_RIGHT;opp=S.TORSION_BARS_F_RIGHT if s>0 else S.TORSION_BARS_F_LEFT
        for a,b,ends in((-.848,2.62,1),(-2.02,-.868,0)):
            H=[circ(F,hz,.072,40) for F in own if a+.08<F<b-.08]+[rrect(F-.105,F+.105,.562,.660,.045) for F in opp if a+.11<F<b-.11]
            H+=[circ(F+.17,.700,.0055,10) for F in own if a+.2<F<b-.2]+[circ(F+.128,.522,.012,12) for F in own if a<F<b-.2 and 0]
            top=[(a,FL-.003),(b,FL-.003),(b,.60 if ends else zt),(b-.12,zt),(a,zt)]
            out.append(plate('longstrut',top,H,s*.460,s*.470,'X',g,.0012))
            out.append(weld('longstrut',[V(s*.457,a+.02,FL+.004),V(s*.457,min(b,2.55),FL+.004)],.010,g,seed=5+s,step=.006))
        for F in own:
            if -.85<F<2.5: out.append(weld('bearing',ringpts(V(s*.471,F,hz),(1,0,0),.080,36),.012,g,seed=int(F*50)+9,closed=True,step=.004))
        # thin inner strips of the front half
        out.append(B('innerstrut',s*.342,s*.350,1.185,2.60,FL-.002,.690,g,.001))
        out.append(B('gearstrut',s*.196,s*.206,2.36,2.60,FL-.002,.640,g,.001))
    for F in CR:
        o=[(-.901,FL-.002),(-.901,.717),(-.765,.652),(.765,.652),(.901,.717),(.901,FL-.002),(.865,FL-.002),(.862,FL+.026),(.840,FL+.044),(-.840,FL+.044),(-.862,FL+.026),(-.865,FL-.002)]
        o=[(-.901,FL+.050),(-.901,.717),(-.765,.652),(.765,.652),(.901,.717),(.901,FL+.050),(.868,FL+.046),(.852,FL+.028),(.848,FL-.002),(-.848,FL-.002),(-.852,FL+.028),(-.868,FL+.046)]
        H=[rrect(-.600,-.545,.560,.605,.02)] if F>.6 else []
        if F>1: H.append(circ(-.565,.585,.030,24)) if 0 else None
        out.append(plate('crossstrut',o,H,F-.005,F+.005,'F',g,.0012))
        out.append(B('joint',.310,.380,F-.016,F+.016,.560,.660,g,.004));out.append(weld('joint',[V(.310,F+.016,.565),V(.310,F+.016,.655),V(.380,F+.016,.655),V(.380,F+.016,.565)],.009,g,seed=int(F*9),step=.003))
        for s in(1,-1):
            for x in(.455,.475): out.append(weld('interlock',[V(s*x,F+.007,FL+.01),V(s*x,F+.007,.648)],.011,g,seed=int(F*30)+s,step=.004))
            out.append(weld('strutfoot',[V(s*.50,F+.008,FL+.003),V(s*.83,F+.008,FL+.003)],.011,g,seed=int(F*31)+s,step=.005))
    for F,x in((.127,.115),(.127,-.310),(.687,.115),(.687,-.310),(1.157,.20),(1.157,-.20)):      # small angle tabs with a bolt hole
        d=1 if F<.6 or F>1 else -1;out.append(plate('tab',rrect(x-.022,x+.022,F-.022,F+.022,.005),[circ(x,F,.006,14)],.646,.652,'Z',g,.001))
    out.append(B('flatbar',-.694,-.636,.150,1.180,.653,.660,g,.0012))
    # two flat air ducts on the belly, flanged front end of the wide one, branch up to the fan
    def duct(x0,x1,F0,F1): return plate('duct',[(x0,FL-.001),(x0,FL+.034),(x0+.006,FL+.040),(x1-.006,FL+.040),(x1,FL+.034),(x1,FL-.001)],[],F0,F1,'F',g,.001)
    out.append(duct(-.137,-.042,-.90,.300));out.append(duct(.006,.145,-.90,.800))
    for F in(-.62,-.15,.42):
        out.append(B('ductstrap',-.001,.152,F-.010,F+.010,FL+.037,FL+.0425,g,.0008))
        if F<.3: out.append(B('ductstrap',-.144,-.035,F-.010,F+.010,FL+.037,FL+.0425,g,.0008))
    fl=[(.0755+.062*math.copysign(abs(math.cos(t))**.8,math.cos(t)),.768+.040*math.sin(t)) for t in(2*pi*k/40 for k in range(40))]
    out.append(plate('ductflange',fl,[circ(.0755,.768,.031,28),circ(.029,.768,.005,10),circ(.122,.768,.005,10)],FL+.041,FL+.049,'Z',rd,.001))
    for x in(.029,.122): out+=hexh('ductbolt',x,.768,FL+.049,UP,rd,.015,.007)
    # bare pads on the floor plate where fittings bolt on
    for x,F in((.23,.40),(-.24,.40),(.23,.92),(-.24,.92),(.24,-.42),(-.26,-.42),(-.02,.92),(.60,.42),(-.60,1.40),(.60,1.44)):
        out.append(B('floorpad',x-.022,x+.022,F-.018,F+.018,FL-.002,FL+.008,g,.002));out.append(lathe('floorpadhole',[(0,0),(0,.0085),(.0012,.0085),(.0012,0)],V(x,F,FL+.0075),UP,rd,14))
    # front floor drain with its hand wheel (right, between the first two bars)
    x,F=-.593,2.322;out.append(plate('drainring',circ(x,F,.052,40),[circ(x,F,.030,30)],FL-.001,FL+.008,'Z',g,.002));out.append(B('drainbridge',x-.070,x+.070,F-.020,F+.020,FL+.040,FL+.050,g,.002))
    for e in(-1,1): out.append(B('drainleg',x+e*.064-.005,x+e*.064+.005,F-.018,F+.018,FL-.001,FL+.043,g,.001))
    out.append(lathe('drainspindle',[(0,0),(0,.010),(.080,.010),(.080,0)],V(x,F,FL+.005),UP,M['bare'],16));out.append(plate('drainwheel',circ(x,F,.051,48),[circ(x+.028*math.cos(a),F+.028*math.sin(a),.011,16) for a in(.78,2.36,3.93,5.5)],FL+.074,FL+.086,'Z',rd,.003))
    return out
USED_={}
def oilboards(M):
    USED_.clear()
    """four lubrication boards, ten nipples each, on pillars, with their tube bundles run along the wall and the long strut to the bearings"""
    g=M['grey'];out=[];zb=.962
    for s in(1,-1):
        for rear in(1,0):
            rd=M['red'] if rear else g;F0,F1=(-.381,-.229) if rear else (.805,.954);x0,x1=((.518,.718) if s>0 else (.505,.700)) if rear else((.482,.758) if s>0 else (.462,.700));Fm=(F0+F1)/2
            out.append(plate('oilboard',rrect(s*x0,s*x1,F0,F1,.004),[],zb-.005,zb,'Z',rd,.001))
            if rear:
                # floor pillar: L section welded to the long strut, bent tab on top
                out.append(sweep('pillar',[(s*.514,-.352),(s*.514,-.302),(s*.474,-.302)] if s>0 else [(s*.458,-.302),(s*.498,-.302),(s*.498,-.352)],[(0,.690),(.005,.690),(.005,1.002),(0,1.002)],g));out.append(B('pillartab',s*.455,s*.503,-.352,-.300,.997,1.003,g,.001));out+=hexh('pillarbolt',s*.478,-.33,1.003,UP,g,.013,.005)
                out.append(B('pillarlug',s*.496,s*(x0+.030),-.335,-.318,zb-.011,zb-.0045,g,.001));out.append(weld('pillar',[V(s*.500,-.350,.700),V(s*.500,-.306,.700)],.010,g,seed=3,step=.003))
            else:
                out.append(B('oilboardleg',s*x0,s*(x0+.004),F0+.002,F1-.002,.715,zb-.003,g,.001))
                for f in(F0,F1): out.append(plate('oilboardside',[(s*x0,zb-.003),(s*x1,zb-.003),(s*x1,zb-.022),(s*(x0+.055),.830),(s*x0,.745)],[],f+(.0002 if f==F0 else -.0032),f+(.0032 if f==F0 else -.0002),'F',g,.0006))
            for e in(-1,1): out+=hexh('boardbolt',s*(x1-.014),Fm+e*.055,zb,UP,rd,.014,.007)
            if rear:
                for e in(-1,1): out+=hexh('boardbolt',s*(x0+.014),Fm+e*.052,zb,UP,rd,.014,.007)
            cx=(x0+x1)/2-.004;L=[(cx-.046,Fm+e*.042) for e in(-1,0,1)]+[(cx,Fm+e*.032) for e in(-1.5,-.5,.5,1.5)]+[(cx+.046,Fm+e*.042) for e in(-1,0,1)]
            arms=S.TORSION_BARS_F_LEFT if s>0 else S.TORSION_BARS_F_RIGHT;arms=sorted([f for f in arms if -.72<f<1.33],key=lambda f:abs(f-Fm))[:5];lane=[0,0]
            for k,(x,F) in enumerate(sorted(L,key=lambda q:-q[0])):
                p=V(s*x,F,zb);out+=hexh('nipple',s*x,F,zb,UP,rd,.015,.006,rot=k);out.append(lathe('nipple',[(.007,0),(.007,.0042),(.013,.0040),(.0135,.0060),(.0175,.0063),(.0200,.0048),(.0200,0)],p,UP,M['bare'],16))
                out.append(lathe('tubenut',[(0,0),(0,.0065),(.014,.0065),(.016,.0045),(.016,0)],V(s*x,F,zb-.004),(0,0,-1),g,6,25))
                far=k<5;a=arms[k%len(arms)];d=1 if a>Fm else -1;l=k%5;q=(l-2)*.0085;j=noise.noise(Vector((k,s*3+rear,1)))*.010
                u_=USED_.get((s,far,a),0);USED_[(s,far,a)]=u_+1;ae=a+(0,.018,-.018,.036)[u_]
                if far:      # out to the wall, then along it over the flanges
                    xw=.876-.0078*(l%3);zw=.738+.0080*(l//3)+.003*(l%2);out.append(tube('greasetube',[V(s*x,F,zb-.018),V(s*(x+.006),F+j,.89),V(s*(x+.02),F+q*.5,.800+q*.6),V(s*(.5*x+.5*xw),Fm+q*2.2,.765+q*.5),V(s*(xw-.020),Fm+q*2.6+d*.020,zw+.008),V(s*xw,Fm+q*2+d*.055,zw),V(s*xw,.5*(Fm+a)+j,zw),V(s*xw,a-d*.050,zw),V(s*.868,ae-d*.012,zw-.002),V(s*.868,ae,.727)],.0034,g,8,step=.014))
                    out.append(lathe('tubeend',[(0,0),(0,.0070),(.010,.0070),(.012,.0045),(.012,0)],V(s*.868,ae,.7215),UP,g,6,25))
                else:        # in to the long strut, then on its upper edge to the inner bearings
                    xw=.4790+.0078*(l%3);zw=.6965+.0076*(l//3);out.append(tube('greasetube',[V(s*x,F,zb-.018),V(s*(x-.004),F+j,.89),V(s*(x-.012),F+q*.5,.810+q*.6),V(s*(.45*x+.55*xw),Fm+q*2.2,.765+q*.4),V(s*(xw+.012),Fm+q*2.6+d*.020,zw+.016),V(s*xw,Fm+q*2+d*.055,zw),V(s*xw,.5*(Fm+a)+j*.5,zw),V(s*xw,a-d*.045,zw),V(s*.505,ae-d*.014,zw+.002),V(s*.505,ae,.694)],.0034,g,8,step=.014))
                    out.append(lathe('tubeend',[(0,0),(0,.0065),(.009,.0065),(.011,.0042),(.011,0)],V(s*.505,ae,.6865),UP,g,6,25))
    return out
def absorbers(M):
    """shock absorbers HT 90 on the first swing arm of each side (the rear pair stands in the engine room), after the German drawing 605 mm open, 160 mm stroke"""
    g,b,br,rd=M['grey'],M['bare'],M['copper'],M['red'];out=[]
    for s,Fa,d,Fp,zp,an in((1,S.TORSION_BARS_F_LEFT[0],1,1.7460,1.044,27),(-1,S.TORSION_BARS_F_RIGHT[0],-1,2.390,1.175,8)):      # pins: left from the disc outside; right between 04/20 (hull stripped, pin and lever eye bare, z 1.16) and 03/04 (absorber fitted: eye with its nut, z 1.195)
        z0=S.TORSION_BAR_Z;o0=V(s*.900,Fa,z0);ax=side(-s);xc=.768;pin=V(s*xc,Fp,zp);R=.196;t=math.radians(an);eye=V(s*xc,Fa+d*R*math.cos(t),z0+R*math.sin(t))
        # collar of the lever on the arm tube, splined clamping ring
        out.append(lathe('leverhub',[(.090,.058),(.090,.074),(.094,.078),(.172,.078),(.176,.074),(.176,.058)],o0,ax,g,48,closed=True));out.append(lathe('leverring',[(.1775,.058),(.1775,.076),(.180,.079),(.214,.079),(.217,.076),(.217,.058)],o0,ax,g,48,closed=True))
        for k in range(12): a=2*pi*k/12;out.append(boxo('leverringtooth',Matrix.Translation(o0+ax*.197+(V(0,math.cos(a),math.sin(a)))*.0795)@Matrix.Rotation(-a if 0 else a,4,'X'),(.022,.016,.008),g,.002)) if 0 else None
        e=(eye-V(s*xc,Fa,z0)).normalized();n_=Vector((0,-e.z,e.y));Q=[(.05,.052),(.12,.036),(R,.034)];fr=Matrix((Vector((1,0,0)),e,n_)).transposed();
        pr=[(r_,w_) for r_,w_ in Q]+[(r_,-w_) for r_,w_ in Q[::-1]];bm=bmesh.new();base=V(s*xc,Fa,z0);rows=[[bm.verts.new(base+e*r_+n_*w_+Vector((h,0,0))) for r_,w_ in pr] for h in(-.024,.024)]
        bm.faces.new(rows[0]);bm.faces.new(rows[1][::-1])
        for i in range(len(pr)): bm.faces.new((rows[0][i],rows[1][i],rows[1][(i+1)%len(pr)],rows[0][(i+1)%len(pr)]))
        bmesh.ops.bevel(bm,geom=bm.edges[:],offset=.008,segments=3,profile=.5,affect='EDGES');bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('lever',bm,g);fsm(o,40);out.append(o)
        out.append(lathe('levereye',[(-.036,.026),(-.036,.040),(-.033,.043),(.033,.043),(.036,.040),(.036,.026)],eye,LEFT,g,40,closed=True));out.append(lathe('leverbush',[(-.0385,.020),(-.0385,.0265),(.0385,.0265),(.0385,.020)],eye,LEFT,br,36,closed=True));out.append(lathe('leverpin',[(-.064,0),(-.064,.018),(-.061,.0205),(.061,.0205),(.064,.018),(.064,0)],eye,LEFT,b,32))
        out.append(tube('greasetap',[base+e*.100+n_*.040,base+e*.100+n_*.056],.007,rd,12,smooth=False))
        # the damper: fork, valve body 135 mm, cylinder, piston rod with its sleeve, bronze eye on the wall pin
        u=(pin-eye).normalized();w=u.cross(LEFT).normalized();L=(pin-eye).length;A=lambda a,h=0:eye+u*a+LEFT*h
        for h in(-1,1):
            P=[(.045*math.cos(q),.045*math.sin(q)) for q in np.linspace(pi/2,1.5*pi,14)]+[(.102,-.045),(.102,.045)];M4=Matrix((u,LEFT*h,w)).transposed().to_4x4();M4=Matrix.Translation(A(0,h*.047))@M4;o=plate('fork',P,[],0,.014,M4,b if 0 else g,.003);outward(o);out.append(o);out.append(lathe('forkboss',[(.012,.0),(.012,.026),(.018,.026),(.020,.023),(.020,0)],A(0,h*.047),LEFT*h,br,32))
            for q in(-1,1): out.append(lathe('forkbolt',[(.013,0),(.013,.0065),(.018,.0055),(.018,0)],A(.080,h*.047)+w*q*.019,LEFT*h,b,6,25))
        Lb=L-.150 if L<.50 else .31
        out.append(lathe('damper',[(.098,0),(.098,.058),(.102,.0675),(.148,.0675),(.151,.064),(.153,.0605),(.156,.0605),(.176,.0675),(L-.100,.0675),(L-.0985,.0685),(L-.078,.0685),(L-.075,.066),(L-.072,.060),(L-.068,.060),(L-.068,0)],eye,u,g,64));out.append(lathe('damperrod',[(L-.070,0),(L-.070,.013),(L-.040,.013),(L-.040,0)],eye,u,b,24));out.append(tube('damperplug',[A(L-.069)+w*.040,A(L-.055)+w*.040],.010,g,6,smooth=False))
        out.append(lathe('dampereye',[(-.042,.036),(-.042,.049),(-.037,.053),(.030,.055),(.042,.050),(.042,.036)],pin,LEFT,g,48,closed=True));out.append(lathe('damperbush',[(-.0445,.030),(-.0445,.0365),(.0445,.0365),(.0445,.030)],pin,LEFT,br,40,closed=True))
        # wall pin: stepped axle cast on a flange welded into the wall, big nut
        out.append(lathe('wallpin',[(-.003,0),(-.003,.080),(.008,.078),(.014,.066),(.050,.056),(.080,.050),(.083,.032),(.1775,.0315),(.1790,.0240),(.208,.0240),(.211,.0210),(.211,0)],V(s*.900,Fp,zp),ax,g,48));out+=hexh('wallpinnut',s*(.900-.1775),Fp,zp,ax,b,.050,.022);out.append(weld('wallpin',ringpts(V(s*.898,Fp,zp),ax,.083,48),.015,g,seed=5+s,closed=True,step=.004))
        out.append(lathe('greasetap',[(0,0),(0,.008),(.012,.008),(.013,.005),(.020,.0055),(.021,0)],pin+w*.053-LEFT*s*.02,w,rd,14))
    # sheet guard over the lower end of the right-hand one, for the feet of the radio operator
    F=S.TORSION_BARS_F_RIGHT[0]-.196*math.cos(math.radians(8));o=sweep('damperguard',[(-.890,F-.090),(-.677,F-.090),(-.660,F-.073),(-.660,F+.085)],[(0,.640),(.004,.640),(.004,.835),(0,.835)],g);out.append(o)
    for z in(.665,.800): out+=hexh('guardbolt',-.6555,F+.066,z,LEFT,g,.012,.006)
    return out
# ------------------------------------------------------------------ 2. U-beams, crew floor
def beams(M):
    g=M['grey'];rd=M['red'];out=[];zt=S.FLOOR_BEAM_TOP_Z;zb=zt-.050
    for s in(1,-1):
        x0,x1=.717,.681;pr=[(x0,zb+.002),(x0-.002,zb),(x1,zb),(x1,zb+.0055),(x0-.007,zb+.0065),(x0-.007,zt-.0065),(x1,zt-.0055),(x1,zt),(x0-.002,zt),(x0,zt-.002)]
        out.append(plate('ubeam',[(s*a,b) for a,b in pr],[],-.716,1.305,'F',g,.0005))
        out.append(B('beamtab',s*.679,s*.719,-.719,-.655,zb-.0075,zb-.0005,g,.001));out.append(B('beamtabdown',s*.679,s*.719,-.719,-.711,zb-.055,zb-.002,g,.001));out.append(weld('beamtab',[V(s*.679,-.713,zb-.056),V(s*.719,-.713,zb-.056)],.009,g,seed=3,step=.003))
        for F0,F1 in((.285,.347),(1.240,1.302)):
            Fm=(F0+F1)/2;out.append(B('brackettop',s*.680,s*.897,F0,F1,zb-.0075,zb-.0005,g,.002));out.append(B('bracketback',s*.889,s*.896,F0,F1,.722,zb-.001,g,.002))
            out.append(plate('gusset',[(s*.891,.735),(s*.891,zb-.004),(s*.700,zb-.004)],[],Fm-.003,Fm+.003,'F',g,.0008));out.append(weld('gusset',[V(s*.705,Fm+.005,zb-.010),V(s*.885,Fm+.005,zb-.010),V(s*.885,Fm+.005,.745)],.008,g,seed=int(F0*20)+s,step=.003))
            out.append(plate('wallpad',rrect(F0-.012,F1+.012,.705,.970,.004),[],s*.901,s*.8955,'X',g,.002));out.append(weld('wallpad',[V(s*.899,F0-.012,.706),V(s*.899,F0-.012,.969),V(s*.899,F1+.012,.969),V(s*.899,F1+.012,.706)],.012,g,seed=int(F0*13)+s,closed=True,step=.004))
            for z in(.745,.835,.935):
                for e in(-1,1): out+=hexh('bracketbolt',s*.889,Fm+e*.019,z,side(-s),g,.019,.009,rot=z*9)
            for e in(-1,1): out+=hexh('beambolt',s*.695,Fm+e*.016,zb+.006,UP,g,.015,.007)
    # sheet cover over the front end of each beam (behind the driver), with its square window
    for s in(-1,):
        out.append(plate('beamcover',[(s*.560,.735),(s*.560,1.004),(s*.892,1.004),(s*.892,.735)],[rrect(s*.640,s*.735,.85,.93,.003)],1.318,1.321,'F',g,.0006));out+=screw('beamcoverbolt',s*.875,1.321,.76,FWD,g,.006)
    return out
def clipline(P,holes,p,d,m):
    """pieces of the line p+t*d that lie inside polygon P but outside the holes, shrunk by m"""
    T=[]
    for Q in [P]+holes:
        for i in range(len(Q)):
            a=Q[i];b=Q[(i+1)%len(Q)];ex,ey=b[0]-a[0],b[1]-a[1];D=d[0]*ey-d[1]*ex
            if abs(D)<1e-12: continue
            t=((a[0]-p[0])*ey-(a[1]-p[1])*ex)/D;u=((a[0]-p[0])*d[1]-(a[1]-p[1])*d[0])/D
            if 0<=u<1: T.append(t)
    T.sort();return [(a+m,b-m) for a,b in zip(T[::2],T[1::2]) if b-a>2*m+.004]
def tread(n,P,holes,z,M,margin=.0018,t=.005,long_x=True):
    """diamond plate: 25 mm across, 50 mm along the long diagonal, raised ribs"""
    out=[plate(n,P,holes,z-t,z,'Z',M['tread'],.0012)];bm=bmesh.new();xs=[p[0] for p in P];fs=[p[1] for p in P]
    for sg in(1,-1):
        zr=z+.0016-(.0003 if sg<0 else 0)          # the two rib families must not lie in one plane where they cross
        d=Vector((1,.5*sg)) if long_x else Vector((.5*sg,1));d.normalize();nn=Vector((-d.y,d.x));k0=min(Vector(p).dot(nn) for p in P);k1=max(Vector(p).dot(nn) for p in P);st=.025*abs((nn.y if long_x else nn.x));k=math.ceil(k0/st)*st
        while k<k1:
            p=nn*k
            for a,b in clipline(P,[circ(sum(q[0] for q in h)/len(h),sum(q[1] for q in h)/len(h),.004+max((Vector(q)-Vector(h[0])).length for q in h)/2,20) for h in holes],p,d,margin):
                R=[]
                for t_,e in((a,.005),(b,-.005)):
                    lo=p+d*t_;hi=p+d*(t_+e);R.append([bm.verts.new(V(q.x,q.y,h)) for q,h in((lo+nn*.0044,z-.0006),(hi+nn*.0016,zr),(hi-nn*.0016,zr),(lo-nn*.0044,z-.0006))])
                A,C=R
                for j in range(4): bm.faces.new((A[j],A[(j+1)%4],C[(j+1)%4],C[j]))
                bm.faces.new(A);bm.faces.new(C)
            k+=st
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n+'ribs',bm,M['tread']);sm(o,60);out.append(o);return out
def arc(r,a0,a1,n=40):
    """points (x,F) on a circle round the turret axis; angle 0 = left, 90 = front"""
    return [(r*math.cos(math.radians(a0+(a1-a0)*k/n)),TF+r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
def onarc(r,x=None,F=None,sgn=1):
    if x is not None: return TF+sgn*math.sqrt(r*r-x*x)
    return sgn*math.sqrt(r*r-(F-TF)**2)
def crewfloor(M):
    g=M['grey'];rd=M['red'];out=[];z=CZ;zf=z+.005;R=.748;Fr=FW+.005
    def frame_(path,closed=True): out.append(sweep('floorframe',path,Lprof(.040,.040,.005,zf-.040),g,closed))
    def seam(a,b): out.append(weld('frame',[V(a[0],a[1],zf-.003),V(b[0],b[1],zf-.003)],.006,g,seed=int(abs(a[0]*99)),step=.003))
    # ---- rear corner frames (outer edge on the U-beam, open to the arc), panels with a finger hole
    for s in(1,-1):
        x0,x1=(.504,.714) if s>0 else(.500,.714);r=R-.006;F1=onarc(r,x=x1-.012,sgn=-1);F0=onarc(r,x=x0,sgn=-1);A=math.degrees(math.atan2(F0-TF,s*x0));C=math.degrees(math.atan2(F1-TF,s*(x1-.012)))
        path=[(s*x1,Fr),(s*x1,F1+.004),(s*(x1-.012),F1)]+arc(r,C,A,14)[1:]+[(s*x0,Fr)]
        path=path if s*area(path)>0 and s>0 else (path if area(path)>0 else path[::-1]);frame_(path)
        P=offs(path,.0075);hole=circ(s*.6115,-.4615,.0135,24);out+=tread('floorpanel',P,[hole],z,M)
        for x,F in((x1-.022,-.66),(x1-.022,-.12),(x0+.022,-.66),(x0+.022,-.40)): out+=hexh('framebolt',s*x,F,zf-.035,UP,g,.013,.005)
        # storage box hung under the frame
        a,b=(.529,.672) if s>0 else (.560,.669);out.append(sweep('cornerbox',[(s*a,-.700),(s*b,-.700),(s*b,-.392),(s*a,-.392)] if s>0 else [(s*b,-.700),(s*a,-.700),(s*a,-.392),(s*b,-.392)],[(0,.735),(.002,.735),(.002,1.004),(0,1.004)],g,True));out.append(B('cornerboxfloor',s*a,s*b,-.700,-.392,.735,.737,g,.0005))
    # ---- rear centre panel, 1.00 wide, raised lip and rod notch at the firewall
    hw=.494;r=R;Fc=onarc(r,x=hw,sgn=-1);A=math.degrees(math.atan2(Fc-TF,hw));nx0,nx1,nF=.115,.192,-.590
    P=[(-hw,Fr),(nx0,Fr),(nx0,nF),(nx1,nF),(nx1,Fr),(hw,Fr)]+arc(r,A,-180-A,48);out+=tread('floorcentre',P,[],z,M,.008)
    out.append(sweep('floorlip',[(-hw,Fr),(nx0,Fr),(nx0,nF),(nx1,nF),(nx1,Fr),(hw,Fr)],[(0,z-.030),(.005,z-.030),(.005,z+.018),(.0035,z+.020),(.0015,z+.020),(0,z+.018)],g))
    for s in(1,-1): out.append(B('floorbend',s*(hw-.0025),s*(hw+.0025),Fr,Fc-.01,z-.028,z-.0005,g,.001))
    out.append(sweep('floorarc',arc(r,-180-A,A,48)[::-1] if 0 else arc(r,A,-180-A,48),[(-.0005,z-.036),(.0045,z-.036),(.0045,z+.0035),(.003,z+.0045),(.001,z+.0045),(-.0005,z+.003)],g))
    # ---- front frame: two big panels, the bridge over the gearbox end, the corner panels and the small treads along the arc
    Fa,Fb=1.026,1.327
    cut_=GEARBOX_REAR<1.29;xl,xr=(.226,-.284) if cut_ else(.154,-.236)
    for x0,x1 in((xl,.714),(-.714,xr)):
        path=[(x0,Fa),(x1,Fa),(x1,Fb),(x0,Fb)];frame_(path);hx=(x0+x1)/2;out+=tread('frontpanel',offs(path,.0075),[circ(hx,(Fa+Fb)/2,.0135,24)],z,M)
        for x,F in((x0+.02,Fa+.06),(x0+.02,Fb-.06),(x1-.02,Fa+.06),(x1-.02,Fb-.06)): out+=hexh('framebolt',x,F,zf-.035,UP,g,.013,.005)
    if cut_: path=[(xr+.006,Fa),(xl-.006,Fa),(xl-.006,GEARBOX_REAR-.012),(xr+.006,GEARBOX_REAR-.012)]
    else: path=[(-.230,Fa),(.148,Fa),(.148,Fb-.030),(.045,Fb-.030),(.018,Fb-.052),(-.100,Fb-.052),(-.127,Fb-.030),(-.230,Fb-.030)]
    frame_(path);out+=tread('midpanel',offs(path,.0075),[],z,M)
    Fe=.653
    for s in(1,-1):
        r=R;xe=onarc(r,F=Fe+.028);a1=math.degrees(math.atan2(Fe+.028-TF,s*xe));xi=.405;a0=math.degrees(math.atan2(onarc(r,x=xi)-TF,s*xi))
        path=[(s*.714,Fa-.006),(s*.714,Fe),(s*.690,Fe)]+arc(r,a1,a0,16)+[(s*xi,Fa-.006)];path=path if area(path)>0 else path[::-1];frame_(path);out+=tread('frontcorner',offs(path,.0075),[circ(s*.610,.895,.0135,24)],z,M)
        P=[(s*(xi-.006),Fa-.006),(s*(xi-.006),onarc(r,x=xi-.006))]+arc(r,a0+(3 if s>0 else -3)*.3,90+s*-8 if 0 else (82 if s>0 else 98),14)+[(s*.100,Fa-.006)];P=P if area(P)>0 else P[::-1];out+=tread('fronttread',P,[],zf,M,.004)
    out.append(sweep('frontarc',arc(R,56,124,40)[::-1],[(-.0005,zf-.045),(.0045,zf-.045),(.0045,zf+.003),(.003,zf+.0045),(.001,zf+.0045),(-.0005,zf+.003)],g))
    return out
# ------------------------------------------------------------------ 3. batteries and floor bins
def batteries(M):
    g,bk=M['grey'],M['black'];out=[]
    for x0,x1,F0,F1,z0,z1 in S.BATTERIES:
        s=1 if x0>0 else -1;out.append(plate('batterytray',rrect(x0,x1,F0,F1,.004),[rrect((x0+x1)/2-.0975,(x0+x1)/2+.0975,F0+.080,F1-.080,.006)],z0,z0+.005,'Z',g,.001))
        out.append(sweep('batterytrayrim',[(x0,F0),(x1,F0),(x1,F1),(x0,F1)],[(0,z0),(.004,z0),(.004,z0+.039),(.003,z0+.040),(0,z0+.039)],g,True))
        fi=F0+.16;leg=[(x0+.10,FL),(x0+.10,z0-.004),(x1-.10,z0-.004),(x1-.10,FL)]
        for a,b in((x0+.085,x0+.115),(x1-.115,x1-.085)): out.append(B('batteryleg',a,b,fi-.018,fi+.018,FL-.001,z0+.001,g,.002));out.append(B('batteryfoot',a-.012,b+.012,fi-.026,fi+.026,FL-.002,FL+.008,g,.002))
        # the accumulator itself: black case with six cells, rim, vent plugs, posts
        a,b,c,d=x0+.028,x1-.028,F0+.030,F1-.030;zc=z0+.205;out.append(B('battery',a,b,c,d,z0+.004,zc,M['blackgloss'],.006,3))
        for k in range(6):
            f=c+.012+(d-c-.024)*(k+.5)/6;h=(d-c-.024)/12-.004;out.append(B('cell',a+.012,b-.012,f-h,f+h,zc-.004,zc+.009,bk,.003))
            out.append(lathe('vent',[(0,0),(0,.013),(.008,.013),(.011,.010),(.011,0)],V((a+b)/2,f,zc+.008),UP,M['bakelite'],6,25));e=1 if k%2 else -1
            for sg in(1,-1): out.append(lathe('post',[(0,0),(0,.010),(.012,.009),(.012,0)],V((a+b)/2+sg*.075,f,zc+.008),UP,M['bare'],18))
            if k<5:
                f2=c+.012+(d-c-.024)*(k+1.5)/6;out.append(B('link',(a+b)/2+e*.075-.009,(a+b)/2+e*.075+.009,f-.010,f2+.010,zc+.016,zc+.021,M['bare'],.001))
        for f in(F0+.140,F0+.380):
            for e in(x0+.014,x1-.014): out.append(lathe('batteryrod',[(0,0),(0,.0045),(z1-z0-.006,.0045),(z1-z0-.005,0)],V(e,f,z0+.004),UP,M['bare'],12));out+=hexh('rodnut',e,f,zc+.0252,UP,g,.013,.007)
            out.append(B('holdbar',x0+.004,x1-.004,f-.013,f+.013,zc+.0165,zc+.0225,g,.001)) if 0 else out.append(sweep('holdbar',[(x0+.004,zc+.022),(x1-.004,zc+.022)],[(0,f-.012),(.003,f-.012),(.003,f+.012),(0,f+.012)],g,plane='F'))
        f=d-.05
        for sg in(1,-1):
            q=V((a+b)/2+sg*.075,f+.01,zc+.022);out.append(lathe('clamp',[(-.008,.010),(-.008,.017),(.008,.017),(.008,.010)],q,UP,M['bare'],20,closed=True));w=(a+b)/2+sg*.075;LX_=.156+.0185*((0 if s>0 else 2)+(sg>0))
            out.append(tube('batterycable',[q+Vector((0,-.010,0)),V(w,f+.075,zc+.018),V(w-s*.03,f+.115,zc-.05),V(w-s*.05,f+.135,.70),V(w-s*(.06+.02*sg),f+.20,.672),V(LX_+.030 if s>0 else .02,(.110 if s>0 else .060)-.022*sg,.670),V(LX_,.150+.02*sg,.664),V(LX_,.290,.660),V(LX_,.365,.655),V(LX_,.400,.620),V(LX_,.407,.560),V(LX_,.407,.522)],.0085,M['hose'],12))
    return out
def openbox(n,P,z0,z1,M,rim=True,t=.002):
    """sheet box from a plan polygon, open at the top, with a rim strip and rivets"""
    g=M['grey'];P=P if area(P)>0 else P[::-1];out=[sweep(n,P,[(0,z0),(t,z0),(t,z1),(0,z1)],g,True),plate(n+'floor',P,[],z0,z0+t,'Z',g,.0006)]
    if rim:
        out.append(sweep(n+'rim',P,[(-.0030,z1-.0245),(-.0025,z1-.025),(.0002,z1-.025),(.0002,z1+.0005),(.0045,z1+.0005),(.005,z1+.001),(.005,z1+.0025),(.0045,z1+.003),(-.002,z1+.003),(-.003,z1+.002)],g,True))
    m=len(P)
    for i in range(m):
        a,b=Vector(P[i]),Vector(P[(i+1)%m]);d=b-a;L=d.length;nn=Vector((d.y,-d.x)).normalized();k=max(2,round(L/.12))
        for z in(z0+.016,(z0+z1)/2,z1-.013):
            for j in range(k):
                q=a+d*((.018+(L-.036)*j/(k-1))/L)+nn*(.003 if z>z1-.02 else 0);out+=rivet(n+'rivet',V(q.x,q.y,z),V(nn.x,nn.y,0),g,.0038)
    return out
def strap(n,pts,w,mat,side_,t=.0028):
    """webbing or leather belt along pts, width w along side_"""
    P=smooth_path(pts,.012);sd=Vector(side_).normalized();return gsheet(n,lambda u,v:P[int(u)]+sd*v,range(len(P)),[-w/2,-w/2+.002,0,w/2-.002,w/2],t,mat,50)
def cradle(n,x0,x1,axes,za,r,F0,F1,mat,zlow,crest,bev=.002):
    """transverse board or rail with a shallow round seat under every round"""
    T=[(x0,zlow)];N=90;top=[]
    for k in range(N+1):
        x=x0+(x1-x0)*k/N;z=crest
        for a in axes:
            if abs(x-a)<r: z=min(z,za-math.sqrt(r*r-(x-a)**2))
        top.append((x,max(z,zlow+.004)))
    P=[(x0,zlow)]+top+[(x1,zlow)];return plate(n,P,[],F0,F1,'F',mat,bev,40)
def bins(M):
    g,w=M['grey'],M['wood'];out=[]
    (a0,a1,f0,f1,z0,z1),(b0,b1,e0,e1,_,_)=S.BIN_J;out+=openbox('binJ',[(b0,e0),(b1,e0),(b1,f0),(a1,f0),(a1,f1),(a0,f1),(a0,e1),(b0,e1)],z0,z1,M)
    # bin J: wooden racks and end boards, six rounds in three stacks of two, webbing belts
    st=[(-.400,1),(-.5325,-1),(-.6445,-1)];r=.0515
    for x,d in st:
        lo,hi=((.030,.950) if d>0 else(-.190,.730))
        for F in(lo+.12,hi-.30): out.append(cradle('binrack',x-.055,x+.055,[x],z0+.0597,.0520,F-.012,F+.012,w,z0+.002,z0+.034))
        F=lo+.21 if d>0 else hi-.21;out.append(strap('binbelt',[V(x-.054,F,z0+.05),V(x-.056,F,z0+.17),V(x-.035,F,z0+.226),V(x,F,z0+.231),V(x+.035,F,z0+.226),V(x+.056,F,z0+.17),V(x+.054,F,z0+.05)],.028,M['canvas'],FWD));out+=buckle('beltbuckle',V(x+.012,F,z0+.233),UP,LEFT,.030,M['bare'])
    out.append(B('endboard',a0+.004,a1-.004,f1-.016,f1-.004,z0+.004,z1-.028,w,.002));out.append(B('endboard',b0+.004,b1-.004,e0+.004,e0+.012,z0+.004,z1-.028,w,.002));out.append(B('endboard',a1-.004,a0+.004,f0+.003,f0+.008,z0+.004,z1-.028,w,.002))
    (a0,a1,f0,f1,z0,z1),(b0,b1,e0,e1,_,_)=S.BIN_FLOOR_LEFT;out+=openbox('binL',[(a0,f0),(a1,f0),(a1,e1),(b0,e1),(b0,e0),(a0,e0)],z0,z1,M)
    for F in(.02,.50): out.append(B('bintab',.7125,.745,F-.02,F+.02,z1-.004,z1-.001,g,.001)) if 0 else None
    # stowage lying in the left bin: two rolled tarpaulin straps, a tool roll, spare track pin box: plain canvas rolls only
    out.append(lathe('toolroll',[(0,0),(0,.040),(.006,.052),(.05,.055),(.30,.056),(.42,.052),(.427,.040),(.427,0)],V(.52,.12,z0+.058),FWD,M['canvas'],28));out.append(lathe('toolroll',[(0,0),(0,.035),(.006,.044),(.18,.047),(.33,.044),(.336,.034),(.336,0)],V(.635,.16,z0+.05),FWD,M['canvas'],28))
    for x,F,r in((.52,.22,.0575),(.52,.44,.0575),(.635,.25,.0485),(.635,.40,.0485)): out.append(lathe('rollstrap',[(-.011,r-.004),(-.011,r),(.011,r),(.011,r-.004)],V(x,F,z0+(.058 if x<.6 else .05)),FWD,M['leather'],28,closed=True))
    return out
def buckle(n,p,out_,along,w,mat):
    """small square roller buckle, plane normal out_, strap runs along `along`"""
    a=Vector(along).normalized();o=Vector(out_).normalized();c=a.cross(o);p=Vector(p);h=w/2+.004;l=.013
    return [tube(n,[p-a*l-c*h,p+a*l-c*h,p+a*l+c*h,p-a*l+c*h],.0018,mat,8,closed=True,smooth=False),tube(n,[p-a*l,p+a*l+o*.002],.0014,mat,6,smooth=False)]
# ------------------------------------------------------------------ 4. side boxes E-H: measured in 03/23 (left rear one), the others are its mirror images
def latch(n,p,out_,down,M):
    """toggle latch: strap on the lid with two rivets, wire loop, lever with a long D ring hanging down"""
    g=M['grey'];o=Vector(out_).normalized();d=Vector(down).normalized();c=d.cross(o);p=Vector(p);L=[];T=lambda a,b,h:p+c*a+d*b+o*h
    L.append(boxo(n,Matrix((c,d,o)).transposed().to_4x4(),(.022,.030,.003),g,.001));L[-1].data.transform(Matrix.Translation(T(0,.010,.0025)))
    L.append(tube(n,[T(-.012,.020,.006),T(.012,.020,.006)],.004,g,10,smooth=False));L.append(tube(n,[T(x,y,.0085) for x,y in((-.010,.020),(-.011,.030),(-.011,.046),(-.007,.050),(.007,.050),(.011,.046),(.011,.030),(.010,.020),(.006,.016),(-.006,.016))],.0021,g,8,closed=True,smooth=False))
    L.append(boxo(n,Matrix((c,d,o)).transposed().to_4x4(),(.015,.034,.004),g,.0015));L[-1].data.transform(Matrix.Translation(T(0,.046,.0085)))
    for e in(-1,1): L.append(lathe(n,[(-.003,0),(-.003,.005),(.003,.005),(.003,0)],T(e*.011,.040,.006),c,g,10))
    L.append(boxo(n,Matrix((c,d,o)).transposed().to_4x4(),(.034,.040,.0025),g,.001));L[-1].data.transform(Matrix.Translation(T(0,.045,.0012)))
    L.append(tube(n,[T(x,y,.0095+.0025*(y-.05)/.04) for x,y in((-.0065,.052),(-.0085,.060),(-.0085,.082),(-.005,.088),(.005,.088),(.0085,.082),(.0085,.060),(.0065,.052))],.0022,g,8,closed=True,smooth=False));return L
def sidebox(M):
    """left rear box in vehicle coordinates; returns the list"""
    g=M['grey'];out=[];zb,zt=.757,1.190;F0,F1,Fe=-.675,.250,.300;xo=.8975
    def xi(F): return .745+(.044*ss(.02,.05,F)*(F-.035)/(F1-.035) if F>.035 else 0)
    bow=lambda F,z:.0025*noise.noise(Vector((F*4,z*5,3)))+.0035*math.exp(-((F-.02)/.10)**2-((z-1.10)/.12)**2)
    zr=(1.112,1.077,1.005,.90,.83)
    def rib(F,z):
        e=ss(F0+.115,F0+.135,F)*(1-ss(F1-.045,F1-.025,F));h=0
        for c in zr:
            t=abs(z-c)/.0115
            if t<1: h=max(h,.0065*math.sqrt(1-t*t))
        return e*h
    us=knots(F0,F1,.025,(F0+.115,F0+.125,F0+.135,F1-.045,F1-.035,F1-.025,.02,.03,.04,.05));vs=knots(zb,zt-.002,.03,[c+k*.0115 for c in zr for k in(-1.01,-.93,-.7,-.35,0,.35,.7,.93,1.01)])
    out.append(gsheet('sideboxface',lambda F,z:V(xi(F)-rib(F,z)+bow(F,z),F,z),us,vs,.0015,g));out.append(sweep('sideboxends',[(.7475,F0+.0015),(xo,F0+.0015),(xo,F1),(xo-.0,F1+.002)],[(0,zb),(.0015,zb),(.0015,zt-.003),(0,zt-.003)],g))
    out.append(B('sideboxfloor',.7462,xo,F0+.001,F1,zb,zb+.002,g,.0005))
    # flat post at the front end with its own small pressed cap
    out.append(plate('boxpost',[(xi(F1)-.001,F1-.004),(xi(F1)-.003,Fe),(xo-.010,Fe),(xo-.010,F1-.004)],[],zb,zt-.018,'Z',g,.002));cap=[(xi(F1)-.006,F1-.002),(xi(F1)-.008,Fe+.005),(.872,Fe+.005),(.872,F1-.002)]
    out.append(plate('boxcap',cap,[],zt-.028,zt-.012,'Z',g,.0035));out.append(plate('boxcap',offs(cap if area(cap)>0 else cap[::-1],.007),[circ(.832,.276,.0030,10)],zt-.013,zt-.0095,'Z',g,.0012));out.append(weld('boxcap',[V(.875,F1+.003,zt-.010),V(.875,Fe+.003,zt-.010)],.010,g,seed=4,step=.002))
    # lid: pressed centre panel, rolled edges, 25 mm lip; torn and lifted at the front inner corner as in the photo
    def lid(F,q):
        a=xi(F)-.0055-.002*math.exp(-((F-.13)/.07)**2);x=a+(xo+.002-a)*q;d=x-a;p=.0042*ss(.040,.052,d)*(1-ss(.108,.120,d))*(1-ss(F1-.050,F1-.035,F));sag=.0022*noise.noise(Vector((F*5,x*6,1)))-.0035*math.exp(-((F-.10)/.16)**2)*(1-q)
        return V(x,F,zt+p+sag-(.004*(1-ss(0,.006,d))))
    wq=lambda d:d/(xo+.002-.7395);qs=sorted(set([0,.012,.03]+[wq(d) for d in(.02,.040,.044,.048,.052,.08,.108,.112,.116,.120,.14)]+[1]));out.append(gsheet('sideboxlid',lid,us,qs,.0015,g))
    out.append(gsheet('sideboxlip',lambda F,z:V(lid(F,0).x-.0008+.0006*noise.noise(Vector((F*30,z*20,0)))-.004*ss(.0,.09,F)*(1-ss(.17,.25,F))*(1-(z-zt+.028)/.025),F,z+lid(F,0).z-zt+.0025),knots(F0-.001,F1,.012),[zt-.028,zt-.020,zt-.010,zt-.0035],.0015,g))
    out.append(B('lidend',.7405,xo,F0-.003,F0-.0015,zt-.027,zt-.0035,g,.0005))
    for F in(.100,-.205,-.510):      # hinges at the wall
        out.append(tube('lidhinge',[V(xo+.0015,F-.030,zt+.003),V(xo+.0015,F+.030,zt+.003)],.004,g,10,smooth=False));out.append(B('lidhinge',xo-.028,xo,F-.027,F+.027,zt+.0005,zt+.003,g,.0008))
        for a,b in((-.016,-.018),(-.016,.004),(-.008,.018)): out+=rivet('hingerivet',V(xo+a,F+b,zt+.0025),UP,g,.0035)
    for F in(-.070,-.535):
        x=lid(F,0).x;out.append(B('latchstrap',x-.0006,x+.030,F-.010,F+.010,zt-.0005,zt+.0022,g,.0008));out+=rivet('latchrivet',V(x+.010,F,zt+.0015),UP,M['bare'],.003);out+=rivet('latchrivet',V(x+.022,F,zt+.0015),UP,M['bare'],.003);q_=V(x-.0025,F,zt-.003);k_=latch('latch',q_,RIGHT,(0,0,-1),M);move(k_,Matrix.Translation(q_)@Matrix.Diagonal((.95,.84,.84,1))@Matrix.Translation(-q_));out+=k_
    out.append(lathe('stud',[(0,0),(0,.0065),(.004,.006),(.010,.0055),(.012,0)],V(.742,-.605,zt-.035),RIGHT,g,14))
    out.append(plate('boxbracket',[(F0+.012,.985),(F0+.058,.985),(F0+.058,1.005),(F0+.030,1.008),(F0+.012,.990)],[],.7455,.7425,'X',g,.0006));out+=screw('bracketscrew',.7425,F0+.050,1.000,RIGHT,g,.0045)
    # hung on the beam and the wall
    for F in(-.45,.02): out.append(B('boxstay',.716,.748,F-.018,F+.018,1.0005,1.0065,g,.001))
    return out
def sideboxes(M):
    a=sidebox(M);T=Matrix;c=S.TURRET_F+.0405        # front boxes: same box turned end for end about F .3225 and 40 mm higher (the sponson floor rises)
    m=T.Translation((0,0,.040))@T.Translation((0,-.3225,0))@T.Scale(-1,4,(0,1,0))@T.Translation((0,.3225,0));f=dup(a,m)
    for o in f: o.data.flip_normals()
    r=mirrored(a);sh=T.Translation(V(0,.020,0))
    for o in r: o.data.transform(T.Translation(V(0,-.655,0))@T.Diagonal((1,(.955)/(.975),1,1))@T.Translation(V(0,.675,0)))      # 20 mm shorter at the firewall: the bilge pipe comes down there
    return a+f+r+mirrored(f)
# ------------------------------------------------------------------ 5. sponson racks
RX=[1.057,1.179,1.301,1.423]                      # x of the four columns
def RK(name):
    s=1 if 'left' in name else -1;front='front' in name;D=1.120 if front else 0;rev=name=='right_rear'
    pitch,za=(.1175,1.375) if front else (.1255,1.352)
    ff=(lambda f:-.400-f) if rev else (lambda f:f+D)           # local F (of the left rear rack) -> vehicle F
    return s,D,rev,pitch,za,ff
def sfloor(F):
    P=sorted(S.SPONSON_FLOOR_IN);return float(np.interp(F,[p[0] for p in P],[p[1] for p in P]))
def rack(M,name):
    s,D,rev,pitch,za,ff=RK(name);zc0=max(sfloor(ff(-.61)),sfloor(ff(.06)))+.012;iv,g,w,zn=M['rackpaint'],M['grey'],M['wood'],M['rackzinc'];out=[];xi,xo=.985,1.487;X=lambda x:s*x;lay=[za+k*pitch for k in range(4)];d=-1 if rev else 1
    bx=lambda n,x0,x1,a,b,z0,z1,mat,bev=.0015:out.append(B(n,X(x0),X(x1),min(ff(a),ff(b)),max(ff(a),ff(b)),z0,z1,mat,bev));ztop=1.7925
    seat={-.575:.0514,-.220:.0504,.028:.0434}
    for f,r in seat.items():
        zf=min(sfloor(ff(f-.035)),sfloor(ff(f+.035)));hi=max(sfloor(ff(f-.035)),sfloor(ff(f+.035)))
        # one station: ring of U section 80 wide round the rounds (floor, wall, roof), open side out, chamfered at the wall corners as on the rack in the workshop
        zb=hi+.012;xw=1.4885;fs=max(-.040,-.0725 if D else -.040);c_=.030;fl_=.024;fr_=.0105;mid=[(1.0,zb),(xw-c_,zb),(xw,zb+c_),(xw,ztop-c_),(xw-c_,ztop),(1.0,ztop)];inn=[(1.0,zb+.003),(xw-c_-.0012,zb+.003),(xw-.003,zb+c_+.0012),(xw-.003,ztop-c_-.0012),(xw-c_-.0012,ztop-.003),(1.0,ztop-.003)];lip=[(1.0,zb+fl_),(xw-c_-.010,zb+fl_),(xw-fr_,zb+c_+.004),(xw-fr_,ztop-c_-.004),(xw-c_-.004,ztop-fr_),(1.0,ztop-fr_)]
        out.append(plate('rackring',[(X(x),z) for x,z in mid+inn[::-1]],[],ff(f-.040),ff(f+.040),'F',iv,.001))
        for e in(-.0405,.0375): out.append(plate('racklip',[(X(x),z) for x,z in mid+lip[::-1]],[],ff(f+e),ff(f+e+.003),'F',iv,.001))
        for x in(1.03,1.25,1.44): bx('rackfoot',x-.022,x+.022,f-.032,f+.032,zf-.001,zb+.001,iv,.002)
        for x in(1.10,1.38): out+=hexh('rackbolt',X(x),ff(f),ztop-.003,(0,0,-1),iv,.015,.007)
        for z_ in(zb+.045,ztop-.045): out+=hexh('rackbolt',X(xw-.003),ff(f),z_,side(-s),iv,.015,.007)
        for k,z in enumerate(lay):
            hr=min(.024,pitch-r-(.0518 if f<-.1 else .0452)-.0022);low=z-r-.0012-hr;ax=[X(x) for x in RX];top=z-r-.0012
            out.append(B('rackrail',X(xi+.010),X(xo-.013),ff(f)-.030,ff(f)+.030,low,top,zn,.0035,3))      # pressed U rail, straight on top; the rubber chocks part the rounds (workshop photo)
            out.append(lathe('railnose',[(-.0265,0),(-.0265,hr/2-.001),(.0265,hr/2-.001),(.0265,0)],V(X(xi+.010),ff(f),low+hr/2),FWD,zn,16))
            for i in range(5):              # rubber chocks between the rounds, two bright rivets each
                c=RX[0]-.061+.122*i;c=min(max(c,xi+.0125),1.4665);hw=.0170 if i in(1,2,3) else .0075
                out.append(B('railpad',X(c-hw),X(c+hw),ff(f)-.0312,ff(f)+.0312,max(low+.002,top-.012),top+.0095,M['hose'],.0025))
                for e in(-1,1): out+=pin_('padrivet',V(X(c)+e*.52*hw,ff(f)+.004*e,top+.009),UP,M['alu'],.0036);out+=pin_('padrivet',V(X(c)+e*.52*hw,ff(f)-.031*d,top-.0045),V(0,-d,0),M['alu'],.0028) if i in(1,2,3) else []
            if f==-.575: out.append(cradle('rackwood',X(xi+.008),X(xo-.02),ax,z-.0010,r+.0006,ff(f)-.054*d-.0105,ff(f)-.054*d+.0105,w,low+.001,z-r+.010))
            if f<0:       # hinged wire clips beside the rail
                fc=ff(f+.045);out.append(B('clampjaw',X(xi+.002),X(xi+.046),ff(f+.045)-.014,ff(f+.045)+.014,low+.001,low+.004,iv,.001)) if f>-.5 else None;out.append(tube('cliprod',[V(X(xi+.003),fc,low+hr/2),V(X(xo-.02),fc,low+hr/2)],.0032,zn,8,smooth=False))
                for i,x in enumerate(RX):
                    for e in(-1,1):
                        xx=X(x+e*.0585);t=.5+.35*((i*7+k*3+e)%3)/2;L=[(-.012,0,.0),(-.012,.004,.016),(-.012,.010,.030),(-.006,.013,.037),(.006,.013,.037),(.012,.010,.030),(.012,.004,.016),(.012,0,0)]
                        out.append(tube('clip',[V(xx+a*.35,fc+a*.9,low+hr/2+b) for a,_,b in L],.0019,M['bare'],8,smooth=False))
                    out.append(B('clipknuckle',X(x+.0585)-.010,X(x+.0585)+.010,fc-.006,fc+.006,low+.001,low+hr-.001,zn,.002))
    for k,z in enumerate(lay):              # tie tubes between the frames
        for x in(1.1105,1.4545): out.append(tube('racktube',[V(X(x),ff(-.547),z-.062),V(X(x),ff(.0),z-.062)],.0105,zn,14,smooth=False))
    for z_ in(zc0+.030,ztop-.030): out.append(tube('rackrod',[V(X(1.476),ff(-.612),z_+0*k),V(X(1.476),ff(.062),z_)],.005,iv,12,smooth=False))
    for f in(-.220,.028):          # flat tabs with round ends that bolt the stations to the sponson floor
        z_=sfloor(ff(f))+.0125;P=[(X(1.016),ff(f-.030)),(X(1.046),ff(f-.030))]+[(X(1.031+.015*math.cos(t)),ff(f-.125-.015*math.sin(t))) for t in np.linspace(0,pi,12)];out.append(plate('racktab',P,[],z_,z_+.004,'Z',iv,.001));out+=hexh('racktabbolt',X(1.031),ff(f-.125),z_+.004,UP,iv,.016,.008);bx('racktabpad',1.013,1.049,f-.142,f-.108,z_-.016,z_+.001,iv,.002)
    # solid end panel round the noses, in two sheets with a folded seam, and the post at the opening
    zl=max(sfloor(ff(.12)),sfloor(ff(.30)))+.006
    def pan(a,b,dx,z0,seed):
        us=knots(a,b,.02,(a+.004,b-.004));vs=knots(z0,ztop-.002,.04,(z0+.004,));out.append(gsheet('rackpanel',lambda f,z:V(X(xi+dx+.002*noise.noise(Vector((f*7,z*6,seed)))+.004*(1-ss(0,.005,f-a))+.004*(1-ss(0,.005,b-f))),ff(f),z),us,vs,.0013,iv))
    pan(.128,.232,0,zl,1);pan(.234,.262 if D else .328,.007,zl+.008,5);bx('rackjamb',xi-.004,xi+.022,.104,.127,zl-.004,ztop,iv,.002);bx('rackpanelend',xi+.004,xo-.03,(.258 if D else .328)-.003,(.258 if D else .328)-.0015,zl+.010,ztop,iv,.0005)
    bx('rackjamb',xi-.002,xi+.020,-.712,-.700,zl-.02,ztop,iv,.002)
    for z in(zl+.05,1.50,1.74): out+=screw('panelscrew',X(xi-.0002),ff(.142),z,side(-s),iv,.0045)
    # sill under the opening
    lz=min(sfloor(ff(-.70)),sfloor(ff(.10)));hz=max(sfloor(ff(-.70)),sfloor(ff(.10)));sl=lambda f:sfloor(ff(f));us=[-.70,-.3,.10]
    out.append(gsheet('racksill',lambda f,q:V(X([xi-.012,xi-.012,xi+.006,xi+.010][q]),ff(f),sl(f)+[-.001,.018,.020,.006][q]),us,range(4),.002,iv))
    out+=covers(M,name);return out
def leaf(M,p0,f0,f1,ff,upv,outv,h,seed,x):
    """one cover leaf: starts at p0 (hinge line, F taken from f0..f1), runs along upv, raised border panel looks along outv"""
    U=Vector(upv).normalized();O=Vector(outv).normalized()
    def P(f,v):
        d=min(f-f0,f1-f,v+.0,h-v);r=.0035*ss(.012,.020,d)-.0022*ss(.026,.033,d);b=.0022*noise.noise(Vector((f*5,v*8+seed*3,seed)))*ss(.004,.03,min(v,h-v))
        return Vector(p0)+V(0,ff(f),0)-V(0,0,0)+U*v+O*(r+b)
    e=[.006,.012,.015,.018,.020,.026,.029,.033];us=knots(f0,f1,.05,[f0+a for a in e]+[f1-a for a in e]);vs=knots(.004,h-.004,.03,e+[h-a for a in e]);return gsheet('coverleaf',P,us,vs,.0012,M['rackpaint'],50)
def covers(M,name):
    """folding cover of one rack: four sheet leaves on piano hinges, hinged at the sill. Closed = upright; open = folded into a stack that lies on the sill and the side box"""
    s,D,rev,pitch,za,ff=RK(name);iv=M['rackpaint'];out=[];f0,f1=-.697,.100;xi=.985;X=lambda x:s*x;n=4;zs=max(sfloor(ff(f0)),sfloor(ff(f1)))+.022;slope=lambda f:sfloor(ff(f))-max(sfloor(ff(f0)),sfloor(ff(f1)))
    def piano(p,ax_out,tilt=0,seed=0):
        L=f1-f0;k=int(L/.052)
        for i in range(k):
            a=f0+L*i/k;b=a+L/k-.0012;out.append(tube('pianohinge',[Vector(p)+V(0,ff(a),0),Vector(p)+V(0,ff(b),0)],.0033,iv,8,smooth=False))
    if CLOSED[name]:
        h=(1.788-zs)/n;x=xi-.0065
        for k in range(n):
            z=zs+k*h;out.append(leaf(M,V(X(x),0,z),f0,f1,ff,UP,side(-s),h,k+D,x));piano(V(X(x-.0022),0,z),0)
        for f in(-.62,.02):       # latches on the top edge, clips on the jamb
            out.append(B('covercatch',X(x-.004),X(x-.011),ff(f)-.014,ff(f)+.014,1.735,1.783,iv,.002));out.append(tube('covercatch',[V(X(x-.012),ff(f)-.009,1.742),V(X(x-.016),ff(f)-.009,1.722),V(X(x-.016),ff(f)+.009,1.722),V(X(x-.012),ff(f)+.009,1.742)],.002,M['bare'],8,smooth=False))
        for z in(zs+h*.5,zs+h*2.5): out.append(B('jambclip',X(xi-.010),X(xi+.002),ff(.106),ff(.118),z-.012,z+.012,iv,.0015))
    else:
        h=.132;x0=xi-.008;zz=sfloor(ff(-.3))+.040;down=-.006;sk=.0095
        piano(V(X(x0+.004),0,zz-.004),0)
        for k in range(n):
            z=zz+k*sk;q=V(X(x0),0,z) if k%2==0 else V(X(x0-h),0,z+down);u=Vector((-s,0,down/h*1.0)) if k%2==0 else Vector((s,0,-down/h));out.append(leaf(M,q,f0,f1,ff,u,(0,0,1),h,k+D,0))
            if k<n-1: piano(V(X(x0-h-.001) if k%2==0 else X(x0+.001),0,z+sk/2+(down if k%2==0 else 0)),0)
        for f in(-.62,.02): out.append(tube('covercatch',[V(X(x0-.030),ff(f)-.009,zz+n*sk),V(X(x0-.050),ff(f)-.009,zz+n*sk+.004),V(X(x0-.050),ff(f)+.009,zz+n*sk+.004),V(X(x0-.030),ff(f)+.009,zz+n*sk)],.002,M['bare'],8,closed=True,smooth=False));out.append(B('covercatch',X(x0-.012),X(x0-.036),ff(f)-.014,ff(f)+.014,zz+n*sk-.003,zz+n*sk+.003,iv,.0015))
    return out
def racks(M):
    out=[];iv,g,rp=M['ivory'],M['grey'],M['rackpaint']
    for n in S.SPONSON_RACKS: out+=rack(M,n)
    # hull stiffener between the two racks of a side: bent bracket from the lower wall, round the sponson edge, up to the roof (03/23, British photo of the left rear rack)
    for s in(1,-1):
        inner=[(.902,.965),(.880,1.020),(.850,1.090),(.826,1.150),(.818,1.205),(.828,1.262),(.870,1.310),(.930,1.355),(1.010,1.440),(1.085,1.560),(1.120,1.660),(1.130,1.798)]
        inner=[(p.x,p.z) for p in smooth_path([V(a,0,b) for a,b in inner],.02)];P=[(s*a,b) for a,b in inner]+[(s*1.4905,1.798),(s*1.4905,1.234),(s*.902,1.236)]
        o=plate('midbracket',P,[],.352,.382,'F',rp,.004,40);split(o,1.212,rp,g);out.append(o)
        rim=[V(s*(a-.004),.367,b) for a,b in inner[1:-1]];W=[Vector((s,0,0))]
        fl=gsheet('midflange',lambda u,v:rim[int(u)]+V(0,v,0),range(len(rim)),[-.022,-.019,0,.019,.022],.007,rp,50);split(fl,1.212,rp,g);out.append(fl)
        for e in(-.018,.018): w_=weld('midbracket',[p+V(s*.006,e,0) for p in rim],.012,rp,seed=int(e*999)+s,step=.004);split(w_,1.212,rp,g);out.append(w_)
        out.append(weld('midroof',[V(s*1.14,.390,1.794),V(s*1.46,.390,1.794)],.014,rp,seed=2,step=.005));out.append(weld('midfoot',[V(s*.898,.390,.97),V(s*.898,.390,1.19)],.016,g,seed=8,step=.005))
    # MG tool box of the turret gun on the end panel of the right rear rack
    x=-.985;F0,F1,z0,z1=-.700,-.520,1.300,1.525;out.append(B('mgbox',x,x+.044,F0,F1,z0,z1,iv,.003,3));out.append(B('mgboxlid',x+.043,x+.050,F0-.002,F1+.002,z0-.002,z1+.002,iv,.0025,3));out.append(lathe('mgknob',[(0,0),(0,.004),(.006,.004),(.007,.008),(.012,.0085),(.014,0)],V(x+.049,-.61,z1-.012),LEFT,M['bare'],16))
    out.append(tube('mgboxhinge',[V(x+.046,F0,z0-.001),V(x+.046,F1,z0-.001)],.003,iv,8,smooth=False));t=text('mgtext','MG\nWerkzeug',frame(V(x+.0502,-.61,1.42),LEFT),.030,M['ink'],font=FONT);out.append(t)
    return out
# ------------------------------------------------------------------ 6. slip-ring unit and shafts
def ptu(M):
    g,p,b,dk=M['grey'],M['ivory'],M['bare'],M['slipgrey'];out=[];zs=S.CRANK_Z;rd_=M['red'];A=V(0,TF,0);sr=.997;c=V(0,TF,sr);cast=M['ptucast']
    for x0,x1 in((.089,.134),(-.333,-.294)): out.append(sweep('ptuangle',[(x0 if x0>0 else x1,.142),(x0 if x0>0 else x1,.660)][::(1 if x0>0 else -1)],[(0,.653),(-.040,.653),(-.040,.658),(-.005,.658),(-.005,.700),(0,.700)],g))
    for x in(.112,-.313):
        for F in(.165,.636): out+=hexh('ptubolt',x,F,.658,UP,g,.018,.009)
    # cast bevel box: round body on a wide foot, front and rear necks, flanges with castle nuts
    out.append(boxo('ptufoot',Matrix.Translation(V(-.095,TF+.02,.690)),(.40,.30,.070),cast,.020,4));out.append(lathe('ptubody',[(-.29,0),(-.29,.105),(-.27,.120),(-.20,.124),(-.10,.120),(-.045,.112),(-.030,.125),(-.012,.128),(-.004,.128),(-.004,0)],c,UP,cast,48))
    for k,a in enumerate(ringpts(V(0,TF,sr-.012),UP,.119,10)): out+=hexh('ptuflangebolt',a.x,-a.y,a.z-.026,(0,0,-1),cast,.013,.006)
    for d,L in((1,.158),(-1,.282)):
        ax=FWD*d;o0=V(0,TF,zs);out.append(lathe('ptuneck',[(.05,0),(.05,.082),(L-.055,.078),(L-.045,.090),(L-.030,.090),(L-.028,.070),(L-.018,.050),(L-.018,0)],o0,ax,cast,40));out.append(lathe('ptuflange',[(L-.020,0),(L-.020,.088),(L-.016,.092),(L-.004,.092),(L,.088),(L,.045),(L-.004,.040),(L-.004,0)],o0,ax,b,48));out+=hexh('ptuhub',0,TF+d*(L-.004),zs,ax,b,.036,.014)
        for q in ringpts(o0+ax*(L-.02),ax,.076,8,.2): out+=hexh('ptuflangenut',q.x,-q.y,q.z,ax,b,.017,.034,wash=False)
        for q in ringpts(o0+ax*(L-.045),ax,.082,8): out+=hexh('ptuneckbolt',q.x,-q.y,q.z,-ax,cast,.011,.006,wash=False)
    # right-hand gear case with the clutch for the return shaft, lever, bilge pump underneath
    out.append(lathe('ptucase',[(0,0),(0,.080),(.012,.092),(.19,.092),(.202,.080),(.202,0)],V(-.170,TF-.115,.770),FWD,cast,44))
    for q in ringpts(V(-.170,TF-.116,.770),FWD,.074,8): out+=hexh('casebolt',q.x,-q.y,q.z,RWD,cast,.013,.007)
    out.append(boxo('ptubridge',Matrix.Translation(V(-.095,TF-.01,.80)),(.17,.17,.12),cast,.030,4))
    # gear tower with its bolted oval lid, foot joint with bolts, hinged hood over the clutch, oil level plug
    ov=lambda k,x=-.190,F=TF-.045,a=.088,b_=.112:[(x+(a+k)*math.copysign(abs(math.cos(t))**.8,math.cos(t)),F+(b_+k)*math.copysign(abs(math.sin(t))**.8,math.sin(t))) for t in(2*pi*i/44 for i in range(44))]
    out.append(plate('ptutower',ov(-.012),[],.74,.930,'Z',cast,.012));out.append(plate('ptulid',ov(.004),[],.928,.941,'Z',cast,.004));out.append(plate('ptulidtop',ov(-.030),[],.9405,.948,'Z',cast,.004))
    for i in range(10): q=ov(-.010)[int(i*4.4)];out+=hexh('lidbolt',q[0],q[1],.941,UP,b,.013,.006,rot=i)
    for x in(-.285,-.20,.01,.095):
        for F in(TF-.120,TF+.160): out+=hexh('footbolt',x,F,.7245,UP,b,.014,.007,rot=x*30)
    H_=[(.098*math.cos(t),.770+.098*math.sin(t)) for t in np.linspace(.15,pi-.15,16)];H2=[(a*.94,.770+(z-.770)*.94) for a,z in H_];out.append(plate('clutchhood',[(-.170+a,z) for a,z in H_]+[(-.170+a,z) for a,z in H2[::-1]],[],TF+.070,TF+.165,'F',cast,.0015))
    out.append(plate('clutchhood',[(-.170+a,z) for a,z in H2]+[(-.170,.795)],[],TF+.158,TF+.164,'F',cast,.0015));out.append(tube('hoodhinge',[V(-.268,TF+.075,.784),V(-.268,TF+.160,.784)],.006,cast,10,smooth=False))
    for F in(TF+.085,TF+.150): out+=rivet('hoodrivet',V(-.170,F,.8675),UP,cast,.005)
    out.append(lathe('oilplug',[(0,0),(0,.020),(.006,.020),(.008,.014),(.020,.014),(.020,0)],V(-.095,TF+.171,.700),FWD,b,6,25));out.append(lathe('ptuclutch',[(0,0),(0,.066),(.010,.074),(.040,.074),(.044,.060),(.060,.058),(.064,.036),(.095,.034),(.097,.046),(.106,.046),(.108,.043),(.108,0)],V(-.170,TF+.087,.770),FWD,cast,44))
    for q in ringpts(V(-.170,TF+.195,.770),FWD,.036,6): out+=hexh('clutchbolt',q.x,-q.y,q.z,FWD,b,.009,.005)
    out.append(boxo('ptulever',Matrix.Translation(V(-.275,TF-.02,.745))@Matrix.Rotation(.25,4,'X'),(.010,.022,.165),b,.004,3));out.append(lathe('ptuleverhub',[(0,0),(0,.020),(.030,.020),(.032,.016),(.032,0)],V(-.255,TF-.04,.820),RIGHT,cast,24))
    out.append(plate('pumpflange',[(-.21+a,.605+z) for a,z in rrect(-.076,.076,-.076,.076,.014)],[],TF+.146,TF+.160,'F',cast,.002));out.append(plate('pumpflange',[(-.21+a,.605+z) for a,z in rrect(-.076,.076,-.076,.076,.014)],[],TF+.058,TF+.072,'F',cast,.002))
    for a in(-.062,.062):
        for z in(-.062,.062): out.append(tube('pumprod',[V(-.21+a,TF+.056,.605+z),V(-.21+a,TF+.166,.605+z)],.0055,b,10,smooth=False));out+=hexh('pumpnut',-.21+a,TF+.160,.605+z,FWD,rd_,.015,.008)
    out.append(lathe('bilgepump',[(0,0),(0,.062),(.01,.066),(.075,.066),(.085,.060),(.085,0)],V(-.21,TF+.07,.605),FWD,cast,36));out.append(boxo('pumpsieve',Matrix.Translation(V(-.13,TF+.10,.575)),(.09,.075,.085),M['red'],.012,3))
    # slip ring: 292 mm drum with windows, clamp rings, turning head 170 mm with the cable outlet
    if not SLIPRING_HEAD:
        out.append(lathe('slipring',[(-.003,0),(-.003,.139),(.002,.1445),(.005,.146),(.012,.146),(.0145,.143),(.0145,0)],c,UP,dk,72))
        for k in range(8): a=pi/4*k+.2;out+=hexh('slipbolt',.133*math.cos(a),TF+.133*math.sin(a),sr-.003,(0,0,-1),b,.013,.007)
    else:
        out.append(lathe('slipring',[(-.003,0),(-.003,.139),(.004,.1445),(.012,.146),(.028,.146),(.030,.143),(.030,.128),(.034,.127),(.066,.127),(.070,.128),(.070,.143),(.072,.146),(.084,.146),(.089,.142),(.092,.118),(.095,.116),(.095,0)],c,UP,dk,72))
        for k in range(10): 
            a=2*pi*k/10+.15;out.append(boxo('sliprib',Matrix.Translation(V(.1345*math.cos(a),TF+.1345*math.sin(a),sr+.050))@Matrix.Rotation(-a,4,'Z'),(.020,.007 if k%3 else .034,.0415),dk,.002))
        out.append(lathe('sliphead',[(.093,0),(.093,.086),(.100,.0845),(.137,.0845),(.139,.0875),(.151,.0875),(.155,.083),(.155,.036),(.150,.033),(.150,0)],c,UP,dk,56))
        for k in range(4): out+=hexh('slipbolt',.133*math.cos(pi/2*k),TF+.133*math.sin(pi/2*k),sr+.090,UP,b,.013,.007)
        for a in(75,195,315): a=math.radians(a);out+=hexh('slipbolt',.128*math.cos(a),TF+.128*math.sin(a),sr+.090,UP,b,.019,.010)
        for k in range(4): a=pi/4+pi/2*k;out+=screw('headscrew',.066*math.cos(a),TF+.066*math.sin(a),sr+.1545,UP,b,.005)
    def hose(n,P,r):
        Q=smooth_path(P,.0028);L=[0]
        for i in range(1,len(Q)): L.append(L[-1]+(Q[i]-Q[i-1]).length)
        T=L[-1];return tube(n,Q,lambda t:r*(1+.055*math.sin(2*pi*t*T/.0085)),M['alu'],14,smooth=False)
    if SLIPRING_HEAD:
        a=V(-.10,TF-.06,sr+.119);d=Vector((-.8,.55,.05)).normalized();out.append(lathe('hosesocket',[(-.03,0),(-.03,.019),(.028,.019),(.030,.022),(.045,.022),(.047,0)],a,d,dk,24))
        out.append(hose('metalhose',[a+d*.045,a+d*.085+Vector((0,0,-.02)),V(-.235,TF-.20,.97),V(-.225,TF-.17,.80),V(-.24,TF-.25,.69),V(-.30,TF-.40,.665)],.0125))
        out.append(hose('metalhose',[V(.118,TF-.09,sr+.05),V(.19,TF-.13,sr+.02),V(.215,TF-.10,.90),V(.16,TF+.10,.78),V(.17,TF+.30,.69),V(.21,TF+.50,.665)],.0125));out.append(lathe('hosesocket',[(-.03,0),(-.03,.019),(.02,.019),(.02,0)],V(.128,TF-.10,sr+.05),(.8,.5,0),dk,24))
    else:
        # armoured cables leave the standing half just under the clamp ring
        for a_,P_ in((228,[V(-.140,TF-.186,.925),V(-.150,TF-.200,.80),V(-.20,TF-.27,.69),V(-.30,TF-.40,.665)]),(-37,[V(.190,TF-.125,.955),V(.215,TF-.08,.88),V(.17,TF+.10,.78),V(.17,TF+.30,.69),V(.21,TF+.50,.665)])):
            d=Vector((math.cos(math.radians(a_)),-math.sin(math.radians(a_)),0));a=V(0,TF,.966)+d*.118;out.append(lathe('hosesocket',[(-.02,0),(-.02,.0175),(.022,.0175),(.024,.0205),(.038,.0205),(.040,0)],a,d,dk,24));out.append(hose('metalhose',[a+d*.034,a+d*.065+Vector((0,0,-.004))]+P_,.0125))
    # propeller shafts: engine to unit, unit to gearbox, thin return shaft; universal joints at the ends
    def shaft(x,z,F0,F1,r,fr):
        nonlocal out
        o0=V(x,F0,z);L=F1-F0;ax=FWD if L>0 else RWD;L=abs(L);out.append(lathe('propshaft',[(0,0),(0,fr),(.012,fr),(.014,fr*.62),(.030,fr*.60),(.034,r*.8),(.085,r*.8),(.095,r),(L-.095,r),(L-.085,r*.8),(L-.034,r*.8),(L-.030,fr*.60),(L-.014,fr*.62),(L-.012,fr),(L,fr),(L,0)],o0,ax,g,40))
        for e,f in((.055,1),(L-.055,-1)):
            q=o0+ax*e
            for u in(LEFT,Vector((0,0,1))): out.append(lathe('joint',[(-r*1.25,0),(-r*1.25,r*.34),(-r*1.18,r*.38),(r*1.18,r*.38),(r*1.25,r*.34),(r*1.25,0)],q,u,b,18))
            for sg in(1,-1): out.append(boxo('yoke',Matrix.Translation(q-ax*f*.018+LEFT*sg*r*.98),(r*.30,.060,r*.95),g,r*.1));out.append(boxo('yoke',Matrix.Translation(q+ax*f*.018+Vector((0,0,sg*r*.98))),(r*.95,.060,r*.30),g,r*.1))
        for e in(.012,L-.012):
            for q in ringpts(o0+ax*e,ax,fr*.80,8,.2): out+=hexh('shaftbolt',q.x,-q.y,q.z,ax if e<.1 else -ax,b,.015,.009,wash=False)
    shaft(0,zs,.4405,GEARBOX_REAR,.045,.085);shaft(0,zs,-.0005,-.800,.045,.085);shaft(-.170,.770,TF+.196,1.190,.022,.046)
    return out
# ------------------------------------------------------------------ 7. firewall
def firewall(M):
    iv,g,rd,b,al=M['ivory'],M['grey'],M['red'],M['bare'],M['alu'];out=[];f=FW;y=FWD;rx0,rx1,rf,rz1,rz0=S.FIREWALL_RECESS;zp=S.PAINT_SPLIT_FIREWALL_Z;zst=S.FIREWALL_WING_STEP_Z;xs=S.LOWER_X_IN;xo=S.SUPER_X_IN
    fl=sfloor(-.72)
    # ---- main plate: sponson-wide above, hull-wide below, opening of the recess
    arcp=[(rx0+.05-.05*math.sin(t),rz1-.05+.05*math.cos(t)) for t in np.linspace(pi/2,0,7)];arcq=[(rx1-.05+.05*math.sin(t),rz1-.05+.05*math.cos(t)) for t in np.linspace(0,pi/2,7)]
    O=[(-xo-.001,fl-.002),(-xs-.001,fl-.002),(-xs-.001,zst),(rx0,zst)]+arcp+arcq+[(rx1,zst+.028),(rx1-.022,zst+.006),(rx1-.024,zst),(xs+.001,zst),(xs+.001,fl-.002),(xo+.001,fl-.002),(xo+.001,1.7975),(-xo-.001,1.7975)]
    zv=1.567;H=[rrect(x-.025,x+.025,zv-.065,zv+.065,.0249,10) for x in(-.225,-.115,.115,.225)]+[circ(-.512,1.453,.011,18),circ(.501,1.451,.011,18),circ(-.455,1.405,.010,18),circ(-.001,1.407,.011,18),circ(.448,1.393,.010,18),circ(.002,1.553,.009,16),circ(.552,.822,.030,28),circ(.182,1.690,.0085,14),
       rrect(-.733,-.553,1.090,1.158,.015),rrect(.548,.731,1.090,1.163,.015),circ(.262,1.530,.005,10),circ(.401,1.533,.005,10),circ(.334,1.428,.005,10),circ(-.045,1.383,.005,10),circ(.052,1.435,.005,10),circ(-.420,1.638,.007,12)]
    o=plate('firewall',O,H,S.FIREWALL_F_REAR,f,'F',M['fwivory'],.0015);split(o,zp,M['fwivory'],g);out.append(o)
    for x in(-.225,-.115,.115,.225): out.append(plate('ventslide',rrect(x-.034,x+.034,zv-.075,zv+.075,.004),[rrect(x-.008,x+.034-.002,zv-.066,zv+.066,.012)],f-.0165,f-.0125,'F',M['pipeblue'],.0006))      # sliding shutter behind the slots, half open
    # lower wings step 160 back over the last torsion bar
    for s in(1,-1):
        a,c=(rx1-.024,xs) if s>0 else(-xs,rx0);out.append(plate('wingstep',[(f+.040,zst),(f-.150,zst),(f-.1545,zst-.0015),(f-.160,zst-.007),(f-.160,FL-.001),(f-.168,FL-.001),(f-.168,zst+.002),(f-.164,zst+.007),(f-.158,zst+.008),(f+.040,zst+.008)],[],a,c,'X',g,.0008))
        out.append(B('stepangle',a,c,f-.001,f+.0062,zst+.006,zst+.055,g,.001));out.append(weld('step',[V(a+.01,f+.002,zst+.058),V(c-.01,f+.002,zst+.058)],.010,g,seed=3+s,step=.005))
        out.append(weld('wing',[V(s*(xs-.004),f+.004,zst+.02),V(s*(xs-.004),f+.004,fl-.01)],.018,g,seed=11+s,step=.005));w_=weld('wingtop',[V(s*(xo-.004),f+.004,fl+.01),V(s*(xo-.004),f+.004,1.78)],.018,iv,seed=17+s,step=.006);out.append(w_)
        out.append(weld('wingfloor',[V(s*(xs+.01),f+.004,fl+.003),V(s*(xo-.01),f+.004,fl+.003)],.016,iv,seed=21+s,step=.006))
    # ---- girder along the top: folded L behind, flat strip in front with the notch for the turret ring, three wire clips, thin wire
    st=[(-1.49,1.722),(-.055,1.722),(-.052,1.700),(.050,1.700),(.053,1.722),(1.49,1.722),(1.49,1.796),(-1.49,1.796)];out.append(plate('topstrip',st,[],f-.001,f+.012,'F',iv,.0025))
    out.append(B('toprail',-1.489,1.489,f+.011,f+.046,1.7870,1.7965,iv,.003));out.append(weld('topstrip',[V(-1.45,f+.004,1.719),V(-.07,f+.004,1.719)],.009,iv,seed=5,step=.005));out.append(weld('topstrip',[V(.07,f+.004,1.719),V(1.45,f+.004,1.719)],.009,iv,seed=6,step=.005))
    wz=lambda x:1.748+.006*math.sin(x*7)+.004*math.sin(x*17);out.append(tube('thinwire',[V(x,f+.020,wz(x)) for x in np.linspace(-1.45,-.155,24)]+[V(-.128,f+.022,1.760),V(-.124,f+.024,1.785)],.0028,g,8));out.append(tube('thinwire',[V(.10,f+.040,1.788),V(.118,f+.030,1.765),V(.155,f+.021,1.752)]+[V(x,f+.020,wz(x)) for x in np.linspace(.20,1.45,24)],.0028,g,8))
    for x in(-1.2,-.80,-.47,-.155,.105,.385,.835,1.25): out.append(B('wireclip',x-.004,x+.004,f+.010,f+.0245,wz(x)-.016,wz(x)+.012,g if x>.3 else iv,.001))
    out.append(tube('ringlockrod',[V(.135,f+.045,1.795),V(.100,f+.030,1.768)],.006,g,10,smooth=False));out.append(plate('notchplate',rrect(-.050,.048,1.703,1.750,.003),[circ(.000,1.735,.006,12)],f+.011,f+.016,'F',iv,.001));out.append(tube('notchpin',[V(-.018,f+.016,1.728),V(.004,f+.034,1.738)],.0045,g,10,smooth=False))
    # ---- recess: roof, sides, back panel standing on the hull floor
    out.append(plate('recessroof',[(rf-.004,rz1+.008),(f-.012,rz1+.008),(f-.0095,rz1+.004),(f-.0095,rz1),(rf-.004,rz1)],[],rx0-.03,rx1+.012,'X',g,.0006))
    for x in(rx0-.034,rx1+.010): out.append(B('recessside',x,x+.008,rf-.004,f-.0095,FL-.001,rz1+.006,g,.0008))
    for s in(1,-1):
        x=-.505 if s<0 else .505
        if s>0: out.append(B('recessflange',rx1+.001,.512,rf,rf+.0085,FL-.001,rz1,g,.0005))
    E=S.RECESS_HOLES;ex,ez,er=E['engine'];qx,qz,qr=E['round'];w0,w1,w2,w3=E['window'];t0,t1,t2,t3=E['tall'];a=.426/2;arch=[(ex+er*math.cos(t),ez+er*math.sin(t)) for t in np.linspace(pi-.13,2*pi+.13,44)];key=arch+rrect(-a,a,1.0,1.282,.022,6)[0:14]
    tall=[(t0+.02,t2),(t1-.02,t2),(t1,t2+.02),(t1,1.205),(t1+.007,1.212),(t1+.012,1.230),(t1+.007,1.250),(t1,1.257),(t1,t3-.03),(t1-.03,t3),(t0+.03,t3),(t0,t3-.03),(t0,t2+.02)]
    H=[key,circ(qx,qz,qr,40),rrect(w0,w1,w2,w3,.018),tall,circ(-.385,1.292,.006,12)]+[circ(qx+i*.055,qz+j*.055,.004,10) for i in(1,-1) for j in(1,-1)]+[circ(qx,z,.004,10) for z in(w3+.010,w2-.010)]+[circ(x,z,.004,10) for x in(w0-.010,w1+.010) for z in(.835,.985)]
    base=[(-.505,FL-.001),(-.137,FL-.001),(-.137,FL+.032),(-.130,FL+.040),(-.049,FL+.040),(-.042,FL+.032),(-.042,FL-.001),(.006,FL-.001),(.006,FL+.032),(.013,FL+.040),(.138,FL+.040),(.145,FL+.032),(.145,FL-.001),(.505,FL-.001),(.505,rz1+.002),(-.505,rz1+.002)]
    out.append(plate('recesspanel',base,H,rf-.010,rf,'F',g,.0012))
    # plate that closes the key-hole above the engine mount
    ar=[(ex+er*math.cos(t),ez+er*math.sin(t)) for t in np.linspace(pi-.62,.62,26)];P=[(-.2375,1.009),(-.196,1.009)]+[p for p in ar if p[1]>1.009]+[(.196,1.009),(.2375,1.009),(.2375,1.309),(-.2375,1.309)];BH=[(-.2255,1.297-k) for k in(.10,.19,.272)]+[(.2255,1.297-k) for k in(.10,.19,.272)]+[(x,1.297) for x in(-.2255,-.135,-.045,.045,.135,.2255)]
    out.append(plate('mountplate',P,[circ(-.002,1.164,.022,28),circ(-.042,1.164,.005,10),circ(.038,1.164,.005,10),circ(-.06,1.115,.004,10),circ(.06,1.115,.004,10)],rf-.0005,rf+.007,'F',g,.0015));out.append(B('mountbar',-.2375,.2375,rf+.006,rf+.011,1.259,1.309,g,.0012))
    for s in(-1,1): out.append(B('mountbar',s*.186,s*.2375,rf+.006,rf+.011,1.012,1.2605,g,.0012))
    for i,(x,z) in enumerate(BH): out+=hexh('mountbolt',x,rf+.011,z,y,al if i%3==0 else g,.015,.007,rot=i)
    for k in range(12):
        t=2*pi*(k+.5)/12;x,z=ex+.235*math.cos(t),ez+.235*math.sin(t)
        if z<1.0: out+=hexh('engineringbolt',x,rf,z,y,g,.014,.007,rot=k)
    for s in(1,-1):          # two bent drain pipes through the foot of the panel
        out.append(tube('drainpipe',[V(s*.350,rf+.030,FL+.012),V(s*.350,rf+.030,FL+.100),V(s*.350,rf+.022,FL+.125),V(s*.350,rf-.01,FL+.133)],.018,g,18));out.append(plate('drainflange',[(s*.350+.045*math.cos(t),FL+.130+.022*math.sin(t)) for t in(2*pi*k/28 for k in range(28))],[],rf-.0005,rf+.007,'F',g,.0015))
        for e in(-1,1): out+=hexh('drainbolt',s*.350+e*.034,rf+.007,FL+.130,y,g,.012,.006)
    for x in(.300,.371): out.append(lathe('connector',[(0,0),(0,.017),(.012,.017),(.013,.012),(.022,.012),(.024,.009),(.024,0)],V(x,rf,.698),y,al,20))
    if RECESS_COVERS:
        out.append(plate('windowcover',rrect(w0-.018,w1+.018,w2-.018,w3+.018,.012),[],rf,rf+.003,'F',g,.001));out.append(plate('roundcover',circ(qx,qz,.078,40),[],rf,rf+.004,'F',g,.001));out.append(plate('tallcover',rrect(t0-.018,t1+.018,t2-.018,t3+.010,.012),[],rf,rf+.003,'F',g,.001))
        for x,z in[(qx+i*.055,qz+j*.055) for i in(1,-1) for j in(1,-1)]+[(qx,w3+.010),(qx,w2-.010)]+[(x,z) for x in(w0-.010,w1+.010) for z in(.835,.985)]+[(x,z) for x in(t0-.010,t1+.010) for z in(.80,.95,1.12,1.28)]: out+=hexh('coverbolt',x,rf+.003,z,y,g,.012,.006)
    # ---- small fittings of the ivory plate
    out.append(lathe('ventlever',[(0,0),(0,.016),(.006,.016),(.007,.011),(.016,.011),(.017,.008),(.024,.008),(.025,0)],V(.002,f,1.553),y,b,20))
    for x in(-.24,-.122,0,.122,.24):
        for z in(zv-.095,zv+.095): out+=rivet('ventscrew',V(x,f,z),y,iv,.0048)
    for x,z in((-.512,1.453),(.501,1.451)):
        out.append(lathe('boss',[(-.004,.011),(.006,.011),(.0075,.0135),(.0075,.0175),(.005,.0215),(-.002,.0225)],V(x,f,z),y,iv,32,closed=True))
        for k in range(7): t=math.radians(30+20*k);out+=rivet('bossscrew',V(x+.036*math.cos(t),f,z+.036*math.sin(t)),y,iv,.0022)
    for x0,x1,z,n in((-.347,-.273,1.634,1),(-.350,-.276,1.396,2)):
        out.append(plate('smallbracket',rrect(x0,x1,z-.013,z+.016,.003),[],f-.001,f+.006,'F',iv,.0012));out.append(B('smallbracket',x0,x1,f+.004,f+.016,z+.013,z+.017,iv,.001))
        for k in range(n): out+=hexh('bracketscrew',(x0+x1)/2+(k-(n-1)/2)*.038,f+.006,z,y,g,.012,.006)
    out.append(plate('pipebracket',rrect(-.592,-.562,1.545,1.662,.003),[],f-.001,f+.005,'F',iv,.001));out+=hexh('bracketscrew',-.577,f+.005,1.645,y,g,.012,.006);out+=hexh('bracketscrew',-.553,f+.005,1.578,y,g,.015,.014);out+=hexh('bracketscrew',-.577,f+.005,1.562,y,g,.012,.006)
    for x,z in((-.545,1.31),(-.80,1.66),(.383,1.665),(.752,1.665),(-.80,1.52)):  out.append(B('smallclip',x-.007,x+.007,f-.001,f+.004,z-.015,z+.015,iv,.001));out+=rivet('smallclip',V(x,f+.0035,z-.006),y,iv,.003)
    for x,zc in((-.422,1.316),(-.116,1.338)):       # hooks over the recess edge that carry cables
        w=.010 if x<-.3 else .015;out.append(sweep('edgehook',[(x-w,1.300),(x-w,1.300)][:1]+[(x+w,1.300)],[(0,f-.012),(.030 if x>-.3 else .020,f-.012),(.030,f+.012),(.026,f+.012),(.026,f+.002),(0,f+.002)],iv,plane='F')) if 0 else None
        out.append(B('edgehook',x-w,x+w,f-.001,f+.004,1.322,zc+.028,iv,.001));out.append(B('edgehook',x-w,x+w,f+.001,f+.020,1.310,1.315,iv,.001));out.append(B('edgehook',x-w,x+w,f+.016,f+.020,1.310,1.331,iv,.001));out.append(B('edgehook',x-w+.0004,x+w-.0004,f-.0005,f+.0045,1.309,1.326,iv,.001))
    # flap rail over the tall opening with its raised right end, lever bracket and the two valves
    out.append(plate('flaprail',[(.195,1.303),(.590,1.303),(.594,1.307),(.594,1.372),(.584,1.376),(.572,1.372),(.570,1.336),(.560,1.330),(.205,1.330),(.195,1.322)],[],f+.020,f+.025,'F',iv,.0012));out.append(B('flaprail',.200,.590,f-.001,f+.022,1.3285,1.3325,iv,.001))
    out.append(B('flapslot',.24,.50,f+.0245,f+.0258,1.317,1.3195,g,0));out.append(plate('leverbracket',[(.160,1.338),(.205,1.338),(.205,1.398),(.232,1.402),(.232,1.430),(.150,1.426),(.150,1.36)],[circ(.176,1.392,.006,12)],f-.001,f+.008,'F',iv,.0015));out.append(boxo('valvelever',Matrix.Translation(V(.177,f+.024,1.385)),(.008,.012,.085),g,.003));out.append(tube('valvelever',[V(.177,f+.006,1.392),V(.177,f+.032,1.392)],.006,b,12,smooth=False));out.append(lathe('oilpoint',[(0,0),(0,.012),(.004,.012),(.006,.006),(.012,.005),(.012,0)],V(.108,f,1.413),y,iv,18))
    for i,x in enumerate((.231,.254)):
        out.append(lathe('hoseend',[(0,0),(0,.010),(.02,.010),(.022,.0125),(.040,.0125),(.042,.010),(.120,.010),(.122,.0135),(.150,.0135),(.152,.0105),(.170,.0105),(.170,0)],V(x,f+.012,1.312),(0,0,-1),b,18));k=.004*i
        out.append(tube('hydhose',[V(x,f+.012,1.150),V(x-.004,f+.014,1.05),V(x-.010-k,f+.016,.92),V(x-.008,f+.030,.80),V(x+.030,f+.085,.700),V(x+.080+k,f+.170,.665),V(x+.10,f+.32,.668),V(.33+k*3,.02,.690)],.0082,M['engine'],14))
        for z in(1.07,.90): out.append(lathe('hoseclip',[(-.004,.0082),(-.004,.0095),(.004,.0095),(.004,.0082)],V(x-.0045-.005*(z<1),f+.0145,z),UP,b,14,closed=True))
    # tabs that carried the corner floor frames
    for x,z in((-.510,.995),(-.700,.960),(.524,.995),(.700,.965)): out.append(B('floortab',x-.020,x+.020,f-.001,f+.050,z-.003,z+.003,g,.001));out.append(B('floortab',x-.020,x-.014,f-.001,f+.044,z-.040,z,g,.001)) ;out+=hexh('floortab',x+.004,f+.030,z+.003,UP,g,.013,.005)
    # ---- lettering by hand
    t=text('wasser','Wasserfahrt',frame(V(-.161,f+.0002,1.703),y),.019,M['ink'],font='fonts/dejavu/DejaVuSans-Oblique.ttf' if _os.path.exists('fonts/dejavu/DejaVuSans-Oblique.ttf') else FONT,width=.105);out.append(t)
    t=text('land','Landfahrt',frame(V(.313,f+.0002,1.637),y),.020,M['ink'],font='fonts/dejavu/DejaVuSans-Oblique.ttf' if _os.path.exists('fonts/dejavu/DejaVuSans-Oblique.ttf') else FONT,width=.070);out.append(t)
    out+=bilge(M)+bottles(M);return out
def bilge(M):
    g,iv=M['pipeblue'],M['ivory'];f=FW;c=f+.032;out=[];x0,x1=-.622,-.852;P=[V(x0,f-.02,1.700),V(x0,f+.012,1.700),V(x0,c-.002,1.688),V(x0,c,1.660),V(x0,c,1.45),V(x0,c,1.345),V(x0-.010,c,1.290),V(x0-.045,c,1.245),V(x0-.100,c,1.224),V(x1+.070,c,1.206),V(x1+.018,c,1.172),V(x1,c,1.115),V(x1,c,.97)]
    out.append(tube('bilgepipe',P,.0225,g,24,step=.014));out.append(lathe('elbow',[(0,0),(0,.0275),(.05,.0275),(.055,.0225)],V(x0,c,1.618),UP,g,28));out.append(lathe('elbow',[(0,0),(0,.036),(.004,.038),(.012,.036),(.014,0)],V(x0,f,1.700),FWD,g,32))
    for e in(-1,1): out+=hexh('elbowbolt',x0+e*.037,f+.006,1.702,FWD,g,.012,.007)
    out.append(plate('elbowear',[(x0+.050*math.cos(t),1.702+.024*math.sin(t)) for t in(2*pi*k/28 for k in range(28))],[],f-.001,f+.008,'F',g,.002))
    # branch cock
    out.append(tube('branch',[V(x0-.01,c,1.435),V(x0-.042,c+.002,1.437),V(x0-.058,c+.002,1.452),V(x0-.060,c+.002,1.476)],.0085,g,14));out.append(lathe('cock',[(0,0),(0,.012),(.010,.012),(.012,.008),(.018,.008),(.020,.011),(.026,.011),(.028,0)],V(x0-.060,c+.002,1.470),UP,g,16));out.append(boxo('cockhandle',Matrix.Translation(V(x0-.066,c+.002,1.500)),(.030,.007,.009),g,.003))
    # ivory clamp
    out.append(lathe('pipeclamp',[(-.011,.0226),(-.011,.0265),(.011,.0265),(.011,.0226)],V(x0,c,1.392),UP,iv,28,closed=True))
    for e in(-1,1): out.append(B('pipeclamp',x0+e*.024,x0+e*.058,f-.001,f+.006,1.380,1.404,iv,.0015));out+=hexh('clampbolt',x0+e*.044,f+.006,1.392,FWD,iv,.014,.008);out.append(B('pipeclamp',x0+e*.0235,x0+e*.0275,f+.004,c+.006,1.381,1.403,iv,.001))
    # red rubber joint with two hose clips, then down past the arm bearing and in to the pump under the bars
    out.append(lathe('rubberjoint',[(0,.0225),(0,.028),(.015,.0285),(.03,.0265),(.075,.0265),(.09,.0285),(.105,.028),(.105,.0225)],V(x1,c,.881),UP,M['red'],28,closed=True))
    for z in(.891,.974): out.append(lathe('hoseclamp',[(-.005,.0282),(-.005,.0298),(.005,.0298),(.005,.0282)],V(x1,c,z),UP,M['bare'],28,closed=True));out.append(boxo('hoseclamp',Matrix.Translation(V(x1+.020,c+.026,z)),(.016,.012,.009),M['bare'],.002))
    out.append(tube('bilgepipe',[V(x1,c,.890),V(x1,c,.79),V(x1+.004,c+.012,.735),V(x1+.050,f+.066,.690),V(-.70,f+.066,.660),V(-.50,f+.066,.632),V(-.36,f+.070,.600),V(-.27,f+.110,.553),V(-.25,-.50,.548),V(-.25,.02,.548),V(-.24,.13,.552),V(-.225,.26,.585)],.0215,g,20,step=.02));return out
def bottles(M):
    out=[];f=FW;iv,b,al,bk=M['ivory'],M['bare'],M['alu'],M['blackgloss'];y=FWD;dn=(0,0,-1)
    # left on the picture (vehicle right): dark Graviner bottle, valve down, two clamps
    x,r=-.814,.069;c=f+.090;out.append(lathe('bottle',[(0,0),(.003,.027),(.013,.048),(.030,.061),(.054,r),(.228,r),(.262,.064),(.296,.051),(.328,.036),(.350,.028),(.382,.0265),(.382,0)],V(x,c,1.760),dn,bk,56))
    lab=gsheet('bottlelabel',lambda a,z:V(x+(r+.0006)*math.sin(a),c+(r+.0006)*math.cos(a),z),np.linspace(-.95,.95,24),[1.505,1.60,1.698],.0004,M['paper']);lab['lo']=0;out.append(lab)
    def ink(s,z,h,w=None,m='ink'):
        t=text('labeltext',s,Matrix.Identity(4),h,M[m],.0004,FONT,width=w)
        for v in t.data.vertices: a=-v.co.x/(r+.001);q_=r+.0011+v.co.y;q=V(x+q_*math.sin(a),c+q_*math.cos(a),z+v.co.z);v.co=q
        weldout(t);t['lo']=0;return t
    try: out.append(ink('Graviner',1.676,.030,.098))
    except Exception as e: print('label',e)
    for z,w in((1.652,.10),(1.645,.07),(1.604,.10),(1.596,.105),(1.588,.09),(1.580,.10),(1.572,.06),(1.556,.10),(1.548,.095),(1.540,.10),(1.524,.08),(1.516,.05)): t=gsheet('labelline',lambda a,q:V(x+(r+.0012)*math.sin(a),c+(r+.0012)*math.cos(a),q),np.linspace(-w/2/r,w/2/r,14),[z,z+.0026],.0003,M['ink']);t['lo']=0;out.append(t)
    def clamp(x,r,c,z,mat,ear=.022):
        nonlocal out
        out.append(lathe('bottleclamp',[(-.011,r),(-.011,r+.0025),(.011,r+.0025),(.011,r)],V(x,c,z),UP,mat,56,closed=True));out.append(B('bottlepad',x-.05,x+.05,f-.001,c-r+.012,z-.015,z+.015,M['ivory'],.002))
        for e in(-1,1): out.append(B('bottleclamp',x+e*r,x+e*(r+ear),c-.006,c+.006,z-.010,z+.010,mat,.0015));out+=hexh('bottlebolt',x+e*(r+ear*.6),c+.006,z,y,b,.013,.012)
    clamp(x,r,c,1.628,al,.018);clamp(x,r,c,1.500,al,.018)
    v=V(x,c,1.380);out.append(lathe('valve',[(0,0),(0,.0285),(.022,.0285),(.024,.024),(.058,.024),(.060,.030),(.080,.030),(.084,.020),(.095,.020),(.095,0)],v,dn,al,32));out.append(lathe('valve',[(0,0),(0,.013),(.036,.013),(.038,.016),(.048,.016),(.048,0)],v+Vector((0,0,-.040)),RIGHT,al,20));out.append(boxo('valvebox',Matrix.Translation(v+Vector((.036,-.004,-.058))),(.034,.042,.075),al,.005,3));out.append(tube('valvecable',[v+Vector((.036,-.004,-.09)),v+Vector((.045,.02,-.12)),V(x+.062,f+.03,1.235),V(x+.050,f+.012,1.200)],.004,M['wire'],10))
    # right on the picture (vehicle left): ivory bottle with one black strap
    x,r=.655,.0640;c=f+.083;out.append(lathe('bottle2',[(0,0),(.002,.020),(.011,.041),(.027,.054),(.050,r),(.284,r),(.313,.0555),(.336,.041),(.347,.026),(.356,.023),(.356,0)],V(x,c,1.757),dn,iv,56))
    out.append(lathe('strap2',[(-.013,r),(-.013,r+.0025),(.013,r+.0025),(.013,r)],V(x,c,1.592),UP,M['black'],56,closed=True));out.append(B('bottlepad',x-.05,x+.05,f-.001,c-r+.012,1.575,1.610,iv,.002))
    for e in(-1,1): out.append(B('strapear',x+e*r,x+e*(r+.024),c-.007,c+.007,1.581,1.603,M['black'],.0015));out+=hexh('strapbolt',x+e*(r+.014),c+.007,1.592,y,b,.013,.012)
    v=V(x,c,1.402);out.append(lathe('valve2',[(0,0),(0,.026),(.012,.0275),(.024,.026),(.026,.020),(.034,.020),(.036,.031),(.066,.031),(.070,.022),(.078,.022),(.080,.010),(.090,.010),(.090,0)],v,dn,al,32));out.append(boxo('valve2',Matrix.Translation(v+Vector((0,-.018,-.052))),(.046,.044,.034),al,.005,3))
    for e in(-1,1): out.append(lathe('valve2',[(0,0),(0,.011),(.018,.011),(.020,.014),(.028,.014),(.028,0)],v+Vector((e*.026,0,-.052)),LEFT*e,al,18));out+=screw('valvescrew',x+e*.012,c+.004,1.350,y,b,.004)
    out.append(lathe('ringclamp',[(-.006,.026),(-.006,.031),(.006,.031),(.006,.026)],v+Vector((0,0,-.006)),UP,b,28,closed=True));return out
# ------------------------------------------------------------------ 8. the 8.8 cm round, base at the origin, nose along +F
def shell(M,he):
    c=M['casesteel'];out=[];O=V(0,0,0);y=FWD
    out.append(lathe('case',[(.0022,0),(.0022,.0165),(.0004,.0172),(.0002,.030),(.0002,.0535),(.0010,.0552),(.0022,.0559),(.0040,.0559),(.0052,.0553),(.0060,.0520),(.0085,.0494),(.0110,.0494),(.0135,.0515),(.0165,.0517),(.10,.0513),(.25,.0507),(.40,.0500),(.462,.0496),(.470,.0494),(.484,.0484),(.500,.0468),(.508,.0463),(.5400,.0461),(.5425,.0452),(.5450,.0461),(.5525,.0461),(.5550,.0452),(.5575,.0461),(.5700,.0461),(.5710,.0456),(.5710,.0435)],O,y,c,64,35))
    out.append(lathe('primer',[(.0030,0),(.0030,.0145),(.0018,.0158),(.0045,.0160)],O,y,M['brass'],36))
    for e in(-1,1): out.append(lathe('primerslot',[(.0022,0),(.0022,.0022),(.0034,.0022)],V(e*.0100,0,0),y,M['ink'],10))
    if he:
        out.append(lathe('shellbody',[(.560,0),(.560,.0436),(.5745,.0436),(.624,.0438),(.627,.0440),(.662,.0440),(.668,.0437),(.70,.0432),(.74,.0410),(.78,.0376),(.82,.0330),(.850,.0285),(.8685,.0252)],O,y,M['heyellow'],64,60))
        out.append(lathe('fuze',[(.8685,.0252),(.8700,.0240),(.8712,.0240),(.8725,.0247),(.885,.0222),(.8895,.0212),(.8905,.0200),(.8920,.0200),(.8930,.0206),(.905,.0172),(.918,.0126),(.9195,.0100),(.927,.0088),(.9315,.0060),(.932,0)],O,y,M['alu'],40,40));out.append(lathe('fuzeslot',[(-.0005,0),(-.0005,.0035),(.0006,.0035),(.0006,0)],V(.0229,.880,0),(1,-.18,0),M['ink'],12))
    else:
        out.append(lathe('shellbody',[(.560,0),(.560,.0436),(.5745,.0436),(.624,.0438),(.627,.0440),(.660,.0440),(.690,.0428),(.7180,.0405),(.7190,.0392),(.7205,.0392),(.7215,.0402)],O,y,M['black'],64,60));out[-1].data.flip_normals();out.append(lathe('cap',[(.7215,.0402),(.735,.0386),(.765,.0338),(.795,.0276),(.820,.0214),(.8380,.0163)],O,y,M['black'],48,60));out.append(lathe('captip',[(.8380,.0163),(.850,.0126),(.861,.0084),(.867,.0052),(.869,0)],O,y,M['white'],32,60))
        out.append(lathe('redring',[(.6300,.0439),(.6300,.04425),(.6350,.04425),(.6350,.0439)],O,y,M['inkred'],64));out[-1]['lo']=0
    for a in(.5765,.5945): out.append(lathe('band',[(a,.0430),(a,.0446),(a+.0015,.0450),(a+.0110,.0450),(a+.0125,.0446),(a+.0125,.0430)],O,y,M['copper'],64,60))
    for k in range(3): pass
    # stamping on the base, stencil on the side (wording: TM E9-369A, par. 64)
    for s,r_,h in(('6347',.0400,.0070),('St',-.0400,.0070)):
        t=text('basestamp',s,frame(V(0,-.0002,r_),RWD),h,M['ink'],.0004,FONT);t['lo']=0;out.append(t)
    t=text('basestamp','8,8 cm Kw.K.36',frame(V(0,-.0002,.0275),RWD),.0062,M['ink'],.0004,FONT);t['lo']=0;out.append(t)
    def wrap(s,F,h,mat,a0,R=.0512,al='CENTER'):
        t=text('stencil',s,Matrix.Identity(4),h,M[mat],.0004,FONT,al)
        k=-1 if math.cos(a0)<0 else 1
        for v in t.data.vertices: a=a0+k*v.co.z/R;q_=R+.0004+v.co.y;v.co=V(q_*math.cos(a),F+k*v.co.x,q_*math.sin(a))
        weldout(t);t['lo']=0;return t
    L=['8,8 cm Kw.K.36','2,700 kg','Digl.R.P.- 8','(495-5,4/2,75)','tgl.41 P','Lu.14.5.41 K']
    for a0,k_ in((.25,1),(pi-.25,-1)):
        for i,s in enumerate(L): out.append(wrap(s,.235,.0105 if i else .013,'ink',a0+k_*(.62-.235*i)))
        out.append(wrap('P.T.+25\u00b0C',.390,.012,'inkred',a0));out.append(wrap('Sprgr.' if he else 'Pzgr.39',.690 if he else .655,.013,'ink' if he else 'inkwhite',a0,.0435 if he else .0436))
        if he: out.append(wrap('III',.655,.012,'ink',a0+.5,.0440));out.append(wrap('28',.655,.012,'ink',a0-.5,.0440))
    return out
def positions():
    """(x, F of the case base, z, direction, kind) of every round that can be seen: the open left racks and bin J"""
    L=[]
    for n in S.SPONSON_RACKS:
        s,D,rev,pitch,za,ff=RK(n)
        if CLOSED[n]: continue
        for k in range(4):
            for i,x in enumerate(RX):
                j=((i*13+k*7+int(D*10))%9-4)*.0012;L.append((s*x,ff(-.690)+j,za+k*pitch,-1 if rev else 1,'he' if (k>=2)==(D==0) else 'ap',i*5+k*3))
    z0=S.BIN_J[0][4]
    for x,d,b in((-.400,1,.030),(-.5325,-1,.728),(-.6445,-1,.728)):
        for k in range(2): L.append((x,b,z0+.0605+k*.1125,d,'ap',k*2+int(x*50)))
    return L
def layout():
    R={'round_ap':[],'round_he':[]}
    for x,F,z,d,k,r in positions(): R['round_'+k].append(Matrix.Translation(V(x,F,z))@(Matrix.Rotation(pi,4,'Z') if d<0 else Matrix())@Matrix.Rotation(r*.37+.2*math.sin(r*2.1),4,'Y'))
    return R
def build(M):
    old=_bl.sm;import lib as _lib;_bl.sm=_lib.sm=fsm
    try: return build_(M)
    finally: _bl.sm=_lib.sm=old
def own_paints(M):
    C=lambda n,*a,**k: M.setdefault(n,None) or M.__setitem__(n,mats2.coat(n,*a,**k))
    C('ptucast','8d9484','848a78',cast=.45,wear=.8,primer='5a5a52',bare='8a8a84',dust=.3,dustc='8a8270',dirt=.7,dirtc='2e2a22',rough=(.42,.6),oil=.4)      # pale grey-green castings of the drive unit (TI PTU 1-9)
    C('slipgrey','47535c','3f4a52',cast=.2,wear=1.2,primer='5c4632',bare='85827c',dust=.12,dustc='6f695e',dirt=.6,dirtc='2a211a',rough=(.36,.52),spot=.4)
    C('casesteel','675530','5b4a28',cast=0,wear=.7,primer='4a3a1e',bare='8d7a4c',dust=.10,dustc='7d705a',dirt=.45,dirtc='2c2416',rough=(.28,.44))      # lacquered steel cartridge cases, brown-bronze as in 03/03
    C('hullgrey','5b615e','535855',cast=.05,wear=1.0,primer='6f4434',dust=.20,dustc='8c8372',dirt=.60,dirtc='2c2923',rough=(.32,.48),spot=.35)
    C('hulltread','545655','494b4b',cast=.05,wear=1.8,primer='4a4a4a',bare='8f8f8c',dust=.32,dustc='7f7768',dirt=.7,dirtc='28251f',rough=(.34,.52),spot=.9)
    C('pipeblue','5f6b75','55616b',cast=.05,wear=.9,primer='6f4434',dust=.15,dustc='8c8577',dirt=.5,dirtc='2b2a28',rough=(.30,.44),spot=.15)
    C('pine','b59b6b','a08655',cast=.03,wear=1.1,primer='8a683c',bare='d0b27c',dust=.12,dustc='8f7c58',dirt=.80,dirtc='4b3821',rough=(.62,.80),streak=.30,grain=2.2)
    C('rackpaint','cbc6a6','b9b498',cast=.06,wear=1.8,primer='7a4a2c',bare='8b857a',dust=.22,dustc='8d8268',dirt=.85,dirtc='5e523a',rough=(.38,.56),streak=.35,spot=.75,grain=1.8)
    C('rackzinc','aeb0a6','9da097',cast=.05,wear=1.7,primer='74492e',bare='8f8c84',dust=.22,dustc='857b64',dirt=.85,dirtc='4a4234',rough=(.40,.56),streak=.30,spot=.8,grain=1.8,metal=.25)
    C('heyellow','b3902f','a5842a',cast=.05,wear=.7,primer='6a5a3a',bare='7f7a70',dust=.10,dirt=.4,dirtc='4a3a14',rough=(.40,.55))
GREEN=[(0.59, 1.626, 0.037, 0.038), (0.589, 1.495, 0.046, 0.067), (0.818, 1.46, 0.041, 0.036), (-0.78, 1.371, 0.03, 0.075), (-0.781, 1.541, 0.01, 0.055)]      # x, z, half width, half height of the bare patches beside the two bottles
def fire_ivory(M):
    """the cream of the firewall with the pale green undercoat showing beside the bottles, exactly where photo 03/21 has it"""
    M['fwivory']=mats2.ivory('fwivory')      # the same glossy brushed enamel as every other ivory wall
    s,c,r,me,out=mats2.SOCK['fwivory'];b=[n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];X,Y,Z=s.n('SeparateXYZ',i={0:co}).outputs;m=s.m;w=m('MULTIPLY',m('SUBTRACT',s.noise(co,26,5,.6),.5),1.5);k=None
    for x,z,a,h in GREEN:
        d=m('SQRT',m('ADD',m('POWER',m('ABSOLUTE',m('DIVIDE',m('SUBTRACT',X,x),a)),2.6),m('POWER',m('ABSOLUTE',m('DIVIDE',m('SUBTRACT',Z,z),h)),2.6)));e=s.mr(m('ADD',d,w),.93,1.0,1,0);k=e if k is None else m('MAXIMUM',k,e)
    c=s.mix(m('MULTIPLY',k,.88),c,mats2.srgb('a3cda0'));r=m('ADD',r,m('MULTIPLY',k,.15));s.t.links.new(c,b.inputs['Base Color']);s.t.links.new(r,b.inputs['Roughness']);mats2.SOCK['fwivory']=(s,c,r,me,out)
def rack_grime(M):
    """the racks are handled and stood on: a brown-grey film over about a third of the paint, thickest on what faces up (colour photo of the racks, 03/20)"""
    for k in('rackpaint','rackzinc'):
        if M[k].get('grimed'): continue
        M[k]['grimed']=1;s,c,r,me,out=mats2.SOCK[k];b=[n for n in s.t.nodes if n.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];m=s.m;up=s.mr(s.n('SeparateXYZ',i={0:s.n('NewGeometry').outputs['Normal']}).outputs[2],.3,.8)
        a=m('ADD',m('MULTIPLY',s.noise(co,6.5,6,.68),.62),m('MULTIPLY',s.noise(co,43,5,.7),.38));w=s.mr(m('ADD',a,m('MULTIPLY',up,.075)),.47,.62);w=m('MULTIPLY',w,s.mr(up,0,1,.42,.70))
        c=s.mix(w,c,s.mix(s.mr(s.noise(co,17,4,.6),.4,.62),mats2.srgb('6f6853'),mats2.srgb('5b5240')));r=m('ADD',r,m('MULTIPLY',w,.18),clamp=True)
        s.t.links.new(c,b.inputs['Base Color']);s.t.links.new(r,b.inputs['Roughness']);mats2.SOCK[k]=(s,c,r,me,out)
def merge(L):
    """one object per part name and paint, so that the light mesh can be thinned part by part and the scene stays small"""
    K={}
    for o in L:
        if o.name.startswith('greasetube'):
            bm=bmesh.new();bm.from_mesh(o.data)
            if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces[:]);bm.to_mesh(o.data)
            bm.free()
        n=o.name.split('.')[0];K.setdefault((n,tuple(m.name for m in o.data.materials),o.get('lo',-1),round(o.get('w',0),4),str(list(o['front'])) if o.get('front') is not None else ''),[]).append(o)
    out=[]
    for Q in K.values():
        a=Q[0]
        if len(Q)>1:
            bm=bmesh.new()
            for o in Q: bm.from_mesh(o.data)
            bm.to_mesh(a.data);bm.free();a.data.update()
            for o in Q[1:]: me=o.data;bpy.data.objects.remove(o,do_unlink=True);bpy.data.meshes.remove(me)
        out.append(a)
    return out
def build_(M):
    own_paints(M);fire_ivory(M);rack_grime(M);M=mats2.inside(M);M['pipegrey_']=M['grey'];M['grey']=M['hullgrey'];M['wood']=M['pine'];M['tread']=M['hulltread']      # local names only: the shared paints stay as they are
    out=[];only=_os.environ.get('BAY_ONLY','')
    for f in(bars,struts,absorbers,oilboards,beams,crewfloor,batteries,bins,sideboxes,racks,ptu,firewall):
        if only and f.__name__ not in only.split(','): continue
        out+=merge([o for o in f(M) if o is not None])
    return {'bay_in':out,'round_ap':merge(shell(M,False)),'round_he':merge(shell(M,True))}
