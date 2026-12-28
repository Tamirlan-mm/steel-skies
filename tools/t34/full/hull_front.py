"""Inside of the hull: driving compartment and the lower fighting compartment. Sheet: spec/inside.md. `inside` agent.
Places come from [R] fig 5 (long section), 6 (driving compartment), 29 (engine wall), 32-34 (ammunition), 148, 168, 169, 173 (controls), 230-236 (electrics)."""
from in_common import *
FL=S.HULL_FLOOR_Z_IN;RZ=S.HULL_ROOF_Z_IN;(gF0,gZ0),(gF1,gZ1)=S.GLACIS_IN
GL=lambda z:gF1+(z-gZ1)*(gF0-gF1)/(gZ0-gZ1)                       # F of the glacis' inner face at height z
GN=(0,-(gZ1-gZ0),-(gF0-gF1));_l=math.hypot(*GN[1:]);GN=(0,GN[1]/_l,GN[2]/_l)   # its inward normal (x,F,z): back and down
GU=(0,GN[2],-GN[1])                                                 # up along the plate
def G(x,z,h=0): return (x,GL(z)+GN[1]*h,z+GN[2]*h)                  # point h metres off the inner face
XW=.735                                                             # side boards at floor level [R 29] corner cut-outs, [photo inside/04] M
XT=.857                                                             # the same boards under the roof [R 29] M
WZ=.850
XF=.868;FZ=1.262                                                     # ahead of the 2nd shaft (F > FZ) there is no board: side armour below, an upright sheet before the sponson above
def wx(z,f=0): return (XF if z>1.17 else S.HULL_LOW_X_IN) if f>FZ else XW if z<=WZ else XW+(XT-XW)*(z-WZ)/(RZ-WZ)
WF=(-1,0,0)
WN=(-(RZ-WZ),0,-(XT-XW));_l=math.hypot(*WN);WN=tuple(v/_l for v in WN)   # inward normal of the LEFT false wall above WZ
BK=S.BULKHEAD_ENGINE_F if S.BULKHEAD_ENGINE_F>-.6 else -.36         # engine wall, front face [R 5]
TF=S.TURRET_F;MGC=(S.MG_C[0],None,S.MG_C[1])
_o=S.GLACIS_TOP;_n=S.NOSE;MG_F=_o[0]+(S.MG_C[1]-_o[1])*(_n[0]-_o[0])/(_n[1]-_o[1])-.030;MG=(S.MG_C[0],MG_F,S.MG_C[1]);MGB=0.     # middle of the ball
try:
    import hull_shell as _H;MG=(_H.MGP.x,-_H.MGP.y,_H.MGP.z);MGB=-.0215      # hull's ball; the bore lies 21 mm under its middle
except Exception as _e: print('hull_front: own MG place,',_e)
ARMF=[a[0] for a in S.ARM_AXIS] if abs(S.ARM_AXIS[0][0]-2.2)<.16 else [f+.38 for f in S.WHEEL_F]
ARMZ=S.ARM_AXIS[0][1]
# ---- controls: pivots
LX=(.525,-.085);LEV_F,LEV_Z=1.662,.565;LEAN=33                      # steering levers [R 5] M, lean forward at rest 33 deg
GX,GF,GZ=-.255,1.735,.640                                           # ball joint of the gear lever
PF,PZ=2.045,.500                                                    # shaft of clutch and brake pedal
CLX,BRX=(.395,.285),(.140,.030)                                     # uprights of the clutch / brake pedal
GAS=(-.030,2.030,.460)
SEAT_D,SEAT_M=(.228,1.385),(-.470,1.385)
def seat(M,c,o,mir=1):
    """driver's / gunner's seat: tube frame, sheet pan, leather pads, tall back, two side bolsters [photo pic1], [R 6]"""
    x,f=c;z=.600;T_=lambda n,p,r=.0125:tube(n,p,r,M['greyblue_in'],12)
    pad=lambda n,poly,h0,h1,fm:prism(n,poly,h0,h1,fm,M['leather_seat'],.022,4,60)
    fm=fr((x,f,z),(0,0,1),(0,1,0));o.append(pad('seatpad',rrect(.395,.385,.05),0,.062,fm));o.append(prism('seatpan',rrect(.405,.395,.055),-.006,.004,fm,M['greyblue_in'],.0015,1))
    for a in(-.10,0,.10): o.append(lo(tube('seam',[at(fm,a,.0615,-.17),at(fm,a,.0605,0),at(fm,a,.0615,.17)],.0022,M['leather_seat'],6),0))
    # legs on two rails
    for s in(1,-1):
        o.append(bar('rail',[V(x+s*.165,f-.21,FL+.004),V(x+s*.165,f+.21,FL+.004)],.035,.009,M['greyblue_in'],(1,0,0)))
        o.append(T_('leg',[V(x+s*.165,f-.17,FL+.006),V(x+s*.165,f-.14,z-.03),V(x+s*.165,f-.10,z-.008)],.011));o.append(T_('leg',[V(x+s*.165,f+.17,FL+.006),V(x+s*.165,f+.14,z-.03),V(x+s*.165,f+.10,z-.008)],.011))
        for d in(-.19,.19): o.extend(hexbolt('rb',V(x+s*.165,f+d,FL+.008),(0,0,1),M['steelin'],.010))
    # back rest, reclined 12 deg
    t=math.radians(12);bk=fr((x,f-.215,z+.045),(0,math.cos(t),math.sin(t)),(0,-math.sin(t),math.cos(t)));w,h=.40,.50
    P=[(w/2,0),(w/2,h*.62)]+[(w/2*math.cos(a),h*.62+h*.38*math.sin(a)) for a in np.linspace(.15,math.pi-.15,13)]+[(-w/2,h*.62),(-w/2,0)];P=[(a*.93,b) for a,b in P]
    o.append(pad('backpad',P,.004,.058,bk));o.append(prism('backpan',[(a*1.02,b*1.01-.002) for a,b in P],-.004,.006,bk,M['greyblue_in'],.0015,1))
    o.append(tube('backframe',[at(bk,s*(w/2+.004)*.94,-.012,b) for s,b in((1,-.10),(1,.30))]+[at(bk,(w/2)*.94*math.cos(a),-.012,.31+.19*math.sin(a)) for a in np.linspace(.2,math.pi-.2,9)]+[at(bk,-(w/2+.004)*.94,-.012,b) for b in(.30,-.10)],.010,M['greyblue_in'],12))
    o.append(cyl('hinge',at(bk,.19,-.006,-.014),at(bk,-.19,-.006,-.014),.008,M['steelin'],14))
    # side bolsters: half ovals standing beside the back, leaning outwards
    for s in(1,-1):
        bm_=fr((x+s*.222,f-.03,z+.03),(-s*.96,0,.28),(0,-.25,.97));q=[(-.165,-.04),(-.13,.12),(-.055,.235),(.03,.255),(.105,.20),(.15,.08),(.155,-.04)];q=[(a*(-s),b) for a,b in q]
        o.append(pad('bolster',q,.002,.048,bm_));o.append(prism('bolpan',[(a*1.01,b*1.01) for a,b in q],-.003,.004,bm_,M['greyblue_in'],.001,1))
        o.append(bar('bolarm',[V(x+s*.20,f-.05,z-.004),V(x+s*.232,f-.05,z+.004),V(x+s*.246,f-.05,z+.10)],.03,.005,M['greyblue_in'],(0,1,0)))
def ammo_boxes(M,o):
    """[R 5, 32]: five boxes of six rounds across the tank and one of five along the right wall; ribbed rubber mats on the lids, web loops to lift them"""
    g=M['greyblue_in'];rows=[(1.092,.822),(.803,.560),(.508,.262),(.246,-.004),(-.028,-.290)];z0,z1=FL+.036,.812
    B=[('t',(-.388,XW-.045),r) for r in rows[:4]]+[('t',(-.590,.490),rows[4])]+[('l',(-XW+.010,-.398),(1.092,.010))]
    for i,(k,(xa,xb),(fa,fb)) in enumerate(B):
        cx,cf,w,d=(xa+xb)/2,(fa+fb)/2,xb-xa,fa-fb;fm=fr((cx,cf,z0),(0,0,1),(0,1,0))
        b=prism('ammobox',[(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)],0,z1-z0,fm,g,.004,2);grid(b,.12);wobble(b,.0012,5,i);o.append(b)
        lid=prism('ammolid',[(-w/2-.004,-d/2-.004),(w/2+.004,-d/2-.004),(w/2+.004,d/2+.004),(-w/2-.004,d/2+.004)],z1-z0-.022,z1-z0+.006,fm,g,.003,2);o.append(lid)
        mw,md=w-.010,d-.010;o.append(prism('mat',[(-mw/2,-md/2),(mw/2,-md/2),(mw/2,md/2),(-mw/2,md/2)],z1-z0+.0055,z1-z0+.0095,fm,M['rubber'],.001,1))
        n=int((md if k=='t' else mw)/.0125);L=mw if k=='t' else md;it=[]
        for j in range(n):
            c=-(n-1)*.0125/2+j*.0125
            for s0,s1 in((-L/2+.004,-.006),(.006,L/2-.004)): it.append(([(s0,c-.0032),(s1,c-.0032),(s1,c+.0032),(s0,c+.0032)] if k=='t' else [(c-.0032,s0),(c-.0032,s1),(c+.0032,s1),(c+.0032,s0)],z1-z0+.0094,z1-z0+.0122))
        o.append(lo(multi('matribs',it,fm,M['rubber']),.4))
        for a in((-.33,.33) if k=='t' else (0,)):      # web loops
            p=lambda e,h:at(fm,a*w+e if k=='t' else 0,z1-z0+h,0 if k=='t' else e)
            o.append(bar('loop',[p(-.062,.012),p(-.045,.013),p(-.02,.024),p(.012,.027),p(.040,.015),p(.062,.012)],.022,.0022,M['canvas'],at(fm,0,0,1)-at(fm,0,0,0) if k=='t' else at(fm,1,0,0)-at(fm,0,0,0),.0005,.012))
        for a in(-.36,.36):      # skids on the floor
            q=(cx+a*w,cf) if k=='t' else (cx,cf+a*d);sz=(.045,d*.92,.040) if k=='t' else (w*.92,.045,.040);o.append(boxo('skid',Matrix.Translation(V(q[0],q[1],FL+.0185)),sz,g,.003))
        for a in(-.30,.30):      # lid hinges at the rear edge, hasps in front
            p=(cx+a*w,fb-.0045,z1-.012) if k=='t' else (xb+.0045,cf+a*d,z1-.012);d_=(1,0,0) if k=='t' else (0,1,0);c=V(*p);o.append(cyl('lidhinge',c-D(*d_)*.032,c+D(*d_)*.032,.0055,M['steelin'],12))
        o.append(prism('press',[(-w*.44,.05),(w*.44,.05),(w*.44,.25),(-w*.44,.25)],0,.0035,fr((cx,fa,z0),(0,1,0)),g,.003,1) if k=='t' else prism('press',[(-.13,.05),(.13,.05),(.13,.25),(-.13,.25)],0,.0035,fr((cx,fa,z0),(0,1,0)),g,.003,1))
