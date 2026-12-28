"""What is bolted, welded and hung on the hull of No. 340: groups hull_fit, deck, deck_hatch, rear, rear_hatch, drums.
Places are read from kubinka/09, 11, 12 through the solved cameras (full/hull_ray.py); list with sources: spec/hull.md.  No. 340 has no tow rope, saw or spade today; its right headlamp is a later addition (parts lamp_r*)."""
from hull_shell import *
from in_common import fast,park
rng=np.random.default_rng(340)
def pick(xs,zs): return lambda F:float(np.interp(F,xs,zs))
# Fittings were read on the plates' planes of the first spec; the second spec moved those planes, the same photo pixels now lie so much further up the slope (scratch conv.py, +-2 mm)
DG,DS=-.028,-.019;_k=lambda s:s*1.030-.0243
gP=lambda x,s,h=0:GP(x,s+DG,h)
gM=lambda x,s,h=0:GM(x,s+DG,h)
sP=lambda sd,F,s,h=0:SP(sd,F,s+DS,h)
sM=lambda sd,F,s,h=0:SM(sd,F,s+DS,h)
kP=lambda x,s,h=0:RP(x,_k(s),h)
kM=lambda x,s,h=0:RM(x,_k(s),h)
# ------------------------------------------------------------------ builders
def poly2(A,B,P,r=0):
    """signed distance to a polygon in the plane of two arrays, corners rounded by r"""
    P=np.array(P,float);n=len(P);A,B=np.broadcast_arrays(A,B);d=np.full(A.shape,1e9,np.float32);s=np.ones(A.shape,np.float32)
    if r:
        ar=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n));P=P if ar>0 else P[::-1];Q=[]
        for i in range(n):
            a,b,c=P[i-1],P[i],P[(i+1)%n];u=(b-a)/np.linalg.norm(b-a);v=(c-b)/np.linalg.norm(c-b);n1=np.array([-u[1],u[0]]);k=n1+np.array([-v[1],v[0]]);Q.append(b+k*r/(k@n1))
        P=np.array(Q)
    for i in range(n):
        a,b=P[i],P[i-1];e=b-a;wx,wy=A-a[0],B-a[1];t=np.clip((wx*e[0]+wy*e[1])/(e@e),0,1);d=np.minimum(d,(wx-e[0]*t)**2+(wy-e[1]*t)**2);c1,c2,c3=B>=a[1],B<b[1],e[0]*wy>e[1]*wx;s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)-r
