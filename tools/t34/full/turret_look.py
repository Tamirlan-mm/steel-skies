"""Several looks at the turret from one build (saves the queue). usage: turret_look.py <out prefix> [--mat] [--with mod,..] view view ...
view:  name=photo:<key>:x0,y0,x1,y1:res        photo | render | outlines        name=cam:x,F,z:x,F,z:fov:res      name=ortho:left|right|top|front|rear:res"""
from lib import *;import mats34,parts,json,time,importlib
from PIL import Image,ImageFilter
arg=sys.argv[1:];pre=arg.pop(0);mat='--mat' in arg;elev=None
views=[a for a in arg if '=' in a and not a.startswith('--')];ctxm=[a[7:].split(',') for a in arg if a.startswith('--with=')];light=([a[8:] for a in arg if a.startswith('--light=')] or ['out'])[0];hide=([a[7:].split(',') for a in arg if a.startswith('--hide=')] or [[]])[0];turn=dict((x.split(':')[0],float(x.split(':')[1])) for a in arg if a.startswith('--turn=') for x in a[7:].split(','))
C=json.load(open('spec/cameras.json'))
if os.path.exists('spec/cam_in.json'): C.update(json.load(open('spec/cam_in.json')))
SUN=[float(v) for v in ([a[6:] for a in arg if a.startswith('--sun=')] or ['-.35,.75,.55'])[0].split(',')];t0=time.time();reset();M=mats34.make();s=bpy.context.scene;clay=mats34.flat('clay','b9b4aa',.75);cm=mats34.flat('ctx','7a8088',.8);import turret as TT
T=lambda v:Vector((v[0],-v[1],v[2]));piv=lambda P,ax,deg:Matrix.Translation(T(P))@Matrix.Rotation(math.radians(deg),4,T(ax))@Matrix.Translation(-T(P))
TT.OLD_MARKS|='--old' in arg;G=TT.build(M);check(G);OB=[(g,o) for g,L in G.items() for o in L]
for g,o in OB:
    if not mat and o.data.materials[0].name not in('inkwhite','red','glass','black','bare','rubber'): o.data.materials.clear();o.data.materials.append(clay)
    if g in hide: o.hide_render=True
for m in (ctxm[0] if ctxm else []):
    mm=importlib.import_module(m)
    for L in mm.build(M).values():
        for o in L:
            if not mat: o.data.materials.clear();o.data.materials.append(cm)
def pose(yaw,el):
    Ry=piv(*parts.PIVOT['turret'],yaw);Rg=Ry@piv(*parts.PIVOT['gun'],el)
    for g,o in OB:
        fr=parts.FRAME[g];R=Rg if fr in('gun','recoil') else Ry
        if g in turn: R=R@piv(*TT.PIVOTS[g],turn[g])
        o.matrix_world=R
