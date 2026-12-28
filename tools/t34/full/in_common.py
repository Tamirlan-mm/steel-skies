"""Helpers of the `inside` agent (hull_front.py, turret_in.py): frames, dials with needles, the 85 mm round, the DT machine gun and its pan magazine, toggles, boxes, springs, straps.
A view frame M (from fr()) has local Y towards the viewer, Z up; the viewer's RIGHT is local -X, so clockwise angle a from 12 o'clock is (X,Z)=(-sin a, cos a)."""
from lib import *
import spec as S
D=lambda x,f,z:Vector((x,-f,z))                                   # direction (x,F,z) -> scene
def fr(p,out,up=(0,0,1)): return frame(V(*p),D(*out),D(*up))      # p,out,up all as (x,F,z)
def at(M,a,h,b): return M@Vector((a,h,b))                         # local point: a along X, h outwards, b up
def off(M,a=0,h=0,b=0): return M@Matrix.Translation((a,h,b))
def rotY(M,deg): return M@Matrix.Rotation(math.radians(deg),4,'Y')
def lo(o,k): 
    for x in (o if isinstance(o,(list,tuple)) else [o]): x['lo']=k
    return o
def multi(name,items,M,mat,bev=0):
    """many flat polygons [(poly,h0,h1)] of frame M as one object (ticks, slots, teeth)"""
    bm=bmesh.new()
    for poly,h0,h1 in items:
        A=[bm.verts.new(M@Vector((a,h0,b))) for a,b in poly];B=[bm.verts.new(M@Vector((a,h1,b))) for a,b in poly];n=len(poly);bm.faces.new(A);bm.faces.new(B)
        for i in range(n): bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,1)
    sm(o,30);return o
def join(name,objs):
    """several objects of one material into one"""
    bm=bmesh.new()
    for o in objs: bm.from_mesh(o.data)
    mat=objs[0].data.materials[0] if objs[0].data.materials else None
    for o in objs: bpy.data.objects.remove(o,do_unlink=True)
    o=obj(name,bm,mat);sm(o,35);return o
def rrect(w,h,r,n=5):
    """rounded rectangle outline centred on 0"""
    p=[]
    for cx,cy,a0 in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)):
        for k in range(n+1): a=math.radians(a0+90*k/n);p.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    return p
def circ(r,n=24,cx=0,cy=0,ph=0): return [(cx+r*math.cos(2*math.pi*k/n+ph),cy+r*math.sin(2*math.pi*k/n+ph)) for k in range(n)]
_scr={}
_slow=slotscrew
def slotscrew(name,p,axis,mat,r=.008,h=.004,rot=.4):
    """same as lib's, but cut once per head shape and copied"""
    k=round(h/r,1)
    if k not in _scr or _scr[k].name not in bpy.data.meshes: o=_slow('tpl',Vector((0,0,0)),(0,0,1),mat,.01,.01*k,0)[0];_scr[k]=o.data;_scr[k].use_fake_user=True;bpy.data.objects.remove(o)
    me=_scr[k].copy();me.name=name;me.materials.clear();me.materials.append(mat);q=Vector(axis).normalized().to_track_quat('Z','Y').to_matrix().to_4x4()
    me.transform(Matrix.Translation(Vector(p))@q@Matrix.Rotation(rot,4,'Z')@Matrix.Scale(r/.01,4));o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);return [o]
def ax(M): return (M.to_3x3()@Vector((0,1,0))).normalized()
def lat(name,prof,M,mat,seg=32,smooth=32,h=0): return lathe(name,prof,at(M,0,h,0),ax(M),mat,seg,smooth)
def cyl(name,a,b,r,mat,seg=24,bev=.0015):
    """solid round bar between two scene points with small chamfers"""
    a,b=Vector(a),Vector(b);L=(b-a).length;c=min(bev,r*.4,L*.3);return lathe(name,[(0,0),(0,r-c),(c,r),(L-c,r),(L,r-c),(L,0)],a,b-a,mat,seg)