def skin(name,loops,mat,smooth=32,closed=True,caps=False):
    """skin through a list of equally long closed loops"""
    bm=bmesh.new();L=[[bm.verts.new(p) for p in q] for q in loops];n=len(loops[0])
    for A,B in list(zip(L,L[1:]))+([(L[-1],L[0])] if closed else []):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    if caps: bm.faces.new(L[0]);bm.faces.new(L[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,smooth)
def hexnut(name,p,out,mat,af,h,dome,rot=0):
    """hexagon with chamfered corners and a slightly domed top, standing on p"""
    p=Vector(p);a=Vector(out).normalized();u=a.orthogonal().normalized();w=a.cross(u);n=36 if af>.030 else 24;L=[];hx=lambda t:(af/2)/math.cos((t+math.pi/6)%(math.pi/3)-math.pi/6);b=af*.40
    for z,f in((0,hx),(h-af*.045,hx),(h,lambda t:af*.485),(h+dome*.3,lambda t:b),(h+dome*.4,lambda t:b*.3)): L.append([p+a*z+(u*math.cos(t+rot)+w*math.sin(t+rot))*f(t) for t in(2*math.pi*k/n for k in range(n))])
    return skin(name,L,mat,24,False,True)
def sheet(name,P,t,mat,out,smooth=40):
    """closed thin sheet through the grid of points P[i][j] (its outer side), thickness t to the back, rounded rim; out = rough outward direction"""
    P=[[Vector(p) for p in r] for r in P];nu,nv=len(P)-1,len(P[0])-1;bm=bmesh.new();out=Vector(out)
    def nrm(i,j): a=P[min(i+1,nu)][j]-P[max(i-1,0)][j];b=P[i][min(j+1,nv)]-P[i][max(j-1,0)];return a.cross(b).normalized()
    if nrm(nu//2,nv//2).dot(out)<0: P=P[::-1]
    N=[[nrm(i,j) for j in range(nv+1)] for i in range(nu+1)];A=[[bm.verts.new(P[i][j]) for j in range(nv+1)] for i in range(nu+1)];B=[[bm.verts.new(P[i][j]-N[i][j]*t) for j in range(nv+1)] for i in range(nu+1)]
    for i in range(nu):
        for j in range(nv): bm.faces.new((A[i][j],A[i+1][j],A[i+1][j+1],A[i][j+1]));bm.faces.new((B[i][j],B[i][j+1],B[i+1][j+1],B[i+1][j]))
    rim=[(i,0) for i in range(nu)]+[(nu,j) for j in range(nv)]+[(i,nv) for i in range(nu,0,-1)]+[(0,j) for j in range(nv,0,-1)];C=[]
    for i,j in rim:
        o=Vector((0,0,0))
        if i in(0,nu): o+=(P[i][j]-P[1 if i==0 else nu-1][j]).normalized()
        if j in(0,nv): o+=(P[i][j]-P[i][1 if j==0 else nv-1]).normalized()
        C.append(bm.verts.new(P[i][j]-N[i][j]*t/2+o*t*.32))
    for k,(i,j) in enumerate(rim):
        m=(k+1)%len(rim);p,q=rim[m];bm.faces.new((A[i][j],C[k],C[m],A[p][q]));bm.faces.new((B[i][j],B[p][q],C[m],C[k]))
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);o=obj(name,bm,mat);sm(o,smooth);return o
def flat(name,pts,w,t,side,mat,r=0):
    """flat bar of width w (along side) and thickness t bent along pts, corner radius r"""
    P=[Vector(p) for p in pts];s=Vector(side).normalized();Q=[P[0]]
    for a,b,c in zip(P,P[1:],P[2:]):
        if r:
            d1=(a-b).normalized();d2=(c-b).normalized();rr=min(r,(a-b).length*.45,(c-b).length*.45);Q+=[(b+d1*rr)*(1-k)**2+b*2*k*(1-k)+(b+d2*rr)*k*k for k in np.linspace(0,1,6)]
        else: Q.append(b)
    Q.append(P[-1]);R=[]
    for i,p in enumerate(Q):
        d=(Q[min(i+1,len(Q)-1)]-Q[max(i-1,0)]).normalized();n=d.cross(s).normalized();m=1
        if 0<i<len(Q)-1: e=(p-Q[i-1]).normalized();m=1/max(.5,abs(e.cross(s).normalized().dot(n)))
        h=t/2*m;b=min(.0012,t*.3);R.append([p+s*(w/2-b)+n*h,p-s*(w/2-b)+n*h,p-s*w/2+n*(h-b),p-s*w/2-n*(h-b),p-s*(w/2-b)-n*h,p+s*(w/2-b)-n*h,p+s*w/2-n*(h-b),p+s*w/2+n*(h-b)])
    return skin(name,R,mat,30,False,True)
def xf(o,M):
    o.data.transform(M)
    if M.determinant()<0: o.data.flip_normals()
    return o
def pipe(name,pts,r,t,mat,seg=36,step=.012,torn=0,seed=0):
    """open pipe with wall t bent along pts; torn > 0 tears the far rim"""
    P=smooth_path(pts,step);n=len(P);F=[];d=(P[1]-P[0]).normalized();u=d.orthogonal().normalized()
    for i,p in enumerate(P): d=(P[min(i+1,n-1)]-P[max(i-1,0)]).normalized();u=(u-d*u.dot(d)).normalized();F.append((p,u.copy(),d.cross(u),d))
    def ring(k,rr):
        p,u,w,d=F[k];L=[]
        for j in range(seg):
            a=2*math.pi*j/seg;e=Vector((math.cos(a),math.sin(a),seed));far=max(0,1-(n-1-k)/5);q=torn*far*(nz(e*1.6)*1.0+nz(e*4)*.9);fl=1+far*torn*2.2*nz(e*1.9+Vector((3,1,0)));L.append(p+(u*math.cos(a)+w*math.sin(a))*rr*fl+d*q)
        return L
    return skin(name,[ring(k,r) for k in range(n)]+[ring(k,r-t) for k in range(n-1,-1,-1)],mat,40,True)
def nut(name,p,axis,mat,af,h,rot=0,dome=.001): return hexnut(name,p,axis,mat,af,h,dome,rot)
def rod(name,a,b,r,mat,seg=16,ch=.0012):
    a,b=Vector(a),Vector(b);L=(b-a).length;return lathe(name,[(0,0),(0,r-ch),(ch,r),(L-ch,r),(L,r-ch),(L,0)],a,b-a,mat,seg,35)
def at(M,x,y,z): return M@Vector((x,y,z))
def box_at(name,M,c,s,mat,bev=.002,seg=2,rot=None):
    m=M@Matrix.Translation(c)
    if rot: m=m@Matrix.Rotation(rot[0],4,rot[1])
    return boxo(name,m,s,mat,bev,seg)
def smooth3(x): x=np.clip(x,0,1);return x*x*(3-2*x)
# ================================================================== fenders
# height of the outer edge of the shelves as they sag today, read along the edge in kubinka/09, 11, 12
EDGE={1:pick([-2.70,-2.35,-1.73,-.96,-.55,-.12,.30,.59,.95,1.35,1.60,1.83,2.13,2.53,2.80],[1.170,1.174,1.179,1.180,1.178,1.181,1.186,1.182,1.182,1.193,1.202,1.210,1.203,1.201,1.197]),
      -1:pick([-2.74,-1.95,-.98,-.22,.25,.85,1.15,1.43,1.71,1.90,2.11,2.36,2.80],[1.196,1.192,1.186,1.177,1.182,1.176,1.184,1.197,1.212,1.226,1.208,1.187,1.186])}
FT=S.FENDER_T;FX=S.FENDER_X[1];GX=S.FENDER_FRONT_X[0]+.004;ZF=S.FENDER_Z+FT+.0004
def fenders(M):
    g=M['green'];O=[]
    for sx in(1,-1):
        E=EDGE[sx];a,b=2.20,-2.712;n=92;P=[]
        for i in range(n+1):
            F=a+(b-a)*i/n;zo=E(F)+.0022*nz(Vector((F*5,sx,0)))+.0016*nz(Vector((F*17,sx,4)));xo=FX-.002+.004*nz(Vector((F*2.3,sx,9)));lip=.012+.004*nz(Vector((F*4,sx,2)));up_=SP(1,0,LEN_S-.038+.004*nz(Vector((F*6,sx,7))),.0036);c=SP(1,0,LEN_S-.004,.0036);R=[(up_.x,up_.z),(c.x,c.z),(c.x+.012,ZF)]
            for k in(.2,.4,.6,.8,.95): x=c.x+.012+(xo-.006-c.x-.012)*k;R.append((x,ZF+(zo-ZF)*k**1.5+.0022*nz(Vector((F*6,x*14,sx)))))
            R+=[(xo-.0045,zo),(xo-.0012,zo-.0016),(xo,zo-.005),(xo+.0004,zo-lip)];P.append([V(sx*x,F,z) for x,z in R])
        o=sheet('shelf',P,FT,g,Z_);dent(o,V(sx*1.42,1.02 if sx>0 else -.30,E(1.0)),.07,.004,-Z_);dent(o,V(sx*1.45,-.55 if sx>0 else .72,E(0)),.06,.004,-Z_);O.append(o)
        # its upturned flange is tacked to the side plate by a thin weld
        for q,(f0,f1) in enumerate(((2.02,1.30),(1.22,.66),(.60,-.38),(-.45,-1.36),(-1.42,-2.62))): O.append(weld('shelf',[SP(sx,f0+(f1-f0)*t,LEN_S-.040,.002) for t in np.linspace(0,1,12)],.008,g,70+q*2+(sx>0),k=.34))
        # brackets under the shelf: bent flat bars, welded to the sponson floor
        for f in(1.62,.62,-.36,-1.36,-2.30):
            O.append(prism('shelf_bracket',[(1.120,S.SPONSON_Z+.0004),(1.488,S.SPONSON_Z+.0008),(1.488,S.SPONSON_Z-.014),(1.300,S.SPONSON_Z-.060),(1.120,S.SPONSON_Z-.060)],-.002,.002,mat4(V(0,f,0),X_*sx,F_,Z_),g,.0008));O.append(box_at('shelf_bracket',mat4(V(sx*1.21,f+.016,S.SPONSON_Z-.0585),X_,F_,Z_),(0,0,0),(.18,.032,.004),g,.0008))
        O+=guard(M,sx)+flap_rear(M,sx)
    return O
def guard(M,sx):
    """wide front guard: shelf from the hull side out to the edge, hinged flap, inner cheek down to the glacis"""
    g=M['green'];O=[];E=EDGE[sx];Fb,Fa=(2.788 if sx>0 else 2.804),2.122;dw=0 if sx>0 else .020/(FX-GX);zi=1.181;xs=[GX,GX+.02]+list(np.linspace(GX+.09,FX-.05,7))+[FX-.012]
    P=[]
    for i in range(17):
        F=Fa+(Fb-Fa)*i/16;zo=E(F)+.0034;R=[(x,zi+(zo-zi)*((x-GX)/(FX-GX))**1.3+.0028+.0022*nz(Vector((F*7,x*8,sx+3)))) for x in xs];R+=[(FX+.0005,zo+.002),(FX+.0040,zo-.001),(FX+.0050,zo-.006),(FX+.0052,zo-.018+.003*nz(Vector((F*6,sx,1))))];P.append([V(sx*(GX+(x-GX)*(1+dw*i/16)),F,z+.0008) for x,z in R])
    o=sheet('guard',P,FT,g,Z_);O.append(o)
    # flap: outer tip (3.12,.90), inner tip (3.09,.865) [M 09+11]; outer lower corner cut off, more on the left one
    A=lambda x:Vector((x,-(Fb+.0012),1.1805+(E(Fb)+.0022-1.1805)*(x-GX)/(FX-GX)));To,Ti=(3.122,.897),(3.090,.862);cc=.085 if sx<0 else .150;P=[];nv=20;nu=14
    for i in range(nu+1):
        R=[]
        for j in range(nv+1):
            x=GX+(FX-GX)*j/nv;t=(x-GX)/(FX-GX);T=Vector((x,-(Ti[0]+(To[0]-Ti[0])*t),Ti[1]+(To[1]-Ti[1])*t));a=A(x);c=max(0,(x-(FX-cc))/cc);k=1-(.20 if sx<0 else .34)*(c if sx<0 else c**1.7);u=i/nu*k;p=a.lerp(T,u);n=Vector((0,-.68,.73));p+=n*(.007*math.sin(math.pi*u)*math.sin(math.pi*min(1,t*1.05))+.0022*nz(Vector((x*7,u*4,sx+20)))-.004*max(0,1-u/.05));R.append(Vector((sx*(GX+(p.x-GX)*(1+dw)),p.y,p.z)))
        P.append(R)
    o=sheet('guard_flap',P,FT,g,V(0,.68,.73));
    if sx<0: dent(o,V(-1.30,2.90,1.09),.07,.007,V(0,-.7,-.7))
    dent(o,V(sx*1.12,3.0,.98),.09,.005,V(0,-.7,-.7));O.append(o)
    # piano hinge with its long pin and the clamping strip in front of it
    for j in range(9):
        x0=GX+.10+j*.054;O.append(rod('guard_hinge',V(sx*x0,Fb+.003,E(Fb)+.0068),V(sx*(x0+.052),Fb+.003,E(Fb)+.0068),.0052,g,12))
    O.append(flat('guard_strip',[V(sx*(GX+.10),Fb+.022,1.1745),V(sx*(GX+.62 if GX+.62<FX else FX-.02),Fb+.022,E(Fb)-.0105)],.016,.004,V(0,.72,-.69),g))
    # inner cheek
    zc=lambda F:S.GLACIS_TOP[1]+(F-S.GLACIS_TOP[0])*gd[1]/gd[0];Q=[(2.155,zc(2.155)+.004),(2.20,1.1795),(Fb+.006,1.1795),(3.088,.866),(2.955,.772),(2.915,zc(2.915)+.030),(2.80,zc(2.80)+.002)];Q=[(2.160,1.1832),(Fb+.004,1.1832),(3.087,.866),(2.955,.772),(2.84,.8035),(2.80,zc(2.80)-.0025),(2.30,zc(2.30)-.0025)]
    o=prism('guard_cheek',Q,-FT/2,FT/2,mat4(V(sx*(GX-.0005),0,0),F_,X_*sx,Z_),g,.0008);grid(o,.05);wobble(o,.0022,7,30+sx);sm(o,30);O.append(o)
    for a,b in((2.36,2.56),(2.62,2.78)): O.append(weld('cheek',[V(sx*GX,f,zc(f)+.003) for f in np.linspace(a,b,6)],.009,g,int(a*30)+sx,k=.34))
    o=prism('cheek_strap',[(2.585,1.174),(2.625,1.174),(2.625,zc(2.625)+.006),(2.585,zc(2.585)+.006)],-.0045,-.0008,mat4(V(sx*(GX-.0005),0,0),F_,X_*sx,Z_),g,.0008);O.append(o)
    for z in np.linspace(1.150,.955,5): O+=rivet('cheek_rivet',V(sx*(GX-.0045),2.605,z),X_*-sx,g,.0065)
    return O
def flap_rear(M,sx):
    """bent sheet behind the shelf, one piece with its cheek beside the final drive"""
    g=M['green'];O=[];E=EDGE[sx];z0=1.1795;To=(3.072,.978) if sx>0 else (3.060,1.036);Ti=(3.022,1.022);P=[];nu=16
    for i in range(nu+1):
        u=i/nu;R=[]
        def on(x):
            t=(x-.93)/(FX-.93);a=Vector((x,2.704,z0+(E(-2.70)+.004-z0)*t));T=Vector((x,Ti[0]+(To[0]-Ti[0])*t,Ti[1]+(To[1]-Ti[1])*t));c=max(0,(x-(FX-.045))/.045);k=1-.10*c**2
            p=a.lerp(T,u*k);p+=Vector((0,.40,.91))*(.006*math.sin(math.pi*u)+.0018*nz(Vector((x*6,u*3,sx+40)))+.0065*math.exp(-((x-1.425)/.009)**2)*smooth3((u-.12)/.08)*smooth3((.90-u)/.08));return p
        dp=.004+.092*u**.8;rb_=.030
        for q in(1.,.55,.12): p=on(.932+rb_);R.append((.9335+.0015*q,p.y-.004*q*dp/.09,p.z-rb_*.9-dp*q*.75))
        for th in(20,45,70): p=on(.932+rb_);R.append((.932+rb_*(1-math.cos(math.radians(th))),p.y,p.z-rb_*(1-math.sin(math.radians(th)))))
        for x in list(np.linspace(.932+rb_,1.39,9))+[1.405,1.414,1.420,1.425,1.430,1.436,1.445,1.47,FX-.003]: p=on(x);R.append((x,p.y,p.z))
        p=on(FX-.003);R+=[(FX,p.y,p.z-.0018),(FX+.0008,p.y,p.z-.007)];P.append([Vector((sx*x,y,z)) for x,y,z in R])
    o=sheet('flap_rear',P,FT,g,V(0,-.4,.91));O.append(o)
    for x in(1.00,1.16,1.32,1.46): O.append(nut('flap_bolt',V(sx*x,-2.690,S.FENDER_Z+FT+.002),Z_,g,.014,.007,x*7))
    return O
# ================================================================== lamps and horn
def lamp(M,sx):
    nm='lamp_l' if sx>0 else 'lamp_r';k=M['blackgloss'];b=M['black'];O=[];c=V(1.132,1.599,1.594) if sx>0 else V(-1.128,1.578,1.611);A=mat4(c,X_,F_,Z_);R=.0875
    O.append(lathe(nm,[(-.122,0),(-.122,.016),(-.117,.032),(-.103,.053),(-.080,.071),(-.050,.0825),(-.018,.0870),(.000,R),(.002,R+.0045),(.009,R+.0060),(.022,R+.0055),(.026,R+.0030),(.028,R-.002),(.0285,R-.010),(.0265,R-.016),(.0265,0)],c,F_,k,64,35))
    O.append(lathe(nm+'_band',[(-.006,R-.001),(-.006,R+.0030),(-.002,R+.0040),(-.001,R+.0020),(-.001,R-.001)],c,F_,b,64,35,True))
    # black-out cap: a flat box-shaped hood 105 mm long over the slot, open in front and below
    P=[];q=[(-.066,-.004),(-.066,.018),(-.0645,.028),(-.058,.0345),(-.046,.0385),(-.020,.0410),(0,.0415)];q+=[(-x,z) for x,z in q[-2::-1]]
    for u in np.linspace(0,1,9): P.append([at(A,x*(1+.02*u),.0255+.107*u,z+.004-.003*u) for x,z in q])
    O.append(sheet(nm+'_hood',P,.0022,k,Z_));O.append(box_at(nm+'_slot',A,(0,.0262,.016),(.108,.004,.016),M['glass'],.001));O.append(box_at(nm+'_lip',A,(0,.031,-.0035),(.124,.012,.004),k,.001))
    O+=[rod(nm+'_pin',at(A,0,.012,R+.004),at(A,0,.012,R+.017),.0045,k,12),nut(nm+'_nut',at(A,0,.012,R+.0165),Z_,k,.011,.006)]
    # swivel foot on the side plate, plug and lead
    s=.262;f=sP(sx,1.545,s,0);t=c-Z_*(R+.002)-F_*.040;O.append(lathe(nm+'_fork',[(0,0),(0,.016),(.014,.017),(.022,.013),(.030,.013),(.030,0)],t+Z_*.006,-Z_,b,20,35));O.append(flat(nm+'_foot',[t-Z_*.018,t-Z_*.034,f+SNV(sx)*.006+SUV(sx)*.004,f+SNV(sx)*.0035-SUV(sx)*.055],.036,.007,F_,b,.02))
    O+=[nut(nm+'_padnut',sP(sx,1.545,s+d,.0065),SNV(sx),b,.013,.007,d*30) for d in(.022,.044)]
    e=sP(sx,1.44,.200,0);O.append(tube(nm+'_lead',[at(A,0,-.118,0),at(A,-.0*sx,-.140,-.012),at(A,-.02*sx,-.158,-.050),e+SNV(sx)*.030-F_*-.01,e+SNV(sx)*.004],.0048,M['rubber'],8,smooth=True));O.append(lathe(nm+'_gland',[(-.001,0),(-.001,.014),(.008,.013),(.014,.009),(.014,0)],e,SNV(sx),b,18,35))
    O.append(tube(nm+'_chain',[at(A,.030*sx,-.085,-.062),at(A,.040*sx,-.096,-.085),at(A,.052*sx,-.100,-.110),at(A,.060*sx,-.098,-.126)],.0022,M['bare'],6));O.append(tube(nm+'_ring',[at(A,.060*sx+.010*math.cos(t)*sx,-.098+.004*math.cos(t),-.140+.014*math.sin(t)) for t in np.linspace(0,2*math.pi,12,False)],.0020,M['bare'],6,closed=True))
    O.append(tube(nm+'_wire',[sP(sx,1.52,.262,.004),sP(sx,1.49,.300,.016),sP(sx,1.455,.345,.010),sP(sx,1.43,.375,.012)],.0022,b,6))
    return O
def horn(M):
    b=M['black'];k=M['blackgloss'];O=[];c=sP(1,1.357,.150,.068);a=(F_*.93+X_*.32-Z_*.06).normalized();O.append(lathe('horn',[(-.050,0),(-.050,.018),(-.045,.024),(-.030,.028),(-.026,.038),(-.021,.0415),(.004,.0415),(.009,.0455),(.013,.0455),(.016,.0430),(.0165,.0365),(.010,.0345),(.008,.016),(.0105,.010),(.0105,0)],c,a,M['green'],48,32))
    for t in range(6): u=2*math.pi*t/6+.3;v=ringpts(c-a*.022,a,.034,6,.3)[t];O.append(nut('horn_bolt',v,-a,b,.010,.005,t))
    O.append(lathe('horn_face',[(.0060,0),(.0060,.0335),(.0102,.0335),(.0110,.0320),(.0096,.018),(.0118,.011),(.0118,0)],c,a,k,40,32));O.append(rod('horn_term',c-a*.050,c-a*.066,.0075,k,14));f=sP(1,1.320,.215,0);O.append(flat('horn_foot',[c-a*.030-Z_*.034,c-a*.032-Z_*.062,f+SNV(1)*.004,f+SNV(1)*.003-SUV(1)*.040],.026,.005,F_,b,.01));O+=[nut('horn_nut',f+SNV(1)*.0055-SUV(1)*.026,SNV(1),b,.013,.007)]
    e=sP(1,1.265,.225,0);O.append(tube('horn_lead',[c-a*.064,c-a*.085-Z_*.012,e+SNV(1)*.035+F_*.008,e+SNV(1)*.003],.0042,M['rubber'],8));O.append(lathe('horn_gland',[(-.001,0),(-.001,.013),(.007,.012),(.012,.008),(.012,0)],e,SNV(1),b,18,35));return O
# ================================================================== rails, box, straps, loops
def rail(M,sx,F0,F1,s,h=.052,r=.0095,seed=0):
    g=M['green'];a,b=sP(sx,F0,s,-.002),sP(sx,F1,s,-.002);n=SNV(sx);u=SUV(sx);k=u*.012;O=[tube('rail',[a,a+n*(h-.022),a+n*(h-.006)+k*.5+F_*-.007,a+n*h+k-F_*.024,b+n*h+k+F_*.024,b+n*(h-.006)+k*.5+F_*.007,b+n*(h-.022),b],r,g,14,smooth=False)]
    for q,p in enumerate((a,b)): O.append(weld('rail',ringpts(p+n*.003,n,r+.0025,18),.008,g,seed+q,True,k=.26))
    return O
def toolbox(M):
    g=M['green'];O=[];A=sM(1,-.070,.392,0);L,D=.475,.258;h0,h1=.016,.193;t=.0025
    o=prism('box',rrect(L,D,.006,3),h0,h1,A,g,0);cut(o,prism('c',rrect(L-2*t,D-2*t,.004,3),h0+t,h1+.1,A,None,0,0,0));grid(o,.05);wobble(o,.0014,6,3);sm(o,30);O.append(o)
    # lid with a rolled rim and a pressed cross
    P=[]
    for i in range(41):
        R=[]
        for j in range(25):
            x,z=(i/40-.5)*(L+.022),(j/24-.5)*(D+.020);w=0
            for c in(1,-1): d=abs(x*D/L*c-z)/math.hypot(D/L,1);e=max(abs(x)/(L/2),abs(z)/(D/2));w=max(w,math.exp(-(d/.0085)**2)*smooth3((.80-e)/.08))
            R.append(at(A,x,h1+.006+.0050*w+.0012*nz(Vector((x*8,z*8,3))),z))
        P.append(R)
    O.append(sheet('box_lid',P,.0022,g,SNV(1)));O.append(tube('box_rim',[at(A,x,h1+.0015,z) for x,z in rrect(L+.020,D+.018,.010,3)],.0042,g,8,closed=True,smooth=False))
    for x in(.115,-.135):      # two hasps that hang straight down from the lid's rim, keyhole slot, pointed foot [M 11]
        q=A@Matrix.Translation((x,0,-D/2-.0125));c=at(q,0,h1-.004,0);B=mat4(c,F_,X_,Z_);O.append(rod('box_hinge',c-F_*.021,c+F_*.021,.0050,g,12));O.append(box_at('box_hinge',q,(0,h1-.012,.006),(.036,.026,.004),g,.001))
        o=prism('box_hasp',[(-.0205,-.003),(.0205,-.003),(.0205,-.070),(.0175,-.100),(.0105,-.121),(0,-.126),(-.0105,-.121),(-.0175,-.100),(-.0205,-.070)],.0015,.0050,B,g,.0010);cut(o,prism('c',rrect(.0085,.052,.004,3),-.1,.1,B@Matrix.Translation((0,0,-.050)),None,0,0,0),cyl(at(B,0,0,-.068),X_,.0115,-.1,.1,20));O.append(o)
        O.append(tube('box_staple',[at(q,-.009,h1-.090,.012),at(q,-.009,h1-.090,-.006),at(q,0,h1-.090,-.014),at(q,.009,h1-.090,-.006),at(q,.009,h1-.090,.012)],.0035,M['greenworn'],8))
    for sf in(1,-1):           # four lugs on studs welded to the armour
        for z in(.070,-.072):
            c=(sf*(L/2+.024),0,z);O.append(rod('box_stud',at(A,c[0],-.002,z),at(A,c[0],.098,z),.0080,M['greenworn'],14));O.append(lathe('box_boss',[(-.002,0),(-.002,.0165),(.040,.0155),(.043,.0135),(.043,0)],at(A,c[0],0,z),SNV(1),g,20,35))
            O.append(box_at('box_lug',A,(sf*(L/2+.021),.0475,z),(.048,.006,.044),g,.0015));O.append(box_at('box_lug',A,(sf*(L/2+.0018),.066,z),(.006,.042,.044),g,.0012));O.append(nut('box_nut',at(A,c[0],.0505,z),SNV(1),M['greenworn'],.024,.013,z*40+sf));O.append(weld('box_boss',ringpts(at(A,c[0],.002,z),SNV(1),.0175,18),.008,g,int(90+z*99+sf),True,k=.3))
    return O
def longbox(M):
    """flat spare parts box on the right shelf under the drums"""
    g=M['green'];O=[];F0,F1=-1.990,-1.020;zb=S.FENDER_Z+FT+.0075;zt=1.286;Q=[(1.472,zb),(1.472,zt),(1.216,zt),(1.310,zb)];A=mat4(V(0,(F0+F1)/2,0),-X_,F_,Z_);L=(F1-F0)/2;o=prism('partsbox',Q,-L,L,A,g,.002);grid(o,.06);wobble(o,.0022,5,8);sm(o,30);O.append(o)
    P=[[V(-x,F,z+.0016*nz(Vector((F*5,x*5,1)))) for x,z in((1.210,zt+.0050),(1.30,zt+.0052),(1.38,zt+.0055),(1.440,zt+.0052),(1.4735,zt+.0045),(1.4765,zt+.0020),(1.4775,zt-.016))] for F in np.linspace(F0-.006,F1+.006,30)];O.append(sheet('partsbox_lid',P,.0022,g,Z_))
    for F in(-1.83,-1.22):
        O.append(flat('partsbox_hasp',[V(-1.4745,F,zt+.004),V(-1.4800,F,zt-.006),V(-1.4800,F,zt-.062),V(-1.4860,F,zt-.070)],.024,.003,F_,g,.004));O.append(box_at('partsbox_eye',mat4(V(-1.4835,F,zt-.044),X_,F_,Z_),(0,0,0),(.022,.005,.016),M['greenworn'],.001));O.append(rod('partsbox_pin',V(-1.487,F-.012,zt-.046),V(-1.487,F+.014,zt-.040),.003,M['greenworn'],10))
    for F in(-1.80,-1.50,-1.21): O.append(rod('partsbox_hinge',V(-1.2135,F-.035,zt+.0065),V(-1.2135,F+.035,zt+.0065),.0055,g,12))
    return O
def clamp(M,sx,F,s,tail=True,seed=0):
    """small cable clamp: a cup with a screw and the pigtail of its cotter"""
    g=M['greenworn'];A=sM(sx,F,s,0);O=[lathe('clip',[(-.002,0),(-.002,.018),(.006,.0185),(.022,.0175),(.024,.0150),(.024,.0115),(.009,.0110),(.009,0)],at(A,0,0,0),SNV(sx),g,22,35),nut('clip_n',at(A,0,.0085,0),SNV(sx),g,.015,.020,seed)]
    if tail: O.append(tube('clip_wire',[at(A,.006,.020,.012),at(A,.004,.034,.030),at(A,-.010,.040,.036),at(A,-.022,.036,.048),at(A,-.018,.034,.064),at(A,-.030,.030,.068)],.0024,g,8))
    return O
def loops(M):
    g=M['green'];w=M['greenworn'];O=[]
    for i,(F,s) in enumerate(((-.425,.500),(-.152,.522),(.045,.524),(.338,.526),(.617,.525),(.913,.517))):      # six wire loops low on the right side
        A=sM(-1,F,s,0);k=1+.06*nz(Vector((i*3.3,0,0)));O.append(tube('loop',[at(A,.025,-.002,0),at(A,.026,.007,.012),at(A,.027*k,.010,.040),at(A,.019,.013,.068),at(A,0,.014,.080*k),at(A,-.019,.013,.068),at(A,-.026,.010,.040),at(A,-.025,.007,.012),at(A,-.024,-.002,0)],.0042,g,10));O+=[weld('loop',ringpts(at(A,q,.001,0),SNV(-1),.005,10),.006,g,i*2+(q>0),True,k=.3) for q in(.025,-.024)]
    for i,F in enumerate((-.46,-.28,.045,.33,.60)):                                                              # their partners on the shelf, bent and broken
        x=-1.352;z=ZF+(EDGE[-1](F)-ZF)*.18;d=.25+.5*nz(Vector((F*9,1,0)));O.append(tube('loop_low',[V(x,F-.024,z-.004),V(x-.004,F-.025,z+.014),V(x-.014,F-.015,z+.026+.01*d),V(x-.018,F+.006,z+.028+.008*d),V(x-.010,F+.023,z+.013),V(x-.004,F+.025,z-.004)],.0036,M['rust'] if i%2 else g,9))
    for F,s,l in((.457,.160,.045),(-.387,.150,.040),(.448,.440,.042)):                                         # studs
        O.append(rod('stud',sP(-1,F,s,-.002),sP(-1,F,s,l),.0072,w,14));O.append(weld('stud',ringpts(sP(-1,F,s,.002),SNV(-1),.0085,14),.007,g,int(F*50+99),True,k=.3))
    for F0,s0,F1,s1 in((.712,.166,.690,.376),(1.704,.285,1.676,.478)):                                         # two leather-thin steel straps, pinned at both ends
        n=SNV(-1);P=[sP(-1,F0+(F1-F0)*t,s0+(s1-s0)*t,.004+.022*math.sin(math.pi*t)**2*(1+.4*math.sin(5*t))) for t in np.linspace(0,1,14)];O.append(flat('strap',P,.022,.0025,(P[-1]-P[0]).cross(n),g));O+=[lathe('strap_pin',[(-.002,0),(-.002,.007),(.012,.007),(.014,.0095),(.020,.0095),(.022,.006),(.022,0)],sP(-1,F0+(F1-F0)*t,s0+(s1-s0)*t,0),n,w,16,35) for t in(.03,.97)]
    A=sM(-1,1.012,.418,0);O+=[box_at('hook',A,(0,.011,0),(.030,.026,.012),w,.003),box_at('hook',A,(.004,.031,.014),(.024,.012,.040),w,.004),box_at('hook',A,(-.012,.024,.036),(.030,.016,.010),w,.003),box_at('hook',A,(-.012,.012,-.022),(.012,.012,.036),w,.003)]
    A=sM(-1,1.375,.335,0);O+=[box_at('clip_b',A,(.012,.016,.012),(.014,.034,.030),w,.003),box_at('clip_b',A,(-.020,.014,-.014),(.014,.030,.030),w,.003)];O.append(tube('clip_wire',[at(A,.012,.030,.018),at(A,0,.044,.030),at(A,-.022,.040,.022),at(A,-.034,.026,-.002),at(A,-.022,.030,-.022),at(A,-.010,.032,-.006),at(A,.004,.034,.010)],.0026,w,8))
    return O
def left_bits(M):
    g=M['green'];w=M['greenworn'];O=[]
    # V-shaped ledge of the saw's pocket: two strips on edge with a bead of weld under them
    P=[sP(1,1.318,.427,0),sP(1,.834,.527,0),sP(1,.340,.457,0)]
    for a,b,q in((0,1,0),(1,2,1)):
        A_,B_=P[a],P[b]
        if a==1: A_=P[1].lerp(P[2],.02)
        O.append(flat('saw_ledge',[A_+SNV(1)*.0075,A_.lerp(B_,.5)+SNV(1)*.0082,B_+SNV(1)*.0075],.017,.0045,SNV(1),g));O.append(weld('saw_ledge',[A_.lerp(B_,t)+SUV(1)*-.004+SNV(1)*.001 for t in np.linspace(.01,.99,12)],.007,g,40+q,k=.28))
    for F,s,h in((1.256,.306,.016),(.414,.315,.016),(1.17,.420,.010)): O.append(rod('peg',sP(1,F,s,-.002),sP(1,F,s,h),.0070,w,12))
    O+=clamp(M,1,.280,.250,False,1)+[box_at('clip_b',sM(1,.262,.262,0),(0,.014,0),(.016,.030,.034),w,.003)]+clamp(M,1,-.672,.168,True,2)+clamp(M,1,-1.205,.176,True,3)
    for i,F in enumerate((-.612,-.772,-1.146,-1.304)):      # four lugs of the ice-cleat box
        A=sM(1,F,.514,0);O+=[box_at('lug',A,(.013,.017,0),(.012,.038,.034),g,.002),box_at('lug',A,(-.013,.015,.001),(.012,.034,.032),g,.002),box_at('lug',A,(0,.005,0),(.036,.012,.036),g,.002)];O+=[weld('lug',[at(A,x,.002,z) for x,z in((-.020,-.018),(.020,-.018),(.020,.018),(-.020,.018))],.007,g,100+i,True,k=.3)]
    for F in(-1.50,):                                       # bent wire catch on the shelf (one is left, M 11)
        x,z=1.372,ZF+.001;O.append(tube('catch',[V(x,F+.034,z),V(x,F+.034,z+.022),V(x,F+.024,z+.026),V(x,F-.040,z+.008),V(x+.010,F-.052,z+.014),V(x+.012,F-.044,z+.028),V(x,F+.004,z+.040),V(x-.004,F+.024,z+.036)],.0034,w,9));O.append(box_at('catch_foot',mat4(V(x,F+.030,z+.001),X_,F_,Z_),(0,0,0),(.022,.034,.004),w,.001))
    a,b=-1.74,-2.33;O.append(tube('stow_rod',[sP(1,a,.500,-.001),sP(1,a,.500,.030),sP(1,a-.015,.503,.042),sP(1,b+.015,.503,.042),sP(1,b,.500,.030),sP(1,b,.500,-.001)],.0050,g,10));O.append(prism('stow_tray',[(1.330,a-.01),(1.455,a-.01),(1.455,b+.01),(1.330,b+.01)],ZF+.0002,ZF+.0036,mat4((0,0,0),X_,Z_,F_),M['bare'],.0008))
    return O
# ================================================================== glacis: spare links, hooks, plugs
def hook_sd(X,Y,Z,h):
    """tow hook, base plane Y=0, finger points to +Z"""
    P=[(.129,.085),(.115,.119),(.082,.149),(.055,.163),(.004,.164),(-.044,.147),(-.078,.123),(-.104,.106),(-.118,.082),(-.110,.072),(-.080,.068),(-.079,.050),(-.100,.036),(-.102,-.02),(.020,-.02),(.018,.030),(.031,.052),(.030,.080),(.042,.097),(.064,.104),(.092,.094)]      # read in kubinka/09 and 11 (+-6 mm)
    a=poly2(Z,Y,P,.004);w=.0125+.0290*np.clip((.07-Z)/.165,0,1)+.005*np.clip((.04-Y)/.04,0,1);d=smax(a,np.abs(X)-w,.008);d=smax(d,-Y-.004,.002);return d+rough(d.shape,h,201,.0009,.0008,.0004)
def hooks(M,front):
    m=M['greenforge'];g=M['green'];O=[]
    if front: F=[(sx,GM(sx*.543,1.320)) for sx in(1,-1)]
    else: F=[(sx,rl(sx*.484,.235)) for sx in(1,-1)]
    a=sdf_mesh('tow_hook',hook_sd,(-.065,-.012,-.130),(.065,.175,.130),.0030,Matrix(),m,15000)
    for sx,A in F:
        o=a.copy();o.data=a.data.copy();bpy.context.scene.collection.objects.link(o);xf(o,A);O.append(o);O.append(weld('tow_hook',[at(A,x,.004,z) for x,z in((-.036,.024),(-.047,-.040),(-.052,-.090),(-.034,-.106),(.034,-.106),(.052,-.090),(.047,-.040),(.036,.024))],.018,g,130+sx,True,k=.2));O.append(weld('tow_hook2',[at(A,x,.001,z) for x,z in((-.058,-.070),(-.064,-.100),(-.036,-.120),(.036,-.120),(.064,-.100),(.058,-.070))],.016,g,133+sx,k=.22))
        B=A@Matrix.Translation((0 if front else -sx*.014,0,.235));w=M['greenworn']    # spring latch in front of the finger
        O+=[box_at('hook_latch',B,(q*.030,.021,.000),(.009,.046,.040),g,.002) for q in(1,-1)]+[rod('hook_latch_pin',at(B,-.042,.030,0),at(B,.042,.030,0),.0065,w,14),box_at('hook_latch',B,(0,.034,-.006),(.046,.020,.036),w,.005,3),lathe('hook_spring',[(-.020,.007),(-.020,.0115),(.020,.0115),(.020,.007)],at(B,0,.030,0),A.to_3x3()@Vector((1,0,0)),w,18,35,True)]
        O.append(weld('hook_latch',[at(B,x,.001,z) for x,z in((-.038,-.024),(.038,-.024),(.038,.024),(-.038,.024))],.009,g,140+sx,True,k=.26))
    bpy.data.objects.remove(a,do_unlink=True);return O
def spare(M):
    """five links, horn - flat alternating, on six studs"""
    import running as RG
    H,Fl=RG.track_links(M);O=[]
    for o in(H[0],Fl[0]):
        k=20000/ntris([o])
        if k<1: m=o.modifiers.new('d','DECIMATE');m.ratio=k;apply(o,m);p=S.TRACK_PITCH;B=mat4(gP(.470,1.236,.0205),GU,-X_,GN);ends=[]
    for i in range(5):
        for o in(H if i%2 else Fl):
            c=o.copy();c.data=o.data.copy();bpy.context.scene.collection.objects.link(c);c.data.transform(B@Matrix.Translation((0,i*p,0)));c.name='spare_'+o.name.split('.')[0];O.append(c)
    for o in H+Fl: bpy.data.objects.remove(o,do_unlink=True)
    for i in(0,2,4):
        for u in(.192,-.192): q=at(B,u,i*p+.086,0);O+=[rod('spare_stud',q-GN*.022,q+GN*.040,.0072,M['greenworn'],14),nut('spare_nut',q+GN*.0115,GN,M['greenworn'],.024,.013,i+u*9),lathe('spare_washer',[(0,0),(0,.0165),(.003,.0165),(.003,0)],q+GN*.0088,GN,M['trackmetal'],20,35)]
    return O
def glacis_bits(M):
    g=M['green'];O=[]
    for sx in(1,-1):      # armoured plugs over the track adjusters
        c=gP(sx*.778,1.282);O.append(lathe('plug',[(-.030,0),(-.030,.0460),(-.0035,.0460),(-.0005,.0430),(-.0005,.0290),(-.0095,.0270),(-.0095,.0130),(.0095,.0130),(.0110,.0115),(.0110,0)],c,GN,M['greenworn'],44,30));O.append(nut('plug_hex',c+GN*.0090,GN,M['greenworn'],.021,.012,sx))
        o=lathe('nose_lug',[(-.004,0),(-.004,.0265),(.012,.0260),(.022,.0225),(.028,.015),(.0300,0)],Vector((0,0,0)),Vector((0,1,0)),g,40,40);o.data.transform(Matrix.Diagonal((1.75,1,1,1)));xf(o,gM(sx*.752,1.650));O+=[o,weld('nose_lug',[at(gM(sx*.752,1.650),.0475*math.cos(t),.001,.0275*math.sin(t)) for t in np.linspace(0,2*math.pi,22,False)],.008,g,150+sx,True,k=.3)]
    o=prism('nose_strip',rrect(.235,.026,.004),-.001,.009,gM(-.565,1.634),g,.002);O.append(o);O.append(weld('nose_strip',[gP(x-.565,1.634+z,.001) for x,z in rrect(.241,.032,.004)],.009,g,153,True,k=.26))
    return O
# ================================================================== deck
ZH,ZT0,ZT1=1.746,1.737,1.690             # top of the engine hood, transmission cover at its front and rear edge [M 11, 12]
HP=[(0,0),(.40,-.001),(.66,-.003),(.735,-.008),(.785,-.022),(.820,-.047),(.912,ZS:=(RZ-.0005-ZH))]
def hood_z(x,zt):
    x=abs(x);px=[p[0] for p in HP];k=(zt-RZ+.0005)/(ZH-RZ+.0005);return zt+float(np.interp(x,px,[p[1] for p in HP]))*k
FSK=lambda x:S.TURRET_F-math.sqrt(max(0,1.010**2-x*x))
XV=[0,.10,.2,.245,.27,.32,.38,.46,.5,.56,.62,.68,.72,.75,.775,.80,.82,.84,.86,.885,.912]
XV=[-x for x in XV[:0:-1]]+XV
TG=(.268,.462,-.735,-1.612)              # top grilles: |x| from, to, F front, F rear
SG=(.824,.901,-.404,-1.549)              # side grilles in the sloping flank
EHX,EHF,EHR=S.ENGINE_HATCH;F_J=S.DECK_ENGINE[1]
def deck(M):
    g=M['green'];w=M['greenworn'];O=[];n=44;P=[]
    for i in range(n+1):
        R=[]
        for x in XV:
            Fs=FSK(x);u=i/n;u=u*u*.35+u*.65;F=Fs+(F_J+.0015-Fs)*u;k=smooth3((Fs-F)/(.205 if abs(x)<.6 else .245));z=RZ+.0005;R.append(V(x,F,z+(hood_z(x,ZH)-z)*k+.0010*nz(Vector((F*4,x*4,0)))))
        P.append(R)
    o=sheet('hood',P,.012,g,Z_)
    C=[boxo('c',Matrix.Translation(V(sx*(TG[0]+TG[1])/2,(TG[2]+TG[3])/2,ZH)),(TG[1]-TG[0],TG[2]-TG[3],.1),None,.0) for sx in(1,-1)]
    for sx in(1,-1):
        a,b=Vector((sx*SG[0],0,hood_z(SG[0],ZH))),Vector((sx*SG[1],0,hood_z(SG[1],ZH)));d=(b-a);C.append(prism('c',rrect(SG[2]-SG[3],d.length,.018),-.06,.06,mat4((a+b)/2+V(0,(SG[2]+SG[3])/2,0),F_,(d.normalized()).cross(F_)*1,d.normalized()),None,0,0,0))
    C.append(prism('c',rrect(2*EHX-.030,EHF-EHR-.030,.050),-.1,.1,mat4(V(0,(EHF+EHR)/2,ZH),X_,Z_,F_),None,0,0,0));cut(o,*C);O.append(o)
    # rim under the engine hatch, seat of the lid
    r0,r1=rrect(2*EHX-.004,EHF-EHR-.004,.060),rrect(2*EHX-.056,EHF-EHR-.056,.044);o=prism('hatch_seat',r0,-.030,-.0125,mat4(V(0,(EHF+EHR)/2,ZH-.0025),X_,Z_,F_),g,0);cut(o,prism('c',r1,-.1,.1,mat4(V(0,(EHF+EHR)/2,ZH),X_,Z_,F_),None,0,0,0));sm(o,30);O.append(o)
    for sx in(1,-1):
        # grille in the top: frame, long rods, cross bars on edge, louvre slats below
        xa,xb,fa,fb=TG;c=V(sx*(xa+xb)/2,(fa+fb)/2,ZH-.006);A=mat4(c,X_*sx,Z_,F_);o=prism('grille_frame',rrect(xb-xa+.004,fa-fb+.004,.012),-.030,.0085,A,g,.002);cut(o,prism('c',rrect(xb-xa-.020,fa-fb-.020,.008),-.1,.1,A,None,0,0,0));O.append(o)
        for i in range(4): x=(xb-xa-.020)*((i+1)/5-.5);O.append(rod('grille_rod',at(A,x,.0045,-(fa-fb)/2+.007),at(A,x,.0045,(fa-fb)/2-.007),.0042,g,10))
        for i in range(5): f=(fa-fb)*((i+1)/6-.5);O.append(box_at('grille_bar',A,(0,-.0095,f),(xb-xa-.016,.021,.005),g,.001))
        for i in range(6): x=(xb-xa-.020)*((i+.5)/6-.5);O.append(box_at('louvre',A,(x,-.052,0),(.034,.003,fa-fb-.026),g,.0008,2,(math.radians(38),'Z')))
        O+=[box_at('louvre_end',A,(0,-.055,q*((fa-fb)/2-.009)),(xb-xa-.012,.056,.004),g,.0008) for q in(1,-1)]
        # grille in the flank
        a,b=Vector((sx*SG[0],0,hood_z(SG[0],ZH))),Vector((sx*SG[1],0,hood_z(SG[1],ZH)));d=(b-a);L=d.length;d.normalize();nn=Vector((-d.z*sx,0,d.x*sx));fa,fb=SG[2],SG[3];A=mat4((a+b)/2+V(0,(fa+fb)/2,0)-nn*.004,F_,nn,-d)
        o=prism('flank_frame',rrect(fa-fb+.006,L+.006,.020),-.024,.0085,A,g,.002);cut(o,prism('c',rrect(fa-fb-.014,L-.014,.013),-.1,.1,A,None,0,0,0));O.append(o)
        for i in range(4): z=(L-.014)*((i+1)/5-.5);O.append(rod('flank_rod',at(A,-(fa-fb)/2+.005,.0055,z),at(A,(fa-fb)/2-.005,.0055,z),.0038,g,10))
        for i in range(5):      # five cross rods, welded on the hood above the opening and on the frame below it
            f=(fa-fb)*((i+1)/6-.5)*sx;O.append(tube('flank_cross',[at(A,f,.0060,-L/2-.002),at(A,f,.0062,0),at(A,f,.0060,L/2+.003)],.0040,g,8,smooth=False));O+=[weld('flank_cross',[at(A,f+q*.007,.0080,e*(L/2+.002)) for q in(-1,0,1)],.009,g,i*7+e+sx,k=.3) for e in(1,-1)]
        for i in range(4): z=(L-.006)*((i+.5)/4-.5);O.append(box_at('flank_louvre',A,(0,-.045,z),(fa-fb-.020,.003,.032),g,.0008,2,(math.radians(-30),'X')))
        O+=[box_at('flank_end',A,(q*((fa-fb)/2-.0065),-.048,0),(.004,.052,L-.004),g,.0008) for q in(1,-1)]
        # tall welded grab rails on the hood
        x=sx*.687;fa,fb=-1.055,-1.537;p=[V(x,f,hood_z(x,ZH)-.003) for f in(fa,fb)];zt=(1.826,1.809) if sx>0 else (1.827,1.820);h=[t-q.z for t,q in zip(zt,p)];O.append(tube('deck_rail',[p[0],p[0]+Z_*(h[0]-.030),p[0]+Z_*(h[0]-.008)-F_*.008,p[0]+Z_*h[0]-F_*.032,(p[0]+p[1])/2+Z_*(sum(h)/2-.003)+X_*.002,p[0].lerp(p[1],.80)+Z_*(h[1]-(.012 if sx>0 else .001))+X_*.003,p[1]+Z_*(h[1]+.001)+F_*.032,p[1]+Z_*(h[1]-.008)+F_*.008,p[1]+Z_*(h[1]-.034),p[1]],.0105,g,14));O+=[weld('deck_rail',ringpts(q+Z_*.005,Z_,.013,18),.010,g,160+k+sx,True,k=.24) for k,q in enumerate(p)]
        # covers of the oil fillers with two bolts
        A=mat4(V(sx*.745,-1.275,hood_z(.745,ZH)-.002),X_*sx,Z_,F_);O.append(prism('oil_cover',rrect(.100,.190,.016),-.002,.0115,A,g,.0025));O+=[nut('oil_cover_b',at(A,0,.0112,q),Z_,w,.022,.010,q*30+sx) for q in(.068,-.068)]
    # joint of hood and transmission cover, three hinges
    P=[[V(x,F_J+dF,hood_z(x,ZH)-.0005+dz) for x in XV] for dF,dz in((.030,.0035),(.012,.0042),(-.004,.0036))];
    for x in(-.56,0,.56):
        z=ZH-.004;O+=[box_at('deck_hinge',mat4(V(x,F_J+.034,z+.0055),X_,F_,Z_),(0,0,0),(.120,.058,.010),g,.002),box_at('deck_hinge',mat4(V(x,F_J-.034,z+.0010),X_,F_,Z_),(0,0,0),(.120,.054,.010),g,.002)]
        O+=[rod('deck_knuckle',V(x+(k-1.5)*.030-.0145,F_J,z+.0115),V(x+(k-1.5)*.030+.0145,F_J,z+.0115),.0095,g,18) for k in range(4)]
    return O+trans(M)
def mesh_panel(name,fn,w,l,pitch,r,mat):
    """woven diamond wire over the surface fn(a,b), 0<=a<=w, 0<=b<=l; two families of zigzag wires that cross over and under"""
    bm=bmesh.new();d=pitch/math.sqrt(2);n1=int((w+l)/pitch)
    def wire(P):
        R=[]
        for i,p in enumerate(P):
            t=(P[min(i+1,len(P)-1)]-P[max(i-1,0)]).normalized();u=t.cross(Z_).normalized();v=u.cross(t);R.append([bm.verts.new(p+u*r*c+v*r*s) for c,s in((1,0),(0,1),(-1,0),(0,-1))])
        for A,B in zip(R,R[1:]):
            for k in range(4): bm.faces.new((A[k],A[(k+1)%4],B[(k+1)%4],B[k]))
        bm.faces.new(R[0]);bm.faces.new(R[-1])
    for q in(0,1):
        for i in range(1,n1+1):
            c=i*pitch;a0,b0=(min(c,w),max(0,c-w));a1,b1=(max(0,c-l),min(c,l));L=math.hypot(a1-a0,b1-b0)
            if L<pitch: continue
            k=max(2,int(L/(pitch*.7072)));P=[]
            for j in range(k+1):
                t=j/k;a,b=a0+(a1-a0)*t,b0+(b1-b0)*t;P.append(fn(a if q==0 else w-a,b)+Z_*(r*.8*(1 if (i+j+q)%2 else -1)))
            wire(P)
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,60)
def trans(M):
    """domed cover over the fan: sheet with a five-panel wire mesh opening, hinged at the rear on two long piano hinges. XR: the six ribs of 340 as read in kubinka/12, less 8 mm for the camera (the opening sits 25 mm to the left; the drawing has +-.705)"""
    g=M['green'];O=[];hx,ff,fr=S.DECK_MESH;XR=(-.656,-.400,-.135,.132,.424,.705);xa,xb=XR[0],XR[-1];xm=(xa+xb)/2;hx=(xb-xa)/2;F0,F1=F_J-.0025,-2.246;P=[];Fs=[F0,F0-.02]+list(np.linspace(F0-.06,fr+.005,16))
    prof=[(F,ZT0+(ZT1-ZT0)*(F-F0)/(fr-F0)) for F in Fs]+[(-2.180,1.6865),(-2.196,1.679),(-2.212,1.666),(-2.226,1.649),(-2.237,1.632),(-2.243,1.614)]
    for F,zt in prof:
        R=[]
        for x in XV:
            z=hood_z(x,zt) if zt>RZ+.03 else hood_z(x,RZ+.03)+zt-RZ-.03;z=max(z,min(zt,RZ+.0010) if F>-2.2 else 0);R.append(V(x,F,z+.0012*nz(Vector((F*5,x*5,2)))))
        P.append(R)
    o=sheet('fan_cover',P,.010,g,Z_)
    C=[boxo('c',Matrix.Translation(V(xm,(ff+fr)/2,1.72)),(2*hx,ff-fr,.12),None,0),prism('c',[(-.031,-.02),(.026,-.02),(.022,.030),(.006,.046),(-.018,.046),(-.030,.036)],-.2,.2,mat4(V(.020,-2.24,1.632),X_,F_,Z_),None,0,0,0),boxo('c',Matrix.Translation(V(-.066,-2.262,1.620)),(.046,.06,.050),None,0)];cut(o,*C);O.append(o)
    zs=lambda F:ZT0+(ZT1-ZT0)*(F-F0)/(fr-F0)
    up_=lambda F:zs(F)+.025*math.sin(math.pi*max(0,min(1,(ff-F)/(ff-fr))))**.8
    # wire mesh, bulging between the ribs
    for i in range(5):
        x0=XR[i];w0=XR[i+1]-x0;fn=lambda a,b,x0=x0,w0=w0:V(x0+a,ff-b*(ff-fr),0)+Z_*(up_(ff-b*(ff-fr))-.003+.010*math.sin(math.pi*max(0,min(1,a)))) if 0 else V(x0+a,ff-b,up_(ff-b)-.002+.009*math.sin(math.pi*max(0,min(1,a/w0)))*math.sin(math.pi*max(0,min(1,b/(ff-fr)))))
        O.append(mesh_panel('fan_mesh',fn,w0,ff-fr,.0125,.00095,M['bare']))
    # frame strips and the six arched ribs
    for F in(ff+.012,fr-.010): O.append(flat('mesh_frame',[V(x,F,zs(F)+.0030+.0012*nz(Vector((x*9,F,1)))) for x in np.linspace(xa-.020,xb+.020,30)],.034,.004,F_,g))
    for i in range(6):
        x=XR[i];O.append(flat('mesh_rib',[V(x+.003*nz(Vector((i,0,0))),ff+.030,zs(ff)+.0050)]+[V(x,F,up_(F)+.0048) for F in np.linspace(ff,fr,14)]+[V(x,fr-.026,zs(fr)-.0005)],.036,.0045,X_,g));O.append(weld('mesh_rib',[V(x+q,fr-.026,zs(fr)-.001) for q in np.linspace(-.024,.024,5)],.010,g,170+i,k=.24))
    # two transverse shutters under the mesh, hung from the cover
    for i in range(6):
        F=ff-.04-i*(ff-fr-.08)/5;O.append(box_at('shutter',mat4(V(xm,F,1.640),X_,F_,Z_),(0,0,0),(2*hx+.02,.074,.003),g,.0008,2,(math.radians(42),'X')))
    for sx in(1,-1): O.append(box_at('shutter_side',mat4(V(xm+sx*(hx+.012),(ff+fr)/2,1.652),X_,F_,Z_),(0,0,0),(.004,ff-fr+.02,.074),g,.0008))
    return O
