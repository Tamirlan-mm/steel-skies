"""Preview a module.  ./full/rq.sh venv/bin/python full/pv.py <module[,module]> <out.jpg> <view> [options]
 view:    --photo <folder/file.jpg>  (a photo solved in spec/cameras.json or spec/cam_in.json; the turret and gun turn as in that photo)
          --cam x,F,z:x,F,z:fov      (eye : target : degrees)
 options: --side        photo | render | photo with the render's outlines on top   (always use it with --photo)
          --crop x0,y0,x1,y1         photo pixels, to zoom in        --res 800   width of the render      --spp 12
          --light out|in|hall        --clay  shape only, about 8 s   --full  the real paint shader, slow (final look only)
          --with mod,mod             other modules as plain grey context        --groups a,b / --hide a,b
          --turn group=deg,...       swing a lid or wheel about its PIVOTS entry   --elev deg --yaw deg    --fill 1.0 (indoor light level)
Every run also drops a small frame into hist2/ for the making-of film."""
from lib import *;import mats2,argparse,importlib,json,time,parts
a=argparse.ArgumentParser();a.add_argument('mods');a.add_argument('out')
for k in('--photo','--cam','--crop','--groups'): a.add_argument(k)
for k in('--hide','--with','--turn'): a.add_argument(k,default='',dest={'--with':'ctx'}.get(k))
for k,v in(('--res',800),('--spp',12)): a.add_argument(k,type=int,default=v)
for k,v in(('--fill',1.),('--elev',0.),('--yaw',0.)): a.add_argument(k,type=float,default=v)
a.add_argument('--light',default='out')
for k in('--clay','--side','--full'): a.add_argument(k,action='store_true')
A=a.parse_args();t0=time.time();reset();M=mats2.make();s=bpy.context.scene;clay=mats2.flat('clay','b9b4aa',.75);ctx=mats2.flat('ctx','7a8088',.8);T=lambda v:Vector((v[0],-v[1],v[2]))
q=None
if A.photo:
    C=json.load(open('spec/cameras.json'))
    if os.path.exists('spec/cam_in.json'): C.update(json.load(open('spec/cam_in.json')))
    k=[k for k in C if A.photo in k];assert len(k)==1,('no solved camera for',A.photo,'solve it with full/solve.py; solved:',list(C));A.photo=k[0];q=C[A.photo];A.yaw=A.yaw or q.get('turretYawDeg',0) or 0;A.elev=A.elev or q.get('gunElevDeg',0) or 0
piv=lambda n,deg:(lambda P,ax:Matrix.Translation(T(P))@Matrix.Rotation(math.radians(deg),4,T(ax))@Matrix.Translation(-T(P)))(*n)
Ry=piv(parts.PIVOT['turret'],A.yaw);Rg=Ry@piv(parts.PIVOT['gun'],A.elev);turn=dict((x.split('=')[0],float(x.split('=')[1])) for x in A.turn.split(',') if x);main=A.mods.split(',')
for mod in main+[x for x in A.ctx.split(',') if x]:
    m=importlib.import_module(mod);G=m.build(M);mn=mod in main;lay=m.layout() if hasattr(m,'layout') else {};PV=getattr(m,'PIVOTS',{})
    if mn:
        check(G)
        for g in G:
            if g not in parts.FRAME and g not in lay: print('PROBLEM: group',g,'has no frame in parts.py and no layout()')
    for g,L in G.items():
        hid=g in A.hide.split(',') or (A.groups and mn and g not in A.groups.split(','));fr=parts.FRAME.get(g,'hull');R=Ry if fr=='turret' else Rg if fr in('gun','recoil') else Matrix()
        if g in turn and g in PV: R=R@piv(PV[g],turn[g])
        for o in L:
            if hid: bpy.data.objects.remove(o,do_unlink=True);continue
            if A.clay or not mn: o.data.materials.clear();o.data.materials.append(clay if mn else ctx);o.data.polygons.foreach_set('material_index',[0]*len(o.data.polygons))
            if g in lay:
                for i,Mx in enumerate(lay[g]):
                    c=o if i==len(lay[g])-1 else o.copy()
                    if c is not o: s.collection.objects.link(c)
                    c.matrix_world=Mx
            else: o.matrix_world=R
cd=bpy.data.cameras.new('c');c=link(bpy.data.objects.new('c',cd));s.camera=c;cd.clip_start=.01;cd.clip_end=200
if q:
    W_,H_=q['W'],q['H'];R=Matrix((T(q['r']),T(q['u']),T(q['b']))).transposed();c.matrix_world=Matrix.Translation(T(q['pos']))@R.to_4x4();cd.sensor_fit='HORIZONTAL';cd.sensor_width=36;cd.lens=q['f']/W_*36
    b=[int(v) for v in A.crop.split(',')] if A.crop else [0,0,W_,H_];s.render.resolution_x=W_;s.render.resolution_y=H_;s.render.resolution_percentage=max(4,min(300,round(100*A.res/(b[2]-b[0]))))
    s.render.use_border=s.render.use_crop_to_border=True;s.render.border_min_x=b[0]/W_;s.render.border_max_x=b[2]/W_;s.render.border_min_y=1-b[3]/H_;s.render.border_max_y=1-b[1]/H_
