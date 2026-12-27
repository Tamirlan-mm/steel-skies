"""Shared toolbox for the whole Tiger 131. Import everything: `from lib import *`.
Frame: x = vehicle LEFT +, F = forward +, z = up, ground z=0, metres. ALWAYS build points with V(x,F,z).
A module file defines build(M) -> {group: [objects]}; M is the material dict from mats2.make()."""
import os,sys
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT);sys.path[:0]=[ROOT,ROOT+'/full',ROOT+'/spec']
from build import *            # V reset link obj sm apply bevel corners boolean outward npz lathe boxo bead
from mathutils import Vector,Matrix,Quaternion,noise
def frame(origin,out,up=(0,0,1)):
    """4x4 whose local X runs sideways, Y along `out` (away from the plate), Z up in the plate; origin in V() space"""
    y=Vector(out).normalized();z=Vector(up);z=(z-y*z.dot(y));z=z.normalized() if z.length>1e-6 else y.orthogonal().normalized();x=y.cross(z)
    M=Matrix((x,y,z)).transposed().to_4x4();M.translation=Vector(origin);return M
def prism(name,poly,h0,h1,M,mat,bev=0,seg=2,smooth=30):
    """extrude the 2D polygon [(a,b)] (local X,Z of frame M) from local Y=h0 to h1: any flat plate, straight or slanted"""
    bm=bmesh.new();A=[bm.verts.new(M@Vector((a,h0,b))) for a,b in poly];B=[bm.verts.new(M@Vector((a,h1,b))) for a,b in poly];n=len(poly)
    bm.faces.new(A);bm.faces.new(B)
    for i in range(n): bm.faces.new((A[i],A[(i+1)%n],B[(i+1)%n],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,seg)
    if smooth: sm(o,smooth)
    return o
def slab(name,pts,thick,mat,bev=0,seg=2):
    """plate from 3D corner points (one flat polygon, V() space) thickened AWAY from their right-hand normal side by `thick`"""
    pts=[Vector(p) for p in pts];no=Vector((0,0,0))
    for i in range(len(pts)): no+=pts[i].cross(pts[(i+1)%len(pts)])
    no.normalize();bm=bmesh.new();A=[bm.verts.new(p) for p in pts];B=[bm.verts.new(p-no*thick) for p in pts];n=len(pts)
    bm.faces.new(A);bm.faces.new(B[::-1])
    for i in range(n): bm.faces.new((A[i],B[i],B[(i+1)%n],A[(i+1)%n]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat)
    if bev: bevel(o,bev,seg)
    sm(o,30);return o
def cut(o,*cutters,selfx=False):
    for c in cutters: boolean(o,c,selfx=selfx)
    sm(o,32);return o
def smooth_path(pts,step=.01,closed=False):
    """Catmull-Rom through pts, resampled about every `step`"""
    P=[Vector(p) for p in pts];n=len(P);out=[]
    for i in range(n if closed else n-1):
        a,b,c,d=(P[(i-1)%n],P[i],P[(i+1)%n],P[(i+2)%n]) if closed else (P[max(i-1,0)],P[i],P[i+1],P[min(i+2,n-1)]);k=max(2,int((c-b).length/step))
        for j in range(k):
            t=j/k;out.append(.5*((2*b)+(c-a)*t+(2*a-5*b+4*c-d)*t*t+(3*b-a-3*c+d)*t**3))
    if not closed: out.append(P[-1])
    return out
def tube(name,pts,r,mat,seg=16,step=.012,closed=False,smooth=True,flat=1.0,cap=True):
    """round bar, pipe, cable or hose along pts (r may be a function of 0..1); flat<1 squashes it along world z"""
    P=smooth_path(pts,step,closed) if smooth else [Vector(p) for p in pts];n=len(P);bm=bmesh.new();R=[];d=(P[1]-P[0]).normalized();u=d.orthogonal().normalized()
    for i,p in enumerate(P):
        a=P[(i-1)%n] if closed or i else P[0];b=P[(i+1)%n] if closed or i<n-1 else P[-1];d=(b-a).normalized();u=(u-d*u.dot(d)).normalized();w=d.cross(u);rr=r(i/max(1,n-1)) if callable(r) else r;ring=[]
        for k in range(seg):
            t=2*math.pi*k/seg;q=(u*math.cos(t)+w*math.sin(t))*rr
            if flat!=1: q.z*=flat
            ring.append(bm.verts.new(p+q))
        R.append(ring)
    for A,B in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for k in range(seg): bm.faces.new((A[k],A[(k+1)%seg],B[(k+1)%seg],B[k]))
    if cap and not closed: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat);sm(o,50);return o
def cable(name,pts,r,mat,strands=6,lay=.11,step=.006):
    """twisted steel wire rope: strands wound round the path, lay = pitch length"""
    P=smooth_path(pts,step);out=[];L=0;d=(P[1]-P[0]).normalized();u=d.orthogonal().normalized();F_=[]
    for i,p in enumerate(P):
        if i: L+=(p-P[i-1]).length
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();u=(u-d*u.dot(d)).normalized();F_.append((p,u.copy(),d.cross(u),L))
    for s in range(strands):
        q=[p+(u*math.cos(2*math.pi*(l/lay+s/strands))+w*math.sin(2*math.pi*(l/lay+s/strands)))*r*.62 for p,u,w,l in F_];out.append(tube(name,q,r*.42,mat,8,smooth=False))
    out.append(tube(name,[f[0] for f in F_],r*.4,mat,6,smooth=False));return out
def weld(name,pts,w,mat,seed=0,closed=False,step=None,curve=False):
    """hand-laid weld seam of width w: overlapping ripples, wandering width, stops and restarts. Use for every visible seam (never bead)."""
    step=step or max(.0011,w*.085);name='weld_'+name.replace('weld_','');P=smooth_path(pts,step,closed) if curve else None
    if P is None:
        Q=[Vector(p) for p in pts]+([Vector(pts[0])] if closed else []);P=[]
        for a,b in zip(Q,Q[1:]): k=max(1,int((b-a).length/step));P+=[a.lerp(b,i/k) for i in range(k)]
        P.append(Q[-1])
    rng=np.random.default_rng(seed);n=len(P);ph=0;bm=bmesh.new();R=[];run=0;gap=int(rng.uniform(.10,.24)/step);amp=1;d=(P[1]-P[0]).normalized();u=d.orthogonal().normalized()
    for i,p in enumerate(P):
        run+=1;pit=rng.uniform(.7,1.3)
        if run>gap: run=0;gap=int(rng.uniform(.10,.24)/step);amp=rng.uniform(.82,1.2)
        ph+=2*math.pi*step/(w*.42)*pit;d=(P[min(i+1,n-1)]-P[max(i-1,0)]);d=d.normalized() if d.length>1e-9 else Vector((1,0,0));u=(u-d*u.dot(d)).normalized();v=d.cross(u)
        end=min(1,.55+run/6);wide=noise.noise(p*23+Vector((seed,0,0)))*.28+noise.noise(p*7)*.2;r=w/2*amp*end*(1+wide+.085*(abs(math.sin(ph/2))*2-1));off=(u*noise.noise(p*15+Vector((0,seed,0)))+v*noise.noise(p*15+Vector((0,0,seed))))*w*.16
        ring=[]
        for k in range(10):
            t=2*math.pi*k/10;lag=-abs(math.cos(t))**1.5*w*.30;ring.append(bm.verts.new(p+off+(u*math.cos(t)+v*math.sin(t))*r*(1+.09*noise.noise(p*90+Vector((k,seed,0))))+d*lag))
        R.append(ring)
    for A,B in zip(R,R[1:]):
        for k in range(10): bm.faces.new((A[k],A[(k+1)%10],B[(k+1)%10],B[k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat,180);o['w']=w;return o
def hexbolt(name,p,axis,mat,d=.012,washer=True,h=None,rot=0):
    """hex head bolt, d = thread size (M12 -> .012); returns list"""
    r=d*.93;h=h or d*.68;a=Vector(axis).normalized();o=[lathe(name,[(0,0),(0,r),(h*.82,r),(h,r*.82),(h,0)],Vector(p)+a*(d*.18 if washer else 0),a,mat,6,20)]
    if rot: o[0].data.transform(Matrix.Translation(Vector(p))@Matrix.Rotation(rot,4,a)@Matrix.Translation(-Vector(p)))
    if washer: o.append(lathe(name+'w',[(0,0),(0,d*1.15),(d*.16,d*1.12),(d*.18,d*1.05),(d*.18,0)],p,a,mat,20,40))
    return o
def slotscrew(name,p,axis,mat,r=.008,h=.004,rot=.4):
    a=Vector(axis).normalized();o=lathe(name,[(0,0),(0,r),(h*.6,r*.93),(h,r*.55),(h*1.1,0)],p,a,mat,20,60);M=frame(Vector(p)+a*h,a);M=M@Matrix.Rotation(rot,4,'Y')
    boolean(o,boxo('c',M,(r*2.4,h*1.1,r*.28),None,0));return [o]
def rivet(name,p,axis,mat,r=.009): return [lathe(name,[(0,0),(0,r),(r*.35,r*.86),(r*.6,r*.5),(r*.68,0)],p,axis,mat,18,70)]
def row(a,b,n): a,b=Vector(a),Vector(b);return [a.lerp(b,i/max(1,n-1)) for i in range(n)]
def rays(objs):
    """BVH of finished objects: B.ray_cast(origin,direction) -> (point,normal,index,distance). Use it to sit parts exactly on a surface."""
    from mathutils.bvhtree import BVHTree
    v=[];f=[]
    for o in objs: k=len(v);v+=[p.co.copy() for p in o.data.vertices];f+=[[i+k for i in p.vertices] for p in o.data.polygons]
    return BVHTree.FromPolygons(v,f)
def ringpts(c,axis,r,n,phase=0):
    a=Vector(axis).normalized();u=a.orthogonal().normalized();w=a.cross(u);return [Vector(c)+(u*math.cos(phase+2*math.pi*k/n)+w*math.sin(phase+2*math.pi*k/n))*r for k in range(n)]
def move(objs,M):
    for o in objs: o.data.transform(M);o.data.update()
    return objs
def dup(objs,M=None):
    r=[]
    for o in objs: c=o.copy();c.data=o.data.copy();bpy.context.scene.collection.objects.link(c);r.append(c)
    return move(r,M) if M is not None else r
def mirrored(objs):
    """copies mirrored to the other side of the vehicle (x -> -x), faces kept outward"""
    r=dup(objs,Matrix.Scale(-1,4,(1,0,0)))
    for o in r: o.data.flip_normals()
    return r
def dent(o,p,r,depth,direction):
    """push vertices near p; subdivide the plate first (grid()) so that there is something to push"""
    p=Vector(p);d=Vector(direction).normalized()
    for v in o.data.vertices:
        l=(v.co-p).length/r
        if l<1: v.co+=d*depth*(1-l*l)**2
    o.data.update()
def grid(o,edge=.03):
    """subdivide long edges down to about `edge` (for sheet metal that has to bend)"""
    bm=bmesh.new();bm.from_mesh(o.data)
    for _ in range(6):
        e=[x for x in bm.edges if x.calc_length()>edge*1.5]
        if not e: break
        bmesh.ops.subdivide_edges(bm,edges=e,cuts=1,use_grid_fill=True)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(o.data);bm.free();return o
def wobble(o,amp=.002,scale=3,seed=0):
    """thin sheet is never flat: low-frequency buckling along the normals (run grid() first)"""
    o.data.update();N_=[v.normal.copy() for v in o.data.vertices]
    for v,n in zip(o.data.vertices,N_): v.co+=n*amp*noise.noise(v.co*scale+Vector((seed,seed*.7,0)))
    o.data.update();return o
def text(name,s,M,size,mat,depth=.0006,font=None,align='CENTER',width=None):
    """raised lettering (stencils, plates, dials) lying in the XZ plane of frame M, facing +Y"""
    cu=bpy.data.curves.new(name,'FONT');cu.body=s;cu.size=size;cu.extrude=depth/2;cu.align_x=align;cu.align_y='CENTER';cu.resolution_u=3
    if font: cu.font=bpy.data.fonts.load(os.path.abspath(font),check_existing=True)
    t=bpy.data.objects.new(name,cu);bpy.context.scene.collection.objects.link(t);dg=bpy.context.evaluated_depsgraph_get();me=bpy.data.meshes.new_from_object(t.evaluated_get(dg));bpy.data.objects.remove(t)
    if width and me.vertices:
        xs=[v.co.x for v in me.vertices];k=width/max(1e-6,max(xs)-min(xs));me.transform(Matrix.Diagonal((k,1,1,1)))
    me.transform(M@Matrix(((-1,0,0,0),(0,0,1,0),(0,1,0,0),(0,0,0,1))));o=link(bpy.data.objects.new(name,me),mat);o['front']=tuple((M.to_3x3()@Vector((0,1,0))).normalized());return o
def ntris(objs):
    n=0
    for o in objs: o.data.calc_loop_triangles();n+=len(o.data.loop_triangles)
    return n
def check(groups):
    """basic health of a module's result: names, materials, normals, emptiness; prints problems"""
    bad=[];tot=0
    for g,L in groups.items():
        for o in L:
            t=ntris([o]);tot+=t
            if not t: bad.append(f'{g}/{o.name}: empty')
            if not o.data.materials or o.data.materials[0] is None: bad.append(f'{g}/{o.name}: no material')
            if any(abs(c)>9 for v in o.bound_box for c in v): bad.append(f'{g}/{o.name}: out of the tank')
            bm=bmesh.new();bm.from_mesh(o.data)
            if all(e.is_manifold for e in bm.edges) and bm.calc_volume(signed=True)<0: bad.append(f'{g}/{o.name}: inside out')
            bm.free()
    print('CHECK tris',tot,{g:ntris(L) for g,L in groups.items()},'problems:',bad[:30] or 'none',flush=True);return bad
