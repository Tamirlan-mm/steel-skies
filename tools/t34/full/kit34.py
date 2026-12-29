"""What a T-34-85 carried outside in the field and No. 340 no longer has: two tow ropes, ice cleats under straps, two spades, the saw,
a flat box and two shackles.  Places: manual of 1944/45, fig. 30 (stowage of tools and spares), and the empty clips, pegs and loops of No. 340 itself."""
from hull_shell import *
from hull_fit import at,EDGE,ZF,sP,sM,flat,rod,nut,box_at,skin,hexnut
from in_common import fast,park
R_=.0145                                                     # tow rope, 29 mm
top=lambda sx,F,x:ZF+(EDGE[sx](F)-ZF)*max(0,min(1,(abs(x)-1.27)/.23))      # the shelf as it sags
nz_=lambda k:noise.noise(Vector((k,1.7,.3)))
def rope(M,x,x_eye,seed):
    """from the eye at the bow along the right shelf, over the parts box, its other eye behind the drum"""
    w=M['steelin'];b=M['bare'];r=R_;O=[];L=[]
    def P(F,dx=0,dz=0): return V(-(x+dx),F,top(-1,F,x)+r+.0015+dz)
    way=[]
    for F in np.arange(1.62,-.55,-.09):
        k=float(np.clip((1.62-F)/.30,0,1));way.append(P(F,(x_eye-x)*(1-k)+.0035*nz_(F*3+seed),.0025*abs(nz_(F*2.3+seed*3))))
    lid=1.2935;sit=lid-top(-1,-1.2,x)
    for F,q in((-.60,.05),(-.70,.24),(-.80,.55),(-.89,.86),(-.96,1.0),(-1.04,1.02),(-1.12,1.0),(-1.20,1.0)): way.append(P(F,0,sit*q))
    for F in np.arange(-1.32,-1.95,-.10): way.append(P(F,.003*nz_(F*3+seed),sit))
    way+=[P(-2.02,0,sit*.97),P(-2.09,0,sit*.62),P(-2.16,0,sit*.22),P(-2.24,0,.001)]
    O+=cable('tow_rope',way,r,w,6,.155,.0075)
    for F0,sgn,xx,seq in((1.62,1,x_eye,0),(-2.24,-1,x,1)):        # both ends: rope laid round a thimble, tucked back and served with wire
        c=lambda a,h,dz=0:V(-(xx+a),F0+sgn*h,top(-1,F0+sgn*h,xx)+r+.0015+dz)
        ring=[(0,-.02),(-.004,.05),(-.017,.105),(-.031,.16),(-.034,.205),(-.022,.243),(0,.256),(.022,.243),(.034,.205),(.031,.16),(.019,.105),(.012,.05),(.0145,-.02),(.0165,-.10)]
        O+=cable('tow_eye',[c(a,h,.0) for a,h in ring],r*.93,w,6,.150,.0075)
        O.append(flat('thimble',[c(a,h) for a,h in((-.004,.125),(-.0155,.165),(-.0185,.205),(-.011,.229),(0,.238),(.011,.229),(.0185,.205),(.0155,.165),(.004,.125))],.027,.0035,Z_,b,.004))
        for h0,h1 in((-.055,-.020),(.035,.075)):
            q=lambda t:c(.007 if h0<0 else .004,h0+(h1-h0)*t);n=int((h1-h0)/.0042);ax=(q(1)-q(0)).normalized();u=ax.cross(Z_).normalized();O.append(tube('serving',[q(t)+(u*math.cos(2*math.pi*t*n)*(r*1.62)+Z_*(max(-r*.98,math.sin(2*math.pi*t*n)*r*1.12))) for t in np.linspace(0,1,n*12+1)],.0021,b,5,.004,smooth=False))
    return O