def side_walls(M,o):
    """false boards between floor and roof and the slanted shafts of the 2nd and 3rd wheel suspension [R 5]; F of the shafts: 1.255-1.03 at the roof, 1.12-.82 at box height; .06..-.18 and -.045..-.29"""
    g=M['greyblue_in'];th=.0025
    for s in(1,-1):
        X=lambda z,h=0:s*(wx(z)-h)
        for i,(f0,f1) in enumerate([(1.026,.655),(.651,.300),(.296,.064),(-.186,BK+.004)]):      # upper panels
            pts=[(X(WZ),f0-(.12 if i==0 else 0),WZ),(X(WZ),f1-(.06 if i==2 else 0),WZ),(X(RZ-.004),f1,RZ-.004),(X(RZ-.004),f0,RZ-.004)]
            if i==3: pts[0]=(X(WZ),f0-.10,WZ)
            pl=slab('falsewall',[V(*p) for p in pts][::(1 if s<0 else -1)],-th,g,.0008,1);grid(pl,.10);wobble(pl,.0022,4,i+s);o.append(pl)
            for z in(WZ+.03,(WZ+RZ)/2,RZ-.045):
                t=(z-WZ)/(RZ-WZ)
                for k in(0,1):
                    a,b=(pts[0],pts[3]) if k==0 else (pts[1],pts[2]);f=a[1]+(b[1]-a[1])*t+(-.018 if k==0 else .018);o+=slotscrew('fws',V(X(z,th),f,z),D(-s*abs(WN[0]),0,WN[2]),M['steelin'],.0075,.003,z*9+k)
        q=[(s*XF,1.624,1.172),(s*XF,FZ-.004,1.172),(s*XF,FZ-.004,RZ-.002),(s*XF,1.366,RZ-.002),(s*XF,1.624,1.438)];pl=slab('sponsheet',[V(*p) for p in q][::(1 if s<0 else -1)],-.0025,g,.0008,1);grid(pl,.10);wobble(pl,.0018,4,7+s);o.append(pl)
        for f in(1.30,1.45,1.60):
            for z in(1.19,1.40): o+=slotscrew('sps',V(s*(XF-.0025),f,z),D(-s,0,0),M['steelin'],.007,.003,f*9)
        o.append(slab('shaftside',[V(s*(XW-.002),1.150,FL),V(s*.880,1.150,FL),V(s*.880,FZ+.004,1.60),V(s*(XT-.002),FZ+.004,1.60)][::(1 if s>0 else -1)],-.004,g,.001,1))
        for f0,f1 in((1.152,BK+.004),):      # lower part down to the floor
            pl=slab('lowwall',[V(s*XW,f0,FL),V(s*XW,f1,FL),V(s*XW,f1,WZ),V(s*XW,f0,WZ)][::(1 if s<0 else -1)],-th,g,.0008,1);o.append(pl)
        for a0,a1,b0,b1 in((1.258,1.030,1.120,.845),(.060,-.182,-.045,-.285)):      # shafts: trough-shaped covers standing 16 mm proud
            pts=[(X(.50),b0-(a0-b0)*.42,.50),(X(.50),b1-(a1-b1)*.42,.50),(X(WZ),b1,WZ),(X(WZ),b0,WZ)];up=[(X(WZ),b0,WZ),(X(WZ),b1,WZ),(X(RZ-.006),a1,RZ-.006),(X(RZ-.006),a0,RZ-.006)]
            for q in(pts,up): o.append(slab('shaft',[V(p[0]+s*.004,p[1],p[2]) for p in q][::(1 if s<0 else -1)],-.020,g,.004,2))
            for z in(.92,1.08,1.24,1.40,1.54):
                t=(z-WZ)/(RZ-WZ)
                for k in(0,1): f=(b0+(a0-b0)*t-.016) if k==0 else (b1+(a1-b1)*t+.016);o+=hexbolt('sb',V(X(z,.016),f,z),D(-s*abs(WN[0]),0,WN[2]),M['steelin'],.008)
    # front spring covers [R 6 no 15], stepped with the glacis
    for s in(1,-1):
        fm=fr((s*.600,0,0),(-s,0,0));f0,f1=1.620,2.000;zt=lambda f:gZ1+(f-gF1)*(gZ0-gZ1)/(gF0-gF1)
        poly=[(f0,FL-.001),(f1,FL-.001),(f1,zt(f1)+.003),(f0,zt(f0)+.003)];loc=[((V(0,f,0)-V(0,0,0)).dot(fm.to_3x3()@Vector((1,0,0))),z) for f,z in poly]
        c=prism('springcover',loc,-.290,0,fm,g,.010,3)
        if s<0: cut(c,boxo('c',Matrix.Translation(V(-.600,1.80,1.385)),(.150,.50,.37),g,0))      # recess for the pan, the sight and the sweep of the bow gun [E]
        grid(c,.12);wobble(c,.0015,4,3+s);o.append(c)
        o.append(prism('coverdoor',[((loc[0][0]+loc[1][0])/2+da,z) for da,z in((-.13,.56),(.13,.56),(.13,1.10),(-.13,1.10))],-.0005,.003,fm,g,.0015,1))
        for da in(-.115,.115):
            for z in(.58,.83,1.08): o+=slotscrew('cds',at(fm,(loc[0][0]+loc[1][0])/2+da,.003,z),ax(fm),M['steelin'],.007,.0025,z*7+da)
def bulkhead(M,o):
    """engine wall [R 29]: picture pixels -> plate; the reader looks to the rear, so the picture's right is the vehicle's left"""
    g=M['greyblue_in'];B=lambda px,py:((px-889)*.001533,FL+(1045-py)*.001664);fm=fr((0,BK,0),(0,1,0));sx=lambda x:-x      # local X of a plate facing forward is -x... kept explicit below
    X=(fm.to_3x3()@Vector((1,0,0))).dot(D(1,0,0));L=lambda px,py:(B(px,py)[0]*X,B(px,py)[1]);P=lambda *q:[L(*p) for p in q]
    xs=S.HULL_LOW_X_IN+.002
    main=[(-xs*X,FL+.35),(-xs*X,1.178),(-(S.SIDE_IN[0][0])*X,1.196),(-(S.SIDE_IN[1][0])*X,RZ+.002),(S.SIDE_IN[1][0]*X,RZ+.002),(S.SIDE_IN[0][0]*X,1.196),(xs*X,1.178),(xs*X,FL+.35),(.735*X,FL+.35),(.735*X,FL-.001),(-.735*X,FL-.001),(-.735*X,FL+.35)]
    o.append(prism('wall',main,-.004,0,fm,g,.001,1))
    for s in(1,-1): o.append(prism('wallfoot',[(s*.733*X,FL-.001),(s*xs*X,FL-.001),(s*xs*X,FL+.352),(s*.733*X,FL+.352)],-.050,-.030,fm,g,.002,1))
    def pan(px0,py0,px1,py1,h=.0035,r=.012,bev=.0015,mat=g,name='wdoor'):
        (a0,b0),(a1,b1)=L(px0,py0),L(px1,py1);q=[(a+(a0+a1)/2,b+(b0+b1)/2) for a,b in rrect(abs(a1-a0),abs(b1-b0),r)];o.append(prism(name,q,-.001,h,fm,mat,bev,2));return (a0+a1)/2,(b0+b1)/2,abs(a1-a0),abs(b1-b0)
    # middle removable sheet with its slanted lower corner
    o.append(prism('midsheet',P((630,368),(1137,368),(1113,658),(735,658),(642,575)),-.001,.0035,fm,g,.001,1))
    for q in((500,662,715,928),(1055,662,1268,928)): pan(*q,h=.006,r=.012)
    pan(720,664,1050,800,h=.005);pan(720,806,1050,1002,h=.005)
    for (x0,y0,x1,y1) in((745,738,1025,752),(735,828,1040,842),(735,958,1040,972)): pan(x0,y0,x1,y1,h=.014,r=.003,name='rib')      # stiffening strips
    for x0,x1 in((742,756),(1015,1030)):
        for y0,y1 in((668,798),(812,998)): pan(x0,y0,x1,y1,h=.013,r=.003,name='rib')
    for px,py in((545,664),(675,664),(738,664),(886,664),(979,664),(1093,664),(1218,664),(655,356),(778,356),(987,356),(1113,356)):      # turn latches
        a,b=L(px,py);b=min(b,S.HULL_ROOF_Z_IN-.026-fm.translation.z);o+=hexbolt('latch',at(fm,a,.004,b),ax(fm),M['steelin'],.010);o.append(prism('latcht',[(a-.010,b-.018),(a+.010,b-.018),(a+.007,b+.020),(a-.007,b+.020)],.0035,.0085,fm,M['steelin'],.001,1))
    for px,py in((610,680),(820,680),(1150,680)):      # finger grips
        a,b=L(px,py);o.append(tube('finger',[at(fm,a+.030,.005,b+.012),at(fm,a+.022,.020,b-.022),at(fm,a,.026,b-.040),at(fm,a-.022,.020,b-.022),at(fm,a-.030,.005,b+.012)],.0042,M['steelin'],10))
    for px,py in((545,905),(673,905),(1098,915),(1230,918),(785,797),(990,797)):      # hinges
        a,b=L(px,py);o.append(boxo('hinge',off(fm,a,.008,b),(.052,.006,.034),M['steelin'],.0015));o.append(cyl('hpin',at(fm,a-.036,.012,b-.020),at(fm,a+.036,.012,b-.020),.005,M['steelin'],12))
    for px,py,w,h in((987,414,.118,.078),(1055,477,.130,.062),(824,582,.140,.068)): a,b=L(px,py);o+=cover('wcover',off(fm,a,.003,b),w,h,.004,g,.006,M,True,.001)      # small covers
    for px,py in((742,533),(1036,535),(1265,425),(1319,442)): a,b=L(px,py);o.append(prism('slot',[(a+u,b+v) for u,v in rrect(.100 if px<1300 else .058,.034 if px<1300 else .050,.015)],.003,.0042,fm,M['black'],0,1))      # openings (dark)
    # maintenance plate beside the fan opening: black, cream lettering [photo 04 of No. 35: head line and rows 3-5 can be read, rows 1-2 only as lines]
    a,b=L(740,450);pl=off(fm,a,.0035,b);W_,H_=.165,.235;o.append(prism('attpl',rrect(W_,H_,.002),-.0005,.0012,pl,M['black'],.0003,1));tx=lambda t,x,z,h,m='dialwhite':o.append(lo(text('attt',t,off(pl,x,.0013,z),h,M[m],.0003),0));sg=-1      # reader's left = local +X
    tx('ВНИМАНИЕ',0,.109,.0115);ln=[(-W_/2+.002,H_/2-.017),(-W_/2+.002,.058),(-W_/2+.002,.014),(-W_/2+.002,-.040),(-W_/2+.002,-.076)]
    it=[([(-W_/2+.002,z-.0005),(W_/2-.002,z-.0005),(W_/2-.002,z+.0005),(-W_/2+.002,z+.0005)],.0010,.0017) for z in(.1155,.1005,.0560,.0130,-.0400,-.0770,-.1155)]+[([(x-.0005,-.1155),(x+.0005,-.1155),(x+.0005,.1005),(x-.0005,.1005)],.0010,.0017) for x in(-W_/2+.002,W_/2-.002,W_/2-.042)]
    it+=[([(-.020-w_/2,z),(-.020+w_/2,z),(-.020+w_/2,z+.0016),(-.020-w_/2,z+.0016)],.0012,.0016) for z,w_ in((.092,.05),(.085,.066),(.078,.090),(.071,.084),(.064,.094),(.046,.092),(.039,.060),(.032,.050),(.025,.054))];o.append(lo(multi('attl',it,pl,M['dialwhite']),0))
    for j,t in enumerate(('Промывай воздухоочиститель','через 250–300 км','и заливай маслом через','250–300 км','пробега танка')): tx(t,-.020,.006-.0092*j,.0066)
    for j,t in enumerate(('Промывай масляный фильтр','„КИМАФ“ через','250–300 км пробега танка')): tx(t,-.020,-.049-.0092*j,.0066)
    for j,t in enumerate(('Промывай топливный','фильтр каждые 500 км','пробега танка')): tx(t,-.020,-.086-.0092*j,.0066)
    for x in(1,-1):
        for z in(1,0,-1): o+=rivet('attr',at(pl,x*(W_/2-.004),.0012,z*(H_/2-.004)),ax(fm),M['alu'],.0024)
    # fan opening with its half-open round shutter over wire mesh
    a,b=L(884,466);R=.100;c=off(fm,a,.0035,b);o.append(lat('ventring',[(0,R*.94),(.007,R*.94),(.009,R*.97),(.009,R*1.02),(.006,R*1.05),(0,R*1.05)],c,g,48));o.append(lat('ventdark',[(0,0),(0,R*.95),(.0008,R*.95),(.0008,0)],c,M['black'],40))
    it=[]
    for k in range(-9,10):
        u=k*.0098;q=math.sqrt(max(0,(R*.94)**2-u*u));it+=[([(u-.0009,-q),(u+.0009,-q),(u+.0009,q),(u-.0009,q)],.0015,.0028),([(-q,u-.0009),(q,u-.0009),(q,u+.0009),(-q,u+.0009)],.0022,.0035)]
    o.append(lo(multi('mesh',it,c,M['steelin']),.0));shut=[(R*.95*math.cos(t),R*.95*math.sin(t)) for t in np.linspace(math.pi*.42,math.pi*1.62,20)];shut=[(-p*X*-1,q) for p,q in shut];o.append(prism('shutter',shut,.0045,.0075,c,g,.001,1))
    for q in(1,-1): o+=hexbolt('sv',at(c,0,.009,q*R*1.10),ax(fm),M['steelin'],.010);o.append(lat('svp',[(-.004,0),(-.004,.016),(.006,.016),(.007,.014),(.007,0)],off(c,0,.003,q*R*1.10),g,20))
    # fuel cock 13: flanged body, big handle pointing down-left (picture), pipes to both sides
    a,b=L(940,585);c=off(fm,a,.003,b);o+=[boxo('cockplate',off(c,0,.004,.030),(.125,.010,.075),g,.003),lat('cock',[(0,0),(0,.046),(.012,.046),(.016,.036),(.040,.034),(.046,.028),(.046,0)],c,M['steelin'],32)]
    for k in range(6): t=k*math.pi/3;o+=hexbolt('ckb',at(c,.038*math.cos(t),.012,.038*math.sin(t)),ax(c),M['steelin'],.006,False)
    t=math.radians(222);d=(math.cos(t)*X,math.sin(t));o.append(bar('cockh',[at(c,0,.050,0),at(c,d[0]*.035,.052,d[1]*.035),at(c,d[0]*.098,.062,d[1]*.098)],.024,.010,M['black'],at(c,-d[1],0,d[0])-at(c,0,0,0),.003))
    for q in(1,-1): o.append(cyl('cockpipe',at(c,q*.034,.020,.0),at(c,q*.110,.020,.0),.008,M['copper'],14));o+=hexbolt('nut',at(c,q*.050,.020,0),at(c,q,0,0)-at(c,0,0,0),M['brass'],.016,False)
    # distribution cock 5 at the left of the picture
    a,b=L(656,632);c=off(fm,a,.003,b);o.append(lat('cock5',[(0,0),(0,.020),(.014,.020),(.018,.014),(.030,.013),(.030,0)],c,M['brass'],24));o.append(bar('c5h',[at(c,0,.032,0),at(c,0,.034,-.030),at(c,0,.036,-.062)],.014,.006,M['steelin'],at(c,1,0,0)-at(c,0,0,0)))
    for t in range(0,360,90): u=math.radians(t);o.append(cyl('c5p',at(c,.016*math.cos(u),.010,.016*math.sin(u)),at(c,.050*math.cos(u),.010,.050*math.sin(u)),.0065,M['copper'],12))
    # louvre levers 9: three-hole plates with short cranks
    for px,py,q in((597,398,1),(1168,398,-1)):
        a,b=L(px,py);c=off(fm,a,.003,b);o.append(prism('lvp',[(-.034,-.016),(.034,-.016),(.034,.018),(-.034,.018)],0,.005,c,g,.002,1));a2,b2=L(px-8*q,py+60);c2=off(fm,a2,.003,b2);o.append(prism('lvp2',circ(.016,16,-.034)[4:13]+circ(.016,16,.034)[12:]+circ(.016,16,.034)[:5],0,.006,c2,g,.0015,1))
        o.append(bar('lvh',[at(c2,0,.012,0),at(c,(a2-a)*.2,.018,(b2-b)*.3),at(c,-.008,.014,0)],.016,.006,M['steelin'],at(c,1,0,.3)-at(c,0,0,0)))
        for e in(-.022,.022): o+=hexbolt('lvb',at(c,e,.005,0),ax(c),M['steelin'],.008);o+=hexbolt('lvb',at(c2,e*1.3,.006,0),ax(c),M['steelin'],.007,False)
        o.append(lat('lvhub',[(0,0),(0,.013),(.018,.012),(.020,.009),(.020,0)],c2,M['steelin'],20))
    # lever 14 with its slotted quadrant, battery fuse box 16 with two spring clips, cable holes 15, plugs 7
    a,b=L(1080,628);c=off(fm,a,.003,b);o.append(prism('quad',[(-.048,-.055),(.048,-.055),(.048,.045),(-.030,.045)],0,.004,c,g,.001,1));o.append(boxo('qslot',off(c,0,.0044,.005),(.010,.002,.070),M['black'],0));o.append(bar('q14',[at(c,0,.004,-.02),at(c,0,.030,.03),at(c,0,.040,.105)],.014,.006,M['steelin'],at(c,1,0,0)-at(c,0,0,0)));o.append(lat('q14k',[(-.010,0),(-.008,.007),(0,.010),(.008,.007),(.010,0)],off(c,0,.041,.112),M['black'],16))
    a,b=L(1240,567);c=off(fm,a,.003,b);o+=cover('fusebox',c,.168,.170,.062,M['black'],.012,None,False,.004)
    for u,v in((.092,-.01),(-.092,.032),(-.092,-.040)): o.append(boxo('fclip',off(c,u,.030,v),(.014,.040,.026),M['steelin'],.002))
    for e in(-.03,.01): o.append(lo(multi('fbt',[([(-.055,e),(-.012,e),(-.012,e+.016),(-.055,e+.016)],.0615,.0625),([(.006,e),(.055,e),(.055,e+.016),(.006,e+.016)],.0615,.0625)],c,M['dialwhite']),0))
    for px,py,r in((1184,634,.026),(438,430,.010),(455,647,.011),(1336,652,.013),(1309,558,.012),(1341,558,.014),(361,369,.010),(1406,375,.010)): a,b=L(px,py);c=off(fm,a,.0,b);o.append(lat('gland',[(0,0),(0,r*1.35),(.006,r*1.3),(.009,r),(.005,r*.8),(.005,0)],c,M['rubber'],24))
    for px,py in((549,586),(1257,637)): a,b=L(px,py);o+=hexbolt('plug',at(fm,a,0,b),ax(fm),M['steelin'],.020)
    for y in(.60,.86,1.12): o+=hexbolt('wb',V(-.84,BK,y),(0,-1,0),M['steelin'],.012) if y>.8 else [];o+=hexbolt('wb',V(.84,BK,y),(0,-1,0),M['steelin'],.012) if y>.8 else []
    # cables from the glands forward along the left wall foot
    a,b=L(1184,634);p0=at(fm,a,.006,b);q=Vector(p0);o.append(tube('batcable',[q,q+D(0,.05,-.01),V(.40,BK+.085,1.00),V(.56,BK+.06,.92),V(XW-.02,BK+.11,.87),V(XW-.016,.05,.865),V(XW-.016,.70,.866),V(XW-.016,1.15,.868)],.009,M['rubber'],10));o.append(tube('batcable',[q+Vector((.012,0,-.006)),q+D(-.012,.06,-.03),V(.42,BK+.10,.97),V(.57,BK+.075,.895),V(XW-.036,BK+.13,.853),V(XW-.034,.05,.848),V(XW-.034,1.15,.848)],.008,M['black'],10))
