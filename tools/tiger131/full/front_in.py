"""Front crew room of Tiger 131: driver, radio operator, gearbox, steering unit, brakes. Groups front_in, steering_wheel, lever_l, lever_r.
Positions: triangulated between photos 03/01 and 03/02 (cameras in spec/cam_in.json), then checked on 03/03 and 03/04."""
from lib import *
import spec as S
import os,mats2,time
c9,s9=math.cos(math.radians(9)),math.sin(math.radians(9))
fi=lambda z:2.435+(1.797-z)*.1604                       # inner face of the driver plate
flo=lambda F:1.382+(F-2.492)*(1.382-1.312)/1.050         # sponson floor
NIN=V(0,-c9,-s9)                                         # out of the plate, into the tank
def fp(x,z,o=0): return V(x,fi(z),z)+NIN*o               # point o metres inside the driver plate
WC=(.529,2.322,1.3055);WAX=V(.030,-.99925,-.025).normalized()   # steering wheel
LV={'lever_l':(.735,2.205,.640),'lever_r':(.292,2.205,.640)}
PIVOTS={'steering_wheel':(WC,(WAX.x,-WAX.y,WAX.z)),'lever_l':(LV['lever_l'],(1,0,0)),'lever_r':(LV['lever_r'],(1,0,0))}
T=lambda x,F,z:Matrix.Translation(V(x,F,z))
def BX(n,c,s,m,b=.003,R=None,seg=2):
    """box: centre (x,F,z), size (dx,dF,dz)"""
    M_=T(*c);return boxo(n,M_@R if R else M_,s,m,b,seg)
def CY(n,p,q,r,m,seg=24,b=.0015,r2=None):
    """cylinder between two V() points, chamfered ends"""
    p,q=Vector(p),Vector(q);L=(q-p).length;r2=r if r2 is None else r2;b=min(b,L*.3,r*.5,max(r2,1e-4)*.5);return lathe(n,[(0,0),(0,r-b),(b,r),(L-b,r2),(L,r2-b),(L,0)],p,q-p,m,seg,38)
def rr(w,h,r=.01,n=5,cx=0,cz=0):
    P=[]
    for sx,sz,a0 in((1,1,0),(-1,1,90),(-1,-1,180),(1,-1,270)):
        for k in range(n+1): a=math.radians(a0+90*k/n);P.append((cx+sx*(w/2-r)+r*math.cos(a),cz+sz*(h/2-r)+r*math.sin(a)))
    return P
def circ(r,n=32,cx=0,cz=0,a0=0): return [(cx+r*math.cos(a0+2*math.pi*k/n),cz+r*math.sin(a0+2*math.pi*k/n)) for k in range(n)]
def flatmark(o):
    for x in (o if isinstance(o,list) else [o]): x['lo']=0
    return o if isinstance(o,list) else [o]
def dome(n,p,ax,r,m,h=None,seg=24): 
    h=h or r;return lathe(n,[(0,r)]+[(h*math.sin(a),r*math.cos(a)) for a in(.3,.6,.9,1.2,1.45)]+[(h,0)],p,ax,m,seg,180)
def ball(n,p,r,m,seg=28): return lathe(n,[(-r,0)]+[(-r*math.cos(a),r*math.sin(a)) for a in np.linspace(.14,3.0,14)]+[(r,0)],p,V(0,0,1),m,seg,180)
def coil(n,p,q,R,w,turns,m,seg=8,hooks=True):
    """helical spring from p to q"""
    p,q=Vector(p),Vector(q);a=(q-p).normalized();L=(q-p).length;u=a.orthogonal().normalized();v=a.cross(u);N=int(turns*18);P=[]
    for i in range(N+1): t=i/N;f=2*math.pi*turns*t;P.append(p+a*L*t+(u*math.cos(f)+v*math.sin(f))*R)
    if hooks: P=[p-a*.012,p-a*.004+u*R*.5]+P+[q+a*.004+(P[-1]-q)*.5,q+a*.012]
    return tube(n,P,w,m,seg,smooth=False)
def braid(n,pts,r,m,step=.009): return cable(n,pts,r,m,7,.045,step)
def cutc(o,p,ax,r,l=.1,seg=24): boolean(o,CY('c',Vector(p)-Vector(ax).normalized()*l/2,Vector(p)+Vector(ax).normalized()*l/2,r,None,seg,0));return o

def strokes(n,rows,Mx,m,h=.0002,t=.00015,seed=0,fill=.93):
    """engraved small print that cannot be read on the photo: rows (x0,x1,z,height) of fine broken letter strokes, one mesh, texture only"""
    rg=np.random.default_rng(seed);v=[];f=[]
    for x0,x1,z,H in rows:
        x=x0;w=0;W_=int(rg.integers(3,10))
        while x<x1:
            if w>=W_: x+=H*.75;w=0;W_=int(rg.integers(2,11));continue
            for a,b,c,d in ((0,.17,0,1),) + (((.17,.60,.83,1),) if rg.random()<.55 else ()) + (((.17,.55,0,.16),) if rg.random()<.5 else ()) + (((.17,.5,.44,.58),) if rg.random()<.4 else ()) + (((.55,.70,.05,.92),) if rg.random()<.6 else ()):
                if rg.random()>fill: continue
                k=len(v);v+=[Mx@Vector((-(x+a*H),h,z+c*H)),Mx@Vector((-(x+b*H),h,z+c*H)),Mx@Vector((-(x+b*H),h,z+d*H)),Mx@Vector((-(x+a*H),h,z+d*H))];f.append((k+3,k+2,k+1,k))
            x+=H*.92;w+=1
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();o=link(bpy.data.objects.new(n,me),m);nn=(Mx.to_3x3()@Vector((0,1,0))).normalized()
    if me.polygons and me.polygons[0].normal.dot(nn)<0: me.flip_normals()
    o['lo']=0;o['front']=tuple(nn);return o