def shackle(M,o,ahead,up,w=.062,l=.135,r=.0145,seed=0):
    """forged U with two eyes and a screwed pin; o = the pin's middle"""
    c=M['trackmetal'];a=Vector(ahead).normalized();z=Vector(up).normalized();s=a.cross(z);o=Vector(o);O=[]
    U=[o+s*sd*(w/2+.004)+a*d for sd,d in((1,.004),)]+[o+s*(w/2+.007)+a*l*.45]+[o+s*(w/2+.007)*math.cos(t)+a*(l-w/2-.007+math.sin(t)*(w/2+.007)) for t in np.linspace(.12,math.pi-.12,13)]+[o-s*(w/2+.007)+a*l*.45,o-s*(w/2+.004)+a*.004]
    O.append(tube('shackle',U,r,c,18,.008))
    for q in(1,-1): O.append(lathe('shackle_eye',[(-.0125,0),(-.0125,.0205),(-.0095,.0245),(.0095,.0245),(.0125,.0205),(.0125,0)],o+s*q*(w/2+.004),s,c,28,40))
    O.append(rod('shackle_pin',o-s*(w/2+.030),o+s*(w/2+.034),.0125,M['bare'],20));O.append(hexnut('shackle_nut',o+s*(w/2+.0165),s,M['greenworn'],.036,.014,.001,seed));O.append(lathe('shackle_head',[(0,0),(0,.019),(.010,.019),(.012,.016),(.012,0)],o-s*(w/2+.0165),-s,M['greenworn'],24,40));return O
def cleat(M,x,F,z,seed,l=.395):
    """an ice cleat: foot with two bolt holes' lugs, a fin across, corners cut"""
    t=M['rust'] if seed%3==0 else M['trackmetal'];A=mat4(V(-x,F,z),F_,X_*-1,Z_);A=A@Matrix.Rotation(math.radians(1.6*nz_(seed*1.9)),4,'Z');h=l/2;O=[]
    fin=prism('cleat',[(-h,0),(h,0),(h,.012),(h-.030,.0335),(-h+.030,.0335),(-h,.012)],-.0050,.0050,A,t,.0016);O.append(fin)
    O.append(prism('cleat_foot',[(-h+.015,-.0175),(h-.015,-.0175),(h-.004,-.008),(h-.004,.008),(h-.015,.0175),(-h+.015,.0175),(-h+.004,.008),(-h+.004,-.008)],0,.0065,mat4(A@Vector((0,0,0)),A.to_3x3()@Vector((1,0,0)),A.to_3x3()@Vector((0,0,1)),A.to_3x3()@Vector((0,-1,0))),t,.0012))
    for q in(-.115,.115):
        O.append(lathe('cleat_bolt',[(.0055,0),(.0055,.0125),(.0145,.0125),(.0155,.0110),(.0155,0)],A@Vector((q,.0125,0)),Z_,M['rust'],6,20))
    return O
def cleats(M):
    O=[];n=0
    for g,F in enumerate((-.290,.190,.765)):
        for j,x in enumerate((1.4345,1.4725)):
            for k in(0,1): n+=1;O+=cleat(M,x+.0015*nz_(n*2.2),F+.012*nz_(n*3.1),top(-1,F,x)+.0012+k*.0345,n)
    return O
def straps(M):
    """steel bands from the loops of the side plate over ropes and cleats to the shelf's edge, drawn tight by a wing nut there"""
    g=M['greenworn'];O=[]
    for i,(F,s) in enumerate(((-.425,.500),(-.152,.522),(.045,.524),(.338,.526),(.617,.525),(.913,.517))):
        z=lambda x:top(-1,F,x);a=sP(-1,F,s-.055,.013);hi=.0725
        P=[a+Vector((.004,0,-.018)),a+Vector((-.006,0,.004)),V(-1.292,F,z(1.29)+.052),V(-1.335,F,z(1.33)+.0345),V(-1.385,F,z(1.38)+.0365),V(-1.408,F,z(1.41)+.058),V(-1.422,F,z(1.42)+hi),V(-1.486,F,z(1.486)+hi),V(-1.4965,F,z(1.4965)+hi-.012),V(-1.5005,F,z(1.5)+.018),V(-1.5015,F,z(1.5)-.020)]
        O.append(flat('band',P,.026,.0022,F_,g,.010));e=V(-1.4975,F,z(1.4975)-.006);O.append(box_at('band_lug',mat4(e,F_,X_*-1,Z_),(0,.000,0),(.034,.0065,.028),g,.002));O.append(rod('band_bolt',e+X_*.004,e-X_*.022,.0042,M['bare'],12));O.append(nut('band_nut',e-X_*.0055,-X_,M['bare'],.015,.007,i*.4))
        O.append(box_at('band_buckle',mat4(V(-1.360,F,z(1.36)+.0375),X_*-1,Z_,F_),(0,.0020,0),(.030,.0050,.034),g,.0015))
    return O
