"""Power pack of the T-34-85: group `engine` = V-2-34 on its sub-frame, clutch with fan, fan partition, gearbox, starter, side clutches with brakes, radiators, oil radiator, oil and fuel tanks,
spring shafts of wheels 4 and 5, batteries, air cleaners, heater, exhaust pipes.  Sizes, places, sources: spec/engine.md.
Main sources: [R fig 5] long section, [R fig 8] engine bay from above, [R fig 9] transmission bay from behind, [R fig 67-69] engine, [R fig 116-118] transmission, [R fig 130-134] gearbox, [R fig 76-80] fuel, [R fig 90] air cleaner, photos drive/01-14.
ENGINE AXES: x = vehicle left, y = back from the front face of the crankcase, w = up from the crankshaft.  BANK AXES: p = across the bank, outwards, y, a = up along the cylinders."""
from lib import *
import spec as S
from running import cast,smin,smax,rb,poly2,lump,shell,fil,lo
from in_common import fast,park,spring,rrect
X_,F_,Z_=Vector((1,0,0)),Vector((0,-1,0)),Vector((0,0,1))
# ------------------------------------------------------------------ where the big things stand (x, F, z)
AZ=.876                                    # crankshaft = fan = gearbox shafts = side clutches [R fig 5: .857 +-.015; the fan needs .41 over the floor]
EF=-.420                                   # front face of the crankcase, 45 mm behind the engine wall [R fig 5, 8]
_dz=AZ-S.SPROCKET[1];AF=S.SPROCKET[0]+math.sqrt(.262**2-_dz**2)      # axis of the side clutches: .262 from the sprocket axis (pinion and gear 10:57) [R fig 5: .235, fig 116: .275]
FAN_R=.407;FAN_F=(-1.722,-1.920)           # front ring, rear disc [R fig 116]
PF=S.BULKHEAD_FAN_F
CY=[.1675+.175*i for i in range(6)]        # cylinders, 175 mm apart
XI=S.HULL_LOW_X_IN;FL=S.HULL_FLOOR_Z_IN+.004
E=lambda x,y,w:Vector((x,-EF+y,AZ+w))
TE=Matrix.Translation((0,-EF,AZ))
C3=math.cos(math.pi/6);BANK=TE@Matrix(((C3,0,.5,0),(0,1,0,0),(-.5,0,C3,0),(0,0,0,1)))
B=lambda p,y,a:BANK@Vector((p,y,a))
BN=lambda p,y,a:(BANK.to_3x3()@Vector((p,y,a))).normalized()
XS=(.715,.862)                             # spring shafts of wheels 4, 5: x from, to
SH=lambda f0,z:f0-.40*(1.36-z)             # their middle line leans back towards the wheel [R fig 8 top, trunnion below]
xs_=lambda z:np.interp(z,[S.SPONSON_Z,S.HULL_ROOF_Z_IN],[S.SIDE_IN[0][0],S.SIDE_IN[1][0]])      # inner face of the slanting side
# ------------------------------------------------------------------ many small equal parts in one object
def _tm(rings,n,ph=0):
    v=[];f=[]
    for z,r in rings:
        if r==0: v.append((0,0,z))
        else: v+=[(r*math.cos(2*math.pi*k/n+ph),r*math.sin(2*math.pi*k/n+ph),z) for k in range(n)]
    i=0
    for (z0,r0),(z1,r1) in zip(rings,rings[1:]):
        for k in range(n):
            j=(k+1)%n
            if r1==0: f.append((i+k,i+j,i+n))
            else: f.append((i+k,i+j,i+n+j,i+n+k))
        i+=n
    f.append(tuple(range(n))[::-1])
    if rings[-1][1]: f.append(tuple(range(i,i+n)))
    return np.array(v,float),f
_R=1/math.sqrt(3)
NUT=_tm([(0,_R),(.68,_R),(.80,.47),(.80,.27),(1.12,.27),(1.20,.20)],6)              # af 1, stud end sticks out
BOLT=_tm([(0,_R),(.52,_R),(.62,.46)],6)
RIV=_tm([(0,1),(.38,.84),(.62,.46),(.70,0)],8)
def many(name,tm,items,mat,s,ang=30):
    """items [(point,axis[,turn])] -> one object with a copy of the template at each, size s"""
    V0,F0=tm;vs=[];fs=[];n=len(V0)
    for i,it in enumerate(items):
        p,a=Vector(it[0]),Vector(it[1]);q=np.array(a.normalized().to_track_quat('Z','Y').to_matrix()@Matrix.Rotation(it[2] if len(it)>2 else (i*2.399)%6.283,3,'Z'));vs.append(V0*s@q.T+np.array(p));fs+=[tuple(k+i*n for k in f) for f in F0]
    me=bpy.data.meshes.new(name);me.from_pydata(np.concatenate(vs).tolist(),[],fs);me.update();o=bpy.data.objects.new(name,me);bpy.context.scene.collection.objects.link(o);o.data.materials.append(mat);sm(o,ang);return o
def cylp(name,a,b,r,mat,seg=24,c=.0015):
    a,b=Vector(a),Vector(b);L=(b-a).length;c=min(c,r*.4,L*.3);return lathe(name,[(0,0),(0,r-c),(c,r),(L-c,r),(L,r-c),(L,0)],a,b-a,mat,seg,32)
def mat4(p,y,z=(0,0,1)): return frame(p,y,z)
def boxat(name,p,size,mat,bev=.003,seg=2,rot=0,ax='Z'): return boxo(name,Matrix.Translation(Vector(p))@Matrix.Rotation(rot,4,ax),size,mat,bev,seg)
def hose(name,a,b,r,M,n=None):
    """rubber sleeve over a pipe joint, two band clamps with screws"""
    a,b=Vector(a),Vector(b);d=(b-a).normalized();L=(b-a).length;o=[lathe(name,[(0,r+.0005),(0,r+.0045),(.002,r+.0055),(L-.002,r+.0055),(L,r+.0045),(L,r+.0005)],a,d,M['rubber'],28,32,True)]
    for t in(.18,.82):
        c=a+d*(L*t-.005);o.append(lathe(name+'_clamp',[(0,r+.0048),(0,r+.0068),(.010,r+.0068),(.010,r+.0048)],c,d,M['steelin'],28,32,True));u=d.orthogonal().normalized();o.append(cylp(name+'_lug',c+d*.005+u*(r+.011)-d.cross(u)*.012,c+d*.005+u*(r+.011)+d.cross(u)*.012,.0035,M['steelin'],10,.0008))
        o.append(boxo(name+'_lug',Matrix(((*d,),(*u,),(*d.cross(u),))).transposed().to_4x4(),(.010,.012,.012),M['steelin'],.001,1));o[-1].data.transform(Matrix.Translation(c+d*.005+u*(r+.010)))
    return o
def pipe(name,pts,r,mat,seg=16,step=.02): return tube(name,[Vector(p) for p in pts],r,mat,seg,step)
def sheet(name,poly,M,t,mat,bev=.0008): return prism(name,poly,0,t,M,mat,bev,1)
def strap(name,pts,w,t,mat,side): 
    from in_common import bar
    return bar(name,[Vector(p) for p in pts],w,t,mat,side)
# ------------------------------------------------------------------ castings of the engine (fields in engine or bank axes)
def f_crankcase(x,y,w,h):
    X=np.abs(x);d=poly2(X,w,[(-.06,.249),(.0215,.2475),(.2010,.1440),(.2030,.0300),(.2100,.0),(-.06,0)],.007);d=smax(d,np.abs(y-.590)-.590,.006)
    for k in range(7):                                       # wall ribs at the main bearings
        d=smin(d,smax(poly2(X,w,[(.19,0),(.236,0),(.236,.020),(.2115,.112),(.19,.112)]),np.abs(y-(.080+.175*k))-.0045,.003),.008)
    fl=rb((X,y,w),(-.06,-.004,0),(.2550,1.184,.0170),.003);d=smin(d,fl,.007)
    for a,b in((.120,.300),(.930,1.110)):                    # feet with two bolt pillars each [photo 05]
        ft=smax(poly2(X,w,[(.17,.178),(.222,.160),(.262,.050),(.292,.030),(.300,.026),(.300,0),(.17,0)],.006),np.abs(y-(a+b)/2)-(b-a)/2,.008);po=smax(poly2(X,w,[(.236,.060),(.312,.022),(.312,.2),(.236,.2)]),np.abs(y-(a+b)/2)-.050,.010);ft=smax(ft,-po,.008);d=smin(d,ft,.010)
        for c in(a+.028,b-.028): d=smin(d,smax(np.sqrt((X-.274)**2+(y-c)**2)-.0165,np.maximum(w-.064,-w),.003),.008)
    for a in(.420,.640): d=smin(d,rb((X,y,w),(.190,a,.045),(.2090,a+.110,.128),.004),.004)
    r=np.sqrt(x*x+w*w);d=smin(d,smax(r-(.150-.45*np.maximum(y-1.18,0)),np.maximum(y-1.235,1.1-y),.006),.010);d=smax(d,-w,.001)
    d=smin(d,smax(poly2(X,w,[(-.06,.232),(.052,.232),(.052,.300),(-.06,.300)],.004),np.minimum(np.minimum(np.abs(y-.33),np.abs(y-.58)),np.abs(y-.83))-.016,.004),.006)      # three bearers of the fuel pump
    return d+lump(d.shape,h,.014,3,.00022)+lump(d.shape,h,.06,4,.0005)
def f_sump(x,y,w,h):
    X=np.abs(x);z=w-.030*np.clip((np.abs(y-.62)-.22)/-.12,0,1);d=poly2(X,z,[(-.06,.02),(.208,.02),(.2050,-.045),(.1720,-.125),(.1230,-.188),(.1080,-.236),(.100,-.245),(-.06,-.245)],.012);d=smax(d,np.abs(y-.590)-.588,.012)
    fl=rb((X,y,w),(-.06,-.004,-.0170),(.2550,1.184,-.0004),.003);d=smin(d,fl,.007)
    for k in range(6): d=smin(d,smax(poly2(X,w,[(.13,-.010),(.226,-.010),(.226,-.022),(.186,-.118),(.13,-.200)]),np.abs(y-(.1675+.175*k))-.004,.003),.008)
    r=np.sqrt(x*x+w*w);d=smin(d,smax(r-(.150-.45*np.maximum(y-1.18,0)),np.maximum(y-1.235,1.1-y),.006),.010)
    d=smax(d,w+.0004,.0005);return d+lump(d.shape,h,.014,5,.00022)+lump(d.shape,h,.06,6,.0005)
def f_block(p,y,a,h):
    d=rb((p,y,a),(-.0860,.062,.200),(.0860,1.148,.480),.010);yc=np.abs((y-.080)%.175-.0875);cy=np.maximum(np.sqrt(p*p+yc**2)-.0965,np.maximum(.232-a,a-.462));cy=np.maximum(cy,np.abs(y-.605)-.540);d=smin(d,cy,.006)
    d=smin(d,rb((p,y,a),(-.1010,.056,.2160),(.1010,1.154,.2330),.004),.004);d=smin(d,rb((p,y,a),(-.1000,.056,.4640),(.1000,1.154,.4815),.004),.004)
    hd=rb((p,y,a),(-.0980,.056,.4845),(.0980,1.154,.5660),.008);e=np.sqrt(((yc)/.064)**2+((a-.5180)/.037)**2);hd=smin(hd,np.maximum((e-1)*.037,np.abs(p)-.1080),.004)
    hd=smin(hd,rb((p,y,a),(-.1060,.048,.5520),(.1060,1.162,.5655),.003),.003);d=np.minimum(d,hd);return d+lump(d.shape,h,.014,7,.00022)+lump(d.shape,h,.06,8,.0004)