def nose(M,o):
    """[R 5, 6]: first arm axle tube, two air bottles across the nose, hand air pump, magazine racks, brackets"""
    g=M['greyblue_in']
    # bearing tubes of the front swing arms: ten tubes in all, five a side, the inner end closed by a welded plug, held to the belly by a bracket [R p 38]; length and width [photo inside/03].
    # Tubes 2 and 3 end behind the pans and the side boards, no source shows them: left out.
    for s in(1,-1):
        x=lambda q:s*(.872-q);o.append(lathe('axletube',[(0,0),(0,.0555),(.565-.012,.0555),(.565-.008,.0535),(.565-.006,.0535),(.565-.006,.0500),(.565,.0465),(.565,.012),(.570,.010),(.570,0)],V(s*.872,ARMF[0],ARMZ),D(-s,0,0),M['grey_in'],44,40))
        o.append(prism('axbr',[(-.075,FL-.003),(.075,FL-.003),(.060,ARMZ-.030),(-.060,ARMZ-.030)],-.045,.045,fr((s*.480,ARMF[0],0),(0,-1,0)),M['grey_in'],.002,1))
    # air bottles, F and z from the section circles; straps on angle brackets
    for i,(f,z,xa,xb) in enumerate(((2.440,.748,.300,-.560),(2.318,.652,.330,-.530))):
        L=xa-xb;r=.057;p=V(xa,f,z);o.append(lathe('bottle',[(0,0),(.004,.020),(.016,.040),(.035,.052),(.058,r),(L-.058,r),(L-.035,.052),(L-.016,.040),(L-.004,.024),(L,.018),(L+.022,.017),(L+.024,0)],p,D(-1,0,0),M['black'],44,40))
        o.append(cyl('valve',V(xb-.018,f,z),V(xb-.055,f,z),.011,M['brass'],16));o.append(cyl('valvew',V(xb-.040,f,z+.004),V(xb-.040,f,z+.040),.006,M['brass'],12));o.append(lathe('vhand',[(0,0),(0,.017),(.003,.019),(.009,.019),(.012,.016),(.012,0)],V(xb-.040,f,z+.038),D(0,0,1),M['black'],10,20))
        for x in(xa-(.13,.20)[i],xb+.14):
            o.append(lathe('bstrap',[(-.016,r+.0002),(-.016,r+.0030),(.016,r+.0030),(.016,r+.0002)],V(x,f,z),D(1,0,0),g,44,32,True));e=(0,-.8,.6);o.append(boxo('bear',fr((x,f+e[1]*(r+.010),z+e[2]*(r+.010)),e),(.030,.022,.018),g,.002));o.append(cyl('bearb',V(x-.022,f+e[1]*(r+.012),z+e[2]*(r+.012)),V(x+.022,f+e[1]*(r+.012),z+e[2]*(r+.012)),.004,M['steelin'],8))
            hf=(NLF(z-.02));o.append(bar('bbr',[V(x,f+.045,z-.034),V(x,f+.055,z-.060),V(x,hf-.002,z-.075)],.034,.006,g,(1,0,0)))
    a=.020;gp=lambda x,z,h=.0075:V(x,GL(z)-h/abs(GN[1]),z)      # along the inner face of the glacis, behind the panel and the pan rack
    o.append(tube('airpipe',[V(-.612,2.440,.748),V(-.640,2.440,.752),V(-.652,2.44,.80),V(-.640,2.425,.87),gp(-.600,.965,.012),gp(-.54,1.020),gp(-.20,1.022),gp(.10,1.020),gp(.44,1.022),gp(.545,1.032),V(.584,2.075,1.050),V(.586,1.96,1.050),V(.586,1.80,1.045),V(.586,1.66,1.038),V(.604,1.602,1.035),V(.70,1.532,1.033),V(.80,1.425,1.032),V(.846,1.370,1.031)],.0050,M['copper'],10));o.append(tube('airpipe',[V(-.582,2.318,.652),V(-.612,2.318,.656),V(-.622,2.330,.72),V(-.606,2.385,.85),gp(-.560,.945),gp(-.51,.998),gp(-.10,1.000),gp(.45,1.000),gp(.550,1.010),V(.584,2.070,1.028),V(.586,1.96,1.028),V(.586,1.80,1.023),V(.586,1.66,1.016),V(.604,1.598,1.013),V(.70,1.514,1.012),V(.80,1.409,1.012),V(.846,1.360,1.013)],.0050,M['copper'],10))
    for x in(-.17,.06,.40): o.append(bar('apclip',[gp(x,.984,.0002),gp(x,.992,.0002),gp(x,.994,.0135),gp(x,1.028,.0135),gp(x,1.030,.0002),gp(x,1.038,.0002)],.014,.0012,M['steelin'],(1,0,0),.0002))
    for f in(1.90,1.72): z=1.026+.045*(f-1.72);o.append(bar('apclip',[V(.5968,f,z-.018),V(.5965,f,z-.010),V(.5798,f,z-.008),V(.5798,f,z+.028),V(.5965,f,z+.030),V(.5968,f,z+.038)],.014,.0012,M['steelin'],D(0,1,0),.0002))
    # hand air pump 26: sheet foot, tilted barrel, T handle
    b=fr((.212,2.180,FL+.132),(0,-.80,.60),(0,.60,.80));o.append(prism('pumpfoot',[(-.052,-.135),(.052,-.135),(.052,.115),(.036,.150),(-.036,.150),(-.052,.115)],-.012,-.004,b,g,.002,1));o+=[lat('pump',[(-.004,0),(-.004,.036),(.010,.038),(.014,.034),(.150,.034),(.152,.038),(.172,.038),(.176,.030),(.176,0)],off(b,0,0,.085),M['black'],36)]
    q=off(b,0,0,.085);o.append(cyl('pumprod',at(q,0,.17,0),at(q,0,.232,0),.0075,M['steelin'],16));o.append(cyl('pumph',at(q,-.056,.238,.018),at(q,.056,.238,-.018),.0125,M['black'],20));o.append(lat('pumpboss',[(.222,0),(.222,.013),(.250,.013),(.252,.011),(.252,0)],q,M['steelin'],20))
    for u,v in((-.04,-.112),(.04,-.112)): o+=hexbolt('pfb',at(b,u,-.004,v),ax(b),M['steelin'],.010)
    o.append(tube('pumphose',[at(q,.030,.135,.004),at(q,.036,.135,.026),V(.248,2.205,.812),V(.300,2.300,.862),V(.420,2.320,.885),V(.520,2.220,.925),V(.565,2.050,.965),V(.6015,1.985,.975)],.0065,M['rubber'],10))
    o.append(prism('pumpflange',rrect(.130,.048,.006),-.002,.030,fr((.212,2.126,FL),(0,0,1),(0,1,0)),g,.0015,1));o.append(bar('pumpleg',[at(b,0,-.010,.060),V(.212,2.262,FL+.120),V(.212,2.275,FL-.001)],.06,.006,g,(1,0,0)))
    # magazine racks on the front plate: 3 x 5 pans, planes along the tank [R 6, 34]
    for i,(f,z) in enumerate(((2.045,.985),(2.232,.968),(2.085,.785))): rack5(M,o,(-.205,f,z),5,(-1,0,0),(0,-.55,.83) if i!=2 else (0,-.95,.30))
    for x in(-.235,-.560): o.append(bar('rackbr',[V(x,2.00,.690),V(x,2.18,.690),V(x,2.30,.80),V(x,GL(1.0)-.002,1.0)],.030,.005,g,(1,0,0)));o.append(bar('rackbr',[V(x,2.18,.690),V(x,NLF(.60)-.004,.60)],.030,.005,g,(1,0,0)))
