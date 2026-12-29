"""T-34-85 No. 340: turret, mantlet and gun barrel outside. Castings come from full/turret_sdf.py (full/turret_npz/*.npz).
Local coordinates: x left, v forward from the turret axis (F = S.TURRET_F + v), z over the ground. Everything on a cast wall is placed by rays on the casting."""
from lib import *;import spec as S,types
_t=types.ModuleType('tsdf');_t.__file__=os.path.abspath('full/turret_sdf.py');exec(open('full/turret_sdf.py').read().split('def shell(h)')[0],_t.__dict__)
TF=S.TURRET_F;ZR=S.TURRET_ROOF_Z;GX,GZ=S.GUN_X,S.GUN_Z;TV=S.TRUNNION_V
VENTS=((-.292,-1.040),(.108,-1.040));VR=.202          # [M 12] domes of 340 (x,v), radius of the skirt; the drawing (S.VENTS_C, S.VENT_R) has them 30-40 mm further right and 20 mm wider
ANT=(.680,.030)                                     # [M 05, 11] antenna base of 340; drawing S.ANTENNA_C (.630,-.014)
import mats34 as _m34
OLD_MARKS=getattr(_m34,'STATE','used')=='old'      # present green coat (photos 08, 12): plain 340 and star; old grey coat (05, 09, 11): large 340, star, name
HEADS=True        # 340 has lost its MK-4 periscope heads: only the bases are left on the roof. True = heads fitted as on No. 35 / No. 101
P=lambda x,v,z:V(x,TF+v,z)
G=lambda x,v,z:V(x,TF+TV+v,GZ+z)                # gun frame: v along the bore from the trunnion, z from the bore axis
_src=open('full/turret_sdf.py').read()
_k=[l for l in _src.split('\n') if l.startswith(('PORT=','SLIT=','SLA=','BORE_R=','MW='))];exec('\n'.join(_k))        # shared places of the openings: PORT SLIT SLA S_RI BORE_R COAX SIGHT BOLTS MW OW OXC MR
def cast(name,mat,off=(0,0,0),ang=48):
    d=np.load(f'full/turret_npz/{name}.npz');v=d['v']+np.array(off,np.float32);f=d['f'];me=bpy.data.meshes.new(name);n=len(f);me.vertices.add(len(v));me.vertices.foreach_set('co',np.stack([v[:,0],-v[:,1],v[:,2]],1).astype(np.float32).ravel())
    me.loops.add(3*n);me.loops.foreach_set('vertex_index',f.ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,3*n,3));me.polygons.foreach_set('loop_total',np.full(n,3));me.update();me.validate();o=link(bpy.data.objects.new(name,me),mat)
    bm=bmesh.new();bm.from_mesh(me)
    if bm.calc_volume(signed=True)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    bm.to_mesh(me);bm.free();sm(o,ang);return o
def cyl(name,p,ax,r,h,mat,seg=24,b=.0012): return lathe(name,[(0,0),(0,r),(h-b,r),(h,r-b),(h,0)],Vector(p),ax,mat,seg,35)
def circ(cx,cy,r,n=64,a0=0,a1=2*math.pi): return [(cx+r*math.cos(a0+(a1-a0)*k/n),cy+r*math.sin(a0+(a1-a0)*k/n)) for k in range(n)]
FLAT=lambda z:frame(P(0,0,z),(0,0,1),(0,-1,0))        # local X = ?, Z = forward; see xy()
def xy(M,x,v):
    """2D coordinates in the horizontal frame M of the point (x,v)"""
    q=M.inverted()@P(x,v,0);return (q.x,q.z)
def flatprism(name,pts,z0,z1,mat,bev=0,seg=2,smooth=30):
    M=FLAT(0);return prism(name,[xy(M,x,v) for x,v in pts],z0,z1,M,mat,bev,seg,smooth)
