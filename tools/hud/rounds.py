# The rounds of a tank as they stand in its racks, out of the game's own models.
#   python rounds.py <work folder> <tiger|t34>        needs bpy
import bpy,json,sys,os,numpy as np,mathutils
S=sys.argv[-2]+'/'; A=os.path.dirname(os.path.abspath(__file__))+'/../../godot/assets/'
tank=sys.argv[-1]
want={'tiger':['round_ap','round_he'],'t34':['round_tur_ap','round_tur_he']}[tank]
meta=json.load(open(A+tank+'/'+{'tiger':'tiger.json','t34':'museum.json'}[tank]))['parts']
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
files=['bay','turin','front','liner'] if tank=='tiger' else ['turin','bay','cab']
for f in files:
    p=A+tank+'/'+f+'.glb'
    if not os.path.exists(p): continue
    had=set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=p)
    for o in set(bpy.data.objects)-had:
        if o.name.split('.')[0] in want: o['set']=f
        else: bpy.data.objects.remove(o)
for i,n in enumerate(want):
    o=next(x for x in bpy.data.objects if x.name.split('.')[0]==n); f=o['set']
    M=bpy.data.materials.new(n); M.use_nodes=True; T=M.node_tree; B=next(x for x in T.nodes if x.type=='BSDF_PRINCIPLED')
    def tex(k,data):
        t=T.nodes.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(A+tank+'/'+f+'_'+k+'.webp'); t.image.colorspace_settings.name='Non-Color' if data else 'sRGB'; return t
    T.links.new(tex('c',False).outputs[0],B.inputs['Base Color'])
    o_=tex('o',True); s=T.nodes.new('ShaderNodeSeparateColor'); T.links.new(o_.outputs[0],s.inputs[0]); T.links.new(s.outputs[1],B.inputs['Roughness']); T.links.new(s.outputs[2],B.inputs['Metallic'])
    o.data.materials.clear(); o.data.materials.append(M)
    P=np.array([v.co[:] for v in o.data.vertices]); lo,hi=P.min(0),P.max(0); print(n,f,lo.round(3),hi.round(3))
    ax=int(np.argmax(hi-lo)); c=mathutils.Vector(((lo+hi)/2).tolist())
    R=mathutils.Matrix.Identity(4) if ax==2 else mathutils.Matrix.Rotation(np.pi/2,4,'Y' if ax==0 else 'X')
    o.matrix_world=mathutils.Matrix.Translation((i*.2,0,0))@R@mathutils.Matrix.Translation(-c)
cam=bpy.data.objects.new('c',bpy.data.cameras.new('c')); sc.collection.objects.link(cam); sc.camera=cam
cam.data.type='ORTHO'; cam.data.ortho_scale=1.0; cam.location=(.1*(len(want)-1),-4,0); cam.rotation_euler=(np.pi/2,0,0)
for loc,e,sz in (((-2,-2.5,2.2),160,1.4),((2.6,-1.5,.6),40,1.0),((1,2,2),60,1)):
    l=bpy.data.lights.new('l','AREA'); l.energy=e; l.size=sz; ob=bpy.data.objects.new('l',l); sc.collection.objects.link(ob); ob.location=loc
    ob.rotation_euler=(mathutils.Vector((.1,0,0))-ob.location).to_track_quat('-Z','Y').to_euler()
sc.render.engine='CYCLES'; sc.cycles.samples=48; sc.cycles.use_denoising=True; sc.render.film_transparent=True
sc.render.resolution_x=480; sc.render.resolution_y=1000; sc.view_settings.view_transform='AgX'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.render.filepath=S+tank+'_rounds.png'; bpy.ops.render.render(write_still=True)