def bar(name,pts,w,t,mat,side,bev=.001,step=None):
    """flat bar (width w along `side`, thickness t) running through scene points, with mitred corners"""
    P=[Vector(p) for p in pts];s=Vector(side).normalized();n=len(P);bm=bmesh.new();R=[]
    if step: P=smooth_path(P,step);n=len(P)
    for i,p in enumerate(P):
        d0=(P[i]-P[i-1]).normalized() if i else (P[1]-P[0]).normalized();d1=(P[i+1]-P[i]).normalized() if i<n-1 else d0
        d=(d0+d1).normalized();u=(s-d*s.dot(d)).normalized();m=d.cross(u);k=t/2/max(.35,d.dot(d1) if i<n-1 else 1)
        R.append([bm.verts.new(p+u*a*w/2+m*b*k) for a,b in((1,1),(1,-1),(-1,-1),(-1,1))])
    bm.faces.new(R[0]);bm.faces.new(R[-1])
    for A,B in zip(R,R[1:]):
        for k in range(4): bm.faces.new((A[k],A[(k+1)%4],B[(k+1)%4],B[k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,1,40)
    sm(o,35);return o
def spring(name,a,b,r,wire,turns,mat,seg=8,per=16):
    a,b=Vector(a),Vector(b);d=(b-a).normalized();u=d.orthogonal().normalized();w=d.cross(u);n=int(turns*per)
    P=[a.lerp(b,i/n)+(u*math.cos(2*math.pi*i/per)+w*math.sin(2*math.pi*i/per))*r for i in range(n+1)];return tube(name,P,wire,mat,seg,smooth=False)
def pipe(name,pts,r,mat,seg=10,step=.012): return tube(name,pts,r,mat,seg,step)
def clip(name,p,axis,nrm,r,mat,w=.012):
    """little saddle clamp that holds a pipe of radius r at p on a wall with outward normal nrm"""
    a=Vector(axis).normalized();n=Vector(nrm).normalized();s=a.cross(n);M=Matrix((s,-a,n)).transposed().to_4x4();M.translation=Vector(p)
    R=r+.0012;pts=[(-R-.012,-r),(-R,-r)]+[(R*math.cos(t),R*math.sin(t)) for t in np.linspace(math.pi,0,9)]+[(R,-r),(R+.012,-r)];q=[(x,z) for x,z in pts];out=[]
    for i,(x,z) in enumerate(q):
        if z<=-r+1e-6: out.append((x,z+.0014))
        else: out.append((x*(1+.0014/R),z*(1+.0014/R)))
    return prism(name,q+out[::-1],-w/2,w/2,M,mat,0,1)
# ---------------------------------------------------------------- dials
def dial(name,M,r,table,ticks,mats,label='',labels=None,unit='',red=(),depth=.035,rim='black',face='dial',num=None,screws=True,flange=None,zero=None,lq=.56):
    """round instrument. table [(value,deg clockwise from 12)], ticks [(value step, length fraction)], returns (static objects, needle objects at the table's first value, or at `zero`)"""
    A=lambda v:np.interp(v,[t[0] for t in table],[t[1] for t in table]) if table[0][0]<table[-1][0] else 0
    o=[lat(name+'_case',[(-depth,0),(-depth,r*.86),(-.004,r*.9),(-.004,r*1.02),(.003,r*1.02),(.0045,r*.99),(.0045,r*.90),(.001,r*.88),(.001,0)],M,mats[rim],40)]
    o.append(lo(lat(name+'_face',[(0,0),(.0012,r*.87),(.0016,r*.86),(.0016,0)],M,mats[face],40),.3))
    v0,v1=table[0][0],table[-1][0];it=[]
    for step,ln in ticks:
        n=int(round((v1-v0)/step))
        for i in range(n+1):
            a=math.radians(A(v0+i*step));c,s=math.cos(a),math.sin(a);r1=r*.84;r0=r1-r*ln;w=r*(.011 if ln<.12 else .02)
            it.append(([(-(s*q)+c*e,c*q+s*e) for q,e in((r0,-w),(r1,-w),(r1,w),(r0,w))],.0015,.0019))
    o.append(lo(multi(name+'_ticks',it,M,mats['dialwhite']),0))
    ns=num or r*.24
    for v in (labels if labels is not None else [t[0] for t in table]):
        a=math.radians(A(v if not isinstance(v,tuple) else v[0]));s_=str(v if not isinstance(v,tuple) else v[1]);q=r*lq
        o.append(lo(text(name+'_n',s_,off(M,-math.sin(a)*q,.0016,math.cos(a)*q),ns,mats['dialwhite'],.0004),0))
    for v2,v3 in red:
        P=[A(v2)+(A(v3)-A(v2))*i/8 for i in range(9)];pol=[(-math.sin(math.radians(a))*r*.85,math.cos(math.radians(a))*r*.85) for a in P]+[(-math.sin(math.radians(a))*r*.79,math.cos(math.radians(a))*r*.79) for a in P[::-1]]
        o.append(lo(multi(name+'_red',[(pol,.00155,.00205)],M,mats['inkred']),0))
    if unit: o.append(lo(text(name+'_u',unit,off(M,0,.0016,-r*.42),r*.17,mats['dialwhite'],.0004),0))
    if label: o.append(lo(text(name+'_l',label,off(M,0,.0016,r*.28),r*.13,mats['dialwhite'],.0004),0))
    if screws:
        for k in range(3 if flange is None else 4): a=math.radians((60+120*k) if flange is None else 45+90*k);o+=slotscrew(name+'_s',at(M,math.sin(a)*r*1.13,.0005,math.cos(a)*r*1.13),ax(M),mats['steelin'],r*.075,.002,k)
    if flange: o.append(prism(name+'_fl',rrect(flange,flange,r*.35),-.004,.0008,M,mats[rim],.0008,1))
    return o,needle('needle',M,r*.70,table[0][1] if zero is None else float(A(zero)),mats)
def dial_low(name,M,r,table,ticks,mats,labels,unit,k=.35,depth=.030):
    """thermometer / manometer of the driver's panel [photo inside/03, unrolled about its needle axis]: the needle axis lies k*r under the middle, its hub under a dark mask with the unit; ticks 1.00..1.11 r from the axis, figures at .79 r"""
    A=lambda v:float(np.interp(v,[t[0] for t in table],[t[1] for t in table]));Q=off(M,0,0,-k*r)
    o=[lat(name+'_case',[(-depth,0),(-depth,r*1.03),(-.004,r*1.06),(-.004,r*1.20),(.003,r*1.20),(.0050,r*1.17),(.0065,r*1.08),(.0060,r*1.02),(.002,r*1.00),(.001,r*.99),(.001,0)],M,mats['black'],44),lo(lat(name+'_face',[(0,0),(.0012,r*.985),(.0016,r*.98),(.0016,0)],M,mats['dial'],44),.3)]
    v0,v1=table[0][0],table[-1][0];it=[];rim=lambda a,q:min(q,(-k*0+math.sqrt(max(0,(.965*r)**2-(k*r*math.sin(a))**2))+k*r*math.cos(a)))
    for step,ln in ticks:
        for i in range(int(round((v1-v0)/step))+1):
            a=math.radians(A(v0+i*step));c,s=math.cos(a),math.sin(a);r1=rim(a,r*(1.0+ln));r0=r1-r*ln;w=r*(.013 if ln<.1 else .020);it.append(([(-(s*q)+c*e,c*q+s*e) for q,e in((r0,-w),(r1,-w),(r1,w),(r0,w))],.0015,.0019))
    a0,a1=math.radians(A(v0)),math.radians(A(v1));L_=np.linspace(a0*.62,a1*.62,24);it.append(([(-math.sin(a)*r*.990,math.cos(a)*r*.990) for a in L_]+[(-math.sin(a)*r*1.004,math.cos(a)*r*1.004) for a in L_[::-1]],.0015,.0018))
    o.append(lo(multi(name+'_ticks',it,Q,mats['dialwhite']),0))
    for v in labels:
        a=math.radians(A(v));q=min(r*.79,rim(a,9)-r*(.13+.078*len(str(v))*abs(math.sin(a))+.13*math.cos(a)));o.append(lo(text(name+'_n',str(v),off(Q,-math.sin(a)*q,.0016,math.cos(a)*q),r*.27,mats['dialwhite'],.0004),0))
    # mask over the hub: circle .85 r cut by the glass
    R=r*.85;top=-.08*r;cz=top-R;pts=[]
    for i in range(41):
        t=math.radians(-62+124*i/40);pts.append((R*math.sin(t),cz+R*math.cos(t)))
    pts=[q for q in pts if math.hypot(*q)<r*.975];b0=math.atan2(pts[-1][0],-pts[-1][1]);pts+=[(r*.975*math.sin(t),-r*.975*math.cos(t)) for t in np.linspace(b0,-b0,30)][1:-1]
    o.append(prism(name+'_mask',pts[::-1],.0046,.0056,M,mats['blackgloss'],.0003,1))
    for j,u in enumerate(unit): o.append(lo(text(name+'_u',u,off(M,0,.0056,-r*(.47 if len(unit)==1 else .38+.24*j)),r*(.30 if len(unit)==1 else .20),mats['dialwhite'],.0004),0))
    for i in range(3): a=math.radians((0,130,230)[i]);o+=slotscrew(name+'_s',at(M,-math.sin(a)*r*1.42,.0005,math.cos(a)*r*1.42),ax(M),mats['steelin'],r*.085,.002,i) if i else []
    return o,needle('needle',Q,r*.96,A(v0),mats,w=.040,hub=.09),Q
def needle(name,M,L,deg,mats,mat='dialwhite',w=.055,hub=.10,h=.0032):
    N=rotY(M,-deg);P=[(-L*w*.55,-L*.26),(L*w*.55,-L*.26),(L*w,0),(L*w*.7,L*.72),(0,L),(-L*w*.7,L*.72),(-L*w,0)]
    return [prism(name,P,h-.0004,h+.0004,N,mats[mat],0,1),lat(name+'_hub',[(.0012,0),(.0012,L*hub*.5),(h-.0003,L*hub*.5),(h-.0003,L*hub),(h+.0012,L*hub*.85),(h+.0014,0)],M,mats['black'],16)]
# ---------------------------------------------------------------- small electrics
def toggle(name,M,mats,s=1.0,up=True):
    a=math.radians(20 if up else -20);d=(ax(M)*math.cos(a)+(M.to_3x3()@Vector((0,0,1)))*math.sin(a)).normalized()
    return [lat(name+'n',[(-.004,0),(-.004,.0085*s),(.002,.0085*s),(.002,.006*s),(.007*s,.006*s),(.007*s,0)],M,mats['steelin'],6,20),lathe(name+'l',[(0,0),(0,.0022*s),(.010*s,.0024*s),(.017*s,.0036*s),(.020*s,.0030*s),(.021*s,0)],at(M,0,.005*s,0),d,mats['steelin'],14)]
def lamp(name,M,mats,r=.045):
    """dome lamp (plafond) with wire guard"""
    o=[lat(name+'b',[(-.004,0),(-.004,r*1.25),(.004,r*1.25),(.006,r*1.2),(.006,r*1.02),(.016,r*1.0),(.018,r*.93),(.010,r*.90),(.010,0)],M,mats['black'],36),lat(name+'g',[(.0101,r*.9),(.024,r*.80),(.034,r*.52),(.037,0)],M,mats['dialwhite'],28)]
    for k in range(4): a=math.radians(45+90*k);o+=slotscrew(name+'s',at(M,math.cos(a)*r*1.13,.0055,math.sin(a)*r*1.13),ax(M),mats['steelin'],.0045,.002,k)
    for t in(0,90):
        c=[at(rotY(M,t),r*x,.012+.030*math.sqrt(max(0,1-x*x)),0) for x in np.linspace(-1,1,13)];o.append(tube(name+'w',c,.0013,mats['steelin'],6,smooth=False))
    return o
def cover(name,M,w,h,d,mat,r=.012,mats=None,screws=True,bev=.002):
    """pressed sheet box standing on a wall; M at the middle of its foot"""
    o=[prism(name,rrect(w,h,r),-.001,d,M,mat,bev,2)]
    if screws and mats:
        for a,b in((1,1),(1,-1),(-1,-1),(-1,1)): o+=slotscrew(name+'s',at(M,a*(w/2-.010),d,b*(h/2-.010)),ax(M),mats['steelin'],.0042,.002,a+2*b)
    return o
def plate_text(name,M,w,h,lines,mats,size=None,ground='black',ink='dialwhite'):
    """instruction plate with rivets and readable lines"""
    o=[prism(name,rrect(w,h,.003),-.0005,.0012,M,mats[ground],.0003,1)];s=size or h/(len(lines)+.8)*.72
    for i,l in enumerate(lines): o.append(lo(text(name+'t',l,off(M,0,.0013,h/2-h*(i+.9)/(len(lines)+.8)),s,mats[ink],.0003),0))
    for a in(1,-1): o+=rivet(name+'r',at(M,a*(w/2-.004),.0012,0),ax(M),mats['alu'],.0022)
    return o
def wingnut(name,p,axis,mat,s=1.0):
    M=frame(p,axis);o=[lat(name,[(0,0),(0,.0085*s),(.010*s,.006*s),(.010*s,0)],M,mat,16)]
    o.append(prism(name+'w',[(-.022*s,.010*s),(-.018*s,.019*s),(-.010*s,.012*s),(-.005*s,.004*s),(.005*s,.004*s),(.010*s,.012*s),(.018*s,.019*s),(.022*s,.010*s),(.008*s,.0*s),(-.008*s,.0)],-.0018*s,.0018*s,M@Matrix.Rotation(math.radians(90),4,'X')@Matrix.Rotation(math.radians(180),4,'Y')@Matrix.Translation((0,0,0)),mat,.0006,1));return o
def strap(name,pts,w,t,mats,side,buckle=None):
    o=[bar(name,pts,w,t,mats['leather'],side,.0006,.015)]
    if buckle is not None:
        p,n,d=[Vector(v) for v in buckle];M=frame(p,n,d);o.append(cut(prism(name+'b',rrect(w*1.5,w*1.15,.004),-.0015,.0025,M,mats['steelin'],.0006,1),prism('c',rrect(w*1.08,w*.72,.002),-.01,.01,M,None)))
    return o
# ---------------------------------------------------------------- ammunition: modelled at the origin, base at 0, nose along scene +Y (local frame)
CASE=[(0,0),(0,.0545),(.0012,.0557),(.0036,.0557),(.0048,.0545),(.0048,.0515),(.0075,.0508),(.012,.0512),(.30,.0505),(.538,.0492),(.553,.0480),(.578,.0452),(.585,.0447),(.629,.0445),(.629,.0420)]
def rounds(mats,kind):
    """AP: UBR-365K type, blunt nose, .900 long [R 5: tip of the standing round]; HE: UO-365 with KTM-1 fuze, .985 long [E]"""
    O=Vector((0,0,0));Y=Vector((0,1,0));o=[lathe('case',CASE,O,Y,mats['brass'],40,28)]
    if kind=='ap':
        o.append(lathe('proj',[(.622,0),(.622,.0420),(.640,.0423),(.6405,.0418),(.652,.0418),(.6525,.0424),(.700,.0424),(.701,.0416),(.706,.0416),(.707,.0424),(.745,.0424),(.790,.0395),(.830,.0335),(.862,.0255),(.885,.0165),(.896,.0080),(.899,0)],O,Y,mats['gunsteel'],40,28))
    else:
        o.append(lathe('proj',[(.622,0),(.622,.0420),(.652,.0423),(.6525,.0424),(.735,.0424),(.800,.0400),(.860,.0345),(.905,.0275),(.925,.0235),(.925,0)],O,Y,mats['green'],40,28));o.append(lathe('fuze',[(.924,0),(.924,.0225),(.940,.0215),(.944,.0180),(.965,.0150),(.978,.0115),(.984,.0075),(.985,0)],O,Y,mats['brass'],28,28))
    for a in((.6408,.6516),(.655,.664)): o.append(lathe('band',[(a[0],.0405),(a[0],.0434),(a[0]+.0015,.0441),(a[1]-.0015,.0441),(a[1],.0434),(a[1],.0405)],O,Y,mats['copper'],40,28,True))
    M=frame(Vector((0,0,0)),Vector((0,-1,0)));o.append(lathe('primer',[(-.0004,0),(-.0004,.0115),(.0006,.0118),(.0006,0)],O,Y,mats['copper'],24))
    # stencil on the case [R 65], reads along the case; a round bends it onto the cylinder
    rows=[('УБР 365' if kind=='ap' else 'УО 365',.43,.030),('85',.385,.030),('9/7 1 40 Р' if kind=='ap' else '9/7 1 39 Р',.34,.017),('1 ТР 7 М' if kind=='ap' else '18 ТР 7 Р',.312,.017),('28 41 22' if kind=='ap' else '8 40 52',.285,.017)]
    for s_,y,h in rows:
        t=text('stencil',s_,Matrix.Identity(4),h,mats['ink'],.0003);me=t.data
        for v in me.vertices:      # text came out in XZ facing +Y: X -> angle, Z -> along the case
            a=-v.co.x/.0506;d=.0507+v.co.y;v.co=Vector((math.sin(a)*d,y+v.co.z,math.cos(a)*d))
        me.update();bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();lo(t,0);t['front']=(0,0,1);o.append(t)
    return o
def rmat(p,axis,roll=0):
    """instance matrix of a round: base centre p, nose direction axis, both (x,F,z)"""
    a=D(*axis).normalized();q=Vector((0,1,0)).rotation_difference(a).to_matrix().to_4x4();return Matrix.Translation(V(*p))@q@Matrix.Rotation(math.radians(roll),4,'Y')
# ---------------------------------------------------------------- DT
def pan(mats):
    """63-round pan of the DT at the origin: axis Z, lower face at 0"""
    O=Vector((0,0,0));Z=Vector((0,0,1));o=[lathe('pan',[(0,0),(0,.030),(.002,.066),(.004,.084),(.007,.0865),(.044,.0865),(.047,.0850),(.049,.078),(.0495,.040),(.053,.036),(.053,.018),(.049,.015),(.049,0)],O,Z,mats['gunsteel'],56,28)]
    o.append(multi('ribs',[([(r0*math.cos(a)-w*math.sin(a),r0*math.sin(a)+w*math.cos(a)),(.0845*math.cos(a)-w*math.sin(a),.0845*math.sin(a)+w*math.cos(a)),(.0845*math.cos(a)+w*math.sin(a),.0845*math.sin(a)-w*math.cos(a)),(r0*math.cos(a)+w*math.sin(a),r0*math.sin(a)-w*math.cos(a))],-.0512,-.0480) for a in np.linspace(0,2*math.pi,16,endpoint=False) for r0,w in((.044,.0022),)],Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1))),mats['gunsteel'],.0006))
    o.append(lathe('knurl',[(.0085,.0866),(.0095,.0882),(.0135,.0882),(.0145,.0866)],O,Z,mats['gunsteel'],56,60,False));o.append(bar('grip',[Vector((-.032,0,.0525)),Vector((-.026,0,.066)),Vector((.026,0,.066)),Vector((.032,0,.0525))],.018,.0025,mats['gunsteel'],(0,1,0),.0006));return o