def strip(name,prof,x0,x1,t,mat,bev=.0015):
    """sheet bent across the vehicle: profile [(v,z)] of its under side, from x0 to x1, thickness t"""
    n=len(prof);bm=bmesh.new();no=[]
    for i in range(n):
        a=prof[max(i-1,0)];b=prof[min(i+1,n-1)];d=Vector((b[0]-a[0],b[1]-a[1])).normalized();no.append((-d.y,d.x) if d.x>0 else (d.y,-d.x))
    lo=[[bm.verts.new(P(x,v,z)) for v,z in prof] for x in(x0,x1)];hi=[[bm.verts.new(P(x,v+a*t,z+b*t)) for (v,z),(a,b) in zip(prof,no)] for x in(x0,x1)]
    for i in range(n-1): bm.faces.new((lo[0][i],lo[0][i+1],lo[1][i+1],lo[1][i]));bm.faces.new((hi[0][i],hi[1][i],hi[1][i+1],hi[0][i+1]))
    for s in(0,1):
        for i in range(n-1): bm.faces.new((lo[s][i],hi[s][i],hi[s][i+1],lo[s][i+1]))
    for i in(0,n-1): bm.faces.new((lo[0][i],lo[1][i],hi[1][i],hi[0][i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat);bevel(o,bev,2,40);sm(o,35);return o
class Wall:
    """finds points on a casting"""
    def __init__(s,objs): s.b=rays(objs)
    def ray(s,p,d):
        d=Vector(d).normalized()
        for e in((0,0,0),(.0007,.0004,.0009),(-.0008,.0006,-.0005),(.0015,-.001,.002)):          # a ray through a mesh edge can slip through: try again beside it
            q,n,_,_=s.b.ray_cast(Vector(p)+Vector(e),d)
            if q is not None: return q,n
        return None,None
    def side(s,x_sign,v,z,off=0): q,n=s.ray(P(1.5*x_sign,v,z),(-x_sign,0,0));return q+n*off,n
    def rear(s,x,z,off=0): q,n=s.ray(V(x,TF-2.2,z),(0,-1,0));return q+n*off,n
    def down(s,x,v,off=0): q,n=s.ray(P(x,v,3.2),(0,0,-1));return q+n*off,n
    def near(s,p): q,n,_,_=s.b.find_nearest(Vector(p));return q,n
def blob(name,p,n,r,mat,seed,h=.45):
    """lumpy tack weld at the foot of a bar"""
    rng=np.random.default_rng(seed);bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1);M=frame(Vector(p)-Vector(n)*r*.15,n)
    for v in bm.verts: v.co=v.co*(1+.16*noise.noise(v.co*1.7+Vector((seed*3.1,0,0)))+.07*noise.noise(v.co*4.3+Vector((0,seed,0))));v.co=M@Vector((v.co.x*r,v.co.y*r*h,v.co.z*r))
    return obj(name,bm,mat,180)
def grabrail(name,W,a,b,out,r,mat,seed,bendy=.0,drop=.0,n=(None,None)):
    """bar whose two ends turn into the wall: a,b = wall points, out = clear distance"""
    (pa,na),(pb,nb)=a,b;d=(pb-pa).normalized();R=.030;A=pa+na*out+Vector((0,0,drop));B=pb+nb*out+Vector((0,0,drop));mid=A.lerp(B,.5)+(na+nb).normalized()*bendy
    pts=[pa-na*.012,pa+na*(out*.35)+Vector((0,0,drop*.3)),pa+na*(out*.80)+Vector((0,0,drop*.85))+d*.006,A+d*.024,A.lerp(mid,.5)+(na+nb)*bendy*.15,mid,mid.lerp(B,.5)+(na+nb)*bendy*.15,B-d*.024,pb+nb*(out*.80)+Vector((0,0,drop*.85))-d*.006,pb+nb*(out*.35)+Vector((0,0,drop*.3)),pb-nb*.012]
    return [tube(name,pts,r,mat,14,.009),blob(name+'w0',pa,na,r*1.75,mat,seed),blob(name+'w1',pb,nb,r*1.75,mat,seed+1)]
def loop(name,W,x,z,up,mat,seed,w=.084,hgt=.070,r=.0058):
    """U of round bar welded to the rear wall by both legs; up: closed end above"""
    s=1 if up else -1;L=[];pts=[];rng=np.random.default_rng(seed);k=[]
    for sx in(-1,1): p,n=W.rear(x+sx*w/2+rng.uniform(-.004,.004),z+rng.uniform(-.004,.004));k.append((p,n))
    (a,na),(b,nb)=k;U=Vector((0,0,s));t=lambda q,m,h,o:q+U*h+m*o;pts=[t(a,na,0,-.004),t(a,na,.012,.010),t(a,na,hgt*.55,.020),t(a,na,hgt*.88,.024)+(b-a)*.04,t(a,na,hgt,.026)+(b-a)*.22,t(b,nb,hgt,.026)+(a-b)*.22,t(b,nb,hgt*.88,.024)+(a-b)*.04,t(b,nb,hgt*.55,.020),t(b,nb,.012,.010),t(b,nb,0,-.004)]
    L=[tube(name,pts,r,mat,10,.006)];L+=[blob(name+f'w{i}',q+U*.006,m,r*2.4,mat,seed*7+i,.62) for i,(q,m) in enumerate(k)];return L
def ribs(name,P,ax,hw,mat,seed):
    """weld laid in short cross strokes: a low bead whose crests run across it"""
    rng=np.random.default_rng(seed);d=[0]
    for a,b in zip(P,P[1:]): d.append(d[-1]+(b-a).length)
    n=int(d[-1]/.0016);bm=bmesh.new();R=[];ph=0
    for i in range(n+1):
        t=d[-1]*i/n;k=min(max(int(np.searchsorted(d,t))-1,0),len(P)-2);f=(t-d[k])/(d[k+1]-d[k]);q=P[k].lerp(P[k+1],f);u=(P[k+1]-P[k]).normalized();up=ax.cross(u).normalized()
        if up.dot(q-G(q.x,0,0))<0: up=-up
        ph+=.0016/.0100*2*math.pi*rng.uniform(.75,1.25);e=min(1,.2+min(i,n-i)/3);c=(.0003+.0021*(.5+.5*math.cos(ph))**1.2*rng.uniform(.55,1.2))*e;w=hw*(1+.14*noise.noise(q*60+Vector((seed,0,0)))+.10*math.cos(ph))*(.6+.4*e)
        R.append([bm.verts.new(q+ax*x*w+up*z) for x,z in((-1,-.006),(-1,-.0022),(-.78,c*.55-.0006),(-.35,c),(.35,c*.95),(.78,c*.5-.0006),(1,-.0022),(1,-.006))])
    for a,b in zip(R,R[1:]):
        for k in range(8): j=(k+1)%8;bm.faces.new((a[k],a[j],b[j],b[k]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,50)
def flash(W,mat):
    """thin ragged flash left standing along the mould line"""
    A=np.r_[np.linspace(.335,math.pi,900),np.linspace(-math.pi,-.335,900)[1:]];bm=bmesh.new();R=[];keep=[];rng=np.random.default_rng(77)
    for a in A:
        z=float(_t.fold_z(a));d=Vector((math.sin(a),-math.cos(a),0));q,n=W.ray(P(0,_t.C0,z)+d*1.9,-d);h=noise.noise(Vector((a*9,0,3)))*1.1+noise.noise(Vector((a*46,5,0)))*.8+.42+rng.uniform(-.12,.12)
        if q is None: R.append(None);continue
        h=max(0,min(1.25,h));t=.0021*(1+.5*noise.noise(Vector((a*60,0,9))));m=Vector((n.x,n.y,0)).normalized();o=q+m*(.0005+.0052*h);z0=.0022*noise.noise(Vector((a*30,8,1)))
        R.append([bm.verts.new(c) for c in(q-m*.007+Z_*(z0+t*1.7),q+m*.0002+Z_*(z0+t*1.5),o+Z_*(z0+t*.5),o+Z_*(z0-t*.6),q+m*.0002+Z_*(z0-t*1.3),q-m*.007+Z_*(z0-t*1.5))])
    run=[]
    for r in R+[None]:
        if r is not None: run.append(r);continue
        if len(run)>2:
            for a,b in zip(run,run[1:]):
                for k in range(6): j=(k+1)%6;bm.faces.new((a[k],a[j],b[j],b[k]))
            bm.faces.new(run[0]);bm.faces.new(run[-1])
        else: [bm.verts.remove(v) for r_ in run for v in r_]
        run=[]
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj('flash',bm,mat,55)
Z_=Vector((0,0,1))
def drape(o,W,axis,off=.0007):
    """press a flat mark on the wall along `axis`"""
    d=Vector(axis).normalized()
    for v in o.data.vertices:
        q,n=W.ray(v.co-d*.5,d)
        if q is not None: v.co=q+n*off
    bm=bmesh.new();bm.from_mesh(o.data);bm.normal_update();bad=[f for f in bm.faces if f.normal.dot(d)>0];bmesh.ops.reverse_faces(bm,faces=bad);bm.to_mesh(o.data);bm.free();o.data.update();return o
def flatmark(name,poly,M,mat,edge=.012):
    """thin sheet cut to a 2D outline, meshed finely enough to be draped"""
    bm=bmesh.new();vs=[bm.verts.new(M@Vector((a,0,b))) for a,b in poly];bm.faces.new(vs);bm.normal_update()       # without the normal the cutter fills the notches of a star
    bmesh.ops.triangulate(bm,faces=bm.faces);A=abs(sum(a[0]*b[1]-b[0]*a[1] for a,b in zip(poly,poly[1:]+poly[:1])))/2;B=sum(f.calc_area() for f in bm.faces);assert abs(A-B)<.001*A,(name,'is not its outline',A,B)
    o=obj(name,bm,mat);o['lo']=0;return o
def digits(name,s,M,size,mat,W,axis,width=None,edge=.02,depth=.0004):      # FREESANS: where FreeSans Bold (or its three figures) lies on this computer
    o=text(name,s,M,size,mat,depth,os.environ.get('FREESANS','/usr/share/fonts/truetype/freefont/FreeSansBold.ttf'),width=width);bm=bmesh.new();bm.from_mesh(o.data);n=(M.to_3x3()@Vector((0,1,0))).normalized();bm.normal_update()
    bmesh.ops.delete(bm,geom=[f for f in bm.faces if f.normal.dot(n)<.5],context='FACES')
    for _ in range(7):
        e=[x for x in bm.edges if x.calc_length()>edge]
        if not e: break
        bmesh.ops.subdivide_edges(bm,edges=e,cuts=1);bmesh.ops.triangulate(bm,faces=bm.faces)
    bm.to_mesh(o.data);bm.free();drape(o,W,axis);o['lo']=0;return o
# =============================================================================================
_up=[p for p in S.TURRET_NOSE_PROFILE if p[1]>2.21][::-1]                                  # upper branch of the nose outline
def noseline(v): return float(np.interp(v,[p[0] for p in _up],[p[1] for p in _up]))
def roofline(off,n=220):
    """outline (x,v) of the roof plate, off inside the edge of the casting; closed by the straight front edge"""
    vf=S.TURRET_ROOF_FRONT_V-.012-.004;out=[]
    for s in(1,-1):
        a=np.linspace(0,math.pi,n);r=_t.rr_(a*s)-(off(a) if callable(off) else off);x,v=r*np.sin(a)*s,_t.C0+r*np.cos(a);k=v<vf;x,v=x[k],v[k];x0=float(np.interp(-vf,-np.r_[vf+.02,v],np.r_[x[0],x]));R=[(x0,vf)]+list(zip(x,v));out.append(R[:-1])
    m=_t.C0-float(_t.rr_(np.pi)+_t.rr_(-np.pi))/2+float(off(math.pi) if callable(off) else off);return out[0]+[(0.,m)]+out[1][::-1]
HEAD={}
def periscope(name,x,v,yaw,M,zb=ZR,rf=.108):
    """MK-4: bolted base ring with its sealing collar, turning head with the window, hinged flap behind"""
    L=[lathe(name+'base',[(-.004,.060),(-.004,rf),(.007,rf),(.0095,rf-.0025),(.0095,.082),(.019,.079),(.021,.076),(.021,.060)],P(x,v,zb),(0,0,1),M['green'],48,35,closed=True)]
    for q in ringpts(P(x,v,zb+.0085),(0,0,1),rf-.0125,6,.3): L+=hexbolt(name+'b',q,(0,0,1),M['green'],.009,washer=False)
    L.append(lathe(name+'plug',[(.004,0),(.004,.0605),(.012,.0605),(.012,0)],P(x,v,zb),(0,0,1),M['black'],40,35))
    if not HEADS: return L
    B=L;L=HEAD.setdefault({'mk4g':'head_gun','mk4l':'head_load','mk4c':'head_cdr'}[name],[])          # the turning head apart from its base
    R=Matrix.Rotation(math.radians(yaw),4,'Z');F_=Matrix.Translation(P(x,v,zb))@R
    h=lathe(name+'head',[(.006,0),(.006,.0585),(.070,.0585),(.083,.0555),(.0905,.047),(.0935,.030),(.094,0)],Vector((0,0,0)),(0,0,1),M['green'],48,40)
    boolean(h,boxo('c',Matrix.Translation(Vector((0,-.045,.056))),(.076,.060,.046),None,0));bevel(h,.0012,2,50);sm(h,40);h.data.transform(F_);L.append(h)
    g=boxo(name+'glass',F_@Matrix.Translation(Vector((0,-.0165,.056)))@Matrix.Rotation(math.radians(0),4,'X'),(.0745,.004,.0445),M['glass'],.0006);L.append(g)
    f=boxo(name+'flap',F_@Matrix.Translation(Vector((0,.0585,.052))),(.070,.005,.058),M['green'],.0015);L.append(f)
    for s in(-1,1): L.append(cyl(name+'pin',F_@Vector((s*.030-.007,.0605,.082)),R.to_3x3()@Vector((1,0,0)),.0045,.014,M['green'],12))
    L.append(tube(name+'spring',[F_@Vector((a,.0625,.082)) for a in(-.016,0,.016)],.0032,M['gunsteel'],8));return B
def vent(name,x,v,xcut,side,M,seed):
    """domed ventilator cover with low air slots; cut flat where it meets its neighbour"""
    R=VR;H=.146;zb=ZR-.0015;n=14;prof=[(0,R-.009),(0,R),(.048,R),(.052,R-.0015)]           # skirt, slots, then the dome [M rear]
    for i in range(1,n+1): t=i/n*math.pi/2;prof.append((.052+(H-.052)*math.sin(t),(R-.0015)*math.cos(t)**.94 if i<n else 0))
    inn=[(z-.007*(z>.055),max(r-.009,0)) for z,r in prof[2:]]
    d=lathe(name,prof[:-1]+[(H,0)]+[(a,b) for a,b in inn[::-1]],P(x,v,zb),(0,0,1),M['green'],96,40,closed=False);outward(d)
    bm=bmesh.new();bm.from_mesh(d.data);bmesh.ops.holes_fill(bm,edges=[e for e in bm.edges if e.is_boundary],sides=0);bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=1e-6);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(d.data);bm.free()
    for k in range(4):                                                       # four air slots of 52 degrees
        a=math.radians(55+k*90);n_=(math.sin(a),math.cos(a),0);pts=[P(x,v,0)+Vector((math.sin(a+t),math.cos(a+t),0))*r for r,ts in((R-.03,(-.454,0,.454)),(R+.03,(.454,.22,0,-.22,-.454))) for t in ts];pts=pts[:3]+pts[3:]
        bm=bmesh.new();lo=[bm.verts.new((q.x,q.y,zb+.022)) for q in pts];hi=[bm.verts.new((q.x,q.y,zb+.047)) for q in pts];bm.faces.new(lo[::-1]);bm.faces.new(hi)
        for i in range(len(pts)): j=(i+1)%len(pts);bm.faces.new((lo[i],lo[j],hi[j],hi[i]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);boolean(d,obj('c',bm))
    boolean(d,boxo('c',Matrix.Translation(P(xcut-side*.3,v,zb+.05)),(.6,.8,.3),None,0));bevel(d,.0016,2,40);sm(d,40)
    base=circ(x,v,R+.003,80);seg=[p for p in base if (p[0]-xcut)*side>.002];i0=max(range(len(seg)),key=lambda i:math.dist(seg[i],seg[i-1]));seg=seg[i0:]+seg[:i0]
    return [d,weld(name+'w',[P(a,b,ZR+.002) for a,b in seg],.011,M['green'],seed,curve=True)]
def stroke(name,P,w,mat,W,lift,closed=False):
    """brush stroke of width w laid on the casting along the 3D points P"""
    P=[Vector((x,-(TF+v),z)) for x,v,z in P];Q=[P[0]]
    for a,b in zip(P,P[1:]): k=max(1,int((b-a).length/.007));Q+=[a.lerp(b,i/k) for i in range(1,k+1)]
    n=len(Q);Q=[sum((Q[(i+d)%(n-1) if closed else min(max(i+d,0),n-1)] for d in(-2,-1,0,1,2)),Vector())/5 for i in range(n)];bm=bmesh.new();R=[]
    for i,q in enumerate(Q):
        a,b=(Q[(i-1)%(n-1)],Q[(i+1)%(n-1)]) if closed else (Q[max(i-1,0)],Q[min(i+1,n-1)]);c,m=W.near(q);u=(b-a).normalized().cross(m).normalized();h=w/2*(1+.05*noise.noise(q*55));r=[]
        for t in(-1,-.5,0,.5,1): e,m2=W.near(c+u*h*t);r.append(bm.verts.new(e+m2*lift))
        R.append(r)
    for a,b in zip(R,R[1:]):
        for k in range(4): bm.faces.new((a[k],a[k+1],b[k+1],b[k]))
    bm.normal_update();c=bm.faces[:] and next(iter(bm.faces));p,m=W.near(c.calc_center_median())
    if c.normal.dot(m)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    o=obj(name,bm,mat);o['lo']=0;return o
def oldmarks(M,W):
    """number, star and name of the old grey coat, traced from photos 05, 09, 11 by full/turret_marks.py"""
    import json;J=json.load(open('full/turret_npz/marks.json'));L=[stroke('mark',s['p'],s['w'],M['inkwhite'],W,.0006+.00006*(i%5),s['closed']) for i,s in enumerate(J['strokes'])]
    for s in J['stars']:
        P=[Vector((x,-(TF+v),z)) for x,v,z in s['p']];c=sum(P,Vector())/len(P)
        for nm,k,mat,off in(('starw',1,'inkwhite',.0007),('starr',.80,'red',.0013)):
            bm=bmesh.new();v0=bm.verts.new(c);vs=[bm.verts.new(c+(p-c)*k) for p in P]
            for i in range(len(vs)): bm.faces.new((v0,vs[i],vs[(i+1)%len(vs)]))
            for _ in range(4): bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.016],cuts=1);bmesh.ops.triangulate(bm,faces=bm.faces)
            for v in bm.verts: q,m=W.near(v.co);v.co=q+m*off
            bm.normal_update();f=next(iter(bm.faces));q,m=W.near(f.calc_center_median())
            if f.normal.dot(m)<0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
            o=obj(nm,bm,M[mat]);o['lo']=0;L.append(o)
    return L
