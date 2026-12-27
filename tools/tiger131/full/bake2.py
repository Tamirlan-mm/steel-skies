"""rq.sh venv/bin/python full/bake2.py <set> <res> <outprefix> [budget_tris]   high-poly groups -> light meshes on one atlas -> normal/colour/ORM
Writes <out>_normal/_color/_orm.png, <out>.npz (geometry per group) and <out>.json (layouts, pivots). pack2.py turns these into web files.
A set is a list of (module, group-or-*). Groups stay separate so they can move; groups that a module places by layout() are baked standing apart. Optional object hints set by modules:
o['lo']=ratio for the light mesh, o['lo']=0 bakes the object into whatever lies under it (default for ink lettering and thin welds)."""
from lib import *;import mats,mats2,importlib,time,json,parts
from sets import SETS;from budget import share
name,res,out=sys.argv[1],int(sys.argv[2]),sys.argv[3];budget=int(sys.argv[4]) if len(sys.argv)>4 else SETS[name].get('tris',150000)
t0=time.time();log=lambda *a:print('##',name,*a,round(time.time()-t0,1),flush=True)
reset();M=mats2.make();S=SETS[name];groups={};LAY={};PV={}
for mod,g in S['parts']:
    if (mod,) in groups: continue
    m=importlib.import_module(mod);groups[(mod,)]=m.build(M);PV.update(getattr(m,'PIVOTS',{}));LAY.update(m.layout() if hasattr(m,'layout') else {})
    for x in ('ROLL','INFO'):
        if hasattr(m,x): PV['_'+x]={**PV.get('_'+x,{}),**getattr(m,x)}
G={};used=set()
for mod,g in S['parts']:
    for k,L in groups[(mod,)].items():
        if g in('*',k): G.setdefault(k,[]).extend(L);used|={o.name for o in L}
for o in list(bpy.data.objects):
    if o.name not in used: bpy.data.objects.remove(o,do_unlink=True)
flatink=('ink','inkred','inkwhite');lows=[];rows=[];OFF={}
for i,g in enumerate(k for k in G if k in LAY):      # repeated parts are all modelled at the origin: stand them apart while baking
    OFF[g]=Vector((12+3.0*i,0,0))
    for o in G[g]: o.data.transform(Matrix.Translation(OFF[g]))
bpy.context.view_layer.update()
for gi,(g,L) in enumerate(G.items()):
    for o in L:
        n=ntris([o]);lo=o.get('lo');mn=o.data.materials[0].name if o.data.materials else ''
        if lo is None:
            if o.get('front') is not None and mn in flatink: lo=2      # lettering stays real geometry (front faces only): sharp at any distance
            elif mn in flatink or o.name.startswith('decal'): lo=0
            elif o.name.startswith('weld') and o.get('w',0)<.013: lo=0
            else: lo=None
        if lo==0: continue
        rows.append([gi,g,o,n,lo])
want,cc=share([(r[3],max(r[2].dimensions.length,1e-4),r[4],1) for r in rows],budget);log('share',round(cc,1),'objects',len(rows),'sum',round(sum(want)))
for (gi,g,o,n,lo),wt in zip(rows,want):
    c=o.copy();c.data=o.data.copy();bpy.context.scene.collection.objects.link(c);r=wt/max(n,1)
    if lo==2:
        bm=bmesh.new();bm.from_mesh(c.data);f=Vector(o['front']);bm.normal_update();bmesh.ops.delete(bm,geom=[x for x in bm.faces if x.normal.dot(f)<.9],context='FACES');bm.to_mesh(c.data);bm.free();r=min(1,wt/max(ntris([c]),1))
    if r<.995:
        d=c.modifiers.new('d','DECIMATE');d.ratio=r;d.use_collapse_triangulate=True
    lows.append(c)
log('thinning');dg=bpy.context.evaluated_depsgraph_get()      # all modifiers in one evaluation: applying them one by one took ten minutes
done=[bpy.data.meshes.new_from_object(c.evaluated_get(dg)) if c.modifiers else None for c in lows]
for c,me_,(gi,*_) in zip(lows,done,rows):
    if me_: c.modifiers.clear();c.data=me_
    at=c.data.attributes.new('part','INT','FACE');at.data.foreach_set('value',[gi]*len(c.data.polygons))
