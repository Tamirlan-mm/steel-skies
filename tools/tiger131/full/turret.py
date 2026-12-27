"""Turret of 131, outside, gun, lids, rear bin, and the ivory skins of wall and roof.  build(M) -> groups turret turret_inner mantlet barrel cupola_lid loader_lid escape_lid bin
Castings and the bent wall come ready made from full/turret_npz (generator full/turret_sdf.py).  Turret items are thought in (x, v, z): v = ahead of the turret axis, F = .282+v."""
from lib import *
import spec as S,turret_paint as TP
DBG=0;TF=S.TURRET_F;GZ=S.GUN_Z;ZR=S.TURRET_ROOF_Z;pi=math.pi
P=lambda x,v,z:V(x,TF+v,z)
D3=lambda x,v,z:Vector((x,-v,z))                       # direction
R_,AL,AR=1.160,math.radians(14.5),math.radians(20);VF=1.350
LL=(VF-R_*math.sin(AL))/math.cos(AL);LA=R_*(pi+AL+AR);ST=LL+LA+(VF-R_*math.sin(AR))/math.cos(AR)
sL=lambda v:(VF-v)/math.cos(AL)
sR=lambda v:ST-(VF-v)/math.cos(AR)
sA=lambda deg:LL+R_*(AL-math.radians(deg))             # deg 0 = left, -90 rear, -180 right
def path(s):
    ph=AL-min(max(s-LL,0),LA)/R_;x,v=R_*math.cos(ph),R_*math.sin(ph);l=max(LL-s,0);r=max(s-LL-LA,0);return x-l*math.sin(AL)+r*math.sin(AR),v+l*math.cos(AL)+r*math.cos(AR),math.cos(ph),math.sin(ph)
def wp(s,z,d=0): x,v,a,b=path(s);return P(x+a*d,v+b*d,z)
def wn(s): x,v,a,b=path(s);return D3(a,b,0)
def wf(s,z,d=0): return frame(wp(s,z,d),wn(s))         # local X along the wall, Y outward, Z up
zroof=lambda v:ZR-max(v-.325,0)*math.tan(math.radians(9))
def rp(x,q,d=0):                                       # q runs along the roof plate, bent at .325
    g=math.radians(9);f=max(q-.325,0);return P(x,min(q,.325)+f*math.cos(g)+(d*math.sin(g) if f else 0),ZR-f*math.sin(g)+(d*math.cos(g) if f else d))
def cast(name,mat,lo=None):
    d=np.load(f'full/turret_npz/{name}.npz');v=d['v'];f=d['f'];me=bpy.data.meshes.new(name);n=len(f);me.vertices.add(len(v));me.vertices.foreach_set('co',np.stack([v[:,0],-v[:,1],v[:,2]],1).astype(np.float32).ravel())
    me.loops.add(3*n);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,3*n,3));me.polygons.foreach_set('loop_total',np.full(n,3));me.update();me.validate();o=link(bpy.data.objects.new(name,me),mat)
    bm=bmesh.new();bm.from_mesh(me)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    bm.to_mesh(me);bm.free();sm(o,48);return o
def cyl(name,p,ax,r,h,mat,seg=24,b=.0012): return lathe(name,[(0,0),(0,r),(h-b,r),(h,r-b),(h,0)],Vector(p),ax,mat,seg,35)
def rrect(w,h,r,n=8,cx=0,cy=0):
    q=[]
    for sx,sy,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)): q+=[(cx+sx*(w/2-r)+r*math.cos(math.radians(a0+90*k/n)),cy+sy*(h/2-r)+r*math.sin(math.radians(a0+90*k/n))) for k in range(n+1)]
    return q
def bent(name,pts,w,t,mat,side,bev=.0015,r=.02,seg=5):
    """flat bar t thick and w wide folded along pts (polyline, V space); side = width direction; the folds get radius r"""
    pts=[Vector(p) for p in pts];s=Vector(side).normalized();Q=[pts[0]]
    for a,b,c in zip(pts,pts[1:],pts[2:]):
        u,v=(a-b).normalized(),(c-b).normalized();k=min(r/max(1e-6,math.tan(u.angle(v)/2)),(a-b).length*.45,(c-b).length*.45)
        for i in range(seg+1): f=i/seg;Q.append((b+u*k).lerp(b,f).lerp(b.lerp(b+v*k,f),f))
    Q.append(pts[-1]);bm=bmesh.new();R=[]
    for i,p in enumerate(Q):
        d=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized();s1=(s-d*s.dot(d)).normalized();n=d.cross(s1);R.append([bm.verts.new(p+s1*a*w/2+n*b*t/2) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
    for A,B in zip(R,R[1:]):
        for k in range(4): bm.faces.new((A[k],A[(k+1)%4],B[(k+1)%4],B[k]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,2,40)
    sm(o,35);return o
def paint_in(o,mat,test):
    """second material on the faces whose centre (x,F,z) and normal pass the test"""
    o.data.materials.append(mat);n=len(o.data.polygons);c=np.zeros(n*3,np.float32);o.data.polygons.foreach_get('center',c);c=c.reshape(-1,3);k=np.zeros(n*3,np.float32);o.data.polygons.foreach_get('normal',k);k=k.reshape(-1,3)
    i=np.zeros(n,np.int32);o.data.polygons.foreach_get('material_index',i);i[test(c[:,0],-c[:,1],c[:,2],k[:,0],-k[:,1],k[:,2])]=len(o.data.materials)-1;o.data.polygons.foreach_set('material_index',i);o.data.update();return o
def pan(name,rr,prof,M_,mat,ang=50):
    """pressed dish: rr(inset) -> outline, prof [(inset,height)], closed at both ends"""
    bm=bmesh.new();L_=[[bm.verts.new(M_@Vector((a,h,b))) for a,b in rr(i)] for i,h in prof];k=len(L_[0])
    for A_,B_ in zip(L_,L_[1:]): [bm.faces.new((A_[j],A_[(j+1)%k],B_[(j+1)%k],B_[j])) for j in range(k)]
    bm.faces.new(L_[0]);bm.faces.new(L_[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,ang)
def mani(o,cut):
    n=len(o.data.polygons);faceout(cut);m=o.modifiers.new('x','BOOLEAN');m.object=cut;m.operation='DIFFERENCE';m.solver='MANIFOLD';apply(o,m);bpy.data.objects.remove(cut,do_unlink=True)
    if len(o.data.polygons)<n*.9: print('PROBLEM boolean',o.name,n,len(o.data.polygons))
_weld=weld
def weld(name,pts,w,mat,seed=0,closed=False,step=None,curve=False):
    o=_weld(name,pts,w,mat,seed,closed,step or max(.0022,w*.17),curve);me=o.data;n=len(me.vertices)//10
    if n<3: return o
    bm=bmesh.new();bm.from_mesh(me);V_=list(bm.verts)
    if closed: [bm.faces.new((V_[10*(n-1)+k],V_[10*(n-1)+(k+1)%10],V_[(k+1)%10],V_[k])) for k in range(10)]      # the ring closes on itself
    else:
        for a,b in((0,1),(n-1,n-2)):
            R0=[V_[10*a+k] for k in range(10)];c=sum((v.co for v in R0),Vector())/10;d=c-sum((V_[10*b+k].co for k in range(10)),Vector())/10;d=d.normalized() if d.length>1e-9 else Vector();L=min(.010,w*.75);A=R0
            for t,q in((.30,.93),(.62,.70),(.88,.38)):
                B=[bm.verts.new(c+d*L*t+(v.co-c)*q) for v in R0];[bm.faces.new((A[k],A[(k+1)%10],B[(k+1)%10],B[k])) for k in range(10)];A=B
            e=bm.verts.new(c+d*L);[bm.faces.new((A[k],A[(k+1)%10],e)) for k in range(10)]
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();sm(o,180);return o
def buckle(o,amp,scale,seed,d):
    """like wobble(), but both faces of a thin sheet move the same way (wobble() can push them through each other)"""
    d=Vector(d).normalized()
    for v in o.data.vertices: q=v.co-d*v.co.dot(d);v.co+=d*amp*noise.noise(q*scale+Vector((seed,seed*.7,0)))
    o.data.update();return o
def faceout(o):
    bm=bmesh.new();bm.from_mesh(o.data)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces);bm.to_mesh(o.data)
    bm.free();return o
def hexcone(name,p,ax,af,h0,h1,mat,rot=0,n=36):
    """bolt head: short hexagon that runs out into a six-sided point"""
    p=Vector(p);a=Vector(ax).normalized();u=a.orthogonal().normalized();w=a.cross(u);bm=bmesh.new();L=[]
    for z,f,k in((-.004,1,1),(h0*.86,1,1),(h0,.985,1),(h0+(h1-h0)*.10,.935,1),(h0+(h1-h0)*.35,.70,.9),(h0+(h1-h0)*.65,.40,.7),(h0+(h1-h0)*.88,.17,.4),(h0+(h1-h0)*.97,.07,0),(h1,.022,0)):
        L.append([bm.verts.new(p+a*z+(u*math.cos(t+rot)+w*math.sin(t+rot))*f*(k*min((af/2)/math.cos((t+pi/6)%(pi/3)-pi/6),af*.562)+(1-k)*af*.5)) for t in(2*pi*i/n for i in range(n))])
    for A,B in zip(L,L[1:]): [bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i])) for i in range(n)]
    bm.faces.new(L[0]);bm.faces.new(L[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,24)
def scales(name,mat,seed=5):
    """the fillet weld round the sleeve root: crescent scales of uneven length, width and height, laid in five runs (01/12)"""
    rg=np.random.default_rng(seed);C_=2*pi*.186;S_=[];x=0
    while x<C_: S_.append(x);x+=.0088*rg.uniform(.62,1.42)
    S_=np.array(S_+[C_]);am=rg.uniform(.55,1.45,len(S_))*.0021;wi=rg.uniform(.78,1.25,len(S_));sl=rg.normal(0,.0035,len(S_));stops=np.array([.09,.31,.47,.70,.88])*C_;m=640;q=13;bm=bmesh.new();G=[];smo=lambda A:(A+np.roll(A,1)+np.roll(A,-1))/3
    wi=smo(wi)
    for i in range(m):
        s0=C_*i/m;ang=2*pi*i/m;wb=1+.13*math.sin(ang*5+1)+.09*math.sin(ang*11);ring=[]
        for j in range(q):
            t=j/(q-1);c=2*t-1;r_,v_=.1745+.0206*wb*(1-t),1.5315+.0275*wb*t;l=(s0+.0050*(c*c)+sl[min(len(sl)-1,int(np.searchsorted(S_,s0,'right')-1))]*c)%C_;k=min(int(np.searchsorted(S_,l,'right')-1),len(S_)-2);f=(l-S_[k])/(S_[k+1]-S_[k])
            pr=(1-f)**.7*min(1,f/.10);e=max(0,1-abs(c/wi[k])**5);near=np.abs((s0-stops+C_/2)%C_-C_/2).min();blob=math.exp(-(near/.008)**2);h=.0004+e*(am[k]*pr+.0012)-(.0030 if 0 else .0016)*blob*(1 if (s0*97)%2<1 else -.4)-(1-e)*.0016+noise.noise(Vector((s0*160,t*4,seed)))*.0005
            r2,v2=r_+.8*h,v_+.6*h;ring.append(bm.verts.new(P(r2*math.cos(ang),v2,GZ+r2*math.sin(ang))))
        for r2,v2 in((.170,1.553),(.170,1.528),(.190,1.526)): ring.append(bm.verts.new(P(r2*math.cos(ang),v2,GZ+r2*math.sin(ang))))
        G.append(ring)
    k=len(G[0]);[bm.faces.new((G[i][j],G[i][(j+1)%k],G[(i+1)%m][(j+1)%k],G[(i+1)%m][j])) for i in range(m) for j in range(k)]
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return faceout(obj(name,bm,mat,40))
# ------------------------------------------------------------------------------------------------ numbers as thin paint laid on a finished surface
def digits(h=.264,step=.0042,seed=1,w=.0170):
    """'131' as a thin solid: returns vertices (a across, b up from the foot, t 0/1) and faces"""
    from skimage.measure import marching_cubes
    a=np.arange(-.01,.40,step);b=np.arange(-.01,h+.01,step);A,B=np.meshgrid(a,b,indexing='ij');e_=w-.017
    box=lambda x0,x1,y0,y1:np.maximum(np.maximum(x0-A,A-x1),np.maximum(y0-B,B-y1))
    def one(x):   # x = left end of the flag
        st=box(x+.036-e_,x+.070+e_,0,h);fl=np.maximum(np.maximum((B-h),((A-(x+.0))*-.86-(B-(h-.100))*-.51*0)),np.maximum(-((B-(h-.082))*.62-(A-x)*.78*0)-.0,((B-(h-.072))-(A-x)*1.75)*.50));fl=np.maximum(fl,((h-.108)-B+(A-x)*1.20)*.64);fl=np.maximum(fl,np.maximum(x-A,A-(x+.05)));return np.minimum(st,fl)
    def arc(cx,cy,r,a0,a1):
        t=np.degrees(np.arctan2(B-cy,A-cx));m=((t-a0)%360)<=((a1-a0)%360);rr=np.abs(np.hypot(A-cx,B-cy)-r)-w
        e=[np.hypot(A-cx-r*math.cos(math.radians(q)),B-cy-r*math.sin(math.radians(q))) for q in(a0,a1)];cut=np.minimum(*[np.maximum(rr,np.where(m,-1,q)) for q in e]);return np.where(m,rr,np.maximum(rr,np.minimum(*e)))
    cx=.196;three=np.minimum(arc(cx-.002,h-.017-.0505,.0505,-68,172),arc(cx,.017+.056,.056,196,75));three=np.minimum(three,np.maximum(np.maximum(cx-.022-A,A-(cx+.028)),np.abs(B-.1335-(A-cx)*.05)-.0125-e_*.7))
    f=np.minimum(np.minimum(one(0),three),one(.315));rng=np.random.default_rng(seed);from scipy.ndimage import gaussian_filter as G
    n1,n2=G(rng.standard_normal(f.shape),.9),G(rng.standard_normal(f.shape),2.6);n1/=n1.std();n2/=n2.std();f=f+n1*.0003+n2*.00025;n3=G(rng.standard_normal(f.shape),5.);n3/=n3.std();f=np.maximum(f,(n1*.45+n2*.70+n3*.45-1.95)*.004)      # wavering edge, a few flaked spots (01/08 shows the number nearly whole)
    vol=np.stack([np.maximum(f,.001)]+[f]*2+[np.maximum(f,.001)],2);v,fa,_,_=marching_cubes(vol,0,spacing=(step,step,1));v[:,0]+=a[0];v[:,1]+=b[0];return v,fa
def lay(name,vf,fn,mat,tree=None,up=.0005,out=None):
    """drop the digits on a surface: fn(a,b) -> (start point outside, direction inwards)"""
    v,f=vf;bm=bmesh.new();vs=[];c={}
    for a,b,t in v:
        k=(round(a,4),round(b,4))
        if k not in c:
            p,d=fn(a,b);h=tree.ray_cast(p,d,.3) if tree else (p,None,0,0);c[k]=((h[0] if h[0] is not None else p),d)
        q,d=c[k];vs.append(bm.verts.new(q-d*(up if t>1.5 else -.0012)))
    for t in f:
        try: bm.faces.new([vs[i] for i in t])
        except ValueError: pass
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat,60);o['lo']=0;return o
# ------------------------------------------------------------------------------------------------ shell
def olive(M):
    """clean outside olive on the throats of cupola and loader's hatch: photos 03/05 and 03/18 show it without a chip"""
    if 'hatcholive' not in M: import mats2;M['hatcholive']=mats2.coat('hatcholive','7c7149','746a45',cast=.04,wear=.3,dust=.12,dirt=.4,rough=(.34,.46))
    return M['hatcholive']
