"""Tiger 131, rear plate fittings + engine deck.  Groups: rear, deck, deck_hatch, hoses (hoses: hide them when the hatch opens).
Local coordinates everywhere: (x, d, o) = vehicle left +, distance DOWN the plate, distance OUT of the plate.
 RP rear plate (d = s, o = o of spec REAR_PLATE_FRAME) | DK deck (d = -F, o = z) | MG folded mudguard (d down the slope from its hinge)"""
from lib import *
import spec as S,mats
_c,_s=.9877,.1564
RPM=Matrix(((1,0,0,0),(0,_c,_s,2.482),(0,-_s,_c,1.847),(0,0,0,1)))
DKM=Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
_g=Vector((-.6443,-.7648))                      # mudguard slope in (F,z)
MGM=Matrix(((1,0,0,0),(0,-_g.y,_g.x,2.4058),(0,-_g.x,-_g.y,1.2151),(0,0,0,1)))
PIVOTS={'deck_hatch':((0,-2.043,1.838),(1,0,0))}
def layout(): return {'hoses':[Matrix()]}
class K:
    def __init__(s,M): s.M=M;s.R=M.to_3x3();s.Mx=M@Matrix(((0,1,0,0),(1,0,0,0),(0,0,1,0),(0,0,0,1)));s.Md=M@Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
    def p(s,x,d,o=0): return s.M@Vector((x,o,-d))
    def v(s,x,d,o): return s.R@Vector((x,o,-d))
    def P(s,L): return [s.p(*q) for q in L]
    def box(s,n,x,d,o,mat,bev=.002,seg=2,rot=0):
        M=s.M@Matrix.Translation(((x[0]+x[1])/2,(o[0]+o[1])/2,-(d[0]+d[1])/2))
        if rot: M=M@Matrix.Rotation(rot,4,'Y')
        return boxo(n,M,(abs(x[1]-x[0]),abs(o[1]-o[0]),abs(d[1]-d[0])),mat,bev,seg)
    def poly(s,n,pts,o0,o1,mat,bev=.002,seg=2): return prism(n,[(x,-d) for x,d in pts],o0,o1,s.M,mat,bev,seg)
    def side(s,n,pts,x0,x1,mat,bev=.002,seg=2): return prism(n,[(o,-d) for o,d in pts],x0,x1,s.Mx,mat,bev,seg)      # pts (o,d)
    def plan(s,n,pts,d0,d1,mat,bev=.002,seg=2): return prism(n,[(x,o) for x,o in pts],d0,d1,s.Md,mat,bev,seg)     # pts (x,o), extruded down the plate
    def tube(s,n,pts,r,mat,seg=12,**k): return tube(n,s.P(pts),r,mat,seg,**k)
    def lathe(s,n,prof,p,mat,a=(0,0,1),seg=40,smooth=32): return lathe(n,prof,s.p(*p),s.v(*a),mat,seg,smooth)
    def hex(s,p,mat,d=.012,a=(0,0,1),washer=True,h=None,rot=.3,stud=0,n='hex'):
        o=hexbolt(n,s.p(*p),s.v(*a),mat,d,washer,h,rot)
        if stud: o.append(lathe(n+'s',[(0,0),(0,d*.5),(stud-d*.12,d*.5),(stud,d*.38),(stud,0)],s.p(*p),s.v(*a),mat,14))
        return o
    def weld(s,pts,w,mat,seed=0,closed=False,curve=False): return weld('w',s.P(pts),w,mat,seed,closed,max(.0022,w*.2),curve)
FEM=Matrix(((1,0,0,0),(0,1,0,2.480),(0,0,1,1.807),(0,0,0,1)))          # the air cleaners hang plumb, not square to the sloping plate
RP,DK,MG,FE=K(RPM),K(DKM),K(MGM),K(FEM)
def rrect(x0,x1,d0,d1,r,n=5):
    q=[]
    for cx,cy,a in((x1-r,d1-r,0),(x0+r,d1-r,90),(x0+r,d0+r,180),(x1-r,d0+r,270)): q+=[(cx+r*math.cos(math.radians(a+90*i/n)),cy+r*math.sin(math.radians(a+90*i/n))) for i in range(n+1)]
    return q
def rpoly(P,r,n=5):
    """round the corners of a polygon; r number or list"""
    q=[];m=len(P)
    for i in range(m):
        a,b,c=(Vector(P[(i+j)%m]) for j in(-1,0,1));rr=r[i] if isinstance(r,(list,tuple)) else r;u=(a-b).normalized();v=(c-b).normalized();ang=u.angle(v)
        if rr<=0 or ang>3.1: q.append(tuple(b));continue
        t=min(rr/math.tan(ang/2),(a-b).length*.49,(c-b).length*.49)
        for k in range(n+1): w=k/n;q.append(tuple((b+u*t)*(1-w)**2+b*2*w*(1-w)+(b+v*t)*w*w))
    return q
def ell(cx,cy,r,n=24,r2=None,ph=0): return [(cx+r*math.cos(2*math.pi*k/n+ph),cy+(r2 or r)*math.sin(2*math.pi*k/n+ph)) for k in range(n)]
# ------------------------------------------------------------------ sheet metal with dents, tears and holes
def _in(P,u,v):
    c=np.zeros(u.shape,bool);n=len(P)
    for i in range(n):
        x0,y0=P[i];x1,y1=P[(i+1)%n]
        if y0==y1: continue
        c^=((y0>v)!=(y1>v))&(u<(x1-x0)*(v-y0)/(y1-y0)+x0)
    return c
def _near(P,u,v):
    best=np.full(u.shape,1e9);bu,bv=u.copy(),v.copy();n=len(P)
    for i in range(n):
        a=np.array(P[i]);b=np.array(P[(i+1)%n]);d=b-a;t=np.clip(((u-a[0])*d[0]+(v-a[1])*d[1])/(d@d+1e-15),0,1);x=a[0]+t*d[0];y=a[1]+t*d[1];e=(x-u)**2+(y-v)**2;m=e<best;best[m]=e[m];bu[m]=x[m];bv[m]=y[m]
    return bu,bv,np.sqrt(best)
def ragged(cx,cy,rx,ry,n=11,seed=0,j=.35):
    r=np.random.default_rng(seed);return [(cx+rx*math.cos(2*math.pi*(k+r.uniform(-.25,.25))/n)*r.uniform(1-j,1+j*.6),cy+ry*math.sin(2*math.pi*(k+r.uniform(-.25,.25))/n)*r.uniform(1-j,1+j*.6)) for k in range(n)]
def skin(name,f,us,vs,thick,mat,k=RP,holes=(),closed=False,curl=0.0,smooth=50):
    """f(u,v)->(x,d,o) arrays, outer face; holes = polygons in (u,v) metres; thickness goes inward (against the outside normal given by du x dv sign auto from centroid)"""
    U,V_=np.meshgrid(us,vs,indexing='ij');U=U.astype(float);V_=V_.astype(float);dead=np.zeros(U.shape,bool);cu=np.zeros(U.shape)
    for h in holes:
        i=_in(h,U,V_)
        if closed: pass
        bu,bv,e=_near(h,U,V_);U=np.where(i,bu,U);V_=np.where(i,bv,V_);dead|=i
        if curl: cu=np.maximum(cu,np.where(i,curl,curl*np.clip(1-e/.014,0,1)**2))
    x,d,o=f(U,V_);P=np.stack([x,o,-d],-1)
    a=np.gradient(P,axis=0);b=np.gradient(P,axis=1)
    if closed: a[0]=P[1]-P[-1];a[-1]=P[0]-P[-2]
    N_=np.cross(a,b);N_/=np.linalg.norm(N_,axis=-1,keepdims=True)+1e-12;c=P.reshape(-1,3).mean(0)
    if ((P-c)*N_).sum()<0: N_=-N_
    P=P+N_*cu[...,None];nu,nv=U.shape;Q=P-N_*thick;bm=bmesh.new();A=[[bm.verts.new(k.M@Vector(P[i,j])) for j in range(nv)] for i in range(nu)];B=[[bm.verts.new(k.M@Vector(Q[i,j])) for j in range(nv)] for i in range(nu)];E={}
    for i in range(nu if closed else nu-1):
        I=(i+1)%nu
        for j in range(nv-1):
            if dead[i,j] and dead[I,j] and dead[i,j+1] and dead[I,j+1]: continue
            q=((i,j),(I,j),(I,j+1),(i,j+1));bm.faces.new([A[m][n] for m,n in q]);bm.faces.new([B[m][n] for m,n in q[::-1]])
            for a_,b_ in zip(q,q[1:]+q[:1]):
                if (b_,a_) in E: del E[(b_,a_)]
                else: E[(a_,b_)]=1
    for (a_,b_) in E:
        try: bm.faces.new((A[b_[0]][b_[1]],A[a_[0]][a_[1]],B[a_[0]][a_[1]],B[b_[0]][b_[1]]))
        except ValueError: pass
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if not v.link_faces],context='VERTS');bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=2e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,smooth)
def warp(o,amp,scale,seed,n):
    """buckle a thin sheet along ONE direction: lib.wobble moves both faces along their own normals and squeezes 3 mm sheet through itself"""
    for v in o.data.vertices:
        q=v.co-n*v.co.dot(n);v.co+=n*amp*noise.noise(q*scale+Vector((seed,seed*.7,0)))
    o.data.update();return o
def cells(o,edge,k):
    """cut a flat plate with holes into square cells (clean, unlike subdividing big polygons)"""
    bm=bmesh.new();bm.from_mesh(o.data);vx,vy=k.v(1,0,0),k.v(0,1,0)
    for n in(vx,vy):
        t=[v.co.dot(n) for v in bm.verts];a,b=min(t),max(t);m=max(1,round((b-a)/edge))
        for i in range(1,m): bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=2e-5,plane_co=n*(a+(b-a)*(i+.013)/m),plane_no=n)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-5);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();return o
def G(u,v,cu,cv,ru,rv,a): return a*np.exp(-((u-cu)/ru)**2-((v-cv)/rv)**2)
def cone(u,v,cu,cv,ru,rv,a): return a*np.clip(1-np.sqrt(((u-cu)/ru)**2+((v-cv)/rv)**2),0,1)
def crease(u,v,a,b,w,h):
    """sharp fold along the line a-b, triangular section, fading at both ends"""
    a=np.array(a,float);d=np.array(b,float)-a;L=math.hypot(*d);t=((u-a[0])*d[0]+(v-a[1])*d[1])/L/L;q=np.abs((u-a[0])*d[1]-(v-a[1])*d[0])/L;return h*np.clip(1-q/w,0,1)*np.clip(1-np.abs(np.clip(t,-.3,1.3)-.5)*2+.55,0,1)
def pyr(u,v,A,B,C,h,P=None,soft=.12):
    """crushed sheet: triangle A,B,C pressed in to a point, with crisp fold lines"""
    P=P or ((A[0]+B[0]+C[0])/3,(A[1]+B[1]+C[1])/3);q=np.full(np.broadcast(u,v).shape,1e9)
    for a,b in((A,B),(B,C),(C,A)):
        n=(b[1]-a[1],a[0]-b[0]);q=np.minimum(q,((u-a[0])*n[0]+(v-a[1])*n[1])/((P[0]-a[0])*n[0]+(P[1]-a[1])*n[1]))
    q=np.clip(q,0,1);return h*np.where(q<soft,q*q/(2*soft),q-soft/2)
def fold(u,v,a,b,ws,wl,h):
    """one-sided buckle: steep on the left of a->b, long soft slope on the right"""
    dx,dy=b[0]-a[0],b[1]-a[1];L=math.hypot(dx,dy);t=((u-a[0])*dx+(v-a[1])*dy)/L/L;d=((u-a[0])*dy-(v-a[1])*dx)/L;return h*np.where(d>0,np.exp(-(d/wl)**2),np.exp(-(d/ws)**2))*np.exp(-np.clip(-t,0,9)**2*30-np.clip(t-1,0,9)**2*30)*(.55+.45*np.cos((np.clip(t,0,1)-.4)*2.2))
def nz(u,v,su,sv,seed): 
    f=lambda a,b: noise.noise(Vector((a*su+seed*3.1,b*sv+seed*1.7,seed*.9)))
    return np.vectorize(f)(u,v)
def cast(name,parts,mat,vox=.005,smooth=3,amp=.0012,scale=60,seed=0):
    """join solids and melt them into one lumpy sand casting"""
    o=parts[0]
    bm=bmesh.new()
    for q in parts: bm.from_mesh(q.data)
    bm.to_mesh(o.data);bm.free()
    for q in parts[1:]: bpy.data.objects.remove(q,do_unlink=True)
    m=o.modifiers.new('r','REMESH');m.mode='VOXEL';m.voxel_size=vox;m.adaptivity=0;apply(o,m)
    m=o.modifiers.new('s','SMOOTH');m.iterations=smooth;m.factor=.5;apply(o,m)
    if amp:
        o.data.update();N_=[v.normal.copy() for v in o.data.vertices]
        for v,n in zip(o.data.vertices,N_): v.co+=n*amp*(noise.noise(v.co*scale+Vector((seed,0,0)))+.7*noise.noise(v.co*scale*.22))
    o.name=name;o.data.materials.clear();o.data.materials.append(mat);o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons));outward(o);sm(o,180);return o
def chain(pts,mat,r=.0016,L=.016,W=.0085,seed=0):
    P=smooth_path(pts,.001);A=[0]
    for a,b in zip(P,P[1:]): A.append(A[-1]+(b-a).length)
    n=max(2,int(A[-1]/(L-2.2*r)));out=[]
    for i in range(n):
        t=(i+.5)/n*A[-1];j=min(range(len(A)),key=lambda q:abs(A[q]-t));j=min(max(j,1),len(P)-2);d=(P[j+1]-P[j-1]).normalized();u=d.orthogonal().normalized();w=d.cross(u);a=(i%2)*math.pi/2+.35+.25*math.sin(i*2.3+seed);u,w=u*math.cos(a)+w*math.sin(a),w*math.cos(a)-u*math.sin(a);q=[]
        for k in range(12):
            c,s_=math.cos(2*math.pi*k/12),math.sin(2*math.pi*k/12);q.append(P[j]+d*(math.copysign(max(0,(L-W)/2),c)*(abs(c)>.01)+c*W/2)+u*s_*(W/2-r))
        out.append(tube('chain',q,r,mat,6,closed=True,smooth=False))
    return out
# ================================================================== EXHAUST
XC={1:.3855,-1:-.369};STUDS=(.44,.61,.78)
def shieldmat(M):
    """rust-red scorched top fading into sand paint below: blend of the two registered shaders"""
    import mats2
    if 'shield' in M: return M['shield']
    m=mats2.coat('shield','8a7d58','7a6d4c',cast=.05,wear=1.0,primer='b9ad98',bare='9c8f80',dust=.2,rough=(.6,.8),spot=.7,streak=.3)
    s,col,r,me,out=mats.SOCK['shield'];co=s.n('TexCoord').outputs['Object'];z=s.n('SeparateXYZ',i={0:co}).outputs[2];n1=s.noise(co,3.1,4,.6);n2=s.noise(co,14,5,.65);n3=s.noise(s.n('Mapping',i={0:co,'Scale':(16,16,1.4)}).outputs[0],2,4,.6)
    h=s.m('ADD',z,s.m('MULTIPLY',s.m('SUBTRACT',n1,.5),.42));f=s.m('MULTIPLY',s.mr(h,1.16,1.50),.90)
    rust=s.mix(s.mr(n1,.38,.62),srgbx('6f5a54'),srgbx('866a60'));rust=s.mix(s.m('MULTIPLY',s.mr(n3,.50,.70),.55),rust,srgbx('4f4a47'));rust=s.mix(s.m('MULTIPLY',s.mr(n2,.55,.72),.40),rust,srgbx('9a7c70'));rust=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(h,1.72,1.98),s.mr(n2,.35,.62)),.7),rust,srgbx('5a5350'))
    c2=s.mix(f,col,rust);b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];s.t.links.new(c2,b.inputs['Base Color']);mats.SOCK['shield']=(s,c2,r,me,out);M['shield']=m;return m