def build(M):
    HEAD.clear();gr,gc,gw=M['green'],M['greencast'],M['greenworn'];T=[];shell=cast('shell',gc,(0,TF,0));W=Wall([shell]);T+=[shell,flash(W,gc)];vf=S.TURRET_ROOF_FRONT_V-.016
    (cx,cv),(lx,lv)=S.CUPOLA_C,S.LOADER_C;C=lambda x,v,z:P(cx+x,cv+v,z);pg,pl=S.PERI_GUN,S.PERI_LOAD
    # ---------------------------------------------------------------- roof plate and its weld
    RL=roofline(.021);roof=flatprism('roof',RL,ZR-S.T_TURRET_ROOF,ZR,gr,.002);Z=(0,0,1)
    HO=[(cx,cv,.322),(lx,lv,.262),(pg[0],pg[1],.062),(pl[0],pl[1],.062),(ANT[0],ANT[1],.016)]
    for x,v,r in HO: boolean(roof,cyl('c',P(x,v,ZR-.06),Z,r,.12,None,72 if r>.1 else 32,0))
    grid(roof,.12);sm(roof,32);T.append(roof)
    rw=weld('roof',[P(x,v,ZR-.0052) for x,v in roofline(.0175,260)],.0165,gc,3,closed=True,step=.0026);T.append(rw)
    for v in rw.data.vertices: v.co.z=ZR-.0052+(v.co.z-ZR+.0052)*(.50 if v.co.z>ZR-.0052 else 1.)          # ground nearly flush: on 340 hardly a rise to be seen along the roof edge
    # sheet over the slot above the mantlet, held by two bolted strips
    cz=lambda v:float(np.interp(v,[.60,.70,.883,1.00,1.16],[ZR+.0015,2.448,2.413,2.389,2.352]));cw=.420;pr=[(v,cz(v)) for v in np.linspace(.585,1.160,16)];T.append(strip('cover',pr,-cw,cw,.007,gr))           # [M 05, 09, 11] straight, not bent down as drawn
    for vv,sd in((.735,0),(.875,1)):
        a=cz(vv-.012)+.0065;b=cz(vv+.012)+.0065;T.append(strip('coverbar',[(vv-.0125,a),(vv+.0125,b)],-cw+.030,cw-.030,.0035,gr,.0010));sl=Vector((0,-(a-b)/.024,1)).normalized()
        for x in np.linspace(-.320,.320,6): T.append(lathe('coverb',[(-.002,0),(-.002,.0085),(.0012,.0080),(.0020,.0060),(.0020,0)],P(x,vv,(a+b)/2+.0034),sl,gr,20,35))
    # ---------------------------------------------------------------- cupola body
    cup=cast('cupola',gc,(cx,TF+cv,0));T.append(cup);WC=Wall([cup]);T.append(weld('cupola',[C(a,b,ZR-.001) for a,b in circ(0,0,S.CUPOLA_R+.003,150)],.020,gc,11,closed=True,step=.0026))
    zs=ZR+.047;zt=S.CUPOLA_TOP_Z
    for k in range(5):
        a=math.radians(SLA+72*k);n=Vector((math.sin(a),-math.cos(a),0));T.append(boxo('slitglass',frame(C(0,0,zs)+n*(S_RI+.012),n),(.168,.030,.046),M['glass'],.002))
    for a,z,sd in((math.radians(-168.5),zt-.046,1),(math.radians(84.6),zt-.046,2),(math.radians(-42),zt-.046,3)):                        # small wire eyes under the rim [M rear, 11]
        n=Vector((math.sin(a),-math.cos(a),0));q,m=WC.ray(C(0,0,z)+n*.6,-n);t=n.cross(Vector((0,0,1)));T.append(tube('eye',[q-m*.004+t*.024,q+m*.012+t*.024,q+m*.021+t*.013,q+m*.021-t*.013,q+m*.012-t*.024,q-m*.004-t*.024],.0032,gr,8,.004));T+=[blob('eyew',q+t*.024*s,m,.0075,gr,20+sd*2+s) for s in(-1,1)]
    # ---------------------------------------------------------------- loader's hatch rim
    T.append(lathe('hatchrim',[(-.0195,.2475),(-.0195,.2640),(.0055,.2640),(.0085,.2612),(.0085,.2505),(.0060,.2475)],P(lx,lv,ZR),Z,gr,96,35,closed=True));T.append(weld('hatchrim',[P(a,b,ZR+.0005) for a,b in circ(lx,lv,.2675,110)],.0075,gr,21,closed=True))
    hv=lv+S.LOADER_R+.022
    for s in(-1,1):                                                                          # hinge brackets on the roof
        x=lx+s*.082;b=boxo('hbr',Matrix.Translation(P(x,hv+.012,ZR+.017)),(.030,.066,.040),gr,.005,3);T.append(b);T.append(weld('hbr',[P(x-.017,hv+.047,ZR+.001),P(x+.017,hv+.047,ZR+.001)],.009,gr,31+s))
    T.append(cyl('hpin',P(lx-.106,hv,ZR+.026),(1,0,0),.0085,.212,M['gunsteel'],20))
    # ---------------------------------------------------------------- ventilators, both at the rear
    xm=(VENTS[0][0]+VENTS[1][0])/2;T+=vent('ventR',*VENTS[0],xm-.0012,-1,M,41)+vent('ventL',*VENTS[1],xm+.0012,1,M,42)
    for x,v in VENTS: T.append(lathe('ventgrille',[(-.004,0),(-.004,.165),(.026,.165),(.030,.160),(.030,0)],P(x,v,ZR),Z,M['black'],48,30))
    # ---------------------------------------------------------------- periscopes, antenna base
    T+=periscope('mk4g',*pg,8,M)+periscope('mk4l',*pl,-12,M);ax_,av=ANT
    T.append(lathe('antbase',[(-.004,0),(-.004,.052),(.006,.052),(.009,.049),(.010,.036),(.030,.0305),(.062,.0205),(.084,.0150),(.100,.0135),(.112,.0135),(.114,.011),(.114,0)],P(ax_,av,ZR),Z,gr,40,30))
    for q in ringpts(P(ax_,av,ZR+.0065),Z,.0445,4,.6): T+=hexbolt('antb',q,Z,gr,.006,washer=False)
    # ---------------------------------------------------------------- pistol port plugs
    pv,pz=PORT
    for s in(1,-1):
        q,n=W.side(s,pv+.075,pz);q=Vector((q.x,-(TF+pv),pz)) if q is not None else None;q0,_=W.near(q);X=Vector((s,0,0));n=(Vector((s*.965,-.24,0))).normalized();q=W.near(P(s*.95,pv+.05,pz))[0]
        q=Vector(P(s*(abs(q.x)+.012),pv,pz))
        T.append(lathe('plug',[(-.090,0),(-.090,.020),(-.012,.0262),(-.004,.030),(.000,.0400),(.004,.0418),(.010,.0405),(.017,.0340),(.022,.0240),(.0248,.0120),(.0255,0)],q,n,gc,40,40))
        T.append(tube('plugchain',[q-n*.088,q-n*.102+Vector((0,0,-.01)),q-n*.098+Vector((0,0,-.05)),q-n*.085+Vector((0,-.03,-.075))],.0030,M['gunsteel'],8))
    q,n=W.side(-1,SLIT[0]+.10,SLIT[1]);T.append(boxo('slitglassR',frame(P(-(abs(q.x)-.066),SLIT[0],SLIT[1]),n),(.150,.026,.050),M['glass'],.002))
    # ---------------------------------------------------------------- lifting hooks
    for s in(1,-1):
        (ha,hb),(hc,hd)=(((.722,2.388),(.779,2.262)) if s>0 else ((.633,2.380),(.648,2.272)));p,n=W.side(s,ha,hb);q2,n2=W.side(s,hc,hd);F_=Vector((0,-1,0))       # front: a thick bar bent into a hook, open below [M 05, 09, 11]
        out=lambda t:p.lerp(q2,t)+n.lerp(n2,t)*(.004+.030*min(1,t*1.8)**.8);T.append(tube('hookf',[p-n*.010+Vector((0,0,.006)),out(.10),out(.35),out(.65),out(.90),out(1.0)],lambda t:.0135 if t<.9 else .0135*(1-.30*(t-.9)/.1),gr,16,.007))
        up=(q2-p).normalized();sd=up.cross(n).normalized()
        for k in(-1,1):
            LN=[W.near(p.lerp(q2,t)+sd*k*(.0125+.002*t))[0]+n*.0012 for t in np.linspace(-.02,.62,9)];T.append(weld('hookfw',LN,.0145,gc,50+s*2+k,curve=True))
        T.append(blob('hookft',p+Vector((0,0,.004)),n,.017,gc,53+s,.6))
        p,n=W.near(P(s*.655,-1.050 if s>0 else -1.030,2.388 if s>0 else 2.402));h=Vector((n.x,n.y,0)).normalized();U=Vector((0,0,1));t=h.cross(U)          # rear: short wedge with an arched underside [M 09 + 12: right tip (-.685,-1.051,2.335), top (-.610,-1.019,2.451), the two rays meet within 13 mm]
        lean=lambda z:(-(z)*.34)
        poly=[(lean(.046)-.012,.046),(lean(.046)+.007,.049),(.072,-.049),(.0735,-.060),(.067,-.0675),(.059,-.0655),(.050,-.054),(.041,-.046),(lean(-.043)+.013,-.043),(lean(-.052)+.004,-.050),(lean(-.054)-.012,-.054)]
        MF=Matrix((h,-t,U)).transposed().to_4x4();MF.translation=p;T.append(prism('hookr',poly,-.0135,.0135,MF,gr,.004,3,40));T+=[blob('hookrw',p+U*.018+h*lean(.018)+t*.012*k,n,.020,gc,60+s+k,.55) for k in(-1,1)]
    # ---------------------------------------------------------------- hand rails and loops for lashing
    for s in(1,-1):
        zr,vb,dr=(2.260,-.985,.020) if s>0 else (2.276,-.930,.015);a=W.side(s,-.487,zr);b=W.side(s,vb,zr);T+=grabrail('rail',W,a,b,.052,.0105,gr,70+s*3,bendy=.004*s,drop=dr)          # [M 09, 12]
    T+=grabrail('railr',W,W.rear(.297,2.094),W.rear(-.180,2.082),.048,.0115,gr,80,bendy=-.003,drop=.020)
    for i,(x,xd,z,zd) in enumerate(((.397,.428,2.370,2.190),(.033,.025,2.378,2.199),(-.366,-.357,2.380,2.208))): T+=loop('loopu',W,x,z,True,gr,90+i,.082,.058)+loop('loopd',W,xd,zd,False,gr,95+i,.086,.062)
    # ---------------------------------------------------------------- marks cast in the rear wall, painted number and star
    MR=lambda x,z:frame(V(x,TF-1.6,z),(0,1,0));f=next(q for q in(os.environ.get('DEJAVU',''),'/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') if q and os.path.exists(q))
    for s,x,z,sz in(('25112',-.262,2.258,.175),('0',-.258,2.121,.195),('В',-.327,2.094,.112)):
        o=text('castno',s,MR(x,z),sz,gc,.010,f,width=.272 if len(s)>3 else None);bm=bmesh.new();bm.from_mesh(o.data)
        for vv in bm.verts:
            q,n=W.rear(vv.co.x,vv.co.z);out=vv.co.y>-(TF-1.6);vv.co=q+n*(.0028 if out else -.004)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();T.append(o)
    if OLD_MARKS: T+=oldmarks(M,W)
    else:
        for s in(1,-1):
            MS=lambda v,z:frame(P(s*1.3,v,z),(s,0,0));axis=(-s,0,0);T.append(digits('num','340',MS(.392 if s>0 else .300,2.270),.375,M['inkwhite'],W,axis,width=.495))
            for nm,R,mat in(('starw',.111,'inkwhite'),('starr',.090,'red')):              # size and place off photo 08 (its ten corners fit a regular star within 2 to 6 mm; there it leans 4 degrees, here it stands straight)
                v_=-.246 if s>0 else -.330;poly=[((R if k%2==0 else R*.382)*math.sin(k*math.pi/5),(R if k%2==0 else R*.382)*math.cos(k*math.pi/5)) for k in range(10)];o=flatmark(nm,poly,MS(v_,2.273),M[mat]);bm=bmesh.new();bm.from_mesh(o.data)
                for _ in range(4): bmesh.ops.subdivide_edges(bm,edges=[e for e in bm.edges if e.calc_length()>.018],cuts=1);bmesh.ops.triangulate(bm,faces=bm.faces)
                bm.to_mesh(o.data);bm.free();drape(o,W,axis,.0007 if nm=='starw' else .0013);T.append(o)
    # dust lip between collar and hull roof
    T.append(lathe('ringlip',[(-.0085,.905),(-.0085,.925),(.004,.925),(.004,.905)],P(0,0,S.TURRET_Z0),Z,M['black'],96,30,closed=True))
    D=dict(turret=T,turret_inner=inner(M,W,HO),cupola_ring=ring(M,C),cupola_lid=lid(M,C),loader_lid=loader(M,lx,lv,hv),mantlet=mask(M),barrel=barrel(M),antenna_rod=rod(M))
    import parts                                                              # turning heads of the MK-4 are groups of their own as soon as parts.py knows the names, else part of the roof / the cupola ring
    for g,L in HEAD.items(): D.setdefault(g if g in parts.FRAME else 'cupola_ring' if g=='head_cdr' else 'turret',[]).extend(L)
    return D
