"""Materials of the T-34-85.  make() -> dict name -> material;  flat(name,hex,rough,metal) = plain colour.  NAMES stay the same for everybody.
Paint: the green of No. 340 measured on the photos (SPEC.md, 'Colour'). STATE switches the whole tank:
  'used'  = the present green coat (photos 08, 12: R:G:B = .70:1:.67) with the wear of a tank that drives: the default; fits the markings of the present state (plain 340, star, red hub plugs)
  'fresh' = the same coat as the museum left it, glossy, hardly chipped      'old' = the earlier, faded grey-green coat of photos 05, 06, 09, 11
Every shader registers (tree, colour, roughness, metal, output) in SOCK for a baker, like the Tiger's mats.py. All patterns use object coordinates in metres, so nothing needs UVs.
pv.py --clay never sees these nodes; without --full it cuts samples and noise detail."""
import bpy
STATE='used'
GREEN=dict(used=dict(base='465848',fade='5b6f5c',deep='2f3e31',gloss=.14,chips=.8,dust=.24,runs=.22,rust=.12),fresh=dict(base='475745',fade='526350',deep='34432f',gloss=.22,chips=.3,dust=.10),old=dict(base='4b5140',fade='666a5c',deep='363b2f',gloss=.0,chips=1.0,dust=.42))
# name: (hex, roughness, metal) - the plain values; kept as the fallback and as the average colour of the shader
NAMES=dict(green=('465848',.52,0),greencast=('465848',.56,0),greenforge=('465848',.55,0),greenworn=('505d4a',.60,0),gunsteel=('3a3b3a',.42,.8),trackmetal=('3f3933',.55,.85),bare=('8a8782',.38,1),castbare=('6d6863',.6,.9),
 rubber=('1d1c1b',.85,0),black=('151515',.5,0),blackgloss=('0e0e0e',.25,0),glass=('0b1210',.08,0),canvas=('6f6650',.9,0),leather=('3a2618',.6,0),wood=('66503a',.7,0),
 white_in=('c9c8bd',.55,0),grey_in=('7d8584',.6,0),greyblue_in=('6d7174',.6,0),primer=('6a3325',.75,0),rust=('5a3322',.85,.2),exhaust=('4b2f22',.8,.4),
 brass=('a8823f',.35,1),copper=('9a5a38',.4,1),alu=('a9abab',.42,1),scaleplate=('b2b4b2',.42,1),dial=('101010',.4,0),dialwhite=('dcd9cc',.5,0),ink=('0c0c0c',.6,0),inkwhite=('e6e3d8',.6,0),inkred=('8a1f16',.6,0),red=('8a1f16',.45,0),fabric=('3c3f33',.95,0),steelin=('5a5c5b',.45,.8),green_in=('5f5a3a',.46,0),leather_seat=('1e1d1d',.46,0))
SOCK={}
EDGE=(1.,4)      # how wide the rounded edges are against 'wide', and how many rays find them: a set may ask for more (bake2.py)
def srgb(h): return tuple(((c/12.92) if c<=.04045 else ((c+.055)/1.055)**2.4) for c in(int(h[i:i+2],16)/255 for i in(0,2,4)))+(1,)
class N:   # short hand for nodes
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
        return s.n('Math',operation=op,use_clamp=clamp,i=i).outputs[0]
    def mul(s,*a):
        r=a[0]
        for b in a[1:]: r=s.m('MULTIPLY',r,b)
        return r
    def add(s,*a):
        r=a[0]
        for b in a[1:]: r=s.m('ADD',r,b)
        return r
    def mr(s,v,a,b,c=0,d=1,smooth=True):
        o=s.n('MapRange',i={'Value':v,'From Min':a,'From Max':b,'To Min':c,'To Max':d});o.interpolation_type='SMOOTHSTEP' if smooth else 'LINEAR';o.clamp=True;return o.outputs[0]
    def mix(s,f,a,b,mode='MIX'): return s.n('Mix',data_type='RGBA',blend_type=mode,i={0:f,6:a,7:b}).outputs[2]
    def noise(s,co,scale,det=4,rough=.55,dist=0): return s.n('TexNoise',i={'Vector':co,'Scale':scale,'Detail':det,'Roughness':rough,'Distortion':dist}).outputs[0]
    def scaled(s,co,x,y,z,rot=(0,0,0)): return s.n('Mapping',i={0:co,'Rotation':rot,'Scale':(x,y,z)}).outputs[0]
