"""Every material of the tank. make() -> dict name -> material. All of them register in mats.SOCK, which the baker needs.
Exterior: cast rolled dish steel rubber (tuned on the trial piece, do not change) + sheet track trackspare rope wood toolsteel exhaust glass.
Interior: ivory grey tread red black blackgloss leather canvas bakelite brass alu bare hose wire yellowcable paper white ink inkred inkwhite dial redknob
          lamp engine enginedark filter copper radiator goldbrown.
Inside paints get a second layer of use (grease, runs, rubbed edges, scratches, brushed gloss) from used() and the table WORN; black_in, red_in, white_in, toolsteel_in, bare_in are the inside twins of shared names."""
import mats,sys
from mats import *
def coat(name,base,alt=None,camo=0.0,cast=.1,wear=1.0,primer='6a4a37',bare='58534d',dust=.35,dustc='bfa684',dirt=.6,dirtc='4a3c2a',rough=(.45,.6),streak=.12,spot=0.0,metal=0.0,grain=1.0,oil=0.0):
    if name in WORN: dust,dirt=dust*.45,dirt*.75      # used() below lays its own dust and grease, following the shape
    m=bpy.data.materials.new(name);s=N(m);out=s.n('OutputMaterial');b=s.n('BsdfPrincipled');s.t.links.new(b.outputs[0],out.inputs[0])
    geo=s.n('NewGeometry');co=s.n('TexCoord').outputs['Object'];nz=s.n('SeparateXYZ',i={0:geo.outputs['Normal']}).outputs[2]
    bev=s.n('Bevel',samples=4,i={'Radius':.004});dot=s.n('VectorMath',operation='DOT_PRODUCT',i={0:bev.outputs[0],1:geo.outputs['Normal']}).outputs['Value']
    ao=s.n('AmbientOcclusion',samples=6,i={'Distance':.06}).outputs['AO'];aos=s.n('AmbientOcclusion',samples=6,i={'Distance':.014}).outputs['AO']
    edge=s.m('MULTIPLY',s.mr(s.m('SUBTRACT',1,dot),.004,.10),s.mr(aos,.80,.97))
    big=s.noise(co,2.3,5);mid=s.noise(co,11,6,.6);fin=s.noise(co,75,6,.65);gr=s.noise(co,420,3,.7);stre=s.noise(s.n('Mapping',i={0:co,'Scale':(9,9,.9)}).outputs[0],3,5,.6)
    col=srgb(base)
    fd=mats.FIELD(s,co) if camo and mats.FIELD else None
    if fd: col=s.mix(s.m('MULTIPLY',fd[0],camo),col,srgb(alt));col=s.mix(s.m('MULTIPLY',fd[1],.22),col,srgb('5d5338'))
    elif alt: col=s.mix(s.m('MULTIPLY',s.mr(s.noise(co,.95,2,.4,.35),.535,.56),camo) if camo else s.m('MULTIPLY',s.mr(big,.35,.7),.5),col,srgb(alt))
    col=s.mix(s.m('MULTIPLY',s.mr(mid,.40,.75),.12*grain),col,srgb(dirtc))
    chip=s.m('MULTIPLY',edge,s.mr(s.m('ADD',s.m('MULTIPLY',fin,.6),s.m('MULTIPLY',mid,.4)),.60-.10*wear,.70-.10*wear));A=s.m('MULTIPLY',chip,min(1,.8*wear))
    if spot: A=s.m('MAXIMUM',A,s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',s.noise(co,34,5,.7),.7),s.m('MULTIPLY',big,.3)),.69-.05*spot,.715-.05*spot),.75))
    core=s.mr(A,.50,.72);col=s.mix(A,col,srgb(primer));col=s.mix(s.m('MULTIPLY',core,.85),col,srgb(bare))
    dr=s.m('MULTIPLY',s.mr(ao,.30,.92,1,0),s.mr(mid,.25,.65,.4,1));col=s.mix(s.m('MULTIPLY',dr,dirt),col,srgb(dirtc))
    if streak: col=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(stre,.56,.80),s.mr(s.m('ABSOLUTE',nz),.35,.8,1,0)),streak),col,srgb(dirtc))
    du=s.m('MULTIPLY',s.mr(nz,.45,.98),s.mr(s.m('ADD',s.m('MULTIPLY',mid,.5),s.m('MULTIPLY',big,.5)),.35,.62,dust*.3,dust));col=s.mix(du,col,srgb(dustc))
    r=s.m('ADD',s.mr(mid,.3,.7,*rough),s.m('ADD',s.m('MULTIPLY',du,.28),s.m('MULTIPLY',dr,.15)))
    if oil:
        k=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',big,.6),s.m('MULTIPLY',mid,.4)),.50,.62),oil);col=s.mix(k,col,srgb('1c1712'));r=s.m('SUBTRACT',r,s.m('MULTIPLY',k,.22))
    r=s.m('SUBTRACT',r,s.m('MULTIPLY',core,.15),clamp=True);me=s.m('MAXIMUM',s.m('MULTIPLY',core,.85),metal) if metal<1 else 1.0
    if metal: me=s.m('MULTIPLY',me,s.m('SUBTRACT',1,s.m('MULTIPLY',s.m('MAXIMUM',du,dr),.8)),clamp=True)
    pits=s.mr(s.noise(co,95,4,.6),.30,.42,-1,0);brush=s.noise(s.n('Mapping',i={0:co,'Rotation':(.2,.5,.1),'Scale':(260,60,22)}).outputs[0],1,3,.6)
    h=s.m('ADD',s.m('MULTIPLY',mid,.0012*cast+.0003),s.m('ADD',s.m('MULTIPLY',fin,.0008*cast+.00015),s.m('ADD',s.m('MULTIPLY',pits,.0006*cast),s.m('ADD',s.m('MULTIPLY',brush,.00012*grain),s.m('ADD',s.m('MULTIPLY',gr,.00005),s.m('MULTIPLY',A,-.0003))))))
    bump=s.n('Bump',i={'Height':h,'Distance':1.0,'Strength':1.0,'Normal':bev.outputs[0]});K=s.t.links.new
    K(col,b.inputs['Base Color']) if isinstance(col,bpy.types.NodeSocket) else None;K(r,b.inputs['Roughness']);K(bump.outputs[0],b.inputs['Normal'])
    if isinstance(me,bpy.types.NodeSocket): K(me,b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value=me
    SOCK[name]=(s,col,r,me,out)
    if name in WORN: used(name,**WORN[name])
    return m
WORN={      # only names of INSIDE paints (enginedark, black, red, white, toolsteel, bare are outside too: never here); whatever is not listed stays exactly what coat() made of it
 # blue-grey of hull, gearbox, brakes, racks, turret fittings
 'grey':dict(tone=(.92,.87,.90),gloss=.60,peel=.65,brush=1.8,grease=.62,pale=.34,chip=.55,runs=.25,dust=.12,scuff=.45,film=.10,greasec='13151a',dustc='858479'),
 'tread':dict(tone=(.82,.86,.97),gloss=.64,grease=.70,pale=.42,chip=.8,dust=.14,scuff=.85,palec='8f9598',greasec='13151a',dustc='858479'),
 'hullgrey':dict(tone=(1.0,.96,1.01),gloss=.60,peel=.75,brush=1.6,grease=.68,pale=.34,palec='949c9e',chip=.5,runs=.40,dust=.14,scuff=.5,film=.12,greasec='13151a',dustc='858479'),
 'hulltread':dict(tone=(.86,.93,1.0),gloss=.66,grease=.75,pale=.42,palec='949698',chip=.8,dust=.18,scuff=.9,greasec='13151a',dustc='858479'),
 'fi_greyw':dict(tone=(.67,.66,.75),gloss=.54,peel=.95,brush=1.7,grease=.60,pale=.28,chip=.6,runs=.35,dust=.07,film=.12,wide=.006,greasec='13151a',dustc='858479'),
 'fi_cast':dict(tone=(.67,.67,.77),gloss=.56,peel=1.05,brush=1.5,grease=.62,pale=.26,chip=.6,runs=.45,dust=.07,film=.14,wide=.007,scuff=.35,greasec='13151a',dustc='858479'),
 'fi_grey2':dict(tone=(.84,.84,.90),gloss=.60,grease=.55,pale=.32,chip=.6,runs=.2,dust=.08,wide=.006,greasec='13151a',dustc='858479'),
 'fi_worngrey':dict(tone=(.83,.84,.91),gloss=.62,grease=.65,pale=.40,chip=.8,dust=.10,scuff=.6,wide=.007,greasec='13151a',dustc='858479'),
 'fi_wornguard':dict(tone=(.99,.95,.98),gloss=.62,grease=.6,pale=.36,chip=.7,dust=.08,scuff=.4,wide=.007,greasec='13151a',dustc='858479'),
 'fi_worngrey2':dict(tone=.95,gloss=.7,grease=.8,pale=.45,chip=.7,shine=.5),
 'fi_gyro':dict(gloss=.75,pale=.3,chip=.5),'fi_radio':dict(gloss=.88,pale=.3,chip=.35,runs=0,peel=.6),'fi_radiocase':dict(gloss=.80,peel=.5,brush=1.8,pale=.35,chip=.5),
 'pipeblue':dict(tone=.90,gloss=.62,grease=.8,pale=.35,chip=.5,runs=.35),'slipgrey':dict(tone=.92,gloss=.70,grease=.9,pale=.35,runs=.4),'ptucast':dict(tone=.86,gloss=.62,peel=1.5,grease=.95,pale=.35,palec='a5a896',runs=.6,film=.25,dust=.22),
 # ivory by-paints
 'rackpaint':dict(tone=.98,gloss=.62,grease=.60,greasec='4a3d28',pale=.25,palec='d8d4bb',chip=.6,runs=.45,dust=.12,film=.10),'rackzinc':dict(gloss=.75,grease=.6,greasec='3d3526',pale=.2,palec='c2c2b8',chip=.4,runs=.35,dust=.12),
 'ivoryrust':dict(gloss=.55,grease=.55,greasec='54381c',pale=.0,chip=.2,runs=.5,dust=.06,peel=1.4),'ivoryworn':dict(gloss=.55,grease=.5,greasec='54381c',pale=.0,chip=.2,runs=.4,dust=.06,peel=1.4),
 # red
 'red_in':dict(gloss=.70,grease=.75,pale=.30,palec='a0584a',chip=.4,runs=.3,dust=.16),
 # black paint, grips, wheels
 'black_in':dict(tone=(.79,.83,.95),gloss=.74,peel=.5,brush=2.2,speck=.18,scr=.06,grease=.35,pale=.24,palec='5b6067',chip=.75,runs=.0,dust=.06,shine=.6,wide=.006,greasec='0d0e11'),
 'blackgloss':dict(gloss=.80,grease=.25,pale=.14,palec='55585c',chip=.55,runs=0,dust=.04,shine=.35,peel=.6,wide=.005,greasec='0d0e10'),
 'bakeblack':dict(gloss=.8,grease=.3,pale=.15,palec='55585c',chip=.35,runs=0,dust=.12,shine=.45,peel=.4),
 'fi_panel':dict(tone=(.76,.80,1.0),gloss=.66,peel=.45,brush=2.2,speck=.30,scr=.12,grease=.35,pale=.24,palec='565b62',chip=.6,runs=0,dust=.06,shine=.35,wide=.005,film=.08,greasec='0d0e11'),
 'fi_plate':dict(gloss=.8,grease=.4,pale=.25,palec='6b6d70',chip=.6,runs=0,dust=.16),
 'fi_gun':dict(gloss=.92,grease=.4,pale=.16,palec='55585d',chip=.50,runs=0,dust=.16,shine=.45,peel=.6),'fi_gunw':dict(gloss=.95,grease=.45,pale=.18,palec='5a5c60',chip=.55,runs=0,dust=.18,shine=.5,peel=.6,speck=.15),
 'fi_guncast':dict(tone=(1.05,1.02,.98),gloss=.98,grease=.5,pale=.16,palec='5a5c60',chip=.45,runs=.1,dust=.18,shine=.35),'fi_lampm':dict(gloss=.8,chip=.5,runs=0,shine=.5),
 'fi_brown':dict(scr=.12,gloss=1.0,grease=.4,pale=.10,palec='6a5a50',chip=.0,runs=0,shine=.12,peel=.5),'fi_vinyl':dict(tone=(.92,.97,1.08),gloss=.8,grease=.3,pale=.12,palec='45474a',chip=0,runs=0,dust=.12,shine=.5,peel=.3),
 'fi_tape':dict(tone=(.90,.96,1.12),gloss=.85,grease=.3,pale=.12,palec='45474a',chip=0,runs=0,dust=.10,shine=.5,peel=.3),
 'shieldblack':dict(gloss=.90,peel=.22,brush=1.6,scr=.10,grease=.4,pale=.30,palec='6d7176',chip=.6,runs=.12,dust=.14),'blackworn':dict(gloss=.75,grease=.4,pale=.3,palec='6d6058',chip=.4,runs=0,shine=.6),
 # fuse covers of brown fibre with frayed pale edges, label plates with yellowed varnish and scratches (03/01)
 'fi_fuse1':dict(tone=(.78,.72,.84),gloss=.95,peel=.45,grease=.4,pale=.16,palec='7a5344',chip=.85,ct=.455,speck=.22,barec='9c7c60',runs=0,dust=.05,wide=.0035,film=.08,scr=.35),'fi_fuse2':dict(tone=(.78,.72,.84),gloss=.95,peel=.45,grease=.4,pale=.16,palec='7a5344',chip=.85,ct=.455,speck=.22,barec='9c7c60',runs=0,dust=.05,wide=.0035,film=.08,scr=.35),
 'white_in':dict(gloss=.80,peel=.4,grease=.6,greasec='6b5426',pale=.30,palec='a89a72',chip=.5,barec='6f6a5c',runs=.4,dust=.05,wide=.004,film=.30,scr=.30),'fi_paper':dict(gloss=.85,peel=.4,grease=.5,greasec='6b5426',pale=.25,palec='94855c',chip=.4,barec='6f6a5c',runs=.4,dust=.05,wide=.004,film=.30,scr=.40),
 'mantblack':dict(gloss=.88,peel=.5,brush=1.8,grease=.4,pale=.16,palec='55585c',chip=.45,runs=0,dust=.08,shine=.3,greasec='0d0e11'),
 # metal
 'floorsteel':dict(gloss=.90,peel=.25,grease=.6,pale=.28,palec='8b8a85',chip=.5,runs=0,dust=.22,scuff=.8,film=.22),
 'toolsteel_in':dict(gloss=.74,peel=.3,grease=.6,pale=.22,palec='a19e98',chip=.6,runs=0,dust=.06,shine=.4,wide=.006),'bare_in':dict(tone=.90,gloss=.85,peel=.2,grease=.8,pale=.0,chip=.0,runs=0,dust=.10,film=.25),
 'fi_spoke':dict(pit=.85,gloss=.98,peel=1.0,grease=.6,pale=.30,palec='c4c6c8',chip=.4,runs=0,dust=.10,film=.2,shine=.5),'fi_lever':dict(gloss=.8,peel=.2,grease=.7,pale=.2,palec='b0aea8',chip=.4,runs=0,shine=.6),'fi_nut':dict(tone=(.88,.93,1.0),gloss=.9,peel=.2,grease=.7,pale=.2,palec='a9a59b',chip=.3,runs=0),
 'drumsteel':dict(gloss=.85,peel=.2,grease=.7,pale=.0,chip=.2,runs=.1,film=.2),
 # engine and its bay
 'engine':dict(tone=.80,gloss=.62,peel=1.3,grease=.95,pale=.35,runs=.5,dust=.16,film=.25),
 'engblack':dict(tone=(1.02,1.01,1.0),gloss=.56,peel=1.5,grease=.88,pale=.28,palec='7a7e81',chip=.6,runs=.45,dust=.12,film=.24,wide=.008,greasec='100f0d',dustc='746c5e'),
 'filtblk':dict(tone=(1.05,1.05,1.08),gloss=.52,peel=.9,grease=.75,pale=.25,palec='7a7e81',chip=.5,runs=.50,dust=.08,film=.20,greasec='100f0d',dustc='746c5e'),
 'filtlid':dict(tone=(1.27,1.28,1.22),gloss=.58,peel=.8,grease=.40,pale=.22,palec='7c8083',chip=.55,runs=0,dust=.04,film=.16,wide=.006,greasec='100f0d',dustc='746c5e'),
 'strippaint':dict(tone=(1.42,1.40,1.38),gloss=.56,peel=1.1,grease=.85,pale=.30,palec='7c8083',chip=.6,runs=.2,dust=.10,film=.2,wide=.006,greasec='100f0d',dustc='746c5e'),
 'knobblk':dict(tone=.84,gloss=.64,peel=.5,grease=.7,pale=.3,palec='7c8083',chip=.7,runs=0,shine=.8,dust=.10),'breath':dict(tone=.86,gloss=.62,peel=1.1,grease=.9,pale=.35,chip=.6,runs=.3,film=.2),
 'carbdark':dict(gloss=.75,peel=.8,grease=.9,pale=.2,palec='7c7a72',chip=.3,runs=.4,film=.3),'regpaint':dict(tone=.9,gloss=.75,grease=.85,pale=.3,runs=.4,film=.18),
 'jacket':dict(gloss=.97,peel=1.2,grease=.8,greasec='1f1813',pale=.35,palec='958b82',chip=.3,runs=.5,dust=.25,film=.28),'jacketpl':dict(gloss=.95,peel=1.0,grease=.8,greasec='1f1813',pale=.35,palec='a0968a',chip=.4,runs=.5,dust=.22,film=.25),
 'hoseblk':dict(gloss=.80,peel=.3,grease=.6,pale=.3,palec='4d4f52',chip=0,runs=.1,dust=.22,dustc='6f6250'),'pipegrey':dict(tone=.88,gloss=.66,peel=.7,grease=.85,pale=.35,palec='a9afb3',chip=.5,runs=.3,dust=.16,film=.18),
 'baygrey':dict(tone=(.76,.80,.85),gloss=.62,peel=1.1,grease=.95,pale=.42,chip=.6,runs=.60,dust=.20,film=.25,scuff=.3),'magalloy':dict(gloss=.85,peel=.6,grease=.85,pale=.25,palec='b5b1a6',chip=.2,runs=.2,film=.2),
 'conduitgrey':dict(gloss=.8,peel=.2,grease=.8,pale=.2,palec='a5a5a2',chip=.3,runs=0,film=.2),'fanalu':dict(gloss=.85,peel=.5,grease=.9,pale=.25,palec='b5b3aa',chip=.2,runs=.3,film=.25)}
INSIDE=('front_in','bay_in','engine','gun_in','turret_in');TWIN={'black':'black_in','red':'red_in','white':'white_in','toolsteel':'toolsteel_in','bare':'bare_in'}
class Paints(dict):
    """the shared names black, red, white, toolsteel and bare are used outside and inside.  A module of the crew's rooms that asks for one of them gets its greasy, hand-worn twin; every outside module gets the paint it always had."""
    def __getitem__(s,k):
        if k in TWIN and TWIN[k] in s and sys._getframe(1).f_globals.get('__name__') in INSIDE: k=TWIN[k]
        return dict.__getitem__(s,k)
def inside(M):
    """plain dict with the twins under the shared names, for a module that copies M"""
    return {**M,**{a:dict.__getitem__(M,b) for a,b in TWIN.items() if b in M}}
# ---- the life of the paints INSIDE the tank, laid over their coat().  Measured on 03/01 03/04 03/06 04/10 04/20 04/21: glossy oil paint laid on with a brush, greasy, worn on edges.
# tone: darker/lighter; tint: thicker second colour in brush fields; gloss: factor on roughness; peel: relief of the brushed paint; grease/greasec: dark film in corners; pale/palec: rubbed raised edges;
# chip/barec: paint gone, metal (ct: lower = more of the edge); speck: tiny nicks all over; brush: relief of the brush hairs; runs: oil running down walls; dust/dustc: on what faces up; scuff: scratches and boot marks on what faces up; shine: polished by hands on whatever stands out
def used(name,tone=1.0,gloss=.72,peel=1.0,grease=.7,greasec='17140f',pale=.35,palec='8b959b',chip=.5,barec='8f8d88',runs=.25,dust=.18,dustc='857d6d',scuff=.0,shine=.0,wide=.011,film=.12,scr=.0,pit=.0,ct=.50,speck=.0,brush=1.0):
    s,col,r,me,out=SOCK[name];t=s.t;b=next(n for n in t.nodes if n.type=='BSDF_PRINCIPLED');M_=lambda a,c: s.m('MULTIPLY',a,c);ad=lambda a,c: s.m('ADD',a,c);sb=lambda a,c: s.m('SUBTRACT',a,c)
    co=next(n for n in t.nodes if n.type=='TEX_COORD').outputs['Object'];geo=next(n for n in t.nodes if n.type=='NEW_GEOMETRY').outputs['Normal'];nz=s.n('SeparateXYZ',i={0:geo}).outputs[2]
    AO={round(n.inputs['Distance'].default_value,3):n.outputs['AO'] for n in t.nodes if n.type=='AMBIENT_OCCLUSION'};ao,aos=AO[.06],AO[.014]
    dot=lambda bv: sb(1,s.n('VectorMath',operation='DOT_PRODUCT',i={0:bv,1:geo}).outputs['Value']);b4=next(n for n in t.nodes if n.type=='BEVEL').outputs[0];b12=s.n('Bevel',samples=4,i={'Radius':wide}).outputs[0]
    at=lambda k: s.n('Mapping',i={0:co,'Location':k}).outputs[0];sc=lambda v,rot=(0,0,0): s.n('Mapping',i={0:co,'Scale':v,'Rotation':rot}).outputs[0]
    out_=s.mr(aos,.62,.93);e4=M_(s.mr(dot(b4),.004,.09),out_);e12=M_(s.mr(dot(b12),.006,.16),out_)                                  # thin and broad band along raised edges
    n1=s.noise(at((3,1,7)),6.3,5,.62);n2=s.noise(at((1,9,4)),29,5,.66);n3=s.noise(at((5,2,8)),105,4,.62);brk=ad(M_(n2,.55),M_(n3,.45));wall=s.mr(s.m('ABSOLUTE',nz),.40,.80,1,0);top=s.mr(nz,.60,.95)
    tn=tone if isinstance(tone,tuple) else (tone,)*3;col=s.mix(1.0,col,s.n('CombineColor',i={0:tn[0],1:tn[1],2:tn[2]}).outputs[0],'MULTIPLY')
    # paint: uneven thickness in broad strokes, a thin greasy film
    st=s.noise(s.n('Mapping',i={0:co,'Rotation':(.25,.1,.2),'Scale':(9,9,60)}).outputs[0],1,4,.6);k=ad(M_(n1,.6),M_(st,.4));v=s.mr(k,.36,.64,.84,1.13);col=s.mix(1.0,col,s.n('CombineColor',i={0:v,1:v,2:v}).outputs[0],'MULTIPLY')
    fl=M_(s.mr(ad(M_(n1,.7),M_(n2,.3)),.47,.62),film);col=s.mix(fl,col,srgb(greasec))
    # corners: dark grease, thickest right in the corner and lower down
    cav=s.mr(ao,.30,.90,1,0);cr=s.mr(aos,.35,.85,1,0);g=M_(s.m('MAXIMUM',M_(cav,s.mr(ad(M_(n1,.5),M_(n2,.5)),.38,.60,.30,1)),M_(cr,s.mr(n2,.35,.6,.5,1))),grease);g=M_(g,s.mr(nz,-.9,.4,.55,1));col=s.mix(g,col,srgb(greasec))
    # oil that ran down walls from a wet spot
    ru=M_(M_(s.mr(s.noise(sc((44,44,1.7)),1,4,.55),.555,.66),wall),M_(s.mr(s.noise(at((8,8,1)),2.7,3,.5),.50,.60),runs));col=s.mix(ru,col,srgb(greasec))
    # raised edges: paint rubbed thin and pale, then metal
    pw=M_(M_(e12,s.mr(ad(M_(n1,.35),M_(brk,.65)),.47,.56)),pale);col=s.mix(pw,col,srgb(palec))
    ch=M_(M_(e4,s.mr(ad(M_(brk,.75),M_(n1,.25)),ct,ct+.05)),chip);col=s.mix(ch,col,srgb(barec))
    du=M_(M_(top,s.mr(ad(M_(n1,.6),M_(n2,.4)),.34,.62,.25,1)),M_(dust,s.mr(ao,.4,.95,1.5,1)));col=s.mix(du,col,srgb(dustc))
    r=M_(r,gloss);r=ad(r,M_(s.mr(k,.36,.64),.07));r=sb(r,ad(M_(g,.10),M_(ru,.10)));r=ad(r,ad(M_(pw,.16),M_(du,.55)));sr_=0
    if scuff:      # boots: short crossing scratches and dull trodden patches, only on what faces up
        L=None
        for a,lo in((.35,(1,2,0)),(1.45,(4,1,0)),(2.4,(2,6,0))):
            l=M_(s.mr(s.noise(s.n('Mapping',i={0:co,'Rotation':(0,0,a),'Location':lo,'Scale':(3.2,240,3)}).outputs[0],1,2,.5),.665,.72),s.mr(s.noise(at((lo[0]*3.,lo[1]*2.,5)),5.2,3,.55),.53,.62));L=l if L is None else s.m('MAXIMUM',L,l)
        bt=s.mr(ad(M_(s.noise(at((2,7,3)),8.5,4,.6),.7),M_(n2,.3)),.51,.62);S_=M_(M_(ad(M_(L,.75),M_(bt,.30)),top),scuff);col=s.mix(S_,col,srgb(palec));r=ad(r,M_(S_,.14))
    if scr:      # fine crossing scratches on any face: label plates, fuse covers
        L=s.m('MAXIMUM',*[M_(s.mr(s.noise(s.n('Mapping',i={0:co,'Rotation':q,'Scale':(260,7,9)}).outputs[0],1,2,.5),.66,.71),s.mr(s.noise(at((q[0]*9,2,q[2]*7)),21,3,.55),.50,.60)) for q in((.5,.35,.9),(-.7,.2,-.5))]);col=s.mix(M_(L,scr),col,srgb(palec));r=ad(r,M_(L,scr*.25))
    if speck: q=M_(M_(s.mr(s.noise(at((3,5,1)),430,2,.5),.675,.72),s.mr(ad(M_(n1,.5),M_(n2,.5)),.42,.60,.25,1)),speck);col=s.mix(q,col,srgb(barec));r=ad(r,M_(q,.15))      # tiny pale nicks all over
    pt=None
    if pit: pt=M_(s.m('MAXIMUM',M_(s.mr(s.noise(at((6,2,4)),430,3,.6),.53,.64),s.mr(ad(M_(n1,.45),M_(n2,.55)),.42,.60,.20,1)),M_(s.mr(s.noise(at((1,6,4)),150,4,.65),.635,.69),.8)),pit);col=s.mix(pt,col,srgb(greasec));r=ad(r,M_(pt,.25));me=M_(me,s.m('SUBTRACT',1,M_(pt,.8)))      # dirt in the pores of a sand casting
    if shine: h=M_(M_(e12,s.mr(n1,.30,.60,.35,1)),shine);col=s.mix(M_(h,.30),col,srgb(barec));r=sb(r,M_(h,.12));me=s.m('MAXIMUM',me,M_(h,.25))
    r=s.m('MINIMUM',s.m('MAXIMUM',r,.10),.95);me=s.m('MAXIMUM',me,M_(ch,.85),clamp=True)
    bump=b.inputs['Normal'].links[0].from_node;H=bump.inputs['Height'].links[0].from_socket
    if peel: H=ad(H,M_(s.mr(n1,.35,.62,.45,1.2),ad(ad(M_(s.noise(at((7,7,2)),135,2,.5),.00042*peel),M_(s.noise(at((4,9,7)),215,2,.5),.00026*peel)),ad(M_(s.noise(at((1,4,2)),52,2,.5),.00050*peel),M_(s.noise(s.n('Mapping',i={0:co,'Rotation':(.25,.1,.2),'Scale':(10,10,210)}).outputs[0],1,2,.5),.00013*max(peel,.7)*brush)))))
    H=ad(H,M_(pt,-.0003)) if pit else H;K=t.links.new;K(ad(H,M_(ch,-.00022)),bump.inputs['Height']);K(col,b.inputs['Base Color']);K(r,b.inputs['Roughness'])
    if me is not None: K(me,b.inputs['Metallic'])
    SOCK[name]=(s,col,r,me,out)
CHIPS=[((.735,.55,2.62),(.21,.24,.12),1.0),((.62,.42,2.62),(.10,.10,.10),.8),((.55,2.0,1.79),(.30,.25,.05),.35)]      # fields of small white chips: roof in front of the gunner exactly where 03/06 shows them, a few at the driver's hatch
def ivory(name='ivory',base=('c6cdae','bbc2a3')):
    """interior enamel of 131 (03/01 03/05 03/06 03/08 03/17): wet-looking gloss paint laid on thick with a brush over hand-ground steel, so highlights break up into grains and strokes; uneven tone, greasy grey rubs
    where hands go, thin brown runs under bolts, small white chips on the roof over the gunner, dark nicks, bare metal only on edges that boots and hands touch."""
    import spec as S
    m=bpy.data.materials.new(name);s=N(m);out=s.n('OutputMaterial');b=s.n('BsdfPrincipled');K=s.t.links.new;K(b.outputs[0],out.inputs[0]);M_=lambda a,b_: s.m('MULTIPLY',a,b_);ad=lambda a,b_: s.m('ADD',a,b_);mx=lambda a,b_: s.m('MAXIMUM',a,b_)
    geo=s.n('NewGeometry').outputs['Normal'];co=s.n('TexCoord').outputs['Object'];X,Y,Z=s.n('SeparateXYZ',i={0:co}).outputs[:3];nz=s.n('SeparateXYZ',i={0:geo}).outputs[2];flat_=s.mr(s.m('ABSOLUTE',nz),.45,.85)
    bev=s.n('Bevel',samples=4,i={'Radius':.004}).outputs[0];dot=s.n('VectorMath',operation='DOT_PRODUCT',i={0:bev,1:geo}).outputs['Value'];bz=s.n('SeparateXYZ',i={0:bev}).outputs[2]
    ao=s.n('AmbientOcclusion',samples=6,i={'Distance':.06}).outputs['AO'];aos=s.n('AmbientOcclusion',samples=6,i={'Distance':.014}).outputs['AO']
    up=s.n('AmbientOcclusion',samples=8,i={'Distance':.065,'Normal':s.n('VectorMath',operation='NORMALIZE',i={0:s.n('VectorMath',operation='ADD',i={0:geo,1:(0,0,.9)}).outputs[0]}).outputs[0]}).outputs['AO']      # looks up: dark just below a bolt or a ledge
    edge=M_(s.mr(s.m('SUBTRACT',1,dot),.004,.10),s.mr(aos,.80,.97));sc=lambda v,rot=(0,0,0): s.n('Mapping',i={0:co,'Scale':v,'Rotation':rot}).outputs[0];at=lambda k: s.n('Mapping',i={0:co,'Location':k}).outputs[0]
    big=s.noise(co,2.3,4);mid=s.noise(co,11,5,.55);fin=s.noise(co,60,4,.55);n4=s.noise(at((4,2,9)),34,4,.65)
    # brush: strokes 10 to 25 cm long that change direction from field to field; level on walls, lengthways and across under the roof
    fld=s.mr(s.noise(at((3,3,5)),3.1,1,.4),.47,.53);wl=s.m('SUBTRACT',1,flat_)
    a1=s.noise(sc((6,6,215),(.10,.06,0)),1,3,.6);a2=s.noise(sc((230,6,6),(0,.05,.18)),1,3,.6);a3=s.noise(sc((6,215,6),(.08,0,.12)),1,3,.6);a4=s.noise(sc((150,150,5),(.05,.04,0)),1,3,.6)
    br=ad(M_(ad(M_(a1,fld),M_(a4,s.m('SUBTRACT',1,fld))),wl),M_(ad(M_(a2,fld),M_(a3,s.m('SUBTRACT',1,fld))),flat_))
    lay=ad(M_(s.noise(sc((3.2,3.2,17),(.1,.05,.1)),1,4,.6),.5),M_(big,.5))                                             # thick and thin passes of the brush, a hand wide
    col=s.mix(s.mr(lay,.38,.62),srgb(base[1]),srgb(base[0]));v=s.mr(ad(M_(lay,.55),M_(mid,.45)),.36,.64,.90,1.05);col=s.mix(1.0,col,s.n('CombineColor',i={0:v,1:v,2:v}).outputs[0],'MULTIPLY')
    col=s.mix(M_(s.mr(br,.50,.72),.13),col,srgb('a39c78'));col=s.mix(M_(s.mr(mid,.46,.72),.13),col,srgb('a89f7c'))
    # hands, heads, shoulders: grey greasy smears round hatches, ports, handles and seats
    TF=S.TURRET_F;tz=S.TURRET_ROOF_Z-.815
    P=[(S.CUPOLA_X,TF+S.CUPOLA_V,2.62,.62),(S.LOADER_HATCH[0],TF+S.LOADER_HATCH[1],2.62,.48),(-.80,-.52,2.30,.40),(.80,-.52,2.23,.30),(1.00,TF+.592,2.30,.30),(-1.02,TF+.458,2.30,.30),(.62,TF+.62,2.30,.34),(S.HATCH_X,S.HATCH_F,1.79,.46),(-S.HATCH_X,S.HATCH_F,1.79,.46),(.42,2.38,1.60,.38),(S.MG_BALL_X,2.36,1.60,.34),(1.0,1.75,1.45,.42),(-1.0,1.75,1.45,.42),(.95,-.15,2.0,.34),(-.95,.25,2.0,.40),(-.35,.75,2.15,.30)]
    H=None
    for x,F,z,R in P: q=s.mr(s.n('VectorMath',operation='DISTANCE',i={0:co,1:(x,-F,z)}).outputs['Value'],R*.45,R,1,0);H=q if H is None else mx(H,q)
    smear=s.noise(s.n('Mapping',i={0:co,'Rotation':(.5,.35,.6),'Scale':(38,8,13)}).outputs[0],1,5,.65);rub=M_(s.mr(ad(M_(smear,.6),M_(mid,.4)),.47,.64),ad(M_(H,.95),M_(s.mr(s.noise(co,4.1,3),.52,.62),.32)));col=s.mix(M_(rub,.34),col,srgb('6f6b57'))
    prt=M_(M_(s.mr(ad(M_(edge,.16),n4),.54,.66),s.mr(ao,.45,.85,1.0,.55)),H);col=s.mix(M_(prt,.24),col,srgb('5a5444'))      # darker finger dirt, thicker close to the part that is grabbed
    dr=M_(s.mr(ao,.30,.92,1,0),s.mr(mid,.25,.65,.4,1));seam=M_(s.mr(aos,.45,.88,1,0),s.mr(n4,.38,.62,.15,1));col=s.mix(M_(dr,.33),col,srgb('75684a'));col=s.mix(M_(seam,.38),col,srgb('4f432e'))
    # rust and oil: thin brown runs that start under a bolt or a ledge and thin out downwards
    wall=s.mr(s.m('ABSOLUTE',nz),.35,.75,1,0);stre=s.noise(sc((70,70,2.0)),1,3,.5);some=s.mr(s.noise(at((6,1,3)),5.5,3),.54,.64,.04,1)
    run=M_(M_(M_(s.mr(up,.40,.80,1,0),s.mr(stre,.54,.64)),wall),some);low=M_(M_(s.mr(s.m('SUBTRACT',nz,bz),.02,.25),wall),s.mr(s.noise(co,24,4,.6),.50,.66));lng=M_(M_(s.mr(s.noise(sc((58,58,1.1)),1,3,.5),.63,.70),s.mr(s.noise(at((9,4,2)),2.1,2),.54,.62)),wall)
    rn=mx(M_(run,.56),mx(M_(low,.55),M_(lng,.26)));col=s.mix(rn,col,srgb('74562f'))
    kick=M_(s.mr(Z,1.05,1.55,1,0),s.mr(ad(M_(n4,.5),M_(mid,.5)),.44,.60));col=s.mix(M_(kick,.22),col,srgb('6d6450'))      # boots and boxes low down
    # bare spots: upper edges below the waist, throats of cupola and loader's hatch
    d2=lambda x,v,r: M_(s.mr(s.m('SQRT',ad(s.m('POWER',s.m('SUBTRACT',X,x),2),s.m('POWER',ad(Y,TF+v),2))),r,r+.06,1,0),s.mr(Z,2.58,2.62))
    tch=mx(M_(s.mr(bz,.25,.6),s.mr(Z,1.25,1.45,1,0)),mx(d2(S.CUPOLA_X,S.CUPOLA_V,.38),d2(S.LOADER_HATCH[0],S.LOADER_HATCH[1],.34)));tch=s.m('ADD',.16,M_(tch,.84),clamp=True)
    brk=ad(M_(fin,.55),M_(mid,.45));A=M_(M_(edge,mx(tch,M_(H,.7))),s.mr(brk,.52,.60))
    # small chips: white ones in fields, a few dark nicks where things bump
    C=None
    for (x,F,z),(a,q,c),w in CHIPS:
        d=s.n('VectorMath',operation='LENGTH',i={0:s.n('VectorMath',operation='DIVIDE',i={0:s.n('VectorMath',operation='SUBTRACT',i={0:co,1:(x,-F,z)}).outputs[0],1:(a,q,c)}).outputs[0]}).outputs['Value'];k=M_(s.mr(d,.35,1.0,1,0),w);C=k if C is None else mx(C,k)
    sp=s.noise(at((2,5,7)),92,2,.5);wh=s.mr(ad(sp,ad(M_(C,.105),M_(s.m('SUBTRACT',mid,.5),.16))),.772,.786);nick=M_(s.mr(ad(s.noise(at((8,3,1)),74,2,.55),ad(M_(H,.022),M_(s.m('SUBTRACT',big,.5),.10))),.765,.783),s.mr(ao,.6,.9))
    A=mx(A,M_(nick,.9));core=s.mr(A,.50,.75);col=s.mix(M_(edge,.12),col,srgb('a79c78'));col=s.mix(A,col,srgb('6e4433'));col=s.mix(M_(core,.85),col,srgb('4d4843'));col=s.mix(wh,col,srgb('f6f4ea'))
    du=M_(s.mr(nz,.45,.98),s.mr(ad(M_(mid,.5),M_(big,.5)),.35,.62,.06,.20));col=s.mix(du,col,srgb('a39878'))
    r=ad(s.mr(ad(M_(lay,.6),M_(mid,.4)),.38,.62,.15,.25),ad(ad(M_(du,.45),M_(dr,.14)),ad(M_(rub,.17),ad(M_(prt,.12),M_(rn,.18)))));r=s.m('ADD',r,ad(M_(s.m('SUBTRACT',br,.5),.08),ad(M_(wh,.25),M_(A,.15))),clamp=True);me=M_(core,.80)
    # relief: ground plate under thick paint: grains of 5 to 9 mm, sags of 2 cm, brush hairs; fields of it, never even
    z1=s.mr(ad(M_(lay,.5),M_(s.noise(at((1,1,1)),4.4,3),.5)),.40,.60,.45,1.25);sp_=ad(M_(s.noise(at((2,2,2)),118,2,.5),.00050),ad(M_(s.noise(at((9,2,6)),205,2,.5),.00056),ad(M_(s.noise(at((3,8,2)),46,2,.5),.00060),M_(br,.00016))))
    h=ad(M_(mid,.00055),ad(M_(sp_,z1),ad(M_(A,-.00022),M_(wh,-.00016))))
    K(col,b.inputs['Base Color']);K(r,b.inputs['Roughness']);K(me,b.inputs['Metallic']);K(s.n('Bump',i={'Height':h,'Distance':1.0,'Strength':1.0,'Normal':bev}).outputs[0],b.inputs['Normal']);SOCK[name]=(s,col,r,me,out);return m
def sandskin(name='cast'):
    """finer relief for the exterior castings: a sand skin of 2 to 4 mm grain, very low waves, single pores, a few long grinding marks (01/10, 01/12).  Colour, roughness and metal stay untouched."""
    s,*_=SOCK[name];t=s.t;bump=next(n for n in t.nodes if n.type=='BUMP');co=next(n for n in t.nodes if n.type=='TEX_COORD').outputs['Object'];M_=lambda a,b_: s.m('MULTIPLY',a,b_)
    old=bump.inputs['Height'].links[0].from_socket.node;chips=next(l.from_socket for n in t.nodes if n.type=='MATH' and n.operation=='MULTIPLY' and abs(n.inputs[1].default_value+.00035)<1e-7 for l in n.inputs[0].links)
    line=lambda rot,k,at: M_(s.mr(s.noise(s.n('Mapping',i={0:co,'Rotation':rot,'Scale':k}).outputs[0],1,2,.5),.69,.77),s.mr(s.noise(s.n('Mapping',i={0:co,'Location':at}).outputs[0],3.0,2),.54,.62))
    gd=s.m('MAXIMUM',line((0,.35,0),(5,5,210),(3,1,2)),line((0,-.9,.1),(4,4,170),(7,5,1)));pore=s.mr(s.noise(co,95,3,.55),.24,.32,1,0)
    zone=s.mr(s.noise(co,5.5,3),.38,.60,.40,1)      # rougher and smoother fields of the casting
    h=s.m('ADD',M_(s.noise(co,9,3,.5),.00045),s.m('ADD',M_(M_(s.noise(co,120,4,.62),zone),.00036),s.m('ADD',M_(M_(s.noise(co,360,3,.65),zone),.00026),s.m('ADD',M_(pore,-.00035),s.m('ADD',M_(gd,-.00016),M_(chips,-.00035))))))
    t.links.new(h,bump.inputs['Height'])
def make():
    import camo;mats.CAMO=(1.45,.64);mats.SPOTS=.640;mats.FIELD=camo.field;mats.PAINT=(camo.SAND,camo.OLIVE,'9a8358','75603c')      # real pattern and measured paints
    try: import turret_paint as T;mats.NUM=T.NUM;mats.SCARS=T.SCARS      # number and shot scars, placed by the turret module
    except ImportError: pass
    M=Paints(mats.make());sandskin('cast');c=lambda n,*a,**k: M.__setitem__(n,coat(n,*a,**k))
    # ---- outside
    c('sheet',camo.SAND,camo.OLIVE,camo=.64,cast=.02,wear=1.35,spot=.6,dust=.5)                     # fenders, bins, guards: thin sheet, more knocks
    c('track','5b5048','6d5a48',cast=.8,wear=1.5,primer='7a5f49',bare='8d8983',dust=.55,dustc='8f7d66',rough=(.6,.8),metal=.35,spot=.5)
    c('trackspare','43474d','4d5054',cast=.8,wear=1.1,primer='4a4038',bare='77736e',dust=.35,rough=(.5,.68),metal=.25)
    c('rope','5a4f42','453c33',cast=0,wear=1.2,primer='6a4a37',bare='7d7870',dust=.3,rough=(.55,.7),metal=.4)
    c('wood','8a6a45','74563a',cast=0,wear=.4,primer='a5845c',bare='b39468',rough=(.6,.78),grain=1.6)
    c('toolsteel','4b4a48','3b3835',cast=.1,wear=1.4,primer='6a4a37',bare='85817b',rough=(.4,.6),metal=.45)
    c('exhaust','6a4a38','8a6a50',cast=.25,wear=1.2,primer='3a2c25',bare='544a44',dust=.25,rough=(.72,.9),spot=1.2)
    # ---- inside
    M['ivory']=ivory()
    c('grey','56636d','4d5962',cast=.05,wear=1.0,primer='7c4636',dust=.18,dustc='8c8577',dirt=.55,dirtc='2b2a28',rough=(.34,.5),spot=.2)
    c('tread','4a555d','404a51',cast=.05,wear=1.8,primer='4a4a4a',bare='8f8f8c',dust=.35,dustc='7f7768',dirt=.7,dirtc='26241f',rough=(.36,.55),spot=.9)
    c('red','7a3a2e','6c3228',cast=.1,wear=.6,primer='4a3a34',dust=.15,dirt=.5,dirtc='2c1c17',rough=(.5,.65))
    c('black','232427','2b2c2f',cast=.08,wear=1.1,primer='3a3835',bare='77746f',dust=.18,dustc='6f695e',dirt=.3,dirtc='141210',rough=(.36,.5),spot=.1)
    c('blackgloss','141416','19191c',cast=0,wear=.7,primer='2a2a2a',bare='77746f',dust=.12,dirt=.2,dirtc='0c0b0a',rough=(.18,.28),grain=.4)
    c('leather','222720','2a3027',cast=.12,wear=.5,primer='4a4136',bare='5c5142',dust=.15,dustc='6a6252',dirt=.4,dirtc='12110e',rough=(.36,.52))
    c('canvas','34352f','3f3f36',cast=.15,wear=.3,primer='55523f',bare='6b6751',dust=.25,dirt=.4,rough=(.78,.92),grain=1.6)
    c('bakelite','4a1f1c','561f1d',cast=0,wear=.4,primer='6a3a32',bare='7a5a4a',dust=.12,dirt=.35,dirtc='1c0d0b',rough=(.22,.36),grain=.5)
    c('brass','9a7b3e','86692f',cast=0,wear=.4,primer='7a5f30',bare='c8a85e',dust=.1,dirt=.55,dirtc='3a2d17',rough=(.26,.42),metal=.95)
    c('alu','b5b6b4','a5a7a6',cast=.1,wear=.4,primer='8f908e',bare='d0d0ce',dust=.08,dirt=.45,dirtc='4a4740',rough=(.28,.42),metal=.9)
    c('bare','8b8a87','7a7875',cast=.05,wear=.6,primer='6a5a4c',bare='b5b3af',dust=.08,dirt=.5,dirtc='2e2822',rough=(.22,.36),metal=.95)
    c('hose','2a2a2b','333334',cast=.02,wear=.2,primer='3a3a3a',bare='444444',dust=.3,dirt=.3,rough=(.6,.75))
    c('wire','1d1d1f','242426',cast=0,wear=.2,primer='303030',bare='3a3a3a',dust=.25,dirt=.3,rough=(.45,.6))
    c('yellowcable','d9bf22','c9ab1f',cast=0,wear=.2,primer='8a6f1f',bare='8a6f1f',dust=.12,dirt=.45,dirtc='4a3a14',rough=(.4,.55))
    c('paper','ddd3b4','d0c4a0',cast=0,wear=.2,primer='b7a884',bare='a8986f',dust=.05,dirt=.4,dirtc='8a7750',rough=(.75,.88))
    c('varnish','5a3a24','4a2f1d',cast=0,wear=.4,primer='7a5a3c',bare='8f6f4c',dust=.1,dirt=.4,dirtc='1c120b',rough=(.3,.42),grain=1.2)
    c('white','e3e0d3','d8d4c4',cast=0,wear=.5,primer='a5a090',bare='8f8b80',dust=.05,dirt=.35,dirtc='6a6250',rough=(.35,.5))
    c('goldbrown','8f6a2c','7d5b24',cast=0,wear=.5,primer='5f4520',bare='a08a5a',dust=.1,dirt=.4,rough=(.3,.45))
    c('engine','59636a','4f585f',cast=.45,wear=.8,primer='4a4a4a',bare='8a8a88',dust=.25,dustc='6f675a',dirt=.75,dirtc='201c17',rough=(.38,.58),oil=.55)
    c('enginedark','2a2c2e','333638',cast=.4,wear=.7,primer='3a3633',bare='77746f',dust=.25,dirt=.6,dirtc='14110d',rough=(.42,.6),oil=.45)
    c('filter','3c4246','464c50',cast=.02,wear=.9,primer='3a3a3a',bare='8a8a88',dust=.35,dirt=.5,rough=(.34,.5))
    c('copper','a5663f','8a5233',cast=0,wear=.3,primer='6a4a37',bare='c98a5e',dust=.1,dirt=.55,dirtc='33211a',rough=(.3,.46),metal=.9)
    c('radiator','2c2a28','3a332c',cast=.1,wear=.8,primer='5a4a3a',bare='7a6a4a',dust=.5,dirt=.6,rough=(.55,.75))
    # ---- hand-worn twins for the crew's rooms, see Paints
    c('toolsteel_in','4b4a48','3b3835',cast=.1,wear=1.4,primer='6a4a37',bare='85817b',rough=(.4,.6),metal=.45)
    c('red_in','7a3a2e','6c3228',cast=.1,wear=.6,primer='4a3a34',dust=.15,dirt=.5,dirtc='2c1c17',rough=(.5,.65))
    c('black_in','232427','2b2c2f',cast=.08,wear=1.1,primer='3a3835',bare='77746f',dust=.18,dustc='6f695e',dirt=.3,dirtc='141210',rough=(.36,.5),spot=.1)
    c('bare_in','8b8a87','7a7875',cast=.05,wear=.6,primer='6a5a4c',bare='b5b3af',dust=.08,dirt=.5,dirtc='2e2822',rough=(.22,.36),metal=.95)
    c('white_in','e3e0d3','d8d4c4',cast=0,wear=.5,primer='a5a090',bare='8f8b80',dust=.05,dirt=.35,dirtc='6a6250',rough=(.35,.5))
    c('inkred','a13a33','b04f46',cast=0,wear=.9,primer=camo.SAND,bare=camo.SAND,dust=.15,dirt=.35,rough=(.45,.6),spot=.9)      # stencilled numbers: faded, sand paint showing through
    for n,h,r in(('ink','17171a',.6),('inkwhite','e6e3d8',.55),('dial','0e0e10',.3),('redknob','a81f16',.25),('glass','0b1412',.05),('lamp','fff3d6',.3)): M[n]=flat(n,h,r)
    return M
