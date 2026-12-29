"""T-34-85: everything the crew sees in the turret (agent `inside`). Turret at 12 o'clock, gun level, lids closed.
Sizes: spec/inside.md. Places on the cast wall are found by rays on the turret agent's casting (full/turret_npz/shell.npz); without it a round wall of 0.90 m is assumed.
T(x,v,z): v forward from the turret axis.  Q(x,b,z): gun frame, x from the bore (left +), b along the bore from the trunnion (forward +), z from the bore."""
from in_common import *
from mathutils.bvhtree import BVHTree
TF=S.TURRET_F;TV=S.TRUNNION_V;GX,GZ=S.GUN_X,S.GUN_Z;ZR=S.TURRET_ROOF_Z-S.T_TURRET_ROOF-.0035;Z0=S.HULL_ROOF_Z          # ZR: white lining under the roof plate, Z0: hull roof
t3=lambda x,v,z:(x,TF+v,z);T=lambda x,v,z:V(x,TF+v,z);q3=lambda x,b,z:(GX+x,TF+TV+b,GZ+z);Q=lambda x,b,z:V(*q3(x,b,z))
SIDE=lambda x,F,z:fr((x,F,z),(1,0,0))                                   # local X forward, Y left, Z up: for plates cut in the side view
FLOOR=1.8165                                                           # upper face of the bustle floor inside
try:
    _s=open('full/turret_sdf.py').read();exec('\n'.join(l for l in _s.split('\n') if l.startswith(('PORT=','SLIT=','SLA=','BORE_R='))))
except Exception: PORT=(.215,1.975);SLIT=(.179,2.148,.105);SLA=44.;S_RI=.318;COAX=(-.338,.012);SIGHT=(.368,.026)
VENTS,ANT=S.VENTS_C,S.ANTENNA_C
try: exec('\n'.join(l for l in open('full/turret.py').read().split('\n') if l.startswith(('VENTS=','ANT='))))      # places measured on 340 by `turret`
except Exception: pass
BR,BF=-.41,-1.03                                                       # breech ring: front face and rear face (b); 0.62 long, 0.41 high, 0.34 wide [R figs 53, 57]
BH,BW=.205,.170
SCR=.525;PCR=.570;PA=math.radians(27)                                  # elevation sector: tip radius, centre of the pinion, its angle under the bore line [R fig 57]
EC=(TV-PCR*math.cos(PA),GZ-PCR*math.sin(PA))                            # (v,z) middle of the elevation gear casing
ED=Vector((0,-.83,-.557)).normalized()                                 # (x,F,z) handwheel shaft: back and down
EW=(.345,EC[0]-.086,EC[1]-.163)                                        # handwheel middle (x,v,z)
RK=.779                                                                # inner radius of the ring clamps
# traverse mechanism: scale of [R fig 45] 1.22 mm per pixel; pinion on the ring at 64 deg left of the bow
TA=math.radians(64);TD=Vector((-.62,-.785,0)).normalized();TP=(.76*math.sin(TA),.76*math.cos(TA));TW=(TP[0]+.275*TD.x,TP[1]+.275*TD.y,1.7785)
_w=None
def wall():
    global _w
    if _w is None:
        try: d=np.load('full/turret_npz/shell.npz');v=d['v'];_w=BVHTree.FromPolygons([(a,-(b+TF),c) for a,b,c in v.tolist()],d['f'].tolist())
        except Exception as e: print('turret_in: no casting,',e);_w=False
    return _w
def hit(x,v,z,dx,dv,dz=0):
    """point and inward normal of the inner wall seen from (x,v,z) along (dx,dv,dz), on the white lining"""
    o=T(x,v,z);d=D(dx,dv,dz).normalized();w=wall()
    if w:
        r=w.ray_cast(o,d)
        if r[0] is not None:
            n=r[1] if r[1].dot(d)<0 else -r[1];return r[0]+n*.0030,n
    assert not w,('hit: no wall there',(x,v,z),(dx,dv,dz))       # a ray that leaves through an opening: use hole()
    p=T(0,0,z)+D(dx,dv,0).normalized()*.90;return p,-d
def hole(x,v,z,dx,a,b):
    """the same for a place with an opening in it: from the wall round it, a along the hull and b up"""
    R=[hit(x,v+i*a,z+j*b,dx,0) for i,j in((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1))];p=sum((r[0] for r in R),Vector())/8;return p,sum((r[1] for r in R),Vector()).normalized()
def wfr(x,v,z,dx,dv,flat=False,up=(0,0,1)):
    """frame on the wall: Y towards the crew"""
    p,n=hit(x,v,z,dx,dv)
    if flat: n=Vector((n.x,n.y,0)).normalized()
    return frame(p-n*.001,n,D(*up))
def arc(name,prof,a0,a1,mat,n=None,bev=0,z=0,smooth=30):
    """closed section [(r,z)] swept round the turret axis from a0 to a1 (degrees from the bow to the left)"""
    n=n or max(3,int(abs(a1-a0)/2.5));bm=bmesh.new();full=abs(a1-a0)>359.9;R=[]
    for i in range(n if full else n+1):
        a=math.radians(a0+(a1-a0)*i/n);R.append([bm.verts.new(T(r*math.sin(a),r*math.cos(a),q+z)) for r,q in prof])
    m=len(prof)
    for A,B in list(zip(R,R[1:]))+([(R[-1],R[0])] if full else []):
        for k in range(m): bm.faces.new((A[k],A[(k+1)%m],B[(k+1)%m],B[k]))
    if not full: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,1,40)
    sm(o,smooth);return o
rp=lambda a,r,z:T(r*math.sin(math.radians(a)),r*math.cos(math.radians(a)),z)
rfr=lambda a,r,z:frame(rp(a,r,z),D(-math.sin(math.radians(a)),-math.cos(math.radians(a)),0))   # on the ring, Y inwards
def side(name,poly,x0,x1,F,z,mat,bev=.002,seg=2): return prism(name,poly,0,x1-x0,SIDE(x0,F,z),mat,bev,seg)
def gside(name,poly,x0,x1,mat,bev=.002,seg=2): return side(name,poly,GX+x0,GX+x1,TF+TV,GZ,mat,bev,seg)     # polygon (b,z), x from the bore
def bx(name,c,size,mat,bev=.002,seg=2): return boxo(name,Matrix.Translation(V(*c)),size,mat,bev,seg)              # box size (x,F,z)
def bolts(name,M,pts,mat,d=.010,h=0): 
    o=[]
    for a,b in pts: o+=hexbolt(name,at(M,a,h,b),ax(M),mat,d,rot=a*31+b*17)
    return o
# ================================================================ ring
def ring_static(M,o):
    """upper race bolted to the wall and the 11 clamps [R figs 40, 42]"""
    w=M['white_in'];o.append(arc('uprace',[(.8515,1.672),(.8515,1.7015),(.7985,1.7015),(.7985,1.688),(.809,1.6795),(.809,1.672)],0,360,w,144))
    pr=[(.8515,1.7005),(.8515,1.7150),(.793,1.7150),(.7835,1.7110),(RK,1.7020),(RK,1.5560),(.7825,1.5510),(.7965,1.5510),(.7965,1.5640),(.7930,1.5670),(.7930,1.6950),(.7980,1.7005)]
    for k in range(12):
        a0=78+30*k
        if k==11: continue                                             # the traverse mechanism stands here
        c=arc('clamp',pr,a0+.5,a0+29.5,w,16,.0022);o.append(c)
        if k==0: cut(c,boxo('c',rfr(85,RK,1.633),(.058,.05,.034),None,.0));sm(c,30)
        for j in(5,15,25): o+=hexbolt('clb',rp(a0+j,.822,1.7148),(0,0,1),w,.0165,rot=k+j)
        if k in(1,4,8): o.append(weld('clw',[rp(a0+j,.8495,1.7155) for j in(2,6,10)],.007,w,k,curve=True))
    # sight glass and small lamp over the azimuth scale [R fig 42, 47]
    m=rfr(85,RK,1.633);o.append(cut(prism('azframe',rrect(.074,.050,.006),-.001,.004,m,w,.001,1),prism('c',rrect(.054,.030,.003),-.01,.01,m,None)));o+=[q for a,b in((.031,0),(-.031,0)) for q in slotscrew('azs',at(m,a,.004,b),ax(m),M['steelin'],.0035,.0018,a*40)]
    o.append(cyl('azlamp',at(m,-.022,.018,.044),at(m,.022,.018,.044),.0095,M['black'],18));o.append(bar('azlampb',[at(m,0,.000,.034),at(m,0,.007,.036),at(m,0,.018,.0535)],.016,.0016,M['black'],m.to_3x3()@Vector((1,0,0)),.0003))
    o.append(pipe('azwire',[at(m,.022,.018,.044),at(m,.050,.020,.050),at(m,.060,.004,.080),rp(82,.838,1.735),rp(80,.846,1.80)],.0032,M['rubber'],8))
def ring_hull(M):
    """lower race with the inner teeth and the azimuth scale: bolted to the HULL, stands still when the turret turns"""
    s=M['steelin'];o=[arc('lowrace',[(.8045,1.6190),(.8480,1.6190),(.8480,1.6640),(.8360,1.6640),(.8300,1.6580),(.8240,1.6640),(.8045,1.6640)],0,360,s,180)]
    n=226;bm=bmesh.new()                                               # teeth 1/226 of the circle: module 7 [E]
    for k in range(n):
        a=2*math.pi*k/n;w0,w1=2*math.pi/n*.30,2*math.pi/n*.13;v=[]
        for z in(1.6195,1.6270+.0000):
            v.append([bm.verts.new(T(r*math.sin(a+d),r*math.cos(a+d),z)) for r,d in((.8055,-w0),(.7985,-w1),(.7985,w1),(.8055,w0))])
        A,B=v
        for i in range(4): bm.faces.new((A[i],A[(i+1)%4],B[(i+1)%4],B[i]))
        bm.faces.new(A);bm.faces.new(B)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);t=obj('ringteeth',bm,s,20);o.append(t);t['lo']=.35
    o.append(lo(arc('azband',[(.8055,1.6285),(.8055,1.6515),(.8035,1.6515),(.8035,1.6285)],0,360,M['alu'],180),.5))
    bm=bmesh.new()                                                     # 600 divisions of 0-10; every tenth is long and has a number (hundreds of thousandths)
    for k in range(600):
        a=math.radians(85)-2*math.pi*k/600;z1=1.6295+(.0085 if k%10==0 else .0062 if k%5==0 else .0042);w=.00035/.8;q=[]
        for r in(.8037,.80325): q.append([bm.verts.new(T(r*math.sin(a+d),r*math.cos(a+d),z)) for d,z in((-w,1.6295),(w,1.6295),(w,z1),(-w,z1))])
        A,B=q
        for i in range(4): bm.faces.new((A[i],A[(i+1)%4],B[(i+1)%4],B[i]))
        bm.faces.new(A);bm.faces.new(B)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);t=obj('azticks',bm,M['ink'],180);o.append(lo(t,0))
    L=[text('aznum',str(k),rfr(85-6*k,.8034,1.6448),.0088,M['ink'],.0003) for k in range(60)];o.append(lo(join('aznum',L),0));return o
def azimuth_pointer(M):
    m=rfr(85,.7995,1.633);return [prism('azpointer',[(-.0045,.0150),(.0045,.0150),(.0012,.0040),(.0003,-.0005),(-.0003,-.0005),(-.0012,.0040)],-.0035,-.0023,m,M['red'],0,1),bar('azpointb',[at(m,0,-.0029,.0145),at(m,0,-.0029,.0225),at(m,0,.004,.0235)],.007,.0014,M['steelin'],m.to_3x3()@Vector((1,0,0)),.0002)]
def stopper(M,o):
    """travel lock of the turret beside the loader [R fig 43]; photo 04 of No. 35"""
    w=M['white_in'];m=rfr(-66,RK,1.632);o.append(boxo('stbase',off(m,0,.004,0),(.100,.014,.104),w,.004));o+=bolts('stb',m,((.038,.038),(-.038,.038),(.038,-.038),(-.038,-.038)),w,.009,.011)
    o.append(lat('stbody',[(.008,0),(.008,.040),(.014,.034),(.086,.034),(.090,.030),(.090,0)],m,w,36));o.append(lat('stcap',[(.088,0),(.088,.024),(.101,.024),(.104,.020),(.104,0)],m,M['steelin'],24));h=at(m,0,.097,0);d=(m.to_3x3()@Vector((-.45,.25,-.86))).normalized()
    o.append(lathe('sthandle',[(-.018,0),(-.018,.009),(.022,.009),(.028,.0085),(.040,.013),(.078,.0165),(.098,.0150),(.110,.009),(.114,0)],h,d,w,20));o.append(cyl('stknob',at(m,0,.10,0),at(m,0,.126,0),.0095,M['steelin'],14));o.append(lathe('strep',[(-.004,0),(-.004,.013),(.008,.013),(.008,0)],at(m,0,.118,0),ax(m),M['steelin'],10,20))
# ================================================================ traverse mechanism, left wall [R figs 44-46]
def traverse(M,o):
    g=M['green_in'];k=.00122;m=frame(T(*TW),D(TD.x,TD.y,0));xy=lambda px,py:(-(px-1146)*k,(287-py)*k)
    ang=[math.radians(t) for t in range(0,360,6)];r=.137;pl=[]
    for t in ang:                                                        # face plate: circle drawn out to the upper right corner
        a,b=r*math.cos(t),r*math.sin(t)
        if 95<=math.degrees(t)<=175: s=1+.20*math.sin(math.radians((math.degrees(t)-95)/80*180))**1.2;a*=s;b*=s
        pl.append((a,b))
    o.append(prism('trface',pl,-.085,-.062,m,g,.003,2));o.append(lat('trcase',[(-.235,0),(-.235,.090),(-.215,.112),(-.110,.122),(-.080,.126),(-.080,0)],m,g,48));o+=[q for i in range(8) for q in slotscrew('trs',at(m,.122*math.cos(i*.785+.35),-.062,.122*math.sin(i*.785+.35)),ax(m),M['steelin'],.0075,.003,i)]
    # hub ring with the notches that the hand lever drops into
    o.append(lat('trring',[(-.063,.0),(-.063,.108),(-.054,.106),(-.052,.098),(-.052,0)],m,g,48))
    # motor MB-20 in two straps, brush cover, cable
    mc=at(m,.007,0,.150);ym=ax(m);o.append(lathe('motor',[(-.300,0),(-.300,.044),(-.292,.052),(-.275,.0545),(-.105,.0545),(-.095,.050),(-.090,.030),(-.070,.028),(-.070,0)],mc,ym,M['black'],48))
    for y in(-.255,-.145): 
        o.append(lathe('mstrap',[(y-.013,.0540),(y-.013,.0572),(y+.013,.0572),(y+.013,.0540)],mc,ym,g,48,32,True));o.append(boxo('mlug',m@Matrix.Translation((-.060,y,.170)),(.026,.024,.012),g,.002));o+=hexbolt('mlugb',at(m,-.060,y,.176),m.to_3x3()@Vector((0,0,1)),M['steelin'],.008)
    o.append(boxo('msaddle',m@Matrix.Translation((.007,-.200,.105)),(.080,.150,.034),g,.004));o.append(prism('mbrush',rrect(.050,.030,.006),0,.007,frame(mc+m.to_3x3()@Vector((0,-.215,.0535)),m.to_3x3()@Vector((0,0,1)),ym),M['black'],.001,1))
    # controller (rheostat) in its box with a perforated cover
    c=m@Matrix.Translation((-.138,-.150,.112));o.append(boxo('contr',c,(.136,.130,.150),g,.007,3));c2=c@Matrix.Translation((0,.0650,0));o.append(prism('contrc',rrect(.122,.136,.012),-.001,.0040,c2,g,.001,1))
    o.append(lo(multi('contrh',[(circ(.0021,6,a*.0095+(b%2)*.00475,b*.0082),.0036,.0044) for a in range(-5,6) for b in range(-6,7)],c2,M['blackgloss']),0));o+=[q for a in(1,-1) for b in(1,-1) for q in slotscrew('contrs',at(c2,a*.054,.0040,b*.061),ym,M['steelin'],.0042,.002,a+b)]
    for a in(-.05,.05): o+=hexbolt('contrn',at(c,a,0,.0750),m.to_3x3()@Vector((0,0,1)),M['steelin'],.009)
    o.append(cyl('contrg',at(c,-.066,-.02,.045),at(c,-.090,-.02,.045),.0110,M['steelin'],6))
    # pinion housing below, wall bracket
    o.append(lat('pinh',[(-.055,0),(-.055,.030),(-.035,.0545),(.075,.0545),(.075,0)],frame(at(m,-.045,-.150,-.145),m.to_3x3()@Vector((0,0,1)),ym),g,36));o.append(cyl('pinsh',at(m,0,-.262,-.09),at(m,0,-.262,-.150),.026,M['steelin'],24))
    p=at(m,0,-.275,-.125);z=Vector((0,0,1));n=11;pts=[]
    for i in range(n):
        for d,rr in((-.30,.036),(-.12,.0415),(.12,.0415),(.30,.036)): a=2*math.pi*(i+d)/n;pts.append((rr*math.cos(a),rr*math.sin(a)))
    o.append(prism('pinion',pts,-.034,.008,frame(p,z,ym),M['steelin'],.0005,1));o.append(boxo('pinbr',m@Matrix.Translation((0,-.250,-.045)),(.120,.090,.075),g,.008,3))
    q,nw=hit(TP[0]*.9,TP[1]*.9,1.86,-TD.x,-TD.y);B=at(m,0,-.225,.02);A=q-nw*.004;L=(A-B).length;o.append(boxo('trwall',frame((A+B)/2,B-A),(.150,L,.130),g,.006,2));mw=frame(q,nw);o.append(prism('trpad',rrect(.230,.180,.02),-.006,.014,mw,M['white_in'],.003,2));o+=bolts('trpb',mw,((.095,.065),(-.095,.065),(.095,-.065),(-.095,-.065)),M['steelin'],.013,.014)
    # lettering of the three handle positions, arrows [R fig 45]
    for s_,py,a in(('ПРАВОЕ ВРАЩЕНИЕ БАШНИ',.062,32),('ЛЕВОЕ ВРАЩЕНИЕ БАШНИ',-.004,2)):
        t=math.radians(a);mm=m@Matrix.Translation((math.cos(t)*.1235,-.0618,math.sin(t)*.1235))@Matrix.Rotation(math.radians(90-a),4,'Y');mm=mm@Matrix.Rotation(math.pi,4,'Y') if 0 else mm;o.append(lo(text('trtext',s_,mm,.0062,M['inkwhite'],.0004),0))
    o.append(pipe('trcable',[at(c,-.088,-.02,.045),at(c,-.110,-.03,.055),at(m,-.12,-.16,.235),at(m,-.02,-.20,.240),at(m,.09,-.24,.225),hit(.55,.30,2.06,1,.35)[0]],.0062,M['rubber'],10))