def deck_hatch(M):
    g=M['green'];w=M['greenworn'];O=[];A=mat4(V(0,(EHF+EHR)/2,ZH-.0145),X_,Z_,F_);o=prism('hatch',rrect(2*EHX-.008,EHF-EHR-.008,.055,6),.0025,.0185,A,g,.0025);grid(o,.06);wobble(o,.0010,6,5);sm(o,30);O.append(o)
    for x in(.150,-.150):
        O.append(rod('hatch_knuckle',V(x-.020,EHR-.012,ZH+.0085),V(x+.020,EHR-.012,ZH+.0085),.0090,g,18));O.append(box_at('hatch_leaf',mat4(V(x,EHR+.020,ZH+.0065),X_,F_,Z_),(0,0,0),(.038,.062,.007),g,.0015))
    p=V(.0,EHF-.060,ZH+.004);O+=[lathe('hatch_lock',[(-.001,0),(-.001,.026),(.006,.026),(.008,.024),(.008,.014),(.020,.013),(.022,.011),(.022,0)],p,Z_,w,28,32),box_at('hatch_lock',mat4(p+Z_*.024,X_,F_,Z_),(0,0,0),(.050,.013,.010),w,.003,3),rod('hatch_key',p+X_*.060-Z_*.001,p+X_*.060+Z_*.022,.0055,M['bare'],12)]
    O.append(box_at('hatch_tongue',mat4(p-Z_*.030+F_*.020,X_,F_,Z_),(0,0,0),(.022,.060,.007),w,.002));O.append(rod('hatch_shaft',p-Z_*.036,p+Z_*.002,.007,w,14));return O