def f_cover(p,y,a,h):
    d=poly2(p,a,[(.1005,.560),(.0985,.655),(.0800,.6920),(-.0720,.6900),(-.0960,.6500),(-.1000,.560)],.016);e=np.maximum(.052+.16*(a-.567)-y,y-1.158+.10*(a-.567));d=smax(d,e,.022);d=np.maximum(d,.5664-a)
    d=smin(d,rb((p,y,a),(-.1070,.047,.5664),(.1070,1.163,.5760),.003),.005)
    for k in range(13):
        for q in(1,-1): d=smin(d,np.sqrt((p-q*.0990)**2+(y-(.066+k*.0899))**2+(np.maximum(a-.583,0))**2)-.0095+100*(a<.5664),.004)
    return d+lump(d.shape,h,.014,9,.00020)+lump(d.shape,h,.09,10,.0009)
def f_exhaust(x,y,w,h):
    """left collector: six humped branches into a pipe that is closed in front and open at the rear"""
    pi=np.sqrt((x-.3740)**2+(w-.2980)**2);d=np.maximum(np.sqrt((x-.3740)**2+(w-.2980)**2+np.maximum(.120-y,0)**2)-.0575,y-1.196)
    for c in CY:
        yy=np.maximum(np.abs(y-c)-.0265,0)
        g=np.full(np.broadcast(x,y,w).shape,1e9,np.float32)
        for (x0,w0),(x1,w1) in zip([(.3450,.3950),(.3640,.3990),(.3760,.3800)],[(.3640,.3990),(.3760,.3800),(.3760,.3000)]):
            ex,ew=x1-x0,w1-w0;t=np.clip(((x-x0)*ex+(w-w0)*ew)/(ex*ex+ew*ew),0,1);g=np.minimum(g,np.sqrt((x-x0-ex*t)**2+(w-w0-ew*t)**2+yy**2))
        d=smin(d,g-.0375,.024)
        pp=x*C3-w*.5;aa=x*.5+w*C3;d=np.maximum(d,.1105-pp);fl=np.maximum((np.sqrt((np.abs(y-c)/.074)**2+((aa-.518)/.042)**2)-1)*.042,np.abs(pp-.1145)-.0040);d=smin(d,fl,.004)
    d=smin(d,np.maximum(pi-.0800,np.abs(y-1.190)-.0060),.003);d=np.maximum(d,-(np.maximum(pi-.0520,1.10-y)));return d+lump(d.shape,h,.016,11,.00035)
def f_intake(x,y,w,h):
    d=np.maximum(np.sqrt((x-.1170)**2+(w-.5400)**2+np.maximum(.140-y,0)**2)-.0450,y-1.150)
    for c in CY:
        yy=np.maximum(np.abs(y-c)-.022,0);x0,w0,x1,w1=.1170,.5360,.1720,.5060;ex,ew=x1-x0,w1-w0;t=np.clip(((x-x0)*ex+(w-w0)*ew)/(ex*ex+ew*ew),0,1);g=np.sqrt((x-x0-ex*t)**2+(w-w0-ew*t)**2+yy**2);d=smin(d,g-.0340,.022)
        pp=x*C3-w*.5;aa=x*.5+w*C3;d=np.maximum(d,pp+.1085);fl=np.maximum((np.sqrt((np.abs(y-c)/.066)**2+((aa-.518)/.040)**2)-1)*.040,np.abs(pp+.1125)-.0040);d=smin(d,fl,.004)
    d=smin(d,np.maximum(np.sqrt((x-.1170)**2+(w-.5400)**2)-.0520,np.abs(y-1.145)-.005),.003);d=np.maximum(d,-np.maximum(np.sqrt((x-.1170)**2+(w-.5400)**2)-.0400,1.08-y));return d+lump(d.shape,h,.016,12,.00035)
