from build import *
import mats,os,sys,time
def camera():
    c,r,u,fw,f=cam(P);T=lambda v:Vector((v[0],-v[1],v[2]));cd=bpy.data.cameras.new('c');o=link(bpy.data.objects.new('c',cd))
    R=Matrix((T(r),T(u),-T(fw))).transposed();
    if R.determinant()<0: raise SystemExit('mirrored camera')
    o.matrix_world=Matrix.Translation(T(c))@R.to_4x4();cd.sensor_width=36;cd.lens=f/W*36;cd.clip_end=500;bpy.context.scene.camera=o;return o
def light(hdr=None,sun=4.5,env=1.0,rot=0):
    s=bpy.context.scene;w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;t=w.node_tree;bg=t.nodes['Background'];bg.inputs[1].default_value=env
    if hdr:
        e=t.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(os.path.abspath(hdr));mp=t.nodes.new('ShaderNodeMapping');mp.inputs['Rotation'].default_value[2]=rot;tc=t.nodes.new('ShaderNodeTexCoord');t.links.new(tc.outputs['Generated'],mp.inputs[0]);t.links.new(mp.outputs[0],e.inputs[0]);t.links.new(e.outputs[0],bg.inputs[0])
    else: bg.inputs[0].default_value=(.62,.72,.9,1)
    if sun:
        l=bpy.data.lights.new('s','SUN');l.energy=sun;l.angle=.0095;l.color=(1,.93,.82);o=link(bpy.data.objects.new('s',l));o.rotation_euler=Vector((.55,-.035,1.0)).to_track_quat('Z','Y').to_euler()
def cycles(res=1.0,samples=48,border=None,film=True):
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=samples;s.cycles.use_denoising=True;s.cycles.max_bounces=5;s.render.resolution_x=W;s.render.resolution_y=H;s.render.resolution_percentage=int(res*100);s.render.film_transparent=film
    s.view_settings.view_transform='AgX';s.view_settings.look='AgX - High Contrast'
    if border:
        a,b,c,d=border;s.render.use_border=True;s.render.use_crop_to_border=True;s.render.border_min_x=a/W;s.render.border_max_x=c/W;s.render.border_min_y=1-d/H;s.render.border_max_y=1-b/H
def shot(path):
    bpy.context.scene.render.filepath=os.path.abspath(path);t=time.time();bpy.ops.render.render(write_still=True);print(path,round(time.time()-t,1),'s')
def tank(M,wheels=True):
    o=turret(M)+cupola(M)+smoke(M)+gun(M)
    w=[]
    if wheels:
        for k,rot in((0,27),(1,3),(2,0),(3,30)): w+=wheel(M,V(-1.725,2.2096-1.03*k,.51),-1,rot,'w%d'%k)
    return o,w