# ---------------------------------------------------------------- inside skin
def inner(M,W,HO):
    wh=M['white_in'];d=np.load('full/turret_npz/shell.npz');v,f=d['v']+np.array((0,TF,0),np.float32),d['f'];c=v[f].mean(1);x,vv,z=c[:,0],c[:,1]-TF,c[:,2];a=np.arctan2(x,vv-_t.C0);rho=np.hypot(x,vv-_t.C0);n=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]]);n/=np.linalg.norm(n,axis=1)[:,None]+1e-12
    if ((n*c)[:,:2].sum(1)*(rho>.93)).sum()<0: n=-n
    R=np.vectorize(lambda q,w:float(_t.plan_r(q,w)),otypes=[float])(a[::1],np.maximum(z,1.80)) if 0 else _t.rw_(a)*(1-np.clip((z-_t.ZK)/(ZR-_t.ZK),0,1))+_t.rr_(a)*np.clip((z-_t.ZK)/(ZR-_t.ZK),0,1)
    cen=np.stack([x,vv,z-2.1],1);inward=(n*cen).sum(1)<0;keep=(rho<R-.030)&(z<ZR-.026)&(z>1.655)&inward&~((vv>.62)&(np.abs(x-OXC)<OW+.006))
    keep&=~((np.abs(z-PORT[1])<.034)&(np.abs(vv-PORT[0])<.034)&(np.abs(n[:,2])<.3)&(np.abs(n[:,0])<.7))
    F_=f[keep];u,i=np.unique(F_,return_inverse=True);F_=i.reshape(-1,3);co=v[u];me=bpy.data.meshes.new('lining');me.from_pydata(np.stack([co[:,0],-co[:,1],co[:,2]],1).tolist(),[],F_.tolist());o=link(bpy.data.objects.new('lining',me),wh);bm=bmesh.new();bm.from_mesh(me)
    isl=[];seen=set();bm.verts.ensure_lookup_table()
    for s in bm.verts:
        if s.index in seen: continue
        st=[s];seen.add(s.index);L=[s]
        while st:
            q=st.pop()
            for e in q.link_edges:
                w=e.other_vert(q)
                if w.index not in seen: seen.add(w.index);st.append(w);L.append(w)
        isl.append(L)
    isl.sort(key=len);bmesh.ops.delete(bm,geom=[q for L in isl[:-1] if len(L)<400 for q in L],context='VERTS');bm.to_mesh(me);bm.free();n0=len(me.polygons)
    if n0>32000: m=o.modifiers.new('d','DECIMATE');m.ratio=32000/n0;apply(o,m)
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.normal_update();s=sum(fc.normal.dot(fc.calc_center_median()-P(0,0,2.1))*fc.calc_area() for fc in bm.faces)
    if s>0: bmesh.ops.reverse_faces(bm,faces=bm.faces)
    bm.normal_update()
    for q in bm.verts: q.co+=q.normal*.0030                                 # towards the crew
    bm.to_mesh(o.data);bm.free();m=o.modifiers.new('s','SOLIDIFY');m.thickness=.0050;m.offset=-1;apply(o,m);sm(o,50);L=[o]
    r=flatprism('liningroof',roofline(lambda a:_t.wall_t(a)-.010),ZR-S.T_TURRET_ROOF-.0035,ZR-S.T_TURRET_ROOF+.0015,wh,0)
    for x,v_,q in HO: boolean(r,cyl('c',P(x,v_,ZR-.06),(0,0,1),q+.0015,.12,None,72 if q>.1 else 32,0))
    J=[]                                                                     # weld between wall and roof, painted over
    for k in range(180):
        an=2*math.pi*k/180;d_=Vector((math.sin(an),-math.cos(an),0));q,_n=W.ray(P(0,_t.C0,ZR-.034),d_)
        if q is not None and (q-P(0,_t.C0,ZR-.034)).length<1.35: J.append(Vector((q.x,q.y,ZR-S.T_TURRET_ROOF-.0052))-d_*.0030)
    L.append(tube('liningjoint',J,lambda t:.0062+.0009*math.sin(t*640)+.0007*math.sin(t*1490),wh,8,smooth=False,closed=True))
    L.append(r);cx,cv=S.CUPOLA_C;c=lathe('liningcup',[(ZR-.024,S_RI-.0028),(S.CUPOLA_TOP_Z-.042,S_RI-.0028),(S.CUPOLA_TOP_Z-.042,S_RI+.0015),(ZR-.024,S_RI+.0015)],P(cx,cv,0),(0,0,1),wh,120,35,closed=True)
    for k in range(5): a=math.radians(SLA+72*k);nn=Vector((math.sin(a),-math.cos(a),0));boolean(c,boxo('c',frame(P(cx,cv,ZR+.047)+nn*S_RI,nn),(.150,.08,.036),None,0))
    L.append(c);return L