def engine(M):
    A=M['alu'];CB=M['castbare'];st=M['steelin'];bk=M['black'];o=[];L=[]                       # o: middle or both sides, L: left side, mirrored at the end
    H=.0036
    o+=move([cast('crankcase',f_crankcase,(-.318,-.012,-.008),(.318,1.246,.305),H,A,70000,40),cast('sump',f_sump,(-.268,-.012,-.254),(.268,1.246,.006),H,A,42000,40)],TE)
    b=[cast('block',f_block,(-.116,.040,.192),(.116,1.170,.574),H,A,52000,40),cast('headcover',f_cover,(-.114,.038,.560),(.114,1.172,.700),H,A,26000,40)];move(b,BANK);L+=b
    L+=move([cast('exhaustman',f_exhaust,(.296,.052,.230),(.446,1.204,.452),H,M['exhaust'],34000,60),cast('intakeman',f_intake,(.062,.084,.484),(.226,1.158,.594),H,A,22000,60)],TE)
    # nuts: cover studs, head studs, exhaust and intake flanges, cylinder block feet, crankcase joint
    a_=BN(0,0,1);po=BN(1,0,0);it=[(B(q*.0990,.066+k*.0899,.5915),a_) for k in range(13) for q in(1,-1)];it+=[(B(q*.0945,.080+.175*k,.2325),a_) for k in range(7) for q in(1,-1)]
    L.append(many('covernut',NUT,it,st,.0130))
    L.append(many('headnut',NUT,[(B(.1180,c+q*.058,.518+e*.022),po) for c in CY for q in(1,-1) for e in((1,) if q>0 else (-1,))]+[(B(-.1160,c+q*.050,.518+e*.022),-po) for c in CY for q in(1,-1) for e in(1,-1)],M['castbare'],.0130))
    L.append(many('casenut',NUT,[(E(.2440,y,.0170),Z_) for y in(.012,.060,.108,.330,.390,.450,.510,.570,.630,.690,.750,.810,.870,.918,1.125,1.170)],st,.0130));L.append(many('casebolt',BOLT,[(E(.2440,y,-.0168),-Z_) for y in(.012,.060,.108,.180,.240,.330,.390,.450,.510,.570,.630,.690,.750,.810,.870,.918,.985,1.050,1.125,1.170)],st,.0130))
    L.append(many('footnut',NUT,[(E(.274,y,.0640),Z_) for y in(.148,.272,.958,1.082)],st,.0240));L.append(many('platebolt',BOLT,[(E(.2088,a+u,w),X_) for a in(.420,.640) for u in(.012,.098) for w in(.056,.117)],st,.0100))
    for y in [.080+.175*k for k in range(7)]:                 # core plugs between the exhaust ports, dark dished discs
        L.append(lathe('coreplug',[(0,.0145),(0,.0225),(.0022,.0225),(.0028,.0205),(.0004,.0185),(.0004,0),(-.002,0),(-.002,.0145)][:6],B(.0982,y,.5150),po,CB,20,30))
    # injectors with their caps on the inner edge of the covers
    for c in CY: L.append(lathe('injcap',[(0,0),(0,.0230),(.004,.0240),(.010,.0215),(.016,.0120),(.028,.0110),(.030,.0095),(.030,0)],B(-.0870,c,.6000),BN(-.80,0,.60),A,20,40))
    # inclined shafts up the front of each bank, with collars [photo 04]
    L.append(lathe('inclshaft',[(.196,0),(.196,.0400),(.206,.0410),(.216,.0400),(.219,.0290),(.300,.0270),(.480,.0270),(.484,.0350),(.500,.0360),(.500,0)],BANK@Vector((-.0300,.030,0)),a_,A,28,34))
    L.append(boxo('headend',BANK@Matrix.Translation((-.0100,.040,.5300)),(.150,.034,.070),A,.010,3));L.append(lathe('camend',[(0,.0),(0,.0290),(.012,.0290),(.014,.0270),(.014,.0)],B(.0350,.050,.6250),F_,A,28,30));L.append(lathe('camend',[(0,.0),(0,.0290),(.012,.0290),(.014,.0270),(.014,.0)],B(-.0400,.050,.6250),F_,A,28,30))
    L.append(many('camnut',NUT,[(B(q+.0230*math.cos(t),.0360,.6250+.0230*math.sin(t)),F_) for q in(.035,-.040) for t in(.5,2.07,3.64,5.21)]+[(B(x,.0230,w),F_) for x in(-.070,-.010,.050) for w in(.506,.553)],st,.0100))
    L.append(prism('lifteye',[(-.026,0),(.026,0),(.026,.030),(.012,.052),(-.012,.052),(-.026,.030)],0,.008,BANK@Matrix(((0,1,0,-.1070),(1,0,0,.200),(0,0,1,.560),(0,0,0,1))),CB,.002))
    # front: main drive cover, square lid with crossed ribs, oil feed
    f=lambda x,w,y=0:E(x,y,w)
    o.append(lathe('frontcover',[(-.010,0),(-.010,.158),(.006,.158),(.009,.155),(.009,.118),(.016,.112),(.020,.108),(.020,.070),(.026,.064),(.026,.038),(.032,.034),(.032,0)],f(0,0),F_,A,64,30))
    o.append(many('frontnut',NUT,[(f(.140*math.cos(t),.140*math.sin(t),-.008),F_) for t in np.linspace(.2,2*math.pi+.2,12,False)]+[(f(.091*math.cos(t),.091*math.sin(t),-.0195),F_) for t in np.linspace(.4,2*math.pi+.4,8,False)],st,.0130))
    n0=prism('neck',[(-.060,.100),(.060,.100),(.075,.215),(.040,.243),(-.040,.243),(-.075,.215)],-.012,.006,mat4(f(0,0),F_),A,.004,2);o.append(n0)
    o.append(boxat('sqlid',f(0,.185,-.010),(.098,.012,.098),CB,.004,2));o+=[boxat('sqrib',f(0,.185,-.018),(.112,.008,.008),CB,.002,1,q*math.pi/4,'Y') for q in(1,-1)];o.append(lathe('sqboss',[(0,0),(0,.016),(.010,.015),(.012,.013),(.012,0)],f(0,.185,-.014),F_,CB,20));o.append(many('sqnut',NUT,[(f(x,.185+w,-.0155),F_) for x in(-.039,.039) for w in(-.039,.039)]+[(f(0,.185,-.026),F_)],st,.0110))
    # air-start distributor: round body, twelve unions, twelve pipes to the start valves on the heads [R fig 67][photo 01, 04]
    D0=f(0,.345);o.append(lathe('airdist',[(-.110,.040),(-.110,.050),(-.040,.052),(-.034,.078),(-.012,.080),(-.004,.080),(.000,.076),(.004,.046),(.016,.042),(.024,.036),(.026,.020),(.030,.014),(.030,0),(-.110,0)][:-1],D0,F_,A,48,30));o.append(many('distbolt',BOLT,[(p,F_) for p in ringpts(D0+F_*(-.001),F_,.0700,12,.26)],st,.0070))
    un=[];pp=[]
    for k in range(12):
        t=math.pi/2-(k+.5)*math.pi/6;s=1 if math.cos(t)>0 else -1;e=Vector((math.cos(t),0,math.sin(t)));c0=D0+e*.0560;un.append((c0+F_*.000,F_));un.append((c0+F_*.014,F_));i=k if s>0 else 11-k
        i=[0,1,2,3,4,5][i];q=B(-.1120,CY[i]+.052,.540);q=Vector((s*q.x,q.y,q.z));y1=.030+.016*i
        pp.append(pipe('airpipe',[c0+F_*.018,c0+F_*.030+e*.008,D0+e*(.098+.003*(k%3))+F_*(.014-.010*(k%2)),E(s*(.112+.004*i),y1+.02,.345+.012*i),E(s*(.112+.004*i),CY[i]-.03,.400+.008*i),q+Vector((-s*.016,-.006,.004)),q],.0042,st,7,.022));un.append((q,Vector((-s*C3,0,.5))))
    o+=pp;o.append(many('airunion',NUT,un,M['brass'],.0165))
    # fuel filter: tall can under a cast head, equalising oil tank beside it [R fig 8, 67, 97]
    c=E(.012,.200,0);o.append(lathe('fuelfilter',[(.392,0),(.392,.012),(.398,.028),(.408,.040),(.420,.0440),(.560,.0440),(.562,.0480),(.570,.0480),(.570,0)],c,Z_,A,40,34));o.append(boxat('filterhead',c+Z_*.592,(.104,.084,.044),A,.010,3));o.append(cylp('filterbolt',c+Z_*.612,c+Z_*.630,.012,st,6));o+=[cylp('filterunion',c+Vector((q*.050,0,.592)),c+Vector((q*.074,0,.592)),.011,M['brass'],6) for q in(1,-1)]
    o.append(boxat('filterarm',c+Vector((0,0,.566)),(.250,.026,.010),CB,.002,1));o.append(many('filternut',NUT,[(c+Vector((q*.112,0,.571)),Z_) for q in(1,-1)]+[(c+Vector((x,y,.614)),Z_) for x in(-.040,.040) for y in(-.030,.030)],st,.0110))
    c=E(.050,.048,0);o.append(lathe('oilbottle',[(.436,0),(.436,.030),(.446,.0480),(.452,.0500),(.600,.0500),(.606,.0480),(.616,.030),(.616,0)],c,Z_,M['black'],40,34));o.append(lathe('oilbottleseam',[(.520,.0498),(.520,.0520),(.526,.0520),(.526,.0498)],c,Z_,M['black'],40,34,True));o.append(cylp('bottlecap',c+Z_*.614,c+Z_*.628,.015,M['brass'],6))
    # injection pump in the V: housing, rail with twelve unions, governor, coupling, control rod [photo 06]
    o.append(boxat('pumpbase',E(0,.575,.3150),(.092,.610,.034),CB,.004));o.append(boxat('pumpbody',E(0,.575,.3850),(.074,.600,.108),A,.008,3));o.append(boxat('pumprail',E(0,.575,.4560),(.052,.590,.040),A,.005,2));o+=[cylp('pumpcam',E(0,.262,.360),E(0,.290,.360),.040,A,32),cylp('pumpcoupling',E(0,.196,.360),E(0,.262,.360),.028,st,28)]
    o.append(boxat('governor',E(0,.945,.3950),(.092,.130,.150),CB,.014,3));o.append(cylp('governorcap',E(0,1.008,.390),E(0,1.030,.390),.040,CB,32));o.append(many('governorbolt',BOLT,[(E(.036*math.cos(t),1.029,.390+.036*math.sin(t)),-F_) for t in np.linspace(0,2*math.pi,6,False)]+[(E(q*.0375,.300+.11*k,.345),X_*q) for q in(1,-1) for k in range(6)],st,.0085))
    for q in(1,-1): o.append(boxat('pumpwindow',E(q*.0380,.575,.4000),(.006,.560,.052),CB,.002,1))
    un=[];yk=[.300+.050*k for k in range(12)]
    for k,y in enumerate(yk):
        s=1 if k%2==0 else -1;c=CY[k//2];top=E(0,y,.476);un+=[(top,Z_),(top+Z_*.016,Z_)];q=B(-.0870,c,.6000)+BN(-.80,0,.60)*.030;q=Vector((s*q.x,q.y,q.z));up=E(s*.030,y,.566+.004*(k%3))
        o.append(pipe('fuelpipe',[top+Z_*.020,top+Z_*.050,up,E(s*.090,y+(c-y)*.45,.606+.004*(k%3)),E(s*.150,c-(c-y)*.12,.612),q+Vector((-s*.016,0,.014)),q],.0034,st,7,.022));un.append((q-(Vector((s*BN(-.8,0,.6).x,0,BN(-.8,0,.6).z)))*.004,Vector((s*BN(-.8,0,.6).x,0,BN(-.8,0,.6).z))))
    o.append(many('fuelunion',NUT,un,st,.0150));o.append(cylp('controlrod',E(.052,.180,.420),E(.052,.900,.420),.0050,st,10));o.append(cylp('controlrod',E(-.052,.180,.420),E(-.052,.900,.420),.0040,st,10))
    # bottom front: vertical drive, oil pump, water pump with its two spirals, drain cock, fuel feed pump, oil filter 'Kimaf', oil and water pipes
    o.append(boxat('oilpump',E(0,.052,-.2700),(.118,.116,.064),CB,.008,3));o.append(boxat('oilpumpfl',E(0,.052,-.2420),(.156,.136,.012),A,.004,2));o.append(boxat('oilpumplid',E(0,-.0090,-.2750),(.094,.010,.056),A,.004,2));o.append(many('oilpumpnut',NUT,[(E(x,-.0135,w),F_) for x in(-.036,.036) for w in(-.255,-.295)],st,.0110))
    wp=E(0,.058,0);o.append(lathe('waterpump',[(-.302,0),(-.302,.052),(-.312,.060),(-.316,.078),(-.326,.088),(-.340,.090),(-.342,.098),(-.348,.098),(-.350,.088),(-.362,.074),(-.368,.040),(-.380,.036),(-.382,.032),(-.382,0)],wp,Z_,A,48,34));o.append(many('waterpumpnut',NUT,[(wp+Vector((.0930*math.cos(t),.0930*math.sin(t),-.3420)),Z_) for t in np.linspace(.3,2*math.pi+.3,8,False)],st,.0100))
    for s in(1,-1):
        o.append(pipe('pumpout',[E(s*.030,.120,-.334),E(s*.085,.085,-.334),E(s*.150,.040,-.326),E(s*.186,.024,-.310)],.0235,A,18,.015));a0=E(s*.182,.026,-.312);b0=E(s*.262,.006,-.274);o+=hose('pumphose',a0,b0,.0225,M);o.append(pipe('waterup',[a0+(b0-a0)*.6,b0]+([E(.286,.000,-.200),E(.290,-.002,-.060),E(.286,.000,.060),E(.274,.012,.120),E(.262,.050,.146),E(.252,.090,.150)] if s>0 else [E(-.274,-.006,-.215),E(-.243,-.026,-.110),E(-.228,-.027,.020),E(-.229,-.020,.105),E(-.233,.030,.144),E(-.238,.090,.150)]),.0215,bk,18,.018));o.append(boxat('waterflange',E(s*.2350,.098,.1520),(.030,.060,.050),A,.005,2))
    o.append(pipe('draincock',[E(-.040,.060,-.374),E(-.090,.040,-.376),E(-.140,.022,-.372)],.0110,M['brass'],12));o.append(cylp('drainhandle',E(-.120,.030,-.372),E(-.120,-.010,-.360),.0055,M['brass'],10))
    c=E(-.130,.040,-.225);o+=[lathe('feedpump',[(-.044,0),(-.044,.026),(-.036,.034),(-.004,.034),(.000,.040),(.008,.040),(.012,.030),(.030,.022),(.044,.018),(.046,0)],c,Z_,CB,28,32),cylp('feedarm',c,E(-.060,.050,-.262),.018,CB,18),cylp('feedunion',c+Vector((0,-.050,0)),c+Vector((0,-.026,0)),.009,M['brass'],6)];o.append(pipe('feedpipe',[c+Vector((0,-.044,0)),E(-.150,-.022,-.180),E(-.165,-.020,.050),E(-.160,-.012,.230),E(-.110,.060,.470),E(-.066,.180,.590),E(-.038,.200,.592)],.0068,M['copper'],9,.025))
    c=E(.183,-.002,-.217);o+=[lathe('oilfilter',[(0,0),(0,.044),(.004,.049),(.014,.050),(.016,.058),(.024,.058),(.026,.0520),(.190,.0520),(.194,.050),(.202,.036),(.204,0)],c,-F_,bk,40,34),cylp('oilfiltercap',c+F_*.012,c,.015,st,6)];o.append(many('oilfilterbolt',BOLT,[(p,F_) for p in ringpts(c-F_*.0160,F_,.0535,6)],st,.0090));o.append(boxat('oilfilterarm',c+Vector((-.050,.100,.012)),(.050,.090,.030),A,.005,2))
    o.append(pipe('oilfeed',[c+Vector((-.020,.012,.045)),E(.128,-.024,-.150),E(.060,-.032,-.050),E(.012,-.030,-.004)],.0110,st,14));o.append(pipe('oilline',[E(0,-.026,.020),E(.040,-.030,.070),E(.070,-.022,.170),E(.066,-.018,.232),E(.150,-.010,.300),B(.020,.030,.470)],.0055,st,9));o.append(pipe('oilline',[E(0,-.026,.020),E(-.040,-.030,.070),E(-.070,-.022,.170),E(-.066,-.018,.232),E(-.150,-.010,.300),Vector((-B(.02,.03,.47).x,B(.02,.03,.47).y,B(.02,.03,.47).z))],.0055,st,9))
    # generator G-731 on the right, drive housing, straps [R fig 67, 68]
    gc=lambda y:E(-.3020,y,.0980)
    o+=[lathe('generator',[(0,0),(0,.040),(.006,.062),(.022,.086),(.030,.0900),(.036,.0910),(.080,.0910),(.084,.0885),(.250,.0885),(.254,.0905),(.330,.0905),(.336,.0880),(.340,0)],gc(.215),-F_,bk,56,34),lathe('gencoupling',[(0,0),(0,.034),(.014,.034),(.018,.026),(.052,.026),(.056,.036),(.072,.036),(.090,.030),(.094,0)],gc(.122),-F_,st,32,32)]
    o.append(lathe('gendrive',[(0,0),(0,.034),(.004,.040),(.020,.042),(.050,.044),(.090,.040),(.118,.034),(.122,0)],gc(0),-F_,A,36,34));o.append(cylp('gendrivetube',gc(.046),E(-.120,.046,.030),.030,A,28));o.append(many('gendrivenut',NUT,[(p,F_) for p in ringpts(gc(.0045),F_,.030,6)],st,.0095))
    for y in(.290,.480):
        g=gc(y);o.append(lathe('genstrap',[(-.012,.0905),(-.012,.0935),(.012,.0935),(.012,.0905)],g,-F_,CB,56,34,True));o.append(boxat('gensaddle',E(-.216,y,.052),(.070,.036,.100),CB,.006,2));o.append(cylp('genscrew',E(-.302,y,.186),E(-.302,y,.214),.0055,st,8));o.append(boxat('genlug',E(-.302,y,.1980),(.030,.024,.012),CB,.002,1))
    o.append(many('genbolt',BOLT,[(gc(.300)+Vector((0,.012,0))+Vector((.0885*math.cos(t),0,.0885*math.sin(t))),Vector((math.cos(t),0,math.sin(t)))) for t in(2.0,3.1,4.2)],st,.0100));o.append(boxat('genbox',gc(.400)+Vector((-.040,0,.0860)),(.060,.070,.030),bk,.004,2,math.radians(-28),'Y'))
    # breather on the left, filler tee with its cross pipe over the covers, water outlets at the rear [R fig 8 nos 12-14]
    o.append(lathe('breather',[(0,0),(0,.030),(.008,.030),(.010,.022),(.040,.022),(.044,.034),(.080,.034),(.086,.028),(.088,0)],E(.2050,.075,.1250),Vector((.75,0,.66)),A,28,34))
    T=E(0,.960,.0);wt=.6590
    o+=[lathe('fillertee',[(.618,0),(.618,.026),(.624,.034),(.690,.034),(.692,.044),(.700,.044),(.702,.040),(.712,.040),(.716,.036),(.716,.012),(.712,0)],T,Z_,A,36,34),boxat('fillerbridge',E(0,.960,.6120),(.300,.034,.008),CB,.002,1)];o.append(many('fillernut',NUT,[(E(q*.140,.960,.6160),Z_) for q in(1,-1)]+[(T+Vector((.030*math.cos(t),.030*math.sin(t),.713)),Z_) for t in np.linspace(0,2*math.pi,5,False)],st,.0095))
    for q in(1,-1):
        o.append(boxat('fillerpost',E(q*.140,.960,.5990),(.016,.030,.022),CB,.003,1));o.append(cylp('fillerpipe',E(q*.026,.960,wt),E(q*.330,.960,wt),.0170,A,20));o+=hose('fillerhose',E(q*.056,.960,wt),E(q*.112,.960,wt),.0170,M);o+=hose('fillerhose',E(q*.312,.960,wt),E(q*.368,.960,wt),.0170,M);o.append(cylp('fillerstub',E(q*.350,.960,wt),E(q*.432,.960,wt),.0170,bk,20))
    q=[B(-.010,1.130,.520),B(-.010,1.176,.530),E(.292,1.196,.545),E(.330,1.198,.585)];L.append(pipe('wateroutlet',q,.0210,A,18));o_=hose('waterouthose',q[-1]+Vector((-.006,0,-.006)),E(.386,1.196,.630),.0205,M);L+=o_;L.append(pipe('wateroutlet2',[E(.378,1.196,.624),E(.410,1.190,.640),E(.452,1.165,.640)],.0205,bk,18));L.append(boxo('wateroutfl',BANK@Matrix.Translation((-.010,1.158,.520)),(.070,.012,.066),A,.004,2))
    # air ducts from the collectors through the partition to the heater
    L+=hose('airhose',E(.117,1.146,.540),E(.117,1.200,.540),.0460,M);L.append(lathe('airduct',[(1.155,.0400),(1.155,.0450),(1.300,.0450),(1.300,.0400)],TE@Vector((.117,0,.540)),-F_,bk,36,34,True))
    # sub-frame: two longitudinal beams on cross bearers [R text p. 40]
    for s in(1,-1):
        bm=prism('engbeam',[(-.024,0),(.024,0),(.024,-.007),(-.017,-.007),(-.017,-.083),(.024,-.083),(.024,-.090),(-.024,-.090)],.060,1.200,Matrix.Translation(E(s*.276,0,-.0005))@Matrix.Diagonal((s,1,1,1)),M['grey_in'],.0015,1)
        o.append(bm)
        for y in(.090,.600,1.120):
            o.append(boxat('engpost',E(s*.276,y,-.0905-(AZ-.0905-FL)/2),(.050,.070,AZ-.0905-FL),M['grey_in'],.003,1));o.append(boxat('engfoot',Vector((s*.276,-EF+y,FL+.005)),(.120,.120,.010),M['grey_in'],.002,1));o.append(many('engfootbolt',BOLT,[(Vector((s*.276+a*.046,-EF+y+b*.046,FL+.010)),Z_) for a in(1,-1) for b in(1,-1)],st,.0150))
    return o+L+mirrored(L)
# ------------------------------------------------------------------ clutch, fan, partition
def blade_ring(M):
    """fan: front ring with a rolled lip, slightly dished rear disc with three rivet rows per blade, 24 blades cut on the slant, each with a riveted foot [R fig 109, 117, 118][photo 05]"""
    A=M['alu'];o=[];n=24;R=FAN_R;f0,f1=FAN_F;c=V(0,0,AZ);P=lambda r,t,f:V(r*math.sin(t),f,AZ+r*math.cos(t))
    o.append(lathe('fandisc',[(f1-.0050,.178),(f1+.0040,.300),(f1+.0090,R-.004),(f1+.0140,R),(f1+.0100,R+.0005),(f1+.0050,R-.004),(f1,.300),(f1-.0095,.178)],c,F_,A,144,40,True))
    o.append(lathe('fanring',fil([(f0,.352),(f0,R-.004),(f0-.012,R+.002),(f0-.024,R+.0005),(f0-.024,R-.0030),(f0-.012,R-.0015),(f0-.0036,R-.008),(f0-.0036,.352)],.002,2),c,F_,A,144,40,True))
    riv=[];foot=[]
    for k in range(n):
        t0=2*math.pi*k/n;G_=[];nr,nf=6,6;bm=bmesh.new();ro=lambda u:R-.0035
        # sheet between the slanted inner edge (from ring to hub) and the rim; it bends back towards the rim
        for i in range(nf+1):
            u=i/nf;f=f0-.0036+(f1+.0085-f0+.0036)*u;ri=.355-(.355-.205)*u**.9;row_=[]
            for j in range(nr+1):
                v=j/nr;r=ri+(ro(u)-ri)*v;t=t0+.30*(1-(r-.20)/(R-.20))**1.4;row_.append((r,t,f))
            G_.append(row_)
        def ly(dt): return [[bm.verts.new(P(r,t+dt/r,f)) for r,t,f in q] for q in G_]
        a,b=ly(0),ly(.0022)
        for i in range(nf):
            for j in range(nr): bm.faces.new((a[i][j],a[i][j+1],a[i+1][j+1],a[i+1][j]));bm.faces.new((b[i][j],b[i+1][j],b[i+1][j+1],b[i][j+1]))
        edge=[(i,0) for i in range(nf+1)]+[(nf,j) for j in range(1,nr+1)]+[(i,nr) for i in range(nf-1,-1,-1)]+[(0,j) for j in range(nr-1,0,-1)]
        for (i,j),(p,q) in zip(edge,edge[1:]+edge[:1]): bm.faces.new((a[i][j],a[p][q],b[p][q],b[i][j]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);ob=obj('fanblade',bm,A);sm(ob,40);foot.append(ob)
        # foot of the blade on the disc: a strip that follows the blade
        bm=bmesh.new();q=[(r,t,f) for r,t,f in G_[-1]];lay=[]
        for df,w0,w1 in((.0002,-.002,-.026),(.0024,-.002,-.026)): lay.append([[bm.verts.new(P(r,t+dw/r,f1+.0062+df+(r-.30)*.03)) for r,t,f in q] for dw in(w0,w1)])
        for j in range(nr):
            (A0,A1),(B0,B1)=lay;bm.faces.new((A0[j],A0[j+1],A1[j+1],A1[j]));bm.faces.new((B0[j],B1[j],B1[j+1],B0[j+1]));bm.faces.new((A0[j],B0[j],B0[j+1],A0[j+1]));bm.faces.new((A1[j],A1[j+1],B1[j+1],B1[j]))
        for j in(0,nr): bm.faces.new((lay[0][0][j],lay[0][1][j],lay[1][1][j],lay[1][0][j]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);foot.append(obj('fanfoot',bm,A,30))
        for j in range(6):
            r=.225+j*.034;t=t0+.30*(1-(r-.20)/(R-.20))**1.4-.0145/r;riv.append((P(r,t,f1+.0008+(r-.30)*.045),-F_))
            if j<5: riv.append((P(r+.017,t0+.30*(1-(r+.017-.20)/(R-.20))**1.4+.012/r,f1+.0012+(r-.283)*.045),-F_))
        gs=[(.4035,.12),(.4035,.93),(.330,.93),(.330,.52),(.352,.30),(.372,.12)];bm=bmesh.new();tt=lambda r:t0+.30*(1-(r-.20)/(R-.20))**1.4;ff=lambda u:f0-.0036+(f1+.0085-f0+.0036)*u;A2=[[bm.verts.new(P(r,tt(r)+dt/r,ff(u))) for r,u in gs] for dt in(.0024,.0044)];bm.faces.new(A2[0]);bm.faces.new(A2[1][::-1])
        for i in range(6): bm.faces.new((A2[0][i],A2[1][i],A2[1][(i+1)%6],A2[0][(i+1)%6]))
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);foot.append(obj('fangusset',bm,A,30));nn_=lambda r:(P(r,tt(r)+.05/r,0)-P(r,tt(r),0)).normalized();riv+=[(P(r,tt(r)+.0044/r,ff(u)),nn_(r)) for r,u in((.392,.24),(.392,.55),(.392,.82),(.366,.36),(.366,.66),(.344,.82),(.344,.60))]
        for dt in(-.030,.010): riv.append((P(.383,t0+dt,f0-.0002),F_));riv.append((P(.366,t0+.012+dt,f0-.0002),F_))
    o+=foot;o.append(many('fanrivet',RIV,riv,A,.0056));return o
def fan(M):
    o=blade_ring(M);st=M['steelin'];cb=M['castbare'];bk=M['black'];c=V(0,0,AZ);f1=FAN_F[1]
    # starter ring on a flange, 132 teeth
    n=132;pts=[]
    for k in range(n):
        for u,r in((-.32,.2960),(-.16,.3040),(.16,.3040),(.32,.2960)): t=2*math.pi*(k+u)/n;pts.append((r*math.sin(t),r*math.cos(t)))
    fr=mat4(V(0,f1-.012,AZ),-F_);bm=bmesh.new();inner=[(.2820*math.sin(2*math.pi*(i+.0)/(4*n)-.0),.2820*math.cos(2*math.pi*i/(4*n))) for i in range(4*n)];rings=[]
    for y in(.0,.0340):
        rings.append(([bm.verts.new(fr@Vector((x,y,z))) for x,z in pts],[bm.verts.new(fr@Vector((x,y,z))) for x,z in inner]))
    N=4*n;(a,ai),(b,bi)=rings
    for i in range(N): j=(i+1)%N;bm.faces.new((a[i],a[j],b[j],b[i]));bm.faces.new((ai[i],bi[i],bi[j],ai[j]));bm.faces.new((a[i],ai[i],ai[j],a[j]));bm.faces.new((b[i],b[j],bi[j],bi[i]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o.append(obj('starterring',bm,M['gunsteel'],28))
    o.append(lathe('starterweb',[(f1-.040,.2825),(f1-.014,.2825),(f1-.010,.270),(f1-.0095,.212),(f1-.0095,.186),(f1-.0165,.186),(f1-.0165,.210),(f1-.017,.264),(f1-.024,.2760),(f1-.040,.2780)],c,F_,cb,120,32,True))
    # flywheel drum, pressure disc in front, driving pins with their springs, cover and hub at the rear
    o.append(lathe('clutchdrum',[(f1+.090,.0),(f1+.090,.150),(f1+.086,.156),(f1+.010,.160),(f1+.004,.200),(f1-.006,.203),(f1-.008,.190),(f1-.008,.0)],c,F_,cb,96,30))
    o.append(lathe('clutchpress',[(f1+.128,.050),(f1+.128,.100),(f1+.120,.150),(f1+.114,.196),(f1+.108,.199),(f1+.100,.196),(f1+.104,.150),(f1+.108,.100),(f1+.108,.050)],c,F_,cb,96,30,True))
    pt=ringpts(V(0,f1+.004,AZ),F_,.1780,16,.1)
    for p in pt: o.append(spring('clutchspring',p+F_*.006,p+F_*.094,.0105,.0021,8.5,st,6,10));o.append(cylp('clutchpin',p-F_*.034,p+F_*.122,.0068,st,14))
    o.append(many('clutchnut',NUT,[(p-F_*.0225,-F_) for p in pt]+[(p+F_*.112,F_) for p in pt],st,.0210))
    o.append(lathe('clutchrear',[(f1-.008,.0),(f1-.008,.196),(f1-.018,.1965),(f1-.022,.192),(f1-.022,.166),(f1-.030,.140),(f1-.030,.092),(f1-.046,.084),(f1-.050,.052),(f1-.050,0)],c,F_,cb,96,30));o.append(many('clutchbolt',BOLT,[(p,-F_) for p in ringpts(V(0,f1-.0300,AZ),F_,.112,12)],st,.0150))
    # toothed coupling to the gearbox
    a0,a1=f1-.050,AF+.470;L=a0-a1;o.append(lathe('coupling',[(0,0),(0,.050),(.006,.050),(.008,.072),(.024,.072),(.026,.056),(L-.026,.056),(L-.024,.072),(L-.008,.072),(L-.006,.050),(L,.050),(L,0)],V(0,a0,AZ),-F_,st,60,30));o.append(many('couplingbolt',NUT,[(p,-F_) for p in ringpts(V(0,a0-.024,AZ),F_,.0640,8)],st,.0110))
    # crankshaft tail with the release cups and the lever that comes up from the floor [R fig 118 nos 24, 35]
    y=-EF+1.236;o.append(lathe('cranktail',[(0,0),(0,.120),(.008,.122),(.012,.092),(.030,.088),(.036,.096),(.048,.096),(.052,.080),(-(f1+.126)-y,.064),(-(f1+.126)-y,0)],Vector((0,y,AZ)),-F_,cb,64,30))
    o.append(tube('releaselever',[Vector((.092,y+.042,AZ+.01)),Vector((.130,y+.050,AZ-.080)),Vector((.150,y+.030,AZ-.230)),Vector((.170,y+.020,AZ-.330))],lambda t:.0150-.004*t,cb,12,.02,flat=1));o.append(cylp('releasefork',Vector((.150,y+.020,AZ-.330)),Vector((.196,y+.020,AZ-.330)),.012,st,14))
    # partition: welded sheet with the round opening, removable upper middle part, angle iron, holes for exhaust pipes and air ducts [R p. 62, fig 22]
    g=M['greyblue_in'];x0=XI-.004;zt=S.HULL_ROOF_Z_IN-.009;fr=mat4(V(0,PF,0),F_);pl=[(-x0,FL),(x0,FL),(x0,S.SPONSON_Z+.02),(x0,zt),(-x0,zt),(-x0,S.SPONSON_Z+.02)]
    s0=prism('partition',pl,-.0015,.0015,fr,g,0);k=[cylp('c',V(0,PF+.1,AZ),V(0,PF-.1,AZ),FAN_R+.010,None,128,0)]
    for q in(1,-1):
        ex=exhaust_axis(PF);k+=[cylp('c',V(q*ex[0],PF+.1,ex[1]),V(q*ex[0],PF-.1,ex[1]),.0660,None,48,0),cylp('c',V(q*.117,PF+.1,AZ+.540),V(q*.117,PF-.1,AZ+.540),.0490,None,40,0)]
        k.append(prism('c',[(-q*(XS[0]-.006),FL-.05),(-q*(x0+.05),FL-.05),(-q*(x0+.05),1.176),(-q*(XS[0]-.006),1.176)],-.05,.05,fr,None,0))      # the spring shaft of wheel 5 passes here
    cut(s0,*k);bevel(s0,.0006,1);sm(s0,30);o.append(s0)
    q=lathe('partring',[(-.022,FAN_R+.0095),(.022,FAN_R+.0095),(.022,FAN_R+.0125),(-.022,FAN_R+.0125)],V(0,PF,AZ),F_,g,144,40,True);cut(q,boxat('c',V(0,PF,FL-.045),(1,.2,.100),None,0));sm(q,40);o.append(q)
    for q in(1,-1): o.append(lathe('partcollar',[(-.003,.0655),(.003,.0655),(.003,.0820),(-.003,.0820)],V(q*exhaust_axis(PF)[0],PF+.0045,exhaust_axis(PF)[1]),F_,M['exhaust'],48,32,True))
    ang=lambda nm,a,b,u,w=.030:prism(nm,[(0,0),(w,0),(w,.003),(.003,.003),(.003,w),(0,w)],0,(Vector(b)-Vector(a)).length,frame(a,Vector(b)-Vector(a),u),g,.0006,1)
    o+=[ang('partangle',V(q*(x0-.0005),PF+.0016,1.222) if q>0 else V(q*(x0-.0005),PF+.0016,zt),V(q*(x0-.0005),PF+.0016,zt) if q>0 else V(q*(x0-.0005),PF+.0016,1.222),F_) for q in(1,-1)];o.append(boxat('partangle',V(0,PF+.016,zt-.002),(2*x0-.02,.030,.004),g,.001,1))
    o+=[boxat('partseam',V(q*.300,PF-.0035,(AZ+.300+zt)/2+.012),(.030,.004,zt-AZ-.330),g,.0008,1) for q in(1,-1)];o.append(many('partbolt',BOLT,[(V(q*(.300+d),PF-.0055,z),-F_) for q in(1,-1) for d in(-.008,.008) for z in np.linspace(AZ+.350,zt-.030,5)]+[(V(q*(x0-.015),PF+.0046,z),F_) for q in(1,-1) for z in np.linspace(1.22,zt-.05,4)],st,.0110))
    for q in(1,-1): o.append(weld('partweld',[V(q*(x0-.001),PF-.0018,z) for z in(1.228,zt-.01)],.006,g,31+q,step=.004))
    return o
# ------------------------------------------------------------------ exhaust, heater, air cleaners
EXP=[(.374,EF-1.196,AZ+.298),(.378,PF-.015,AZ+.302),(.410,-1.86,AZ+.304),(.455,-2.12,AZ+.302),(S.EXHAUST_X-.004,-2.36,AZ+.307),(S.EXHAUST_X+.004,-2.497,1.2205),(S.EXHAUST_X+.004,-2.512,1.2262)]      # ends 15 mm inside hull_fit's exhaust_pipe
def exhaust_axis(F): return [float(np.interp(-F,[-p[1] for p in EXP],[p[i] for p in EXP])) for i in(0,2)]
def air(M):
    bk=M['black'];st=M['steelin'];ex=M['exhaust'];o=[];L=[]
    p=[V(*q) for q in EXP];L.append(tube('exhaustpipe',p,lambda t:.0555-.004*max(0,(t-.975)/.025),ex,40,.030));d=(p[1]-p[0]).normalized();L.append(lathe('exhaustflange',[(0,.050),(0,.0800),(.012,.0800),(.012,.050)],p[0]+Vector((0,.0005,0)),-F_,ex,48,32,True))
    L.append(many('exhaustbolt',NUT,[(q,-F_) for q in ringpts(p[0]+Vector((0,.0125,0)),-F_,.0690,6,.3)],M['castbare'],.0150));L.append(lathe('exhaustsleeve',[(-.036,.0560),(-.036,.0610),(-.026,.0670),(.020,.0670),(.020,.0614),(-.022,.0614)],p[-2],(p[-1]-p[-2]).normalized(),ex,40,32,True))
    # heater: box between the cleaners with a dished lid opening, side stubs, bellows [R fig 5 no 27, fig 9 no 10, fig 92]
    zc=AZ+.545;h=boxat('heater',V(0,PF-.125,zc),(.370,.180,.170),bk,.020,4);o.append(h);o.append(boxat('heatertop',V(0,PF-.110,zc+.0870),(.330,.110,.010),bk,.003,2));o.append(lathe('heaterplug',[(0,0),(0,.028),(.004,.030),(.010,.026),(.014,.012),(.014,0)],V(0,PF-.2145,zc+.030),-F_,st,24));o.append(boxat('heaterseam',V(0,PF-.2165,zc-.020),(.374,.004,.010),bk,.001,1))
    o.append(many('heaterbolt',BOLT,[(V(x,PF-.2150,zc+w),-F_) for x in(-.165,-.09,0,.09,.165) for w in(-.070,.070)],st,.0100));o+=[boxat('heaterlug',V(q*.110,PF-.110,zc+.115),(.040,.050,.050),bk,.003,1) for q in(1,-1)]
    xc,fc=.642,-1.930;C=V(xc,fc,0);zt=1.462;a=V(.186,PF-.150,zc+.010);b=V(xc-.108,fc+.030,zc+.010);d=(b-a).normalized();a1=a+d*.050;a2=a+d*.150
    L.append(cylp('ductstub',a-d*.02,a1+d*.02,.0400,bk,32));w=[(0,.0410)]+[(.004+.0082*i+.0041*j,.0460 if j==0 else .0560) for i in range(11) for j in(0,1)]+[(.098,.0460),(.100,.0410)];L.append(lathe('bellows',w,a1,d,M['rubber'],36,40))
    L.append(cylp('duct',a2-d*.02,b+d*.03,.0400,bk,32));L+=[lathe('bellowsclamp',[(0,.0455),(0,.0485),(.010,.0485),(.010,.0455)],q,d,st,36,32,True) for q in(a1+d*.0,a2-d*.012)]
    # cleaner: head, body with three windows, clamp rings, cone, dust box [R fig 90]
    L.append(lathe('cleanerhead',[(zt,0),(zt,.095),(zt-.006,.108),(zt-.016,.1140),(zt-.118,.1140),(zt-.120,.1185),(zt-.132,.1185),(zt-.134,.1120),(zt-.134,0)],C,Z_,bk,64,34));L.append(lathe('cleanerbody',[(zt-.136,0),(zt-.136,.1120),(zt-.138,.1160),(zt-.150,.1160),(zt-.152,.1080),(zt-.310,.1080),(zt-.312,.1120),(zt-.322,.1120),(zt-.324,.1060),(zt-.352,.1000),(zt-.420,.0920),(zt-.425,.0980),(zt-.440,.0980),(zt-.442,.0),][:],C,Z_,bk,64,34))
    for t in(.4,2.5,4.6):
        e=Vector((math.cos(t),math.sin(t),0));fr=frame(C+Z_*(zt-.200)+e*.1062,e,Z_);L.append(prism('cleanerwindow',rrect(.090,.040,.006,2),.0,.0030,fr,M['grey_in'],.0008,1));e2=Vector((math.cos(t+1.05),math.sin(t+1.05),0));L.append(boxo('cleanerlug',frame(C+Z_*(zt-.142)+e2*.1180,e2,Z_),(.018,.022,.034),st,.003,1));L.append(cylp('cleanerbolt',C+Z_*(zt-.176)+e2*.1260,C+Z_*(zt-.098)+e2*.1260,.0045,st,10));L.append(many('cleanernut',NUT,[(C+Z_*(zt-.124)+e2*.1260,Z_)],st,.0130))
    zb=zt-.442;top=ringpts(C+Z_*zb,Z_,.090,32,0);bx=[(.462,-1.958),(.686,-1.958),(.686,-2.128),(.462,-2.128)];z1=.885;z0=FL+.030
    def sq(z,k=1):
        P=rrect(.224,.170,.018,7);return [V(.574-0+a*k,-2.043+b*k,z) for a,b in P]
    P=rrect(.224,.170,.018,7);cn=len(P);t_=[math.atan2(b/.170,a/.224) for a,b in P];top=[C+Z_*zb+Vector((.090*math.cos(t),-.090*math.sin(t),0)) for t in t_]
    L.append(shell('dustbox',[top,[q+Z_*-.012 for q in top],sq(z1),sq(z1-.012),sq(z0+.006),sq(z0,.95)],bk,34,False,True));L.append(prism('dustlid',rrect(.080,.120,.010,3),0,.005,frame(V(.574,-2.1285,.700),-F_,Z_),bk,.001,1));L.append(boxat('dustfoot',V(.574,-2.043,FL+.014),(.180,.130,.030),M['grey_in'],.003,1))
    return o+L+mirrored(L)
# ------------------------------------------------------------------ gearbox, starter, side clutches
GBP=[(-.360,.150),(-.300,.196),(-.10,.206),(.10,.206),(.300,.196),(.360,.150),(.360,-.280),(.330,-.316),(.150,-.430),(.140,-.452),(-.140,-.452),(-.150,-.430),(-.330,-.316),(-.360,-.280)]
GBL=[(.240,.178),(.085,.186),(.328,-.268),(.252,-.338),(.170,-.402)];GBT=[(.330,.116),(.330,-.120)]          # split bolts low on the flange; tall ones up to the lid
def f_gbtop(x,y,w,h):
    """local: x left, y back from the side clutch axis, w up from the split plane [photo 12-14, R fig 134]"""
    P=[(-.360,.150),(-.300,.196),(-.10,.206),(.10,.206),(.300,.196),(.360,.150),(.360,-.280),(.330,-.316),(.150,-.430),(.140,-.452),(-.140,-.452),(-.150,-.430),(-.330,-.316),(-.360,-.280)];Q=[(-.346,.138),(-.290,.180),(.290,.180),(.346,.138),(.346,-.270),(.300,-.312),(.140,-.400),(-.140,-.400),(-.300,-.312),(-.346,-.270)]
    ax=np.abs(x);d=np.maximum(poly2(x,y,P,.018),w-.0230);top=smax(poly2(x,y,Q,.024)+.05*np.maximum(w-.02,0),w-.1380+.20*np.maximum(-y-.245,0),.012)
    for a,b in((.240,.178),(.085,.186),(.328,-.268),(.252,-.338),(.170,-.402)):         # pockets over the split bolts, open to the outside
        l=math.hypot(a,b);u,v=(0,1) if b>0 else (a/l,b/l);t=np.clip((ax-a)*u+(y-b)*v,0,.2);top=smax(top,-smax(np.sqrt((ax-a-u*t)**2+(y-b-v*t)**2)-.0310,.0230-w,.006),.010)
    d=smin(d,top,.008);r1=np.sqrt(y*y+w*w);r2=np.sqrt((y+.232)**2+w*w);d=smin(d,smax(r1-.108,ax-.372,.004),.008);d=smin(d,smax(r2-.092,ax-.368,.004),.008);rn=np.sqrt(x*x+w*w);d=smin(d,smax(smax(rn-.118,-y-.462,.004),y+.30,.004),.014)
    for a,b in((.330,.116),(.330,-.120)): d=smin(d,smax(np.sqrt((ax-a)**2+(y-b)**2)-.024,w-.1425,.003),.008)
    for k in(-.170,.0,.170): d=smin(d,smax(np.abs(x-k)-.0055,rb((x,y,w),(-1,.14,-.1),(1,.199,.100),.004),.003),.008)
    d=np.maximum(d,.0006-w);return d+lump(d.shape,h,.016,21,.0003)+lump(d.shape,h,.07,22,.0006)
def f_gbbot(x,y,w,h):
    P=[(-.360,.150),(-.300,.196),(-.10,.206),(.10,.206),(.300,.196),(.360,.150),(.360,-.280),(.330,-.316),(.150,-.430),(.140,-.452),(-.140,-.452),(-.150,-.430),(-.330,-.316),(-.360,-.280)];Q=[(-.336,.110),(-.276,.160),(.276,.160),(.336,.110),(.336,-.250),(.296,-.285),(.124,-.390),(-.124,-.390),(-.296,-.285),(-.336,-.250)]
    ax=np.abs(x);d=np.maximum(poly2(x,y,P,.018),-w-.0220);bot=smax(poly2(x,y,Q,.030)+.16*np.maximum(-w-.05,0),-w-.196,.030);d=smin(d,bot,.010)
    r1=np.sqrt(y*y+w*w);r2=np.sqrt((y+.232)**2+w*w);d=smin(d,smax(r1-.108,ax-.372,.004),.008);d=smin(d,smax(r2-.092,ax-.368,.004),.008);rn=np.sqrt(x*x+w*w);d=smin(d,smax(smax(rn-.118,-y-.462,.004),y+.30,.004),.014)
    for k in(-.200,.0,.200): d=smin(d,smax(np.abs(x-k)-.0055,rb((x,y,w),(-1,-.330,-.150),(1,.190,.1),.004),.003),.010)
    for a,b in((.240,.178),(.085,.186),(.328,-.268),(.252,-.338),(.170,-.402),(.330,.116),(.330,-.120)): d=smin(d,smax(np.sqrt((ax-a)**2+(y-b)**2)-.0200,-w-.0460,.003),.008)
    d=np.maximum(d,w+.0006);return d+lump(d.shape,h,.016,23,.0003)+lump(d.shape,h,.07,24,.0006)
def gears(M):
    cb=M['castbare'];st=M['steelin'];bk=M['black'];o=[];L=[];T0=Matrix.Translation(V(0,AF,AZ));P=lambda x,y,w:V(x,AF-y,AZ+w)
    o+=move([cast('gearboxtop',f_gbtop,(-.388,-.474,-.008),(.388,.220,.156),.0036,bk,52000,40),cast('gearboxbottom',f_gbbot,(-.388,-.474,-.212),(.388,.220,.008),.0036,bk,42000,40)],T0)
    b=[(x*q,y) for x,y in GBL for q in(1,-1)]+[(0,.186)];tl=[(x*q,y) for x,y in GBT for q in(1,-1)];o.append(many('gbnut',NUT,[(P(x,y,.0235),Z_) for x,y in b]+[(P(x,y,.1460),Z_) for x,y in tl],st,.0260));o.append(many('gbbolt',BOLT,[(P(x,y,-.0455),-Z_) for x,y in b[:-1]+tl],st,.0260))
    o+=[lathe('gbwasher',[(0,.010),(0,.026),(.0035,.026),(.0035,.010)],P(x,y,.1424),Z_,st,28,32,True) for x,y in tl]
    # covers of the shaft bearings on the sides, input bearing housing in front
    for s in(1,-1):
        o.append(lathe('gbcover',[(-.004,0),(-.004,.100),(.008,.100),(.012,.094),(.012,.062),(.030,.056),(.030,0)],P(s*.370,0,0),X_*s,bk,56,30));o.append(many('gbcovernut',NUT,[(q,X_*s) for q in ringpts(P(s*.3780,0,0),X_,.0860,10,.2)],st,.0130))
        o.append(lathe('gbcover',[(-.004,0),(-.004,.086),(.008,.086),(.012,.080),(.016,.050),(.020,.044),(.020,0)],P(s*.366,-.232,0),X_*s,bk,56,30));o.append(many('gbcovernut',NUT,[(q,X_*s) for q in ringpts(P(s*.3740,-.232,0),X_,.0720,8,.2)],st,.0130))
    o.append(lathe('gbinput',[(0,0),(0,.126),(.012,.126),(.015,.120),(.015,.092),(.024,.084),(.026,.062),(.026,0)],P(0,-.4610,0),F_,bk,60,30)) ;o.append(many('gbinputnut',NUT,[(q,F_) for q in ringpts(P(0,-.4735,0),F_,.1080,10,.1)],st,.0150))
    # selector boxes with rods, filler plug, breather, three lifting eyes [R fig 134][photo 13, 14]
    for x,y,rx in((.170,-.110,1),(-.150,.030,-1)):
        w=.137;o.append(boxat('selbase',P(x,y,w+.004),(.210,.128,.010),bk,.002,1));o.append(boxat('selbox',P(x,y,w+.032),(.176,.086,.052),bk,.007,3));o.append(boxat('sellid',P(x,y,w+.061),(.180,.090,.008),bk,.002,1))
        o.append(many('selnut',NUT,[(P(x+a*.036*1.0,y+q*.055,w+.0085),Z_) for a in(-2.5,-1.5,-.5,.5,1.5,2.5) for q in(1,-1)]+[(P(x+a*.028,y+q*.036,w+.0645),Z_) for a in(-2.5,-1.5,-.5,.5,1.5,2.5) for q in(1,-1)],st,.0095));o.append(cylp('selrod',P(x-.130,y,w+.030),P(x+.130,y,w+.030),.0110,st,18))
        o.append(prism('selcrank',[(-.012,-.012),(.012,-.012),(.009,.092),(-.009,.092)],0,.009,frame(P(x+rx*.126,y,w+.030),X_*rx,(0,.55*rx,.83)),bk,.002));q=P(x+rx*.131,y,w+.030)+Vector((0,.55*rx,.83)).normalized()*.082;o.append(cylp('selpin',q-X_*.012,q+X_*.012,.0060,st,12))
        o.append(cylp('selpull',q+X_*rx*.014,Vector((q.x+rx*.010,q.y-.34 if y<0 else q.y-.40,q.z-.02)),.0080,bk,14))
    for x,y in((0,.186),(.252,-.338),(-.252,-.338)): o.append(tube('eye',[P(x+.024*math.cos(t),y,.100+.024*math.sin(t)) for t in np.linspace(0,2*math.pi,20,False)],.0058,st,10,.006,True));o.append(cylp('eyefoot',P(x,y,.0300),P(x,y,.078),.0130,st,18))
    o.append(lathe('gbplug',[(0,0),(0,.026),(.006,.026),(.008,.022),(.008,.014)],P(.010,-.020,.137),Z_,st,24));o.append(cylp('gbplug6',P(.010,-.020,.143),P(.010,-.020,.158),.013,M['red'],6));o.append(lathe('gbbreather',[(0,0),(0,.016),(.018,.016),(.020,.022),(.040,.022),(.044,.018),(.044,0)],P(-.020,.110,.137),Z_,bk,24,34))
    # rear cross-member and rubber feet of the gearbox
    for s in(1,-1): o+=[boxat('gbfoot',P(s*u,y,-.1950-(AZ-.1950-FL)/2),(.080,d,AZ-.1950-FL),M['grey_in'],.005,2) for u,y,d in((.230,-.105,.100),(.105,-.330,.090))]      # both stand ahead of the slanting rear plate
    # starter ST-700 in its cradle on top, axis along the hull; pinion over the starter ring [R fig 9][photo 13, 14]
    zs=AZ+.327;fp=FAN_F[1]-.040;c=lambda F,x=0,z=0:V(x,F,zs+z)
    o.append(lathe('starter',[(0,0),(0,.040),(.006,.060),(.012,.094),(.018,.0980),(.120,.0980),(.124,.0960),(.246,.0960),(.250,.0985),(.300,.0985),(.306,.090),(.330,.074),(.352,.070),(.356,.050),(.372,.046),(.374,0)][::1],c(fp-.448),F_,bk,64,30))
    o.append(lathe('starterband',[(.118,.0962),(.118,.0985),(.170,.0985),(.170,.0962)],c(fp-.448),F_,M['grey_in'],64,30,True));n=11;g=[]
    for k in range(n):
        for u,r in((-.34,.0225),(-.16,.0335),(.16,.0335),(.34,.0225)): t=2*math.pi*(k+u)/n;g.append((r*math.sin(t),r*math.cos(t)))
    o.append(prism('starterpinion',g,0,.040,frame(c(fp-.074),F_),M['gunsteel'],0));o.append(cylp('startershaft',c(fp-.080),c(fp-.020),.012,st,18))
    o.append(many('starterbolt',BOLT,[(q,-F_) for q in ringpts(c(fp-.436),F_,.0780,6,.3)],st,.0120))
    sc=lambda F:V(-.066,F,zs+.108);o.append(lathe('starterrelay',[(0,0),(0,.034),(.004,.038),(.080,.038),(.082,.036),(.086,.030),(.150,.030),(.166,.022),(.172,0)],sc(fp-.330),F_,bk,36,34));o.append(boxat('relayfoot',V(-.058,fp-.260,zs+.080),(.050,.120,.024),bk,.004,2,math.radians(-20),'Y'));o+=[cylp('relaystud',sc(fp-.332)+Vector((q*.016,0,0)),sc(fp-.332)+Vector((q*.016,.022,0)),.005,M['brass'],10) for q in(1,-1)]
    z1=AZ+.138
    for f in(fp-.345,fp-.200):
        pts=[(-.112,z1-zs+0)]+[(.0985*math.sin(t),-.0985*math.cos(t)) for t in np.linspace(-1.45,1.45,18)]+[(.112,z1-zs+0)];o.append(prism('cradle',[(-.120,z1-zs-.003)]+[(-.108,-.012)]+pts[1:-1]+[(.108,-.012),(.120,z1-zs-.003)],-.018,.018,frame(V(0,f,zs),F_),bk,.002,2));o.append(boxat('cradlefoot',V(0,f,z1+.0050),(.262,.056,.012),bk,.002,1))
        o.append(lathe('starterstrap',[(-.014,.0990),(-.014,.1020),(.014,.1020),(.014,.0990)],c(f),F_,bk,64,30,True));o.append(many('cradlebolt',NUT,[(V(q*.122,f,z1+.0110),Z_) for q in(1,-1)]+[],st,.0150));o.append(cylp('strapbolt',V(.112,f-.012,zs+.02),V(.112,f+.012,zs+.02),.006,st,10));o.append(boxat('straplug',V(.108,f,zs+.02),(.018,.018,.022),bk,.002,1))
    # starting relay RS-400, a flat round box with a flange, on the left behind the selector box [R fig 9 no 6]
    rc=P(.225,.112,.137);o.append(boxat('rsfoot',rc+Vector((0,0,.010)),(.110,.050,.020),bk,.003,1));o.append(lathe('rsbox',[(-.030,0),(-.030,.050),(-.026,.054),(.020,.054),(.022,.066),(.030,.066),(.032,.062),(.034,.040),(.042,.036),(.044,0)],rc+Vector((0,0,.074)),-F_,bk,48,30));o.append(many('rsbolt',BOLT,[(q,-F_) for q in ringpts(rc+Vector((0,.030,.074)),F_,.0600,6,.2)],st,.0095))
    o.append(pipe('rscable',[rc+Vector((-.020,.042,.084)),rc+Vector((-.050,.070,.110)),V(.165,fp-.425,zs-.030),V(.118,fp-.440,zs+.070),V(.040,fp-.440,zs+.132),sc(fp-.332)+Vector((.040,.034,.014)),sc(fp-.332)+Vector((.016,.020,0))],.0070,M['rubber'],10,.02))
    # side clutch: driven drum D 500, floating brake band with cast lining, joint in front, brackets with springs at the rear plate, shaft to the final drive [R fig 116, 118]
    x0,x1=.392,.586;C=V(0,AF,AZ);r=.250
    L.append(lathe('sidedrum',[(x0,.110),(x0,r-.006),(x0+.004,r-.002),(x0+.006,r),(x1-.006,r),(x1-.004,r-.002),(x1,r-.006),(x1,r-.016),(x1-.010,r-.020),(x1-.014,.180),(x1-.004,.150),(x1-.004,.098),(x1+.024,.092),(x1+.026,.060),(x1+.026,.0),(x0+.02,.0),(x0+.02,.110)][:-1]+[(x0+.02,.110)],C,X_,cb,120,30));L.append(lathe('sidehub',[(x0-.026,0),(x0-.026,.066),(x0-.020,.070),(x0+.022,.070),(x0+.022,.160),(x0+.006,.200),(x0+.003,r-.012),(x0+.010,r-.012),(x0+.028,.0)],C,X_,cb,96,30))
    L.append(many('sidebolt',NUT,[(q,X_) for q in ringpts(V(x1-.0045,AF,AZ),X_,.1240,12)],st,.0170));L.append(many('sidebolt',NUT,[(q,X_) for q in ringpts(V(x1+.0235,AF,AZ),X_,.0780,8)],st,.0140))
    xm=(x0+x1)/2;bw=.176;t=np.linspace(math.radians(-15),math.radians(333),90);bnd=lambda rr:[V(0,AF+rr*math.cos(a),AZ+rr*math.sin(a)) for a in t]
    for nm,ra,rb_,ww,mt in(('brakelining',r+.0012,r+.0072,bw-.012,cb),('brakeband',r+.0072,r+.0112,bw,bk)):
        L.append(shell(nm,[[Vector((xm-ww/2,*q.yz)) ,Vector((xm+ww/2,*q.yz)),Vector((xm+ww/2,*p.yz)),Vector((xm-ww/2,*p.yz))] for q,p in zip(bnd(ra),bnd(rb_))],mt,30,False,True))
    L.append(many('bandrivet',RIV,[(V(x,AF+(r+.0110)*math.cos(a),AZ+(r+.0110)*math.sin(a)),D3(math.cos(a),math.sin(a))) for a in t[4:-3:7] for x in(xm-.062,xm-.020,xm+.020,xm+.062)],bk,.0085))
    for k,a in enumerate((t[0]+.03,t[-1]-.03)):
        e=D3(math.cos(a),math.sin(a));fr=frame(V(xm,AF+(r+.010)*math.cos(a),AZ+(r+.010)*math.sin(a)),e,X_);L+=[boxo('bandlug',fr@Matrix.Translation((0,.012,q*.050)),(.034,.028,.018),bk,.003,2) for q in(1,-1)];q=fr@Vector((0,.018,0));L.append(cylp('bandpin',q-X_*.068,q+X_*.068,.0085,st,18))
    # front side: bracket on the floor with the shaft and two levers of the brake joint
    jx=V(xm,AF+.292,AZ-.110);L+=[prism('brakelever',[(-.016,-.020),(.016,-.020),(.014,.105),(-.010,.118),(-.014,.105)],-.005,.005,frame(jx+X_*u,X_,(0,.35,.94)),bk,.002) for u in(.036,-.036)];L.append(cylp('brakeshaft',jx-X_*.090,jx+X_*.090,.0125,st,20))
    L+=[prism('brakebracket',[(-.045,FL-jx.z+.006),(.045,FL-jx.z+.006),(.020,.018),(-.020,.018)],-.005,.005,frame(jx+X_*u,X_,Z_),bk,.002) for u in(.074,-.074)];L.append(boxat('brakebase',V(xm,AF+.292,FL+.004),(.190,.120,.008),bk,.002,1))
    # two spring rods that hang the band from the rear plate
    for u in(.050,-.050):
        a=math.radians(140);p0=V(xm+u,AF+(r+.008)*math.cos(a),AZ+(r+.008)*math.sin(a));e=D3(math.cos(a),math.sin(a));L.append(cylp('bandhook',p0-e*.002,p0+e*.052,.0045,st,12));L.append(spring('bandspring',p0+e*.008,p0+e*.046,.0100,.0018,6,st,6,12));L.append(many('bandhooknut',NUT,[(p0+e*.044,e)],st,.0130))
    # shaft end and flange towards the final drive
    L.append(lathe('sideshaft',[(0,0),(0,.050),(.017,.050),(.019,.086),(.060,.086),(.060,0)],V(x1+.026,AF,AZ),X_,st,48,30))
    return [q for q in o+L if q]+mirrored([q for q in L if q])
D3=lambda f,z:Vector((0,-f,z))               # direction (F,z) in the length plane
# ------------------------------------------------------------------ radiators
RT,RB=Vector((.484,0,1.455)),Vector((.630,0,.615));RL=(RB-RT).length;RE=(RB-RT).normalized();RN=Vector((-RE.z,0,RE.x));RF=(-.435,-1.615)       # middle line of the left radiator: top near the engine, foot outside [R fig 8, 105]
def RM(u=0,f=0,n=0):                         # frame: X = along the hull (back), Y = outwards from the mesh, Z = up the slope
    c=RT+RE*u+RN*n;m=Matrix(((0,RN.x,-RE.x),(1,0,0),(0,RN.z,-RE.z))).to_4x4();m.translation=Vector((c.x,-f,c.z));return m
def radiator(M,left):
    bk=M['black'];st=M['steelin'];o=[];f0,f1=RF;fm=(f0+f1)/2;L=f0-f1;bx=lambda nm,u,f,n,sz,mt=bk,b=.002,k=1:boxo(nm,RM(u,f,n),sz,mt,b,k)
    for nm,u,h in(('radtop',.010,.092),('radfoot',RL-.008,.078)):
        w=prism(nm,rrect(.116,h,.026,5),0,L,frame(RM(u,f0,0).translation,(0,1,0),-RE),bk,.004,2);o.append(w)
    for u in(.0585,RL-.0490): o.append(bx('radflange',u,fm,0,(L,.128,.007)))
    o.append(many('radbolt',NUT,[(RM(u+d,f0-.030-.0567*k,q*.0575).translation,-RE*(-1 if d>0 else 1)) for u,d in((.0585,.0035),(RL-.0490,-.0035)) for q in(1,-1) for k in range(20)],st,.0110))
    u0,u1=.064,RL-.054;o.append(bx('radcore',(u0+u1)/2,fm,0,(L-.050,.086,u1-u0),bk,0));n=int((u1-u0)/.0060);bm=bmesh.new()
    for k in range(n):
        m=RM(u0+(k+.5)*(u1-u0)/n,fm,0);v=[bm.verts.new(m@Vector((a*(L-.046)/2,b*.0500,c*.0007))) for c in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
        for q in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([v[i] for i in q])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o.append(obj('radfin',bm,bk,30))
    for f in(f0-.012,f1+.012): o.append(bx('radpost',(u0+u1)/2,f,0,(.024,.120,u1-u0),bk,.002))
    for f in(f0-.39,f0-.79): o+=[bx('radstrap',(u0+u1)/2,f,q*.0530,(.022,.005,u1-u0),bk,.001) for q in(1,-1)]
    for f in(f0-.15,fm,f1+.15): o.append(boxat('radfoot2',V(RB.x+.008,f,(FL+RB.z-.045)/2),(.070,.050,RB.z-.045-FL),M['grey_in'],.003,1))
    if left:                                 # oil radiator in front of the upper part of the mesh [R fig 8 no 17, fig 101]
        ua,ub=.115,.315;nn=.086;g0,g1=-.530,-1.565;m=(g0+g1)/2;o.append(bx('oilradcore',(ua+ub)/2,m,nn,(g0-g1-.10,.034,ub-ua-.014),bk,0));bm=bmesh.new();N=165
        for k in range(N):
            q=RM((ua+ub)/2,g0-.052-(k+.5)*(g0-g1-.104)/N,nn);v=[bm.verts.new(q@Vector((c*.0008,b*.0230,a*(ub-ua)/2))) for c in(-1,1) for a,b in((-1,-1),(1,-1),(1,1),(-1,1))]
            for w in((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)): bm.faces.new([v[i] for i in w])
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o.append(obj('oilradfin',bm,bk,30))
        for f in(g0-.024,g1+.024): o.append(bx('oilradend',(ua+ub)/2,f,nn,(.048,.052,ub-ua+.016),M['alu'],.012,3))
        o.append(many('oilradbolt',BOLT,[(RM(ua+.02+.032*k,g0-.049,nn+.018).translation,-F_) for k in range(6)]+[(RM(ua+.02+.032*k,g1+.049,nn+.018).translation,F_) for k in range(6)],st,.0095))
        for f in(g0-.012,g0-.40,g0-.75,g1+.012): o.append(bx('oilradclamp',(ua+ub)/2,f,nn+.0245,(.024,.004,ub-ua+.030),bk,.001));o+=[bx('oilradclamp',u,f,nn-.004,(.024,.058,.004),bk,.001) for u in(ua-.013,ub+.013)]
        for u in(ua+.045,ub-.045): a=RM(u,g0+.0,nn).translation;o.append(cylp('oilradunion',a,a+F_*.022,.017,M['brass'],6));o.append(pipe('oilradpipe',[a+F_*.018,a+F_*.060,Vector((a.x-.030,.402,a.z+.010)),Vector((a.x-.150,.396,a.z-.02))],.0120,st,12))
    return o
def cooling(M):
    L=radiator(M,True);a=radiator(M,False);R=mirrored(a);o=[]
    for q in a: bpy.data.objects.remove(q,do_unlink=True)
    for s in(1,-1):                          # suction pipes from the feet of the radiators to the water pump, in front of the batteries
        a=Vector((s*(RB.x-.040),-RF[0]-.004,RB.z+.004));o.append(cylp('radstub',a+Vector((0,.030,0)),a+Vector((0,-.012,0)),.0240,M['black'],24))
        o.append(pipe('waterdown',[a,a+Vector((-s*.010,-.024,-.008)),Vector((s*.500,.405,.545)),Vector((s*.330,.402,.508)),Vector((s*.190,.404,.506)),Vector((s*.120,.420,.508)),Vector((s*.060,.450,.512))],.0225,M['black'],18,.018));o+=hose('waterdownhose',Vector((s*.400,.4035,.5250)),Vector((s*.300,.4025,.5075)),.0220,M)
    return L+R+o
# ------------------------------------------------------------------ tanks, spring shafts, batteries
def tanks(M):
    g=M['grey_in'];st=M['steelin'];w=M['greyblue_in'];bk=M['black'];L=[];o=[];xa,xb=.703,XI-.007;side=mat4(Vector((xa,0,0)),X_)          # side frame: local X = back
    fr=Matrix(((0,1,0,xa),(1,0,0,0),(0,0,1,0),(0,0,0,1)));P=lambda pts:[(-f,z) for f,z in pts];th=xb-xa
    def box(nm,pts,mt,r=.010): 
        q=prism(nm,P(pts),0,th,fr,mt,r,3);return q
    # middle fuel tank in the front corner of the engine bay, 45 l; it fills the wedge ahead of the slanting spring shaft [R fig 8 no 5, fig 79]
    zt=1.350;zb=.505;L.append(box('fuelmid',[(-.392,zt),(SH(-.65,zt)+.133,zt),(SH(-.65,zb)+.133,zb),(-.392,zb)],g));c=V(.785,-.452,zt)
    L+=[lathe('fuelmidcap',[(0,0),(0,.034),(.004,.034),(.006,.024),(.018,.024),(.020,.020),(.020,0)],c,Z_,g,28,32),cylp('fuelmidunion',c+Z_*.018,c+Z_*.040,.012,M['brass'],6)];L.append(pipe('fuelvent',[c+Z_*.036,c+Z_*.075,V(.772,-.446,1.440),V(.735,-.426,1.462),V(.660,-.400,1.476),V(.560,-.394,1.480)],.0070,M['copper'],12,.007));L.append(boxat('fuelmidfoot',V((xa+xb)/2,-.600,(zb+FL)/2),(.130,.340,zb-FL),g,.003,1))
    # oil tank between the two shafts, 57 l, leaning with them [R p. 128, fig 97]
    za,zc=1.322,.622;ot=[(-.800,za),(-1.340,za),(-1.340-.40*(za-zc),zc),(-.800-.40*(za-zc),zc)];L.append(box('oiltank',ot,g,.014))
    c=V(.785,-1.105,za);L+=[lathe('oilfiller',[(0,0),(0,.052),(.004,.052),(.006,.044),(.022,.044),(.024,.050),(.034,.050),(.038,.044),(.038,0)],c,Z_,g,36,32),boxat('oilfillerbar',c+Z_*.045,(.088,.016,.014),g,.003,1),cylp('oilfillerstud',c+Z_*.038,c+Z_*.066,.007,st,10)]
    for f in(-.880,-1.255): a=V(.785,f,za);L.append(tube('oilhandle',[a+Vector((.030,0,0)),a+Vector((.030,0,.016)),a+Vector((.018,0,.030)),a+Vector((-.018,0,.030)),a+Vector((-.030,0,.016)),a+Vector((-.030,0,0))],.0050,g,10,.006))
    c=V(.765,-.960,za);L.append(cylp('oilunion',c,c+Z_*.026,.016,M['brass'],6))
    L.append(pipe('oilvent',[c+Z_*.022,c+Z_*.052,V(.735,-.880,1.392),V(.690,-.790,1.420),V(.672,-.700,1.440),V(.668,-.520,1.468),V(.655,-.430,1.478),V(.600,-.402,1.482),V(.480,-.400,1.482)],.0110,st,12,.022))
    a,b=V(.688,-.780,1.422),V(.670,-.690,1.442);L+=hose('oilventhose',a,b,.0110,M)
    ce=V(xa-.0005,-1.215,1.000);L.append(lathe('oiltankpress',[(-.002,0),(-.002,.120),(.004,.112),(.007,.100),(.007,.070),(.004,.060),(.004,0)],ce,-X_,g,56,34));L+=[prism('oiltankrib',[(-.008,0),(.008,0),(.008,.118),(-.008,.118)],-.001,.005,frame(ce+Vector((0,q[0]*.092,q[1]*.092)),-X_,(0,q[0]*.6,q[1]*.8)),g,.002,1) for q in((1,1),(-1,1),(1,-1),(-1,-1))]
    c=V(.785,-1.32,zc);L.append(lathe('oilsump',[(0,0),(0,.046),(.040,.038),(.052,.024),(.056,.020),(.070,.020),(.070,0)],c,-Z_,g,32,32));L+=[boxat('oiltankfoot',V((xa+xb)/2,f,(zc+FL)/2),(.120,.060,zc-FL),g,.003,1) for f in(-1.18,-1.49)]
    for t in(.12,.90):                       # clamps round the tanks, parallel to the slanting edges
        f0=-.800-.540*t;f1=f0-.40*(za-zc);d=Vector(V(0,f1,zc)-V(0,f0,za));L.append(boxo('oiltankband',frame(V(xa-.0010,(f0+f1)/2,(za+zc)/2),d,X_),(.024,d.length-.030,.0030),g,.0008,1))
    # rear fuel tank in the sponson with a leg down along the side, 72 l [R fig 9 nos 7, 14, fig 80]
    f0,f1=PF-.040,-2.285;xi=lambda z:float(xs_(z))-.012;sec=[(.777,1.515),(xi(1.515),1.515),(xi(1.218),1.218),(XI+.010,1.222),(XI-.012,1.204),(XI-.008,1.100),(.777,1.100)];fx=mat4(V(0,f0,0),-F_);S2=lambda pts:[(x if fx.to_3x3()[0][0]>0 else -x,z) for x,z in pts]
    L.append(prism('fuelrear',S2(sec),0,f0-f1,fx,g,.014,3));fx2=mat4(V(0,-1.838,0),-F_);L.append(prism('fuelrearleg',S2([(.777,1.130),(XI-.008,1.130),(XI-.008,.800),(.777,.800)]),0,-1.838-f1,fx2,g,.014,3))
    c=V(.860,-1.985,1.515);L+=[lathe('fuelcap',[(0,0),(0,.046),(.004,.046),(.006,.038),(.022,.038),(.026,.032),(.026,0)],c,Z_,g,32,32),cylp('fuelcaphex',c+Z_*.024,c+Z_*.036,.015,g,6)];c=V(.822,-2.150,.800);L.append(lathe('fuelsump',[(0,0),(0,.040),(.060,.028),(.064,.020),(.080,.020),(.080,0)],c,-Z_,g,32,32))
    ce=V(.7765,-2.075,1.290);L.append(lathe('fuelpress',[(-.002,0),(-.002,.072),(.004,.066),(.006,.056),(.006,0)],ce,-X_,g,44,34));L+=[prism('fuelrib',[(-.009,0),(.009,0),(.009,.120),(-.009,.120)],-.001,.005,frame(ce+Vector((0,q*.045,p*.062)),-X_,(0,q*.55,p*.84)),g,.002,1) for q in(1,-1) for p in(1,-1)]
    L.append(tube('fuelbead',[V(x,f1-.0035,z) for x,z in((1.040,1.330),(.970,1.335),(.905,1.315),(.858,1.265),(.836,1.190),(.830,1.060),(.830,.930))],.0085,g,12,.014))
    for f in(f0-.10,f1+.10):                 # holding bands round the inner face
        L.append(boxat('fuelband',V(.7753,f,1.310),(.003,.026,.410),g,.0006,1));L.append(cylp('fuelbandstud',V(.7753,f,1.500),V(.7753,f,1.545),.005,st,10))
    # shafts of the springs: slanting box, pyramid cap with the round plug; the two springs one above the other stand inside [R fig 8, 191]
    for fw in(-.65,-1.465):
        z1=1.355;z0=FL;hw=.120;xm=(XS[0]+XS[1])/2;hx=(XS[1]-XS[0])/2;fr2=Matrix(((0,1,0,XS[0]),(1,0,0,0),(0,0,1,0),(0,0,0,1)));q=prism('springshaft',[(-(SH(fw,z)+d),z) for d,z in((hw,z1),(-hw,z1),(-hw,z0),(hw,z0))],0,2*hx,fr2,w,0)
        k=prism('c',[(-(SH(fw,z)+d),z) for d,z in((hw-.004,z1+.1),(-hw+.004,z1+.1),(-hw+.004,z0-.1),(hw-.004,z0-.1))],.004,2*hx-.004,fr2,None,0);cut(q,k);bevel(q,.0008,1);sm(q,30);L.append(q)
        c=V(xm,SH(fw,z1),z1);rr=lambda a,b,z:[c+Vector((x*a,y*b,z)) for x,y in((1,1),(-1,1),(-1,-1),(1,-1))];q=shell('shaftcap',[rr(hx+.0015,hw+.0015,-.012),rr(hx+.0015,hw+.0015,.002),rr(.050,.064,.044)],w,30,False,True);bevel(q,.0025,2);sm(q,30);L.append(q);c2=c+Z_*.0435
        L.append(lathe('springplug',[(0,0),(0,.040),(.010,.040),(.014,.036),(.014,.026),(.022,.024),(.022,.012),(.006,.010),(.006,0)],c2,Z_,st,36,30));ax_=(V(xm,SH(fw,1.2),1.2)-V(xm,SH(fw,.6),.6)).normalized();b0=V(xm,SH(fw,.60),.60);LL=(V(xm,SH(fw,1.33),1.33)-b0).length
        for i in range(2): L.append(spring('mainspring',b0+ax_*(LL*(.5*i)+.008),b0+ax_*(LL*(.5*i+.5)-.012),.0520,.0090,8.5,M['gunsteel'],8,16));L.append(lathe('springseat',[(-.006,0),(-.006,.064),(.006,.064),(.006,0)],b0+ax_*(LL*.5*i),ax_,st,32))
        L.append(cylp('springrod',b0-ax_*.02,b0+ax_*(LL+.02),.0150,st,18))
    # batteries 6-STE-128, two on each side of the engine, in steel crates on long beds [R text ch. electrics, fig 5 no 16]
    xk,zk=.4250,.498
    L.append(boxat('batterybed',V(xk,-1.040,zk-.006),(.236,1.186,.008),g,.001,1));L+=[boxat('batterybedrail',V(xk+q*.1200,-1.040,zk+.008),(.004,1.186,.036),g,.0008,1) for q in(1,-1)];L+=[boxat('batterybedfoot',V(xk,f,(zk-.010+FL)/2),(.200,.050,zk-.010-FL),g,.002,1) for f in(-.52,-1.026,-1.53)]
    for fc in(-.7380,-1.3340):
        L.append(boxat('battery',V(xk,fc,zk+.1010),(.2300,.5760,.2020),bk,.006,2));z=zk+.2020
        for i in range(6): y=fc+.2400-.0960*i;L.append(boxat('batterycell',V(xk,y,z+.0035),(.2080,.0900,.009),M['rubber'],.003,1));s=1 if i%2 else -1;L.append(lathe('batteryplug',[(0,0),(0,.017),(.012,.016),(.015,.012),(.015,0)],V(xk,y,z+.008),Z_,M['rubber'],20,34));L+=[lathe('batterypole',[(0,0),(0,.013),(.014,.011),(.014,0)],V(xk+q*.072,y,z+.008),Z_,bk,18,34) for q in(1,-1)]
        for i in range(5): y=fc+.2400-.0960*(i+.5);L.append(boxat('batterybridge',V(xk+(.072 if i%2 else -.072),y,z+.018),(.022,.118,.010),bk,.002,1))
        zs=[zk+.030,zk+.150];y0,y1=fc-.2900,fc+.2900
        for zz in zs: L.append(shell('batterycrate',[[V(xk+a*(.1160+e),fc+b*(.2890+e),zz+dz) for a,b in((1,1),(-1,1),(-1,-1),(1,-1))] for e,dz in((0,-.012),(.0025,-.012),(.0025,.012),(0,.012))],g,30))
        for q in(1,-1): L+=[boxat('batterycrate',V(xk+q*.1200,fc+d,zk+.0900),(.0024,.022,.170),g,.0005,1) for d in np.linspace(-.250,.250,6)]
        q=1 if fc>-1 else -1;c=V(xk,fc+q*.2905,zk+.160);L.append(tube('batteryhandle',[c+Vector((-.045,0,0)),c+Vector((-.045,-q*.018,.010)),c+Vector((.045,-q*.018,.010)),c+Vector((.045,0,0))],.0045,st,10,.008))
    L.append(boxat('batterylink',V(xk+.072,-1.036,zk+.2210),(.024,.130,.008),bk,.002,1));L.append(boxat('batterylink',V(xk-.072,-1.036,zk+.2210),(.024,.130,.008),bk,.002,1))
    o.append(pipe('batterycable',[V(xk-.072,-.490,zk+.218),V(xk-.080,-.460,zk+.222),V(xk-.085,-.4400,zk+.190),V(xk-.085,-.4387,zk+.060),V(xk-.095,-.4387,FL+.018),V(xk-.135,-.4387,FL+.0095),V(.0,-.4387,FL+.0095),V(-xk+.135,-.4387,FL+.0095),V(-xk+.095,-.4387,FL+.018),V(-xk+.085,-.4387,zk+.060),V(-xk+.085,-.4400,zk+.190),V(-xk+.080,-.460,zk+.222),V(-xk+.072,-.490,zk+.218)],.0070,M['rubber'],10,.02))
    # fuel line along the right side from the rear tank to the cock on the engine wall [R p. 110]
    o.append(pipe('fuelline',[V(-.790,-1.72,1.130),V(-.700,-1.68,1.150),V(-.683,-1.60,1.175),V(-.6830,-1.20,1.190),V(-.6830,-.70,1.190),V(-.660,-.46,1.180),V(-.600,-.390,1.150)],.0080,M['copper'],10,.03))
    return o+L+mirrored(L)
PARTS=['engine','fan','air','gears','cooling','tanks']
@fast
def build(M):
    o=[]
    for n in PARTS: o+=globals()[n](M);park()
    return {'engine':o}