NB,NT=S.BELLY_FRONT,S.NOSE
def NLF(z): return NB[0]+(z-NB[1])*(NT[0]-NB[0])/(NT[1]-NB[1])-S.T_NOSE_LOW/math.cos(math.atan2(NT[0]-NB[0],NT[1]-NB[1]))      # inner face of the lower front plate
def pan_places():
    """(x,F,z) centre of the lower face, axis up, for every pan in the hull: 15 + 6 + 5 [R p51]"""
    P=[]
    for f,z in((2.045,.985),(2.232,.968),(2.085,.785)): P+=[((-.205-.075*(i+.5)+.026,f,z),(-1,0,0)) for i in range(5)]
    P+=[((-.742,1.700,.700+.068*i),(0,0,1)) for i in range(6)]
    P+=[((.622,1.205+.075*i+.012,FL+.195-.013*i),(0,.985,-.17)) for i in range(5)];return P
def rack5(M,o,c,n,axis,open_,pitch=.075,mat='greyblue_in'):
    """holder of n pans side by side [R 34]: sheet channel with octagonal round-holed ends, partitions and a leaf spring at every pan"""
    g=M[mat];a=Vector(D(*axis)).normalized();w=Vector(D(*open_));w=(w-a*w.dot(a)).normalized();r=.097;fm=Matrix((a.cross(w).normalized(),a,w)).transposed().to_4x4();fm.translation=V(*c)
    if fm.determinant()<0: fm=fm@Matrix.Scale(-1,4,(1,0,0))
    octo=[(-r,-r*.45),(-r*.45,-r),(r*.45,-r),(r,-r*.45),(r,r*.42),(r*.42,r*.95),(-r*.42,r*.95),(-r,r*.42)];part=[(-r,-r*.45),(-r*.45,-r),(r*.45,-r),(r,-r*.45),(r,.02),(r*.5,-.012),(-r*.5,-.012),(-r,.02)]
    for i in range(n+1):
        if i in(0,n): e=prism('rend',octo,i*pitch-.0012,i*pitch+.0012,fm,g);cut(e,prism('c',circ(.055,28),i*pitch-.01,i*pitch+.01,fm,None));o.append(e)
        else: o.append(prism('rpart',part,i*pitch-.0008,i*pitch+.0008,fm,g))
    sk=[(-r,.015),(-r,-r*.45),(-r*.45,-r),(r*.45,-r),(r,-r*.45),(r,.015)];ins=[(x*.985,y*.985 if y<0 else y) for x,y in sk];o.append(prism('rskin',sk+ins[::-1],-.001,n*pitch+.001,fm,g))
    for i in range(n): h=(i+.5)*pitch;o.append(bar('rspr',[at(fm,-r*.9,h,-.02),at(fm,-r*.80,h,.030),at(fm,-r*.72,h,.052),at(fm,-r*.80,h,.070)],.016,.0012,M['steelin'],at(fm,0,1,0)-at(fm,0,0,0),0,.012))
def pedals(M,o):
    """static part: common shaft in three brackets, return springs, brake ratchet 9 [R 168, 173]"""
    g=M['black'];o.append(cyl('pedshaft',V(.432,PF,PZ),V(-.006,PF,PZ),.0125,M['steelin'],20))
    for x in(.425,.212,.004):
        o.append(prism('pedbr',[(-.045,FL-.001),(.045,FL-.001),(.022,PZ+.012),(.012,PZ+.024),(-.012,PZ+.024),(-.022,PZ+.012)],-.004,.004,off(fr((x,PF,0),(1,0,0)),0,0,0),g,.002,1));o.append(boxo('pedft',Matrix.Translation(V(x,PF,FL+.004)),(.055,.105,.010),g,.002))
        for d in(-.038,.038): o+=hexbolt('pb',V(x+.018,PF+d,FL+.008),(0,0,1),M['steelin'],.009)
    o.append(spring('clspring',V(.428,PF-.030,.700),V(.445,PF-.110,.475),.018,.0032,15,M['steelin']));o.append(tube('clhook',[V(.396,PF-.012,.715),V(.415,PF-.02,.714),V(.428,PF-.030,.700)],.0035,M['steelin'],8));o.append(bar('clear',[V(.445,PF-.112,.474),V(.445,PF-.118,FL+.003),V(.445,PF-.150,FL+.003)],.030,.006,g,(1,0,0)))
    # ratchet that holds the brake: bracket under the dial panel, toothed sector, rod with a bent grip
    x=.004;o.append(boxo('rtbr',fr(G(x,1.085,.030),GN),(.034,.060,.030),g,.003));q=[V(x,GL(1.085)-.075,1.060),V(x,GL(1.04)-.115,.985),V(x,2.075,.885)];o.append(cyl('rtrod',q[0],q[2],.0055,M['steelin'],12));o.append(tube('rtgrip',[q[0],q[0]+D(0,-.012,.020),q[0]+D(.004,-.022,.050),q[0]+D(.018,-.024,.064)],.0075,M['black'],12))
    s=fr((x-.002,2.090,.860),(1,0,0));T=[]
    for k in range(13): a=math.radians(200+k*9);T+=[((.070+(.006 if k%2 else 0))*math.cos(a),(.070+(.006 if k%2 else 0))*math.sin(a))]
    o.append(prism('rtsector',[(0,.012),(-.012,0)]+T+[(.012,0)],-.003,.003,s,M['steelin'],.0008,1));o.append(spring('rtsp',q[1]+D(.012,0,.0),V(x+.012,2.10,.90),.006,.0012,16,M['steelin'],6,10))
def pedal(M,xs,brake=False):
    g=M['black'];o=[];top=PZ+.330
    for x in xs:
        o.append(bar('pdl',[V(x,PF,PZ),V(x,PF+.006,PZ+.16),V(x,PF-.012,top)],.034,.008,g,(0,1,0),.0015));o.append(lathe('pdhub',[(-.013,.0128),(-.013,.024),(.013,.024),(.013,.0128)],V(x,PF,PZ),D(1,0,0),g,28,32,True));o.append(lathe('pdeye',[(-.009,0),(-.009,.019),(.009,.019),(.009,0)],V(x,PF-.012,top),D(1,0,0),g,24))
    a,b=xs;o.append(lathe('pdsleeve',[(b,.0128),(b,.020),(a,.020),(a,.0128)],V(0,PF,PZ),D(1,0,0),g,24,32,True));o.append(lathe('pdroll',[(b+.004,.009),(b+.004,.0135),(a-.004,.0135),(a-.004,.009)],V(0,PF-.012,top),D(1,0,0),M['bare'],24,32,True))
    c=(a+b)/2 if not brake else a;o.append(bar('pdarm',[V(c if brake else b,PF,PZ),V(c if brake else b,PF-.055,PZ-.040)],.026,.010,g,(0,.6,-.8),.002))
    if brake: x=b;o.append(prism('pdhook',[(-.022,-.02),(.022,-.02),(.022,.050),(.004,.072),(-.022,.060)],-.004,.004,off(fr((x,PF-.012,top),(1,0,0)),0,0,0),g,.0015,1))
    return o
def lever(M,x,s):
    """steering lever [R 169]: tube bent towards the driver, ribbed grip with two collars; built leaning LEAN deg forward"""
    a=math.radians(LEAN);d=D(0,math.sin(a),math.cos(a));side=D(-s,0,0);p=V(x,LEV_F,LEV_Z);k=[p+d*.035,p+d*.17+side*0,p+d*.27+side*.012,p+d*.40+side*.034,p+d*.52+side*.046,p+d*.655+side*.052];o=[tube('lev',k,.0155,M['black'],20)]
    q=k[-1];u=(k[-1]-k[-2]).normalized();prof=[(-.142,.0156),(-.142,.0245),(-.139,.0265),(-.132,.0265),(-.129,.0232)]+[(-.1285+.1215*i/27,.0232 if i%2 else .0218) for i in range(28)]+[(-.006,.0232),(-.004,.0268),(.006,.0268),(.010,.0235),(.012,.012),(.008,0)];o.append(lathe('grip',prof,q,u,M['rubber'],32,40))
    o.append(lathe('levhub',[(-.030,.0125),(-.030,.030),(-.026,.033),(.026,.033),(.030,.030),(.030,.0125)],p,D(1,0,0),M['black'],32,32,True));o.append(lathe('levsock',[(.018,0),(.018,.024),(.060,.022),(.064,.018),(.064,0)],p,d,M['black'],24))
    o.append(bar('brakearm',[p+D(s*.042,0,0),p+D(s*.044,-.035,-.050),p+D(s*.044,-.055,-.105)],.030,.010,M['black'],(0,0,1),.002));o.append(cyl('bpin',p+D(s*.030,-.055,-.105),p+D(s*.066,-.055,-.105),.007,M['steelin'],14));o.append(boxo('clampb',Matrix.Translation(p+D(0,.028,.030)),(.040,.026,.024),M['black'],.003));o+=hexbolt('clb',p+D(s*.020,.030,.032),D(s,0,0),M['steelin'],.010)
    return o
def lever_bracket(M,o,x,s):
    g=M['black']
    for e in(-.040,.040):
        fm=off(fr((x+e,LEV_F,0),(1,0,0)));X=(fm.to_3x3()@Vector((1,0,0))).dot(D(0,1,0));P=[(-.085,FL),(.115,FL),(.075,LEV_Z+.012),(.040,LEV_Z+.045),(-.020,LEV_Z+.032),(-.034,LEV_Z)];pl=prism('levbr',[(a*X,b) for a,b in P],-.0035,.0035,fm,g,.0012,1);o.append(cut(pl,prism('c',[(a*X,b) for a,b in((-.045,FL+.030),(.070,FL+.030),(.045,LEV_Z-.045),(-.020,LEV_Z-.045))],-.02,.02,fm,None)))
    o.append(boxo('levft',Matrix.Translation(V(x,LEV_F+.015,FL+.005)),(.135,.215,.012),g,.003));o.append(cyl('levax',V(x-.052,LEV_F,LEV_Z),V(x+.052,LEV_F,LEV_Z),.0125,M['steelin'],20))
    for a in(-.052,.052):
        for b in(-.075,.105): o+=hexbolt('lfb',V(x+a,LEV_F+.015+b,FL+.010),(0,0,1),M['steelin'],.012)
    # servo spring forward and down to its floor angle [R 168 nos 13, 28]
    p0,p1=V(x-s*.0,LEV_F+.075,LEV_Z-.012),V(x+s*.045,LEV_F+.330,FL+.045);o.append(spring('servo',p0.lerp(p1,.10),p0.lerp(p1,.90),.0205,.0042,24,M['steelin'],8,14));o.append(cyl('servh',p0,p0.lerp(p1,.13),.006,M['steelin'],10));o.append(cyl('servh',p0.lerp(p1,.87),p1+(p1-p0).normalized()*.025,.006,M['steelin'],10))
    o.append(bar('servang',[V(x+s*.045,LEV_F+.335,FL+.075),V(x+s*.045,LEV_F+.335,FL+.004),V(x+s*.045,LEV_F+.390,FL+.004)],.060,.008,g,(1,0,0),.002));o.append(tube('steerrod',[V(x+s*.044,LEV_F-.055,LEV_Z-.105),V(x+s*.044,1.30,FL+.018),V(x+s*.044,1.10,FL+.016),V(x+s*.044,-.30,FL+.016)],.0085,M['steelin'],10))