# ================================================================== rear
_q=(S.BELLY_REAR[0]-S.REAR_KNEE[0],S.BELLY_REAR[1]-S.REAR_KNEE[1]);LEN_RL=math.hypot(*_q);ld=(_q[0]/LEN_RL,_q[1]/LEN_RL);ln=(ld[1],-ld[0]);LN,LD=V(0,*ln),V(0,*ld)
def rl(x,s,h=0): return mat4(V(x,S.REAR_KNEE[0]+ld[0]*s+ln[0]*h,S.REAR_KNEE[1]+ld[1]*s+ln[1]*h),-X_,LN,-LD)@Matrix.Rotation(math.pi,4,'Y')       # frame on the lower rear plate: y out, z DOWN the plate (the hooks' fingers point down)
RHX,RHS,RHR=-.038,.452,.279              # round hatch: middle (x, s) and radius [M 12]; 16 mm taken off the raw reading: bolts, steps, hinges and exhausts of both sides show that this camera sees the plate that much to the left
SJ=.9655                                 # lower edge of the upper rear plate; below it one sees the thickness of the lower one
def soft(P,n=2):
    """rounds the corners of a weld's path (Chaikin, ends kept)"""
    P=[Vector(p) for p in P]
    for _ in range(n): P=[P[0]]+[q for a,b in zip(P,P[1:]) for q in(a.lerp(b,.25),a.lerp(b,.75))]+[P[-1]]
    return P