# ---------------------------------------------------------------- cupola: turning roof with the front segment, flap behind [R fig 38, 39]
HX,HV=.195,.052                       # hinges of the flap: +-x and v from the cupola's centre
def ring(M,C):
    gr=M['green'];zt=S.CUPOLA_TOP_Z-.030;Z=(0,0,1);O=C(0,0,zt);L=[]
    d=lathe('cupdisc',[(-.012,.306),(-.012,.322),(.0035,.328),(.0035,.3835),(-.006,.3860),(-.006,.3885),(.0105,.3885),(.0125,.3865),(.0135,.380),(.0165,.330),(.0175,.300),(.0190,0),(.0070,0),(.0060,.300)],O,Z,gr,128,40,closed=True);d.name='cupdisc';outward(d)
    M0=FLAT(0);cxy=[xy(M0,S.CUPOLA_C[0]+a,S.CUPOLA_C[1]+b) for a,b in [(.262*math.cos(t),min(HV-.046,.262*math.sin(t))) for t in(2*math.pi*k/90 for k in range(90))]]
    boolean(d,prism('c',cxy,zt-.05,zt+.06,M0,None,0));px,pv=S.PERI_CDR[0]-S.CUPOLA_C[0],S.PERI_CDR[1]-S.CUPOLA_C[1];boolean(d,cyl('c',C(px,pv,zt-.05),Z,.062,.12,None,40,0));L.append(d)
    d.data.materials.append(M['white_in'])                                       # its underside is part of the white inside
    for f in d.data.polygons:
        if f.normal.z<-.5 and (f.center-O).length<.33: f.material_index=len(d.data.materials)-1
    sm(d,40)
    L.append(lathe('cuprim',[(-.0010,.3870),(-.0020,.3880),(-.0020,.3925),(-.0008,.3940),(.0098,.3940),(.0112,.3925),(.0112,.3870)],O,Z,M['black'],128,40,closed=True))
    for q in ringpts(C(0,0,zt+.0150),Z,.352,14,.22): L+=[lathe('cupscrew',[(-.002,0),(-.002,.0085),(.0030,.0080),(.0042,.0055),(.0042,0)],q,Z,gr,16,40)]
    L+=[q for q in periscope('mk4c',S.CUPOLA_C[0]+px,S.CUPOLA_C[1]+pv,4,M,zt+.0178,.104)]
    for s in(-1,1):                                                          # fixed hinge halves
        for k in(-1,1): L.append(boxo('chinge',Matrix.Translation(C(s*HX+k*.026,HV-.004,zt+.027)),(.015,.052,.032),gr,.005,3))
        L.append(cyl('cpin',C(s*HX-.040,HV-.018,zt+.032),(1,0,0),.0068,.080,M['gunsteel'],18))
    # upright three-cornered stop with its rubber buffer: the open flap leans on it [R fig 39, M rear]
    MF=frame(C(0,HV+.003,zt),(0,-1,0));fx=lambda x:(MF.inverted()@C(x,HV+.003,zt)).x;L.append(prism('cstop',[(fx(a),b) for a,b in((-.088,.012),(.070,.012),(.066,.022),(-.074,.146),(-.084,.150),(-.088,.144))],-.004,.004,MF,gr,.0015,2))
    L.append(cyl('cbuffer',C(-.066,HV+.009,zt+.112),(0,1,0),.0115,.0135,M['rubber'],20,.002))      # pressed flat by the lid at its 98 degrees: longer it would come out of the other side
    L.append(cyl('cbufferw',C(-.066,HV+.0055,zt+.112),(0,-1,0),.0085,.0065,M['gunsteel'],16,.001));L.append(weld('cstop',[C(-.088,HV-.0035,zt+.0165),C(.070,HV-.0035,zt+.0165)],.008,gr,133))
    L.append(tube('ctorsion',[C(-HX-.03,HV-.018,zt+.032)]+[C(x,HV-.018,zt+.032) for x in(-.1,0,.1)]+[C(HX+.03,HV-.018,zt+.032)],.0050,M['gunsteel'],12))
    # inside: ball race, stop pawl
    L.append(lathe('crace',[(-.040,.284),(-.040,.312),(-.013,.312),(-.013,.292),(-.018,.284)],O,Z,M['white_in'],96,35,closed=True))
    for q in ringpts(C(0,0,zt-.028),Z,.2835,30): bmx=bmesh.new();bmesh.ops.create_uvsphere(bmx,u_segments=12,v_segments=8,radius=.0062);bmx.transform(Matrix.Translation(q));L.append(obj('cball',bmx,M['bare'],180))
    L.append(boxo('cpawl',Matrix.Translation(C(.235,.150,zt-.028)),(.026,.050,.024),M['gunsteel'],.004));L.append(cyl('cpawlk',C(.235,.150,zt-.040),(0,0,-1),.007,.045,M['gunsteel'],16));return L