def srgbx(h): return mats.srgb(h)
def exhaust(m,M):
    out=[];xc=XC[m];dk=M['exhaustblack'] if 'exhaustblack' in M else M['black'];cx=[xc-.2305,xc+.2305]
    # cast armoured base: two bolted flange strips, two winged side walls, a cup round the tube
    q=[]
    for sg in(-1,1):
        a=xc+sg*.2305
        fl=rpoly([(a-sg*.045,.362),(a+sg*.036,.368),(a+sg*.040,.40),(a+sg*.036,.685),(a+sg*.022,.70),(a+sg*.022,.722),(a+sg*.036,.735),(a+sg*.038,.80),(a+sg*.030,.832),(a-sg*.045,.838)],[0,.012,.02,.012,.01,.01,.012,.03,.012,0])
        q.append(RP.poly('b',fl,-.012,.020,dk,0))
        wing=rpoly([(-.01,.375),(.055,.365),(.090,.385),(.196,.575),(.208,.615),(.196,.66),(.04,.835),(-.01,.835)],[0,.02,.04,.05,.02,.05,.02,0])
        q.append(RP.side('b',wing,a-sg*.030,a-sg*.062,dk,0))
        q.append(RP.plan('b',[(a-sg*.020,.0),(a-sg*.05,.05),(a-sg*.07,.05),(a-sg*.07,.0)],.375,.83,dk,0))
        q.append(RP.lathe('b',[(-.02,0),(-.02,.024),(.012,.024),(.012,0)],(a-sg*.035,.615,.180),dk,(sg,0,0),24))
    q.append(RP.lathe('b',[(0,0),(0,.06),(.04,.125),(.10,.150),(.40,.150),(.43,.142),(.47,.138),(.47,0)],(xc,.86,.205),dk,(0,-1,0),48))
    q.append(RP.box('b',(xc-.18,xc+.18),(.41,.80),(-.01,.15),dk,0))
    out.append(cast('exh_base',q,dk,.0072,3,.0022,70,m));out[-1]['lo']=.05
    for sg in(-1,1):
        a=xc+sg*.2305
        for s_ in STUDS: out+=RP.hex((a,s_,.019),M['toolsteel'],.022,h=.018,rot=s_*7,stud=.034)
        out.append(RP.lathe('pin',[(0,0),(0,.019),(.007,.019),(.010,.015),(.010,0)],(a-sg*.024,.615,.180),M['rolled'],(sg,0,0),20));out.append(RP.box('slot',(a-sg*.016,a-sg*.0135),(.602,.628),(.1785,.1815),dk,.0005))
    # muffler tube, baffle
    ex=M['exhaust'];s0=.045
    out.append(RP.lathe('muffler',[(0,.10),(0,.1125),(.825-.045,.1125),(.80-.045+.03,.1165),(.80-.045+.044,.1165),(.80-.045+.048,.112),(.80-.045+.048,.052),(.80-.045+.062,.050),(.80-.045+.062,.046),(.45,.046),(.45,0)],(xc,.835,.205),ex,(0,-1,0),48));top=.835-.803
    for k in range(5):
        a=math.pi*.5+2*math.pi*k/5;x,o=xc+.0735*math.cos(a),.205+.0735*math.sin(a);out.append(RP.lathe('post',[(-.004,0),(-.004,.011),(.150,.011),(.150,0)],(x,top,o),ex,(0,-1,0),12));out+=RP.hex((x,top-.1555,o),ex,.013,(0,-1,0),stud=.018,rot=k)
    out.append(RP.lathe('baffle',[(0,0),(0,.094),(.0015,.0965),(.0045,.0965),(.006,.095),(.006,0)],(xc,top-.149,.205),ex,(0,-1,0),56))
    fl=RP.lathe('flap',[(0,0),(0,.048),(.004,.048),(.007,.03),(.007,0)],(xc,top-.035,.18),ex,(0,-.75,.66),32);out.append(fl);out.append(RP.box('flaparm',(xc-.007,xc+.007),(top-.050,top-.032),(.118,.182),ex,.002));out.append(RP.lathe('flappin',[(0,0),(0,.0050),(.100,.0050),(.100,0)],(xc-.050,top-.041,.1320),ex,(1,0,0),14))
    return out
def shield(m,M):
    """U-shaped sheet guard, battered as today"""
    mat=shieldmat(M);out=[];xc=.362*m;R=.2035;SS=(-.19,-.10,0,.24,.50,.65,.78,.92);DX=(.004,.000,.000,.002,-.002,.002,.004,.003) if m>0 else (-.014,-.008,-.004,.000,.003,.010,.019,.023);KW=(1.05,1.03,1.01,1.0,1.0,1.02,1.03,.99) if m>0 else (.985,.985,.98,.98,.975,.98,.975,.96);cxs=lambda s_:.362+np.interp(s_,SS,DX);kws=lambda s_:np.interp(s_,SS,KW);O0=.021;OC=.2415;SL=OC-O0;L=2*SL+math.pi*R;top,bot=-.200,.918;rng=np.random.default_rng(5+m)
    # u runs from the INBOARD plate edge round the back to the OUTBOARD edge
    na,nv=150,132;us=np.concatenate([np.linspace(0,SL,28)[:-1],np.linspace(SL,SL+math.pi*R,86),np.linspace(SL+math.pi*R,L,28)[1:]]);vs=np.linspace(0,1,nv)
    fu=L/2;nb=lambda s_: nz(s_,s_*0,38,1,m+4);
    def edges(u):
        t=top+.006*nz(u,u*0,9,1,2+m)+.003*nz(u,u*0,50,1,m);b=.862+.056*np.clip((u-SL*.8)/(.12),0,1)*np.clip((L-SL*.8-u)/.12,0,1)
        if m>0:
            t=t+cone(u,u*0,SL+.05,0,.022,1,.012)+cone(u,u*0,ub(.490,-.19),0,.020,1,.020)+cone(u,u*0,ub(.478,-.19),0,.012,1,.010)    # torn inboard corner, notch
            b=b-.004+.010*nz(u,u*0,34,1,7)+.006*nz(u,u*0,90,1,3)-.045*np.clip((u-fu-.05)/.22,0,1)
        else: b=b+.004*nz(u,u*0,30,1,9)
        return t,b
    def f(u,v):
        t,b=edges(u);s_=t+(b-t)*v;h=(s_-top)/(bot-top)
        x=np.where(u<SL,-R,np.where(u>L-SL,R,-R*np.cos((u-SL)/R)));o=np.where(u<SL,O0+u,np.where(u>L-SL,O0+(L-u),OC+R*np.sin(np.clip((u-SL)/R,0,math.pi))))
        back=np.sin(np.clip((u-SL)/R,0,math.pi));nx=np.where(u<SL,-1.,np.where(u>L-SL,1.,-np.cos((u-SL)/R)));no=np.where((u<SL)|(u>L-SL),0.,back)
        free=np.clip(u/.05,0,1)*np.clip((L-u)/.05,0,1)
        o=o-back*(.006*np.clip((h-.45)/.3,0,1)+.014*np.clip((h-.72)/.28,0,1)**1.4)
        q=.0032*(np.exp(-((s_-.188)/.0075)**2)+np.exp(-((s_-.208)/.0075)**2))*(1 if m>0 else .45)
        q=q+free*(.0085*nz(u,s_,5.5,1.9,3*m+5)+.0040*nz(u,s_,15,6,m+8)+.0012*nz(u,s_,45,30,m))
        w=.5*(1+np.tanh((u-fu)/.05))
        if m>0:      # LEFT shield
            q=q+.010*np.clip((-.02-s_)/.18,0,1)*(1-w)*free+.012*np.clip((-.02-s_)/.18,0,1)*w*free          # flared mouth
            q=q-G(u,s_,fu-.03,-.02,.11,.09,.010)-G(u,s_,fu+.12,.62,.09,.16,.009)-G(u,s_,fu-.13,.50,.07,.13,.007)+G(u,s_,fu-.02,.45,.06,.25,.005)
            q=q-crease(u,s_,(fu+.17,.50),(fu+.02,.62),.04,.007)-crease(u,s_,(fu-.12,.60),(fu+.04,.78),.05,.009)+crease(u,s_,(fu+.10,.66),(fu-.04,.86),.035,.006)-crease(u,s_,(fu+.16,.80),(fu-.02,.88),.03,.007)-crease(u,s_,(fu+.20,-.02),(fu+.16,.08),.03,.012)-crease(u,s_,(fu+.13,.0),(fu+.17,.06),.025,.009)-G(u,s_,fu+.18,.03,.05,.05,.010)
            q=q-w*.022*np.clip((s_-.76)/.17,0,1)**1.5*free-G(u,s_,fu-.15,.86,.05,.05,.010)
            for i in range(9): q=q-cone(u,s_,fu+rng.uniform(-.24,.24),rng.uniform(-.1,.85),rng.uniform(.012,.03),rng.uniform(.012,.03),rng.uniform(.002,.005))
        else:        # RIGHT shield
            q=q-G(u,s_,fu-.05,.02,.12,.12,.014)-crease(u,s_,(fu+.17,.02),(fu+.11,.42),.05,.016)+crease(u,s_,(fu+.21,.05),(fu+.18,.50),.03,.008)-G(u,s_,fu+.17,.18,.06,.09,.018)
            q=q-G(u,s_,fu+.02,.44,.12,.10,.010)-crease(u,s_,(fu+.10,.40),(fu-.12,.50),.05,.008)-G(u,s_,fu-.14,.75,.10,.12,.009)-crease(u,s_,(fu+.20,.52),(fu+.16,.86),.045,.013)-crease(u,s_,(fu-.17,.0),(fu-.14,.30),.04,.010)
            for i in range(9): q=q-cone(u,s_,fu+rng.uniform(-.24,.24),rng.uniform(-.1,.85),rng.uniform(.012,.03),rng.uniform(.012,.03),rng.uniform(.002,.005))
        x=x+nx*q;o=np.maximum(o+no*q,O0*.9)
        return m*(cxs(s_)+x*kws(s_)),s_,o
    # holes are given in (u, s); convert s to the 0..1 parameter
    pv=lambda P:[(u,(s_-top)/(bot-top)) for u,s_ in P];ub=lambda x,s_=.4: SL+R*math.acos(max(-1,min(1,-(x*m-cxs(s_))/R/kws(s_))))    # x on the plate -> u on the half round back
    cutr=lambda a,b,c: [(-.2,a),(.012,a),(.05,a+.02),(.105,.50),(.172,.585),(.182,.625),(.165,.675),(.10,.745),(.045,b),(-.2,b)]
    H=[pv(cutr(.372,.838,0)),pv([(L-u,s_) for u,s_ in cutr(.372,.838,0)])]
    if m>0: H+=[pv(ragged(ub(.229,.75),.762,.012,.011,9,3)),pv(ragged(ub(.189,.37),.374,.007,.010,8,4)),pv([(L-.19,.77),(L-.155,.755),(L-.13,.80),(L-.15,.835),(L-.17,.80)]),pv(ragged(fu+.17,.845,.022,.010,9,6))]
    else: H+=[pv([(ub(x+.010,.08),s_-.002) for x,s_ in((-.355,.045),(-.375,.058),(-.40,.042),(-.445,.044),(-.462,.075),(-.452,.100),(-.42,.098),(-.402,.125),(-.375,.112),(-.352,.115),(-.366,.082))]),pv(ragged(ub(-.482,.49),.495,.026,.014,11,2)),pv(ragged(ub(-.291,.55),.558,.0085,.016,9,4)),pv(ragged(ub(-.452,.31),.314,.007,.007,8,5)),pv([(.045,.07),(.062,.085),(.060,.13),(.072,.165),(.048,.15),(.036,.11)])]
    o=skin('shield',f,us,vs,.0028,mat,RP,H,curl=.004);out.append(o)
    # flat bolt strips on the three welded blocks
    for sg in(-1,1):
        e=xc+sg*.205;b=XC[m]+sg*.2305;a0,a1=sorted((e-sg*.006,b+sg*.016))
        out.append(RP.box('strip',(a0,a1),(-.030,.368),(.0205,.0245),M['exhaustblack'],.001));out.append(RP.box('strip',(a0,a1),(.835,.885),(.0205,.0245),M['exhaustblack'],.001))
        for s_ in(.025,.345,.858):
            out.append(RP.box('block',(b-.019,b+.019),(s_-.021,s_+.021),(-.002,.0207),M['rolled'],.003));out+=RP.hex((b,s_,.0243),M['toolsteel'],.011,rot=s_*9,stud=.012)
        out.append(RP.weld([(b+sg*.021,.004,.002),(b+sg*.021,.046,.002)],.007,M['rolled'],3))
    return out
