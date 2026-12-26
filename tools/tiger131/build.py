import bpy,bmesh,json,sys,math,numpy as np
from mathutils import Vector,Matrix
from cam import cam,W,H
from meas import hit,ray,c as CP
P=json.load(open('campose.json'));AZ=2.228
V=lambda x,F,z:Vector((x,-F,z))
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
def link(o,mat=None):
    bpy.context.scene.collection.objects.link(o)
    if mat: o.data.materials.append(mat)
    return o
def obj(name,bm,mat=None,smooth=None):
    me=bpy.data.meshes.new(name);bm.normal_update();bm.to_mesh(me);bm.free();o=link(bpy.data.objects.new(name,me),mat)
    if smooth is not None: sm(o,smooth)
    return o
def sm(o,ang=30):
    bpy.context.view_layer.objects.active=o;o.select_set(True)
    if ang>=180: bpy.ops.object.shade_smooth()
    else: bpy.ops.object.shade_smooth_by_angle(angle=math.radians(ang))
    o.select_set(False)
def apply(o,m):
    with bpy.context.temp_override(object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=m.name)
def bevel(o,w,seg=2,ang=30):
    m=o.modifiers.new('b','BEVEL');m.width=w;m.segments=seg;m.limit_method='ANGLE';m.angle_limit=math.radians(ang);m.harden_normals=False;apply(o,m)
def corners(o,w):
    bm=bmesh.new();bm.from_mesh(o.data);e=[x for x in bm.edges if abs((x.verts[0].co-x.verts[1].co).normalized().y)>.9]
    bmesh.ops.bevel(bm,geom=e,offset=w,segments=8,profile=.5,affect='EDGES');bm.to_mesh(o.data);bm.free()
def boolean(o,cut,op='DIFFERENCE',selfx=False):
    n=len(o.data.polygons);m=o.modifiers.new('x','BOOLEAN');m.object=cut;m.operation=op;m.solver='EXACT';m.use_self=selfx;apply(o,m);bpy.data.objects.remove(cut,do_unlink=True)
    if n and not o.data.polygons: raise SystemExit('boolean emptied '+o.name)
def outward(o):
    bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free()