def lock(at,x0,rk,h,dl,M):
    """lock of a turret lid [R fig 38, 39: scaled off the drawing, 0.68 mm to a dot]. at(x,r,d): x sideways, r out from the lid's middle to the lock, d down from the plate's underside.
    rk = where the key's hole is: under it the screw 20 of the latch 13; h = height of the body 10; dl = depth of the latch's upper face"""
    gr=M['green'];st=M['gunsteel'];a=lambda x,r,d:at(x0+x,r,d);X=Vector((1,0,0));dn=(a(0,0,1)-a(0,0,0)).normalized();O=a(0,0,0);F=frame(O,X);L=[]
    poly=lambda pts:[(-r,-d) for r,d in pts]                                   # profile in the lock's middle plane; frame's X looks forward, away from the lock
    r0,r1=rk-.071,rk+.0225;c=(r0+r1)/2;w=.020
    b=boxo('flock',Matrix.Translation(a(0,c,h/2-.0005)),(2*w,r1-r0,h+.001),gr,.0032,3);boolean(b,boxo('c',Matrix.Translation(a(0,r1,dl+.0060)),(.0275,.050,.0130),None,0));boolean(b,boxo('c',Matrix.Translation(a(0,rk+.004,h)),(.0095,.024,.012),None,0));sm(b,35);L.append(b)
    L.append(weld('flock',[a(-w-.001,r0-.001,.001),a(w+.001,r0-.001,.001),a(w+.001,r1-.004,.001)],.0085,gr,151));L.append(weld('flock',[a(-w-.001,r0-.001,.001),a(-w-.001,r1-.004,.001)],.0085,gr,152))
    n=rk+.0450;L.append(prism('flatch',poly([(r1-.040,dl),(n,dl),(n,dl+.0022),(n-.0105,dl+.0118),(r1-.040,dl+.0118)]),-.0130,.0130,F,M['steelin'],.0009,2))       # bevelled below: shutting the lid drives it in
    L.append(cyl('flscrew',a(0,rk,h-.007),dn,.0040,.0125,st,20,.0008))
    # pivot 19 with the handle 17, its coil spring 38 and the castle nut 18
    p=rk-.0110-.0045;L.append(cyl('flstud',a(0,p,h-.004),dn,.0052,.0305,st,20,.0010))
    H=[a(.0098*math.cos(t),p+.0098*math.sin(t),h+.0012+.0062*t/(2*math.pi*2.6)) for t in np.linspace(0,2*math.pi*2.6,70)];L.append(tube('flspring',H,.0012,st,8,smooth=False))
    e=h+.0085;mid=[(0,0),(.012,0),(.026,.0005),(.042,.0045),(.058,.0060),(.078,.0040),(.098,.0010),(.110,-.0015),(.1175,-.0055),(.1205,-.0115)];q=smooth_path([Vector((s,d,0)) for s,d in mid],.003);up=[];lo=[]
    for i,v in enumerate(q): t_=(q[min(i+1,len(q)-1)]-q[max(i-1,0)]).normalized();m_=Vector((-t_.y,t_.x,0))*.0024;up.append((p-(v+m_).x,e+(v+m_).y));lo.append((p-(v-m_).x,e+(v-m_).y))
    B=prism('flhandle',poly(up+lo[::-1]),-.0085,.0085,F,st,0);bm=bmesh.new();bm.from_mesh(B.data)
    for v in bm.verts:                                                          # broad at the hub, narrow at the grip
        s=(v.co-a(0,p,h)).length;k=1-.34*min(1,s/.11);v.co.x=a(0,0,0).x+(v.co.x-a(0,0,0).x)*k
    bm.to_mesh(B.data);bm.free();bevel(B,.0014,2,40);sm(B,40);L.append(B)
    L.append(lathe('flhub',[(-.0030,.0056),(-.0030,.0112),(-.0022,.0120),(.0024,.0120),(.0032,.0112),(.0032,.0056)],a(0,p,e),dn,st,40,35,closed=True))
    nut=lathe('flnut',[(0,.0050),(0,.0098),(.0008,.0104),(.0060,.0104),(.0066,.0098),(.0066,.0050)],a(0,p,e+.0034),dn,st,6,20,closed=True);L.append(nut);cr=lathe('flcrown',[(0,.0050),(0,.0088),(.0040,.0088),(.0046,.0082),(.0046,.0050)],a(0,p,e+.0099),dn,st,36,35,closed=True)
    for k in range(3): t=math.pi*k/3;boolean(cr,boxo('c',frame(a(0,p,e+.0099+.0036),(math.cos(t),math.sin(t),0)),(.0026,.030,.0044),None,0))
    sm(cr,35);L.append(cr);L.append(tube('flcotter',[a(-.0125,p,e+.0128),a(.0115,p,e+.0128),a(.0135,p+.0020,e+.0118)],.0010,st,8,.002));return L