def shell(M):
    C,R=M['cast'],M['rolled'];out=[cast('wall',R),cast('roof',R),cast('bars',C)];wall=out[0]
    # crew side of the front beams: rear faces and the reveal of the gun opening
    paint_in(out[2],M['ivory'],lambda x,F,z,a,b,c_:(z>1.950)&(z<2.525)&(F<1.412)&((b<-.25)|((c_<-.25)&(z>2.30))|((c_>.25)&(z<2.10))))
    paint_in(out[1],M['ivory'],lambda x,F,z,a,b,c_:(z<ZR-.003)&(np.abs(x-S.LOADER_HATCH[0])<.262)&(np.abs(F-TF-S.LOADER_HATCH[1])<.187)&(np.abs(c_)<.6))      # reveal of the loader's hatch in the roof plate
    paint_in(wall,M['dark'],lambda x,F,z,a,b,c_:((z<np.interp(F-TF,[.600,.622,.77,.9],[1.8368,1.910,1.934,1.937])+.012)&(c_<-.80))|((z<1.862)&(a*x+b*(F-TF)<-.3)))      # grease and dirt under the lower edge
    paint_in(out[1],M['ivory'],lambda x,F,z,a,b,c_:(z<ZR-.004)&(np.hypot(x-S.CUPOLA_X,F-TF-S.CUPOLA_V)<.50)&(np.abs(c_)<.5))      # reveal of the cupola hole
    # seam between roof plate and wall: four different hands, two gaps ground flush
    pts=[]
    for s in np.arange(sL(1.09),sR(1.09),.02): x,v,a,b=path(s);pts.append((s,P(x-a*.0400,v-b*.0400,zroof(v-b*.04)-.0016)))
    cuts=[0,.13,.24,.41,.55,.63,.80,.93,1.0];wd=[.0125,.0095,.0140,.0110,.0150,.0100,.0135,.0115]
    for i,(a,b) in enumerate(zip(cuts,cuts[1:])): out.append(weld('roof%d'%i,[p-Vector((0,0,.0022 if i in(1,5) else 0)) for _,p in pts[int(a*len(pts)):int(b*len(pts))+1]],wd[i],R,20+i))
    out+=[weld('roof_f%d'%i,[P(a,1.0985,zroof(1.0985)-q),P(b,1.0985,zroof(1.0985)-q)],w,R,31+i) for i,(a,b,w,q) in enumerate(((-.756,-.41,.0125,.0040),(-.41,.13,.0110,.0044),(.13,.55,.0130,.0036),(.55,.872,.0120,.0044)))]
    for s,x in((sL,1),(sR,-1)):                       # cheek tops against the bar ends
        out.append(weld('bar%d'%x,[wp(s(1.100),zroof(1.10)-.001,-.006),wp(s(1.100),zroof(1.10)-.001,-.045)],.012,C,33+x));out.append(weld('barf%d'%x,[wp(s(1.222),zroof(1.222)-.0065,-.007)+D3(0,-.004,0),wp(s(1.222),zroof(1.222)-.0060,-.05)+D3(0,-.004,0)],.012,C,36+x))
    # plate that closes the raised underside ahead of the ring
    n=40;arc=[(.955*math.cos(t),.955*math.sin(t)) for t in(math.radians(40+100*k/n) for k in range(n+1))];pl=arc+[(-.755,.72),(-.755,1.148),(.845,1.148),(.845,.72)]
    out.append(slab('chin',[P(x,v,1.9515) for x,v in pl],.012,M['dark'],.001))
    # the slits are open right through; the glass blocks belong to turret_in (visionport, visblock).  Black frame in the bore of the side slits
    for s in(sL(.592),sR(.458)): q=boxo('vblk',wf(s,2.2985,-.0605),(.162,.030,.090),M['black'],0);boolean(q,boxo('c',wf(s,2.2985,-.0605),(.146,.1,.066),None,0));bevel(q,.0015,2);sm(q,30);out.append(q)
    # four small studs above the numbers
    for s,z in((sA(0)-.268,2.398),(sA(0)+.067,2.394),(sA(-180)+.185,2.354),(sA(-180)-.190,2.355)):
        n=wn(s);p=wp(s,z,-.002);tilt=(n+Vector((0,0,.10))).normalized();out.append(lathe('stud',[(0,0),(0,.0050),(.022,.0046),(.023,.0082),(.0265,.0086),(.030,.0060),(.0305,0)],p,tilt,C,14,30));out.append(weld('stud',ringpts(wp(s,z,.0005),n,.0062,10),.0055,C,3,True))
    # lifting stub at the rear, in the notch of the bin
    s=sA(-90);n=wn(s);out.append(lathe('lift',[(-.006,0),(-.006,.056),(.010,.054),(.013,.036),(.018,.0275),(.046,.0260),(.058,.0300),(.0605,.0365),(.0625,.0385),(.0790,.0385),(.0815,.0360),(.082,0)],wp(s,2.505),n,C,40,32));out.append(weld('lift',ringpts(wp(s,2.505,.001),n,.057,40),.015,C,4,True))
    # pistol port: round plate, six pointed heads, sunk oval, slot
    s=sA(-45);n=wn(s);F_=wf(s,2.229);pr=[(-.060,0),(-.060,.106),(-.013,.106),(-.013,.1760),(.0245,.1760),(.0278,.1735),(.0285,.1705),(.0285,0)];q=lathe('port',pr,wp(s,2.229),n,C,96,28)
    a_,b_=rrect(.082,.122,.040,10,-.002),rrect(.116,.156,.057,10,-.002);bm=bmesh.new();k=len(a_);A_,B_=[[bm.verts.new(F_@Vector((x,y_,z_))) for x,z_ in r_] for r_,y_ in((a_,-.012),(b_,.0345))];bm.faces.new(A_);bm.faces.new(B_);[bm.faces.new((A_[i],A_[(i+1)%k],B_[(i+1)%k],B_[i])) for i in range(k)];bmesh.ops.recalc_face_normals(bm,faces=bm.faces);boolean(q,obj('c',bm));boolean(q,prism('c',rrect(.046,.094,.0225,8,-.002),-.10,.03,F_,None));bevel(q,.0016,2,40);sm(q,34);out.append(q)
    out.append(boxo('portplug',F_@Matrix.Translation((0,-.070,0)),(.12,.03,.16),M['black'],.003))
    for k in range(6): p=F_@Vector((.151*math.cos(pi/3*k),.027,.151*math.sin(pi/3*k)));out.append(lathe('pbolt',[(0,0),(0,.0232),(.0030,.0232),(.0046,.0216),(.0135,.0128),(.0225,.0040),(.0236,0)],p,n,C,28,40));out.append(cyl('pboltw',p+n*.0005,n,.0245,.0020,C,28,.0006))
    return out,rays(out)
