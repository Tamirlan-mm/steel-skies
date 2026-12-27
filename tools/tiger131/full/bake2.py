"""rq.sh venv/bin/python full/bake2.py <set> <res> <outprefix> [budget_tris]   high-poly groups -> light meshes on one atlas -> normal/colour/ORM -> GLB
A set is a list of (module, group-or-*). Groups stay separate nodes in the GLB (named after the group) so they can move. Optional object hints set by modules:
o['lo']=ratio for the light mesh, o['lo']=0 bakes the object into whatever lies under it (default for ink lettering and thin welds)."""
from lib import *;import mats,mats2,importlib,time,json
from sets import SETS
name,res,out=sys.argv[1],int(sys.argv[2]),sys.argv[3];budget=int(sys.argv[4]) if len(sys.argv)>4 else SETS[name].get('tris',150000)
t0=time.time();log=lambda *a:print('##',name,*a,round(time.time()-t0,1),flush=True)
reset();M=mats2.make();S=SETS[name];groups={}
for mod,g in S['parts']:
    r=importlib.import_module(mod).build(M) if (mod,) not in groups else groups[(mod,)];groups[(mod,)]=r
G={};used=set()
for mod,g in S['parts']:
    for k,L in groups[(mod,)].items():
        if g in('*',k): G.setdefault(k,[]).extend(L);used|={o.name for o in L}
for o in list(bpy.data.objects):
    if o.name not in used: bpy.data.objects.remove(o,do_unlink=True)
flatink=('ink','inkred','inkwhite');lows=[];rows=[]
for gi,(g,L) in enumerate(G.items()):
    for o in L:
        n=ntris([o]);lo=o.get('lo');mn=o.data.materials[0].name if o.data.materials else ''
        if lo is None:
            if mn in flatink or o.name.startswith('decal'): lo=0
            elif o.name.startswith('weld'): lo=0 if max(o.dimensions)>0 and n>0 and o.get('w',0)<.013 else .05
            else: lo=None
        if lo==0: continue
        rows.append([gi,g,o,n,lo])
fixed=sum(n*lo for *_,n,lo in rows if lo);free=[r for r in rows if r[4] is None];tot=sum(r[3] for r in free);k=1
if tot+fixed>budget:   # shave dense objects first: every object keeps at least 500 triangles
    lo_,hi_=0,1
    for _ in range(40):
        k=(lo_+hi_)/2;v=sum(min(r[3],500+(r[3]-500)*k) if r[3]>500 else r[3] for r in free)+fixed
        if v>budget: hi_=k
        else: lo_=k
for gi,g,o,n,lo in rows:
    c=o.copy();c.data=o.data.copy();bpy.context.scene.collection.objects.link(c);r=lo if lo else (min(1,(500+(n-500)*k)/n) if n>500 else 1)
    if r<.995:
        d=c.modifiers.new('d','DECIMATE');d.ratio=r;d.use_collapse_triangulate=True;apply(c,d)
    at=c.data.attributes.new('part','INT','FACE');at.data.foreach_set('value',[gi]*len(c.data.polygons));lows.append(c)
def join(L,nm):
    bpy.ops.object.select_all(action='DESELECT')
    for o in L:o.select_set(True)
    bpy.context.view_layer.objects.active=L[0]
    if len(L)>1: bpy.ops.object.join()
    o=bpy.context.view_layer.objects.active;o.name=nm;return o