# ================================================================== FEIFEL
FXO=.195
def feifel(m,M):
    FE=K(FEM@Matrix.Translation((0,0,-.010 if m>0 else 0)))
    sh=M['feifel'];out=[];X=1.243;xi,xo=X-.158,X+.158;P=lambda x: m*x;dX=0 if m>0 else -.006;st=M['steel']
    # upper cylinders: u = arc length, u=0 inboard, going over the REAR to outboard
    def cyl(xc,r,s0,s1,holes,dfn,name):
        us=np.linspace(0,2*math.pi*r,151)[:-1];vs=np.linspace(s0,s1,30)
        def f(u,s_):
            a=u/r;q=.0008*nz(u,s_,9,9,xc)+dfn(u,s_);rx=(r if m>0 or xc<X else .1275);return P(xc-0-(rx+q)*np.cos(a)),s_+0*u,FXO+(r+q)*np.sin(a)
        return skin(name,f,us,vs,.0022,sh,FE,holes,True,.002)
    r=.1300;U=lambda deg: math.radians(deg)*r        # deg 0 inboard, 90 rear, 180 outboard, 270 plate side
    if m<0:
        din=lambda u,s_: -crease(u,s_,(U(24),-.20),(U(30),-.09),.014,.006)-G(u,s_,U(60),-.17,.05,.03,.002)-fold(u,s_,(U(214),-.203),(U(272),-.170),.009,.032,.012)-crease(u,s_,(U(262),-.176),(U(300),-.206),.014,.007)-G(u,s_,U(236),-.196,.04,.016,.006)
        def dout(u,s_):
            q=-G(u,s_,U(118),-.185,.05,.022,.006)-crease(u,s_,(U(140),-.195),(U(150),-.12),.016,.004)-cone(u,s_,U(165),-.17,.03,.04,.008)-G(u,s_,U(95),-.12,.05,.02,.004)
            q=q-pyr(u,s_,(U(186),-.150),(U(256),-.205),(U(226),-.080),.018,(U(228),-.152))-fold(u,s_,(U(212),-.108),(U(258),-.176),.010,.034,.009)-crease(u,s_,(U(262),-.214),(U(300),-.186),.018,.008)-G(u,s_,U(203),-.205,.030,.018,.007)     # outboard and front side: one deep buckle, torn in its middle
            return q-crease(u,s_,(U(196),-.09),(U(232),-.10),.016,.005)+.0022*nz(u,s_,13,12,8)*np.clip((u-U(150))/.05,0,1)
        ho=[[(U(d),s_) for d,s_ in((66,-.203),(72,-.2052),(94,-.2055),(105,-.205),(107,-.192),(101,-.173),(97,-.164),(90,-.169),(82,-.178),(72,-.187),(66,-.194))],[(U(d),s_) for d,s_ in((22,-.198),(30,-.198),(31,-.186),(27,-.176),(21,-.182))],[(U(d),s_) for d,s_ in((236,-.180),(240,-.176),(245,-.181),(250,-.177),(247,-.171),(249,-.160),(251,-.147),(247,-.146),(244,-.158),(241,-.167),(236,-.171))]];hi=[]
    else:
        din=lambda u,s_: -crease(u,s_,(U(52),-.20),(U(66),-.13),.022,.010)-G(u,s_,U(100),-.19,.05,.02,.005)
        def dout(u,s_):
            q=.030*np.sin(np.clip(u/r,0,math.pi))-G(u,s_,U(120),-.15,.12,.05,.006)     # the drum bulges 30 mm to the rear: 01/09, 01/10, 01/13 and 137 agree
            for a,b,ws,wl,h in(((78,-.215),(86,-.095),.012,.045,.013),((112,-.215),(104,-.130),.013,.040,.010),((128,-.12),(112,-.215),.014,.05,.010),((176,-.205),(158,-.12),.016,.06,.011),((205,-.10),(190,-.20),.010,.05,.010)): q=q-fold(u,s_,(U(a[0]),a[1]),(U(b[0]),b[1]),ws,wl,h)
            q=q-pyr(u,s_,(U(86),-.215),(U(118),-.215),(U(98),-.165),.010)
            return q-crease(u,s_,(U(215),-.20),(U(205),-.10),.035,.008)-fold(u,s_,(U(232),-.182),(U(182),-.118),.010,.038,.008)-crease(u,s_,(U(262),-.10),(U(224),-.092),.014,.006)+.0030*nz(u,s_,15,12,6)
        ho=[ragged(U(243),-.131,.0095,.0085,9,2,.5)];hi=[]
    out.append(cyl(xi,r,-.206,-.072,hi,din,'cyl_in'));out.append(cyl(xo,r,-.206,-.072,ho,dout,'cyl_out'))
    # lids: flat sheet with a rolled rim that follows the crushed cylinder
    for xc,dfn,nm in((xi,din,'lid_in'),(xo,dout,'lid_out')):
        ang=np.linspace(0,2*math.pi,97)[:-1];rad=np.array([0,.045,.060,.063,.066,.095,.119,.1280,.1308,.1318,.1316,.1303]);hgt=np.array([.209,.209,.2095,.2105,.2095,.2092,.2090,.2088,.2095,.2100,.2005,.2000])
        def f(a,j,xc=xc,dfn=dfn):
            i=np.round(j).astype(int);rr=rad[i];u=a*r;d_=dfn(u,-.193+0*u)*(rr/.13)**3;h=hgt[i]+(.010*np.exp(-((a-math.radians(78))/.55)**2-((rr-.105)/.045)**2) if m<0 and xc==xo else 0)+(.0022*nz(np.cos(a)*rr,np.sin(a)*rr,16,16,xc+m)+(.004 if m>0 and xc==xo else .001)*nz(u,u*0,14,1,3+m)*(rr/.13)**2);rr=rr+d_;return P(xc-0-rr*np.cos(a)*(1 if m>0 or xc<X else .98)),-h,FXO+rr*np.sin(a)
        rad[0]=.0005;out.append(skin(nm,f,ang,np.arange(len(rad)),.0018,sh,FE,(),True))
    # link pipe between the cylinders
    out.append(FE.lathe('link',[(0,0),(0,.066),(.018,.054),(.034,.053),(.036,.057),(.040,.057),(.042,.053),(.056,.054),(.076,.066),(.076,0)],(P(xi+.120),-.145,FXO),sh,(m,0,0),40))
    # oval chamber
    HL,HR=.1595 if m>0 else .1525,.1555;Lc=2*math.pi*HR+4*HL;q0=2*HL;q1=math.pi*HR       # u: 0 = plate side inboard .. start at inboard end point
    def oval(u,R_,hl=HL):
        # u from the inboard extreme over the rear side to outboard and back along the plate side
        t=np.mod(u,Lc);a=t/HR;x=np.zeros_like(t);o=np.zeros_like(t)
        A=t<q1/2;B=(t>=q1/2)&(t<q1/2+q0);C=(t>=q1/2+q0)&(t<q1*1.5+q0);D=(t>=q1*1.5+q0)&(t<q1*1.5+2*q0);E=t>=q1*1.5+2*q0
        th=np.where(A,a,np.where(C,(t-q1/2-q0)/HR+math.pi/2,np.where(E,(t-2*q0)/HR,0)))
        x=np.where(A|E,-hl-R_*np.cos(th),np.where(C,hl-R_*np.cos(th),np.where(B,-hl+(t-q1/2),hl-(t-1.5*q1-q0))));o=np.where(A|C|E,R_*np.sin(th),np.where(B,R_,-R_));return x,o
    ur=lambda x: q1/2+(x-(X+dX-HL)) ;uo=lambda deg: q1/2+q0+math.radians(deg)*HR       # rear face at x ; outboard end, deg 0 = rear, 90 = outboard
    if m<0:
        dc=lambda u,s_: -fold(u,s_,(uo(36),-.060),(uo(88),.010),.011,.040,.010)-crease(u,s_,(uo(120),-.05),(uo(96),.055),.020,.006)-G(u,s_,ur(1.33),.045,.05,.03,.005)-G(u,s_,ur(1.12),.02,.12,.05,.004)-crease(u,s_,(ur(1.06),-.05),(ur(1.075),.08),.03,.005)-G(u,s_,uo(60),.03,.05,.05,.004)+.0015*nz(u,s_,6,8,2)
        hc=[[(ur(x),s_) for x,s_ in((1.130,-.0745),(1.112,-.067),(1.092,-.063),(1.075,-.055),(1.066,-.044),(1.054,-.038),(1.046,-.044),(1.040,-.058),(1.050,-.071),(1.09,-.0748))],ragged(ur(1.407),.080,.016,.0065,11,7)]
    else:
        def dc(u,s_):
            q=-fold(u,s_,(uo(28),-.066),(uo(78),.022),.016,.062,.016)-fold(u,s_,(uo(-14),.070),(uo(24),-.066),.017,.050,.011)
            q=q-fold(u,s_,(uo(-30),.078),(uo(-20),-.03),.014,.030,.009)-G(u,s_,uo(22),.02,.085,.045,.014)+G(u,s_,uo(30),.062,.09,.022,.006)-fold(u,s_,(uo(112),-.04),(uo(92),.06),.018,.05,.008)-fold(u,s_,(uo(140),-.060),(uo(66),-.030),.010,.030,.013)-crease(u,s_,(uo(66),-.030),(uo(118),.034),.018,.009)-crease(u,s_,(uo(84),-.066),(uo(150),-.052),.012,.007)-G(u,s_,ur(1.02),-.02,.05,.04,.004)-crease(u,s_,(ur(1.0),.02),(ur(1.03),.09),.02,.003)
            return q+.0014*nz(u,s_,7,8,4)
        hc=[]
    us=np.linspace(0,Lc,256)[:-1];vs=np.linspace(-.0755,.0985,34)
    def f(u,s_):
        q=dc(u,s_);x,o=oval(u,HR+q);w=.0022*nz(u,u*0,10,1,5+m)*(1 if m>0 else .5);return P(X+dX+x),s_+w*np.where(s_<0,1,.4),FXO+o
    out.append(skin('chamber',f,us,vs,.0022,sh,FE,hc,True,.004))
    for s_,sg in((-.076,-1),(.099,1)):      # top and bottom sheet with a crimped seam flange
        col=[0,.05,.10,.14,.150,.1560,.1569,.1570,.1548]
        def f2(u,j,s_=s_,sg=sg):
            i=np.round(j).astype(int);rr=np.array(col)[i];q=dc(u,s_*.97+0*u);full=rr/HR;x,o=oval(u,np.maximum(rr+q*full**2,.0002),HL*np.where(rr<=0,1,1));w=.0022*nz(u,u*0,10,1,5+m)*(1 if m>0 else .5)*(1 if sg<0 else .4);h=s_+sg*np.array([.000,.0002,.0004,.0004,.0006,.001,.0004,-.0036,-.0036])[i]+w*full**4;return P(X+dX+x),h,FXO+o
        out.append(skin('seam',f2,us,np.arange(len(col)),.0014,sh,FE,[],True))
    if m<0:   # curled lip of the tear at the chamber's top edge
        L=[(ur(x),h) for x,h in((1.1,0),)]
        c=FE.poly('curl',[(P(1.135),-.075),(P(1.128),-.083),(P(1.112),-.087),(P(1.095),-.083),(P(1.080),-.089),(P(1.062),-.082),(P(1.054),-.074),(P(1.09),-.070)],FXO+.148,FXO+.1505,sh,0);grid(c,.012);warp(c,.006,60,2,FE.v(0,0,1));sm(c,60);out.append(c)
    # collar, cone, neck (open)
    for i,xc in enumerate((xi,xo)):
        d=lambda a,h: 0
        out.append(FE.lathe('cone',[(0,.1435),(.030,.1435),(.034,.1420),(.130,.0580),(.134,.0565),(.139,.0565),(.141,.0590),(.151,.0590),(.153,.0575),(.153,.0545),(.134,.0545),(.034,.1395),(.004,.1410)],(P(xc),.098,FXO),sh,(0,1,0),64))
        out.append(FE.lathe('inner',[(0,0),(0,.139),(.002,.139),(.002,0)],(P(xc),.135,FXO),M['steel'],(0,1,0),40))
    # round cap with knurled rim, hex boss and chain
    cp=(P(X-.010 if m<0 else X),.020,FXO+HR-.002);out.append(FE.lathe('cap',[(0,0),(0,.0555),(.006,.0555),(.0065,.0585),(.020,.0585),(.022,.0565),(.0225,.050),(.021,.048),(.021,0)],cp,sh,seg=72));out+=FE.hex((cp[0],.020,FXO+HR+.0185),sh,.016,washer=False,h=.006)
    b=(cp[0],.020,FXO+HR+.026);e=(P(X)-.040*m if m>0 else P(X)-.034,.0985,FXO+HR-.002) if 0 else (cp[0]-.030,.0985,FXO+HR+.002);out+=chain(FE.P([b,(cp[0]+.002,.040,b[2]+.006),(cp[0]-.001,.085,b[2]+.004),(cp[0]-.006,.135,b[2]-.004),(cp[0]-.014,.158,b[2]-.010),(cp[0]-.021,.140,b[2]-.012),(e[0],e[1]+.01,e[2]+.003)]),M['toolsteel'],seed=m)
    out.append(FE.tube('eye',[(b[0]-.004,.016,b[2]-.004),(b[0]-.004,.016,b[2]+.003),(b[0]+.004,.022,b[2]+.003),(b[0]+.004,.022,b[2]-.004)],.0015,M['toolsteel'],6))
    # ports: stub, flange pair with four bolts, elbow
    FJ=.9200 if m>0 else .8980
    def flange(p,n,up,mat,bolts,t=.0055,two=True,w=.066,hole=None):
        Mx=frame(p,n,up);r_=[]
        for k in((0,1) if two else(0,)):
            a,b_=(.0004,t) if k==0 else(-t,-.0004);r_.append(prism('flange',rrect(-w,w,-w,w,.016),a,b_,Mx,mat,.0012,2))
        if two: r_.append(prism('gasket',rrect(-w+.002,w-.002,-w+.002,w-.002,.015),-.0006,.0006,Mx,M['black'],0))
        for sx in(-1,1):
            for sz in(-1,1):
                q=Mx@Vector((sx*.050,t,sz*.050));nn=(Mx.to_3x3()@Vector((0,1,0)));r_+=hexbolt('fb',q,nn,bolts,.0095,True,None,sx*.7+sz);b2=Mx@Vector((sx*.050,-t if two else 0,sz*.050));r_+=hexbolt('fb',b2,-nn,bolts,.0095,True,None,.4)
                if two: r_.append(lathe('fs',[(0,0),(0,.0042),(.014,.0042),(.015,.003),(.015,0)],b2,-nn,bolts,10))
        return r_
    yv=FE.v(0,-1,0)
    for s_,x1 in((-.143,xi-.120),(.010,X-.310)):
        out.append(FE.lathe('stub',[(0,.050),(0,.054),(abs(x1-FJ)-.010,.054),(abs(x1-FJ)-.002,.0575),(abs(x1-FJ)+.012,.066),(abs(x1-FJ)+.012,0)],(P(FJ),s_,FXO),sh,(m,0,0),40));out+=flange(FE.p(P(FJ),s_,FXO),V(-m,0,0),yv,sh,M['bolt'])
    p0=FE.p(P(FJ-.004),-.143,FXO);E_=upper_end(m);path=[p0,p0+V(-m*.035,0,0),p0+V(-m*.075,.012,.002),p0+V(-m*.103,.050,.005),E_[0]-E_[1]*.05,E_[0]]
    out.append(tube('elbow',path,.0525,sh,28,.012));out.append(weld('w',ringpts(p0+V(-m*.008,0,0),V(1,0,0),.055,28),.006,sh,2,True,.0025))
    out+=flange(E_[0]+E_[1]*.004,E_[1],(0,0,1),sh,M['bolt'])
    p0=FE.p(P(FJ-.004),.010,FXO);E2=lower_end(m);path=[p0,p0+V(-m*.045,0,.002),V(m*.795,p0.y*-1+.004,p0.z+.026),V(m*.713,-2.648,1.858),V(m*.645,-2.594,1.912),E2[0]-E2[1]*.055,E2[0]]
    out.append(tube('elbow',path,lambda t:.0525+.0015*math.sin(t*9),sh,28,.012));out.append(weld('w',ringpts(p0+V(-m*.008,0,0),V(1,0,0),.055,28),.006,sh,4,True,.0025));out+=flange(E2[0]+E2[1]*.004,E2[1],(0,0,1),M['exhaustblack'],M['bolt'])
    if m<0: dent(out[-1],(0,0,0),.001,0,(0,0,1))
    # fixings: two strap arms from the front of the upper cylinders to blocks on the plate's top edge ; two lugs below
    y0=FXO-.1300
    for xc in(xi+.01,xo-.005):
        x=P(xc);out.append(FE.side('strap',[(y0+.0015,-.196),(y0-.0045,-.196),(y0-.0045,-.078),(-.006,-.062),(-.040,-.060),(-.040,-.052),(-.004,-.052),(y0+.0015,-.070)],x-.019,x+.019,sh,.0012))
        for sx in(-.0185,.0145): out.append(FE.side('gus',[(-.004,-.053),(y0+.025,-.0715),(y0+.030,-.066),(-.004,-.006)],x+sx,x+sx+.004,sh,.001))
        for s_ in(-.176,-.128): out+=FE.hex((x,s_,y0-.004),M['bolt'],.012,(0,0,-1),rot=s_*30)
        out.append(DK.box('topblock',(x-.022,x+.022),(2.440,2.478),(1.843,1.862),M['rolled'],.004));out+=FE.hex((x,-.060,-.026),M['bolt'],.013,(0,-1,0),rot=xc);out.append(DK.weld([(x-.024,2.438,1.848),(x+.024,2.438,1.848)],.009,M['rolled'],int(xc*9)))
    for xc,sg in((1.015,-1),(1.515,1)):
        x=P(xc);out.append(RP.box('lugblock',(x-.020,x+.020),(.105,.147),(-.002,.026),M['rolled'],.004));out.append(RP.weld([(x-.022,.103,.002),(x+.022,.103,.002),(x+.022,.149,.002),(x-.022,.149,.002)],.009,M['rolled'],int(xc*7),True))
        a,b=sorted((x+sg*m*.019,x-sg*m*.062));out.append(RP.box('lug',(a,b),(.110,.142),(.0255,.0305),sh,.001));out+=RP.hex((x,.126,.030),M['bolt'],.014,rot=xc,stud=.012);q=x-sg*m*.045;out.append(RP.side('lugtab',[(.026,.118),(.066,.100),(.070,.105),(.0305,.140),(.026,.140)],q-.017,q+.017,sh,.001))
    return out
def upper_end(m):
    n=V(-m*.44,.86,-.045).normalized();return V(m*.792,-2.500,1.962),n
def lower_end(m):
    n=V(-m*.46,.86,-.02).normalized();return V(m*.590,-2.452,1.948),n
# ================================================================== STARTER GROUP
def starter(M):
    out=[];sh=M['sheet'];ar=M['rolled'];c=(0,.245);RX=RP
    for x,s_ in((.078,.187),(-.078,.277)):
        out.append(RP.lathe('post',[(-.003,0),(-.003,.026),(.004,.026),(.008,.022),(.047,.021),(.049,.019),(.049,0)],(x,s_,0),ar));out.append(weld('w',ringpts(RP.p(x,s_,.004),RP.v(0,0,1),.026,24),.008,ar,3,True,.0022))
    # pressed rhomboid dish, long axis upright, lip outward ; carried on the posts
    A=[(0,-.2105),(.052,-.180),(.1275,-.018),(.1275,.018),(.052,.180),(0,.2105),(-.052,.180),(-.1275,.018),(-.1275,-.018),(-.052,-.180)]
    P0=rpoly([(0,-.232),(.137,0),(0,.232),(-.137,0)],[.055,.055,.055,.055],10);O1=.052;n=len(P0);cen=lambda k:[(x*k,c[1]+y*k) for x,y in P0]
    def f(u,j):
        i=np.round(u*n).astype(int)%n;t=np.round(j).astype(int);kk=np.array([.02,.30,.60,.90,.955,.98,.985,.985,.985,.985])[t];h=np.array([.0,.0,.0,.0,.0012,.006,.013,.022,.031,.040])[t];q=np.array(P0)[i];return q[...,0]*kk,c[1]+q[...,1]*kk,O1+h
    o=skin('dish',f,np.arange(n)/n,np.arange(10),-.0045,sh,RP,(),True)
    boolean(o,RP.lathe('c',[(-.05,0),(-.05,.024),(.05,.024),(.05,0)],(0,.245,O1),None));sm(o,35);out.append(o)
    out.append(RP.lathe('boss',[(-.028,.024),(-.028,.031),(.004,.031),(.006,.029),(.006,.0265),(.004,.024)],(0,.245,O1),sh,smooth=30) if 0 else lathe('boss',[(-.028,.024),(-.028,.031),(.005,.031),(.0065,.0295),(.0065,.0255),(.005,.024)],RP.p(0,.245,O1),RP.v(0,0,1),sh,40,32,True))
    out.append(RP.lathe('bore',[(-.002,0),(-.002,.0275),(.030,.0275),(.030,.0235),(.004,.0235),(.004,0)],(0,.245,0),M['black']));out.append(RP.box('dog',(-.013,.013),(.241,.249),(.003,.010),M['steel'],.001))
    for sg in(-1,1):
        q=(0,.245+sg*.1605,O1);out.append(RP.lathe('stud',[(-.02,0),(-.02,.019),(.003,.019),(.005,.016),(.028,.0155),(.030,.012),(.034,.012),(.036,.0155),(.043,.0165),(.052,.013),(.056,.006),(.057,0)],q,sh))
        out.append(lathe('ring',[(-.001,.022),(-.001,.030),(.003,.0285),(.004,.026),(.003,.022)],RP.p(*q),RP.v(0,0,1),sh,32,40,True))
    for x,s_ in((.078,.187),(-.078,.277)): out+=RP.hex((x,s_,O1),sh,.013,rot=x*9,stud=.012)
    out.append(RP.tube('rod',[(.030,.168,O1+.012),(.041,.162,O1+.012),(.045,.172,O1+.012),(.0465,.25,O1+.012),(.050,.330,O1+.012),(.052,.398,O1+.012)],.0036,M['steel'],8,step=.008));out.append(RP.tube('sleeve',[(.0495,.318,O1+.012),(.052,.392,O1+.012)],.0052,M['steel'],8,smooth=False));out.append(RP.box('clip',(.040,.056),(.236,.250),(O1,O1+.018),sh,.001))
    for i in range(4): out.append(RP.lathe('spat',[(0,0),(0,.004),(.0015,.002),(.0018,0)],((.079,.086,.070,.028)[i],(.250,.292,.262,.345)[i],O1),sh,seg=8))
    # closed starter port: heavy flat round cover
    p=(.005,.975,0);out.append(RP.lathe('portcover',[(-.004,0),(-.004,.126),(.004,.126),(.016,.1235),(.0195,.118),(.0205,.110),(.0205,.012),(.0185,.0),(.0185,0)],p,ar,seg=96));out.append(RP.lathe('w',[(0,0),(0,.024),(.003,.024),(.003,0)],(.005,.975,.0203),ar));out+=RP.hex((.005,.975,.0225),M['toolsteel'],.019,stud=.022)
    # crank clips near the knee (both empty): toggle latch and strap clip
    rs=M['exhaust']
    for x in(-.198,-.616):
        out.append(RP.box('clipbase',(x-.017,x+.017),(1.125,1.215),(-.002,.006),rs,.0015));out.append(RP.weld([(x-.019,1.124,.001),(x+.019,1.124,.001)],.008,M['rolled'],5));out.append(RP.box('ear',(x-.017,x-.012),(1.128,1.165),(.004,.030),rs,.001));out.append(RP.box('ear',(x+.012,x+.017),(1.128,1.165),(.004,.030),rs,.001));out.append(RP.lathe('pin',[(0,0),(0,.0045),(.040,.0045),(.040,0)],(x-.020,1.146,.021),rs,(1,0,0),12))
        out.append(RP.side('arm',[(.018,1.150),(.026,1.148),(.034,1.175),(.030,1.205),(.016,1.228),(.012,1.224),(.024,1.202),(.027,1.176)],x-.011,x+.011,rs,.001));out.append(RP.tube('bail',[(x-.0118,1.222,.013),(x-.0118,1.252,.016),(x+.0118,1.252,.016),(x+.0118,1.222,.013)],.0018,M['steel'],6,smooth=False))
    return out