def smoke(M):
    out=[];C,R=M['cast'],M['rolled'];Mz=((-1.211,.832,2.483),(-1.149,.817,2.565),(-1.070,.813,2.640));ax0=(-.43,.65,.625)
    for sg,dx,dv,dz in((-1,0,0,0),(1,.060,.020,-.012)):
        X=lambda x,v,z:P(sg*(abs(x)+dx),v+dv,z+dz);N=lambda x,v,z:D3(-sg*x if x<0 else sg*x,v,z).normalized()
        d=D3(sg*.43,ax0[1],ax0[2]).normalized();fw=D3(0,1,0)
        up,lo=X(-.961,.812,2.5735),X(-1.063,.812,2.3300);wx=lambda z,v:(.8980+.2586*0 if 0 else 0)
        s0=(sL if sg>0 else sR)(.812+dv);wx_=path(s0);legz=2.3205+dz;foot=P(wx_[0]-sg*.004,.812+dv,legz);v0=.812+dv
        roof_end=P(sg*(abs(-.961)+dx-.150),v0,zroof(v0)+.0085);up=P(sg*(.961+dx),v0,zroof(v0)+.0085+.012)
        st=bent('smoke_strip',[roof_end,up-D3(0,0,.004),lo,foot],.098,.0145,R,fw,.0022,.018);out.append(st)
        t=(lo-up).normalized();nn=t.cross(fw).normalized();nn=nn if nn.x*sg>0 else -nn;Fm=frame((up+lo)/2+nn*.0062,nn,-t);L_=(lo-up).length
        # carrier plate bolted on the strip, runs back behind the tubes
        sx=1 if (Fm.to_3x3()@Vector((1,0,0))).dot(fw)>0 else -1;poly=[(sx*a,b) for a,b in(((.050,L_/2-.046),(-.022,L_/2+.026),(-.034,L_/2+.022),(-.047,L_/2-.010),(-.122,-.004),(-.122,-L_/2+.040),(-.094,-L_/2-.014),(.010,-L_/2-.026),(.050,-L_/2+.012)) if sg<0 else ((.050,L_/2-.046),(-.022,L_/2+.026),(-.034,L_/2+.022),(-.152,.085),(-.152,-.010),(-.122,-L_/2+.040),(-.094,-L_/2-.014),(.010,-L_/2-.026),(.050,-L_/2+.012)))]
        pl=prism('smoke_plate',poly,0,.0075,Fm,R,.0014);out.append(pl)
        for a_,b in((.012,-.108),(-.004,.062)):
            p=Fm@Vector((sx*a_,.0075,b));out+=hexbolt('smoke_b',p,nn,C,.013,True,None,b*9);out.append(lathe('smoke_n',[(0,0),(0,.0125),(.010,.0125),(.0112,.011),(.0112,0)],p-nn*.0208,-nn,C,6,20))
        # three discharger cups
        for i,m in enumerate(Mz):
            p=X(*m)
            if sg>0: p,d=((P(1.284,.873,2.469),D3(.483,.647,.590)),(P(1.221,.857,2.560),D3(.257,.756,.603)),(P(1.214,.770,2.652),D3(.523,.454,.721)))[i];d=d.normalized()
            o=lathe('cup%d'%i,[(-.182,0),(-.182,.0430),(-.178,.0470),(-.172,.0486),(-.012,.0486),(0,.0483),(.0006,.0463),(-.002,.0446),(-.160,.0446),(-.160,0)],p,d,R,56,32);side=d.cross(Vector((0,0,1))).normalized();oth=d.cross(side).normalized();rr=np.random.default_rng(10*i+sg+3)
            # two notches at the mouth, opposite each other, with round ends: inboard and outboard
            e0=D3(-sg*.87,.14,.455)+side*rr.uniform(-.10,.10);e0=(e0-d*e0.dot(d)).normalized();e1=D3(sg*.74,.14,-.655)+side*rr.uniform(-.12,.12);e1=(e1-d*e1.dot(d)).normalized()
            for e,w,h_ in((e0,rr.uniform(.0145,.0175),rr.uniform(.016,.021)),(e1,rr.uniform(.0095,.0125),rr.uniform(.011,.015))):
                boolean(o,prism('c',[(-w*.62,.010),(-w*.50,-h_+w*.5)]+[(-w*.5*math.cos(u_),-h_+w*.5-w*.5*math.sin(u_)) for u_ in(.5,1.05,1.57,2.09,2.64)]+[(w*.50,-h_+w*.5),(w*.62,.010)],.034,.062,frame(p,e,d),None,0,2,0))
            sm(o,32);out.append(o);b=p-d*.182
            out.append(lathe('cupend',[(-.0065,0),(-.0065,.0180),(-.0055,.0190),(.002,.0190)],b,d,M['black'],20))
            out.append(boxo('cupbar',frame(b-d*.004,d,oth),(.074,.007,.012),C,.0012));out+=[cyl('cuprv',b+e*.030-d*.007,-d,.0055,.005,C,12,.001) for e in(side,-side)]
            # each cup sits on one short web, out of sight between the cup and the carrier plate
            q=p-d*.150;h_=(q-Fm.translation).dot(nn)-.0075;foot_=q-nn*(h_+.002);e=foot_-q;c0=q+e.normalized()*.0450
            if (foot_-c0).dot(e)>0: out.append(boxo('cuprib',frame((c0+foot_)/2,d,e),(.020,.006,(foot_-c0).length),R,.0008))
            # firing leads of the two lower cups: straight thin wires from the cup foot to the plate
            if i<2:
                q=Fm@Vector((sx*(-.010+.006*i),.0085,-.092+.112*i));out.append(tube('fuse_wire',[b-d*.004,b-d*.010+(q-b)*.12,b-d*.006+(q-b)*.55,q+(b-q).normalized()*.006+nn*.0025,q-nn*.003],.0019,M['wire'],8));out.append(lathe('fuse_end',[(-.003,0),(-.003,.0052),(.0025,.0050),(.0040,.0030),(.0042,0)],q-nn*.0005,nn,C,14,40))
        zs=zroof(v0);out.append(weld('smk1',[P(sg*(.961+dx-.150),v0-.05,zs+.003),P(sg*(.961+dx-.150),v0+.05,zroof(v0+.05)+.003)],.011,C,60+sg));out.append(weld('smk1b',[P(sg*(.961+dx-.150),v0+.050,zroof(v0+.05)+.004),P(sg*(.961+dx-.045),v0+.050,zroof(v0+.05)+.004)],.012,C,62+sg));out.append(weld('smk1c',[P(sg*(.961+dx-.150),v0-.050,zroof(v0-.05)+.003),P(sg*(.961+dx-.045),v0-.050,zroof(v0-.05)+.003)],.012,C,64+sg))
        for z in(-.0085,.0085): out.append(weld('smk2',[wp(s0+k*.050,legz+z*(1.25+.25*math.sin(k*40)),.003) for k in(-1,-.75,-.5,-.25,0,.25,.5,.75,1)],.0205,C,66+sg+int(z*999)))
        for k in(-1,1): out.append(weld('smk3',[wp(s0+k*.0505,legz-.009,.002),wp(s0+k*.0505,legz+.009,.002)],.016,C,68+k))
    return out
def cupola(M):
    out=[];C=M['cast'];cx,cv=S.CUPOLA_X,S.CUPOLA_V;c0=P(cx,cv,ZR);z=Vector((0,0,1));dirn=lambda a:D3(math.cos(a),math.sin(a),0)
    prof=[(-.030,.3475),(-.030,.4225),(-.001,.4225),(-.001,.4500),(.003,.4482),(.009,.4430),(.015,.4390),(.022,.4362),(.0485,.4352),(.0497,.4310),(.0517,.4310),(.0530,.4352),(.150,.4350),(.1600,.4338),(.1650,.4318),(.1880,.4218),(.1905,.4186),(.1925,.4186),(.1945,.4202),(.2560,.4200),(.2620,.4172),(.2650,.4120),(.2650,.2700),(.2635,.2640),(.2560,.2600),(.2560,.2450),(.2500,.2360),(.2420,.2320),(.2150,.2320),(.2110,.2360),(.2110,.3500),(.2050,.3600),(.055,.3600),(.052,.3475)]
    d=lathe('cupola',prof,c0,z,M['rolled'],180,26,True)
    for k in range(5):
        a=pi/2+2*pi/5*k;n=dirn(a);F_=frame(c0+n*.40+z*S.CUPOLA_SLIT_H,n);boolean(d,prism('c',rrect(.188,.0150,.0072,6),-.10,.10,F_,None))
        if k==0: out.append(cyl('aimwire',c0+n*.4335+z*(S.CUPOLA_SLIT_H-.013)+D3(.002,0,0),z,.0016,.028,C,8,.0005))
    for k in range(10):
        a=pi/2+math.radians(18+36*k);n=dirn(a)
        if k!=3: boolean(d,lathe('c',[(-.09,0),(-.09,.0060),(.02,.0060),(.02,0)],c0+n*.42+z*.2205,n,None,14))
    # hits round the front slit and the foot, rim nicks
    r=np.random.default_rng(8);cb=bmesh.new()
    for a,zz,w,h,t in((1.43,.075,.010,.018,.006),(1.30,.118,.013,.018,.004),(1.62,.028,.026,.010,.005),(1.33,.024,.030,.010,.006),(1.50,.056,.018,.006,.004),(1.15,.205,.014,.009,.003),(1.78,.150,.008,.012,.0025),(2.6,.10,.009,.015,.002),(3.6,.13,.015,.008,.002),(5.1,.10,.012,.015,.002)):
        n=dirn(a);rad=np.interp(zz,[p[0] for p in prof[4:19]],[p[1] for p in prof[4:19]]);b0=len(cb.verts);bmesh.ops.create_icosphere(cb,subdivisions=3,radius=1,matrix=frame(c0+n*(rad+t*.35)+z*zz,n)@Matrix.Rotation(r.uniform(-.8,.8),4,'Y')@Matrix.Diagonal((w,t,h,1)));cb.verts.ensure_lookup_table()
        for v in cb.verts[b0:]: v.co+=Vector([noise.noise(v.co*90+Vector((j*7,a,0))) for j in range(3)])*.004
    for _ in range(11):
        a=r.uniform(0,2*pi);n=dirn(a);w=r.uniform(.003,.012);bmesh.ops.create_icosphere(cb,subdivisions=2,radius=1,matrix=frame(c0+n*.4175+z*.264,n)@Matrix.Diagonal((w,.004,.0035,1)))
    bmesh.ops.recalc_face_normals(cb,faces=cb.faces);boolean(d,obj('c',cb),selfx=True);bevel(d,.0010,1,50);sm(d,24);paint_in(d,M['ivory'],lambda x,F,Z_,a,b,c_:(np.hypot(x-cx,F-TF-cv)<.366)&(Z_<ZR+.2115)&((a*(x-cx)+b*(F-TF-cv)<0)|(np.abs(c_)>.5)));paint_in(d,olive(M),lambda x,F,Z_,a,b,c_:(np.hypot(x-cx,F-TF-cv)<.2665)&(Z_>=ZR+.2115)&(Z_<ZR+.2575)&((a*(x-cx)+b*(F-TF-cv)<0)|(np.abs(c_)>.5)));out.append(d)
    ring=[c0+dirn(2*pi*k/140)*(.4495+.0015*math.sin(k*.35))+z*-.0010 for k in range(141)]
    for i,(a,b) in enumerate(((0,38),(38,61),(61,97),(97,140))): out.append(weld('cup%d'%i,ring[a:b+1],(.011,.0095,.012,.010)[i],C,40+i))
    # support for the scissors telescope: a pin on the front rim
    p=P(.596,-.070,2.9115);out.append(lathe('scope_pin',[(-.004,0),(-.004,.0135),(.003,.0135),(.004,.0078),(.044,.0078),(.0465,.0060),(.0470,0)],p,z,C,20));out.append(weld('scope',ringpts(p,z,.0135,14),.006,C,3,True))
    # hinge side: bearing lugs on the rim and the stop arm that comes up outside the drum
    ah=math.radians(180-18);n=dirn(ah);t=n.cross(z).normalized();ph=c0+n*.262+z*.2830
    for k in(-.125,.125): out.append(prism('hlug',[(-.020,-.022),(.020,-.022),(.018,.004),(.010,.0165),(-.010,.0165),(-.018,.004)],-.013,.013,frame(ph+t*k,t),C,.002));out.append(weld('hlug',[ph+t*(k+e*.014)+n*f*.018-z*.0185 for e,f in((-1,-1),(1,-1),(1,1),(-1,1))],.007,C,5,True))
    out.append(cyl('hpin',ph-t*.144,t,.0088,.288,M['steel'],20))
    an=math.radians(140);na=dirn(an);Fm=frame(c0+na*.4185+z*.215,na)
    out.append(prism('arm_foot',[(-.041,-.034),(.041,-.034),(.041,.030),(.034,.060),(-.034,.060),(-.041,.030)],0,.017,Fm,C,.003));out.append(weld('arm_foot',[Fm@Vector((a,.002,b)) for a,b in((-.041,.052),(-.041,-.034),(.041,-.034),(.041,.052))],.010,C,6))
    a0,a1,a2=Fm@Vector((0,.0085,.045)),Fm@Vector((-.014,-.004,.105)),Fm@Vector((-.052,-.040,.172));out.append(bent('arm',[a0,a1,a2],.064,.017,C,Fm.to_3x3()@Vector((1,0,0)),.003,.03))
    out.append(boxo('arm_head',frame(a2+z*.006,na),(.096,.034,.036),C,.005));out.append(boxo('arm_rub',frame(a2+z*.006-na*.019,na),(.078,.012,.026),M['rubber'],.003))
    out.append(prism('arm_web',[(0,0),(.055,0),(.006,.10),(0,.10)],-.006,.006,frame(Fm@Vector((.0,.010,.035)),t,z),C,.0015) if 0 else tube('arm_cord',[Fm@Vector((-.040,.014,-.02)),Fm@Vector((-.056,.010,.03)),Fm@Vector((-.072,-.020,.09)),Fm@Vector((-.082,-.045,.150))],.0045,M['steel'],10))
    # padlock eye opposite
    n2=dirn(ah+pi);p=c0+n2*.300+z*.264;out.append(boxo('eye',frame(p+z*.014,n2.cross(z)),(.050,.010,.030),C,.003));out.append(weld('eye',[p+n2*e*.026+n2.cross(z)*f*.007 for e,f in((-1,-1),(1,-1),(1,1),(-1,1))],.007,C,9,True))
    return out,(ph,t,n)