def rear(M):
    g=M['green'];w=M['greenworn'];O=[]
    # upper plate lies between the side plates, 45 mm, bolted; lower part narrow between the vertical sides
    inn=lambda P,t:(P[0]-P[1]*t,P[1]);gap=.0030
    a=clip('rear_up',[RU,flipped(inn(RU,S.T_REAR_UP)),inn(SL,RV+gap),inn(SR,RV+gap),up(1.6085),dn(kP(0,SJ+.0012).z)],g)
    for sx in(1,-1): cut(a,clip('c',[up(SZ-.002),dn(.5),fw(-2.2),bk(-3.4),lt(2.2) if sx>0 else rt(-2.2),rt(LX-RV-gap) if sx>0 else lt(-(LX-RV-gap))]))
    C=[cyl(kP(RHX,RHS),RN,RHR+.0022,-.0205,.1,96),cyl(kP(RHX,RHS),RN,RHR-.034,-.1,.1,96)]
    for sx in(1,-1): C.append(cyl(kP(sx*.500,.505),RN,.074,-.1,.1,40))
    cut(a,*C);plate(a,.0018,(.05,.05,.05),.0011,.0012);flamecut(a,inn(SL,RV+gap)[0],SL[1],size=.008,amp=.0014,across=RN,seed=5);flamecut(a,inn(SR,RV+gap)[0],SR[1],size=.008,amp=.0014,across=RN,seed=6);O.append(a)
    b=clip('rear_low',[RL,flipped(inn(RL,S.T_REAR_LOW)),(kP(0,0,-.0005),RU[1]),(kP(0,SJ+.0022),V(0,*rd)*-1) if 0 else inn(RU,.0005),lt(LX-S.T_SIDE_LOW-.001),rt(-(LX-S.T_SIDE_LOW-.001)),dn(BZ+.0005)],g);O.append(plate(b,.0020,(.05,.05,.05),.0011,.0012))
    for sx in(1,-1):
        L=[V(sx*(LX-S.T_SIDE_LOW-.002),S.REAR_KNEE[0]+ld[0]*s+ln[0]*.001,S.REAR_KNEE[1]+ld[1]*s+ln[1]*.001) for s in np.linspace(.01,LEN_RL-.02,18)];O+=coarse('rear_low_side',L,.022,g,2,LN,60+sx)
    O.append(weld('rear_belly',[V(x,S.BELLY_REAR[0]-.004,BZ-.001) for x in(-LX+.06,0,LX-.06)],.018,g,66,k=.24))
    # angle irons behind the plate that take its bolts
    for sx in(1,-1): O.append(box_at('rear_angle',kM(sx*.80,.55,-S.T_REAR_UP-.0065),(0,0,0),(.16,.012,.012),g,.001))
    def bolt(x,s,k=0,up=0):
        O.append(nut('rear_bolt',kP(x,s,up-.0005),RN,w,.0410,.0190,k*1.7+x*3,.0022))
        if up: O.append(rod('rear_shank',kP(x,s,-.004),kP(x,s,up+.002),.0135 if up<.01 else .0150,w,20))
    for i,x in enumerate((-.835,-.511,-.341,-.169,0,.169,.341,.511,.835)): bolt(x,.924,i,{2:.015,6:.006}.get(i,0))      # three or four of them are not screwed home
    for sx in(1,-1):
        for i,(x,s) in enumerate(((.853,.545),(1.004,.544),(1.154,.542),(1.100,.438),(1.030,.316),(.884,.066),(.853,.739))): bolt(sx*x,s,i+9,.012 if sx<0 and i in(1,2) else 0)
        # forked brackets near the upper corners
        A=kM(.950 if sx>0 else -.960,.148);o=box_at('rear_fork',A,(0,.017,0),(.048,.036,.078),g,.003);cut(o,boxo('c',A@Matrix.Translation((0,.032,0)),(.012,.030,.2),None,0),boxo('c',A@Matrix.Translation((0,.032,.018)),(.1,.022,.011),None,0));O.append(o);O.append(weld('rear_fork',[at(A,x,.001,z) for x,z in((-.027,-.042),(.027,-.042),(.027,.042),(-.027,.042))],.009,g,70+sx,True,k=.26))
        # long hinges of the fan cover: leaf on the plate with five open knuckles, cover's knuckles between
        xa,xb=(.435,.843);s=.044;A=kM(sx*(xa+xb)/2,s+.022,0);o=prism('fan_hinge',rrect(xb-xa,.052,.004),-.001,.008,A,g,.0018);O.append(o);O.append(weld('fan_hinge',[at(A,x,.001,-.027) for x in np.linspace(-(xb-xa)/2+.004,(xb-xa)/2-.004,14)],.012,g,74+sx,k=.24));N=9;d=(xb-xa)/N
        for k in range(N):
            x=sx*(xa+d*(k+.5));q=kP(x,s-.008,.0065);q2=kP(x,s+.000,.004)
            if k%2==0: O.append(rod('fan_knuckle',q-X_*(d/2-.0012),q+X_*(d/2-.0012),.0098,g,18));O.append(box_at('fan_knuckle',kM(x,s+.002,.0045),(0,0,0),(d-.0024,.0085,.022),g,.001))
            else: O.append(rod('fan_knuckle_b',q-X_*(d/2-.0012),q+X_*(d/2-.0012),.0080,w,18));O.append(box_at('fan_knuckle_b',kM(x,s-.018,.0015),(0,0,0),(d-.004,.007,.018),g,.001))
        # hinges on which the plate swings out
        A=kM(.671 if sx>0 else -.664,1.000);O+=[rod('plate_hinge',at(A,-.052+k*.0355,.019,0),at(A,-.018+k*.0355,.019,0),.0165,g,22) for k in range(3)]+[rod('plate_hinge_pin',at(A,-.060,.019,0),at(A,.062,.019,0),.0085,w,14),prism('plate_hinge',[(-.046,.004),(.044,.004),(.043,.040),(.024,.086),(-.004,.112),(-.034,.112),(-.046,.092)],-.001,.0085,A,g,.003,3),box_at('plate_hinge',A,(0,.0105,.010),(.034,.013,.026),g,.004),box_at('plate_hinge',A,(-.035,.004,-.018),(.034,.026,.034),g,.004),box_at('plate_hinge',A,(.036,.004,-.018),(.034,.026,.034),g,.004)]
        O+=[weld('plate_hinge',soft([at(A,x-d,.001,z+d*.6) for x,z in((-.049,.022),(-.054,.050),(-.052,.082),(-.040,.108),(-.012,.117))]),r,g,78+sx+k,k=.34) for k,(d,r) in enumerate(((0,.016),(.011,.018),(.022,.015)))]+[weld('plate_hinge2',soft([at(A,x+.002,.002,z) for x,z in((-.008,.116),(.026,.089),(.046,.042),(.048,.008))]),.009,g,80+sx,k=.26)]      # the thick lump sits on the vehicle's left side of BOTH hinges
        O+=exhaust(M,sx)
    # drip pipes: two J-shaped tubes out of the slot in the fan cover
    for sx,xe in((1,.764),(-1,-.805)):
        x0=-.066+sx*.0115;h=.0105;P=[kP(x0,-.012,.006),kP(x0,.030,h),kP(x0,.080,h),kP(x0+sx*.010,.118,h),kP(x0+sx*.038,.144,h),kP(x0+sx*.085,.1535,h)]+[kP(x,.1545+(.011 if sx>0 else .004)*min(1,abs(x)/.6)+.002*nz(Vector((x*5,0,0))),h) for x in np.linspace(x0+sx*.16,xe,6)];O.append(tube('drip_pipe',P,.0098,g,14));O.append(rod('drip_bore',P[-1]-X_*sx*.002,P[-1]+X_*sx*.0006,.0066,M['black'],14))
        for x in(.22,.45,.68): O.append(weld('drip_pipe',[kP(sx*x+q,.1645,.002) for q in(-.012,0,.012)],.009,g,int(x*50)+sx+90,k=.26))
    O.append(box_at('stop_lamp',mat4(V(.018,-2.195,1.632),X_,F_,Z_),(0,0,0),(.052,.050,.050),M['black'],.006,3));O.append(box_at('stop_glass',mat4(V(.018,-2.221,1.634),X_,F_,Z_),(0,0,0),(.040,.006,.034),M['glass'],.002))
    # knuckles of the round hatch that stay on the plate, on a welded foot
    A=kM(RHX-.0015,.763);O.append(prism('hatch_foot',[(-.108,.040),(.108,.040),(.113,.006),(.098,-.012),(-.080,-.012),(-.100,.002)],-.001,.014,A,g,.006,3));O.append(weld('hatch_foot',soft([at(A,x,.0015,z) for x,z in((-.113,.038),(-.110,.014),(-.102,-.002),(-.078,-.017),(.040,-.018),(.100,-.017),(.117,.002),(.114,.038))]),.013,g,86,k=.24))
    for k in(-1.5,.5,2.5): O.append(rod('rear_hatch_eye',at(A,k*.0355-.0165,.021,.056),at(A,k*.0355+.0165,.021,.056),.0205,g,24));O.append(box_at('rear_hatch_eye',A,(k*.0355,.012,.030),(.0320,.022,.044),g,.003))
    O.append(rod('rear_hatch_pin',at(A,-.108,.021,.056),at(A,.110,.021,.056),.0090,w,16))
    return O+hooks(M,False)