def ribbon(n,pts,nrm,w,t,m,bev=.0008,step=.006):
    """flat bent strap: path pts, wide side w across, thin side t along nrm"""
    P=smooth_path(pts,step);nrm=Vector(nrm).normalized();bm=bmesh.new();R=[]
    for i,p in enumerate(P):
        d=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();e=nrm.cross(d).normalized();q=d.cross(e).normalized();R.append([bm.verts.new(p+e*a*w/2+q*b*t/2) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))])
    for A,B in zip(R,R[1:]):
        for k in range(4): bm.faces.new((A[k],A[(k+1)%4],B[(k+1)%4],B[k]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(n,bm,m);bevel(o,bev,2,50);sm(o,45);return o

# ================================================================ driver's visor, inside
def glass(M,HF):
    """ageing of the laminated block as in 03/01: olive delaminated rim, flecks along the long edges, pale film over the upper half, a brown line, scratches"""
    rg=np.random.default_rng(21);O=[];a,b=.1083,.0273;edge=[]
    def mesh(n,polys,h,m):
        v=[];f=[]
        for P in polys: k=len(v);v+=[HF@Vector((x,h,z)) for x,z in P];f.append(tuple(range(k,k+len(P))))
        me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update();no=(HF.to_3x3()@Vector((0,1,0)))
        for p in me.polygons:
            if p.normal.dot(no)<0: p.flip()
        o=link(bpy.data.objects.new(n,me),m);o['lo']=0;o['front']=tuple(no);O.append(o)
    nz=lambda t,s: noise.noise(Vector((t*.9,s,3.)))
    def strip(z0,z1,j,s,x0=-a,x1=a,n=140): X=np.linspace(x0,x1,n);return [[(X[i],z0),(X[i+1],z0),(X[i+1],z1+j*nz(X[i+1]*170,s)+j*.5*nz(X[i+1]*600,s)),(X[i],z1+j*nz(X[i]*170,s)+j*.5*nz(X[i]*600,s))] for i in range(n-1)]
    mesh('gl_film',strip(b*.98,.0035,.0012,1.),.03655,M['fi_film1']);mesh('gl_film2',strip(.0035,-.0025,.0008,2.),.03655,M['fi_film2']);mesh('gl_film3',strip(-b*.98,-b*.55,.0008,5.),.03655,M['fi_film3'])
    mesh('gl_rim',strip(b,b-.0042,.0022,7.)+strip(-b,-b+.0036,.0020,9.),.0367,M['fi_olive'])
    Z=np.linspace(-b,b,50)
    for s,w in((1,.0075),(-1,.0060)): mesh('gl_side',[[(s*a,Z[i]),(s*a,Z[i+1]),(s*(a-w-.0025*nz(Z[i+1]*300,s)),Z[i+1]),(s*(a-w-.0025*nz(Z[i]*300,s)),Z[i])] for i in range(49)],.03675,M['fi_olive'])
    P=[]
    for k in range(210):
        top=rg.random()<.62;x=rg.normal(-.015 if top else -.045,.030 if top else .026);z=(b-.0035-abs(rg.normal(0,.0022))) if top else (-b+.0030+abs(rg.normal(0,.0014)));r=rg.uniform(.0003,.0010)
        if abs(x)<a-.004: P.append([(x+r*rg.uniform(.7,1.8)*math.cos(t),z+r*rg.uniform(.5,1.)*math.sin(t)) for t in np.linspace(0,5.4,7)])
    mesh('gl_fleck',P,.0368,M['fi_fleck']);S_=[]
    for k in range(46):
        x,z=rg.uniform(-a*.93,a*.93),rg.uniform(-b*.8,b*.8);t=rg.normal(1.2,.5)*(1 if rg.random()<.7 else -1);l=rg.uniform(.003,.016);w=rg.uniform(.00007,.00016);dx,dz=math.cos(t)*l/2,math.sin(t)*l/2;dz=max(-b-z+.001,min(b-z-.001,dz))
        if z-abs(dz)>-b: S_.append([(x-dx,z-dz),(x+dx,z+dz),(x+dx+w,z+dz),(x-dx+w,z-dz)])
    mesh('gl_scr',S_,.03685,M['fi_scr']);return O
def visor(M):
    O=[];bk,xc,zc=M['black'],.5035,1.550;VF=frame(fp(xc,zc),NIN);q=lambda x,z:(x-xc,(z-zc)/c9);gl=M['blackgloss']
    # full-height part of the casting: bottom, two columns, two lobes over the shield axles. Half outline read off 03/01
    lob=[(.3205,1.7010),(.346,1.7005),(.367,1.6955),(.383,1.6850),(.393,1.6700),(.3955,1.6540),(.392,1.6420),(.383,1.6340),(.369,1.6305)]
    H=[(.5035,1.3985),(.2905,1.3985),(.2775,1.4085),(.2775,1.6900),(.2870,1.7010)]+lob+[(.3410,1.6290),(.3405,1.5430),(.3650,1.5425),(.3780,1.5400),(.3880,1.5330),(.3930,1.5220),(.3945,1.4900),(.5035,1.4890)]
    mir=lambda P:[(2*xc-x,z) for x,z in P]
    P=[q(*p) for p in H]+[q(*p) for p in mir(H)[::-1][1:-1]]
    b=prism('visor_body',P,0,.042,VF,bk);sm(b,30);bevel(b,.0055,3);sm(b,45);dent(b,fp(.30,1.50,.042),.05,.0015,-NIN);O.append(b)
    top=[(.330,1.6570),(.452,1.6590),(.454,1.6550),(.553,1.6550),(.555,1.6590),(.677,1.6570),(.677,1.6950),(.5035,1.6975),(.330,1.6950)]
    t=prism('visor_bar',[q(*p) for p in top],.001,.026,VF,bk,.003,2);O.append(t)
    for s in(1,-1):   # small lugs beside the lobes, each with a bolt
        x=lambda v:xc+s*(xc-v);O.append(prism('visor_ear',[q(x(.283),1.692),q(x(.262),1.683),q(x(.2595),1.668),q(x(.268),1.655),q(x(.283),1.650)],.004,.026,VF,bk,.003));O+=hexbolt('vb',fp(x(.2715),1.668,.026),NIN,bk,.009,True,rot=.3)
    # oil points: bright plunger in a red ring
    for x,z in((.631,1.453),(.366,1.454),(.318,1.6945),(.674,1.4150),(.3235,1.4110),(.689,1.6945)):
        O.append(lathe('oilring',[(0,0),(0,.0150),(.0007,.0146),(.0008,0)],fp(x,z,.0420),NIN,M['red'],32,60));O.append(lathe('oilnip',[(0,.0088),(.0085,.0088),(.0098,.0078),(.0098,.0013),(.0090,.0004),(.0090,0)],fp(x,z,.0415),NIN,M['bare'],28,45))
    for x,z,d in((.654,1.686,.0105),(.349,1.692,.0105),(.2895,1.658,.0100),(.2905,1.536,.0105),(.7175,1.658,.0100),(.7165,1.536,.0105),(.2895,1.485,.0095),(.3400,1.485,.0095),(.3500,1.4175,.0115),(.6980,1.4900,.0105)): O+=hexbolt('vb',fp(x,z,.0415),NIN,bk,d,True,rot=x*60)
    O.append(lathe('vplug',[(0,.0085),(-.002,.0070),(-.002,0)],fp(.546,1.4155,.0425),NIN,bk,24,40))
    # glass holder with block, rubber strips, hinges and catches
    hz=1.5870;HF=frame(fp(.5040,hz),NIN);k=.011
    oc=[(-.1225+k,-.0415),(.1225-k,-.0415),(.1225,-.0415+k),(.1225,.0415-k),(.1225-k,.0415),(-.1225+k,.0415),(-.1225,.0415-k),(-.1225,-.0415+k)]
    h=prism('glass_holder',oc,.010,.046,HF,bk);boolean(h,prism('c',rr(.2170,.0550,.003,2),-.1,.1,HF,None));bevel(h,.0022,2);sm(h,32);O.append(h)
    sb=prism('glass_seat',rr(.2390,.0770,.008,3),.0004,.0108,HF,bk);boolean(sb,prism('c',rr(.2160,.0435,.003,2,0,-.00525),-.1,.1,HF,None));sm(sb,32);O.append(sb)      # black seat behind the holder: no ivory plate edge shows through the glass
    O.append(prism('glass_block',rr(.2190,.0570,.003,2),.0105,.0365,HF,M['glass'],.0012))
    O+=glass(M,HF)
    for s in(1,-1):
        g=prism('rubber',[(-.1085,s*.0345-.0070),(.1085,s*.0345-.0070),(.1085,s*.0345+.0070),(-.1085,s*.0345+.0070)],.0445,.0505,HF,M['fi_rub'],.0015);grid(g,.012);wobble(g,.0009,40,3);sm(g,40);O.append(g)
        for sx in(1,-1):
            O.append(prism('gpad',rr(.0150,.0150,.002,2,sx*.1140,s*.0325),.045,.0475,HF,bk,.0008));O+=slotscrew('gs',HF@Vector((sx*.1140,.0472,s*.0325)),NIN,bk,.0056,.0022,.7+sx*s)
        x=.5040+s*.0765;R3=(fp(x+.05,1.5335,.040)-fp(x-.05,1.5335,.040)).normalized()       # hinge knuckles below
        for d,w,r in((-.0165,.0135,.0118),(0,.0165,.0104),(.0165,.0135,.0118)): O.append(CY('knuck',fp(x,1.5335,.0395)+R3*(d-w/2),fp(x,1.5335,.0395)+R3*(d+w/2),r,bk,24,.0014))
        O.append(CY('hpin',fp(x,1.5335,.0395)-R3*.0262,fp(x,1.5335,.0395)+R3*.0262,.0052,bk,16));O.append(prism('hlug',rr(.0160,.0220,.002,2,x-xc,(1.543-zc)/c9),.030,.048,VF,bk,.0015));O.append(prism('hbase',rr(.0440,.0230,.002,2,x-xc,(1.5300-zc)/c9),.0005,.034,VF,bk,.002))
        # ball-end catch above
        px=.5105+s*.0865;pz=1.6480;ps=fp(px,pz,0);O.append(prism('catchblock',[(px-xc-.019,.094),(px-xc+.019,.094),(px-xc+.019,.110),(px-xc+.012,.1155),(px-xc-.012,.1155),(px-xc-.019,.110)] if 0 else rr(.031,.022,.003,2,px-xc-s*.003,(1.6450-zc)/c9),.0005,.040,VF,bk,.0015))
        O.append(prism('catcheye',[(px-xc+.0128*math.cos(a),(pz-zc)/c9+.0128*math.sin(a)*1.05) for a in np.linspace(0,2*math.pi,33)[:-1]],.040,.0545,VF,bk,.0022))
        a_=fp(px-s*.009,pz-.003,.048);b_=fp(px-s*.0425,pz-.0128,.053);O.append(CY('catcharm',a_,b_,.0054,bk,24,.001,.0038));O.append(ball('catchball',b_,.0070,gl))
        if s>0: O.append(dome('cpin',fp(px,pz,.0535),NIN,.0078,M['toolsteel'],.0055));O.append(CY('cpinb',fp(px,pz,.053),fp(px,pz,.0560),.0098,bk,6,.0008))
        else:
            O+=hexbolt('cnut',fp(px,pz,.0540),NIN,M['toolsteel'],.0088,False,.0065);n=CY('castle',fp(px,pz,.060),fp(px,pz,.0660),.0068,M['toolsteel'],18,.0008)
            for a in(0,60,120): u=(fp(px+.01,pz)-fp(px,pz)).normalized();u.rotate(Quaternion(NIN,math.radians(a)));Mx=frame(fp(px,pz,.0655),NIN);boolean(n,boxo('c',Mx@Matrix.Rotation(math.radians(a),4,'Y'),(.03,.006,.0024),None,0))
            O.append(n)
    # shelf and wire loop on the right lobe
    O.append(prism('vshelf',[q(.352,1.7035),q(.297,1.7035),q(.297,1.7085),q(.352,1.7085)],.020,.052,VF,bk,.0012));O.append(tube('vloop',[fp(.348,1.708,.034)]+[fp(.3245+.0235*math.cos(a),1.709+.0350*math.sin(a),.034) for a in np.linspace(.15,2.99,9)]+[fp(.301,1.708,.034)],.0007,M['bare'],6,.004))
    # ivory blocks at the ends of the shield's armour cover
    for s in(1,-1):
        X=lambda v:xc+s*(xc-v)-xc;zz=lambda z:(z-zc)/c9;ch=.012;iv=M['ivory']
        O.append(prism('vblockb',[(X(.272),zz(1.6430)),(X(.196),zz(1.6430)),(X(.1870),zz(1.6330)),(X(.1870),zz(1.4640)),(X(.2060),zz(1.4430)),(X(.272),zz(1.4430))],-.0015,.0055,VF,iv,.002));O.append(prism('vblock',[(X(.262),zz(1.6390)),(X(.2125),zz(1.6390)),(X(.2005),zz(1.6270)),(X(.2005),zz(1.5010)),(X(.2125),zz(1.4890)),(X(.262),zz(1.4890))],.0045,.0330,VF,iv,.0032,3))
    # rough weld rings of the lugs cut off the plate above the visor (03/01: two, 03/03: a third one behind the strap and a faint one on the left)
    for x,z,r,w,sd in((.5563,1.7360,.0262,.0110,3),(.4513,1.7381,.0258,.0085,5),(.3261,1.7300,.0260,.0095,8),(.6825,1.7240,.0255,.0040,9)):
        O.append(weld('oldlug%d'%sd,ringpts(fp(x,z,-.0010),NIN,r,44),w,M['ivory'],sd,True,curve=True));d_=lathe('oldlugd',[(-.002,r*.86),(.0012,r*.84),(.0016,r*.6),(.0016,0)],fp(x,z,0),NIN,M['ivory'],40,60);grid(d_,.006);wobble(d_,.0009,140,sd);sm(d_,60);O.append(d_)
    # handwheel: cast, five lobes and five windows, on a shaft in a bracket at the lower right
    hw=V(.332,2.3790,1.4672);HM=frame(hw,NIN);N=100;rim=[]
    for k in range(N): a=2*math.pi*k/N;r=.0478+.0046*math.cos(5*(a-math.pi/2+.18));rim.append((r*math.cos(a),r*math.sin(a)))
    w=prism('handwheel',rim,-.0145,0,HM,gl)
    for k in range(5):
        a=math.pi/2-.18+2*math.pi*k/5;P=[]
        for u,v in((.0175,0),(.0205,.0060),(.0265,.0115),(.0340,.0148),(.0390,.0110),(.0412,0)): P.append((u,v))
        P=P+[(u,-v) for u,v in P[::-1][1:-1]];boolean(w,prism('c',[(u*math.cos(a)-v*math.sin(a),u*math.sin(a)+v*math.cos(a)) for u,v in P],-.05,.05,HM,None))
    bevel(w,.0042,3,40);sm(w,60)
    for v in w.data.vertices: l=HM.inverted()@v.co;r=math.hypot(l.x,l.z);v.co+=NIN*(-.007*max(0,1-r/.036))
    O.append(w);O.append(lathe('hwhub',[(-.030,.0105),(-.004,.0125),(-.0035,.0115),(-.0035,0)],hw,NIN,gl,24,40));O+=hexbolt('hwnut',hw-NIN*.0055,NIN,M['bare'],.0095,True,.0070);O.append(lathe('hwnylon',[(0,.0052),(.0022,.0050),(.0022,.0032),(.0002,.0030),(.0002,0)],hw+NIN*.0030,NIN,M['fi_blue'],24,40))
    O.append(CY('hwshaft',hw-NIN*.082,hw-NIN*.022,.0085,M['toolsteel'],20));O.append(CY('hwboss',hw-NIN*.075,hw-NIN*.047,.0190,bk,28,.003));O.append(prism('hwplate',rr(.086,.104,.012,4,.327-xc,(1.457-zc)/c9),.0405,.0500,VF,bk,.003))
    for x,z in((.300,1.497),(.352,1.496),(.300,1.414)): O+=hexbolt('vb',fp(x,z,.0495),NIN,bk,.0085,True,rot=x*31)
    # hanger that carries the steering column, and the little black angle beside it
    for s in(1,-1): O.append(prism('hang',[q(.5175+s*.0065-.002,1.4000),q(.5175+s*.0065+.002,1.4000),q(.5175+s*.0065+.002,1.3150),q(.5175+s*.0065-.002,1.3150)],.012,.031,VF,M['ivory'],.0008));O.append(CY('hangnut',fp(.5175+s*.0085,1.3870,.0215),fp(.5175+s*.0170,1.3870,.0215),.0098,M['bare'],6,.0012))
    O.append(CY('hangbolt',fp(.4920,1.3870,.0215),fp(.5430,1.3870,.0215),.0052,M['bare'],14));O.append(prism('hangpad',rr(.030,.050,.004,2,.5175-xc,(1.395-zc)/c9),-.002,.012,VF,M['ivory'],.0015))
    cp=lambda d,o=0:V(*WC)-WAX*d+V(0,0,1)*o;ang=ringpts(cp(.112),WAX,.0265,20);O.append(tube('hangring',ang,.0045,M['grey'],10,closed=True))
    for s in(1,-1): O.append(tube('hangarm',[fp(.5175+s*.0065,1.324,.0215),V(.5175+s*.0070,2.462,1.318),V(.5240+s*.0150,2.432,1.306),cp(.115)+Vector((s*.0255,0,.006))],.0036,M['grey'],10))
    O.append(BX('angb',(.406,2.452,1.384),(.030,.012,.046),bk,.0015));O.append(BX('angb2',(.406,2.466,1.404),(.030,.040,.005),bk,.0015));O.append(CY('angscr',V(.398,2.448,1.388),V(.398,2.4405,1.3895),.0085,M['bare'],24,.002));O.append(lathe('angred',[(-.001,0),(-.001,.0118),(.0012,.0110),(.0013,0)],V(.398,2.4465,1.388),V(0,-1,0),M['red'],24,60))
    # two welded strips of the deleted ventilation duct (right one reaches the foot)
    for P in(((.1205,1.756),(.1700,1.5430)),((-.1500,1.756),(-.2320,1.3780))):
        a,b=fp(*P[0]),fp(*P[1]);d=(b-a).normalized();sd=d.cross(NIN).normalized();L=(b-a).length;Mx=Matrix((sd,NIN,-d)).transposed().to_4x4();Mx.translation=(a+b)/2
        s=boxo('ductstrip',Mx@Matrix.Translation((0,.0033,0)),(.0300,.0078,L),M['ivory'],0);grid(s,.02);wobble(s,.0012,18,int(L*50));bevel(s,.0014,2);sm(s,40);O.append(s)
        for t in((.032,L-.030) if L<.3 else (.032,.205,L-.022)): p=a+d*t+NIN*.0068;O.append(CY('dscr',p,p+NIN*.016,.0032,M['ivory'],10,.0008));O.append(CY('dscrh',p+NIN*.014,p+NIN*.0205,.0060,M['ivory'],14,.0018))
        for sg in(1,-1): O.append(weld('strip%d'%sg,[a+sd*sg*.0150+NIN*.001,b+sd*sg*.0150+NIN*.001],.0065,M['ivory'],int(L*90)+sg))
    O+=hexbolt('plugr',fp(-.2380,1.5950,-.001),NIN,M['ivory'],.014,False,.011);O.append(CY('plugrs',fp(-.2380,1.5950,.008),fp(-.2380,1.5950,.028),.0035,M['ivory'],12));O.append(CY('plugg',fp(-.345,1.4180,-.001),fp(-.345,1.4180,.030),.0135,M['grey'],22,.002));O.append(BX('pluggs',(-.345,-fp(-.345,1.4050,.016).y,1.4030),(.026,.032,.004),M['ivory'],.001))
    return O

# ================================================================ steering wheel (own group)
def wheel(M):
    O=[];W=frame(V(*WC),WAX);R=.1490;P=lambda r,a,h=0:W@Vector((-r*math.cos(math.radians(a)),h,r*math.sin(math.radians(a))))
    # plastic tape wound on the rim: turns 7-11 mm apart in 03/01, each edge a sharp low step that catches the light, slightly oblique
    a0,a1=-45,208;L=math.radians(a1-a0)*R;rng=np.random.default_rng(4);e_=[0.];m_=32;bm=bmesh.new();rg_=[]
    while e_[-1]<L-.012: e_.append(e_[-1]+rng.uniform(.0068,.0112))
    st=[(0.,.0)]+[(k/6*.0062,.0) for k in range(1,6)]
    for a_,b_ in zip(e_[1:],e_[2:]+[L]): h_=rng.uniform(.0004,.0008);st+=[(a_-.00015,.0),(a_+.00015,h_),(a_+.0013,h_*.75),((a_+b_)/2,h_*.35)]
    st+=[(L-.0035,.0),(L-.0015,.0),(L,.0)]
    for s_,dh in sorted(st):
        w_=min(1,min(s_,L-s_)/.03);sk=w_*(.0032+.0030*noise.noise(Vector((s_*22,1.5,0))));cap=math.sqrt(max(.02,1-max(0,1-min(s_,L-s_)/.013)**2));ring=[]
        for k in range(m_):
            t=2*math.pi*k/m_;q_=s_+sk*math.sin(t+.6);an=a0+math.degrees(q_/R);c_=P(R,an);u_=(c_-W.translation).normalized();d_=u_*math.cos(t)+WAX*math.sin(t);p_=c_+d_*.0152
            ring.append(bm.verts.new(c_+d_*((.0150+dh+.00045*noise.noise(p_*42)+.00022*noise.noise(p_*170))*cap)))
        rg_.append(ring)
    for A,B in zip(rg_,rg_[1:]):
        for k in range(m_): bm.faces.new((A[k],A[(k+1)%m_],B[(k+1)%m_],B[k]))
    bm.faces.new(rg_[0]);bm.faces.new(rg_[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);rm=obj('sw_rim',bm,M['fi_tape']);sm(rm,38)
    # the turns of tape run slightly oblique
    O.append(rm)
    for a in(39.5,129.3,202.4,-38.0):
        u=(P(1,a)-P(0,a)).normalized();v=WAX.cross(u).normalized();bm=bmesh.new();rings=[]
        for r,w,t,h in((.012,.0215,.0105,-.004),(.026,.0185,.0088,-.004),(.042,.0145,.0072,-.0045),(.075,.0128,.0062,-.0055),(.105,.0112,.0058,-.0050),(.126,.0100,.0058,-.0030),(.142,.0095,.0070,-.001)):
            c=P(r,a,h);rings.append([bm.verts.new(c+v*x*w+WAX*y*t) for x,y in((-1,-.25),(-.93,.30),(-.45,.75),(0,1.0),(.45,.75),(.93,.30),(1,-.25),(.6,-.75),(-.6,-.75))])
        for A,B in zip(rings,rings[1:]):
            for k in range(9): bm.faces.new((A[k],A[(k+1)%9],B[(k+1)%9],B[k]))
        bm.faces.new(rings[0]);bm.faces.new(rings[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);s=obj('sw_spoke',bm,M['fi_spoke']);grid(s,.012);wobble(s,.0005,40,int(a));sm(s,48);O.append(s)
    O.append(lathe('sw_hub',[(-.030,0),(-.030,.0220),(-.012,.0265),(.004,.0262),(.0075,.0240),(.0078,0)],V(*WC),WAX,M['fi_spoke'],56,40));O.append(lathe('sw_wash',[(.0074,.0225),(.0092,.0222),(.0095,0)],V(*WC),WAX,M['bare'],36,40))
    nt=lathe('sw_nut',[(.0085,0),(.0085,.0225),(.0165,.0225),(.0200,.0195),(.0225,.0120),(.0232,.0045),(.0226,.0030),(.0226,0)],V(*WC),WAX,M['fi_nut'],6,20)
    dm=lathe('c',[(-.05,0),(-.05,.0236),(.0165,.0236),(.0205,.0190),(.0225,.0120),(.0235,.0040),(.0230,0)],V(*WC),WAX,None,48,40);boolean(nt,dm,'INTERSECT');bevel(nt,.0006,1);sm(nt,28);O.append(nt)
    return O
def column(M):
    p=lambda d:V(*WC)-WAX*d;return [CY('col',p(.028),p(.300),.0165,M['grey'],28),CY('col2',p(.070),p(.100),.0215,M['grey'],28,.003),CY('col3',p(.142),p(.300),.0225,M['grey'],28,.003)]

# ================================================================ instrument panel
PO=V(.196,2.364,1.537);PN=V(.980,.009,.198).normalized();PM=frame(PO,PN,-V(.195,.150,-.969))
pp=lambda u,v,h=0:PM@Vector((-u/1000,h/1000,-v/1000));pM=lambda u,v,h=0:PM@Matrix.Translation((-u/1000,h/1000,-v/1000))
def pbox(n,u0,v0,u1,v1,h0,h1,m,b=.001,r=0):
    return prism(n,rr((u1-u0)/1000,(v1-v0)/1000,r/1000,4,-(u0+u1)/2000,-(v0+v1)/2000) if r else [(-u0/1000,-v0/1000),(-u1/1000,-v0/1000),(-u1/1000,-v1/1000),(-u0/1000,-v1/1000)],h0/1000,h1/1000,PM,m,b)
def panel(M):
    O=[];bk,wh,sc=M['fi_panel'],M['ink'],M['bare'];tx=lambda s,u,v,h,size,m=None,**k:flatmark(text('ptx',s,pM(u,v,h),size/1000*1.35,m or wh,.0003,**k))
    scr=lambda u,v,h=0,r=.0032,m=None,a=.5:slotscrew('ps',pp(u,v,h),PN,m or sc,r,r*.42,a)
    # box: face slightly higher at the rear, top cover plate overhanging at the front
    face=[(0,0),(0.0005,-.165),(-.5350,-.1665),(-.5365,.0131),(-.270,.0055)][::-1];b=prism('panel_box',face,-.062,0,PM,bk);boolean(b,pbox('c',398,46,512,170.5,-19,20,None,0));
    iP=PM.inverted()
    for v in b.data.vertices:
        l=iP@v.co
        if l.y<-.001: l.y*=1-.62*min(1,max(0,-l.x/.5365));v.co=PM@l
    bevel(b,.0035,3);grid(b,.03);wobble(b,.0007,14,2);sm(b,38);O.append(b)
    O.append(pbox('panel_well',399,47,511,167,-23,-18,bk,.0005))
    lid=[pp(-22,-1,-60),pp(-22,-1,-14),pp(-3,-1,3.5),pp(539,-15.5,2.5),pp(539,-15.5,-24),pp(-8,-1,-66)];bm=bmesh.new();up=(PM.to_3x3()@Vector((0,0,1)));A=[bm.verts.new(p-up*.001) for p in lid];B=[bm.verts.new(p+up*.0042) for p in lid];bm.faces.new(A);bm.faces.new(B)
    for i in range(6): bm.faces.new((A[i],A[(i+1)%6],B[(i+1)%6],B[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);l=obj('panel_lid',bm,bk);bevel(l,.0016,2);grid(l,.03);wobble(l,.0008,12,5);sm(l,38);O.append(l);O+=slotscrew('ps',pp(-10,-5,-30),up,bk,.004,.0015);O+=hexbolt('pcb',pp(535.8,-9,-11),(PM.to_3x3()@Vector((-1,0,0))),bk,.0050,False)
    # rotary switches
    for u,v,a in((23.5,29,.12),(19,82,-.12)):
        O.append(lathe('swn',[(0,0),(0,.0143),(.0040,.0143),(.0052,.0128),(.0052,0)],pp(u,v),PN,M['fi_grey2'],8,20));O.append(lathe('swc',[(0,.0112),(.013,.0098),(.0165,.0085),(.0175,.0060),(.0175,0)],pp(u,v,5),PN,M['fi_grey2'],28,40))
        A_=[(-.0048,.0045),(-.0036,.0068),(.0036,.0068),(.0048,.0045),(.0048,-.006),(.0040,-.0225),(.0026,-.0290),(-.0026,-.0290),(-.0040,-.0225),(-.0048,-.006)];Mx=pM(u,v,20)@Matrix.Rotation(a,4,'Y');k=prism('swl',A_,0,.0052,Mx,M['fi_grey2'],.0015);
        for w in k.data.vertices:
            l=Mx.inverted()@w.co;w.co=Mx@Vector((l.x,l.y+max(0,-l.z-.006)*.25,l.z))
        O.append(k);O.append(lathe('swd',[(0,.0062),(.0020,.0058),(.0026,.0035),(.0026,0)],pp(u,v,25),PN,M['fi_grey2'],20,45))
        O.append(pbox('swkey',u+13.2,v-1.6,u+16.2,v+1.6,0,4,M['fi_grey2'],.0004))
    for (u,v),s in(((23.8,54.2),'Schaltbrettleuchten'),((20.5,107.2),'Abblendschalter')):
        O.append(pbox('plab',u-17,v-4.4,u+17,v+4.4,.2,1.2,M['white'],.0003,.6));O+=tx(s,u,v,1.25,3.3)
        for d in(-14.2,14.2): O+=scr(u+d,v,1,.0026)
    # gauges -----------------------------------------------------------------
    def gauge(u,v,rd,rb,pr,face,rings=1,rough=0):
        g=[lathe('gbody',[(0,rb),(pr*.75,rb),(pr*.93,rb-.0012),(pr,rb-.003),(pr,rd+.0010),(pr-.0030,rd-.0002),(pr-.0034,rd-.0010)],pp(u,v),PN,M['blackgloss'],72,40),lathe('gface',[(-.001,rd),(0,rd-.0002),(0,0)],pp(u,v,(pr-.0040)*1000),PN,face,72,40)]
        w=np.random.default_rng(int(u));q=[pp(u,v,1.6)+(p-pp(u,v))*(1+w.uniform(-.006,.006)) for p in ringpts(pp(u,v),PN,rb+.0008,60)];g.append(tube('gseal',q,lambda t:.0022+rough*.0012*math.sin(t*170)*math.sin(t*61),M['rubber'],10,closed=True,smooth=False));return g
    def mark(u,v,h,r0,r1,a,w,m):   # radial tick at a degrees clockwise from 12 o'clock
        a=math.radians(a);d=(math.sin(a),math.cos(a));P=[(r0,-w/2),(r1,-w/2),(r1,w/2),(r0,w/2)];o=prism('pt',[(-u/1000-(r*d[0]+t*d[1]),-v/1000+(r*d[1]-t*d[0])) for r,t in P],h/1000,h/1000+.00025,PM,m,0,smooth=0);o['lo']=0;return o
    def at(u,v,a,r): a=math.radians(a);return u+r*math.sin(a),v-r*math.cos(a)
    def ptr(u,v,h,a,r1,r0,w,m): return mark(u,v,h,-r0,r1,a,w,m)
    # rev counter
    u,v=128,78;O+=gauge(u,v,.0490,.0540,.0075,M['fi_dialk']);h=3.8
    for s,a in(('300',29),('500',50),('1000',97),('1500',146),('2000',192),('2500',237),('3000',284),('3500',334)): x,y=at(u,v,a,36);O+=tx(s,x,y,h,5.8,M['fi_dialw'],width=.0024*len(s))
    a=-34.
    while a<326:
        m=M['fi_dialw']
        if 147<=a<233: m=M['fi_green']
        elif 240<=a<300: m=M['fi_dialr']
        if not(28<a<32): O.append(mark(u,v,h,.0425,.0478,a+2.9,.0044,m))
        a+=6.
    O.append(ptr(u,v,h+.9,31,.040,.020,.0011,M['fi_dialw']));O.append(lathe('tcap',[(0,.0132),(.0012,.0130),(.0018,.0118),(.0018,0)],pp(u,v,h+.2),PN,M['dial'],48,40));O.append(lathe('tcapr',[(0,.0137),(.0006,.0137),(.0006,.0129),(0,.0129)],pp(u,v,h+.2),PN,M['fi_dialw'],48,40,closed=True))
    for d in(-21.5,21.5): O.append(dome('gpin',pp(u+d,v,h),PN,.0009,M['brass'],.0006,10))
    # speedometer
    u,v=238,31.5;O+=gauge(u,v,.0340,.0385,.0085,M['white'],rough=1);h=4.8;ik=M['ink']
    for s,a in(('0',43),('20',78),('40',136),('60',186),('80',236)): x,y=at(u,v,a,22.5);O+=tx(s,x,y,h,5.0)
    for k in range(17): a=43+(236-43)*k/16;O.append(mark(u,v,h,.0285 if k%2 else .0270,.0318,a,.0009 if k%2 else .0014,ik))
    O+=tx('km/h',u,v-17.5,h,3.8);O.append(pbox('odo',u-10,v-14.5,u+10,v-9.2,h-.6,h+.25,M['dial'],0));O+=[x for i,ch in enumerate('00681') for x in tx(ch,u-8+4*i,v-11.8,h+.3,3.7,M['inkwhite'])]
    O.append(pbox('trip',u-4.5,v+10,u+13.5,v+16.4,h-.6,h+.25,M['dial'],0));O+=[x for i,ch in enumerate('403') for x in tx(ch,u-1+5.7*i,v+13.2,h+.3,4.2,M['inkwhite'])]
    O.append(ptr(u,v,h+.7,38,.0290,.0100,.0009,ik));O.append(lathe('scap',[(0,.0030),(.0014,.0026),(.0016,0)],pp(u,v,h+.5),PN,M['brass'],20,45));O.append(lathe('sknob',[(0,.0052),(.0135,.0050),(.0148,.0040),(.0150,0)],pp(u-23,v-1,h),PN,M['brass'],22,40));O.append(lathe('sknobb',[(0,.0066),(.0055,.0066),(.0065,.0056),(.0065,0)],pp(u-23,v-1,h-1),PN,bk,22,40))
    # coolant gauge, stands proud
    u,v=314,20;O+=gauge(u,v,.0235,.0315,.0220,M['dial'],rough=1);h=18.3
    O.append(lathe('gb2',[(.0215,.0295),(.0232,.0288),(.0236,.0262),(.0225,.0240)],pp(u,v),PN,M['blackgloss'],64,60))
    for i,s in enumerate(('0','4','8','12')): x,y=at(u,v,-46+31*i,13.5);O+=tx(s,x,y,h,3.6,M['inkwhite'])
    for k in range(13): O.append(mark(u,v,h,.0175,.0195 if k%2 else .0205,-52+104*k/12,.0005,M['inkwhite']))
    O+=tx('C x10',u,v+3.5,h,2.7,M['inkwhite']);O+=tx('COOLANT',u,v+7.5,h,2.7,M['inkwhite']);O.append(ptr(u,v,h+.5,-64,.0185,.003,.0009,M['inkwhite']))
    # oil pressure
    u,v=237.5,125.5;O+=gauge(u,v,.0250,.0295,.0070,M['white']);h=3.3
    for s,a in(('0',225),('1',273),('2',331),('3',21),('4',64),('6',104),('12',143)): x,y=at(u,v,a,16.2);O+=tx(s,x,y,h,4.2)
    for a in(225,249,273,302,331,356,21,43,64,84,104,117,130,143): O.append(mark(u,v,h,.0212,.0242,a,.0008,ik))
    O+=tx('Oel',u+1.5,v-8.6,h,4.2);O+=tx('kg/cm²',u-.6,v+17.0,h,3.0);O.append(ptr(u,v,h+.6,222,.0205,.0085,.0013,ik));O.append(lathe('ocap',[(0,.0032),(.0016,.0026),(.0018,0)],pp(u,v,h+.4),PN,M['brass'],20,45))
    # lamp, button, key switch
    u,v=304.5,67.5;O.append(lathe('lbez',[(0,.0190),(.0015,.0190),(.0040,.0172),(.0185,.0168),(.0200,.0152),(.0185,.0138)],pp(u,v),PN,bk,48,40));O.append(lathe('lflan',[(0,.0193),(.0012,.0191),(.0013,.0160)],pp(u,v),PN,M['fi_grey2'],48,40));O.append(dome('llens',pp(u,v,16),PN,.0142,M['fi_lampred'],.0110,40));O.append(CY('lamb',pp(u,v,2),pp(u,v,17),.0143,M['fi_lampred'],40,.0005))
    u,v=303,103;O.append(lathe('bnut',[(0,0),(0,.0140),(.0060,.0140),(.0072,.0125),(.0072,0)],pp(u,v),PN,bk,6,20));O.append(lathe('bboot',[(.0060,.0118),(.0085,.0116),(.0095,.0100),(.0088,.0092),(.0110,.0088),(.0120,.0076),(.0112,.0068),(.0135,.0064),(.0142,.0058)],pp(u,v),PN,M['fi_grey2'],36,60));O.append(lathe('bbtn',[(.0120,.0062),(.0215,.0060),(.0238,.0048),(.0244,.0030),(.0236,0)],pp(u,v),PN,M['blackgloss'],28,45))
    O.append(pbox('ignp',290,88,317,143,.1,1.3,bk,.0004,8));u,v=302.5,125;O.append(lathe('ignb',[(0,.0070),(.0022,.0068),(.0030,.0056),(.0030,0)],pp(u,v,1),PN,sc,28,40));O.append(pbox('ignk',u-1.2,v-1,u+1.2,v+11.5,3,30,sc,.0004));O+=tx('2  1  0',u-1,v+15.5,1.5,3.6,M['inkwhite'])
    O.append(CY('keyrod',pp(254,137.5,29),pp(351,135.5,26),.0021,M['fi_nut'],14,.0004))
    O.append(pbox('krl',250.5,75.5,284,85,.2,1.2,M['white'],.0003,.6));O+=tx('Kraftstoffpumpe',267.2,80.2,1.25,3.4)
    for d in(253.4,281.2): O+=scr(d,80.2,1,.0024)
    for u,v in((189,45),(281,56.5),(334,45),(66,18)): O+=scr(u,v,0,.0034,bk,u)
    # plates at the rear end
    def plate(u0,v0,u1,v1,m,scr_=None,h=1.0): O.append(pbox('pplate',u0,v0,u1,v1,.2,.2+h,m,.0003,1.));[O.extend(scr(*q,h,.0024,M['toolsteel'],q[0]*.7)) for q in(scr_ or [(u0+4.5,v0+4.5),(u1-4.5,v0+4.5),(u0+4.5,v1-4.5),(u1-4.5,v1-4.5)])]
    plate(393.5,-10,460,38.5,M['fi_plate'])
    for s,y,z in(('Nicht Anlassen,',0,6.6),('solange Motor oder Anlasser',5.8,3.3),('sich bewegen.',10.4,3.3),('Sobald der Motor anspringt,',18.2,3.3),('Druckknopf loslassen.',25.0,6.0),('ROBERT BOSCH G.m.b.H. STUTTGART',32.2,2.3)): O+=tx(s,427,y-1.5,1.25,z,M['fi_silver'],width={6.6:.041,3.3:.0505 if 'M' in s else .026,6.0:.053,2.3:.050}[z])
    plate(461.5,-15.5,535.4,24,M['fi_paper'],[(468,-9.5),(529,-9),(467.5,18),(529,20)]);O+=tx('Pz Kpfw  Tiger     Ausf  E',499,-8,1.25,4.6,width=.054)
    O+=tx('Turm Nr',478.5,-.4,1.25,3.7,width=.014);O+=tx('Fahrgest No',482,5.4,1.25,3.7,width=.022)
    def outline(u0,v0,u1,v1,h=1.25):
        for a,b,c,d in((u0,v0,u1,v0+.25),(u0,v1-.25,u1,v1),(u0,v0,u0+.25,v1),(u1-.25,v0,u1,v1)): o=pbox('po',a,b,c,d,h,h+.15,ik,0);o['lo']=0;O.append(o)
    for q in((491.6,-11,505.4,-5),(522.6,-11,528,-5),(490,-2.5,520,1.4),(495,3.6,521,7.2),(473,9.5,486,12.5)): outline(*q)
    plate(461.8,25,535.2,46.8,M['fi_paper'],[(468,35.5),(528,38.5)]);O+=tx('Entstört nach Gruppe',491,30.0,1.25,4.0,width=.0455);outline(515,27,526,31.2);outline(508.5,38,519,41.8)
    # fuse box
    for u0,v0,u1,v1 in((401.5,48,446.5,104),(461,50,505.5,106.5),(400.5,105.2,446.3,163.5),(461,107.7,506,166.3)):
        o=pbox('fusecov',u0,v0,u1,v1,-.5,2.8,M['fi_fuse1' if v0<100 else 'fi_fuse2'],.0006,3.5);O.append(o);O.append(lathe('fsc',[(0,.0043),(.0030,.0043),(.0040,.0032),(.0040,0)],pp((u0+u1)/2,(v0+v1)/2+1,2.6),PN,M['bare'],20,40));O+=scr((u0+u1)/2,(v0+v1)/2+1,6.4,.0036,None,u0);O.append(pbox('fuserim',u0-.35,v0-.35,u1+.35,v1+.35,-.9,.55,M['fi_fibre'],.0002,3.8));O.append(pbox('fusebase',u0+3,v0+3,u1-3,v1-3,-19,-.4,bk,.0005))
    for u,n,a,b in((453.6,8,55,151),(509.0,7,58,160)):
        O.append(pbox('fcol',u-5.2,a-7,min(u+5.2,511.5),b+7,-19,-9,bk,.0008))
        for i in range(n): v=a+(b-a)*i/(n-1);O.append(pbox('clip',u-4.2,v-3.2,u+(4.2 if u<500 else 2.2),v+3.2,-9.3,-6.8,M['fi_silver'],.0005));O.append(lathe('cls',[(0,.0026),(.0022,.0026),(.0028,.0018),(.0015,.0010),(.0015,0)],pp(u,v,-7),PN,M['toolsteel'],14,40))
    O.append(tube('fwire',[pp(451,103,-8),pp(452,110,2),pp(450,120,4),pp(446,128,-4)],.0011,M['wire'],8,.004))
    # label strips
    for u0,v0,u1,v1,L,R_ in((374.5,49.5,397.5,162.5,(('Abblendlicht\nlinks',57),('Abblendlicht\nrechts',70.5),('Turm-\nSicherungen',84.5),('Schaltbrett-\nleuchte',112.5),('Kraftstoff-\npumpe',140.5),('Steckdosen',155.5)),((377.5,104.5),(393.5,104.5),(377,159))),
                            (513.5,48.5,534.8,161.5,(('Fernlicht links',55),('Fernlicht rechts',69),('Abstand-\nrücklicht',99),('Standlicht\nrechts',113),('Standlicht\nlinks',127.5)),((516.5,51),(531.5,51),(516.5,104.5),(531.5,104.5),(517,158),(531.5,158)))):
        O.append(pbox('lstrip',u0,v0,u1,v1,.2,1.1,M['fi_paper'],.0003,.5))
        for s,v in L: O+=tx(s,(u0+u1)/2,v,1.15,2.45)
        for q in R_: O.append(dome('lriv',pp(*q,1),PN,.0021,M['bare'],.0011,12))
    # panel lamps on bent wire arms, sockets on top
    X=(PM.to_3x3()@Vector((-1,0,0)))
    for a,b in((V(.241,2.217,1.546),V(.236,2.145,1.536)),(V(.236,2.126,1.533),V(.231,2.052,1.522))):
        d=(b-a).normalized();L=(b-a).length;O.append(lathe('sausage',[(0,0),(.0006,.005),(.0035,.0100),(.0085,.0128),(.0110,.0131),(.0130,.0126),(.0140,.0133),(L-.014,.0133),(L-.013,.0126),(L-.011,.0131),(L-.0085,.0128),(L-.0035,.0100),(L-.0006,.005),(L,0)],a,d,bk,32,60))
        cu=(((a+b)/2-PO).dot(X))*1000+12;ck=pp(cu-2,-3 if cu<230 else -5,3);O.append(tube('larm',[b-d*.022,b-d*.018+PN*.004-V(0,0,.014),ck+V(0,.004,.004),ck,ck+V(0,.012,-.001)],.0016,M['wire'],8,.003));O.append(pbox('lcl',cu-14,-7.5 if cu>230 else -5,cu+10,1.5 if cu>230 else 3.5,.2,3.2,bk,.0006))
        for d_ in(-10.5,6.5): O+=scr(cu+d_,-3 if cu>230 else -1,3,.0032,M['toolsteel'],cu)
    for u in(372,415):
        p=pp(u,-11,-19);O.append(lathe('sockf',[(0,.0225),(.0026,.0225),(.0034,.0212),(.0034,0)],p,up,bk,36,40));O.append(lathe('sockb',[(.003,.0186),(.0245,.0184),(.0255,.0174),(.0255,.0140),(.0300,.0136),(.0318,.0120),(.0318,0)],p,up,bk,40,38))
        ax=(PN*.92+X*.40).normalized();q=p+up*.0150;O.append(lathe('sockr',[(.0145,.0088),(.0195,.0086),(.0205,.0074),(.0205,.0060),(.0140,.0058)],q,ax,bk,28,40));O.append(CY('sockin',q+ax*.010,q+ax*.0150,.0058,M['brass'],18));O.append(CY('sockpin',q+ax*.014,q+ax*.0190,.0018,M['bare'],10));O.append(dome('sockriv',q+(PN*.75-X*.66).normalized()*.0178,(PN*.75-X*.66),.0028,bk,.002,12))
        for d in(-1,1): O+=slotscrew('ps',p+X*d*.0195+up*.0032,up,bk,.0036,.0018,u)
    # flat strap to the roof
    A,Bp=V(.1627,2.1105,1.7800),V(.1560,2.1145,1.5150);up_=(A-Bp).normalized();fw=V(0,1,0);fw=(fw-up_*fw.dot(up_)).normalized();Q=Matrix((fw,up_.cross(fw),up_)).transposed().to_4x4();Q.translation=Bp;L=(A-Bp).length;t=.0065      # local: forward, towards the driver, up
    arc_=lambda r:[(.014-r*math.cos(a),L-.014+r*math.sin(a)) for a in np.linspace(0,math.pi/2,7)]
    s=prism('strap',[(0,0)]+arc_(.014)+[(.048,L),(.048,L-t)]+arc_(.014-t)[::-1]+[(t,0)],-.040,.040,Q,bk,0);bevel(s,.0010,2,40);grid(s,.03);wobble(s,.0006,10,3);sm(s,35);O.append(s)
    O.append(prism('strapw',[(t-.001,0),(.020,0),(.037,.022),(.037,L-.030),(.030,L-t-.001),(t-.001,L-t-.001)],-.0395,-.0395+t,Q,bk,.0012))
    hp=S.ROOF_IN_Z+.001-A.z;O.append(boxo('strappad',Q@Matrix.Translation((.0235,0,L+hp/2-.0004)),(.0530,.0860,hp),bk,.0020));O+=hexbolt('strapb',Q@Vector((.0290,.012,L-t+.0005)),V(0,0,-1),sc,.0105,True)
    TM=frame(Q@Vector((.0185,-.0395+t+.0002,L*.52)),V(1,0,0),up=fw);O.append(text('stamp','2733 155',TM,.0125,M['fi_panel'],.0008,width=.075))
    O.append(boxo('strapend',Q@Matrix.Translation((.018,0,.0015)),(.036,.0800,.0060),bk,.0012))
    # sheathed cables under the panel, down to the gearbox
    sh=M['fi_braid'];CB=[([pp(30,163,-30),pp(60,186,-20),pp(150,190,-16),pp(235,178,-20),pp(265,160,-30)],.0042),([pp(45,163,-40),pp(90,178,-38),pp(165,183,-26),pp(250,181,-18),pp(300,163,-26)],.0040),([pp(232,160,-22),pp(214,192,-8),pp(180,214,-12),pp(196,222,-30),pp(250,205,-40),pp(330,200,-50)],.0046),
        ([pp(326,160,-26),pp(318,196,-6),pp(288,216,-2),pp(240,214,-14),pp(170,222,-34),pp(110,232,-70)],.0044),([pp(180,162,-45),pp(168,190,-46),pp(150,206,-60),pp(140,232,-90)],.0040),([pp(205,163,-42),pp(196,188,-50),pp(166,196,-66),pp(150,236,-110)],.0040),([pp(110,163,-46),pp(150,200,-56),pp(230,226,-66),pp(320,240,-90)],.0036)]
    for q,r in CB: O+=braid('sheath',q,r,sh)
    for q in((pp(231,164,-22),pp(221,182,-13)),(pp(326,164,-26),pp(321,186,-12))): O.append(CY('sleeve',*q,.0065,M['rubber'],16,.001))
    for u in(100,28): O.append(CY('pstud',pp(u,164,-26),pp(u,182 if u>50 else 172,-26),.0042,bk,10))
    return O

# ================================================================ Olvar pre-selector drum with disc and levers
def selector(M):
    O=[];g,gl,bk=M['grey'],M['blackgloss'],M['black'];ax=V(1,-.06,.10).normalized();c=V(.2505,2.300,1.2150);D=frame(c,ax);dp=lambda r,a,h=0:D@Vector((r*math.sin(a),h,r*math.cos(a)))   # a clockwise from top, towards the rear = local -X
    dp=lambda r,a,h=0:D@Vector((-r*math.sin(a),h,r*math.cos(a)))
    O.append(lathe('sel_disc',[(-.010,0),(-.010,.0540),(-.006,.0620),(.0000,.0640),(.0022,.0634),(.0026,.0610),(.0016,.0500),(-.0020,.0470),(-.0050,.0400),(-.0068,.0200),(-.0070,0)],c,ax,gl,96,40))
    for i,s in enumerate('87654321'):
        a=math.radians(-34+13.4*i);Mx=Matrix.Translation(dp(.0553,a,.0024))@D.to_3x3().to_4x4()@Matrix.Rotation(a,4,'Y');O+=flatmark(text('sel_no',s,Mx,.0150,M['fi_grey2'],.0004))
    O+=slotscrew('ps',dp(.034,math.radians(128),-.0064),ax,M['toolsteel'],.0052,.0035,.9);O+=slotscrew('ps',dp(.033,math.radians(-42),-.0064),ax,bk,.0030,.0020,.3)
    # toothed drum behind the disc: notches at the front rim, long slots in the skin
    dr=lathe('sel_drum',[(-.012,.0665),(-.010,.0690),(-.078,.0700),(-.080,.0690),(-.080,0)][:0]+[(-.0120,.0640),(-.0120,.0700),(-.0800,.0715),(-.0800,.0640)],c,ax,g,120,30,True)
    for k in range(34): a=math.radians(-150+300*k/33+0);p=dp(.0690,a,-.0145);R_=D.to_3x3().to_4x4()@Matrix.Rotation(a,4,'Y');boolean(dr,boxo('c',Matrix.Translation(p)@R_,(.0062,.011,.016),None,0))
    for a in(28,52,76,-20): p=dp(.070,math.radians(a),-.046);R_=D.to_3x3().to_4x4()@Matrix.Rotation(math.radians(a),4,'Y');boolean(dr,boxo('c',Matrix.Translation(p)@R_,(.0085,.030,.016),None,.003))
    bevel(dr,.0008,1);sm(dr,35);O.append(dr);O.append(lathe('sel_in',[(-.015,0),(-.015,.0600),(-.082,.0600)],c,ax,M['fi_shadow'],48,40))
    # ribbed neck and flanged head that joins it to the steering unit casting
    O.append(lathe('sel_neck',[(-.078,0),(-.078,.0740),(-.092,.0760),(-.094,.0700),(-.150,.0660),(-.152,0)],c,ax,g,64,35))
    O.append(tube('sel_rim',[c+ax*-.0865+(p-c) for p in ringpts(c,ax,.0745,40)],.0036,g,8,closed=True))
    hd=prism('sel_head',[(-.070,-.075),(.048,-.075),(.060,-.060),(.066,.050),(.048,.078),(-.040,.086),(-.066,.070),(-.078,.040)],-.020,.020,frame(V(.150,2.415,1.255),V(.55,-.84,.05)),g,.007,3);O.append(hd)
    HF=frame(V(.150,2.415,1.255),V(.55,-.84,.05))
    for a,b in((-.055,.058),(.040,.064),(.050,-.045),(-.060,-.050)): O.append(lathe('boss',[(0,.0125),(.004,.0115),(.004,0)],HF@Vector((a,.0195,b)),HF.to_3x3()@Vector((0,1,0)),g,24,40));O+=hexbolt('selb',HF@Vector((a,.0225,b)),HF.to_3x3()@Vector((0,1,0)),g,.0095,True,rot=a*90)
    # tilted instruction plate over the drum
    q=[V(.222,2.3735,1.2990),V(.144,2.3800,1.2980),V(.152,2.3110,1.2825),V(.226,2.3110,1.2850)];nn=(q[1]-q[0]).cross(q[3]-q[0]).normalized();nn=nn if nn.z>0 else -nn
    s=slab('sel_plate',q if (q[1]-q[0]).cross(q[2]-q[0]).z>0 else q[::-1],.0022,M['fi_plate'],.0006,1);O.append(s);PL=frame((q[0]+q[2])/2+nn*.0003,nn,up=(q[0]-q[3]))
    O.append(strokes('sel_l',[(-.0295,.0295-(.014 if i in(3,6,10) else .001*(i%3)),.0255-.0047*i,.0019 if i else .0026) for i in range(12)],PL,M['fi_engr'],.0002,seed=12))
    for p in q: O.append(dome('rv',p.lerp((q[0]+q[2])/2,.13)+nn*.0002,nn,.0024,M['bare'],.0012,12))
    for p in(q[0].lerp(q[3],.3),q[0].lerp(q[3],.7)): O.append(tube('sel_brk',[p+V(-.02,0,-.002),p+V(-.02,0,-.018),p+V(-.030,.012,-.05)],.0040,g,10))
    # two ball levers and rods
    b1=V(.2740,2.1590,1.2360);b2=V(.2130,2.2160,1.1830);O+=[ball('sel_ball1',b1,.0205,gl,36),ball('sel_ball2',b2,.0255,gl,40)]
    O.append(tube('sel_rod1',[V(.205,2.262,1.236),V(.232,2.240,1.2380),V(.262,2.195,1.2385),b1+V(-.006,.014,.001)],.0052,g,14));O.append(CY('sel_col1',b1+V(-.009,.024,.001),b1+V(-.004,.012,.001),.0075,g,18));O.append(tube('sel_rod2',[V(.150,2.250,1.150),V(.185,2.232,1.166),b2+V(-.012,.007,-.008)],.0060,g,14));O.append(CY('sel_col2',b2+V(-.028,.014,-.016),b2+V(-.014,.008,-.009),.0085,g,18))
    # direction lever below the drum, letters on the casing
    a=V(.2430,2.3250,1.1480);O.append(CY('dir1',a+V(-.004,0,.02),a+V(0,.002,-.018),.0095,M['toolsteel'],22));cl=prism('dir_clevis',[(-.0105,-.034),(.0105,-.034),(.0115,.012),(.0050,.020),(-.0050,.020),(-.0115,.012)],-.0085,.0085,frame(a+V(.0,.004,-.034),V(1,0,0)),g,.002);O.append(cl);O.append(CY('dirpin',a+V(-.014,.004,-.032),a+V(.013,.004,-.032),.0050,g,16));O.append(CY('dir_col',a+V(0,.006,-.066),a+V(0,.007,-.076),.0098,g,22));O.append(CY('dir2',a+V(0,.006,-.066),a+V(-.004,.014,-.235),.0062,M['fi_grey2'],16))
    O.append(prism('dir_ptr',[(-.004,-.004),(-.030,-.008),(-.031,.006),(-.004,.004)],-.0015,.0015,frame(a+V(.004,.006,-.070),V(1,0,0)),M['alu'],.0008))
    return O

# ================================================================ Olvar gearbox: housing, top cover, side sheet
def gearbox(M):
    O=[];g,bk,iv=M['fi_greyw'],M['black'],M['ivory'];ge=M['fi_cast'];zt=1.2300;xl=.196;xr=-.268;f0,f1=1.150,2.192
    # housing: upper part with cast pockets along the left edge, lower part narrower
    up=prism('gb_up',[(-.205,1.030),(.248,1.030),(.255,1.060),(.255,1.215),(-.180,1.215),(-.205,1.200)],0,f1-f0-.015,frame(V(0,f0+.01,0),V(0,1,0)),ge,0)
    # frame local X runs to -x here, so the profile is written with x negated
    bevel(up,.010,3);sm(up,40);O.append(up)
    for i in range(5):   # pockets under the cover edge, as in 03/02
        F=2.112-.0600*i;p=BX('c',(.2050,F,1.196),(.028,.050,.030),None,.007,None,3);boolean(up,p)
    sm(up,40)
    lo=prism('gb_low',[(-.150,.690),(.170,.690),(.215,.740),(.225,1.040),(-.200,1.040),(-.195,.740)],0,f1-f0+.033,frame(V(0,f0+.047,0),V(0,1,0)),ge,.014,3);O.append(lo)
    for F in(1.28,1.52,1.76,2.0):
        O.append(prism('gb_rib',[(-.190,.690),(.202,.690),(.236,.740),(.246,1.040),(-.212,1.040),(-.207,.740)],-.008,.008,frame(V(0,F,0),V(0,1,0)),ge,.005,2))
    for s,x in((1,.212),(-1,-.262)): 
        for k in range(11): F=1.20+.095*k;O+=hexbolt('gbf',V(x-s*.004,F,1.0480),V(0,0,-1),g,.0125,True,rot=k)
        O.append(prism('gb_flange',[(-.012,-.012),(.012,-.012),(.012,.012),(-.012,.012)],0,f1-f0,frame(V(x-s*.008,f0+.01,1.040),V(0,1,0)),ge,.004,2))
    # lower side fittings on the right: pump cover, studs (hidden from most seats)
    for F,z,r in((1.95,.90,.075),(1.62,.92,.060),(1.35,.90,.070)):
        for s in(-1,1): x=-.215 if s<0 else .203;O.append(lathe('gb_cap',[(0,r),(.014,r),(.018,r-.004),(.018,r*.45),(.030,r*.42),(.032,0)],V(x,F,z),V(s,0,0),ge,40,35));O+=[b for p in ringpts(V(x+s*.0175,F,z),V(s,0,0),r-.012,6,.4) for b in hexbolt('gbc',p,V(s,0,0),g,.0085,False)]
    # top cover sheet with turned-down edge
    cv=BX('gb_cover',((xl+xr)/2,(f0+f1)/2+.002,zt+.0025),(xl-xr,f1-f0+.012,.005),g,0);cutc(cv,V(.0090,1.960,zt),V(0,0,1),.0440,.1,48);grid(cv,.035);wobble(cv,.0011,7,4);bevel(cv,.0012,2,50);sm(cv,35);O.append(cv);O.append(lathe('gb_well',[(-.0015,.0445),(-.045,.0445),(-.046,0)],V(.009,1.960,zt+.001),V(0,0,1),M['fi_shadow'],40,40))
    O.append(BX('gb_lip',(xr+.0015,(f0+f1)/2,zt-.0170),(.003,f1-f0,.038),g,.001));O.append(BX('gb_lipf',((xl+xr)/2,f1+.0060,zt-.014),(xl-xr,.003,.032),g,.001))
    e=cv
    # the engraved strip along the left edge and the ACHTUNG plate
    a,b=V(.1860,2.1700,zt+.0062),V(.2040,1.8930,zt+.0062);
    a,b=V(.1830,2.1690,zt+.0056),V(.1850,1.8920,zt+.0056);d=(b-a).normalized();L=(b-a).length;Mx=Matrix((d,V(0,0,1),d.cross(V(0,0,1)))).transposed().to_4x4();Mx.translation=(a+b)/2
    O.append(prism('olv_strip',[(-L/2,-.0035),(-L/2+.004,-.0068),(L/2-.004,-.0068),(L/2,-.0035),(L/2,.0035),(L/2-.004,.0068),(-L/2+.004,.0068),(-L/2,.0035)],0,.0014,Mx,M['fi_plate'],.0003,1))
    SM=Matrix.Translation((a+b)/2+V(0,0,.0015))@Matrix((-d,V(0,0,1),-(d.cross(V(0,0,1))))).transposed().to_4x4()
    for u,s in((-.115,'1-2-3-4'),(-.060,'5-6-7-8'),(-.026,'1-3-5-7'),(.030,'2-4-6-8'),(.060,'1-2-5-6'),(.116,'3-4-7-8')): O+=flatmark(text('olv_t',s,SM@Matrix.Translation((-u,0,0)),.0070,M['fi_silver'],.0002,width=.022))
    for u,s in((-.0875,'1'),(.0020,'2'),(.0880,'3')):
        O.append(prism('olv_d',[(-u-.0060,0),(-u,-.0048),(-u+.0060,0),(-u,.0048)],0,.00025,SM,M['fi_silver'],0));O.append(prism('olv_d2',[(-u-.0046,0),(-u,-.0037),(-u+.0046,0),(-u,.0037)],.0002,.00035,SM,M['fi_plate'],0));O+=flatmark(text('olv_n',s,SM@Matrix.Translation((-u,.0004,0)),.0065,M['fi_silver'],.0002))
        for sg in(1,-1): O.append(prism('olv_a',[(-u-sg*.0085,-.0006),(-u-sg*.0120,-.0006),(-u-sg*.0120,-.0020),(-u-sg*.0155,0),(-u-sg*.0120,.0020),(-u-sg*.0120,.0006),(-u-sg*.0085,.0006)][::sg],0,.00025,SM,M['fi_silver'],0))
    for t in(.012,.292,.52,.76,.988): O.append(dome('rv',a.lerp(b,t)+V(0,0,.0012),V(0,0,1),.0032,M['toolsteel'],.0014,14))
    AM=frame(V(.1330,2.1180,zt+.0056),V(0,0,1),up=(-1,0,0));AM=AM@Matrix.Rotation(-.05,4,'Y');h,w=.0240,.0500;c=.014
    O.append(prism('ach_plate',[(-w+c,-h),(w-c,-h),(w,-h+c),(w,h-c),(w-c,h),(-w+c,h),(-w,h-c),(-w,-h+c)],0,.0012,AM,M['fi_plate'],.0003,1));O+=flatmark(text('ach','ACHTUNG!',AM@Matrix.Translation((0,.0013,.0145)),.0125,M['fi_silver'],.0002,width=.058))
    O.append(strokes('ach_l',[(-.0400+.003*(i%2),.0400-.004*(i%3),.0040-.0058*i,.0026) for i in range(4)],AM,M['fi_engr'],.00135,seed=5))
    for x,z in((-w+.007,0),(w-.007,0),(-w+.016,h-.0045),(w-.016,h-.0045),(-w+.016,-h+.0045),(w-.016,-h+.0045)): O+=slotscrew('ps',AM@Vector((x,.0011,z)),V(0,0,1),M['toolsteel'],.0030,.0013,x*40)
    # spring clips and hinge lug of the cover (03/01, 03/04)
    for x,F in((-.176,2.018),(.060,1.905)):
        O.append(BX('clipb',(x,F,zt+.0060),(.052,.012,.0024),g,.0006));O.append(tube('clipw',[V(x-.007,F,zt+.007),V(x-.008,F,zt+.022),V(x-.003,F,zt+.030),V(x-.006,F,zt+.040),V(x,F,zt+.044),V(x+.006,F,zt+.040),V(x+.003,F,zt+.030),V(x+.008,F,zt+.022),V(x+.007,F,zt+.007)],.0022,g,8,.003))
    O.append(lathe('lug',[(-.012,.0060),(-.012,.0150),(.012,.0150),(.012,.0060)],V(-.203,2.095,zt+.018),V(1,0,0),g,24,40,True));O.append(BX('lugb',(-.203,2.095,zt+.0052),(.034,.030,.006),g,.0015))
    for x,F in((-.235,1.30),(-.235,1.62),(-.235,1.94),(.160,1.42),(.160,1.70)): O+=hexbolt('gbt',V(x,F,zt+.0045),V(0,0,1),g,.0105,True,rot=F)
    # big side sheet that closes the left side, bent plate bracket with its bolts, control wire with adjuster
    sh=slab('gb_side',[V(.2320,2.1790,1.1970),V(.2320,1.4300,1.1880),V(.2320,1.4300,.800),V(.2320,1.560,.760),V(.2320,2.1790,.760)],.0025,g,0);cutc(sh,V(.231,2.041,1.1805),V(1,0,0),.0040,.05,14);cutc(sh,V(.231,1.700,1.1705),V(1,0,0),.0040,.05,14);grid(sh,.04);wobble(sh,.0016,5,9);bevel(sh,.0008,1,50);sm(sh,30);O.append(sh)
    for F,z in((1.8570,1.1695),(1.470,1.160),(2.150,.800),(1.80,.790),(1.475,.840)): O+=hexbolt('gbs',V(.2315,F,z),V(1,0,0),M['fi_nut'],.0100,True,rot=F*9)
    O.append(BX('gb_end',(.2280,1.8765,1.2140),(.012,.022,.034),g,.002));O.append(BX('gb_step',(.2170,1.650,1.2100),(.045,.440,.046),g,.003))
    O.append(BX('brk_top',(.2120,2.1520,zt+.0085),(.044,.062,.0030),M['alu'],.0008));O.append(BX('brk_side',(.2345,2.1520,zt-.0230),(.0030,.062,.064),M['alu'],.0008));O+=hexbolt('brk',V(.2100,2.1640,zt+.0100),V(0,0,1),M['fi_nut'],.0085,True);O+=hexbolt('brk',V(.2355,2.1640,1.1880),V(1,0,0),M['fi_nut'],.0085,True)
    O.append(tube('ctrlw',[V(.198,2.232,1.2480),V(.224,2.186,1.2400),V(.2370,2.110,1.2230),V(.2385,2.030,1.2050)],.0011,M['bare'],8));w=V(.2385,2.030,1.2050);d=V(0,-1,-.16).normalized()
    O+=[CY('ctrl1',w,w+d*.010,.0050,M['fi_nut'],6,.0008),CY('ctrl2',w+d*.011,w+d*.019,.0056,M['fi_nut'],6,.0008),CY('ctrl3',w+d*.004,w+d*.026,.0034,M['brass'],14),CY('ctrl4',w+d*.026,w+d*.056,.0052,M['toolsteel'],16),CY('ctrl5',w+d*.040,w+d*.150,.0020,M['bare'],8)]
    O.append(tube('ctrlr',[V(.214,2.235,1.186),V(.2240,2.150,1.182),V(.2265,2.04,1.1800),V(.2265,1.93,1.182)],.0055,g,12));O.append(tube('ctrlr2',[V(.209,2.236,1.216),V(.2220,2.170,1.206),V(.2250,2.05,1.196),V(.2250,1.90,1.190)],.0042,g,12))
    for ch,F,z in(('R',2.3027,1.1148),('N',2.3093,1.0825),('F',2.3146,1.0525)): O+=flatmark(text('fnr',ch,frame(V(.2262,F,z),V(1,-.10,.03))@Matrix.Rotation(-.58,4,'Y'),.0245,M['white'],.0005))
    # casting between gearbox and steering unit that carries the letters
    bl=prism('gb_bell',[(-.225,.700),(.215,.700),(.245,.760),(.250,1.130),(.190,1.215),(-.190,1.205),(-.224,1.130),(-.235,.760)],0,.180,frame(V(0,2.235,0),V(0,1,0)),ge,.012,3);
    O.append(bl)
    for x,z in((.2235,1.150),(.2235,.96),(-.250,1.12),(-.250,.94)): O+=hexbolt('bellb',V(x,2.402,z),V(1 if x>0 else -1,0,0),g,.0125,True)
    return O

# ================================================================ steering unit L 600 C, across the nose
def steering(M):
    O=[];g,ge=M['fi_greyw'],M['fi_cast'];X=.545;aF,aZ=S.STEERING_UNIT
    CF=frame(V(0,0,0),V(1,0,0))    # local X = forward?, checked below: X = y x z = (1,0,0)x(0,0,1) = (0,-1,0) blender = +F
    q=lambda F,z:(F,z)
    arc=lambda cF,cz,r,a0,a1,n=12:[(cF+r*math.cos(math.radians(a0+(a1-a0)*k/n)),cz+r*math.sin(math.radians(a0+(a1-a0)*k/n))) for k in range(n+1)]
    pr=[(2.868,.7150)]+arc(2.862,.905,.190,-88,62,13)+[(2.905,1.150),(2.735,1.262),(2.7000,1.225),(2.785,1.135),(2.868,1.040)]
    rr_=[(2.420,.745),(2.560,.700),(2.880,.720),(2.895,1.100),(2.735,1.255),(2.640,1.268),(2.420,1.215)]
    r_=prism('st_rearbody',rr_,-.425,.425,CF,ge,.010,3);boolean(r_,BX('c',(.3550,2.4550,.8150),(.0960,.1500,.2500),None,.012,None,3));sm(r_,40);O.append(r_)
    for sx in(1,-1):
        O.append(prism('st_joint',[(2.405,.730),(2.555,.682),(2.840,.700),(2.850,1.120),(2.735,1.236),(2.640,1.285),(2.405,1.232)],min(sx*.400,sx*.428),max(sx*.400,sx*.428),CF,ge,.004,2))
        for F,z in((2.418,1.215),(2.418,1.110),(2.418,1.000),(2.418,.890),(2.418,.780),(2.520,1.248),(2.625,1.265),(2.500,.715),(2.620,.700)): O+=hexbolt('stjb',V(sx*.427,F+.010,z),V(sx,0,0),g,.0135,True,rot=F*9+z)
    b=prism('st_body',[q(*p) for p in pr],-X,X,CF,ge,0);
    # pockets between the ribs of the front half (04/19)
    n=7
    for k in range(n):
        x=-X+.06+(2*X-.12)*(k+.5)/n
        for a in(12,48):
            a_=math.radians(a);p=V(x,2.862+.190*math.cos(a_),.905+.190*math.sin(a_));o=V(0,math.cos(a_),math.sin(a_));boolean(b,boxo('c',frame(p,o),(.112,.045,.085),None,.010,2))
    bevel(b,.008,3);sm(b,45);O.append(b)
    for k in range(n+1): x=-X+.06+(2*X-.12)*k/n;[O.extend(hexbolt('stb',V(x,2.868+.192*math.cos(a),.905+.192*math.sin(a)),V(0,math.cos(a),math.sin(a)),g,.013,True,rot=k)) for a in(.52,1.15)]
    for s in(1,-1):   # bearing covers of the clutch shaft and the output flanges on the drive-shaft axis
        O.append(lathe('st_bear',[(-.004,.120),(.016,.120),(.020,.114),(.020,.080),(.030,.074),(.030,0)],V(s*X,2.862,.905),V(s,0,0),ge,56,35));O+=[h for p in ringpts(V(s*(X+.0195),2.862,.905),V(s,0,0),.099,8) for h in hexbolt('stb',p,V(s,0,0),g,.0105,False)]
        O.append(lathe('st_out',[(-.004,.105),(.012,.100),(.012,.058),(.022,.056),(.022,.1250),(.036,.1250),(.038,.1230),(.038,.066),(.044,.060),(.044,0)],V(s*.426,aF,aZ),V(s,0,0),ge,64,35));O+=[h for p in ringpts(V(s*(.426+.0375),aF,aZ),V(s,0,0),.108,12) for h in hexbolt('stf',p,V(s,0,0),M['bare'],.0120,False)]
    # long smooth cylinder under the foot of the driver plate, its end caps and the bolted joint behind it
    for a,b_,r in((-.235,.300,.0640),(.300,.452,.0560)): O.append(lathe('st_cyl',[(0,0),(0,r-.006),(.003,r),(b_-a-.003,r),(b_-a,r-.006),(b_-a,0)],V(a,2.560,1.2700),V(1,0,0),g,72,40))
    O.append(lathe('st_ring',[(0,.056),(0,.0665),(.004,.0690),(.020,.0690),(.024,.0665),(.024,.056)],V(.288,2.560,1.270),V(1,0,0),g,64,40));O.append(lathe('st_ring',[(0,.050),(0,.0600),(.003,.0620),(.013,.0620),(.016,.0600),(.016,0)],V(.452,2.560,1.270),V(1,0,0),g,64,40))
    O.append(lathe('st_glnd',[(0,.050),(.006,.050),(.008,.034),(.020,.036),(.022,.034),(.026,.034),(.028,.036),(.040,.034),(.042,.016),(.060,.016),(.062,.009),(.100,.009),(.101,0)],V(-.234,2.560,1.2700),V(-1,0,0),M['fi_oldbrass'],40,35))
    for x in(-.200,-.02): O.append(lathe('st_ring',[(0,.063),(0,.0675),(.002,.0690),(.014,.0690),(.016,.0675),(.016,.063)],V(x,2.560,1.270),V(1,0,0),g,64,40))
    O.append(BX('st_joint2',(-.02,2.478,1.232),(.82,.030,.060),ge,.007,None,3))
    for k in range(12):
        x=-.390+.0670*k;O+=hexbolt('stj',V(x,2.4635,1.236),V(0,-1,0),g,.0155,True,rot=k*2.1)
    for k in range(9): O+=hexbolt('stj2',V(-.36+.085*k,2.424,1.170-.02*(k%2)),V(0,-1,.1),g,.0165,True,rot=k)
    O.append(prism('st_rear',[(-.42,1.02),(.42,1.02),(.42,1.205),(-.42,1.205)],-.030,.012,frame(V(0,2.415,0),V(0,-1,0)),ge,.012,3))
    for x in(.300,-.330): O.append(BX('st_boss',(x,2.405,1.120),(.10,.055,.13),ge,.014,None,3));O+=hexbolt('stj3',V(x+.02,2.377,1.150),V(0,-1,0),g,.017,True);O+=hexbolt('stj3',V(x+.02,2.377,1.090),V(0,-1,0),g,.017,True)
    # lifting eye bolts
    for x,F in((.243,2.402),(-.194,2.350)):
        p=V(x,F,1.2300 if x>0 else 1.2210)
        if x>0: O.append(lathe('eyeboss',[(0,0),(0,.0290),(.060,.0260),(.092,.0215),(.0955,.0190),(.0955,0)],V(x-.004,F+.012,1.1305),V(.040,.120,1),ge,40,50))
        O.append(lathe('eye',[(.0058*math.sin(a),.0215+.0058*math.cos(a)) for a in np.linspace(0,2*math.pi,13)[:-1]],p+V(0,0,.030),V(1,-.5,0),M['toolsteel'],36,180,True));O.append(CY('eyes',p-V(0,0,.01),p+V(0,0,.010),.0085,M['toolsteel'],18));O.append(lathe('eyef',[(0,.0145),(.004,.0145),(.006,.0120),(.006,0)],p-V(0,0,.004),V(0,0,1),M['toolsteel'],24,40))
    # small lines, elbows and a filler on the left end, seen through the steering wheel
    O.append(lathe('st_fill',[(0,.030),(.020,.030),(.024,.036),(.034,.036),(.038,.031),(.038,0)],V(.455,2.462,1.205),V(.2,-.5,.85),g,36,38));O.append(CY('st_plug',V(.455,2.442,1.238),V(.456,2.436,1.248),.0125,M['fi_nut'],6,.002))
    O+=braid('st_pipe1',[V(.545,2.440,1.262),V(.563,2.405,1.215),V(.566,2.392,1.120),V(.558,2.388,1.020),V(.530,2.392,.930),V(.480,2.402,.830),V(.420,2.425,.730),V(.388,2.465,.640),V(.376,2.520,.585),V(.370,2.600,.570)],.0085,M['fi_rust'],.014);O.append(CY('st_un',V(.5648,2.4000,1.180),V(.5658,2.3950,1.150),.0135,g,6,.002));O.append(tube('st_pipe2',[V(.420,2.420,1.130),V(.425,2.384,1.070),V(.385,2.378,1.000),V(.310,2.380,.950),V(.270,2.392,.925),V(.250,2.430,.910)],.0060,M['copper'],12))
    O.append(lathe('st_pump',[(0,.052),(.060,.052),(.066,.046),(.066,.022),(.085,.020),(.086,0)],V(.440,2.395,1.030),V(0,-1,0),ge,40,35));O+=[h for p in ringpts(V(.440,2.330,1.030),V(0,-1,0),.037,6) for h in hexbolt('stp',p,V(0,-1,0),g,.0085,False)]
    O.append(BX('st_tag',(.3880,2.4005,1.0750),(.0450,.0060,.0300),M['fi_plate'],.0010));O+=[k for a in(-.018,.018) for k in slotscrew('ps',V(.3880+a,2.3972,1.0750),V(0,-1,0),M['toolsteel'],.0030,.0014,a*40)]
    for x in(-.36,.36): O.append(prism('st_foot',[(-.055,0),(.055,0),(.045,.036),(-.045,.036)],-.035,.035,frame(V(x,2.575,.7020),V(0,1,0)),ge,.008,2));O.append(BX('st_pad',(x,2.575,.6960),(.14,.10,.014),g,.004))
    return O

# ================================================================ disc brakes on both hull walls, shafts to the final drives
def brakes(M):
    O=[];g,ge=M['fi_greyw'],M['fi_cast'];F,z=S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z;x0,x1=.735,.870
    bm=bmesh.new();n=40;R=[];NR=n*4;prof=[(x1,.150),(x1,.232),(x1-.012,.244),(x0+.018,.246),(x0+.004,.234),(x0,.214),(x0+.002,.120),(x0+.010,.082)]
    for i in range(NR):
        a=2*math.pi*i/NR;rib=1. if i%4 in(0,1) else 0.;ring=[]
        for k,(x,r) in enumerate(prof):
            e=0 if k==0 else 1;rr_=r-(.011*(1-rib) if 0<k<5 else 0);xx=x+(.012*(1-rib) if k in(4,5,6) else 0);ring.append(bm.verts.new(V(xx,F+rr_*math.cos(a),z+rr_*math.sin(a))))
        R.append(ring)
    for i in range(NR):
        A,B=R[i],R[(i+1)%NR]
        for k in range(len(prof)-1): bm.faces.new((A[k],B[k],B[k+1],A[k+1]))
    bm.faces.new([r[0] for r in R]);bm.faces.new([r[-1] for r in R]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);d=obj('br_drum',bm,ge);bevel(d,.0018,1,35);sm(d,40);L=[d]
    L.append(lathe('br_hub',[(0,.090),(.012,.086),(.020,.070),(.026,.066),(.060,.064),(.064,.060),(.064,.046),(.090,.044),(.092,0)],V(x0+.012,F,z),V(-1,0,0),M['bare'],56,35));L+=[h for p in ringpts(V(x0-.0065,F,z),V(-1,0,0),.076,8) for h in hexbolt('brh',p,V(-1,0,0),M['toolsteel'],.0095,False)]
    for k in range(10):
        a=2*math.pi*(k+.5)/10;p=V((x0+x1)/2+.01,F+.246*math.cos(a),z+.246*math.sin(a));o=V(0,math.cos(a),math.sin(a));L.append(boxo('br_lug',frame(p,o,up=(1,0,0)),(.030,.020,.070),ge,.004));L+=hexbolt('brl',p+o*.009-V(.0,0,0),o,g,.0105,False,rot=k)
    # sheet guard band round the rear half, with its stiffening strips and bolts
    bm=bmesh.new();A=[];r0=.2720
    for i in range(41):
        a=math.radians(62+198*i/40);r=r0+.0014*math.sin(i*.9);A.append([bm.verts.new(V(x,F+(r+dr)*math.cos(a),z+(r+dr)*math.sin(a))) for x,dr in((x1+.012,0),(x0-.028,0),(x0-.028,.0035),(x1+.012,.0035))])
    for a,b in zip(A,A[1:]):
        for k in range(4): bm.faces.new((a[k],a[(k+1)%4],b[(k+1)%4],b[k]))
    bm.faces.new(A[0]);bm.faces.new(A[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);u=obj('br_guard',bm,g);bevel(u,.0012,1);sm(u,40);L.append(u)
    for deg in(100,150,205):
        a=math.radians(deg);p=V((x0+x1)/2-.01,F+(r0+.0045)*math.cos(a),z+(r0+.0045)*math.sin(a));o=V(0,math.cos(a),math.sin(a));L.append(boxo('br_strip',frame(p,o,up=(1,0,0)),(.026,.006,x1-x0+.036),g,.0018));L+=hexbolt('brs',p+o*.002-V(.055,0,0),o,g,.0085);L+=hexbolt('brs',p+o*.002+V(.05,0,0),o,g,.0085)
    for x in(.752,.774): L.append(prism('br_rib',[(2.4360,.860),(2.4660,.860),(2.4700,1.100),(2.4800,1.3520),(2.4540,1.3520),(2.4400,1.100)],x-.0025,x+.0025,frame(V(0,0,0),V(1,0,0)),g,.0012))
    for z_ in(.900,1.060,1.200,1.310): L+=[CY('br_ribb',V(.744,2.4500+.032*(z_-.9),z_),V(.782,2.4500+.032*(z_-.9),z_),.0085,g,6,.001)]
    # shaft: splined stub, double-joint sleeve
    L.append(CY('br_sh',V(.4600,F,z),V(.7300,F,z),.034,M['bare'],36,.002));L.append(CY('br_sl',V(.4700,F,z),V(.5300,F,z),.0600,M['toolsteel'],48,.004));L.append(CY('br_sh2',V(x1-.002,F,z),V(.905,F,z),.050,M['toolsteel'],36,.002))
    for k in range(16): p=ringpts(V(.660,F,z),V(1,0,0),.0345,16)[k];L.append(boxo('spl',frame(p,p-V(.660,F,z),up=(1,0,0)),(.006,.005,.044),M['bare'],.001,1))
    # brake arm, return spring, turnbuckle to the floor
    L.append(BX('br_arm',(.880,2.4650,.880),(.014,.110,.026),M['red'],.004));L.append(CY('br_armp',V(.858,2.424,.880),V(.895,2.424,.880),.0080,M['fi_nut'],18));L.append(prism('br_eye',circ(.018,20),-.007,.007,frame(V(.880,2.420,.880),V(1,0,0)),M['red'],.002))
    L.append(coil('br_spr',V(.880,2.452,.905),V(.888,2.456,1.045),.0095,.0018,22,M['toolsteel'],6));L.append(BX('br_sprl',(.892,2.457,1.060),(.018,.012,.024),g,.002))
    a,b=V(.880,2.420,.876),V(.868,2.262,.655);d=(b-a).normalized();l=(b-a).length;L.append(prism('br_cl',rr(.022,.040,.004,2),-.010,.010,frame(a+d*.018,V(1,0,0),up=d),g,.0015));L+=[CY('br_r1',a+d*.035,a+d*l*.42,.0068,M['copper'],16),CY('br_r2',a+d*l*.40,a+d*l*.44,.0110,M['fi_nut'],6,.001),CY('br_tb',a+d*l*.44,a+d*l*.80,.0115,g,20,.002),CY('br_r3',a+d*l*.80,b,.0068,g,16),prism('br_cl2',rr(.022,.034,.004,2),-.010,.010,frame(b-d*.010,V(1,0,0),up=d),g,.0015)];L.append(CY('br_tbh',a+d*l*.62-V(.0125,0,0),a+d*l*.62+V(.0125,0,0),.0032,M['fi_shadow'],10))
    R_=[]
    # left only: pull rod from the lever to the brake ring (03/03)
    a,b=V(.676,2.232,.985),V(.660,2.577,1.100);d=(b-a).normalized();R_+=[CY('br_pull',a,b,.0130,M['fi_lever'],26,.002),CY('br_puln',b-d*.050,b-d*.026,.0175,g,6,.0015),boxo('br_pulc',frame(b,d),(.026,.034,.030),g,.004),CY('br_pulp',b-V(.022,0,0),b+V(.022,0,0),.0080,M['fi_nut'],16),prism('br_ear',[(-.024,-.030),(.024,-.030),(.014,.020),(-.014,.020)],-.006,.006,frame(b+V(-.0,.018,-.008),V(1,0,0)),g,.002),CY('br_pula',a-V(.020,0,0),a+V(.020,0,0),.0070,M['fi_nut'],16)]
    # the short housing with the nut of 03/04 is the upper eye of the shock absorber: bay_in has it on its wall pin (04/20)
#c=V(-.7150,2.4100,1.1900);R_+=[lathe('br_hs',[(-.010,0),(-.010,.040),(.000,.045),(.006,.046),(.100,.046),(.104,.050),(.112,.050),(.112,.0)],c,V(-1,0,0),ge,40,35),lathe('br_hsc',[(0,.020),(.010,.020),(.012,.018),(.012,.0)],c+V(.0090,0,0),V(1,0,0),M['fi_nut'],24,35),lathe('br_pp',[(-.034,.030),(.012,.030),(.014,.028),(.014,.024),(-.040,.024),(-.040,0)],V(-.755,2.3900,1.0850),V(0,-.30,.95),ge,36,38)]
    cl=[(.000,.2685),(.0020,.2700),(.0060,.2690),(.0200,.2570),(.0340,.2270),(.0400,.1965),(.0460,.1950),(.0520,.1930),(.0530,.1740),(.0500,.1730),(.0480,.1920),(.0370,.1935),(.0310,.2245),(.0170,.2540),(.0000,.2660)]
    cr=[(.000,.2680),(.0020,.2695),(.1100,.2690),(.1400,.2600),(.1600,.2320),(.1690,.1800),(.1700,.1300),(.1670,.1290),(.1660,.1790),(.1570,.2300),(.1380,.2570),(.1090,.2660),(.0000,.2660)]
    for sg,pr_ in((1,cl),(-1,cr)):
        o=lathe('br_cover',pr_,V(sg*(x0-.026),F,z),V(-sg,0,0),M['fi_wornguard'],96,30,True);O.append(o);u_,r_,n_=(.0375,.2110,V(-sg*.75,.66,0)) if sg>0 else (.1625,.2180,V(.80,.60,0))
        for k in range(6): a=2*math.pi*(k+.35)/6;d_=V(0,math.cos(a),math.sin(a));O+=hexbolt('brcv',V(sg*(x0-.026-u_),F,z)+d_*r_,V(n_.x,0,0)+d_*abs(n_.y),g,.0085,True)
    return O+L+mirrored([o for o in L if not o.name.startswith('br_rib')])+R_      # the ribs stand on the left only: neither 03/04 nor 04/20 shows them on the right

# ================================================================ brake levers, cam gear on the floor, cross shaft, pedals
def lever(M,name):
    s=1 if name=='lever_l' else -1;x,F,z=LV[name];g,bs=M['grey'],M['fi_lever'];O=[]
    k=1 if s>0 else 0;u_=1 if s>0 else .80;e=[V(x,F+.004,z+.02),V(x-s*k*.008,F+.014,z+.085),V(x-s*k*.056,F+.030,z+.300*u_),V(x-s*k*.066,F+.026,z+.370*u_),V(x-s*k*.084,F-.004,z+.445*u_)]
    O.append(tube(name+'_t',e,.0140,bs,24));d=(e[-1]-e[-2]).normalized();O.append(tube(name+'_grip',[e[-1]-d*.112,e[-1]-d*.080,e[-1]-d*.040,e[-1]-d*.004],lambda t:.0166+.0005*math.cos(t*2*math.pi*11),M['fi_rub'],26,.003));O.append(dome(name+'_end',e[-1]-d*.0050,d,.0164,M['fi_rub'],.0120));O.append(lathe(name+'_col',[(0,.0145),(.0,.0185),(.0060,.0185),(.0070,.0170),(.0070,.0145)],e[-1]-d*.119,d,M['fi_grey2'],28,40,True))
    O.append(CY(name+'_boss',V(x-.040,F,z),V(x+.040,F,z),.0330,g,40,.004));O.append(CY(name+'_sock',V(x,F,z)+(e[1]-e[0]).normalized()*.022,V(x,F,z)+(e[1]-e[0]).normalized()*.078,.0215,g,30,.003));O.append(hexbolt('lvb',V(x+.0135,F+.0115,z+.050),V(1,0,0),M['fi_nut'],.0085)[0])
    return O
def linkage(M):
    O=[];g,ge,ft=M['fi_greyw'],M['fi_cast'],M['fi_nut'];F0=2.218;z0=.6400
    pl=BX('pad',(.695,F0,.531),(.300,.175,.030),g,0);boolean(pl,BX('c',(.695,F0,.531),(.215,.090,.1),None,.012,None,3));bevel(pl,.003,2);sm(pl,35);O.append(pl)
    for sx in(1,-1):
        for sf in(1,-1): O+=hexbolt('padb',V(.695+sx*.125,F0+sf*.0625,.5455),V(0,0,1),M['red'],.0150,True,rot=sx+sf)
    O.append(weld('padw',[V(.545,F0-.0885,.521),V(.545,F0+.0885,.521),V(.845,F0+.0885,.521),V(.845,F0-.0885,.521)],.010,g,3,True))
    for x in(.608,.782): O.append(prism('cam_ped',[(-.060,0),(.060,0),(.034,.075),(.030,.100),(-.030,.100),(-.034,.075)],-.018,.018,frame(V(x,F0,.545),V(1,0,0)),ge,.006,3))
    O.append(CY('cam_brg',V(.560,F0-.002,z0),V(.672,F0-.002,z0),.0480,ge,48,.005));O.append(CY('cam_brg2',V(.798,F0-.002,z0),V(.850,F0-.002,z0),.0400,ge,40,.004))
    for x in(.612,.826): O.append(lathe('oilring',[(0,.0145),(.0010,.0140),(.0012,0)],V(x,F0-.002,z0+(.0478 if x<.7 else .0398)),V(0,0,1),M['red'],24,60));O+=hexbolt('grease',V(x,F0-.002,z0+(.048 if x<.7 else .040)),V(0,0,1),ft,.0085,False)
    O.append(CY('xshaft',V(-.880,F0,z0),V(.340,F0,z0),.0225,g,32));O.append(CY('xshaft2',V(.400,F0,z0),V(.562,F0,z0),.0225,g,32))
    for x,a in((.352,1),(.392,-1)): O.append(CY('uj',V(x-.018,F0,z0),V(x+.018,F0,z0),.0310,g,36,.004))
    for d in(V(0,1,0),V(0,0,1)): O.append(CY('ujp',V(.372,F0,z0)-d*.036,V(.372,F0,z0)+d*.036,.0105,ft,20))
    O.append(CY('xend',V(-.900,F0,z0),V(-.862,F0,z0),.0400,g,36,.004));O.append(prism('xcam',[(-.03,-.02),(.052,-.012),(.056,.010),(-.02,.03)],-.008,.008,frame(V(-.862,F0+.01,z0),V(1,0,0)),g,.003))
    for p,q in((V(.655,F0-.020,.650),V(.655,F0-.300,.650)),(V(.520,F0+.030,.700),V(.420,F0+.330,.720))):   # adjusting rods with clevis ends
        d=(q-p).normalized();l=(q-p).length;O+=[CY('rod',p,q,.0062,g,14),CY('rodn',p+d*.050,p+d*.062,.0112,ft,6,.001),CY('rodt',p+d*.062,p+d*.125,.0100,g,18,.001)]
        for e in(p,q): O.append(boxo('clev',frame(e,d,up=(0,0,1)),(.022,.034,.022),g,.003));O.append(CY('clevp',e-d.cross(V(0,0,1)).normalized()*.016,e+d.cross(V(0,0,1)).normalized()*.016,.0055,ft,12))
    # pedals: clutch left, foot brake, accelerator right (no photo shows them: plain German pattern)
    O.append(CY('pedshaft',V(.300,2.440,.640),V(.700,2.440,.640),.0150,g,24))
    for x in(.310,.690): O.append(prism('pedbr',[(-.040,0),(.040,0),(.022,.118),(-.022,.118)],-.006,.006,frame(V(x,2.440,.540),V(1,0,0)),g,.002));O.append(BX('pedft',(x,2.440,.538),(.050,.100,.045),g,.003))
    for nm,x,w,h in(('clutch',.625,.100,.080),('brake',.500,.100,.080)):
        O.append(CY('pdb',V(x-.022,2.440,.640),V(x+.022,2.440,.640),.0260,g,30,.003));top=V(x,2.485,.872);O.append(tube('pda',[V(x,2.452,.655),V(x,2.505,.735),V(x,2.505,.820),top],.0115,g,18));PF=frame(top,V(0,-.86,.50))
        O.append(prism('pd_'+nm,rr(w,h,.010,4),-.004,.006,PF,M['fi_worngrey'],.0018));[O.append(prism('pdr',rr(w-.016,.0055,.001,1,0,-h/2+.0145+.0128*k),.005,.0095,PF,M['fi_worngrey'],.0012)) for k in range(5)]
        for sx in(1,-1): O.append(prism('pdl',[(sx*(w/2-.0035)-.0025,-h/2+.006),(sx*(w/2-.0035)+.0025,-h/2+.006),(sx*(w/2-.0035)+.0025,h/2-.006),(sx*(w/2-.0035)-.0025,h/2-.006)],.004,.017,PF,M['fi_worngrey'],.0012))
        O.append(coil('pds',V(x+.018,2.470,.690),V(x+.018,2.590,.665),.0100,.0018,16,M['toolsteel'],6))
    PF=frame(V(.3560,2.4250,.8200),V(0,-.86,.51));pd=prism('pd_gas',[(-.030,-.110),(.030,-.110),(.036,-.095),(.036,.080),(.022,.105),(-.022,.105),(-.036,.080),(-.036,-.095)],-.003,.005,PF,M['fi_worngrey'],.0015);O.append(pd)
    for k in range(11): O.append(prism('pdr',rr(.056,.0050,.001,1,0,-.090+.0165*k),.004,.0080,PF,M['fi_worngrey'],.0012))
    O.append(tube('pdga',[V(.356,2.445,.655),V(.356,2.462,.730),V(.356,2.440,.805)],.0090,g,16));O.append(CY('pdgb',V(.336,2.440,.640),V(.376,2.440,.640),.0220,g,26,.003));O.append(CY('pdh',PF@Vector((-.034,-.006,-.104)),PF@Vector((.034,-.006,-.104)),.0060,ft,14));O.append(tube('gasrod',[V(.330,2.462,.655),V(.264,2.33,.690),V(.254,2.20,.698),V(.258,2.10,.700),V(.268,1.60,.700),V(.268,1.18,.690)],.0050,g,12))
    return O

# ================================================================ driver's seat and stand, floor panel behind him
def zigzag(n,P0,P1,q0,q1,m,cols=4,k=6,ends=M_ if 0 else None):
    """flat wire springs across a frame: P0..P1 one side rail, q0..q1 the other"""
    O=[]
    for c in range(cols):
        t=(c+.5)/cols;a,b=P0.lerp(P1,t),q0.lerp(q1,t);ax=(P1-P0).normalized();w=.030;d=(b-a);pts=[a]
        for i in range(k):
            u=(i+.5)/k;s=1 if i%2 else -1;m_=a+d*u;pts+=[m_+ax*s*w*.75-d*.018,m_+ax*s*w-d*.0,m_+ax*s*w*.55+d*.012,m_+ax*s*w*.62-d*.03+d*.055]
        pts.append(b);O.append(tube(n,pts,.0016,m,6,.006))
        for e,o in((a,-1),(b,1)): O.append(tube(n+'h',[e-d.normalized()*o*-.006,e+d.normalized()*o*.006+Vector((0,0,.012)),e+d.normalized()*o*.016,e+d.normalized()*o*.006-Vector((0,0,.012)),e-d.normalized()*o*-.005],.0015,m,6,.004))
    return O
def seat(M):
    O=[];g,tb,xs=M['grey'],M['fi_tube'],S.SEAT_DRIVER[0];Fc=2.160;zr=.7900;fl=.517
    # stand: two inverted-U side plates with flanged tops, joined by two arched tubes with gussets
    for s in(1,-1):
        x=xs+s*.150;Mx=frame(V(x,Fc,0),V(1,0,0));zf=fl+.066
        sd=[(-.222,zf),(-.172,zf),(-.166,zf+.075),(-.150,zf+.105),(-.118,zf+.120),(.118,zf+.120),(.150,zf+.105),(.166,zf+.075),(.172,zf),(.222,zf),(.238,zf+.085),(.2375,zr),(-.2375,zr),(-.238,zf+.085)]
        p=prism('stand',sd,-.0025,.0025,Mx,g,.0010);O.append(p);tp=BX('standt',(x-s*.018,Fc,zr-.0012),(.040,.475,.0045),g,0)
        for k in range(5):
            for t in(-1,1): F=Fc+t*(.0775+.030*k);cutc(tp,V(x-s*.018,F,zr),V(0,0,1),.0060 if t<0 else .0052,.05,16)
        bevel(tp,.0009,1);sm(tp,30);O.append(tp)
        for F in(S.TURRET_F+2.071,S.TURRET_F+1.686):
            ft=prism('standf',rr(.040,.074,.012,4),0,.005,frame(V(x+s*.019,F+(-.012 if F>2.2 else .012),zf-.0015),V(0,0,1),up=(0,1,0)),g,.001);O.append(ft);O.append(BX('spacer',(x+s*.019,F,fl+.0445),(.046,.075,.041),g,.003));O.append(BX('pad',(x+s*.019,F,fl+.012),(.058,.105,.026),M['red'],.003));O+=hexbolt('sfb',V(x+s*.019,F,zf+.0035),V(0,0,1),M['fi_nut'],.0135,True,rot=F)
    for F in(Fc-.150,Fc+.150):
        O.append(tube('standtube',[V(xs-.150,F,zr-.050),V(xs-.120,F,zr-.035),V(xs-.055,F,zr-.016),V(xs+.055,F,zr-.016),V(xs+.120,F,zr-.035),V(xs+.150,F,zr-.050)],.0165,g,22))
        for s in(1,-1):
            t=1 if F>Fc else -1;q=[V(xs+s*.149,F-t*.012,zr-.010),V(xs+s*.149,F-t*.075,zr-.010),V(xs+s*.075,F-t*.012,zr-.010)];sl=slab('gus',q if (q[1]-q[0]).cross(q[2]-q[0]).z>0 else q[::-1],.004,g,.0008,1);O.append(sl)
    # pan: bent tube, zig-zag wire springs, leather cushion
    zp=.8350;hw=.165;f0,f1=1.905,2.300;U=[V(xs-hw,f0,zp-.002),V(xs-hw,f0+.10,zp-.012),V(xs-hw,f0+.24,zp+.004),V(xs-hw,f1-.055,zp+.012),V(xs-hw+.012,f1-.012,zp+.004),V(xs-hw+.050,f1,zp-.004)];U=U+[V(2*xs-v.x,-v.y,v.z) for v in U[::-1]];O.append(tube('pantube',U,.0125,tb,18,.012))
    for s in(1,-1):
        O.append(CY('panleg',V(xs+s*.150,2.255,zr-.001),V(xs+s*.156,2.268,zp+.006),.0070,g,14));O.append(CY('panleg',V(xs+s*.150,1.985,zr-.001),V(xs+s*.160,1.995,zp-.010),.0070,g,14));O.append(CY('hinge',V(xs+s*(hw-.014),1.895,zp-.002),V(xs+s*(hw+.018),1.895,zp-.002),.0210,g,30,.003));O+=hexbolt('hgb',V(xs+s*(hw+.0175),1.895,zp-.002),V(s,0,0),M['toolsteel'],.0105)
    O.append(CY('hrod',V(xs-hw,1.895,zp-.002),V(xs+hw,1.895,zp-.002),.0080,g,18));O.append(tube('clamp',[V(xs+hw+.016,1.895,zp-.002),V(xs+hw+.020,1.930,zp+.004),V(xs+hw+.022,2.010,zp+.020),V(xs+hw+.022,2.050,zp+.018)],.0055,g,12))
    O+=zigzag('zs',V(xs-hw+.01,1.96,zp-.010),V(xs-hw+.01,2.265,zp+.008),V(xs+hw-.01,1.96,zp-.010),V(xs+hw-.01,2.265,zp+.008),M['toolsteel'])
    c=BX('cushion',(xs,2.100,zp+.030),(.330,.375,.052),M['leather'],0);grid(c,.016);bevel(c,.0,1) if 0 else None
    for v in c.data.vertices:
        u=(v.co.x-xs)/.165;w=(-v.co.y-2.100)/.1875;e=max(abs(u),abs(w));r=min(1,max(0,(1-e)/.18))
        if v.co.z>zp+.030: v.co.z+=.010*r**.5-.0040*math.exp(-((abs(u)-.5)**2)/.004)-.0035*(1 if abs(w+.05)<.03 else 0)-.012*(1-r)**2
        else: v.co.z+=.006*(1-r)
        k=1-.05*max(0,(abs(u)*abs(w)-.75)*4);v.co.x=xs+(v.co.x-xs)*k
        v.co.z+=.004*w*abs(w)*0
    wobble(c,.0028,17,3);sm(c,60);O.append(c)
    O.append(tube('piping',[V(xs+.163*math.copysign(min(1,abs(math.cos(a))*1.32),math.cos(a)),2.100+.186*math.copysign(min(1,abs(math.sin(a))*1.32),math.sin(a)),zp+.045) for a in np.linspace(0,2*math.pi,33)[:-1]],.0032,M['leather'],8,.012,closed=True))
    # back: tube frame with rounded top corners, leaning 11 deg, springs, canvas sheet, worn pad in front
    BM=frame(V(xs+.012,1.895,zp),V(0,math.cos(math.radians(14)),math.sin(math.radians(14))));bp=lambda a,h,o=0:BM@Vector((a,o,h));w=.131;H=.418
    O.append(tube('backtube',[bp(-.153,.005),bp(-.150,.08),bp(-w,H-.090),bp(-w+.020,H-.018),bp(-w+.075,H),bp(w-.075,H),bp(w-.020,H-.018),bp(w,H-.090),bp(.150,.08),bp(.153,.005)],.0135,tb,20,.010));O+=zigzag('zb',bp(-w+.01,.07),bp(-w+.01,H-.055),bp(w-.01,.07),bp(w-.01,H-.055),M['toolsteel'],4,6)
    b=prism('backcloth',rr(2*w-.030,H-.090,.030,5,0,H/2+.012),.004,.007,BM,M['fi_tan'],0);grid(b,.02);wobble(b,.004,9,6);sm(b,60);O.append(b)
    k=prism('backpad',rr(2*w-.018,H-.045,.040,6,0,H/2+.010),.012,.050,BM,M['leather'],0);grid(k,.018)
    for v in k.data.vertices:
        l=BM.inverted()@v.co;a,h=l.x/(w-.009),(l.z-H/2-.010)/(H/2-.022);r=max(abs(a),abs(h));e=min(1,max(0,(1-r)/.22));v.co+=(BM.to_3x3()@Vector((0,1,0)))*((.012*e**.5-.012*(1-e)**2-.004*math.exp(-((abs(a)-.42)**2)/.004)) if l.y>.03 else 0)
    wobble(k,.0025,16,8);sm(k,60);O.append(k)
    return O
def floorpanel(M):
    """single low panel behind the driver: rear flat, front bent down, lift-out hatch, oil-can strips, headset box"""
    O=[];g,t=M['grey'],M['tread'];x0,x1=.335,.878;R=1.300;B=1.560;E=1.840;z=.8450;dz=(E-B)*math.tan(math.radians(6));zz=lambda F:z if F<=B else z-(F-B)*math.tan(math.radians(6))
    pl=[(x0,R),(x1,R),(x1,E-.075),(x1-.145,E-.075),(x1-.145,E),(x0+.040,E),(x0+.040,E-.055),(x0,E-.085)]
    bm=bmesh.new();A=[bm.verts.new(V(x,F,z)) for x,F in pl];C=[bm.verts.new(V(x,F,z-.003)) for x,F in pl];n=len(pl);bm.faces.new(A);bm.faces.new(C)
    for i in range(n): bm.faces.new((A[i],A[(i+1)%n],C[(i+1)%n],C[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('lowpanel',bm,g);boolean(o,BX('c',(.615,1.4850,z),(.336,.286,.05),None,0));boolean(o,BX('c',(.432,1.615,z),(.050,.178,.08),None,0));bmesh_cut=bmesh.new();bmesh_cut.from_mesh(o.data);bmesh.ops.bisect_plane(bmesh_cut,geom=bmesh_cut.verts[:]+bmesh_cut.edges[:]+bmesh_cut.faces[:],plane_co=V(0,B,0),plane_no=V(0,1,0));bmesh_cut.to_mesh(o.data);bmesh_cut.free();grid(o,.035)
    for v in o.data.vertices: v.co.z+=zz(-v.co.y)-z
    wobble(o,.0014,7,2);bevel(o,.0008,1,50);sm(o,28);O.append(o)
    h=BX('hatch',(.615,1.4850,z-.0012),(.330,.280,.003),t,0)
    for x in(.500,.532,.700,.732): cutc(h,V(x,1.5300,z),V(0,0,1),.0115,.05,20)
    grid(h,.03);wobble(h,.0010,8,5);bevel(h,.0008,1,50);sm(h,28)
    for v in h.data.vertices: v.co.z+=max(0,z*0+(zz(-v.co.y)-z))
    for v in h.data.vertices: v.co.z+=zz(-v.co.y)-z
    O.append(h);O.append(BX('hatchbin',(.615,1.485,z-.0660),(.332,.282,.112),M['fi_shadow'],.002));O.append(BX('flip',(.6065,R+.0010,z+.012),(x1-x0,.003,.026),g,.001))
    for x in(x0+.012,x1-.012,.43,.80): O.append(prism('lbar',[(1.320,z-.044),(1.560,z-.044),(1.755,zz(1.755)-.044),(1.755,zz(1.755)-.0050),(1.560,z-.0050),(1.320,z-.0050)],-.002,.002,frame(V(x,0,0),V(1,0,0)),g,.001))
    cx,cF=.770,1.345;el=[V(cx+.047*math.cos(a),cF-.020+.026*math.sin(a)*1.0,z+.028) for a in np.linspace(0,2*math.pi,29)[:-1]]
    st=prism('oilstrip',[(.047*math.cos(a),.026*math.sin(a)) for a in np.linspace(0,2*math.pi,33)[:-1]],0,.012,frame(V(cx,cF,z+.020),V(0,0,1),up=(0,1,0)),g,0);boolean(st,prism('c',[(.0450*math.cos(a),.024*math.sin(a)) for a in np.linspace(0,2*math.pi,33)[:-1]],-.1,.1,frame(V(cx,cF,z+.020),V(0,0,1),up=(0,1,0)),None));sm(st,40);O.append(st)
    for s in(1,-1): O.append(BX('oilleg',(cx+s*.0460,cF,z+.012),(.0022,.012,.030),g,.0005))
    hb=BX('headset',(x0+.046,1.420,z+.091),(.088,.170,.182),g,.004,None,3);O.append(hb);O.append(BX('hslid',(x0+.046,1.420,z+.1840),(.092,.174,.010),g,.003));O.append(CY('hshin',V(x0+.001,1.340,z+.180),V(x0+.001,1.500,z+.180),.0035,g,12));O+=toggle(M,V(x0+.0910,1.420,z+.168),V(1,0,0),.055)
    # legs carrying the panel on the floor frames
    for x in(x0+.02,x1-.02):
        for F in(1.482,1.678): O.append(BX('pleg',(x+(.022 if x<.5 else 0),F,(z+.517)/2-.01),(.030,.004,z-.517-.01),g,.001))
    return O
def toggle(M,p,out,L=.075,m=None):
    """spring toggle latch: base, lever, wire loop, hook"""
    m=m or M['fi_grey2'];Mx=frame(p,out);O=[prism('tgb',rr(.022,L*.34,.002,2,0,-L*.55),0,.003,Mx,m,.0006),prism('tgl',[(-.0080,-L*.95),(.0080,-L*.95),(.0095,-L*.40),(.0070,-L*.30),(-.0070,-L*.30),(-.0095,-L*.40)],.003,.0085,Mx,m,.0014),prism('tgh',rr(.016,.012,.002,2,0,.006),0,.007,Mx,m,.0015)]
    O.append(tube('tgw',[Mx@Vector(q) for q in((-.0060,.007,-L*.45),(-.0062,.0085,-L*.1),(-.0050,.0088,.010),(0,.0088,.0125),(.0050,.0088,.010),(.0062,.0085,-L*.1),(.0060,.007,-L*.45))],.0014,M['bare'],8,.004))
    for z in(-L*.68,-L*.46): O.append(dome('tgr',Mx@Vector((0,.003,z)),Mx.to_3x3()@Vector((0,1,0)),.0022,m,.0012,10))
    return O

# ================================================================ bin K, gyro compass, left wall of the driver's bay
FO=V(0,1,0)                                                                        # forwards
def fill_lathe(*a,**k): return lathe(*a,**k)
def rnd(M,x,F,z,he,a):
    """8.8 cm round, base at F, nose forward"""
    L=[];p=V(x,F,z);c=M['fi_case'];sh=M['black']
    L.append(lathe('rd_case',[(.0022,0),(.0022,.0165),(.0002,.0175),(.0002,.0535),(.0022,.0559),(.0045,.0559),(.0055,.0550),(.0062,.0520),(.0085,.0494),(.0110,.0494),(.0135,.0515),(.10,.0512),(.25,.0506),(.42,.0498),(.462,.0494),(.488,.0470),(.500,.0463),(.566,.0461),(.5695,.0466),(.5710,.0460),(.5710,.0440),(.560,.0436)],p,FO,c,56,40))
    L.append(lathe('rd_prim',[(.0030,0),(.0030,.0145),(.0016,.0160)],p,FO,M['brass'],28))
    b=[(.560,0),(.560,.0436),(.627,.0440),(.660,.0440)]
    L.append(lathe('rd_shell',b+([(.70,.0432),(.74,.0410),(.78,.0376),(.82,.0330),(.850,.0285),(.8685,.0252),(.8700,.0240),(.8725,.0247),(.8905,.0205),(.905,.0172),(.918,.0126),(.927,.0088),(.932,0)] if he else [(.690,.0428),(.7180,.0405),(.7200,.0394),(.735,.0386),(.775,.0340),(.810,.0275),(.840,.0190),(.858,.0110),(.867,.0040),(.869,0)]),p,FO,sh,56,40))
    L.append(lathe('rd_lip',[(.5675,.0430),(.5675,.0464),(.5690,.0471),(.5706,.0471),(.5716,.0464),(.5716,.0430)],p,FO,M['fi_lip'],64,50))
    return L
def bin_k(M):
    O=[];iv=M['ivory'];wd=M['wood'];x0,x1,F0,F1,_,zt=S.BIN_K;zb=lambda F:flo(F)+.003;t=.002;xf=x0;Fd0,Fd1=1.560,2.280
    # front sheet (faces the driver) with the opening, rear end, lid; edges folded
    sp=frame(V(xf,0,0),V(1,0,0));q=lambda F,z:(F,z)         # local X = +F for out=+x
    zs=1.402
    out=[(F0,zb(F0)),(F1+.018,zb(F1)),(F1-.036,zt),(F0,zt)]
    r=.028;hole=[(Fd0,zs),(Fd1,zs),(Fd1,zt-.028-r)]+[(Fd1-r+r*math.cos(a),zt-.028-r+r*math.sin(a)) for a in(.4,.8,1.2)]+[(Fd1-r,zt-.028),(Fd0+r,zt-.028)]+[(Fd0+r-r*math.sin(a),zt-.028-r+r*math.cos(a)) for a in(.4,.8,1.2)]+[(Fd0,zt-.028-r)]
    f=prism('k_front',out,0,t,sp,iv,0);boolean(f,prism('c',hole,-.05,.05,sp,None));grid(f,.04);wobble(f,.0009,7,4);bevel(f,.0008,1,50);sm(f,28);O.append(f)
    O.append(tube('k_lip',[V(xf+.001,F,z) for F,z in hole],.0032,iv,10,closed=True,smooth=False))
    tp=BX('k_top',((x0+x1)/2,(F0+F1-.03)/2,zt),(x1-x0,F1-.03-F0,t),iv,0);grid(tp,.05);wobble(tp,.0010,6,3);sm(tp,28);O.append(tp)
    O.append(prism('k_rear',[(x0-(x0+x1)/2,zb(F0)),(x1-(x0+x1)/2,zb(F0)),(x1-(x0+x1)/2,zt),(x0-(x0+x1)/2,zt)],0,t,frame(V((x0+x1)/2,F0,0),V(0,1,0)),iv,.0006))
    O.append(BX('k_floor',((x0+x1)/2,(F0+F1)/2,zb(1.95)+.004),(x1-x0-.004,F1-F0-.02,.003),iv,.0006,Matrix.Rotation(-math.atan(.0667),4,'X')))
    # four frame posts of U section with cut-outs, three cradle rails each, on either end of the opening
    for F in(1.585,1.880,2.210):
        for x in((x0+.014,x1-.012) if F<2 else (x1-.012,)): O.append(BX('k_post',(x0+.0060 if x<x0+.1 else x1-.0078,F,(zb(F)+zt)/2),(.0085 if x<x0+.1 else .0120,.034,zt-zb(F)-.004),iv,.002))
        for k in range(3):
            z=1.4330+.1090*k-.0560;w=x1-x0-.020;tp_=[(-w/2,-.004)]
            for c in(-.0640,.0600): tp_+=[(c+.0525*math.sin(a),.0545-.0525*math.cos(a)) for a in np.linspace(-.92,.92,13)]
            tp_+=[(w/2,-.004)];dn_=[(a,-.004-(b+.004)) for a,b in tp_] if k else [(-w/2,zb(F)+.004-z),(w/2,zb(F)+.004-z)]
            dn_=[(a,b if k==0 else min(b,-.0018 if abs(b+.0540-0)<0 else b)) for a,b in dn_];pr=tp_+dn_[::-1];pr=[p_ for j_,p_ in enumerate(pr) if j_ not in((len(tp_),len(pr)-1) if k else ())]
            cr=prism('k_cradle',pr,-.016,.016,frame(V((x0+x1)/2,F,z),V(0,1,0)),wd if F<2.2 else iv,.0015);O.append(cr)
    for k in(1,2):   # ivory rails along the row and the small snap clamps on their front edge
        z=1.4330+.1090*k-.0630;O.append(BX('k_rail',(x0+.009,(Fd0+2.215)/2,z),(.014,2.215-Fd0+.02,.024),iv,.0025))
        for F in(1.700,2.020):
            O.append(BX('k_snap',(x0+.0015,F,z+.004),(.004,.030,.034),iv,.001));O.append(CY('k_snapr',V(x0-.002,F-.024,z+.018),V(x0-.002,F+.024,z+.018),.0085,M['fi_rub'],16));[O.append(ball('k_snapb',V(x0-.002,F+d,z+.018),.0100,iv,16)) for d in(-.026,.026)]
        for F in(1.62,1.95,2.17): O.append(dome('rv',V(x0+.002,F,z),V(-1,0,0),.0040,iv,.0025,12))
    for k in(1,2):
        for i,x in enumerate((x0+.0660,x0+.1900)): O+=rnd(M,x+.0,1.5800-.0075*(k-1)-.004*i,1.4330+.1090*k,False,0)
    # door: three leaves with piano hinges, lying open on the sponson floor
    hz=1.4005;pt=[(x0-.003,hz)];Fm=(Fd0+Fd1)/2;L=Fd1-Fd0+.012;fz=lambda x,F=Fm:flo(F)
    P=[V(x0-.0035,Fm,hz),V(x0-.052,Fm,flo(Fm)+.0135+.006),V(x0-.150,Fm,flo(Fm)+.0065),V(x0-.300,Fm,flo(Fm)+.0052)]
    for i,(a,b) in enumerate(zip(P,P[1:])):
        d=(b-a);w=d.length;d.normalize();FF=V(0,1,.0667 if i else .034).normalized();n=d.cross(FF).normalized();n=n if n.z>0 else -n;Mx=Matrix((FF,n,FF.cross(n))).transposed().to_4x4();Mx.translation=(a+b)/2
        o=boxo('k_leaf',Mx,(L,.0020,w-.005),iv,0);grid(o,.025)
        if i==2:
            for v in o.data.vertices:
                l=Mx.inverted()@v.co
                for k in(-1,0,1): v.co+=n*(.0045*math.exp(-((l.x-k*.215)**2+0)/.00012)*(1 if abs(l.z)<.052 else 0))
        wobble(o,.0011,8,5+i);bevel(o,.0006,1,60);sm(o,40);O.append(o);O.append(CY('k_pin',a-FF*L/2+n*.002,a+FF*L/2+n*.002,.0030,iv,10))
        for k in range(23): c=a+FF*(L*(k+.5)/23-L/2)+n*.002;O.append(CY('k_kn',c-FF*L/52,c+FF*L/52,.0042,iv,12,.0008))
    e=P[3];FF=V(0,1,.0667).normalized();O.append(CY('k_edge',e-FF*L/2,e+FF*L/2,.0040,iv,10))
    for s in(-.24,.24): O+=toggle(M,P[2].lerp(P[3],.86)+FF*s+V(0,0,.0035),V(0,0,1),.050,iv)
    O+=[BX('k_catch',(x0-.003,Fm+s,zt-.014),(.006,.026,.018),iv,.0015) for s in(-.24,.24)]
    return O
def gyro(M):
    O=[];iv,b,pl=M['ivory'],M['fi_gyro'],M['fi_silver'];C=V(1.045,2.3390,1.5720);out=V(-.14,-1,.02).normalized();G=frame(C,out)    # local X = driver's left
    W=.195/800;u=lambda x,y:(-(x-447)*W,(600-y)*W)               # detail photo 03/25: pixels -> metres
    q=lambda x,y,h=0:G@Vector((u(x,y)[0],h,u(x,y)[1]));PLm=lambda x,y,h=0:G@Matrix.Translation((u(x,y)[0],h,u(x,y)[1]))
    P=lambda L:[u(*p) for p in L]
    body=[(222,182),(684,182),(760,245),(850,405),(848,500),(778,700),(772,945),(640,930),(565,1030),(325,1030),(255,935),(110,932),(108,712),(40,520),(45,410),(130,240)]
    o=prism('gy_body',P(body),-.100,0,G,b,.0022,2);O.append(o)
    o=prism('gy_hood',P([(224,184),(682,184),(682,600),(610,684),(300,684),(224,606)]),-.002,.0085,G,b,0);boolean(o,prism('c',P([(300,322),(600,322),(600,490),(300,490)]),-.02,.03,G,None));bevel(o,.0012,1);sm(o,30);O.append(o)
    O.append(prism('gy_front',P([(268,690),(612,690),(652,770),(655,860),(565,1022),(325,1022),(235,890),(232,790)]),-.002,.0060,G,b,.0018))
    fr=prism('gy_white',rr(376*W,238*W,.0030,3,*u(450,397)),.0080,.0108,G,b,0);boolean(fr,prism('c',rr(300*W,166*W,.0035,3,*u(448,406)),0,.05,G,None));bevel(fr,.0009,1);sm(fr,30);O.append(fr)
    O.append(prism('gy_s1',P([(296,322),(602,322),(602,415),(296,415)]),.0010,.0030,G,M['fi_gydial'],0));O.append(prism('gy_s2',P([(296,415),(602,415),(602,492),(296,492)]),.0010,.0030,G,M['fi_orange'],0))
    for x,s in((355,'11'),(482,'10')): O+=[text('gt',s,PLm(x,362,.0031),44*W*1.38,M['ink'],.0003)]
    for x,s in((408,'4'),(551,'3')): O+=[text('gt',s,PLm(x,464,.0031),40*W*1.38,M['ink'],.0003)]
    def tk(x,y0,y1,w,m): o=prism('gtick',P([(x-w,y0),(x+w,y0),(x+w,y1),(x-w,y1)]),.0030,.0033,G,m,0,smooth=0);o['front']=tuple(out);O.append(o)
    for i,x in enumerate((318,350,381,413,447,483,517,549,580)): tk(x,388 if i%2 else 396,412,4,M['ink']);tk(x+(-5 if i<4 else -3),416,438 if i%2 else 428,3.2,M['ink'])
    O.append(CY('gy_hair',q(448,325,.0068),q(448,487,.0068),.0003,M['ink'],6,0));O.append(prism('gy_glass',rr(300*W,166*W,.0035,3,*u(448,406)),.0074,.0078,G,M['fi_clear'],0)) if 0 else None
    # windows, knobs
    O.append(lathe('gy_red',[(0,.0165),(.0042,.0160),(.0050,.0145),(.0050,.0085),(.0030,.0080),(.0030,0)],q(150,440),out,M['blackgloss'],40,40));O.append(CY('gy_redg',q(150,440,.001),q(150,440,.0036),.0078,M['fi_dialw'],30))
    O.append(lathe('gy_fest',[(0,.0168),(.0060,.0162),(.0072,.0146),(.0072,.0112),(.0040,.0105),(.0040,0)],q(720,665),out,M['blackgloss'],40,40));O.append(CY('gy_festg',q(720,665,.001),q(720,665,.0046),.0098,M['white'],30));O.append(text('gt','Fest',PLm(722,656,.0048),36*W*1.35,M['ink'],.0003))
    kc=q(440,842);O.append(lathe('gy_k1',[(.004,.0260),(.0085,.0255),(.0095,.0235),(.0095,0)],kc,out,b,60,40));sk=lathe('gy_k2',[(.0090,.0232),(.0250,.0222),(.0290,.0195),(.0315,.0140),(.0318,.0128),(.0300,.0122),(.0300,0)],kc,out,M['blackgloss'],72,35)
    for v in sk.data.vertices:
        l=G.inverted()@v.co;c0=G.inverted()@kc;dx,dz=l.x-c0.x,l.z-c0.z;r=math.hypot(dx,dz)
        if l.y<.024 and r>.02: k=1-.05*max(0,math.cos(math.atan2(dz,dx)*18));v.co=G@Vector((c0.x+dx*k,l.y,c0.z+dz*k))
    sm(sk,40);O.append(sk);O.append(dome('gy_k3',kc+out*.0300,out,.0123,M['fi_fuse2'],.0040,36))
    for x,y in((192,230),(254,212),(650,214),(708,234),(92,583),(796,590),(190,908),(690,916),(312,765),(572,766),(310,914),(568,918),(300,646),(597,648),(324,245),(580,246),(293,542),(602,543)):
        h=.0085 if(224<x<682 and y<684) else .006 if y>700 and 232<x<655 else 0;big=y<=240 or y in(583,590,908,916,765,766,914,918,646,648);O+=slotscrew('gys',q(x,y,h),out,M['toolsteel'],(.0050 if big and y not in(245,246) else .0034),.0016,x*.13)
    O.append(lathe('gy_topsc',[(0,.0055),(.0025,.0050),(.0032,.0025),(.0032,0)],q(450,210,.0085),out,M['toolsteel'],20,40))
    for x,y in((383,600),(446,566),(511,601)): O.append(CY('gy_dot',q(x,y,.0082),q(x,y,.0092),.0022,M['inkwhite'],12,.0003))
    O+=[text('gt','2444',PLm(170,823,.0002),36*W*1.4,M['inkwhite'],.0003)]
    up=(G.to_3x3()@Vector((0,0,1)));sd=(G.to_3x3()@Vector((-1,0,0)));t=q(455,182,-.022)      # top knob, side knobs, switch, plug
    O.append(lathe('gy_tk0',[(-.002,.0200),(.0045,.0195),(.0055,.0170),(.0055,.0100),(.0130,.0098),(.0135,0)],t,up,M['toolsteel'],30,40));tk_=lathe('gy_tk',[(.0125,.0100),(.0145,.0175),(.0165,.0190),(.0215,.0195),(.0245,.0180),(.0250,.0125),(.0300,.0110),(.0335,.0070),(.0345,0)],t,up,M['toolsteel'],80,40);O.append(tk_)
    for v in tk_.data.vertices:
        d=v.co-t;h=d.dot(up);r=d-up*h
        if r.length>.015: a=math.atan2(r.dot(sd),r.dot(out));v.co-=r*.09*max(0,math.cos(a*10))
    for x in(330,578): O.append(CY('gy_cap',q(x,183,-.022),q(x,161,-.022),.0122,M['toolsteel'],36,.001))
    O.append(CY('gy_l',q(44,432,-.030),q(16,432,-.030),.0125,M['toolsteel'],36,.001));O.append(CY('gy_r1',q(800,658,-.030),q(852,658,-.030),.0125,M['toolsteel'],36,.001));O.append(CY('gy_r2',q(772,838,-.030),q(792,838,-.030),.0230,b,36,.002));O.append(dome('gy_r3',q(790,838,-.030),sd,.0115,M['blackgloss'],.0095))
    O.append(prism('gy_sw',P([(828,330),(862,330),(888,395),(884,495),(858,592),(830,592)]),-.048,-.006,G,b,.002));
    for s,y in(('A',412),('E',480)): O+=[text('gt',s,PLm(869,y,-.0058),44*W*1.38,M['inkwhite'],.0003)]
    dn=-up;p0=q(438,1028,-.030);O.append(lathe('gy_plug',[(0,.0300),(.006,.0296),(.0062,.0270)]+[(.0062+.0030*i+d,.0270-(0 if k%2 else .0012)) for i in range(6) for k,d in((0,.0004),(1,.0015))]+[(.0250,.0262),(.0255,.0200),(.0255,0)],p0,dn,M['toolsteel'],48,30))
    # everything above was laid out at 197 mm width; 03/03 gives 160 mm, turned 35 deg towards the driver
    C2=V(1.004,2.3000,1.5690);G2=frame(C2,V(-.57,-.82,.0));xf(O,G2@Matrix.Scale(.812,4)@G.inverted())
    # sheet stand: plate wider than the body with an open window below, angle uprights, feet running out on the sponson floor
    BP=[(.0968,.0666),(.0720,.0924),(-.0680,.0924),(-.0913,.0666),(-.0985,-.1810),(.0803,-.1810),(.0830,-.0490),(.0968,-.0270)]
    o=prism('gy_br',BP,-.0845,-.0820,G2,iv,0);boolean(o,prism('c',rr(.0750,.0645,.003,2,-.0075,-.1307),-.2,.05,G2,None));grid(o,.025);wobble(o,.0007,9,2);bevel(o,.0009,1,50);sm(o,30);O.append(o)
    O.append(prism('gy_brs',[(.0890,.0600),(.0690,.0800),(-.0650,.0800),(-.0840,.0600),(-.0840,-.0880),(.0790,-.0880),(.0790,-.0450),(.0890,-.0230)],-.0822,-.0790,G2,M['fi_pale'],.0010))
    fz=lambda a,y:flo(-(G2@Vector((a,y,0))).y)-C2.z
    for a0_,a1_ in((.0330,.0600),(-.0720,-.0480)):
        O.append(boxo('gy_up',G2@Matrix.Translation(((a0_+a1_)/2,-.0805,-.1390)),(a1_-a0_,.0035,.1020),iv,.0009));O.append(boxo('gy_up2',G2@Matrix.Translation((a0_ if a0_>0 else a1_,-.0745,-.1390)),(.0030,.0150,.1000),iv,.0008))
        q=[G2@Vector((a,y,fz(a,y)+.0040)) for a,y in((a0_,-.0840),(a1_,-.0840),(a1_,.0200),(a0_,.0200))];q=q if (q[1]-q[0]).cross(q[2]-q[0]).z>0 else q[::-1];O.append(slab('gy_ft',q,.0038,iv,.0009));m=(a0_+a1_)/2;O.append(prism('gy_leg',[(a0_,-.1850),(a1_,-.1850),(a1_,fz(m,-.08)+.001),(a0_,fz(m,-.08)+.001)],-.0830,-.0800,G2,iv,.0006))
        for y in(-.045,.004): O+=hexbolt('gyb',G2@Vector((m,y,fz(m,y)+.0040)),V(0,0,1),iv,.0068,True)
    O.append(lathe('gy_stud',[(-.030,0),(-.030,.0085),(-.006,.0085),(-.004,.0165),(.004,.0170),(.008,.0150),(.0095,.0100),(.0100,0)],G2@Vector((.0020,-.0700,-.1820)),G2.to_3x3()@Vector((0,1,0)),iv,40,45))
    for a,b in((.082,.052),(-.079,.052),(.074,-.078),(-.086,-.078)): O+=slotscrew('gyb2',G2@Vector((a,-.0792,b)),G2.to_3x3()@Vector((0,1,0)),M['toolsteel'],.0042,.0018,a*60)
    # ivory sheet box on the plate above it: three contact squares over two framed fields, lettering unreadable (03/03)
    z0,z1,xl,xr,Ff=1.6945,1.7730,1.1750,1.0165,2.4120;pt=[(xl,Ff,z0),(xr,Ff,z0),(xr,Ff,z1),(xl,Ff,z1),(xl+.012,fi(z0-.004)+.001,z0-.004),(xr-.002,fi(z0-.004)+.001,z0-.004),(xr-.002,fi(z1+.006)+.001,z1+.006),(xl+.012,fi(z1+.006)+.001,z1+.006)];bm=bmesh.new();v=[bm.verts.new(V(*k)) for k in pt]
    for f_ in((0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([v[k] for k in f_])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('sig_box',bm,iv);bevel(o,.0045,3);sm(o,40);O.append(o);O.append(prism('sig_base',rr(.2060,.1040,.006,3,0,0),-.001,.0050,frame(fp(1.1220,1.7365,0),NIN),iv,.0015))
    X=frame(V((xl+xr)/2,Ff,(z0+z1)/2),V(0,-1,0));k=.1585/244;w=lambda x,y:((594-x)*k,(181.5-y)*(.0785/143));O.append(prism('sig_pl',rr(.1470,.0690,.003,3),-.001,.0010,X,iv,.0005))
    def ln(x0,y0,x1,y1): a,b=w(x0,y0),w(x1,y1);t=.0004;o=prism('sig_l',[(min(a[0],b[0])-t,min(a[1],b[1])-t),(max(a[0],b[0])+t,min(a[1],b[1])-t),(max(a[0],b[0])+t,max(a[1],b[1])+t),(min(a[0],b[0])-t,max(a[1],b[1])+t)],.0009,.0012,X,M['fi_engr2'],0,smooth=0);o['lo']=0;o['front']=(0.,1.,0.);O.append(o)
    for q in((485,195,688,195),(485,195,485,255),(627,195,627,255),(485,255,688,255),(688,195,688,255)): ln(*q)
    for x,y in((488,145),(519,145),(583,143),(502,228),(588,227),(652,223)): a=w(x,y);O.append(prism('sig_c',rr(.0070,.0062,.0008,1,*a),.0008,.0013,X,M['dial'],0));O[-1]['lo']=0
    O.append(strokes('sig_t',[(-w(x0,0)[0],-w(x1,0)[0],w(0,y)[1],h) for x0,x1,y,h in((641,668,138,.0060),(546,622,166,.0024),(562,612,180,.0030),(488,512,165,.0022),(494,510,180,.0026),(640,672,168,.0022))],X,M['fi_engr2'],.0012,seed=3))
    for a,b in((.0690,.0300),(-.0690,.0300),(.0690,-.0300),(-.0690,-.0300)): O.append(dome('sig_r',X@Vector((a,.0008,b)),V(0,-1,0),.0026,iv,.0014,14))
    return O
def xf(objs,K):
    """move finished parts by the matrix K, whatever object matrix they carry"""
    R=K.to_3x3().normalized()
    for o in flat_(objs):
        o.data.transform(K if o.matrix_basis==Matrix() else o.matrix_basis.inverted()@K@o.matrix_basis);o.data.update()
        if o.get('front') is not None: o['front']=tuple((R@Vector(o['front'])).normalized())
def left_wall(M):
    """cover strip, tool box and handle on the hull wall, cable from the roof to the plate"""
    O=[];g,iv=M['grey'],M['ivory'];X=.8995;zc=lambda F:1.297+(F-1.87)*.040
    a,b=V(X,1.895,1.2880),V(X,2.424,1.3120);d=(b-a).normalized();up=V(-1,0,0).cross(d);up=up if up.z>0 else -up;Mx=Matrix((d,V(-1,0,0),d.cross(V(-1,0,0)))).transposed().to_4x4();Mx.translation=(a+b)/2;L=(b-a).length
    s=boxo('strip_cover',Mx,(L,.0110,.0440),g,0);grid(s,.03);wobble(s,.0008,8,4);bevel(s,.0012,2,50);sm(s,30);O.append(s)
    for F,z in((1.9301,1.2895),(2.2704,1.3050)): O.append(lathe('stripscr',[(-.003,.0088),(.0006,.0085),(.0010,.0070),(.0010,0)],V(X-.0052,F,z),V(-1,0,0),g,28,45));O+=slotscrew('ps',V(X-.0060,F,z),V(-1,0,0),M['fi_worn2'],.0060,.0026,F*3)
    O+=hexbolt('wallb',V(X,2.4537,1.3198),V(-1,0,0),g,.0150,True);O.append(CY('wallstud',V(X+.002,2.4537,1.3198),V(X-.026,2.4537,1.3198),.0065,g,14))
    # tool box with sloping lid, folded edges and one big toggle
    x0,x1,F0,F1,z0,z1=.762,.896,1.415,1.732,1.108,1.262;o=BX('tbox',((x0+x1-.010)/2,(F0+F1)/2,(z0+z1)/2),(x1-.010-x0,F1-F0,z1-z0),g,0);grid(o,.03);wobble(o,.0011,8,7);bevel(o,.0022,2,50);sm(o,35);O.append(o)
    l=prism('tbox_lid',[(-(x0-.005),z1-.022),(-(x0-.005),z1+.006),(-(x1),z1+.034),(-(x1),z1+.006),(-(x0+.010),z1-.001),(-(x0-.0035),z1-.022)][:0]+[(-(x0-.0045),z1-.020),(-(x0-.0045),z1+.006),(-x1,z1+.030),(-x1,z1-.020)],F0-.005,F1+.005,frame(V(0,0,0),V(0,1,0)),M['fi_worngrey'],0);grid(l,.03);wobble(l,.0009,8,9);bevel(l,.0022,2,50);sm(l,35);O.append(l)
    O+=toggle(M,V(x0-.0040,1.575,z1-.012),V(-1,0,0),.092)
    O.append(CY('tb_pin',V(x1-.004,F0,z1+.031),V(x1-.004,F1,z1+.031),.0042,g,12))
    for F in(1.47,1.645): O.append(BX('tb_ear',(x1-.004,F,z0-.010),(.014,.030,.048),g,.001));O+=hexbolt('tbb',V(x1-.0105,F,z0-.022),V(-1,0,0),g,.0080)
    # thin operating rod with its brackets on the wall behind the brake
    for z in(1.205,1.000): O.append(BX('wh_l',(.890,2.4100,z),(.022,.026,.018),g,.003))
    O.append(CY('wh',V(.880,2.4100,.985),V(.880,2.4100,1.222),.0080,g,16));O.append(CY('wh2',V(.880,2.410,1.150),V(.880,2.410,1.195),.0125,g,18,.002))
    # cable: gland under the roof corner, drip loop, clip on the plate, then behind the grab handle
    c=V(.8520,2.3950,1.7900);O.append(lathe('gland',[(-.008,.0190),(.004,.0190),(.007,.0165),(.012,.0160),(.013,.0120),(.026,.0110),(.028,.0075),(.028,0)],c,V(0,0,-1),iv,28,40))
    O.append(tube('gcable',[c-V(0,0,.024),c-V(-.001,-.002,.050),fp(.8465,1.7020,.010),fp(.8330,1.6720,.0045),fp(.8279,1.6500,.0034),fp(.8283,1.6100,.0032),fp(.8272,1.5470,.0032),fp(.8267,1.4830,.0032),fp(.8286,1.4185,.0032),fp(.8180,1.3800,.0060),fp(.7900,1.3500,.014),V(.770,2.475,1.290)],.0036,iv,14));O.append(BX('gclip',(.8281,fi(1.630)-.0035,1.630),(.020,.009,.008),iv,.002))
    return O
def springs(M):
    """hatch balance springs: two coil drums on one shaft with the clevis arm between them, both sides"""
    iv=M['ivory']
    def one(s,Fs,z,x):
        O=[];ax=V(0,1,0);F0,F1=Fs[0][0]-.030,Fs[-1][1]+.030;O.append(CY('hs_shaft',V(x,F0,z),V(x,F1,z),.0110,iv,24))
        for a,b in Fs:
            n=round((b-a)/.0118);pr=[(-.0005,.012)]
            for i in range(n*8+1): t=i/(n*8);pr.append(((b-a)*t,.0236+.0042*abs(math.sin(math.pi*n*t))**.6))
            pr.append((b-a+.0005,.012));O.append(lathe('hs_coil',pr,V(x,a,z),ax,iv,44,70))
            for e in(a-.004,b+.004): O.append(CY('hs_collar',V(x,e-.005,z),V(x,e+.005,z),.0195,iv,30,.0015))
        m0,m1=Fs[0][1]+.010,Fs[1][0]-.010;O.append(CY('hs_mid',V(x,m0,z),V(x,m1,z),.0165,iv,28,.002));Fm=(m0+m1)/2
        for d in(-.030,.030): O.append(prism('hs_arm',[(.020,-.020),(.028,.004),(.010,.022),(-.100,.0300),(-.1160,.0220),(-.1160,.0120),(-.090,.0100),(-.012,-.022)],-.005,.005,frame(V(x,Fm+d,z),V(0,1 if s<0 else -1,0)),iv,.0018))
        O.append(CY('hs_pin',V(x-s*.106,Fm-.042,z+.020),V(x-s*.106,Fm+.042,z+.020),.0065,iv,16));O.append(BX('hs_web',(x-s*.045,Fm,z+.014),(.052,.056,.010),iv,.002))
        for F in(F0+.012,F1-.012): O.append(BX('hs_brg',(x+s*.004,F,(z+1.7985)/2+.004),(.040,.018,1.7985-z+.030),iv,.003));O+=hexbolt('hsb',V(x+s*.004,F-.0095,z-.001),V(0,-1,0),iv,.0085)
        O.append(BX('hs_base',(x+s*.010,(F0+F1)/2,1.7930),(.060,F1-F0+.030,.010),iv,.002))
        for dx,F in((.040,F0+.055),(.015,(F0+F1)/2),(.040,F1-.055)): O+=hexbolt('hsb2',V(x+s*dx,F,1.7885),V(0,0,-1),iv,.0125,True)
        return O
    return one(1,((1.900,2.068),(2.245,2.382)),1.7560,1.2600)+one(-1,((1.720,1.836),(2.040,2.155)),1.7430,-1.2800)

# ================================================================ MG 34 in its ball mount, telescope, head pads
def twist(n,pts,m,r=.0007): return cable(n,pts,r*1.9,m,2,.012,.003)
def hp_folds(o,Pf):
    """leather gathered under the pad: radial creases from the plate to the seam, irregular in depth"""
    I=Pf.inverted();n=Pf.to_3x3()@Vector((0,1,0))
    for v in o.data.vertices:
        l=I@v.co;r=math.hypot(l.x,l.z)
        if l.y<.004 and .024<r<.080: a=math.atan2(l.z,l.x);k=math.sin(math.pi*(r-.024)/.056)**.7;q=.5+.5*math.cos(a*19+9.*noise.noise(Vector((math.cos(a)*2.3,math.sin(a)*2.3,0)))+3.5*noise.noise(Vector((math.cos(a)*5,math.sin(a)*5,r*30))));v.co+=n*.0034*k*q**3*(.25+1.6*abs(noise.noise(Vector((math.cos(a)*6,math.sin(a)*6,4)))))
    o.data.update()
def mg(M):
    O=[];iv,bk,g=M['ivory'],M['black'],M['blackgloss'];bx,bz=-.5680,1.6220;c=fp(bx,bz,0);BM=frame(c,NIN);gx=-.560;gz=1.6460;gn=M['fi_kzf'];R3=(BM.to_3x3()@Vector((-1,0,0)));U3=(BM.to_3x3()@Vector((0,0,1)))
    # clamping ring: flared foot, windows above and below, rear lip; bolts wired in pairs
    o=lathe('ball_ring',[(-.002,.0860),(-.002,.1220),(.0060,.1220),(.0100,.1130),(.0150,.1050),(.0230,.0975),(.0330,.0950),(.0640,.0945),(.0655,.0985),(.0700,.1000),(.0900,.1000),(.0920,.0980),(.0920,.0820),(.060,.0800),(.010,.0820)],c,NIN,iv,120,35,True)
    for a in(97,-83): boolean(o,boxo('c',BM@Matrix.Rotation(math.radians(a),4,'Y')@Matrix.Translation((.095,.0440,0)),(.060,.026,.080),None,.006))
    sm(o,40);O.append(o);O.append(lathe('ball_in',[(.0120,0),(.0120,.0815),(.055,.0800),(.058,.0740),(.058,0)],c,NIN,M['fi_shadow'],60,40))
    rp=[(-.0005,.1221),(.0064,.1226),(.0106,.1134),(.0156,.1054),(.0236,.0979),(.0300,.0962)];rf=[]
    for a_,b_ in zip(rp,rp[1:]):
        n_=max(2,int(math.hypot(b_[0]-a_[0],b_[1]-a_[1])/.0014));rf+=[(a_[0]+(b_[0]-a_[0])*k/n_,a_[1]+(b_[1]-a_[1])*k/n_) for k in range(n_)]
    rf.append(rp[-1]);bm=bmesh.new();a0_,a1_,nn_=-178.,-100.,150;rows=[[bm.verts.new(BM@Vector((-r*math.cos(math.radians(a0_+(a1_-a0_)*i/nn_)),h,r*math.sin(math.radians(a0_+(a1_-a0_)*i/nn_))))) for h,r in rf] for i in range(nn_+1)];from mathutils import noise as nz
    def pe(m_): l=BM.inverted()@m_;a=math.degrees(math.atan2(l.z,-l.x));return min(a+170,-108-a+l.y*650)/11+.8*nz.noise(m_*110)+.5*nz.noise(m_*330)-.25
    P_=[[(v_.co.copy(),pe(v_.co)) for v_ in r_] for r_ in rows];bm.free();bm=bmesh.new()
    for A_,B_ in zip(P_,P_[1:]):
        for k in range(len(rf)-1):
            for tr in((A_[k],B_[k],B_[k+1]),(A_[k],B_[k+1],A_[k+1])):
                pl_=[]
                for (p0,e0),(p1,e1) in zip(tr,tr[1:]+tr[:1]):
                    if e0>0: pl_.append(p0)
                    if (e0>0)!=(e1>0): pl_.append(p0.lerp(p1,e0/(e0-e1)))
                if len(pl_)>2: bm.faces.new([bm.verts.new(p_) for p_ in pl_])
    bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=2e-4);bmesh.ops.recalc_face_normals(bm,faces=bm.faces)
    ex=bmesh.ops.extrude_face_region(bm,geom=list(bm.faces));c0=c+NIN*.015
    for v_ in ex['geom']:
        if isinstance(v_,bmesh.types.BMVert): d_=(v_.co-c0);d_-=NIN*d_.dot(NIN);v_.co-=d_.normalized()*.0009+NIN*.0006
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);pat=obj('ball_red',bm,M['fi_primer'])
    if pat.data.polygons: O.append(pat);pat['lo']=0
    B=[]
    for k in range(8):
        a=math.radians(22.5+45*k);p=BM@Vector((-.1410*math.cos(a),-.001,.1410*math.sin(a)));o=hexbolt('mgbolt',p,NIN,iv,.0185,False,.0200,rot=k*.7);O+=o;B.append(p+NIN*.0125);O.append(CY('mgbolth',p+NIN*.0125+R3*-.017,p+NIN*.0125+R3*.017,.0014,M['fi_shadow'],8))
        O.append(CY('mgface',p-NIN*.001,p+NIN*.0022,.0215,iv,36,.0006))
    for a,b in((3,4),(1,2),(5,6),(7,0)):
        p,q=B[a],B[b];m=(p+q)/2;d=(q-p).normalized();n=(m-c-NIN*.0125).normalized()
        O+=[twist('mgwire',[p+n*.0190+d*.004,p.lerp(q,.30)+n*.013,m+n*.004,p.lerp(q,.70)+n*.012,q+n*.0190-d*.004],iv),twist('mgwire',[p-n*.0170+d*.010,p.lerp(q,.35)-n*.005,m+n*.001+NIN*.002,q-n*.0170-d*.010],iv),tube('mgwe',[m+n*.004,m+n*.010+NIN*.012+d*.006,m+n*.006+NIN*.024+d*.012],.0007,iv,6)]
    # black carrier plate on the ball, trunnion arms and guide rod
    cp=V(-.5600,2.3700,1.6320);O.append(prism('mg_carr',[(.000,-.070),(.070,-.078),(.165,-.060),(.178,-.030),(.178,.030),(.150,.068),(.085,.082),(-.040,.084),(-.082,.050),(-.090,-.020),(-.070,-.066)][::1],-.018,.022,frame(cp,V(0,-1,-.04),),bk,.006,3) if 0 else prism('mg_carr',[(-a,b) for a,b in((.000,-.070),(.070,-.078),(.140,-.060),(.158,-.030),(.160,.040),(.140,.068),(.085,.082),(-.040,.084),(-.082,.050),(-.090,-.020),(-.070,-.066))],-.018,.022,frame(cp,V(0,-1,-.04)),bk,.006,3))
    ra,rb=V(-.357,2.3180,1.6410),V(-.3580,2.0750,1.6440);O.append(CY('mg_rod',ra,rb,.0100,bk,24));O.append(CY('mg_rodc',V(-.357,2.3300,1.6410),V(-.357,2.2960,1.6410),.0150,bk,26,.002));O.append(CY('mg_rodn',V(-.340,2.3240,1.6410),V(-.3290,2.3240,1.6410),.0125,bk,6,.0015));O.append(CY('mg_rodn2',V(-.372,2.3240,1.6410),V(-.3270,2.3240,1.6410),.0060,bk,16))
    O.append(BX('mg_arm1',(-.400,2.3400,1.6340),(.080,.026,.044),bk,.006,None,3));O.append(BX('mg_arm2',(-.392,2.3420,1.6060),(.040,.020,.050),bk,.004))
    O.append(BX('mg_arm3',(-.450,2.090,1.6440),(.200,.020,.022),bk,.004))
    # balance spring with its hook, eye and roof lug
    la=V(-.3000,2.3500,1.7660);lb=V(-.3560,2.2990,1.6570);O.append(coil('mg_spring',V(-.3020,2.3330,1.7600),V(-.3440,2.3000,1.6740),.0195,.0024,12.5,g,8,False))
    O.append(tube('mg_hook',[la+V(0,0,.004),la+V(.004,-.004,-.006),V(-.3060,2.3440,1.7560),V(-.3120,2.3500,1.7560)],.0022,g,8));O.append(tube('mg_hook2',[V(-.3400,2.3180,1.6700),V(-.3500,2.3020,1.6640),V(-.3560,2.2930,1.6580),V(-.3600,2.3000,1.6500),V(-.3560,2.3080,1.6530)],.0022,g,8));O.append(CY('mg_eyeb',V(-.357,2.3000,1.6480),V(-.357,2.3000,1.6660),.0060,bk,14))
    O.append(BX('mg_lugb',(-.2990,2.3480,1.7860),(.036,.036,.026),iv,.003,None,3));O+=hexbolt('mg_lugn',V(-.3040,2.3480,1.7730),V(0,0,-1),iv,.0125,True,.008);O.append(CY('mg_lugs',V(-.3040,2.348,1.768),V(-.3040,2.348,1.757),.0070,iv,18));O.append(weld('mglug',[V(-.318,2.329,1.796),V(-.280,2.329,1.796),V(-.280,2.367,1.796),V(-.318,2.367,1.796)],.007,iv,3,True))
    # KZF 2: prism box, tube with brass ring, eyepiece
    kx,kz=-.3900,1.5870;kb=prism('kzf_box',[(-(a-.0),b) for a,b in((-.030,-.034),(.012,-.044),(.036,-.034),(.036,.024),(.026,.036),(-.030,.036))],-.026,.030,frame(V(kx-.004,2.3060,kz),V(0,-1,0)),gn,.0045,3);O.append(kb)
    O.append(lathe('kzf_tube',[(0,.0160),(.002,.0195),(.012,.0195),(.014,.0168),(.180,.0168)],V(kx,2.2800,kz),V(0,-1,0),gn,48,40));O.append(CY('kzf_front',V(kx-.050,2.3400,kz+.016),V(kx-.050,2.2900,kz+.016),.0230,gn,40,.002));O.append(CY('kzf_fr2',V(kx-.052,2.330,kz+.024),V(kx-.052,2.2500,kz+.024),.0205,gn,40,.004))
    O.append(lathe('kzf_ring',[(0,.0165),(0,.0195),(.002,.0205),(.012,.0205),(.014,.0195),(.014,.0165)],V(kx,2.1980,kz),V(0,-1,0),M['fi_lever'],48,40));O.append(lathe('kzf_t2',[(0,.0168),(0,.0190),(.001,.0195),(.046,.0195),(.048,.0185),(.052,.0185),(.052,.0140),(.080,.0135)],V(kx,2.1840,kz),V(0,-1,0),gn,48,40))
    O.append(BX('kzf_win',(kx+.0165,2.1520,kz),(.008,.010,.020),gn,.0015));O.append(BX('kzf_wing',(kx+.0202,2.1520,kz),(.001,.005,.014),M['dial'],0));O.append(CY('kzf_btn',V(kx+.004,2.1440,kz-.018),V(kx+.004,2.1440,kz-.034),.0068,gn,20,.001));O+=slotscrew('ps',V(kx+.004,2.1440,kz-.034),V(0,0,-1),gn,.0060,.001)
    O+=flatmark(text('kzft','K.Z.F.2',frame(V(kx+.0193*.72,2.1700,kz+.0140),V(.72,0,.70),up=(-.7,0,.72)),.0062,M['fi_worn'],.0003))
    O.append(lathe('kzf_eye',[(0,.0140),(0,.0200),(.002,.0212),(.014,.0212),(.017,.0195),(.018,.0150),(.0165,.0120),(.012,.0110),(.0115,0)],V(kx,2.1080,kz),V(0,-1,0),bk,44,35));O.append(lathe('kzf_eyer',[(.0166,.0150),(.0185,.0150),(.0185,.0120),(.0168,.0120)],V(kx,2.1080,kz),V(0,-1,0),M['alu'],40,40,True));O.append(CY('kzf_len',V(kx,2.0970,kz),V(kx,2.0960,kz),.0112,M['glass'],36,.0003))
    for x,z in((-.032,-.040),(.012,-.048)): O.append(CY('kzf_lb',V(kx+x,2.322,kz+z),V(kx+x,2.300,kz+z-.001),.0085,bk,18,.001))
    # rubber brow pad: an inverted U round the eyepiece on a toothed flange
    bc=V(kx+.0120,2.1040,kz+.0010);n=52;m=18;bm=bmesh.new();rows=[]
    ao=lambda t:math.radians(-32+212*t);thk=lambda t:.0200+.0190*math.sin(math.pi*min(1,max(0,(t-.02)/.96)))**1.6
    for i in range(n+1):
        t=.5-.5*math.cos(math.pi*i/n);a=ao(t);e=min(1,min(t,1-t)/.060);e=math.sqrt(max(0,1-(1-e)**2));ro=.0790+.0030*math.sin(math.pi*t);th=thk(t)*(.30+.70*e);dp=(.0560+.0300*math.exp(-((t-.13)/.17)**2)+.0300*math.exp(-((t-.87)/.17)**2))*(.42+.58*e);row_=[]
        for k in range(m):
            b=2*math.pi*k/m;x=th/2*math.copysign(abs(math.cos(b))**.75,math.cos(b));y=math.sin(b);y=dp*(max(0,y)**.75) if y>0 else -.006*abs(y)**.5
            r=ro-th/2+x*(1-.30*max(0,y)/dp)-.16*max(0,y);row_.append(bm.verts.new(bc+V(r*math.cos(a),-y,r*math.sin(a))))
        rows.append(row_)
    for A,Bq in zip(rows,rows[1:]):
        for k in range(m): bm.faces.new((A[k],A[(k+1)%m],Bq[(k+1)%m],Bq[k]))
    bm.faces.new(rows[0]);bm.faces.new(rows[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('browpad',bm,M['fi_brown']);wobble(o,.0008,14,3);sm(o,60);O.append(o)
    for i in range(2): O.append(tube('browrim',[bc+V((.0800-.0022*i+.0030*math.sin(math.pi*t))*math.cos(ao(t)),-.0040-.0110*i,(.0800-.0022*i+.0030*math.sin(math.pi*t))*math.sin(ao(t))) for t in np.linspace(.03,.97,30)],.0017,M['fi_brown'],8))
    # sheet carrier of the pad with its small clamps, held on the telescope tube
    C1=frame(V(bc.x,2.1130,bc.z),V(0,-1,0));arcp=[(-.0700*math.cos(ao(t)),.0700*math.sin(ao(t))) for t in np.linspace(.12,.88,24)];O.append(prism('brow_fl',arcp+[(-.0560*math.cos(ao(t)),.0560*math.sin(ao(t))) for t in np.linspace(.88,.12,24)],-.003,.004,C1,bk,.001))
    for k in range(13): a=ao(.14+.72*k/12);O.append(boxo('brow_tooth',frame(V(bc.x,2.1150,bc.z)+V(.0640*math.cos(a),0,.0640*math.sin(a)),V(math.cos(a),0,math.sin(a)),up=(0,1,0)),(.0060,.012,.010),bk,.001,1))
    O.append(BX('brow_arm',(kx-.0060,2.1200,kz+.0390),(.020,.008,.046),bk,.0015));O.append(CY('brow_col',V(kx,2.1250,kz),V(kx,2.1130,kz),.0225,bk,40,.001))
    # MG 34 body without its butt: receiver, top cover, rear cap ring, feed block, barrel jacket in the ball
    ty=lambda F:gz+.0060-(F-2.10)*.02;ax=V(0,-1,.020).normalized();MM=frame(V(gx,2.3400,ty(2.34)-.004),ax)   # local Y rearwards
    O.append(lathe('mg34_jack',[(-.05,.0225),(.075,.0225),(.080,.0250),(.105,.0250),(.108,.0235),(.108,0)],MM@Vector((0,0,0)),ax,M['fi_gun'],40,35))
    O.append(prism('mg34_rec',[(-.0230,-.030),(.0230,-.030),(.0245,.006),(.0190,.0150),(-.0190,.0150),(-.0245,.006)],.095,.400,MM,M['fi_gun'],.0030,2))
    cv=prism('mg34_cover',[(-.0260,.0120),(.0260,.0120),(.0255,.0220),(.0170,.0325),(-.0170,.0325),(-.0255,.0220)],.105,.345,MM,M['fi_gun'],.0030,2);O.append(cv);O.append(prism('mg34_rib',[(-.0050,.030),(.0050,.030),(.0038,.0370),(-.0038,.0370)],.120,.330,MM,M['fi_gun'],.0012));O.append(prism('mg34_feed',[(-.052,.006),(.046,.006),(.046,.022),(.034,.028),(-.040,.028),(-.052,.020)],.150,.245,MM,M['fi_gun'],.0030,2))
    O.append(prism('mg34_latch',rr(.030,.018,.004,3,0,.030),.335,.372,MM,M['fi_gun'],.002));O.append(CY('mg34_latp',MM@Vector((-.020,.352,.036)),MM@Vector((.020,.352,.036)),.0050,bk,16))
    O.append(lathe('mg34_cap',[(.385,.0180),(.385,.0255),(.388,.0262),(.424,.0262),(.426,.0250),(.426,.0205),(.415,.0195),(.408,.0190),(.408,0)],MM@Vector((0,0,-.0030)),ax,M['fi_gun'],48,35));O.append(lathe('mg34_buf',[(.408,.0150),(.413,.0150),(.413,.0080),(.409,.0060),(.409,0)],MM@Vector((0,0,-.0030)),ax,M['fi_buf'],30,40));O+=[CY('mg34_bl',MM@Vector((.0088*math.cos(a),.4125,.0088*math.sin(a)-.003)),MM@Vector((.0088*math.cos(a),.4138,.0088*math.sin(a)-.003)),.0024,M['bare'],14,.0004) for a in(.5,2.6,4.7)];O.append(prism('mg34_tab',rr(.010,.005,.001,1,0,-.030),.400,.438,MM,M['fi_gun'],.0008))
    for x,z,y in((.0245,-.004,.30),(.0245,-.016,.18),(-.0245,-.010,.26)): O+=slotscrew('ps',MM@Vector((x,y,z)),MM.to_3x3()@Vector((math.copysign(1,x),0,0)),M['fi_gun'],.0055,.002,y*9)
    O.append(CY('mg34_cock',MM@Vector((-.022,.330,-.027)),MM@Vector((-.058,.330,-.027)),.0050,M['toolsteel'],24));O.append(CY('mg34_cockk',MM@Vector((-.049,.330,-.027)),MM@Vector((-.0685,.330,-.027)),.0080,bk,32,.0022));O.append(prism('mg34_track',rr(.012,.014,.002,2,-.026,-.012),.110,.390,MM,M['fi_gun'],.0015))
    lg=prism('mg_eyelug',rr(.014,.026,.0065,5,0,.004),-.0015,.0015,frame(V(gx+.0268,2.2020,1.6720),V(1,0,0)),M['fi_worngrey'],.0005);cutc(lg,V(gx+.0268,2.202,1.678),V(1,0,0),.0030,.05,14);O.append(lg)
    # cradle below the gun, tilted plates with pins (03/01 lower right), clamp lever
    O.append(CY('cr_tube',V(-.448,2.3300,1.5460),V(-.448,2.1950,1.5420),.0225,bk,30,.003));O.append(CY('cr_tube2',V(-.448,2.2000,1.5420),V(-.452,2.0300,1.5370),.0155,bk,26,.002));O.append(BX('cr_blk',(-.470,2.2760,1.5400),(.040,.060,.050),bk,.007,None,3));O.append(CY('cr_bolt',V(-.440,2.2780,1.5210),V(-.505,2.2780,1.5210),.0100,bk,6,.0012));O.append(CY('cr_boltw',V(-.437,2.2780,1.5210),V(-.447,2.2780,1.5210),.0140,bk,24,.0012))
    O.append(prism('cr_plate',[(-.030,-.006),(.095,-.012),(.095,.004),(.050,.018),(-.010,.018),(-.030,.006)],-.060,.140,frame(V(gx+.010,2.2000,1.5250),V(0,-1,.02)),bk,.004,3));O.append(BX('cr_side',(gx+.060,2.170,1.5470),(.010,.240,.060),bk,.003))
    LX=-.4490;O.append(prism('cr_lug',[(-.014,.012),(.014,.012),(.012,-.008),(.005,-.0155),(-.005,-.0155),(-.012,-.008)],-.0022,.0022,frame(V(LX,2.0955,1.5085),V(1,0,0)),bk,.0012));O.append(CY('cr_lugp',V(LX-.007,2.0955,1.5045),V(LX+.0065,2.0955,1.5045),.0056,M['toolsteel'],24,.001));O.append(CY('cr_lugw',V(LX+.0020,2.0955,1.5045),V(LX+.0040,2.0955,1.5045),.0085,bk,28,.0006))
    for F in(2.1843,2.1334): O.append(BX('cr_hook',(LX,F,1.5040),(.0060,.0120,.0260),bk,.0014,Matrix.Rotation(.35,4,'X')));O.append(BX('cr_hookf',(LX,F-.004,1.5170),(.0060,.0040,.0160),bk,.001))
    O.append(CY('cr_rod2',V(LX+.001,2.262,1.5230),V(LX+.001,2.030,1.5145),.0048,bk,24))
    # feed tray: thin sheet, open at the top and to the rear, its right wall standing up as a dark fin
    tz=lambda x,F: 1.5030+(-.4190-x)*.0708+(F-2.)*.02
    q=[V(-.4300,2.000,tz(-.430,2.)),V(-.6050,2.000,tz(-.605,2.)),V(-.6050,2.215,tz(-.605,2.215)),V(-.4300,2.215,tz(-.430,2.215))];q=q if (q[1]-q[0]).cross(q[2]-q[0]).z>0 else q[::-1]
    t=slab('tray',q,.0020,bk,0);grid(t,.02);wobble(t,.0006,22,4);bevel(t,.0006,1,50);sm(t,30);O.append(t);O.append(tube('tray_e',[V(-.4300,2.0005,tz(-.43,2.)-.001),V(-.6050,2.0005,tz(-.605,2.)-.001)],.0022,bk,12))
    t=prism('tray_fin',[(2.0020,.000),(2.0820,.000),(2.2050,.000),(2.2050,.030),(2.0850,.036),(2.0120,.047),(2.0020,.043)],-.0010,.0010,frame(V(-.5900,0,tz(-.590,2.02)-.001),V(1,0,0)),bk,0);grid(t,.02);wobble(t,.0007,25,8);bevel(t,.0005,1,50);sm(t,30);O.append(t)
    O.append(prism('tray_f2',[(2.0040,0),(2.2050,0),(2.2050,.012),(2.0040,.012)],-.0010,.0010,frame(V(-.5080,0,tz(-.508,2.1)-.001),V(1,0,0)),bk,.0004))
    O.append(prism('tray_lug',[(-.0065,-.0075),(.0065,-.0075),(.0085,.0),(.0050,.0070),(-.0050,.0070),(-.0085,0)],-.004,.004,frame(V(-.6080,2.0050,1.5160),V(0,-1,0)),bk,.0014));O.append(CY('tray_lp',V(-.6090,2.002,1.5155),V(-.6090,1.9965,1.5155),.0036,M['toolsteel'],20,.0008))
    # grip block: clamp for the head-pad tube, cross flange with bolts, knob, hand tube
    # rear bracket (03/04): small irregular casting with a low domed knob, two little bolts, split clamp for the head-pad tube, bent strap to the left casting
    hx=-.5020;hk=V(-.4968,1.9980,1.5700);BF=frame(V(0,2.0140,0),V(0,-1,0))
    gc=M['fi_guncast'];n0_=len(O)
    O.append(prism('gr_body',[(-.5250,1.5420),(-.4850,1.5420),(-.4800,1.5800),(-.4840,1.6120),(-.5160,1.6120),(-.5290,1.5800)],-.042,.004,BF,gc,.006,3))
    bp=[(-.4706,1.5951),(-.4795,1.6019),(-.4960,1.6050),(-.5145,1.6049),(-.5314,1.6003),(-.5415,1.5918),(-.5463,1.5713),(-.5398,1.5475),(-.5288,1.5351),(-.5079,1.5303),(-.4912,1.5345),(-.4797,1.5521),(-.4696,1.5766)];bs=[]
    for p_,q_,r_ in zip(bp[-1:]+bp[:-1],bp,bp[1:]+bp[:1]):      # rounded corners
        p_,q_,r_=(Vector((*k,0)) for k in(p_,q_,r_))
        for t in(.25,.5,.75): a_=p_.lerp(q_,.5+t*.5);b_=q_.lerp(r_,t*.5);c_=a_.lerp(b_,t);bs.append((c_.x,c_.y))
    b=prism('gr_brk',bs,0,.0160,BF,gc,.0050,4);sm(b,50);O.append(b)
    b=prism('gr_rib',[(-.4790,1.5890),(-.4850,1.5935),(-.5230,1.5470),(-.5165,1.5420)],.0100,.0185,BF,gc,.0030,3);O.append(b)
    O.append(lathe('gr_boss',[(-.004,.0260),(.0005,.0255),(.0030,.0225),(.0032,.0100),(.0032,0)],hk,V(0,-1,0),gc,64,60))
    O.append(lathe('gr_knob',[(0,.0118),(.0040,.0122),(.0080,.0112),(.0120,.0118),(.0160,.0102),(.0230,.0100),(.0300,.0128),(.0350,.0172),(.0385,.0196),(.0410,.0202),(.0440,.0199),(.0470,.0182),(.0500,.0145),(.0520,.0090),(.0528,.0040),(.0530,0)],hk,V(0,-1,0),M['fi_gunw'],96,60))
    for a,b,d_ in((-.4795,1.5870,.0062),(-.5000,1.5405,.0085)): O.append(lathe('grbs',[(-.002,d_*1.50),(.0008,d_*1.45),(.0016,d_*1.25),(.0016,0)],V(a,1.9985,b),V(0,-1,0),gc,36,45));O+=hexbolt('grb',V(a,1.9972,b),V(0,-1,0),M['fi_gunw'],d_,False,rot=a*900)
    cx_=hx+.0125;cl_=prism('gr_clamp',[(cx_-.0195,1.6030),(cx_+.0195,1.6030),(cx_+.0205,1.6340),(cx_+.0150,1.6440),(cx_-.0150,1.6440),(cx_-.0205,1.6340)],-.0230,.0130,BF,gc,.0050,3);boolean(cl_,boxo('c',T(cx_,1.9990,1.6300),(.0022,.018,.036),None,0));sm(cl_,40);O.append(cl_)
    for z in(1.6365,1.6165): O.append(CY('gr_cl',V(cx_-.0250,1.9965,z),V(cx_+.0250,1.9965,z),.0042,gc,20,.0008));O.append(CY('gr_cln',V(cx_+.0190,1.9965,z),V(cx_+.0262,1.9965,z),.0076,gc,6,.0009));O.append(CY('gr_clh',V(cx_-.0262,1.9965,z),V(cx_-.0190,1.9965,z),.0076,gc,6,.0009))
    O.append(BX('gr_arm',(hx-.040,2.075,1.5900),(.028,.090,.024),gc,.006,None,3));O.append(BX('gr_arm2',(hx-.002,2.0750,1.5580),(.030,.080,.028),gc,.006,None,3))
    O.append(ribbon('gr_strap',[V(-.4850,2.0160,1.6185),V(-.4735,2.0150,1.6172),V(-.4603,2.0160,1.6093),V(-.4500,2.0200,1.5960),V(-.4445,2.0260,1.5800),V(-.4395,2.0320,1.5600),V(-.4330,2.0400,1.5420)],V(0,-1,0),.0135,.0040,M['fi_worngrey2']))
    LC=prism('gr_left',[(-.4205,1.5075),(-.4270,1.5300),(-.4360,1.5465),(-.4600,1.5480),(-.4900,1.5500),(-.5000,1.5340),(-.5060,1.5110)],-.040,.0,frame(V(0,2.022,0),V(0,-1,0)),gc,0);boolean(LC,prism('c',[(-.4560,1.5180),(-.4560,1.5385),(-.4870,1.5400),(-.4930,1.5200)],-.012,.05,frame(V(0,2.022,0),V(0,-1,0)),None));bevel(LC,.0028,3,30);sm(LC,45);O.append(LC)
    O.append(lathe('gr_lbs',[(-.002,.0105),(.0015,.0100),(.0020,.0085),(.0020,0)],V(-.4440,2.0225,1.5290),V(0,-1,0),gc,32,45));O+=hexbolt('gr_lb',V(-.4440,2.0208,1.5290),V(0,-1,0),M['fi_gunw'],.0072,False,rot=.4);O.append(CY('gr_lp',V(-.4300,2.024,1.5130),V(-.4300,2.010,1.5130),.0060,gc,24,.001))
    # dark upright cylinder with a swollen lower end on the right of the grip
    O.append(lathe('gr_bottle',[(0,0),(0,.0105),(.003,.0122),(.052,.0122),(.056,.0112),(.060,.0112),(.066,.0138),(.074,.0146),(.086,.0146),(.094,.0128),(.0990,.0085),(.1010,.0035),(.1012,0)],V(-.5700,2.0500,1.6160),V(.012,0,-1),M['fi_gunw'],64,60))
    O.append(BX('mg34_low',(-.5850,2.1000,1.6265),(.0500,.1150,.0320),M['fi_gun'],.0040,None,3))
    ta,tb=V(-.5135,2.0200,1.5400),V(-.5265,1.9900,1.4055);O.append(lathe('gr_tube',[(0,0),(0,.0150),(.1260,.0150),(.1295,.0147),(.1345,.0144),(.1355,.0134),(.1355,.0122),(.0900,.0120),(.0900,0)],ta,tb-ta,M['fi_gunw'],64,40))
    for o in O[n0_:]:
        if o.name.split('.')[0] in('gr_brk','gr_boss','gr_knob','gr_bottle','gr_tube','gr_clamp','gr_left','gr_strap'): o['lo']=.6
    # head pad: leather mushroom on its bent tube
    pc=V(-.3380,1.9880,1.6900);tilt=V(.10,.06,1).normalized();O.append(tube('hp_tube',[V(hx+.0125,2.0120,1.6250),V(hx+.0130,2.0120,1.6750),V(hx+.0140,2.0120,1.7040),V(hx+.0260,2.0120,1.7250),V(hx+.050,2.0110,1.7240),V(hx+.075,2.0090,1.7060),pc+V(-.055,.006,.0060),pc+V(-.01,0,.006)],.0072,bk,18,.008))
    pd=lathe('headpad',[(-.0010,0),(.0010,.024),(.0000,.047),(-.0030,.067),(-.0060,.0775),(-.0035,.0820),(.0030,.0838),(.0090,.0828),(.0125,.0795),(.0200,.0670),(.0290,.0475),(.0345,.0275),(.0370,.0120),(.0375,0)][::1],pc,tilt,M['fi_padl'],120,60);grid(pd,.009);wobble(pd,.0016,18,4);hp_folds(pd,frame(pc,tilt));sm(pd,60);O.append(pd)
    Pf=frame(pc,tilt)
    for h,r in((.0105,.0820),(-.0050,.0788)): O.append(tube('hp_seam',[Pf@Vector((r*math.cos(a),h,r*math.sin(a))) for a in np.linspace(0,2*math.pi,49)[:-1]],.0016,M['fi_padw'],8,closed=True))
    # roof brackets that carry the travel lock: two bolted blocks, cross tube, hanging strut with its fork
    for x in(-.4920,-.6250):
        O.append(BX('tl_blk',(x,2.2780,1.7800),(.034,.036,.036),iv,.003,None,3));O+=hexbolt('tl_n',V(x,2.2780,1.7625),V(0,0,-1),iv,.0120,True,.009);O.append(CY('tl_ns',V(x,2.278,1.754),V(x,2.278,1.744),.0065,iv,16));O.append(weld('tl%d'%int(-x*100),[V(x-.018,2.259,1.796),V(x+.018,2.259,1.796),V(x+.018,2.297,1.796),V(x-.018,2.297,1.796)],.008,iv,5,True))
        O.append(BX('tl_ear',(x-.0060,2.2560,1.7480),(.0060,.030,.058),iv,.0015));O+=hexbolt('tl_e',V(x-.0025,2.2540,1.7400),V(1,0,0),iv,.0095,True)
    O.append(CY('tl_tube',V(-.6300,2.2560,1.7400),V(-.4980,2.2560,1.7400),.0140,iv,30,.002));O.append(tube('tl_strut',[V(-.5720,2.2560,1.7380),V(-.5700,2.2640,1.7100),V(-.5680,2.2680,1.6900)],.0140,iv,24));O.append(prism('tl_web',[(-.022,0),(.022,0),(.010,-.034),(-.010,-.034)],-.003,.003,frame(V(-.5710,2.2570,1.7380),V(0,-1,0)),iv,.001))
    O.append(BX('tl_fork',(-.5680,2.2680,1.6830),(.036,.028,.018),bk,.004));O.append(CY('tl_forkp',V(-.5950,2.2680,1.6860),V(-.5410,2.2680,1.6860),.0075,bk,20,.0015))
    O.append(BX('tl_rat',(-.5420,2.2300,1.7080),(.012,.010,.066),bk,.0015))
    for k in range(7): O.append(BX('tl_tooth',(-.5420,2.2230,1.7360-.0092*k),(.012,.007,.0042),bk,.0008))
    O.append(BX('tl_rat2',(-.5420,2.2290,1.6740),(.022,.020,.022),bk,.002))
    return O

# ================================================================ radio rack above the gearbox with the Fu 5 set, sets face the operator
RX=-.2180                                                                         # face plane of the sets
def setface(F0,z0): return frame(V(RX,F0+.157,z0+.0995),V(-1,0,0))                  # centre of a set face; local X = viewer's left
def radioset(M,F0,z0,kind):
    O=[];rd,wh=M['fi_radio'],M['inkwhite'];Q=setface(F0,z0);q=lambda u,v,h=0:Q@Vector(((157-u)/1000,h/1000,(99.5-v)/1000));qM=lambda u,v,h=0:Q@Matrix.Translation(((157-u)/1000,h/1000,(99.5-v)/1000));out=V(-1,0,0)
    c=BX('rs_case',(RX+.090,F0+.157,z0+.0995),(.174,.314,.199),M['fi_radiocase'],0);grid(c,.05);wobble(c,.0005,10,int(F0*10));bevel(c,.002,2,50);sm(c,35);O.append(c)
    fr=prism('rs_frame',rr(.314,.199,.004,3),-.004,.0035,Q,rd,0);boolean(fr,prism('c',rr(.3040,.1890,.003,3),.0005,.05,Q,None));bevel(fr,.0007,1);sm(fr,30);O.append(fr);O.append(prism('rs_panel',rr(.3045,.1895,.003,3),-.002,.0020,Q,rd,.0004))
    Bk=frame(V(RX+.177,F0+.157,z0+.0995),V(1,0,0));bp_=prism('rs_back',rr(.3020,.1870,.005,3),-.001,.0014,Bk,M['fi_radiocase'],0);grid(bp_,.03);wobble(bp_,.0006,13,int(F0*30));bevel(bp_,.0006,1,50);sm(bp_,30);O.append(bp_)
    for a,b in((-.143,-.086),(0,-.086),(.143,-.086),(-.143,.086),(0,.086),(.143,.086),(-.143,0),(.143,0)): O+=slotscrew('rsb',Bk@Vector((a,.0010,b)),V(1,0,0),M['toolsteel'],.0042,.0020,a*31+b*17)
    if kind=='tx':
        for r_ in range(5): O.append(prism('rs_lv',rr(.090,.0042,.0018,2,-.055,-.022+.011*r_),.0010,.0040,Bk,M['fi_radiocase'],.0012,2))
    for F in(F0+.020,F0+.294): O.append(BX('rs_rail',(RX+.090,F,z0+.2005),(.172,.018,.004),M['fi_felt'],.0012))
    tx=lambda s,u,v,z=3.6,w=None: O.append(text('rst',s,qM(u,v,2.05),z/1000*1.35,wh,.0003,width=w))
    def knob(u,v,r,h=16,ptr=0,skirt=1):
        n=36;kb=lathe('rs_knob',[(.0018,r*1.0),(.004,r),(h/1000-.003,r*.93),(h/1000,r*.80),(h/1000,0)],q(u,v),out,M['bakeblack'],72,40)
        ce=q(u,v)
        for vv in kb.data.vertices:
            d=vv.co-ce;hh=d.dot(out);rr_=d-out*hh
            if rr_.length>r*.85 and hh>.003: a=math.atan2(rr_.z,rr_.y);vv.co-=rr_*.055*max(0,math.cos(a*14))
        O.append(kb);a=math.radians(ptr);O.append(prism('rs_ptr',[((157-u)/1000+x*math.cos(a)-y*math.sin(a),(99.5-v)/1000+x*math.sin(a)+y*math.cos(a)) for x,y in((-.0007,r*.25),(.0007,r*.25),(.0007,r*.78),(-.0007,r*.78))],h/1000,h/1000+.0003,Q,wh,0))
    def scale(u,v,r,n,a0,a1,lab=()):
        for k in range(n): a=math.radians(a0+(a1-a0)*k/(n-1));o=prism('rs_tick',[((157-u)/1000-(p*math.sin(a)+t*math.cos(a)),(99.5-v)/1000+(p*math.cos(a)-t*math.sin(a))) for p,t in((r,-.0003),(r+.0035,-.0003),(r+.0035,.0003),(r,.0003))],.0020,.0023,Q,wh,0,smooth=0);o['front']=(-1.,0.,0.);O.append(o)
        for a,s in lab: a=math.radians(a);tx(s,u+(r+.0075)*1000*math.sin(a),v-(r+.0075)*1000*math.cos(a),3.0)
    def twin(u,v,plug=0):    # two-pin socket, with or without its bakelite plug
        O.append(prism('rs_so',rr(.012,.026,.005,4,(157-u)/1000,(99.5-v)/1000),.0015,.0050,Q,M['bakeblack'],.0008))
        for d in(-6,6): O.append(CY('rs_pin',q(u,v+d,4.6),q(u,v+d,5.4),.0026,M['brass'],14,.0003))
        if plug: O.append(prism('rs_pl',rr(.016,.030,.006,4,(157-u)/1000,(99.5-v)/1000),.0050,.0220,Q,M['bakeblack'],.003,3))
    def lampcap(u,v,m='redknob'): O.append(lathe('rs_lc',[(.0015,.0062),(.004,.0062),(.006,.0050),(.006,0)],q(u,v),out,M['toolsteel'],24,40));O.append(dome('rs_lg',q(u,v,6),out,.0042,M[m],.0028))
    def multi(u,v,ca=None):
        O.append(lathe('rs_mp',[(.0015,.0190),(.004,.0190),(.0050,.0175),(.0050,0)],q(u,v),out,M['toolsteel'],40,40))
        O.append(lathe('rs_mpb',[(.0050,.0155),(.0180,.0155),(.0195,.0168),(.0330,.0168),(.0350,.0150),(.0350,0)],q(u,v),out,M['bakeblack'],40,40))
        a=q(u,v,34);pts=[a,a+V(-.012,0,-.004)]+list(ca or [a+V(-.022,-.01,-.03)]);O.append(tube('rs_cab',pts,.0065,M['hose'],16));O.append(CY('rs_gl',a-V(-.001,0,0),a+V(-.010,0,-.003),.0095,M['bakeblack'],24,.002))
    def screws(L): [O.extend(slotscrew('rss',q(u,v,2),out,M['toolsteel'],.0034,.0018,u*.1+v)) for u,v in L]
    O.append(tube('rs_grip',[q(112 if kind=='rx' else 85,128,1),q(112 if kind=='rx' else 85,128,20),q(212 if kind=='rx' else 170,128,20),q(212 if kind=='rx' else 170,128,1)],.0040,M['fi_grey2'],14,.004))
    screws([(8,8),(306,8),(8,191),(306,191),(157,8),(157,191),(60,14),(254,186)])
    for u,v in((22,22),(292,22),(22,176) if kind=='tx' else (150,176),(292,184)): O.append(lathe('rs_nut',[(.0018,.0064),(.0090,.0064),(.0100,.0054),(.0100,0)],q(u,v),out,M['toolsteel'],12,30))
    if kind=='rx':
        tx('Ukw.E.e',157,14,5.4);O.append(prism('rs_win',rr(.0660,.0300,.003,3,0,(99.5-44)/1000),.0015,.0060,Q,rd,.0012));O.append(prism('rs_wing',rr(.0560,.0200,.001,1,0,(99.5-44)/1000),.0058,.0064,Q,M['paper'],0))
        for k in range(15): o=prism('rs_t',[(.026-.0037*k-.0003,.0500),(.026-.0037*k+.0003,.0500),(.026-.0037*k+.0003,.0540+(.002 if k%5==0 else 0)),(.026-.0037*k-.0003,.0540+(.002 if k%5==0 else 0))],.0064,.0066,Q,M['ink'],0,smooth=0);o['front']=(-1.,0.,0.);O.append(o)
        for k,s in enumerate(('27','30','33')): O.append(text('rst',s,qM(137+20*k,41,6.5),.0062,M['ink'],.0003))
        o=prism('rs_yel',[((157-104)/1000-.0014,-.086),((157-104)/1000+.0014,-.086),((157-104)/1000+.0014,.086),((157-104)/1000-.0014,.086)],.0020,.0023,Q,M['yellowcable'],0,smooth=0);O.append(o)
        knob(50,92,.0215,20,30);scale(50,92,.0235,21,-130,130,((-130,'0'),(-65,'25'),(0,'50'),(65,'75'),(130,'100')));tx('Abstimmung',50,58,3.4);knob(236,78,.0100,12,-40);tx('Lautstärke',236,60,3.0);scale(236,78,.0118,9,-120,120);knob(236,120,.0125,13,60);tx('Feineinst.',236,102,3.0);lampcap(200,72);tx('Ein',228,30,2.8);tx('Aus',244,30,2.8)
        O.append(CY('rs_tg',q(236,40,2),q(236,40,6),.0060,M['toolsteel'],6,.0008));O.append(CY('rs_tg2',q(236,40,5),q(236,34,17),.0024,M['bare'],12,.0008,.0032));twin(283,60,0);twin(283,96,0);tx('Fernhörer',280,79,2.8);twin(30,160,1);twin(50,160,0);tx('Ant.  Erde',40,143,2.8);screws([(80,110),(80,60),(180,100),(262,140)])
        multi(262,162,None if z0<1.4 else None);tx('Umformer EUa',222,184,2.9)
    else:
        tx('10 W.S.c',120,14,5.4);O.append(prism('rs_win',rr(.0620,.0380,.003,3,(157-110)/1000,(99.5-46)/1000),.0015,.0065,Q,rd,.0012));O.append(prism('rs_wing',rr(.0520,.0270,.001,1,(157-110)/1000,(99.5-46)/1000),.0062,.0068,Q,M['paper'],0));c0=((157-110)/1000,(99.5-66)/1000)
        for k in range(11): a=math.radians(-40+8*k);o=prism('rs_t',[(c0[0]-(p*math.sin(a)+t*math.cos(a)),c0[1]+p*math.cos(a)-t*math.sin(a)) for p,t in((.0245,-.0003),(.0285,-.0003),(.0285,.0003),(.0245,.0003))],.0068,.0070,Q,M['ink'],0,smooth=0);o['front']=(-1.,0.,0.);O.append(o)
        O.append(prism('rs_nd',[(c0[0]+.0100,c0[1]+.0220),(c0[0]+.0104,c0[1]+.0216),(c0[0]+.0004,c0[1]+.004),(c0[0]-.0002,c0[1]+.004)],.0068,.0072,Q,M['ink'],0));O.append(prism('rs_slit',rr(.0860,.0170,.002,2,(157-104)/1000,(99.5-84)/1000),.0015,.0050,Q,M['dial'],.0010));tx('Frequenz in kHz x 100',104,72,2.8)
        O.append(lathe('rs_am',[(.0015,.0185),(.0090,.0180),(.0105,.0165),(.0100,.0150)],q(180,46),out,M['bakeblack'],44,40));O.append(CY('rs_amf',q(180,46,2),q(180,46,8),.0152,M['paper'],40,0));O.append(prism('rs_amn',[((157-180)/1000-.0003,(99.5-52)/1000),((157-180)/1000+.0003,(99.5-52)/1000),((157-180)/1000+.0060,(99.5-37)/1000),((157-180)/1000+.0055,(99.5-37)/1000)],.0080,.0083,Q,M['ink'],0))
        knob(252,60,.0230,22,20);scale(252,60,.0250,25,-140,140,((-140,'200'),(-70,'240'),(0,'280'),(70,'310'),(140,'333')));tx('Abstimmung',252,24,3.4);knob(252,112,.0170,18,-30);scale(252,112,.0188,11,-120,120);tx('Antennenabstimmung',252,136,2.9);knob(196,160,.0165,17,45);tx('Betriebsart',196,138,2.9);tx('Tg  Tn  Aus',196,182,2.8);twin(26,56,1);twin(26,92,1);twin(26,160,1);tx('Taste  Mikro',36,143,2.8);lampcap(60,92,'white');lampcap(150,104)
        multi(262,164);screws([(60,120),(210,90),(130,112),(150,160)])
    return O
RT=T(-.1220,2.2620,0)@Matrix.Rotation(math.radians(-8),4,'Z')@T(RX,2.2660,0).inverted()       # the rack stands turned towards the operator (03/04)
def rack(M):
    O=[];g=M['grey'];zl,zu=1.2620,1.4780;Fr,Ff=1.6150,1.9440;xb=RX+.180;t=.003;H=.199
    # uprights of angle iron at every slot corner, shelves, rear flats, end walls with felt strips and rivets
    def ang(n,a,b,w1,w2):   # angle from a to b (vertical or along F); w1/w2 = leg vectors
        d=(b-a);c=(a+b)/2
        for w,o in((w1,w2),(w2,w1)): e=w.normalized();u=d.normalized();n_=e.cross(u);Mx=Matrix((e,n_,u)).transposed().to_4x4();Mx.translation=c+w/2+(o.normalized()*t/2);x=boxo(n,Mx,(w.length,t,d.length),g,.0008);O.append(x)
    X=RX+.004
    ups=((Fr-.008,zl-.012,zu+H+.018),(Ff-.007,zl-.012,zu+H+.018),(Ff+.322,zu-.012,zu+H+.018))
    for F,z0,z1 in ups:
        s=1 if F<Fr else -1
        for x,sx in((X,1),(xb+.006,-1)): ang('rk_up',V(x,F,z0),V(x,F,z1),V(sx*.022,0,0),V(0,.020 if F<1.7 or F<2 and 0 else -.020,0) if 0 else V(0,-.001*s-.004*0+(.006 if F<1.7 else -.006),0))
    lev=((zl-.010,Fr-.010,Ff-.004),(zu-.010,Fr-.010,Ff+.325),(zu+H+.012,Fr-.010,Ff+.325))
    for z,a,b in lev:
        for x,sx in((X-.001,1),(xb+.008,-1)): ang('rk_bar',V(x,a,z),V(x,b,z),V(sx*.028,0,0),V(0,0,.020 if z<zu+.1 else -.020))
    for z,Fa,Fb in((zl-.004,Fr,Ff-.010),(zu-.004,Fr,Ff-.010),(zu-.004,Ff+.004,Ff+.320)):
        for F in(Fa+.022,Fb-.022): O.append(BX('rk_shelf',((X+xb)/2,F,z),(xb-X,.036,.003),g,.0008));O.append(BX('rk_felt',((X+xb)/2,F,z+.0030),(xb-X-.012,.026,.003),M['fi_felt'],.001))
    # end walls: frame of flat bar with strips; the forward one shows a Y spring and a wire clip (03/04)
    for F,z0,out in((Ff+.3230,zu,-1),(Ff-.0025,zu,1),(Ff-.0025,zl,-1),(Fr-.0045,zu,1),(Fr-.0045,zl,1)):
        Wm=frame(V((X+xb)/2,F,z0+H/2),V(0,out,0));w=xb-X;h=H+.018
        fr=prism('rk_wall',rr(w,h,.002,1),-.0012,.0012,Wm,g,0);boolean(fr,prism('c',rr(w-.058,h*.44,.004,2,0,.034),-.1,.1,Wm,None));boolean(fr,prism('c',rr(w-.058,h*.22,.004,2,0,-.052),-.1,.1,Wm,None));bevel(fr,.0006,1);sm(fr,30);O.append(fr)
        for z in(h/2-.018,-h/2+.018):
            O.append(prism('rk_strip',rr(w-.030,.018,.002,2,0,z),.0010,.0036,Wm,M['fi_felt'],.0008))
            for x in(-w*.34,0,w*.34): O.append(dome('rkr',Wm@Vector((x,.0034,z)),Wm.to_3x3()@Vector((0,1,0)),.0042,M['bare'],.0018,14))
        O.append(tube('rk_clip',[Wm@Vector(p) for p in((-.005,.002,-.024),(-.005,.003,-.044),(0,.003,-.050),(.005,.003,-.044),(.005,.002,-.024))],.0011,g,6,.003))
        O.append(prism('rk_y',[(-.004,-.022),(-.004,.026),(-.043,.082),(-.043,.088),(-.035,.088),(0,.036),(.035,.088),(.043,.088),(.043,.082),(.004,.026),(.004,-.022)],-.0034,-.0009,Wm,g,.0006))
        for x in(-w/2+.013,w/2-.013): O+=hexbolt('rkb',Wm@Vector((x,.0012,-.012)),Wm.to_3x3()@Vector((0,1,0)),M['fi_nut'],.0065)
    O.append(BX('rk_brace',((X+xb)/2+.0,(Fr+Ff)/2,zu+H+.0165),(.022,math.hypot(Ff-Fr,.13),.003),g,.0008,Matrix.Rotation(.38,4,'Z')));O.append(BX('rk_brace2',((X+xb)/2,Ff+.162,zu+H+.0165),(.022,.345,.003),g,.0008,Matrix.Rotation(-.40,4,'Z')))
    # hangers from the roof: channel brackets with a bolt and a rubber bobbin
    for F,s in((2.3000,1),(1.5830,-1)):
        for x in((-.205,-.075) if s>0 else (-.190,-.060)):
            O.append(BX('rk_h1',(x,F,1.705),(.042,.004,.180),g,.001));O.append(BX('rk_h2',(x-.020,F+s*.014,1.705),(.003,.030,.180),g,.001));O.append(BX('rk_h3',(x,F+s*.016,1.7945),(.042,.036,.005),g,.001));O+=hexbolt('rkh',V(x+.003,F+s*.016,1.7920),V(0,0,-1),M['bare'],.0115,True)
            O.append(CY('rk_bob',V(x,F-s*.002,1.670),V(x,F-s*.026,1.670),.0165,M['rubber'],28,.002));O+=hexbolt('rkh2',V(x,F+s*.002,1.670),V(0,s,0),M['bare'],.0095);O.append(CY('rk_bobw',V(x,F-s*.0258,1.670),V(x,F-s*.0285,1.670),.0140,g,24,.0006))
        O.append(BX('rk_hb',(-.130,F-s*.030,1.6700),(.200,.0035,.030),g,.001))
    if not os.environ.get('FI_NOSETS'): O+=radioset(M,Fr+.004,zl,'rx')+radioset(M,Fr+.004,zu,'rx')+radioset(M,Ff+.004,zu,'tx')
    for o in flat_(O): o.data.transform(RT)
    rq=lambda x,F,z:RT@V(x,F,z)
    # aerial lead, cables from the sets down to the transformers, cable coil hooked on the rack
    h=M['hose'];O.append(tube('rk_aer',[RT@(setface(Ff+.004,zu)@Vector((.131,.020,.0435))),rq(-.256,1.985,1.615),rq(-.256,1.965,1.705),rq(-.215,1.950,1.755),rq(-.180,1.900,1.776),V(-.2200,1.8000,1.7760),V(-.2190,1.6000,1.7780),V(-.2180,1.4100,1.7800)],.0050,h,16));O.append(lathe('rk_aerg',[(-.004,.0130),(.003,.0128),(.005,.0100),(.018,.0092),(.0190,.0075),(.0190,0)],V(-.2180,1.4035,1.7800),V(0,1,0),M['rubber'],32,45))
    for i,(F,z) in enumerate(((1.880,zl),(1.880,zu),(2.206,zu))): O.append(tube('rk_c%d'%i,[rq(-.268,F,z+.0320),rq(-.284,F-.004,z-.004),rq(-.292,F-.014,max(z-.085,1.3000)),V(-.2620-.004*i,1.8400+.030*i,1.2650),V(-.2960-.010*i,1.800+.030*i,1.2150),V(-.318-.010*i,1.740+.02*i,1.050),V(-.352-.006*i,1.700,.860),V(-.3860-.004*i,1.650+.02*i,.7300),V(-.4300,1.640+.03*i,.6900)],.0060,h,14))
    for k in range(3): O.append(tube('rk_coil',[rq(-.232-.007*k,2.090+.030*math.cos(a)+.004*k,1.368+.046*math.sin(a)-.002*k) for a in np.linspace(0,2*math.pi,21)[:-1]],.0040,h,10,closed=True))
    n0=len(O);O.append(BX('rk_hook',(-.215,2.090,1.4320),(.040,.016,.004),g,.001));O.append(BX('rk_hook2',(-.2340,2.090,1.4220),(.003,.016,.022),g,.001));O.append(BX('rk_hook3',(-.1980,2.090,1.4500),(.004,.016,.040),g,.001))
    for o in O[n0:]: o.data.transform(RT)
    KP=RT@setface(Fr+.004,zl)@T(.127,0,-.0605)
    # intercom box Kasten Pz 20 below the cross brace, with cables
    K=frame(V(-.300,1.4060,1.6350),V(0,1,0));kx=M['fi_radio'];O.append(prism('kp_box',rr(.106,.064,.008,4),0,.046,K,kx,.004,3));O.append(prism('kp_pl',rr(.120,.080,.006,3),-.003,.002,K,kx,.001))
    for x in(-.032,.032): O.append(lathe('kp_so',[(.044,.0130),(.050,.0130),(.0520,.0115),(.0520,.0080),(.0480,.0078),(.0480,0)],K@Vector((x,0,.006)),V(0,1,0),M['bakeblack'],36,40))
    O.append(lathe('kp_k',[(.044,.0095),(.056,.0085),(.0575,.0070),(.0575,0)],K@Vector((0,0,-.012)),V(0,1,0),M['bakeblack'],30,40));O+=[text('rst','Kasten Pz Nr.20',K@Matrix.Translation((0,.0462,.0250)),.0062,M['inkwhite'],.0003)]
    for x in(-.050,.050):
        for z in(-.033,.033): O+=hexbolt('kpb',K@Vector((x,.0018,z)),V(0,1,0),kx,.0065)
    O.append(tube('kp_c',[K@Vector((.046,.020,-.030)),K@Vector((.048,.022,-.070)),V(-.2300,1.4350,1.5000),V(-.2250,1.4950,1.3700),V(-.2500,1.5700,1.2750),KP@Vector((0,.050,-.004)),KP@Vector((0,.020,0))],.0055,h,16));O.append(CY('kp_pg',KP@Vector((0,.018,0)),KP@Vector((0,.034,-.001)),.0085,M['bakeblack'],24,.002))
    return O

# ================================================================ radio operator: seat, floor panel, back rest, transformers
def operator(M):
    O=[];g,le=M['grey'],M['leather'];zp=.7450;x0,x1=-.880,-.410;F0,F1=1.330,2.030
    pl=[(x0,F0),(x1,F0),(x1,F1),(x0,F1)];p=prism('op_panel',[(a,f) for a,f in pl],-.004,0,frame(V(0,0,zp),V(0,0,1),up=(0,-1,0)),M['tread'],0)
    p.data.transform(Matrix());b=BX('op_panel',((x0+x1)/2,(F0+F1)/2,zp-.002),(x1-x0,F1-F0,.004),M['tread'],0);bpy.data.objects.remove(p);cutc(b,V(-.470,1.990,zp),V(0,0,1),.0125,.05,24);grid(b,.04);wobble(b,.0008,6,3);bevel(b,.0010,1,50);sm(b,28);O.append(b)
    v=[];f=[]
    for i in range(int((x1-x0)/.0125)):
        for j in range(int((F1-F0)/.0250)):
            if (i+j)%2: continue
            x,F=x0+.012+.0125*i,F0+.016+.0250*j
            if -.835<x<-.425 and 1.615<F<1.985 or math.hypot(x+.470,F-1.990)<.024: continue
            n=len(v);s=1 if (i//1)%2 else -1;L,W=.0105,.0036;v+=[V(x-W,F,zp-.0004),V(x,F-L,zp-.0004),V(x+W,F,zp-.0004),V(x,F+L,zp-.0004),V(x,F-L*.5,zp+.0014),V(x,F+L*.5,zp+.0014)];f+=[(n,n+1,n+4),(n+1,n+2,n+4),(n+2,n+5,n+4),(n+2,n+3,n+5),(n+3,n,n+5),(n,n+4,n+5),(n+3,n+2,n+1,n)]
    me=bpy.data.meshes.new('tread');me.from_pydata(v,[],f);me.update();o=link(bpy.data.objects.new('op_tread',me),M['tread']);bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);bm.to_mesh(me);bm.free();o['lo']=0;O.append(o)
    for a,bq in((V(x0,F0+.02,zp-.024),V(x1,F0+.02,zp-.024)),(V(x0,F1-.02,zp-.024),V(x1,F1-.02,zp-.024)),(V(x0+.02,F0,zp-.024),V(x0+.02,F1,zp-.024)),(V(x1-.02,F0,zp-.024),V(x1-.02,F1,zp-.024))): d=bq-a;r_=boxo('op_l',frame((a+bq)/2,V(0,0,1),up=d),(.0040,.040,d.length-.002),g,0);d.length>.6 and a.x<-.8 and boolean(r_,CY('c',V(-.95,S.TORSION_BARS_F_RIGHT[2],S.TORSION_BAR_Z),V(-.80,S.TORSION_BARS_F_RIGHT[2],S.TORSION_BAR_Z),.1090,None,64,0));d.length>.6 and a.x<-.8 and boolean(r_,CY('c',V(-.95,S.TORSION_BARS_F_RIGHT[1],S.TORSION_BAR_Z),V(-.80,S.TORSION_BARS_F_RIGHT[1],S.TORSION_BAR_Z),.1090,None,64,0));bevel(r_,.0008);O.append(r_)      # the wall-side rail is notched over the arm flange
    for x in(-.795,x1-.024):
        for F in(1.385,1.967): O.append(BX('op_leg',(x,F,(zp-.006+.517)/2),(.034,.034,zp-.006-.517),g,.002));O.append(BX('op_ft',(x+(.008 if x>-.6 else 0),F,.521),(.070,.070,.008),g,.002))
    # cushion on the panel, piped, slightly sat in
    cx,cF=-.630,1.800;c=BX('op_cush',(cx,cF,zp+.045),(.400,.370,.092),le,0);grid(c,.016)
    for vv in c.data.vertices:
        u=(vv.co.x-cx)/.200;w=(-vv.co.y-cF)/.185;e=max(abs(u),abs(w));r=min(1,max(0,(1-e)/.16));top=vv.co.z>zp+.05
        if top: vv.co.z+=.010*r**.5-.016*(1-r)**2-.013*math.exp(-((u**2+(w+.1)**2)/.25))
        if e>.98: k=1+.016*math.cos((vv.co.z-zp-.045)/.046*1.4);vv.co.x=cx+(vv.co.x-cx)*k;vv.co.y=-cF+(vv.co.y+cF)*k
    wobble(c,.0026,15,9);sm(c,60);O.append(c)
    for z in(zp+.079,zp+.012): O.append(tube('op_pipe',[V(cx+.2015*math.copysign(min(1,abs(math.cos(a))*1.34),math.cos(a)),cF+.1865*math.copysign(min(1,abs(math.sin(a))*1.34),math.sin(a)),z) for a in np.linspace(0,2*math.pi,41)[:-1]],.0034,le,8,.012,closed=True))
    # curved padded back rest on its cast arm (03/02 lower right)
    n0=len(O)
    pa=[V(-.900,1.6100,1.2480),V(-.900,1.6060,1.3300),V(-.900,1.5960,1.4200),V(-.900,1.6040,1.5000),V(-.900,1.6240,1.5700),V(-.900,1.6400,1.6060)];P=smooth_path(pa,.010);n=len(P);m=28;bm=bmesh.new();R=[]
    for i,p in enumerate(P):
        t=i/(n-1);d=(P[min(n-1,i+1)]-P[max(0,i-1)]).normalized();u=V(1,0,0);w=d.cross(u).normalized();e=min(1,min(t,1-t)/.075);e=.62+.38*math.sqrt(max(0,1-(1-e)**2));row_=[]
        for k in range(m):
            a=2*math.pi*k/m;x=.1170*e*math.copysign(abs(math.cos(a))**.55,math.cos(a));y=.0420*e*math.copysign(abs(math.sin(a))**.75,math.sin(a));bow=-.012*(x/.13)**2;row_.append(bm.verts.new(p+u*x+w*(y+ -bow)))
        R.append(row_)
    for A,Bq in zip(R,R[1:]):
        for k in range(m): bm.faces.new((A[k],A[(k+1)%m],Bq[(k+1)%m],Bq[k]))
    bm.faces.new(R[0]);bm.faces.new(R[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('backrest',bm,M['fi_vinyl']);wobble(o,.0014,10,6);sm(o,60);O.append(o)
    for s in(0,-1):
        q=[bm_.copy() for bm_ in []];p=P[s];O.append(tube('br_seam',[p+V(.0935*math.copysign(abs(math.cos(a))**.6,math.cos(a)),.030*math.sin(a)*1.0-.0+.012*(.8*math.cos(a))**2*(-1 if 1 else 1),(.0060 if s else -.0060)) for a in np.linspace(0,2*math.pi,29)[:-1]],.0036,M['fi_vinyl'],8,closed=True))
    ar=prism('br_arm',[(1.500,1.4620),(1.470,1.4620),(1.462,1.4500),(1.462,1.2000),(1.468,.9400),(1.505,.9400),(1.520,1.2300),(1.498,1.3300),(1.500,1.3900)],-.022,.022,frame(V(-.880,0,0),V(1,0,0)),g,.009,4);O.append(ar)
    O.append(BX('br_cl',(-.880,1.5190,1.4350),(.042,.046,.058),g,.006,None,3));cr=BX('br_rub',(-.8585,1.5190,1.4350),(.006,.032,.040),M['fi_brown'],.003);O.append(cr);O.append(CY('br_rb',V(-.8570,1.5190,1.4350),V(-.8530,1.5190,1.4350),.0090,M['copper'],24,.001));O.append(BX('br_plate',(-.880,1.5490,1.4350),(.110,.012,.090),g,.003))
    O.append(CY('br_piv',V(-.898,1.4870,.9700),V(-.840,1.4870,.9700),.0300,g,36,.004));O+=hexbolt('brp',V(-.840,1.4870,.9700),V(1,0,0),M['fi_nut'],.0150)
    # the same picture from camera 03/02, but 13 cm further inboard so that the pad clears the hull wall
    ey=V(1.007,2.052,1.680);K=Matrix.Translation(ey)@Matrix.Scale(.932,4)@Matrix.Translation(-ey)
    for o in O[n0:]: o.data.transform(K if o.matrix_basis==Matrix() else o.matrix_basis.inverted()@K@o.matrix_basis);o.data.update()
    pv=K@V(-.880,1.4870,.9700);O.append(CY('br_axle',V(-.9005,1.4870+.0365,pv.z),V(pv.x-.012,1.4870+.0365,pv.z),.0190,g,32,.003));O.append(CY('br_axf',V(-.9010,1.5235,pv.z),V(-.8900,1.5235,pv.z),.0420,g,40,.003))
    return O

# ================================================================ right sponson: splash panels, accessory box, conduit
def sponson_r(M):
    O=[];iv,g=M['ivory'],M['grey'];xi=-S.HULL_IN_X_UP if hasattr(S,'HULL_IN_X_UP') else -1.490;zf=flo
    # long side panel for the belt sacks: sheet on lugs, folded top rail
    a=frame(V(xi+.052,0,0),V(1,0,0));P=[(1.480,1.4700),(2.372,1.4700),(2.352,1.7450),(1.480,1.7450)];s=prism('sp_side',P,-.0060,0,a,iv,0);grid(s,.05);wobble(s,.0022,5,8);bevel(s,.0005,1,60);sm(s,28);O.append(s);O.append(BX('sp_rail',(xi+.0530,1.920,1.7340),(.0060,.880,.022),iv,.0012));O.append(BX('sp_rail2',(xi+.0440,1.920,1.7460),(.022,.880,.0020),iv,.0006))
    for F in(1.50,1.71,1.92,2.13,2.34): O.append(BX('sp_lug',(xi+.026,F,1.7250),(.054,.026,.004),iv,.001));O+=hexbolt('spb',V(xi+.0525,F,1.7180),V(1,0,0),iv,.0070)
    for F in(1.55,1.92,2.30): O.append(BX('sp_lug',(xi+.026,F,1.4900),(.054,.026,.004),iv,.001));O+=hexbolt('spb',V(xi+.0525,F,1.4980),V(1,0,0),iv,.0070)
    for k in range(8): O.append(BX('sp_hook',(xi+.0580,1.555+.1050*k,1.7340),(.004,.012,.028),iv,.001))
    # sheet for the belt sacks on the front plate right of the gusset (03/04: lettering "Gurtsäcke"), held on two welded lugs
    B=frame(fp(-1.1950,1.660,.0385),NIN);w=prism('sp_front',[(.245,.130),(.250,-.030),(.205,-.120),(-.245,-.120),(-.245,.130)],-.0012,0,B,iv,0);grid(w,.04);wobble(w,.0012,8,4);sm(w,28);O.append(w);O.append(prism('sp_frail',[(.240,.092),(.240,.0945),(-.240,.0945),(-.240,.092)],-.0002,.0010,B,iv,.0004))
    for x,zz in((.140,.108),(-.150,.108),(.160,-.085),(-.150,-.085)): O.append(prism('sp_dot',circ(.0125,24,x,zz),-.0395,.0008,B,iv,.0006))
    O+=[text('spt','Gurtsäcke',B@Matrix.Translation((.018,.0003,.0700)),.0200,M['ink'],.0003)]
    O.append(tube('sp_fbrk',[B@Vector((.2070,.0008,-.114)),B@Vector((.2080,.0030,-.165)),B@Vector((.215,.0035,-.215)),B@Vector((.255,.0035,-.218))],.0014,iv,8,.006))
    # small sheet box between gun and gusset, only the end of its lettering is readable on both photos ("...einsatz")
    xa,xb_,Ff,za,zb=-.6500,-.8080,2.3270,1.6160,1.7710;fb=lambda z:fi(z)+.001;bm=bmesh.new();q=[(xa,Ff,za),(xb_,Ff,za),(xb_,Ff,zb),(xa,Ff,zb),(xa,fb(za),za),(xb_,fb(za),za),(xb_,fb(zb),zb),(xa,fb(zb),zb)];v=[bm.verts.new(V(*k)) for k in q]
    for f_ in((0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([v[k] for k in f_])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('sp_gbox',bm,iv);bevel(o,.0030,2);grid(o,.03);wobble(o,.0009,9,5);sm(o,35);O.append(o)
    BF=frame(V((xa+xb_)/2,Ff,1.7320),V(0,-1,0));O.append(prism('sp_glid',rr(.166,.0800,.003,2,0,.0010),-.012,.0030,BF,iv,.0012));O.append(CY('sp_ghin',V(xa+.004,Ff-.0020,1.6900),V(xb_-.004,Ff-.0020,1.6900),.0034,iv,14,.0006));O+=[text('spt','einsatz',BF@Matrix.Translation((-.0290,.0032,.0130)),.0190,M['ink'],.0003)]
    O.append(BX('sp_glat',(-.7960,Ff-.0035,1.6700),(.0100,.0030,.044),iv,.0008));O+=hexbolt('spb',V(-.7960,Ff-.004,1.6560),V(0,-1,0),iv,.0050,False)
    # accessory box on its tray, wavy wire handle, two latches, pressed ribs
    cx,cF=-1.1650,1.7540;sl=math.atan(.0667);T_=T(cx,cF,zf(cF)+.006)@Matrix.Rotation(-sl,4,'X');Bx=lambda n,c,s_,m,b=.002:boxo(n,T_@Matrix.Translation((c[0],-c[1],c[2])),s_,m,b)
    O.append(Bx('ab_tray',(0,0,.008),(.150,.392,.0030),g,.0008))
    for x in(-.074,.074): O.append(Bx('ab_t2',(x,0,.018),(.0030,.392,.026),g,.0008))
    for F in(-.195,.195): O.append(Bx('ab_t3',(0,F,.018),(.150,.0030,.026),g,.0008))
    for F in(-.11,.11): O.append(Bx('ab_t4',(0,F,.002),(.110,.040,.010),M['fi_brown'],.002))
    b=Bx('ab_box',(0,0,.0860),(.120,.348,.150),g,0);grid(b,.03);wobble(b,.0010,9,2);bevel(b,.0030,2,50);sm(b,35);O.append(b);b=Bx('ab_lid',(0,0,.1700),(.128,.356,.026),g,0);grid(b,.03);wobble(b,.0008,9,3);bevel(b,.0030,2,50);sm(b,35);O.append(b)
    for x in(-.045,0,.045): O.append(Bx('ab_rib',(x,-.1745,.0800),(.012,.004,.120),g,.0018))
    wp=lambda x,F,z:T_@Vector((x,-F,z));O.append(tube('ab_hand',[wp(0,-.062,.183),wp(0,-.062,.203),wp(0,-.052,.210),wp(0,-.030,.2085),wp(0,-.012,.2150),wp(0,.012,.2150),wp(0,.030,.2085),wp(0,.052,.210),wp(0,.062,.203),wp(0,.062,.183)],.0032,g,10,.004))
    for F in(-.062,.062): O.append(Bx('ab_hl',(0,F,.1850),(.020,.024,.006),g,.0015))
    for x in(-.030,.030): O+=toggle(M,wp(x,-.1782,.166),(T_.to_3x3()@Vector((0,1,0))),.075,g)
    # two grey belt boxes in their own trays beside the gun, latch on the inboard end (03/02 behind the mount, 03/04 right edge)
    for F in(2.1470,2.0560):
        TB=T(-1.0150,F,zf(F)+.001)@Matrix.Rotation(-sl,4,'X');Bb=lambda n,c,s_,m,b=.002:boxo(n,TB@Matrix.Translation((c[0],-c[1],c[2])),s_,m,b)
        tr=Bb('bb_tray',(0,0,.0030),(.2900,.0800,.0030),g,0);cutc(tr,TB@Vector((.1080,0,.003)),V(0,0,1),.0170,.05,28);bevel(tr,.0008,1,50);sm(tr,30);O.append(tr)
        for t in(-.0390,.0390): O.append(Bb('bb_t2',(0,t,.0165),(.2900,.0026,.0290),g,.0008))
        for t in(-.1440,.1440): O.append(Bb('bb_t3',(t,0,.0165),(.0026,.0800,.0290),g,.0008))
        b=Bb('bb_box',(-.0480,0,.0800),(.1880,.0680,.1500),g,0);grid(b,.025);wobble(b,.0010,11,int(F*50));bevel(b,.0050,3,50);sm(b,35);O.append(b);b=Bb('bb_lid',(-.0480,0,.1500),(.1920,.0720,.0230),g,0);grid(b,.025);wobble(b,.0006,11,3);bevel(b,.0045,3,50);sm(b,35);O.append(b)
        for t in(-.0290,.0290): O.append(Bb('bb_rib',(.0470,t,.0700),(.0040,.0060,.1200),g,.0018))
        O.append(Bb('bb_strap',(-.0480,0,.1100),(.1915,.0715,.0100),g,.0015));O+=toggle(M,TB@Vector((.0480,0,.1420)),TB.to_3x3()@Vector((1,0,0)),.095,g);O.append(Bb('bb_hdl',(-.0480,0,.1635),(.0900,.0160,.0045),M['leather'],.0018))
        for t in(-.0480,.0480): O.append(Bb('bb_hc',(-.0480+t,0,.1635),(.0140,.0220,.0075),g,.0015))
        O.append(tube('bb_hook',[TB@Vector((.1480,.0100,.0300)),TB@Vector((.1540,.0100,.0220)),TB@Vector((.1540,-.0060,.0140)),TB@Vector((.1470,-.0060,.0080))],.0018,M['toolsteel'],8,.004))
    # conduit along the edge of the sponson, rises behind the gusset into a roof gland
    O.append(tube('sp_cond',[V(-.9200,1.4200,zf(1.42)+.012),V(-.9200,1.840,zf(1.84)+.011),V(-.9180,2.080,zf(2.08)+.011),V(-.8960,2.215,zf(2.215)+.012),V(-.8800,2.330,zf(2.33)+.012),V(-.8600,2.3760,1.3880),V(-.8410,2.3980,1.4280),V(-.8410,2.3960,1.5000),V(-.8420,2.3720,1.5700),V(-.8360,2.3420,1.6400),V(-.8220,2.3050,1.7100),V(-.8110,2.2800,1.7680)],.0100,iv,18))
    O.append(lathe('sp_gl',[(-.006,.0230),(.004,.0230),(.008,.0200),(.020,.0195),(.022,.0150),(.030,.0145),(.031,0)],V(-.8110,2.2780,1.7950),V(0,0,-1),iv,30,40));O.append(CY('sp_gn',V(-.8110,2.2780,1.7720),V(-.8110,2.2780,1.7600),.0190,iv,6,.002))
    for F in(1.55,1.95): O.append(tube('sp_cl',[V(-.9200+.0125*math.cos(a),F,zf(F)+.011+.0125*math.sin(a)) for a in np.linspace(-.6,math.pi+.6,14)],.0022,iv,8,.003));O.append(BX('sp_clf',(-.9450,F,zf(F)+.0015),(.026,.018,.003),iv,.0008));O+=hexbolt('spc',V(-.9480,F,zf(F)+.003),V(0,0,1),iv,.0065)
    # thin loom from the plate foot over the steering unit (03/04): three grey leads and a cut pipe end
    zg=1.2412;E1,E2,E3=pp(150,236,-110),pp(140,232,-90),pp(110,232,-70)      # the same leads that hang under the instrument panel
    LM=([V(-.8450,2.4000,1.4040),V(-.8000,2.4420,1.3880),V(-.6700,2.4580,1.3700),V(-.560,2.455,1.350),V(-.420,2.400,1.300),V(-.330,2.300,1.265),V(-.300,2.180,1.247),V(-.235,2.080,zg),V(-.1500,2.050,zg),V(-.0500,2.110,zg),V(.0400,2.180,1.2500),E1],
        [V(-.8500,2.3930,1.3940),V(-.8100,2.4380,1.3720),V(-.700,2.452,1.348),V(-.520,2.430,1.318),V(-.400,2.330,1.250),V(-.385,2.230,1.180),V(-.400,2.170,1.050),V(-.4080,2.1450,.900),V(-.4150,2.1050,.720),V(-.4300,2.0300,.690)],
        [V(-.8410,2.4030,1.4150),V(-.7600,2.4460,1.3860),V(-.6000,2.4480,1.3500),V(-.430,2.430,1.310),V(-.330,2.330,1.268),V(-.260,2.230,1.252),V(-.170,2.130,zg),V(-.0850,2.085,zg),V(.0200,2.140,zg+.001),V(.0900,2.2100,1.2560),E2])
    for q in LM:
        O+=braid('loom',q,.0040,M['fi_loom'],.010);a,b=q[0],q[1];d_=(b-a).normalized();O.append(CY('loomg',a-d_*.004,a+d_*.024,.0070,M['rubber'],20,.0015))
    for p,n in((V(-.6700,fi(1.370),1.3700),NIN),(V(-.2350,2.080,1.2355),V(0,0,1)),(V(-.0500,2.110,1.2355),V(0,0,1))):
        Mx=frame(p,n);O.append(prism('loomcl',rr(.040,.012,.003,2,0,.004),0,.0016,Mx,iv if n==NIN else g,.0005));O+=slotscrew('ps',Mx@Vector((.014,.0014,.004)),n,M['toolsteel'],.0036,.0016,.4)
    return O

# ================================================================ small things on the roof
def roof(M):
    O=[];iv,bk=M['ivory'],M['black'];Z=S.ROOF_IN_Z;dn=V(0,0,-1)
    # strip lamp on its two-bolt plate, braided lead held by clips
    a,b=V(-.2650,1.9640,1.7500),V(-.3660,1.8540,1.7500);d=(b-a).normalized();L=(b-a).length;sd=d.cross(dn).normalized();mid=(a+b)/2;Mx=Matrix((d,sd,d.cross(sd))).transposed().to_4x4()
    Mx.translation=mid+V(0,0,.0430);O.append(boxo('lp_plate',Mx,(L+.060,.042,.0045),iv,.0015))
    for t in(-1,1): O+=hexbolt('lpb',mid+d*t*(L/2+.017)+V(0,0,.0405),dn,iv,.0085,True);O.append(CY('lp_post',mid+d*t*(L/2-.022)+V(0,0,.043),mid+d*t*(L/2-.022)+V(0,0,.010),.0055,iv,14))
    O.append(lathe('lp_body',[(0,0),(0,.0100),(.002,.0118),(.016,.0118),(.018,.0104),(L-.034,.0104),(L-.032,.0118),(L-.018,.0118),(L-.016,.0104),(L-.010,.0104),(L-.010,0)],a,d,M['fi_lampm'],40,40));sh=lathe('lp_shade',[(.014,.0130),(L-.030,.0130),(L-.030,.0119),(.014,.0119)],a,d,M['fi_lampm'],48,40,True)
    boolean(sh,boxo('c',Matrix.Translation(mid+V(0,0,-.0250)-d*.004)@Mx.to_3x3().to_4x4(),(L-.056,.05,.040),None,.010));sm(sh,40);O.append(sh);O.append(CY('lp_glass',a+d*.018,a+d*(L-.035),.0107,M['lamp'],32,.001));O+=hexbolt('lpe',b-d*.011,d,M['bare'],.0070)
    q=[a+d*.004,a-d*.012+V(0,0,.004),V(-.2350,1.9950,1.7700),V(-.2300,2.0100,1.7900)];O+=braid('lp_lead',q,.0034,M['fi_braid'])
    O+=braid('rf_lead',[V(-.2350,2.0150,1.7880),V(-.2350,1.9700,1.7720),V(-.2300,1.8000,1.7690),V(-.2350,1.6200,1.7710),V(-.2400,1.4800,1.7760),V(-.2400,1.4150,1.7780)],.0036,M['fi_braid'])
    for p in(V(-.2350,1.9900,Z),V(-.2320,1.7100,Z),V(-.2400,1.4500,Z),V(-.0180,2.0280,Z)): O.append(BX('pclip',(p.x+.012,-p.y,Z-.0015),(.030,.012,.003),iv,.0008));O.append(tube('pclipl',[p+V(.0045*math.cos(t),0,-.0230 if p.x<-.1 else -.012)+V(0,0,.0050*math.sin(t)) for t in np.linspace(0,2*math.pi,13)[:-1]]if 0 else [p+V(.003,0,-.002),p+V(.0052,0,-.0250),p+V(0,0,-.0310),p+V(-.0052,0,-.0250),p+V(-.003,0,-.002)],.0016,iv,8,.003));O+=hexbolt('pcl',p+V(.018,0,-.003),dn,iv,.0055)
    # clamp block with cross bar and socket-head screw (03/02 top)
    O.append(BX('cb_blk',(.390,1.9620,Z-.0072),(.034,.0175,.0164),iv,.0008,None,2));O.append(BX('cb_bar',(.391,1.9330,Z-.0048),(.024,.0430,.0092),iv,.0010,None,2));O.append(weld('cb',[V(.4035,1.9535,Z-.0006),V(.4035,1.9120,Z-.0006)],.0035,iv,3));O.append(CY('cb_drop',V(.392,1.9120,Z-.004),V(.394,1.9050,Z-.0035),.0040,iv,12,.002,.0010))
    o=CY('cb_head',V(.392,1.9300,Z-.0195),V(.392,1.9300,Z-.0290),.0051,iv,30,.0008);boolean(o,CY('c',V(.392,1.9300,Z-.0250),V(.392,1.9300,Z-.040),.0025,None,6,0));sm(o,35);O.append(o);O.append(lathe('cb_scr',[(0,.0026)]+[(.0010*i,.0029 if i%2 else .0025) for i in range(1,17)]+[(.0165,0)],V(.392,1.9300,Z-.0200),V(0,0,1),iv,16,60))
    O.append(tube('cb_wire',[V(.394,1.9030,Z-.0010),V(.394,1.8930,Z-.0050),V(.396,1.8850,Z-.0110),V(.396,1.8870,Z-.0140)],.0008,M['bare'],8))
    # studs, weld blobs of removed lugs, a hexagon plug
    for x,F,r,h in((-.165,2.212,.0085,.026),(-.567,2.108,.0100,.040),(-.350,2.380,.0110,.024),(.640,2.330,.0090,.022),(.020,2.200,.0085,.016)): O.append(lathe('rf_stud',[(-.002,r+.004),(.002,r+.0035),(.004,r)]+[(.004+.0016*i,r-(.0008 if i%2 else 0)) for i in range(1,int((h-.006)/.0016))]+[(h-.002,r-.0005),(h,r-.002),(h,0)],V(x,F,Z),dn,iv,24,45))
    O.append(lathe('rf_plugn',[(.004,.0085),(.020,.0085),(.0215,.0070),(.0215,0)],V(-.567,2.108,Z-.034),dn,iv,6,20));O+=hexbolt('rf_b',V(.075,2.260,Z),dn,iv,.0135,True,.014);O.append(CY('rf_scr',V(-1.000,1.6480,Z),V(-1.000,1.6480,1.7350),.0070,iv,20));O+=hexbolt('rf_sn',V(-1.000,1.6480,1.7520),dn,iv,.0120,True,.010)
    rg=np.random.default_rng(8)
    for k,(x,F) in enumerate(((.060,2.090),(-.020,2.120),(.140,1.980),(.420,1.780),(.500,1.840),(-.440,1.700))):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=3,radius=1);
        for v in bm.verts: v.co=V(x,F,Z+.001)+Vector((v.co.x*.016,v.co.y*.008,v.co.z*.0055))*(1+.28*math.sin(v.co.x*5+k)*math.cos(v.co.y*6+k*2))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('weldblob',bm,iv);sm(o,60);O.append(o)
    for (x,F),(x2,F2) in(((.130,2.060),(.075,1.900)),((.035,2.000),(.000,1.880))): O.append(weld('oldseam',[V(x,F,Z+.0008),V(x2,F2,Z+.0008)],.0060,iv,int(x*99)))
    return O

def materials(M):
    c=lambda n,*a,**k: n in M or M.__setitem__(n,mats2.coat(n,*a,**k));f=lambda n,h,r: n in M or M.__setitem__(n,mats2.flat(n,h,r))
    f('fi_dialw','a4a69f',.4);f('fi_dialk','1c2023',.35);f('fi_dialr','7c2622',.4);f('fi_glass2','596066',.3);f('fi_olive','47481f',.16);f('fi_blue','2c5fae',.4);f('fi_engr','5d5c56',.5);f('fi_engr2','6d6950',.6);f('fi_film1','2c2b22',.06);f('fi_film2','3b2a22',.08);f('fi_film3','1c1d17',.06);f('fi_fleck','857a38',.4);f('fi_scr','4f4f46',.35);f('fi_green','3f7d76',.5);f('fi_silver','b9b6aa',.4);f('fi_worn','8f8c84',.45);f('fi_shadow','121313',.85);f('fi_orange','9c6c34',.5)
    c('fi_tape','17171a','1d1c1e',cast=.05,wear=.35,primer='2a2826',bare='4a4743',dust=.10,dirt=.4,dirtc='0c0b0a',rough=(.14,.30),grain=.5)
    c('fi_greyw','59626a','4c565e',cast=.12,wear=1.5,primer='5a4a40',bare='a09f9a',dust=.30,dustc='8c8577',dirt=.80,dirtc='211f1b',rough=(.28,.46),streak=.34,spot=.35,oil=.30)
    c('fi_gunw','26282b','303236',cast=.04,wear=1.8,primer='3a3835',bare='7d7b76',dust=.14,dirt=.35,dirtc='0f0e0d',rough=(.30,.46),metal=.35,spot=.35)
    c('fi_guncast','2b2d2f','34373a',cast=.55,wear=1.7,primer='3a3835',bare='7d7b76',dust=.20,dustc='8c8577',dirt=.55,dirtc='0f0e0d',rough=(.36,.54),metal=.2,spot=.4,oil=.35)
    c('fi_loom','8f8c78','7c7a69',cast=0,wear=.8,primer='6e6c5c',bare='b4b09c',dust=.2,dustc='8c8577',dirt=.55,dirtc='3a3730',rough=(.5,.65))
    c('fi_spoke','96979a','797b7d',cast=.12,wear=1.2,primer='5c5a56',bare='c9c9c6',dust=.12,dirt=.75,dirtc='3a3835',rough=(.30,.48),metal=.75,spot=1.3)
    c('fi_worn2','77756f','66645f',cast=.05,wear=1.6,primer='4a4038',bare='b2afa6',dust=.1,dirt=.6,dirtc='2a2622',rough=(.28,.42),metal=.8)
    c('fi_worngrey2','34383b','2b2f32',cast=.10,wear=2.2,primer='5a5650',bare='9a9a96',dust=.2,dirt=.5,dirtc='1f1d1a',rough=(.30,.46),metal=.2)
    c('fi_pale','cfcab0','c2bb9a',cast=.05,wear=1.8,primer='a39f90',bare='c9c6ba',dust=.10,dirt=.35,dirtc='7a6c4a',rough=(.22,.36),spot=.3)
    c('fi_lip','a39a83','8e8570',cast=0,wear=.6,primer='7a6f55',bare='c9c3b2',dust=.08,dirt=.45,dirtc='3a3224',rough=(.28,.42),metal=.7)
    c('fi_fibre','8d6b4f','765540',cast=.2,wear=1.6,primer='a98a68',bare='b89c78',dust=.15,dirt=.4,dirtc='3a251a',rough=(.7,.85),spot=.8)
    c('fi_gydial','97937f','8a8672',cast=0,wear=.3,primer='6a6656',bare='6a6656',dust=.1,dirt=.4,rough=(.25,.4))
    c('fi_nut','6f695e','625c52',cast=.05,wear=.7,primer='5a5044',bare='a8a398',dust=.1,dirt=.5,dirtc='2e2822',rough=(.28,.42),metal=.85)
    c('fi_panel','1d1f23','232529',cast=.10,wear=.9,primer='4a4a4a',bare='5f6264',dust=.08,dustc='6f695e',dirt=.3,dirtc='1c1b1a',rough=(.42,.56),spot=.1)
    c('fi_grey2','424d57','3b454e',cast=.05,wear=.9,primer='4a4a4a',bare='9a9c9a',dust=.12,dirt=.45,dirtc='2b2a28',rough=(.32,.46))
    c('fi_plate','2b2c2f','333335',cast=0,wear=.7,primer='4a4a48',bare='a5a398',dust=.15,dirt=.3,dirtc='1a1918',rough=(.30,.44))
    c('fi_braid','45474a','515356',cast=0,wear=.6,primer='5a5a58',bare='a9a9a4',dust=.2,dustc='8c8577',dirt=.6,dirtc='2e2b28',rough=(.45,.6),metal=.4)
    c('fi_cast','59626a','4a545c',cast=.80,wear=1.4,primer='5a4a40',bare='a09f9a',dust=.36,dustc='8c8577',dirt=.85,dirtc='1f1d19',rough=(.27,.48),streak=.36,spot=.45,oil=.45)
    c('fi_lever','6b6864','5d5a56',cast=.05,wear=1.4,primer='4a4038',bare='a5a29a',dust=.1,dirt=.5,dirtc='2e2822',rough=(.28,.42),metal=.8)
    c('fi_worngrey','56636d','4d5962',cast=.10,wear=2.2,primer='6a5a50',bare='9a9a96',dust=.3,dustc='8c8577',dirt=.7,dirtc='26241f',rough=(.34,.5),metal=.1)
    c('fi_tube','20221f','262825',cast=.03,wear=.9,primer='3a3a34',bare='6a6860',dust=.12,dirt=.3,dirtc='10100e',rough=(.16,.28))
    c('fi_tan','8a7d58','7d714f',cast=.10,wear=.4,primer='6a5f44',bare='a59870',dust=.2,dirt=.5,dirtc='4a4030',rough=(.8,.92),grain=1.6)
    c('fi_case','584527','493820',cast=0,wear=.7,primer='3a2d18',bare='8d7a4c',dust=.10,dustc='7d705a',dirt=.45,dirtc='2c2416',rough=(.28,.44))
    c('fi_rub','232322','2a2a28',cast=.1,wear=.2,primer='303030',bare='454542',dust=.35,dirt=.3,rough=(.62,.78))
    c('fi_gyro','4a5154','40474b',cast=.10,wear=1.7,primer='3c4044',bare='a5a398',dust=.12,dirt=.45,dirtc='1c1b19',rough=(.32,.48),spot=.45)
    c('fi_wornlid','8a8f86','a8a48e',cast=.04,wear=1.4,primer='7c4636',bare='b5b09c',dust=.4,dustc='b8ad8a',dirt=.4,dirtc='4a4438',rough=(.36,.5),spot=.5)
    c('fi_kzf','232f26','1d2820',cast=.10,wear=.8,primer='5a3a30',bare='8a7a5a',dust=.12,dirt=.4,dirtc='12180f',rough=(.18,.30),spot=.1)
    c('fi_brown','453d38','504741',cast=.08,wear=.3,primer='5a4a42',bare='6a5850',dust=.15,dustc='7d6f62',dirt=.35,dirtc='1c1614',rough=(.46,.60))
    c('fi_gun','1e1f22','26272a',cast=.03,wear=1.1,primer='2e2d2c',bare='7a7874',dust=.10,dirt=.3,dirtc='0c0c0c',rough=(.26,.38),metal=.5)
    c('fi_oldbrass','7a5a3a','6a4a34',cast=.1,wear=.8,primer='5a3a2a',bare='b9955e',dust=.1,dirt=.5,dirtc='2a1f17',rough=(.3,.46),metal=.7)
    c('fi_primer','5e2a20','4c2118',cast=.10,wear=.4,primer='7c4636',bare='b5b09c',dust=.1,dirt=.3,dirtc='4a2018',rough=(.45,.6))
    c('fi_padl','4b4d4b','3e403e',cast=.30,wear=1.9,primer='7d7a70',bare='b9b3a4',dust=.25,dustc='77756c',dirt=.5,dirtc='191a19',rough=(.50,.68),spot=.35)      # greyed oilcloth with a frayed pale seam (03/04)
    c('fi_padw','5e5049','85776c',cast=.2,wear=1.6,primer='94857a',bare='c2b6a8',dust=.1,dirt=.4,dirtc='2a1c16',rough=(.40,.55))
    c('fi_vinyl','121213','18181a',cast=.05,wear=.2,primer='1c1c1c',bare='303030',dust=.12,dirt=.2,rough=(.22,.36))
    c('fi_radio','3a3e40','42474a',cast=.35,wear=.7,primer='4a4a48',bare='8f8f8a',dust=.12,dirt=.3,dirtc='1a1a19',rough=(.50,.66),grain=2.0)
    c('fi_radiocase','343a3e','3c4246',cast=.10,wear=1.0,primer='4a4a48',bare='8f8f8a',dust=.25,dirt=.3,dirtc='1a1a19',rough=(.42,.56))
    c('fi_felt','7a6652','6d5a49',cast=.1,wear=.6,primer='5a4a3c',bare='9a8a72',dust=.3,dirt=.5,dirtc='3a2f26',rough=(.85,.95),grain=1.6)
    c('fi_wornguard','4c5861','434e56',cast=.15,wear=3.0,primer='6a6a66',bare='a9aba8',dust=.15,dirt=.5,dirtc='26241f',rough=(.30,.46),spot=.7)
    c('fi_rust','5a3a2c','4a2e24',cast=.2,wear=.8,primer='3a241c',bare='7a6a5c',dust=.25,dirt=.7,dirtc='1e1613',rough=(.55,.75),spot=.6)
    c('fi_buf','1c1110','170e0d',cast=0,wear=.3,primer='4a2a22',bare='7a5a4a',dust=.1,dirt=.4,dirtc='120807',rough=(.20,.32),grain=.5)
    c('fi_fuse1','2b1c1d','221617',cast=0,wear=1.0,primer='5a3a34',bare='6a5a50',dust=.12,dirt=.4,dirtc='100b0c',rough=(.24,.40),grain=.5)
    c('fi_fuse2','270f12','1f0c0e',cast=0,wear=1.0,primer='5a2e28',bare='7a5a4a',dust=.12,dirt=.4,dirtc='140809',rough=(.24,.40),grain=.5)
    c('fi_paper','cfc6a2','c2b78e',cast=0,wear=.4,primer='a89a70',bare='9a9078',dust=.3,dustc='a08c5c',dirt=.6,dirtc='5e4f30',rough=(.45,.62),spot=.4)
    f('fi_lampred','3e070b',.12)
    c('bakeblack','17171a','1e1e20',cast=0,wear=.4,primer='2a2a2a',bare='4a4a48',dust=.12,dirt=.2,dirtc='0c0b0a',rough=(.20,.34),grain=.5)
    c('fi_lampm','3a3d42','45484c',cast=.05,wear=1.0,primer='3a3a3a',bare='9a9c9e',dust=.12,dirt=.3,dirtc='141210',rough=(.24,.36),metal=.4)
def flat_(L):
    for o in L:
        if isinstance(o,(list,tuple)): yield from flat_(o)
        elif o is not None: yield o
class quick:
    """while this module builds, finished parts stay out of the scene: every bpy operator re-evaluates the whole scene, which made the build time grow with the square of the part count.  Same meshes, same results; everything is put back at the end."""
    def __enter__(s):
        import build as B_,lib as L_
        s.tmp=bpy.data.scenes.new('quick');s.col=s.tmp.collection.objects;s.new=[];s.old=[];ap=B_.apply
        def link_(o,mat=None):
            s.new.append(o)
            if mat: o.data.materials.append(mat)
            return o
        def sm_(o,ang=30):
            me=o.data
            if ang>=180: me.shade_smooth();return
            a=me.attributes.get('sharp_edge');n=len(me.edges);k=np.zeros(n,bool)
            if a: a.data.foreach_get('value',k)
            me.shade_smooth();me.set_sharp_from_angle(angle=math.radians(ang))
            if k.any():
                a=me.attributes.get('sharp_edge') or me.attributes.new('sharp_edge','BOOLEAN','EDGE');q=np.zeros(n,bool);a.data.foreach_get('value',q);a.data.foreach_set('value',q|k)
        def apply_(o,m):
            L=[o]+([m.object] if getattr(m,'object',None) else []);[s.col.link(q) for q in L]
            with bpy.context.temp_override(scene=s.tmp,view_layer=s.tmp.view_layers[0],object=o,active_object=o,selected_objects=[o]): bpy.ops.object.modifier_apply(modifier=m.name)
            [s.col.unlink(q) for q in L]
        for md in(B_.__dict__,L_.__dict__,globals()):
            for n,f in(('link',link_),('sm',sm_),('apply',apply_)):
                if n in md: s.old.append((md,n,md[n]));md[n]=f
        return s
    def __exit__(s,*a):
        for md,n,f in s.old[::-1]: md[n]=f
        have=set(bpy.data.objects);C=bpy.context.scene.collection.objects
        for o in s.new:
            try:
                if o in have and o.name not in C: C.link(o)
            except ReferenceError: pass
        bpy.data.scenes.remove(s.tmp)
PARTS=(visor,column,panel,selector,gearbox,steering,brakes,linkage,seat,floorpanel,bin_k,gyro,left_wall,springs,mg,rack,operator,sponson_r,roof)
def build(M):
    with quick(): return build_(M)
def build_(M):
    import os;materials(M);only=os.environ.get('FI_ONLY','');L=[]
    for f in PARTS:
        if only and f.__name__ not in only.split(',') or f.__name__ in os.environ.get('FI_SKIP','').split(','): continue
        t=time.process_time();x=list(flat_(f(M)));L+=x
        if os.environ.get('FI_T'): print('##',f.__name__,ntris(x),len(x),round(time.process_time()-t,1),flush=True)
    G={'front_in':L,'steering_wheel':wheel(M),'lever_l':lever(M,'lever_l'),'lever_r':lever(M,'lever_r')}
    for o in L:
        if o.data.materials and o.data.materials[0] and o.data.materials[0].name.startswith('fi_silver') and max(o.dimensions)<.08 and o.get('front') is not None: o['lo']=0
    return G