# ================================================================== JACK (vehicle right)
def jack(M):
    sh=M['rolled'];ca=M['cast'];out=[];st=M['toolsteel'];sc=.365;O=.128
    # flared scalloped claw
    us=np.linspace(0,1,73)[:-1];vs=np.linspace(0,1,14)
    def f(u,v):
        a=u*2*math.pi;c,s_=np.cos(a),np.sin(a);k=.30;hx=np.sign(c)*np.abs(c)**k;hy=np.sign(s_)*np.abs(s_)**k;e=v**1.8;c4=np.abs(np.sin(2*a))**.8;return -.686+(.036+.018*c4+.002*np.sin(a*5))*v,sc+hy*(.0355+(.012+.006*c4)*e),O+hx*(.0305+(.009+.006*c4)*e)
    out.append(skin('claw',f,us,vs,.0065,ca,RP,(),True,smooth=40));out.append(weld('w',[RP.p(-.671,sc+a,O+b) for a,b in((-.037,-.031),(-.037,.031),(.037,.031),(.037,-.031))],.009,ca,4,True,.0025))
    out.append(RP.box('beam',(-1.02,-.668),(sc-.035,sc+.035),(O-.030,O+.030),ca,.004));out.append(RP.box('cover',(-.862,-.666),(sc-.0385,sc-.0345),(O-.041,O+.041),ca,.0015))
    for x in(-.680,-.722,-.795,-.845):
        for o in(-.034,.034): out+=rivet('riv',RP.p(x,sc-.038,O+o),RP.v(0,-1,0),ca,.0055)
    out.append(RP.box('dplate',(-.800,-.735),(sc-.0400,sc-.0384),(O-.026,O+.026),M['black'],.0004))
    for x in(-.796,-.739):
        for o in(-.022,.022): out+=rivet('r',RP.p(x,sc-.0398,O+o),RP.v(0,-1,0),M['steel'],.002)
    d0=sc-.038;out.append(RP.tube('handle',[(-.708,d0+.002,O-.028),(-.710,d0-.024,O-.030),(-.714,d0-.041,O-.022),(-.734,d0-.043,O+.014),(-.739,d0-.026,O+.024),(-.741,d0+.001,O+.025)],.0060,ca,12))
    out.append(RP.box('foot',(-.760,-.715),(sc+.034,sc+.050),(O+.004,O+.026),ca,.002))
    # pressed two-half gear housing
    pl=[(-.860,.092),(-.862,.170),(-.885,.205),(-.935,.232),(-1.095,.236),(-1.135,.222),(-1.235,.172),(-1.292,.168),(-1.292,.092),(-1.215,.060),(-.93,.060)];fl=rpoly([(x,o) for x,o in pl],[.004,.004,.03,.05,.03,.03,.04,.004,.004,.04,.04])
    for a,b in((sc-.0072,sc-.0036),(sc-.0033,sc-.0002),(sc+.0002,sc+.0036)): out.append(RP.plan('flangeplate',fl,a,b,ca,.0010))
    def dome(sg,h):
        F_=np.array(rpoly([(-.876,.096),(-.880,.190),(-.935,.226),(-1.095,.229),(-1.180,.194),(-1.236,.154),(-1.205,.076),(-.94,.068)],[.025,.035,.045,.05,.06,.045,.05,.03],9));n=len(F_);cen=F_.mean(0);prof_k=np.array([1,.97,.945,.93,.915,.885,.83,.60,.30,.01]);prof_h=np.array([0,0,.06,.25,.55,.85,.97,1.,1.,1.])
        # offset inwards about 15 mm instead of scaling, so that the rim stays even
        E=np.roll(F_,-1,0)-np.roll(F_,1,0);E/=np.linalg.norm(E,axis=1)[:,None];NN=np.stack([-E[:,1],E[:,0]],1)
        if ((F_+NN*.01-cen)**2).sum()>((F_-cen)**2).sum(): NN=-NN
        off=np.array([.0005,.004,.0075,.0105,.014,.020,.031])
        def g(u,j):
            i=np.round(u*n).astype(int)%n;t=np.round(j).astype(int);ti=np.minimum(t,6);q=F_[i]+NN[i]*off[ti][...,None];k=np.where(t>6,(9.02-t)/3.,1.)[...,None];q=cen+(q-cen)*k;hh=np.array([-.04,.05,.22,.52,.78,.93,1.,1.04,1.05,1.05])[t]*h;return q[...,0],sc+sg*(.004+hh),q[...,1]
        return skin('dome',g,np.arange(n)/n,np.arange(10),.003,ca,RP,(),True,smooth=60)
    out.append(dome(-1,.040));out.append(dome(1,.046))
    for x,o in((-.893,.196),(-.965,.224),(-1.075,.226),(-1.262,.157),(-1.262,.104),(-1.10,.070),(-.95,.070)): out+=RP.hex((x,sc-.007,o),ca,.010,(0,-1,0),rot=x*20,stud=.010);out+=RP.hex((x,sc+.0035,o),ca,.010,(0,1,0),rot=x*11)
    # second beam, upper cover with handle
    out.append(RP.box('beam2',(-1.522,-1.262),(sc-.030,sc+.030),(O-.028,O+.028),ca,.004));out.append(RP.box('cover2',(-1.395,-1.268),(sc-.0345,sc-.029),(O-.044,O+.050),ca,.0015))
    out.append(RP.tube('handle2',[(-1.318,sc-.034,O-.030),(-1.320,sc-.058,O-.028),(-1.324,sc-.072,O-.010),(-1.332,sc-.070,O+.016),(-1.336,sc-.050,O+.030),(-1.340,sc-.034,O+.032)],.0055,ca,12))
    for x in(-1.285,-1.38): out+=rivet('riv',RP.p(x,sc-.034,O-.034),RP.v(0,-1,0),ca,.0055)
    # lifting toe: thick drooping hook
    hk=[(-1.218,.383),(-1.250,.361),(-1.292,.345),(-1.335,.343),(-1.372,.357),(-1.394,.389),(-1.392,.428),(-1.375,.462),(-1.357,.485),(-1.342,.470),(-1.334,.442),(-1.318,.420),(-1.290,.406),(-1.250,.402),(-1.224,.398)];out.append(RP.poly('toe',rpoly(hk,.008,3),O+.024,O+.066,ca,.007,3));out.append(RP.weld([(-1.226,.378,O+.060),(-1.252,.362,O+.062),(-1.290,.347,O+.062),(-1.330,.344,O+.060)],.013,ca,3));out.append(RP.box('toebar',(-1.318,-1.262),(.392,.402),(O+.062,O+.069),ca,.002))
    # outboard foot plate, tall and turned
    Mf=RPM@Matrix.Translation((-1.543,.128,-.362))@Matrix.Rotation(-.20,4,'Z')@Matrix.Rotation(.05,4,'X');out.append(boxo('footplate',Mf,(.014,.084,.222),ca,.004));out.append(boxo('footrib',Mf@Matrix.Translation((.018,0,0)),(.028,.060,.066),ca,.004))
    # two clamps: bracket, hinged top arm, swing bolt
    for x,w in((-.815,.019),(-1.463,.019)):
        zt=sc-.0385 if x>-1 else sc-.030;zb=sc+.037;zt-=.001
        out.append(RP.side('br',[(-.001,zb+.052),(-.001,zb),(.196,zb),(.196,zb+.010),(.10,zb+.016)],x-w+.004,x+w-.004,sh,.0015));out.append(RP.box('br2',(x-w,x+w),(zb,zb+.006),(-.001,.200),sh,.0015));out.append(RP.box('arm',(x-w,x+w),(zt-.0075,zt),(.016,.186),sh,.002));out.append(RP.box('root',(x-w-.004,x+w+.004),(zt-.020,zt+.022),(-.002,.012),sh,.003))
        out.append(RP.lathe('hp',[(0,0),(0,.0085),(.050,.0085),(.050,0)],(x-.025,zt-.004,.0165),sh,(1,0,0),16));out.append(RP.weld([(x-w-.006,zt-.021,.001),(x+w+.006,zt-.021,.001)],.009,sh,int(-x*7)))
        out.append(RP.box('front',(x-.0185,x+.0185),(zt+.036,zb+.014),(.184,.200),sh,.002))
        for sg in(-1,1): out.append(RP.box('fork',(x+sg*.0125-.0060,x+sg*.0125+.0060),(zt+.010,zt+.040),(.1835,.2005),sh,.0015));out.append(RP.box('forkt',(x+sg*.0125-.0055,x+sg*.0125+.0055),(zt-.0076,zt),(.180,.204),sh,.0015))
        out.append(RP.lathe('swing',[(0,0),(0,.0058),(zb-zt+.045,.0058),(zb-zt+.047,.0045),(zb-zt+.047,0)],(x,zb+.008,.190),sh,(0,-1,0),14));out.append(RP.lathe('hp',[(0,0),(0,.008),(.044,.008),(.044,0)],(x-.022,zb+.006,.190),sh,(1,0,0),16));out+=RP.hex((x,zt-.0074,.190),sh,.0130,(0,-1,0));out+=RP.hex((x,zt-.0165,.190),sh,.0130,(0,-1,0),washer=False,rot=.7)
    # ratchet head, arm, wooden grip
    hx,ho=-.985,O+.010;h=lambda *q:out.append(RP.lathe('hub',list(q),(hx,sc-.046,ho),ca,(0,-1,0),40))
    h((-.004,0),(-.004,.037),(.004,.036),(.008,.030),(.012,.030),(.012,0));h((.010,0),(.010,.033),(.022,.033),(.024,.031),(.024,0));h((.022,0),(.022,.027),(.058,.027),(.060,.025),(.060,0));h((.056,0),(.056,.033),(.080,.033),(.083,.030),(.083,0));h((.080,0),(.080,.026),(.090,.024),(.096,.017),(.096,0));h((.094,0),(.094,.015),(.099,.015),(.099,.0085),(.112,.0085),(.114,.006),(.114,0))
    tooth=[]
    for k in range(12): a=2*math.pi*k/12;tooth+=[(hx+.030*math.cos(a),ho+.030*math.sin(a)),(hx+.038*math.cos(a+.12),ho+.038*math.sin(a+.12)),(hx+.036*math.cos(a+.36),ho+.036*math.sin(a+.36))]
    out.append(RP.plan('ratchet',tooth,sc-.087,sc-.072,ca,.001));out.append(RP.tube('split',[(hx-.014,sc-.154,ho),(hx-.004,sc-.153,ho+.002),(hx+.012,sc-.154,ho-.001)],.0022,st,6))
    ds=sc-.116;gx,go=-.690,.082;ax=Vector((gx-hx,go-ho)).normalized();px_=Vector((-ax.y,ax.x));arm=[(hx+px_.x*.030,ho+px_.y*.030),(hx+ax.x*.06+px_.x*.020,ho+ax.y*.06+px_.y*.020),(gx+px_.x*.017,go+px_.y*.017),(gx+ax.x*.022+px_.x*.012,go+ax.y*.022+px_.y*.012),(gx+ax.x*.022-px_.x*.012,go+ax.y*.022-px_.y*.012),(gx-px_.x*.017,go-px_.y*.017),(hx+ax.x*.06-px_.x*.020,ho+ax.y*.06-px_.y*.020),(hx-px_.x*.030,ho-px_.y*.030)]
    out.append(RP.plan('arm',arm,ds-.006,ds+.006,ca,.002))
    pw=[(hx+.028,ho+.030),(hx+.080,ho+.048),(hx+.100,ho+.080),(hx+.088,ho+.104),(hx+.052,ho+.108),(hx+.060,ho+.088),(hx+.070,ho+.076),(hx+.050,ho+.066),(hx+.018,ho+.052)];out.append(RP.plan('pawl',rpoly(pw,.008,3),sc-.082,sc-.066,ca,.003));out.append(RP.lathe('pawlpin',[(-.034,0),(-.034,.013),(.044,.013),(.046,.010),(.046,.006),(.054,.006),(.055,0)],(hx+.070,sc-.038,ho+.096),ca,(0,-1,0),18))
    pw=[(hx-.02,ho+.026),(hx-.055,ho+.044),(hx-.075,ho+.030),(hx-.066,ho+.012),(hx-.030,ho+.008)];out.append(RP.plan('pawl2',rpoly(pw,.006,3),sc-.082,sc-.066,ca,.003));out.append(RP.tube('spring',[(hx+.075,sc-.104,ho+.004),(hx+.080,sc-.085,ho+.010),(hx+.076,sc-.060,ho+.014),(hx+.072,sc-.040,ho+.018)],.0017,st,6));out.append(RP.lathe('springlug',[(0,0),(0,.0055),(.016,.0055),(.018,.004),(.018,0)],(hx+.072,sc-.036,ho+.018),ca,(0,-1,0),14))
    out.append(RP.lathe('gripring',[(0,0),(0,.0215),(.016,.0215),(.017,.020),(.017,0)],(gx,ds-.004,go),ca,(0,-1,0),28))
    wd=RP.lathe('grip',[(.010,0),(.010,.0195),(.03,.0205),(.07,.0190),(.12,.0187),(.165,.0200),(.180,.0200),(.182,.018),(.182,0)],(gx,ds,go),M['woodburnt'],(0,-1,0),36);wobble(grid(wd,.012),.0012,40,3);out.append(wd);out.append(RP.lathe('gripcap',[(.180,0),(.180,.011),(.186,.011),(.186,.0205),(.1895,.0205),(.192,.012),(.194,.008),(.194,0)],(gx+.001,ds,go),st,(0,-1,0),30))
    # hinged strap clip round the grip
    cs=.128;out.append(RP.box('clipl',(gx+.036,gx+.046),(cs-.024,cs+.024),(-.001,.074),sh,.0015)) if 0 else None
    out.append(RP.box('cb1',(gx+.026,gx+.050),(cs-.026,cs-.018),(-.001,.084),sh,.002));out.append(RP.box('cb2',(gx+.026,gx+.050),(cs+.018,cs+.026),(-.001,.084),sh,.002));out.append(RP.lathe('cpin',[(0,0),(0,.004),(.056,.004),(.056,0)],(gx+.040,cs+.028,.078),sh,(0,-1,0),12));out.append(RP.box('cb3',(gx-.040,gx-.022),(cs-.016,cs+.016),(-.001,.090),sh,.002))
    st_=[(gx+.043,go-.004),(gx+.036,go+.010),(gx+.020,go+.0195),(gx,go+.0225),(gx-.020,go+.018),(gx-.034,go+.012),(gx-.046,go+.011)];q=[Vector(a) for a in st_];in_=[(a.x,a.y-.0022) for a in q[::-1]];out.append(RP.plan('strap',st_+in_,cs-.0165,cs+.0165,sh,.0006));out+=rivet('r',RP.p(gx-.018,cs,go+.0185),RP.v(-.3,0,1),sh,.004)
    out.append(RP.tube('loop',[(gx-.042,cs-.016,go+.012),(gx-.060,cs-.015,go+.014),(gx-.060,cs+.015,go+.014),(gx-.042,cs+.016,go+.012)],.0023,sh,8,smooth=False));return out