def dt(M,mats,barrel=.0,stock=True):
    """DT machine gun. Frame M: origin on the bore at the front face of the receiver, local Y = REARWARDS (towards the gunner), Z up. barrel = visible barrel length in front"""
    P=lambda a,h,b:at(M,a,h,b);X=Vector((1,0,0));o=[];R3=M.to_3x3();g=mats['gunsteel']
    side=M@Matrix(((0,1,0,0),(1,0,0,0),(0,0,1,0),(0,0,0,1)))      # local Y = sideways, X = rearwards
    o.append(prism('receiver',[(0,-.026),(0,.020),(.018,.026),(.195,.026),(.210,.018),(.330,.016),(.352,.006),(.352,-.020),(.300,-.030),(.200,-.030),(.180,-.038),(.030,-.038)],-.0185,.0185,side,g,.0025,2))
    o.append(boxo('cover',M@Matrix.Translation((0,.115,.030)),(.043,.150,.012),g,.003));o.append(lat('magpost',[(0,0),(0,.012),(.012,.012),(.014,.010),(.014,0)],frame(P(0,.105,.036),R3@Vector((0,0,1)),R3@Vector((0,1,0))),g,20))
    o.append(cyl('cocking',P(-.018,.085,-.006),P(-.050,.085,-.006),.0065,g,16));o.append(cyl('gas',P(0,-.12,-.034),P(0,.02,-.034),.0115,g,20))
    if barrel:
        o.append(lat('barrel',[(-.01,0),(-.01,.0165),(barrel*.72,.0165),(barrel*.73,.0135),(barrel,.0125),(barrel,.0045),(barrel-.02,.0038),(barrel-.02,0)],frame(P(0,0,0),R3@Vector((0,-1,0)),R3@Vector((0,0,1))),g,28))
    grip=[(.268,-.026),(.302,-.026),(.318,-.062),(.336,-.118),(.330,-.126),(.302,-.126),(.296,-.118),(.284,-.070)];o.append(prism('grip',grip,-.0145,.0145,side,mats['wood'],.006,3))
    o.append(tube('guard',[P(0,.205,-.030),P(0,.212,-.056),P(0,.240,-.062),P(0,.272,-.058),P(0,.285,-.066)],.0032,g,8));o.append(bar('trigger',[P(0,.246,-.028),P(0,.243,-.040),P(0,.250,-.052)],.008,.004,g,R3@X,.0008))
    if stock:      # retractable wire stock with leather pad
        for a in(1,-1): o.append(cyl('rod',P(a*.021,.13,.004),P(a*.021,.46,.004),.0045,g,12))
        o.append(tube('butt',[P(.021,.455,.004),P(.021,.470,-.004),P(.010,.476,-.040),P(0,.478,-.075),P(-.010,.476,-.040),P(-.021,.470,-.004),P(-.021,.455,.004)],.0045,g,10));o.append(prism('buttpad',rrect(.040,.110,.012),.466,.482,off(M,0,0,-.030),g,.003,2))
    for y in(.045,.165): o+=slotscrew('ds',P(-.0185,y,-.018),R3@Vector((-1,0,0)),mats['steelin'],.005,.002,y*9)
    return o
