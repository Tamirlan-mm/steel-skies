import bpy,math
from PIL import Image,ImageDraw,ImageFont
import numpy as np
def srgb(h): 
    c=[int(h[i:i+2],16)/255 for i in(0,2,4)];return tuple((x/12.92 if x<=.04045 else((x+.055)/1.055)**2.4) for x in c)+(1,)
SOCK={}
class N:
    def __init__(s,m): m.use_nodes=True;s.t=m.node_tree;s.t.nodes.clear()
    def n(s,ty,**k):
        inp=k.pop('i',{});o=s.t.nodes.new('ShaderNode'+ty)
        for a,b in k.items(): setattr(o,a,b)
        for a,b in inp.items():
            if isinstance(b,bpy.types.NodeSocket): s.t.links.new(b,o.inputs[a])
            else: o.inputs[a].default_value=b
        return o
    def m(s,op,a,b=0,c=None,clamp=False):
        i={0:a,1:b}
        if c is not None:i[2]=c
        o=s.n('Math',operation=op,use_clamp=clamp,i=i);return o.outputs[0]
    def mr(s,v,a,b,c=0,d=1,smooth=True):
        o=s.n('MapRange',i={'Value':v,'From Min':a,'From Max':b,'To Min':c,'To Max':d});o.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';o.clamp=True;return o.outputs[0]
    def mix(s,f,a,b,mode='MIX'):
        o=s.n('Mix',data_type='RGBA',blend_type=mode,i={0:f,6:a,7:b});return o.outputs[2]
    def noise(s,co,scale,det=4,rough=.55,dist=0): return s.n('TexNoise',i={'Vector':co,'Scale':scale,'Detail':det,'Roughness':rough,'Distortion':dist}).outputs[0]
def decal():
    # tactical number: thin hand-stencilled digits, drawn, not typed
    im=Image.new('L',(1100,760),0);d=ImageDraw.Draw(im);w=52
    def one(x): d.line([(x,60),(x,700)],fill=255,width=w+6);d.polygon([(x-20,60),(x+26,60),(x-46,185),(x-84,160)],fill=255)
    one(190);one(960)
    d.arc((400,45,700,375),195,440,fill=255,width=w);d.arc((390,325,715,715),275,165-360+360,fill=255,width=w+2)
    im=im.resize((550,380),Image.LANCZOS);im.save('tex/num.png')