def spade(M,F0,s0,F1,s1,seed):
    """sapper's spade: rolled steel blade with a rib and a foot edge, socket riveted on an ash handle. F0,s0 the blade's tip, F1,s1 the handle's end"""
    a,b=sP(-1,F0,s0,0),sP(-1,F1,s1,0);d=(b-a).normalized();n=SNV(-1);u=n.cross(d).normalized();L=(b-a).length;W=.092;O=[];bl=.265
    def q(t,v):
        wd=W*(.62+.38*min(1,t/.30)**.55) if t<.3 else W*(1-.03*(t-.3));tip=.028*(1-abs(v)**2.2)*(1-min(1,t/.35));return a+d*(bl*t+.028-tip)+u*(v*wd)+n*(.0095*(1-v*v)+.0030+.0065*math.exp(-(v/.13)**2)*smooth_(t))
    smooth_=lambda t:min(1,max(0,(t-.25)/.6))
    from hull_fit import sheet
    O.append(sheet('spade',[[q(i/16,j/8-1) for j in range(17)] for i in range(17)],.0019,M['bare'],n))
    for v in(-1,1): O.append(flat('spade_tread',[q(1,v*.99),q(1,v*.6),q(1,v*.22)],.011,.0022,n,M['bare']))
    c=a+d*(bl+.02);o=n*.0195
    O.append(lathe('spade_socket',[(-.030,0),(-.030,.0125),(.02,.0165),(.115,.0195),(.118,.0205),(.123,.0205),(.123,.0165)],c+o,d,M['greenworn'],24,40))
    H=b-c-o;m=H.length;O.append(lathe('spade_handle',[(.09,0),(.10,.0168),(.20,.0172),(m*.6,.0158),(m-.10,.0163),(m-.035,.0185),(m-.010,.0190),(m-.002,.0150),(m,0)],c+o,H,M['wood'],20,50))
    for t in(.050,.095): O.append(rod('spade_rivet',c+o+d*t-u*.0205,c+o+d*t+u*.0205,.0036,M['bare'],10))
    return O
def saw(M):
    """cross-cut saw for two, teeth down in its V-shaped ledge, a leather guard over the teeth is left out; handles just outside the pegs"""
    f=lambda F:float(np.interp(F,[.335,.834,1.322],[.4500,.5190,.4200]))                       # line of the teeth in the ledge
    A=sM(1,0,0,0);loc=lambda F,s:(F,-s);E=[]
    n=78;bot=[]
    for i in range(n+1):
        F=.352+(1.312-.352)*i/n;d=f(F)-.006;bot.append((F,d-.011));bot.append((F+(1.312-.352)/n*.5,d)) if i<n else None
    topl=[(F,f(.834)-.006-.098-.040*((F-.834)/.49)**2) for F in np.linspace(1.312,.352,24)]
    poly=[loc(F,s-.0) for F,s in bot+topl];b=.0145
    M4=sM(1,0,.0,0);O=[prism('saw',[(p[0],p[1]) for p in poly],b,b+.0017,_plane(1),M['bare'],0)]
    for F,sg in((1.300,1),(.366,-1)):
        s=f(F)-.026;p0=sP(1,F+sg*.012,s+.024,b+.001);p1=sP(1,F+sg*.020,s-.130,b+.004);ax=p1-p0;l=ax.length;O.append(lathe('saw_handle',[(0,0),(.002,.0125),(.010,.0150),(l*.35,.0135),(l*.65,.0150),(l-.012,.0165),(l-.003,.0130),(l,0)],p0,ax,M['wood'],18,50))
        O.append(flat('saw_strap',[sP(1,F-sg*.045,s,b+.0045),sP(1,F-sg*.012,s,b+.0050),sP(1,F+sg*.004,s+.001,b+.016)],.026,.002,SUV(1),M['bare']))
        for q in(-.034,-.020): O.append(rod('saw_rivet',sP(1,F+sg*q,s,b-.002),sP(1,F+sg*q,s,b+.0075),.0030,M['bare'],10))
    return O
