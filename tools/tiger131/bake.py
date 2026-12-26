# high-poly + procedural paint -> one light mesh with baked 4K maps -> GLB
from scene import *
import mats
what,res=sys.argv[1],int(sys.argv[2]);out=sys.argv[3]
def log(*a): print('##',*a,flush=True)
t0=time.time();reset();M=mats.make()
if what=='turret': hi=turret(M)+cupola(M)+smoke(M)+gun(M)
else: hi=wheel(M,Vector((0,0,0)),-1,27,'w')
def tris(o): o.data.calc_loop_triangles();return len(o.data.loop_triangles)
target={'mantlet':16000,'brake':7000}
low=[]
for o in hi:
    c=o.copy();c.data=o.data.copy();bpy.context.scene.collection.objects.link(c);n=tris(c);nm=o.name.split('.')[0];r=1
    if nm in target: r=target[nm]/n
    elif 'bead' in nm: r=.35
    if r<1:
        m=c.modifiers.new('d','DECIMATE');m.ratio=r;m.use_collapse_triangulate=True;apply(c,m)
    low.append(c)
def join(L,name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:o.select_set(True)
    bpy.context.view_layer.objects.active=L[0];bpy.ops.object.join();o=bpy.context.view_layer.objects.active;o.name=name;return o
H_=join(hi,'high');L_=join(low,'tiger131_'+what);log('tris high',tris(H_),'low',tris(L_),round(time.time()-t0,1))
bpy.ops.object.select_all(action='DESELECT');L_.select_set(True);bpy.context.view_layer.objects.active=L_
while L_.data.uv_layers: L_.data.uv_layers.remove(L_.data.uv_layers[0])
L_.data.uv_layers.new(name='UVMap');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(58),island_margin=.0012,area_weight=.3,correct_aspect=False,scale_to_bounds=False)
bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(rotate=True,margin=.0012,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT');log('uv',round(time.time()-t0,1))
L_.data.materials.clear();bm_=bpy.data.materials.new('tiger131_'+what);bm_.use_nodes=True;L_.data.materials.append(bm_);nt=bm_.node_tree
for p in L_.data.polygons:p.material_index=0
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.use_denoising=False;w=bpy.data.worlds.new('w');s.world=w
img={}
def bake(key,typ,spp,noncolor):
    im=bpy.data.images.new(what+'_'+key,res,res,alpha=False,float_buffer=False);im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB';img[key]=im
    n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n
    bpy.ops.object.select_all(action='DESELECT');H_.select_set(True);L_.select_set(True);bpy.context.view_layer.objects.active=L_;s.cycles.samples=spp
    bpy.ops.object.bake(type=typ,use_selected_to_active=True,cage_extrusion=.004,max_ray_distance=.012,margin=max(4,res//256),normal_space='TANGENT')
    im.filepath_raw=os.path.abspath(f'{out}_{key}.png');im.file_format='PNG';im.save();log(key,round(time.time()-t0,1));return n
def emit(fn):
    for k,(S_,col,ro,me,o) in mats.SOCK.items():
        e=S_.n('Emission',i={'Color':fn(S_,col,ro,me)});S_.t.links.new(e.outputs[0],o.inputs[0])
nn=bake('normal','NORMAL',4,True)
emit(lambda S_,c,r,m:c);nc=bake('color','EMIT',4,False)
emit(lambda S_,c,r,m:S_.n('CombineColor',i={0:S_.n('AmbientOcclusion',samples=8,i={'Distance':.22}).outputs['AO'],1:r,2:m}).outputs[0]);no=bake('orm','EMIT',8,True)
b=nt.nodes['Principled BSDF'];nm=nt.nodes.new('ShaderNodeNormalMap');sp=nt.nodes.new('ShaderNodeSeparateColor');K=nt.links.new
K(nn.outputs[0],nm.inputs['Color']);K(nm.outputs[0],b.inputs['Normal']);K(nc.outputs[0],b.inputs['Base Color']);K(no.outputs[0],sp.inputs[0]);K(sp.outputs[1],b.inputs['Roughness']);K(sp.outputs[2],b.inputs['Metallic'])
bpy.data.objects.remove(H_,do_unlink=True);bpy.ops.object.select_all(action='DESELECT');L_.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.abspath(out+'.glb'),use_selection=True,export_format='GLB',export_image_format='WEBP',export_image_quality=88,export_tangents=False,export_yup=True)
log('glb',os.path.getsize(out+'.glb')/1e6,'MB',round(time.time()-t0,1))