def gearbox(M,o):
    """kulisa [R 148]: cast base with four lugs, waisted housing, ball cap; the lever is its own group"""
    b=boxo('kbase',Matrix.Translation(V(GX,GF-.02,FL+.014)),(.150,.300,.030),M['green_in'],.004);o.append(b);fm=fr((GX,GF,FL),(0,0,1),(0,1,0))
    o.append(lathe('khouse',[(.026,0),(.026,.074),(.040,.071),(.110,.040),(.150,.035),(.158,.046),(.176,.048),(.190,.044),(.204,.030),(.206,.017),(.200,.0165),(.200,0)],V(GX,GF,FL),D(0,0,1),M['green_in'],36,34))
    for a,b_ in((-.062,.105),(.062,.105),(-.062,-.145),(.062,-.145)): o+=hexbolt('kb',V(GX+a,GF+b_,FL+.028),(0,0,1),M['steelin'],.010)
    c=V(GX,GF-.130,FL);o.append(lathe('klock',[(.026,0),(.026,.036),(.090,.034),(.094,.028),(.108,.028),(.110,.010),(.120,.009),(.120,0)],c,D(0,0,1),M['steelin'],30));o.append(boxo('klockbr',Matrix.Translation(V(GX,GF-.075,FL+.060)),(.030,.050,.060),M['green_in'],.003))
    for k in(-1,0,1): x=GX+k*.026;o.append(cyl('gearrod',V(x,GF-.15,FL+.020),V(x,-.33,FL+.020),.0080,M['steelin'],12));o.append(boxo('fork',Matrix.Translation(V(x,GF-.200,FL+.020)),(.018,.050,.020),M['steelin'],.002))
    o.append(tube('kcable',[V(GX+.012,GF-.125,FL+.125),V(GX+.030,GF-.100,FL+.190),V(GX+.022,GF-.045,FL+.255)],.0045,M['black'],8))
def gear_lever(M):
    p=V(GX,GF,GZ);d=D(-.02,.06,1).normalized();o=[lathe('gball',[(-.024,0),(-.016,.017),(0,.0235),(.016,.017),(.024,.010),(.024,0)],p,D(0,0,1),M['steelin'],28,60)]
    k=[p,p+d*.07,p+d*.20+D(.004,0,0),p+d*.27+D(.018,.004,0),p+d*.35+D(.020,.006,0),p+d*.475+D(.020,.006,0)];o.append(bar('glev',k,.026,.011,M['black'],(0,1,0),.002,.02));q=k[-1];o.append(lathe('gknob',[(-.034,0),(-.034,.0085),(-.028,.012),(-.022,.019),(-.012,.0255),(0,.028),(.012,.0255),(.021,.0185),(.026,.0095),(.028,0)],q+D(0,0,.024),D(0,0,1),M['blackgloss'],32,60))
    o.append(tube('glatch',[k[3]+D(0,-.018,.012),k[4]+D(0,-.024,.00),k[4]+D(0,-.036,.05),k[4]+D(0,-.050,.085)],.0036,M['steelin'],8));o.append(cyl('glpin',k[3]+D(-.010,-.018,.012),k[3]+D(.010,-.018,.012),.004,M['steelin'],10));o.append(tube('gcable',[k[3]+D(-.002,-.022,.006),k[2]+D(0,-.026,0),p+d*.075+D(.016,-.030,.0)],.0040,M['black'],8))
    return o
def driver_dials(M,o,N):
    """panel 28 under the hatch: clock, two thermometers, oil manometer [R 6, photo inside/03]; on the left cover the rev counter and the speedometer"""
    c=(.228,None,1.098);p=G(.228,1.098,.085);out=(0,-.90,.44);pm=fr(p,out);w,h=.292,.128
    o.append(prism('dpanel',rrect(w,h,.006),-.0035,0,pm,M['black'],.0008,1));o.append(cover('dpbox',off(pm,0,-.040,.016),w-.016,h-.044,.037,M['black'],.008,None,False,.003)[0])
    for a in(-.125,.125): o.append(bar('dpbr',[at(pm,a,-.002,.052),at(pm,a,-.030,.066),Vector(V(*G(p[0],1.165,.001)))+(at(pm,a,0,0)-at(pm,0,0,0))],.024,.003,M['black'],(1,0,0)))
    T1=[(0,-70),(120,70)];OT=[(0,-66),(15,66)];r=.0245      # [photo inside/03] linear about an axis .35 r under the middle
    X=lambda a:-a      # viewer's right
    D_={}
    ds=[('oiltemp',-.030,T1,[(10,.09),(20,.13)],['°C'],[0,20,60,100,120]),('water',.041,T1,[(10,.09),(20,.13)],['°C'],[0,20,60,100,120]),('oil',.111,OT,[(1,.09),(5,.13)],['кг','см²'],[0,5,10,15])]
    for n,a,t,tk,u,lb in ds:
        m=off(pm,X(a),0,.026);st,nd,qx=dial_low(n,m,r,t,tk,M,lb,u);o+=st;N['needle_'+n]=(nd,qx)
        q=off(pm,X(a),0,-.040);o+=plate_text('lbl',q,.064,.030,{'oiltemp':['МАСЛО','60–90°','не выше 105°'],'water':['ВОДА','не ниже 40°','не выше 105°'],'oil':['ДАВЛ. МАСЛА','6–9 кг/см²','не ниже 2']}[n],M,.0072)
    m=off(pm,X(-.104),0,.026);st,_=dial('clock',m,.0302,[(0,0),(12,360)],[(1,.16)],M,'',[(i,str(i)) for i in(12,3,6,9)],'',(),.030,num=.0095);bpy.data.objects.remove(_[0]);bpy.data.objects.remove(_[1]);o+=st
    N['clock_h']=(needle('clock_h',m,.0133,0,M,w=.075,h=.0028),m);N['clock_m']=(needle('clock_m',m,.0209,0,M,w=.045,h=.0040),m);o+=plate_text('lbl',off(pm,X(-.104),0,-.040),.064,.030,['ЧАСЫ'],M,.0085)
    # small lamp hood over the panel
    o.append(tube('dlamp',[at(pm,.0,.004,.062),at(pm,0,.026,.076),at(pm,0,.040,.066)],.0085,M['black'],14))
    # rev counter (outer) and speedometer on a slanted plate at the upper end of the left spring cover
    q=fr((.735,1.590,1.335),(-.38,-.92,.10),(.20,0,.98));o.append(prism('rpanel',[(-.100,-.052),(.092,-.060),(.100,.040),(.072,.056),(-.090,.060),(-.100,.045)],-.003,0,q,M['white_in'],.0008,1));o.append(boxo('rpbox',off(q,0,-.024,0),(.170,.042,.090),M['white_in'],.004))
    for k,(n,a,t,tk,u,l,lb) in enumerate((('revs',-.046,[(0,-125),(2400,125)],[(100,.10),(500,.2)],'об/мин','ОБОРОТЫ',[(0,'0'),(500,'5'),(1000,'10'),(1500,'15'),(2000,'20')]),('speed',.046,[(0,-125),(60,125)],[(2,.09),(10,.2)],'км/ч','',[0,10,20,30,40,50,60]))):
        m=off(q,X(a),0,.002);st,nd=dial(n,m,.0400,t,tk,M,l,lb,u,(),.040,num=.0105);o+=st;N['needle_'+n]=(nd,m)
        if n=='speed': o.append(prism('odo',rrect(.024,.0062,.001),.0016,.0024,off(m,0,0,-.0245),M['dialwhite'],0,1));o.append(lo(text('odot','01340',off(m,0,.0024,-.0245),.0052,M['ink'],.0003),0))