else:
    p,t,f=A.cam.split(':');p=T([float(v) for v in p.split(',')]);t=T([float(v) for v in t.split(',')]);c.location=p;c.rotation_euler=(t-p).to_track_quat('-Z','Y').to_euler();cd.angle=math.radians(float(f));s.render.resolution_x=A.res;s.render.resolution_y=int(A.res*.68);bpy.context.view_layer.update()
w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background']
if A.light=='in':   # camera flash plus a dim fill, as in the interior photos
    bg.inputs[0].default_value=(.8,.85,1,1);bg.inputs[1].default_value=.25*A.fill;l=bpy.data.lights.new('f','AREA');l.energy=16*A.fill;l.size=.12;lo=link(bpy.data.objects.new('f',l));lo.matrix_world=c.matrix_world@Matrix.Translation((.10,.12,-.02))
    l2=bpy.data.lights.new('p','POINT');l2.energy=9*A.fill;l2.shadow_soft_size=.15;link(bpy.data.objects.new('p',l2)).location=c.matrix_world.translation+Vector((0,0,.05))
else:
    e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(os.path.abspath('hdr/hangar.hdr' if A.light=='hall' else 'hdr/farmland.hdr'));nt.links.new(e.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=(1.2 if A.light=='hall' else .8)*A.fill
    if A.light=='out':
        l=bpy.data.lights.new('s','SUN');l.energy=5*A.fill;l.angle=.01;l.color=(1,.94,.86);link(bpy.data.objects.new('s',l)).rotation_euler=Vector((.55,-.5,1.0)).to_track_quat('Z','Y').to_euler()
    gd=boxo('ground',Matrix.Translation(V(0,0,-.04)),(60,60,.1),mats2.flat('gr','6e675c',.9),0);gd.visible_camera=not q
if not A.full:   # quick look: cheap shader nodes
    for m in bpy.data.materials:
        for n in (m.node_tree.nodes if m.node_tree else ()):
            if n.type=='BEVEL': n.samples=2
            elif n.type=='AMBIENT_OCCLUSION': n.samples=1
            elif n.type=='TEX_NOISE': n.inputs['Detail'].default_value=min(2,n.inputs['Detail'].default_value)
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=A.spp;s.cycles.use_denoising=True;s.cycles.max_bounces=5 if A.full else 3;s.cycles.use_adaptive_sampling=True;s.cycles.adaptive_threshold=.05;s.cycles.use_auto_tile=False;s.render.threads_mode='FIXED';s.render.threads=2;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
if A.side: s.view_layers[0].use_pass_z=s.view_layers[0].use_pass_normal=True
tmp=os.path.abspath(A.out)+'.tmp.png';s.render.filepath=tmp;s.render.image_settings.file_format='PNG';t1=time.time();bpy.ops.render.render(write_still=True);t2=time.time()
from PIL import Image,ImageFilter
r=Image.open(tmp).convert('RGB');os.remove(tmp)
if q and A.side:
    pp='../pack/tiger1_photo_pack/'+A.photo;pp=pp if os.path.exists(pp) else '../'+A.photo;im=np.asarray(Image.open(pp).convert('RGB').resize((W_,H_)) if Image.open(pp).size!=(W_,H_) else Image.open(pp).convert('RGB'))
    X,Y=np.meshgrid(b[0]+(np.arange(r.width)+.5)*(b[2]-b[0])/r.width,b[1]+(np.arange(r.height)+.5)*(b[3]-b[1])/r.height);u,v=(X-W_/2)/q['f'],(Y-H_/2)/q['f'];k=1+q.get('k1',0)*(u*u+v*v)   # photo with its lens distortion taken out
    x_=np.clip(q['cx']+q['f']*u*k,0,W_-1).astype(int);y_=np.clip(q['cy']+q['f']*v*k,0,H_-1).astype(int);ph=Image.fromarray(im[y_,x_])
    g=np.asarray(r.convert('L').filter(ImageFilter.GaussianBlur(.8)),float);e=np.hypot(np.gradient(g,axis=0),np.gradient(g,axis=1));mk=np.clip((e-7)/14,0,1)[...,None];mix=Image.fromarray((np.asarray(ph)*(1-mk)*.85+np.array([0,255,120])*mk).clip(0,255).astype('uint8'))
    o=Image.new('RGB',(r.width*3+12,r.height));o.paste(ph,(0,0));o.paste(r,(r.width+6,0));o.paste(mix,(2*r.width+12,0))
else: o=r
o.save(A.out,quality=90);d='hist2/'+main[0];os.makedirs(d,exist_ok=True);r.resize((720,max(1,round(720*r.height/r.width)))).save(f'{d}/{int(time.time())}.jpg',quality=85)
print('SAVED',os.path.abspath(A.out),o.size,'build %.0fs render %.0fs'%(t1-t0,t2-t1),flush=True)