CUP_OPEN,LOAD_OPEN=106.,90.
def cup_lid(M,h):
    """built shut, then swung open about the hinge"""
    ph,t,n=h;C=M['cast'];z=Vector((0,0,1));c=ph-n*.262-z*.018;out=[]                    # c: centre of the seat plane (cupola top)
    b=lathe('clid',[(.0010,0),(.0010,.2050),(.0040,.2090),(.0040,.2185),(-.0060,.2200),(-.0060,.2340),(.0020,.2360),(.0020,.2530),(.0040,.2555),(.0170,.2555),(.0205,.2520),(.0225,.2440),(.0230,.2180),(.0262,.2100),(.0265,0)],c,z,M['rolled'],144,24);out.append(b)
    out.append(lathe('clid_seal',[(-.0075,.2215),(-.0100,.2245),(-.0100,.2295),(-.0075,.2325),(-.002,.2325),(-.002,.2215)],c,z,M['rubber'],96,50,True))
    F_=frame(c+z*.0262,z,n)     # local X along the hinge, Y up out of the lid, Z towards the hinge
    # hinge plate with two raised straps, recess with the catch lever between them
    out.append(prism('clid_hp',[(-.098,.262),(-.096,.170),(-.086,.158),(.086,.158),(.096,.170),(.098,.262)],-.002,.0035,F_,C,.0015))
    for k,k2,z2 in((.076,.020,.010),(-.076,-.070,.150)):                        # one strap runs up to the knob, the other is short
        out.append(prism('clid_str',[(k-.021,.262),(k2-.017,z2+.012),(k2-.009,z2),(k2+.009,z2),(k2+.017,z2+.012),(k+.021,.262)],-.002,.0125,F_,C,.0030));out.append(lathe('clid_kn',[(-.0215,.0092),(-.0215,.0160),(-.0200,.0172),(.0200,.0172),(.0215,.0160),(.0215,.0092)],ph+t*k,t,C,28,40,True));out.append(boxo('clid_kb',frame(ph+t*k-n*.012-z*.004,t,z),(.034,.040,.018),C,.003))
        for q in((.110,.205) if z2<.1 else (.205,)): out+=rivet('clid_rv',F_@Vector((k2+(k-k2)*(q-z2)/(.262-z2),.0120,q)),z,C,.0125)
    out.append(lathe('clid_knob',[(0,0),(0,.0175),(.018,.0165),(.030,.0150),(.034,.0110),(.0350,0)],F_@Vector((.012,.007,.020)),z,C,28,40));out.append(bent('clid_lev',[F_@Vector((.012,.0135,.030)),F_@Vector((.011,.0125,.004)),F_@Vector((.009,-.0015,-.030)),F_@Vector((.005,-.0030,-.112))],.0165,.0080,C,t,.0025,.02))
    boolean(b,prism('c',rrect(.046,.142,.0200,8,.009,-.062),-.0080,.02,F_,None,0,2,0));bevel(b,.0012,2,45);sm(b,24)          # closed at the bottom, 10 mm deep
    # outer handle, two bosses, padlock fork
    q=[(-.080,-.001,-.195),(-.080,.030,-.192),(-.070,.040,-.190),(.070,.040,-.190),(.080,.030,-.192),(.080,-.001,-.195)];out.append(tube('clid_h',[F_@Vector(v) for v in q],.0088,C,16));out+=[weld('clid_h',ringpts(F_@Vector((k,.001,-.195)),z,.0095,14),.006,C,4,True) for k in(-.08,.08)]
    for a in(50,-50): out.append(lathe('clid_boss',[(-.004,0),(-.004,.020),(.006,.0195),(.009,.016),(.0095,0)],F_@Vector((.190*math.sin(math.radians(a)),0,.190*math.cos(math.radians(a))*0+.02)),z,C,24,40))
    out.append(boxo('clid_fork',frame(c-n*.262+z*.010,n,z),(.030,.034,.014),C,.003))
    for a in(150,-150,0) if 0 else (118,-118): out.append(lathe('clid_scr',[(0,0),(0,.0075),(.0025,.0070),(.003,0)],F_@Vector((.150*math.sin(math.radians(a)),-.0005,.150*math.cos(math.radians(a)))),z,M['steel'],16))
    # inner side: head pad, lever with boss, three screws, two buffers on the rim
    G=frame(c+z*.0010,-z,n);out.append(lathe('clid_pad',[(0,0),(0,.118),(.004,.124),(.012,.124),(.0165,.116),(.018,.09),(.0185,0)],G@Vector((0,-.001,0)),-z,M['leather'],64,60))
    for k in range(3): out+=slotscrew('clid_sc',G@Vector((.165*math.cos(2.1*k+.5),-.0005,.165*math.sin(2.1*k+.5))),-z,M['steel'],.008,.004,k)
    out.append(lathe('clid_ib',[(0,0),(0,.026),(.014,.024),(.018,.020),(.0185,0)],G@Vector((0,0,-.155)),-z,C,28,40));out.append(bent('clid_il',[G@Vector((0,.022,-.155)),G@Vector((.06,.030,-.150)),G@Vector((.125,.030,-.118))],.020,.008,C,t*0+n,.002,.02))
    for a in(-72,-107): out.append(cyl('clid_buf',G@Vector((.243*math.sin(math.radians(a)),-.0215,.243*math.cos(math.radians(a)))),t if 0 else (G.to_3x3()@Vector((math.sin(math.radians(a)),0,math.cos(math.radians(a))))),.0125,.026,C,18,.003))
    ang=math.radians(CUP_OPEN);A=Matrix.Rotation(ang,4,t);A=A if (A@(-n)).z>0 else Matrix.Rotation(-ang,4,t);move(out,Matrix.Translation(ph)@A@Matrix.Translation(-ph));return out
def loader(M):
    C=M['cast'];hx,hv=S.LOADER_HATCH[:2];z=Vector((0,0,1));fw=D3(0,1,0);out=[];F_=frame(P(hx,hv,ZR),z,fw)       # local: X = x mirrored?, Y up, Z forward
    sx=1 if (F_.to_3x3()@Vector((1,0,0))).x>0 else -1
    def ring(name,o_,i_,h0,h1,mat,bev,rot=False):
        a=prism(name,o_,h0,h1,F_,mat,0,2,0);boolean(a,prism('c',i_,h0-.02,h1+.02,F_,None,0,2,0));bevel(a,bev,3,35);sm(a,32);return a
    out.append(ring('lframe',rrect(.668,.520,.150,14),rrect(.500,.350,.100,12),-.001,.0310,C,.0050))
    out.append(ring('lframe2',rrect(.596,.446,.135,14),rrect(.512,.362,.105,12),.0280,.0338,C,.0022))
    out.append(ring('lseal',rrect(.548,.398,.122,12),rrect(.520,.370,.108,12),.0300,.0362,M['rubber'],.0028))
    o_=rrect(.668,.520,.150,14);n_=len(o_)
    for i,(a,b) in enumerate(((0,17),(17,30),(30,47),(47,60))): out.append(weld('lframe%d'%i,[F_@Vector((o_[k%n_][0]*1.004,.002,o_[k%n_][1]*1.004)) for k in range(a,b+1)],(.017,.014,.018,.015)[i],C,70+i))
    for k in range(10):
        a=2*pi*k/10+.31;c,s=math.cos(a),math.sin(a);p=min(.311/abs(c) if c else 9,.236/abs(s) if s else 9);r=min(p,.336);out+=slotscrew('lscr',F_@Vector((r*c*.985,.0307,r*s*.985)),z,M['steel'],.0085,.0022,k*1.3)
    # hinge lugs, pins, wedge clamps between
    for o in out[:2]: paint_in(o,olive(M),lambda x,F,Z_,a,b,c_:(np.abs(x-hx)<.262)&(np.abs(F-TF-hv)<.187)&((a*(x-hx)+b*(F-TF-hv)<0)&(np.abs(c_)<.8)|(c_<-.5)))      # throat of the frame
    pv=.125-hv;ph=F_@Vector((0,.0640,pv))
    for e in(-.0955,.0955):
        e2=e+.010*sx
        for k in(-.0385,.0385): out.append(prism('llug',[(-.052,-.002),(.040,-.002),(.036,.016),(.014,.046),(.0,.0535),(-.014,.046),(-.030,.020)],-.0135,.0135,frame(F_@Vector((e2+k,.0215,pv)),Vector((1,0,0)),z) if 1 else 0,C,.0025))
        out.append(boxo('lfront',F_@Matrix.Translation((e2,.0325,pv+.0385)),(.060,.021,.020),C,.003));out.append(boxo('lfoot',F_@Matrix.Translation((e2,.0315,pv+.004)),(.104,.012,.092),C,.004));out.append(weld('lfoot',[F_@Vector((e2+a,.0312,pv+b)) for a,b in((-.053,.05),(.053,.05),(.053,-.04),(-.053,-.04))],.009,C,75,True));out.append(cyl('lpin',ph+Vector((e2*sx-.056,0,0)),(1,0,0),.0092,.112,M['steel'],20))
    for a,b,r_ in((.0,.018,.0),): out.append(prism('lwedge',[(-.030,-.001),(.030,-.001),(.020,.030),(-.014,.034)],-.022,.022,frame(F_@Vector((a,.030,pv+b)),Vector((math.cos(r_),math.sin(r_),0)),z),C,.004))
    # ---- lid, built shut
    L=[];lc=-.0035;Lf=F_@Matrix.Translation((0,.0355,lc));L.append(prism('llid',rrect(.550,.391,.105,14,0,.011),0,.0105,Lf,C,.0030,3))
    L.append(pan('llidpan',lambda i:rrect(.502-2*i,.343-2*i,max(.02,.086-i),12,0,.011),[(0,.004),(0,.0108),(.003,.0128),(.007,.0160),(.012,.0194),(.018,.0222),(.025,.0241),(.034,.0252),(.050,.0258),(.120,.0262)],Lf,M['rolled'],60))
    for e in(-.0955,.0955):
        e2=e+.010*sx;zz=pv-lc;L.append(prism('lstr',[(e2-.0235,zz-.012),(e2-.0235,.0320)]+[(e2-.0235*math.cos(t),.0320-.0235*math.sin(t)) for t in(pi*k/10 for k in range(1,10))]+[(e2+.0235,.0320),(e2+.0235,zz-.012)],.0242,.0355,Lf,C,.0030));L.append(lathe('lkn',[(-.0265,.0096),(-.0265,.0172),(-.0245,.0190),(.0245,.0190),(.0265,.0172),(.0265,.0096)],ph+Vector((e2*sx,0,0)),(1,0,0),C,28,40,True))
        L.append(boxo('lkb',Lf@Matrix.Translation((e2,.0285,zz-.020)),(.047,.018,.032),C,.003))
        for q in(.0330,.1480): L.append(lathe('lrv',[(0,0),(0,.0165),(.004,.0160),(.0085,.0125),(.0110,.0060),(.0115,0)],Lf@Vector((e2,.0350,q)),z,C,28,60))
    q=[(-.083,.020,-.125),(-.082,.036,-.123),(-.072,.0435,-.121),(.072,.0425,-.120),(.082,.036,-.122),(.083,.020,-.125)];L.append(tube('lh',[Lf@Vector(v) for v in q],.0085,C,16));L+=[weld('lh',ringpts(Lf@Vector((k,.0245,-.125)),z,.0095,14),.006,C,4,True) for k in(-.083,.083)]
    L.append(boxo('lfk',Lf@Matrix.Translation((0,.014,-.176)),(.062,.020,.036),C,.004))
    for k in(-.0165,.0165): L.append(prism('lfk2',[(k-.0085,-.190),(k+.0085,-.190),(k+.0085,-.214),(k+.004,-.224),(k-.004,-.224),(k-.0085,-.214)],.004,.026,Lf,C,.003))
    # underside: rim, four sliding bolts, clamping wheel, two bars, cable eye
    L.append(prism('lun',rrect(.470,.310,.090,12,0,.011),-.0100,.002,Lf,M['ivory'],.003));u=-z
    for a,b,w in((.160,0,1),(-.160,0,1),(0,.108,0),(0,-.108,0)):
        L.append(boxo('lbolt',Lf@Matrix.Translation((a,-.0185,b)),((.150,.014,.030) if w else (.030,.014,.100)),M['ivory'],.002));L.append(boxo('lbg',Lf@Matrix.Translation((a*1.05,-.0200,b*1.05)),((.020,.022,.050) if w else (.050,.022,.020)),M['ivory'],.002))
    p=Lf@Vector((0,-.010,0));L.append(lathe('lhub',[(0,0),(0,.030),(.018,.028),(.022,.016),(.060,.014),(.064,.010),(.0645,0)],p,u,M['ivory'],32));L.append(tube('lwheel',ringpts(p+u*.052,u,.062,28),.0075,M['black'],12,closed=True));L+=[tube('lspoke',[p+u*.050,p+u*.052+(q_-p-u*.052)*1.0],.005,M['black'],10,smooth=False) for q_ in ringpts(p+u*.052,u,.062,3,.3)]
    for k in(-.120,.120): L.append(tube('lbar',[Lf@Vector(v) for v in((k-.055,-.008,-.120),(k-.055,-.036,-.120),(k-.045,-.044,-.120),(k+.045,-.044,-.120),(k+.055,-.036,-.120),(k+.055,-.008,-.120))],.0065,M['ivory'],12))
    for o in L:                                     # paint inside is ivory from the seal inwards
        pass
    a=math.radians(LOAD_OPEN);ax=Vector((1,0,0));A=Matrix.Rotation(a,4,ax);A=A if (A@(-fw)).z>0 else Matrix.Rotation(-a,4,ax);move(L,Matrix.Translation(ph)@A@Matrix.Translation(-ph));return out,L,ph