def exhaust(M,sx):
    g=M['green'];w=M['greenworn'];O=[];A=kM(sx*.500,.667);tp=.497                  # local: x across, y out, z up the plate; z=0 lower edge of the flange
    def f(X,Y,Z,h):
        x=np.abs(X);fl=np.where(Z>tp-.143,np.sqrt(X*X+np.maximum(Z-(tp-.143),0)**2)-.143,x-.143);fl=smax(fl,-Z,.004);d=smax(smax(fl,Y-.0155,.003),.0-Y,.001)
        cr=np.where(Z<.305,.081+.31*(.305-Z),.081)                                             # crest line: rises towards the mouth
        cr=cr-.0-.110*np.clip((Z-.250)/.17,0,1.15)**2.2
        hw=.099-.004*np.clip((.2-Z)/.3,0,1);yy=np.maximum(Y-(cr-hw),0);dm=np.sqrt(X*X+yy*yy)-hw;zz=np.maximum(Z-.330,0);dm=smax(dm,(np.sqrt(X*X+(zz*1.02)**2+(np.maximum(Y,0)*.55)**2)-.099),.02)
        end=-(Z+.062*np.clip(Y/.19,0,1.2)-.0);dm=smax(dm,end,.004);dm=np.maximum(dm,-Y)
        inn_=smax(dm+.010,-1+0*Z,.001);o=smin(d,dm,.009+.012*np.clip((.10-Z)/.10,0,1))                # hollow
        dm2=np.sqrt(X*X+yy*yy)-hw+.0135;dm2=smax(dm2,(np.sqrt(X*X+(zz*1.02)**2+(np.maximum(Y,0)*.55)**2)-.0855),.02);o=smax(o,-np.maximum(dm2,Z-.235),.003)
        return o+rough(o.shape,h,300+sx,.0005,.0003,.0002)
    o=sdf_mesh('exhaust_cover',f,(-.150,-.004,-.085),(.150,.215,.505),.0036,A,g,34000);O.append(o)
    for q in(1,-1):
        for s in(.327,.444,.564): O.append(nut('exhaust_bolt',at(A,q*.103,.0150,.667-s),RN,w,.0300,.0145,s*20+q,.0018))
    if sx>0: O.append(nut('exhaust_bolt',at(A,.0,.0150,.667-.213),RN,w,.0300,.0145,.4,.0018))
    else: O.append(lathe('exhaust_hole',[(0,0),(0,.0095),(.0006,.0095),(.0006,0)],at(A,0,.0153,.667-.213),RN,M['black'],24))
    # pipe: painted silver, thin and torn at the rim
    p=lambda s,h,x=0:kP(sx*.500+x,s,h);O.append(pipe('exhaust_pipe',[p(.455,-.120),p(.500,-.030),p(.560,.035),p(.640,.072),p(.700,.093),p(.757,.1085)],.0590,.0022,M['alu'],44,.006,.005,5+sx));return O