def stop(at,x0,r,M):
    """the stop 8 the pawl of the hinge falls behind when the lid is up, welded to the plate [R fig 38, 39]"""
    return [boxo('fstop',Matrix.Translation(at(x0,r,.0045)),(.046,.022,.011),M['green'],.0022,2),weld('fstop',[at(x0-.022,r+.0115,.0008),at(x0+.022,r+.0115,.0008)],.0070,M['green'],155)]
def lid(M,C):
    gr=M['green'];zt=S.CUPOLA_TOP_Z-.030;Z=(0,0,1);R=.286;v0=HV-.030;pts=[(R*math.cos(t),R*math.sin(t)) for t in np.linspace(math.pi-math.asin(v0/R),2*math.pi+math.asin(v0/R),72)];z0,z1=zt+.0195,zt+.0300
    pts=[(a,b) for a,b in pts if b<=v0+1e-6];o=flatprism('flap',[(S.CUPOLA_C[0]+a,S.CUPOLA_C[1]+b) for a,b in pts],z0,z1,gr,.0035,3);grid(o,.05)
    for v in o.data.vertices:
        r=(v.co-C(0,-.10,v.co.z)).length;v.co.z+=.0055*max(0,1-(r/.27)**2)
    sm(o,35);L=[o]
    for s in(-1,1):                                                          # strap hinges welded on the flap
        L.append(boxo('fhinge',Matrix.Translation(C(s*HX,HV-.058,z1+.0045)),(.034,.090,.010),gr,.003));L.append(lathe('fknuckle',[(0,.0072),(0,.0125),(.001,.0135),(.033,.0135),(.034,.0125),(.034,.0072)],C(s*HX-.017,HV-.018,zt+.032),(1,0,0),gr,24,35,closed=True))
        L+=[q for k in(-.066,-.088) for q in rivet('friv',C(s*HX,HV+k,z1+.0092),Z,gr,.0065)]
    kx,kv=.001,-.259;L.append(lathe('fkey',[(-.004,0),(-.004,.026),(.0035,.0255),(.005,.023),(.005,.0125),(.0015,.012),(.0015,0)],C(kx,kv+.03,z1),Z,gr,32,35));L.append(boxo('fkeysq',Matrix.Translation(C(kx,kv+.03,z1+.0028)),(.0095,.0095,.004),M['gunsteel'],.0008))
    a=[C(-.055,-.05,z1+.004),C(-.055,-.05,z1+.022),C(-.040,-.05,z1+.032),C(.040,-.05,z1+.032),C(.055,-.05,z1+.022),C(.055,-.05,z1+.004)];L.append(tube('fgrip',a,.0055,gr,12,.006));L+=[blob('fgripw',p,(0,0,1),.011,gr,130+i,.5) for i,p in enumerate((a[0],a[-1]))]
    # inner side: the bare plate with its lock and the stop of the pawl, nothing else [R fig 36, 38]
    return L+lock(lambda x,r,d:C(x,-r,z0-d),kx,-kv-.03,.030,.0160,M)+stop(lambda x,r,d:C(x,-r,z0-d),0,-.006,M)
# ---------------------------------------------------------------- loader's round lid with one wide hinge in front
def loader(M,lx,lv,hv):
    gr=M['green'];Z=(0,0,1);R=S.LOADER_R;z=ZR+.0100;L=[lathe('lid',[(0,0),(0,R-.004),(.0035,R),(.0130,R),(.0165,R-.004),(.0185,R*.72),(.0195,0)],P(lx,lv,z),Z,gr,110,35)]
    L.append(lathe('lidlip',[(-.012,.2360),(-.012,.2440),(.002,.2440),(.002,.2360)],P(lx,lv,z),Z,gr,90,35,closed=True));L.append(lathe('lidseal',[(-.0010,.2510),(-.0010,.2590),(.0008,.2590),(.0008,.2510)],P(lx,lv,z),Z,M['rubber'],90,35,closed=True))
    b=boxo('lidstrap',Matrix.Translation(P(lx,hv-.062,z+.0225)),(.118,.128,.011),gr,.004,3);L.append(b);L.append(lathe('lidknuckle',[(0,.0090),(0,.0160),(.0015,.0175),(.1185,.0175),(.120,.0160),(.120,.0090)],P(lx-.060,hv,ZR+.026),(1,0,0),gr,28,35,closed=True))
    L.append(weld('lidstrap',[P(lx-.060,hv-.030,z+.018),P(lx-.060,hv-.127,z+.0185),P(lx+.060,hv-.127,z+.0185),P(lx+.060,hv-.030,z+.018)],.0085,gr,141))
    kx,kv=lx-.024,lv-.205;L.append(lathe('lidkey',[(-.002,0),(-.002,.028),(.0035,.0275),(.0055,.0245),(.0055,.0130),(.0018,.0125),(.0018,0)],P(kx,kv,z+.0175),Z,gr,32,35));L.append(boxo('lidkeysq',Matrix.Translation(P(kx,kv,z+.0205)),(.0100,.0100,.005),M['gunsteel'],.0008))
    a=[P(lx-.060,lv-.075,z+.014),P(lx-.060,lv-.075,z+.036),P(lx-.044,lv-.075,z+.047),P(lx+.044,lv-.075,z+.047),P(lx+.060,lv-.075,z+.036),P(lx+.060,lv-.075,z+.014)];L.append(tube('lidgrip',a,.0060,gr,12,.006));L+=[blob('lidgripw',p+Vector((0,0,.004)),(0,0,1),.012,gr,150+i,.5) for i,p in enumerate((a[0],a[-1]))]
    at=lambda x,r,d:P(lx+x,lv-r,z-d);return L+lock(at,kx-lx,lv-kv,.0445,.0315,M)+stop(at,0,-.206,M)      # "lock and stop like those of the cupola" [R p 58]: bare plate too