def fan(M):
    C=M['cast'];x,v,_=S.TURRET_FAN;c=P(x,v,ZR);z=Vector((0,0,1));out=[]
    out.append(lathe('fan_ring',[(-.0010,.1230),(-.0010,.1655),(.0040,.1650),(.0155,.1590),(.0180,.1560),(.0180,.1420),(.0130,.1390),(.0080,.1330),(.0080,.1230)],c,z,C,80,26,True));out.append(weld('fan',ringpts(c+z*.001,z,.1660,70),.010,C,80,True))
    for p in ringpts(c+z*.008,z,.110,6,.4): out.append(cyl('fan_wash',p,z,.0165,.0150,C,20));out.append(lathe('fan_bolt',[(0,0),(0,.0130),(.006,.0125),(.0095,.0090),(.0105,0)],p+z*.0290,z,C,20,60))
    out.append(lathe('fan_plate',[(.0230,0),(.0230,.1265),(.0245,.1300),(.0355,.1300),(.0380,.1275),(.0380,0)],c,z,C,80,30))
    # deep wading cap lying on it, held by six hooks with wing nuts
    out.append(lathe('fan_cap',[(.0560,0),(.0560,.1130),(.0540,.1200),(.0420,.1360),(.0405,.1430),(.0440,.1450),(.0590,.1290),(.0640,.1220),(.0650,.1160),(.0650,0)],c,z,M['sheet'],80,28))
    for i,p in enumerate(ringpts(c,z,.1500,6,.15)):
        n=(p-c).normalized();t=n.cross(z);out.append(tube('fan_hook',[p+z*.012-n*.004,p+z*.014+n*.012,p+z*.030+n*.012,p+z*.088+n*.004],.0042,M['steel'],10));out.append(boxo('fan_clip',frame(p+z*.064-n*.010,n),(.026,.050,.006),C,.0015));q=p+z*.068+n*.006;out.append(cyl('fan_nut',q,z,.0085,.010,C,14))
        for e in(-1,1): out.append(prism('fan_wing',[(0,0),(e*.018,.010),(e*.021,.020),(e*.013,.022),(e*.004,.010)],-.0022,.0022,frame(q+z*.002,(n*math.cos(i*1.1)+t*math.sin(i*1.1)),z),C,.0010))
    out.append(tube('fan_loop',[c+D3(a,.030,b) for a,b in((-.045,.063),(-.045,.092),(-.036,.104),(.036,.104),(.045,.092),(.045,.063))],.0042,M['steel'],10));return out
EH=lambda:wf(sA(-135),2.292)@Vector((-EHU,0,-.010));EHU=.008*(1 if (wf(sA(-135),2.292).to_3x3()@Vector((1,0,0))).dot(D3(.7071,-.7071,0))>0 else -1)      # centre of the inner disc: 03/08 puts it 8 to 20 mm towards the front of the tank and about 10 mm lower
def edisc(name,prof,mat,close=True,n=160):
    """disc or ring round EH() that follows the bend of the turret wall (inner radius 1.078): prof = (radius, depth below the outer face)"""
    F_=wf(sA(-135),2.292);c=EH();bm=bmesh.new();R=[]
    for r,d in prof:
        L=[]
        for k in range(n):
            a=2*pi*k/n;u,w=r*math.cos(a)-EHU,r*math.sin(a)-.010;L.append(bm.verts.new(F_@Vector((u,d-(1.078-math.sqrt(1.078**2-u*u)),w))))
        R.append(L)
    for A,B in zip(R,R[1:]):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    if close: bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.normal_update();i=wn(sA(-135))
    if sum(f.normal.dot(i)*f.calc_area() for f in bm.faces)>0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    o=obj(name,bm,mat,30);return o
def escape(M):
    C=M['cast'];s=sA(-135);n=wn(s);F_=wf(s,2.292);z=Vector((0,0,1));out=[];L=[]
    d=lathe('ehatch',[(-.0620,0),(-.0620,.2340),(-.0600,.2370),(-.0340,.2450),(-.0300,.2500),(-.0280,.2760),(-.0120,.2745),(.0240,.2745),(.0295,.2700),(.0325,.2630),(.0325,0)],wp(s,2.292,-.018),n,M['rolled'],144,26)
    sm(d,28);L.append(d)
    Fs=wf(s,2.292,-.018);st=[(-.0760,-.330),(-.0760,-.112),(-.0540,-.0800),(.0540,-.0800),(.0760,-.112),(.0760,-.330)];L.append(prism('estrap',st,.012,.0530,Fs,C,.0035,3))
    bm=bmesh.new();[bm.verts.new(Fs@Vector(q)) for q in((-.0640,.0540,-.112),(-.0800,.0500,-.104),(-.0200,.0540,-.276),(-.0290,.0400,-.290),(-.0780,.0175,-.276),(-.0800,.0175,-.290),(-.130,.050,-.20),(-.080,.110,-.20))];bmesh.ops.convex_hull(bm,input=bm.verts);boolean(L[-1],obj('c',bm))      # long sloping facet on the rear side of the lug (01/07)
    for e in(1,): boolean(L[-1],prism('c',[(e*.079,-.100),(e*.079,-.340),(e*.040,-.340),(e*.046,-.275),(e*.071,-.118)],.0360,.08,Fs,None,0,2,0))
    bevel(L[-1],.0015,2,35);sm(L[-1],32);L.append(weld('estrap',[Fs@Vector((a,.0335,b)) for a,b in((-.0775,-.250),(-.0775,-.113),(-.0550,-.0780),(.0550,-.0780),(.0775,-.113),(.0775,-.250))],.018,C,90))
    ph=wp(s,1.9830,.0310);t=n.cross(z).normalized();L.append(prism('eknuckle',[(-.030,-.021),(.014,-.021),(.0215,-.012),(.0215,.010),(.006,.027),(-.030,.030)],-.0720,.0720,frame(ph,t,z),C,.0025));L.append(boxo('ekb',F_@Matrix.Translation((0,.0200,-.292)),(.132,.036,.048),C,.004))
    for e in(-1,1): out.append(prism('elug',[(-.024,-.040),(.024,-.040),(.024,.012),(.016,.022),(-.016,.022),(-.024,.012)] if 0 else [(e*.0745,-.050),(e*.1090,-.050),(e*.1090,.022),(e*.1010,.031),(e*.0820,.031),(e*.0745,.022)],-.004,.0560,wf(s,1.983),C,.004));out.append(weld('elug',[wf(s,1.983)@Vector((a,.003,b)) for a,b in((e*.0745,-.046),(e*.1100,-.046),(e*.1100,.023),(e*.1010,.032),(e*.0820,.032),(e*.0745,.023))],.010,C,91+e))
    out.append(cyl('epin',ph-t*.1125,t,.0115,.225,M['steel'],20));out.append(prism('eblock',[(-.0740,-.052),(.0740,-.052),(.0740,-.028),(-.0740,-.028)],-.003,.030,wf(s,1.983),C,.003))
    for a in(-.05,0,.05): out+=hexbolt('ebolt',wf(s,1.983)@Vector((a,.0295,-.0385)),n,C,.0085,False,None,a*20)
    # inside: one flat ivory disc, flush with the wall, only a hairline round it (03/08, 03/17)
    L.append(edisc('einner',[(.2526,-.0790),(.2546,-.0790),(.2546,-.0808),(.2540,-.0820),(.2526,-.0826)]+[(.2526*k/12,-.0826) for k in range(11,0,-1)],M['ivory']));return out,L,(ph,t)