# tunables: number rectangle on the turret sides (F0,F1,z0,z1), green fields (scale, strength), chipped spots (lower = more)
NUM=(-.135,.27,2.10,2.38);CAMO=(.95,.62);SPOTS=.662
# paints: sand, green, sun-bleached sand, dirty sand.  FIELD(s,co) -> (green, edge line) replaces the random green fields
PAINT=('9a7f50','716846','aa8d5e','836a41');FIELD=None
SCARS=[(.093,2.22,2.067,.026,.064,.022),(.043,2.47,2.059,.026,.064,.022),(-.004,1.952,2.002,.036,.040,.030)]
def paint(name,cast=0.0,rubber=False,steel=False,gloss=0.0):
    m=bpy.data.materials.new(name);s=N(m);out=s.n('OutputMaterial');b=s.n('BsdfPrincipled');s.t.links.new(b.outputs[0],out.inputs[0])
    geo=s.n('NewGeometry');co=s.n('TexCoord').outputs['Object'];nz=s.n('SeparateXYZ',i={0:geo.outputs['Normal']}).outputs[2];xyz=s.n('SeparateXYZ',i={0:co})
    # ---- masks
    bev=s.n('Bevel',samples=6,i={'Radius':.007});dot=s.n('VectorMath',operation='DOT_PRODUCT',i={0:bev.outputs[0],1:geo.outputs['Normal']}).outputs['Value']
    ao=s.n('AmbientOcclusion',samples=8,i={'Distance':.07}).outputs['AO']
    aos=s.n('AmbientOcclusion',samples=8,i={'Distance':.018}).outputs['AO']
    conv=s.m('MULTIPLY',s.mr(s.m('SUBTRACT',1,dot),.004,.10),s.mr(aos,.82,.97))
    big=s.noise(co,2.3,5);mid=s.noise(co,11,6,.6);fin=s.noise(co,70,6,.65);gr=s.noise(co,420,3,.7)
    stre=s.noise(s.n('Mapping',i={0:co,'Scale':(9,9,.9)}).outputs[0],3,5,.6)   # vertical streaks
    if rubber:
        base=s.mix(s.mr(mid,.35,.7),srgb('3a3a3c'),srgb('4a4a4c'));nx=s.m('ABSOLUTE',s.n('SeparateXYZ',i={0:geo.outputs['Normal']}).outputs[0]);dust=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',fin,.72),s.m('MULTIPLY',mid,.28)),.36,.66,.25,1),s.mr(nx,.35,.85,.78,.24))
        col=s.mix(dust,base,srgb('7b7063'));cut=s.noise(s.n('Mapping',i={0:co,'Scale':(14,40,40)}).outputs[0],3,4,.7);col=s.mix(s.m('MULTIPLY',conv,.8),col,srgb('7a6c5b'))
        h=s.m('ADD',s.m('MULTIPLY',fin,.0010),s.m('ADD',s.m('MULTIPLY',s.mr(cut,.60,.72),-.0022),s.m('MULTIPLY',gr,.0002)));rough=s.mr(dust,0,.8,.72,.93)
        bump=s.n('Bump',i={'Height':h,'Distance':1.0,'Strength':1});s.t.links.new(col,b.inputs['Base Color']);s.t.links.new(rough,b.inputs['Roughness']);s.t.links.new(bump.outputs[0],b.inputs['Normal']);SOCK[name]=(s,col,rough,0.0,out);return m
    # ---- coat: RAL 8000 Gelbbraun with RAL 7008 Graugruen fields, sun-faded
    camo=s.noise(co,CAMO[0],2,.4,.35);cm,ln=FIELD(s,co) if FIELD else (s.mr(camo,.535,.56),0.0);coat=s.mix(s.m('MULTIPLY',cm,0.0 if steel else CAMO[1]),srgb(PAINT[0]),srgb(PAINT[1]))
    coat=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(big,.35,.72),.35),s.m('SUBTRACT',1,s.m('MULTIPLY',cm,.6))),coat,srgb(PAINT[2]));coat=s.mix(s.m('MULTIPLY',s.mr(mid,.42,.75),.22),coat,srgb(PAINT[3]))
    if FIELD and not steel: coat=s.mix(s.m('MULTIPLY',ln,.22),coat,srgb('5d5338'))
    if not steel:
        # number, both sides (planar from the side; F = -y)
        u=s.mr(s.m('MULTIPLY',xyz.outputs[1],-1),NUM[0],NUM[1],0,1,False);v=s.mr(xyz.outputs[2],NUM[2],NUM[3],0,1,False)
        im=bpy.data.images.load('//tex/num.png') if 0 else bpy.data.images.load(__import__('os').path.abspath('tex/num.png'),check_existing=True);im.colorspace_settings.name='Non-Color'
        t=s.n('TexImage',image=im,extension='CLIP',i={0:s.n('CombineXYZ',i={0:u,1:v}).outputs[0]}).outputs[0]
        side=s.m('GREATER_THAN',s.m('ABSOLUTE',xyz.outputs[0]),.9);inb=s.m('MULTIPLY',s.m('MULTIPLY',s.m('GREATER_THAN',u,.001),s.m('LESS_THAN',u,.999)),s.m('MULTIPLY',s.m('GREATER_THAN',v,.001),s.m('LESS_THAN',v,.999)))
        nm=s.m('MULTIPLY',s.m('MULTIPLY',t,s.m('MULTIPLY',side,inb)),s.mr(fin,.30,.44,.55,.92));coat=s.mix(nm,coat,srgb('9c3a30'))
    # chips on edges: primer rim, bare steel core
    brk=s.m('ADD',s.m('MULTIPLY',fin,.6),s.m('MULTIPLY',mid,.4));chip=s.m('MULTIPLY',conv,s.mr(brk,.50,.60));spots=s.mr(s.m('ADD',s.m('MULTIPLY',s.noise(co,34,5,.7),.7),s.m('MULTIPLY',big,.3)),SPOTS,SPOTS+.028)
    chipA=s.m('MAXIMUM',s.m('MULTIPLY',chip,.75),s.m('MULTIPLY',spots,.55));core=s.mr(chipA,.55,.75)
    if cast and name=='cast':
        # shot scars: paint gone, dark bare steel
        for x,F,z,rx,rf,rz in SCARS:
            v=s.n('VectorMath',operation='SUBTRACT',i={0:co,1:(x,-F,z)}).outputs[0];v=s.n('VectorMath',operation='DIVIDE',i={0:v,1:(rx,rf,rz)}).outputs[0];l=s.n('VectorMath',operation='LENGTH',i={0:v}).outputs['Value']
            k=s.mr(s.m('ADD',l,s.m('MULTIPLY',fin,.35)),1.05,1.17,1,0);chipA=s.m('MAXIMUM',chipA,k);core=s.m('MAXIMUM',core,k)
    pale=s.m('MULTIPLY',conv,.45);col=s.mix(pale,coat,srgb('c6a679'));col=s.mix(chipA,col,srgb('6a4a37'));col=s.mix(s.m('MULTIPLY',core,.75),col,srgb('58534d'))
    # grime in corners, streaks, dust from above
    dirt=s.m('MULTIPLY',s.mr(ao,.35,.92,1,0),s.mr(mid,.25,.65,.45,1));col=s.mix(s.m('MULTIPLY',dirt,.62),col,srgb('4a3c2a'))
    vert=s.mr(s.m('ABSOLUTE',nz),.35,.8,1,0);col=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(stre,.56,.80),vert),.14),col,srgb('5c4a33'))
    col=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(stre,.24,.42,1,0),vert),.06),col,srgb('bda27a'))
    dust=s.m('MULTIPLY',s.mr(nz,.45,.98),s.mr(s.m('ADD',s.m('MULTIPLY',mid,.5),s.m('MULTIPLY',big,.5)),.35,.62,.15,.58));col=s.mix(dust,col,srgb('bfa684'))
    col=s.mix(.10,col,s.n('CombineColor',i={0:gr,1:gr,2:gr}).outputs[0],'OVERLAY')
    rough=s.m('ADD',s.mr(mid,.3,.7,.47,.62),s.m('ADD',s.m('MULTIPLY',dust,.28),s.m('MULTIPLY',dirt,.18)));rough=s.m('SUBTRACT',rough,s.m('ADD',s.m('MULTIPLY',core,.18),gloss),clamp=True)
    # relief: castings lumpy and pitted, rolled plate nearly flat with scale; brushed paint on both
    pits=s.mr(s.noise(co,95,4,.6),.30,.42,-1,0);brush=s.noise(s.n('Mapping',i={0:co,'Rotation':(.2,.5,.1),'Scale':(260,60,22)}).outputs[0],1,3,.6)
    h=s.m('ADD',s.m('MULTIPLY',mid,.0014*cast+.0006),s.m('ADD',s.m('MULTIPLY',fin,.0008*cast+.0003),s.m('ADD',s.m('MULTIPLY',pits,.0006*cast+.00012),s.m('ADD',s.m('MULTIPLY',brush,.00016),s.m('ADD',s.m('MULTIPLY',gr,.00007),s.m('MULTIPLY',chipA,-.00035))))))
    bump=s.n('Bump',i={'Height':h,'Distance':1.0,'Strength':1.0,'Normal':bev.outputs[0]})
    s.t.links.new(col,b.inputs['Base Color']);s.t.links.new(rough,b.inputs['Roughness']);s.t.links.new(s.m('MULTIPLY',core,.8),b.inputs['Metallic']);s.t.links.new(bump.outputs[0],b.inputs['Normal']);b.inputs['Specular IOR Level'].default_value=.42
    SOCK[name]=(s,col,rough,s.m('MULTIPLY',core,.8),out);return m
def flat(name,h,r):
    m=bpy.data.materials.new(name);s=N(m);out=s.n('OutputMaterial');b=s.n('BsdfPrincipled',i={'Base Color':srgb(h),'Roughness':r});s.t.links.new(b.outputs[0],out.inputs[0]);SOCK[name]=(s,srgb(h),r,0.0,out);return m
def make():
    decal();return dict(cast=paint('cast',1.0),rolled=paint('rolled',.12),dish=paint('dish',.05,gloss=.13),steel=paint('steel',.05,steel=True,gloss=.12),rubber=paint('rubber',rubber=True),dark=flat('dark','2a241c',.8),black=flat('black','050505',.9))