# hatches open in the viewer: while baking they stand aside, else rays from the roof under a shut lid hit the lid and leave its print ('aside' also keeps their paint noise in place)
LIDS=[g for g in('lid_driver','lid_radio','cupola_lid','loader_lid','escape_lid','deck_hatch') if g in G];names=list(G)
def aside(o,g):
    if g in LIDS: a=o.data.attributes.new('aside','FLOAT_VECTOR','POINT');a.data.foreach_set('vector',[0,0,40.+4*LIDS.index(g)]*len(o.data.vertices))
for g in LIDS:
    for o in G[g]: aside(o,g)
for c,(gi,*_) in zip(lows,rows): aside(c,names[gi])
def shift(sign):
    for o in(H_,L_):
        if 'aside' not in o.data.attributes: continue
        n=len(o.data.vertices)*3;a=np.empty(n,'f4');p=np.empty(n,'f4');o.data.attributes['aside'].data.foreach_get('vector',a);o.data.vertices.foreach_get('co',p);o.data.vertices.foreach_set('co',p+sign*a);o.data.update()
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
if LIDS:
    for S_,*_ in mats.SOCK.values():
        for n in [n for n in S_.t.nodes if n.bl_idname=='ShaderNodeTexCoord']:
            to=[l.to_socket for l in n.outputs['Object'].links]
            if to:
                q=S_.n('VectorMath',operation='SUBTRACT',i={0:n.outputs['Object'],1:S_.n('Attribute',attribute_name='aside').outputs['Vector']}).outputs[0]
                for t in to: S_.t.links.new(q,t)
    shift(1)
nn=bake('normal','NORMAL',4,True);emit(lambda S_,c,r,m:c);nc=bake('color','EMIT',4,False)
emit(lambda S_,c,r,m:S_.n('CombineColor',i={0:S_.n('AmbientOcclusion',samples=8,i={'Distance':S.get('ao',.22)}).outputs['AO'],1:r,2:m}).outputs[0])
no=bake('orm','EMIT',8,True)
if LIDS: shift(-1)
bpy.data.objects.remove(H_,do_unlink=True)
# ---- geometry per group: unique (position, normal, uv) corners, vertices in order of first use
me=L_.data;me.calc_loop_triangles();n=len(me.loop_triangles);lt=np.empty(n*3,'i4');me.loop_triangles.foreach_get('loops',lt);pi=np.empty(n,'i4');me.loop_triangles.foreach_get('polygon_index',pi)
parts_=np.empty(len(me.polygons),'i4');me.attributes['part'].data.foreach_get('value',parts_);lv=np.empty(len(me.loops),'i4');me.loops.foreach_get('vertex_index',lv);co=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',co);co=co.reshape(-1,3)
no=np.empty(len(me.loops)*3,'f4');me.corner_normals.foreach_get('vector',no);no=no.reshape(-1,3);uv=np.empty(len(me.loops)*2,'f4');me.uv_layers[0].data.foreach_get('uv',uv);uv=uv.reshape(-1,2);out_={};tp=parts_[pi]
for gi,g in enumerate(G):
    t=np.nonzero(tp==gi)[0]
    if not len(t): continue
    l=lt.reshape(-1,3)[t].ravel();key=np.concatenate([np.round(co[lv[l]]*2e4),np.round(no[l]*2e3),np.round(uv[l]*65535)],1).astype('i4');_,first,inv=np.unique(key,axis=0,return_index=True,return_inverse=True);inv=inv.ravel()
    order=np.full(len(first),-1);u,fu=np.unique(inv,return_index=True);rank=np.empty(len(u),'i8');rank[np.argsort(fu)]=np.arange(len(u));idx=rank[inv];src=np.empty(len(u),'i8');src[rank]=l[first]
    pos=co[lv[src]]-(np.array(OFF[g]) if g in OFF else 0);out_[g+'|p']=pos.astype('f4');out_[g+'|n']=no[src].astype('f4');out_[g+'|u']=uv[src].astype('f4');out_[g+'|i']=idx.astype('u4')
np.savez_compressed(out+'.npz',**out_)
json.dump({'set':name,'res':res,'inside':bool(S.get('inside')),'groups':[g for g in G if g+'|i' in out_],'frame':{g:parts.FRAME.get(g,'hull') for g in G},'layout':{g:[[round(v,6) for r in m for v in r] for m in LAY[g]] for g in LAY if g in G},'pivots':{k:v for k,v in PV.items() if k in G or k[0]=='_'}},open(out+'.json','w'))
log('saved',{g:len(out_[g+'|i'])//3 for g in G if g+'|i' in out_})
