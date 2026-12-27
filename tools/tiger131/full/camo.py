"""The green fields of Tiger 131, traced from seven photographs laid flat on the model (unwrap.py): R/G separates the two paints whatever the light.
Polygons are in metres: L,R = (F,z) of the sides, N = (x,z) of the front, B = (x,z) of the back, T/U = (x,F) of hull roof / turret roof.  'guess' = not visible in any photo we have."""
import bpy,numpy as np
from PIL import Image,ImageDraw,ImageFilter
SAND,OLIVE='8c764e','6f664a'        # measured against the white of the crosses in 01/09, 01/10 and 137; close to RAL 8000 and RAL 7008
L=[[(2.44,1.86),(1.90,1.86),(1.84,1.65),(1.74,1.50),(1.68,1.38),(1.60,1.20),(2.20,1.20),(2.28,1.45),(2.38,1.58),(2.46,1.70)],
   [(.64,1.86),(.10,1.86),(.09,1.60),(.12,1.50),(.08,1.40),(-.12,1.20),(.50,1.20),(.60,1.40),(.62,1.55),(.66,1.70)],
   [(-.93,1.86),(-1.76,1.86),(-1.72,1.60),(-1.67,1.50),(-1.66,1.20),(-1.10,1.20),(-1.04,1.42),(-.94,1.60)],
   [(.50,2.70),(.0,2.70),(-.03,2.45),(-.06,2.2),(-.13,2.11),(-.20,2.13),(-.24,2.3),(-.24,2.45),(-.27,2.55),(-.36,2.57),(-.44,2.50),(-.47,2.35),(-.42,2.2),(-.40,2.05),(-.36,1.87),(.62,1.87),(.60,2.1),(.56,2.3),(.55,2.45)]]
R=[[(-2.55,1.66),(-2.36,1.86),(-1.98,1.86),(-1.95,1.7),(-1.90,1.6),(-1.80,1.5),(-1.74,1.2),(-2.55,1.2)],
   [(-1.36,1.86),(-.53,1.86),(-.48,1.7),(-.40,1.55),(-.36,1.4),(-.36,1.2),(-1.20,1.2),(-1.27,1.45),(-1.24,1.6),(-1.30,1.7)],
   [(.07,1.86),(.36,1.86),(.42,1.7),(.36,1.55),(.55,1.4),(.62,1.2),(.0,1.2),(.07,1.45),(.10,1.6)],
   [(1.64,1.86),(2.14,1.86),(2.25,1.72),(2.45,1.62),(2.65,1.5),(2.65,1.2),(1.42,1.2),(1.50,1.5),(1.60,1.62)],
   [(.85,1.87),(.92,1.98),(1.02,2.12),(1.12,2.24),(1.22,2.26),(1.32,2.18),(1.38,2.08),(1.42,1.95),(1.46,1.87)],
   [(-.05,2.70),(.0,2.52),(.18,2.42),(.30,2.46),(.44,2.36),(.52,2.42),(.50,2.55),(.48,2.70)],
   [(-.48,2.70),(-1.1,2.70),(-1.1,1.87),(-.62,1.87),(-.50,2.05),(-.42,2.25),(-.52,2.5)]]                       # guess, from the edge of 127
N=[[(-1.7,1.76),(-1.42,1.74),(-1.30,1.65),(-1.22,1.55),(-1.15,1.38),(-1.7,1.38)],
   [(-.80,1.90),(-.26,1.90),(-.22,1.7),(-.16,1.55),(-.12,1.38),(-.72,1.38),(-.78,1.55),(-.84,1.7)],
   [(.32,1.90),(.78,1.90),(.86,1.72),(1.0,1.70),(1.08,1.80),(1.25,1.82),(1.40,1.74),(1.46,1.6),(1.40,1.38),(.80,1.38),(.78,1.58),(.70,1.66),(.40,1.66),(.30,1.74)],
   [(.30,2.56),(.95,2.56),(.95,2.22),(.60,2.17),(.36,2.29)]]
B=[[(1.0,1.90),(.93,1.60),(.96,1.2),(.80,.95),(.55,.45),(-1.0,.45),(-.98,1.9)],[(1.26,1.24),(1.18,1.08),(1.05,.80),(.9,.80),(.9,1.24)],
   [(.12,2.75),(.02,2.52),(.08,2.36),(-.02,2.2),(.05,1.9),(-1.1,1.9),(-1.1,2.75)],[(1.1,2.75),(.66,2.75),(.60,2.45),(.72,2.2),(.66,1.9),(1.1,1.9)]]
T=[[(1.05,3.45),(1.42,3.40),(1.50,3.05),(1.32,2.72),(1.02,2.85),(.96,3.15)],[(-.25,3.45),(-.70,3.45),(-.86,3.0),(-.72,2.55),(-.30,2.55),(-.18,2.95)],                              # guess from here on
   [(.30,2.5),(1.45,2.5),(1.6,1.75),(1.15,1.6),(.70,1.85),(.35,2.05)],[(-.10,2.5),(-.80,2.5),(-.95,2.0),(-.55,1.72),(-.12,1.9)],[(-1.1,1.9),(-1.6,2.4),(-1.6,1.45),(-1.25,1.35)],
   [(1.6,.62),(1.6,.10),(1.25,-.05),(1.05,.30),(1.2,.6)],[(-1.6,-.4),(-1.6,-1.3),(-1.0,-1.35),(-.55,-1.0),(-.8,-.6),(-1.2,-.35)],[(1.6,-.95),(1.6,-1.72),(.9,-1.85),(.3,-1.6),(.42,-1.15),(1.0,-.85)],
   [(-1.6,-1.95),(-1.6,-2.5),(-.6,-2.5),(-.5,-2.1),(-1.0,-1.85)]]