def rear_hatch(M):
    g=M['green'];w=M['greenworn'];O=[];A=kM(RHX,RHS);o=lathe('rear_hatch',[(-.0190,0),(-.0190,RHR),(-.0015,RHR),(.0002,RHR-.0018),(.0002,0)],at(A,0,0,0),RN,g,120,24);grid(o,.045);wobble(o,.0009,6,15);sm(o,30);C=[]
    for a in(-46,-137): t=math.radians(a);C.append(cyl(at(A,-.235*math.cos(t),0,.235*math.sin(t)),RN,.0125,-.05,.05,28))
    cut(o,*C);O.append(o)
    for a in(42,-2,176,132): t=math.radians(a);O.append(nut('rear_hatch_bolt',at(A,-.235*math.cos(t),-.0005,.235*math.sin(t)),RN,w,.0410,.0190,a,.0022))
    B=kM(RHX+.012,.280);O.append(tube('rear_hatch_handle',[at(B,-.088,.006,-.004),at(B,-.072,.006,-.002),at(B,-.062,.012,.004),at(B,-.054,.034,.012),at(B,-.044,.040,.014),at(B,.044,.040,.014),at(B,.056,.034,.010),at(B,.062,.012,.000),at(B,.074,.006,-.006),at(B,.088,.006,-.006)],.0062,g,12));O.append(prism('rear_hatch_wedge',[(-.022,0),(.022,0),(.014,.026),(-.018,.020)],-.001,.018,kM(RHX+.020,.252),g,.003))
    A=kM(RHX-.0015,.763)
    O.append(prism('rear_hatch_leaf',[(-.102,.076),(.102,.076),(.098,.122),(.060,.143),(-.064,.143),(-.100,.124)],-.001,.012,A,g,.004,3))
    for k in(-2.5,-.5,1.5): O.append(rod('rear_hatch_lug',at(A,k*.0355-.0165,.021,.056),at(A,k*.0355+.0165,.021,.056),.0205,g,24));O.append(box_at('rear_hatch_lug',A,(k*.0355,.012,.080),(.0320,.022,.034),g,.003))
    O.append(weld('rear_hatch_lug',[at(A,x,.0015,z) for x,z in((-.107,.078),(-.104,.112),(-.066,.133),(.062,.133),(.102,.114),(.107,.078))],.011,g,97,k=.26));return O