H_=join([o for L in G.values() for o in L],'high');L_=join(lows,'low');log('tris high',ntris([H_]),'low',ntris([L_]),'groups',list(G))
def sel(o): bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
sel(L_)
while L_.data.uv_layers: L_.data.uv_layers.remove(L_.data.uv_layers[0])
L_.data.uv_layers.new(name='UVMap');bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');mg=1.6/res*2
bpy.ops.uv.smart_project(angle_limit=math.radians(60),island_margin=mg,area_weight=.3,correct_aspect=False,scale_to_bounds=False);bpy.ops.uv.select_all(action='SELECT');bpy.ops.uv.average_islands_scale();bpy.ops.uv.pack_islands(rotate=True,margin=mg,shape_method='AABB');bpy.ops.object.mode_set(mode='OBJECT');log('uv')
L_.data.materials.clear();mt=bpy.data.materials.new('t131_'+name);mt.use_nodes=True;L_.data.materials.append(mt);nt=mt.node_tree;L_.data.polygons.foreach_set('material_index',[0]*len(L_.data.polygons))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.use_denoising=False;s.world=bpy.data.worlds.new('w');s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('THREADS','4'))
def bake(key,typ,spp,noncolor):
    im=bpy.data.images.new(name+'_'+key,res,res,alpha=False);im.colorspace_settings.name='Non-Color' if noncolor else 'sRGB';n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n
    bpy.ops.object.select_all(action='DESELECT');H_.select_set(True);L_.select_set(True);bpy.context.view_layer.objects.active=L_;s.cycles.samples=spp
    bpy.ops.object.bake(type=typ,use_selected_to_active=True,cage_extrusion=S.get('cage',.006),max_ray_distance=S.get('ray',.016),margin=max(4,res//256),normal_space='TANGENT')
    im.filepath_raw=os.path.abspath(f'{out}_{key}.png');im.file_format='PNG';im.save();log(key);return n
def emit(fn):
    for k,(S_,col,ro,me,o) in mats.SOCK.items(): e=S_.n('Emission',i={'Color':fn(S_,col,ro,me)});S_.t.links.new(e.outputs[0],o.inputs[0])
nn=bake('normal','NORMAL',4,True);emit(lambda S_,c,r,m:c);nc=bake('color','EMIT',4,False)
emit(lambda S_,c,r,m:S_.n('CombineColor',i={0:S_.n('AmbientOcclusion',samples=8,i={'Distance':S.get('ao',.22)}).outputs['AO'],1:r,2:m}).outputs[0]);no=bake('orm','EMIT',8,True)
b=nt.nodes['Principled BSDF'];nm=nt.nodes.new('ShaderNodeNormalMap');sp=nt.nodes.new('ShaderNodeSeparateColor');K=nt.links.new
K(nn.outputs[0],nm.inputs['Color']);K(nm.outputs[0],b.inputs['Normal']);K(nc.outputs[0],b.inputs['Base Color']);K(no.outputs[0],sp.inputs[0]);K(sp.outputs[1],b.inputs['Roughness']);K(sp.outputs[2],b.inputs['Metallic'])
bpy.data.objects.remove(H_,do_unlink=True)
# split back into movable groups
parts=np.empty(len(L_.data.polygons),int);L_.data.attributes['part'].data.foreach_get('value',parts);objs=[]
for gi,g in enumerate(G):
    if not (parts==gi).any(): continue
    c=L_.copy();c.data=L_.data.copy();c.name=g;bpy.context.scene.collection.objects.link(c);bm=bmesh.new();bm.from_mesh(c.data);bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm,geom=[f for f,p in zip(bm.faces,parts) if p!=gi],context='FACES');bm.to_mesh(c.data);bm.free();c.data.attributes.remove(c.data.attributes['part']);objs.append(c)
bpy.data.objects.remove(L_,do_unlink=True);bpy.ops.object.select_all(action='DESELECT')
for o in objs:o.select_set(True)
bpy.context.view_layer.objects.active=objs[0]
bpy.ops.export_scene.gltf(filepath=os.path.abspath(out+'.glb'),use_selection=True,export_format='GLB',export_image_format='WEBP',export_image_quality=88,export_tangents=False,export_yup=True,export_attributes=False)
log('glb',round(os.path.getsize(out+'.glb')/1e6,2),'MB',{o.name:ntris([o]) for o in objs})