def flat(name,h,rough=.6,metal=0):
    m=bpy.data.materials.get(name)
    if m: return m
    m=bpy.data.materials.new(name);s=N(m);out=s.n('OutputMaterial');b=s.n('BsdfPrincipled',i={'Roughness':rough,'Metallic':metal});c=s.n('RGB');c.outputs[0].default_value=srgb(h);s.t.links.new(c.outputs[0],b.inputs['Base Color']);s.t.links.new(b.outputs[0],out.inputs[0])
    SOCK[name]=(s,c.outputs[0],rough,metal,out);return m
def surf(name,base,fade=None,deep=None,cast=0.,rough=(.5,.66),metal=0.,chips=0.,chipc='6a3325',bare='6b6762',spots=0.,dust=0.,dustc='948a74',dirt=.5,dirtc='332b20',runs=0.,runc='4b3a28',rustruns=0.,mud=0.,mudc='7d7059',scratch=0.,rub=0.,rubc='a09c95',oil=0.,grain=1.,brushed=0.,wide=.007,skin=0.):
    """chips: paint gone on edges and in spots, primer rim round bare steel | dust: on faces that look up | dirt: in corners (AO) | runs: rain streaks on steep faces, rustruns: rusty ones
    skin: the wrinkled skin of a casting from a coarse sand mould, folds 20-40 mm long, 2-3 mm wide, about 1 mm high [M photos 08, 12]
    mud: dried dust that gets thicker towards the ground (parts modelled at the origin, wheels and links, take it all over) | rub: edges polished by hands and boots | oil: dark wet patches"""
    m=bpy.data.materials.new(name);s=N(m);out=s.n('OutputMaterial');b=s.n('BsdfPrincipled');L=s.t.links.new;L(b.outputs[0],out.inputs[0])
    geo=s.n('NewGeometry');co=s.n('TexCoord').outputs['Object'];nz=s.n('SeparateXYZ',i={0:geo.outputs['Normal']}).outputs[2];z=s.n('SeparateXYZ',i={0:co}).outputs[2]
    bev=s.n('Bevel',samples=EDGE[1],i={'Radius':wide*EDGE[0]});dot=s.n('VectorMath',operation='DOT_PRODUCT',i={0:bev.outputs[0],1:geo.outputs['Normal']}).outputs['Value']
    ao=s.n('AmbientOcclusion',samples=6,i={'Distance':.06}).outputs['AO'];aos=s.n('AmbientOcclusion',samples=4,i={'Distance':.014}).outputs['AO']
    edge=s.mul(s.mr(s.m('SUBTRACT',1,dot),.0008,.016),s.mr(aos,.72,.95))        # convex edges only
    big=s.noise(co,1.9,5);mid=s.noise(co,11,6,.6);fin=s.noise(co,75,6,.65);gr=s.noise(co,420,3,.7);blot=s.add(s.mul(mid,.5),s.mul(big,.5))
    steep=s.mr(s.m('ABSOLUTE',nz),.35,.85,1,0);up=s.mr(nz,.40,.98);col=srgb(base)
    # ---- the coat itself: bleached above and in clouds, deeper green in sheltered places
    if fade: col=s.mix(s.m('MULTIPLY',s.mr(big,.36,.70),s.mr(nz,-.2,.9,.35,.75)),col,srgb(fade))
    if deep: col=s.mix(s.mul(s.mr(ao,.45,.95,1,0),.55),col,srgb(deep));col=s.mix(s.mul(s.mr(mid,.52,.78),.30),col,srgb(deep))
    A=0.
    if chips:
        brk=s.add(s.mul(fin,.6),s.mul(mid,.4));A=s.mul(edge,s.mr(brk,.560-.07*chips,.590-.07*chips),min(1,.60+.4*chips))
        if spots: A=s.m('MAXIMUM',A,s.mul(s.mr(s.add(s.mul(s.noise(co,34,5,.7),.7),s.mul(big,.3)),.655-.05*spots,.675-.05*spots),.9))
        if scratch:
            sc=s.noise(s.scaled(co,150,9,5,(.35,.2,.7)),1,3,.6,.25);A=s.m('MAXIMUM',A,s.mul(s.mr(sc,.655,.69),s.mr(mid,.48,.60),scratch))
        pale=s.mul(edge,.16);col=s.mix(pale,col,srgb(fade or rubc))
        core=s.mr(A,.40,.70);col=s.mix(A,col,srgb(chipc));col=s.mix(s.mul(core,.85),col,srgb(bare))
    if rub: rb=s.mul(edge,s.mr(blot,.32,.60,.35,1),rub);col=s.mix(rb,col,srgb(rubc))
    # ---- what weather and use laid on it
    dr=s.mul(s.mr(ao,.30,.92,1,0),s.mr(mid,.25,.65,.4,1),dirt);col=s.mix(dr,col,srgb(dirtc))
    col=s.mix(s.mul(s.mr(s.noise(co,4.3,6,.62,.4),.50,.72),dirt*.42),col,srgb(dirtc))      # uneven film of old oil and soot
    st=s.noise(s.scaled(co,13,13,.8),3,5,.6)
    if runs:
        col=s.mix(s.mul(s.mr(st,.50,.68),steep,runs),col,srgb(runc));col=s.mix(s.mul(s.mr(st,.32,.47,1,0),steep,runs*.40),col,srgb(dustc))
    if rustruns: col=s.mix(s.mul(s.mr(s.noise(s.scaled(co,30,30,1.2),2,4,.6),.58,.68),steep,s.mr(big,.44,.58),rustruns),col,srgb('6b3d20'))
    du=0.
    if dust: du=s.mul(up,s.mr(blot,.34,.62,dust*.35,dust))
    if mud: mu=s.mul(s.mr(z,.45,1.15,1,.0),s.mr(s.add(s.mul(fin,.35),s.mul(mid,.4),s.mul(big,.25)),.40,.60,.25,1),mud);du=s.m('MAXIMUM',du,mu)
    if dust or mud: col=s.mix(du,col,srgb(mudc if mud>dust else dustc))
    r=s.add(s.mr(mid,.3,.7,*rough),s.mul(du,.22),s.mul(dr,.12),s.mul(s.mr(st,.5,.75),.05 if runs else 0.))
    if oil: k=s.mul(s.mr(blot,.53,.63),oil,s.mr(ao,.5,1,1,.35));col=s.mix(k,col,srgb('17130e'));r=s.m('SUBTRACT',r,s.mul(k,.30))
    if chips: r=s.m('SUBTRACT',r,s.mul(core,.12))
    r=s.m('MAXIMUM',r,.05,clamp=True)
    me=metal
    if chips: me=s.m('MAXIMUM',s.mul(core,.60),metal)
    if metal: me=s.m('MULTIPLY',me,s.m('SUBTRACT',1,s.mul(s.m('MAXIMUM',du,dr),.85)),clamp=True)
    # ---- relief: rolled plate nearly flat with mill scale and brush marks, castings lumpy, pitted, with sand grains
    pits=s.mr(s.noise(co,95,4,.6),.30,.42,-1,0)
    h=s.add(s.mul(mid,.0017*cast+.00022),s.mul(fin,.0010*cast+.00012),s.mul(pits,.0007*cast+.00008),s.mul(gr,.00004*grain),s.mul(s.noise(s.scaled(co,260,60,22,(.2,.5,.1)),1,3,.6),.00012*grain),s.mul(s.noise(s.scaled(co,700,14,700,(.1,.2,.4)),1,2,.6),.00010*brushed),s.mul(A,-.0003))
    if skin:
        wa=s.n('TexNoise',i={'Vector':co,'Scale':22,'Detail':3,'Roughness':.6}).outputs[1]
        wc=s.n('VectorMath',operation='MULTIPLY_ADD',i={0:wa,1:(.030,.030,.030),2:co}).outputs[0]
        f1=s.noise(s.scaled(wc,.62,.62,1.35,(.12,.1,.3)),43,3,.5);f2=s.noise(s.scaled(wc,.8,.8,1.1,(.5,.35,.2)),55,3,.5);lump=s.noise(s.scaled(co,.8,.8,1.2),30,4,.6)
        fold=lambda f,w:s.mr(s.m('ABSOLUTE',s.m('SUBTRACT',f,.5)),0,w,1,0)
        h=s.add(h,s.mul(lump,.0036*skin),s.mul(fold(f1,.050),s.mr(s.noise(co,16,3,.6),.36,.56,.15,1),-.00085*skin),s.mul(fold(f2,.034),s.mr(s.noise(co,13,3,.6),.42,.60),-.0006*skin))
    bump=s.n('Bump',i={'Height':h,'Distance':1.0,'Strength':1.0,'Normal':bev.outputs[0]})
    if isinstance(col,bpy.types.NodeSocket): L(col,b.inputs['Base Color'])
    else: b.inputs['Base Color'].default_value=col
    L(r,b.inputs['Roughness']);L(bump.outputs[0],b.inputs['Normal'])
    if isinstance(me,bpy.types.NodeSocket): L(me,b.inputs['Metallic'])
    else: b.inputs['Metallic'].default_value=me
    b.inputs['Specular IOR Level'].default_value=.42;SOCK[name]=(s,col,r,me,out);return m