def traverse_wheel(M):
    """hand flywheel with its folding handle; axis = shaft of the worm. Zero = neutral notch (handle at 10 o'clock)"""
    g=M['green_in'];m=frame(T(*TW),D(TD.x,TD.y,0));o=[lat('trwheel',[(-.052,0),(-.052,.088),(-.046,.0915),(-.020,.0915),(-.014,.088),(-.013,.074),(-.018,.066),(-.020,.032),(-.012,.030),(-.012,0)],m,M['black'],56),lat('trhub',[(-.014,0),(-.014,.027),(-.004,.026),(-.001,.022),(-.001,0)],m,g,32)]
    o+=slotscrew('trhs',at(m,0,-.001,0),ax(m),M['steelin'],.010,.003,.7);o+=[q for i in range(3) for q in slotscrew('trh3',at(m,.044*math.sin(i*2.094),-.0185,.044*math.cos(i*2.094)),ax(m),M['steelin'],.006,.0025,i)]
    t=math.radians(58);u=Vector((math.sin(t),0,math.cos(t)));R=m.to_3x3();h=m@(u*.072);o.append(boxo('trarm',m@Matrix.Rotation(t,4,'Y')@Matrix.Translation((0,-.010,.052)),(.026,.012,.062),g,.003));o.append(cyl('trfork',at(m,0,0,0)+R@(u*.072)+R@Vector((-.016,.004,0)),at(m,0,0,0)+R@(u*.072)+R@Vector((.016,.004,0)),.0075,M['steelin'],16))
    o.append(lathe('trgrip',[(-.012,0),(-.012,.0115),(.006,.0115),(.008,.0165),(.012,.0180),(.090,.0180),(.094,.0165),(.095,.0190),(.103,.0190),(.106,.0150),(.107,0)],h,R@Vector((0,1,0)),M['black'],24));o.append(cyl('trpin',h+R@Vector((0,.100,0)),h+R@Vector((0,.116,0)),.0075,M['steelin'],14));return o
# ================================================================ trunnion brackets, elevation gear, gun travel lock [R figs 40, 57-59]
def brackets(M,o):
    w=M['white_in'];P=[(.130,.215),(-.120,.235),(-.150,.225),(-.180,.140),(-.230,.050),(-.290,-.005),(-.440,-.085),(-.500,-.135),(-.520,-.200),(-.505,-.262),(-.440,-.300),(-.400,-.290),(-.330,-.272),(.060,-.272),(.130,-.235)]
    o.append(side('brl',P,.220,.262,TF+TV,GZ,w,.004,2));P2=[(.130,.215),(-.120,.235),(-.150,.225),(-.160,.140),(-.180,.030),(-.198,-.080),(-.198,-.245),(-.180,-.272),(.060,-.272),(.130,-.235)];o.append(side('brr',P2,-.282,-.242,TF+TV,GZ,w,.004,2))
    for x0,x1,s in((.220,.262,1),(-.282,-.242,-1)):
        xo=x1 if s>0 else x0;m=fr((xo,TF+TV,GZ),(s,0,0));o.append(lat('trcap',[(-.004,0),(-.004,.080),(.010,.080),(.013,.077),(.013,.040),(.009,.038),(.009,0)],m,w,48));o+=[q for p in ringpts(at(m,0,.012,0),ax(m),.062,6,.3) for q in hexbolt('trcb',p,ax(m),M['steelin'],.010)]
        for z in(-.20,.10): o.append(weld('brw',[V(xo+s*.001,TF+TV+.105+dy,GZ+z+dz) for dy,dz in((0,0),(.012,.07),(.018,.12))],.010,w,int(z*100)+s+50,curve=True))
    # travel lock of the gun: round plate, screw, cross bar
    v,z=TV-.340,GZ-.205;m=fr((.262,TF+v,z),(1,0,0));o.append(lat('glplate',[(-.003,0),(-.003,.060),(.008,.060),(.011,.057),(.011,.026),(.026,.024),(.026,0)],m,w,40));o+=[q for p in ringpts(at(m,0,.010,0),ax(m),.044,4,.78) for q in hexbolt('glb',p,ax(m),M['steelin'],.010)]
    o.append(cyl('glscrew',at(m,0,-.045,0),at(m,0,.085,0),.0135,M['steelin'],20));o.append(lo(multi('glthr',[(circ(.0148,16),y,y+.0016) for y in np.arange(.030,.066,.0036)],m,M['steelin']),.3));o.append(cyl('gltbar',at(m,-.012,.076,-.052),at(m,.012,.076,.052),.0080,M['steelin'],16))
def elevation(M,o):
    g=M['green_in'];v,z=EC;m=fr((.262,TF+v,z),(1,0,0));R=.092;lug=[math.radians(a) for a in(78,35,8,-22,150)];pl=[]
    for i in range(96):
        a=2*math.pi*i/96;r=R+.005
        for l in lug: d=math.atan2(math.sin(a-l),math.cos(a-l));r+=.022*max(0,1-(d/.17)**2)**.7 if abs(d)<.17 else 0
        pl.append((r*math.cos(a),r*math.sin(a)))
    o.append(prism('elflange',pl,-.002,.030,m,g,.003,2));o.append(lat('elcase',[(.028,0),(.028,.089),(.060,.089),(.074,.080),(.078,.066),(.078,.046),(.094,.044),(.097,.040),(.097,0)],m,g,56))
    for l in lug: o+=hexbolt('elb',at(m,.103*math.cos(l),.030,.103*math.sin(l)),ax(m),M['steelin'],.013,rot=l)
    # worm housing, two feet, shaft towards the handwheel
    d=D(ED.x,ED.y,ED.z);cw=T(EW[0],EW[1],EW[2]);A=cw-d*.205;B=cw-d*.085;o.append(lathe('elworm',[(0,0),(0,.036),(.004,.040),(.116,.040),(.120,.036),(.120,0)],A,d,g,36));u=Vector((1,0,0)).cross(d).normalized();mid=(A+B)/2
    o.append(boxo('elweb',frame(mid+Vector((-.030,0,0)),(1,0,0),d),(.092,.052,.108),g,.006,2))
    for s in(-.052,.052):
        p=mid+d*s-u*.0;q=Vector((p.x,p.y,p.z))+Vector((0,-u.y,-u.z))*(.060 if u.z>0 else -.060);q.x=.262
        o.append(cyl('elfoot',q-Vector((.004,0,0)),q+Vector((.046,0,0)),.018,g,24));o+=hexbolt('elfb',q+Vector((.046,0,0)),(1,0,0),M['steelin'],.012)
    o.append(lathe('elneck',[(0,0),(0,.029),(.052,.027),(.054,.0225),(.066,.0225),(.066,0)],B-d*.002,d,g,28));o.append(lathe('elnut',[(0,0),(0,.033),(.012,.033),(.012,0)],B+d*.040,d,M['steelin'],8,20))
    n=12;pts=[]                                                          # pinion in mesh with the sector, inside of the bracket
    for i in range(n):
        for dd,rr in((-.30,.036),(-.12,.0465),(.12,.0465),(.30,.036)): a=2*math.pi*(i+dd)/n+PA;pts.append((rr*math.cos(a),rr*math.sin(a)))
    o.append(prism('elpin',pts,-.056,-.006,m,M['steelin'],.0006,1));o.append(cyl('elshaft',at(m,0,-.060,0),at(m,0,.02,0),.024,M['steelin'],24))
    # switches of the electric firing gear: gun and machine gun, on a plate over the casing [R fig 57]
    s=fr((.352,TF+v-.030,z+.118),(0,-.6,.8),(0,.8,.6));o.append(boxo('swbox',s@Matrix.Translation((0,-.014,0)),(.086,.030,.046),M['black'],.004));o+=toggle('swgun',off(s,.020,.001,-.006),M,1.0,False)+toggle('swmg',off(s,-.020,.001,-.006),M,1.0,False);o.append(bar('swarm',[at(s,.030,-.022,0),at(s,.060,-.040,-.02),V(.285,TF+v-.012,z+.080)],.022,.004,g,(1,0,0),.001))
    for x,t in((.020,'ПУШКА'),(-.020,'ПУЛЕМЕТ')): o.append(lo(text('swt',t,off(s,x,.0012,.0145),.0070,M['inkwhite'],.0003),0))
    o.append(pipe('swcab',[at(s,-.040,-.012,0),at(s,-.062,-.016,.02),T(.300,v+.10,z+.17),T(.268,v+.24,z+.19),T(.268,TV-.16,GZ+.10),T(.268,TV-.10,GZ+.21),T(.29,.80,2.345)],.0060,M['rubber'],10))
def elev_wheel(M):
    d=D(ED.x,ED.y,ED.z);m=frame(T(*EW),d,(0,0,1));o=[lat('elrim',[(-.022,.085),(-.022,.079),(-.026,.078),(-.026,.085),(-.022,.087),(.012,.087),(.016,.084),(.016,.074),(.011,.074),(.009,.080),(-.020,.080)],m,M['black'],56,32),lat('eldisc',[(.004,0),(.004,.081),(.011,.081),(.011,.028),(.020,.026),(.020,0)],m,M['green_in'],48),lat('elhub',[(-.052,0),(-.052,.021),(.006,.021),(.006,0)],m,M['green_in'],28)]
    o.append(lat('elhubn',[(.019,0),(.019,.015),(.031,.015),(.031,0)],m,M['steelin'],6,20));t=math.radians(205);h=at(m,.060*math.sin(t),.010,.060*math.cos(t));o.append(lat('elgrip',[(0,0),(0,.0130),(.010,.0150),(.012,.0185),(.018,.0175),(.108,.0165),(.112,.0190),(.120,.0185),(.123,.0140),(.123,0)],frame(h,d),M['black'],24))
    r=(h-m.translation).normalized();o.append(cyl('eltrp',h+d*.020+r*.018-r.cross(d)*.010,h+d*.020+r*.018+r.cross(d)*.010,.005,M['steelin'],12));o.append(bar('eltrig',[h+d*.014+r*.018,h+d*.034+r*.030,h+d*.062+r*.044,h+d*.088+r*.050],.014,.0045,M['steelin'],r.cross(d),.001,.008));o.append(boxo('elcontact',frame(at(m,.045*math.sin(1.1),.012,.045*math.cos(1.1)),d),(.030,.012,.022),M['black'],.002));return o
# ================================================================ gun: parts that swing with it
def gun_static(M,o):
    g=M['green_in'];a=D(0,-1,0);c0=Q(0,.150,0);lz=lambda b:.150-b;Zs=Vector((0,0,1))
    o.append(lathe('cradle',[(0,.1010),(0,.136),(.004,.1385),(lz(-.330),.1385),(lz(-.332),.1450),(lz(-.386),.1450),(lz(-.390),.1420),(lz(-.390),.1010)],c0,a,g,72,32,True));fl=fr(q3(0,.075,0),(0,-1,0));f=prism('crflange',rrect(.356,.306,.030),0,.030,fl,g,.004,2);o.append(f)
    o+=bolts('crfb',fl,[(x*.158,z) for x in(1,-1) for z in(-.125,-.045,.045,.125)]+[(x,z*.134) for x in(-.075,.075) for z in(1,-1)],g,.014,.030)
    for s,L in((1,.262),(-1,.204)): o.append(lathe('trunnion',[(0,0),(0,.074),(L-.128,.066),(L-.124,.052),(L-.094,.052),(L-.094,0)],Q(s*.125,0,0),(s,0,0),g,40))
    # upper guide plate, two rubber buffers, lug for the recoil rods [R fig 54]
    o.append(gside('guide',[(-.150,.128),(-.150,.158),(-.560,.158),(-.564,.154),(-.564,.146),(-.390,.128)],-.0325,.0325,g,.002));o+=[q for b in(-.19,-.26,-.33) for q in hexbolt('gdb',Q(0,b,.157),(0,0,1),g,.014)]
    for s in(1,-1): o.append(boxo('bufh',Matrix.Translation(Q(s*.128,-.372,0)),(.040,.034,.090),g,.004));o.append(cyl('buffer',Q(s*.128,-.385,0),Q(s*.128,-.4085,0),.019,M['rubber'],24,.004))
    o.append(gside('beard',[(-.155,-.100),(-.385,-.100),(-.385,-.300),(-.379,-.306),(-.363,-.306),(-.290,-.228),(-.200,-.165)],-.128,.128,g,.007,3))
    for s in(1,-1): o.append(cyl('rrod',Q(s*.066,-.345,-.268),Q(s*.066,-.90,-.268),.0195,M['bare'],24));o.append(lat('rnut',[(0,0),(0,.031),(.020,.031),(.022,.028),(.022,0)],fr(q3(s*.066,-.385,-.268),(0,-1,0)),M['steelin'],6,20));o.append(cyl('rend',Q(s*.066,-.345,-.268),Q(s*.066,-.322,-.268),.026,M['steelin'],6))
    # elevation sector with its frame [R figs 54, 59]
    f0=lambda ang,r:(-r*math.cos(math.radians(ang)),-r*math.sin(math.radians(ang)));p=math.degrees(.0188/SCR);tips=[];ang=2.2;n=int(37/p)
    for i in range(n):
        for d,r in((.0,SCR-.0135),(.22,SCR-.0135),(.36,SCR),(.62,SCR),(.76,SCR-.0135)): tips.append(f0(ang+(i+d)*p,r))
    sec=tips+[f0(ang+37.5,SCR-.0135),f0(ang+37.5,SCR-.062)]+[f0(ang+37.5-37.5*i/10,SCR-.062) for i in range(1,10)]+[f0(ang,SCR-.062)];o.append(prism('sector',sec,0,.050,SIDE(GX+.206,TF+TV,GZ),M['steelin'],.0008,1))
    fr_=[(-.130,.045),(-.360,.045),(-.500,.030),f0(4,SCR-.020),f0(38,SCR-.020),(-.374,-.324),(-.305,-.225),(-.205,-.150),(-.130,-.050)];pf=gside('secframe',fr_,.198,.209,g,.003);cut(pf,prism('c',[(-.160,.015),(-.290,.015),(-.290,-.045),(-.270,-.062),(-.160,-.062)],-.02,.04,SIDE(GX+.198,TF+TV,GZ),None));o.append(pf);ms=SIDE(GX+.209,TF+TV,GZ)
    for t in(10,20,30): o+=hexbolt('secb',at(ms,*[(q[0],.047,q[1]) for q in [f0(t,SCR-.042)]][0]),(1,0,0),M['steelin'],.017,rot=t)
    for b,z in((-.21,.020),(-.33,.020),(-.225,-.090)): o.append(cyl('secsp',Q(.095,b,z*.8),Q(.200,b,z),.026,g,24));o+=hexbolt('secsb',Q(.209,b,z),(1,0,0),M['steelin'],.014)
    for b,z in((-.302,-.118),(-.340,-.205)): m=fr(q3(.209,b,z),(1,0,0));o.append(lat('lockeye',[(-.004,.0145),(-.004,.030),(.016,.030),(.018,.027),(.018,.0145)],m,g,28,32))     # two sockets of the travel lock (0 and 16 deg)
