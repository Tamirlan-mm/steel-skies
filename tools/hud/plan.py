# The tank seen from above, out of its own model: normals and depth, for lines.py to draw from.
#   python plan.py <work folder> <tiger|t34>        needs bpy
import bpy,json,sys,numpy as np,mathutils,os
S=sys.argv[-2]+'/'
A=os.path.dirname(os.path.abspath(__file__))+'/../../godot/assets/'
tank=sys.argv[-1]; PX=220
files={'tiger':['hull','fit','rear','run','turret'],'t34':['hull','fit','run','turret']}[tank]
meta=json.load(open(A+tank+{'tiger':'/tiger.json','t34':'/museum.json'}[tank]))
parts=meta['parts']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
grp={'hull':[], 'turret':[]}
def mat(q):   # a row of the game: three axes and a place, glTF axes -> Blender's
    M=mathutils.Matrix(((q[0],q[3],q[6],q[9]),(q[1],q[4],q[7],q[10]),(q[2],q[5],q[8],q[11]),(0,0,0,1)))
    C=mathutils.Matrix(((1,0,0,0),(0,0,-1,0),(0,1,0,0),(0,0,0,1)))
    return C@M@C.inverted()
for f in files:
    had=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=A+tank+'/'+f+'.glb')
    for o in set(bpy.data.objects)-had:
        if o.type!='MESH': continue
        n=o.name.split('.')[0]; q=parts.get(n)
        if q is None: print('no part',n); continue
        g='turret' if q['frame']!='hull' else 'hull'
        if n in('antenna_rod','head_gun','head_load','head_cdr'): o.hide_render=True; continue
        if 'at' in q:
            for i,a in enumerate(q['at']):
                c=o if i==0 else o.copy()
                if i: sc.collection.objects.link(c)
                c.matrix_world=mat(a); grp[g].append(c)
        else: grp[g].append(o)
# no materials: speed
for o in bpy.data.objects:
    if o.type=='MESH': o.data.materials.clear()
sc.render.engine='CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=1; sc.cycles.max_bounces=0; sc.cycles.use_denoising=False
sc.cycles.pixel_filter_type='BOX' if hasattr(sc.cycles,'pixel_filter_type') else sc.cycles.pixel_filter_type
sc.view_settings.view_transform='Raw'
M=bpy.data.materials.new('n'); M.use_nodes=True; T=M.node_tree; T.nodes.clear()
geo=T.nodes.new('ShaderNodeNewGeometry'); vt=T.nodes.new('ShaderNodeVectorTransform'); vt.vector_type='NORMAL'; vt.convert_from='WORLD'; vt.convert_to='CAMERA'
cd=T.nodes.new('ShaderNodeCameraData'); sep=T.nodes.new('ShaderNodeSeparateXYZ'); com=T.nodes.new('ShaderNodeCombineXYZ'); em=T.nodes.new('ShaderNodeEmission'); out=T.nodes.new('ShaderNodeOutputMaterial')
T.links.new(geo.outputs['True Normal'],vt.inputs[0]); T.links.new(vt.outputs[0],sep.inputs[0]); T.links.new(sep.outputs[0],com.inputs[0]); T.links.new(sep.outputs[1],com.inputs[1]); T.links.new(cd.outputs['View Z Depth'],com.inputs[2])
T.links.new(com.outputs[0],em.inputs[0]); T.links.new(em.outputs[0],out.inputs[0])
for o in bpy.data.objects:
    if o.type=='MESH' and not o.data.materials: o.data.materials.append(M)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'
W,H=4.4,9.2
sc.render.image_settings.file_format='OPEN_EXR'; sc.render.image_settings.color_depth='32'
sc.render.resolution_percentage=100; sc.render.film_transparent=True
def shoot(name,show,w,h,loc,rot):
    for g,l in grp.items():
        for o in l: o.hide_render=g not in show
    cam.data.ortho_scale=max(w,h); sc.render.resolution_x=int(w*PX); sc.render.resolution_y=int(h*PX)
    cam.location=loc; cam.rotation_euler=rot; cam.data.clip_end=60
    sc.render.filepath=S+f'{tank}_{name}.exr'; bpy.ops.render.render(write_still=True)
    im=bpy.data.images.load(sc.render.filepath); im.colorspace_settings.name='Non-Color'; a=np.zeros(len(im.pixels),np.float32); im.pixels.foreach_get(a); np.save(S+f'{tank}_{name}.npy',a.reshape(im.size[1],im.size[0],-1)[::-1])
shoot('hull',['hull'],W,H,(0,-1.2,20),(0,0,np.pi))
shoot('turret',['turret'],W,H,(0,-1.2,20),(0,0,np.pi))
