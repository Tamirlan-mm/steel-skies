import bpy,bmesh,json,sys,math,numpy as np
from mathutils import Vector,Matrix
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
