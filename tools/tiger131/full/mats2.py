"""Every material of the tank. make() -> dict name -> material. All of them register in mats.SOCK, which the baker needs.
Exterior: cast rolled dish steel rubber (tuned on the trial piece, do not change) + sheet track trackspare rope wood toolsteel exhaust glass.
Interior: ivory grey tread red black blackgloss leather canvas bakelite brass alu bare hose wire yellowcable paper white ink inkred inkwhite dial redknob
          lamp engine enginedark filter copper radiator goldbrown."""
import mats
from mats import *
def coat(name,base,alt=None,camo=0.0,cast=.1,wear=1.0,primer='6a4a37',bare='58534d',dust=.35,dustc='bfa684',dirt=.6,dirtc='4a3c2a',rough=(.45,.6),streak=.12,spot=0.0,metal=0.0,grain=1.0,oil=0.0):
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
    SOCK[name]=(s,col,r,me,out);return m
def make():
    import camo;mats.CAMO=(1.45,.64);mats.SPOTS=.640;mats.FIELD=camo.field;mats.PAINT=(camo.SAND,camo.OLIVE,'9a8358','75603c')      # real pattern and measured paints
    try: import turret_paint as T;mats.NUM=T.NUM;mats.SCARS=T.SCARS      # number and shot scars, placed by the turret module
    except ImportError: pass
    M=mats.make();c=lambda n,*a,**k: M.__setitem__(n,coat(n,*a,**k))
    # ---- outside
    c('sheet',camo.SAND,camo.OLIVE,camo=.64,cast=.02,wear=1.35,spot=.6,dust=.5)                     # fenders, bins, guards: thin sheet, more knocks
    c('track','5b5048','6d5a48',cast=.8,wear=1.5,primer='7a5f49',bare='8d8983',dust=.55,dustc='8f7d66',rough=(.6,.8),metal=.35,spot=.5)
    c('trackspare','43474d','4d5054',cast=.8,wear=1.1,primer='4a4038',bare='77736e',dust=.35,rough=(.5,.68),metal=.25)
    c('rope','5a4f42','453c33',cast=0,wear=1.2,primer='6a4a37',bare='7d7870',dust=.3,rough=(.55,.7),metal=.4)
    c('wood','8a6a45','74563a',cast=0,wear=.4,primer='a5845c',bare='b39468',rough=(.6,.78),grain=1.6)
    c('toolsteel','4b4a48','3b3835',cast=.1,wear=1.4,primer='6a4a37',bare='85817b',rough=(.4,.6),metal=.45)
    c('exhaust','6a4a38','8a6a50',cast=.25,wear=1.2,primer='3a2c25',bare='544a44',dust=.25,rough=(.72,.9),spot=1.2)
    # ---- inside
    c('ivory','d8d2a8','d2cb9e',cast=.05,wear=.8,primer='7c4636',dust=.08,dustc='b8ad8a',dirt=.45,dirtc='7a6c4a',rough=(.30,.42),streak=.06,spot=.12)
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
    c('inkred','a13a33','b04f46',cast=0,wear=.9,primer=camo.SAND,bare=camo.SAND,dust=.15,dirt=.35,rough=(.45,.6),spot=.9)      # stencilled numbers: faded, sand paint showing through
    for n,h,r in(('ink','17171a',.6),('inkwhite','e6e3d8',.55),('dial','0e0e10',.3),('redknob','a81f16',.25),('glass','0b1412',.05),('lamp','fff3d6',.3)): M[n]=flat(n,h,r)
    return M