def left_side(M,o,N):
    """electric panel 17, regulator 19, reducer valve 18 with manometer, starter button 21, box lids, grease gun 14, distribution cock 13, extinguisher 12, pan holder [R 6, 234]"""
    g=M['greyblue_in']
    # sponson box ahead of the false wall with two hinged lids (spare prisms) [photo inside/03]
    pts=lambda z,h=0:XF-h
    for i,(fa,fb,za,zb) in enumerate(((1.367,1.275,1.420,1.584),)):
        q=[V(pts(za,.001),fa,za),V(pts(za,.001),fb,za),V(pts(zb,.001),fb-.0,zb),V(pts(zb,.001),fa,zb)];o.append(slab('prismlid',q[::-1],-.004,g,.0015,1));c=(q[0]+q[1]+q[2]+q[3])/4+D(*WF)*.005
        for t in(.2,.8): a,b=q[0].lerp(q[1],t),q[3].lerp(q[2],t);o.append(cyl('plh',b+D(0,.03,-.004)+D(*WF)*.004,b+D(0,-.03,-.004)+D(*WF)*.004,.005,M['steelin'],10))
        o.append(tube('plg',[c+D(0,.03,-.05),c+D(0,.022,-.05)+D(*WF)*.018,c+D(0,-.022,-.05)+D(*WF)*.018,c+D(0,-.03,-.05)],.004,M['steelin'],8))
    # electric panel: box .20 x .19 x .095 on four rubber mounts, turned to the driver
    e=fr((.765,1.490,1.170),(-.72,-.66,.22));o.append(prism('epanel',rrect(.200,.190,.012),-.095,0,e,M['black'],.004,2));o.append(prism('elid',rrect(.206,.126,.010),-.004,.010,off(e,0,0,.036),M['black'],.0025,2));o.append(prism('ewin',rrect(.118,.056,.006),.0095,.0115,off(e,0,0,.060),M['dialwhite'],.0004,1))
    for i in range(5): o.append(lo(boxo('efuse',off(e,-.044+.022*i,.0125,.060),(.013,.004,.040),M['copper'],.001),.3))
    for k,(n,a,t,tk,lb,u) in enumerate((('amp',-.044,[(-20,-48),(0,-24),(20,0),(40,24),(60,48)],[(5,.11),(20,.2)],[-20,0,20,40,60],'А'),('volt',.044,[(0,-48),(30,48)],[(2,.10),(10,.2)],[0,10,20,30],'В'))):
        m=off(e,-a,.0105,-.004);st,nd=dial(n,m,.0280,t,tk,M,'',lb,u,(),.004,num=(.0050,.0058)[k],screws=False,zero=0,lq=(.52,.55)[k]);o+=st;N['needle_'+n]=(nd,m)
    for i,l in enumerate(('ЗАДН.','ЩИТОК','СИГН.','ДАЛЬН.','БЛИЖН.')):
        m=off(e,.076-.038*i,0,-.062);o+=toggle('et',m,M,1.0,i%2==0) if i!=2 else [lat('horn',[(0,0),(0,.011),(.004,.011),(.005,.008),(.009,.008),(.010,.006),(.010,0)],m,M['inkred'],20)];o.append(lo(text('etl',l,off(m,0,.0003,-.019),.0068,M['dialwhite'],.0004),0))
    for a,b in((.085,.080),(-.085,.080),(.085,-.080),(-.085,-.080)): p=at(e,a,-.095,b);o.append(cyl('rmount',p+ax(e)*.002,p-ax(e)*.022,.013,M['rubber'],18))
    o.append(bar('eframe',[at(e,.085,-.116,.095),at(e,.085,-.116,-.10)],.030,.004,g,at(e,1,0,0)-at(e,0,0,0)));o.append(bar('eframe',[at(e,-.085,-.116,.095),at(e,-.085,-.116,-.10)],.030,.004,g,at(e,1,0,0)-at(e,0,0,0)))
    for b in(.07,-.07): o.append(bar('earm',[at(e,.095,-.118,b),at(e,-.095,-.118,b),V(XF-.001,1.37,1.170+b)],.024,.004,g,(0,0,1)))
    # regulator RRA-24F above it on the wall
    r=fr((XF-.001,1.470,1.390),WF);o+=cover('rra',r,.135,.120,.070,M['black'],.008,M);o.append(prism('rrapl',rrect(.052,.034,.003),.0695,.0712,off(r,0,0,.012),M['alu'],.0003,1));o.append(lo(text('rrat','РРА-24Ф',off(r,0,.0712,.012),.0100,M['ink'],.0003),0))
    for i in range(4): o.append(cyl('rgl',at(r,-.042+.028*i,.035,-.058),at(r,-.042+.028*i,.035,-.074),.009,M['steelin'],14));o.append(tube('rwire',[at(r,-.042+.028*i,.035,-.072),at(r,-.040+.024*i,.036,-.095),at(e,.060-.03*i,-.060,.110),at(e,.060-.03*i,-.055,.092)],.0055,M['black'],8))
    # starter button KS-31 on a small bracket between regulator and rev counter
    s_=fr((.690,1.541,1.429),(-.45,-.85,-.25));o+=[lat('ks',[(-.030,0),(-.030,.026),(-.004,.027),(0,.024),(.002,.014),(.012,.013),(.014,.010),(.014,0)],s_,M['black'],28),lat('ksb',[(.013,0),(.013,.0095),(.016,.0085),(.017,0)],s_,M['inkred'],20)];o.append(bar('ksbr',[at(s_,0,-.028,0),at(s_,0,-.040,0),V(.69,1.583,1.4585),V(.69,1.630,1.4315)],.034,.004,g,at(s_,0,0,1)-at(s_,0,0,0)));o+=plate_text('kst',off(s_,0,-.002,.040),.044,.014,['СТАРТЕР'],M,.0085)
    # reducer valve with its manometer 0-250, cock handle under it
    a=fr((.800,1.315,1.225),(-.90,-.05,.28));m=off(a,0,.030,.052);st,nd=dial('air',m,.0360,[(0,-135),(250,135)],[(10,.10),(50,.2)],M,'кг/см²',[0,50,100,150,200,250],'',(),.030,num=.0085);o+=st;N['needle_air']=(nd,m)
    o+=[lat('redv',[(-.040,0),(-.040,.022),(-.018,.024),(-.014,.019),(.010,.019),(.014,.024),(.030,.024),(.032,.018),(.032,0)],off(a,0,0,-.006),M['brass'],24),cyl('redn',at(a,0,.0,.012),at(a,0,.0,.026),.012,M['brass'],6,.001),cyl('redn2',at(a,-.020,-.004,-.006),at(a,-.075,-.004,-.006),.010,M['brass'],16),cyl('redn3',at(a,.02,-.004,-.006),at(a,.050,-.004,-.006),.010,M['brass'],16),cyl('redst',at(a,0,.030,-.006),at(a,0,.052,-.006),.006,M['steelin'],12),cyl('redt',at(a,-.030,.054,-.006),at(a,.030,.054,-.006),.0065,M['black'],14)]
    o.append(bar('redbr',[at(a,.0,-.038,-.006),V(XF-.002,1.315,1.235)],.060,.005,g,(0,1,0)));o.append(tube('redp',[at(a,-.070,-.004,-.006),at(a,-.105,-.002,-.022),V(.852,1.372,1.085),V(.852,1.366,1.022),V(.862,1.400,.95),V(.862,1.445,.80),V(.834,1.462,.736)],.0055,M['copper'],10));o.append(tube('redp',[at(a,.045,-.004,-.006),at(a,.066,.006,-.012),V(wx(1.15)-.034,1.215,1.150),V(wx(1.03)-.034,1.15,1.030),V(.712,1.06,.920),V(.709,.94,.894),V(.709,.60,.893),V(.709,.10,.893),V(.709,BK+.01,.893)],.0055,M['copper'],10))
    o.append(boxo('airtee',Matrix.Translation(V(.853,1.366,1.022)),(.026,.030,.050),M['brass'],.003))      # tee on the wall: both bottles -> reducer and cock 13
    # bleed cock 16
    b=fr((.879,1.330,.960),WF);o.append(prism('bck',rrect(.070,.090,.008),-.001,.004,b,g,.001,1));o+=[lat('bckb',[(.003,0),(.003,.020),(.022,.020),(.026,.014),(.036,.013),(.036,0)],b,M['brass'],24),bar('bckh',[at(b,0,.034,.012),at(b,0,.038,0),at(b,0,.038,-.055)],.013,.006,M['steelin'],at(b,1,0,0)-at(b,0,0,0))]
    for u,v in((.025,.035),(-.025,.035),(.025,-.035),(-.025,-.035)): o+=slotscrew('bcs',at(b,u,.004,v),ax(b),M['steelin'],.005,.002,u*99)
    # grease gun 14 clipped to the rear face of the spring cover
    q=V(.820,1.583,.690);u=Vector((0,0,1));o.append(lathe('grease',[(0,0),(0,.020),(.012,.034),(.020,.0345),(.195,.0345),(.200,.037),(.212,.037),(.216,.028),(.222,.010),(.222,0)],q,u,M['green_in'],36));o.append(cyl('grod',q+u*.21,q+u*.325,.0055,M['steelin'],12));o.append(bar('gh',[q+u*.322+D(.0,0,0),q+u*.330+D(.042,-.012,.005),q+u*.300+D(.052,-.014,0)],.016,.006,M['steelin'],(0,1,0)));o.append(cyl('gnoz',q-u*.030,q+u*.003,.007,M['steelin'],12))
    for z in(.045,.165): o.append(lathe('gclip',[(z-.010,.0348),(z-.010,.0370),(z+.010,.0370),(z+.010,.0348)],q,u,M['steelin'],36,32,True));o.append(boxo('gcb',Matrix.Translation(q+u*z+D(0,.036,0)),(.030,.012,.020),M['steelin'],.001))
    # fuel / air distribution cock 13 with its fan of pipes, on a bracket at the wall
    c=fr((.800,1.480,.735),(0,0,1),(0,1,0));o+=[lat('dc',[(-.036,0),(-.036,.030),(-.010,.034),(-.004,.044),(.008,.044),(.012,.030),(.014,.012),(.030,.011),(.030,0)],c,M['brass'],30),bar('dch',[at(c,0,.028,0),at(c,.02,.032,.020),at(c,.045,.036,.046)],.018,.007,M['steelin'],at(c,-.7,0,.7)-at(c,0,0,0)),boxo('dcb',Matrix.Translation(V(.838,1.480,.703)),(.090,.060,.010),g,.002)]
    # three pipes to the rear, on the armour behind the extinguisher and under the side board; two forward to the hand pump, over the pans and along the spring cover
    DR=[(.75,-.66),(.25,-.97),(-.25,-.97),(-.80,.60),(-.30,.95)]
    for i,(dx,df) in enumerate(DR):
        p0=V(.800+.028*dx,1.480+.028*df,.717);p1=V(.800+.060*dx,1.480+.060*df,.717);o.append(cyl('dcn',p0,p1,.009,M['brass'],6,.001));k=i-3;zz=.575+.020*i
        if i<3: q=[p1.lerp(p0,.2),V(.853-.010*i,1.430-.022*i,.690),V(.8615,1.412-.022*i,zz+.030),V(.8615,1.375-.020*i,zz),V(.8615,1.26,zz),V(.8615,1.15,zz)]
        else: q=[p1.lerp(p0,.2),V(.700+.035*k,1.560+.015*k,.770+.010*k),V(.612+.010*k,1.584+.004*k,.800+.018*k),V(.577,1.624+.006*k,.788+.020*k),V(.580,1.70,.745+.020*k),V(.582,1.80,.690+.020*k),V(.580,1.98,.662+.020*k),V(.50,2.19-.03*k,.640+.015*k),V(.33,2.212-.030*k,.672+.020*k),V(.243,2.218-.034*k,.668+.026*k)]
        o.append(tube('dcp',q,.0060,M['copper'],10))
    # extinguisher 12, leaning in a cradle at the wall
    d=D(.03,-.16,.95).normalized();q=V(.795,1.330,.470);o.append(lathe('exting',[(0,0),(.004,.040),(.014,.0505),(.030,.0525),(.250,.0525),(.268,.048),(.285,.032),(.292,.022),(.312,.021),(.314,.028),(.334,.028),(.338,.020),(.352,.016),(.354,0)],q,d,M['inkred'],40,34));o.append(bar('exh',[q+d*.35,q+d*.362+D(0,.03,0),q+d*.345+D(0,.060,0)],.020,.005,M['black'],(1,0,0)));o.append(cyl('exn',q+d*.325,q+d*.325+D(-.060,.02,0),.008,M['black'],12))
    for t in(.07,.20): o.append(lathe('exs',[(t-.012,.0526),(t-.012,.0555),(t+.012,.0555),(t+.012,.0526)],q,d,g,40,32,True));o.append(boxo('exb',Matrix.Translation(q+d*t+D(.066,0,0)),(.030,.030,.024),g,.002))
    o.append(boxo('exfoot',Matrix.Translation(q-d*.004+D(.022,0,-.004)),(.110,.090,.006),g,.0015))
    # five pans on the floor at the driver's left
    rack5(M,o,(.622,1.205,FL+.195),5,(0,.985,-.17),(-.45,.15,.88));o.append(bar('rk5',[V(.622,1.26,FL+.095),V(.622,1.26,FL+.004)],.10,.005,g,(1,0,0)));o.append(bar('rk5',[V(.622,1.53,FL+.055),V(.622,1.53,FL+.004)],.10,.005,g,(1,0,0)))
def standing(M,o,places,g):
    """floor cup, saddle on the wall and a quick clamp round the neck for each standing round [R 33 no 3]"""
    for x,f,z in places:
        s=1 if x>0 else -1;p=V(x,f,z);u=Vector((0,0,1));o.append(lathe('cup',[(-.003,0),(-.003,.066),(.030,.066),(.031,.0645),(.031,.0605),(.0012,.0580),(.0002,0)],p,u,g,36))
        for q in ringpts(p+u*.0,u,.075,3,.4): o+=hexbolt('cupb',q,(0,0,1),M['steelin'],.008,False);o.append(boxo('cupe',Matrix.Translation((q+p)/2+(q-p)*.44-u*.0012),(.024,.024,.005),g,.001))
        for zz,rr in((.300,.0520),(.665,.0462)):
            b=p+u*zz;o.append(lathe('qclamp',[(-.013,rr),(-.013,rr+.0028),(.013,rr+.0028),(.013,rr)],b,u,M['steelin'],40,32,True));w=V(s*(wx(z+zz,f)),f,z+zz);d=(w-b).length;o.append(boxo('qarm',Matrix.Translation(b.lerp(w,(rr+d)/2/d)),(d-rr+.004,.034,.022),g,.002))
            e=b+D(-s*(rr+.006),.012,0);o.append(boxo('qlatch',Matrix.Translation(e),(.014,.034,.018),M['steelin'],.002));o.append(tube('qloop',[e+D(-s*.006,.012,0),e+D(-s*.014,-.012,.004),e+D(-s*.006,-.032,0)],.0028,M['steelin'],8))
STAND=[(-.795,1.470,FL+.030),(-.795,1.340,FL+.030),(-.662,-.090,FL+.030),(-.662,-.212,FL+.030),(.655,-.120,FL+.030)]
def gren_frame(): z=1.265;return fr((wx(z)-.0005,.020,z),(WN[0],0,WN[2]))
def gren_places():
    m=gren_frame();return [m@Matrix.Translation((-.148+.074*i,.039,-.196+.104*j+.004)) for j in range(4) for i in range(5)]