def deg_table(t): return {k:round(v,1) for k,v in t}
# ---------------------------------------------------------------- speed: the same results as lib's functions without one scene update per part
def _sm(o,ang=30):
    me=o.data;me.polygons.foreach_set('use_smooth',[True]*len(me.polygons))
    if ang<180: me.set_sharp_from_angle(angle=math.radians(ang))
def inside_mats(M):
    """green_in = the gun's smooth green without rain streaks, until mats34 has the name (asked for in NOTES)"""
    M=dict(M)
    if 'green_in' not in M:
        import mats34
        try: M['green_in']=mats34.surf('green_in',base='5f5a3a',fade='716a47',deep='403c26',chips=.55,chipc='6a3325',bare='8a8780',rub=.45,rubc='98958c',spots=.10,scratch=.35,dirt=.45,dirtc='1d1a14',dustc='7f7a6c',dust=.10,oil=.35,cast=.18,rough=(.36,.54))
        except Exception: M['green_in']=M['green']
    if 'leather_seat' not in M:      # black leather cloth of the seats [photos inside/04, kubinka/04]
        import mats34
        try: M['leather_seat']=mats34.surf('leather_seat',base='1e1d1d',fade='3a3736',deep='121111',cast=.14,rub=.60,rubc='6a6562',dirt=.45,dirtc='4d463a',dust=.16,dustc='7f7768',rough=(.36,.56))
        except Exception: M['leather_seat']=M['leather']
    return M
def fast(f):
    """wraps build(): quick smooth shading while it runs, finished parts parked outside the scene (call park() between sections)"""
    def g(M):
        M=inside_mats(M);import base,lib;mods=[m for m in list(sys.modules.values()) if getattr(m,'sm',None) is base.sm and hasattr(m,'lathe')];old=base.sm
        for m in mods: m.sm=_sm
        try: r=f(M)
        finally:
            for m in mods: m.sm=old
            unpark()
        return r
    return g
_parked=[]
def park():
    c=bpy.context.scene.collection
    for o in list(c.objects): c.objects.unlink(o);_parked.append(o)
def unpark():
    c=bpy.context.scene.collection
    for o in _parked:
        try: c.objects.link(o)
        except (ReferenceError,RuntimeError): pass
    _parked.clear()