U=[[(1.2,.5),(1.2,.0),(.75,-.12),(.25,.05),(.12,.45),(.5,.62)],[(-1.2,.48),(-1.2,.0),(-.7,.02),(-.2,.30),(-.25,.62),(-.8,.60)],[(-1.2,-.48),(-1.2,-1.2),(.1,-1.2),(.05,-.75),(-.35,-.55),(-.8,-.40)],
   [(.25,1.5),(.95,1.5),(.9,1.05),(.55,.85),(.22,1.05)],[(1.0,-.6),(.45,-1.2),(1.2,-1.2)]]
TILES=dict(L=(L,(-3.4,3.6),(.4,3.0)),R=(R,(-3.4,3.6),(.4,3.0)),N=(N,(-1.9,1.9),(.4,3.0)),B=(B,(-1.9,1.9),(.4,3.0)),T=(T,(-1.9,1.9),(-3.4,3.6)),U=(U,(-1.9,1.9),(-3.4,3.6)))
S_=.01
def picture(k):
    """0..1 field about .5 at the paint edge, rounded like a spray pass"""
    P,(a0,a1),(b0,b1)=TILES[k];w,h=int(round((a1-a0)/S_)),int(round((b1-b0)/S_));im=Image.new('L',(w*2,h*2),0);d=ImageDraw.Draw(im)
    for p in P: d.polygon([((a-a0)/S_*2,(b-b0)/S_*2) for a,b in p],fill=255)
    im=im.filter(ImageFilter.GaussianBlur(9)).point(lambda v:255 if v>127 else 0).filter(ImageFilter.GaussianBlur(8)).resize((w,h),Image.LANCZOS);return np.asarray(im).astype('f4')/255      # first row = lowest b
def image(k):
    n='camo_'+k
    if n in bpy.data.images: return bpy.data.images[n]
    a=picture(k);h,w=a.shape;i=bpy.data.images.new(n,w,h,float_buffer=True);i.colorspace_settings.name='Non-Color';i.pixels.foreach_set(np.repeat(a[...,None],4,2).ravel().astype('f4'));i.pack();return i
def field(s,co):
    """shader sockets (green amount 0..1, line where the two paints meet) for object coordinates in the tank frame"""
    m=s.m;wb=s.n('TexNoise',i={'Vector':co,'Scale':3.2,'Detail':4,'Roughness':.62});q=s.n('VectorMath',operation='SUBTRACT',i={0:wb.outputs[1],1:(.5,.5,.5)}).outputs[0]
    x0,y0,z0=s.n('SeparateXYZ',i={0:co}).outputs[:3];c=s.n('VectorMath',operation='ADD',i={0:co,1:s.n('VectorMath',operation='SCALE',i={0:q,'Scale':.10}).outputs[0]}).outputs[0];x,y,z=s.n('SeparateXYZ',i={0:c}).outputs[:3];F=m('MULTIPLY',y,-1);F0=m('MULTIPLY',y0,-1)
    def tile(k,a,b):
        _,(a0,a1),(b0,b1)=TILES[k];v=s.n('CombineXYZ',i={0:m('DIVIDE',m('SUBTRACT',a,a0),a1-a0),1:m('DIVIDE',m('SUBTRACT',b,b0),b1-b0)}).outputs[0];return s.n('TexImage',image=image(k),extension='EXTEND',i={0:v}).outputs[0]
    gt=lambda a,b:m('GREATER_THAN',a,b);lt=lambda a,b:m('LESS_THAN',a,b);AND=lambda a,b:m('MULTIPLY',a,b);OR=lambda a,b:m('MAXIMUM',a,b);sel=lambda k,a,b:m('ADD',m('MULTIPLY',a,m('SUBTRACT',1,k)),m('MULTIPLY',b,k))
    nz=s.n('SeparateXYZ',i={0:s.n('NewGeometry').outputs['Normal']}).outputs[2]
    lr=sel(gt(x0,0),tile('R',F,z),tile('L',F,z));n_=tile('N',x,z);b_=tile('B',x,z)
    hull=tile('T',x,F);hull=sel(AND(gt(F0,2.40),AND(gt(z0,1.44),lt(z0,1.86))),hull,n_);hull=sel(AND(gt(m('ABSOLUTE',x0),1.42),lt(F0,2.60)),hull,lr);hull=sel(lt(F0,-2.27),hull,b_);hull=m('MULTIPLY',hull,OR(gt(z0,1.36),OR(gt(m('ABSOLUTE',x0),1.42),lt(F0,-2.27))))      # belly, lower sides and nose: plain sand
    r=m('SQRT',m('ADD',m('POWER',x0,2),m('POWER',m('SUBTRACT',F0,.282),2)));isT=OR(AND(gt(z0,1.832),lt(r,1.26)),gt(z0,1.97))
    tur=sel(gt(m('SUBTRACT',F0,.282),1.13),lr,n_);tur=sel(lt(F0,-.93),tur,b_);tur=sel(AND(gt(z0,2.40),OR(gt(nz,.9),gt(z0,2.66))),tur,tile('U',x,F));tur=m('MULTIPLY',tur,lt(F0,1.80))      # the gun is plain sand
    v=sel(isT,hull,tur);fz=m('ADD',v,m('MULTIPLY',m('SUBTRACT',s.noise(co,26,4,.7),.5),.35));g=s.mr(fz,.40,.62);return g,m('MULTIPLY',s.mr(fz,.30,.46),s.mr(fz,.54,.70,1,0))
if __name__=='__main__':
    for k in TILES: Image.fromarray((picture(k)[::-1]*255).astype('u1')).save(f'paint/mask_{k}.png')