def grenade(M):
    """F-1 hand grenade, stowed without its fuze (transport plug), at the origin, axis Z"""
    P=[(0,.010),(.003,.0165),(.010,.0225),(.020,.0265),(.032,.0275),(.045,.0265),(.056,.0225),(.064,.0165),(.068,.0125),(.070,.0125)];n=48;rows=[]
    for z in np.linspace(0,.070,31):
        r=float(np.interp(z,[a for a,_ in P],[b for _,b in P]));g=.0022 if any(abs(z-q)<.0016 for q in(.012,.0245,.037,.0495)) else 0;rows.append((z,[r-(.0022 if (k%6 in(0,)) and .004<z<.062 else g) for k in range(n)]))
    bm=bmesh.new();V_=[[bm.verts.new((r*math.cos(2*math.pi*k/n),r*math.sin(2*math.pi*k/n),z)) for k,r in enumerate(R_)] for z,R_ in rows]
    for a,b in zip(V_,V_[1:]):
        for k in range(n): bm.faces.new((a[k],a[(k+1)%n],b[(k+1)%n],b[k]))
    bm.faces.new(V_[0]);bm.faces.new(V_[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj('f1',bm,M['green_in'],40);Z=Vector((0,0,1));return [o,lathe('f1n',[(.069,0),(.069,.0105),(.076,.0105),(.076,0)],Vector((0,0,0)),Z,M['green_in'],24),lathe('f1p',[(.0755,0),(.0755,.0125),(.0790,.0125),(.0800,.0110),(.0800,0)],Vector((0,0,0)),Z,M['bare'],6,20)]
def pouches(M,o):
    """twenty nests for F-1 grenades on the left side board by the gunner, bag with signal rockets beside them [R p 36; places E]"""
    g=M['greyblue_in'];m=gren_frame();w=.386;o.append(prism('gnback',rrect(w,.440,.006),0,.003,off(m,0,0,.010),g,.0008,1))
    for j in range(4):
        z=-.196+.104*j;o.append(prism('gnshelf',rrect(w,.075,.004),-.0015,.0015,frame(at(m,0,.0395,z+.0015),m.to_3x3()@Vector((0,0,1)),ax(m)),g,.0005,1));o.append(bar('gnrim',[at(m,-w/2,.074,z+.018),at(m,w/2,.074,z+.018)],.036,.0022,g,m.to_3x3()@Vector((0,0,1)),.0005));o.append(strap('gnstrap',[at(m,-w/2+.004,.004,z+.058),at(m,-w/2+.012,.070,z+.058),at(m,0,.0725,z+.060),at(m,w/2-.012,.070,z+.058),at(m,w/2-.004,.004,z+.058)],.018,.0022,M,m.to_3x3()@Vector((0,0,1)))[0])
        for i in range(6): o.append(bar('gndiv',[at(m,-.185+.074*i,.002,z+.020),at(m,-.185+.074*i,.073,z+.020)],.036,.0015,g,m.to_3x3()@Vector((0,0,1)),.0004))
    for a in(1,-1):
        for b in(-.17,.19): o+=hexbolt('gnb',at(m,a*.176,.003,b),ax(m),M['steelin'],.008)
    z=1.18;k=fr((wx(z)-.0005,-.262,z),(WN[0],0,WN[2]));b=boxo('rocketbag',off(k,0,.042,0),(.150,.082,.230),M['canvas'],.026,4);grid(b,.022);wobble(b,.006,9,5);sm(b,50);o.append(b);f=boxo('rocketflap',off(k,0,.050,.062),(.158,.090,.120),M['canvas'],.020,3);grid(f,.022);wobble(f,.004,10,8);sm(f,50);o.append(f);o+=strap('rocketstr',[at(k,0,.092,.118),at(k,0,.0985,.070),at(k,0,.0985,.010),at(k,0,.088,-.040)],.022,.0024,M,m.to_3x3()@Vector((1,0,0)),(at(k,0,.0995,.020),ax(k),(0,0,1)))
    o.append(prism('rocketh',rrect(.120,.030,.004),0,.004,off(k,0,0,.135),M['steelin'],.001,1))
def right(M,o):
    """six pans in a column on the right cover, standing rounds with cups and quick clamps, mass switch VB-404, emergency light panel, TPU no 3 [R 6, 33, 233, 236]"""
    g=M['greyblue_in'];cx,cf=-.742,1.700
    # column of six pans let into the rear of the right cover: a hexagonal sheet case open to the rear-left
    P=[(cx+.103,1.618),(cx+.103,1.745),(cx+.050,1.795),(cx-.050,1.795),(cx-.103,1.745),(cx-.103,1.618)];z0,z1=.680,1.112;fm=fr((0,0,0),(0,0,1),(0,1,0));e=(fm.to_3x3()@Vector((1,0,0))).dot(D(1,0,0));Q=[(a*e,b) for a,b in P]
    for i in range(7): z=z0+.068*i+(.0 if i else 0);o.append(prism('colshelf',[(a*e,b) for a,b in((cx+.100,1.600),(cx+.100,1.760),(cx-.100,1.760),(cx-.100,1.600),(cx-.062,1.572),(cx+.062,1.572))],z-.0010,z+.0010,fm,g,0,1))
    for s in(1,-1): o.append(slab('colside',[V(cx+s*.102,1.560,z0-.002),V(cx+s*.102,1.640,z0-.002),V(cx+s*.102,1.640,z1),V(cx+s*.102,1.560,z1)][::s],.0022,g,.0006,1))
    for i in range(6): o.append(bar('colspr',[V(cx+.098,1.605,z0+.034+.068*i),V(cx+.090,1.640,z0+.034+.068*i),V(cx+.094,1.70,z0+.034+.068*i)],.016,.0012,M['steelin'],(0,0,1),0))
    o.append(strap('colstrap',[V(cx+.104,1.575,z1-.05),V(cx+.02,1.548,z1-.10),V(cx-.03,1.546,.90),V(cx+.01,1.548,.76),V(cx+.104,1.575,z0+.02)],.022,.0026,M,(1,0,.5))[0])
    standing(M,o,STAND,g)
    # mass switch: black cylinder on a welded bracket low on the right shaft of the front wheel, oval flange, push rod with a red knob
    a=fr((-.752,1.512,.585),(.35,-.92,.15));o+=[lat('vb',[(-.135,0),(-.135,.034),(-.130,.037),(-.012,.037),(-.010,.041),(0,.041),(0,.012),(.020,.012),(.022,.006),(.040,.006),(.040,0)],a,M['black'],36),prism('vbfl',[(.052*math.cos(t),.034*math.sin(t)*(1.25)) for t in np.linspace(0,2*math.pi,28,endpoint=False)],-.004,.004,a,M['black'],.001,1),lat('vbk',[(.036,0),(.036,.016),(.040,.021),(.047,.021),(.051,.016),(.052,0)],a,M['red'],28),bar('vbt',[at(a,0,.004,.030),at(a,0,.022,.038),at(a,0,.030,.052)],.020,.004,M['steelin'],at(a,1,0,0)-at(a,0,0,0))]
    for t in(0,180): u=math.radians(t);o+=hexbolt('vbb',at(a,.044*math.cos(u),.004,0),ax(a),M['steelin'],.007)
    o.append(bar('vbbr',[at(a,0,-.006,-.040),at(a,0,-.010,-.075),V(-.752,1.606,.500),V(-.752,1.624,.500)],.090,.006,g,at(a,1,0,0)-at(a,0,0,0)));o.append(tube('vbc',[at(a,0,-.132,0),at(a,0,-.165,-.01),V(-.690,1.60,.54),V(-.600,1.58,FL+.022),V(-.57,1.40,FL+.022),V(-.60,1.15,FL+.02)],.010,M['rubber'],10))
    # emergency light panel at the top of the right shaft of the second wheel
    z=1.475;t=(z-WZ)/(RZ-WZ);f=1.120-.035+.125*t-.04;w=(-WN[0],0,WN[2]);b=fr((-(wx(z)-.018),1.085,z),w);o.append(prism('emp',rrect(.170,.205,.008),-.001,.005,b,M['black'],.001,1));o+=lamp('empl',off(b,-.006,.005,.030),M,.052);o+=[lat('soc',[(.004,0),(.004,.024),(.016,.024),(.018,.020),(.018,0)],off(b,.056,0,-.066),M['blackgloss'],24)]+toggle('emt',off(b,.004,.005,-.066),M)+cover('emj',off(b,-.050,.004,-.066),.052,.038,.016,M['black'],.004,M)
    for u,v in((.074,.09),(-.074,.09),(-.074,-.092)): o+=hexbolt('emb',at(b,u,.005,v),ax(b),M['steelin'],.007)
    o.append(tube('emw',[at(b,-.076,.012,-.066),at(b,-.10,.010,-.075),V(-(wx(1.32)-.010),.98,1.33),V(-(wx(1.0)-.024),.90,1.0),V(-(XW-.012),.86,.866),V(-(XW-.012),BK+.01,.866)],.0050,M['black'],8))
    # TPU no 3 on the front plate a little to the right of the driver
    c=fr(G(-.190,1.330,.0),GN,GU);o+=[lat('tpr',[(0,0),(0,.010),(.012,.010),(.012,0)],off(c,u,0,v),M['rubber'],14) for u in(.045,-.045) for v in(.03,-.03)];o.append(prism('tpu3',rrect(.130,.092,.010),.011,.064,c,M['black'],.004,2));o+=cover('tpp',off(c,.012,.064,0),.066,.060,.006,M['black'],.004,M)
    o.append(lat('tpb',[(.0,0),(.0,.012),(.006,.011),(.007,0)],off(c,-.040,.064,.018),M['inkred'],20));o.append(lo(text('tpt','ТПУ-3',off(c,.012,.0703,.010),.013,M['dialwhite'],.0004),0));o.append(lo(text('tpt','№ 3',off(c,.012,.0703,-.012),.011,M['dialwhite'],.0004),0))
    for u in(-.02,.01): o.append(cyl('tpg',at(c,.064,.036,u),at(c,.080,.036,u),.009,M['steelin'],14))
    o.append(tube('tpw',[at(c,.078,.036,.01),V(-.085,GL(1.36)-.035,1.36),V(-.060,GL(1.30)-.012,1.30),V(-.058,GL(1.18)-.010,1.18),V(.05,GL(1.150)-.010,1.150),V(.40,GL(1.150)-.010,1.150),V(.585,GL(1.20)-.012,1.20),V(.592,1.80,1.31),V(.60,1.607,1.36),V(.70,1.585,1.40)],.0045,M['steelin'],8));o.append(tube('tpw',[at(c,.078,.036,-.02),V(-.072,GL(1.31)-.022,1.31),V(-.072,GL(1.17)-.010,1.165),V(-.45,GL(1.12)-.010,1.120),V(-.585,2.02,1.12),V(-.592,1.64,1.20),V(-.64,1.605,1.24)],.0045,M['steelin'],8))
def floor(M,o):
    g=M['greyblue_in']      # the escape hatch in the floor is hull's (hull_shell lid_floor)
    # rubber mats under the driver's feet and in front of the tool box
    for x0,x1,f0,f1 in((.445,.045,1.64,2.02),):
        if f1-f0<.1: continue
        fm=fr(((x0+x1)/2,(f0+f1)/2,FL),(0,0,1),(0,1,0));w,d=abs(x0-x1),f1-f0;o.append(prism('footmat',rrect(w,d,.012),-.0005,.005,fm,M['rubber'],.001,1));o.append(lo(multi('fmr',[([(-w/2+.012,-d/2+.012+.014*j),(w/2-.012,-d/2+.012+.014*j),(w/2-.012,-d/2+.018+.014*j),(-w/2+.012,-d/2+.018+.014*j)],.0048,.0085) for j in range(int((d-.02)/.014))],fm,M['rubber']),.4))
    # tool box between the seats, hand throttle quadrant
    o.append(boxo('toolbox',Matrix.Translation(V(-.128,1.315,FL+.128)),(.200,.300,.166),g,.005));o.append(boxo('toollid',Matrix.Translation(V(-.128,1.315,FL+.214)),(.208,.308,.014),M['black'],.003))
    for x_ in(-.208,-.048):
        for f_ in(1.185,1.445): o.append(boxo('tlfoot',Matrix.Translation(V(x_,f_,FL+.023)),(.030,.030,.048),g,.002))      # on feet: the control rods run under it
    for f_ in(1.235,1.395): o.append(cyl('tlh',V(-.026,f_-.03,FL+.205),V(-.026,f_+.03,FL+.205),.005,M['steelin'],10))
    q=fr((.010,1.605,FL+.052),(1,0,0));T=[(.105*math.cos(t),.105*math.sin(t)) for t in np.linspace(math.radians(35),math.radians(150),40)];T=[(a*(1.045 if i%2 else 1),b*(1.045 if i%2 else 1)) for i,(a,b) in enumerate(T)];o.append(prism('fquad',T+[(.085*math.cos(t),.085*math.sin(t)) for t in np.linspace(math.radians(150),math.radians(35),20)],-.003,.003,q,M['steelin'],.0006,1));o.append(prism('fqplate',[(-.05,-.053),(.05,-.053),(.075,.050),(.060,.062),(-.080,.050),(-.072,.040)],-.0025,.0025,q,g,.001,1));o.append(boxo('fqft',Matrix.Translation(V(.010,1.605,FL+.004)),(.05,.14,.009),g,.002))
    # VKU-27: welded floor bracket, square flange with rubber, lower cup [R 232]; upper cup and pipe turn with the turret
    zf=S_VKU;o.append(boxo('vkupole',Matrix.Translation(V(0,.535,(FL+zf-.006)/2)),(.105,.040,zf-FL-.004),M['grey_in'],.004));o.append(boxo('vkufl',Matrix.Translation(V(0,TF,zf-.0045)),(.200,.200,.007),M['grey_in'],.0015));o.append(boxo('vkufl2',Matrix.Translation(V(0,TF,zf+.0035)),(.176,.176,.008),M['grey_in'],.0015))
    for a,b in((1,1),(1,-1),(-1,-1),(-1,1)): o+=hexbolt('vkub',V(a*.075,TF+b*.075,zf+.0075),(0,0,1),M['steelin'],.009)
    o.append(lathe('vkucup',[(.0070,0),(.0070,.074),(.010,.0755),(.046,.0755),(.050,.072),(.050,0)],V(0,TF,zf),D(0,0,1),M['grey_in'],48));o.append(tube('vkuw',[V(.030,.535,zf-.10),V(.075,.545,zf-.13),V(.066,.535,.70),V(.066,.535,.50)],.010,M['black'],10));o.append(bar('vkucl',[V(.056,.512,.74),V(.082,.512,.74),V(.082,.558,.74),V(.056,.558,.74)],.030,.003,M['steelin'],(0,0,1)))
S_VKU=.948      # upper face of the VKU platform [R 5]
def mg(M):
    """hull DT in its ball: gun and ball swing together about MG; +-6 deg side, +16 / -6 deg height [R p17]"""
    c=V(*MG)+D(0,0,MGB);o=[];m=frame(c+D(0,-.112,0),D(0,-1,0));o+=dt(m,M,0,True);o.append(lat('mgsleeve',[(-.030,0),(-.030,.030),(-.012,.030),(-.010,.026),(.004,.026),(.004,0)],m,M['gunsteel'],32))
    # telescope PPU-8T: rear tube in a ring on the receiver, leather... rubber eyecup [R 64]
    q=off(m,-.0,0,.0);t=off(m,-.052,0,.0215);o+=[lat('ppu',[(-.09,0),(-.09,.015),(.010,.015),(.012,.0195),(.150,.0195),(.152,.023),(.176,.023),(.178,.019),(.178,0)],t,M['black'],32),lat('ppue',[(.174,.024),(.180,.027),(.205,.031),(.212,.029),(.206,.024),(.182,.017)],t,M['rubber'],32)]
    for h in(.040,.120): o.append(lat('ppur',[(h-.008,.0197),(h-.008,.0245),(h+.008,.0245),(h+.008,.0197)],t,M['gunsteel'],28));o.append(bar('ppub',[at(t,.014,h,-.0170),at(m,-.0175,h,-.006)],.014,.006,M['gunsteel'],ax(m)));o.append(prism('ppuw',[(0,0),(.020,.006),(.026,.016),(.016,.020),(-.002,.010)],h-.002,h+.002,off(t,-.046,0,-.010),M['steelin'],.0006,1))
    return o
def mg_mount(M,o):
    """oval clamp plate on the inner face of the glacis round the ball seat, ten bolts, lock lever no 30 [R 6]; the ball and its armour are hull's"""
    x,f,z=MG;sz=S.HULL_ROOF_Z-.0;m=frame(V(*G(x,z-.012,.0025)),D(*GN),D(*GU));out=[(.186*math.cos(t),.256*math.sin(t)) for t in np.linspace(0,2*math.pi,72,endpoint=False)];inn=[(.142*math.cos(t),.212*math.sin(t)) for t in np.linspace(0,2*math.pi,72,endpoint=False)];g=M['greyblue_in']
    pl=prism('mgplate',out,-.0005,.0085,m,g,.002,2);cut(pl,prism('c',inn,-.05,.05,m,None));o.append(pl)
    skirt=prism('mgskirt',[(a*1.018,b*1.013) for a,b in inn],-.030,.002,m,g,0,1);cut(skirt,prism('c',[(a*.985,b*.990) for a,b in inn],-.08,.05,m,None));o.append(skirt)      # short sleeve: closes the view into the glacis' cut edge
    for i in range(10):
        t=2*math.pi*(i+.5)/10;q=at(m,.164*math.cos(t),.0085,.234*math.sin(t))
        if q.x>-.652: o+=hexbolt('mgb',q,ax(m),M['steelin'],.010)      # the others sit behind the spring cover
    t=math.radians(-20);p=at(m,.142*math.cos(t),.0085,.212*math.sin(t));d=(p-m.translation-ax(m)*.0085).normalized();n=ax(m);o.append(boxo('mgclamp',frame(p+d*.022+n*.012,n,d),(.044,.028,.040),g,.004));o.append(cyl('mgscrew',p+d*.022+n*.024,p+d*.022+n*.046,.009,M['steelin'],16));o.append(bar('mglock',[p+d*.022+n*.040,p+d*.050+n*.046,p+d*.105+n*.050],.016,.008,M['steelin'],n.cross(d),.002))
def lever_fuel(M):
    q=V(.010+.010,1.605,FL+.052);d=D(.02,-.30,.95).normalized();k=D(0,0,0);o=[bar('lf',[q,q+d*.112,q+d*.215],.022,.007,M['steelin'],(0,1,0),.0015),lathe('lfk',[(-.016,0),(-.016,.007),(-.008,.017),(0,.0205),(.008,.018),(.015,.010),(.017,0)],q+d*.222+k,d,M['blackgloss'],26,60),lathe('lfh',[(-.010,0),(-.010,.017),(.010,.017),(.010,0)],q,D(1,0,0),M['steelin'],22)];o.append(tube('lfl',[q+k+d*.15+D(0,-.012,0),q+k+d*.19+D(0,-.028,0),q+k+d*.215+D(0,-.036,0)],.0032,M['steelin'],8));return o
def gas(M):
    x,f,z=GAS;p=V(x,f,z+.02);t=V(x,f-.035,z+.245);o=[bar('gasst',[p,p+D(0,.012,.10),t+D(0,.012,-.02)],.018,.008,M['steelin'],(1,0,0),.0015),lathe('gashub',[(-.022,.0085),(-.022,.017),(.022,.017),(.022,.0085)],p,D(1,0,0),M['steelin'],22,32,True)];d=D(0,-.86,.50).normalized();o.append(lathe('gaspad',[(-.020,0),(-.018,.018),(-.008,.032),(.004,.0365),(.014,.033),(.022,.022),(.026,.010),(.026,0)],t,d,M['black'],36,50));return o
def gas_static(M,o):
    x,f,z=GAS;o.append(cyl('gasax',V(x+.036,f,z+.02),V(x-.036,f,z+.02),.008,M['steelin'],14))
    for s in(1,-1): o.append(boxo('gasbr',Matrix.Translation(V(x+s*.031,f,FL+.022)),(.006,.036,.050),M['greyblue_in'],.0015))
    o.append(boxo('gasft',Matrix.Translation(V(x,f,FL+.003)),(.11,.07,.008),M['greyblue_in'],.0015));o.append(tube('gasrod',[V(x,f-.018,z+.055),V(x-.020,1.80,.475),V(x-.045,1.60,FL+.028),V(x-.045,1.10,FL+.018),V(x-.045,BK+.01,FL+.018)],.0055,M['steelin'],10))
PIVOTS=dict(lever_l=((LX[0],LEV_F,LEV_Z),(-1,0,0)),lever_r=((LX[1],LEV_F,LEV_Z),(-1,0,0)),gear_lever=((GX,GF,GZ),(-1,0,0)),pedal_gas=((GAS[0],GAS[1],GAS[2]+.02),(1,0,0)),pedal_clutch=((CLX[0],PF,PZ),(1,0,0)),pedal_brake=((BRX[0],PF,PZ),(1,0,0)),lever_fuel=((.020,1.605,FL+.052),(1,0,0)),mg_bow=(MG,(-1,0,0)),mag_bow=(MG,(-1,0,0)))
PIVOTS_SIDE=dict(gear_lever=((GX,GF,GZ),(0,1,0)),mg_bow=(MG,(0,0,1)),mag_bow=(MG,(0,0,1)))      # second axis (gate of the gear lever, training of the bow gun)
FRAMES={g:'hull' for g in('front_in','lever_l','lever_r','gear_lever','pedal_gas','pedal_clutch','pedal_brake','lever_fuel','mg_bow','mag_bow','pans_hull','round_hull_ap','round_hull_he','grenades','clock_h','clock_m')+tuple('needle_'+n for n in('speed','revs','oil','water','oiltemp','amp','volt','air'))}
# every one of the 35 closed cells and 5 standing rounds of the hull: (kind, base centre, axis)
def cells():
    C=[]
    for i,(fa,fb) in enumerate(((1.092,.822),(.803,.560),(.508,.262),(.246,-.004),(-.028,-.290))):
        xa=XW-.060 if i<4 else .480
        for r in range(3):
            for k in(-1,1): C.append((f'floor{i+1}',(xa,(fa+fb)/2+k*.059,FL+.036+.062+.114*r),(-1,0,0)))
    C+=[('side',(-.562+dx,.045,z),(0,1,0)) for dx,z in((-.105,FL+.100),(0,FL+.100),(.105,FL+.100),(-.052,FL+.215),(.052,FL+.215))]
    return C+[('stand',p,(0,0,1)) for p in STAND]
def layout():
    P=[]
    for (p,a) in pan_places(): n=D(*a).normalized();q=Vector((0,0,1)).rotation_difference(n).to_matrix().to_4x4();P.append(Matrix.Translation(V(*p))@q)
    return dict(pans_hull=P,round_hull_ap=[rmat(p,(0,0,1),r) for p,r in zip(STAND[:2]+STAND[4:],(200,170,20))],round_hull_he=[rmat(p,(0,0,1),r) for p,r in zip(STAND[2:4],(150,210))],grenades=gren_places())
@fast
def build(M):
    o=[];N={};GR={}
    for f in(floor,side_walls,bulkhead,nose,ammo_boxes,pedals,gearbox,lambda M,o:seat(M,SEAT_D,o),lambda M,o:seat(M,SEAT_M,o),lambda M,o:driver_dials(M,o,N),lambda M,o:left_side(M,o,N),right,gas_static,pouches): f(M,o);park()
    for x,s in zip(LX,(1,-1)): lever_bracket(M,o,x,s)
    mg_mount(M,o)
    GR.update(front_in=[q for q in o if q],lever_l=lever(M,LX[0],1),lever_r=lever(M,LX[1],-1),gear_lever=gear_lever(M),pedal_gas=gas(M),pedal_clutch=pedal(M,CLX),pedal_brake=pedal(M,BRX,True),lever_fuel=lever_fuel(M),mg_bow=mg(M),pans_hull=pan(M),grenades=grenade(M),round_hull_ap=rounds(M,'ap'),round_hull_he=rounds(M,'he'))
    c=V(*MG)+D(0,0,MGB);GR['mag_bow']=move(pan(M),Matrix.Translation(c+D(0,-.217,.049)))
    for k,(nd,m) in N.items(): GR[k]=nd;v=ax(m);t=m.translation;PIVOTS[k]=((t.x,-t.y,t.z),(-v.x,v.y,-v.z))      # + = clockwise for the reader
    return GR