def guard(M,o):
    """guard plates, yoke with the balance weights, trigger gear, level, blocking device [R figs 5, 57, 63; photo 04 of No. 35]"""
    g=M['green_in'];s=M['steelin'];L=[(-.395,.085),(-.420,.130),(-1.075,.130),(-1.100,.105),(-1.100,-.120),(-1.065,-.355),(-.850,-.355),(-.690,-.165),(-.640,-.120),(-.395,-.080)]
    pl=gside('guardl',L,.190,.196,g,.0015,1);cut(pl,prism('c',[(a-.60,b+.055) for a,b in rrect(.170,.034,.0165)],-.02,.02,SIDE(GX+.193,TF+TV,GZ),None));o.append(pl)
    pr=gside('guardr',[(-.560,.130),(-1.075,.130),(-1.100,.105),(-1.100,-.120),(-1.065,-.355),(-.850,-.355),(-.690,-.165),(-.560,-.120)],-.236,-.230,g,.0015,1);o.append(pr);o.append(bar('guardrj',[Q(-.150,-.300,-.045),Q(-.200,-.36,-.045),Q(-.2285,-.50,-.045),Q(-.2285,-.600,-.045)],.110,.006,g,(0,0,1),.001));o.append(bar('guardlj',[Q(.120,-.300,-.0),Q(.1875,-.385,-.0),Q(.1875,-.47,-.0)],.120,.006,g,(0,0,1),.001))
    for x,q in((.196,1),(-.236,-1)):
        for z in(.02,.08): o+=hexbolt('gjb',Q(x,-.440 if q>0 else -.580,z-(.05 if q>0 else 0)),(q,0,0),g,.010)
        o.append(bar('guardrim',[Q(x-q*.003,-.43 if q>0 else -.57,.128),Q(x-q*.003,-1.07,.128)],.018,.006,g,(1,0,0),.001))
        o.append(bar('gdiag',[Q(x+q*.002,-.72,-.150),Q(x+q*.002,-.900,-.340)],.034,.006,g,(1,0,0),.001)) if q>0 else None
    # yoke: bent strap, stack of five plates, four bolts
    o.append(bar('yoke',[Q(.1865,-.960,-.120),Q(.1865,-.960,-.335),Q(.165,-.960,-.3575),Q(-.205,-.960,-.3575),Q(-.2265,-.960,-.335),Q(-.2265,-.960,-.120)],.205,.007,g,(0,1,0),.001))
    for x,q in((.196,1),(-.236,-1)):
        for b in(-.895,-1.02): o+=hexbolt('ykb',Q(x,b,-.225),(q,0,0),g,.010)
    z=-.361
    for i,(w,l,t,cx) in enumerate(((.400,.205,.010,-.020),(.404,.212,.010,-.016),(.398,.214,.010,-.022),(.402,.218,.012,-.018),(.424,.232,.012,-.026))):
        k=.034+.004*i;pol=[(-w/2,-l/2),(w/2-k,-l/2),(w/2,-l/2+k),(w/2,l/2-k),(w/2-k,l/2),(-w/2,l/2)];o.append(prism('weight',pol,0,t,fr(q3(cx,-.962+.002*(i%2),z),(0,0,-1),(0,1,0)),g,.0015,1));z-=t+.0004
    for a in(-.125,.105):
        for b in(-.905,-1.018): o+=hexbolt('wbolt',Q(a,b,z+.0005),(0,0,-1),g,.0145);o.append(cyl('wboltt',Q(a,b,z-.008),Q(a,b,z-.022),.0068,M['brass'],14))
    # electric trigger: magnet, press lever, hand lever with cord
    m=fr(q3(.196,-.700,.045),(1,0,0));o.append(boxo('magnet',m@Matrix.Translation((0,.032,0)),(.076,.062,.118),M['black'],.007,3));o.append(cyl('magcap',at(m,0,.032,.058),at(m,0,.032,.074),.020,M['black'],24));o+=[q for a in(1,-1) for b in(-.03,.03) for q in slotscrew('mags',at(m,a*.047,.006,b),(1,0,0),s,.006,.0025,a+b*9)];o.append(boxo('magear',m@Matrix.Translation((0,.003,0)),(.112,.007,.092),M['black'],.002,1))
    o.append(cyl('magrod',at(m,0,.032,-.058),at(m,0,.032,-.090),.009,s,16));o.append(boxo('press',m@Matrix.Translation((0,.026,-.106)),(.056,.040,.034),s,.004));p=at(m,-.076,.008,.048);o.append(cyl('trlp',p-Vector((.012,0,0)),p+Vector((.014,0,0)),.0085,s,16));o.append(bar('trlever',[p+Vector((.008,0,0)),p+Vector((.012,.010,-.040)),p+Vector((.014,.024,-.110))],.016,.006,s,(0,1,.2),.0015));o.append(cyl('trroll',p+Vector((.006,.024,-.112)),p+Vector((.024,.024,-.112)),.018,s,24))
    o.append(pipe('trcord',[p+Vector((.012,.008,-.030)),p+Vector((.030,.030,-.060)),p+Vector((.034,.034,-.150)),p+Vector((.032,.030,-.235))],.0028,M['fabric'],8));o.append(lathe('trknob',[(0,0),(.004,.010),(.014,.013),(.024,.010),(.028,0)],p+Vector((.032,.030,-.232)),(0,0,-1),M['wood'],18))
    # blocking device No. 52 on the right plate
    m=fr(q3(-.2285,-.505,.060),(-1,0,0));m=fr(q3(-.236,-.640,.060),(-1,0,0));o.append(boxo('block',m@Matrix.Translation((0,.030,0)),(.118,.060,.078),M['black'],.005,3));o.append(cyl('blockbtn',at(m,.059,.036,.010),at(m,.082,.036,.010),.011,M['red'],20));o.append(prism('blockc',rrect(.102,.062,.006),.0595,.063,m,M['black'],.001,1));o+=[q for a in(1,-1) for b in(1,-1) for q in slotscrew('bls',at(m,a*.043,.063,b*.024),(-1,0,0),s,.004,.002,a+b)];o.append(lo(text('blt','ПРИБОР №52',off(m,0,.0631,0),.0090,M['inkwhite'],.0003),0));o.append(pipe('blwire',[at(m,-.058,.030,0),at(m,-.085,.030,.004),Q(-.222,-.47,.150),Q(-.214,-.385,.160),Q(-.10,-.355,.166),Q(.02,-.20,.165),Q(.10,-.14,.150),Q(.17,-.13,.10),Q(.19,-.16,.03)],.0062,M['fabric'],10))
    o.append(pipe('magwire',[at(m,0,0,0)*0+Q(.225,-.700,.118),Q(.222,-.660,.150),Q(.200,-.56,.152),Q(.200,-.45,.110),Q(.206,-.38,.085),Q(.19,-.16,.03)],.0055,M['fabric'],10))
    for b,z_ in((-.56,.151),(-.47,.119)): o.append(clip('wclip',Q(.1965+.0055,b,z_),(0,1,0),(1,0,0),.0055,s,.012))
    # recoil gauge: ruler 240-340 mm on the left plate
    m=fr(q3(.196,-.905,-.075),(1,0,0));o.append(prism('rgauge',rrect(.150,.026,.002),-.0005,.0030,m,M['scaleplate'],.0005,1));o.append(lo(multi('rgt',[([(-(.0005+dx),.0125),(.0005-dx,.0125),(.0005-dx,.0125-h),(-(.0005+dx),.0125-h)],.0029,.0034) for dx,h in [(-.055+.01*i,.010 if i%5==0 else .006) for i in range(12)]],m,M['ink']),0))
    for i,t in((0,'240'),(5,'290'),(10,'340')): o.append(lo(text('rgn',t,off(m,.055-.01*i,.0031,-.0045),.0075,M['ink'],.0003),0))
    o+=[q for a in(1,-1) for q in slotscrew('rgs',at(m,a*.070,.003,0),(1,0,0),s,.0035,.0018,a)]
def recoil_pointer(M):
    m=fr(q3(.196,-.905,-.075),(1,0,0));return [prism('rpoint',[(.055-.004,.0190),(.055+.004,.0190),(.055+.004,.0165),(.055,.0095),(.055-.004,.0165)],.0032,.0052,m,M['red'],.0003,1),boxo('rslide',off(m,.055,.0040,.0200),(.018,.0060,.010),M['steelin'],.001)]
LVL=(.196,-.985,.030)                                                  # side level: the pivot of its base on the left guard plate (x,b,z)
# all sizes off the two views of [R fig 63] at .11 mm a pixel, the 86 mm between its screws giving the scale. Local: a ahead (the reader's left), h away from the plate, b up
LV0,LVR,LVW=-4.8,.0565,.0454                                           # deg: where 0 stands on the arc of hundreds; its radius; how far out the worm lies
def hullof(P):
    P=sorted(set(P));c=lambda o,a,b:(a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0]);R=[]
    for Q_ in(P,P[::-1]):
        h=[]
        for p in Q_:
            while len(h)>1 and c(h[-2],h[-1],p)<=0: h.pop()
            h.append(p)
        R+=h[:-1]
    return R
def lv_arc(r,a0,a1,n=18): t0,t1=math.asin(a0/r),math.asin(a1/r);return [(r*math.sin(t0+(t1-t0)*k/n),r*math.cos(t0+(t1-t0)*k/n)) for k in range(n+1)]
def lv_top(m,deg,h,r=LVR):
    """a place on the arc: looks along the radius, its upper edge ahead, as the man behind the gun reads it"""
    t=math.radians(deg);R=m.to_3x3();return frame(at(m,r*math.sin(t),h,r*math.cos(t)),R@Vector((math.sin(t),0,math.cos(t))),R@Vector((math.cos(t),0,-math.sin(t))))
def level(M,o):
    s=M['steelin'];k=M['black'];m=fr(q3(*LVL),(1,0,0))
    o.append(prism('lvbase',hullof(circ(.0117,28,-.043,0)+circ(.0117,28,.043,0)+circ(.0268,44,0,0)),0,.0066,m,k,.0012,2));o.append(prism('lvneck',circ(.0205,48,0,0),.0060,.0310,m,k,0,1))
    for a in(1,-1):
        c=off(m,a*.043,.0066,0);o.append(cyl('lvnut',at(c,0,0,0),at(c,0,.0080,0),.0092,s,6));o.append(cyl('lvstud',at(c,0,.0078,0),at(c,0,.0112,0),.0046,s,18));o.append(multi('lvslot',[([(r*math.cos(t)-w*math.sin(t),r*math.sin(t)+w*math.cos(t)) for r,w in((.0050,-.0009),(.0086,-.0009),(.0086,.0009),(.0050,.0009))],.0079,.0083) for t in[math.radians(30+60*i) for i in range(6)]],c,M['ink']))
    # the box: a drum below, upright cheeks, on top the arc with the scale of hundreds on a raised band
    low=[(-.0262*math.cos(t),-.0262*math.sin(t)) for t in np.linspace(0,math.pi,28)][::-1]
    o.append(prism('lvbox',[(.0248,.0)]+lv_arc(.0540,.0248,-.0270)+[(-.0270,.0)]+low[::-1][1:-1],.0300,.0605,m,k,.0010,2));o.append(prism('lvband',lv_arc(LVR,.0247,-.0269)+lv_arc(.0520,-.0269,.0247),.0425,.0556,m,k,.0004,1))
    for v in range(-1,6): o.append(lo(text('lvn',str(abs(v)),lv_top(m,LV0+6*v,.0474),.0046,M['dialwhite'],.0003),0));o.append(lo(prism('lvtick',[(-.0018,-.00025),(.0018,-.00025),(.0018,.00025),(-.0018,.00025)],0,.0003,lv_top(m,LV0+6*v,.0533),M['dialwhite'],0,1),0))
    o.append(lo(prism('lvidx',[(-.0003,-.0018),(.0003,-.0018),(.0003,.0018),(-.0003,.0018)],0,.0003,lv_top(m,math.degrees(math.asin(-.0236/LVR)),LVW),M['dialwhite'],0,1),0))      # the drum is read against this
    w=lambda a:at(m,a,LVW,.0306);o.append(lathe('lvcone',[(0,0),(0,.0120),(.0040,.0076),(.0040,0)],w(.0246),m.to_3x3()@Vector((1,0,0)),k,32));o.append(cyl('lvwnut',w(.0284),w(.0380),.0080,s,6));o.append(cyl('lvwstud',w(.0378),w(.0414),.0046,s,18))
def level_tube(M):
    """what the worm tilts: the base with the index that runs along the hundreds, and in its two ears the brass tube, its window upwards; axis = level's pivot"""
    m=fr(q3(*LVL),(1,0,0));k=M['black'];b=M['brass'];X=m.to_3x3()@Vector((1,0,0));H=.0746;c=lambda x:at(m,x,H,0);up=(0,0,1)
    o=[prism('lvarm',[(-.0032,.0560),(-.0128,.0546),(-.0150,.0360),(-.0240,.0130),(-.0240,-.0105),(.0240,-.0105),(.0240,.0130),(.0010,.0360)],.0609,.0640,m,k,.0006,2),lat('lvpivot',[(.0636,0),(.0636,.0155),(.0648,.0155),(.0648,.0140),(.0642,.0138),(.0642,0)],m,k,40)]
    o.append(prism('lvtab',lv_arc(LVR+.0002,-.0032,-.0128,8)+lv_arc(.0535,-.0128,-.0032,8),.0558,.0640,m,M['scaleplate'],.0003,1));o.append(lo(prism('lvtabl',[(-.0022,-.0003),(.0022,-.0003),(.0022,.0003),(-.0022,.0003)],0,.0003,lv_top(m,LV0,.0582,LVR+.0002),M['ink'],0,1),0))
    t=lathe('lvtube',[(-.0345,0),(-.0345,.0100),(-.0338,.0107),(-.0245,.0107),(-.0240,.0102),(.0240,.0102),(.0245,.0107),(.0338,.0107),(.0345,.0100),(.0345,0)],c(0),X,b,40,32);cut(t,lathe('c',[(-.0146,0),(-.0146,.0078),(.0146,.0078),(.0146,0)],c(0),X,None,32,None),boxo('c',off(m,0,H,.0090),(.0292,.0170,.0092),None,0));o.append(t)
    o.append(multi('lvknurl',[([(r*math.cos(a),r*math.sin(a)) for r,a in((.0104,q-.05),(.01115,q),(.0104,q+.05))],x0,x1) for q in np.linspace(0,2*math.pi,30,endpoint=False) for x0,x1 in((-.0332,-.0250),(.0250,.0332))],frame(c(0),X,up),b))
    o.append(cyl('lvglass',c(-.0144),c(.0144),.0066,M['glass'],24))
    for x in(-.0207,.0207): o.append(lathe('lvear',[(x-.0034,0),(x-.0034,.0118),(x-.0028,.0126),(x+.0028,.0126),(x+.0034,.0118),(x+.0034,0)],c(0),X,k,36));o.append(boxo('lvearj',off(m,x,.0668,.0005),(.0066,.0080,.0190),k,.0008))
    o.append(lo(multi('lvmark',[(circ(.0069,16,0,0)[:9],x-.00025,x+.00025) for x in(-.0102,.0102)],frame(c(0),X,up),M['ink']),0));return o