PIVOTS=dict(head_gun=((S.PERI_GUN[0],TF+S.PERI_GUN[1],ZR),(0,0,1)),head_load=((S.PERI_LOAD[0],TF+S.PERI_LOAD[1],ZR),(0,0,1)),head_cdr=((S.PERI_CDR[0],TF+S.PERI_CDR[1],S.CUPOLA_TOP_Z),(0,0,1)),loader_lid=((S.LOADER_C[0],TF+S.LOADER_C[1]+S.LOADER_R+.022,ZR+.026),(1,0,0)),cupola_lid=((S.CUPOLA_C[0],TF+S.CUPOLA_C[1]+HV-.018,S.CUPOLA_TOP_Z+.002),(1,0,0)),cupola_ring=((S.CUPOLA_C[0],TF+S.CUPOLA_C[1],ZR),(0,0,1)))
# ---------------------------------------------------------------- moving mask
def mask(M):
    gc,gr=M['greencast'],M['green'];m=cast('mantlet',gc,(0,TF+TV,GZ));L=[m];W=Wall([m]);F_=(0,-1,0)
    for i,(x,z) in enumerate(BOLTS):
        q,n=W.ray(G(x,1.0,z),(0,1,0));L+=hexbolt('mbolt',q-Vector(F_)*.001,F_,gr,.0195,washer=False,h=.024,rot=.4+i)
    for s in(-1,):                                                       # weld laid in cross strokes along the right edge of the mask, beside the cheek [M 09, outside/26]
        for a0,a1,sd in((-19,-13.5,1),(-9.5,23,2)):
            LN=[];xs=OXC+s*(MW-.0155)
            for a in np.radians(np.linspace(a0,a1,max(4,int((a1-a0)/2.2)))): q,n=W.near(G(xs,(MR+.004)*math.cos(a),(MR+.004)*math.sin(a)));LN.append(q+n*.0012)
            L.append(ribs('mrib',LN,Vector((1,0,0)),.0140,gc,160+sd+s))
    # moving inner shield that closes the slot behind the cheeks
    n=40;bm=bmesh.new();R0,R1,w=.196,.214,.455;A=[math.radians(-78+156*k/n) for k in range(n+1)];rr=[[bm.verts.new(G(x,r*math.cos(a),r*math.sin(a))) for a in A] for x in(-w,w) for r in(R0,R1)]
    for k in range(n): bm.faces.new((rr[1][k],rr[1][k+1],rr[3][k+1],rr[3][k]));bm.faces.new((rr[0][k],rr[2][k],rr[2][k+1],rr[0][k+1]));bm.faces.new((rr[0][k],rr[0][k+1],rr[1][k+1],rr[1][k]));bm.faces.new((rr[2][k],rr[3][k],rr[3][k+1],rr[2][k+1]))
    for k in(0,n): bm.faces.new((rr[0][k],rr[1][k],rr[3][k],rr[2][k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);s=obj('inshield',bm,M['white_in'],35)
    for x,z,r in((GX,0,BORE_R+.004),(COAX[0],COAX[1],.026),(SIGHT[0],SIGHT[1],.032)): boolean(s,cyl('c',G(x,.05,z),F_,r,.30,None,48,0))
    sm(s,35);L.append(s);L.append(lathe('sightglass',[(0,0),(0,.0205),(.004,.0205),(.004,0)],G(SIGHT[0],.262,SIGHT[1]),F_,M['glass'],32,35))
    return L
# ---------------------------------------------------------------- ZIS-S-53 barrel, starts at the trunnion plane (the breech ring follows behind it)
def barrel(M):
    gr=M['green'];Lm=S.MUZZLE_F-TF-TV;F_=(0,-1,0);v0=.02;r_=[(v0,.0990),(.62,.0985),(.70,.0975),(1.9,.0808),(Lm-.112,.0632),(Lm-.108,.0655),(Lm-.100,.0672),(Lm-.010,.0672),(Lm-.003,.0650),(Lm,.0605)]
    o=[(r_[0][0],.0425)]+r_+[(Lm,.0470),(Lm-.004,.0436)]
    n=24*6;D=.0425;rows=[(a,[b]*n) for a,b in [(r_[0][0],.0425)]+r_+[(Lm,.0480)]];tw=2*math.pi/(25*.085)
    for v in np.linspace(Lm-.0035,Lm-.62,46):
        ph=(Lm-v)*tw;rows.append((v,[D+(.0011 if ((k/6+ph*24/(2*math.pi))%1)<.60 else 0) for k in range(n)]))
    rows.append((Lm-.63,[D]*n));bm=bmesh.new();R=[]
    for v,rad in rows: R.append([bm.verts.new(G(GX+q*math.sin(2*math.pi*k/n),v,q*math.cos(2*math.pi*k/n))) for k,q in enumerate(rad)])
    # the grooves twist: keep the ring vertices on the groove edges instead of cutting across them
    for i,(v,rad) in enumerate(rows):
        if Lm-.625<v<Lm-.003:
            ph=(Lm-v)*tw
            for k in range(n):
                g,j=divmod(k,6);f=[0,.02,.30,.58,.60,.80][j];q=D+(.0011 if .01<f<.59 else 0);a=2*math.pi*(g+f)/24-ph;R[i][k].co=G(GX+q*math.sin(a),v,q*math.cos(a))
    st=[i for i,(v,_) in enumerate(rows) if v<Lm-.003 and v>Lm-.625 and i>8]
    ph=(.63)*tw
    for i,(v,rad) in enumerate(rows):
        if i>=st[-1]+1 or i==0:
            for k in range(n): g,j=divmod(k,6);f=[0,.02,.30,.58,.60,.80][j];a=2*math.pi*(g+f)/24-ph;R[i][k].co=G(GX+D*math.sin(a),v,D*math.cos(a))
        elif i<st[0]:
            for k in range(n): g,j=divmod(k,6);f=[0,.02,.30,.58,.60,.80][j];a=2*math.pi*(g+f)/24-(0 if i>=1 else ph);q=rad[k];R[i][k].co=G(GX+q*math.sin(a),v,q*math.cos(a))
    for a,b in list(zip(R,R[1:]))+[(R[-1],R[0])]:
        for k in range(n): j=(k+1)%n;bm.faces.new((a[k],a[j],b[j],b[k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);b=obj('barrel',bm,gr,28);b.data.materials.append(M['bare'])
    for p in b.data.polygons:
        c=p.center;rad=math.hypot(c.x-GX,c.z-GZ)
        if rad<.0465: p.material_index=1
    return [b]
def rod(M):
    x,v=ANT;Z=(0,0,1);z=ZR+.108;L=[lathe('rodfoot',[(0,0),(0,.0085),(.006,.0095),(.022,.0095),(.026,.0070),(.040,.0062),(.042,0)],P(x,v,z),Z,M['gunsteel'],20,35)];k=z+.036
    for i,(l,r) in enumerate(((.62,.0040),(.62,.0032),(.62,.0025),(.60,.0018))):
        L.append(lathe('rod',[(0,0),(0,r),(l,r*.94),(l+.002,r*.5),(l+.002,0)],P(x,v,k),Z,M['gunsteel'],12,35))
        if i: L.append(lathe('rodjoint',[(-.030,0),(-.030,r*1.2),(-.026,r*1.75),(.026,r*1.75),(.030,r*1.2),(.030,0)],P(x,v,k),Z,M['gunsteel'],14,35))
        k+=l
    return L