# ------------------------------------------------------------------------------------------------ rear bin
def rearbin(M,wallrays):
    from scipy.ndimage import gaussian_filter as G
    Sh,C=M['sheet'],M['cast'];out=[];rng=np.random.default_rng(12);RO=1.560;Um=.7235;zb,zt,zi=S.BIN_BOTTOM_Z,S.BIN_BOTTOM_Z+S.BIN_H[1],S.BIN_BOTTOM_Z+S.BIN_H[0];st=.0064
    # rear face as a sheet of points: u = way along the arc, + = vehicle right, z.  h(u,z): how far the sheet is pushed OUT
    px=lambda x,y:(-.75+x*.0010108,2.66-(y-1770)*.0010108);wx=lambda x,y:px(617+(x-720)*1.35,2152+(y-350)*1.25)      # px: rectified picture, wx: pixels of the walk-round photo
    def axis(a,b,c,d,f,g_):                              # steps f inside c..d, g_ outside, eased
        q=[a]
        while q[-1]<b: e=max(c-q[-1],q[-1]-d,0);q.append(q[-1]+f+(g_-f)*min(1,e/.05))
        q=np.array(q);return a+(q-a)*(b-a)/(q[-1]-a)
    (ua,za),(ub,zc_)=wx(585,545),wx(860,262);U=axis(-Um,Um,ua,ub,.0034,.0105);Z=axis(zb,zt,za,zc_,.0034,.0105);A,B=np.meshgrid(U,Z,indexing='ij')
    from scipy.ndimage import map_coordinates
    def soft(sg_,amp):
        n=G(rng.standard_normal((300,140)),sg_);n/=n.std();return amp*map_coordinates(n,[(A+Um)/.005,(B-zb)/.005],order=3,mode='nearest')
    H=np.zeros_like(A)
    def dt(u,z,r,d,sq=1.,a=0.,pw=2):
        nonlocal H
        c,s=math.cos(a),math.sin(a);x=(A-u)*c+(B-z)*s;y=-(A-u)*s+(B-z)*c;l=(x/r)**2+(y/(r*sq))**2;H-=d*np.clip(1-l,0,1)**pw
    H+=soft(15,.0020)+soft(6,.0007)+soft(2.2,.00016)
    for (cx_,cy_),r_x,r_y,am,sg_ in((wx(722,338),.085,.065,.0036,2.6),(wx(722,338),.15,.12,.0022,5.),(wx(757,462),.05,.05,.0024,2.4),(wx(860,500),.33,.070,.0024,4.),(wx(1010,520),.25,.06,.0022,3.),(wx(690,430),.13,.12,.0010,2.)): H+=soft(sg_,am)*np.exp(-((A-cx_)/r_x)**2-((B-cy_)/r_y)**2)
    u,z=px(612,2118);dt(u,z,.115,.017);dt(u,z,.045,.010);u,z=px(700,2125);dt(u,z,.055,.007,.5,.2);dt(u-.045,z-.02,.03,-.005,.6);dt(u+.01,z+.03,.05,-.004,.45,.3)
    for x,y,r,d,sq,a in((655,2300,.040,.010,1.3,.4),(1238,1880,.050,-.006,1.2,-.4),(1270,1835,.030,-.005,.6,0),(1340,1960,.070,.016,.35,1.2),(1322,2030,.060,.010,.35,1.75),(1385,1935,.055,.012,.30,1.45),(1365,2100,.09,.009,.4,1.5),(1400,2010,.05,-.006,.5,1.4),(1105,1842,.022,.005,1,0),(590,1862,.018,.005,.8,.2),(905,2345,.050,.009,.6,.5),(860,2370,.045,.008,.5,1.),(1010,2340,.055,.007,.6,-.3),(760,2330,.05,.006,.6,.2),(985,2360,.03,.006,.5,.9),(1130,2360,.06,.006,.5,0),(1290,2330,.10,.008,.5,.2),(280,2420,.05,.008,.4,0),(1180,2400,.09,.006,.35,0),(420,2425,.06,.005,.4,.1),(900,2220,.10,.005,.6,.2),(1200,2215,.12,.005,.5,-.1),(250,2250,.16,.004,1.2,0),(500,2350,.05,.004,.8,0)): u,z=px(x,y);dt(u,z,r,d,sq,a)
    pits=[(590,2210),(525,2212),(488,2245),(490,2283),(487,2314),(545,2385),(542,2310),(632,2395),(630,2355),(723,2280),(760,2320),(740,2340),(905,2340),(860,2370),(940,2362),(1040,2340),(820,2350),(1110,2385),(370,2085),(405,2115),(430,2120),(540,2110),(560,2140),(700,2235),(668,2255),(575,2262),(690,2330),(610,2372),(800,2362),(845,2325),(505,2190),(452,2222),(1085,2325),(980,2305),(225,1850),(195,1893),(318,1984),(1060,2250),(1235,2210),(662,2410),(585,2420),(780,2400)]
    for i,(x,y) in enumerate(pits): u,z=px(x,y);k=rng.uniform(.7,1.4);dt(u,z,.0074*k,.0022*k,rng.uniform(.5,1),rng.uniform(0,3),1.3);dt(u,z,.022*k,.0013*k)
    # the torn places: the sheet stands up or sinks on one side of each crack
    CR=[([(694,296),(699,303),(702,308),(712,312),(720,315),(723,317)],2.0,1,.0040,.030),([(723,317),(727,308),(732,303),(738,296),(745,291)],2.0,-1,-.0035,.026),([(723,322),(735,328),(755,327),(770,326),(792,327)],1.5,1,.0052,.045),
        ([(719,327),(708,327),(698,333),(690,336),(684,335)],2.2,-1,-.0040,.028),([(723,316),(723,324),(719,328),(718,338),(720,345)],2.2,0,0,0),([(724,356),(716,362),(708,368),(708,378)],2.0,1,.0030,.018),([(736,358),(745,357),(749,364),(744,367)],1.6,-1,.0030,.012),
        ([(728,441),(741,440),(744,446),(747,456),(750,466),(756,474),(763,479),(775,475),(779,471)],2.4,1,.0075,.034),([(741,440),(748,436),(757,433)],1.6,-1,-.0025,.018)]
    for pts_,w_,side_,d_,rr_ in CR:
        if not side_: continue
        best=np.full(A.shape,9.);sg_=np.zeros(A.shape);tt=np.zeros(A.shape);q=[wx(*c) for c in pts_];m=len(q)-1
        for i_,(a_,b_) in enumerate(zip(q,q[1:])):
            e=np.array(b_)-np.array(a_);L_=e@e;t=np.clip(((A-a_[0])*e[0]+(B-a_[1])*e[1])/L_,0,1);D_=np.hypot(A-a_[0]-t*e[0],B-a_[1]-t*e[1]);k_=D_<best;best=np.where(k_,D_,best);sg_=np.where(k_,np.sign((A-a_[0])*e[1]-(B-a_[1])*e[0]),sg_);tt=np.where(k_,(i_+t)/m,tt)
        H+=1.15*d_*np.clip(1-best/rr_,0,1)**1.6*(sg_*side_*-1>0)*np.clip(np.minimum(tt,1-tt)*5,0,1)
    for x,y,r,d,sq,a in((712,318,.030,.006,.6,.4),(735,312,.030,-.006,.5,.3),(700,345,.030,.007,.5,.3),(742,340,.028,-.005,.6,.1),(715,368,.026,.006,.5,-.6),(745,372,.030,-.004,.5,.2),(668,318,.016,.004,.7,0),(780,318,.040,.006,.35,.15),(748,470,.016,.007,.8,0),(730,440,.016,.005,.6,0),(702,394,.007,.004,1,0),(650,430,.010,.004,.7,.6),(626,419,.012,.004,.5,.4),(626,449,.012,.004,.5,.5),(711,433,.012,.005,.8,0)): u,z=wx(x,y);dt(u,z,r,d,sq,a)
    H*=np.clip((Um-np.abs(A))/.02,0,1)**.5*np.clip((zt-B)/.012,0,1)**.5*np.clip((B-zb)/.010,0,1)**.5
    x_=-(RO+H)*np.sin(A/RO);v_=-(RO+H)*np.cos(A/RO);bm=bmesh.new();nu,nz_=A.shape;t=.0024
    co=np.stack([x_,v_],2);nr=np.stack([-np.sin(A/RO),-np.cos(A/RO)],2);inn=co-nr*t;Va=[[bm.verts.new(P(*co[i,j],B[i,j])) for j in range(nz_)] for i in range(nu)];Vb=[[bm.verts.new(P(*inn[i,j],B[i,j])) for j in range(nz_)] for i in range(nu)]
    for i in range(nu-1):
        for j in range(nz_-1): bm.faces.new((Va[i][j],Va[i+1][j],Va[i+1][j+1],Va[i][j+1]));bm.faces.new((Vb[i][j],Vb[i][j+1],Vb[i+1][j+1],Vb[i+1][j]))
    for i in range(nu-1): bm.faces.new((Va[i][0],Vb[i][0],Vb[i+1][0],Va[i+1][0]));bm.faces.new((Va[i][-1],Va[i+1][-1],Vb[i+1][-1],Vb[i][-1]))
    for j in range(nz_-1): bm.faces.new((Va[0][j],Va[0][j+1],Vb[0][j+1],Vb[0][j]));bm.faces.new((Va[-1][j],Vb[-1][j],Vb[-1][j+1],Va[-1][j+1]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    face=obj('binrear',bm,Sh)
    rf=lambda u,z,d=0:frame(P(-(RO+d)*math.sin(u/RO),-(RO+d)*math.cos(u/RO),z),D3(-math.sin(u/RO),-math.cos(u/RO),0))
    def rag(x,y,pts,k=1.,seed=0):
        u,z=px(x,y);r=np.random.default_rng(seed);q=[]
        for i,(a,b) in enumerate(pts): q.append((a*k+r.uniform(-1,1)*.0012,b*k+r.uniform(-1,1)*.0012))
        return prism('c',q,-.05,.04,rf(u,z),None,0,2,0)
    sx=1 if (rf(0,2).to_3x3()@Vector((1,0,0))).x<0 else -1     # picture right = vehicle right = -x
    def crack(c,w,x,y):
        n=len(c);up=[(a+ .6*((i*7)%3-1),b+w*(1-abs(2*i/(n-1)-1)*.8)) for i,(a,b) in enumerate(c)];dn=[(a+w*.9,b-w*(1-abs(2*i/(n-1)-1)*.8)) for i,(a,b) in enumerate(c)];return prism('c',star(up+dn[::-1]),-.05,.04,rf(*px(x,y)),None,0,2,0)
    star=lambda P_:[(sx*a/1000,b/1000) for a,b in P_]
    def crack(c,w,k0=0,k1=0):                          # c in photo pixels, w widest opening in mm
        q=[(sx*-1*0+a,b) for a,b in(wx(*p_) for p_ in c)];Q=[]
        for a,b in zip(q,q[1:]):
            m=max(1,int(math.hypot(b[0]-a[0],b[1]-a[1])/.006));Q+=[(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m) for i in range(m)]
        Q.append(q[-1]);r=np.random.default_rng(len(Q)+int(c[0][0]));n=len(Q);up,dn=[],[]
        for i in range(n):
            a,b=Q[max(i-1,0)],Q[min(i+1,n-1)];l=math.hypot(b[0]-a[0],b[1]-a[1]);nx,nz=-(b[1]-a[1])/l,(b[0]-a[0])/l;t=i/(n-1);h=w/3200*max(.12,(math.sin(math.pi*min(1,t*(1-k0)+k0*.5+(0)))**.6 if not k1 else 1-t*.85))*r.uniform(.55,1.3);o=r.uniform(-.0011,.0011);p_=(Q[i][0]+nx*o,Q[i][1]+nz*o);up.append((p_[0]+nx*h,p_[1]+nz*h));dn.append((p_[0]-nx*h,p_[1]-nz*h))
        poly=up+dn[::-1];uc=sum(p_[0] for p_ in poly)/len(poly);zc=sum(p_[1] for p_ in poly)/len(poly);F_=rf(uc,zc);return prism('c',[((-1 if sx<0 else 1)*(p_[0]-uc),p_[1]-zc) for p_ in poly],-.05,.04,F_,None,0,2,0)
    star=lambda P_:[(sx*a/1000,b/1000) for a,b in P_];ph_=lambda c:(lambda q:prism('c',[(sx*(a-q[0][0]),b-q[0][1]) for a,b in q],-.05,.04,rf(*q[0]),None,0,2,0))([wx(*p_) for p_ in c])
    cutters=[ph_([(719.3,346),(720.5,341),(722.8,340),(724.0,344),(726.0,350),(726.2,354),(722.5,355),(719.4,352)]),ph_([(664.5,362),(667,360),(669,358),(674,357.5),(676.2,360),(673.8,363.2),(668,363)]),rag(1238,1880,star([(-14,-22),(-6,-28),(3,-20),(15,16),(13,24),(4,27),(-4,12)]),1,3),ph_([(686,336),(689,333.5),(693,334),(694,336),(690,337)]),ph_([(748,462),(750.5,465),(753,470),(749,470.5),(747,468)]),ph_([(700.5,392),(702.5,391),(703,394),(702,396.5),(700.4,395)]),rag(545,2385,star([(-3,3),(3,4),(4,-3),(-2,-4)]),1,5)]
    cutters+=[crack(c,w) for c,w,_,_,_ in CR];KEEP=dup(cutters[:1]+cutters[3:4]+cutters[7:12])
    for c in cutters: mani(face,c)
    m_=face.modifiers.new('d','DECIMATE');m_.ratio=.44;apply(face,m_);faceout(face);sm(face,40);out.append(face)
    # sides (flat, flared 15 deg), bottom, back wall against the turret, fixed top
    ztop=lambda v:np.interp(-v,[1.003,1.398],[zi,zt])
    for sg in(1,-1):
        a,b=S.BIN_CORNERS[0],S.BIN_CORNERS[1];p=[P(sg*a[0],a[1],zb),P(sg*b[0],b[1],zb),P(sg*b[0],b[1],zt),P(sg*a[0],a[1],zi)];d=(p[1]-p[0]).normalized();nn=d.cross(Vector((0,0,1)));nn=nn if nn.x*sg>0 else -nn
        o=slab('binside',p if (p[1]-p[0]).cross(p[2]-p[1]).dot(nn)>0 else p[::-1],.0022,M['rolled']);grid(o,.0105);buckle(o,.0034,4,sg*3,nn);r=np.random.default_rng(20+sg);D_=[(p[0].lerp(p[1],r.uniform(.12,.9))+Vector((0,0,r.uniform(.05,.6))),r.uniform(.070,.16),r.uniform(.0035,.0080)*(1 if r.random()<.72 else -.45)) for _ in range(12)];D_=[(a,b_,math.copysign(min(abs(c_),1.25*b_*b_),c_)) for a,b_,c_ in D_];K_=[(p[0].lerp(p[1],r.uniform(.45,.95))+Vector((0,0,r.uniform(.30,.60))),r.uniform(-.5,.3),r.uniform(.06,.14),r.uniform(.0018,.0032)) for _ in range(5)]
        fr_=lambda co:max(0,min(1,(co-p[0]).dot(d)/.03,(p[1]-co).dot(d)/.03,(co.z-zb)/.03,(ztop(co.y*-1-TF)-co.z)/.03))      # edges stay where they are
        for v in o.data.vertices:
            h_=sum(d_*math.exp(-2.2*((v.co-q_).length/r__)**2) for q_,r__,d_ in D_)
            for q_,a_,l_,d_ in K_: e_=v.co-q_;u_=e_.dot(d);w_=e_.z;x_=u_*math.cos(a_)+w_*math.sin(a_);y_=-u_*math.sin(a_)+w_*math.cos(a_);h_+=d_*math.exp(-(x_/l_)**2*2)*(math.exp(-(y_/.034)**2)-.5*math.exp(-((y_-.055)/.040)**2))      # creases
            v.co-=nn*h_*fr_(v.co)
        o.data.update()
        sm(o,40);out.append(o);out.append(weld('bincorner',[p[1]+Vector((0,0,.003)),p[2]-Vector((0,0,.004))],.0045,Sh,100+sg))
        F_=frame(p[0].lerp(p[1],.5),nn);w=.41
        sd_=rays([o]);hit=lambda q:sd_.ray_cast(q+nn*.05,-nn,.1)[0] or q
        out+=[x for i in range(11) for x in rivet('binrv',hit(p[3].lerp(p[2],.04+i*.092)-Vector((0,0,.024))),nn,M['rolled'],.0040 if sg>0 else .0030)]
        # carriers above and below, bolted to the turret wall
        for ang in(14.3,17.3): pass
    n=36;arc=[(RO-.0015)*D3(math.sin(t),-math.cos(t),0) for t in(math.radians(-26.4+52.8*k/n) for k in range(n+1))];inr=[(R_+.0025)*D3(math.sin(t),-math.cos(t),0) for t in(math.radians(-30.1+60.2*k/n) for k in range(n+1))]
    o0=V(0,TF,0);pts=[o0+a for a in arc]+[o0+a for a in inr[::-1]]
    def sheet(name,q,zf,t,mat):
        bm=bmesh.new();k=len(q)//2;m=max(2,int((q[0]-q[-1]).length/.05)+1) if (q[0]-q[-1]).length>.02 else 1;g_=[[q[i].lerp(q[2*k-1-i],j/m) for j in range(m+1)] for i in range(k)]
        a,b=[[[bm.verts.new((p.x,p.y,zf(p)-d)) for p in r_] for r_ in g_] for d in(0,t)]
        for i in range(k-1):
            for j in range(m): bm.faces.new((a[i][j],a[i+1][j],a[i+1][j+1],a[i][j+1]));bm.faces.new((b[i][j],b[i][j+1],b[i+1][j+1],b[i+1][j]))
            for j in(0,m): bm.faces.new((a[i][j],b[i][j],b[i+1][j],a[i+1][j]))
        for j in range(m):
            for i in(0,k-1): bm.faces.new((a[i][j],a[i][j+1],b[i][j+1],b[i][j]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,30)
    zz=lambda p:zi+(zt-zi)*min(1.,max(0,(math.hypot(p.x,p.y+TF)-R_)/(RO-R_)));out.append(sheet('binfloor',pts,lambda p:zb+.0022,.0022,Sh))
    top=sheet('bintop',pts,zz,.0022,Sh);boolean(top,boxo('c',Matrix.Translation(P(0,-1.215,zi)),(.250,.190,.20),None,0));out.append(top)
    nb=zi-.234;yb=-1.3075      # notch for the lifting stub
    for a,b in(((.125,-1.150),(.125,yb)),((-.125,yb),(-.125,-1.150)),((.125,yb),(-.125,yb))): out.append(slab('binnotch',[P(*a,nb),P(*b,nb),P(*b,float(zz(P(*b,0)))-.001),P(*a,float(zz(P(*a,0)))-.001)],.002,Sh))
    out.append(slab('binnotchb',[P(.125,-1.155,nb),P(-.125,-1.155,nb),P(-.125,yb,nb),P(.125,yb,nb)],.002,Sh))
    out.append(sheet('binback',[o0+a for a in inr]+[o0+a*(R_+.0045)/(R_+.0025) for a in inr[::-1]],lambda p:zi-.002,zi-zb-.004,Sh));boolean(out[-1],boxo('c',Matrix.Translation(P(0,-1.2,nb+.25)),(.246,.2,.5),None,0))
    # brackets under the bin
    for ang in(-17.3,-6,6,17.3): t=math.radians(ang);d=D3(math.sin(t),-math.cos(t),0);out.append(prism('binbr',[(0,0),(.150,0),(.145,-.014),(.012,-.085),(0,-.085)],-.003,.003,frame(o0+d*(R_-.001)+Vector((0,0,zb-.0005)),d.cross(Vector((0,0,1))) if 0 else Vector((0,0,1)).cross(d),Vector((0,0,1))),C,.001)) if 0 else out.append(boxo('binbr',frame(o0+d*(R_+.085)+Vector((0,0,zb-.004)),d),(.050,.172,.008),C,.0015))
    # two lids: flat sheet, 14 mm turned-down lip over the rear face, hinges at the turret side
    for sg in(1,-1):
        L=[];U0,U1=.232,.714;k=30;rim=[(RO+.006)*D3(sg*math.sin(u/RO),-math.cos(u/RO),0) for u in np.linspace(U0,U1,k)];ri=[(R_+.100)*D3(sg*math.sin(u/RO*1.0),-math.cos(u/RO*1.0),0) for u in np.linspace(U0*.985,U1*.985,k)]
        q=[o0+a for a in rim]+[o0+a for a in ri[::-1]];zl=lambda p:zz(p)+.0115;o=sheet('binlid',q,zl,.0022,Sh);grid(o,.022);buckle(o,.0034,3.4,5+sg,(0,0,1));sm(o,40);L.append(o)
        lip=q[:k];bm=bmesh.new();cen=o0
        def wallstrip(pp,name):
            bm=bmesh.new();a=[]
            for i,p in enumerate(pp):
                e=(pp[min(i+1,len(pp)-1)]-pp[max(i-1,0)]);nn=Vector((e.y,-e.x,0)).normalized();w=noise.noise(p*9)*.0022;a.append([bm.verts.new((p.x+nn.x*s*.0011+nn.x*w*g_,p.y+nn.y*s*.0011+nn.y*w*g_,zl(p)-(.0008 if g_==0 else .0165+w*.7))) for s,g_ in((-1,0),(1,0),(1,1),(-1,1))])
            for A_,B_ in zip(a,a[1:]):
                for j in range(4): bm.faces.new((A_[j],A_[(j+1)%4],B_[(j+1)%4],B_[j]))
            bm.faces.new(a[0]);bm.faces.new(a[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,Sh,40)
        L.append(wallstrip(lip,'binlip'))
        for a,b in((0,2*k-1),(k-1,k)): L.append(wallstrip([q[a].lerp(q[b],f) for f in np.linspace(0,1,14)],'binlips'))
        # hinges
        for u in(.32,.60):
            d=D3(sg*math.sin(u/RO),-math.cos(u/RO),0);t=d.cross(Vector((0,0,1)));p=o0+d*(R_+.094);p=Vector((p.x,p.y,zz(p)+.0085));L.append(cyl('binhp',p-t*.042,t,.0062,.084,C,16));Fh=frame(p+Vector((0,0,.0035)),Vector((0,0,1)),d);L.append(prism('binhl',rrect(.076,.060,.012,5,0,.033),-.001,.0026,Fh,C,.0007));L.append(prism('binhl2',rrect(.076,.044,.010,5,0,-.026),-.0085,-.0055,Fh,C,.0007));L+=[x for e in(-.024,.024) for g_ in(.048,) for x in rivet('binhr',Fh@Vector((e,.0024,g_)),(0,0,1),C,.0055)]
        out+=L
    # hasps: strap on the lid, staple on the face; the one at left middle lost its hasp
    for u,ok in((-.664,1),(-.312,0),(.320,1),(.665,1)):
        F_=rf(u,zt,0);out.append(boxo('hasp_top',F_@Matrix.Translation((0,-.020,.0165)),(.030,.052,.0035),C,.001));out+=[x for e in(-.010,-.034) for x in rivet('hasp_r',F_@Vector((0,e,.0180)),(0,0,1),C,.0045)]
        out.append(cyl('hasp_pin',F_@Vector((-.0195,.0095,.0125)),F_.to_3x3()@Vector((1,0,0)),.0048,.039,C,14))
        if ok:
            h=prism('hasp',[(-.013,.012),(.013,.012),(.013,-.050),(.008,-.060),(-.008,-.060),(-.013,-.050)],.0075,.0108,F_,C,.0009);boolean(h,prism('c',rrect(.0085,.028,.0042,5,0,-.034),0,.03,F_,None,0,2,0));out.append(h)
            out.append(tube('staple',[F_@Vector(v) for v in((0,-.002,-.022),(0,.017,-.022),(0,.023,-.030),(0,.023,-.038),(0,.017,-.046),(0,-.002,-.046))],.0034,M['steel'],10))
        out.append(prism('hasp_pl',rrect(.030,.074,.006,4,0,-.050) if ok else rrect(.034,.066,.007,4,0,-.052),-.001,.0026,F_,C,.0008))
        for e,g_ in((-.009,-.080),(.009,-.079)) if ok else ((-.010,-.028),(.010,-.031),(-.009,-.074),(.010,-.076)): out+=rivet('hasp_r2',F_@Vector((e,.0024,g_)),F_.to_3x3()@Vector((0,1,0)),C,.0046)
    tree=rays([face])
    for i,u in enumerate(np.arange(-.700,.705,.0372)):
        if any(abs(u-h_)<.020 for h_ in(-.664,-.312,.320,.665)): continue
        F_=rf(u,zt-.0235,.03);h=tree.ray_cast(F_.translation,-(F_.to_3x3()@Vector((0,1,0))),.1)
        if h[0] is not None: out+=rivet('binrow',h[0]-Vector((0,0,.0)),F_.to_3x3()@Vector((0,1,0)),Sh,.0052)
    # painted number, pressed into the dents with the sheet
    def f(a,b): F_=rf(-.2025+a*1.03,2.2700+b*1.035,.04);return F_.translation,-(F_.to_3x3()@Vector((0,1,0)))
    num=lay('bin131',digits(.264,.0036,3),f,M['inkred'],tree);out.append(num)
    for c in KEEP: mani(num,c)
    return out
def gunmount(M):
    """the casting; its smooth turned sleeve gets the barrel's paint, except round the bare scars that only 'cast' knows"""
    o=cast('mantlet',M['cast']);hole=M['black'];o.data.materials.append(M['steel']);n=len(o.data.polygons);c=np.zeros(n*3,np.float32);o.data.polygons.foreach_get('center',c);c=c.reshape(-1,3);x,F,z=c[:,0],-c[:,1],c[:,2];k=(np.hypot(x,z-GZ)<.172)&(F>TF+1.735)
    for a,b,d,rx,rf,rz in TP.SCARS: k&=(np.abs(F-b)>rf*1.5)|(np.hypot(x-a,z-d)>.045)
    i=np.zeros(n,np.int32);i[k]=1;o.data.polygons.foreach_set('material_index',i);o.data.update();paint_in(o,hole,lambda x,F,z,a,b,c_:(b<-.25)&(F<1.690)&(x>-.655)&(x<.705)&(z>1.995)&(z<2.435)&((c_<.15)|(F>1.60)));C=M['cast'];ax=(0,-1,0);out=[o,scales('weld_sleeve',C)];out[1]['w']=.03
    for i,a in enumerate((0,45,135,180,225,315)): a=math.radians(a);out.append(hexcone('mbolt',P(.240*math.cos(a),1.5320,GZ+.240*math.sin(a)*.985),ax,.0465,.0165,.0430,C,(.2,.5,.9,.1,.35,.75)[i]))
    # turned mouth of the sleeve with a bush set back in it: 4 mm of shadow, then 1.5 mm of air round the barrel
    out.append(lathe('sleeve_mouth',[(2.2800,.1185),(2.2800,.1540),(2.2866,.1553),(2.3220,.1552),(2.3320,.1540),(2.3420,.1495),(2.3850,.1262),(2.3915,.1222),(2.3935,.1205),(2.3940,.1190),(2.3932,.1172),(2.3915,.1158),(2.3720,.1156),(2.3715,.1124),(2.3000,.1124),(2.2800,.1130)],P(0,0,GZ),ax,M['steel'],200,20,True));return out
def barrel(M):
    St=M['steel'];g=lathe('barrel',[(2.30,0),(2.30,.1108),(3.00,.1104),(3.106,.1101),(3.1075,.1086),(3.1105,.1086),(3.1120,.1101),(3.158,.1099),(3.170,.1090),(3.1795,.1060),(3.1860,.1010),(3.1885,.0965),(3.1905,.0945),(3.1935,.0945),(3.1955,.0950),(3.2140,.0880),(3.2380,.0822),(3.2550,.0801),(3.30,.0790),(3.60,.0762),(4.20,.0722),(4.690,.0690),(4.700,.0690),(4.700,.050),(4.700,0)],P(0,0,GZ),(0,-1,0),St,144,24)
    bk=cast('brake',St);paint_in(bk,M['bare'],lambda x,F,z,a,b,c:(np.hypot(x,z-GZ)<.0560)&(F>TF+5.262));paint_in(bk,M['toolsteel'],lambda x,F,z,a,b,c:(np.hypot(x,z-GZ)<.0530)&(F<=TF+5.262)&(F>TF+4.7));paint_in(bk,M['red'],lambda x,F,z,a,b,c:(np.hypot(x,z-GZ)>.0528)&(np.hypot(x,z-GZ)<.0600)&(b>.5)&(F>TF+5.285)&(F<TF+5.300))
    out=[g,bk,cyl('borehole',P(0,4.7006,GZ),(0,-1,0),.0505,.003,M['black'],48,.0005)];r=np.random.default_rng(6)
    # witness marks at the step and on the locking ring, scuffs
    for a in(.15,3.3): out.append(boxo('mark',frame(P(.1101*math.cos(a),3.135,GZ+.1101*math.sin(a)),D3(math.cos(a),0,math.sin(a)),(0,-1,0)),(.0022,.0012,.022),M['black'],0));out[-1]['lo']=0
    return out
def inner(M):
    I=M['ivory'];out=[];n=150;ss=[sL(1.28)+(sR(1.28)-sL(1.28))*k/n for k in range(n+1)];d0,d1=-.0802,-.0820;bm=bmesh.new();R=[]
    for s in ss:
        x,v,a,b=path(s);zr=zroof(v+b*d1)-.0262;zb=np.interp(v,[.600,.622,.77,.9],[1.8368,1.910,1.934,1.937])+.001;R.append([bm.verts.new(wp(s,z,d)) for z,d in((zb,d0),(zr,d0),(zr,d1),(zb,d1))])
    for A,B in zip(R,R[1:]):
        for k in range(4): bm.faces.new((A[k],A[(k+1)%4],B[(k+1)%4],B[k]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('in_wall',bm,I)
    for s,z,r in((sL(.592),2.298,.085),(sR(.458),2.299,.085),(sA(-135),2.292,0),(sA(-45),2.229,.110)): boolean(o,lathe('c',[(-.15,0),(-.15,r or .2562),(.02,r or .2562),(.02,0)],wp(s,z) if r else EH(),wn(s),None,64 if r else 128))
    grid(o,.05);wobble(o,.0008,5,3);sm(o,25);out.append(o)
    # roof underside in two leaves that meet at the bend, with the three openings
    pts=[path(s) for s in ss];pl=[(x-a*.082,v-b*.082) for x,v,a,b in pts];g=math.radians(9)
    rear=[(x,v) for x,v in pl if v<=.325];fr=[(x,v) for x,v in pl if v>.325 and v<1.09]
    xl=1.1982-.2586*.325-.0847;xr=1.2345-.364*.325-.0873;L_=[(x,v) for x,v in fr if x>0];R2=[(x,v) for x,v in fr if x<0]
    a=slab('in_roof',[P(x,v,ZR-.0252) for x,v in [(xl,.325)]+rear+[(-xr,.325)]],.0018,I);b=slab('in_roof_f',[P(x,v,zroof(v)-.0255) for x,v in [(L_[0][0]-.02*0,1.10)]+L_+[(xl,.325),(-xr,.325)]+R2+[(R2[-1][0],1.10)]],.0018,I)
    for q in(a,b):
        if q.data.polygons[0].normal.z>0 and 0: pass
    boolean(a,lathe('c',[(-.1,0),(-.1,.4245),(.1,.4245),(.1,0)],P(.545,-.422,ZR-.025),(0,0,1),None,96));boolean(a,prism('c',rrect(.500,.350,.100,12),-.1,.1,frame(P(-.653,-.098,ZR-.025),(0,0,1),D3(0,1,0)),None,0,2,0));boolean(a,lathe('c',[(-.1,0),(-.1,.1215),(.1,.1215),(.1,0)],P(-.550,-.760,ZR-.025),(0,0,1),None,64))
    out+=[a,b]
    # reveal of the loader's hatch as seen in 03/05: flame-cut edge of the roof plate painted ivory with fine upright grooves, polished lower corner, thin black seal line on top of it
    HF=frame(P(-.653,-.098,ZR),(0,0,1),D3(0,1,0));q=[(p.x,p.y) for p in smooth_path([Vector((x,y,0)) for x,y in rrect(.500,.350,.100,12)],.0030,True)];k=len(q);rng=np.random.default_rng(12);gv=[.0003+.0005*abs(noise.noise(Vector((i*.41,3,1))))+(.0007 if rng.random()<.10 else 0) for i in range(k)];bm=bmesh.new();R=[]
    for i,(x,y) in enumerate(q):
        l=math.hypot(x,y);t=Vector((q[(i+1)%k][0]-q[i-1][0],q[(i+1)%k][1]-q[i-1][1])).normalized();nx,ny=(t.y,-t.x) if t.y*x-t.x*y<0 else (-t.y,t.x);w=.0006*noise.noise(Vector((x*30,y*30,2)))
        R.append([bm.verts.new(HF@Vector((x+nx*d,h,y+ny*d))) for d,h in((-.004,.0006),(.0014+gv[i]*.6,.0006),(.0014+gv[i],-.0050),(.0014+gv[(i+1)%k]+.0002,-.0190),(.0012+gv[i]*.5,-.0246+w),(-.0002,-.0278+w),(-.0040,-.0276+w),(-.0050,-.0240))])
    for A,B in zip(R,R[1:]+R[:1]):
        for j in range(8): bm.faces.new((A[j],A[(j+1)%8],B[(j+1)%8],B[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);out.append(obj('hatch_reveal',bm,I,40))
    out.append(tube('hatch_line',[HF@Vector((x*.9960+.0004*noise.noise(Vector((x*40,y*40,7))),.0012,y*.9945)) for x,y in q[::3]],.0021,M['black'],8,smooth=False,closed=True))
    # flat hand-laid fillet between wall and roof: broad, low, tight ripples
    iw=lambda s,d,h:(lambda q:P(q[0]+q[2]*d,q[1]+q[3]*d,zroof(q[1]+q[3]*d)-.0268-h))(path(s));A_=[iw(s,-.0815,.024) for s in ss];B_=[iw(s,-.1060,-.0002) for s in ss];O_=[(-wn(s)-Vector((0,0,1))).normalized() for s in ss]
    for i,(c,d) in enumerate(((0,31),(31,58),(58,90),(90,121),(121,n))): out.append(seam('in_roof%d'%i,A_[c:d+1],B_[c:d+1],(lambda u,c=c:O_[min(n,c+int(u))]),(.0022,.0030,.0018,.0026,.0022)[i],I,110+i))
    out.append(edisc('in_ehole',[(.2460,-.0806),(.2556,-.0806),(.2556,-.0818)],I,False));return out+frontframe(M)      # bottom and flank of the hairline groove
def frontframe(M):
    """crew side of the gun opening, photos 01/18 and 03/06: cross beam and step of the roof plate (blocks, bolts, cable clips and the uprights beside the opening come from turret_in and gun_in)"""
    I=M['ivory'];out=[];z_=Vector((0,0,1));vb=1.0955;xl=lambda s,d=-.0815:path(s)[0]+path(s)[2]*d
    x0,x1=xl(sR(1.10))-.004,xl(sL(1.10))+.004;b=boxo('fr_beam',Matrix.Translation(P((x0+x1)/2,vb+.018,2.4490)),(x1-x0,.036,.0800),I,0);bevel(b,.0035,3);grid(b,.03);buckle(b,.0008,6,2,D3(0,1,0));sm(b,32);out.append(b)
    # the front roof plate steps down 15 mm ahead of the crew
    ve=1.030;xa=(xl(sR(.968)),xl(sL(.968)));xb=(xl(sR(ve)),xl(sL(ve)));zz=lambda v:zroof(v)-.0262;p=[(xa[0],.968),(xa[1],.968),(xb[1],ve),(xb[0],ve)];o=slab('fr_step',[P(x,v,zz(v)) for x,v in p],.0150,I);o=o if max(v.co.z for v in o.data.vertices)<zz(.968)+.001 else (bpy.data.objects.remove(o),slab('fr_step',[P(x,v,zz(v)) for x,v in p[::-1]],.0150,I))[1];bevel(o,.0030,2);grid(o,.05);sm(o,32);out.append(o)
    return out
def seam(name,A,B,out,bulge,mat,seed=0,pitch=.0058,rip=.0017,step=.0016,n=7,wander=.07,sink=.004):
    """broad flat seam between two edge lines with crescent ripples and restarts (same hand as hull_shell.seam)"""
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
PIVOTS={}
# lowest elevation (degrees) the barrel may take at a given traverse |yaw|: it must clear the air cleaners at the rear corners
# the lifting wires of the crew hatches, the cleaning rods on the hull edge and the filter hoses on the deck (measured mesh against mesh every 2.5 degrees)
ELEV_MIN=[[0,-8],[18,-8],[21,-5.75],[40,-5.75],[43,-3.75],[88,-3.75],[94,-5.5],[115,-5.5],[126,-5.5],[140,-2],[160,-2],[164,0],[180,0]]
def elev_min(yaw): return float(np.interp(abs((yaw+180)%360-180),*zip(*ELEV_MIN)))
INFO=dict(elev_max=15,elev_min=-8,elev_min_by_yaw=ELEV_MIN)
def build(M):
    sh,tree=shell(M);cu,h=cupola(M);ld,ll,lph=loader(M);es,el,(eph,et)=escape(M);out=sh+smoke(M)+cu+ld+fan(M)+es
    dig=digits(w=.0195)
    def side(u0,sg):     # digits read from the viewer's left: on the vehicle's left side that is the front
        f0,f1,z0,z1=TP.NUM_LEFT if sg>0 else TP.NUM_RIGHT
        def f(a,b):
            F=f1-(f1-f0)*a/.385 if sg>0 else f0+(f1-f0)*a/.385;ph=math.asin((F-TF)/R_);ph=ph if sg>0 else pi-ph;return P((R_+.05)*math.cos(ph),(R_+.05)*math.sin(ph),z0+b),D3(-math.cos(ph),-math.sin(ph),0)
        return f
    out+=[lay('num_l',dig,side(0,1),M['inkred'],tree),lay('num_r',digits(seed=5,w=.0180),side(0,-1),M['inkred'],tree)]
    T=lambda p:(p.x,-p.y,p.z);PIVOTS.update(cupola_lid=(T(h[0]),T(h[1])),loader_lid=(T(lph),(1,0,0)),escape_lid=(T(eph),T(et)))
    return dict(turret=out,turret_inner=inner(M),mantlet=gunmount(M),barrel=barrel(M),cupola_lid=cup_lid(M,h),loader_lid=ll,escape_lid=el,bin=rearbin(M,tree))
