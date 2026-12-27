"""rq.sh venv/bin/python full/light.py bake <set> <px> <spp> <outprefix> <all prefixes,...>    baked lamp and hatch light for one inside set -> <out>_light.png (sqrt coded) + scale
   rq.sh venv/bin/python full/light.py probe <name> x,F,z <px> <spp> <outdir> <all prefixes,...>   what a shiny part sees in there -> <name>.json (RGBE, base64)
   light.py layers <outprefix> <file.webp>   packs the three LAYER bakes for the game
Lamps, hangar lights and open hatches come from lamps.json (x,F,z in metres)"""
import sys;from asm import *;import time,base64
LP=json.load(open('full/lamps.json'));LAYER=os.environ.get('LAYER','')
# the game needs its lights apart (LAYER=lamps|day|hatch -> <out>_light_<layer>.npy, light.py layers packs them into one picture): day = sky through the glass with every lid shut, hatch = the same with the lids open
if LAYER: LP=dict(world=0 if LAYER=='lamps' else 1,lamps=[d for d in LP['lamps'] if 'to' not in d] if LAYER=='lamps' else [],open=LP['open'] if LAYER=='hatch' else LP['shut'])
def scene(pre,tex,only=None,bump=None):
    reset();S={}
    for p in pre:
        R,m=meshes(p,tex,bump=bump if only==load(p)[0]['set'] else None);S[load(p)[0]['set']]=(R,m)
    s=bpy.context.scene;s.render.engine='CYCLES';import card;card.setup(s);s.cycles.max_bounces=8;s.cycles.diffuse_bounces=6;s.cycles.glossy_bounces=2;s.cycles.caustics_reflective=False;s.cycles.sample_clamp_indirect=4
    w=bpy.data.worlds.new('w');s.world=w;w.use_nodes=True;nt=w.node_tree;e=nt.nodes.new('ShaderNodeTexEnvironment');e.image=bpy.data.images.load(os.path.abspath('hdr/hangar.hdr'));nt.links.new(e.outputs[0],nt.nodes['Background'].inputs[0]);nt.nodes['Background'].inputs[1].default_value=LP['world']
    for i,d in enumerate(LP['lamps']):
        spot='to' in d;l=bpy.data.lights.new('l%d'%i,'SPOT' if spot else 'POINT');l.energy=d['W'];l.color=d['rgb'];l.shadow_soft_size=d['r'];o=link(bpy.data.objects.new('l%d'%i,l));o.location=V(*d['at'])
        if spot: l.spot_size=2*d['half'];l.spot_blend=d['blend'];o.rotation_euler=(V(*d['to'])-V(*d['at'])).to_track_quat('-Z','Y').to_euler()
    for p in pre:      # hatches stand open, as in the page
        J=load(p)[0]
        for g,ang in LP['open'].items():
            if g in J['pivots'] and g in S[J['set']][0]:
                c,ax=J['pivots'][g];c=V(*c);R=Matrix.Translation(c)@Matrix.Rotation(math.radians(ang),4,V(*ax))@Matrix.Translation(-c)
                for o in S[J['set']][0][g]: o.matrix_world=R@o.matrix_world
    return s,S
if sys.argv[1]=='layers':      # light.py layers <outprefix> <webp>: R lamps, G day with lids shut, B what open hatches add; grey, sqrt coded, one scale each
    from scipy.ndimage import median_filter;from PIL import Image
    o,f=sys.argv[2:4];g=lambda n:median_filter(np.load(f'{o}_light_{n}.npy').astype('f4')@np.array([.2126,.7152,.0722],'f4'),3);L=[g('lamps'),g('day')];L.append(np.maximum(g('hatch')-L[1],0));sc=[max(float(np.percentile(b,99.7)),1e-6) for b in L]
    Image.fromarray(np.stack([(np.sqrt(np.clip(b/k,0,1))*255).round() for b,k in zip(L,sc)],-1).astype('u1')).save(f,quality=90,method=5);json.dump(dict(scale=sc),open(o+'_layers.json','w'));print('LAYERS',f,sc,os.path.getsize(f));sys.exit()
if sys.argv[1]=='bake':
    name,px,spp,out,pre=sys.argv[2],int(sys.argv[3]),int(sys.argv[4]),sys.argv[5],sys.argv[6].split(',');t0=time.time();s,S=scene(pre,512,name,px);R,m=S[name];nt=m.node_tree;im=bpy.data.images.new('L',px,px,alpha=False,float_buffer=True);n=nt.nodes.new('ShaderNodeTexImage');n.image=im;nt.nodes.active=n;bpy.ops.object.select_all(action='DESELECT')
    J=load([p for p in pre if load(p)[0]['set']==name][0])[0];O=[L[0] for g,L in R.items()]
    for o in O:o.select_set(True)
    bpy.context.view_layer.objects.active=O[0];s.cycles.samples=spp;s.render.bake.use_pass_direct=s.render.bake.use_pass_indirect=True;s.render.bake.use_pass_color=False;s.cycles.use_denoising=False;print('scene',round(time.time()-t0,1),flush=True)
    bpy.ops.object.bake(type='DIFFUSE',pass_filter={'DIRECT','INDIRECT'},margin=max(4,px//200));a=np.empty(px*px*4,'f4');im.pixels.foreach_get(a);a=a.reshape(px,px,4)[::-1,:,:3];np.save(out+(f'_light_{LAYER}' if LAYER else '_light')+'.npy',a.astype('f2'))
    if LAYER: print('LAYER',LAYER,name,'mean',a.mean().round(4),round(time.time()-t0,1));sys.exit()
    from scipy.ndimage import median_filter
    b=np.stack([median_filter(a[...,k],3) for k in range(3)],-1);sc=float(np.percentile(b,99.7));q=(np.sqrt(np.clip(b/sc,0,1))*255).round().astype('u1');from PIL import Image;Image.fromarray(q).save(out+'_light.png');json.dump({'scale':sc},open(out+'_light.json','w'));print('LIGHT',name,'scale',round(sc,2),'mean',a.mean().round(3),round(time.time()-t0,1))
else:
    name,pos,px,spp,out,pre=sys.argv[2],[float(v) for v in sys.argv[3].split(',')],int(sys.argv[4]),int(sys.argv[5]),sys.argv[6],sys.argv[7].split(',');s,S=scene(pre,512);cd=bpy.data.cameras.new('c');cd.type='PANO';cd.panorama_type='EQUIRECTANGULAR';cd.clip_start=.01;c=link(bpy.data.objects.new('c',cd));s.camera=c;c.location=V(*pos);c.rotation_euler=(math.pi/2,0,0)
    s.render.resolution_x=px*2;s.render.resolution_y=px;s.cycles.samples=spp;s.cycles.use_denoising=True;s.render.image_settings.file_format='HDR';f=os.path.abspath(out+'/'+name+'.hdr');s.render.filepath=f;bpy.ops.render.render(write_still=True);b=open(f,'rb').read();json.dump({'b64':base64.b64encode(b).decode()},open(out+'/'+name+'.json','w'));print('PROBE',name,len(b))
