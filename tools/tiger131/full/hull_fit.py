"""Everything bolted to the hull in front of and beside the engine deck: visor, hull MG, crew lids, ventilator, roof brackets, jack block, tools, rods, tow cables,
front mudguards, side skirts, shackles, crossbar, step, spare track, shovel, side cable, antenna.  Groups: hull_fit lid_driver lid_radio visor hull_mg antenna_rod."""
from lib import *
import spec as S
R=S.ROOF_Z;c9,s9=math.cos(math.radians(9)),math.sin(math.radians(9))
gz=lambda F:1.442-(F-2.593)*.17602                         # glacis / mudguard plane
pF=lambda z:2.593-(z-1.442)*(2.593-2.533)/(1.822-1.442)     # driver plate outer face
X_,F_,Z_=Vector((1,0,0)),Vector((0,-1,0)),Vector((0,0,1))   # vehicle left, forward, up in Blender space
def mat4(o,x,y,z): M=Matrix((x,y,z)).transposed().to_4x4();M.translation=Vector(o);return M
def PL(x,z,h=0): return V(x,pF(z)+h*c9,z+h*s9)              # point standing h proud of the driver plate at height z
PN=Vector((0,-c9,s9));PU=Vector((0,s9,c9))                  # its outward normal and its upward direction
def pz(z): return (z-1.442)/c9
PM=mat4(V(0,2.593,1.442),X_,PN,PU)                          # prism frame on the driver plate: a = x, h = proud, b = pz(z)
def sheet(name,fn,nu,nv,t,mat,us=None,vs=None,smooth=40):
    """closed thin sheet through fn(u,v) (its OUTER side), thickness t to the back, rounded rim"""
    us=us or [i/nu for i in range(nu+1)];vs=vs or [j/nv for j in range(nv+1)];nu,nv=len(us)-1,len(vs)-1;P=[[Vector(fn(u,v)) for v in vs] for u in us];bm=bmesh.new();A=[];B=[]
    def nrm(i,j):
        a=P[min(i+1,nu)][j]-P[max(i-1,0)][j];b=P[i][min(j+1,nv)]-P[i][max(j-1,0)];return a.cross(b).normalized()
    N_=[[nrm(i,j) for j in range(nv+1)] for i in range(nu+1)]
    A=[[bm.verts.new(P[i][j]) for j in range(nv+1)] for i in range(nu+1)];B=[[bm.verts.new(P[i][j]-N_[i][j]*t) for j in range(nv+1)] for i in range(nu+1)]
    for i in range(nu):
        for j in range(nv): bm.faces.new((A[i][j],A[i+1][j],A[i+1][j+1],A[i][j+1]));bm.faces.new((B[i][j],B[i][j+1],B[i+1][j+1],B[i+1][j]))
    rim=[(i,0) for i in range(nu)]+[(nu,j) for j in range(nv)]+[(i,nv) for i in range(nu,0,-1)]+[(0,j) for j in range(nv,0,-1)];C=[]
    for i,j in rim:
        o=Vector((0,0,0))
        if i in(0,nu): o+=(P[i][j]-P[1 if i==0 else nu-1][j]).normalized()
        if j in(0,nv): o+=(P[i][j]-P[i][1 if j==0 else nv-1]).normalized()
        C.append(bm.verts.new(P[i][j]-N_[i][j]*t/2+o*t*.32))
    for k,(i,j) in enumerate(rim):
        m=(k+1)%len(rim);p,q=rim[m];bm.faces.new((A[i][j],C[k],C[m],A[p][q]));bm.faces.new((B[i][j],B[p][q],C[m],C[k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat);sm(o,smooth);return o
def loft(name,rings,mat,smooth=35,cap=True):
    """skin through equal-length closed rings"""
    bm=bmesh.new();Q=[[bm.verts.new(p) for p in r] for r in rings];n=len(rings[0])
    for a,b in zip(Q,Q[1:]):
        for k in range(n): bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k]))
    if cap: bm.faces.new(Q[0]);bm.faces.new(Q[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat);sm(o,smooth);return o
def rrect(w,h,r,n=5):
    """rounded rectangle outline centred on 0"""
    o=[]
    for cx,cy,a in((w/2-r,h/2-r,0),(-w/2+r,h/2-r,90),(-w/2+r,-h/2+r,180),(w/2-r,-h/2+r,270)): o+=[(cx+r*math.cos(math.radians(a+90*i/n)),cy+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return o
def strip(name,pts,w,t,side,mat,step=None,r=0):
    """flat bar of width w (along `side`) and thickness t bent along pts; corner radius r"""
    P=[Vector(p) for p in pts];s=Vector(side).normalized();Q=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        if r:
            d1=(a-b).normalized();d2=(c-b).normalized();rr=min(r,(a-b).length*.45,(c-b).length*.45)
            for i in range(6): k=i/5;Q.append((b+d1*rr)*(1-k)**2+b*2*k*(1-k)+(b+d2*rr)*k*k)
        else: Q.append(b)
    Q.append(P[-1]);R_=[]
    for i,p in enumerate(Q):
        d=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized();n=d.cross(s).normalized();m=1
        if 0<i<len(Q)-1: e=(p-Q[i-1]).normalized();m=1/max(.5,abs(e.cross(s).normalized().dot(n)))
        h=t/2*m;b=min(.0012,t*.3);R_.append([p+s*(w/2-b)+n*h,p-s*(w/2-b)+n*h,p-s*w/2+n*(h-b),p-s*w/2-n*(h-b),p-s*(w/2-b)-n*h,p+s*(w/2-b)-n*h,p+s*w/2-n*(h-b),p+s*w/2+n*(h-b)])
    return loft(name,R_,mat,30)
def wingnut(name,p,axis,wing,mat,k=1.0):
    """wing nut of about 35 mm span on the end of its stud"""
    p=Vector(p);a=Vector(axis).normalized();w=Vector(wing);w=(w-a*w.dot(a)).normalized();n=a.cross(w);o=[lathe(name,[(0,0),(0,.0085*k),(.004*k,.0088*k),(.011*k,.0065*k),(.012*k,0)],p,a,mat,16,40),lathe(name,[(.010*k,0),(.010*k,.0042*k),(.019*k,.0042*k),(.020*k,.003*k),(.020*k,0)],p,a,mat,12,40)]
    for s in(1,-1):
        poly=[(.004,.001),(.010,.002),(.016,.008),(.0195,.016),(.0185,.0225),(.0145,.0245),(.0105,.021),(.0085,.013),(.004,.0095)]
        o.append(prism(name,[(x*k*s,y*k) for x,y in poly],-.0022*k,.0022*k,mat4(p,w,n,a),mat,.0011*k,2,40))
    return o
def cotter(name,p,axis,mat,l=.022):
    p=Vector(p);a=Vector(axis).normalized();u=a.orthogonal().normalized();return [tube(name,[p-a*l*.2,p-a*l*.55+u*l*.16,p-a*l*.85,p-a*l*.55-u*l*.16,p-a*l*.2,p+a*l*.8+u*.001],.0011,mat,6,.002)]
def rope(name,pts,r,mat,lay=.27,step=.013,strands=6,seg=5):
    """laid wire rope like lib.cable, but lighter"""
    P=smooth_path(pts,step);n=len(P);F=[];L=0;d=(P[1]-P[0]).normalized();u=d.orthogonal().normalized()
    for i,p in enumerate(P):
        if i: L+=(p-P[i-1]).length
        d=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized();u=(u-d*u.dot(d)).normalized();F.append((p,u.copy(),d.cross(u),L))
    o=[]
    for k in range(strands): o.append(tube(name,[p+(u*math.cos(2*math.pi*(l/lay+k/strands))+w*math.sin(2*math.pi*(l/lay+k/strands)))*r*.62 for p,u,w,l in F],r*.42,mat,seg,smooth=False))
    o.append(tube(name,[f[0] for f in F],r*.45,mat,5,smooth=False));return o
_weld=weld
def weld(name,pts,w,mat,seed=0,closed=False,step=None): return _weld(name,pts,w,mat,seed,closed,step or max(.0011,w*.165))
def ringp(c,u,w,r,n=24): return [Vector(c)+(Vector(u)*math.cos(2*math.pi*k/n)+Vector(w)*math.sin(2*math.pi*k/n))*r for k in range(n)]
def chain(name,a,b,sag,mat,lk=.012,r=.0011):
    """small link chain hanging from a to b"""
    a,b=Vector(a),Vector(b);n=max(4,int((b-a).length*1.12/(lk*.78)));P=[a.lerp(b,i/n)-Z_*sag*4*(i/n)*(1-i/n) for i in range(n+1)];o=[]
    for i in range(n):
        m=(P[i]+P[i+1])/2;d=(P[i+1]-P[i]).normalized();u=d.orthogonal().normalized();w=d.cross(u);v=u if i%2 else w;o.append(tube(name,[m+d*lk*.5*math.cos(t)+v*lk*.28*math.sin(t) for t in(2*math.pi*k/8 for k in range(8))],r,mat,5,.004,True))
    return o
# ------------------------------------------------------------------ driver's visor
def visor(M):
    m=M['rolled'];fix=[];q=pz
    def cheek(x0,x1,f0,f1,name):   # x at the plate, x of the front face
        zt,zf=1.703+.008,1.683+.007;bot=1.436
        lo=[(x0,q(bot),0),(x1,q(bot),0),(x1,q(zt),0),(x0,q(zt),0)];hi=[(f0,q(bot),.061),(f1,q(bot),.061),(f1,q(zf),.061),(f0,q(zf),.061)]
        bm=bmesh.new();A=[bm.verts.new(PM@Vector((a,h-.004,b))) for a,b,h in lo];B=[bm.verts.new(PM@Vector((a,h,b))) for a,b,h in hi];bm.faces.new(A);bm.faces.new(B)
        for i in range(4): bm.faces.new((A[i],A[(i+1)%4],B[(i+1)%4],B[i]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,m);bevel(o,.0045,3);sm(o,32);return o
    fix+=[cheek(.158,.3125,.212,.3125,'visor_cheek_r'),cheek(.7025,.852,.7025,.800,'visor_cheek_l')]
    def bar(prof,x0,x1,name,bev=.003):
        """cross-section (h proud, z) swept along x"""
        MX=mat4(V(0,2.593,1.442),PN,X_,PU);return prism(name,[(h,q(z)) for h,z in prof],x0,x1,MX,m,bev,3,32)
    # moving shutter: sloping brow, crest line, face going back to the lower edge
    x0,x1=.3155,.6985;sh=bar([(.004,1.735),(.016,1.7395),(.0620,1.7035),(.0795,1.6465),(.0640,1.5950),(.004,1.5950)],x0,x1,'visor_shutter',.0025)
    L=lambda x,h,z: PM@Vector((x,h,q(z)))
    for s,xe in((-1,x0),(1,x1)):                               # three-cornered chamfer at each end: shelf edge - crest - lower edge
        a,b,c=L(xe,.0620,1.7035),L(xe-s*.027,.0795,1.6465),L(xe,.0640,1.5950);n=(b-a).cross(c-a).normalized();n=n if n.x*s>0 else -n
        e=(c-a).normalized();cut(sh,boxo('c',mat4((a+c)/2+n*.05,e,n.cross(e),n),(.4,.4,.1),None,0))
    # sighting notch in the brow: floor falls from a thin ledge at the back and runs out on the steep face; the side walls lean outward
    fl=lambda h: 1.7280-1.17*(h-.0225);rg=[]
    for h,w in((.0225,.107),(.084,.090)): rg.append([L(.505-w,h,fl(h)),L(.505+w,h,fl(h)),L(.505+w+.040,h-.003*(h<.05),fl(h)+.050),L(.505-w-.040,h-.003*(h<.05),fl(h)+.050)])
    bm=bmesh.new();vv=[[bm.verts.new(p) for p in r_] for r_ in rg];bm.faces.new(vv[0]);bm.faces.new(vv[1])
    for k in range(4): bm.faces.new((vv[0][k],vv[0][(k+1)%4],vv[1][(k+1)%4],vv[1][k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);nt_=obj('c',bm,None);bevel(nt_,.004,3)
    cut(sh,nt_);sm(sh,16);mv=[sh]
    for x in(.3105,.7045): mv.append(lathe('visor_ear',[(-.011,0),(-.011,.0085),(-.009,.0105),(.009,.0105),(.011,.0085),(.011,0)],PM@Vector((x,.016,q(1.731))),X_,M['toolsteel'],20,40));mv.append(boxo('visor_ear',mat4(PM@Vector((x,.006,q(1.729))),X_,PN,PU),(.013,.022,.020),M['toolsteel'],.002))
    fix.append(bar([(.0,1.500),(.056,1.500),(.056,1.537),(.050,1.5465),(.0,1.5465)],.3155,.6995,'visor_lower_bar'))
    # the slit runs into the driver plate (hull_shell); its glass block stands 5 cm back in a black rubber frame, the walls of the slit stay bare
    fix+=[boxo('visor_lin',mat4(PM@Vector((.505+k*.1753,-.0320,q(1.5825))),X_,PN,PU),(.0082,.0260,.0590),M['black'],.0006) for k in(1,-1)]      # dark side walls of the slot
    k=mat4(PM@Vector((.505,-.0472,q(1.5825))),X_,PN,PU);vb=boxo('visor_block_f',k,(.3470,.0050,.0590),M['black'],0);cut(vb,boxo('c',k,(.2140,.05,.0480),None,0));fix+=[vb,boxo('visor_block',mat4(PM@Vector((.505,-.0455,q(1.5825))),X_,PN,PU),(.222,.0060,.0560),M['glass'],.0015)]
    # splash guard on the glacis
    top=[(.267,2.722,1.501),(.736,2.722,1.501)];bm=bmesh.new()
    pts=[(.244,2.758,gz(2.758)-.003),(.785,2.758,gz(2.758)-.003),(.732,2.7265,1.501),(.271,2.7265,1.501),(.248,2.660,gz(2.660)-.003),(.781,2.660,gz(2.660)-.003),(.732,2.690,1.501),(.271,2.690,1.501)]
    v=[bm.verts.new(V(*p)) for p in pts]
    for f in((0,1,2,3),(5,4,7,6),(3,2,6,7),(0,3,7,4),(1,5,6,2),(0,4,5,1)): bm.faces.new([v[i] for i in f])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);g=obj('splash_guard',bm,m);bevel(g,.004,3);sm(g,32);fix.append(g)
    fix.append(weld('splash',[V(.244,2.759,gz(2.759)+.001),V(.786,2.759,gz(2.759)+.001),V(.782,2.66,gz(2.66)+.001)],.009,M['cast'],5));fix.append(weld('splash2',[V(.244,2.759,gz(2.759)+.001),V(.247,2.66,gz(2.66)+.001)],.009,M['cast'],6))
    return fix,mv
# ------------------------------------------------------------------ hull machine gun
def dome():
    """MG dome as a signed distance field, cached; local x = vehicle left, y = proud of the plate, z = up the plate"""
    f=ROOT+'/full/cache_mgdome.npz'
    if os.path.exists(f) and os.path.getmtime(f)>os.path.getmtime(__file__): d=np.load(f);return d['v'],d['f']
    from skimage.measure import marching_cubes
    h=.0021;ax=[np.arange(a,b,h,dtype=np.float32) for a,b in((-.186,.186),(-.008,.112),(-.186,.186))];X,Y,Z=np.meshgrid(*ax,indexing='ij',sparse=True)
    smin=lambda a,b,k:(lambda t:b*(1-t)+a*t-k*t*(1-t))(np.clip(.5+.5*(b-a)/k,0,1));smax=lambda a,b,k:-smin(-a,-b,k);r=np.sqrt(X*X+Z*Z)
    a,bb=.179,.0;fl=np.maximum(r-.1785,Y-.020)                                              # flange
    rs=(.166**2+.098**2)/(2*.098);d=np.sqrt(r*r+(Y-(.098-rs))**2)-rs                          # sphere cap standing in it
    d=smax(d,Y-.092,.02);d=smin(smax(fl,(r-.171)*.75+(Y-.012)*.66,.006),d,.004);d=np.maximum(d,-Y-.004)
    def rbox(x0,x1,z0,z1,rad): qx=np.abs(X-(x0+x1)/2)-((x1-x0)/2-rad);qz=np.abs(Z-(z0+z1)/2)-((z1-z0)/2-rad);return np.sqrt(np.maximum(qx,0)**2+np.maximum(qz,0)**2)+np.minimum(np.maximum(qx,qz),0)-rad
    cx=.0235;cz=-.008;d=smax(d,(r-.1785),.002)
    # funnel: rounded rectangle, narrowing inwards
    k=np.clip(Y/.080,0,1.4);fx,fz=.076+.026*k,.048+.024*k;qx=np.abs(X-cx)-(fx-.022);qz=np.abs(Z-cz)-(fz-.022);fun=(np.sqrt(np.maximum(qx,0)**2+np.maximum(qz,0)**2)+np.minimum(np.maximum(qx,qz),0)-.022)*.94
    d=smax(d,-fun,.0085);rng=np.random.default_rng(3)
    from scipy.ndimage import zoom
    n=[max(4,int(s*h/.03)+3) for s in d.shape];w=zoom(rng.standard_normal(n).astype(np.float32),[s/k for s,k in zip(d.shape,n)],order=3,grid_mode=True,mode='nearest')[:d.shape[0],:d.shape[1],:d.shape[2]];d=d+w*.00045
    v,fa,_,_=marching_cubes(d.astype(np.float32),0,spacing=(h,)*3);v=v+np.array([a[0] for a in ax]);np.savez(f,v=v,f=fa);return v,fa
MGB=None
def hull_mg(M):
    C=PL(S.MG_BALL_X,S.MG_BALL_Z,0);L=mat4(C,X_,PN,PU);v,f=dome();me=bpy.data.meshes.new('mg_dome');me.from_pydata([tuple(L@Vector(p)) for p in v.tolist()],[],f.tolist());me.update();o=link(bpy.data.objects.new('mg_dome',me),M['rolled']);outward(o);sm(o,180);fix=[o]
    # ball with sight hole and the armoured barrel
    bc=L@Vector((.0235,-.088,-.008));b=lathe('mg_ball',[(-.008,0),(-.008,.1180)]+[(.121*math.sin(t),.121*math.cos(t)) for t in(math.radians(a) for a in range(-2,86,4))]+[(.121,0)],bc,PN,M['cast'],72,60)
    b.data.materials.append(M['ivory'])      # the crew's side of the ball; it ends 4 mm behind the inner face of the plate, the clamping ring and the mount of front_in stand in front of it
    for f in b.data.polygons:
        if f.normal.dot(PN)<-.2 or (f.center-bc).dot(PN)<-.004: f.material_index=1
    a0,a1=V(-.569,2.580,1.605),V(-.534,2.861,1.579);ax=(a1-a0).normalized();p0=a1-ax*.265;cut(b,lathe('c',[(-.05,0),(-.05,.0058),(.06,.0058),(.06,0)],bc+(L.to_3x3()@Vector((.042,.10,-.018))),PN,None,24))
    mv=[b,lathe('mg_sight',[(-.03,0),(-.03,.012),(-.028,.012),(-.028,0)],bc+(L.to_3x3()@Vector((.042,.10,-.018))),PN,M['black'],20)]
    prof=[(-.03,0),(-.03,.0235),(.046,.0235),(.050,.0222),(.058,.0222),(.060,.0190),(.066,.0190),(.068,.0200),(.182,.0197),(.184,.0212),(.196,.0212),(.198,.0190),(.206,.0190),(.208,.0202),(.236,.0200),(.238,.0216),(.262,.0220),(.265,.0205),(.265,.0125),(.258,.0105),(.235,.0072),(.235,0)]
    mv.append(lathe('mg_barrel',prof,p0,ax,M['gunblue'],48,28));w1=X_-ax*X_.dot(ax);w1.normalize();w2=ax.cross(w1)      # air jacket: collars, five rows of holes
    for i,(t,rr) in enumerate(((.084,.0199),(.108,.0199),(.132,.0199),(.156,.0198),(.222,.0201))):
        for k in range(5): a=2*math.pi*k/5+.3+(i%2)*math.pi/5;u=w1*math.cos(a)+w2*math.sin(a);mv.append(lathe('mg_hole',[(-.004,0),(-.004,.0052),(.0001,.0052),(.0001,.0044),(-.0012,.0040),(-.0012,0)],p0+ax*t+u*rr,u,M['black'],14))
    # swing bolts with wing nuts
    for x,s in((-.747,1),(-.350,-1)):
        for k in(-.0085,.0085): fix.append(prism('mg_lug',[(0,-.012),(.020,-.010),(.024,0),(.020,.010),(0,.013)],k-.003,k+.003,mat4(PL(x,1.655,-.001),PN,X_,PU),M['cast'],.0012))
        fix.append(boxo('mg_lug_f',mat4(PL(x,1.655,.002),X_,PN,PU),(.030,.006,.034),M['cast'],.002));fix+=hexbolt('mg_lugpin',PL(x-.013,1.655,.016),X_,M['cast'],.007,False);fix.append(lathe('mg_pin',[(0,0),(0,.0035),(.028,.0035),(.028,0)],PL(x-.013,1.655,.016),X_,M['cast'],12))
        a=PL(x,1.657,.016);e=PL(x+.004*s,1.548,.013);fix.append(lathe('mg_eye',[(-.0045,.0),(-.0045,.0085),(.0045,.0085),(.0045,0)],a,X_,M['cast'],18));fix.append(tube('mg_swing',[a,e],.0047,M['cast'],12,smooth=False));fix+=wingnut('mg_wing',e,(e-a),X_*.9+PN*.35*s,M['cast'],1.0)
    return fix,mv,bc
# ------------------------------------------------------------------ crew lids
def lid(M,s):
    """s=+1 driver (left), -1 radio operator.  Closed."""
    m=M['rolled'];C=V(s*S.HATCH_X,S.HATCH_F,R);o=[];prof=[(.005,0),(.005,.222),(.0005,.2235),(.0005,.2785),(.0025,.280),(.0275,.2555),(.030,.2525),(.030,0)]
    d=lathe('lid',prof,C,Z_,m,120,28);cut(d,boxo('c',Matrix.Translation(C+X_*s*(.2745+.1)),(.2,.7,.2),None,0));o.append(d)
    a=math.radians(30);fw=(F_*math.cos(a)-X_*s*math.sin(a)).normalized();sd=fw.cross(Z_);H=C+fw*.130+Z_*.030;T=mat4(H,fw,sd,Z_)
    out=[(-.095,-.004),(-.095,.052),(-.090,.064),(-.080,.0725),(-.068,.075),(.068,.075),(.080,.0725),(.090,.064),(.095,.052),(.095,-.004)];inn=[(.080,-.004),(.080,.047),(.077,.055),(.071,.060),(.062,.061),(-.062,.061),(-.071,.060),(-.077,.055),(-.080,.047),(-.080,-.004)]
    o.append(prism('lid_hood',out+inn,-.060,.060,T,m,.003,3,35))
    for y,e in((1,1),(-1,-1)):
        o.append(weld('hood%d'%e,[H+fw*y*.0965+sd*k+Z_*.002 for k in(-.058,.058)],.010,m,3+e))
    o.append(prism('lid_scope',rrect(.150,.018,.004),-.040,.040,T@Matrix.Translation((0,0,.004)),M['black'],.0015))
    o.append(boxo('lid_glass',T@Matrix.Translation((0,0,.0125)),(.120,.052,.004),M['glass'],.001))
    o.append(tube('lid_scope_f',[T@Vector((x,y,.0135)) for x,y in rrect(.132,.064,.008,2)],.0032,M['black'],6,.01,True,False))
    # double wire loop at the front rim
    lw=(F_*math.cos(math.radians(24))-X_*s*math.sin(math.radians(24)))                       # two thin hoops standing nearly fore and aft
    for k in(0,1):
        c=C+F_*(.358-.014*k)+X_*s*(.036+.010*k)+Z_*.004;l=(lw+X_*s*(.10*k)).normalized();o.append(tube('lid_wire',[c-l*.055-Z_*.004]+[c-l*.060*math.cos(t)+Z_*(.030+(.080+.005*k)*math.sin(t)) for t in(math.radians(x) for x in range(8,176,12))]+[c+l*.055-Z_*.004],.0017,M['wire'],8,.006))
    # hinge: hidden under a smooth tapered cover (photos 01/06, big1920: no lugs or arms to be seen)
    hx=S.HATCH_X+.292;ZH=R+.020
    o.append(prism('lid_tail',[(.205,.0265),(.215,.0312),(.284,.0322),(.292,.0305),(.319,.0125),(.319,.0095),(.205,.0095)],-.098,.098,mat4(C,X_*s,F_,Z_),m,.0035,3));t=o[-1]
    for v in t.data.vertices:
        l=(v.co-C).dot(X_*s);k=max(0,(l-.225)/.094);y=(v.co-C).dot(F_);v.co-=F_*y*.26*k
    t.data.update()
    # inside of the lid
    i=M['rolled'];o.append(lathe('lid_boss',[(.006,0),(.006,.058),(-.010,.056),(-.013,.050),(-.013,.030),(-.030,.028),(-.034,.022),(-.034,0)],C,Z_,i,40,30))
    HW=C-Z_*.066;o.append(lathe('lid_shaft',[(.036,0),(.036,.0125),(-.008,.0125),(-.010,.0110),(-.010,0)],HW,Z_,M['toolsteel'],24,30));o.append(lathe('lid_hub',[(.012,0),(.012,.0200),(.009,.0235),(-.005,.0235),(-.008,.0205),(-.008,0)],HW,Z_,i,32,30))      # handwheel: hub on its shaft, four dished spokes, round rim
    o.append(tube('lid_rim',[HW-Z_*.002+(X_*math.cos(t)+F_*math.sin(t))*.082 for t in(2*math.pi*k/48 for k in range(48))],.0085,i,14,.02,True,False))
    for k in range(4):
        u=X_*math.cos(math.pi*k/2+.5)+F_*math.sin(math.pi*k/2+.5);o.append(tube('lid_spoke',[HW+u*.018+Z_*.002,HW+u*.045+Z_*.004,HW+u*.081-Z_*.002],.0058,i,10,.008))
    for q in range(2):
        an=math.radians(90*q*2+20);u=(X_*math.cos(an)+F_*math.sin(an));o.append(strip('lid_lock',[C+u*.030-Z_*.018,C+u*.120-Z_*.018,C+u*.160-Z_*.010,C+u*.205-Z_*.010],.034,.012,u.cross(Z_),i,None,.02));o.append(boxo('lid_guide',mat4(C+u*.165-Z_*.009,u,u.cross(Z_),Z_),(.030,.060,.028),i,.003))
    o.append(prism('lid_scopebox',rrect(.165,.075,.008),-.034,.004,mat4(C+fw*.130,fw,Z_,sd),i,.003));o.append(tube('lid_grip',[C-F_*.13+X_*(-.045)+Z_*.0065,C-F_*.13+X_*(-.045)-Z_*.040,C-F_*.13+X_*.045-Z_*.040,C-F_*.13+X_*.045+Z_*.0065],.006,i,10,.006,smooth=False))
    # fixed half of the hinge on the roof
    f=[boxo('hinge_base',Matrix.Translation(V(s*(hx+.004),S.HATCH_F,R+.0035)),(.046,.176,.010),m,.002),tube('hinge_pin',[V(s*(hx+.004),S.HATCH_F-.082,R+.0165),V(s*(hx+.004),S.HATCH_F+.082,R+.0165)],.0085,M['steel'],16,smooth=False)]
    # little stops round the lid (survey drawing: small round dots ahead of, beside and behind it)
    for ang in(90,-38,218):
        t=math.radians(ang);f.append(lathe('lid_stop',[(-.002,0),(-.002,.009),(.010,.009),(.013,.006),(.013,0)],V(s*(S.HATCH_X-.300*math.cos(t)),S.HATCH_F+.300*math.sin(t),R),Z_,m,16,30))
    return o,f
# ------------------------------------------------------------------ roof
def ventilator(M):
    x,F=S.VENT_FRONT;C=V(x,F,R);m=M['cast'];o=[lathe('vent_cap',[(.050,0),(.050,.135),(.030,.158),(.0235,.1655),(.0235,.1725),(.0255,.1745),(.066,.1635),(.0675,.1630),(.0915,.1385),(.0930,.1370),(.103,.003),(.103,0)],C,Z_,m,128,16)]
    n=lathe('vent_neck',[(-.004,.1195),(.006,.1195),(.007,.1185),(.052,.1185),(.052,.106),(-.004,.106)],C,Z_,m,96,30,True);o.append(n)
    for k in range(8):
        t=2*math.pi*k/8;u=Vector((math.cos(t),math.sin(t),0));cut(n,prism('c',rrect(.060,.016,.0075),.09,.14,mat4(C+Z_*.027,u.cross(Z_),u,Z_),None,0))
    rng=np.random.default_rng(2);grid(o[0],.02);wobble(o[0],.0009,9,2)
    for p,r,d in(((x+.05,F+.09,R+.1),.05,.0035),((x-.09,F-.03,R+.09),.035,.003),((x+.10,F-.05,R+.06),.03,.003)): dent(o[0],V(*p),r,d,(0,0,-1))
    return o
def lamp_and_mines(M):
    o=[];m=M['rolled']
    for s in(1,-1):
        # lamp base plate: trapezoid 200 x 70 x 10, four bolts
        F0=2.262;P=[(-.100,0),(.100,0),(.100,.030),(.060,.070),(-.060,.070),(-.100,.030)];LM=mat4(V(s*1.490,F0,R),F_,Z_,-X_*s);o.append(prism('lamp_base',P,-.001,.010,LM,m,.0015));o.append(weld('lampb%d'%s,[LM@Vector((a,.001,b)) for a,b in P],.007,m,20+s,True))
        for a,b in((-.085,.020),(.085,.020),(-.060,.050),(.060,.050)): o+=hexbolt('lamp_bolt',LM@Vector((a,.010,b)),Z_,m,.011,True) if s<0 or a<0 else [lathe('lamp_hole',[(0,0),(0,.0052),(.0006,.0052),(.0006,0)],LM@Vector((a,.0099,b)),Z_,M['black'],14)]
        # cable outlet: eight-sided cap, gland, conduit sleeve
        C=V(s*S.HEADLAMP_CABLE[0],S.HEADLAMP_CABLE[1],R);cap=lathe('lamp_cap',[(-.002,0),(-.002,.030),(.036,.0285),(.040,.0265),(.053,.003),(.053,0)],C,Z_,m,8,10);bevel(cap,.0015);sm(cap,20);o.append(cap)
        o+=[lathe('lamp_gland',[(.020,0),(.020,.0095),(.034,.0095),(.034,.0125),(.044,.0125),(.044,.0095),(.058,.0088),(.058,0)],C+Z_*.020,X_*s,m,6,20)];o.append(weld('lampcap%d'%s,ringp(C+Z_*.001,X_,F_,.0305,20),.006,m,30+s,True))
        o.append(tube('lamp_conduit',[C+Z_*.020+X_*s*.05,C+Z_*.0205+X_*s*.10+F_*.004,V(s*1.10,2.392,R+.012),V(s*1.25,2.400,R+.009),V(s*1.385,2.388,R+.010),V(s*1.425,2.350,R+.018),V(s*1.430,2.325,R+.016)],.0055,m,10,.01));o+=[strip('lamp_clip',[V(s*1.18+d,2.397,R+.0005)+Z_*0 for d in(0,)]+[V(s*1.18,2.385,R+.003),V(s*1.18,2.389,R+.0165),V(s*1.18,2.405,R+.0165),V(s*1.18,2.409,R+.003),V(s*1.18,2.424,R+.003)],.014,.002,X_,m,None,.004)]
        # S-mine strips at 45 degrees
        for k,(xa,Fa) in enumerate(((1.470,1.892),(1.385,2.027))):
            if s<0 or 1:
                u=(X_*(-s)-F_*-1).normalized();u=(X_*s*-.7071+F_*-.7071);u=(X_*s*.7071+F_*.7071);w=Vector((-u.y,u.x,0));P=rrect(.150,.042,.009,4);T=mat4(V(s*xa,Fa,R),u,Z_,w);o.append(prism('mine_strip',P,-.001,.010,T,m,.0015));o.append(weld('mine%d%d'%(s,k),[T@Vector((a*1.012,.001,b*1.04)) for a,b in P],.008,m,40+k+s,True))
                for a in(-.050,.050): o.append(lathe('mine_hole',[(0,0),(0,.0050),(.0005,.0050),(.0005,0)],T@Vector((a,.0099,0)),Z_,M['black'],14))
        # trigger wire sleeve, plugged
        C=V(s*1.315,1.925,R);o.append(lathe('mine_sleeve',[(-.002,0),(-.002,.010),(.016,.010),(.018,.008),(.018,0)],C,Z_,m,18,30));o.append(weld('sleeve%d'%s,ringp(C,X_,F_,.013,14),.008,m,50+s,True))
        # rear corner block on the side plate
        C=V(s*1.5695,-2.392 if s>0 else -2.364,1.802);T=mat4(C,F_,X_*s,Z_);b=boxo('mine_block',T@Matrix.Translation((0,.011,0)),(.034,.024,.076),m,.003);o.append(b);o.append(weld('mblk%d'%s,[T@Vector((a,.001,z)) for a,z in rrect(.038,.080,.003,1)],.007,m,60+s,True))
        for z in(-.021,.021): o.append(lathe('mine_bh',[(0,0),(0,.0055),(.0006,.0055),(.0006,0)],T@Vector((0,.0228,z)),X_*s,M['black'],14))
    for dF in(0,.105):                                            # fifth pair, left, half way along the roof, beside the grille
        T=mat4(V(1.290,-.500+dF,R),X_,Z_,-F_);P=rrect(.150,.042,.009,4);o.append(prism('mine_strip',P,-.001,.010,T,m,.0015));o.append(weld('mine5%d'%(dF*100),[T@Vector((a*1.012,.001,b*1.04)) for a,b in P],.008,m,int(dF*100),True))
        for a in(-.050,.050): o.append(lathe('mine_hole',[(0,0),(0,.0050),(.0005,.0050),(.0005,0)],T@Vector((a,.0099,0)),Z_,M['black'],14))
    return o
def jackblock(M):
    x0,x1,F0,F1=S.JACK_BLOCK;o=[];m=M['rolled'];z0=R+.012;w=M['wooddark'];rng=np.random.default_rng(4)
    b=boxo('jack_block',Matrix.Translation(V((x0+x1)/2,(F0+F1)/2,z0+.0405)),(x1-x0-.004,F1-F0-.012,.081),w,.005,3);grid(b,.03);wobble(b,.0016,8,1);o.append(b)
    cut(b,boxo('c',Matrix.Translation(V(x0+.01,(F0+F1)/2,z0+.036)),(.08,F1-F0+.02,.0016),None,0),boxo('c',Matrix.Translation(V((x0+x1)/2,F1-.01,z0+.036)),(x1-x0+.02,.08,.0016),None,0))   # joint between its two layers of planks
    for x in(x0,x1):
        for F in(F0,F1):
            sx=1 if x>0-.4 else -1;sf=1 if F==F1 else -1;T=mat4(V(x,F,R),X_*sx,F_*sf,Z_);o.append(boxo('jack_stop',T@Matrix.Translation((-.018,-.018,.005)),(.044,.044,.012),m,.002));o.append(boxo('jack_stop',T@Matrix.Translation((.002,-.018,.020)),(.004,.044,.042),m,.001));o.append(boxo('jack_stop',T@Matrix.Translation((-.018,.000,.020)),(.044,.004,.042),m,.001))
    zt=z0+.0825
    for k,x in enumerate((x0+.022,(x0+x1)/2+.004,x1-.022)):
        w_=.026 if k==1 else .020;o.append(strip('jack_strap',[V(x,F1+.004,R+.006),V(x,F1+.0025,zt+.0005),V(x,(F0+F1)/2,zt+.002),V(x,F0-.0015,zt+.0005),V(x,F0-.004,R+.006)],w_,.003,X_,m,None,.007))
        for F,s in((F1,1),(F0,-1)):
            if k!=1: o.append(boxo('jack_strap_foot',Matrix.Translation(V(x,F+s*.006,R+.004)),(w_+.006,.022,.010),m,.002))
    x=(x0+x1)/2+.004;T=mat4(V(x,F1+.004,R),X_,F_,Z_)                 # toggle clamp on the middle strap
    o.append(boxo('jack_clamp',T@Matrix.Translation((0,.008,.012)),(.040,.026,.026),m,.003));o.append(prism('jack_clamp',[(-.016,.024),(.016,.024),(.020,.046),(.013,.060),(-.013,.060),(-.020,.046)],.002,.016,T,m,.002));o.append(tube('jack_toggle',[T@Vector((-.024,.014,.030)),T@Vector((.024,.014,.030))],.004,m,10,smooth=False));o+=cotter('jack_pin',T@Vector((.0243,.014,.030)),-Z_,M['steel']);o+=hexbolt('jack_cb',T@Vector((0,.020,.013)),F_,m,.010)
    return o
def wood(name,a,b,r,M,seed=0,m=None):
    """hand-worn wooden handle, slightly oval and not quite straight"""
    a,b=Vector(a),Vector(b);n=max(3,int((b-a).length/.05));rng=np.random.default_rng(seed);P=[a.lerp(b,i/n)+Vector(rng.uniform(-.0007,.0007,3)) for i in range(n+1)];return tube(name,P,lambda t:r*(1-.10*max(0,1-min(t,1-t)/.004) if min(t,1-t)<.004 else 1+.02*math.sin(t*17+seed)),m or M['wood'],20,.02)
def stripclamp(name,c,d,r,M,h,mat=None,w=.028,wing=True):
    """strap clamp over a round bar of radius r at c (bar direction d) standing h above its base"""
    m=mat or M['sheet'];c=Vector(c);d=Vector(d).normalized();u=Z_-d*Z_.dot(d);u.normalize();s=d.cross(u);o=[]
    P=[c+s*(r+.004)-u*(h-.002)+s*.018,c+s*(r+.004)-u*(h-.002)]+[c+(s*math.cos(t)+u*math.sin(t))*(r+.002) for t in(math.pi*k/12 for k in range(13))]+[c-s*(r+.004)-u*(h-.002),c-s*(r+.004)-u*(h-.002)-s*.018];o.append(strip(name,P,w,.003,d,m))
    o.append(boxo(name+'_foot',mat4(c-u*(h-.001),s,d,u),(2*r+.050,w+.010,.006),m,.0015))
    if wing: e=c+s*(r+.002)+u*r*.35;o.append(tube(name+'_st',[c+s*(r-.002)+u*r*.35,e+s*.016],.0032,M['steel'],10,smooth=False));o+=wingnut(name+'_w',e+s*.003,s,u,m,.75)
    return o
def rooftools(M):
    o=[];m=M['rolled'];w=M['wood']
    # sledgehammer right behind the ridge
    F=2.402;z=R+.030;hx=.2475;a=V(.21,F,z);b=V(.842,F-.008,R+.026);o.append(wood('hammer_handle',a,b,.0170,M,1))
    H=mat4(V(hx,F-.002,z+.002),F_,X_,Z_);sect=[(.0315*math.cos(math.radians(22.5+45*k)),.0315*math.sin(math.radians(22.5+45*k))) for k in range(8)]
    rings=[]
    for y,k in((-.082,.80),(-.078,.98),(-.050,1.02),(-.040,.93),(-.028,.90),(.028,.90),(.040,.93),(.050,1.02),(.078,.98),(.082,.80)): rings.append([V(hx,F-.002,z+.002)+F_*y+X_*p*k+Z_*q*k for p,q in sect])
    h=loft('hammer_head',rings,M['cast'],25);bevel(h,.003);grid(h,.012);wobble(h,.0016,30,3);o.append(h)
    o+=stripclamp('hammer_clamp',V(.715,F-.008,R+.0265),X_,.0170,M,.0265,m,.030);T=mat4(V(.330,F,R),X_,F_,Z_)
    o.append(strip('hammer_latch',[T@Vector(p) for p in((0,-.030,.004),(0,-.022,.030),(0,-.012,.050),(0,.012,.051),(0,.022,.030),(0,.028,.004))],.034,.004,X_,m,None,.012));o.append(boxo('hammer_latch_f',T@Matrix.Translation((0,0,.003)),(.040,.075,.008),m,.002));o.append(tube('hammer_latch_p',[T@Vector((-.022,.024,.028)),T@Vector((.022,.024,.028))],.0035,m,10,smooth=False))
    # axe behind it: ochre head, dark handle running on behind the jack block
    F=2.285;z=R+.034;o.append(wood('axe_handle',V(.215,F-.012,z),V(.655,F-.055,R+.028),.0165,M,2,M['wooddark']))
    pts=[(0,.0),(.030,.004),(.036,.030),(.030,.072),(.012,.120),(-.028,.150),(-.075,.158),(-.070,.150),(-.046,.105),(-.036,.060),(-.034,.020),(-.030,.0)]
    rng=[];E=mat4(V(.300,F-.040,R+.010),-X_,F_,Z_);ax=[]
    for k,(t) in enumerate((-1,-.55,.55,1)): ax.append(t)
    head=prism('axe_head',[(-.045,-.055),(-.036,-.060),(.036,-.060),(.045,-.055),(.050,.055),(.066,.110),(-.060,.110),(-.050,.055)],-.014,.014,mat4(V(.290,F-.008,z+.004),X_,Z_,F_),M['cast'],.003,2);o.append(head)
    for v in head.data.vertices:
        l=V(.290,F-.008,z+.004);t=(v.co-l).dot(F_)
        if t>.02: k=max(.12,1-(t-.02)/.095);v.co.z=l.z+(v.co.z-l.z)*k
    o+=stripclamp('axe_clamp',V(.565,F-.0465,R+.0295),(b-a),.0165,M,.030,m,.028,True)
    # two long handles across the roof between the hatches (spade and pick shafts)
    for k,(p,q,r) in enumerate((((.470,1.690),(-.600,1.735),.0175),((.420,1.615),(-.560,1.655),.0165))):
        A,B=V(p[0],p[1],R+.0297),V(q[0],q[1],R+.0297);o.append(wood('shaft%d'%k,A,B,r,M,5+k,M['wooddark']))
        o.append(lathe('shaft_f',[(0,0),(0,r+.0022),(.055,r+.0022),(.056,r+.001),(.056,0)],B,(A-B),M['toolsteel'],20,40))
    for x in(-.42,.28): T=mat4(V(x,1.672,R),X_,F_,Z_);o.append(boxo('shaft_base',T@Matrix.Translation((0,0,.004)),(.034,.180,.010),m,.002));o.append(strip('shaft_strap',[T@Vector(p) for p in((0,-.088,.008),(0,-.080,.044),(0,-.040,.050),(0,.040,.050),(0,.080,.046),(0,.088,.008))],.030,.004,X_,m,None,.01));o.append(tube('shaft_st',[T@Vector((0,0,.008)),T@Vector((0,0,.062))],.0045,m,10,smooth=False));o+=wingnut('shaft_w',T@Vector((0,0,.052)),Z_,X_,m)
    # bolt cutters, right, beside the turret
    A,B=V(-1.160,1.202,R+.0235),V(-.985,1.735,R+.0235);d=(B-A).normalized();s=d.cross(Z_).normalized()
    for k in(-1,1):
        o.append(wood('cutter_grip',A+s*k*.030,A.lerp(B,.42)+s*k*.026,.0150,M,8+k));o.append(tube('cutter_arm',[A.lerp(B,.38)+s*k*.026,A.lerp(B,.60)+s*k*.022,A.lerp(B,.72)+s*k*.012],.0118,M['toolsteel'],14,.02));o.append(prism('cutter_jaw',[(-.050,.004),(-.045,.026),(.010,.034),(.060,.022),(.098,.006),(.095,.001),(.030,.003)],-.010,.010,mat4(A.lerp(B,.80),d,Z_,s*k),M['toolsteel'],.003))
    o.append(lathe('cutter_pivot',[(-.014,0),(-.014,.014),(-.012,.016),(.014,.016),(.018,.012),(.018,0)],A.lerp(B,.80)+s*0,Z_,M['toolsteel'],20));o+=[boxo('cutter_plate',mat4(A.lerp(B,.74),d,s,Z_),(.12,.040,.008),M['toolsteel'],.002)]
    for t,rr in((.18,.0153),(.66,.0118)):
        c=A.lerp(B,t);h=.0235-rr+.0008;o.append(boxo('cutter_foot',mat4(Vector((c.x,c.y,R+(h-.002)/2)),d,s,Z_),(.030,.110,h+.002),m,.002))
        if t<.5: top=.0235+rr+.0018;o.append(strip('cutter_strap',[c+s*q+Z_*(h_-c.z+R) for q,h_ in((-.052,h-.001),(-.0495,top-.006),(-.034,top),(.034,top),(.0495,top-.006),(.052,h-.001))],.026,.003,d,m,None,.008));o+=wingnut('cutter_w',Vector((c.x,c.y,R+top+.0012)),Z_,s,m,.9);o.append(tube('cutter_st',[Vector((c.x,c.y,R+h-.002)),Vector((c.x,c.y,R+top+.003))],.0042,M['steel'],10,smooth=False))
    # crowbar, left
    P=[V(1.240,-.560,R+.020),V(1.240,.0,R+.020),V(1.240,.930,R+.020),V(1.240,.975,R+.025),V(1.240,1.010,R+.040)];o.append(tube('crowbar',P,lambda t:.0125*(1-.45*max(0,(t-.95)/.05)),M['toolsteel'],14,.02))
    for F in(-.38,.30,.86): o+=stripclamp('crowbar_cl',V(1.240,F,R+.020),F_,.0125,M,.020,m,.026,F!=.30)
    # small empty flat-steel bracket frame, left
    for x in(1.010,1.150): o.append(strip('frame',[V(x,1.130,R-.0015),V(x,1.135,R+.030),V(x,1.405,R+.030),V(x,1.410,R-.0015)],.022,.004,X_,m,None,.008))
    for F in(1.170,1.375): o.append(strip('frame',[V(1.000,F,R+.0335),V(1.160,F,R+.0335)],.022,.004,F_,m))
    return o
# ------------------------------------------------------------------ cleaning rods, tow cables
def rods(M):
    o=[];m=M['rolled'];XN=(1.523,1.4815,1.440,1.3985,1.360)
    for s in(1,-1):
        for i,F in enumerate(S.ROD_HOLDER_F):
            T=mat4(V(s*1.445,F,R),X_*s,F_,Z_);top=.026;pts=[(-.119,-.001),(.119,-.001),(.119,top)]                         # notched base bar on edge
            for x,r in zip(XN,(.0165,.0205,.0205,.0205,.0165)): c=x-1.445;pts+=[(c+r*math.cos(t),top-r*.86*math.sin(t)) for t in(math.pi*k/12 for k in range(13))]
            pts+=[(-.119,top)];o.append(prism('rod_base',pts,-.0145,.0145,T,m,.0018,2));o+=[weld('rodb%d%d%d'%(s,i,e),[T@Vector((-.119,e*.0155,.001)),T@Vector((.119,e*.0155,.001))],.010,m,70+e+i) for e in(1,-1)]
            o.append(boxo('rod_end',T@Matrix.Translation((.113,0,.0145)),(.022,.042,.030),m,.003));zc=.058;tl=.10 if (s,i) in((1,1),(-1,1)) else -.02
            cb=prism('rod_clamp',[(-.128,-.013),(-.110,-.0145),(.110,-.0145),(.124,-.009),(.127,0),(.124,.009),(.110,.0145),(-.110,.0145),(-.128,.013),(-.128,.0055),(-.112,.005),(-.112,-.005),(-.128,-.0055)],-.003,.003,T@Matrix.Translation((0,0,zc))@Matrix.Rotation(math.radians(1.2*(1 if i else -1)),4,'Y')@Matrix(((1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1))),m,.0012);o.append(cb)
            o.append(tube('rod_stud',[T@Vector((.113,0,.02)),T@Vector((.113,0,zc+.004))],.0065,m,12,smooth=False));o.append(lathe('rod_stud_h',[(0,0),(0,.013),(.0035,.0125),(.0055,.009),(.0055,0)],T@Vector((.113,0,zc+.003)),Z_,m,20,40))
            o.append(tube('rod_stud2',[T@Vector((-.119,0,.004)),T@Vector((-.119,0,zc+.030))],.0045,M['steel'],12,smooth=False));o+=wingnut('rod_wing',T@Vector((-.119,0,zc+.003)),Z_,F_*.8+X_*.6*s,m,1.05);o+=cotter('rod_cot',T@Vector((-.119,.004,zc+.026)),-Z_*.8+F_*.5,M['steel'])
        for k,x in enumerate(XN[1:4]):
            f0=(.945,.930,.955)[k];f1=(-.030,-.045,-.022)[k];z=R+.026;o.append(wood('rod',V(s*x,f1+.055,z),V(s*x,f0-.055,z),.0188,M,20+k+s))
            for f,q in((f0,1),(f1,-1)):
                e=V(s*x,f-q*.075,z);prof=[(0,.0),(0,.0190),(.002,.0204),(.046,.0204),(.048,.0190)]
                if q>0: prof+=[(.049,.0142)]+[(.050+.0011*j,.0140 if j%2 else .0125) for j in range(20)]+[(.073,.0118),(.073,0)]
                else: prof+=[(.0485,.0145),(.030,.0135),(.030,0)]
                o.append(lathe('rod_ferrule',prof,e,F_*q,M['goldbrown'] if 0 else M['toolsteel'],28,30))
    return o
def eye(name,p,d,side,M,r=.0155,L=.200,W=.095,sleeve=.093):
    """spliced eye of a tow cable: p = root (inside the sleeve), d = pointing direction, side = in-plane"""
    p=Vector(p);d=Vector(d).normalized();s=Vector(side);s=(s-d*s.dot(d)).normalized();o=[];Pt=[(0,0),(.030,.012),(.070,.036),(.110,.047),(.142,.036),(.158,0),(.142,-.036),(.110,-.047),(.070,-.036),(.030,-.012),(0,0)]
    o+=cable(name,[p+d*a*L/.155+s*b*W/.094 for a,b in Pt],r*.93,M['forged']);o.append(tube(name+'_thim',[p+d*a*L/.155+s*b*W/.094*.70 for a,b in [(.045,.004),(.072,.030),(.110,.040),(.136,.030),(.148,0),(.136,-.030),(.110,-.040),(.072,-.030),(.045,-.004)]],.0055,M['forged'],8,.008))
    o.append(tube(name+'_slv',[p-d*sleeve,p-d*sleeve*.96,p-d*.004,p+d*.004],lambda t:r*1.27*(.93 if t<.02 or t>.98 else 1),M['galv'],20,.01));return o
def cableclamp(name,tip,d,M,w=.056):
    """post at the tip of a cable eye with a flat bar reaching back over it, clamped down by a stud and a butterfly nut inside the eye"""
    d=Vector(d).normalized();s=d.cross(Z_).normalized();m=M['rolled'];wm=M['wornclamp'];T=mat4(Vector((tip.x,tip.y,R)),d,s,Z_);A=lambda a,b,c:T@Vector((a,b,c));o=[boxo(name,T@Matrix.Translation((.022,0,.003)),(.064,.052,.009),m,.002)]
    b=boxo(name,T@Matrix.Translation((.024,0,.0315)),(.022,.034,.053),wm,0);boolean(b,boxo('c',T@Matrix.Translation((.036,0,.041)),(.016,.026,.0050),None,0));bevel(b,.0022,2);sm(b,35);o.append(b);o.append(boxo(name,T@Matrix.Translation((.016,0,.0605)),(.044,.036,.0065),wm,.0018))
    o.append(strip(name,[A(.004,0,.0615),A(-.060,0,.0630),A(-.140,0,.0620)],.024,.005,s,wm));o.append(tube(name+'_st',[A(-.122,0,.002),A(-.122,0,.090)],.0045,m,10,smooth=False))
    o+=wingnut(name+'_w',A(-.122,0,.0655),Z_,s*.8+d*.6,m,1.15);return o
def towcables(M):
    o=[];r=.0150;z=R+.030
    # RIGHT: both eyes in front, both runs through the holders, loop over the engine deck
    ze=R+.0215;P=[V(-1.525,1.535,ze),V(-1.528,1.40,R+.020),V(-1.527,1.20,R+.020),V(-1.523,.90,z+.004),V(-1.523,.47,R+.021),V(-1.521,.06,z+.004),V(-1.508,-.22,R+.019),V(-1.4925,-.45,R+.0225),V(-1.4985,-.64,R+.0240),V(-1.490,-.90,R+.040),V(-1.484,-1.20,R+.056),V(-1.470,-1.46,R+.070),V(-1.405,-1.66,R+.079),V(-1.270,-1.765,R+.084),V(-1.080,-1.800,R+.086),V(-.880,-1.785,R+.086),V(-.735,-1.705,R+.086),V(-.640,-1.56,R+.083),V(-.607,-1.38,R+.077),V(-.660,-1.12,R+.066),V(-.830,-.74,R+.050),V(-1.075,-.34,R+.036),V(-1.280,-.06,R+.030),V(-1.360,.06,z+.004),V(-1.360,.47,R+.024),V(-1.360,.90,z+.004),V(-1.345,1.25,R+.021),V(-1.328,1.38,R+.020),V(-1.322,1.473,ze)]
    o+=rope('towcable_r',P,r,M['rope'],.27);o+=eye('eye_r1',P[0]+F_*.055,P[0]-P[1],X_,M);o+=eye('eye_r2',P[-1]+F_*.055,P[-1]-P[-2],X_,M);o+=cableclamp('eyecl_r1',V(-1.523,1.796,0),F_,M);o+=cableclamp('eyecl_r2',V(-1.320,1.734,0),F_,M)
    # LEFT
    P=[V(1.515,1.463,ze),V(1.519,1.34,R+.020),V(1.523,1.20,R+.022),V(1.523,.90,z+.004),V(1.520,.47,R+.019),V(1.523,.06,z+.004),V(1.525,-.30,R+.022),V(1.546,-.52,R+.021),V(1.575,-.70,R+.0155),V(1.591,-.88,1.812),V(1.592,-1.08,1.806),V(1.591,-1.25,1.818),V(1.583,-1.40,1.843),V(1.552,-1.53,1.868),V(1.490,-1.66,1.891),V(1.405,-1.768,R+.0865),V(1.290,-1.870,R+.087),V(1.186,-1.922,R+.086),V(1.082,-1.925,R+.086),V(1.002,-1.880,R+.086),V(.932,-1.805,R+.086),V(.880,-1.690,R+.085),V(.862,-1.56,R+.082),V(.868,-1.40,R+.076),V(.885,-1.12,R+.064),V(.930,-.85,R+.054),V(1.040,-.52,R+.042),V(1.215,-.16,R+.033),V(1.355,.06,z+.004),V(1.360,.47,R+.024),V(1.360,.90,z+.004),V(1.350,1.25,R+.020),V(1.340,1.475,ze)]
    o+=rope('towcable_l',P,r,M['rope'],.27);o+=eye('eye_l1',P[0]+F_*.055,P[0]-P[1],X_,M);o+=eye('eye_l2',P[-1]+F_*.055,P[-1]-P[-2],X_,M);o+=cableclamp('eyecl_l1',V(1.512,1.724,0),F_,M);o+=cableclamp('eyecl_l2',V(1.337,1.736,0),F_,M)
    # over the deck the loops are held by the clamps of rear.py (left x 1.405 F -1.768, right x -.700 F -1.678)
    return o
def antenna(M):
    x,F=S.ANTENNA_FOOT;C=V(x,F,R);o=[boxo('ant_plate',Matrix.Translation(C+Z_*.003),(.120,.120,.008),M['rolled'],.002)]
    Q=lambda w,z,r:[C+Vector((a,b,z)) for a,b in rrect(w,w*.95,r,4)];o.append(loft('ant_foot',[Q(.060,.005,.012),Q(.064,.007,.012),Q(.070,.040,.013),Q(.088,.082,.015),Q(.090,.088,.015),Q(.086,.092,.014),Q(.050,.094,.010)],M['rubber'],40))
    for a in(-.045,.045):
        for b in(-.045,.045): o+=hexbolt('ant_b',C+Vector((a,b,.007)),Z_,M['rolled'],.009)
    o.append(lathe('ant_joint',[(.090,0),(.090,.022),(.100,.022),(.103,.016),(.112,.012),(.140,.0105),(.143,.0125),(.152,.0125),(.153,.0085),(.153,0)],C,Z_,M['enginedark'],24,30));o+=wingnut('ant_w',C+Z_*.122+X_*.010,X_,Z_,M['enginedark'],.9)
    rod=[];rod.append(tube('ant_rod',[C+Z_*.150,C+Z_*.9+F_*-.004,C+Z_*1.55+F_*-.016,C+Z_*2.16+F_*-.040],lambda t:.0052*(1-.62*t),M['enginedark'],10,.05));rod.append(lathe('ant_tip',[(0,0),(.001,.004),(.004,.0052),(.007,.004),(.008,0)],C+Z_*2.158+F_*-.040,Z_,M['enginedark'],12))
    # stowage tube along the right rear edge
    x,Ff,Fr,D=S.ANTENNA_TUBE;z=R+.033;P=[V(x,Fr,z+.012),V(x+.002,Fr+.5,z+.010),V(x-.002,-1.3,z+.004),V(x,Ff-.3,z+.001),V(x,Ff,z)];n=40
    def rad(t): return D/2 if t<.985 else D/2+.0045*(t-.985)/.015
    t=tube('ant_tube',P,rad,M['sheet'],28,.03);cut(t,lathe('c',[(-.12,0),(-.12,.0195),(-.004,.0200),(.02,.0262),(.02,0)],V(x,Ff,z),F_+Vector((0,0,-.0033)),None,44));o.append(t);o.append(lathe('ant_tube_in',[(0,0),(0,.0190),(.002,.0190),(.002,0)],V(x,Ff-.1185,z+.0004),F_,M['black'],20))
    for F in(-.475,-1.50,-2.30):
        zz=z+(.001 if F>-1 else .006 if F>-2 else .011);C=V(x,F,zz);s=1
        o.append(boxo('tube_foot',Matrix.Translation(V(x,F,R+.005)),(.060,.030,.012),M['rolled'],.002));o.append(strip('tube_strap',[C+X_*(-.030)-Z_*(zz-R-.008)]+[C+(X_*math.cos(t)+Z_*math.sin(t))*.0275 for t in(math.pi*(1-k/12) for k in range(13))]+[C+X_*.030-Z_*(zz-R-.008)],.022,.003,F_,M['rolled']));o+=hexbolt('tube_b',C-X_*.026+Z_*.010,-X_,M['rolled'],.008)
    rod.append(lathe('ant_sock',[(-.012,0),(-.012,.0072),(.016,.0078),(.018,.0066),(.018,0)],V(*S.ANTENNA_FOOT,R)+Z_*.152,Z_,M['enginedark'],20,30));return o,rod
# ------------------------------------------------------------------ mudguards
def mudguards(M):
    o=[];m=M['sheet'];t=.005
    def panel(name,x0f,x1f,Fr,Ff,s,seed,lipout=False,lipin=False):
        """sheet between x0(F) and x1(F) from Fr to Ff with a turned-down front lip (and outer lip)"""
        nu=22;L=[k/nu for k in range(nu+1)]
        def fn(u,v):
            F=Fr+(Ff-Fr)*min(1,v/.94);x=x0f(F)+(x1f(F)-x0f(F))*u;q=Vector((x*3,F*3,seed));e=min(1,max(0,(x-.965)/.075));w=e*min(1,max(0,(abs(x-1.567)-.040)/.07));z=gz(F)-.0004+.0039*e*e*(3-2*e)+w*(.0030*noise.noise(q)*min(1,(F-Fr)/.1)+.0012*noise.noise(q*3.1))   # flush with the glacis inboard, flat along the hinge
            if v>.94: k=(v-.94)/.06;a=min(1,k/.35)*math.pi/2;F+=.004*math.sin(a);z-=.004*(1-math.cos(a))+max(0,(k-.35)/.65)*.0195
            return V(s*x,F,z)
        vs=[.94*k/26 for k in range(27)]+[.94+.06*k/7 for k in range(1,8)];p=sheet(name,fn if s>0 else (lambda u,v:fn(1-u,v)),nu,0,t,m,L,vs);o.append(p);return p
    for s in(1,-1):
        inner=lambda F:.9592;h0=lambda F:1.5645;h1=lambda F:1.5695;outer=lambda F:1.7765-(F-2.618)*.0095;Ff=3.356
        a=panel('mudguard',inner,h0,2.722,Ff,s,1.3*s);b=panel('mudguard_flap',h1,outer,2.625,Ff,s,4.1*s)
        # hinge strip between the two dark grooves, knuckles, pin
        d=V(0,1,-.17602).normalized();nn=V(0,.17602,1).normalized();xh=1.567;La=(Ff-.006-2.734)/abs(d.y);HM=mat4(V(0,2.734,gz(2.734)),X_*s,d,nn)
        for a,b in((1.5385,xh-.0030),(xh+.0030,1.5980)): o.append(prism('mud_leaf',[(a,.0026),(b,.0026),(b,.0115),(a,.0115)],0,La,HM,m,.0012,2))      # two flat hinge leaves
        o.append(lathe('mud_rod',[(0,0),(0,.0017),(La-.001,.0017),(La-.001,0)],HM@Vector((xh,.0004,.0080)),d,M['steel'],10,40));n=20;p_=La/n        # rod, knuckles rolled from the two leaves in turn
        for k in range(n):
            e=.0004;c_=.0004*(-1 if k%2 else 1);o.append(lathe('mud_knuckle',[(0,0),(0,.0030),(.0005,.0035),(p_-2*e-.0005,.0035),(p_-2*e,.0030),(p_-2*e,0)],HM@Vector((xh+c_,k*p_+e,.0080)),d,m,12,40))
        # outer lip of the flap
        P=lambda F,z:V(s*outer(F),F,gz(F)+z);n=30;o.append(sheet('mud_lip',(lambda u,v:P(2.627+(Ff+.002-2.627)*u,.0030-(.0225)*v)+X_*s*(.0025*min(1,v*5)+.0012*noise.noise(Vector((u*9,s,0))))) if s>0 else (lambda u,v:P(Ff+.002-(Ff+.002-2.627)*u,.0030-.0225*v)+X_*s*(.0025*min(1,v*5)+.0012*noise.noise(Vector((u*9,s,0))))),n,5,.004,m))
        # fixed strip behind the hinges, on the driver plate, with the jib socket collar
        o.append(prism('mud_shelf',[(.962,0),(1.569,0),(1.569,.0215),(.962,.0215)],2.585,2.700,mat4(V(0,0,0),X_*s,V(0,1,0),Z_),M['rolled'],0) if 0 else slab('mud_shelf',[V(s*x,F,gz(F)+.0015) for x,F in((.962,2.586),(1.5672,2.586),(1.5672,2.7005),(.962,2.7005))][::s],-.020,M['rolled'],.003))
        o.append(weld('shelf%d'%s,[V(s*.962,2.594,gz(2.594)-.0015),V(s*1.566,2.594,gz(2.594)-.0015)],.015,M['cast'],80+s))
        c=V(s*1.485,2.712,gz(2.712));q=lathe('jib_collar',[(-.030,.055),(.0215,.055),(.0240,.0525),(.0240,.0325),(.0215,.030),(-.030,.030)],c,Z_,M['cast'],56,30,True);o.append(q);o.append(lathe('jib_bore',[(-.028,0),(-.028,.031),(-.026,.031),(-.026,0)],c,Z_,M['black'],32));o.append(weld('jib%d'%s,ringp(c+Z_*.004,X_,(F_*.985+Z_*-.17).normalized(),.0565,40),.010,M['cast'],85+s,True))
        for x in S.FENDER_HINGES_X:                                       # hinges: two pairs of lugs and a pin
            for k in(-.017,.017):
                o.append(prism('hinge_l',[(-.014,-.004),(.014,-.004),(.013,.014),(.008,.022),(0,.025),(-.008,.022),(-.012,.012)],k-.0045,k+.0045,mat4(V(s*x,2.703,gz(2.703)+.003),F_,X_,Z_),M['rolled'],.0018))
                o.append(prism('hinge_m',[(-.010,.012),(-.006,.021),(.002,.023),(.012,.012),(.034,.001),(.034,-.005),(-.002,-.004)],k*.45-.0035,k*.45+.0035,mat4(V(s*x,2.703,gz(2.703)+.003),F_,X_,Z_),M['rolled'],.0012))
            o.append(tube('hinge_p',[V(s*(x-.027),2.703,gz(2.703)+.0175),V(s*(x+.027),2.703,gz(2.703)+.0175)],.0050,M['steel'],12,smooth=False))
        # sliding catch
        F=3.075 if s>0 else 3.100;z=gz(F)+.0080;J=len(o);o.append(tube('catch',[V(s*1.520,F,z+.0075),V(s*1.640,F,z+.0075),V(s*1.668,F,z+.0075),V(s*1.679,F,z+.012),V(s*1.682,F-.002,z+.036)],.0050,M['steel'],10,.008))
        for x in(1.546,1.606,1.634): o.append(strip('catch_g',[V(s*(x),F+.020,z+(.0040 if x<1.6 else -.0026)),V(s*x,F+.009,z+.001+(.0036 if x<1.6 else -.0026)),V(s*x,F+.006,z+.0135),V(s*x,F-.006,z+.0135),V(s*x,F-.009,z+.001+(.0036 if x<1.6 else -.0026)),V(s*x,F-.020,z+(.0040 if x<1.6 else -.0026))],.014,.0025,X_,m,None,.003))
        o.append(tube('catch_pin',[V(s*1.6245,F,z+.006),V(s*1.6245,F,z+.030)],.0040,M['steel'],10,smooth=False));o.append(boxo('catch_end',Matrix.Translation(V(s*1.517,F,z+.0103)),(.008,.018,.0294),m,.0015));o.append(boxo('catch_end',Matrix.Translation(V(s*1.682,F-.002,z+.034)),(.007,.014,.022),m,.0015))
        if s<0:
            for q in o[J:]:
                for v in q.data.vertices: v.co.x-=.036
        # under-frame: angle irons
        for x in(1.000,1.250,1.505): o.append(boxo('mud_frame',mat4(V(s*x,3.04,gz(3.04)-.0028),X_,d,nn),(.028,.60,.004),m,.001));o.append(boxo('mud_frame',mat4(V(s*(x+.012),3.04,gz(3.04)-.0165),X_,d,nn),(.004,.60,.026),m,.001))
        o.append(boxo('mud_frame',mat4(V(s*1.252,3.325,gz(3.325)-.0028),X_,d,nn),(.54,.030,.004),m,.001));o.append(boxo('mud_frame',mat4(V(s*1.6775,3.325,gz(3.325)+.0015),X_,d,nn),(.17,.030,.004),m,.001))
        # wire loop at the inner front corner, spring hook and its curved plate on the tow plate
        o.append(tube('mud_loop',[V(s*.985,3.353,gz(3.353)-.003),V(s*.985,3.372,gz(3.36)-.004),V(s*.988,3.378,gz(3.36)-.010),V(s*1.018,3.378,gz(3.36)-.010),V(s*1.022,3.372,gz(3.36)-.004),V(s*1.022,3.353,gz(3.353)-.003)],.0028,M['steel'],8,.004,smooth=False))
    for q in o:                                                            # both guards sag towards their outer front corners (big1920, 08): 27 mm
        for v in q.data.vertices:
            x,F=abs(v.co.x),-v.co.y
            if x>.97 and F>2.66: v.co.z-=.027*((x-.97)/.80)**1.3*min(1,(F-2.66)/.70)
        q.data.update()
    return o
# ------------------------------------------------------------------ side skirts
SB0=lambda F:float(np.interp(F,S.SKIRT_BOLTS_F[::-1],S.SKIRT_BOLTS_Z[::-1]))
def SB(F,s): return SB0(F)+(0 if s>0 else float(np.interp(F,(-2.36,-1.97,-1.2,-.72,-.33,.05,.52,.91,1.29,1.77,2.53),(.010,.009,.003,-.002,-.005,-.011,-.012,-.013,-.012,-.016,-.018))))   # the right side hangs lower in front (big1920)
# depth of the outer lower edge under the bolt line, read off the photos (F, depth)
BITES=((1.057,.088,.019),(.940,.090,.025))
LIP={1:[(2.60,.163),(2.55,.176),(2.42,.184),(2.0,.186),(1.6,.188),(1.345,.192),(1.1,.193),(.6,.188),(.10,.192),(-.03,.195),(-.10,.202),(-.45,.204),(-.80,.201),(-1.13,.198),(-1.47,.197),(-1.87,.199),(-2.10,.197),(-2.40,.193)],
    -1:[(2.60,.222),(2.20,.221),(1.83,.217),(1.45,.213),(1.20,.208),(.85,.217),(.50,.209),(.08,.204),(-.10,.210),(-.37,.219),(-.78,.202),(-1.15,.182),(-1.40,.186),(-1.66,.195),(-2.00,.204),(-2.40,.213)]}
def ipz(W,x): return float(np.interp(x,[q[0] for q in W[:10]],[q[1] for q in W[:10]]))
def skirts(M):
    o=[];m=M['sheet'];BF=S.SKIRT_BOLTS_F
    ed=[2.590,(BF[3]+BF[4])/2,(BF[7]+BF[8])/2,(BF[11]+BF[12])/2,-2.408]
    for s in(1,-1):
        T_=LIP[s];Fs=[a for a,_ in T_][::-1];Ds=[b for _,b in T_][::-1]
        DL=lambda F:float(np.interp(F,Fs,Ds))+SB(F,s)-SB0(F)+.0034*noise.noise(Vector((F*4.1,s*2.3,1)))+.0016*noise.noise(Vector((F*13,s*5.3,2)))            # depth was measured from the mean bolt line
        def pt(F,v,g):
            """v along the section: flange top .. bend .. slope .. lip; g = gap edge weight 0..1"""
            zb=SB(F,s);dl=DL(F);xi,xo=1.6035,1.8525;tr=.0;q=Vector((F*2.6,s*3.7,0))
            pts=[(1.5955,zb+.0225),(1.6010,zb+.0245),(xi,zb+.0215),(xi,zb-.004),(xi,zb-.015),(xi+.0025,zb-.0205),(xi+.009,zb-.0255),(xo-.004,zb-dl+.0185),(xo-.0006,zb-dl+.0145),(xo,zb-dl+.011),(xo-.002,zb-dl)]
            ks=[0,.02,.05,.16,.23,.26,.30,.93,.95,.965,1.0];k=max(i for i in range(len(ks)) if ks[i]<=v);k=min(k,len(ks)-2);t=(v-ks[k])/(ks[k+1]-ks[k]);x=pts[k][0]+(pts[k+1][0]-pts[k][0])*t;z=pts[k][1]+(pts[k+1][1]-pts[k][1])*t
            out=max(0,min(1,(v-.28)/.65));b=.0048*noise.noise(q+Vector((0,v*1.6,0)))*math.sin(math.pi*out)+.0022*noise.noise(q*2.7+Vector((0,v*5,3)))*out;f=max(0,1-abs(v-.10)/.12)*.0012*noise.noise(q*2.2)
            return V(s*(x+b*.53+f),F,z+b*.85)
        E_=ed if s<0 else ed[:3]+ed[4:];last=len(E_)-2          # the left side has no joint at the third pair of bolts (photos 01/10, big/137)
        for k in range(last+1):
            g=.0018;Fa=E_[k]-(g if k else 0);Fb=E_[k+1]+(g if k<last else 0);n=int((Fa-Fb)/.018);vs=[0,.02,.05,.09,.13,.16,.20,.23,.26,.28,.30]+[.30+.63*i/20 for i in range(1,21)]+[.94,.95,.9575,.965,.982,1.0]
            fn=(lambda u,v,Fa=Fa,Fb=Fb:pt(Fa+(Fb-Fa)*u,v,0)) if s<0 else (lambda u,v,Fa=Fa,Fb=Fb:pt(Fb+(Fa-Fb)*u,v,0));p=sheet('skirt%d%d'%(s,k),fn,n,0,.0032,m,[i/n for i in range(n+1)],vs,45)
            if p.data.polygons[0].normal.length==0: p.data.update()
            # dents and local damage
            if s>0 and k==0:
                for F,x,r,d in((1.92,1.79,.10,.010),(2.12,1.74,.12,.007),(1.62,1.81,.08,.006)): dent(p,pt(F,(x-1.6035)/.249*.65+.28,0),r,d,(-.4*s,0,-.9))
            if s>0 and k==2:
                for F,x,r,d in((-.55,1.80,.12,.006),(-.25,1.82,.08,.007)): dent(p,pt(F,(x-1.6035)/.249*.65+.28,0),r,d,(-.4*s,0,-.9))
            if s<0:
                for F,x,r,d in {0:[(2.05,1.77,.16,.010),(1.60,1.80,.11,.008)],1:[(.76,1.78,.15,.008),(.25,1.80,.10,.008),(1.12,1.81,.07,.009)],2:[(-.45,1.78,.16,.012),(-.90,1.75,.12,-.006)],3:[(-1.55,1.78,.16,.013),(-1.85,1.76,.12,.012),(-2.10,1.80,.10,-.007),(-1.72,1.70,.09,.008),(-1.98,1.74,.045,.007),(-2.07,1.70,.05,-.006),(-1.90,1.80,.05,.007),(-2.22,1.77,.09,.008)]}[k]: dent(p,pt(F,(x-1.6035)/.249*.65+.28,0),r,d,(.4,0,-.9))
            if s>0 and k==last:                                            # kidney-shaped shot hole and its small neighbours, notches in the lip
                for F,z,w,h,a in((-1.757,1.301,.034,.084,-.10),(-1.824,1.336,.019,.017,.2),(-1.926,1.322,.012,.026,-.45),(-1.793,1.337,.005,.005,0)):
                    for v in p.data.vertices:                              # burr pushed out round the hole
                        r_=math.hypot((-v.co.y-F)/(w/2),(v.co.z-z)/(h/2));v.co.x+=.0035*math.exp(-((r_-1.15)/.35)**2) if h>.02 else 0
                    ang=[2*math.pi*i/18 for i in range(18)];rng=np.random.default_rng(int(abs(F)*1000));P=[(w/2*math.copysign(abs(math.cos(t))**.75,math.cos(t))*rng.uniform(.9,1.1)+(-.0055*math.copysign(max(0,math.cos(t)**2-.35)/.65,math.cos(t))*(1 if h>.05 else 0)),h/2*math.sin(t)*rng.uniform(.93,1.07)) for t in ang];P=[(x*math.cos(a)-y*math.sin(a),x*math.sin(a)+y*math.cos(a)) for x,y in P]
                    if z>1.32 and w<.03: P=[(x,y) for x,y in P]
                    cut(p,prism('c',P,-.08,.10,mat4(V(1.62,F,z),F_,X_,Z_),None,0))
                for F,w in((-1.988,.022),(-2.378,.050)): zc=SB(F,s)-DL(F);cut(p,prism('c',[(-w/2,-.02),(w/2,-.02),(w*.35,.006),(w*.1,.010),(-w*.3,.007)],-.03,.03,mat4(V(1.8525,F,zc),F_,X_,Z_),None,0))
            if s<0 and k in(0,1):                                       # torn flange, curled up; notch in the lip at the joint
                for v in p.data.vertices:
                    F=-v.co.y;x=-v.co.x;zb=SB(F,s)
                    if x<1.612 and v.co.z>zb+.008 and .70<F<.965: t=math.sin(math.pi*(F-.70)/.265)**.8;v.co.z+=.013*t*(1+.9*noise.noise(Vector((F*26,0,0))));v.co.x-=.009*t*(1+1.2*noise.noise(Vector((F*22,5,0))))
                if k==1:                                                 # two bites side by side with a bent tooth between them
                    for F,w,h in(BITES): zc=SB0(F)-float(np.interp(F,Fs,Ds));cut(p,prism('c',[(-w/2,-.02),(w/2,-.02),(w*.44,h*.45),(w*.30,h*.95),(w*.05,h),(-w*.25,h*.80),(-w*.46,h*.35)],-.05,.03,mat4(V(-1.8525,F,zc),F_,X_,Z_),None,0))
            p.data.update();o.append(p)
            # webs: both ends and the middle
            T3=rays([p])
            for j,(F,dp) in enumerate([(Fa-.006,.075 if k==0 else .050),(Fb+.006,.075 if k==last else .050)]+([((Fa+Fb)/2,.032)] if k<last or s<0 else [(Fa+(Fb-Fa)/3,.032),(Fa+(Fb-Fa)*2/3,.050)])):
                zb=SB(F,s);dl=DL(F);top=[]
                for i in range(9):                                        # upper edge follows the sheet from below, let 1.6 mm into it
                    x=1.612+(1.8455-1.612)*i/8;h=T3.ray_cast(V(s*x,F,zb-.45),Z_,.6);top.append((x,h[0].z+.0016 if h[0] else zb-.030-(x-1.612)*.6))
                W=[(1.6000,top[0][1]+.003)]+top+([(1.8455,zb-dl+.004),(1.700,zb-.090-dp*.55),(1.6000,zb-.024-dp-.03)] if dp<.07 or k==last else [(1.8455,zb-dl+.002),(1.6000,zb-dl-.022)]);W=[q_ for q_ in W[:10]]+[(x,min(z,ipz(W,x)-.004)) for x,z in W[10:]];o.append(prism('skirt_web',W,-.002,.002,mat4(V(0,F,0),X_*s,F_,Z_),m,.0008))
        # bolts in their square blocks
        for i,F in enumerate(S.SKIRT_BOLTS_F):
            z=SB(F,s);xh=1.569;o.append(boxo('skirt_block',Matrix.Translation(V(s*(xh+.0145),F,z+.004)),(.031,.036,.052),M['rolled'],.004));T=mat4(V(s*1.5705,F,z+.004),F_,X_*s,Z_);o.append(weld('sb%d%d'%(s,i),[T@Vector((-.018,.0,.012)),T@Vector((-.0175,0,.0255)),T@Vector((.0175,0,.0255)),T@Vector((.018,0,.012))],.006,M['cast'],i))
            o+=hexbolt('skirt_bolt',V(s*1.6030,F,z),X_*s,M['rolled'],.0155,False,.0105,rot=.7*i+s)
    return o
# ------------------------------------------------------------------ nose
c25,s25=math.cos(math.radians(25)),math.sin(math.radians(25))
NS=Vector((0,s25,-c25));NN=Vector((0,-c25,-s25))                           # down the nose plate, out of the nose plate (Blender space)
def sparetrack(M):
    """one run of twelve combat links hung with the running side outward, pins up and down, inner end on top.
    a = along the run (x), s = down the plate, h = out of the plate from the running face"""
    m=M['spareblue'];G=mat4(V(0,3.377,1.304)+NN*.101,X_,NN,NS);o=[];gap=.0036;pt=S and .1301
    LB=[(.0665,.1245),(.2145,.3085),(.3910,.4505),(.5405,.6435)]          # bands where the link reaches to the vehicle right
    def face(a0=0,extra=0):
        L=[(.0465,.0345),(.0465,.0625+gap)];
        for x,y in LB: L+=[(0,x),(0,y),(.0465,y),]
        L=[(.0465,.0425)]
        for x,y in LB: L+=[(.0465,x),(0,x),(0,y),(.0465,y)]
        L+=[(.0465,.7280)];Rr=[(.1285,.7280),(.1285,.6905),(.1735,.6905)]
        for x,y in LB[::-1]: Rr+=[(.1735,y+gap),(pt-gap,y+gap),(pt-gap,x-gap),(.1735,x-gap)]
        Rr+=[(.1735,.0425)];return L+Rr
    P=face();b=prism('spare_face',P,-.0125,0,G,m,.0022,2,35);parts=[b]
    ay=-.0245                                                              # pin axis below the running face
    def cyl(a,s0,s1,r,h=ay,seg=20): return lathe('spare_eye',[(0,0),(0,r-.002),(.002,r),(s1-s0-.002,r),(s1-s0,r-.002),(s1-s0,0)],G@Vector((a,h,s0)),NS,m,seg,30)
    for x,y in LB: parts.append(cyl(.0235,x,y,.0232));parts.append(prism('spare_web',[(.020,x),(.060,x),(.060,y),(.020,y)],-.045,-.006,G,m,.003))
    Rb=[(.0425,LB[0][0]-gap)]+[(LB[i][1]+gap,LB[i+1][0]-gap) for i in range(3)]+[(LB[3][1]+gap,.6905)]
    for x,y in Rb: parts.append(cyl(pt+.0235,x,y,.0232));parts.append(prism('spare_web',[(.075,x),(.150,x),(.150,y),(.075,y)],-.045,-.006,G,m,.003))
    parts.append(prism('spare_bar',[(.052,-.006),(.052,-.090),(.057,-.0985),(.083,-.0985),(.088,-.090),(.088,-.006)],.088,.694,mat4(G@Vector((0,0,0)),X_,NS,NN),m,.004,2,35))   # grouser bar at the back
    for x in(.090,.180,.330,.480,.655): parts.append(prism('spare_rib',[(.012,-.006),(.012,-.030),(.040,-.052),(.120,-.052),(.150,-.030),(.150,-.006)],x,x+.007,mat4(G.translation,X_,NS,NN),m,.002))
    # inner end: boss with the retaining ring, on a neck off the body
    bx=pt+.0235;parts.append(lathe('spare_boss',[(.020,0),(.020,.0290),(.008,.0305),(-.026,.0310),(-.029,.0290),(-.029,.0185),(-.021,.0165),(-.021,0)],G@Vector((bx,-.030,.0300)),NS,m,28,30));parts.append(lathe('spare_pin',[(.003,0),(.003,.0125),(-.004,.0115),(-.0045,0)],G@Vector((bx,-.030,.008)),NS,M['toolsteel'],20,40))
    parts.append(prism('spare_neck',[(.118,.046),(.122,.040),(bx-.024,.030),(bx-.018,.020),(bx+.004,.020),(bx+.020,.046)],-.050,-.012,G,m,.004,2,35))
    # running-side horns: broad tongues, straight on the vehicle's right side, slanted on the left, rounded tip, cupped upwards, a big hole at the root (photos 01/04, 01/08)
    ac,HH=.1010,.1130
    def horn(sc):
        nu,nv=16,13;bm=bmesh.new();g=[[],[]]
        for f in(0,1):
            for i in range(nu+1):
                u=-1+2*i/nu;row=[]
                for j in range(nv+1):
                    t=1-(1-j/nv)**1.7;tt=t*.985;al=ac-.010-.0525*(1-tt**8)**.5;ar=ac-.010+(.0725-.014*tt)*(1-tt**4.5)**.5;hw=(ar-al)/2;k=abs(u)**3;h=-.004+(HH+.004)*(t*(1-.04*k*t))
                    a=(al+ar)/2+u*hw;cup=-(.0135*u*u+.0065*t**3)*min(1,t*2.2)*(.35+.65*hw/.0625)      # rim curls up
                    th=.0128-.0070*t;rim=1-.45*max(abs(u)**6,t**8);row.append(bm.verts.new(G@Vector((a,h,sc+cup+(th*rim if f else -th*rim)))))
                g[f].append(row)
        for i in range(nu):
            for j in range(nv):
                for f in(0,1): bm.faces.new((g[f][i][j],g[f][i+1][j],g[f][i+1][j+1],g[f][i][j+1]))
        ring=[(i,0) for i in range(nu)]+[(nu,j) for j in range(nv)]+[(i,nv) for i in range(nu,0,-1)]+[(0,j) for j in range(nv,0,-1)]
        for q_,(i,j) in enumerate(ring): m2,n2=ring[(q_+1)%len(ring)];bm.faces.new((g[0][i][j],g[0][m2][n2],g[1][m2][n2],g[1][i][j]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
        if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)      # recalc guesses wrong on this thin cupped shape
        o_=obj('spare_horn',bm,m);bevel(o_,.0022,2,40);sm(o_,45);return o_
    for sc in(.1440,.3705):
        h=horn(sc);k=G@Vector((ac+.001,.0325,sc));hole=lambda e,mt,q=1,n=20:prism('spare_bean',[(.0232*q*math.cos(t),.0245*q*math.sin(t)-.002*math.cos(2*t)) for t in(2*math.pi*i/n for i in range(n))],-e,e,mat4(k,X_,NS,NN) if 0 else mat4(k,X_,-NS,NN),mt,0)
        hc=hole(.04,None);cut(h,hc);parts.append(prism('spare_dark',[(.0246*math.cos(t),.0262*math.sin(t)) for t in(2*math.pi*i/20 for i in range(20))],-.0012,.0012,mat4(k+(G@Vector((0,0,1))-G@Vector((0,0,0)))*.0066,X_,-NS,NN),M['sparehole'],0))      # packed dirt in the hole
        ft=loft('spare_foot',[[G@Vector((ac+a*(1+f),hh,sc+b*(1+f*1.7))) for a,b in rrect(.133,.030,.012,3)] for f,hh in((.12,-.002),(.04,.0035),(-.03,.0095))],m,50);parts+=[h,ft]
    for q in parts:
        if q.name.startswith(('spare_face','spare_horn')): grid(q,.03);wobble(q,.0008,26,1)
        if q.name.startswith('spare_horn'):                                # the recalc inside grid() guesses wrong as well
            bm=bmesh.new();bm.from_mesh(q.data)
            if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces);bm.to_mesh(q.data)
            bm.free()
    for i in range(12):
        a0=.638-pt*i+.0004*math.sin(i*2.7);T=Matrix.Translation(X_*a0+NN*.0012*math.sin(i*1.9)+NS*.0016*math.sin(i*2.3+1));o+=dup(parts,T)
    for q in parts: bpy.data.objects.remove(q,do_unlink=True)
    # what they hang on (not visible in any photo): a flat rail at the back of the grousers, top and bottom
    for s_ in(.262,.665): o.append(boxo('spare_rail',mat4(G@Vector((0,-.070,s_)),X_,NN,NS),(1.44,.012,.050),M['rolled'],.002))
    for x in(-.62,.64): o+=hexbolt('spare_rb',G@Vector((x,-.064,.262)),NN,M['rolled'],.014)
    return o
def nose(M):
    o=[];m=M['cast'];B=S.SHACKLE_BOLT
    for s in(1,-1):
        C=lambda x,dF=0,dz=0:V(s*x,B[0]+dF,B[1]+dz)
        # U shackle: eyes on both sides of the tow plate, bow hanging straight down
        xi,xo=.8715,.9885;P=[C(xi,0,.0),C(xi,.001,-.050),C(xi+.001,.003,-.105),C(xi+.010,.004,-.150),C(xi+.030,.005,-.178),C(.930,.005,-.190),C(xo-.030,.005,-.178),C(xo-.010,.004,-.150),C(xo-.001,.003,-.105),C(xo,.001,-.050),C(xo,0,0)]
        o.append(tube('shackle',P,lambda t:.0165+.003*max(0,1-min(t,1-t)/.10)+.0015*math.sin(math.pi*t),m,24,.012))
        for x,k in((xi,1),(xo,-1)): o.append(lathe('shackle_eye',[(-.0175,0),(-.0175,.031),(-.0145,.0365),(-.006,.0395),(.006,.0395),(.0145,.0365),(.0175,.031),(.0175,0)],C(x),X_*s,m,40,40))
        o.append(tube('shackle_pin',[C(.838),C(1.022)],.0180,m,24,smooth=False));o.append(tube('shackle_bush',[C(.8885),C(.9715)],.0270,m,32,smooth=False))      # sleeve that fills the hole of the tow plate, hidden between the eyes
        h=lathe('shackle_nut',[(0,0),(0,.034),(.004,.0365),(.024,.0365),(.029,.031),(.029,0)],C(.8545),-X_*s,m,6,20);bevel(h,.002);o.append(h);o.append(lathe('shackle_ne',[(0,0),(0,.0165),(.006,.0160),(.008,.013),(.008,0)],C(.8265),-X_*s,m,24,40))
        h=lathe('shackle_nut',[(0,0),(0,.034),(.004,.0365),(.026,.0365),(.031,.031),(.031,0)],C(1.0055),X_*s,m,6,20);bevel(h,.002);o.append(h);o.append(lathe('shackle_ne',[(0,0),(0,.0205),(.006,.0205),(.008,.0185),(.013,.0165),(.015,.013),(.015,0)],C(1.0355),X_*s,m,28,30))
    # crossbar welded between the tow plates
    x0,x1=-.897,.897;prof=[(3.352,.803),(3.352,.903),(3.292,.903),(3.292,.893),(3.342,.893),(3.342,.813),(3.292,.813),(3.292,.803)]
    b=prism('crossbar',[(F,z) for F,z in prof],x0,x1,mat4(V(0,0,0),F_,X_,Z_),M['rolled'],.003,3);o.append(b)
    for x in(x0,x1): o.append(weld('bar%d'%(x>0),[V(x,3.353,.803),V(x,3.353,.903),V(x,3.295,.903)],.012,m,95))
    # folding step
    for x in(.549,.721): o.append(strip('step_leg',[V(x,3.357,.893),V(x,3.357,.803),V(x,3.340,.780),V(x,3.228,.672),V(x,3.288,.562)],.030,.008,X_,M['rolled'],None,.009));o.append(weld('step%d'%(x*100),[V(x-.016,3.358,.895),V(x+.016,3.358,.895)],.008,m,97))
    o.append(boxo('step_rung',mat4(V(.635,3.292,.558),X_,V(0,.80,-.60).normalized(),V(0,.60,.80).normalized()),(.211,.010,.030),M['rolled'],.002))
    return o
# ------------------------------------------------------------------ glacis
def glacis(M):
    o=[];st=M['rolled'];A=V(.533,2.867,1.4135);B=V(-.484,2.880,1.4660);o.append(wood('shovel_handle',A,B,.0190,M,11,M['wooddark']))
    N1=V(-.684,2.918,1.502);o.append(tube('shovel_socket',[B-X_*-.006,V(-.55,2.884,1.4715),V(-.62,2.896,1.481),V(-.675,2.912,1.498),V(-.715,2.912,1.504),V(-.755,2.908,1.492)],lambda t:.0215-.006*t,st,20,.01));o.append(lathe('shovel_ring',[(0,.018),(0,.0225),(.008,.0225),(.008,.018)],B+X_*.004,-X_,st,24,30,True));o+=rivet('shovel_riv',B-X_*.04+F_*.021,F_,st,.005)
    # blade: u across (rear .. front), v from the shoulders to the cutting edge; hangs from the raised neck down to the glacis, hollow side down
    n0=V(-.690,2.920,1.503);e0,e1=V(-.938,2.745,gz(2.745)+.004),V(-.948,3.000,gz(3.000)+.002);s0,s1=V(-.682,2.785,1.523),V(-.696,3.012,1.498)
    def blade(u,v):
        a=(u-.5)*2;q=min(1,max(0,v));e=e0.lerp(e1,u)+X_*(-.014*(1-a*a)+.030*abs(a)**8);b=s0.lerp(s1,.5+a*.5*(1-.10*(1-q)**3))-X_*(.048*abs(a)**4);k=q+.10*math.sin(math.pi*q);p=b.lerp(e,q);p.z=b.z+(e.z-b.z)*(q+.03*math.sin(math.pi*q)*(1 if q<.9 else 1))
        c=(1-a*a);p.z+=.017*c*(1-q)**.6*min(1,q*6+.35)+.007*math.exp(-(a/.16)**2)*max(0,1-q/.45);return p+Z_*.0009*noise.noise(p*20)
    o.append(sheet('shovel_blade',lambda u,v:blade(1-u,v),26,26,.0028,st));o.append(sheet('shovel_under',lambda u,v:blade(1-(.02+.96*u),.03+.95*v)-Z_*.0036,20,20,.0008,M['wooddark']));o.append(tube('shovel_roll',[blade(k/12,0) for k in range(1,12)],.0028,st,10,.01))
    for x in(.264,-.278):
        t=(.533-x)/(.533+.484);c=A.lerp(B,t);g=gz(-c.y);h=c.z-g;o.append(boxo('shovel_foot',mat4(Vector((c.x,c.y,g+.004)),X_,V(0,1,-.176).normalized(),V(0,.176,1).normalized()),(.036,.070,.010),st,.002));r=.0195
        P=[c+F_*(r+.024)-Z_*(h-.008),c+F_*(r+.004)-Z_*(h-.012)]+[c+(F_*math.cos(q)+Z_*math.sin(q))*(r+.0025) for q in(math.pi*k/12 for k in range(13))]+[c-F_*(r+.004)-Z_*(h-.012),c-F_*(r+.022)-Z_*(h-.008)];o.append(strip('shovel_clamp',P,.034,.0035,X_,st))
        o.append(boxo('shovel_ct',mat4(c+Z_*(r+.0055),X_,F_,Z_),(.028,.026,.010),st,.003));o.append(tube('shovel_cp',[c+F_*(r+.006)+Z_*.006-X_*.022,c+F_*(r+.006)+Z_*.006+X_*.022],.0038,M['steel'],10,smooth=False));o.append(prism('shovel_tog',[(-.012,-.010),(.012,-.010),(.010,.020),(-.010,.020)],0,.005,mat4(c+F_*(r+.005),X_,F_,Z_),st,.0015));o+=cotter('shovel_cot',c+F_*(r+.006)+Z_*.004+X_*.022,-Z_,M['steel'])
    a,b=V(.554,3.087,gz(3.087)),V(.765,3.108,gz(3.108));t=.0055;u=(b-a).normalized();z=Z_*.052;o.append(tube('grab',[a-Z_*.004,a+Z_*.036,a+Z_*.047+u*.003,a+z+u*.012,b+z-u*.012,b+Z_*.047-u*.003,b+Z_*.036,b-Z_*.004],t,st,14,.006,smooth=False))
    for k,p in enumerate((a,b)): o.append(boxo('grab_pad',mat4(p+Z_*.001,X_,V(0,1,-.176).normalized(),V(0,.176,1).normalized()),(.060,.020,.006),st,.002));o.append(weld('grab%d'%k,ringp(p+Z_*.004,X_,F_,.010,12),.008,M['cast'],100+k,True))
    return o
# ------------------------------------------------------------------ thin cable, left side
def sidecable(M):
    o=[];m=M['rolled'];x=1.586;r=.0052;dF=.152;W=lambda F,z,dx=0:V(x+dx,F+dF,z)
    m2=M['galv'];up=[W(-2.215,1.756),W(-2.10,1.7505),W(-1.926,1.7440),W(-1.50,1.7280),W(-1.012,1.7300),W(-.60,1.7210),W(-.100,1.7310),W(.35,1.7220),W(.817,1.7300),W(1.05,1.7210),W(1.30,1.7320),W(1.55,1.7650),W(1.728,1.7930),W(1.86,1.8040),W(1.98,1.8030),W(2.08,1.7800),W(2.126,1.7300)]
    dn=[W(2.126,1.7270),W(2.095,1.6840),W(2.00,1.6620),W(1.88,1.6720),W(1.728,1.7120),W(1.55,1.7120),W(1.30,1.6980),W(1.05,1.7030),W(.817,1.7175),W(.35,1.7060),W(-.100,1.7195),W(-.60,1.7050),W(-1.012,1.7185),W(-1.50,1.7160),W(-1.926,1.7320),W(-2.20,1.7480),W(-2.35,1.7100),W(-2.449,1.6340),W(-2.43,1.5880),W(-2.34,1.5620),W(-2.15,1.5560),W(-1.892,1.5930),W(-1.626,1.6420),W(-1.30,1.6400),W(-.771,1.6480),W(-.30,1.6400),W(.074,1.6590),W(.22,1.6930),W(.40,1.6900),W(.480,1.6560),W(.496,1.6340),W(.465,1.5820),W(.37,1.5530),W(.24,1.5700),W(.074,1.6430),W(-.30,1.6520),W(-.771,1.6600),W(-1.20,1.6640),W(-1.626,1.6560),W(-1.892,1.6050),W(-2.180,1.4840)]
    o+=rope('sidecable',up+dn[1:],r,m2,.052,.0100,6,5)
    def frm(F,z): return mat4(V(1.570,F+dF,z),F_,X_,Z_)
    for F,z in((.817,1.728),(-.100,1.739),(-1.012,1.738),(-.771,1.665)):            # plain strap brackets
        T=frm(F,z);o.append(boxo('sc_br',T@Matrix.Translation((0,.0035,0)),(.024,.009,.046),m,.002));o.append(strip('sc_br',[T@Vector((0,a,b)) for a,b in((.004,.021),(.024,.021),(.026,.018),(.026,-.017),(.024,-.021),(.006,-.021))],.024,.004,F_,m,None,.004));o.append(weld('scb%d'%(F*100),[T@Vector((a,.001,b)) for a,b in rrect(.026,.048,.003,1)],.006,m,int(abs(F)*50),True))
    for F,z in((1.728,1.728),(-1.946,1.742),(.074,1.659),(-1.626,1.660),(-1.892,1.607)):   # hinged clamps with a wing nut on top
        T=frm(F,z);o.append(boxo('sc_cl',T@Matrix.Translation((0,.0045,0)),(.028,.011,.086),m,.002));o.append(prism('sc_cl',[(-.013,-.040),(.013,-.040),(.013,.030),(.007,.038),(.004,.030),(-.004,.030),(-.007,.038),(-.013,.030)],.0225,.0285,T,m,.0015))
        o.append(tube('sc_h',[T@Vector((-.016,.017,-.038)),T@Vector((.016,.017,-.038))],.0045,m,10,smooth=False));o.append(boxo('sc_hl',T@Matrix.Translation((0,.014,-.036)),(.010,.022,.014),m,.0015));o.append(tube('sc_st',[T@Vector((0,.006,.036)),T@Vector((0,.044,.036))],.0036,m,10,smooth=False));o+=wingnut('sc_w',T@Vector((0,.0285,.036)),X_,F_*.5+Z_,m,.95);o.append(boxo('sc_post',T@Matrix.Translation((0,.013,.034)),(.012,.022,.012),m,.0015))
    for F,z in((2.130,1.727),(.500,1.634),(-2.453,1.634)):                               # end posts: bent hook plates
        q=1 if F>0 else -1;T=frm(F,z);o.append(boxo('sc_post',T@Matrix.Translation((.010*q,.004,0)),(.044,.010,.040),m,.002));o.append(strip('sc_hook',[T@Vector((.022*q,.006,0)),T@Vector((.014*q,.026,0)),T@Vector((-.010*q,.030,0)),T@Vector((-.014*q,.026,0)),T@Vector((-.014*q,.018,0))],.034,.0045,Z_,m,None,.006));o.append(weld('scp%d'%(F*10),[T@Vector((.010*q+a,.001,b)) for a,b in rrect(.046,.042,.003,1)],.007,m,int(abs(F)*30),True))
    for (F,z),d in(((-2.261,1.759),(-1,-.035)),((-2.226,1.459),(-1,-.44))):                 # eyes with thimbles on pinned U plates
        u=(F_*d[0]+Z_*d[1]).normalized();w=u.cross(X_);C=V(x+.002,F+dF,z);Q=[C-u*.052]+[C+u*(.004+.034*math.cos(t))+w*.027*math.sin(t) for t in(math.radians(a) for a in range(150,-151,-30))]+[C-u*.052]
        P=[C-u*.052]+[C+u*(.006+.036*math.cos(t))+w*.0285*math.sin(t) for t in(math.radians(a) for a in range(125,-126,-25))];o.append(tube('sc_thim',P,.0064,M['galvring'],14,.005,True))         # forged galvanised eye, dark crimped sleeve (photo 137)
        o.append(lathe('sc_slv',[(-.112,0),(-.112,.0078),(-.108,.0088),(-.054,.0088),(-.050,.0080),(-.050,0)],C,u,M['gunblue'],18,30))
        T=frm(F-.055,z-.006);o.append(boxo('sc_pl',T@Matrix.Translation((0,.004,0)),(.120,.010,.036),m,.002));o.append(boxo('sc_pl',T@Matrix.Translation((-.034,.0035,-.022)),(.034,.0095,.050),m,.002));o.append(boxo('sc_pl',T@Matrix.Translation((.010,.030,0)),(.095,.0045,.034),m,.0015));o.append(boxo('sc_pl',T@Matrix.Translation((-.040,.017,0)),(.0045,.028,.034),m,.001));o.append(lathe('sc_pin',[(-.004,0),(-.004,.0068),(.036,.0068),(.038,.0095),(.043,.0088),(.043,0)],T@Vector((.052,0,.004)),X_,m,18,30));o+=cotter('sc_cot',T@Vector((.052,.041,-.002)),-Z_,M['steel'],.03);o.append(weld('scpl%d'%(z*100),[T@Vector((a,.001,b)) for a,b in rrect(.124,.040,.003,1)],.007,m,int(z*30),True))
    return o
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
    import mats2
    C_=lambda n,*a,**k: n in M or M.__setitem__(n,mats2.coat(n,*a,**k))
    C_('galv','8b8a85','777671',cast=0,wear=.6,primer='7b7870',bare='b6b5b0',dust=.12,dirt=.75,dirtc='3b372f',rough=(.40,.55),metal=.45)   # galvanised wire
    M['sparehole']=mats2.flat('sparehole','0a0a0b',.9)
    C_('spareblue','464a51','565a61',cast=.8,wear=2.6,primer='77756f',bare='bdb9b1',dust=.32,dustc='85868a',dirt=.6,dirtc='1d1d1f',rough=(.42,.6),metal=.2,spot=.45)     # bare forged links, blue-black, bright on the edges
    C_('gunblue','2a2e34','353a41',cast=.03,wear=1.3,primer='3b3e43',bare='83868a',dust=.10,dirt=.4,dirtc='141518',rough=(.30,.46),metal=.6)
    C_('galvring','a3a5a4','8f9190',cast=.15,wear=.8,primer='85847f',bare='c0c0bd',dust=.08,dirt=.6,dirtc='3b3a36',rough=(.35,.5),metal=.4);C_('forged','36302e','423a36',cast=.5,wear=1.2,primer='4a3c34',bare='7d7873',dust=.15,rough=(.5,.65),metal=.4);C_('wornclamp','8d7a55','75684b',cast=.1,wear=2.0,primer='5a4a3a',bare='8f8b84',dust=.3,rough=(.42,.6),metal=.15,spot=.8)
    if 'wooddark' not in M: M['wooddark']=mats2.coat('wooddark','5a4037','473029',cast=0,wear=.7,primer='7d6250',bare='8f7560',dust=.3,rough=(.6,.78),grain=1.6)   # old stained jack block and handles
    fv,mv=visor(M);fm,mm,bc=hull_mg(M);ld,h1=lid(M,1);lr,h2=lid(M,-1);G=fv+fm+h1+h2
    for f in(ventilator,lamp_and_mines,jackblock,rooftools,rods,towcables,mudguards,skirts,sparetrack,nose,glacis,sidecable): G+=f(M)
    a,rod=antenna(M);G+=a;return dict(hull_fit=G,lid_driver=ld,lid_radio=lr,visor=mv,hull_mg=mm,antenna_rod=rod)
def layout(): return dict(antenna_rod=[Matrix()])        # own group: fold it back (-90 deg) or hide it while the turret is trained over the right rear
_b=(S.MG_BALL_X+.0235,pF(S.MG_BALL_Z-.008)-.088*c9,S.MG_BALL_Z-.008*c9-.088*s9)
PIVOTS=dict(lid_driver=((S.HATCH_X+.292,S.HATCH_F,R+.020),(0,-1,0)),lid_radio=((-S.HATCH_X-.292,S.HATCH_F,R+.020),(0,1,0)),
 visor=((.5075,pF(1.731)+.016*c9,1.731+.016*s9),(1,0,0)),hull_mg=(_b,(1,0,0)),antenna_rod=((S.ANTENNA_FOOT[0],S.ANTENNA_FOOT[1],R+.122),(1,0,0)))