cd=bpy.data.cameras.new('c');c=link(bpy.data.objects.new('c',cd));s.camera=c;cd.clip_start=.01;cd.clip_end=300;w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;nt=w.node_tree;bg=nt.nodes['Background'];e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(os.path.abspath('hdr/farmland.hdr'));nt.links.new(e.outputs[0],bg.inputs[0]);bg.inputs[1].default_value=.7
l=bpy.data.lights.new('s','SUN');l.energy=5;l.angle=.01;l.color=(1,.94,.86);sun=link(bpy.data.objects.new('s',l))
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=10;s.cycles.use_denoising=True;s.cycles.max_bounces=3;s.cycles.use_auto_tile=False;s.render.threads_mode='FIXED';s.render.threads=2;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast';s.render.use_persistent_data=True
if light=='in': bg.inputs[1].default_value=.35;l.energy=.0;lp=bpy.data.lights.new('p','POINT');lp.energy=14;lp.shadow_soft_size=.1;lpo=link(bpy.data.objects.new('p',lp))
print('built %.0fs'%(time.time()-t0),flush=True)
for vw in views:
    name,sp=vw.split('=',1);p=sp.split(':');s.render.use_border=s.render.use_crop_to_border=False;q=None;t1=time.time()
    if p[0]=='photo':
        k=[k for k in C if p[1] in k][0];q=C[k];pose(q.get('turretYawDeg',0),q.get('gunElevDeg',0));W_,H_=q['W'],q['H'];b=[int(v) for v in p[2].split(',')];res=int(p[3]);R=Matrix((T(q['r']),T(q['u']),T(q['b']))).transposed();c.matrix_world=Matrix.Translation(T(q['pos']))@R.to_4x4();cd.type='PERSP';cd.sensor_fit='HORIZONTAL';cd.sensor_width=36;cd.lens=q['f']/W_*36;cd.shift_x=(W_/2-q['cx'])/W_;cd.shift_y=(q['cy']-H_/2)/W_
        s.render.resolution_x=W_;s.render.resolution_y=H_;s.render.resolution_percentage=max(4,min(400,round(100*res/(b[2]-b[0]))));s.render.use_border=s.render.use_crop_to_border=True;s.render.border_min_x=b[0]/W_;s.render.border_max_x=b[2]/W_;s.render.border_min_y=1-b[3]/H_;s.render.border_max_y=1-b[1]/H_
    elif p[0]=='cam':
        pose(0,0);a=T([float(v) for v in p[1].split(',')]);t=T([float(v) for v in p[2].split(',')]);cd.type='PERSP';cd.shift_x=cd.shift_y=0;c.matrix_world=Matrix.Translation(a)@(t-a).to_track_quat('-Z','Y').to_matrix().to_4x4();cd.sensor_fit='AUTO';cd.angle=math.radians(float(p[3]));s.render.resolution_percentage=100;s.render.resolution_x=int(p[4]);s.render.resolution_y=int(int(p[4])*.68)
    else:
        pose(0,0);d={'left':(1,0,0),'right':(-1,0,0),'top':(0,0,1),'front':(0,1,0),'rear':(0,-1,0)}[p[1]];ct=(0,TT.TF+(.30 if p[1] in('left','right','top') else 0),2.12);a=T(ct)+T(d)*20;up=Vector((1,0,0)) if p[1]=='top' else Vector((0,0,1));z=T(d).normalized();x=up.cross(z).normalized();y=z.cross(x);c.matrix_world=Matrix.Translation(a)@Matrix((x,y,z)).transposed().to_4x4();cd.type='ORTHO';cd.shift_x=cd.shift_y=0;cd.ortho_scale=4.0 if p[1] in('left','right','top') else 2.4;s.render.resolution_percentage=100;s.render.resolution_x=int(p[2]);s.render.resolution_y=int(int(p[2])*(.30 if p[1] in('left','right') else .56 if p[1]=='top' else .52))
    bpy.context.view_layer.update();cb=c.matrix_world.to_3x3();sun.rotation_euler=(cb@Vector((-.55,.75,.55))).to_track_quat('Z','Y').to_euler() if p[0]!='photo' else (cb@Vector(SUN)).to_track_quat('Z','Y').to_euler()
    if light=='in': lpo.location=c.matrix_world.translation+cb@Vector((.12,.15,.05))
    tmp=os.path.abspath(pre+name)+'.tmp.png';s.render.filepath=tmp;s.render.image_settings.file_format='PNG';bpy.ops.render.render(write_still=True);r=Image.open(tmp).convert('RGB');os.remove(tmp);o=r
    if q:
        pp='photos/'+k;pp=pp if os.path.exists(pp) else '../'+k;im=Image.open(pp).convert('RGB');im=im if im.size==(W_,H_) else im.resize((W_,H_));ph=im.crop(b).resize(r.size,Image.LANCZOS)
        g=np.asarray(r.convert('L').filter(ImageFilter.GaussianBlur(.8)),float);ed=np.hypot(np.gradient(g,axis=0),np.gradient(g,axis=1));mk=np.clip((ed-7)/14,0,1)[...,None];mix=Image.fromarray((np.asarray(ph)*(1-mk)*.85+np.array([0,255,120])*mk).clip(0,255).astype('uint8'))
        if r.width>1000: o=Image.new('RGB',(r.width,r.height*2+6));o.paste(ph,(0,0));o.paste(r,(0,r.height+6));mix.save(pre+name+'_o.jpg',quality=90)
        else: o=Image.new('RGB',(r.width*2+6,r.height*2+6));o.paste(ph,(0,0));o.paste(r,(r.width+6,0));o.paste(mix,(0,r.height+6))
    o.save(pre+name+'.jpg',quality=91);print('SAVED',pre+name+'.jpg',o.size,'%.0fs'%(time.time()-t1),flush=True)