def _table():
    G=GREEN[STATE];g=G['gloss'];c=G['chips'];d=G['dust'];paint=dict(wide=.012,chipc='43291f',bare='3e3934',base=G['base'],fade=G['fade'],deep=G['deep'],runs=G.get('runs',.42),rustruns=G.get('rust',.32)*c,mud=1.1*d,dirt=.5,spots=.22*c,scratch=.35*c)
    ins=dict(chipc='6a3325',bare='77736c',dirtc='1f1b16',dustc='7f7a6c',dust=.14,runs=.10,runc='3a3226',rub=.30,spots=.25,scratch=.5,oil=.30,rough=(.40,.58))
    return dict(
     green=dict(paint,cast=.05,chips=.75*c+.1,dust=d,rough=(.50-g,.66-g)),
     greencast=dict(paint,cast=1.,skin=1.,chips=.65*c+.1,dust=d*.9,rough=(.54-g,.70-g),dirt=.62),
     greenforge=dict(paint,cast=.5,skin=.30,chips=.65*c+.1,dust=d*.9,rough=(.52-g,.68-g)),      # small castings: gun ball, driver's lid, hooks
     greenworn=dict(paint,cast=.12,chips=1.45*c+.2,spots=1.05*c,dust=d,scratch=.9*c,rough=(.52-g,.70-g),rustruns=.45*c),
     primer=dict(base='6a3325',fade='7a4433',chips=.5,chipc='4a2a20',dust=.2,rough=(.66,.82)),
     white_in=dict(ins,base='c4c2b4',fade='d2cfbf',deep='a29c86',chips=.8,rubc='8d8a80'),
     grey_in=dict(ins,base='7a8281',fade='8d9493',deep='5e6564',chips=.7),
     greyblue_in=dict(ins,base='6d7174',fade='82878b',deep='4f5357',chips=.7),
     steelin=dict(base='5a5c5b',fade='6a6b69',deep='3e3e3c',metal=.8,rub=.7,rubc='a3a29e',oil=.45,dirt=.6,rough=(.36,.54),brushed=.6),
     gunsteel=dict(base='373938',fade='454745',metal=.8,rub=.65,rubc='8e8f8d',oil=.35,dirt=.5,rough=(.32,.48),brushed=.8),
     bare=dict(base='8a8782',fade='99958f',deep='6b665f',metal=1.,rub=.4,rubc='c2bfb8',oil=.25,dirt=.55,rough=(.28,.46),brushed=1.),
     castbare=dict(base='69645f',fade='7a746d',deep='4a433c',cast=.8,metal=.9,rub=.6,rubc='a8a49d',oil=.2,dirt=.7,rough=(.46,.66)),
     # manganese-steel links: brown rust skin, dust in the pockets, horns, treads and pins polished
     trackmetal=dict(base='2d2d2f',fade='3a3939',deep='1d1d1f',cast=.7,metal=.75,rub=.95,rubc='8c8a86',dirt=.7,dirtc='2e2a26',mud=.16,mudc='5c554a',dust=.14,rough=(.48,.68),wide=.008),
     rubber=dict(base='201f1e',fade='2f2d2b',deep='151413',cast=.15,rub=.55,rubc='4d4944',dirt=.45,dirtc='5f5748',mud=.30,mudc='6f6654',dust=.25,scratch=.0,rough=(.74,.90),wide=.008),
     exhaust=dict(base='4b2f22',fade='6b412a',deep='241a15',cast=.55,metal=.35,rub=.2,rubc='7c5a44',dirt=.75,dirtc='171310',dust=.15,rough=(.70,.90)),
     rust=dict(base='5a3322',fade='74452b',deep='38211a',cast=.45,metal=.2,rub=.25,rubc='8a6a52',dirt=.6,dust=.25,rough=(.74,.92)),
     brass=dict(base='a1803f',fade='b18f4c',deep='6d5226',metal=1.,rub=.4,rubc='d6b978',dirt=.55,rough=(.26,.44),brushed=.6),
     copper=dict(base='935636',fade='a9653f',deep='5b3625',metal=1.,rub=.4,rubc='cf8f69',dirt=.55,rough=(.30,.48),brushed=.4),
     alu=dict(base='a3a5a5',fade='b2b4b3',deep='7d7f7e',metal=1.,rub=.3,rubc='d0d1d0',oil=.25,dirt=.55,rough=(.34,.52),brushed=.6),
     scaleplate=dict(base='b0b2b0',fade='b2b4b3',deep='7d7f7e',metal=1.,rub=.3,rubc='d0d1d0',oil=.05,dirt=.12,rough=(.34,.52),brushed=.6),
     green_in=dict(base='5f5a3a',fade='716a47',deep='403c26',chips=.55,chipc='6a3325',bare='8a8780',rub=.45,rubc='98958c',spots=.10,scratch=.35,dirt=.45,dirtc='1d1a14',dustc='7f7a6c',dust=.10,oil=.35,cast=.18,rough=(.36,.54)),
     leather_seat=dict(base='1e1d1d',fade='3a3736',deep='121111',cast=.14,rub=.60,rubc='6a6562',dirt=.45,dirtc='4d463a',dust=.16,dustc='7f7768',rough=(.36,.56)),
     black=dict(base='161616',fade='222221',chips=.6,chipc='2f2b27',bare='7a7771',spots=.2,dust=.2,rub=.25,rubc='55524d',rough=(.40,.58)),
     blackgloss=dict(base='0e0e0e',rub=.25,rubc='3c3a37',dust=.12,rough=(.18,.32),grain=.4),
     red=dict(base='86201a',fade='96362b',chips=.7,dust=.12,rough=(.36,.54)),
     canvas=dict(base='6b624c',fade='7f755b',deep='4a4433',cast=.1,dirt=.55,dust=.3,runs=.15,rub=.2,rubc='8f866b',rough=(.84,.96)),
     fabric=dict(base='3a3d31',fade='4a4d3e',deep='272920',dirt=.5,dust=.2,rough=(.88,.97)),
     leather=dict(base='38251a',fade='4f3625',deep='21160f',cast=.12,rub=.75,rubc='7d5a3e',dirt=.5,dust=.12,rough=(.44,.64)),
     wood=dict(base='5f4a35',fade='77614a',deep='3d2e20',rub=.5,rubc='98826a',dirt=.55,dust=.2,oil=.15,rough=(.58,.76),brushed=1.6))
def make():
    T=_table();SOCK.clear();return {n:(surf(n,**T[n]) if n in T else flat(n,*v)) for n,v in NAMES.items()}