def _plane(side):
    """frame on a side plate for prisms: x = F, y = up the slope, extruded outwards"""
    o=sP(side,0,0,0);x=sP(side,1,0,0)-o;y=sP(side,0,-1,0)-o;n=SNV(side);A=mat4(o,x,n,y);return A
def flatbox(M):
    """long flat box of sheet steel on the left shelf"""
    g=M['green'];w=M['greenworn'];F0,F1,xa,xb=.245,1.490,1.310,1.4715;z0=max(top(1,F,x) for F in(F0,.6,.9,F1) for x in(xa,xb))+.001;h=.088;A=mat4(V((xa+xb)/2,(F0+F1)/2,z0),F_,X_,Z_);l=F1-F0;b=xb-xa;O=[]
    o=box_at('flatbox',A,(0,0,h/2),(l,b,h),g,.004,3);grid(o,.045);wobble(o,.0011,6,5);O.append(o)
    o=box_at('flatbox_lid',A,(0,.0015,h+.0045),(l+.012,b+.011,.017),g,.004,3);grid(o,.045);wobble(o,.0012,5,8);O.append(o)
    for q in(-.40,.40):
        y=b/2+.0075;O+=[box_at('flatbox_hasp',A,(q,y,h-.014),(.030,.003,.056),w,.001),box_at('flatbox_hasp',A,(q,b/2-.010,h+.0142),(.030,.040,.003),w,.001),tube('flatbox_eye',[at(A,q+dx,b/2+dy,h-.028) for dx,dy in((-.008,0),(-.008,.013),(0,.018),(.008,.013),(.008,0))],.0028,w,8),rod('flatbox_pin',at(A,q,b/2+.0135,h-.046),at(A,q,b/2+.0135,h-.008),.0030,M['bare'],10)]
    for q in(-.45,0,.45): O.append(rod('flatbox_hinge',at(A,q-.035,-b/2-.006,h-.002),at(A,q+.035,-b/2-.006,h-.002),.0045,w,12))
    for q in(-.54,-.18,.18,.54):      # feet that keep it off the wet shelf, and the bolts that hold it
        F=(F0+F1)/2+q
        O.append(box_at('flatbox_foot',A,(q,b/2+.010,.004),(.034,.022,.0045),w,.001));O.append(nut('flatbox_nut',at(A,q,b/2+.013,.006),Z_,M['bare'],.015,.007,q))
    return O
def spares(M):
    O=[]
    for F,x,a in((1.765,1.400,14),(1.965,1.395,-168)):
        t=math.radians(a);O+=shackle(M,V(x,F-.055*math.cos(t),top(1,F,x)+.0250),V(math.sin(t),math.cos(t),0),Z_,seed=F)
    for F in(1.80,1.935):
        z=lambda x:top(1,F,x);O.append(flat('spare_band',[V(1.318,F,z(1.318)+.002),V(1.332,F,z(1.33)+.012),V(1.352,F,z(1.35)+.0435),V(1.400,F,z(1.4)+.0455),V(1.446,F,z(1.446)+.0435),V(1.466,F,z(1.466)+.012),V(1.484,F,z(1.484)+.002)],.022,.0022,F_,M['greenworn'],.008))
        for x in(1.322,1.480): O.append(nut('spare_nut',V(x,F,z(x)+.003),Z_,M['bare'],.014,.007,F+x))
    return O
def eyes(M):
    """the one shackle that joins both ropes at the bow"""
    x=1.3475;F=1.62+.232;return shackle(M,V(-x,F,top(-1,F,x)+.0165),F_,Z_,w=.128,l=.190,r=.0150)
@fast
def build(M):
    O=[]
    for f in(lambda M:rope(M,1.322,1.303,1),lambda M:rope(M,1.372,1.392,2),eyes,cleats,straps,lambda M:spade(M,.56,.270,1.47,.335,1),lambda M:spade(M,1.84,.380,.925,.418,2),saw,flatbox,spares): O+=f(M);park()
    return {'kit':O}