def npz(name,mat):
    d=np.load(name+'.npz');v=d['v'].copy();v=np.stack([v[:,0],-v[:,1],v[:,2]],1);f=d['f']
    me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],f.tolist());me.update()
    o=link(bpy.data.objects.new(name,me),mat)
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();sm(o,180);return o
def lathe(name,prof,origin,axis,mat,seg=64,smooth=32,closed=False):
    """prof [(axial,radius)], along axis from origin"""
    axis=Vector(axis).normalized();q=axis.to_track_quat('Z','Y').to_matrix();bm=bmesh.new();rings=[]
    for a,r in prof:
        if r<1e-6: rings.append([bm.verts.new(origin+q@Vector((0,0,a)))])
        else: rings.append([bm.verts.new(origin+q@Vector((r*math.cos(t),r*math.sin(t),a))) for t in(2*math.pi*k/seg for k in range(seg))])
    prs=list(zip(rings,rings[1:]))+([(rings[-1],rings[0])] if closed else [])
    for A,B in prs:
        for k in range(seg):
            j=(k+1)%seg
            if len(A)==1 and len(B)==1: continue
            if len(A)==1: bm.faces.new((A[0],B[j],B[k])) if 0 else bm.faces.new((A[0],B[k],B[j]))
            elif len(B)==1: bm.faces.new((A[k],B[0],A[j]))
            else: bm.faces.new((A[k],B[k],B[j],A[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,smooth)
def boxo(name,M,size,mat,bev=.003,seg=2):
    bm=bmesh.new();bmesh.ops.create_cube(bm,size=1);bmesh.ops.scale(bm,vec=size,verts=bm.verts);bm.transform(M);bm.normal_update();bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,seg)
    sm(o,30);return o
def bead(name,pts,r,mat,seed=0,closed=False,step=.007):
    """weld bead: a lumpy half-round run along pts"""
    pts=[Vector(p) for p in pts]
    if closed: pts.append(pts[0].copy())
    L=[0]
    for a,b in zip(pts,pts[1:]): L.append(L[-1]+(b-a).length)
    n=max(3,int(L[-1]/step));rng=np.random.default_rng(seed);bm=bmesh.new();rings=[];k=0
    for i in range(n+1):
        s=L[-1]*i/n
        while k<len(L)-2 and s>L[k+1]:k+=1
        t=(s-L[k])/max(1e-9,L[k+1]-L[k]);p=pts[k].lerp(pts[k+1],t);d=(pts[k+1]-pts[k]).normalized()
        u=d.orthogonal().normalized();w=d.cross(u);rr=r*(1+.10*math.sin(i*2.1)+rng.uniform(-.13,.13));p=p+Vector(rng.uniform(-.1,.1,3))*r
        rings.append([bm.verts.new(p+(u*math.cos(a)+w*math.sin(a))*rr) for a in(2*math.pi*j/8 for j in range(8))])
    for A,B in zip(rings,rings[1:]):
        for j in range(8): bm.faces.new((A[j],A[(j+1)%8],B[(j+1)%8],B[j]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,180)
# ---------- turret shell
R0,FC=1.05,.13;CX,CF=.815,1.775
def outline(off=0,n=72):
    r=R0-off;pts=[]
    for k in range(n+1):
        a=math.pi*k/n;pts.append((r*math.cos(a),FC-r*math.sin(a)))      # left -> rear -> right
    pts.append((-(CX-off),CF-off));pts.append((CX-off,CF-off));return pts
roofz=lambda F:2.660 if F<.43 else 2.660-(F-.43)*(2.660-2.531)/(1.62-.43)
def wallx(F): return R0+(CX-R0)*(F-FC)/(CF-FC) if F>FC else math.sqrt(max(0,R0**2-(F-FC)**2))
def turret(M):
    out=[];bm=bmesh.new();ol=outline()
    lo=[bm.verts.new(V(x,F,1.855)) for x,F in ol];hi=[bm.verts.new(V(x,F,2.80)) for x,F in ol];n=len(ol)
    bm.faces.new(lo);bm.faces.new(hi)
    for i in range(n): bm.faces.new((lo[i],lo[(i+1)%n],hi[(i+1)%n],hi[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    def cutp(co,no):
        g=bm.verts[:]+bm.edges[:]+bm.faces[:];r=bmesh.ops.bisect_plane(bm,geom=g,plane_co=co,plane_no=no,clear_outer=True)
        e=[x for x in r['geom_cut'] if isinstance(x,bmesh.types.BMEdge)];bmesh.ops.contextual_create(bm,geom=e)
    cutp(V(0,0,2.660),(0,0,1));a=(2.660-2.531)/1.19;cutp(V(0,.43,2.660),Vector((0,-a,1)).normalized())
    for s in(-1,1):
        p=[V(s*.838,1.555,2.541),V(s*.748,1.777,2.531),V(s*.8140,1.777,2.25)];no=(p[1]-p[0]).cross(p[2]-p[0]).normalized()
        if no.dot(V(s,1,0.3))<0:no=-no
        cutp(p[0],no)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('shell',bm,M['rolled'])
    # raised front underside
    c=bmesh.new();q=[(.74,1.80),(.74,1.8555),(.83,1.930),(1.9,1.956),(1.9,1.80)]
    A=[c.verts.new(V(-1.3,f,z)) for f,z in q];B=[c.verts.new(V(1.3,f,z)) for f,z in q];c.faces.new(A);c.faces.new(B)
    for i in range(5): c.faces.new((A[i],A[(i+1)%5],B[(i+1)%5],B[i]))
    bmesh.ops.recalc_face_normals(c,faces=c.faces);boolean(o,obj('c',c))
    # opening behind the mantlet
    boolean(o,boxo('c',Matrix.Translation(V(0,1.80,2.228)),(1.30,.5,.40),None,0))
    bevel(o,.0045,2,28);outward(o);sm(o,34);out.append(o)
    # roof seam: plate let into the wall, bead round it
    pts=[V(x,F,roofz(F)+.0005) for x,F in outline(.034)][:-2]+[V(-.80,1.61,roofz(1.61)),V(-.735,1.74,roofz(1.74))]
    pts=[p for p in pts];pts+= [V(.735,1.74,roofz(1.74)),V(.80,1.61,roofz(1.61))]
    out.append(bead('roofbead',[p-Vector((0,0,.0042)) for p in pts],.0062,M['rolled'],1,True))
    # ground-back repair plates on the right wall
    def plate(F,z,w,hh):
        no=Vector((-(CF-FC),-(R0-CX),0)).normalized();tx=no.cross(Vector((0,0,1))).normalized();Mx=Matrix((tx,no,Vector((0,0,1)))).transposed().to_4x4();Mx.translation=V(-wallx(F),F,z)
        o=boxo('plate',Mx,(w,.0076,hh),M['cast'],0);bevel(o,.0036,3);sm(o,60);out.append(o)
    plate(.80,1.955,.30,.055);plate(1.53,2.425,.105,.085)
    # flame-cut nicks on the front roof edge
    rng=np.random.default_rng(3);cb=bmesh.new()
    for _ in range(34):
        x=rng.uniform(-.70,.72) if _<14 else rng.uniform(-.05,.72);s=rng.uniform(.004,.011) if _<14 else rng.uniform(.008,.019);bmesh.ops.create_icosphere(cb,subdivisions=2,radius=1,matrix=Matrix.Translation(V(x,1.780,roofz(1.777)+rng.uniform(-.004,.004)))@Matrix.Rotation(rng.uniform(-.5,.5),4,'Y')@Matrix.Diagonal((s,.012,.010,1)))
    boolean(o,obj('c',cb),selfx=True)
    # ring under the turret
    out.append(lathe('ring',[(0,.80),(0,.93),(.06,.93),(.06,.80)],V(0,FC,1.80),(0,0,1),M['dark'],64,32,True))
    # trunnion caps
    for s in(-1,1):
        t=Vector((s*(CX-R0),-(CF-FC),0));no=Vector((s*(CF-FC),-(R0-CX),0)).normalized()
        o0=V(s*wallx(1.615),1.615,AZ-.002);out.append(lathe('cap',[(-.01,.112),(.006,.112),(.010,.106),(.040,.094),(.052,.080),(.056,.060),(.057,.034),(.060,.025),(.098,.024),(.101,.034),(.104,.0375),(.122,.0375),(.127,.033),(.127,0)],o0,no,M['cast'],56,28))
        out.append(bead('capbead',[o0+no*.003+Matrix.Rotation(2*math.pi*k/40,3,no)@Vector((0,0,.112)) for k in range(40)],.0060,M['cast'],7,True))
        # vision slit, both sides
        F=.645;no=Vector((s*(CF-FC),-(R0-CX),0)).normalized();o1=V(s*wallx(F),F,2.302)
        d=lathe('slit',[(-.02,0),(-.02,.112),(.004,.112),(.010,.110),(.026,.098),(.036,.080),(.041,.055),(.042,0)],o1,no,M['cast'],56,40)
        zax=Vector((0,0,1));tx=no.cross(zax).normalized();Mx=Matrix((tx,no,zax)).transposed().to_4x4();Mx.translation=o1+no*.04;boolean(d,boxo('c',Mx,(.088,.10,.0085),None,0));out.append(d)
        Mx=Mx.copy();Mx.translation=o1+no*.004;out.append(boxo('slitdark',Mx,(.09,.012,.012),M['black'],0))
        out.append(bead('slitbead',[o1+no*.002+Matrix.Rotation(2*math.pi*k/40,3,no)@Vector((0,0,.112)) for k in range(40)],.0055,M['cast'],8,True))
    return out
def cupola(M):
    # commander's drum, read off the photo: 0.87 m drum, shallow cone, narrower top ring, five slits
    x=.52;f=float(hit((994,374),0,x)[1]);r=.435;out=[];c0=V(x,f,0)
    d=lathe('cup',[(2.60,0),(2.60,r+.020),(2.672,r+.020),(2.684,r+.014),(2.694,r+.003),(2.700,r),(2.7285,r),(2.7295,r-.0035),(2.7325,r-.0035),(2.7335,r),(2.839,r),(2.843,r-.001),(2.8665,.4205),(2.870,.419),(2.926,.419),(2.931,.416),(2.933,.411),(2.933,.300),(2.929,.297),(2.86,.290),(2.72,.290),(2.72,0)],c0,(0,0,1),M['cast'],128,24)
    for k in range(5):
        a=math.radians(195.3+72*k);no=Vector((math.cos(a),math.sin(a),0));c=c0+no*r+Vector((0,0,2.761));tx=no.cross(Vector((0,0,1)))
        Mx=Matrix((tx,no,Vector((0,0,1)))).transposed().to_4x4();Mx.translation=c;boolean(d,boxo('c',Mx,(.185,.12,.0125),None,0))
        Mx=Mx.copy();Mx.translation=c-no*.045;out.append(boxo('cd',Mx,(.19,.012,.02),M['black'],0))
    for k in range(10):
        a=2*math.pi*k/10+.2;no=Vector((math.cos(a),math.sin(a),0));boolean(d,lathe('c',[(-.02,0),(-.02,.005),(.02,.005),(.02,0)],c0+no*.419+Vector((0,0,2.897)),no,None,12))
    sm(d,24);out.append(d);out.append(bead('cupbead',[c0+Vector(((r+.012)*math.cos(t),(r+.012)*math.sin(t),2.668)) for t in(2*math.pi*k/120 for k in range(120))],.0125,M['cast'],11,True,.011))
    # loader's hatch frame + upright lid, right side
    X=-.46;fh=float(hit((718,372),0,X)[1])
    fr=boxo('hf',Matrix.Translation(V(X,fh,2.672)),(.60,.46,.034),M['cast'],0);boolean(fr,boxo('c',Matrix.Translation(V(X,fh,2.70)),(.49,.36,.12),None,0));bevel(fr,.008,3);sm(fr,30);out.append(fr)
    lid=boxo('lid',Matrix.Translation(V(X,fh+.235,2.90)),(.54,.034,.40),M['cast'],0);corners(lid,.075);bevel(lid,.012,3);sm(lid,30);out.append(lid)
    for dx in(-.13,.13):
        h=boxo('hin',Matrix.Translation(V(X+dx,fh+.260,2.825)),(.050,.020,.262),M['cast'],0);corners(h,.0245);bevel(h,.005,3);sm(h,30);out.append(h)
        for z in(2.80,2.925): out.append(lathe('hbolt',[(0,.0185),(.004,.0180),(.009,.0140),(.012,.007),(.0125,0)],V(X+dx,fh+.270,z),(0,-1,0),M['cast'],24,60))
        for sx in(-.036,.036): out.append(boxo('hinb',Matrix.Translation(V(X+dx+sx,fh+.255,2.698)),(.020,.074,.050),M['cast'],.008,3))
        out.append(boxo('hinf',Matrix.Translation(V(X+dx,fh+.262,2.680)),(.112,.105,.020),M['cast'],.006,3))
        out.append(lathe('hinp',[(-.054,0),(-.054,.013),(-.050,.016),(.050,.016),(.054,.013),(.054,0)],V(X+dx,fh+.262,2.708),(1,0,0),M['cast'],24))
    return out
def smoke(M):
    out=[]
    # solved from both launchers seen in the photo (mirror pairs)
    mouths=[(1.131,1.301,2.662),(1.196,1.268,2.572),(1.259,1.285,2.478)]
    ax=Vector((-.43,-.64,.63)).normalized()
    D=hit((758,487),0,-wallx(1.16));pts=[V(-.831,1.219,2.605),V(-.999,1.301,2.588),V(-1.113,1.268,2.356),Vector((D[0],-D[1],D[2]))]
    for s in(1,-1):
        mir=lambda v:Vector((v.x*s,v.y,v.z));a2=mir(ax)
        for i,h in enumerate(mouths):
            p=mir(V(-h[0],h[1],h[2]))
            o=lathe('tube%d'%i,[(-.170,0),(-.170,.040),(-.166,.0465),(-.02,.0465),(0,.0465),(0,.0418),(-.155,.0418),(-.155,0)],p,a2,M['rolled'],40,30)
            # split seam + notch in the mouth
            t=a2.cross(Vector((0,0,1))).normalized();Mx=Matrix((t,a2.cross(t),a2)).transposed().to_4x4();Mx.translation=p+t*(.044)*(1 if i%2 else -1);boolean(o,boxo('c',Mx,(.012,.014,.05),None,0));sm(o,30);out.append(o)
            out.append(lathe('tb%d'%i,[(0,.007),(.012,.007),(.013,0)],p-a2*.085+t*.047,t,M['cast'],12))
        q=[mir(p) for p in pts]
        for a,b in((q[0],q[1]),(q[1],q[2])):
            d=(b-a);w=Vector((0,-1,0));n=d.cross(w).normalized();w=n.cross(d).normalized();Mx=Matrix((d.normalized(),w,n)).transposed().to_4x4();Mx.translation=(a+b)/2+w*.0;out.append(boxo('br',Mx,(d.length+.006,.062,.008),M['rolled'],.002))
        # gusset carrying the tubes
        a,b=q[1],q[2];d=(b-a);w=Vector((0,-1,0));n=d.cross(w).normalized();w=n.cross(d).normalized();off=-n if (-n).x*s>0 else n
        Mx=Matrix((d.normalized(),off,w)).transposed().to_4x4();Mx.translation=(a+b)/2+off*.028-w*.028;out.append(boxo('gu',Mx,(d.length*.92,.055,.007),M['rolled'],.002))
        a,b=q[2],q[3];out.append(lathe('strut',[(0,0),(0,.0085),((b-a).length,.0085),((b-a).length,0)],a,(b-a),M['rolled'],16));e=(b-a).normalized()
        out.append(lathe('strutn',[(-.03,0),(-.03,.0145),(-.012,.0145),(-.012,0)],b,e,M['cast'],6,10))
        for z in(.3,.62): out.append(lathe('bb',[(0,.0095),(.007,.0095),(.0085,0)],q[1].lerp(q[2],z)-off*.004,-off,M['cast'],6,10))
    return out
def gun(M):
    out=[npz('mantlet',M['cast'])];b=npz('brake',M['steel'])
    g=lathe('barrel',[(2.32,0),(2.32,.1130),(3.0,.1118),(3.355,.1103),(3.385,.1094),(3.408,.1070),(3.424,.1030),(3.433,.0975),(3.4345,.0945),(3.4375,.0945),(3.4385,.0955),(3.450,.0915),(3.475,.0868),(3.51,.0833),(3.56,.0808),(3.66,.0784),(4.15,.0722),(4.752,.0660),(4.760,.0660),(4.760,.05),(4.760,0)],V(0,0,AZ),(0,-1,0),M['steel'],128,24)
    # the barrel hangs a little below the sleeve axis in the photo
    for o in(b,g):
        for v in o.data.vertices: v.co.z-=.002+.0085*(-v.co.y-2.0)
        o.data.update()
    return out+[g,b]
def wheel(M,center,side=-1,rot=0,name='w'):
    """800 x 95 rubber-tyred road wheel; `center` is the outer rim plane, side -1 = vehicle right"""
    ax=Vector((-side,0,0));r=[]
    d=lathe(name+'disc',[(0,.3415),(-.002,.339),(-.002,.334),(.004,.3315),(.012,.327),(.022,.300),(.040,.235),(.0515,.190),(.0570,.1665),(.0562,.1625),(.0575,.1590),(.0600,.1575),(.0605,.1560),(.0605,.1395),(.0590,.1385),(.0550,.1375),(.0538,.1360),(.0538,.0860),(.0505,.0845),(.0500,.0825),(.0500,.0745),(.0520,.0720),(.105,.0670),(.108,0),(.16,0),(.16,.12),(.090,.30),(.090,.3415)],Vector(center),ax,M['dish'],160,22,False);r.append(d)
    t=lathe(name+'tyre',[(.0,.3415),(-.003,.346),(-.003,.386),(-.0005,.394),(.006,.3985),(.014,.400),(.081,.400),(.089,.3985),(.0955,.394),(.098,.386),(.098,.346),(.095,.3415)],Vector(center),ax,M['rubber'],160,40);r.append(t)
    for k in range(6):
        a=math.radians(60*k+rot);p=Vector(center)+ax*.054+Vector((0,math.cos(a),math.sin(a)))*.1115
        r.append(lathe(name+'bolt',[(0,0),(0,.0185),(-.003,.0185),(-.003,.0145),(-.0145,.0145),(-.0185,.0115),(-.0215,.0070),(-.0225,0)],p,ax,M['cast'],24,28))
        # hex flats
        h=lathe(name+'hex',[(-.003,0),(-.003,.0174),(-.0135,.0174),(-.0155,.0152),(-.0155,0)],p,ax,M['cast'],6,20);r.append(h)
    for k in range(3):
        a=math.radians(120*k+20+rot);p=Vector(center)+ax*.0540+Vector((0,math.cos(a),math.sin(a)))*.1275;r.append(lathe(name+'pin',[(0,.004),(-.003,.004),(-.003,0)],p,ax,M['cast'],10))
    return r