# ================================================================== TOOL BOX (vehicle left)
def toolbox(M):
    sh=M['sheet'];out=[];x0,x1=1.040,1.493;s0,s1=.330,.490;D=.332;c=M['strap'];st=M['toolsteel']
    for x,sg in((x0,1),(x1,-1)):      # angle iron frame + sheet gusset with a rolled edge
        a,b=sorted((x,x+sg*.004));out.append(RP.side('gus',[(-.001,s0),(.050,s0),(D,s1-.055),(D,s1),(-.001,s1)],a,b,sh,.0012));a,b=sorted((x+sg*.003,x+sg*.040));out.append(RP.box('ang',(a,b),(s1-.004,s1),(.0,D),sh,.001));out.append(RP.box('ang',(a,b),(s0,s1-.005),(-.001,.004),sh,.001))
        out.append(RP.tube('edge',[(x+sg*.002,s0+.001,.050),(x+sg*.002,s1-.055,D-.001)],.0035,sh,8,smooth=False));out.append(RP.weld([(x-sg*.002,s1-.046,.010),(x-sg*.002,s1-.040,.10),(x-sg*.002,s1-.041,D-.004)],.0065,sh,3));out.append(RP.weld([(x-sg*.003,s0,.003),(x-sg*.003,s1,.003)],.010,M['rolled'],4))
        out.append(RP.box('tab',(x-.004 if sg<0 else x,x if sg<0 else x+.004) if 0 else sorted((x-sg*.001,x+sg*.052)),(s1-.020,s1-.001),(D-.002,D+.003),sh,.001))
    out.append(RP.box('front',(x0,x1),(s1-.0045,s1),(D-.026,D),sh,.0012));out.append(RP.box('front2',(x0+.002,x1-.002),(s1-.002,s1+.025),(D-.0045,D),sh,.0012))
    bx0,bx1=x0+.0075,x1-.0075;bs1=s1-.0045;bs0=bs1-.150;o0,o1=.009,.326
    b=RP.box('box',(bx0+.0015,bx1-.0015),(bs0+.029,bs1),(o0+.001,o1-.001),sh,.0032,3);grid(b,.03);wobble(b,.0022,6,1);dent(b,RP.p(1.22,.45,o1),.07,.003,RP.v(0,0,-1));sm(b,30);out.append(b)
    l=RP.box('lid',(bx0,bx1),(bs0,bs0+.0285),(o0,o1+.001),sh,.0036,3);grid(l,.03);wobble(l,.0025,5,2);dent(l,RP.p(1.30,bs0,.16),.12,.003,RP.v(0,1,0));sm(l,30);out.append(l)
    out.append(RP.box('hinge',(bx0+.01,bx1-.01),(bs0-.002,bs0+.0005),(o0-.004,o0+.022),sh,.0006))
    for k in range(18): x=bx0+.012+k*(bx1-bx0-.024)/17;out.append(RP.lathe('kn',[(0,0),(0,.0036),(.0225,.0036),(.0225,0)],(x-.0112,bs0-.001,o0-.003),sh,(1,0,0),10))
    F_=o1+.0005
    for x in(1.434,1.125):           # toggle latches
        out.append(RP.box('lt',(x-.013,x+.013),(bs0+.004,bs0+.026),(F_,F_+.0018),sh,.0004));out.append(RP.box('lt2',(x-.011,x+.011),(bs0+.018,bs0+.026),(F_+.001,F_+.008),sh,.0012));out+=rivet('r',RP.p(x,bs0+.010,F_+.0015),RP.v(0,0,1),sh,.0035)
        out.append(RP.tube('bail',[(x-.010,bs0+.023,F_+.006),(x-.0125,bs0+.045,F_+.009),(x-.008,bs0+.058,F_+.010),(x+.008,bs0+.058,F_+.010),(x+.0125,bs0+.045,F_+.009),(x+.010,bs0+.023,F_+.006)],.0014,sh,7,step=.004));out.append(RP.side('lever',[(F_,bs0+.048),(F_+.010,bs0+.050),(F_+.0125,bs0+.066),(F_+.010,bs0+.100),(F_+.006,bs0+.101),(F_+.005,bs0+.075),(F_,bs0+.072)],x-.0095,x+.0095,sh,.001));out.append(RP.box('lb',(x-.012,x+.012),(bs0+.050,bs0+.078),(F_-.0005,F_+.0016),sh,.0004));out.append(RP.lathe('lp',[(0,0),(0,.003),(.026,.003),(.026,0)],(x-.013,bs0+.060,F_+.006),sh,(1,0,0),10))
    x=1.274                           # hasp and ring
    out.append(RP.box('hb',(x-.017,x+.017),(bs0+.004,bs0+.022),(F_,F_+.0018),sh,.0004));out.append(RP.lathe('hp',[(0,0),(0,.0034),(.034,.0034),(.034,0)],(x-.017,bs0+.023,F_+.004),sh,(1,0,0),10));out.append(RP.tube('hasp',[(x-.004,bs0+.024,F_+.006),(x-.0055,bs0+.050,F_+.008),(x-.0045,bs0+.072,F_+.007),(x+.0045,bs0+.072,F_+.007),(x+.0055,bs0+.050,F_+.008),(x+.004,bs0+.024,F_+.006)],.0018,sh,7,step=.004));out.append(RP.box('hs',(x-.012,x+.014),(bs0+.066,bs0+.094),(F_,F_+.0016),sh,.0004));out.append(RP.tube('ring',[(x+.012*math.cos(a)-.003,bs0+.080+.012*math.sin(a),F_+.007+.004*math.sin(a)) for a in np.linspace(0,6.283,13)[:-1]],.0020,sh,7,closed=True,step=.004))
    for x in(1.370,1.198):           # webbing straps right over the lid, wire buckle, tail tucked down
        w=.0135;T=.0024;top=bs0-.0006
        pr=[(o0+.004,bs0+.03),(o0+.002,top),(o0+.03,top-T*.4),(o1*.5,top-.0002),(o1-.012,top-.0004),(o1+.0015,top+.003),(o1+.0040,top+.014),(o1+.0030,bs0+.034),(o1+.0020,bs0+.070),(o1+.0022,bs0+.110),(o1+.0060,s1+.004),(o1+.0100,s1+.020)]
        ps=smooth_path([(a,b_,0) for a,b_ in pr],.006);nn=[]
        for i,p in enumerate(ps): t=(ps[min(i+1,len(ps)-1)]-ps[max(i-1,0)]).normalized();nn.append(Vector((-t.y,t.x,0))) 
        A=[(p.x,p.y) for p in ps];B=[((p+n_*T).x,(p+n_*T).y) for p,n_ in zip(ps,nn)]
        if nn[len(nn)//3].y>0: B=[((p-n_*T).x,(p-n_*T).y) for p,n_ in zip(ps,nn)]
        out.append(RP.side('strap',A+B[::-1],x-w,x+w,c,.0004,1));out.append(RP.side('strap2',[(o1+.004,bs0+.050),(o1+.0100,bs0+.052),(o1+.0135,bs0+.070),(o1+.0125,bs0+.105),(o1+.0065,bs0+.108),(o1+.005,bs0+.085)],x-w*.96,x+w*.96,c,.001))
        for s_ in(bs0+.004,bs0+.036,bs0+.120):
            for sx in(-1,1): out+=rivet('r',RP.p(x+sx*.0085,s_+.004,o1+.0048+(.0006 if s_<bs0+.03 else 0)),RP.v(0,0,1),sh,.0028)
        out.append(RP.tube('buckle',[(x-.019,bs0+.052,o1+.010),(x+.018,bs0+.050,o1+.010),(x+.020,bs0+.056,o1+.013),(x+.019,bs0+.078,o1+.016),(x-.018,bs0+.080,o1+.016),(x-.020,bs0+.072,o1+.014)],.0021,sh,7,closed=True,step=.005));out.append(RP.tube('tongue',[(x-.022,bs0+.092,o1+.018),(x-.004,bs0+.080,o1+.018),(x+.016,bs0+.071,o1+.017),(x+.026,bs0+.068,o1+.016)],.0021,sh,7,step=.005))
        out.append(RP.lathe('sl',[(0,0),(0,.0075),(.052,.0075),(.052,0)],(x-.026,s1+.012,D+.003),sh,(1,0,0),14));out.append(RP.lathe('sr',[(0,0),(0,.0105),(.006,.0105),(.006,0)],(x-.027,s1+.012,D+.003),sh,(1,0,0),16));out.append(RP.lathe('sr',[(0,0),(0,.0105),(.006,.0105),(.006,0)],(x+.021,s1+.012,D+.003),sh,(1,0,0),16))
    return out
# ================================================================== REAR MUDGUARDS
def mudguard(m,M):
    sh=M['sheet'];ar=M['rolled'];out=[];X=lambda x:m*x
    def win(pts,o0,o1,cuts,mat,bev=.0015,k=RP,n='mg'):
        o=k.poly(n,[(X(x),d) for x,d in pts],o0,o1,mat,0)
        for c in cuts: boolean(o,k.poly('c',[(X(x),d) for x,d in c],o0-.02,o1+.02,None,0))
        if bev: bevel(o,bev,2)
        outward(o);sm(o,30);return o
    a,s0,s1=.960,.515,.720
    fr=win(rrect(a,a+.590,s0,s1,.004,2),-.002,.0195,[rrect(a+.025,a+.285,s0+.020,s0+.185,.022,4),rrect(a+.310,a+.565,s0+.020,s0+.185,.022,4)],ar,.002);out.append(fr)
    for x in(.010,.297,.577):
        for d in(.022,.182): out+=slotscrew('sc',RP.p(X(a+x),s0+d,.0185),RP.v(0,0,1),ar,.0065,.0025,x*9+d*20)
    out.append(RP.weld([(X(a-.002),s0,.002),(X(a-.002),s1,.002)],.010,ar,3));out.append(RP.weld([(X(a),s1+.002,.002),(X(a+.59),s1+.002,.002)],.009,ar,4))
    # hinge tube, seven knuckles
    hx0,hw=a+.060,.550/7
    for k in range(7):
        x=X(hx0+hw*k);out.append(RP.lathe('kn',[(.0008,0),(.0008,.0095),(.0018,.0108),(hw-.0018,.0108),(hw-.0008,.0095),(hw-.0008,0)],(x,.505,.0215),ar if k%2 else sh,(m,0,0),20))
        if k%2==0: out.append(RP.weld([(x+m*.004,.5145,.0165),(x+m*(hw-.004),.5145,.0165)],.007,ar,k))
    out.append(RP.lathe('hpin',[(0,0),(0,.007),(.566,.007),(.566,0)],(X(hx0-.008),.505,.0215),ar,(m,0,0),16))
    # main plate: a short upright part with two windows under the hinge, then bent out along the slope (measured in two photos)
    DB=.132;SB=.636;OB=.0235
    if m<0: W1=[(1.088,.040),(1.250,.040),(1.250,.062),(1.327,.062),(1.327,DB+.022),(1.250,DB+.022),(1.250,DB+.060),(1.127,DB+.060),(1.127,DB+.021),(1.088,DB+.021)];W2=[(1.350,.064),(1.514,.064),(1.514,DB+.023),(1.350,DB+.023)]
    else: W1=[(1.100,.050),(1.322,.050),(1.322,DB+.023),(1.100,DB+.023)];W2=[(1.348,.050),(1.505,.050),(1.505,DB+.028),(1.474,DB+.028),(1.474,DB+.060),(1.369,DB+.060),(1.369,DB+.028),(1.348,DB+.028)]
    yl=.486
    def bp(x,D,o):       # flat sheet coordinate -> bent sheet
        a=RP.p(X(x),SB-DB+D,OB+o);b=MG.p(X(x),D-DB,o)
        if abs(D-DB)<1e-4: return MG.p(X(x),0,o)+(MG.v(0,1,0)*-.35*o)
        return a if D<DB else b
    pts=[(1.030,.010),(1.578,.010),(1.580,DB),(1.574,DB+yl),(1.022,DB+yl),(1.030,DB)]
    bm=bmesh.new();FL=K(Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1))))       # work flat: x, d, o
    o=FL.poly('plate',pts,-.0020,.0018,sh,0)
    for w in(W1,W2): boolean(o,FL.poly('c',rpoly(w,.004,2),-.03,.03,None,0))
    bm.free();bm=bmesh.new();bm.from_mesh(o.data);vx,vd=FL.v(1,0,0),FL.v(0,1,0);o0_=FL.p(0,0,0)
    for n_,L_ in((vd,[DB]+[DB+k*.0295 for k in range(1,16)]+[DB-k*.026 for k in range(1,5)]),(vx,[1.03+k*.03 for k in range(1,19)])):
        for q_ in L_: bmesh.ops.bisect_plane(bm,geom=bm.verts[:]+bm.edges[:]+bm.faces[:],dist=2e-5,plane_co=o0_+n_*q_,plane_no=n_)
    bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4]);vo=FL.v(0,0,1)
    for v in bm.verts: q_=v.co-o0_;v.co=bp(q_.dot(vx),q_.dot(vd),q_.dot(vo))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();outward(o)
    hs_=[v.co.copy() for v in o.data.vertices];warp(o,.0028,3.5,m+3,MG.v(0,0,1))
    for v,c_ in zip(o.data.vertices,hs_): v.co=c_.lerp(v.co,min(1,max(0,(1.538-abs(c_.x))/.05)))
    dent(o,MG.p(X(1.30),.28,0),.15,.005*(1 if m<0 else .6),MG.v(0,0,-1));dent(o,MG.p(X(1.12),.40,0),.08,.004,MG.v(0,0,-1));sm(o,30);out.append(o)
    # turned-down lips along the bottom edge
    def lip(n,L,h=.028,t=.0036):      # L: points on the slope; sheet folded down over a 5 mm radius
        for (xa,da),(xb,db_) in zip(L,L[1:]):
            u=Vector((xb-xa,db_-da)).normalized();w=Vector((-u.y,u.x))*(-1 if LS<0 else 1);prof=[(-.004,.0018),(0,.0018)]+[(.0055*math.sin(a),.0018-.0055*(1-math.cos(a))) for a in np.linspace(.3,math.pi/2,5)]+[(.0055,-h),(.0055-t,-h)]+[((.0055-t)*math.sin(a),-.0018-(.0055-t)*(1-math.cos(a))) for a in np.linspace(math.pi/2,.1,4)]+[(-.004,-.0019)]
            bm=bmesh.new();A=[bm.verts.new(MG.p(X(xa+w.x*q),da+w.y*q,o_)) for q,o_ in prof];B=[bm.verts.new(MG.p(X(xb+w.x*q),db_+w.y*q,o_)) for q,o_ in prof];N_=len(prof)
            for k in range(N_): bm.faces.new((A[k],A[(k+1)%N_],B[(k+1)%N_],B[k]))
            bm.faces.new(A);bm.faces.new(B);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);e_=obj(n,bm,sh);outward(e_);sm(e_,35);out.append(e_)
    LS=1;lip('lip',[(1.0225,yl-.001),(1.5735,yl-.001)])
    # two ribs following the bend, highest there, welded on
    RH=([.016,.026,.056,.068,.111,.132,.16,.232,.332,.482,.592],[.012,.016,.028,.034,.047,.053,.050,.040,.027,.013,.006])
    for x,x2,t in((1.070,1.074,.004),(1.547,1.541,.004)):
        bm=bmesh.new();A=[];xs=lambda D:x+(x2-x)*D/.6
        for D in np.concatenate([np.linspace(.014,DB,9),np.linspace(DB+.02,.596,20)]):
            h=float(np.interp(D,*RH));A.append([bm.verts.new(bp(xs(D)+dx,DB if abs(D-DB)<1e-6 else D,h_)) for dx,h_ in((-.002,-.001),(-.002,h),(.002,h),(.002,-.001))])
        for a_,b_ in zip(A,A[1:]):
            for i in range(4): bm.faces.new((a_[i],a_[(i+1)%4],b_[(i+1)%4],b_[i]))
        bm.faces.new(A[0]);bm.faces.new(A[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);r_=obj('rib',bm,sh);outward(r_);bevel(r_,.001,2,50);sm(r_,30);out.append(r_)
        for sg in(-.003,.003): out.append(weld('w',[bp(xs(D)+sg,D,.003) for D in(.03,.08,DB-.004,DB+.006,.25,.42,.58)],.0055,sh,int(x*50+sg*900)))
    # outer flap on a long pin hinge with flat strips and slotted screws, its two free edges turned down
    d0,d1=-.003,yl;hx=lambda d:1.5815-.007*(d-d0)/(d1-d0);xo=lambda d:1.797
    o=win([(hx(d0)+.0022,d0),(xo(d0),d0),(xo(d1),d1),(hx(d1)+.0022,d1)],-.002,.0015,[],sh,0,MG,'flap');cells(o,.03,MG);hs_=[v.co.copy() for v in o.data.vertices];warp(o,.0030,5,m+6,MG.v(0,0,1))
    for v,c_ in zip(o.data.vertices,hs_): v.co=c_.lerp(v.co,min(1,max(0,(abs(c_.x)-1.618)/.05)))      # flat under the hinge
    dent(o,MG.p(X(1.70),.34,0),.08,.004,MG.v(0,0,-1));sm(o,35);out.append(o)
    lip('flip',[(hx(d1)+.004,d1-.001),(xo(d1)-.001,d1-.001)]);LS=-1;lip('flip',[(xo(d0)-.001,d0+.002),(xo(d1)-.001,d1-.002)])
    HR=[(d0+.004,.2175),(.2365,d1-.004)]          # two lengths, 19 mm gap at the latch
    for a0,b0 in HR:
        nk=max(4,round((b0-a0)/.034));L=(b0-a0)/nk;out.append(MG.tube('hrod',[(X(hx(a0+.001)),a0+.001,.0050),(X(hx(b0-.001)),b0-.001,.0050)],.0022,M['steel'],8,smooth=False))
        for k in range(nk): a_,b_=a0+k*L+.0004,a0+(k+1)*L-.0004;e=.0003*(1 if k%2 else -1);out.append(MG.tube('hk',[(X(hx(a_)+e),a_,.0050),(X(hx(b_)+e),b_,.0050)],.0044,sh,14,smooth=False))
        for sg in(-1,1):
            f=lambda d,w: hx(d)+sg*w
            out.append(win([(f(a0,.0030),a0),(f(a0,.0330),a0),(f(b0,.0330),b0),(f(b0,.0030),b0)],.0010,.0044,[],sh,.0010,MG,'strip'))
            out.append(win([(f(a0,.0060),a0+.004),(f(a0,.0360),a0+.004),(f(b0,.0360),b0-.004),(f(b0,.0060),b0-.004)],-.0056,-.0016,[],sh,.0010,MG,'strip_u'))
            for k in range(4 if b0>.4 else 4):
                d=a0+(b0-a0)*(k+.5)/4;out+=slotscrew('ss',MG.p(X(f(d,.020)),d,.0042),MG.v(0,0,1),sh,.0062,.0014,k*1.3+sg);out.append(MG.lathe('sn',[(0,0),(0,.0068),(.0035,.0062),(.0055,.0040),(.0060,0)],(X(f(d,.021)),d,-.0052),sh,(0,0,-1),14))
    # sliding bolt: slotted strip, hex screw, finger tab
    d=.227;z=.0125;sl=win([(1.552,d-.0125),(1.690,d-.0125),(1.690,d+.0125),(1.552,d+.0125)],z,z+.003,[rrect(1.585,1.668,d-.0045,d+.0045,.004,3)],sh,.0006,MG,'bolt');out.append(sl);out.append(MG.plan('tab',[(X(1.688),z),(X(1.703),z+.004),(X(1.711),z+.018),(X(1.708),z+.019),(X(1.700),z+.007),(X(1.687),z+.003)],d-.0125,d+.0125,sh,.0006));out+=MG.hex((X(1.651),d,z+.003),M['bolt'],.0085,stud=.010);out.append(MG.box('pad',sorted((X(1.632),X(1.667))),(d-.012,d+.012),(.001,z),sh,.001));out.append(MG.lathe('stop',[(0,0),(0,.0055),(.017,.0055),(.018,.004),(.018,0)],(X(1.560),d,.001),M['bolt'],seg=12))
    for x,dd in((1.60,.055),(1.786,.012),(1.783,.115),(1.783,.215),(1.783,.33),(1.783,.445)): out+=rivet('r',MG.p(X(x),dd,-.0002),MG.v(0,0,1),sh,.0045)
    if m>0:     # carrier of the missing tail light on the left frame, loose wire
        out.append(RP.box('tl',(1.330,1.450),(.585,.600),(.020,.026),ar,.001));out.append(RP.box('tl2',(1.340,1.440),(.592,.688),(.0185,.0245),ar,.0015));out.append(RP.poly('tlb',[(1.350,.625),(1.436,.625),(1.436,.668),(1.414,.684),(1.372,.684),(1.350,.668)],.024,.034,ar,.002))
        for x in(1.413,1.379): out.append(RP.lathe('boss',[(0,0),(0,.0165),(.012,.0160),(.014,.013),(.014,.007),(.010,.006),(.010,0)],(x,.650,.033),ar,seg=28))
        out.append(RP.tube('wire',[(1.434,.640,.030),(1.448,.660,.045),(1.440,.690,.060),(1.420,.712,.066),(1.408,.722,.062)],.0020,M['wire'],7));out.append(RP.box('tlarm',(1.29,1.352),(.600,.622),(.022,.027),ar,.001))
    return out
# ================================================================== TENSIONER COVERS, TOW LUGS, TOWING BRACKET
def lower(M):
    ar=M['rolled'];ca=M['cast'];out=[]
    for x,sg in((.777,1),(-.775,-1)):
        s_=1.017;pl=[(x+a*sg,s_+b) for a,b in((-.040,-.148),(.040,-.148),(.089,-.075),(.089,.075),(.040,.148),(-.040,.148),(-.089,.075),(-.089,-.075))];out.append(RP.poly('tplate',rpoly(pl,.012,3),-.003,.028,ca,.004,3))
        c=RP.lathe('tcone',[(.0,0),(.0,.086),(.020,.0855),(.034,.081),(.054,.062),(.074,.036),(.086,.016),(.091,.006),(.092,0)],(x,s_,.012),ca,seg=72,smooth=70);out.append(c);out.append(RP.weld([(a+(a-x)*.03,b+(b-s_)*.02,.002) for a,b in pl],.013,ca,int(x*9)%7,True))
        for d in(.901,1.134): out+=RP.hex((x,d,.027),ca,.026,h=.018,rot=d*5)
    # towing bracket and pintle
    rs=M['exhaust'];x=.005;out.append(RP.poly('tb',rpoly([(x-.052,1.120),(x+.052,1.120),(x+.060,1.135),(x+.060,1.255),(x-.060,1.255),(x-.060,1.135)],.008,3),-.002,.016,rs,.002))
    for a,b in((.043,1.178),(-.026,1.178),(.009,1.140)): out+=RP.hex((a,b,.0155),rs,.017,rot=a*50)
    out.append(RP.side('tweb',[(.0,1.19),(.026,1.195),(.050,1.232),(.050,1.325),(.0,1.325)],x-.014,x+.014,rs,.003))
    for d,w,L in((1.246,.048,.128),(1.306,.050,.132)):
        q=[(x-w,-.008),(x+w,-.008),(x+w,.060)]+[(x+w*math.cos(a),.060+(L-.060)*math.sin(a)) for a in np.linspace(.15,math.pi-.15,14)]+[(x-w,.060)];o=RP.plan('jaw',q,d-.0095,d+.0095,rs,0);boolean(o,RP.lathe('c',[(-.05,0),(-.05,.0165),(.05,.0165),(.05,0)],(x,d,.082),None,(0,1,0),28));bevel(o,.003,2,40);sm(o,35);out.append(o)
    out.append(RP.lathe('tpin',[(0,0),(0,.022),(.008,.022),(.010,.0145),(.105,.0145),(.112,.010),(.112,0)],(x,1.226,.082),M['steel'],(0,1,0),28));out.append(RP.tube('tring',[(x+.0+.013*math.cos(a),1.212+.013*math.sin(a),.082) for a in np.linspace(0,6.283,13)[:-1]],.003,M['steel'],8,closed=True,step=.004))
    out+=chain(RP.P([(x-.010,1.206,.085),(x-.036,1.200,.082),(x-.056,1.250,.078),(x-.052,1.320,.080),(x-.034,1.372,.084),(x-.018,1.368,.086),(x-.012,1.340,.088)]),M['steel'],.0026,.027,.015,2);return out
# ================================================================== DECK
def crossrec(o,p,L,w,h,k=DK,rot=0.):
    """cross-shaped key recess in the top of a cap"""
    for a in(0,math.pi/2):
        c=k.box('c',(p[0]-L/2,p[0]+L/2),(p[1]-w/2,p[1]+w/2),(p[2]-h,p[2]+.03),None,w*.3,3);c.data.transform(Matrix.Translation(k.p(*p))@Matrix.Rotation(a+rot,4,'Z')@Matrix.Translation(-k.p(*p)));boolean(o,c)
def capo(n,prof,p,mat,L,w,h,seg=64,rot=0.): 
    o=DK.lathe(n,prof,p,mat,seg=seg);crossrec(o,(p[0],p[1],p[2]+max(a for a,r in prof)),L,w,h,rot=rot);bevel(o,.0015,2,40);sm(o,40);return o
def sockbolt(x,d,z,mat,r=.0165,h=.012,rot=.3):
    """recessed socket-head bolt, its top at z"""
    o=DK.lathe('sb',[(-.02,0),(-.02,r),(h-.002,r),(h,r-.002),(h,r*.60),(h-.007,r*.52),(h-.007,0)],(x,d,z-h),mat,seg=30);return [o,DK.lathe('sbh',[(0,0),(0,r*.63),(.0055,r*.63),(.0055,0)],(x,d,z-h),mat,seg=6)] if 0 else [o]
def heightfield(name,xs,ds,zf,zb,mat,k=DK):
    X_,D_=np.meshgrid(xs,ds,indexing='ij');Z=zf(X_,D_);bm=bmesh.new();nx,nd=X_.shape;A=[[bm.verts.new(k.p(X_[i,j],D_[i,j],Z[i,j])) for j in range(nd)] for i in range(nx)];B=[[None]*nd for _ in range(nx)]
    for i in range(nx):
        for j in range(nd):
            if i in(0,nx-1) or j in(0,nd-1): B[i][j]=bm.verts.new(k.p(X_[i,j],D_[i,j],zb))
    for i in range(nx-1):
        for j in range(nd-1): bm.faces.new((A[i][j],A[i+1][j],A[i+1][j+1],A[i][j+1]))
    rim=[(i,0) for i in range(nx)]+[(nx-1,j) for j in range(1,nd)]+[(i,nd-1) for i in range(nx-2,-1,-1)]+[(0,j) for j in range(nd-2,0,-1)]
    for a,b in zip(rim,rim[1:]+rim[:1]): bm.faces.new((A[a[0]][a[1]],A[b[0]][b[1]],B[b[0]][b[1]],B[a[0]][a[1]]))
    bm.faces.new([B[a[0]][a[1]] for a in rim]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,40)
CX=1.032
def sm01(a): a=np.clip(a,0,1);return a*a*(3-2*a)
def hookprof(zp,d0,k=1.):
    """hold-open hook seen from the side: long arm, beak curled up towards the pivot, tail resting on the deck"""
    P=[(405,1432),(340,1428),(185,1421),(160,1412),(152,1394),(163,1364),(156,1356),(96,1392),(74,1430),(24,1500),(34,1511),(120,1488),(182,1483),(340,1500),(385,1514),(424,1492),(432,1452)];R_=[.012,.02,.02,.02,.015,.004,.004,.03,.03,.004,.004,.03,.03,.02,.02,.015,.015]
    return rpoly([(zp+(1470-y)*.00047*k,d0+(390-x)*.00061*k) for x,y in P],[q*k for q in R_],4)
def side_casting(M):
    """left side: inlet grille + mesh, solid panel, outlet grille (mirrored for the right)"""
    ca=M['cast'];out=[];x0,x1=.5375,1.5275;zt=1.847
    # ---- inlet grille
    f0,f1=.762,1.5295;sl=[(x0,1.8245),(x0+.022,zt),(x1-.022,zt),(x1,1.8245),(x1,1.7975),(x0,1.7975)]
    g=DK.plan('inlet',sl,f0,f1,ca,0);body=DK.box('body',(.576,1.488),(f0+.032,f1-.012),(1.737,1.80),ca,0);boolean(g,body,'UNION')
    c=DK.side('c',[(zt-.0225,f0-.01),(zt+.01,f0-.01),(zt+.01,f0+.035),(zt+.0001,f0+.022),(zt-.0225,f0-.0001)],x0-.02,x1+.02,None,0);boolean(g,c)
    rows=[(.594,.789),(.811,1.021),(1.043,1.249),(1.271,1.470)];d0,d1=.822,1.505
    for i,(a,b) in enumerate(rows):
        s_=d0 if i in(0,3) else d0+.020;q=[(a,s_),(b,s_),(b,d1),(a,d1)]
        if i in(1,2):      # room for the filler cap boss
            cc=(CX,.898);r=.112;arc=[(cc[0]+r*math.cos(t),cc[1]+r*math.sin(t)) for t in np.linspace(math.radians(174 if i==1 else 6),math.radians(96 if i==1 else 84),9)]
            q=[(a,d0),(a+.105,d0)]+arc+[(b,d1),(a,d1)] if i==1 else [(b-.105,d0),(b,d0),(b,d1),(a,d1)]+arc[::-1]
        boolean(g,DK.poly('c',rpoly(q,.012,3) if i in(0,3) else q,1.70,1.90,None,0))
    bevel(g,.0035,2,35);sm(g,35);out.append(g)
    for i,(a,b) in enumerate(rows):
        for k in range(8):
            d=d0+(d1-d0)*(k+1)/9
            if i in(1,2) and d<.898+.095: continue
            n=9;T=.0135;bow=.026;t=np.linspace(-1,1,n);cx_=(a+b)/2;w=(b-a)/2+.006;P_=[(cx_+w*u,d-bow*(1-u*u)+.010-T) for u in t]+[(cx_+w*u,d-bow*(1-u*u)+.010+T) for u in t[::-1]]
            out.append(DK.poly('slat',P_,1.742,zt-.0045,ca,.0030));out[-1]['lo']=.35
    for f in(.943,1.084,1.224,1.365,1.505): 
        boolean(g,DK.lathe('c',[(-.015,0),(-.015,.0215),(-.004,.0215),(.004,.027),(.004,0)],(.5605,f,zt-.002),None,seg=28));out+=sockbolt(.5605,f,zt-.011,M['steel'],.0165)
    boolean(g,DK.lathe('c',[(-.02,0),(-.02,.0205),(-.004,.0205),(.004,.027),(.03,.030),(.03,0)],(1.497,1.503,1.834),None,seg=28));out+=sockbolt(1.497,1.503,1.826,M['steel'],.0165)
    sm(g,35)
    out.append(capo('fuelcap',[(-.02,0),(-.02,.085),(.004,.085),(.010,.080),(.013,.070),(.0145,.05),(.0145,0)],(CX,.898,zt-.006),ca,.100,.026,.009));out.append(lathe('capring',[(-.02,.086),(-.02,.108),(.001,.108),(.004,.103),(.004,.091),(.001,.086)],DK.p(CX,.898,zt-.001),Vector((0,0,1)),ca,64,32,True))
    out.append(mesh(M,x0+.030,x1-.055,f0+.045,f1-.004,zt+.0015));out+=meshborder(M,zt)
    # ---- solid panel: heavy casting swelling to the hinge
    h=1.926;p0=1.5315;z0=1.7975;Rk=.0370;zk=z0+Rk+.0003
    def zf(x,d):
        t=np.clip((d-p0)/(h-p0),0,1.2);z=1.8415+.006*sm01(t/.45)+.024*sm01((t-.55)/.40);px=np.abs(x-CX);jg=.004*nz(x,d,60,60,5);pad=sm01((.143+jg-px)/.008)*sm01((d-1.597+jg)/.009);z=np.maximum(z+0*pad,z*(1-pad)+pad*np.maximum(z,1.8630));z=z-.0045*sm01((1.590-d)/.006)*sm01((x-.64)/.02)
        ed=x1-x;zz=1.8165+.004*t+.046*sm01((t-.22)/.62);z=np.minimum(z,zz+np.clip(ed-.004,0,1)*.30+.02*np.clip((ed-.10)/.02,0,1)**2)
        ed=x-x0;z=np.minimum(z,1.838+.028*sm01((t-.45)/.5)+ed*.5);z=z-.010*np.clip(1-(d-p0)/.010,0,1)**2
        return z+.0022*nz(x,d,28,28,1)+.0020*nz(x,d,8,8,2)+.0007*nz(x,d,95,95,3)-.0009*np.exp(-((x-1.42)/.08)**2-((d-1.80)/.07)**2)
    pan=heightfield('panel',np.linspace(x0,x1,190),np.linspace(p0,h-.041,72),zf,z0,ca)
    # hinge knuckles: panel outside, grille in the middle
    def barrel(xa,xb,dstart):
        n=26;q=[(Rk*math.cos(a)+zk,h+Rk*math.sin(a)) for a in np.linspace(-math.pi/2,math.pi/2,n)][::-1];q=[(o_,d_) for o_,d_ in q];hz=1.872
        prof=[(z0,dstart),(z0,h-.004)]+[(zk+Rk*math.sin(a),h+Rk*math.cos(a)) for a in np.linspace(-math.pi/2,math.pi/2,16)]+[(1.8685,dstart)];return DK.side('barrel',prof,xa,xb,ca,.004,3)
    out+=[barrel(x0+.0005,.7335,h-.055),barrel(1.3335,x1-.0005,h-.055)]
    B_=[(.5605,p0+.025),(.6170,p0+.028),(.882,p0+.024),(1.182,p0+.024),(1.447,p0+.030),(.556+.006,1.878),(1.500,1.714),(1.500,1.866)];cs=[]
    zb=lambda x,d: float(zf(np.array([[x]]),np.array([[d]]))[0,0])
    zz=[]
    for x,d in B_:
        z=min(zb(x,d),1.862);zz.append(z);cs.append(DK.lathe('c',[(-.024,0),(-.024,.0195),(-.0095,.0195),(-.003,.0255),(.010,.033),(.03,.035),(.03,0)],(x,d,z),None,seg=30))
    for x,d in B_[5:]: pass
    for c in cs: boolean(pan,c)
    fr=DK.side('c',[(1.845,1.840),(1.90,1.800),(1.90,1.90),(1.826,1.90)],1.150,1.300,None,.010);boolean(pan,fr);wl=DK.poly('wedge',rpoly([(1.165,1.792),(1.290,1.850),(1.290,1.884),(1.215,1.884)],[.006,.02,.004,.02],4),1.838,1.8655,ca,.004);out.append(wl)          # finger recess
    sm(pan,40);out.append(pan)
    for (x,d),z in zip(B_,zz): out+=sockbolt(x,d,z-.0125,M['steel'],.0168)
    for xa,sg in((x0+.0006,-1),(x1-.0006,1)): out.append(DK.lathe('hpin',[(-.02,0),(-.02,.0165),(.0002,.0165),(.0016,.015),(.0016,0)],(xa,h,zk-.002),ca,(sg,0,0),28))
    zc=1.8625;out.append(capo('coolcap',[(-.02,0),(-.02,.0855),(.002,.0885),(.007,.0885),(.021,.069),(.0245,.060),(.0252,0)],(CX,1.705,zc),M['castprimer'],.098,.026,.0085,rot=.12));out.append(DK.lathe('capseat',[(-.02,0),(-.02,.104),(-.0008,.102),(.0012,.098),(.0012,0)],(CX,1.705,zc-.0005),ca,seg=64))
    # ---- outlet grille
    o0,o1=h+.043,2.4285;zg=1.851;C=[(x0,o0),(x1,o0),(x1,o1),(x0+.045,o1),(x0,o1-.060)]
    g=DK.poly('outlet',C,z0,zg,ca,0);boolean(g,DK.box('u',(.7385,1.3285),(h+.02,o0+.02),(z0+.004,zg-.0002),ca,0),'UNION')
    b2=[(z0,h+.02),(z0,h)]+[(zk+Rk*math.sin(a),h+Rk*math.cos(a)) for a in np.linspace(-math.pi/2,-math.pi*1.45,16)]+[(zg,o0+.05),(z0+.01,o0+.05)];boolean(g,DK.side('b',b2,.7385,1.3285,ca,0),'UNION')
    # outer edge falls away behind the hinge ; inner edge gets a small chamfer
    boolean(g,DK.plan('c',[(x1-.075,zg+.0006),(x1+.02,zg-.0340),(x1+.02,zg+.05),(x1-.075,zg+.05)],o0+.105,o1+.05,None,0));c=DK.plan('c',[(x1-.075,zg+.0006),(x1+.02,zg-.0340),(x1+.02,zg+.10),(x1-.075,zg+.10)],0,.108,None,0);
    c.data.transform(Matrix.Translation(DK.p(0,o0+.106,0))@Matrix.Rotation(0,4,'X'));bpy.data.objects.remove(c)
    boolean(g,DK.plan('c',[(x0-.01,zg-.018),(x0+.018,zg+.001),(x0+.018,zg+.05),(x0-.01,zg+.05)],o0-.05,o1+.05,None,0))
    rc=[2.049,2.139,2.227,2.317,2.394];fs=[CX+(k-2)*.175 for k in range(5)];hs=[CX+(k-1.5)*.175 for k in range(4)];cc=[]
    for i,d in enumerate(rc):
        L=[(x-.075,x+.075) for x in (fs if i%2==0 else hs)]+([] if i%2==0 else [(CX-.4275,CX-.3725),(CX+.3725,CX+.4275)]);w=.0315 if i<4 else .027
        for a,b in L:
            cr=DK.poly('c',rrect(a,b,d-w,d+w,.013,4),1.77,1.90,None,0)
            for v in cr.data.vertices:             # walls lean and narrow downwards
                q=v.co;k=(zg-q.z)/.055;q.y+=.010*k;q.x+=((a+b)/2-q.x)*.05*max(0,k)
            cc.append(cr)
    bm=bmesh.new()
    for c_ in cc: bm.from_mesh(c_.data);bpy.data.objects.remove(c_)
    boolean(g,obj('c',bm));bevel(g,.0045,3,35);cells(g,.05,DK);wobble(g,.0012,16,3);sm(g,40);out.append(g)
    # hold-open hook of the grille
    hx,hd=1.210,2.030
    for sx in(-.017,.017): out.append(DK.side('hb',rpoly([(zg-.003,hd-.035),(zg+.030,hd-.018),(zg+.044,hd),(zg+.040,hd+.020),(zg+.004,hd+.088),(zg-.003,hd+.088)],[0,.006,.014,.01,.004,0],3),hx+sx-.005,hx+sx+.005,ca,.0015))
    out.append(DK.box('hbase',(hx-.030,hx+.030),(hd-.040,hd+.074),(zg-.004,zg+.003),ca,.002));out.append(DK.weld([(hx+.031,hd-.04,zg+.001),(hx+.031,hd+.08,zg+.001)],.010,ca,4));out.append(DK.weld([(hx-.031,hd-.04,zg+.001),(hx-.031,hd+.08,zg+.001)],.010,ca,5))
    out.append(DK.lathe('hp',[(0,0),(0,.011),(.066,.011),(.066,0)],(hx-.030,hd,zg+.026),M['steel'],(1,0,0),20));out+=DK.hex((hx+.024,hd,zg+.026),M['steel'],.016,(1,0,0),stud=.018)
    out.append(DK.side('hook',hookprof(zg+.028,hd),hx-.0115,hx+.0115,ca,.004,3))
    # tow-cable clamps on the panel
    CLAMP_Z['z']=[zb(1.405,1.768),zb(.700,1.678)];return out
CLAMP_Z={}
def cableclamps(M):
    a,b=CLAMP_Z['z'];return cableclamp(1.405,1.768,a-.003,M,math.radians(-41))+cableclamp(-.700,1.678,b-.003,M,math.radians(-47))
def cableclamp(x,d,z,M,rot=0.):
    ca=M['rolled'];st=M['steel'];o=[DK.box('ccb',(x-.040,x+.040),(d-.020,d+.020),(z,z+.030),ca,.002),DK.box('cct',(x-.040,x+.040),(d-.017,d+.017),(z+.0660,z+.0712),ca,.0015)]
    for sx,wing in((-1,True),(1,False)):
        q=(x+sx*.026,d,z+.026);o.append(DK.lathe('ccs',[(0,0),(0,.0052),(.076 if wing else .052,.0052),(.077 if wing else .053,.004),(.077 if wing else .053,0)],q,st,seg=12))
        if wing:
            o.append(DK.lathe('wn',[(0,0),(0,.010),(.012,.0085),(.012,0)],(q[0],d,z+.0708),ca,seg=20))
            for s_ in(-1,1): o.append(DK.side('wing',rpoly([(z+.074,d+s_*.004),(z+.076,d+s_*.014),(z+.090,d+s_*.021),(z+.102,d+s_*.020),(z+.103,d+s_*.014),(z+.086,d+s_*.006)],.003,3),q[0]-.0018,q[0]+.0018,ca,.0008))
        else: o+=DK.hex((q[0],d,z+.0708),st,.0115,stud=.011)
    T=Matrix.Translation(DK.p(x,d,0))@Matrix.Rotation(rot,4,'Z')@Matrix.Translation(-DK.p(x,d,0))
    for q in o: q.data.transform(T);q.data.update()
    return o
def meshborder(M,zt):
    """flat strips 16 mm wide that hold the mesh down all round, and a ring round the filler boss"""
    ca=M['rolled'];o=[];X0,X1,D0,D1=.5375+.030,1.5275-.055,.762+.045,1.5295-.004;w=.016;z0,z1=zt-.0006,zt+.0038
    c=CX;g=.112;B=[('x',D1-w+.001,X0-.004,X1+.004),('d',X0-.004,D0-.002,D1+.001),('d',X1+.004-w,D0-.002,D1+.001),('x',D0-.002,X0-.004,c-g+.002),('x',D0-.002,c+g-.002,X1+.004)]
    for i,(k,a,b0,b1) in enumerate(B):
        e=.0004*(i%2);x,d=((b0,b1),(a,a+w)) if k=='x' else ((a,a+w),(b0,b1));q=DK.box('mstrip',x,d,(z0,z1+e),ca,.0008);grid(q,.04);out_=DK.v(0,0,1);warp(q,.0007,9,i,out_);sm(q,30);o.append(q);n=max(2,round((b1-b0)/.13))
        for j in range(n): t=b0+(b1-b0)*(j+.5)/n;p=(t,a+w/2) if k=='x' else (a+w/2,t);o+=slotscrew('msc',DK.p(p[0],p[1],z1-.0004),DK.v(0,0,1),M['steel'],.0045,.0014,j*1.7+i)
    an=np.linspace(math.radians(-55),math.radians(235),40);ri=.1085;ro=ri+.013;ring=[(c+ro*math.cos(a),.898+ro*math.sin(a)) for a in an]+[(c+ri*math.cos(a),.898+ri*math.sin(a)) for a in an[::-1]];o.append(DK.poly('mring',ring,z0,z1+.0006,ca,.0008));return o
def mesh(M,x0,x1,d0,d1,z):
    """modern expanded metal: diamonds 45 mm long fore and aft, 21 mm wide ; cut round the filler cap, slightly buckled"""
    A,B=.0225,.0105;w=.0016;t=.0014;nx=int((x1-x0)/B);nd=int((d1-d0)/A);bm=bmesh.new();cap=(CX,.898)
    pt=lambda i,j,k: (x0+(i+(.5 if 1 else 0)*0)*B+k,d0+j*A)
    def node(i,j): return x0+i*B,d0+j*A,z+.0022*noise.noise(Vector((i*.23,j*.33,3)))+.0018*noise.noise(Vector((i*.05,j*.08,9)))
    for i in range(0,nx-1,2):
        for s_ in(0,1):
            for j in range(nd):
                a=(i+(j%2 if s_==0 else 2-(j%2)),j);b=(i+((j+1)%2 if s_==0 else 2-((j+1)%2)),j+1)
                if a[0]>nx or b[0]>nx: continue
                pa,pb=node(*a),node(*b);mx=((pa[0]+pb[0])/2-cap[0],(pa[1]+pb[1])/2-cap[1])
                if math.hypot(*mx)<.112 or(abs(mx[0])<.110 and mx[1]<0): continue
                da=1 if b[0]>a[0] else -1;V_=[]
                for q,e in((pa,-1),(pb,1)):
                    for dx,dz in((-w,-t),(w,-t*.2),(w,t),(-w,t*.2)): V_.append(bm.verts.new(DK.p(q[0]+dx+da*e*.0002,q[1]+e*.0012,q[2]+dz+s_*.0006)))
                for k in range(4): bm.faces.new((V_[k],V_[(k+1)%4],V_[4+(k+1)%4],V_[4+k]))
                bm.faces.new(V_[:4]);bm.faces.new(V_[4:])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj('inlet_mesh',bm,M['cast'],30)
def deckplate(M):
    ca=M['sootcast'];st=M['sootrolled'];out=[];z0,z1=1.7965,1.822;f0,f1=2.0445,2.4325;W=.5345
    q=[(-W,f0),(-.448,f0),(-.448,f0+.066),(-.342,f0+.066),(-.342,f0),(.342,f0),(.342,f0+.066),(.448,f0+.066),(.448,f0),(W,f0),(W,f1),(-W,f1)];o=DK.poly('rdeck',q,z0,z1,ca,0)
    B_=[(x,f1-.022) for x in(-.518,-.425,-.325,-.050,.050,.325,.425,.518)]+[(s_*.518,f1-.022-.114*k) for k in(1,2) for s_ in(-1,1)]+[(x,f0+.0215) for x in(-.518,-.26,-.13,0,.13,.26,.518)]
    for x,d in B_: boolean(o,DK.lathe('c',[(-.012,0),(-.012,.0115),(-.002,.0180),(.004,.0180),(.004,0)],(x,d,z1),None,seg=24))
    for i,(x,d) in enumerate(B_): out.append(DK.lathe('csk',[(-.02,0),(-.02,.010),(-.013,.0105),(-.0045,.0162),(-.0040,.0155),(-.0040,.0065),(-.010,.0060),(-.010,0)],(x,d,z1),st,seg=24))
    # intake cap (right), oil cap, drain screw, snorkel dome (left)
    boolean(o,DK.lathe('c',[(-.03,0),(-.03,.0775),(.05,.0775),(.05,0)],(-.180,2.313,z1),None,seg=64));boolean(o,DK.lathe('c',[(-.03,0),(-.03,.0425),(.05,.0425),(.05,0)],(-.028,2.348,z1),None,seg=48));boolean(o,DK.lathe('c',[(-.03,0),(-.03,.0265),(.05,.0265),(.05,0)],(-.255,2.170,z1),None,seg=32))
    bevel(o,.003,2,35);cells(o,.05,DK);wobble(o,.0011,22,4);sm(o,38);out.append(o)
    out.append(lathe('caprim',[(-.004,.0778),(.006,.0785),(.0095,.0820),(.0100,.0880),(.0075,.0960),(.002,.106),(-.004,.110)],DK.p(-.180,2.313,z1),Vector((0,0,1)),ca,72,60,True));out.append(capo('intakecap',[(-.03,0),(-.03,.0755),(.001,.0755),(.007,.0735),(.0110,.066),(.0130,.050),(.0135,0)],(-.180,2.313,z1),ca,.100,.027,.010,rot=.45))
    out.append(capo('oilcap',[(-.03,0),(-.03,.0408),(-.004,.0408),(-.002,.039),(0,.034),(0,0)],(-.028,2.348,z1),ca,.056,.015,.008,48,.35));out.append(DK.lathe('drain',[(-.03,0),(-.03,.0250),(-.003,.0250),(-.001,.0235),(-.001,.012),(-.010,.011),(-.010,0)],(-.255,2.170,z1),st,seg=32))
    x,d=.190,2.263;prof=[(-.004,0),(-.004,.1680),(.003,.1660),(.010,.1610),(.030,.1590),(.050,.1510),(.068,.1370),(.081,.1170),(.0905,.0920),(.0965,.0620),(.0998,.0300),(.1008,0)];parts=[DK.lathe('d',prof,(x,d,z1),ca,seg=72)]
    for s_ in(-1,1): parts+=[DK.lathe('e',[(-.003,0),(-.003,.043),(.034,.036),(.041,.030),(.041,0)],(x+s_*.195,d,z1),ca,seg=40),DK.box('e',sorted((x+s_*.14,x+s_*.195)),(d-.030,d+.030),(z1-.003,z1+.037),ca,.008)]
    sn=cast('snorkel',parts,ca,.0035,3,.0012,55,2);sn['lo']=.08
    for s_ in(-1,1): boolean(sn,DK.lathe('c',[(-.001,0),(-.001,.0165),(.036,.0165),(.043,.020),(.055,.022),(.055,0)],(x+s_*.195,d,z1+.001),None,seg=32));out.append(DK.lathe('es',[(0,0),(0,.0160),(.010,.0160),(.011,.0145),(.011,.007),(.005,.006),(.005,0)],(x+s_*.195,d,z1),st,seg=24))
    sm(sn,60);out.append(sn)
    # hinge lugs of the hatch, on the rear plate
    for m in(-1,1):
        x=m*.395;q=[DK.box('h',(x-.092,x+.092),(f0+.010,f0+.074),(z0,z1+.012),ca,.010,3),DK.box('h',sorted((x+m*.050,x-m*.022)),(f0+.012,f0+.064),(z0,z1+.046),ca,.014,3),DK.plan('h',[(x-m*.105,z1-.004),(x+m*.10,z1-.004),(x+m*.066,z1+.024),(x-m*.045,z1+.024)],f0+.014,f0+.070,ca,.006,2)]
        h=cast('hingelump',q,ca,.0045,4,.0016,55,m);h['lo']=.1;out.append(h)
    out.append(DK.box('tab',(-.100,-.045),(f0+.030,f0+.050),(z1-.002,z1+.018),ca,.004));return out
def hatch(M):
    ca=M['sootrolled'];cc=M['sootcast'];st=M['sootrolled'];out=[];z0,z1=1.7975,1.8225;f0,f1=.9035,2.0415;W=.5335
    o=DK.box('hatch',(-W,W),(f0,f1),(z0,z1),ca,0);boolean(o,DK.poly('c',rrect(-.2655,.2655,1.103-.0305,1.103+.0305,.030,8),1.75,1.88,None,0));boolean(o,DK.lathe('c',[(-.1,0),(-.1,.19),(.1,.19),(.1,0)],(0,1.618,z1),None,seg=64))
    LA=[(s_*.350,.972) for s_ in(-1,1)]+[(s_*.475,1.502) for s_ in(-1,1)];SE=[(s_*x,d) for s_ in(-1,1) for x,d in((.180,.962),(.490,1.377),(.200,1.988))]
    for x,d in LA: boolean(o,DK.lathe('c',[(-.009,0),(-.009,.0262),(.01,.0262),(.01,0)],(x,d,z1),None,seg=32))
    for x,d in SE: boolean(o,DK.lathe('c',[(-.0118,0),(-.0118,.0212),(.01,.0212),(.01,0)],(x,d,z1),None,seg=32))
    bevel(o,.0035,3,35);cells(o,.06,DK);wobble(o,.0013,5,3);sm(o,35);out.append(o)
    for i,(x,d) in enumerate(LA):
        b=DK.lathe('lat',[(-.03,0),(-.03,.0250),(-.002,.0250),(0,.0235),(0,0)],(x,d,z1),st,seg=32);c=DK.box('c',(x-.010,x+.010),(d-.010,d+.010),(z1-.012,z1+.01),None,.001,1,rot=0);c.data.transform(Matrix.Translation(DK.p(x,d,0))@Matrix.Rotation(.785,4,'Z')@Matrix.Translation(-DK.p(x,d,0)));boolean(b,c);sm(b,30);out.append(b);out.append(DK.box('claw',(x-.012,x+.012),(d-.050,d+.014),(z0-.030,z0-.018),st,.003));out.append(DK.lathe('sh',[(0,0),(0,.013),(.02,.013),(.02,0)],(x,d,z0-.018),st,seg=16))
    for i,(x,d) in enumerate(SE):
        if d>1.9: out.append(DK.lathe('sealh',[(-.012,0),(-.012,.0209),(-.0105,.0209),(-.0105,0)],(x,d,z1),st,seg=24));continue
        b=DK.lathe('seal',[(-.03,0),(-.03,.0200),(-.001,.0200),(0,.0185),(0,.0165),(-.002,.0155),(-.002,.0135),(0,.0125),(0,.0075),(-.004,.0072),(-.004,0)],(x,d,z1),st,seg=32)
        for a in(.785,-.785): c=DK.box('c',(x-.025,x+.025),(d-.0025,d+.0025),(z1-.003,z1+.01),None,0);c.data.transform(Matrix.Translation(DK.p(x,d,0))@Matrix.Rotation(a+i*.4,4,'Z')@Matrix.Translation(-DK.p(x,d,0)));boolean(b,c)
        sm(b,30);out.append(b)
    for s_ in(-1,1):       # grab rails
        x=s_*.457;out.append(DK.tube('rail',[(x,.964,z1-.004),(x,.965,z1+.034),(x+s_*.001,.976,z1+.047),(x+s_*.004,1.00,z1+.050),(x+s_*.003,1.13,z1+.049),(x-s_*.001,1.262,z1+.050),(x,1.284,z1+.046),(x,1.294,z1+.034),(x,1.295,z1-.004)],.0085,M['steel'],14))
        for d in(.964,1.295): out.append(weld('w',ringpts(DK.p(x,d,z1+.001),(0,0,1),.011,14),.008,ca,int(d*9),True,.0022))
    # hinge pads with the arms that reach into the notches
    for s_ in(-1,1):
        x=s_*.395;q=rpoly([(x-.0825,1.862),(x+.0825,1.862),(x+.0825,2.030),(x+.050,2.030),(x+.050,2.040),(x-.050,2.040),(x-.050,2.030),(x-.0825,2.030)],[.030,.030,.02,0,0,0,0,.02],5);pad=[DK.poly('hp',q,z1-.004,z1+.015,cc,0),DK.side('ha',[(z1+.0,1.965),(z1+.016,1.965),(z1+.026,2.005),(z1+.028,2.030),(z1+.022,2.042),(z1+.010,2.046),(z1+.0,2.044)],x-.048,x+.048,cc,0)]
        h=cast('hpad',pad,cc,.004,3,.0010,60,s_);h['lo']=.1;out.append(h);out.append(DK.weld([(x-.0835,2.028,z1+.002),(x-.0845,1.885,z1+.002),(x-.062,1.861,z1+.002),(x+.062,1.861,z1+.002),(x+.0845,1.885,z1+.002),(x+.0835,2.028,z1+.002)],.012,ca,3))
        out.append(DK.lathe('hpin',[(0,0),(0,.0085),(.112,.0085),(.112,0)],(x-.056,2.034,1.834),st,(1,0,0),18))
    # raised rim round the air slot
    rim=DK.poly('rim',[(-.3275,1.103-.0825),(.3275,1.103-.0825),(.3275,1.103+.060),(.262,1.103+.0825),(-.262,1.103+.0825),(-.3275,1.103+.060)],z1-.002,z1+.010,ca,0);boolean(rim,DK.poly('c',rrect(-.2655,.2655,1.103-.0305,1.103+.0305,.030,8),1.75,1.88,None,0));bevel(rim,.002,2);sm(rim,30);out.append(rim);out.append(DK.weld([(-.329,1.021,z1+.001),(.329,1.021,z1+.001),(.329,1.187,z1+.001),(-.329,1.187,z1+.001)],.009,ca,6,True))
    # ventilator cowl with star knob
    c=(0,1.618,z1);cw=DK.lathe('cowl',[(.010,.205),(.010,.2400),(.013,.2450),(.022,.2475),(.050,.2445),(.057,.2425),(.0605,.2405),(.094,.2350),(.0990,.2325),(.1010,.2270),(.1020,.10),(.1020,.045),(.1015,0)],c,cc,seg=128,smooth=38);grid(cw,.05);dent(cw,DK.p(.10,1.70,z1+.102),.14,.0035,(0,0,-1));dent(cw,DK.p(-.12,1.53,z1+.102),.12,.0025,(0,0,-1));sm(cw,38);out.append(cw)
    out.append(DK.lathe('cowlring',[(0,.198),(0,.214),(.011,.214),(.011,.198),(0,.198)],c,cc,seg=96));out.append(DK.lathe('cowlin',[(-.03,0),(-.03,.19),(-.02,.19),(-.02,0)],c,st,seg=48))
    n=8;an=np.linspace(0,2*math.pi,145)[:-1];pr=[(.018,.000),(.018,.007),(.026,.0085),(.0385,.0105),(.0430,.0145),(.0440,.0190),(.0415,.0235),(.035,.0275),(.024,.0305),(.012,.0320),(.0008,.0325)]
    def f(a,j_):
        i_=np.round(j_).astype(int);r_=np.array([q[0] for q in pr])[i_];h_=np.array([q[1] for q in pr])[i_];lo=np.clip((r_-.020)/.018,0,1);r2=r_*(1+lo*(.13*np.cos(n*a)-.03));return r2*np.cos(a),1.618+r2*np.sin(a),z1+.1015+h_
    kn=skin('star',f,an,np.arange(len(pr)),.0025,M['steel'],DK,(),True,smooth=60);out.append(kn)
    # hold-open hook over the seam
    x,d=-.070,1.945
    out.append(DK.poly('hf',[(x-.050,d-.045),(x+.050,d-.045),(x+.036,d+.040),(x-.036,d+.040)],z1-.003,z1+.010,cc,.004))
    for s_ in(-1,1.35): out.append(DK.side('he',rpoly([(z1+.006,d-.040),(z1+.030,d-.024),(z1+.045,d-.006),(z1+.040,d+.012),(z1+.006,d+.034)],[0,.01,.012,.01,0],3),x+s_*.019-.007,x+s_*.019+.007,cc,.0025))
    out.append(DK.lathe('hp',[(0,0),(0,.0085),(.060,.0085),(.060,0)],(x-.034,d-.004,z1+.030),st,(1,0,0),16))
    out.append(DK.side('hk',rpoly([(z1+.012,d-.022),(z1+.040,d-.020),(z1+.064,d-.012),(z1+.082,d-.022),(z1+.086,d-.014),(z1+.080,d+.006),(z1+.056,d+.020),(z1+.012,d+.026)],[.006,.01,.012,.002,.002,.012,.02,.006],4),x-.027,x-.002,cc,.004,3));out.append(DK.lathe('tail',[(0,0),(0,.0125),(.002,.0145),(.080,.0135),(.083,.011),(.083,0)],(x-.010,d+.040,z1+.012),cc,(-1,0,0),18))
    out.append(DK.weld([(x-.052,d-.046,z1+.001),(x+.052,d-.046,z1+.001),(x+.038,d+.042,z1+.001),(x-.038,d+.042,z1+.001)],.009,ca,2,True))
    # stiffeners underneath (seen when it stands open)
    for s_ in(-1,1): out.append(DK.box('stiff',sorted((s_*.505,s_*.497)),(.99,1.85),(z0-.022,z0+.002),ca,.002))
    out+=duct(M,z1+.010);return out
SP=lambda m:(V(m*.365,-1.690,1.9080),V(m*.46,-.86,.045).normalized())       # spigot end of the duct, direction rearward
def duct(M,z):
    """V-shaped intake duct: flat box on the slot rim, two flat arms, round spigots, wire latches"""
    sh=M['sheet'];out=[];zb,zt=z+.001,z+.094
    q=[(-.322,1.024),(.322,1.024),(.327,1.170),(.408,1.500),(.276,1.532),(.128,1.186),(-.128,1.186),(-.276,1.532),(-.408,1.500),(-.327,1.170)]
    b=DK.poly('duct',rpoly(q,[.012,.012,.03,.0,.0,.03,.03,.0,.0,.03],4),zb+.006,zt,sh,0);bevel(b,.007,3,40);cells(b,.03,DK);wobble(b,.0018,8,2);sm(b,35);out.append(b)
    out.append(DK.poly('dfoot',rrect(-.332,.332,1.017,1.194,.010,3),z-.0005,z+.006,sh,.0012))
    for m in(-1,1):
        E,n=SP(m);a=DK.p(m*.276,1.532,0);c=DK.p(m*.408,1.500,0);bm=bmesh.new();R=[];N_=32;mid=(a+c)/2
        for k in range(9):       # loft rectangle -> round
            t=k/8;e=t*t*(3-2*t);cen=mid.lerp(E-n*.045,t);cen.z=((zb+.006+zt)/2)*(1-t)+(E-n*.045).z*t;u=(c-a).normalized().lerp(V(n.y*-1*-1,0,0).normalized()*0+Vector((-n.y,n.x,0)).normalized()*(1 if Vector((-n.y,n.x,0)).dot(c-a)>0 else -1),t).normalized();ring=[]
            for i in range(N_):
                g=2*math.pi*i/N_;cg,sg=math.cos(g),math.sin(g);p_=.16;hw,hh=(c-a).length/2-.0004,(zt-zb-.006)/2-.0004;rx=math.copysign(abs(cg)**p_,cg)*hw*(1-e)+cg*.0560*e;rz=math.copysign(abs(sg)**p_,sg)*hh*(1-e)+sg*.0560*e;ring.append(bm.verts.new(cen+u*rx+Vector((0,0,rz))))
            R.append(ring)
        for A,B in zip(R,R[1:]):
            for i in range(N_): bm.faces.new((A[i],A[(i+1)%N_],B[(i+1)%N_],B[i]))
        bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);out.append(obj('trans',bm,sh,40))
        out.append(tube('spigot',[E-n*.048,E+n*.004],.0560,sh,36,smooth=False));out.append(lathe('sbead',[(0,.055),(0,.0595),(.003,.0610),(.006,.0595),(.006,.055)],E-n*.046,n,sh,40,40,True));out.append(lathe('sbead',[(0,.055),(0,.0600),(.004,.0620),(.010,.0600),(.010,.055)],E-n*.014,n,sh,40,40,True))
        for s_ in(-1,1):      # over-centre wire latches
            sd=Vector((-n.y,n.x,0)).normalized()*s_;p0=E-n*.050+sd*.060-Vector((0,0,.006));out.append(boxo('lb',Matrix.Translation(p0+sd*.004)@n.to_track_quat('Y','Z').to_matrix().to_4x4(),(.012,.034,.022),sh,.002));out.append(tube('lw',[p0+sd*.012+Vector((0,0,.010)),p0+n*.030+sd*.010+Vector((0,0,.012)),p0+n*.046+sd*.008+Vector((0,0,.002)),p0+n*.030+sd*.010-Vector((0,0,.010)),p0+sd*.012-Vector((0,0,.010))],.0020,M['steel'],7,step=.005));out.append(tube('ll',[p0+sd*.012,p0-n*.018+sd*.026,p0-n*.036+sd*.030-Vector((0,0,.006))],.0042,M['steel'],8,flat=.6,step=.006))
    return out
