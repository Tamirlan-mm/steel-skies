"""rq.sh venv/bin/python full/light.py bake <set> <px> <spp> <outprefix> <all prefixes,...>    baked lamp and hatch light for one inside set -> <out>_light.png (sqrt coded) + scale
   rq.sh venv/bin/python full/light.py probe <name> x,F,z <px> <spp> <outdir> <all prefixes,...>   what a shiny part sees in there -> <name>.json (RGBE, base64)
Lamps come from lamps.json: [[x,F,z, watts, [r,g,b], radius], ...]"""
import sys;from asm import *;import time,base64
def scene(pre,tex,only=None,bump=None):
    reset();S={}
    for p in pre:
        R,m=meshes(p,tex,bump=bump if only==load(p)[0]['set'] else None);S[load(p)[0]['set']]=(R,m)
    s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=int(os.environ.get('THREADS','4'));s.cycles.max_bounces=8;s.cycles.diffuse_bounces=6;s.cycles.glossy_bounces=2;s.cycles.caustics_reflective=False;s.cycles.sample_clamp_indirect=4
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;nt=w.node_tree;e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(os.path.abspath('hdr/hangar.hdr'));nt.links.new(e.outputs[0],nt.nodes['Background'].inputs[0]);nt.nodes['Background'].inputs[1].default_value=2.2
    for i,(x,F,z,W,c,r) in enumerate(json.load(open('full/lamps.json'))): l=bpy.data.lights.new('l%d'%i,'POINT');l.energy=W;l.color=c;l.shadow_soft_size=r;link(bpy.data.objects.new('l%d'%i,l)).location=V(x,F,z)
    return s,S
if sys.argv[1]=='bake':
    name,px,spp,out,pre=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6].split(',');t0=time.time();s,S=scene(pre,512,name,px);R,m=S[name];nt=m.node_tree;im=bpy.data.images.new('L',px,px,alpha=False,float_buffer=True);n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n;bpy.ops.object.select_all(action='DESELECT')
    J=load([p for p in pre if load(p)[0]['set']==name][0])[0];O=[L[0] for g,L in R.items()]
    for o in O:o.select_set(True)
    bpy.context.view_layer.objects.active=O[0];s.cycles.samples=spp;s.render.bake.use_pass_direct=s.render.bake.use_pass_indirect=True;s.render.bake.use_pass_color=False;s.cycles.use_denoising=False;print('scene',round(time.time()-t0,1),flush=True)
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=max(4,px//200));a=np.empty(px*px*4,'f4');im.pixels.foreach_get(a);a=a.reshape(px,px,4)[::-1,:,:3];np.save(out+'_light.npy',a.astype('f2'))
    from scipy.ndimage import median_filter
    b=np.stack([median_filter(a[...,k],3) for k in range(3)],-1);sc=float(np.percentile(b,99.7));q=(np.sqrt(np.clip(b/sc,0,1))*255).round().astype('u1');from PIL import Image;Image.fromarray(q).save(out+'_light.png');json.dump({'scale':sc},open(out+'_light.json','w'));print('LIGHT',name,'scale',round(sc,2),'mean',a.mean().round(3),round(time.time()-t0,1))
else:
    name,pos,px,spp,out,pre=sys.argv[2],[float(v) for v in sys.argv[3].split(',')],int(sys.argv[4]),int(sys.argv[5]),sys.argv[6],sys.argv[7].split(',');s,S=scene(pre,512);cd=bpy.data.cameras.new('c');cd.type='PANO';cd.panorama_type='EQUIRECTANGULAR';cd.clip_start=.01;c=link(bpy.data.objects.new('c',cd));s.camera=c;c.location=V(*pos);c.rotation_euler=(math.pi/2,0,0)
    s.render.resolution_x=px*2;s.render.resolution_y=px;s.cycles.samples=spp;s.cycles.use_denoising=True;s.render.image_settings.file_format='HDR';f=os.path.abspath(out+'/'+name+'.hdr');s.render.filepath=f;bpy.ops.render.render(write_still=True);b=open(f,'rb').read();json.dump({'b64':base64.b64encode(b).decode()},open(out+'/'+name+'.json','w'));print('PROBE',name,len(b))