# ================================================================== drums
DR,DX,DZ=S.DRUM_D/2,S.DRUM_C[0][0],S.DRUM_C[0][2];_d=[(c[1]+S.DRUM_L/2,c[1]-S.DRUM_L/2) for c in S.DRUM_C]      # left rear, right rear, right front
def drum(M,sx,F0,F1,cap_f,strapF,seed):
    """rolled sheet drum lying along the side: seams, recessed heads with a flat handle, filler, two straps down to bolted brackets"""
    g=M['green'];w=M['greenworn'];O=[];L=(F0-F1);c=V(sx*DX,(F0+F1)/2,DZ);h=L/2
    P=[(-h+.007,0),(-h+.0072,DR*.5),(-h+.0085,DR-.012),(-h+.006,DR-.0065),(-h+.001,DR-.0052),(-h-.0005,DR-.0030),(-h+.001,DR-.0004),(-h+.006,DR+.0004),(-h+.012,DR-.0012),(-h+.016,DR-.0020),(h-.016,DR-.0020),(h-.012,DR-.0012),(h-.006,DR+.0004),(h-.001,DR-.0004),(h+.0005,DR-.0030),(h-.001,DR-.0052),(h-.006,DR-.0065),(h-.0085,DR-.012),(h-.0072,DR*.5),(h-.007,0)]
    o=lathe('drum',P,c,F_,g,88,34);grid(o,.045);wobble(o,.0022,4.5,seed);wobble(o,.0007,17,seed+1);sm(o,38)
    for k in range(5): t=rng.uniform(-.7,1.6);n=Vector((sx*math.cos(t),0,math.sin(t)));dent(o,c+F_*rng.uniform(-h*.8,h*.8)+n*DR,rng.uniform(.05,.10),rng.uniform(.002,.005),-n)
    O.append(o);t=math.radians(12);n=Vector((sx*math.cos(t),0,math.sin(t)));O.append(weld('drum_seam',[c+F_*q+n*(DR-.0026) for q in np.linspace(-h+.02,h-.02,20)],.0075,g,seed+3,k=.3))
    for e in(1,-1):
        hl=.066 if e<0 else .044
        O.append(weld('drum_head',ringpts(c+F_*e*(h-.0085),F_,DR-.0105,60),.0060,g,seed+5+e,True,k=.4));q=c+F_*e*(h-.0070);O.append(flat('drum_handle',[q+X_*(hl+.026)+F_*e*.0022,q+X_*hl+F_*e*.0022,q+X_*(hl-.004)+F_*e*.026,q-X_*(hl-.004)+F_*e*.026,q-X_*hl+F_*e*.0022,q-X_*(hl+.026)+F_*e*.0022],.024,.0042,Z_,g,.006))
        for r in(1,-1): O.append(weld('drum_handle',[q+X_*r*(hl+.028)+Z_*d+F_*e*.001 for d in(-.013,0,.013)],.010,g,seed+9+r,k=.24))
    p=V(sx*DX,cap_f,DZ+DR-.003);O+=[lathe('drum_neck',[(-.004,0),(-.004,.0330),(.003,.0335),(.006,.0290),(.013,.0290),(.013,0)],p,Z_,g,32,32),nut('drum_cap',p+Z_*.0125,Z_,w,.044,.012,seed)]
    for i,F in enumerate(strapF):
        # strap: from the anchor at the roof edge over the drum, tangent down to the bracket's lug, ends in a threaded bar
        C=V(sx*DX,F,DZ);on=lambda a,r:C+Vector((sx*math.cos(a),0,math.sin(a)))*r;r=DR+.0022;an=sP(sx,F,.052,.012);lug=V(sx*1.392,F,1.330)
        def tang(p,s): v=p-C;d=math.hypot(v.x,v.z);b=math.atan2(v.z,v.x*sx);return b+s*math.acos(min(1,r/d))
        a0,a1=tang(an,-1),tang(lug,1);a0=a0 if a0>a1 else a0+2*math.pi;O.append(flat('drum_strap',[an]+[on(a,r) for a in np.linspace(a0,a1,44)]+[on(a1,r).lerp(lug,.55)],.034,.0022,F_,g))
        q=on(a1,r).lerp(lug,.52);d=(lug-q).normalized();O+=[box_at('strap_joint',mat4(q,F_,d.cross(F_),d),(0,.003,0),(.034,.008,.030),g,.002),rod('strap_bolt',q-d*.010,lug+d*.062,.0060,w,14),nut('strap_nut',lug+d*.0055,d,w,.022,.014,i+seed),nut('strap_nut',lug+d*.0200,d,w,.022,.009,i+1+seed)]
        O.append(box_at('strap_anchor',sM(sx,F,.052),(0,.006,0),(.046,.016,.034),g,.003));O.append(rod('strap_anchor_pin',at(sM(sx,F,.052),-.030,.0125,0),at(sM(sx,F,.052),.030,.0125,0),.0055,w,12))
        # bracket: forged leg from the armour to the belly of the drum, with the lug that takes the bolt
        f=sP(sx,F-.004,.488,0);tp=on(math.radians(-63),DR+.0055);mid=f.lerp(tp,.62);O.append(flat('drum_leg',[sP(sx,F-.004,.530,.0045),f+SNV(sx)*.006,mid,tp+Vector((sx*.004,0,-.004)),on(math.radians(-75),DR+.0052),on(math.radians(-92),DR+.0050)],.032,.0095,F_,w if seed%2 else g,.012));O.append(box_at('drum_lug',mat4(mid.lerp(lug,.62)-Z_*.0,(lug-mid).normalized(),F_,(lug-mid).normalized().cross(F_)),(0,0,0),((lug-mid).length*.92,.044,.008),g,.002));O.append(weld('drum_leg',[sP(sx,F-.004+a,.512+b,.002) for a,b in((-.019,-.024),(.019,-.024),(.019,.022),(-.019,.022))],.011,g,seed+20+i,True,k=.24))
        up2=sP(sx,F,.140,0);O.append(box_at('drum_rest',sM(sx,F+.030,.262),(0,.0075,0),(.030,.0190,.110),g,.003))
    return O
def drums(M): return drum(M,1,*_d[0],-1.905,(-1.700,-2.186),1)+drum(M,-1,*_d[2],-1.270,(-.750,-1.236),2)+drum(M,-1,*_d[1],-1.500,(-1.690,-2.175),3)
# ==================================================================
HP_=V(0,EHR-.012,ZH+.0085);RP_=kM(RHX-.0015,.763)@Vector((0,.021,.056))
PIVOTS={'deck_hatch':((0,-HP_.y,HP_.z),(1,0,0)),'rear_hatch':((RP_.x,-RP_.y,RP_.z),(-1,0,0))}
def rails(M):
    O=[]
    for i,(sx,a,b,s) in enumerate(((1,1.241,.758,.172),(1,.692,.211,.175),(1,.106,-.400,.108),(1,-.489,-.948,.104),(-1,1.285,.784,.176),(-1,.112,-.394,.092))): O+=rail(M,sx,a,b,s,seed=200+i*3)
    return O
def hull_fit(M):
    O=[]
    for f in(fenders,lambda M:lamp(M,1)+lamp(M,-1)+horn(M),rails,toolbox,longbox,loops,left_bits,lambda M:hooks(M,True),spare,glacis_bits): O+=f(M);park()
    return O
@fast
def build(M):
    G={}
    for n,f in(('hull_fit',hull_fit),('deck',deck),('deck_hatch',deck_hatch),('rear',rear),('rear_hatch',rear_hatch),('drums',drums)): G[n]=f(M);park()
    return G