def level_bubble(M):
    m=fr(q3(*LVL),(1,0,0));o=lathe('bubble',[(-.0069,0),(-.0062,.0020),(-.0040,.0032),(.0040,.0032),(.0062,.0020),(.0069,0)],at(m,0,.0746,.0038),m.to_3x3()@Vector((1,0,0)),M['dialwhite'],16);return [o]
def level_drum(M):
    m=fr(q3(*LVL),(1,0,0));X=m.to_3x3()@Vector((-1,0,0));c=at(m,-.0270,LVW,.0306);f=frame(c,X,(0,0,1));o=[lat('lvd1',[(-.0015,0),(-.0015,.0187),(.0290,.0187),(.0290,0)],f,M['scaleplate'],48),lat('lvd2',[(.0288,0),(.0288,.0192),(.0302,.0206),(.0666,.0206),(.0688,.0190),(.0688,0)],f,M['black'],48)]
    o.append(lo(multi('lvk',[([(r*math.cos(a),r*math.sin(a)) for r,a in((.0204,t-.03),(.0213,t),(.0204,t+.03))],.0308,.0660) for t in np.linspace(0,2*math.pi,44,endpoint=False)],f,M['black']),.0))
    # 100 divisions of one thousandth, figures 0..9 for the tens: 0 on top, 9 8 7 6 5 down the reader's side, their upper edge ahead [R fig 63]
    L=ax(m);Z=Vector((0,0,1));it=[]
    for i in range(100):
        a=math.radians(3.6*i);d=Z*math.cos(a)-L*math.sin(a);u=-Z*math.sin(a)-L*math.cos(a)
        x0,y0=[v.dot(f.to_3x3()@Vector((1,0,0))) for v in(d,u)],[v.dot(f.to_3x3()@Vector((0,0,1))) for v in(d,u)]
        def tick(e,q0,q1): it.append(([(x0[0]*r+x0[1]*q,y0[0]*r+y0[1]*q) for r,q in((.01860,-e),(.01900,-e),(.01900,e),(.01860,e))],q0,q1))
        tick(.00016 if i%5 else .00026,.0010,.0052 if i%5 else .0068)
        if i%10==0: tick(.00026,.0100,.0180);o.append(lo(text('lvdn',str(i//10),frame(c+X*.0222+d*.0187,d,-X),.0056,M['ink'],.0003),0))
    o.append(lo(multi('lvdt',it,f,M['ink']),0));return o
def coax(M,o):
    g=M['green_in'];x=COAX[0]-GX;z=COAX[1];m=fr(q3(x,-.190,z),(0,-1,0));o+=dt(m,M,.12,False)
    o.append(gside('mgbr',[(-.110,-.060),(-.110,.060),(-.150,.070),(-.190,.060),(-.190,-.060),(-.150,-.070)],-.268,-.120,g,.005,2));f=fr(q3(x,-.150,z),(0,-1,0));o.append(lat('mgclamp',[(-.028,.0170),(-.028,.040),(-.024,.043),(.024,.043),(.028,.040),(.028,.0170)],f,g,40,32));o.append(boxo('mgarm',Matrix.Translation(Q(x+.045,-.150,z-.005)),(.060,.046,.060),g,.006,2))
    o.append(cyl('mgpin',Q(x-.012,-.150,z+.040),Q(x-.012,-.150,z+.078),.007,M['steelin'],14));o.append(cyl('mgpinb',Q(x-.034,-.150,z+.074),Q(x+.010,-.150,z+.074),.0055,M['steelin'],12))
    b=boxo('mgbag',Matrix.Translation(Q(x-.003,-.300,z-.130)),(.056,.150,.170),M['canvas'],.022,4);grid(b,.02);wobble(b,.005,11,3);sm(b,50);o.append(b);o.append(boxo('mgbagf',Matrix.Translation(Q(x,-.300,z-.043)),(.058,.130,.012),M['steelin'],.002))
def sight_head(M,o):
    """hinged front part of the TSh-16 in its bracket on the cradle, wiper rod [R figs 60, 61]"""
    x=SIGHT[0]-GX;z=SIGHT[1];b=M['black'];g=M['green_in'];F=(0,1,0);o.append(lathe('shead',[(0,0),(0,.029),(.040,.029),(.044,.0255),(.120,.0255),(.124,.0275),(.240,.0275),(.2415,.0205),(.2415,0)],Q(x,.020,z),D(0,1,0),b,36))
    o.append(boxo('sbox',Matrix.Translation(Q(x,.012,z+.004)),(.074,.066,.086),b,.008,3))
    for s in(1,-1): o.append(cyl('strun',Q(x+s*.034,0,z),Q(x+s*.050,0,z),.0125,M['steelin'],20))
    m=fr(q3(x,.066,z),(0,-1,0));f=prism('sframe',rrect(.150,.150,.012),0,.026,m,g,.004,2);cut(f,prism('c',rrect(.096,.112,.008),-.02,.06,m,None));o.append(f)
    for s in(1,-1): o.append(gside('sear',[(.036,-.024),(.036,.024),(-.012,.020),(-.018,0),(-.012,-.020)],x+s*.0575-.0085,x+s*.0575+.0085,g,.002))
    o.append(gside('sarm',[(.092,-.075),(.092,.070),(.045,.075),(-.080,.030),(-.080,-.040),(.040,-.075)],.128,x-.070,g,.006,2));w=[Q(x+.030,.080,z+.078),Q(x+.060,.074,z+.092),Q(x+.085,.040,z+.060),Q(x+.090,-.160,z+.050)];o.append(tube('swiper',w,.0045,M['steelin'],10));o.append(cyl('swknob',w[-1],w[-1]+D(0,-.030,0),.011,b,16))
def catcher(M):
    """spent-case catcher with loading tray in firing position [R fig 5, p 81]; its hinge lies on the yoke"""
    g=M['green_in'];x0,x1=-.212,.180;o=[]
    for x in(x0,x1): o.append(gside('casew',[(-1.115,-.330),(-1.115,-.240),(-1.170,-.190),(-1.205,.020),(-1.230,.045),(-1.480,.045),(-1.520,.005),(-1.520,-.300),(-1.500,-.330)],x-.0015,x+.0015,g,.0006,1))
    o.append(bar('casefl',[Q(-.020,-1.125,-.3285),Q(-.020,-1.500,-.3285),Q(-.020,-1.5185,-.300),Q(-.020,-1.5185,.005)],x1-x0+.001,.003,g,(1,0,0),.0005));o.append(tube('caserim',[Q(x0,-1.23,.046),Q(x0,-1.48,.046),Q(x0,-1.519,.008),Q(x1,-1.519,.008),Q(x1,-1.48,.046),Q(x1,-1.23,.046)],.0045,g,10,.012,smooth=False));o.append(cyl('casehin',Q(x0-.008,-1.108,-.3385),Q(x1+.003,-1.108,-.3385),.0075,M['steelin'],16));f=boxo('casefelt',Matrix.Translation(Q(-.02,-1.512,-.14)),(x1-x0-.02,.010,.27),M['canvas'],.003);o.append(f)
    tr=[(.070*math.cos(t),.070*math.sin(t)) for t in np.linspace(math.pi*1.05,math.pi*1.95,15)];m=fr(q3(0,-1.345,.015),(0,-1,0));o.append(prism('casetray',tr+[(a*.955,b*.955) for a,b in tr[::-1]],0,.150,m,M['steelin'],.0004,1));o.append(cyl('traypin',Q(-.09,-1.365,-.045),Q(.09,-1.365,-.045),.006,M['steelin'],12))
    for s in(-1,1): o.append(bar('trayarm',[Q(s*.055,-1.365,-.028),Q(s*.080,-1.365,-.045),Q(x1-.002 if s>0 else x0+.002,-1.365,-.045)],.026,.004,g,(0,1,0),.0008))
    return o
# ================================================================ breech (recoils)
def breech(M):
    g=M['green_in'];s=M['steelin'];b=M['bare'];o=[lathe('btail',[(0,.0428),(0,.0990),(.440,.0990),(.440,.0428)],Q(0,.0202,0),D(0,-1,0),g,64,32,True)]
    P=[(BR,-BH),(BR,BH),(BF+.076,BH),(BF,BH-.050),(BF,-BH)];k=gside('bring',P,-BW,BW,g,.0045,3);m=fr(q3(0,BF,0),(0,-1,0))
    c=[prism('c',[(.060*math.cos(t),.060*math.sin(t)) for t in np.linspace(math.pi,2*math.pi,25)]+[(.060,.30),(-.060,.30)],-.262,.05,m,None),boxo('c',Matrix.Translation(Q(0,(-.64-.80)/2,-.02)),(.151,.161,.60),None,0),boxo('c',Matrix.Translation(Q(0,-.47,.19)),(.072,.36,.12),None,0),lathe('c',[(0,0),(0,.0575),(.012,.0525),(.250,.0520),(.250,0)],Q(0,-.655,0),D(0,1,0),None,40)]
    for x in(1,-1): c.append(boxo('c',Matrix.Translation(Q(x*.150,BF+.05,BH+.012))@Matrix.Rotation(math.radians(x*-28),4,'Y'),(.12,.9,.04),None,0))
    cut(k,*c);sm(k,32);o.append(k);o.append(lathe('chamber',[(0,.0430),(0,.0540),(.235,.0540),(.235,.0510),(.010,.0480)],Q(0,-.645,0),D(0,1,0),b,48,32,True));mk=fr(q3(BW*.0+.0,BF,0),(0,-1,0))
    # steel lining of the loading trough, marks
    tr=[(.0605*math.cos(t),.0605*math.sin(t)) for t in np.linspace(math.pi,2*math.pi,25)];o.append(prism('trough',tr+[(a*.972,b_*.972) for a,b_ in tr[::-1]],-.2285,-.004,mk,b,0,1));o.append(lo(text('bnum','ЗИС-С-53',off(mk,-.105,.0002,-.115),.0135,g,.0012),0));o.append(lo(text('bnum','№ 2417  1945 г',off(mk,-.100,.0002,-.140),.0110,g,.0012),0))
    # holder with brake (left) and recuperator (right) under the ring
    o.append(gside('holder',[(-.455,-.190),(-.455,-.262),(-.470,-.330),(-.690,-.330),(-.705,-.300),(-.705,-.190)],-.142,.142,g,.012,3));o+=[q for x in(-.118,.118) for bb in(-.49,-.67) for q in hexbolt('hob',Q(x,bb,-.330),(0,0,-1),g,.016)]
    for x,n in((.066,'т'),(-.066,'н')):
        o.append(lathe('reccyl',[(0,0),(0,.045),(.004,.0585),(.026,.0585),(.028,.0555),(.560,.0555),(.562,.0585),(.592,.0585),(.596,.055),(.596,0)],Q(x,-.442,-.268),D(0,-1,0),g,56));o.append(lathe('recnut',[(0,.0205),(0,.043),(.016,.043),(.018,.040),(.018,.0205)],Q(x,-.443,-.268),D(0,1,0),g,40,32,True));e=fr(q3(x,-1.038,-.268),(0,-1,0));o.append(lat('recend',[(-.002,0),(-.002,.032),(.006,.030),(.006,.016),(.012,.015),(.012,0)],e,s,6 if x<0 else 32,20));o+=[q for i in range(6) for q in hexbolt('recb',at(e,.0445*math.cos(i*1.047),0,.0445*math.sin(i*1.047)),ax(e),s,.007)]
    o.append(gside('recsadd',[(-.980,-.200),(-.980,-.300),(-1.020,-.300),(-1.020,-.200)],-.110,.110,g,.006,2))
    # closing gear on the right side [R fig 53]: crank, spring cups, opening lever, extractor lever
    x=-BW;f=fr(q3(x,-.888,-.076),(-1,0,0));o.append(lat('crank',[(-.004,0),(-.004,.050),(.010,.050),(.012,.046),(.012,.033),(.030,.031),(.033,.028),(.033,0)],f,g,40));o.append(prism('crankpl',[(.078,.050),(.030,.062),(-.062,-.020),(-.060,-.070),(-.020,-.112),(.030,-.100),(.066,-.030)],-.001,.010,f,g,.003,2));o.append(lat('crank2',[(.008,0),(.008,.024),(.022,.024),(.024,.021),(.024,0)],fr(q3(x,-.868,-.138),(-1,0,0)),s,28))
    H=lambda bb,z,h:Q(x-h,bb,z);o.append(bar('blever',[H(-.888,-.076,.026),H(-.845,.000,.028),H(-.800,.085,.030),H(-.770,.140,.032)],.028,.010,g,(1,0,0),.002));o.append(cyl('bknob',H(-.770,.150,.010),H(-.770,.150,.052),.0155,g,20,.004));o.append(bar('blatch',[H(-.795,.110,.040),H(-.772,.176,.044),H(-.735,.180,.044)],.014,.005,s,(1,0,0),.001))
    A,B=H(-.800,-.004,.022),H(-.395,.118,.022);d=(B-A).normalized();o.append(lathe('scup1',[(0,0),(0,.011),(.030,.011),(.034,.017),(.200,.017),(.202,.014),(.202,0)],A,d,s,28));o.append(lathe('scup2',[(.190,0),(.190,.0205),(.360,.0205),(.364,.024),(.395,.024),(.400,.020),(.423,.010),(.423,0)],A,d,s,28));o.append(boxo('scupl',frame(B-d*.010,(-1,0,0),d),(.040,.046,.050),g,.005,2))
    o.append(bar('extl',[H(-.735,-.120,.012),H(-.700,-.116,.014),H(-.545,-.130,.014)],.030,.009,s,(1,0,0),.002));o.append(cyl('extax',H(-.700,-.116,-.004),H(-.700,-.116,.026),.017,s,24));o.append(cyl('extk',H(-.552,-.130,.0),H(-.552,-.130,.028),.012,s,18));return o
def wedge(M):
    """vertical wedge, closed. Opens 0.130 m downwards; upper face hollowed so that the case slides over it"""
    s=M['bare'];w=boxo('wedge',Matrix.Translation(Q(0,-.7195,-.045)),(.1495,.1590,.290),s,.0015);m=fr(q3(0,-.60,.130),(0,-1,0));cut(w,prism('c',[(.0600*math.cos(t),.0600*math.sin(t)) for t in np.linspace(math.pi,2*math.pi,25)]+[(.06,.1),(-.06,.1)],-.01,.30,m,None));sm(w,32);o=[w];f=fr(q3(0,-.7990,0),(0,-1,0))
    o.append(lat('firecap',[(-.003,0),(-.003,.026),(.003,.026),(.0045,.024),(.0045,.010),(.002,.009),(.002,0)],f,M['steelin'],32));o.append(prism('cock',rrect(.040,.018,.008),-.002,.006,off(f,0,0,-.052),M['steelin'],.0015,2))
    for x in(-1,1): o.append(boxo('wear',Matrix.Translation(Q(x*.056,-.724,.112)),(.030,.120,.034),s,.004,2))
    return o
# ================================================================ sight, fixed part
SX,SZ=SIGHT[0],GZ+SIGHT[1];SE=TV-.890                                   # x, z of the tube; SE = v of the rubber eye cup's rear edge [R fig 60: 0.89 m behind the hinge]
def sight(M,o):
    b=M['black'];s=M['steelin'];k=.00073;L=lambda px:TV-.0-(1240-px)*k;P=lambda px:T(SX,L(px),SZ);d=D(0,1,0);ln=lambda px:(px-130)*k
    o.append(lathe('ttube',[(0,0),(0,.0255),(ln(345),.0255),(ln(345),.0265),(ln(925),.0265),(ln(925),.0285),(ln(970),.0285),(ln(970),0)],P(130),d,b,44));o.append(lathe('tfront',[(0,0),(0,.0290),(ln(1240)-ln(1165)-.004,.0290),(ln(1240)-ln(1165)-.004,0)],P(1165),d,b,40))
    hb=lambda a:[(x,z) for x,z in a];Lb=[(.0,.044),(-.030,.055),(-.060,.0585),(-.092,.055),(-.118,.044),(-.118,-.044),(-.100,-.074),(-.076,-.088),(-.040,-.088),(-.016,-.074),(0,-.044)]
    o.append(side('thinge',[(a*1.18,c_) for a,c_ in Lb],SX-.036,SX+.036,TF+L(1165)+.004,SZ,b,.007,3));o+=[q for a in(-.02,-.07,-.12) for c_ in(.036,-.062) for q in slotscrew('ths',V(SX+.036,TF+L(1165)+a,SZ+c_),(1,0,0),s,.0042,.002,a*30)];o.append(prism('thlid',rrect(.080,.060,.02),-.001,.004,fr((SX+.036,TF+L(1070),SZ-.012),(1,0,0)),b,.001,1))
    for px in(690,910): o.append(lathe('tband',[(-.010,.0262),(-.010,.0300),(.010,.0300),(.010,.0262)],P(px),d,s,40,32,True))
    # clamp of the hanger, wheel box, eyepiece with its adapter ring and the brow pad
    o.append(lathe('tcol',[(-.012,.0250),(-.012,.0335),(.016,.0335),(.016,.0250)],P(268),d,b,40,32,True));o.append(lathe('twbox',[(0,0),(0,.0305),(ln(345)-ln(288),.0305),(ln(345)-ln(288),0)],P(288),d,b,40));c=T(SX,L(318),SZ);o.append(lathe('twstem',[(.020,0),(.020,.0190),(.070,.0190),(.072,.017),(.072,0)],c,(1,0,0),b,28))
    o.append(cyl('tshaft',T(SX+.050,L(345),SZ),T(SX+.050,L(1000),SZ+.004),.0055,s,14));o.append(cyl('tsleeve',T(SX+.050,L(465),SZ),T(SX+.050,L(680),SZ),.0085,b,16));o.append(cyl('tbox',T(SX+.050,L(300),SZ),T(SX+.050,L(350),SZ),.0125,b,20))
    for px in(690,910): o.append(boxo('tbrk',Matrix.Translation(T(SX+.040,L(px),SZ)),(.034,.016,.022),s,.002))
    o.append(lathe('teye',[(-.012,.0),(-.012,.0225),(.018,.0265),(.026,.0300),(.050,.0300),(.050,0)],P(108),d,b,40));o.append(lathe('tglass',[(0,0),(0,.0165),(.003,.0165),(.003,0)],P(90),d,M['glass'],32));o.append(lathe('tcup',[(-.030,.0320),(-.029,.0345),(-.010,.0270),(.012,.0245),(.012,.0195),(-.008,.0205),(-.026,.0295)],P(98),d,M['rubber'],40,40,True))
    pad=rrect(.118,.060,.026,8);mp=fr(t3(SX,L(96),SZ+.066),(0,-1,0));bp=prism('tbrow',pad,.004,.040,mp,M['rubber'],.013,4);grid(bp,.018)
    for v in bp.data.vertices:
        q=mp.inverted()@v.co
        if q.y>.015: v.co+=ax(mp)*(6.5*q.x*q.x)-ax(mp)*.004
    sm(bp,50);o.append(bp);o.append(prism('tbrowp',rrect(.100,.046,.012),.0,.006,mp,b,.001,1));o.append(bar('tbrowb',[T(SX,L(262),SZ+.030),T(SX,L(262),SZ+.066),T(SX,L(96)+.004,SZ+.066)],.024,.004,b,(1,0,0),.0008));o+=wingnut('tbrown',T(SX,L(262)-.002,SZ+.055)+D(0,-.002,0),D(0,-1,0),s,.8)
    # hanger from the roof [R fig 62]
    v=L(268);zt=ZR+.002;o.append(bx('hblock',t3(SX,v+.012,zt-.030),(.092,.050,.062),M['white_in'],.003));h=fr(t3(SX,v-.0135,zt-.052),(0,-1,0));o.append(prism('hplate',rrect(.078,.052,.004),0,.006,h,b,.001,1));o+=bolts('hpb',h,((.026,.013),(-.026,.013)),s,.009,.006);o.append(cyl('hhin',T(SX-.042,v-.020,zt-.080),T(SX+.042,v-.020,zt-.080),.0095,s,18))
    hs=prism('hstrap',[(-.029,zt-.086-SZ),(.029,zt-.086-SZ),(.019,.062),(-.019,.062)],-.003,.003,fr(t3(SX,v-.020,SZ),(0,-1,0)),b,.0008,1);cut(hs,*[lathe('c',[(-.02,0),(-.02,.0045),(.02,.0045),(.02,0)],T(SX,v-.020,zt-.105-.024*i),(0,1,0),None,16) for i in range(3)]);o.append(hs);o.append(cyl('hhin2',T(SX-.024,v-.020,SZ+.056),T(SX+.024,v-.020,SZ+.056),.0085,s,16));o.append(lathe('hclamp',[(-.009,.0330),(-.009,.0385),(.009,.0385),(.009,.0330)],P(268),d,s,40,32,True));o.append(bx('hclampl',t3(SX,v-.008,SZ+.044),(.026,.016,.020),s,.002))
    o.append(cyl('hclampb',T(SX-.020,v,SZ-.045),T(SX+.020,v,SZ-.045),.005,s,12));o+=[bx('hclampe',t3(SX+q*.007,v,SZ-.043),(.005,.018,.018),s,.001) for q in(1,-1)]
def sight_drum(M):
    """range hand wheel on the left of the tube; zero mark up"""
    k=.00073;c=T(SX+.072,TV-(1240-320)*k,SZ);f=frame(c,(1,0,0));o=[lat('rdrum',[(-.002,0),(-.002,.0225),(.004,.0235),(.030,.0235),(.033,.0215),(.033,0)],f,M['black'],40)];o.append(lo(multi('rdk',[([(.0233*math.cos(a-.04),.0233*math.sin(a-.04)),(.0244*math.cos(a),.0244*math.sin(a)),(.0233*math.cos(a+.04),.0233*math.sin(a+.04))],.006,.029) for a in np.linspace(0,2*math.pi,36,endpoint=False)],f,M['black']),0));o.append(lo(multi('rdm',[([(-.0008,.012),(.0008,.012),(.0008,.021),(-.0008,.021)],.0329,.0333)],f,M['dialwhite']),0));return o
# ================================================================ periscopes MK-4, cupola
def mk4(M,x,v,zb,name):
    """inner part of the MK-4, looking forward; axis z through (x,v) [R fig 41]"""
    b=M['black'];s=M['steelin'];O=lambda a,bv,z:T(x+a,v+bv,zb+z);o=[lathe(name+'fl',[(-.012,0),(-.012,.082),(-.004,.086),(.003,.086),(.003,0)],O(0,0,-.003),(0,0,1),b,44)];o+=[q for p in ringpts(O(0,0,-.015),(0,0,-1),.073,6,.2) for q in hexbolt(name+'b',p,(0,0,-1),s,.007)]
    o.append(lathe(name+'ball',[(-.046,0),(-.046,.040),(-.034,.054),(-.012,.058),(-.012,0)],O(0,0,-.003),(0,0,1),b,36));B=bx(name+'body',(x,TF+v,zb-.115),(.092,.060,.170),b,.006,3);o.append(B);o.append(bx(name+'win',(x,TF+v-.0295,zb-.150),(.076,.006,.046),M['glass'],.001));o.append(cut(prism(name+'winf',rrect(.090,.060,.006),0,.006,fr(t3(x,v-.029,zb-.150),(0,-1,0)),b,.001,1),prism('c',rrect(.070,.040,.003),-.02,.02,fr(t3(x,v-.029,zb-.150),(0,-1,0)),None)))
    r=boxo(name+'brow',Matrix.Translation(O(0,-.048,-.098)),(.100,.036,.032),M['rubber'],.013,4);o.append(r)
    for q in(1,-1): o.append(cyl(name+'clamp',O(q*.046,.004,-.075),O(q*.060,.004,-.075),.0110,s,16));o.append(cyl(name+'cl2',O(q*.046,.004,-.180),O(q*.056,.004,-.180),.0085,s,16))
    o.append(tube(name+'hand',[O(.050,.004,-.180),O(.052,-.004,-.205),O(.048,-.030,-.232),O(0,-.034,-.236),O(-.048,-.030,-.232),O(-.052,-.004,-.205),O(-.050,.004,-.180)],.0040,s,10));o.append(cyl(name+'lock',O(.030,.040,-.020),O(.030,.062,-.026),.0075,s,14));o.append(cyl(name+'lockb',O(.012,.058,-.025),O(.048,.058,-.025),.0045,s,10));return o
def cupola(M,o):
    """five vision blocks with shutter, brow pad and lock screws [R fig 38]; stop lever of the turning roof, radio lamp"""
    w=M['white_in'];cx,cv=S.CUPOLA_C;z=S.TURRET_ROOF_Z+.047;s=M['steelin']
    for k in range(5):
        a=math.radians(SLA+72*k);n=(-math.sin(a),-math.cos(a),0);m=fr(t3(cx+S_RI*math.sin(a),cv+S_RI*math.cos(a),z),n);h=prism('vbhouse',rrect(.196,.088,.010),-.012,.022,m,w,.003,2);cut(h,prism('c',rrect(.152,.040,.004),-.05,.06,m,None));o.append(h);o.append(prism('vbglass',rrect(.156,.044,.004),-.008,.012,m,M['glass'],.001,1))
        f=prism('vbframe',rrect(.176,.066,.008),.0215,.031,m,M['black'],.002,2);cut(f,prism('c',rrect(.140,.032,.004),-.05,.06,m,None));o.append(f);b=boxo('vbbrow',off(m,0,.036,.049),(.150,.030,.026),M['rubber'],.011,4);o.append(b);o.append(boxo('vbbrowp',off(m,0,.026,.045),(.130,.014,.016),w,.002))
        for q in(1,-1): o.append(cyl('vbknob',at(m,q*.090,.020,-.026),at(m,q*.090,.040,-.026),.0085,s,16));o+=slotscrew('vbs',at(m,q*.090,.022,.026),ax(m),s,.005,.002,q+k)
        o.append(tube('vbpull',[at(m,-.030,.030,-.026),at(m,-.026,.042,-.040),at(m,.026,.042,-.040),at(m,.030,.030,-.026)],.0032,s,8))
    a=math.radians(200);m=fr(t3(cx+(S_RI-.002)*math.sin(a),cv+(S_RI-.002)*math.cos(a),z+.115),(-math.sin(a),-math.cos(a),0));o.append(boxo('cstop',off(m,0,.010,0),(.050,.028,.044),s,.004));o.append(cyl('cstopl',at(m,0,.018,-.010),at(m,.075,.030,-.030),.006,s,14));o.append(lathe('cstopk',[(0,0),(.003,.010),(.012,.013),(.021,.010),(.024,0)],at(m,.075,.030,-.030),m.to_3x3()@Vector((1,.15,-.27)),M['black'],18))
    m=fr(t3(cx+.215,cv+.235,ZR),(0,0,-1),(0,1,0));o+=lamp('radlamp',m,M,.030)
# ================================================================ seats [R fig 40]
def pad(name,poly,M,mats,t=.042,back=True):
    o=prism(name,poly,0,t,M,mats['leather_seat'],min(.014,t*.33),4);grid(o,.05);wobble(o,.0025,9,len(poly));sm(o,50);L=[o]
    if back: L.append(prism(name+'p',[(a*.965,b*.965) for a,b in poly],-.004,.003,M,mats['greyblue_in'],.001,1))
    return L
def seats(M,o):
    s=M['steelin'];g=M['greyblue_in'];U=(0,0,1);Fw=(0,1,0)
    # gunner: pad, spring box, carrier plate with seven holes, bent tube from the left trunnion bracket
    x,v,z=.380,-.070,1.398;m=fr(t3(x,v,z),U,Fw);h=.330;P=[(.165,-.120)]+[(.165-.045+.045*math.cos(t),.120+.045*math.sin(t)) for t in np.linspace(0,math.pi/2,7)]+[(-.165+.045+.045*math.cos(t),.120+.045*math.sin(t)) for t in np.linspace(math.pi/2,math.pi,7)]+[(-.165,-.120),(-.120,-.165),(.120,-.165)];o+=pad('seatg',P,m,M)
    cp=side('gcarrier',[(.105,-.012),(-.105,-.012),(-.105,-.105),(-.080,-.128),(.080,-.128),(.105,-.105)],x-.105,x-.099,TF+v,z,g,.0015,1);cut(cp,*[lathe('c',[(-.03,0),(-.03,.0065),(.03,.0065),(.03,0)],V(x-.102,TF+v+a,z+b),(1,0,0),None,16) for a,b in((.075,-.040),(.075,-.070),(.075,-.100),(-.075,-.040),(-.075,-.070),(-.075,-.100),(0,-.110))]);o.append(cp)
    o.append(bx('gcross',(x-.045,TF+v,z-.010),(.130,.150,.014),g,.003));o+=[spring('gspr',T(x-.060+.10*i,v-.03,z-.058),T(x-.060+.10*i,v+.07,z-.030),.0085,.0014,11,s) for i in(0,1)];o+=hexbolt('gcb',T(x-.105,v+.075,z-.070),(-1,0,0),s,.012)+hexbolt('gcb',T(x-.105,v-.075,z-.070),(-1,0,0),s,.012)
    for q in(-.085,.085): o.append(prism('gweb',[(.108,-.002),(-.115,-.002),(-.115,-.010),(.085,-.052),(.108,-.052)],q-.0025,q+.0025,frame(T(x,v,z),D(0,1,0)),g,.0008,1))
    A=[T(.241,TV-.395,GZ-.262),T(.241,TV-.470,1.700),T(.245,.330,1.520),T(.258,.200,1.372),T(x-.120,.080,1.330),T(x-.120,-.120,1.326)];o.append(tube('garm',A,.0215,g,20,.02));o.append(boxo('garmf',Matrix.Translation(T(.241,TV-.400,GZ-.268)),(.036,.090,.060),g,.005,2));o+=hexbolt('garmb',T(.262,TV-.385,GZ-.262),(1,0,0),s,.014)+hexbolt('garmb',T(.262,TV-.425,GZ-.275),(1,0,0),s,.014)
    # commander's foot rest behind the gunner's seat: perforated curved tread
    f=prism('foot',[(-.115,-.010),(-.105,.014),(-.055,.026),(.055,.026),(.105,.014),(.115,-.010),(.100,-.004),(.055,.018),(-.055,.018),(-.100,-.004)],-.050,.050,fr(t3(x,v-.255,1.300),(0,-1,0)),g,.001,1);cut(f,*[boxo('c',Matrix.Translation(T(x+.052*a,v-.255+.026*b,1.31)),(.028,.012,.10),None,0) for a in(-1.4,-.5,.5,1.4) for b in(-1,0,1)]);o.append(f);o.append(bar('footarm',[T(x-.080,v-.095,1.340),T(x-.080,v-.160,1.332),T(x-.070,v-.235,1.310),T(x-.06,v-.29,1.306)],.030,.006,g,(1,0,0),.001))
    # commander: round folding seat on a clamp of the ring
    a=147.;m0=rfr(a,RK,1.700);cx,cvv=.380,-.480;m=fr(t3(cx,cvv,1.705),U,(-math.sin(math.radians(a)),-math.cos(math.radians(a)),0));o+=pad('seatc',circ(.148,48),m,M,.040);w=M['white_in'];e=lambda s_,y,z:at(m0,s_,y,z)
    for q in(.062,-.062): o.append(bar('scarm',[e(q,.060,-.020),e(q,.140,-.026),e(q,.230,-.012),e(q,.370,.000)],.030,.007,g,m0.to_3x3()@Vector((1,0,0)),.0015));o.append(bar('scear',[e(q*1.18,-.050,.020),e(q*1.18,.030,.012),e(q*1.18,.064,-.020)],.040,.008,w,m0.to_3x3()@Vector((0,0,1)),.002))
    o.append(cyl('scaxis',e(-.086,.060,-.020),e(.086,.060,-.020),.0085,s,16));o+=[spring('scspr',e(q-.022,.060,-.020),e(q+.022,.060,-.020),.0135,.0022,7,s) for q in(-.030,.030)];o.append(boxo('scbase',off(m0,0,.000,.012),(.180,.110,.012),w,.003))
    # loader: three-cornered seat hanging on straps from the ring and the cradle bracket
    x,v,z=-.480,-.070,1.352;m=fr(t3(x,v,z),U,Fw);D_=[(.150,.150),(-.120,.165),(-.160,.120),(-.150,-.050),(-.090,-.140),(.010,-.175),(.110,-.120),(.165,.060)];D_=[(-a_,b_) for a_,b_ in D_];Pn=[];n=len(D_)
    for i in range(n):
        p0,p1,p2=[Vector((*D_[(i+j)%n],0)) for j in(-1,0,1)]
        for t in(0,.25,.5,.75,1): a_=p1.lerp(p0,.32);c_=p1.lerp(p2,.32);q=a_.lerp(p1,t).lerp(p1.lerp(c_,t),t);Pn.append((q.x,q.y))
    o+=pad('seatl',Pn,m,M,.040)
    def hang(p,q,b,seed):
        p,q=Vector(p),Vector(q);d=(q-p).normalized();sd=d.cross(Vector((0,0,1))).normalized();L=strap('strl',[p,p.lerp(q,.34),p.lerp(q,.66),q],.034,.0045,M,sd,(p.lerp(q,.42)+sd.cross(d)*.0035,sd.cross(d),d));L.append(bx('strlug',(p.x,-p.y,p.z),(.034,.030,.012),s,.003));return L
    H1,H2,H3=rp(-114,RK-.012,1.700),rp(-83,RK-.012,1.700),T(-.262,.620,1.733);P1,P2,P3=at(m,.130,-.002,-.115),at(m,.150,-.002,.120),at(m,-.135,-.002,.140)
    for p,q in((P1,H1),(P2,H2),(P3,H3)): o+=hang(p,q,None,1)
    for a_ in(-114,-83): mm=rfr(a_,RK,1.700);o.append(tube('strhook',[at(mm,0,-.020,.016),at(mm,0,.006,.020),at(mm,0,.020,.004),at(mm,0,.012,-.014),at(mm,0,.000,-.010)],.0052,s,10))
    o.append(tube('strhook',[T(-.262,.630,1.764),T(-.262,.622,1.749),T(-.262,.610,1.737),T(-.262,.622,1.728),T(-.262,.630,1.734)],.0052,s,10));o.append(bar('strbr',[T(-.262,TV-.085,GZ-.262),T(-.262,TV-.170,GZ-.297),T(-.262,.625,1.767)],.036,.010,M['white_in'],(1,0,0),.002))
# ================================================================ boxes, radio, wiring
RAD={}
def radio_frame():
    a=106;return wfr(.35,-.20,1.985,math.sin(math.radians(a)),math.cos(math.radians(a)),True)
RW,RH,RDp=.360,.231,.180
def radio(M,o):
    """9-RS set at the commander's left, built after [R fig 242]: receiver above, transmitter below behind a box lid (group radio_lid), leather handle; black case [photo 04 of No. 35]. Scale: front 1122 px = .360 E"""
    b=M['black'];s=M['steelin'];z=1.985;m=radio_frame();W,H,Dp=RW,RH,RDp;c=m@Matrix.Translation((0,.034+Dp/2,0));f=off(m,0,.034+Dp,0);k=W/1122;P=lambda px,py:(-(px-626)*k,(680-py)*k)
    zc=P(0,765)[1];h1=H/2-zc;h2=zc+H/2
    o.append(boxo('radio',c@Matrix.Translation((0,-.002,zc+h1/2+.0006)),(W,Dp-.004,h1-.0012),b,.005,3));o.append(boxo('radio2',c@Matrix.Translation((0,-.003,-H/2+h2/2-.0006)),(W-.003,Dp-.006,h2-.0012),b,.004,3));o.append(boxo('radiog',c@Matrix.Translation((0,-.004,zc)),(W-.008,Dp-.014,.006),b,.0008))
    T_=lambda s_,px,py,h,ink='dialwhite',y=.0004:(lambda q:o.append(lo(text('rt',s_,off(f,q[0],y,q[1]),h,M[ink],.0003),0)))(P(px,py))
    # louvres: one row of five left, two rows right, five long ones in the side
    lou=[(-.0195,-.006),(.0195,-.006),(.0195,.003),(.0150,.0075),(-.0150,.0075),(-.0195,.003)]
    for px in(186,908,1084):
        for py in(414,478,540,600,656):
            q=P(px,py);w=boxo('rlouv',off(f,q[0],.0002,q[1]),(.037,.0080,.0125),b,.0030,3);o.append(w)
            o.append(lo(prism('rlslot',rrect(.032,.0030,.001),.0,.0009,frame(at(f,q[0],.0006,q[1]-.0070),ax(f)),M['blackgloss'],0,1),0))
    for q in(1,-1):
        cc=c@Matrix.Translation((q*W/2,0,.030));X_=cc.to_3x3()@Vector((q,0,0))
        for i in range(5): o.append(boxo('rlouvs',frame(cc.translation+Vector((0,0,.052-.026*i)),X_),(.120,.0085,.0135),b,.0032,3))
    # receiver: black plate shaped like a rounded triangle
    A=[P(525,500),P(305,705),P(738,705)];R_=(140*k,40*k,40*k);pts=[]
    for (cx,cz),r,(a0,a1) in zip(A,R_,((-28,208),(152,270),(270,388))):
        pts+=[(cx-r*math.cos(math.radians(t)),cz+r*math.sin(math.radians(t))) for t in np.linspace(180-a0,180-a1,15 if r>.02 else 8)][::1]
    import mathutils.geometry as mg_
    H_=mg_.convex_hull_2d([Vector(q) for q in pts]);pts=[pts[i] for i in H_];o.append(prism('rxplate',pts,-.001,.0030,f,M['blackgloss'],.0008,2));y0=.0030
    q=P(525,500);L0=off(f,q[0],y0,q[1]);o.append(lat('rxring',[(-.001,0),(-.001,.0385),(.0010,.0385),(.0010,.0365),(.0004,.0360),(.0004,0)],L0,b,48));o.append(prism('rxvis',[(-.0040,.0390),(.0040,.0390),(.0015,.0330),(.0003,.0300),(-.0003,.0300),(-.0015,.0330)],.0044,.0052,L0,M['inkred'],.0001,1));o.append(boxo('rxvisb',off(L0,0,.0025,.0392),(.009,.005,.004),s,.0006))
    q=P(510,665);n0=off(f,q[0],y0,q[1]);tooth=lambda r,n:[((r+(.0016 if i%4 in(1,2) else 0))*math.cos(2*math.pi*i/(4*n)),(r+(.0016 if i%4 in(1,2) else 0))*math.sin(2*math.pi*i/(4*n))) for i in range(4*n)]
    q=P(340,690);n1=off(f,q[0],y0,q[1])
    for nn,r in((n0,.0125),(n1,.0105)): o.append(prism('rxkn',tooth(r,12),.002,.014,nn,b,.0008,1));o.append(lat('rxkc',[(.013,0),(.013,r*.62),(.017,r*.52),(.018,0)],nn,s,20))
    q=P(700,595);o.append(prism('rxwin',rrect(.017,.012,.002),0,.0016,off(f,q[0],y0,q[1]),M['glass'],.0005,1));q=P(710,700);o.append(lat('rxcap',[(0,0),(0,.0105),(.006,.0105),(.008,.009),(.008,0)],off(f,q[0],y0,q[1]),b,24))
    T_('НАСТРОЙКА',510,727,.0050,y=y0+.0003);T_('ГРОМК.',345,741,.0034,y=y0+.0003);T_('РСИ-4Т',690,640,.0055,y=y0+.0003)
    # transmitter: half-round wave scale with a square crown, 160..225 [R p 359, 362]
    q=P(365,945);S0=off(f,q[0],0,q[1]);r1=.0495;r0=.0300;pol=[(r1*math.sin(t),r1*math.cos(t)) for t in np.linspace(math.radians(-90),math.radians(-42),12)]+[(-.0332,.0512),(.0332,.0512)]+[(r1*math.sin(t),r1*math.cos(t)) for t in np.linspace(math.radians(42),math.radians(90),12)]+[(r0*math.sin(t),r0*math.cos(t)) for t in np.linspace(math.radians(90),math.radians(-90),30)]
    o.append(prism('txscale',pol[::-1],-.0008,.0012,S0,M['dial'],.0003,1));it=[]
    for i in range(66):
        t=math.radians(-80+160*i/65);u=Vector((-math.sin(t),math.cos(t)));n=Vector((-u.y,u.x));l=.0062 if i%10==0 else .0046 if i%5==0 else .0030;w_=.00028 if i%5 else .0004;it.append(([tuple(u*r+n*e) for r,e in((.0480-l,-w_),(.0480,-w_),(.0480,w_),(.0480-l,w_))],.0011,.0015))
        if i%10==0: o.append(lo(text('txn',str(160+i),off(rotY(S0,-math.degrees(t)),0,.0012,.0375),.0058,M['dialwhite'],.0003),0))
    o.append(lo(multi('txt_',it,S0,M['dialwhite']),0));T_('УСТ.',212,800,.0050);T_('ВОЛНЫ',508,790,.0042)
    for sx in(1,-1): o.append(multi('txarc',[([(sx*rr*math.sin(t),rr*math.cos(t)) for rr,tt in((.0275,np.linspace(.30,1.85,14)),(.0205,np.linspace(1.85,.30,14))) for t in tt][::sx],.0,.0022)],S0,s,.0004));o+=slotscrew('txas',at(S0,sx*.024*math.sin(1.72),.0022,.024*math.cos(1.72)),ax(f),s,.0032,.0012,sx)
    # aerial: indicator lamp, C-shaped guide, ball knob in group radio_ant
    q=P(552,850);l0=off(f,q[0],0,q[1]);o.append(prism('txlamp',tooth(.0110,8),0,.009,l0,b,.0008,1));o.append(lat('txlampg',[(.008,0),(.008,.0072),(.0125,.0055),(.0145,.0025),(.015,0)],l0,M['glass'],20))
    q=P(625,930);N0=off(f,q[0],0,q[1]);o.append(multi('anarc',[([(-rr*math.sin(t),rr*math.cos(t)) for rr,tt in((.0365,np.linspace(.12,3.02,30)),(.0285,np.linspace(3.02,.12,30))) for t in tt],.0,.0022)],N0,s,.0004));o.append(lo(multi('anslot',[([(-rr*math.sin(t),rr*math.cos(t)) for rr,tt in((.0338,np.linspace(.45,2.70,24)),(.0312,np.linspace(2.70,.45,24))) for t in tt],.0021,.0024)],N0,M['blackgloss']),0))
    for t in(.24,2.90): o+=slotscrew('ansc',at(N0,-.0325*math.sin(t),.0022,.0325*math.cos(t)),ax(f),s,.0030,.0012,t)
    T_('НАСТР. АНТ.',668,792,.0042)
    # fuse cap, main switch with five positions, data plate, socket and small lever at the left edge
    q=P(835,905);o.append(lat('rfuse',[(0,0),(0,.0135),(.014,.0135),(.017,.0120),(.022,.0115),(.0235,.0095),(.0235,0)],off(f,q[0],0,q[1]),b,28))
    q=P(980,895);W0=off(f,q[0],0,q[1]);o.append(prism('swscale',[(.0350*math.sin(t),.0350*math.cos(t)) for t in np.linspace(math.radians(90),math.radians(-90),30)]+[(.0195*math.sin(t),.0195*math.cos(t)) for t in np.linspace(math.radians(-90),math.radians(90),30)],-.0008,.0012,W0,M['dial'],.0003,1))
    for t,l in zip((-72,-36,0,36,72),('ТПУ','ДП','ПРМ','ВЫКЛ','ПРД')): o.append(lo(text('swt',l,off(rotY(W0,-t),0,.0012,.0275),.0050,M['dialwhite'],.0003),0))
    q=P(1110,946);o.append(prism('rplate',rrect(.034,.0245,.001),0,.0008,off(f,q[0],0,q[1]),M['alu'],.0002,1));[o.append(lo(text('rpl',t,off(f,q[0],.0008,q[1]+dz),h_,M['ink'],.0002),0)) for t,dz,h_ in(('9-РС',.0055,.0070),('РАДИОСТАНЦИЯ',-.0010,.0032),('№ 4817',-.0070,.0040))]
    q=P(145,840);o.append(lat('rsock',[(0,0),(0,.0125),(.006,.0125),(.016,.0085),(.018,.0085),(.018,.006),(.010,.005),(.010,0)],off(f,q[0],0,q[1]),b,26));q=P(145,952);o+=toggle('rtg',off(f,q[0],0,q[1]),M,.8)
    for px,py in((85,340),(1168,340),(85,745),(1168,745),(85,1022),(1168,1022)): q=P(px,py);o+=slotscrew('rfs',at(f,q[0],-.0015 if py>800 else 0,q[1]),ax(f),s,.0036,.0018,px+py)
    # leather handle in two steel loops on the top
    t0=H/2;pp=[at(c,x_,0,t0+h_) for x_,h_ in((.118,.0015),(.085,.004),(.066,.012),(.044,.032),(.020,.041),(-.020,.041),(-.044,.032),(-.066,.012),(-.085,.004),(-.118,.0015))];o.append(bar('rhandle',pp,.026,.0045,M['leather'],c.to_3x3()@Vector((0,1,0)),.0012))
    for x_ in(.082,-.082): o.append(tube('rhl',[at(c,x_,-.018,t0-.002),at(c,x_,-.018,t0+.0085),at(c,x_,.018,t0+.0085),at(c,x_,.018,t0-.002)],.0022,s,8))
    RAD.update(f=f,k=k,P=P,rx=L0,tx=S0,an=N0,sw=W0);radio_tail(M,o)
def radio_rx(M):
    """receiver dial, turns under the fixed red mark: numbers 150..240 of the fixed waves on the disc, 3 degrees each. Modelled at 150"""
    q=RAD['rx'];o=[lat('rxd',[(.0008,0),(.0008,.0350),(.0026,.0350),(.0032,.0344),(.0032,0)],q,M['dial'],60)];it=[]
    for i in range(91):
        t=math.radians(3*i);u=Vector((-math.sin(t),math.cos(t)));n=Vector((-u.y,u.x));l=.0056 if i%10==0 else .0042 if i%5==0 else .0026;w_=.00026 if i%5 else .0004;it.append(([tuple(u*r+n*e) for r,e in((.0342-l,-w_),(.0342,-w_),(.0342,w_),(.0342-l,w_))],.0031,.0035))
        if i%10==0: o.append(lo(text('rxn',str(150+i),off(rotY(q,-3*i),0,.0032,.0250),.0052,M['dialwhite'],.0003),0))
    o.append(lo(multi('rxt',it,q,M['dialwhite']),0));o.append(lat('rxk',[(.003,0),(.003,.0205),(.005,.0212),(.012,.0205),(.013,.019),(.013,0)],q,M['black'],40));o.append(boxo('rxkb',off(q,0,.0165,0),(.0085,.009,.036),M['black'],.0025,3))
    for t in(130,205): u=math.radians(t);o.append(lat('rxfix',[(.003,0),(.003,.0050),(.009,.0050),(.010,.004),(.010,0)],off(q,-.0290*math.sin(u),0,.0290*math.cos(u)),M['steelin'],16))
    return o
def ballknob(M,q,n,visor):
    o=[lat(n,[(.0005,0),(.0005,.0120),(.006,.0120),(.008,.0165),(.016,.0198),(.025,.0200),(.032,.0170),(.036,.0095),(.0372,0)],q,M['black'],40,50)]
    if visor:   # frame with a hair line over the scale
        o.append(multi(n+'v',[([(-.0045,.010),(.0045,.010),(.0060,.0300),(-.0060,.0300)],.0024,.0038),([(-.0060,.0299),(-.0040,.0299),(-.0040,.0485),(-.0060,.0485)],.0024,.0038),([(.0040,.0299),(.0060,.0299),(.0060,.0485),(.0040,.0485)],.0024,.0038),([(-.0060,.0484),(.0060,.0484),(.0060,.0502),(-.0060,.0502)],.0024,.0038)],q,M['steelin'],.0002));o.append(lo(prism(n+'h',[(-.00030,.0299),(.00030,.0299),(.00030,.0485),(-.00030,.0485)],.0026,.0032,q,M['inkred'],0,1),.5))
    else: o.append(prism(n+'p',[(-.0040,.010),(.0040,.010),(.0018,.0355),(-.0018,.0355)],.0026,.0040,q,M['steelin'],.0003,1))
    return o
def radio_tx(M): return ballknob(M,rotY(RAD['tx'],80),'txk',True)          # at wave 160, 80 degrees left of 12 o'clock
def radio_ant(M): return ballknob(M,rotY(RAD['an'],-30),'ank',False)       # end stop, 30 degrees right of 12 o'clock
def radio_mode(M):
    q=RAD['sw'];return [lat('swk',[(.0005,0),(.0005,.0165),(.005,.0165),(.006,.0140),(.010,.0140),(.011,.012),(.011,0)],q,M['black'],8,20),prism('swp',[(-.0030,-.0310),(.0030,-.0310),(.0034,0),(.0012,.0330),(-.0012,.0330),(-.0034,0)],.0095,.0125,q,M['steelin'],.0006,1)]      # at 'PRM', upright
def radio_lid(M):
    """box lid over the transmitter's knobs, hinged at its lower edge; closed: 'Remember: the enemy is listening' [R p 362, fig 242]"""
    f=RAD['f'];P=RAD['P'];x0,z1=P(203,783);x1,z0=P(752,1034);w=x0-x1;h=z1-z0;q=off(f,(x0+x1)/2,0,(z0+z1)/2);d=.043;t=.0012;b=M['black'];o=[boxo('lidf',off(q,0,d-t/2,0),(w,t,h),b,.0004,1)]
    for sx in(1,-1): o.append(boxo('lids',off(q,sx*(w/2-t/2),d/2+.0002,0),(t,d-.0008,h-.0004),b,.0003,1))
    for sz in(1,-1): o.append(boxo('lidt',off(q,0,d/2+.0002,sz*(h/2-t/2)),(w-.0008,d-.0008,t),b,.0003,1))
    for i,l in enumerate(('ПОМНИ:','ВРАГ','ПОДСЛУШИВАЕТ')): o.append(lo(text('lidx',l,off(q,.028 if i<2 else 0,d,.018-.0185*i),.0125,M['dialwhite'],.0003),0))
    for sx in(1,-1): o.append(lat('lidk',[(d-.002,0),(d-.002,.0038),(d+.008,.0038),(d+.009,.0030),(d+.009,0)],off(q,sx*(w/2-.012),0,h/2-.012),M['steelin'],14))
    o.append(lat('lidh',[(d-.001,0),(d-.001,.0055),(d+.0008,.0055),(d+.0010,.0035),(d+.0010,0)],off(q,-.022,0,.022),M['blackgloss'],18))
    for px in(350,670): x=P(px,0)[0];o.append(bar('lidhi',[at(f,x,.0006,z0+.012),at(f,x,.0006,z0+.001),at(f,x,.010,z0-.0008),at(f,x,.020,z0-.0008)],.024,.0012,M['steelin'],f.to_3x3()@Vector((1,0,0)),.0002))
    RAD['lidp']=at(f,(x0+x1)/2,.0,z0-.001);return o
def radio_tail(M,o):
    b=M['black'];s=M['steelin'];m=radio_frame();W,H,Dp=RW,RH,RDp;c=m@Matrix.Translation((0,.034+Dp/2,0));f=RAD['f']
    # carrier: two wall brackets with shock pads
    for x in(-.130,.130):
        A=at(m,x,-.006,-H/2-.022);o.append(bar('rbr',[at(m,x,-.005,.06),at(m,x,.012,-H/2-.012),at(m,x,.030,-H/2-.022),at(m,x,.034+Dp-.045,-H/2-.022)],.030,.006,M['white_in'],m.to_3x3()@Vector((1,0,0)),.0015))
        for y in(.055,.034+Dp-.03): o.append(cyl('rshock',at(m,x,y,-H/2-.020),at(m,x,y,-H/2+.001),.016,M['rubber'],20,.003))
    # power block with the vibrator under the shelf [R fig 235-237]
    p=wfr(.35,-.20,1.985-.0,math.sin(math.radians(84)),math.cos(math.radians(84)),True);k=wfr(.40,-.06,2.115,1,.02,True);o.append(boxo('rpanel',off(k,0,.012,0),(.115,.030,.085),b,.004));kk=off(k,0,.027,0);o+=toggle('rps',off(kk,-.030,0,.012),M,1.0);o.append(lat('rpf',[(0,0),(0,.012),(.016,.012),(.018,.010),(.018,0)],off(kk,.022,0,.012),b,20));o.append(lo(text('rpt','РАДИО',off(kk,0,.0002,-.026),.0110,M['dialwhite'],.0003),0))
    o.append(pipe('rcab',[at(c,W/2+.002,0,-.05),at(c,W/2+.040,-.01,-.055),at(c,W/2+.058,-.05,.02),at(k,-.045,.018,-.055),at(k,-.035,.016,-.040)],.0065,M['rubber'],10));o.append(pipe('rant',[at(c,-.10,0,H/2-.002),at(c,-.10,-.01,H/2+.05),T(.66,-.10,2.34),T(ANT[0],ANT[1]+.0,ZR+.004)],.0055,M['rubber'],10));o.append(lathe('antin',[(0,0),(0,.034),(.010,.034),(.014,.022),(.050,.018),(.052,0)],T(ANT[0],ANT[1],ZR+.002),(0,0,-1),b,30))
def tpu(M,m,o,name='tpu',n='1'):
    b=M['black'];o.append(boxo(name,m@Matrix.Translation((0,.030,0)),(.150,.058,.112),b,.006,3));f=off(m,0,.059,0);o.append(prism(name+'f',rrect(.134,.096,.006),-.001,.0025,f,M['blackgloss'],.0006,1));o.append(lat(name+'k',[(0,0),(0,.020),(.006,.020),(.008,.016),(.016,.015),(.017,0)],off(f,.030,.002,.012),b,28));o.append(boxo(name+'kb',rotY(off(f,.030,.017,.012),30),(.008,.010,.034),b,.002))
    o.append(lat(name+'l',[(0,0),(0,.009),(.006,.008),(.009,0)],off(f,-.040,.002,.028),M['red'],18));o.append(lo(text(name+'t','ТПУ-3',off(f,-.032,.0026,-.004),.0110,M['dialwhite'],.0003),0));o.append(lo(text(name+'t2','АППАРАТ №'+n,off(f,.0,.0026,-.034),.0080,M['dialwhite'],.0003),0));o+=[q for a in(1,-1) for c in(1,-1) for q in slotscrew(name+'s',at(f,a*.058,.0025,c*.039),ax(f),M['steelin'],.0036,.0018,a+c)]
    for a in(-.045,.0,.045): o.append(cyl(name+'g',at(m,a,.030,-.055),at(m,a,.030,-.078),.0085,M['steelin'],6))
    p=[at(m,-.045,.030,-.076),at(m,-.052,.034,-.120),at(m,-.030,.050,-.190),at(m,.010,.045,-.215)];o.append(pipe(name+'cord',p,.0042,M['fabric'],8));o.append(cyl(name+'plug',p[-1],p[-1]+Vector((0,0,-.045))+ax(m)*.004,.0100,b,16))
def boxes(M,o):
    b=M['black'];s=M['steelin'];w=M['white_in'];tpu(M,wfr(.40,.0+.085,2.275,1,.06),o,'tpu1','1');tpu(M,wfr(.40,-.085,2.262,1,-.05),o,'tpu2','2')
    # distribution panel: five tube fuses behind a window, two toggles [R figs 7.7, 235]
    m=wfr(.30,.18,2.215,.80,.42,False);m=frame(m.translation,(ax(m)+D(-.15,-.55,-.1)).normalized());o.append(boxo('dpanel',off(m,0,.035,0),(.150,.075,.165),w,.006,3));f=off(m,0,.0725,.012);c=prism('dpframe',rrect(.128,.112,.006),-.002,.006,f,w,.001,1);cut(c,prism('c',rrect(.100,.084,.004),-.01,.02,f,None));o.append(c);o.append(prism('dpback',rrect(.104,.088,.003),-.0012,.0010,f,b,0,1))
    for i,t in enumerate((40,10,10,20,20)): x=.040-.020*i;o.append(cyl('fuse',at(f,x,.0050,-.026),at(f,x,.0050,.026),.0048,M['dialwhite'],14));o+=[cyl('fusec',at(f,x,.0050,q-.005),at(f,x,.0050,q+.005),.0056,M['copper'],14) for q in(-.026,.026)];o.append(lo(text('fuset',str(t),off(f,x,.0011,-.038),.0075,M['dialwhite'],.0003),0))
    for x,t in((.034,'ОБОГР. ТШ'),(-.034,'ОСВЕЩ. ТШ')): o+=toggle('dpt',off(m,x,.0725,-.060),M,1.0);o.append(lo(text('dptx',t,off(m,x,.0727,-.0765),.0072,M['ink'],.0003),0))
    P=[at(m,.030,.030,.080),at(m,.034,.030,.110),at(m,.045,.034,.135)];P+=[hit(.35,.10,2.372,1,.30)[0]+Vector((-.016,0,0)),hit(.35,-.02,2.385,1,0)[0]+Vector((-.008,0,0)),hit(.35,-.14,2.375,1,-.15)[0]+Vector((-.008,0,0))];o.append(pipe('cond1',P,.0075,w,10))
    q=[at(m,-.030,.030,-.080),at(m,-.034,.028,-.110)]+[hit(.35,.25,z_,.8,.42)[0]+Vector((-.006,.004,0)) for z_ in(2.07,2.00,1.95)];o.append(pipe('cond2',q,.0075,w,10));p3=hit(.35,.28,2.030,.8,.25);mm=frame(p3[0],p3[1]);o.append(boxo('azsw',off(mm,0,.012,0),(.052,.030,.044),b,.004));o+=toggle('azswt',off(mm,0,.027,0),M,.9);o.append(pipe('cond3',[at(mm,.0,.012,-.022),hit(.35,.22,1.95,.9,.1)[0]+Vector((-.004,0,0)),hit(.35,.12,1.89,1,.05)[0]+Vector((-.004,0,0)),hit(.35,.122,1.850,1,.05)[0]+Vector((-.012,0,0)),hit(.35,.124,1.815,1,.05)[0]+Vector((-.014,0,0)),rp(80,.842,1.80)],.0040,M['rubber'],8))
    for a_,z_ in((.02,2.385),(-.10,2.38)): h_=hit(.35,a_,z_,1,0);o.append(clip('cclip',h_[0]+Vector((-.008,0,0)),(0,1,0),h_[1],.0075,s,.014))
    # roof: lamp switch of the sight, dome lamps, lamp over the breech
    up=(0,1,0);m=fr(t3(.200,.330,ZR+.001),(0,0,-1),up);o.append(prism('slbox',rrect(.110,.062,.008),-.001,.034,m,b,.003,2));o.append(lat('slk',[(.033,0),(.033,.016),(.046,.0145),(.048,0)],off(m,.026,0,0),b,20));o.append(lat('slr',[(.033,0),(.033,.012),(.042,.012),(.044,0)],off(m,-.028,0,0),M['steelin'],18));o.append(pipe('slw',[at(m,-.054,.016,0),at(m,-.090,.016,.008),T(.330,.345,ZR-.016),T(SX+.02,.42,2.30),T(SX+.034,.46,SZ+.08)],.0038,M['rubber'],8))
    for x,v,r in((-.215,.330,.045),(-.150,-.640,.045),(-.030,.060,.032)): o+=lamp('dome',fr(t3(x,v,ZR+.001),(0,0,-1),up),M,r)
    wire=[T(.29,.80,2.345),T(.29,.62,ZR-.010),T(.20,.50,ZR-.0075),T(0,.46,ZR-.0075),T(-.200,.46,ZR-.0075),T(-.215,.390,ZR-.0075)];o.append(pipe('roofw',wire,.0065,w,10));o.append(pipe('roofw2',[T(-.215,.272,ZR-.0075),T(-.13,.17,ZR-.0075),T(-.045,.110,ZR-.0075)],.0065,w,10));o.append(pipe('roofw3',[T(-.030,.012,ZR-.0075),T(-.060,-.20,ZR-.0075),T(-.090,-.45,ZR-.0075),T(-.150,-.585,ZR-.0075)],.0065,w,10))
    o+=[clip('rclip',T(x,v,ZR-.0075),d,(0,0,-1),.0065,s,.014) for x,v,d in((.10,.475,(1,0,0)),(-.10,.460,(1,0,0)),(-.070,-.28,(0,1,0)))]
def fans(M,o):
    """two MV-12 fans under the roof [R figs 224, 225]: ring, wire guard, motor, four blades"""
    w=M['white_in'];s=M['steelin']
    for i,(x,v) in enumerate(VENTS):
        m=fr(t3(x,v,ZR+.001),(0,0,-1),(0,1,0));o.append(lat('fring',[(-.001,.110),(-.001,.150),(.006,.150),(.009,.147),(.009,.128),(.038,.126),(.041,.122),(.041,.112),(.038,.110)],m,w,60,32));o.append(lat('fdark',[(-.001,0),(-.001,.1105),(.0012,.1105),(.0012,0)],m,M['black'],48));o+=[q for p in ringpts(at(m,0,.008,0),ax(m),.139,8,.2) for q in hexbolt('frb',p,ax(m),s,.008)]
        o.append(lat('fmot',[(.001,0),(.001,.036),(.0035,.040),(.044,.040),(.052,.034),(.056,.020),(.056,0)],m,M['black'],36));o+=[lat('fband',[(y,.0398),(y,.0418),(y+.008,.0418),(y+.008,.0398)],m,s,36,32) for y in(.010,.030)]
        for k in range(4):
            t=math.radians(90*k+20*i);R=rotY(m,math.degrees(t));B=[at(R,a,.022+h,b) for a,b,h in((-.020,.038,-.008),(.020,.038,.008),(.034,.100,.010),(-.026,.104,-.012))];me=slab('fblade',B,.0022,M['alu'],.0004,1);o.append(me);o.append(bar('fspoke',[at(R,.0,.0405,.040),at(R,.0,.0405,.113)],.012,.004,w,R.to_3x3()@Vector((1,0,0)),.0008))
        for r in(.066,.090): o.append(lat('fguard',[(.0385,r-.0018),(.0385,r+.0018),(.0425,r+.0018),(.0425,r-.0018)],m,w,48,32))
        o+=toggle('ftg',off(m,.0,.009,-.139),M,.9);o.append(lo(text('ft','ВРАЩЕНИЕ МОТОРА МВ 12',off(m,0,.0092,.1385),.0070,M['ink'],.0003),0));e=1 if i else -1;o.append(pipe('fw',[at(m,.0,.013,-.147),at(m,e*.012,.0085,-.166),at(m,e*.090,.0075,-.158),at(m,e*.163,.0075,-.060),at(m,e*.166,.0075,.080),T(-.150+(.010 if i else -.010),-.760,ZR-.0070),T(-.150+(.010 if i else -.010),-.700,ZR-.0070)],.0050,w,10,.014))
def ports(M,o):
    """plug of the pistol port with its latch and the ring on a chain, both walls [R fig 7.5]"""
    s=M['steelin']
    for q in(1,-1):
        p,n=hole(q*.40,PORT[0],PORT[1],q,.045,.045);m=frame(p,Vector((n.x,n.y,0)).normalized());o.append(lat('pplug',[(-.030,0),(-.030,.0265),(.012,.0265),(.016,.023),(.016,0)],m,M['white_in'],32));o.append(prism('platch',[(-.052,.006),(-.040,.016),(.030,.012),(.056,.024),(.066,.016),(.040,-.008),(-.040,-.010)],.015,.024,m,s,.002,2));o.append(cyl('ppin',at(m,-.036,.002,.002),at(m,-.036,.034,.002),.007,s,14));o.append(tube('phook',[at(m,.030,.020,-.006),at(m,.034,.030,-.034),at(m,.020,.032,-.052),at(m,.004,.026,-.040)],.0042,s,8))
        c=at(m,.004,.024,-.046)
        for i in range(9): r=.0062;u=(m.to_3x3()@Vector((1,0,0)) if i%2 else ax(m));e=c+Vector((0,0,-.0095*i));o.append(lo(tube('pchain',[e+(u*math.cos(t)+Vector((0,0,1.25*math.sin(t))))*r for t in np.linspace(0,2*math.pi,10,endpoint=False)],.0013,s,6,closed=True,smooth=False),.5))
        e=c+Vector((0,0,-.0095*9-.014));o.append(tube('pring',[e+(m.to_3x3()@Vector((1,0,0))*math.cos(t)+Vector((0,0,math.sin(t))))*.019 for t in np.linspace(0,2*math.pi,20,endpoint=False)],.0028,s,8,closed=True,smooth=False))
        o.append(tube('phasp',[at(m,-.090,-.004,.040),at(m,-.090,.014,.040),at(m,-.080,.020,.030),at(m,-.080,-.004,.024)],.004,s,8))
    p,n=hole(-.4,SLIT[0],SLIT[1],-1,SLIT[2]/2+.030,.034);m=frame(p,n);h=prism('slith',rrect(SLIT[2]+.080,.092,.010),-.012,.030,m,M['white_in'],.003,2);cut(h,prism('c',rrect(SLIT[2]+.02,.030,.004),-.05,.06,m,None));o.append(h);o.append(prism('slitg',rrect(SLIT[2]+.024,.034,.003),.0,.018,m,M['glass'],.001,1));o.append(boxo('slitb',off(m,0,.040,.052),(.130,.028,.026),M['rubber'],.011,4));o+=[cyl('slitk',at(m,q*.080,.028,-.028),at(m,q*.080,.046,-.028),.008,s,14) for q in(1,-1)]
# ================================================================ stowage
PROF=[(0,.0560),(.60,.0510),(.70,.0440),(.80,.0410),(.90,.0300)]
def bustle_cells():
    """16 rounds across the turret rear, four rows of four: [((x,F,z) of the base, axis)]. Noses to the left, bases at the loader's hand"""
    C=[]
    for r in range(4):
        for c in range(4): v=-.930-.1235*c+(0 if r<3 else .004);z=FLOOR+.062+.1245*r;C.append(((-.452,TF+v,z),(1,0,0)))
    return C
def right_cells():
    """four rounds on the right wall, noses forward [R figs 5, 33]"""
    C=[]
    for z in(1.862,1.988,2.112,2.232):
        lim=[]
        for v,r in((-.885,.0557),(-.60,.052),(-.32,.052),(-.10,.043)): p,n=hit(-.30,v,z,-1,0);lim.append((v,p.x+r+.012))
        b=max(lim[0][1],-.86);best=None
        for s in np.linspace(-.35,.35,71):                               # turn the round about its base until it lies closest to the wall
            x0=max(x-s*(v+.885) for v,x in lim);cost=sum(x0+s*(v+.885)-x for v,x in lim)
            if best is None or cost<best[0]: best=(cost,x0,s)
        _,x0,s=best;C.append(((x0,TF-.885,z),(s/math.hypot(1,s),1/math.hypot(1,s),0)))
    return C
AP_SHARE=(0,1,2,3,4,5,6,7)
def pan_cells():
    p,n=hit(-.30,.33,2.035,-.80,.52);n=Vector((n.x,n.y,0)).normalized();m=frame(p+n*.004,n);return m,[m@Matrix.Translation((a,h,-.018))@Matrix.Rotation(math.radians(90),4,'Y') for a in(-.036,.036) for h in(.110,)]
def layout():
    B=bustle_cells();R=right_cells();w=Matrix.Rotation
    # one light is baked for all of a kind, on the first of them: so that is one of the top row, and all lie the same way round
    T=lambda i:(6*i)%17-8
    ap=[rmat(p,a,T(i)) for i,(p,a) in reversed(list(enumerate(B))) if i%4==0]+[rmat(p,a,T(i)) for i,(p,a) in reversed(list(enumerate(B))) if i%4==1]+[rmat(p,a,T(i)) for i,(p,a) in enumerate(R) if i<2]
    he=[rmat(p,a,T(i)) for i,(p,a) in reversed(list(enumerate(B))) if i%4==2]+[rmat(p,a,T(i)) for i,(p,a) in reversed(list(enumerate(B))) if i%4==3]+[rmat(p,a,T(i)) for i,(p,a) in enumerate(R) if i>=2]
    return dict(round_tur_ap=ap,round_tur_he=he,pans_tur=pans())
PB=None
def pans():
    m=panframe();return [m@Matrix.Translation((a,h,.012))@Matrix.Rotation(math.radians(90),4,'Y')@Matrix.Translation((0,0,-.0265)) for a in(-.034,.034) for h in(.103,.284)]
def panframe(): p,n=hit(-.30,.22,2.010,-.84,.42);n=Vector((n.x,n.y,0)).normalized();return frame(p+n*.002,n)
def racks(M,o):
    w=M['white_in'];s=M['steelin'];B=bustle_cells();vs=sorted({round(p[1]-TF,4) for p,_ in B[:4]},reverse=True);zs=[B[4*r][0][2] for r in range(4)]
    for x in(-.300,.190):
        for v,lean in((vs[0]+.068,0),(vs[-1]-.066,0)):
            top=ZR+.003;o.append(bar('bpost',[T(x,v,FLOOR-.002),T(x,v,top)],.034,.007,w,(1,0,0),.0015));o.append(bx('bfoot',t3(x,v,FLOOR+.003),(.070,.040,.008),w,.002));o+=hexbolt('bfb',T(x+.027,v,FLOOR+.007),(0,0,1),s,.010)+hexbolt('bfb',T(x-.027,v,FLOOR+.007),(0,0,1),s,.010)
        for r in range(4):                                                # wavy strip under each row: follows the cases
            R=.0535;z=zs[r];P=[(vs[0]+.066,z-.020)]
            for v in vs: P+=[(v+(R)*math.sin(t),z-R*math.cos(t)) for t in np.linspace(math.radians(62),math.radians(-62),9)]
            P.append((vs[-1]-.064,z-.020));o.append(bar('bwave',[T(x,a,c) for a,c in P],.030,.0032,w,(1,0,0),.0005))
        for r in range(4):
            for i,v in enumerate(vs):
                if i==0: o.append(bar('blatch',[T(x+.020,v+.071,zs[r]+.034),T(x+.020,v+.062,zs[r]+.040),T(x+.020,v+.030,zs[r]+.050)],.016,.003,s,(1,0,0),.0005));o.append(cyl('blatchp',T(x+.010,v+.0745,zs[r]+.034),T(x+.030,v+.0745,zs[r]+.034),.0045,s,12))
    for r in range(4): o.append(bar('bstop',[T(-.4585,vs[0]+.052,zs[r]),T(-.4585,vs[-1]-.052,zs[r])],.026,.004,w,(0,0,1),.0008))
    for v in(vs[0]+.056,vs[-1]-.056): o.append(bar('bstopp',[T(-.4625,v,FLOOR-.002),T(-.4625,v,zs[3]+.030)],.026,.005,w,(0,1,0),.001))
    # right wall: chain of quick clamps in front and behind, base stop strip [R fig 33, photo 04]
    C=right_cells()
    for t,nm in((.20,0),(.52,1)):
        pr=None
        for i,(p,a) in enumerate(C):
            c=V(p[0]+a[0]*t,p[1]+a[1]*t,p[2]);ay=D(*a).normalized();q,n=hit(c.x+.06,-c.y-TF,c.z,-1,0);out=Vector((1,0,0));f=frame(c,ay,(0,0,1));sx=1 if (f.to_3x3()@Vector((1,0,0))).x>0 else -1;R=.0520
            arc_=[(sx*(-R)*math.cos(u),R*math.sin(u)) for u in np.linspace(math.radians(-100),math.radians(100),17)];pol=[(x_*1.0,z_) for x_,z_ in arc_]+[(x_*1.075,z_*1.075) for x_,z_ in arc_[::-1]];o.append(prism('rclamp',pol,-.013,.013,f,w,.0006,1))
            gate=[(sx*R*1.02*math.cos(u),R*1.02*math.sin(u)) for u in np.linspace(math.radians(-78),math.radians(74),13)];o.append(prism('rgate',gate+[(x_*1.045,z_*1.045) for x_,z_ in gate[::-1]],-.009,.009,f,w,.0005,1))
            o.append(cyl('rhin',at(f,sx*.012,-.015,.0565),at(f,sx*.012,.015,.0565),.0052,s,14));o.append(cyl('rhin',at(f,sx*.012,-.015,-.0565),at(f,sx*.012,.015,-.0565),.0052,s,14));o.append(tube('rwire',[at(f,sx*.012,-.012,-.0565),at(f,sx*.046,-.012,-.050),at(f,sx*.060,-.010,-.022),at(f,sx*.060,.010,-.022),at(f,sx*.046,.012,-.050),at(f,sx*.012,.012,-.0565)],.0021,s,8,smooth=False))
            k=c+Vector((-R*1.04,0,0));o.append(cyl('rstud',k+Vector((.004,0,0)),Vector((q.x-.004,k.y,k.z)),.0115,w,18))
            if pr is not None: o.append(bar('rchain',[pr,k],.024,.004,w,(0,1,0),.0008))
            pr=k
    P=[V(p[0]-a[0]*.006,p[1]-.006,p[2]) for p,a in C];P=[P[0]+Vector((0,0,-.040))]+P+[P[-1]+Vector((0,0,.050))];o.append(bar('rstop',P,.044,.005,w,(1,0,0),.001))
    for i in(1,4): q,n=hit(P[i].x+.05,-P[i].y-TF,P[i].z,-1,-.25);o.append(bar('rstopb',[P[i]+Vector((-.010,.004,0)),q-n*.004],.030,.005,w,(0,0,1),.001))
    # case with four machine-gun pans on the right front wall [R fig 7.15]
    m=panframe();g=M['greyblue_in'];G2=lambda a,h,b:at(m,a,h,b)
    for a in(-.078,0,.078): pol=[(.006,-.060),(.006,.020),(.375,.020),(.385,.010),(.385,-.040),(.330,-.086),(.060,-.086)];f=frame(m.translation+m.to_3x3()@Vector((a,0,0)),m.to_3x3()@Vector((1,0,0)));sg=1 if (f.to_3x3()@Vector((1,0,0))).dot(ax(m))>0 else -1;o.append(prism('pside',[(sg*h,b) for h,b in pol],-.0015,.0015,f,g,.0006,1))
    o.append(bar('pbot',[G2(0,.004,.030),G2(0,.004,-.060),G2(0,.060,-.0855),G2(0,.330,-.0855),G2(0,.3845,-.040),G2(0,.3845,.008)],.160,.003,g,m.to_3x3()@Vector((1,0,0)),.0006));o.append(bar('pdiv',[G2(0,.193,-.084),G2(0,.193,.000)],.156,.003,g,m.to_3x3()@Vector((1,0,0)),.0005));o.append(boxo('pwall',off(m,0,.001,-.010),(.200,.010,.150),w,.003));o+=bolts('pwb',m,((.090,.045),(-.090,.045),(.090,-.065),(-.090,-.065)),s,.009,.006)
    for a in(-.036,.036): o+=strap('pstrap',[G2(a,.006,.036),G2(a,.050,.092),G2(a,.110,.106),G2(a,.200,.094),G2(a,.285,.106),G2(a,.360,.082),G2(a,.386,.006),G2(a,.388,-.030)],.022,.0028,M,m.to_3x3()@Vector((1,0,0)),(G2(a,.389,-.006),ax(m),(0,0,1)))
def vku(M,o):
    """upper half of the rotary contact with the grey pipe that leads the cables up to the gun guard [R fig 5; photo 04]"""
    g=M['greyblue_in'];z=.948+.052;c=T(0,0,z);o.append(lathe('vkutop',[(0,0),(0,.093),(.006,.098),(.052,.098),(.060,.090),(.066,.050),(.080,.036),(.080,0)],c,(0,0,1),g,48));o+=[q for p in ringpts(c+Vector((0,0,.055)),(0,0,1),.082,6,.1) for q in hexbolt('vkb',p,(0,0,1),M['steelin'],.009)]
    P=[T(0,0,z+.070),T(0,0,z+.130),T(0,0,z+.200),T(.012,.002,z+.243),T(.050,.006,z+.266),T(.110,.012,z+.271),T(.190,.022,z+.271)];o.append(tube('vkupipe',P,.0215,g,20,.014));e=P[-1];d=(P[-1]-P[-2]).normalized();o.append(lathe('vkusock',[(-.030,0),(-.030,.0275),(.022,.0300),(.024,.0260),(.004,.0240),(.004,0)],e,d,g,28))
    q=[e+d*.004,e+d*.034+Vector((0,-.012,-.002)),T(.256,.110,1.262),T(.262,.220,1.290),T(.252,.370,1.420),T(.245,.460,1.545),T(.2445,.560,1.676),T(.2445,.660,1.744),T(.248,.745,1.756),T(.282,.800,1.800),T(.283,.815,1.850)];o.append(pipe('vkucab',q,.0120,M['fabric'],12))      # up beside the cradle, under the trunnion bracket [photos inside/04, kubinka/04]
    for i_ in(4,6): o.append(lathe('vkucl',[(-.012,.0),(-.012,.0165),(.012,.0165),(.012,0)],q[i_],q[i_+1]-q[i_-1],M['steelin'],20))
    o.append(boxo('vkuj',Matrix.Translation(T(.277,.820,1.875)),(.030,.070,.050),M['black'],.004))
def turret_static(M):
    o=[]
    for f in(ring_static,stopper,traverse,brackets,elevation,sight,cupola,seats,radio,boxes,fans,ports,racks,vku): f(M,o);park()
    return o
@fast
def build(M):
    G={};global _w;_w=None
    G['turret_in']=turret_static(M);L=[]
    for f in(gun_static,guard,level,coax,sight_head): f(M,L);park()
    G['gun_in']=L
    for k,f in dict(breech=breech,breech_wedge=wedge,traverse_wheel=traverse_wheel,elev_wheel=elev_wheel,ring_hull=ring_hull,azimuth_pointer=azimuth_pointer,sight_drum=sight_drum,level_tube=level_tube,level_bubble=level_bubble,level_drum=level_drum,recoil_pointer=recoil_pointer,case_catcher=catcher).items(): G[k]=f(M);park()
    zz=S.TURRET_ROOF_Z-S.T_TURRET_ROOF;G['peri_gun']=mk4(M,*S.PERI_GUN,zz,'pg');G['peri_load']=mk4(M,*S.PERI_LOAD,zz,'pl');px,pv=S.PERI_CDR;G['peri_cdr']=mk4(M,px,pv,S.CUPOLA_TOP_Z-.030+.006,'pc');park()
    G['mag_coax']=move(pan(M),Matrix.Translation(Q(COAX[0]-GX,-.295,COAX[1]+.049)));G['pans_tur']=pan(M);G['round_tur_ap']=rounds(M,'ap');G['round_tur_he']=rounds(M,'he')
    for k,f in dict(radio_rx=radio_rx,radio_tx=radio_tx,radio_ant=radio_ant,radio_mode=radio_mode,radio_lid=radio_lid).items(): G[k]=f(M)
    v=ax(RAD['f'])
    for k,w in(('radio_rx','rx'),('radio_tx','tx'),('radio_ant','an'),('radio_mode','sw')): t=RAD[w].translation;PIVOTS[k]=((t.x,-t.y,t.z),(-v.x,v.y,-v.z))      # + = clockwise for the reader
    t=RAD['lidp'];u=RAD['f'].to_3x3()@Vector((-1,0,0));PIVOTS['radio_lid']=((t.x,-t.y,t.z),(u.x,-u.y,u.z))      # + = falls open towards the commander
    return G
_d=(TD.x,TD.y,0);_e=(ED.x,ED.y,ED.z)
PIVOTS=dict(traverse_wheel=(t3(*TW),(-TD.x,-TD.y,0)),elev_wheel=(t3(*EW),(-ED.x,-ED.y,-ED.z)),sight_drum=((SX+.072,TF+TV-(1240-320)*.00073,SZ),(-1,0,0)),azimuth_pointer=((0,TF,1.633),(0,0,1)),level_tube=(q3(LVL[0],LVL[1],LVL[2]),(-1,0,0)),level_bubble=(q3(LVL[0],LVL[1],LVL[2]),(-1,0,0)),
 level_drum=(q3(LVL[0]+LVW,LVL[1]-.027,LVL[2]+.0306),(0,-1,0)),case_catcher=(q3(0,-1.108,-.3385),(1,0,0)),peri_gun=(t3(*S.PERI_GUN,ZR),(0,0,1)),peri_load=(t3(*S.PERI_LOAD,ZR),(0,0,1)),peri_cdr=(t3(*S.PERI_CDR,S.CUPOLA_TOP_Z),(0,0,1)),mag_coax=(q3(COAX[0]-GX,-.295,COAX[1]+.049),(0,0,1)))
SLIDES=dict(breech=((0,-1,0),.300),breech_wedge=((0,0,-1),.130),recoil_pointer=((0,-1,0),.100),level_bubble=((0,1,0),.012))      # direction (x,F,z) in the group's frame and travel in metres
FRAMES=dict(turret_in='turret',gun_in='gun',breech='recoil',breech_wedge='recoil',traverse_wheel='turret',elev_wheel='turret',ring_hull='hull',azimuth_pointer='turret',sight_drum='turret',level_tube='gun',level_bubble='gun',level_drum='gun',recoil_pointer='gun',case_catcher='gun',peri_gun='turret',peri_load='turret',peri_cdr='turret',mag_coax='gun',pans_tur='turret',round_tur_ap='turret',round_tur_he='turret',radio_rx='turret',radio_tx='turret',radio_ant='turret',radio_mode='turret',radio_lid='turret')