def hoses(M):
    out=[]
    def hose(name,a,na,b,nb,sag,mat,r=.0570,kind=0):
        """kind 0: fine folded ribs, slightly many-sided; kind 1: smooth interlocked metal hose with thin grooves"""
        pitch=.0057 if kind==0 else .0084;L=(b-a).length;pts=[a,a+na*L*.10,a.lerp(b,.34)+(na-nb)*L*.030+Vector((0,0,sag)),a.lerp(b,.68)+(na-nb)*L*.030+Vector((0,0,sag*.8)),b-nb*L*.10,b];S_=smooth_path(pts,.004);A=[0]
        for p,q in zip(S_,S_[1:]): A.append(A[-1]+(q-p).length)
        n=int(A[-1]/pitch);prof=tuple((k/6,.0019*(.5-.5*math.cos(2*math.pi*k/6))**.65) for k in range(6)) if kind==0 else ((0,-.0014),(.05,-.0014),(.10,-.0001),(.24,.0006),(.72,.0007),(.92,.0002));ts=[];rs=[]
        for i in range(n):
            for u,h in prof: ts.append((i+u)*pitch);rs.append(r+h)
        P=[];j=0
        for t in ts:
            while j<len(A)-2 and A[j+1]<t: j+=1
            P.append(S_[j].lerp(S_[j+1],(t-A[j])/(A[j+1]-A[j])))
        seg=48;q_=len(prof);bm=bmesh.new();N0=None;R=[];CS=[(math.cos(2*math.pi*k/seg),math.sin(2*math.pi*k/seg)) for k in range(seg)]
        for i,p in enumerate(P):
            t=(P[min(i+q_,len(P)-1)]-P[max(i-q_,0)]).normalized();N0=t.orthogonal().normalized() if N0 is None else (N0-t*N0.dot(t)).normalized();w=t.cross(N0);R.append([bm.verts.new(p+(N0*c_+w*s_)*rs[i]) for c_,s_ in CS])
        for A_,B_ in zip(R,R[1:]):
            for k in range(seg): bm.faces.new((A_[k],A_[(k+1)%seg],B_[(k+1)%seg],B_[k]))
        bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat,60);o['lo']=.08;return o,P
    tan,blk=M['hosetan'],M['hoseblack']
    for m in(1,-1):
        E,n=upper_end(m);S_,d=SP(m);o,_=hose('hose_out',E+n*.012,n,S_-d*.004,-d,.004,tan if m>0 else blk,kind=0);out.append(o)
        out.append(lathe('cuff',[(-.010,.050),(-.010,.0615),(.012,.0615),(.016,.0585),(.016,.050)],E+n*.012,n,tan if m>0 else blk,36,40,True))
        out.append(lathe('cuff',[(-.030,.0560),(-.030,.0600),(-.026,.0615),(.010,.0615),(.014,.0590),(.014,.0560)],S_-d*.004,d,blk,36,40,True))
        E,n=lower_end(m);F_=V(m*.2761,-1.8407,1.951);dn=V(-m*.60,.80,-.02).normalized();fn=V(-m*.985,-.12,.0).normalized();o,_=hose('hose_in',E+n*.012,n,F_,dn,-.016,blk,kind=1);out.append(o);out.append(lathe('cuff',[(-.010,.050),(-.010,.0615),(.012,.0615),(.016,.0585),(.016,.050)],E+n*.012,n,blk,36,40,True))
        q=F_+dn*.030+fn*.030;dm=M['disctan'] if m<0 else blk;out.append(lathe('cuff',[(-.03,.0560),(-.03,.0600),(.006,.0610),(.010,.0585),(.010,.056)],F_,dn,blk,36,40,True));out.append(tube('endpipe',[F_-dn*.004,F_+dn*.022,F_+dn*.028+fn*.016,q+fn*.001],.0555,blk,32,.006));out.append(lathe('disc',[(0,0),(0,.0985),(.0012,.1),(.0032,.1),(.0045,.0985),(.0045,0)],q,fn,dm,56))
        for p in ringpts(q+fn*.0040,fn,.078,4,.6): out+=hexbolt('db',p,fn,M['bolt'],.008,True)
        # modern clamp over both hoses
        fa,fb=((.505,1.700),(.222,1.905)) if m>0 else ((-.490,1.672),(-.226,1.905));bk=M['blackpaint'];z=1.8225;zt=2.022;A=DK.p(*fa,0);B=DK.p(*fb,0);u=(B-A).normalized();w=Vector((-u.y,u.x,0));L=(B-A).length;Mx=lambda p:Matrix((u,w,Vector((0,0,1)))).transposed().to_4x4() if 0 else Matrix.Translation(p)@Matrix((u,w,Vector((0,0,1)))).transposed().to_4x4()
        out.append(boxo('bar',Mx((A+B)/2+Vector((0,0,zt))),(L+.050,.028,.006),bk,.0015));mid=(A+B)/2
        for p in(A,B):
            out.append(boxo('foot',Mx(p+Vector((0,0,z+.005))),(.036,.036,.013),bk,.002));out.append(lathe('stud',[(0,0),(0,.0060),(zt+.030-z,.0060),(zt+.032-z,.0045),(zt+.032-z,0)],p+Vector((0,0,z)),(0,0,1),bk,14));out+=hexbolt('n',p+Vector((0,0,zt+.003)),(0,0,1),M['bolt'],.012,True);out+=hexbolt('n',p+Vector((0,0,zt-.003)),(0,0,-1),bk,.012,True);out+=hexbolt('n',p+Vector((0,0,z+.0115)),(0,0,1),bk,.013,False)
        # box-section spacers above and below, angle piece
        def boxsec(p,l,h,t=.003):
            q=[(-l/2,-h/2),(l/2,-h/2),(l/2,h/2),(-l/2,h/2)];o=prism('sec',q,-.014,.014,Mx(p),bk,0);boolean(o,prism('c',[(a_*(1-2*t/l),b_*(1-2*t/h)) for a_,b_ in q],-.03,.03,Mx(p),None));bevel(o,.0008,1);sm(o,30);return o
        out.append(boxsec(A.lerp(B,.62)+Vector((0,0,zt-.003-.015)),.050,.030));out.append(boxsec(A.lerp(B,.70)+Vector((0,0,z+.020)),.050,.040));out.append(boxsec(A.lerp(B,.18)+Vector((0,0,zt-.003-.020)),.036,.040));out.append(boxsec(A.lerp(B,.22)+Vector((0,0,z+.012)),.040,.024))
    return out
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
# ================================================================== BUILD
def own_mats(M):
    import mats2;c=lambda n,*a,**k: n in M or M.__setitem__(n,mats2.coat(n,*a,**k))
    c('exhaustblack','35322c','3f3a31',cast=.7,wear=.9,primer='5a4636',bare='6b6764',dust=.2,dustc='7d6c50',dirt=.5,dirtc='191716',rough=(.55,.75),metal=.2)
    c('blackpaint','2b2b2c','343434',cast=.05,wear=1.4,primer='5c4c3c',bare='85817c',dust=.3,rough=(.4,.6));c('hosetan','75684b','6a5c40',cast=0,wear=1.2,primer='5d5a55',bare='918a7a',dust=.35,rough=(.45,.62),streak=.3)
    c('hoseblack','413f40','4b4844',cast=0,wear=1.4,primer='6a5a42',bare='8d8984',dust=.3,rough=(.4,.6));c('disctan','8a7a5c','7a6d55',cast=.05,wear=1.6,primer='45433f',bare='5a5753',dust=.25,spot=1.2);c('bolt','8f8a80','7f7a70',cast=0,wear=1,primer='6a5a42',bare='b0aca6',dust=.2,rough=(.35,.5),metal=.5)
    c('strap','8c7a50','7c6b46',cast=.1,wear=.5,primer='5a4a34',bare='8a7a58',dust=.35,rough=(.65,.8),grain=1.8);c('castprimer','a29066','8d8258',cast=.8,wear=1.6,primer='a3b592',bare='8fae96',dust=.5);c('woodburnt','5a432e','3a2e25',cast=0,wear=.7,primer='7a5a40',bare='8a6a4c',rough=(.55,.75),grain=1.8)
    c('sootrolled','7f6f50','665a42',camo=.4,cast=.12,wear=.9,primer='6a5a42',dust=.45,dustc='6f6350',dirt=.95,dirtc='332c22',rough=(.6,.82),spot=.5);c('sootcast','7d6e52','62573f',camo=.4,cast=.7,wear=.9,primer='6a5a42',dust=.45,dustc='736650',dirt=.95,dirtc='332c22',rough=(.62,.85),spot=.5)
    c('feifel','816f4a','625a3e',camo=.55,cast=.02,wear=.6,spot=.35,dust=.35,dustc='7d6c4c',dirt=.7,dirtc='3a3226')
    return M
PARTS=dict(exhaust=lambda M:exhaust(1,M)+exhaust(-1,M),shield=lambda M:shield(1,M)+shield(-1,M),feifel=lambda M:feifel(1,M)+feifel(-1,M),mudguard=lambda M:mudguard(1,M)+mudguard(-1,M),starter=lambda M:starter(M),jack=lambda M:jack(M),toolbox=lambda M:toolbox(M),lower=lambda M:lower(M),
 sides=lambda M:(lambda L:L+mirrored(L)+cableclamps(M))(side_casting(M)),deckplate=lambda M:deckplate(M),hatch=lambda M:hatch(M),hoses=lambda M:hoses(M))
WHERE=dict(sides='deck',deckplate='deck',hatch='deck_hatch',hoses='hoses')
def partial(M,names):
    """only some parts, for quick previews"""
    import time;own_mats(M);G_={}
    with quick():
        for n in names: t=time.time();L=PARTS[n](M);G_.setdefault(WHERE.get(n,'rear'),[]).extend(L);print('T %-10s %5.1fs %7d'%(n,time.time()-t,ntris(L)),flush=True)
    return G_
def build(M): return partial(M,list(PARTS))
