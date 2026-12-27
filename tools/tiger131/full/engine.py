"""Maybach HL 230 P45 as fitted in Tiger 131 today, and the engine bay round it.  Groups: engine, bay, and the repeated part fan (layout()).
Numbers written as e(...) are engine.md values converted into the spec.py frame (+0.152 F, +0.022 z, SPEC.md section 1); all other numbers are spec-frame values,
most of them read back from photos 04/05, 04/07, 04/10, 04/15 through their solved cameras."""
from lib import *
import spec as S
import mats2
from mathutils.geometry import tessellate_polygon
from skimage.measure import marching_cubes
from scipy.ndimage import zoom
A_=lambda v:np.array(v,float)
e=lambda x,F,z:(x,F+.152,z+.022)                      # engine.md -> spec.py frame
def nrm(v): v=A_(v);return v/np.linalg.norm(v)
def basis(a,up=None):
    """u,w,a : two unit vectors across the axis a; u points as far as possible along `up`"""
    a=nrm(a);up=A_(up) if up is not None else (A_((0,0,1)) if abs(a[2])<.9 else A_((0,1,0)));u=nrm(up-a*(up@a));return u,np.cross(a,u),a
# ================================================================= light mesh kit: numpy parts in (x,F,z), merged per key into one object
class Kit:
    def __init__(s,M): s.M=M;s.P={}
    def put(s,key,mat,v,f,ang=32,lo=None):
        """key names the merged object; v (n,3) in (x,F,z); f list of arrays (k,3) and (k,4)"""
        v=A_(v).reshape(-1,3)*[1,-1,1];f=[np.asarray(q,int) for q in f if len(q)]
        vol=0
        for q in f:
            t=q[:,:3] if q.shape[1]==3 else np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]]);c=v.mean(0);vol+=np.einsum('ij,ij->i',v[t[:,0]]-c,np.cross(v[t[:,1]]-c,v[t[:,2]]-c)).sum()
        if vol<0: f=[q[:,::-1] for q in f]
        r=s.P.setdefault((key,mat,ang),dict(v=[],f=[],n=0,lo=lo));r['v'].append(v);r['f']+=[q+r['n'] for q in f];r['n']+=len(v)
    def out(s):
        o=[]
        for (k,m,ang),r in s.P.items():
            o.append(mesh(k,np.concatenate(r['v']),r['f'],s.M[m],ang))
            if r['lo'] is not None: o[-1]['lo']=r['lo']
        s.P={};return o
def mesh(name,v,f,mat,ang):
    me=bpy.data.meshes.new(name);me.vertices.add(len(v));me.vertices.foreach_set('co',v.astype('f4').ravel());n=sum(q.size for q in f);me.loops.add(n);me.loops.foreach_set('vertex_index',np.concatenate([q.ravel() for q in f]).astype('i4'))
    c=np.concatenate([np.full(len(q),q.shape[1]) for q in f]);me.polygons.add(len(c));me.polygons.foreach_set('loop_start',np.concatenate([[0],np.cumsum(c)[:-1]]).astype('i4'));me.update(calc_edges=True)
    o=link(bpy.data.objects.new(name,me),mat);sm(o,ang);return o
def strip(n,m,closed=True,wrap=False,off=0):
    """quads of n rings of m points"""
    i=np.arange(n if wrap else n-1)[:,None];j=np.arange(m if closed else m-1)[None];i2=(i+1)%n;j2=(j+1)%m;return (off+np.stack([i*m+j+0*i2,i*m+j2,i2*m+j2,i2*m+j+0*j2],-1)).reshape(-1,4)
def loft(R,cap=True,wrap=False):
    """R (n,m,3): closed rings -> v,f"""
    R=A_(R);n,m=R.shape[:2];v=R.reshape(-1,3);f=[strip(n,m,True,wrap)]
    if cap and not wrap:
        c0,c1=R[0].mean(0),R[-1].mean(0);v=np.vstack([v,c0,c1]);j=np.arange(m);k=(j+1)%m;f.append(np.concatenate([np.stack([k,j,0*j+n*m],1),np.stack([(n-1)*m+j,(n-1)*m+k,0*j+n*m+1],1)]))
    return v,f
def LA(prof,p,a,seg=24,mod=None,up=None,rot=0):
    """lathe: prof [(t,r[,weight])] along a from p; mod(theta) scales the radius by 1+weight*mod"""
    u,w,a=basis(a,up);th=np.arange(seg)*2*np.pi/seg+rot;R=[]
    for q in prof: r=max(q[1],1e-5)*(1+(q[2]*mod(th) if len(q)>2 and mod else 0));R.append(A_(p)+a*q[0]+np.outer(np.cos(th)*r,u)+np.outer(np.sin(th)*r,w))
    return loft(R)
def RG(prof,p,a,seg=24):
    """open ring: closed profile [(t,r)] turned round a, no end discs"""
    u,w,a=basis(a);th=np.arange(seg)*2*np.pi/seg;return loft([A_(p)+a*t+np.outer(np.cos(th)*r,u)+np.outer(np.sin(th)*r,w) for t,r in prof],wrap=True)
def frames(P,closed=False,up=None):
    P=A_(P);n=len(P);T=np.roll(P,-1,0)-np.roll(P,1,0)
    if not closed: T[0]=P[1]-P[0];T[-1]=P[-1]-P[-2]
    T/=np.linalg.norm(T,axis=1)[:,None]+1e-12;u=basis(T[0],up)[0];U=[]
    for t in T: u=u-t*(u@t);u/=np.linalg.norm(u);U.append(u)
    U=A_(U);return P,T,U,np.cross(T,U)
def TB(P,r,seg=12,closed=False,sect=None,up=None):
    """pipe along P; r number or array; sect(theta)->(a,b) for a non-round section"""
    P,T,U,W_=frames(P,closed,up);th=np.arange(seg)*2*np.pi/seg;c,s_=(np.cos(th),np.sin(th)) if sect is None else sect(th);r=np.broadcast_to(np.asarray(r,float),(len(P),))
    return loft(P[:,None]+r[:,None,None]*(U[:,None]*c[None,:,None]+W_[:,None]*s_[None,:,None]),wrap=closed)
def cr(P,step=.012,closed=False): return A_([list(q) for q in smooth_path([Vector(p) for p in P],step,closed)])
def arc(P,r,n=8):
    """polyline with rounded corners of radius r"""
    P=A_(P);o=[P[0]]
    for i in range(1,len(P)-1):
        a,b=nrm(P[i-1]-P[i]),nrm(P[i+1]-P[i]);an=np.arccos(np.clip(a@b,-1,1));R=r[i-1] if isinstance(r,(list,tuple)) else r
        if an>3.10: o.append(P[i]);continue
        t=min(R/np.tan(an/2),.49*np.linalg.norm(P[i-1]-P[i]),.49*np.linalg.norm(P[i+1]-P[i]));R=t*np.tan(an/2);c=P[i]+nrm(a+b)*np.hypot(R,t);p,q=P[i]+a*t-c,P[i]+b*t-c;g=np.arccos(np.clip(p@q/R/R,-1,1))
        o+=[c+(np.sin((1-k/n)*g)*p+np.sin(k/n*g)*q)/np.sin(g) for k in range(n+1)]
    o.append(P[-1]);return A_(o)
def dense(P,step):
    P=A_(P);L=np.r_[0,np.cumsum(np.linalg.norm(np.diff(P,axis=0),axis=1))];t=np.linspace(0,L[-1],max(2,int(L[-1]/step)));return np.stack([np.interp(t,L,P[:,i]) for i in range(3)],1)
def BX(c,s,R=None,b=.002):
    """chamfered box; R rows = directions of the three sizes"""
    s=A_(s)/2;b=min(b,min(s)*.9);v=[];ix={}
    for k in range(8):
        g=A_([1 if k>>i&1 else -1 for i in range(3)])
        for a in range(3): q=g*(s-b);q[a]=g[a]*s[a];ix[k,a]=len(v);v.append(q)
    f4=[];f3=[]
    for a in range(3):
        b1,b2=(a+1)%3,(a+2)%3
        for sg in(0,1): f=[ix[(sg<<a)|(i<<b1)|(j<<b2),a] for i,j in((0,0),(1,0),(1,1),(0,1))];f4.append(f if sg else f[::-1])
        for i in(0,1):
            for j in(0,1):       # edge along a
                p=(i<<b1)|(j<<b2);q=p|(1<<a);f=[ix[p,b1],ix[q,b1],ix[q,b2],ix[p,b2]];f4.append(f[::-1] if i==j else f)
    for k in range(8): f=[ix[k,0],ix[k,1],ix[k,2]];f3.append(f if bin(k).count('1')%2 else f[::-1])
    v=A_(v)@(np.eye(3) if R is None else A_([nrm(r) for r in R]));return v+A_(c),[A_(f4).astype(int),A_(f3).astype(int)]
def inset(P,d):
    """2D polygon moved inwards by d (either winding)"""
    P=A_(P);a=P-np.roll(P,1,0);b=np.roll(P,-1,0)-P;a/=np.linalg.norm(a,axis=1)[:,None]+1e-12;b/=np.linalg.norm(b,axis=1)[:,None]+1e-12
    ar=np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1));s=1 if ar>0 else -1;na=np.stack([-a[:,1],a[:,0]],1)*s;nb=np.stack([-b[:,1],b[:,0]],1)*s;m=na+nb;return P+m*(d*2/np.maximum(np.sum(m*m,1),.5))[:,None]
def PL(poly,o,u,w,n,t0,t1,b=.0015,holes=()):
    """plate: 2D polygon (u,w) with holes, from t0 to t1 along n, chamfered edges"""
    o,u,w,n=A_(o),A_(u),A_(w),A_(n);v=[];f4=[];f3=[];k=0;caps=[[],[]];lo,hi=min(t0,t1),max(t0,t1)
    for i,P in enumerate([poly]+list(holes)):
        P=A_(P);g=inset(P,b if i==0 else -b);m=len(P)
        for q,t in((g,lo),(P,lo+b),(P,hi-b),(g,hi)): v.append(o+np.outer(q[:,0],u)+np.outer(q[:,1],w)+n*t)
        s=strip(4,m,off=k);ar=np.sum(P[:,0]*np.roll(P[:,1],-1)-P[:,1]*np.roll(P[:,0],-1));f4.append(s if (ar>0)==(i==0) else s[:,::-1]);caps[0].append((k,g));caps[1].append((k+3*m,g));k+=4*m
    for e_,C in enumerate(caps):
        T=tessellate_polygon([[Vector((q[0],q[1],0)) for q in g] for _,g in C]);ids=np.concatenate([np.arange(k0,k0+len(g)) for k0,g in C]);pts=np.concatenate([g for _,g in C]);T=np.array(T)
        c=(pts[T[:,1],0]-pts[T[:,0],0])*(pts[T[:,2],1]-pts[T[:,0],1])-(pts[T[:,1],1]-pts[T[:,0],1])*(pts[T[:,2],0]-pts[T[:,0],0]);T=np.where((c>0)[:,None]==bool(e_),T,T[:,::-1]);f3.append(ids[T])
    return np.concatenate(v),[np.concatenate(f4),np.concatenate(f3)]
circ=lambda c,r,n=32,ph=0,ry=None:[(c[0]+r*math.cos(ph+2*math.pi*k/n),c[1]+(ry or r)*math.sin(ph+2*math.pi*k/n)) for k in range(n)]
def rrect(x0,x1,y0,y1,r,n=6):
    return [(cx+r*math.cos(a+math.pi/2*k/n),cy+r*math.sin(a+math.pi/2*k/n)) for cx,cy,a in((x1-r,y1-r,0),(x0+r,y1-r,math.pi/2),(x0+r,y0+r,math.pi),(x1-r,y0+r,1.5*math.pi)) for k in range(n+1)]
def wob(v,amp,scale=6,seed=0):
    v=A_(v);r=np.random.default_rng(int(seed)+9);d=np.zeros(v.shape)
    for _ in range(5): k=r.normal(size=3)*scale;d+=np.outer(np.sin(v@k+r.uniform(0,6)),nrm(r.normal(size=3)))
    return v+d*amp/2.2
# ---- small hardware
def bolt(K,p,a,d=.010,washer=True,h=None,mat='bare',key='bolts',rot=None,stud=False):
    a=nrm(a);p=A_(p);r=d*.93;h=h or d*.66;t=d*.17 if washer else 0
    if washer: K.put(key,mat,*LA([(-.001,d*1.1),(d*.14,d*1.12),(d*.17,d*1.02)],p,a,16))
    rot=(p[0]*37+p[1]*91+p[2]*53)%1.05 if rot is None else rot
    K.put(key,mat,*LA([(t-.001,r),(t+h*.80,r),(t+h,r*.84)],p,a,6,rot=rot))
    if stud: K.put(key,mat,*LA([(t+h-.001,d*.5),(t+h+d*.55,d*.5),(t+h+d*.65,d*.40)],p,a,12))
def screw(K,p,a,r=.005,mat='bare',key='bolts'):
    """slotted cheese-head"""
    u,w,a=basis(a);p=A_(p);h=r*.8;K.put(key,mat,*LA([(-.001,r),(h*.55,r),(h*.62,r*.94)],p,a,14));g=(p@A_([41,83,59]))%3;u,w=u*math.cos(g)+w*math.sin(g),w*math.cos(g)-u*math.sin(g)
    for s in(-1,1): q=[(s*r*.14,-r*.93)]+[(s*r*(.14+.80*math.sin(t)),-r*.93*math.cos(t)) for t in np.linspace(.17,2.97,7)]+[(s*r*.14,r*.93)];K.put(key,mat,*PL(q,p,u,w,a,h*.5,h,r*.05))
def clip(K,c,a,r,w=.012,out=(0,0,1),mat='clipsteel',key='clips',head=1):
    """worm-drive hose clip: band, housing, hex screw standing across the hose"""
    u,s,a=basis(a,out);c=A_(c);K.put(key,mat,*LA([(-w/2,r-.0015),(-w/2,r+.0008),(-w/2+.001,r+.0013),(w/2-.001,r+.0013),(w/2,r+.0008),(w/2,r-.0015)],c,a,40))
    b=c+u*(r+.0045);K.put(key,mat,*BX(b,(w*.95,.015,.008),(a,s,u),.0015));h=b+s*head*.0075+u*.0015
    K.put(key,mat,*LA([(-.018,.0036),(.002,.0038),(.0025,.0052),(.0065,.0052),(.0075,.0043)],h,s*head,12));K.put(key,mat,*LA([(.0060,.0040),(.0105,.0040),(.0115,.0034)],h,s*head,6))
    for t in np.linspace(.5,1.3,9): q=c+(u*math.cos(t)-s*math.sin(t)*head)*(r+.0012);K.put(key,mat,*BX(q,(w*.62,.0009,.0009),(a,-u*math.sin(t)-s*math.cos(t)*head,u*math.cos(t)-s*math.sin(t)*head),.0002))
def sleeve(K,a,b,r,out=(0,0,1),mat='hoseblk',w=.012):
    """rubber sleeve over a pipe joint with two bright clips"""
    a,b=A_(a),A_(b);d=b-a;L=np.linalg.norm(d);d/=L;K.put('hoses',mat,*LA([(0,r*.86),(.0005,r*.97),(.002,r),(.010,r*1.015),(.016,r*.985),(L/2,r*1.02),(L-.016,r*.985),(L-.010,r*1.015),(L-.002,r),(L-.0005,r*.97),(L,r*.86)],a,d,40))
    clip(K,a+d*.014,d,r*.99,w,out,head=1);clip(K,b-d*.014,d,r*.99,w,-A_(out)*0+A_(out),head=-1)
def ribbed(P,r,pitch=.0032,amp=.0011,seg=18):
    """flexible corrugated conduit"""
    P=dense(cr(P,.004),pitch/4);k=np.arange(len(P))%4;return TB(P,r+amp*np.array([0,1,1,0])[k]-amp*.4,seg)
def braid(K,key,mat,P,r,seg=10,step=.006): K.put(key,mat,*TB(cr(P,step),r,seg),50)
def union(K,p,a,d=.016,mat='brassd',key='unions',n=1):
    """pipe nut(s) on a small line"""
    a=nrm(a);p=A_(p)
    for i in range(n): K.put(key,mat,*LA([(0,d*.42),(.001,d*.56),(.010,d*.56),(.012,d*.44)],p+a*i*.015,a,6))
    K.put(key,mat,*LA([(-.006,d*.36),(n*.015+.006,d*.36)],p,a,12))
def star(K,p,a,r=.035,key='knobs',mat='black',h=.028,up=None,rot=.2):
    """eight-lobed cast hand nut"""
    m=lambda t:-.80*(.5+.5*np.cos(8*t))**1.5
    K.put(key,mat,*LA([(0,r*.42),(h*.30,r*.45),(h*.36,r*.80,.12),(h*.42,r*.97,.17),(h*.50,r,.18),(h*.76,r*.99,.18),(h*.86,r*.94,.16),(h*.93,r*.84,.10),(h*.97,r*.70,.04),(h*.98,r*.55),(h*.94,r*.47),(h*.72,r*.40),(h*.68,r*.34),(h*.68,r*.24),(h*.80,r*.22),(h*.82,r*.16)],p,a,96,m,up,rot),42)
def capnut(K,p,a,r,key='knobs',mat='black',h=.024,rot=.1):
    """solid screwed cap with a domed top and eleven shallow scallops (flank of the valve cover, photo 10)"""
    m=lambda t:-(.5+.5*np.cos(11*t))**1.6
    K.put(key,mat,*LA([(-.030,r*.55),(h*.12,r*.60),(h*.16,r*.94,.05),(h*.24,r,.075),(h*.62,r,.075),(h*.76,r*.965,.065),(h*.86,r*.90,.045),(h*.94,r*.78,.02),(h*.99,r*.60),(h*1.02,r*.35),(h*1.03,r*.12)],p,a,132,m,rot=rot),50)
# ================================================================= castings: signed distance -> marching cubes, in (x,F,z)
def smin(a,b,k): h=np.clip(.5+.5*(b-a)/k,0,1);return b*(1-h)+a*h-k*h*(1-h)
def smax(a,b,k): return -smin(-a,-b,k)
def pdist(X,Y,P):
    """2D signed distance to a polygon"""
    P=A_(P);d=None;s=None
    for i in range(len(P)):
        a,b=P[i],P[i-1]
        if np.abs(b-a).max()<1e-7: continue
        ex,ey=b-a;wx,wy=X-a[0],Y-a[1];t=np.clip((wx*ex+wy*ey)/(ex*ex+ey*ey),0,1);q=(wx-ex*t)**2+(wy-ey*t)**2;d=q if d is None else np.minimum(d,q)
        c1,c2,c3=wy>=0,Y<b[1],ex*wy>ey*wx;f=(c1&c2&c3)|(~c1&~c2&~c3);s=f if s is None else s^f
    return np.where(s,-1,1)*np.sqrt(d)
def ext(p2,T,t0,t1,r=.002):
    a=p2+r;b=np.abs(T-(t0+t1)/2)-abs(t1-t0)/2+r;return np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-r
def bx(G,c,s,r=.003):
    q=[np.abs(v-a)-b/2+r for v,a,b in zip(G,c,s)];return np.sqrt(sum(np.maximum(v,0)**2 for v in q))+np.minimum(np.maximum(np.maximum(q[0],q[1]),q[2]),0)-r
def cy(G,c,a,t0,t1,r,rd=.002):
    a=nrm(a);p=[v-q for v,q in zip(G,c)];t=p[0]*a[0]+p[1]*a[1]+p[2]*a[2];return ext(np.sqrt(np.maximum(p[0]**2+p[1]**2+p[2]**2-t*t,0))-r,t,t0,t1,rd)
def caps(G,a,b,r):
    a,b=A_(a),A_(b);d=b-a;p=[v-q for v,q in zip(G,a)];t=np.clip((p[0]*d[0]+p[1]*d[1]+p[2]*d[2])/(d@d),0,1);return np.sqrt((p[0]-d[0]*t)**2+(p[1]-d[1]*t)**2+(p[2]-d[2]*t)**2)-r
def thin(o,r):
    """marching-cubes skins carry far more triangles than their shape needs: collapse the flat stretches"""
    d=o.modifiers.new('thin','DECIMATE');d.ratio=r;bpy.context.view_layer.update();g=bpy.context.evaluated_depsgraph_get();m=bpy.data.meshes.new_from_object(o.evaluated_get(g),depsgraph=g);o.modifiers.clear();old=o.data;o.data=m;bpy.data.meshes.remove(old);return o
def cast(name,lo,hi,h,fn,mat,n=(.0006,.05,1),fine=.00025):
    ax=[np.arange(a,b+h,h,dtype='f4') for a,b in zip(lo,hi)];G=np.meshgrid(*ax,indexing='ij',sparse=True);sh=tuple(len(a) for a in ax);d=np.array(np.broadcast_to(fn(G),sh),dtype='f4')
    rng=np.random.default_rng(n[2])
    for amp,sc in((n[0],n[1]),(fine,n[1]*.3)):
        k=[max(4,int(np.ceil(s*h/sc))+3) for s in sh];z=zoom(rng.standard_normal(k).astype('f4'),[s/q for s,q in zip(sh,k)],order=2,grid_mode=True,mode='nearest');d+=amp*z[:sh[0],:sh[1],:sh[2]]
    for i in range(3): s=[slice(None)]*3;s[i]=[0,-1];d[tuple(s)]=np.maximum(d[tuple(s)],h*.5)
    v,f,_,_=marching_cubes(d,0,spacing=(h,)*3);v=(v+A_(lo))*[1,-1,1];t=v[f];vol=np.einsum('ij,ij->i',t[:,0],np.cross(t[:,1],t[:,2])).sum()
    return thin(mesh(name,v,[f[:,::-1] if vol<0 else f],mat,180),.55)
def shell(name,lo,hi,h,fn,keep,th,mat,n=(.0006,.05,1)):
    """thin-walled casting: outer surface of fn, cut open cleanly where keep(v)<0, wall th inwards (no holes however coarse h is)"""
    ax=[np.arange(a,b+h,h) for a,b in zip(lo,hi)];d=np.broadcast_to(fn(np.meshgrid(*ax,indexing='ij',sparse=True)),tuple(len(a) for a in ax)).astype('f4').copy()
    for i in range(3): q=[slice(None)]*3;q[i]=[0,-1];d[tuple(q)]=np.maximum(d[tuple(q)],h*.5)
    v,f,_,_=marching_cubes(d,0,spacing=(h,)*3);v=v+A_(lo);k=keep(v);k=np.where(np.abs(k)<1e-6,1e-6,k);pos=k>0;out=[list(t) for t in f[pos[f].all(1)]];new={};V_=list(v)
    def cut(a,b):
        q=(min(a,b),max(a,b))
        if q not in new: t=k[q[0]]/(k[q[0]]-k[q[1]]);new[q]=len(V_);V_.append(v[q[0]]*(1-t)+v[q[1]]*t)
        return new[q]
    for t in f[pos[f].any(1)&~pos[f].all(1)]:
        P=[]
        for a,b in zip(t,np.roll(t,-1)):
            if pos[a]: P.append(a)
            if pos[a]!=pos[b]: P.append(cut(a,b))
        out+=[[P[0],P[i],P[i+1]] for i in range(1,len(P)-1)]
    bm=bmesh.new();vs=[bm.verts.new((q[0],-q[1],q[2])) for q in V_]
    for t in out: bm.faces.new([vs[int(i)] for i in t])
    bmesh.ops.delete(bm,geom=[q for q in bm.verts if not q.link_faces],context='VERTS');bmesh.ops.remove_doubles(bm,verts=bm.verts,dist=h*.13);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges,dist=1e-5);bmesh.ops.triangulate(bm,faces=bm.faces);bm.verts.index_update();bm.normal_update()
    v=A_([q.co for q in bm.verts]);nn=A_([q.normal for q in bm.verts]);f=np.array([[q.index for q in t.verts] for t in bm.faces]);be=np.array([[l.vert.index,l.link_loop_next.vert.index] for e_ in bm.edges if len(e_.link_loops)==1 for l in e_.link_loops]).reshape(-1,2);bm.free();v=wob(v,n[0],1/n[1],n[2])
    t=v[f];s_=1 if np.einsum('ij,ij->i',t[:,0]-v.mean(0),np.cross(t[:,1]-v.mean(0),t[:,2]-v.mean(0))).sum()>0 else -1;nn=nn*s_
    if s_<0: f=f[:,::-1];be=be[:,::-1]
    m=len(v);return mesh(name,np.concatenate([v,v-nn*th]),[f,f[:,::-1]+m,np.stack([be[:,1],be[:,0],be[:,0]+m,be[:,1]+m],1)],mat,40)
def seat(B,p,d):
    """first hit of finished objects from p along d, both (x,F,z)"""
    h=B.ray_cast(V(*p),V(*nrm(d)));return (A_((h[0].x,-h[0].y,h[0].z)),A_((h[1].x,-h[1].y,h[1].z))) if h[0] is not None else (A_(p),-nrm(d))
EXTRA=dict(   # colours of engine.md section 14 that the shared list has no name for
 engblack=dict(a=('474a4e','53565a'),k=dict(cast=.40,wear=.9,primer='5a4f44',bare='9a968e',dust=.14,dustc='7a6d5a',dirt=.62,dirtc='2c241b',rough=(.36,.54),oil=.32)),
 filtblk=dict(a=('3f4145','494b4e'),k=dict(cast=.10,wear=.9,primer='5a5148',bare='9a968c',dust=.10,dustc='7a6d5a',dirt=.45,dirtc='3a3024',rough=(.30,.46))),
 filtlid=dict(a=('3e4044','484a4d'),k=dict(cast=.12,wear=1.0,primer='6a5c48',bare='a09a8c',dust=.10,dustc='7a6a52',dirt=.55,dirtc='6a5a44',rough=(.30,.46))),
 strippaint=dict(a=('3a3d43','474a4f'),k=dict(cast=.14,wear=1.0,primer='6a5c48',bare='a09a8c',dust=.12,dustc='7a6a52',dirt=.80,dirtc='75644c',rough=(.32,.48),oil=.15)),
 knobblk=dict(a=('3b3f45','464a50'),k=dict(cast=.05,wear=.7,primer='5a4e40',bare='8f8b82',dust=.10,dustc='7a6a52',dirt=.60,dirtc='6a5a45',rough=(.28,.42))),
 breath=dict(a=('585c62','4c5055'),k=dict(cast=.35,wear=1.0,primer='6a5444',bare='a09a90',dust=.08,dustc='7a6a52',dirt=.45,dirtc='3a3026',rough=(.32,.46))),
 carbdark=dict(a=('45413b','37342f'),k=dict(cast=.15,wear=.5,primer='5a544a',bare='8a857a',dust=.06,dustc='6f6350',dirt=.8,dirtc='1d1813',rough=(.36,.54),metal=.45,oil=.55)),
 oilsteel=dict(a=('6a6761','565450'),k=dict(cast=.03,wear=.4,primer='4a4238',bare='8f8c86',dust=.06,dirt=.75,dirtc='2a231b',rough=(.44,.56),metal=.8,oil=.40)),
 plateal=dict(a=('8a8780','6f6a62'),k=dict(cast=.05,wear=1.0,primer='5f564a',bare='b0ada6',dust=.18,dustc='857a68',dirt=.7,dirtc='463c30',rough=(.42,.58),metal=.45,spot=.5,grain=2.4)),
 aludull=dict(a=('a19f9a','8b8984'),k=dict(cast=.03,wear=.5,primer='76736c',bare='c4c2bc',dust=.05,dirt=.5,dirtc='4e473c',rough=(.40,.54),metal=.75,grain=3.5)),
 hoseblk=dict(a=('232324','2b2b2c'),k=dict(cast=.05,wear=.2,primer='3a3a3a',bare='444444',dust=.05,dustc='6a6356',dirt=.3,dirtc='141210',rough=(.45,.62))),
 sealblk=dict(a=('1b1b1c','242424'),k=dict(cast=.10,wear=.3,primer='3a3a3a',bare='444444',dust=.10,dustc='7a7060',dirt=.3,dirtc='141210',rough=(.6,.75))),
 wireblk=dict(a=('1d1d1f','262628'),k=dict(cast=0,wear=.2,primer='303030',bare='3a3a3a',dust=.05,dirt=.3,dirtc='141210',rough=(.38,.55))),
 clipsteel=dict(a=('bcbdbb','a9aaa8'),k=dict(cast=0,wear=.3,primer='7a7874',bare='d8d8d6',dust=.03,dirt=.4,dirtc='3a352c',rough=(.24,.36),metal=.65)),
 pipegrey=dict(a=('7f858a','747a7f'),k=dict(cast=0,wear=.55,primer='4a4c4e',bare='a5a7a6',dust=.16,dustc='9a8f7d',dirt=.35,dirtc='3a3834',rough=(.28,.40),grain=.6,streak=.05)),
 baygrey=dict(a=('5a5f64','50555a'),k=dict(cast=.05,wear=.8,primer='7c4636',bare='8f8f8c',dust=.22,dustc='7f7768',dirt=.6,dirtc='26241f',rough=(.38,.55),oil=.2)),
 boxbrown=dict(a=('4b443c','3d3630'),k=dict(cast=.1,wear=.9,primer='5a4636',bare='77706a',dust=.1,dirt=.5,dirtc='1d1814',rough=(.38,.55))),
 jacket=dict(a=('635a55','776d68'),k=dict(cast=.22,wear=.8,primer='4a3f38',bare='857d76',dust=.16,dustc='7d7468',dirt=.6,dirtc='332c27',rough=(.62,.82),spot=.55,grain=2.6)),
 jacketpl=dict(a=('747067','625d55'),k=dict(cast=.22,wear=.9,primer='5f4a38',bare='98938a',dust=.22,dustc='857c6c',dirt=.55,dirtc='332a22',rough=(.60,.78),spot=.6,grain=2.6)),
 magalloy=dict(a=('8b857a','7c766b'),k=dict(cast=.12,wear=.4,primer='6a655c',bare='a8a49a',dust=.12,dirt=.55,dirtc='3a342b',rough=(.48,.62),metal=.75)),
 conduit=dict(a=('8a6b48','73583a'),k=dict(cast=0,wear=.4,primer='5f4a30',bare='b08d55',dust=.12,dirt=.6,dirtc='2e2215',rough=(.34,.5),metal=.9)),
 plugred=dict(a=('d0331f','c42c1a'),k=dict(cast=0,wear=.2,primer='8a2418',bare='8a2418',dust=.05,dirt=.3,dirtc='5a1a12',rough=(.25,.35),grain=.3)),
 dipyellow=dict(a=('f0b81e','e0a818'),k=dict(cast=0,wear=.6,primer='b8a070',bare='9a9a96',dust=.05,dirt=.35,dirtc='4a3a14',rough=(.35,.5))),
 braid=dict(a=('a59c88','8f8674'),k=dict(cast=.3,wear=.3,primer='6a6458',bare='bdb8aa',dust=.15,dirt=.65,dirtc='3a3428',rough=(.45,.6),metal=.45,grain=2)),
 tanksteel=dict(a=('8d9396','7f8588'),k=dict(cast=.02,wear=.4,primer='6a6d70',bare='b5b8b9',dust=.2,dirt=.5,dirtc='3a3832',rough=(.36,.5),metal=.85)),
 fanalu=dict(a=('8e8c81','7d7b70'),k=dict(cast=.3,wear=.5,primer='6f6c62',bare='b5b3aa',dust=.2,dustc='7a705f',dirt=.85,dirtc='2b2822',rough=(.42,.58),metal=.8)),
 regalu=dict(a=('8d9090','7b7e7e'),k=dict(cast=.06,wear=.4,primer='66686a',bare='b0b2b2',dust=.2,dirt=.5,dirtc='34322c',rough=(.42,.55),metal=.55)),
 brassd=dict(a=('7f6a3e','655230'),k=dict(cast=.04,wear=.5,primer='5f4d2c',bare='b39a62',dust=.1,dirt=.6,dirtc='2c2313',rough=(.34,.5),metal=.85)),
 copperd=dict(a=('7d5440','664232'),k=dict(cast=.03,wear=.4,primer='4a3024',bare='a57456',dust=.1,dirt=.6,dirtc='241812',rough=(.38,.55),metal=.8)),
 welldust=dict(a=('4a4136','5a4f41'),k=dict(cast=.08,wear=.3,primer='3b352d',bare='6d655a',dust=.35,dustc='6f6250',dirt=.6,dirtc='241d15',rough=(.7,.9))),
 gasket=dict(a=('80776a','655c50'),k=dict(cast=.1,wear=.2,primer='5a5046',bare='8a8070',dust=.3,dirt=.7,dirtc='2a241c',rough=(.7,.9))),
 exhrust=dict(a=('4b3a30','5b463a'),k=dict(cast=.25,wear=.3,primer='3a2c25',bare='6a5a50',dust=.2,dirt=.5,dirtc='1f1713',rough=(.75,.92))),
 hubbrown=dict(a=('45382f','372d26'),k=dict(cast=.1,wear=.6,primer='3a2c20',bare='77706a',dust=.1,dirt=.6,dirtc='1c150f',rough=(.4,.6),metal=.5)),
 regpaint=dict(a=('7d8283','6f7475'),k=dict(cast=.1,wear=.6,primer='5a5a58',bare='a5a5a2',dust=.15,dirt=.4,rough=(.32,.45),metal=.4)),
 conduitgrey=dict(a=('77787a','66676a'),k=dict(cast=0,wear=.4,primer='4a4a4a',bare='a8a8a6',dust=.12,dirt=.55,dirtc='2e2822',rough=(.32,.48),metal=.85)),
 brownpipe=dict(a=('5f4e42','6d5a48'),k=dict(cast=0,wear=.6,primer='3f342c',bare='8a7a60',dust=.15,dirt=.5,dirtc='231d19',rough=(.35,.5),metal=.3)))
# ================================================================= ENGINE
CZ=S.CRANK_Z;AF=[(x-.016,F) for x,F in S.AIR_FILTERS];DX=.016            # the upper engine sits 16 mm left of the hull axis: covers, caps, filters, manifold bolts of photo 10 agree
BANK=A_((.5,0,.8660));BOLT_F=[-.943-.148*i for i in range(7)]        # valve-cover clamp bolts, 7 per bank
COVER=[(.202,1.380),(.231,1.474),(.240,1.481),(.337,1.481),(.386,1.434),(.411,1.374),(.407,1.325),(.388,1.266)]
def cover(M,s,name):
    """valve cover of one bank as one casting; s=+1 RECHTS (vehicle left), -1 LINKS. Modelled on +x, mirrored afterwards"""
    tx=.373;tf=-1.812 if s>0 else -1.820;tr=.0525 if s>0 else .0500
    def f(G):
        X,F,Z=G;X=X+.018;G=(X,F,Z);p=pdist(X,Z,COVER);d=ext(p,F,-.930,-1.893,.017)
        d=smin(d,ext(pdist(X,Z,[(.392,1.262),(.384,1.257),(.201,1.374),(.199,1.384),(.206,1.392),(.396,1.274)]),F,-.928,-1.895,.003),.004)              # joint flange
        d=smin(d,cy(G,(tx,tf,1.30),(0,0,1),0,.196,tr,.004),.045);d=smin(d,bx(G,(.292,-1.835,1.42),(.16,.10,.12),.03),.04)                            # filler tower and its shoulder
        d=np.minimum(d,cy(G,(tx,tf,1.30),(0,0,1),.186,.1985,tr+.0022,.003))
        for k,b in enumerate(BOLT_F):
            q=(.386,b,1.319);d=smax(d,-cy(G,q,BANK,0,.09,.0175,.006),.005);d=smin(d,cy(G,A_(q)-BANK*.052,BANK,0,.0535,.0135,.004),.010)                  # scooped pocket, seat column
            d=smin(d,caps(G,A_(q)+(-.004,0,-.010),A_(q)+(-.004,0,-.050),.009),.008)
        for b in((-1.118,-1.403,-1.690) if s>0 else (-1.133,-1.418,-1.705)): d=smin(d,bx(G,(.338,b,1.468),(.032,.038,.050),.004),.006)                                                      # pads of the strip clamps
        n=nrm((.82,0,.57));d=smin(d,cy(G,A_((.392,-1.118,1.440) if s>0 else (.405,-1.036,1.428))-n*.03,n,0,.036,.027,.004),.014)                                                       # boss of the flank knob
        d=smax(d,-cy(G,(.338,-1.934,1.452),(1,0,0),-.06,.06,.0465),.004);return d
    o=cast(name,(.152,-1.925,1.225),(.422,-.905,1.53),.0053,f,M['engblack'],(.0011,.07,3+s));return o
def crankcase(M):
    H=[(0,.690),(.150,.690),(.183,.712),(.196,.80),(.228,.852),(.236,.90),(.236,.985),(.222,1.045),(.232,1.078),(.288,1.196),(.298,1.206),(.206,1.268),(.150,1.300),(.118,1.262),(.085,1.232),(0,1.232)]
    def f(G):
        X,F,Z=G;X=np.abs(X);G2=(X,F,Z);d=ext(pdist(X,Z,[(-.1,.690)]+H[1:-1]+[(-.1,1.232)]),F,-.905,-1.905,.010)
        d=smin(d,ext(pdist(X,Z,[(-.1,.745),(.226,.745),(.226,.768),(-.1,.768)]),F,-.95,-1.905,.004),.008)                                             # sump joint
        r=np.sqrt(X*X+(Z-CZ)**2);t=np.clip((-.905-F)/.13,0,1);d=smin(d,smax(ext(r-(.285-.062*t),F,-.90,-1.03,.01),.685-Z,.01),.03)                     # bell towards the flywheel housing
        for i in range(7):
            b=-.99-.148*i;d=smin(d,bx(G2,(.226,b,.90),(.040,.016,.20),.006),.012);d=smin(d,caps(G2,(.226,b,.99),(.292,b,1.185),.010),.012)                # webs at the main bearings
            if i<6: d=smin(d,cy(G2,(.20,b-.074,1.02),(1,0,-.1),0,.040,.026,.004),.008);d=smax(d,-cy(G2,(.236,b-.074,1.0165),(1,0,-.1),0,.02,.0165,.002),.003)  # core plugs
        d=smin(d,bx(G2,(.13,-1.895,1.17),(.30,.045,.13),.012),.02)
        for a,z in((.13,.80),(.21,.93),(.20,1.09),(.255,1.17),(.05,1.09)): d=smin(d,cy(G2,(a,-1.90,z),(0,-1,0),0,.028,.021,.004),.010)                   # bosses on the rear end
        for z,b in((1.02,-.96),(.92,-.97),(.83,-.965),(1.10,-.95)): d=smin(d,cy(G2,(.20,b,z),(1,0,.1),0,.062,.018,.005),.02)                            # lumps by the bell
        return d
    return cast('crankcase',(-.335,-1.945,.665),(.335,-.890,1.33),.0098,f,M['engblack'],(.0018,.06,11),.0006)
def head(M):
    """cylinder head of the left bank (mirrored for the right)"""
    P=[(.199,1.381),(.203,1.290),(.312,1.204),(.330,1.214),(.374,1.246),(.388,1.264)]
    def f(G):
        X,F,Z=G;X=X+.018;G=(X,F,Z);d=ext(pdist(X,Z,P),F,-.932,-1.898,.005)
        d=smin(d,ext(pdist(X,Z,[(.150,1.300),(.312,1.204),(.336,1.246),(.196,1.334)]),F,-.94,-1.89,.006),.01)
        for b in(-.930,-1.900):      # end faces: thick flange with bolt lugs
            g=1 if b>-1 else -1;d=smin(d,ext(pdist(X,Z,[(.196,1.366),(.196,1.300),(.300,1.206),(.352,1.236),(.372,1.258)]),F,b-g*.02,b+g*.013,.004),.006)
            for x,z in((.225,1.345),(.222,1.296),(.300,1.225),(.348,1.250)): d=smin(d,cy(G,(x,b,z),(0,g,0),0,.020,.015,.003),.005)
        for i in range(6): d=smin(d,bx(G,(.352,-1.025-.148*i,1.222),(.040,.085,.052),.008),.008)                                                       # exhaust ports
        return d
    return cast('head',(.112,-1.935,1.185),(.392,-.895,1.40),.0070,f,M['engblack'],(.0009,.05,21))
def fancase(M):
    """rear timing and fan-drive case"""
    def f(G):
        X,F,Z=G;d=bx(G,(-.004,-1.888,1.660),(.334,.088,.200),.022)                                                                                      # upper box
        d=smin(d,bx(G,(-.004,-1.912,1.655),(.326,.030,.180),.012),.006)
        d=smax(d,-bx(G,(-.004,-1.944,1.763),(.26,.05,.018),.006),.008)
        d=smin(d,bx(G,(-.004,-1.866,1.735),(.21,.030,.062),.010),.006)
        d=smin(d,cy(G,(-.004,-1.86,1.630),(0,1,0),0,.034,.082,.005),.006);d=smax(d,-cy(G,(-.004,-1.826,1.630),(0,1,0),-.008,.02,.060,.003),.003);d=smin(d,cy(G,(-.004,-1.86,1.630),(0,1,0),0,.031,.030,.004),.004)
        d=smin(d,bx(G,(0,-1.955,1.470),(.31,.16,.27),.035),.03)                                                                                         # middle
        d=smin(d,cy(G,(0,-1.96,1.452),(0,-1,0),0,.200,.094,.006),.022);d=smin(d,cy(G,(0,-1.96,1.452),(0,-1,0),.180,.205,.101,.003),.004)               # round rear cover seat
        d=smin(d,bx(G,(0,-1.985,1.322),(.150,.215,.130),.020),.02)
        d=smin(d,ext(pdist(np.abs(X),Z,[(-.05,1.12),(.13,1.12),(.205,1.20),(.200,1.285),(.150,1.36),(-.05,1.36)]),F,-1.895,-1.955,.012),.03)              # skirt over the V
        for s in(-1,1):
            d=smin(d,cy(G,(s*.10,-1.998,1.452),(s,0,0),0,.052,.060,.004),.012);d=smin(d,cy(G,(s*.10,-1.998,1.452),(s,0,0),.028,.052,.068,.003),.003)
            d=smin(d,bx(G,(s*.115,-2.00,1.355),(.075,.10,.014),.004),.006);d=smin(d,cy(G,(s*.165,-1.93,1.50),(0,-1,0),0,.035,.016,.004),.006)
        d=smin(d,bx(G,(0,-2.015,1.560),(.31,.17,.030),.010),.012)                                                                                       # shelf of the magnetos
        return d
    return cast('fancase',(-.24,-2.19,1.095),(.24,-1.80,1.785),.0064,f,M['engblack'],(.0009,.06,31))
def magneto(M,s):
    c=s*.085
    def f(G):
        X,F,Z=G;X=X-c;G=(X,F,Z);d=cy(G,(0,-1.958,1.655),(0,-1,0),0,.150,.060,.006);d=smin(d,bx(G,(0,-2.03,1.600),(.112,.140,.075),.008),.012)
        d=smin(d,cy(G,(0,-1.955,1.655),(0,-1,0),0,.018,.064,.003),.004);d=smin(d,cy(G,(0,-1.958,1.655),(0,-1,0),.128,.150,.063,.004),.006)
        d=smin(d,cy(G,(0,-2.10,1.655),(0,-1,0),0,.030,.050,.005),.004);d=smin(d,cy(G,(0,-2.10,1.655),(0,-1,0),0,.046,.036,.004),.003);d=smax(d,-cy(G,(0,-2.10,1.655),(0,-1,0),.041,.06,.021,.003),.002)
        d=smin(d,bx(G,(0,-2.035,1.572),(.126,.165,.012),.003),.004)
        for a in(-1,1):
            for b in(-1.975,-2.092): d=smin(d,cy(G,(a*.047,b,1.690),(a*.55,0,.83),0,.020,.0085,.002),.004);d=smin(d,cy(G,(a*.052,b,1.575),(0,0,1),0,.030,.009,.002),.005)
        d=smin(d,cy(G,(s*.03,-2.005,1.672),(s,0,.05),0,.052,.0195,.003),.006);d=smin(d,cy(G,(-s*.03,-2.03,1.650),(-s,0,0),0,.036,.014,.002),.005)
        d=smin(d,cy(G,(s*.040,-2.04,1.62),(s,0,0),0,.026,.012,.002),.003);d=smin(d,cy(G,(s*.040,-2.075,1.615),(s,0,0),0,.024,.007,.002),.003)
        return d
    return cast('magneto',(c-.095,-2.165,1.555),(c+.095,-1.945,1.735),.0041,f,M['magalloy'],(.0005,.03,41+s))
def oiltank(M):
    P=[(-1.838,1.055),(-1.832,.770),(-1.402,.752),(-1.352,.775),(-1.346,.835),(-1.575,1.072)]
    def f(G):
        X,F,Z=G;d=ext(pdist(F,Z,P)  ,X,-.450,-.185,.027)
        r=np.sqrt((X+.32)**2+(Z-.917)**2);d=smin(d,smax(np.abs(r-.052)-.004,np.abs(F+1.60)-.247,.003),.006);d=np.maximum(d,-(r-.0485))                  # tunnel to the starter, rolled rims
        k=.0042;c=[((-1.812,1.028),(-1.455,.785)),((-1.808,.795),(-1.600,1.035))]
        for a,b in c: d=smin(d,caps(G,(-.4505,)+a,(-.4505,)+b,k),.006)
        d=smin(d,np.maximum(np.abs(X+.236)-.0045,pdist(F,Z,P)-.006),.003)                                                                          # welded seam flange
        d=smin(d,cy(G,(-.432,-1.530,.985),(-.02,.25,1),0,.050,.0265,.004),.012)
        return d
    return cast('oiltank',(-.468,-1.862,.728),(-.170,-1.318,1.09),.0080,f,M['engblack'],(.0009,.08,51),.0001)
def yoke(M):
    """rear mounting yoke: arch round the damper with two feet"""
    def f(G):
        X,F,Z=G;X=np.abs(X);r=np.sqrt(X*X+(Z-CZ)**2)
        pl=pdist(X,Z,[(-.1,.640),(.10,.642),(.20,.622),(.30,.585),(.372,.572),(.372,.668),(.300,.690),(.258,.745),(.244,.86),(.240,.955),(.215,.985),(.180,.985),(-.1,.985)])
        d=ext(pl,F,-1.905,-1.930,.004);rim=np.maximum(np.abs(pl+.006)-.007,-.02+np.abs(F+1.938)-.018);d=smin(d,np.maximum(np.abs(pl+.006)-.0065,np.abs(F+1.935)-.036),.005)
        d=np.maximum(d,-np.maximum(r-.203,np.abs(F+1.96)-.052));d=smin(d,ext(np.abs(r-.2085)-.0065,F,-1.905,-1.965,.003),.004)
        d=smax(d,Z-.985,.006);d=smin(d,cy((X,F,Z),(.395,-1.935,.560),(0,0,1),0,.112,.0335,.004),.010)
        d=smin(d,bx((X,F,Z),(.395,-1.935,.566),(.095,.095,.014),.004),.005);d=np.maximum(d,-cy((X,F,Z),(.196,-1.90,.715),(0,-1,0),0,.05,.019,.002))
        return d
    return cast('yoke',(-.455,-1.990,.550),(.455,-1.890,1.0),.0068,f,M['engblack'],(.0011,.05,61))
def flywheel(M,K):
    c=(0,-.878,CZ);D=lambda f:A_((0,1,0));o=[]
    def f(G):
        X,F,Z=G;r=np.sqrt(X*X+(Z-CZ)**2);an=np.arctan2(X,Z-CZ);d=ext(r-.305,F,-.914,-.878,.005)
        for s in(-1,1):
            for z in(.962,.812): d=smin(d,cy(G,(s*.302,-.914,z),(0,1,0),0,.030,.036,.004),.012)
        d=smin(d,ext(r-.262,F,-.90,-.8695,.005),.006);d=np.maximum(d,-(ext(pdist(X,Z,rrect(-.062,.062,1.128,1.152,.012,4)),F,-.93,-.86,.002)))
        for s in(-1,1):
            for z in(.962,.812): d=np.maximum(d,-cy(G,(s*.302,-.914,z),(0,1,0),-.01,.05,.0205,.002))
        d=np.maximum(d,-(r-.186));return d
    o.append(cast('flywheel_flange',(-.35,-.925,.57),(.35,-.85,1.205),.0070,f,M['engblack'],(.0008,.05,71)))
    # split clutch collar
    for z0,z1 in((.0028,1.02),(-1.02,-.0028)):
        n=40;th=np.linspace(math.asin(abs(z0) if z0>0 else .0028)/.2,math.pi-math.asin(.0028)/.2,n);R=[]
        prof=[(-.873,.180),(-.873,.2105),(-.858,.2125),(-.846,.2125),(-.842,.2090),(-.822,.2090),(-.813,.2060),(-.810,.202),(-.810,.180),(-.815,.176),(-.838,.176),(-.842,.166),(-.852,.166)]
        for t in th: q=t if z0>0 else t+math.pi;R.append([(r*math.cos(q),F_,CZ+r*math.sin(q)+(.0028 if z0>0 else -.0028)) for F_,r in prof])
        K.put('collar','blackgloss',*loft(R))
    for i in range(16): t=2*math.pi*(i+.5)/16;bolt(K,(.191*math.cos(t),-.8105,CZ+.191*math.sin(t)),(0,1,0),.007,False)
    for i in range(14): t=2*math.pi*(i+.5)/14+.05;bolt(K,(.286*math.cos(t),-.878,CZ+.286*math.sin(t)),(0,1,0),.011,mat='engblack')
    # web plate inside the clutch, six ribs
    K.put('webplate','hubbrown',*LA([(-.880,.182),(-.874,.182),(-.872,.150),(-.866,.146),(-.866,.082),(-.856,.076),(-.856,.040),(-.862,.036),(-.8792,.036)],(0,0,CZ),(0,1,0),64))
    for i in range(6):
        t=2*math.pi*i/6+.26;u=A_((math.cos(t),0,math.sin(t)));K.put('webplate','hubbrown',*BX(A_((0,-.866,CZ))+u*.125,(.10,.016,.014),(u,(0,1,0),np.cross(u,(0,1,0))),.003))
        for a in(-.14,.14): v=A_((math.cos(t+.52+a),0,math.sin(t+.52+a)));bolt(K,A_((0,-.866,CZ))+v*.098,(0,1,0),.010,mat='hubbrown')
    return o
def jacket(K,s):
    """sheet jacket round the exhaust manifold: two half shells with a seam lip, rolled ribs, dents, open flared mouth"""
    C=[(-.918,.446,1.192,.063,.084),(-1.70,.446,1.192,.063,.084),(-1.768,.446,1.190,.062,.080),(-1.84,.440,1.182,.056,.064),(-1.90,.430,1.170,.056,.060),(-1.96,.415,1.158,.063,.065),(-2.01,.400,1.148,.078,.079),(-2.045,.385,1.143,.092,.092),(-2.060,.378,1.142,.0965,.0965)]
    C=A_(C);F_=np.r_[np.linspace(-.907,-1.70,120),np.linspace(-1.706,-2.060,56)];Q=np.stack([np.interp(-F_,-C[:,0],C[:,i]) for i in range(5)],1)
    for i in range(1,5): Q[:,i]=np.convolve(np.pad(Q[:,i],6,'edge'),np.ones(13)/13,'valid')
    r=np.zeros(len(F_))
    for q,a in((-1.000,.0045),(-1.190,.0045),(-1.682,.0045),(-1.765,.0022)): r+=a*np.exp(-((F_-q)/.0045)**2)
    r+=.004*np.exp(-((F_+2.057)/.003)**2);m=40;th=np.arange(m)*2*np.pi/m;R=[];I=[];rng=np.random.default_rng(5+s)
    d=.0018*np.sin(F_[:,None]*9+1.3*np.cos(th)[None]*2+s)+.0008*np.sin(F_[:,None]*31+th[None]*3+s*2)
    for q,t0,a in((-1.32,.9,.0065),(-1.44,1.9,.004),(-1.55,-.5,.004),(-1.10,-.2,.004),(-1.13,1.3,.0045),(-1.25,.3,.004),(-1.74,1.1,.004),(-1.86,.4,.005)): d-=a*np.exp(-((F_[:,None]-q)/.05)**2-(((th[None]-t0+np.pi)%(2*np.pi)-np.pi)/.45)**2)
    pw=lambda v,p:np.sign(v)*np.abs(v)**p
    for i in range(len(F_)):
        c=pw(np.cos(th),.86);z=pw(np.sin(th),.92);_,cx,cz,a,b=Q[i]
        R.append(np.stack([s*(cx+c*(a+r[i]+d[i])),0*th+F_[i],cz+z*(b+r[i]+d[i])],1));I.append(np.stack([s*(cx+c*(a+r[i]+d[i]-.0022)),0*th+F_[i],cz+z*(b+r[i]+d[i]-.0022)],1))
    K.put('jacket','jacket',*loft(R+I[::-1],wrap=True),50)
    # seam lip on the outer lower edge, with its screws
    a=-.62;L=[]
    for i in range(0,len(F_)-1,2):
        _,cx,cz,w,b=Q[i];c=math.cos(a)**.86;z=-abs(math.sin(a))**.92;p=A_((cx+c*(w+d[i,int((a%6.283)/6.283*m)%m]-.004),F_[i],cz+z*(b-.004)));u=nrm((.92,0,-.38));n=A_((.38,0,.92));wv=.0012*math.sin(F_[i]*40+s)
        L.append([(s*q[0],q[1],q[2]) for q in(p-n*.0022+n*wv,p+u*.0165-n*.0022+n*wv*2,p+u*.018+n*wv*2,p+u*.0165+n*.0022+n*wv*2,p+n*.0022+n*wv)])
        if i in(8,30,56,78,100,118,140,156): bolt(K,[(s*q[0],q[1],q[2]) for q in[p+u*.010+n*(.0022+wv*1.5)]][0],(s*.38,0,.92),.0065)
    K.put('jacket','jacket',*loft(L),40)
    # blank cover: big two-cornered plate with a nut in either corner, on a raised pad (photo 10)
    f0=-1.601 if s>0 else -1.548;u=A_((0,1,0));n=nrm((s*.55,0,.835));w=nrm(np.cross(n,u))*(1 if np.cross(n,u)[2]>0 else -1);o_=A_((s*.4715,f0,1.2655))+n*.0055
    def lens(L,h,r=.012,k=26):      # two arcs meeting in rounded corners
        t_=np.linspace(-1,1,k);y=lambda q:r*.9+(h-r*.9)*np.maximum(1-np.abs(q)**2.05,0)**.92;U=[(q*(L-r),y(q)) for q in t_];e=[(L-r+r*math.sin(a)*1.,r*.9*math.cos(a)) for a in np.linspace(.35,math.pi-.35,7)];return U+e+[(q,-z) for q,z in U[::-1]]+[(-q,-z) for q,z in e]
    hexa=lens(.086,.055);K.put('jacketplate','jacket',*PL([(x*1.05,y*1.05) for x,y in hexa],o_,u,w,n,-.034,.0015,.003));K.put('jacketplate','jacketpl',*PL(hexa,o_,u,w,n,.0010,.0060,.0014))
    for q in(-.0725,.0725): bolt(K,o_+u*q+n*.0060,n,.0085,mat='jacketpl')
    # dark front sleeve with its two rolled beads, between the jacket and the firewall recess
    T_=np.arange(40)*2*np.pi/40;S_=lambda f,k:np.stack([s*(.446+np.sign(np.cos(T_))*np.abs(np.cos(T_))**.86*(.063+k)),0*T_+f,1.192+np.sign(np.sin(T_))*np.abs(np.sin(T_))**.92*(.084+k)],1)
    P_=[(-.936,.0012),(-.930,.0030),(-.922,.0032),(-.9195,.0062),(-.9155,.0070),(-.9115,.0062),(-.909,.0030),(-.9035,.0030),(-.901,.0055),(-.8985,.0060),(-.896,.0055),(-.8935,.0025),(-.880,.0015),(-.869,.0020)]
    K.put('jacket','engblack',*loft([S_(f,k) for f,k in P_]+[S_(f,k-.003) for f,k in P_[::-1]],wrap=True),50)
    bolt(K,(s*.533,-1.069,1.205),(s,0,.1),.010);bolt(K,(s*.470,-.930,1.2755),(0,0,1),.008,stud=True);K.put('jacket','bare',*TB([(s*.470,-.930,1.110),(s*.470,-.930,1.275)],.0035,8))
    # manifold inside: stubs and collector, flange, tail pipe to the port in the rear plate
    K.put('manifold','exhrust',*TB(cr([(s*.440,-.945,1.190),(s*.440,-1.3,1.186),(s*.440,-1.70,1.180),(s*.425,-1.84,1.165),(s*.385,-1.98,1.146),(s*.376,-2.05,1.142)],.03),.0485,24))
    for i in range(6): b=-1.025-.148*i;K.put('manifold','exhrust',*TB(cr([(s*.362,b,1.222),(s*.402,b,1.226),(s*.430,b-.02,1.205)],.012),.034,14))
    K.put('manifold','exhrust',*PL(rrect(-.055,.055,-.055,.055,.012),(s*.376,-2.045,1.142),(1,0,0),(0,0,1),(0,1,0),-.008,.008,.002))
    for a in(-1,1):
        for b in(-1,1): bolt(K,(s*.376+a*.042,-2.053,1.142+b*.042),(0,-1,0),.010,mat='exhrust')
def filters(M,K):
    """two drum air filters in tandem"""
    x=.010-DX;o=[]
    for i,F in enumerate((AF[0][1],AF[1][1])):
        c=(x,F,0);up=(0,0,1);sd=80
        dr=[(1.584,.110),(1.573,.150),(1.572,.178),(1.5745,.190),(1.581,.199),(1.590,.2030),(1.603,.2040),(1.6045,.2052),(1.609,.2052),(1.6105,.2040),(1.655,.2046),(1.712,.2040),(1.7150,.2034),(1.7155,.2000),(1.700,.1975)]
        v,f=LA(dr,c,up,96);K.put('filter_drum','filtblk',wob(v,.0010,9,i),f,40)
        K.put('filter_drum','ink',*RG([(1.690,.1905),(1.735,.1905),(1.735,.1885),(1.690,.1885)],c,up,48))
        # lid: rolled rim, dusty gutter, raised ring, dish
        pr=[(1.737,.186),(1.731,.198),(1.7255,.2015),(1.7250,.2032),(1.7280,.2042),(1.744,.2046),(1.7478,.2072),(1.7490,.2118),(1.7520,.2130),(1.7590,.2131),(1.7628,.2120),(1.7638,.2100),(1.7630,.2078),(1.7600,.2058),(1.7588,.2020),(1.7586,.1960),(1.7600,.1918),(1.7640,.1875),(1.7672,.1820),(1.7683,.1740),(1.7682,.1600),(1.7672,.1440),(1.7640,.1280),(1.7580,.1130),(1.7500,.1000),(1.7425,.0880),(1.7385,.0790),(1.7372,.0700),(1.7352,.0600),(1.7342,.0540),(1.7338,.0250)]
        if i: pr=[(1.712,.180)]+pr[1:-3]+[(1.7345,.0600),(1.7190,.0570),(1.7170,.0530),(1.7166,.0250)]        # the rear one is open: a cup with the wing nut in it
        q=[];pr=A_(pr);s_=np.r_[0,np.cumsum(np.hypot(*np.diff(pr,axis=0).T))];t=np.unique(np.r_[s_,np.linspace(s_[14],s_[-1],46)]);prof=list(zip(np.interp(t,s_,pr[:,0]),np.interp(t,s_,pr[:,1])))
        v,f=LA(prof,c,up,288)
        r=np.hypot(v[:,0]-x,v[:,1]-F);top=(v[:,2]>1.7365)&(r<.197)&(r>.07);v0=v;v=wob(v,.0004,9,7+i);kf=np.clip((r-.075)/.03,0,1)[:,None];v=v0+(v-v0)*kf
        if i: rng=np.random.default_rng(3);z=zoom(rng.standard_normal((135,135)),4,order=2);ix=((v[:,0]-x+.22)/.44*539).astype(int).clip(0,539);iy=((v[:,1]-F+.22)/.44*539).astype(int).clip(0,539);v[top,2]+=(z[ix,iy]*.00015*np.clip((r-.084)/.02,0,1))[top]
        rr=np.hypot(v[:,0]-x,v[:,1]-F);an=np.arctan2(v[:,1]-F,-(v[:,0]-x));da=(an+math.pi/6)%(math.pi/3)-math.pi/6;m=(v[:,2]>1.7365)&(rr>.066)&(rr<.128)      # six pressed gussets bridge the hollow round the centre: a narrow soft ridge with a rounded tip
        w_=.0036+.0012*(rr-.07)/.05;tip=np.clip((.124-rr)/.010,0,1);lift=(.0052*np.clip((rr-.062)/.012,0,1)*np.clip((.132-rr)/.030,0,1)+.0006)*np.sqrt(tip)*np.exp(-((rr*np.sin(da))/w_)**2);v[m,2]+=lift[m]
        K.put('filter_lid'+str(i),'filtlid',v,f,45)
        for k in range(5): a=k*1.257+.4+i;K.put('filter_drum','ink',*BX((x+.2046*math.cos(a),F+.2046*math.sin(a),1.6005),(.028,.0012,.0035),((-math.sin(a),math.cos(a),0),(math.cos(a),math.sin(a),0),(0,0,1)),.0004))
        for k in range(4): a=k*1.571+.9+i*.5;q=A_((x+.2042*math.cos(a),F+.2042*math.sin(a),1.704));K.put('filter_drum','filtblk',*BX(q,(.030,.003,.018),((-math.sin(a),math.cos(a),0),(math.cos(a),math.sin(a),0),(0,0,1)),.001))
    # front lid: cap with raised lettering and a little chain
    F=AF[0][1];K.put('filter_cap','filtlid',*LA([(1.733,.0660),(1.7360,.0690),(1.7470,.0697),(1.7505,.0690),(1.7520,.0670),(1.7524,.0640)],(x,F,0),(0,0,1),72),40)
    up=V(.57,-.82,0)
    for t,off in(('Zur Filterreinigung',.0105),('Deckel abnehmen',-.0135)): o.append(text('filtertext',t,frame(V(x,F,1.7526)+up*off,V(0,0,1),up),.0125,M['filtlid'],.0018));o[-1]['lo']=0
    P=cr([(x+.045,F+.056,1.7535),(x+.040,F+.072,1.744),(x+.022,F+.088,1.7462),(x+.000,F+.098,1.7515),(x-.018,F+.103,1.7545)],.0042)
    for k,(p,q) in enumerate(zip(P,P[1:])):
        d=nrm(q-p);u,w,_=basis(d);u=u if k%2 else w;K.put('filter_chain','trackspare',*TB([p+d*.0021+d*math.cos(t)*.0032+u*math.sin(t)*.0019 for t in np.arange(8)*math.pi/4],.0006,5,True))
    # rear lid: cap missing; rolled ring with a gap, brass thumb nut on a cross rod
    F=AF[1][1];g=np.linspace(-.12,5.95,64);K.put('filter_ring','filtblk',*TB([(x+.0635*math.cos(t),F-.0635*math.sin(t),1.7425+.0015*math.sin(t*2)) for t in g+.12],.0052,12),60)
    K.put('filter_well','welldust',*LA([(1.7150,.0548),(1.7176,.0545),(1.7180,.050),(1.7176,.030),(1.7178,.012)],(x,F,0),(0,0,1),48),50)
    K.put('filter_nut','brassd',*LA([(1.716,.021),(1.7215,.021),(1.7220,.0125),(1.7440,.0125),(1.7445,.0168),(1.7600,.0170),(1.7625,.0155),(1.7628,.0060),(1.7650,.0055)],(x,F,0),(0,0,1),32));K.put('filter_nut','brassd',*TB([(x-.052,F-.003,1.7520),(x+.052,F+.003,1.7520)],.0034,12))
    return o
def stadium(x,f0,f1,r,n=14):
    """rounded-end outline running along F: list of (x,F)"""
    return [(x+r*math.cos(t),f1-r+r*math.sin(t)) for t in np.linspace(0,math.pi,n)]+[(x+r*math.cos(t),f0+r+r*math.sin(t)) for t in np.linspace(math.pi,2*math.pi,n)]
def tops(K,s):
    """what sits on one valve cover: long access lid, star nuts, bolts, filler, name, plates"""
    sh=0 if s>0 else -.024;x0,f0,f1,R=.2505,-1.723+sh,-.933+sh,.0485;sx=lambda p:(s*p[0],p[1],p[2])
    ring=lambda r,z,x=x0,a=f0,b=f1,Rr=R:[(s*x_,F_,z) for x_,F_ in stadium(x,a+(Rr-r),b-(Rr-r),r)]
    K.put('strip','strippaint',*loft([ring(r,z) for r,z in((.0470,1.4775),(.0480,1.4795),(.0485,1.4870),(.0475,1.4895),(.0455,1.4905),(.0425,1.4905),(.0405,1.4890),(.0385,1.4862),(.0360,1.4850),(.0190,1.4850),(.0180,1.4868),(.0165,1.4874))]),40)
    K.put('strip','gasket',*loft([ring(r,z) for r,z in((.0486,1.478),(.0500,1.4785),(.0503,1.4805),(.0490,1.4822),(.0480,1.4822))]),40)
    for i,f in enumerate((-1.069+sh,-1.357+sh,-1.650+sh)): K.put('strip','engblack',*LA([(1.483,.024),(1.4905,.022),(1.493,.017)],(s*.2535,f,0),(0,0,1),24));star(K,(s*.2535,f,1.4925),(s*.02,0,1),.0355,rot=.3*i+.2,mat='knobblk',h=.029)
    n=nrm((s*.42,0,.907));capnut(K,A_((.3735,-1.1195,1.4385) if s>0 else (-.3865,-1.036,1.4265)),n,.0335,mat='knobblk',h=.024,rot=.1)
    for b in((-1.118,-1.403,-1.690) if s>0 else (-1.133,-1.418,-1.705)): bolt(K,(s*.3205,b,1.4925),(0,0,1),.009,mat='engblack' if b<-1.5 else 'bare',stud=True)
    for b in BOLT_F: bolt(K,(s*.3680,b,1.3190),sx(BANK),.0105)
    for f in(-1.0,-1.24,-1.45): K.put('strip','engblack',*BX((s*.3035,f,1.4835),(.014,.022,.006),None,.0015))
    if s<0:      # LINKS: smooth pressed cap on a short neck
        c=(-.355,-1.820,0);K.put('fillercap','engblack',*LA([(1.488,.0475),(1.4975,.0475),(1.4985,.0455),(1.4990,.0400),(1.5200,.0395),(1.5205,.0425),(1.5225,.0442),(1.5330,.0445),(1.5375,.0425),(1.5400,.0370),(1.5412,.0270),(1.5415,.0)],c,(0,0,1),56),40)
        K.put('fillercap','gasket',*LA([(1.4966,.0505),(1.4982,.0508),(1.4990,.0495),(1.5000,.0440)],c,(0,0,1),48))
    else:        # RECHTS: flat screwed plate with square key holes, rim worn bright
        c=A_((.355,-1.812,1.5));sq=[]
        for k in range(4): a=math.pi/2*k+.86;m=(.033*math.cos(a),.033*math.sin(a));sq.append([(m[0]+.0058*math.cos(a+math.pi/4+math.pi/2*j),m[1]+.0058*math.sin(a+math.pi/4+math.pi/2*j)) for j in range(4)])
        K.put('fillercap','engblack',*PL(circ((0,0),.0480,64),c,(1,0,0),(0,1,0),(0,0,1),.0195,.0310,.0022,sq));K.put('fillercap','engblack',*LA([(-.004,.0470),(.0200,.0470),(.0200,.020)],c,(0,0,1),48));K.put('fillercap','bare',*LA([(.0205,.0484),(.0240,.0486),(.0250,.0478)],c,(0,0,1),64))
        for q in sq:
            q=A_(q);
            for i in range(4): a,b=q[i],q[(i+1)%4];K.put('fillercap','engblack',*TB([tuple(c+A_((a[0],a[1],.0312))),tuple(c+A_((b[0],b[1],.0312)))],.0016,6))
def marks(M,B,s):
    """cast names, plates and the stencilled field: laid on the finished cover"""
    o=[];d=nrm((-s*.80,0,-.60))
    fr=lambda x,F,z,h=.0:(lambda p,n:(frame(V(*p)+V(*n)*h,V(*n),V(0,0,1)),p,n))(*seat(B,(s*x,F,z),d))
    if s>0:
        q0,dq=A_((0.4534-DX,-1.6371,2.9721)),RD;p,n_=seat(B,q0,dq);Mx=frame(V(*p),V(*n_),V(0,0,1));o.append(raised(text('castname','RECHTS',Mx,.0205,M['engblack'],.0036,width=.077),Mx,B,.0036))
        for dq,w,mt in(((-0.0635, 0.07521, -0.99514),(.107,.043),'plateal'),((-0.04383, 0.07424, -0.99628),(.107,.026),'engblack'),((-0.0522, 0.38314, -0.92221),(.138,.056),'plateal')):      # lines of sight of photo 10 through the middle of each plate
            p,n_=seat(B,(0.4534-DX,-1.6371,2.9721),dq);Mx=frame(V(*p),V(*n_),V(0,0,1));o.append(raised(grid(boxo('nameplate',Mx,(w[0],.0012,w[1]),M[mt],.0003,1),.010),Mx,B,.0018))
            for a in(-1,1):
                for b in(-1,1):
                    t=Mx@Vector((a*(w[0]/2-.006),.03,b*(w[1]/2-.006)));r=B.ray_cast(t,-V(*n_),.1)
                    if r[0] is not None: o+=rivet('platescrew',r[0]+r[1]*.0009,r[1],M['copperd'],.0030)
    else:
        Mx,_,_=fr(.55,-1.208,1.594);o.append(raised(text('castname','LINKS',Mx,.0205,M['engblack'],.0036,width=.066),Mx,B,.0036))
        # grey field with the chipped stencil HG/11/184/S9 (photo 05): sheet draped over the flank
        n,m=60,10;v=[];
        for i in range(n):
            for j in range(m): F=-1.742+(.632)*i/(n-1);p,nn=seat(B,(-.60,F,1.623-.098*j/(m-1)),d);v.append(p+nn*.0006)
        me=mesh('decal_field',A_(v)*[1,-1,1],[strip(n,m,False)],M['regpaint'],60);me.data.flip_normals() if me.data.polygons[0].normal.x>0 else None;me['lo']=0;o.append(me)
        Mx,p,nn=fr(.60,-1.430,1.574,.0010);t=text('decal_stencil','HG/11/184/S9',Mx,.088,M['paper'],.0004,width=.585);bend_on(t,B,d,.0010);t['lo']=0;o.append(t)
    return o
def raised(o,Mx,B,h):
    """cast lettering: every letter stands h proud of the curved surface below it"""
    I=Mx.inverted();n=(Mx.to_3x3()@Vector((0,1,0))).normalized()
    for v in o.data.vertices:
        l=I@v.co;p=Mx@Vector((l.x,.04,l.z));r=B.ray_cast(p,-n,.12)
        if r[0] is not None: v.co=r[0]+n*((h-.0006) if l.y>0 else -.0025)
    o.data.update();return o
def bend_on(o,B,d,h):
    """drape a flat marking on the surface below it"""
    dv=V(*d);bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.triangulate(bm,faces=bm.faces)
    for _ in range(4):
        L=[q for q in bm.edges if q.calc_length()>.012]
        if L: bmesh.ops.subdivide_edges(bm,edges=L,cuts=1,use_grid_fill=False);bmesh.ops.triangulate(bm,faces=[q for q in bm.faces if len(q.verts)>3])
    bm.to_mesh(o.data);bm.free()
    for v in o.data.vertices:
        r=B.ray_cast(v.co-dv*.05,dv,.12)
        if r[0] is not None: v.co=r[0]+r[1]*h
    o.data.update()
def valley(M,K):
    """intake manifold, four carburettors, rods and small lines in the V"""
    def f(G):
        X,F,Z=G;d=bx(G,(0,-1.400,1.485),(.236,.905,.130),.020)
        for c in AF: d=smin(d,cy(G,(c[0]*.6,c[1],1.53),(0,0,1),0,.0445,.094,.003),.010)
        for i in range(6): d=smin(d,caps((np.abs(X),F,Z),(.09,-1.03-.148*i,1.450),(.215,-1.03-.148*i,1.350),.024),.02)
        for c in(-1.16,-1.58): d=smin(d,bx((np.abs(X),F,Z),(.12,c,1.455),(.10,.10,.07),.01),.012)
        d=smin(d,bx(G,(0,-1.400,1.425),(.250,.93,.10),.012),.01);return d
    o=[cast('manifold_in',(-.25,-1.875,1.325),(.25,-.920,1.585),.0080,f,M['engblack'],(.0008,.07,81))]
    K.put('manifold_lip','engblack',*PL(rrect(-.137,.137,-1.862,-.938,.03),(0,0,0),(1,0,0),(0,1,0),(0,0,1),1.5165,1.5290,.002));K.put('manifold_lip','red',*PL(rrect(-.1385,.1385,-1.8635,-.9365,.03),(0,0,0),(1,0,0),(0,1,0),(0,0,1),1.5135,1.5165,.0005));K.put('manifold_lip','engblack',*PL(rrect(-.1365,.1365,-1.8615,-.9385,.03),(0,0,0),(1,0,0),(0,1,0),(0,0,1),1.500,1.5135,.001))
    for s in(-1,1):
        for b in(-.97,-1.13,-1.363,-1.500,-1.665,-1.82): bolt(K,(s*.1275,b,1.529),(0,0,1),.010,stud=True)
        for c in(-1.160,-1.580):     # twin-choke Solex bodies, light alloy
            x=s*.168;K.put('carb','carbdark',*BX((x,c,1.478),(.062,.140,.060),None,.004));K.put('carb','carbdark',*BX((x,c,1.5125),(.068,.150,.012),None,.002));K.put('carb','carbdark',*BX((x,c,1.5270),(.058,.132,.022),None,.005));K.put('carb','carbdark',*BX((x,c,1.430),(.050,.120,.050),None,.004))
            for a in(-.066,-.022,.022,.066): 
                for q in(-1,1): screw(K,(x+q*.0285,c+a,1.5185),(0,0,1),.0042)
            for a in(-.034,.034): K.put('carb','brassd',*LA([(0,.011),(.006,.011),(.008,.009),(.008,.004),(.004,.0038)],(x+s*.030,c+a,1.482),(s,0,0),6));K.put('carb','carbdark',*LA([(0,.020),(.007,.019),(.010,.014)],(x,c+a,1.537),(0,0,1),24))
            K.put('carb','oilsteel',*TB([(x+s*.012,c-.092,1.462),(x+s*.012,c+.092,1.462)],.0045,10));K.put('carb','oilsteel',*BX((x+s*.012,c+.088,1.478),(.010,.005,.044),None,.001));K.put('carb','oilsteel',*BX((x+s*.012,c-.088,1.478),(.010,.005,.044),None,.001))
            K.put('carb','carbdark',*LA([(0,.013),(.020,.013),(.022,.010)],(x+s*.02,c+.070,1.505),(0,1,0),16));union(K,(x+s*.020,c+.092,1.505),(0,1,0),.013)
        z=1.5335;x=s*.176
        # steel rod with ball ends and turnbuckle, then the black line running forward
        K.put('rods','bare',*TB([(x,-1.566,z),(x+s*.004,-1.43,z)],.0052,12));K.put('rods','bare',*LA([(0,.0),(.0012,.005),(.005,.0095),(.0095,.0108),(.014,.0095),(.018,.005),(.019,0)],(x,-1.5755,z),(0,1,0),18),50)
        union(K,(x+s*.004,-1.434,z),(0,1,0),.0165,'brassd',n=1);union(K,(x+s*.004,-1.400,z),(0,1,0),.0165,'brassd',n=1);K.put('rods','bare',*TB([(x+s*.004,-1.44,z),(x+s*.005,-1.355,z)],.0065,12))
        P=[(x+s*.005,-1.36,z),(x+s*.004,-1.25,z+.001),(x+s*.004,-1.10,z-.012),(x,-.99,z-.022),(s*.160,-.925,z-.030),(s*.110,-.895,z-.028),(s*.075,-.905,z-.04)]
        K.put('smallpipes','wireblk',*TB(cr(P,.01),.0055,10));K.put('smallpipes','wireblk',*TB(cr([(s*.080,-.900,1.47),(s*.150,-.915,1.500),(s*.186,-.985,1.493),(s*.212,-1.08,1.4875),(s*.2125,-1.4,1.4875),(s*.211,-1.70,1.4885),(s*.218,-1.765,1.500)],.012),.0055,10));K.put('smallpipes','wireblk',*TB(cr([(s*.090,-.930,1.45),(s*.175,-.965,1.478),(s*.200,-1.08,1.481),(s*.2008,-1.62,1.482)],.012),.0040,8))
        # clutch of levers on the throttle shaft
        u_=nrm((.35*s,.93,0));w_=nrm((.93,-.35*s,0));c_=A_((s*.150,-1.392,1.5275));K.put('rods','oilsteel',*PL([(-.026,-.0062),(.024,-.0042),(.030,-.0030),(.032,0),(.030,.0030),(.024,.0042),(-.026,.0062),(-.032,.0045),(-.034,0),(-.032,-.0045)],c_,u_,w_,(0,0,1),-.0025,.0025,.0008))
        for q,r_,h_ in((-.026,.0088,.0062),(.026,.0062,.0052)): K.put('rods','oilsteel',*LA([(-h_,r_),(h_*.8,r_),(h_,r_*.88)],c_+u_*q,(0,0,1),20));K.put('rods','oilsteel',*LA([(h_*.9,.0030),(h_+.0045,.0030),(h_+.0052,.0024)],c_+u_*q,(0,0,1),12))
        K.put('rods','oilsteel',*TB([c_+u_*.026+A_((-.007,0,.0088)),c_+u_*.026+A_((.007,0,.0088))],.0010,6))
    K.put('redtag','plugred',*BX((.145,-1.345,1.532),(.020,.026,.006),((.9,.3,0),(-.3,.9,0),(0,0,1)),.001));K.put('redtag','bare',*TB(cr([(.143,-1.352,1.537),(.152,-1.40,1.541),(.156,-1.47,1.536)],.01),.0012,6));K.put('redtag','bare',*TB([(.145+.007*math.cos(t),-1.352+.007*math.sin(t),1.5375) for t in np.arange(16)*math.pi/8],.0011,6,True))
    return o
PLATE=[(0.2047, -1.6494), (0.1893, -1.6824), (0.1742, -1.71), (0.1709, -1.7201), (0.1787, -1.7378), (0.2033, -1.7494), (0.2149, -1.7362), (0.2299, -1.7276), (0.2506, -1.7246), (0.2733, -1.7212), (0.2931, -1.7092), (0.3014, -1.6845), (0.3031, -1.6483), (0.3015, -1.6164), (0.262, -1.64), (0.235, -1.64)]       # outline (x,F) of the aluminium plate under the end of the long lid
RD=(-0.04878,0.03070,-0.99834)          # line of sight of photo 10 through the middle of the word RECHTS
def rear_top(M,K):
    """magneto conduits, plates, coolant necks, brackets behind the filters"""
    K.put('dataplate','alu',*BX(((.1035-DX),-1.899,1.7605),(.0270,.0270,.0012),None,.0003))
    for a in(-1,1):
        for b in(-1,1): screw(K,((.1035-DX)+a*.010,-1.899+b*.010,1.7610),(0,0,1),.0016,'brassd')
    for x in(-.10,-.045,.07,.125): bolt(K,(x,-1.9285,1.728),(0,-1,0),.008,mat='engblack')
    for t in np.arange(8)*math.pi/4+.39: bolt(K,(.0915*math.cos(t),-2.1645,1.452+.0915*math.sin(t)),(0,-1,0),.009,mat='engblack')
    K.put('fancover','engblack',*LA([(0,.093),(.004,.093),(.006,.090),(.008,.076),(.013,.073),(.0145,.068),(.0145,.013),(.013,.010),(.013,.0)],(0,-2.1645,1.452),(0,-1,0),56))
    K.put('fancover','engblack',*PL(rrect(-.055,.055,-.050,.050,.014),(0,-2.092,1.330),(1,0,0),(0,0,1),(0,-1,0),-.002,.008,.002))
    for a in(-.042,.042):
        for b in(-.037,.037): bolt(K,(a,-2.100,1.330+b),(0,-1,0),.008,mat='engblack')
    for s in(-1,1):
        for t in np.arange(6)*math.pi/3: bolt(K,(s*.1525,-1.998+.055*math.cos(t),1.452+.055*math.sin(t)),(s,0,0),.0085,mat='engblack')
        c=s*.085                                                 # magneto screws, name band, cap clip
        for a in(-1,1):
            for b in(-1.975,-2.092): screw(K,(c+a*.0580,b,1.7065),(a*.55,0,.83),.0062,'engblack');bolt(K,(c+a*.052,b,1.605),(0,0,1),.007,mat='bare')
        t=np.linspace(.75,2.4,14);K.put('magneto_band','black',*loft([[(c+r*math.cos(q),f,1.655+r*math.sin(q)) for r,f in((.0632,-2.088),(.0640,-2.088),(.0640,-2.106),(.0632,-2.106))] for q in t]));K.put('magneto_band','alu',*loft([[(c+r*math.cos(q),f,1.655+r*math.sin(q)) for r,f in((.0638,-2.091),(.0643,-2.091),(.0643,-2.103),(.0638,-2.103))] for q in np.linspace(1.3,1.85,6)]))
        # ribbed brass conduit from the end of the lid to the magneto, bare elbows at both ends
        a0=A_((s*.215,-1.741,1.489));K.put('conduit_plate','aludull',*PL(PLATE,(0,0,0),(s,0,0),(0,1,0),(0,0,1),1.4830,1.4880,.0009))
        K.put('elbows','bare',*TB(cr([a0+(0,0,-.004),a0+(0,0,.030),a0+(-s*.003,-.012,.046),a0+(-s*.006,-.042,.052)],.004),.0135,18));K.put('elbows','bare',*LA([(0,.018),(.006,.018),(.008,.015)],a0,(0,0,1),24));clip(K,a0+(-s*.006,-.040,.052),(-s*.1,-1,.06),.0155,.010,(0,0,1))
        c0=a0+(-s*.006,-.036,.052);c1=A_((s*.158,-2.042,1.678))
        P=[c0,c0+(-s*.003,-.05,.004),(s*.187,-1.90,1.562),(s*.181,-1.985,1.594),(s*.180,-2.028,1.632),(s*.179,-2.043,1.664)];K.put('conduit','conduit',*ribbed(P,.0128,.0044,.0014,16),70)
        K.put('elbows','bare',*TB(cr([(s*.180,-2.036,1.640),(s*.178,-2.041,1.660),(s*.170,-2.027,1.676),(s*.160,-2.008,1.676),(s*.124,-2.005,1.674)],.004),.0135,18));K.put('elbows','bare',*LA([(0,.0165),(.011,.0165),(.012,.0145)],(s*.130,-2.005,1.6745),(s,0,0),6));K.put('elbows','conduit',*LA([(0,.0158),(.018,.0158)],(s*.1800,-2.034,1.632),(-s*.05,-.18,.95),24))
        # coolant neck: swan-necked casting with bolted foot
        N=cr([(q[0]-DX,q[1],q[2]) for q in [(s*.226,-1.888,1.325),(s*.243,-1.922,1.375),(s*.256,-1.926,1.430),(s*.2525,-1.929,1.478),(s*.244,-1.948,1.516),(s*.244,-1.985,1.541),(s*.2455,-2.013,1.559),(s*.2475,-2.031,1.576)]],.008);r=np.interp(np.linspace(0,1,len(N)),[0,.12,.35,.75,.94,.95,1],[.036,.033,.0325,.0335,.0345,.0365,.0365]);K.put('neck','engblack',*TB(wob(N,.0015,20,s),r,32),60)
        K.put('neck','engblack',*PL(rrect(-.062,.062,-.032,.032,.022),(s*.226-DX,-1.892,1.332),(.8,0,-.6*s),(0,1,0),(s*.5,0,.8),-.012,.004,.003))
        for a in(-1,1): bolt(K,(s*.226-DX+a*.040,-1.892,1.338-s*a*.030),(s*.5,0,.8),.010,mat='engblack')
        # black flat stay from the manifold to the case; thin line into the neck
        q=[(s*.139,-1.798,1.533),(s*.143,-1.838,1.533),(s*.170,-1.884,1.531),(s*.166,-1.935,1.534),(s*.138,-1.985,1.560)];K.put('stay','engblack',*TB(arc(q,.012),.010,8,sect=lambda t:(np.sign(np.cos(t))*np.abs(np.cos(t))**.3*.22,np.sign(np.sin(t))*np.abs(np.sin(t))**.3),up=(0,0,1)),40);bolt(K,(s*.139,-1.803,1.5355),(0,0,1),.009);bolt(K,(s*.165,-1.925,1.5365),(0,0,1),.008)
        K.put('smallpipes','wireblk',*TB(cr([(s*.226,-1.770,1.505),(s*.240,-1.800,1.515),(s*.256,-1.850,1.512),(s*.256,-1.900,1.507),(s*.255,-1.945,1.505)],.008),.0055,10));union(K,(s*.255,-1.928,1.506),(0,-1,0),.017,'brassd')
def front_end(M,K):
    """gear cover in the V, governor, coolant stubs, lines above the flywheel"""
    def f(G):
        X,F,Z=G;p=smin(np.sqrt(X*X+(Z-1.340)**2)-.112,pdist(X,Z,[(-.128,1.300),(-.05,1.225),(.05,1.225),(.128,1.300),(.105,1.40),(-.105,1.40)]),.02);d=ext(p,F,-.94,-.898,.010)
        r=np.sqrt(X*X+(Z-1.335)**2+((F+.918)*2.2)**2);d=smin(d,smax(r-.088,-.93-F,.004),.012);d=smin(d,smax(caps(G,(.012,-.885,1.345),(.085,-.900,1.270),.030),F+.877,.012),.012)
        d=smin(d,cy(G,(0,-.90,1.335),(0,1,0),0,.032,.016,.004),.004);d=smin(d,cy(G,(0,-.92,1.44),(0,0,1),0,.026,.024,.004),.01)
        for x,z in((-.118,1.300),(.118,1.300),(-.045,1.232),(.045,1.232),(-.095,1.400),(.095,1.400),(0,1.455)): d=smin(d,cy(G,(x,-.94,z),(0,1,0),0,.044,.013,.003),.008)
        return d
    o=[cast('gearcover',(-.15,-.95,1.205),(.15,-.845,1.49),.0050,f,M['engblack'],(.0009,.05,91))]
    for x,z in((-.118,1.300),(.118,1.300),(-.045,1.232),(.045,1.232),(-.095,1.400),(.095,1.400)): bolt(K,(x,-.8965,z),(0,1,0),.009,mat='engblack')
    p=(-.079,-.962,1.505);K.put('governor','black',*LA([(0,.030),(.004,.040),(.012,.043),(.013,.047),(.018,.047),(.019,.043),(.023,.043),(.024,.0475),(.030,.0475),(.031,.043),(.035,.043),(.036,.0475),(.042,.0475),(.044,.044),(.050,.042),(.052,.022),(.064,.020),(.066,.015)],p,(0,1,0),48))
    for t in np.arange(6)*math.pi/3: bolt(K,(p[0]+.034*math.cos(t),p[1]+.0505,p[2]+.034*math.sin(t)),(0,1,0),.0065)
    K.put('governor','magalloy',*rbox((-.052,-.976,1.500),(.046,.030,.088),.011));K.put('governor','magalloy',*LA([(-.03,.0165),(.004,.0165),(.012,.0140),(.0175,.0085),(.0190,.0)],(-.052,-.977,1.547),(0,0,1),28))
    for z in(1.505,1.471): K.put('governor','magalloy',*LA([(0,.0145),(.010,.0140),(.016,.0105),(.0185,.0)],(-.072,-.974,z),(-1,0,0),24))
    K.put('governor','engblack',*PL([(-.998,1.445),(-.998,1.542),(-1.040,1.542),(-1.052,1.530),(-1.052,1.445)],(-.074,0,0),(0,1,0),(0,0,1),(1,0,0),-.004,.004,.0012));[bolt(K,(-.079,f,z),(-1,0,0),.009,mat='bare') for f,z in((-1.031,1.527),(-1.006,1.531))]
    K.put('governor','engblack',*BX((-.055,-1.02,1.452),(.045,.050,.020),None,.004))
    for P,r in(([(-.03,-.935,1.51),(-.005,-.93,1.56),(.03,-.94,1.53),(.02,-.99,1.51)],.005),([(-.110,-.930,1.53),(-.128,-.915,1.56),(-.140,-.925,1.50),(-.120,-.92,1.42),(-.118,-.905,1.32)],.0055),([(-.080,-.930,1.548),(-.080,-.930,1.585),(-.080,-.930,1.611),(-.080,-.920,1.628),(-.079,-.913,1.610),(-.078,-.910,1.575),(-.077,-.905,1.548),(-.074,-.884,1.541),(-.071,-.878,1.500),(-.068,-.880,1.417),(-.066,-.884,1.366),(-.066,-.888,1.30)],.0052)): K.put('smallpipes','wireblk',*TB(cr(P,.006),r,10))
    union(K,(-.080,-.930,1.558),(0,0,1),.019,'black');K.put('smallpipes','wireblk',*TB(cr([(-.080,-.930,1.550),(-.090,-.945,1.548),(-.112,-.955,1.520),(-.120,-.958,1.46),(-.118,-.950,1.40)],.006),.0055,10))
    for P in([(-.128,-1.02,1.545),(-.150,-.955,1.555),(-.160,-.915,1.515),(-.130,-.895,1.455),(-.105,-.900,1.415)],[(-.120,-1.02,1.540),(-.138,-.96,1.548),(-.145,-.92,1.51),(-.115,-.90,1.46)]): braid(K,'braids','braid',P,.0055)
    for s in(-1,1):      # coolant stubs at the front of the heads
        x=.336;K.put('stubs','engblack',*PL(rrect(-.034,.034,-.026,.026,.012),(s*(x-.012),-.894,1.312),(1,0,0),(0,0,1),(0,1,0),-.022,.000,.002))
        for a,b in((-.026,.016),(.026,-.016)): bolt(K,(s*(x-.012)+a,-.894,1.312+b),(0,1,0),.0075,mat='engblack')
        T=A_((s*.349,-.896,1.476)) if s>0 else A_((-.334,-.888,1.476));a=A_((s*x,-.888,1.352));d=nrm(T-a)
        K.put('stubs','engblack',*TB(cr([(s*(x-.010),-.900,1.312),(s*(x-.004),-.893,1.318),(s*x,-.887,1.340),a+d*.05],.005),.0185,20));K.put('hoses','hoseblk',*LA([(0,.0225),(.002,.0230),(.10 if s>0 else .045,.0230),(.102 if s>0 else .046,.0225)],a+d*.018,d,32));clip(K,a+d*.032,d,.0230,.011,(0,1,0));clip(K,a+d*.108,d,.0230,.011,(s,1,0)) if s>0 else None
    # oil line down the left front to the pump group
    K.put('smallpipes','engblack',*TB(arc([(.135,-.955,1.485),(.150,-.915,1.470),(.140,-.892,1.36),(.158,-.888,1.300),(.262,-.880,1.190),(.300,-.884,1.120),(.302,-.888,.975)],.05),.0105,14));K.put('smallpipes','engblack',*TB(arc([(.120,-.955,1.430),(.150,-.900,1.330),(.180,-.893,1.255),(.250,-.886,1.185)],.05),.0070,12));union(K,(.302,-.888,.995),(0,0,-1),.026,'brassd',n=1)
    K.put('smallpipes','engblack',*BX((.205,-.885,1.345),(.085,.004,.022),((.9,0,-.43),(0,1,0),(.43,0,.9)),.001));bolt(K,(.232,-.883,1.332),(0,1,0),.009)
    return o
def right_side(M,K):
    """oil tank fittings, dipstick, both starters"""
    P=cr([(-.447,-1.534,1.030),(-.478,-1.512,1.070),(-.513,-1.478,1.135),(-.521,-1.455,1.190),(-.512,-1.436,1.245),(-.494,-1.424,1.290)],.008);K.put('dipstick','engblack',*TB(P,.0220,28));d=nrm(P[-1]-P[-3]);u,w,_=basis(d,(0,1,0))
    ov=[(.044*math.cos(t),.028*math.sin(t)) for t in np.arange(32)*math.pi/16];K.put('dipstick','engblack',*PL(ov,P[-1],u,w,d,-.007,.000,.0015));K.put('dipstick','engblack',*PL(ov,P[-1],u,w,d,.0008,.0080,.0015));K.put('dipstick','red',*PL([(a*.97,b*.97) for a,b in ov],P[-1],u,w,d,-.0002,.0010,.0002))
    for a in(-1,1): bolt(K,P[-1]+u*a*.0335+d*.008,d,.0085)
    Q=cr([P[-1]+d*.006,(-.470,-1.412,1.345),(-.436,-1.402,1.450),(-.402,-1.389,1.590),(-.372,-1.375,1.742)],.008);K.put('dipstick','black',*TB(Q,np.interp(np.arange(len(Q)),[0,2,3],[.0125,.0125,.0085]),18));d=nrm(Q[-1]-Q[-4])
    K.put('dipring','dipyellow',*LA([(-.004,.0108),(.016,.0108),(.020,.0085),(.026,.006)],Q[-1],d,20));c=Q[-1]+d*.0375;u=nrm(np.cross(d,(.35,1,0)));K.put('dipring','dipyellow',*TB([c+(d*math.cos(t)+u*math.sin(t))*.0125 for t in np.arange(28)*2*math.pi/28],.0027,10,True))
    # inertia starter (upper): bare steel, geared rear cap, two cast clamps
    a=(0,1,0);c=(-.330,0,.962);K.put('starter','bare',*LA([(-1.352,.020),(-1.352,.072),(-1.348,.0800),(-1.340,.0830),(-1.306,.0834),(-1.304,.0848),(-1.299,.0848),(-1.290,.0815),(-1.284,.0740),(-1.282,.030)],(-.333,0,.951),a,64));K.put('starter','bare',*LA([(-1.300,.058),(-1.266,.062),(-1.264,.074),(-1.262,.0790),(-1.150,.0795),(-1.146,.0770),(-1.050,.0770),(-1.046,.0740),(-.985,.0740),(-.980,.066),(-.93,.066)],c,a,56));K.put('starter','engblack',*LA([(-1.375,.012),(-1.372,.028),(-1.364,.034),(-1.350,.034)],c,a,28));K.put('starter','bare',*LA([(-1.392,.007),(-1.390,.009),(-1.372,.009)],c,a,12))
    K.put('starter','bare',*PL([(-.074,-.03),(-.074,.03),(-.05,.062),(-.02,.070),(-.02,-.070),(-.05,-.062)],(-.330,0,.962),(1,0,0),(0,0,1),(0,1,0),-1.284,-1.262,.004)) if 0 else None
    for t in(.4,1.5,2.6,3.7,4.8,5.9): K.put('starter','ink',*LA([(0,.0035),(.0012,.0035)],(-.333+.0830*math.cos(t),-1.328,.951+.0830*math.sin(t)),(math.cos(t),0,math.sin(t)),10));screw(K,(-.330+.0793*math.cos(t),-1.18,.962+.0793*math.sin(t)),(math.cos(t),0,math.sin(t)),.0035)
    for f in(-1.102,-.993): clampring(K,(-.330,f,.962),.0785,.030,'engblack',(-.62,-.78),mount=(1,.25),lugs=((-.62,.78),(-.80,-.60)))
    # electric starter (lower)
    c=(-.300,0,.800);K.put('starter','black',*LA([(-1.212,.055),(-1.208,.076),(-1.200,.0815),(-1.092,.0820),(-1.088,.0790),(-1.080,.0790),(-1.078,.0825),(-.985,.0825),(-.978,.076),(-.93,.070)],c,a,56));[clampring(K,(-.300,f,.800),.0828,.028,'engblack',(-.45,-.89),mount=(1,.35),lugs=((-.72,.69),(-.72,-.69))) for f in(-1.147,-.999)]
    K.put('starterbox','boxbrown',*rbox((-.352,-1.281,.800),(.078,.118,.088),.016));K.put('starterbox','boxbrown',*BX((-.352,-1.228,.800),(.084,.006,.094),None,.003));K.put('starterbox','engblack',*BX((-.352,-1.219,.800),(.074,.014,.080),None,.004))
    for z,m in((.812,'brassd'),(.780,'brassd')): K.put('starterbox',m,*LA([(0,.0085),(.008,.0085),(.0085,.0045),(.026,.0045)],(-.372,-1.217,z),(0,1,0),6));K.put('starterbox','bare',*LA([(.009,.0095),(.0105,.0095),(.011,.0078),(.018,.0078)],(-.372,-1.217,z),(0,1,0),12));K.put('leads','wireblk',*TB(cr([(-.372,-1.203,z),(-.392,-1.190,z+.01),(-.402,-1.13,z+.03),(-.400,-1.05,.90),(-.395,-.95,1.00),(-.375,-.875,1.07)],.012),.0075,12))
def clampring(K,c,r,w,mat,ear,mount=None,lugs=()):
    """cast half-ring clamp with bolted ears, axis along F"""
    th=np.linspace(0,2*math.pi,48,endpoint=False);K.put('clampring',mat,*loft([[(c[0]+q*math.cos(t),c[1]+f,c[2]+q*math.sin(t)) for q,f in((r,-w/2),(r+.009,-w/2),(r+.011,-w/2+.003),(r+.011,w/2-.003),(r+.009,w/2),(r,w/2))] for t in th],wrap=True))
    e_=nrm((ear[0],0,ear[1]))
    for a,b in lugs:     # cast strap: a lug at either end, its bolt head outwards
        q=nrm((a,0,b));t=nrm((-abs(b)*np.sign(b)*np.sign(a),0,abs(a)*np.sign(b)));p=A_(c)+q*(r+.004)+t*.016;o_=A_((np.sign(a),0,0));f_=np.cross(o_,(0,1,0));K.put('clampring',mat,*BX(p,(.030,w,.044),(o_,(0,1,0),f_),.007));K.put('clampring',mat,*LA([(0,.0135),(.018,.0135),(.020,.012)],p+f_*np.sign(b)*np.sign(f_[2])*.010,o_,20));bolt(K,p+f_*np.sign(b)*np.sign(f_[2])*.010+o_*.0195,o_,.0125)
    for s in(-1,1) if not len(lugs) else ():
        p=A_(c)+e_*s*(r+.022);K.put('clampring',mat,*BX(p-e_*s*.006,(.036,w,.024),(e_,(0,1,0),np.cross(e_,(0,1,0))),.005))
        q=np.cross(e_,(0,1,0));bolt(K,p+q*.0118+e_*s*.002,q,.010);bolt(K,p-q*.0118+e_*s*.002,-q,.010)
    if mount: m=nrm((mount[0],0,mount[1]));K.put('clampring',mat,*BX(A_(c)+m*(r+.02),(.06,w*.9,.05),(m,(0,1,0),np.cross(m,(0,1,0))),.006))
def rbox(c,s,r,k=4):
    """box with rounded edges of radius r in every direction"""
    n=2*k+2;g=np.concatenate([np.linspace(-1,0,k+1),np.linspace(0,1,k+1)]);s=A_(s)/2;v=[];f=[]
    ang=np.concatenate([np.linspace(-math.pi/4,0,k+1),np.linspace(0,math.pi/4,k+1)]);core=np.where(np.arange(n)<=k,-1,1)
    for a in range(3):
        b1,b2=(a+1)%3,(a+2)%3
        for sg in(-1,1):
            o=sum(len(q) for q in v);P=np.zeros((n,n,3));d=np.zeros((n,n,3));d[...,a]=sg;d[...,b1]=np.tan(ang)[:,None];d[...,b2]=np.tan(ang)[None];d/=np.linalg.norm(d,axis=2)[...,None];base=np.zeros((n,n,3));base[...,a]=sg*(s[a]-r);base[...,b1]=(core*(s[b1]-r))[:,None];base[...,b2]=(core*(s[b2]-r))[None];P=base+d*r
            v.append(P.reshape(-1,3));q=strip(n,n,False)+o;f.append(q if sg<0 else q[:,::-1])
    v=np.concatenate(v);_,ix,inv=np.unique(np.round(v,7),axis=0,return_index=True,return_inverse=True);inv=inv.ravel();return v[ix]+A_(c),[inv[q] for q in f]
def left_side(M,K):
    """generator, oil cooler drum with its duct, filter bowl, pumps (photos 01, 06, 09: the same engine type)"""
    a=(0,1,0);c=(.408,0,.822);K.put('oilcooler','engblack',*wobp(LA([(-1.800,.030),(-1.797,.080),(-1.788,.096),(-1.774,.100),(-1.180,.100),(-1.166,.096),(-1.158,.084),(-1.154,.030)],c,a,56),.0012));K.put('oilcooler','engblack',*LA([(-1.146,.024),(-1.145,.034),(-1.150,.040),(-1.156,.040)],c,a,24))
    for f in(-1.32,-1.60):
        K.put('oilcooler','engblack',*LA([(f-.011,.0995),(f-.011,.1022),(f+.011,.1022),(f+.011,.0995)],c,a,56));K.put('oilcooler','engblack',*BX((.408-.030,f,.928),(.030,.020,.018),((.95,0,.31),(0,1,0),(-.31,0,.95)),.002));K.put('oilcooler','bare',*TB([(.350,f,.930),(.408,f,.928)],.0042,8))
        K.put('oilcooler','engblack',*BX((.285,f,.79),(.12,.035,.020),None,.004))
    # air duct from the block into the drum, rubber joint
    P=cr([(.215,-.985,1.060),(.285,-1.000,1.080),(.350,-1.050,1.075),(.392,-1.130,1.030),(.405,-1.190,.975)],.01);K.put('duct_l','engblack',*TB(P,.0475,32));d=nrm(P[-1]-P[-4]);K.put('hoses','hoseblk',*LA([(-.012,.0510),(-.010,.0525),(.052,.0525),(.054,.0510)],P[-1],d,36));clip(K,P[-1]+d*.004,d,.0520,.013,(1,0,0));clip(K,P[-1]+d*.040,d,.0520,.013,(1,0,0));K.put('duct_l','engblack',*TB([P[-1]+d*.02,P[-1]+d*.10],.0465,28))
    # filter bowl with three-lobed cap, leaning rearward
    p=A_((.366,-.985,1.052));d=nrm((.02,-.90,-.42));K.put('bowl','engblack',*LA([(-.034,.012),(-.032,.030),(-.024,.050),(-.012,.0590),(-.010,.064),(.004,.064),(.006,.0585),(.170,.0575),(.182,.052),(.188,.040)],p,d,48));u,w,_=basis(d)
    for k in range(4): t=k*math.pi/2+.5;q=p+(u*math.cos(t)+w*math.sin(t))*.064;K.put('bowl','engblack',*LA([(-.014,.011),(.012,.011),(.014,.009)],q,d,14));bolt(K,q-d*.014,-d,.0085)
    # generator with two clamp rings and terminal box
    c=(.318,0,1.005);K.put('generator','black',*LA([(-1.815,.022),(-1.812,.055),(-1.800,.068),(-1.780,.0735),(-1.470,.0735),(-1.462,.070),(-1.440,.066),(-1.436,.030)],c,a,48))
    for f in(-1.555,-1.680): clampring(K,(.318,f,1.005),.0738,.026,'engblack',(.42,-.9))
    for t in np.arange(12)*math.pi/6: K.put('generator','ink',*BX((.318+.0735*math.cos(t),-1.752,1.005+.0735*math.sin(t)),(.0012,.026,.012),((math.cos(t),0,math.sin(t)),(0,1,0),(-math.sin(t),0,math.cos(t))),.0003))
    K.put('generator','black',*rbox((.392,-1.500,1.020),(.046,.080,.060),.010));K.put('generator','bakelite',*BX((.417,-1.500,1.020),(.010,.060,.040),None,.003))
    for q in(-.018,0,.018): screw(K,(.4215,-1.500+q,1.028),(1,0,0),.004,'brassd');K.put('leads','wireblk',*TB(cr([(.422,-1.500+q,1.012),(.436,-1.48+q,1.0),(.446,-1.40+q*.5,1.045),(.44,-1.2,1.065+q*.3),(.43,-1.0,1.070+q*.3),(.40,-.872,1.065+q)],.015),.0045,8))
    # pumps at the front: block, two bowls, braided oil lines with brass unions
    K.put('pump','engblack',*rbox((.295,-.990,.835),(.110,.130,.110),.014));K.put('pump','magalloy',*LA([(0,.040),(.020,.040),(.024,.034),(.050,.030),(.052,.012)],(.305,-.925,.830),(0,1,0),32));K.put('pump','black',*LA([(0,.026),(.006,.030),(.034,.030),(.036,.0335),(.046,.0335),(.050,.030)],(.318,-.945,.890),(0,0,1),32))
    for t in np.arange(6)*math.pi/3: bolt(K,(.305+.033*math.cos(t),-.904,.830+.033*math.sin(t)),(0,1,0),.006)
    for z in(.948,.916): union(K,(.306,-.888,z),(1,0,0),.017,n=1)
    braid(K,'braids','braid',[(.318,-.888,.948),(.350,-.892,.945),(.385,-.92,.90),(.405,-.95,.84),(.392,-.965,.80)],.0085);braid(K,'braids','braid',[(.318,-.888,.916),(.345,-.892,.908),(.372,-.92,.85),(.380,-.95,.80),(.36,-.955,.775)],.0085);union(K,(.362,-.957,.778),(-.8,0,-.3),.017);union(K,(.392,-.965,.800),(-.4,0,-.9),.017)
    K.put('smallpipes','wireblk',*TB(cr([(.31,-.90,.78),(.36,-.885,.735),(.42,-.90,.78),(.435,-.93,.87),(.39,-.955,.95),(.33,-.95,.965)],.01),.0070,10));K.put('smallpipes','copperd',*TB(cr([(.40,-1.158,.86),(.40,-1.12,.88),(.37,-1.08,.905),(.33,-1.06,.90)],.008),.008,12));union(K,(.40,-1.152,.861),(0,1,.1),.018)
    # coolant pump at the rear left with two rubber-jointed bends
    K.put('waterpump','engblack',*LA([(0,.050),(.020,.062),(.060,.062),(.070,.055),(.095,.040)],(.300,-1.800,.800),(0,-1,0),36));K.put('waterpump','engblack',*TB(cr([(.300,-1.855,.820),(.330,-1.880,.880),(.360,-1.900,.935)],.01),.031,24));K.put('waterpump','engblack',*TB(cr([(.335,-1.850,.790),(.390,-1.862,.790),(.430,-1.885,.792)],.01),.034,24))
    for p,d,r in((A_((.353,-1.895,.922)),nrm((.4,-.25,.75)),.0345),(A_((.425,-1.882,.792)),nrm((1,-.5,0)),.0375)): K.put('hoses','hoseblk',*LA([(-.012,r*.95),(-.010,r),(.052,r),(.054,r*.95)],p,d,32));clip(K,p,d,r,.012,(0,0,1));clip(K,p+d*.042,d,r,.012,(0,0,1))
def wobp(vf,a,s=9,seed=0): return wob(vf[0],a,s,seed),vf[1]
def breather(K):
    """pressed breather can beside the RECHTS cover"""
    c=A_((.414,-1.342,1.418));P=rrect(-.036,.036,-.131,.131,.015,7);R=[]
    for z,q in((-.032,.010),(-.031,.004),(-.026,.0),(.018,.0),(.0235,.0012),(.028,.0042),(.0310,.0085),(.0325,.0150),(.0330,.0240)): g=inset(P,q) if q<.0149 else [(a*(.036-q)/.036,b*(.131-q)/.131) for a,b in P];g=A_(g);R.append(np.c_[g[:,0]+c[0],g[:,1]+c[1],np.full(len(g),c[2]+z)])
    v,f=loft(R);K.put('breather','breath',wob(v,.0010,14,4),f,50)
    for q in(-.105,.040): screw(K,c+(-.016,-q,.0328),(0,0,1),.0042,'breath')
    for s in(-1,1): K.put('breather','knobblk',*PL([(-.014,-.010),(-.014,.012),(-.006,.020),(.006,.020),(.014,.012),(.014,-.010)],c+(0,s*.130,.004),(1,0,0),(0,s,0),(0,0,1),-.003,.001,.0008));bolt(K,c+(0,s*.142,.005),(0,0,1),.008,mat='knobblk')
    for f in(-.09,.09): K.put('breather','engblack',*BX(c+(-.03,f,-.030),(.05,.022,.005),((.86,0,.5),(0,1,0),(-.5,0,.86)),.001))
def damper(K):
    c=(0,0,CZ);K.put('damper','engblack',*LA([(-1.925,.060),(-1.925,.196),(-1.957,.1965),(-1.960,.194),(-1.960,.1685),(-1.957,.1665),(-1.957,.1645),(-1.960,.1625),(-1.9615,.150),(-1.966,.146),(-1.9665,.130),(-1.9640,.127),(-1.9640,.074)],c,(0,1,0),96));K.put('damper','hubbrown',*LA([(-1.95,.075),(-1.972,.0745),(-1.974,.0725),(-1.974,.030),(-1.971,.027),(-1.971,.020),(-1.958,.019),(-1.958,.0)],c,(0,1,0),48))
    for i in range(8):
        t=math.pi/4*i+.2;p=(.105*math.cos(t),-1.9645,CZ+.105*math.sin(t));K.put('damper','ink',*LA([(0,.0140),(.0006,.0140)],p,(0,-1,0),24));K.put('damper','engblack',*LA([(-.001,.0143),(.0022,.0150),(.0026,.0168),(-.001,.0185)],p,(0,-1,0),24));bolt(K,(.056*math.cos(t+.35),-1.974,CZ+.056*math.sin(t+.35)),(0,-1,0),.010,mat='hubbrown')
    for t in np.arange(6)*math.pi/3+.3: K.put('damper','ink',*LA([(0,.0035),(.0006,.0035)],(.183*math.cos(t),-1.960,CZ+.183*math.sin(t)),(0,-1,0),10))
    for s in(-1,1): bolt(K,(s*.395,-1.935,.672),(0,0,1),.018,h=.016,stud=True)
def engine(M):
    K=Kit(M);K0=Kit(M);o=[];lo=[crankcase(M),oiltank(M),yoke(M)]          # K moves 16 mm to the left with the upper engine, K0 stays on the crank axis
    cl,cr_=cover(M,1,'cover_rechts'),cover(M,-1,'cover_links');cr_.data.transform(Matrix.Scale(-1,4,(1,0,0)));cr_.data.flip_normals();o+=[cl,cr_]
    h=head(M);o+=[h]+mirrored([h]);o+=[fancase(M),magneto(M,1),magneto(M,-1)]
    lo+=flywheel(M,K0);o+=filters(M,K);o+=valley(M,K);o+=front_end(M,K)
    for s in(-1,1): tops(K,s);jacket(K,s);o+=marks(M,rays([cl if s>0 else cr_]),s)
    for s in(-1,1):
        for x in(.20,.255,.30): bolt(K,(s*x,-1.914,1.345-.5*(x-.2)),(0,-1,0),.011,mat='engblack')
        K0.put('plugs','brassd' if s<0 else 'engblack',*LA([(-.004,.027),(.004,.027),(.005,.025),(.0052,.016)],(s*.050,-1.928,1.090),(0,-1,0),32));K0.put('plugs','brassd' if s<0 else 'engblack',*LA([(.004,.0155),(.014,.0155),(.016,.0135)],(s*.050,-1.928,1.090),(0,-1,0),6))
        K0.put('plugs','engblack',*LA([(0,.034),(.003,.034),(.004,.031)],(s*.200,-1.928,1.112),(0,-1,0),32));K0.put('plugs','engblack',*LA([(.003,.023),(.013,.023),(.016,.020)],(s*.200,-1.928,1.112),(0,-1,0),6))
    rear_top(M,K);right_side(M,K0);left_side(M,K0);breather(K);damper(K0)
    for i in range(8):
        for s in(-1,1): bolt(K0,(s*.218,-1.0-.12*i,.745),(0,0,-1),.009,mat='engblack')
    o+=K.out();T=Matrix.Translation((DX,0,0));[q.data.transform(q.matrix_world@T if 0 else T) for q in o];return o+lo+K0.out()
# ================================================================= BAY
SF=lambda F:np.interp(-F,[.718,2.340],[1.201,1.147])                 # sponson floor
RW=lambda z:-2.212-(z-.651)*.158                                    # rear wall, inner face
FN=nrm((0,-.5,.8660));HUB=[(.803,-2.072,1.544),(1.253,-2.072,1.544)] # fan axis leans back 30 degrees
WX=S.BAY_WALL_X
def walls(K):
    """hatch frame with its rubber, cross bar, the two partitions with every hole, floor strips"""
    hx,f0,f1,zt,zb=S.HATCH_FRAME;c=.070;zt-=.0012
    op=[(hx,f1),(hx,f0-c),(hx-c,f0),(-hx+c,f0),(-hx,f0-c),(-hx,f1)];Z=((1,0,0),(0,1,0),(0,0,1));rear=[(hx,-2.100),(hx,-2.345),(hx-.045,-2.371),(-hx+.045,-2.371),(-hx,-2.345),(-hx,-2.100)]
    o2=[(a*(1+.008/abs(a)),b+(.008 if b>f1 else 0)) for a,b in op];o3=[(a*(1+.020/abs(a)),b+(.020 if b>f1 else 0)) for a,b in op]
    K.put('frame','baygrey',*PL([(.5665,-.871),(-.5665,-.871),(-.5665,-2.386),(.5665,-2.386)],(0,0,0),*Z,zt-.010,zt-.0045,.001,[o3,rear]));K.put('frame','baygrey',*PL([(.5665,-.871),(-.5665,-.871),(-.5665,f1),(.5665,f1)],(0,0,0),*Z,zt-.006,zt,.0012,[[(a*(1+.022/abs(a)),b+(.022 if b>f1 else .002)) for a,b in op]]))
    K.put('frame','baygrey',*PL(o3[:1]+o3[1:],(0,0,0),*Z,zt-.016,zt-.008,.001,[[(a*(1+.0005/abs(a)),b) for a,b in op[:1]]+op[1:5]+[(op[5][0],op[5][1]+.0005)]]))
    # upright side walls of the opening, in five straight runs, mitred corners closed with bright weld
    zl=zt-.0165;zd=zt-.010
    for s in(-1,1):
        F0=f0-c;K.put('frame','baygrey',*PL([(F0+.004,zb),(-1.000,zb),(-1.012,zb+.010),(-1.020,zl-.006),(-1.030,zl),(-1.590,zl),(-1.600,zl-.006),(-1.610,zb+.010),(-1.622,zb),(f1,zb),(f1,zd),(F0+.004,zd)],(s*(hx+.0002),0,0),(0,1,0),(0,0,1),(s,0,0),0,.008,.0012))
        a,b=A_((s*(hx-c),f0)),A_((s*hx,f0-c));d=nrm(b-a);n=A_((abs(d[1])*s,abs(d[0])));m=(a+b)/2;v,f=BX((m[0]+n[0]*.0042,m[1]+n[1]*.0042,(zb+zd)/2),(np.linalg.norm(b-a)+.004,.008,zd-zb),((d[0],d[1],0),(n[0],n[1],0),(0,0,1)),.0012);K.put('frame','baygrey',v,f)
        for q in(a,b): K.put('framebead','bare',*TB(wob(dense([(q[0],q[1],zb+.004),(q[0],q[1],zt-.018)],.004),.0012,90,s),.0032,8))
    x0,x1=-.163,.290;K.put('frame','baygrey',*PL([(-hx+c-.004,zb),(x0-.010,zb),(x0,zb+.010),(x0+.008,zl-.006),(x0+.018,zl),(x1-.018,zl),(x1-.008,zl-.006),(x1,zb+.010),(x1+.010,zb),(hx-c+.004,zb),(hx-c+.004,zd),(-hx+c-.004,zd)],(0,f0+.0002,0),(1,0,0),(0,0,1),(0,1,0),0,.008,.0012))
    P=[(a,b) for a,b in op];K.put('seal','sealblk',*PL([(a*(1+.0195/abs(a)),b+(.0195 if b>f1 else 0)) for a,b in op],(0,0,0),*Z,zt-.009,zt-.0002,.0025,[[(a*(1+.0085/abs(a)),b+(.0085 if b>f1 else -.001)) for a,b in op]]))
    K.put('crossbar','baygrey',*wobp(BX((0,-2.0535,zt-.0100),(2*hx+.030,.090,.015),None,.002),.0006,4));K.put('crossbar','baygrey',*BX((0,-2.0575,zt-.029),(2*hx-.010,.062,.030),None,.003))
    for s in(-1,1):
        K.put('crossbar','baygrey',*BX((s*.437,-2.0575,zt-.035),(.130,.062,.028),None,.003))
        for f in(-2.030,-2.080): bolt(K,(s*(hx-.035),f,zt-.004),(0,0,1),.010,washer=False,h=.0032)
    K.put('seal','sealblk',*BX((0,-2.0135,zt+.0004),(2*hx-.02,.010,.0022),None,.0008));K.put('seal','sealblk',*BX((0,-2.092,zt+.0004),(2*hx-.02,.010,.0022),None,.0008))
    for s in(-1,1):
        u,w,n=(0,1,0),(0,0,1),(s,0,0);out=[(-.7300,SF(-.73)-.006),(-.7300,zt-.011),(RW(zt)+.003,zt-.011),(RW(1.147)+.003,SF(-2.29)-.006)]
        H=[circ((-1.882,1.743),.0385,40),circ((-2.077,1.544),.0745,56),circ((-2.226,1.321),.0415,40),circ((-2.105,1.2135),.0415,40)]+([circ((-1.62,1.262),.020,20),circ((-1.36,1.268),.016,20),circ((-.985,1.40),.014,16)] if s>0 else [circ((-1.30,1.262),.016,20)])
        K.put('partition','baygrey',*PL(out,(0,0,0),u,w,n,WX[0],WX[1],.001,H))
        for h,r in(((-1.882,1.743),.0385),((-2.077,1.544),.0745),((-2.226,1.321),.0415),((-2.105,1.2135),.0415)): K.put('partition_edge','red',*LA([(WX[0]-.0002,r+.0022),(WX[0]+.0012,r-.0012),(WX[1]-.0012,r-.0012),(WX[1]+.0002,r+.0022),(WX[1]-.002,r+.003),(WX[0]+.002,r+.003)],(0,h[0],h[1]),n,48))
        # collars round the lower ports and the rubber ring of the drive opening
        for q in H[2:4]: c=np.mean(q,0);K.put('partition','baygrey',*PL(circ(c,.062,40),(0,0,0),u,w,n,WX[0]-.006,WX[0]+.001,.0015,[circ(c,.0425,40)]));[bolt(K,(s*(WX[0]-.006),c[0]+.0525*math.cos(t),c[1]+.0525*math.sin(t)),(-s,0,0),.008,mat='baygrey') for t in np.arange(4)*math.pi/2+.6]
        c=(-2.077,1.544);K.put('drivering','sealblk',*PL(circ(c,.138,64),(0,0,0),u,w,n,WX[1]-.0005,WX[1]+.006,.0015,[circ(c,.072,48)]));K.put('drivering','engblack',*PL(circ(c,.136,64),(0,0,0),u,w,n,WX[1]+.0055,WX[1]+.010,.001,[circ(c,.108,48)]))
        for t in np.arange(12)*math.pi/6: bolt(K,(s*(WX[1]+.010),c[0]+.122*math.cos(t),c[1]+.122*math.sin(t)),(s,0,0),.009)
        # floor of the radiator room between partition and lower side, turned-down lip with weld
        K.put('floorstrip','baygrey',*PL([(-.7300,SF(-.73)),(RW(1.147)+.002,SF(-2.29)),(RW(1.147)+.002,SF(-2.29)-.010),(-.7300,SF(-.73)-.010)],(0,0,0),u,w,n,WX[0]-.012,.9040,.0012));K.put('floorstrip','baygrey',*PL([(-.7300,SF(-.73)-.004),(RW(1.12)+.002,SF(-2.29)-.004),(RW(1.12)+.002,SF(-2.29)-.034),(-.7300,SF(-.73)-.034)],(0,0,0),u,w,n,WX[0]-.012,WX[0]-.006,.0012))
def partwelds(M):
    o=[]
    for s in(-1,1):
        for x,f0,f1 in((WX[0],-.74,-2.27),(WX[1],-.74,-2.27)): o.append(weld('weld_part',[V(s*x,f0,SF(f0)+.001),V(s*x,-1.5,SF(-1.5)+.001),V(s*x,f1,SF(f1)+.001)],.009,M['baygrey'],int(x*1000)+s,step=.0035))
        o.append(weld('weld_part',[V(s*(WX[0]-.001),RW(z)+.004,z) for z in(1.17,1.45,1.77)],.010,M['baygrey'],61+s,step=.0035))
    return o
def fuel(M,K):
    """two wedge tanks over the tracks and two low tanks beside the engine"""
    x0,x1,fr,ff,z0,z1=S.UPPER_FUEL_TANK_L
    for s in(-1,1):
        xm=(x0+x1)/2;prof=[(ff,z0),(ff,z1),(ff-.118,z1),(fr,z0+.068),(fr,z0)];y=lambda f:SF(f)+.008-z0
        # five faces as dented sheets closed into one solid: a lofted section with many rings
        q=[];
        for a,b in zip(prof,prof[1:]+prof[:1]): n=max(2,int(math.dist(a,b)/.022));q+=[tuple(A_(a)+(A_(b)-A_(a))*(.06*0+t)) for t in (np.arange(n)/n)]
        q=A_(q);
        for _ in range(1): q=.5*q+.25*(np.roll(q,1,0)+np.roll(q,-1,0))
        R=[];mid=q.mean(0)
        for x,k in [(x0,.985),(x0+.001,.994),(x0+.004,1.)]+[(x,1.) for x in np.linspace(x0+.02,x1-.02,44)]+[(x1-.004,1.),(x1-.001,.994),(x1,.985)]: p=mid+(q-mid)*k;R.append(np.c_[np.full(len(q),s*x),p[:,0],p[:,1]+[y(f) for f in p[:,0]]])
        v,f=loft(R);K.put('uppertank','tanksteel',wob(v,.0022,11,s+3),f,28)
        sl=nrm((0,(ff-.118-fr),0)+A_((0,0,z1-z0-.068)));nu=nrm((0,-sl[2],sl[1]));base=A_((0,fr,z0+.068));L=math.hypot(ff-.118-fr,z1-z0-.068);at=lambda x,t,h=0:base+(s*x,0,0)+sl*t+nu*h+(0,0,y((base+sl*t)[1]))
        for i in range(10):
            for j in range(6):
                x=x0+.045+.09*i;t=.045+.09*j
                if t<L-.02 and not(abs(x-xm)<.09 and t>L-.13): K.put('uppertank','tanksteel',*LA([(-.002,.0085),(.0004,.0075),(.0016,.0055),(.0020,.002)],at(x,t),nu,10),50)
        for x in(x0+.006,x1-.006): K.put('uppertank','tanksteel',*TB([at(x,0,.001),at(x,L,.001)],.0035,8))
        K.put('uppertank','tanksteel',*TB(wob(dense([at(x0+.01,.135,.0006),at(x1-.01,.135,.0006)],.008),.0009,60,2),.0022,6))
        for sd,x in((-1,x0),(1,x1)):
            for z in(1.33,1.48): K.put('uppertank','tanksteel',*TB([(s*x,ff-.02,z),(s*x,np.interp(z,[z0+.068,z1],[fr,ff-.118])+.03,z)],.0035,8))
            for i in range(6):
                for j in range(4):
                    f_,z=ff-.05-.10*i,z0+.05+.105*j
                    if z<np.interp(f_,[fr,ff-.118],[z0+.068,z1])-.03: K.put('uppertank','tanksteel',*LA([(-.002,.0085),(.0010,.0065),(.0016,.002)],(s*(x-sd*0),f_,z),(s*sd,0,0),10),50)
        for t,j in((L-.012,1),(.020,0)):           # strap anchors in pairs, .590 apart
            for a in(-.295,.295):
                c=at(xm+a,t);K.put('uppertank','bare',*BX(c+nu*.002,(.040,.036,.004),((1,0,0),sl,nu),.0012));K.put('uppertank','bare',*BX(c+nu*.007+sl*.012,(.028,.006,.012),((1,0,0),sl,nu),.0015))
        for a in(-.295,.295):                      # the straps themselves, with adjuster
            P=[at(xm+a,L-.01,.008),at(xm+a,L*.5,.0062),at(xm+a,.02,.008)];K.put('straps','baygrey',*TB(P,.014,8,sect=lambda t:(np.sign(np.sin(t))*np.abs(np.sin(t))**.3*.09,np.sign(np.cos(t))*np.abs(np.cos(t))**.3),up=nu),40);c=at(xm+a,.09,.012);K.put('straps','engblack',*BX(c,(.024,.050,.012),((1,0,0),sl,nu),.002));K.put('straps','bare',*TB([c-sl*.034,c+sl*.045],.0035,8));bolt(K,c+sl*.036,sl,.010)
        c=(s*xm,fr-.001,z0+.034+y(fr));K.put('uppertank','tanksteel',*LA([(-.002,.024),(.008,.024),(.010,.022)],c,(0,-1,0),24));K.put('uppertank','bare',*LA([(.009,.015),(.020,.015),(.021,.011)],c,(0,-1,0),6))
        # filler neck, drip collar, red cap (kept below the inlet grille)
        fz=z1-.026+y(ff-.175);c=(s*xm,ff-.150,0);zc=1.7335;K.put('uppertank','tanksteel',*PL(rrect(-.075,.075,-.055,.055,.012),at(xm,L-.03),(1,0,0),sl,nu,-.001,.003,.001));K.put('uppertank','tanksteel',*LA([(1.63,.046),(zc-.040,.046),(zc-.038,.049),(zc-.030,.049)],c,(0,0,1),40));K.put('uppertank','red',*LA([(zc-.050,.047),(zc-.050,.062),(zc-.047,.064),(zc-.045,.062),(zc-.044,.048)],c,(0,0,1),40))
        K.put('fuelcap','plugred',*LA([(zc-.036,.046),(zc-.034,.052),(zc-.010,.053),(zc-.006,.050),(zc-.004,.040),(zc-.0035,.034),(zc,.032)],c,(0,0,1),40,lambda t:-(np.cos(12*t)>.8)*1.,None))
        for f_ in np.linspace(ff-.04,fr+.04,5): K.put('strips','sealblk',*BX((s*xm,f_,SF(f_)+.004),(x1-x0-.04,.030,.0086),None,.001))
    # low tanks, side outline (F,z): flat top, upright rear, step and rising nose
    def low(s,xa,xb,fr,Lt,Lb,h,zt,name,notch=0):
        zb=zt-h;ft=fr+Lt;PP=[]
        for zc in(zb,zb+notch):
            pf=[(fr,zt),(fr,zc),(fr+Lb,zc),(fr+Lb,max(zb+.07,zc+.03)),(ft,zt-.135),(ft,zt)];P=[]
            for i,p in enumerate(pf): a,b=A_(pf[i-1]),A_(pf[(i+1)%6]);p=A_(p);P+=[p+nrm(a-p)*.014,p+nrm(a-p)*.004+nrm(b-p)*.004,p+nrm(b-p)*.014]
            PP.append(P)
        R=[];st=[((xa+xb)/2,0,0)] if not notch else [(.810,0,0),(.817,0,1)]
        for x,g,k in [(xa,.010,0),(xa+.002,.003,0),(xa+.008,0,0)]+st+[(xb-.008,0,-1),(xb-.002,.003,-1),(xb,.010,-1)]: k=(1 if notch else 0) if k<0 else k;r=inset(PP[k],g) if g else A_(PP[k]);R.append(np.c_[np.full(len(r),s*x),r])
        K.put(name,'tanksteel',*loft(R),30);xi=min(xa,xb,key=abs);sg=-1
        sd=lambda F,z,h_=0:(s*(xi-h_*1.),F,z)
        for a,b in(((fr+.05,zt-.05),(fr+Lb-.02,zb+.09)),((fr+.05,zb+.05),(fr+Lb-.02,zt-.05))): K.put(name,'tanksteel',*TB([sd(*a),sd(*b)],.0055,8))
        for f_ in(fr+.05,fr+Lb-.25):
            for xx in(xi-.003,): K.put('straps','baygrey',*BX((s*xx,f_,(zb+zt)/2),(.0035,.036,h+.012),None,.001))
            xo=.812 if notch else xb;K.put('straps','baygrey',*BX((s*(xa+xo)/2,f_,zb-.0025),(abs(xo-xa)+.008,.036,.0035),None,.001));K.put('straps','engblack',*BX((s*(xi-.011),f_,zt-.115),(.012,.026,.050),None,.002));K.put('straps','bare',*TB([(s*(xi-.011),f_,zt-.17),(s*(xi-.011),f_,zt-.07)],.0035,8));bolt(K,(s*(xi-.011),f_,zt-.088),(0,0,1),.011)
        return zb,ft
    zb,ft=low(-1,.530,.8955,-1.95,.860,.500,.400,1.125,'lowtank_r');zb2,ft2=low(1,.645,.8955,-1.95,.990,.670,.420,1.125,'lowtank_l',.090)
    K.put('lowtank_l','tanksteel',*BX((.620,-1.95+.36,zb2+.17),(.052,.620,.290),None,.006));[union(K,(.612,-1.905,z),(0,-1,0),.024,'brassd') for z in(.80,.90)]
    c=(-.60,ft+.012,1.075);K.put('valve','brassd',*BX(c,(.090,.034,.040),None,.004));[(union(K,(c[0]+a,c[1]+.018,c[2]),(0,1,0),.022,'brassd'),K.put('hoses','hoseblk',*TB(cr([(c[0]+a,c[1]+.03,c[2]),(c[0]+a,-.96+a*.2,1.06),(c[0]+a*.6,-.90,.93),(-.66+a,-.905,.76),(-.70+a,-.905,.62)],.015),.011,14))) for a in(-.024,.024)]
def radiators(M,K):
    x0,x1,fr,ff,z0,z1=S.RADIATOR_L;xm=(x0+x1)/2;fm=(fr+ff)/2;zc0,zc1=1.254,1.739
    for s in(-1,1):
        X=lambda x:s*x
        for a,b,k in((z1-.057,z1-.002,0),(z0+.012,zc0,1)):       # top and bottom tank: folded black sheet
            v,f=rbox((X(xm),fm,(a+b)/2),(x1-x0-.002,ff-fr,b-a),.007,3);K.put('radiator','black',wob(v,.0009,8,k+s),f,40)
        for x in(x0+.010,x1-.010): K.put('radiator','black',*BX((X(x),fm,(zc0+zc1)/2),(.018,ff-fr-.004,zc1-zc0+.010),None,.002))
        K.put('radiator','black',*BX((X(x0+.030),fm,z1-.0015),(.0560,ff-fr-.006,.0025),None,.0008));K.put('radiator','black',*BX((X(x1-.030),fm,z1-.0015),(.0560,ff-fr-.006,.0025),None,.0008))
        for i in range(6):
            for x in(x0+.030,x1-.030): bolt(K,(X(x),fr+.018+i*.0328,z1-.0004),(0,0,1),.0070,washer=False,h=.0028,key='rivets')
            for F_,d in((ff,1),(fr,-1)): [bolt(K,(X(x),F_-d*.0022,zc0+.04+i*.081),(0,d,0),.0070,washer=False,h=.003,key='rivets',mat='black') for x in(x0+.010,x1-.010)]
        for i in range(30):
            x=x0+.030+i*(x1-x0-.06)/29
            for F_,d in((ff,1),(fr,-1)):
                for z in(zc1+.008,zc0-.010): K.put('rivets','black',*LA([(-.001,.0032),(.0012,.0028),(.0020,.0012)],(X(x),F_-d*.0006,z),(0,d,0),8),50)
        K.put('radcore','black',*BX((X(xm),fm,(zc0+zc1)/2),(x1-x0-.036,ff-fr-.030,zc1-zc0),None,.001))
        for F_,d in((ff-.0085,1),(fr+.0085,-1)):
            n=132;xs=np.linspace(x0+.020,x1-.020,n);b=[BX((X(x),F_,(zc0+zc1)/2),(.0016,.009,zc1-zc0),None,.0003) for x in xs];zs=np.linspace(zc0+.004,zc1-.004,74);b+=[BX((X(xm),F_-d*.0018,z),(x1-x0-.036,.007,.0010),None,.0002) for z in zs]
            v=np.concatenate([q[0] for q in b]);k=np.cumsum([0]+[len(q[0]) for q in b]);K.put('radfins','fanalu',v,[np.concatenate([q[1][j]+o for q,o in zip(b,k)]) for j in(0,1)],20)
        for a in(-.347,.347):
            for F_ in(ff-.045,fr+.045): K.put('radiator','black',*BX((X(xm+a),F_,(SF(F_)+.001+z0+.017)/2),(.060,.040,z0+.016-SF(F_)),None,.003));bolt(K,(X(xm+a),(ff+.012) if F_>fm else fr-.012,SF(F_)+.012),(0,0,1),.012)
            for F_,d in((ff,1),(fr,-1)): K.put('radiator','black',*BX((X(xm+a),F_+d*.012,SF(F_)+.0065),(.060,.036,.010),None,.002))
        # water: top port into the elbow, bottom stub to the lower port
        P=cr([(X(.655),fr+.02,1.745),(X(.655),fr-.030,1.744),(X(.640),fr-.066,1.743),(X(.605),-1.882,1.743),(X(.512),-1.882,1.743)],.012);K.put('radpipe','black',*TB(P,.0370,28))
        P=cr([(X(.650),fr+.02,1.225),(X(.650),-1.90,1.2195),(X(.645),-2.04,1.2140),(X(.615),-2.100,1.2135),(X(.553),-2.105,1.2135)],.012);K.put('radpipe','black',*TB(P,.0395,28));clip(K,(X(.650),-1.872,1.2205),(0,1,0),.0395,.014,(0,0,1))
        if s>0:
            c=(X(1.030),fm,z1-.003);t=circ((0,0),.056,8,math.pi/8);K.put('radcap','black',*PL(circ((0,0),.066,40),c,(1,0,0),(0,1,0),(0,0,1),-.004,.0015,.001))   # filler opening; its octagonal cap sits in the deck panel above
            K.put('radcap','brassd',*PL(t,c,(1,0,0),(0,1,0),(0,0,1),0,.0028,.0008))
        else:
            c=(X(.80),ff-.004,z1-.030);K.put('radcap','brassd',*LA([(0,.026),(.006,.026),(.008,.020),(.022,.020),(.024,.024),(.034,.024),(.037,.020)],c,(0,1,0),28))
def ducts(M,K):
    """aluminium fan ducts, the drive inside them, hot-air hose"""
    P0=A_(HUB[0])+FN*.135;pd=nrm((0,.866,.5));C=[A_(h)+FN*.135 for h in HUB]
    pr=lambda g:[(-1.812+g,1.182),(-1.812+g,1.758),(-1.880,1.770),(-1.945,1.7715+g),(-2.345,1.5405+g),(-2.325,1.46),(-2.27,1.27),(-2.21,1.182)]
    def f(G):
        X,F,Z=G;w=np.clip((-1.822-F)/.050,0,1);w=w*w*(3-2*w);d=None
        for c in C:
            p=[X-c[0],F-c[1],Z-c[2]];t=p[1]*FN[1]+p[2]*FN[2];r=np.sqrt(np.maximum(p[0]**2+p[1]**2+p[2]**2-t*t,0))-.2214-.012*np.clip((-.02-t)/.10,0,1);d=r if d is None else smin(d,r,.012)
        q=np.abs(X-1.022)-.4540;return (1-w)*q+w*smax(d,q,.006),pdist(F,Z,pr(0)),pdist(F,Z,pr(.03)),F,X,Z
    def keep(v):
        d,a,b,F,X,Z=f((v[:,0],v[:,1],v[:,2]));c=np.sqrt((F+2.077)**2+(Z-1.544)**2)-.050;ro=np.min([np.sqrt(np.maximum((X-q[0])**2+(F-q[1])**2+(Z-q[2])**2-((F-q[1])*FN[1]+(Z-q[2])*FN[2])**2,0)) for q in C],0);t=(F-C[0][1])*FN[1]+(Z-C[0][2])*FN[2]
        return np.min([np.maximum(ro-.2165,-t-.035),np.max([-F-1.822+0*F,Z-1.746,np.abs(X-1.022)-.442],0),np.maximum(c,X-.62)],0)
    o=shell('fanduct',(.555,-2.365,1.170),(1.500,-1.795,1.790),.0125,lambda G:(lambda q:smax(q[0],q[1],.012))(f(G)),keep,.0080,M['fanalu'],(.0005,.05,31));oo=[o]+mirrored([o])
    for s in(-1,1):
        X=lambda x:s*x;Q=lambda v:(s*v[0],v[1],v[2]);n=FN
        for c in C:
            K.put('fanring','fanalu',*RG([(-.062,0.2116),(-.060,0.2106),(-.004,0.2108),(.004,0.2140),(.0065,0.2182),(.0060,0.2230),(.0020,0.2254),(-.004,0.2254),(-.006,0.2206),(-.012,0.2145)],Q(c),n,88))
        for c in HUB:        # bevel box under each fan with three arms and the upright shaft
            c=A_(Q(c));K.put('fandrive','fanalu',*LA([(-.050,.034),(-.046,.046),(.018,.050),(.030,.044),(.038,.036),(.043,.034)],c,n,32));K.put('fandrive','fanalu',*LA([(-.062,.030),(-.060,.034),(.060,.034),(.062,.030)],c,(1,0,0),28));K.put('fandrive','bare',*LA([(.038,.0200),(.1660,.0200),(.1665,.0)],c,n,24))      # upright shaft, up into the bore of the fan hub
            for t in np.arange(3)*2*math.pi/3+.5: u,w,_=basis(n);d=u*math.cos(t)+w*math.sin(t);K.put('fandrive','fanalu',*TB([c+d*.036-n*.010,c+d*.208-n*.012],np.array([.014,.010]),12))
            for t in np.arange(6)*math.pi/3: bolt(K,c+n*.0335+(basis(n)[0]*math.cos(t)+basis(n)[1]*math.sin(t))*.040,n,.007)
        K.put('fandrive','black',*TB([(X(.545),-2.077,1.544),(X(1.250),-2.077,1.544)],.0145,20));K.put('fandrive','black',*LA([(.560,.040),(.575,.052),(.590,.052),(.594,.032),(.640,.030),(.644,.024)],(0,-2.077,1.544),(s,0,0),28))
        # bolted flange to the radiator, mounting ears at the back
        K.put('ductflange','fanalu',*PL(rrect(.5675,1.4770,1.180,1.772,.012),(0,-1.8145,0),(s,0,0),(0,0,1),(0,-1,0),0,.006,.0012,[rrect(.5760,1.4685,1.190,1.752,.02)]))
        for x in(.62,.83,1.028,1.226,1.436): bolt(K,(X(x),-1.8205,1.7625),(0,-1,0),.010)
        for x in(.665,.985,1.071,1.391): K.put('ductflange','fanalu',*BX((X(x),-2.306,1.5700),(.062,.054,.012),((1,0,0),(0,.866,.5),FN),.004));bolt(K,A_((X(x),-2.312,1.5665))+FN*.006,FN,.013)
        for x in(.80,1.256):
            B=None;p=A_((X(x),-1.8285,1.32));K.put('ductflange','fanalu',*BX((X(x),-2.262,1.235),(.150,.005,.075),((1,0,0),(0,.95,-.30),(0,.30,.95)),.001)) if 0 else None
        # hot-air hose in the hollow between the rings
        H=cr([(X(.950),-1.940,1.7365),(X(1.000),-1.944,1.7365),(X(1.031),-1.946,1.7230),(X(1.034),-1.946,1.6850),(X(1.031),-1.950,1.6200),(X(1.030),-1.955,1.5600)],.010);K.put('airhose','hoseblk',*TB(H,.0445,32));d=nrm(H[0]-H[2]);K.put('airhose','hoseblk',*LA([(-.004,.0400),(.001,.0465),(.005,.0465),(.006,.0400)],H[0],d,32));K.put('airhose','ink',*LA([(.0058,.0405),(.0062,.0405)],H[0],d,32));clip(K,H[5],d,.0450,.014,(0,0,1))
    return oo
def fan(M):
    """one fan at the origin, turning about +z"""
    K=Kit(M);z=(0,0,1);K.put('fanhub','fanalu',*LA([(-.088,.108),(-.088,.1180),(-.084,.1205),(.000,.1215),(.006,.1230),(.010,.1220),(.0115,.1195),(.0110,.1165),(.018,.1000),(.0265,.0800),(.0285,.0700),(.0285,.020)],(0,0,0),z,72));K.put('fandisc','hubbrown',*LA([(.027,.0665),(.0310,.0660),(.0325,.0640),(.0330,.034),(.0360,.030),(.046,.0235),(.060,.0225)],(0,0,0),z,56));K.put('fandisc','bare',*LA([(.058,.021),(.066,.021)],(0,0,0),z,32));K.put('fandisc','hubbrown',*LA([(.064,.0205),(.078,.0205),(.079,.019)],(0,0,0),z,6))
    for t in np.arange(6)*math.pi/3: bolt(K,(.054*math.cos(t+.3),.054*math.sin(t+.3),.0325),z,.0095,mat='hubbrown');K.put('fandisc','hubbrown',*BX((.0135*math.cos(t),.0135*math.sin(t),.0835),(.0075,.0095,.012),((math.cos(t),math.sin(t),0),(-math.sin(t),math.cos(t),0),(0,0,1)),.001))
    K.put('fandisc','bare',*LA([(.070,.0105),(.092,.0105),(.094,.009)],(0,0,0),z,20));K.put('fandisc','bare',*TB([(-.026,.004,.083),(-.012,.001,.0845),(.012,-.001,.0845),(.027,-.006,.082)],.0016,6))
    for i in range(8):
        R=[]
        for r in(.108,.116,.130,.150,.172,.194,.210,.2170,.2185):
            k=(r-.108)/.11;ch=.118-.020*k;a=math.radians(50-20*k);th=.0042-.0014*k;th*=.35 if r>.218 else 1;t=np.linspace(-1,1,9);cam=.010*(1-t*t);U=np.r_[t,t[::-1]]*ch/2;Wd=th*np.sqrt(np.maximum(1-t**4,.06));H=np.r_[cam+Wd,(cam-Wd)[::-1]]
            y=U*math.cos(a)-H*math.sin(a);zz=U*math.sin(a)+H*math.cos(a)-.047;ph=y/r+.10*k+i*math.pi/4;R.append(np.c_[r*np.cos(ph),r*np.sin(ph),zz])
        K.put('fanblades','fanalu',*loft(R),45)
    return K.out()
def layout():
    L=[]
    for s in(-1,1):
        for k,x in enumerate((.803,1.253)): c=A_((s*x,-2.072,1.544))+FN*.135;L.append(Matrix.Translation(V(*c))@Matrix.Rotation(math.radians(-30),4,'X')@Matrix.Rotation(.35+k*.23+s*.11,4,'Z')@Matrix.Diagonal((.955,.955,1,1)))
    return {'fan':L}
def gearbox(M,s=1):
    """grey fan gearbox on the left partition (mirrored for the right)"""
    A,B=(-1.934,1.452),(-2.077,1.544);u=A_((-.8141,.5807))
    def f(G):
        X,F,Z=G;a=F-A[0],Z-A[1];t=np.clip(a[0]*u[0]+a[1]*u[1],0,.1585);r=np.sqrt((a[0]-t*u[0])**2+(a[1]-t*u[1])**2)
        d=ext(r-.079-.010*t/.158,X,.448,.552,.012);d=smin(d,ext(r-.094,X,.533,.552,.003),.008);d=smin(d,ext(r-.050,X,.425,.46,.010),.012)
        d=smin(d,cy(G,(.40,A[0],A[1]),(1,0,0),0,.07,.047,.004),.022);d=smin(d,cy(G,(.392,A[0],A[1]),(1,0,0),0,.012,.041,.002),.004)
        d=smin(d,bx(G,(.468,-1.880,1.560),(.100,.125,.110),.012),.025);d=smin(d,bx(G,(.430,-1.862,1.612),(.176,.110,.016),.004) if s<0 else bx(G,(.475,-1.875,1.612),(.080,.090,.016),.004),.004)
        for k in range(4): q=.04*k;d=smin(d,caps(G,(.452,A[0]+u[0]*q-.055,A[1]+u[1]*q-.072),(.534,A[0]+u[0]*q-.055,A[1]+u[1]*q-.072),.004),.006)
        d=smin(d,cy(G,(.45,B[0],B[1]),(-1,0,0),0,.034,.040,.004),.008);d=smin(d,cy(G,(.500,-2.015,1.560),(0,0,1),0,.045,.017,.003),.010);d=smin(d,bx(G,(.532,-1.985,1.585),(.040,.060,.016),.004),.008)
        return d
    return cast('gearbox',(.330,-2.20,1.335),(.562,-1.785,1.665),.0062,f,M['pipegrey'],(.0011,.05,41))
def drive(M,K):
    g=gearbox(M,-1);o=[gearbox(M,1)]+mirrored([g]);bpy.data.objects.remove(g,do_unlink=True)
    for s in(-1,1):
        X=lambda x:s*x;Q=lambda *v:(s*v[0],v[1],v[2])
        for F in(-1.972,-1.994): bolt(K,Q(.530,F,1.5935),(0,0,1),.010,mat='pipegrey')
        bolt(K,Q(.500,-2.015,1.605),(0,0,1),.0125,mat='pipegrey')
        for x,F in(((.353,-1.824),(.414,-1.824),(.366,-1.905),(.505,-1.905)) if s<0 else ((.447,-1.843),(.505,-1.905))): bolt(K,Q(x,F,1.6195),(0,0,1),.0115,mat='pipegrey')
        for t in np.arange(8)*math.pi/4: bolt(K,Q(.532,-2.02+.115*math.cos(t),1.500+.098*math.sin(t)),(-s,0,0),.010,mat='pipegrey') if 0 else None
        for t in np.arange(6)*math.pi/3+.3: bolt(K,Q(.417,-2.077+.029*math.cos(t),1.544+.029*math.sin(t)),(-s,0,0),.008,mat='pipegrey');bolt(K,Q(.3985,-1.934+.0385*math.cos(t),1.452+.0385*math.sin(t)),(-s,0,0),.007,mat='pipegrey')
        # ear on its rubber cone, stud and nut, welded bracket on the wall
        eo=.122 if s>0 else 0;ear=[(.4135,-1.717),(.4135,-1.830),(.345,-1.830),(.350,-1.806),(.3585,-1.794),(.3555,-1.783),(.3535,-1.770),(.3560,-1.757),(.3630,-1.746),(.3740,-1.739),(.3950,-1.730)];K.put('ear','pipegrey',*PL([(s*(a+eo),b) for a,b in ear],(0,0,0),(1,0,0),(0,1,0),(0,0,1),1.6125,1.6200,.001));K.put('ear','pipegrey',*TB(wob(dense([Q(.4125+eo,-1.722,1.6215),Q(.4125+eo,-1.800,1.6215)],.0035),.0016,120,s),.0042,8))
        c=Q(.3835+eo,-1.769,0);K.put('ear','sealblk',*LA([(1.578,.029),(1.581,.029),(1.606,.0235),(1.6125,.0235)],c,(0,0,1),32));K.put('ear','pipegrey',*LA([(1.571,.030),(1.5785,.030)],c,(0,0,1),32));bolt(K,Q(.3835+eo,-1.769,1.620),(0,0,1),.0155,mat='bare',h=.012,stud=True)
        if s>0: w0=.375+eo;K.put('ear','baygrey',*BX((s*(w0+.560)/2,-1.769,1.5685),(.560-w0,.034,.006),None,.0012));K.put('ear','baygrey',*PL([(.558,1.566),(.558,1.50),(.548,1.50),(w0+.03,1.558),(w0+.03,1.566)],(0,-1.769,0),(s,0,0),(0,0,1),(0,1,0),-.004,.004,.001))
        else: K.put('ear','baygrey',*BX((-.3920,-1.803,1.5685),(.042,.085,.006),None,.0012));K.put('ear','baygrey',*BX((-.4020,-1.842,1.550),(.022,.006,.040),None,.0012))
        # oil line with banjo along the top
        P=arc([Q(.422,-1.850,1.632),Q(.423,-1.900,1.630),Q(.422,-1.990,1.628),Q(.421,-2.055,1.612)],.018) if s>0 else arc([Q(.408,-1.850,1.636),Q(.392,-1.862,1.633),Q(.384,-1.905,1.630),Q(.384,-1.965,1.630),Q(.50,-2.060,1.615)],.018);K.put('smallpipes','pipegrey',*TB(P,.0060,12));(bolt(K,Q(.4085,-1.846,1.634),(0,0,1),.0125,mat='pipegrey',h=.013),K.put('smallpipes','pipegrey',*LA([(1.620,.0095),(1.640,.0095)],Q(.4085,-1.846,0),(0,0,1),16))) if s<0 else union(K,Q(.422,-2.018,1.624),(0,-1,0),.022,'pipegrey')
        # gloss black universal shaft: engine flange lies 73 mm further back than the gearbox flange, so it runs at an angle
        ax=A_((s,0,0));pg=(0,-1.934,1.452);pe=(DX,-1.998,1.452);Ja=A_((s*.329,-1.934,1.452));Jb=A_((s*.212+DX,-1.998,1.452));dv=nrm(Ja-Jb);Ls=np.linalg.norm(Ja-Jb)
        K.put('unishaft','black',*LA([(.372,.036),(.373,.0405),(.392,.0405),(.3925,.036)],pg,ax,32));K.put('unishaft','black',*LA([(.150,.030),(.151,.041),(.164,.041),(.168,.028),(.172,.024)],pe,ax,28));K.put('unishaft','black',*LA([(.040,.024),(.046,.026),(.052,.021),(Ls-.052,.021),(Ls-.046,.026),(Ls-.040,.024)],Jb,dv,28))
        r0=A_((0,math.cos(.6),math.sin(.6)));q0=A_((0,-math.sin(.6),math.cos(.6)))
        for c,do,di in((Ja,ax,-dv),(Jb,-ax,dv)):
            for a in(-1,1):
                for dd,w in((do,r0),(di,q0)): w=nrm(w-dd*(w@dd));K.put('unishaft','black',*TB([c+dd*.046+w*a*.020,c+dd*.026+w*a*.0290,c+w*a*.0290],np.array([.012,.013,.0130]),12))
                for w in(r0,q0): K.put('unishaft','black',*LA([(.0,.0095),(.0375,.0110),(.0395,.0090)],c,w*a,18));K.put('unishaft','bare',*LA([(.0390,.0055),(.0405,.0055)],c,w*a,10))
        for t in np.arange(6)*math.pi/3: bolt(K,(X(.3735),-1.934+.0345*math.cos(t),1.452+.0345*math.sin(t)),(-s,0,0),.0075,mat='bare')
        # funnel of sheet, red spool plug, tilted tube to the box
        c=A_((-.4665,-1.767,1.778)) if s<0 else A_((.4645,-1.764,1.778));T=c+A_((0,-.034,-.026));tl=A_((s*.466,-1.905,1.632));d=nrm(tl-T);th=np.arange(40)*math.pi/20
        def ring(k,g=0):      # k 0 mouth .. 1 tube
            u,w,_=basis(d*k+A_((0,-.10,-.99))*(1-k),(1,0,0));kk=k**.8;a=.0350*(1-kk)+.0150*kk-g;b=.0450*(1-kk)+.0150*kk-g;m=c+(T-c)*k;return m+np.outer(np.cos(th)*a,u)+np.outer(np.sin(th)*b,w)
        L_=[ring(k) for k in np.linspace(1,0,9)];rim=ring(0);Lin=[ring(k,.0013) for k in np.linspace(0,1,9)];K.put('funnel','pipegrey',*loft([rim*0+T+(ring(1)-T)+d*.02]+L_+Lin,True),50);K.put('funnel','pipegrey',*TB(rim,.0016,8,True))
        K.put('funnel','pipegrey',*TB([T-d*.004,T+d*.045,T+d*.046,tl+d*.02],np.array([.0158,.0158,.0175,.0175]),24),30)
        pl=T-d*.003;K.put('plug','plugred',*LA([(-.002,.0115),(.008,.0120),(.0095,.0160),(.016,.0165),(.0175,.0155),(.020,.0105),(.025,.0098),(.028,.0110),(.030,.0158),(.0370,.0166),(.0400,.0155),(.0408,.0092),(.0380,.0078),(.0300,.0072),(.0295,.0)],pl,-d,36),40);K.put('plug','hubbrown',*LA([(.0290,.0070),(.0300,.0068)],pl,-d,20))
    return o
def plumbing(M,K):
    """big elbows with hoses, hot-water pipes along the sides, zig-zag cross pipe"""
    EL=[[(-.504,-1.882),(-.478,-1.881),(-.447,-1.880),(-.392,-1.892),(-.352,-1.919),(-.333,-1.944),(-.326,-1.968)],[(.504,-1.883),(.470,-1.883),(.424,-1.884),(.385,-1.894),(.358,-1.914),(.346,-1.933),(.342,-1.950)]]
    ze=1.737;zs=1.650
    for s,E in((-1,EL[0]),(1,EL[1])):
        P=cr([(x,F,ze-g) for (x,F),g in zip(E,(0,0,0,.004,.011,.019,.027))],.008);K.put('elbow','pipegrey',*TB(P,.0378,40));K.put('elbow','pipegrey',*PL(ext2(s),(0,-1.882,ze),(0,1,0),(0,0,1),(s,0,0),.4960,.5055,.0015));K.put('elbow','sealblk',*PL(inset(ext2(s),-.0012),(0,-1.882,ze),(0,1,0),(0,0,1),(s,0,0),.5050,.5090,.0008))
        K.put('elbow','pipegrey',*TB([(s*(.4955+.0004*math.sin(17*t)),-1.882+.0385*math.cos(t),ze+.0385*math.sin(t)) for t in np.arange(90)*2*math.pi/90],.0030+.0003*np.sin(np.arange(90)*1.9),8,True))
        for a in(-.054,.054): bolt(K,(s*.4965,-1.882+a,ze-.016),(-s,0,0),.0155,mat='pipegrey',h=.012)
        # hose to the coolant neck
        e1=P[-1];d=nrm(P[-1]-P[-4]);H=cr([e1-d*.020,e1+d*.010,((-.312,-2.006,1.692) if s<0 else (.329,-1.988,1.697)),((-.299,-2.030,1.673) if s<0 else (.309,-2.018,1.678)),(s*.285,-2.045,1.652),(s*.272,-2.048,1.625),(s*.260,-2.038,1.598),(s*.2475,-2.022,1.571),(s*.2455,-2.013,1.561)],.007);K.put('hoses','hoseblk',*TB(H,np.where(np.minimum(np.arange(len(H)),np.arange(len(H))[::-1])<1,.0385,.0418),36))
        tcl(K,e1+d*.004,d,.0420,(-s*.15,.75,.65),s) if s>0 else clip(K,e1+d*.004,d,.0420,.019,(.55,.35,.45));clip(K,H[len(H)*3//5],nrm(H[len(H)*3//5-2]-H[len(H)*3//5+2]),.0420,.014,(-s*.7,.5,.4));clip(K,H[-4],nrm(H[-6]-H[-2]),.0418,.014,(-s*.7,.3,.6))
        # hot-water pipe: short front end, rubber sleeve, long run, sleeve, stub welded into the elbow
        if s<0: W=[(-.246,-.950,1.545),(-.252,-.942,1.572),(-.262,-.930,1.605),(-.285,-.918,1.630),(-.310,-.926,1.643),(-.328,-.965,1.649),(-.3365,-1.02,zs),(-.3385,-1.065,zs)];Q=[(-.3400,-1.112,zs),(-.346,-1.28,zs),(-.352,-1.405,zs),(-.3535,-1.52,zs),(-.3525,-1.570,zs+.001),(-.363,-1.610,zs+.005),(-.391,-1.652,zs+.018),(-.4085,-1.693,zs+.042),(-.4070,-1.740,zs+.063),(-.3990,-1.785,zs+.077)];st=(-.394,-1.870,1.736)
        else: W=[(.374,-.896,1.440),(.386,-.904,1.478),(.394,-.913,1.525),(.391,-.918,1.580),(.381,-.930,1.625),(.367,-.968,1.646),(.355,-1.020,zs),(.3530,-1.085,zs)];Q=[(.3505,-1.132,zs),(.345,-1.28,zs),(.341,-1.394,zs),(.3385,-1.52,zs),(.340,-1.590,zs+.006),(.358,-1.625,zs+.024),(.383,-1.668,zs+.048),(.3945,-1.718,zs+.067),(.3925,-1.780,zs+.077)];st=(.3915,-1.870,1.736)
        if s<0:      # bent rubber hose from the stub on the head, over the end of the cover, up to the pipe
            H=cr([(-.318,-.888,1.398),(-.317,-.887,1.424),(-.300,-.881,1.452),(-.262,-.878,1.466),(-.242,-.902,1.494),(-.241,-.932,1.518),(-.245,-.949,1.545),(-.2475,-.9465,1.556)],.008);K.put('hoses','hoseblk',*TB(H,.0222,28));d=nrm(H[-1]-H[-3]);clip(K,H[-1]-d*.012,d,.0222,.011,(.6,-.4,.6));d=nrm(H[1]-H[0]);clip(K,H[0]+d*.016,d,.0222,.011,(0,1,0))
        K.put('waterpipe','pipegrey',*TB(cr(W,.010),.0162,28));K.put('waterpipe','pipegrey',*TB(cr(Q,.010),.0162,28));K.put('waterpipe','pipegrey',*TB(cr([(Q[-1][0],Q[-1][1]-.045,Q[-1][2]+.002),(st[0],-1.850,st[2]-.002),st],.008),.0165,24));K.put('waterpipe','pipegrey',*TB([(st[0]+.0195*math.cos(t),-1.8515,st[2]-.002+.0195*math.sin(t)) for t in np.arange(40)*math.pi/20],.0036+.0005*np.sin(np.arange(40)*2.1),8,True))
        y0,y1=(-1.048,-1.128) if s<0 else (-1.068,-1.148);sleeve(K,(W[-1][0],y0,zs),(Q[0][0],y1,zs),.0197);sleeve(K,(Q[-1][0]-s*.002*0,-1.771,zs+.075),(Q[-1][0],-1.845,zs+.082),.0205)
        # black strap and flat bracket down to the cover pad
        x,F=(-.3515,-1.413) if s<0 else (.341,-1.398);K.put('strap','black',*LA([(-.012,.0158),(-.012,.0187),(.012,.0187),(.012,.0158)],(x,F,zs),(0,1,0),32));K.put('strap','black',*BX((x-s*.020,F,zs-.006),(.022,.024,.004),((.5*s,0,1),(0,1,0),(1,0,-.5*s)),.0008))
        sx=.3365 if s>0 else -.3045;pz=1.5055;fp=-1.4035 if s>0 else -1.418;b=[(x-s*.028,F,zs-.012),(x-s*.030,F,zs-.050),(sx+s*.018,fp,1.514),(sx+s*.010,fp,1.5045),(sx-s*.018,fp,1.5040)];K.put('strap','pipegrey',*TB(arc(b,.006),.013,8,sect=lambda t:(np.sign(np.cos(t))*np.abs(np.cos(t))**.3*.13,np.sign(np.sin(t))*np.abs(np.sin(t))**.3),up=(s,0,.3)),40);bolt(K,(x-s*.029,F,zs-.030),(-s,0,0),.008);bolt(K,(sx-s*.004,fp,1.5055),(0,0,1),.009)
    m=1.7335;C=[(-.470,-1.990,1.715),(-.440,-2.007,1.717),(-.298,-2.008,1.722),(-.270,-1.972,1.727),(-.246,-1.936,1.730),(-.155,-1.934,m),(-.137,-1.946,m),(-.122,-2.001,m),(-.091,-2.015,m),(.134,-2.014,m),(.153,-1.943,m),(.175,-1.931,1.732),(.241,-1.933,1.729),(.264,-1.964,1.727),(.276,-2.011,1.724),(.307,-2.022,1.722),(.410,-2.018,1.717),(.440,-2.000,1.715)]
    C[0]=(-.482,-1.996,1.715);K.put('crosspipe','pipegrey',*TB(arc([(-.4825,-1.948,m),(-.4825,-1.992,m+.006),(-.405,-1.992,1.764),(-.340,-1.992,1.7700),(-.276,-1.992,1.766),(-.250,-1.935,1.746),(-.143,-1.935,m),(-.118,-2.015,m),(.140,-2.014,m),(.162,-1.936,m),(.249,-1.936,1.746),(.274,-1.994,1.766),(.345,-1.994,1.7700),(.400,-1.994,1.764),(.452,-1.992,m+.006),(.452,-1.948,m)],.028),.0095,20))
    for x in(-.4825,.452): K.put('crosspipe','pipegrey',*TB([(x,-1.900,m),(x,-1.955,m)],.0110,20));sleeve(K,(x,-1.926,m),(x,-1.978,m),.0140,(.5 if x<0 else -.5,0,1),w=.010);K.put('crosspipe','pipegrey',*TB([(x+.0125*math.cos(t),-1.9180,m+.0125*math.sin(t)) for t in np.arange(24)*math.pi/12],.0034+.0009*np.sin(np.arange(24)*2.1),8,True))
    K.put('crosspipe','pipegrey',*LA([(-.008,.0095),(-.008,.0125),(.008,.0125),(.008,.0095)],(0,-2.0145,m),(1,0,0),20));K.put('crosspipe','pipegrey',*BX((0,-2.033,m+.001),(.016,.024,.005),None,.001));bolt(K,(0,-2.037,m+.0035),(0,0,1),.008,mat='pipegrey')
def ext2(s): return [(.075,-.020),(.069,-.033),(.052,-.040),(.020,-.047),(-.020,-.047),(-.052,-.040),(-.069,-.033),(-.075,-.020),(-.070,-.006),(-.045,.022),(-.026,.032),(0,.036),(.026,.032),(.045,.022),(.070,-.006)]
def tcl(K,c,a,r,out,s=1):
    """wide band clamp with trunnions and a long bolt"""
    u,w,a=basis(a,out);c=A_(c);K.put('clips','clipsteel',*LA([(-.0095,r-.001),(-.0095,r+.0006),(-.0085,r+.0012),(.0085,r+.0012),(.0095,r+.0006),(.0095,r-.001)],c,a,56));b=c+u*(r+.007)
    for g in(-1,1): K.put('clips','clipsteel',*TB([b+w*g*.013-a*.0095,b+w*g*.013+a*.0095],.0050,12));K.put('clips','clipsteel',*BX(c+u*(r+.0030)+w*g*.017,(.018,.018,.0022),(a,w*1-u*g*.25,u+w*g*.25),.0004))
    K.put('clips','clipsteel',*TB([b-w*.030,b+w*.018],.0028,10));K.put('clips','clipsteel',*LA([(.0175,.0055),(.0225,.0055),(.0235,.0045)],b,w,6));K.put('clips','clipsteel',*LA([(.0230,.0042),(.0265,.0042)],b,w,12))
def pclip(K,p,n,d,r,mat='pipegrey'):
    """P-clip: loop round a pipe running along d on a wall with normal n"""
    p,n,d=A_(p),nrm(n),nrm(d);t=np.cross(d,n);K.put('pclips',mat,*LA([(-.006,r),(-.006,r+.0014),(.006,r+.0014),(.006,r)],p,d,18));q=p+t*(r+.009)-n*(r-.0002);K.put('pclips',mat,*BX(q,(.012,.020,.0016),(d,t,n),.0004));bolt(K,q+t*.002+n*.0008,n,.0062,mat=mat)
def wallstuff(M,K):
    """side-wall pipes, electric boxes, fulcrum, starter leads"""
    w=-WX[0]+.0;st=[(-.880,1.672),(-1.10,1.673),(-1.413,1.674),(-1.780,1.676)];P=[(w+.0085,F,z) for F,z in st];K.put('wallpipes','brownpipe',*TB(cr(P,.02),.0050,12))
    for f in(-.932,-1.214,-1.492): pclip(K,(w+.0085,f,1.6735),(1,0,0),(0,1,0),.0052)
    sp=[(-.905,1.52),(-.912,1.60),(-.929,1.642),(-.986,1.638),(-1.037,1.614),(-1.108,1.569),(-1.195,1.579),(-1.285,1.615),(-1.409,1.650),(-1.53,1.6525),(-1.612,1.635),(-1.671,1.600),(-1.733,1.528),(-1.76,1.44)];K.put('wallpipes','conduitgrey',*ribbed([(w+.0095,F,z) for F,z in sp],.0062,.0052,.0013,10),70)
    for f,z in((-.935,1.642),(-1.214,1.5845),(-1.492,1.6525)): pclip(K,(w+.0095,f,z),(1,0,0),(0,1,0),.0075,'black')
    sl=[(-.790,1.569),(-.959,1.564),(-1.094,1.520),(-1.382,1.417),(-1.60,1.342)];K.put('wallpipes','brownpipe',*TB(cr([(w+.0085,F,z) for F,z in sl],.02),.0050,12));pclip(K,(w+.0085,-1.094,1.520),(1,0,0),(0,1,-.36),.0052);pclip(K,(w+.0085,-1.45,1.3935),(1,0,0),(0,1,-.36),.0052)
    for F,z in((-1.562,1.516),(-1.603,1.516),(-1.33,1.47)): K.put('wallpipes','ink',*LA([(0,.0035),(.0008,.0035)],(w-.0002,F,z),(1,0,0),10))
    K.put('waterpipe','pipegrey',*TB(cr([(-.428,-.905,1.36),(-.421,-.950,1.392),(-.421,-1.10,1.396),(-.419,-1.54,1.396),(-.412,-1.68,1.396),(-.4025,-1.78,1.395),(-.410,-1.90,1.36)],.012),.0088,16));K.put('waterpipe','pipegrey',*rbox((-.419,-1.540,1.397),(.026,.040,.030),.008,3));K.put('waterpipe','pipegrey',*LA([(.010,.012),(.022,.012),(.024,.010)],(-.419,-1.540,1.397),(.3,0,1),6));[K.put('waterpipe','pipegrey',*LA([(-.007,.013),(.007,.013)],(-.419,f_,1.396),(0,1,0),6)) for f_ in(-1.512,-1.568)]
    # left wall: hot-water transfer line and tail-lamp cable, low down
    K.put('wallpipes','brownpipe',*TB(cr([(.5490,-.86,1.38),(.5490,-1.2,1.345),(.5490,-1.65,1.33),(.5490,-2.18,1.40)],.02),.0060,12));K.put('leads','wireblk',*TB(cr([(.5510,-.84,1.50),(.5505,-.95,1.42),(.5510,-1.3,1.395),(.5510,-1.7,1.385),(.5510,-2.24,1.47)],.02),.0045,8))
    for f in(-.95,-1.35,-1.65): pclip(K,(.5490,f,np.interp(-f,[.86,1.2,1.65],[1.38,1.345,1.33])),(-1,0,0),(0,1,0),.0062)
    # battery switch box, front right: back plate, body with chamfered lid
    q=[(a-.047,b+.040) for a,b in((-.244,-.867),(-.232,-.956),(-.270,-.9715),(-.343,-.970),(-.398,-.926),(-.392,-.854))];c=np.mean(q,0);Z=((1,0,0),(0,1,0),(0,0,1))
    K.put('switchbox','black',*PL(q,(0,0,0),*Z,1.500,1.576,.004));K.put('switchbox','black',*PL([tuple(c+(A_(p)-c)*1.03) for p in q],(0,0,0),*Z,1.570,1.588,.0045));K.put('switchbox','black',*PL([tuple(c+(A_(p)-c)*.80) for p in q],(0,0,0),*Z,1.586,1.600,.006))
    for p in q: p=c+(A_(p)-c)*.90;screw(K,(p[0],p[1],1.5878),(0,0,1),.0050)
    K.put('switchbox','baygrey',*BX((-.362,-.8055,1.545),(.170,.012,.150),None,.002));[K.put('switchbox','baygrey',*BX((x,-.766,1.545),(.012,.078,.040),None,.002)) for x in(-.435,-.295)]
    for x,f in((-.372,-.862),(-.335,-.905)): K.put('switchbox','bakelite',*LA([(0,.014),(.012,.014),(.015,.011)],(x,f,1.501),(0,0,-1),18))
    # voltage regulator, front left: rounded light-metal case with embossed name
    v,f=rbox((.439,-.876,1.598),(.092,.072,.112),.016,4);K.put('regulator','regalu',wob(v,.0006,18,2),f,50);K.put('regulator','regalu',*BX((.439,-.876,1.5375),(.100,.078,.012),None,.003));K.put('regulator','baygrey',*BX((.440,-.868,1.525),(.120,.110,.008),None,.0015))
    for a in(-1,1): screw(K,(.439+a*.030,-.876,1.6535),(0,0,1),.005,'bare')
    K.put('regulator','brassd',*BX((.418,-.921,1.572),(.014,.008,.018),None,.001));screw(K,(.418,-.925,1.574),(0,-1,0),.0045,'bare')
    for P,r in(([(.418,-.926,1.566),(.424,-.945,1.545),(.440,-.950,1.47),(.490,-.915,1.36),(.527,-.89,1.20)],.0040),([(.455,-.905,1.530),(.470,-.925,1.46),(.505,-.905,1.36),(.536,-.880,1.18)],.0085)): K.put('leads','wireblk',*TB(cr(P,.012),r,10))
    braid(K,'braidlead','braid',[(.150,-.835,1.475),(.158,-.788,1.44),(.225,-.770,1.42),(.300,-.785,1.40),(.360,-.810,1.396),(.430,-.838,1.374),(.500,-.852,1.349),(.529,-.862,1.285),(.531,-.866,1.20),(.531,-.868,1.12)],.0062)
    for f in(-.884,-.953):       # relays on the left wall
        v,f_=rbox((.520,f,1.545),(.058,.060,.082),.006,2);K.put('relays','regpaint',v,f_,45);K.put('relays','black',*BX((.4905,f,1.555),(.0016,.040,.036),None,.0004));K.put('relays','bakelite',*BX((.520,f,1.497),(.040,.046,.018),None,.003));K.put('leads','wireblk',*TB(cr([(.512,f,1.490),(.508,f-.005,1.45),(.520,f+.01,1.38),(.530,-.90,1.26)],.012),.0048,8));bolt(K,(.520,f,1.5855),(0,0,1),.008)
    K.put('relays','baygrey',*BX((.5520,-.918,1.540),(.010,.150,.110),None,.002))
    # control-rod fulcrum: grey bracket, shaft, levers, spring, brass pins
    K.put('fulcrum','pipegrey',*BX((.2300,-.8395,1.470),(.170,.020,.050),None,.003));K.put('fulcrum','pipegrey',*BX((.2300,-.8320,1.440),(.150,.006,.100),None,.001))
    for x in(.170,.290): K.put('fulcrum','pipegrey',*PL([(-.845,1.450),(-.845,1.492),(-.858,1.498),(-.875,1.492),(-.880,1.478),(-.874,1.464)],(x,0,0),(0,1,0),(0,0,1),(1,0,0),-.004,.004,.001))
    K.put('fulcrum','bare',*TB([(.148,-.862,1.480),(.304,-.862,1.480)],.0065,16));K.put('fulcrum','pipegrey',*LA([(.178,.0165),(.206,.0170),(.262,.0165)],(0,-.862,1.480),(1,0,0),20))
    for x,p in((.201,(.182,-.830,1.516)),(.256,(.257,-.808,1.505)),(.284,(.282,-.808,1.505)),(.160,(.152,-.886,1.514))): K.put('fulcrum','pipegrey',*TB([(x,-.862,1.480),p],np.array([.0085,.0060]),12));K.put('fulcrum','bare',*LA([(-.007,.0060),(.007,.0060)],p,(1,0,0),14))
    h=np.arange(120)/12;K.put('fulcrum','bare',*TB(np.c_[.267+.0022*h*.5,-.862+.0145*np.cos(h*2*np.pi),1.480+.0145*np.sin(h*2*np.pi)],.0015,6))
    K.put('fulcrum','black',*TB([(.158,-.886,1.514),(.170,-.960,1.520),(.182,-1.047,1.524)],.0045,10));K.put('fulcrum','black',*TB([(.182,-.830,1.516),(.190,-.760,1.530),(.194,-.738,1.533)],.0045,10))
    # two thick braided leads from the switch box, a third from the right: yellow sleeves, black boots, plugged into a round flange on the firewall (photo 10)
    A=cr([(-.372,-.862,1.492),(-.358,-.863,1.482),(-.314,-.873,1.487),(-.276,-.878,1.496),(-.240,-.871,1.500),(-.195,-.858,1.490),(-.132,-.805,1.475),(-.099,-.792,1.460),(-.075,-.786,1.450),(-.053,-.780,1.440),(-.028,-.781,1.435)],.006)
    B=cr([(-.335,-.905,1.493),(-.322,-.908,1.491),(-.300,-.908,1.504),(-.262,-.892,1.522),(-.226,-.889,1.529),(-.180,-.868,1.520),(-.118,-.811,1.510),(-.086,-.785,1.510),(-.048,-.771,1.510),(.006,-.770,1.510),(.047,-.773,1.505),(.088,-.783,1.495),(.104,-.793,1.480),(.086,-.802,1.460),(.062,-.807,1.450)],.006)
    C=cr([(-.240,-.762,1.425),(-.189,-.764,1.420),(-.156,-.764,1.415),(-.121,-.764,1.405),(-.096,-.764,1.395),(-.055,-.764,1.375),(-.015,-.764,1.35)],.006)
    for P,sl in((A,((6,11),(-9,-4))),(B,((3,8),(-9,-4),(-30,-27))),(C,((9,14),(-8,-4)))):
        K.put('braidlead','braid',*TB(P,.0085+.0004*(np.arange(len(P))%2),16),60)
        for a,b in sl: K.put('braidlead','alu' if a==-30 else 'dipyellow',*TB(P[a:b+1],.0097,18))
    def boot(p,d,body=True):      # rubber boot, ribbed ring, tee body with its stub into the flange
        d=nrm(d);K.put('braidlead','sealblk',*LA([(-.040,.0092),(-.038,.0125),(-.014,.0135),(-.012,.0155),(.010,.0160),(.012,.0195),(.016,.0195),(.018,.0165),(.021,.0165),(.023,.0190),(.027,.0190),(.030,.0165),(.058,.0165),(.062,.012)],p,d,24))
        if body: c=A_(p)+d*.044;L_=-.7345-c[1];K.put('braidlead','sealblk',*LA([(-.022,.0110),(-.021,.0145),(L_-.010,.0150),(L_-.007,.0145),(L_-.005,.0180),(L_,.0180)],c,(0,1,0),24));K.put('braidlead','sealblk',*LA([(.0,.0155),(.012,.0160),(.021,.0110)],c+A_((0,-.013,0)),(0,-1,0),24))
    boot(A[-1],A[-1]-A[-4]);boot(B[-1],B[-1]-B[-4]);boot(C[0],C[0]-C[3])
    K.put('wallflange','engblack',*LA([(0,.062),(.004,.062),(.0055,.060),(.006,.050),(.010,.049),(.011,.047),(.011,.0)],(.034,-.7265,1.425),(0,-1,0),48));K.put('wallflange','engblack',*LA([(0,.026),(.012,.026),(.013,.024)],(-.281,-.7265,1.428),(0,-1,0),32))
    for t in np.arange(6)*math.pi/3+.3: bolt(K,(.034+.055*math.cos(t),-.7315,1.425+.055*math.sin(t)),(0,-1,0),.006,mat='engblack')
    # grey-booted wire on an eyelet, silver braided hose with its swaged end
    K.put('leads','wireblk',*TB(cr([(-.350,-.758,1.452),(-.314,-.770,1.450),(-.280,-.788,1.450),(-.234,-.813,1.450)],.008),np.r_[.0050,.0052,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065,.0065][:len(cr([(-.350,-.758,1.452),(-.314,-.770,1.450),(-.280,-.788,1.450),(-.234,-.813,1.450)],.008))],12));K.put('leads','bare',*LA([(-.003,.0095),(.003,.0095),(.0035,.004)],(-.219,-.819,1.450),(0,0,1),16))
    P=cr([(.146,-.790,1.468),(.139,-.823,1.470),(.117,-.852,1.475),(.079,-.860,1.480),(.046,-.857,1.490),(-.020,-.829,1.490),(-.060,-.822,1.475),(-.090,-.835,1.42)],.006);braid(K,'braidlead','braid',[tuple(q) for q in P],.0060);K.put('braidlead','bare',*LA([(0,.0070),(.002,.0085),(.030,.0085),(.032,.0100),(.042,.0100),(.044,.0075)],P[0],(0,1,0),16))
def rearwall(M,K):
    """what hangs on the rear plate: vent tube, bosses, wiring, exhaust ports; and the floor fittings"""
    n=nrm((0,1,.158));up=nrm((0,-.158,1));o=[]
    ax=lambda z:A_((-.178,-2.311-(z-1.797)*.158,z))
    def f(G): X,F,Z=G;d=caps(G,ax(1.90),ax(1.20),.0625);d=np.maximum(d,Z-1.784);return smin(d,smax(caps(G,ax(1.632),ax(1.632)+(-.150,.010,-.10),.052),-.311-X,.003),.018)
    o.append(shell('venttube',(-.345,-2.42,1.10),(-.095,-2.21,1.80),.0085,f,lambda v:np.maximum(caps((v[:,0],v[:,1],v[:,2]),ax(1.90),ax(1.26),.0585),1.778-v[:,2]),.0065,M['baygrey'],(.0006,.06,51)))
    for q in(-1,1): K.put('ventflange','baygrey',*BX(ax(1.745)+A_((q*.071,0,0)),(.034,.022,.030),None,.003))
    q=[(.090*math.cos(t),max(.090*math.sin(t),-.062)) for t in np.arange(56)*2*math.pi/56];K.put('ventflange','baygrey',*PL(q,(-.178,-2.311,0),(1,0,0),(0,1,0),(0,0,1),1.7765,1.7865,.0015,[circ((0,0),.0555,48)]))
    for a in(-.074,.074): bolt(K,ax(1.745)+(a,.011,0),(0,1,0),.011)
    a=nrm((-.150,.010,-.10));c=ax(1.632)+a*.181;K.put('ventflange','baygrey',*LA([(-.004,.053),(.003,.053),(.004,.050)],c,a,40));K.put('ventflange','engblack',*BX(c+a*.010+(0,.0,.0),(.085,.016,.008),((0,.3,.95),nrm((.2,1,-.3)),a),.002));bolt(K,c+a*.013,a,.013);K.put('ventflange','bare',*TB([c+a*.012+A_((0,.02,.038)),c+a*.03+A_((-.01,.045,.052))],.005,10))
    onw=lambda x,z,h=0:A_((x,RW(z),z))+n*h
    for x,z in((-.040,1.645),(.061,1.648),(-.081,1.496),(.111,1.506),(-.075,1.345),(.112,1.352)): p=onw(x,z);K.put('bosses','baygrey',*PL([(.032*math.cos(t)*(1+.12*math.cos(3*t)),.030*math.sin(t)) for t in np.arange(24)*math.pi/12],p,(1,0,0),up,n,-.002,.005,.0015));K.put('bosses','baygrey',*LA([(.003,.0245),(.008,.0200),(.036,.0190),(.0385,.0170),(.0385,.0088),(.012,.0085)],p,n,28));K.put('bosses','red',*LA([(.0305,.0084),(.0312,.0084)],p,n,14))
    p=onw(.167,1.425);K.put('bosses','baygrey',*LA([(0,.030),(.003,.030),(.004,.026)],p,n,28));K.put('bosses','baygrey',*LA([(.003,.0225),(.017,.0225),(.019,.020)],p,n,6))
    # thin line on clips along the top and down the middle, two braided cables on the left
    K.put('smallpipes','wireblk',*TB(cr([onw(-.395,1.60,.008),onw(-.392,1.70,.008),onw(-.370,1.752,.008),onw(-.296,1.763,.008),onw(-.250,1.7635,.010)],.012),.0026,8));K.put('smallpipes','wireblk',*TB(arc([onw(-.100,1.763,.012),onw(-.023,1.763,.008),onw(.012,1.762,.008),onw(.016,1.597,.008),onw(.050,1.381,.008),onw(.06,1.25,.008)],.012),.0026,8))
    braid(K,'braids','braid',[onw(.505,1.600,.030),onw(.470,1.735,.012),onw(.441,1.735,.010),onw(.385,1.660,.008),onw(.350,1.540,.008),onw(.300,1.450,.010),onw(.256,1.411,.010),onw(.17,1.385,.016),onw(.115,1.375,.040)],.0048);braid(K,'braids','braid',[onw(.500,1.560,.020),onw(.470,1.660,.012),onw(.441,1.553,.010),onw(.420,1.44,.010),onw(.433,1.416,.010),onw(.36,1.36,.012),onw(.2,1.30,.03)],.0038)
    for x,z,d in((-.296,1.763,(1,0,0)),(-.392,1.68,up),(-.023,1.763,(1,0,0)),(.016,1.597,up),(.050,1.381,up),(.441,1.553,up),(.460,1.720,(1,0,.3)),(.256,1.411,(1,0,.4)),(.433,1.416,(1,0,0)),(.345,1.530,up)): pclip(K,onw(x,z,.0085),n,d,.0050,'bare')
    # exhaust ports: broad shallow air box, ring, bolts, inner pipe reaching to the jacket mouth
    for s in(-1,1):
        p=onw(s*S.EXHAUST_X,1.155);pl=[(-.125,-.075),(-.090,-.120),(.055,-.120),(.100,-.075),(.115,.02),(.100,.080),(.045,.112),(-.055,.112),(-.115,.075),(-.135,.0)];pl=[(s*a,b) for a,b in pl];K.put('exhport','baygrey',*wobp(PL(pl,p,(1,0,0),up,n,-.001,.030,.005,[circ((0,0),.066,48)]),.0008));K.put('exhport','red',*RG([(.0290,.0685),(.0308,.0670),(.0300,.0650),(-.004,.0650),(-.004,.0685)],p,n,48))
        for t in np.arange(6)*math.pi/3+.4: bolt(K,p+n*.030+A_((1,0,0))*.086*math.cos(t)+up*.086*math.sin(t),n,.012,mat='baygrey')
        K.put('exhport','jacket',*PL(circ((0,0),.060,40),p,(1,0,0),up,n,-.05,.045,.002,[circ((0,0),.0530,40)]))
        Q=cr([p-n*.02,p+n*.045,A_((s*S.EXHAUST_X,-2.18,1.150)),A_((s*.376,-2.11,1.146)),A_((s*.376,-2.070,1.143))],.012);K.put('exhport','jacket',*TB(Q,.0480,36));K.put('exhport','jacket',*PL(rrect(-.054,.054,-.054,.054,.012),(s*.376,-2.0545,1.142),(1,0,0),(0,0,1),(0,-1,0),.0005,.0165,.002));[bolt(K,(s*.376+a*.042,-2.071,1.142+b*.042),(0,-1,0),.010) for a in(-1,1) for b in(-1,1)]
        # feet of the mounting yoke, floor drain, bilge line
        K.put('pads','baygrey',*BX((s*.395,-1.935,.5365),(.130,.110,.042),None,.004));K.put('pads','sealblk',*BX((s*.395,-1.940,.5580),(.105,.075,.005),None,.002))
    K.put('drain','baygrey',*LA([(.516,.058),(.524,.058),(.526,.055),(.526,.046),(.523,.044)],(.0,-1.55,0),(0,0,1),40));K.put('drain','engblack',*LA([(.516,.0435),(.5245,.0435),(.5255,.041)],(0,-1.55,0),(0,0,1),40));K.put('drain','engblack',*LA([(.525,.014),(.535,.014)],(0,-1.55,0),(0,0,1),6))
    for x in(-.52,.56): K.put('drain','baygrey',*TB(cr([(x,-1.115,.533),(x,-1.3,.5325),(x,-1.75,.5325),(x,-1.96,.5345)],.03),.0125,12));[K.put('drain','baygrey',*BX((x,f_,.5335),(.050,.020,.034),None,.003)) for f_ in(-1.15,-1.45)]
    return o
def bay(M):
    K=Kit(M);walls(K);o=partwelds(M);fuel(M,K);radiators(M,K);o+=ducts(M,K);o+=drive(M,K);plumbing(M,K);wallstuff(M,K);o+=rearwall(M,K);return o+K.out()
def local(k):
    """stains that sit in one place on the real engine (photo 10): read from the position, so they bake like any paint"""
    if k not in('filtlid','breath','jacket'): return
    s,c,r,me,out=mats2.SOCK[k];bs=[q for q in s.t.nodes if q.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];sr=mats2.srgb;q=s.n('SeparateXYZ',i={0:co});X,Y,Z=q.outputs;m=s.m;nz=lambda sc,o,d=5:s.noise(s.n('Mapping',i={0:co,'Location':o}).outputs[0],sc,d,.62)
    if k=='filtlid':
        # wet black paint: a film of oil that crept outwards from the clamp in darker streaks and dried in drips, thin brown dust only in the hollow round the centre and in the gutter
        dx=m('SUBTRACT',X,.010);at=lambda F:(m('SQRT',m('ADD',m('POWER',dx,2),m('POWER',m('ADD',Y,F),2))),m('ARCTAN2',m('ADD',Y,F),dx));d0,t0=at(AF[0][1]);d1,t1=at(AF[1][1]);rear=m('LESS_THAN',d1,d0);R_=m('MINIMUM',d0,d1);T_=m('ADD',m('MULTIPLY',t1,rear),m('MULTIPLY',t0,m('SUBTRACT',1,rear)))
        a,b,g=nz(9,(1,2,3)),nz(31,(5,1,2)),nz(260,(2,7,1),2);wob=m('ADD',R_,m('MULTIPLY',m('SUBTRACT',a,.5),.055))
        ray=lambda n_,q_,sd:s.noise(s.n('CombineXYZ',i={0:m('MULTIPLY',m('COSINE',T_),n_),1:m('MULTIPLY',m('SINE',T_),n_),2:m('ADD',m('MULTIPLY',R_,q_),m('ADD',m('MULTIPLY',rear,7.3),sd))}).outputs[0],1,4,.6)      # streaks along the radius: the lid falls outwards
        s1,s2=ray(7,9,0),ray(17,16,3);side=s.mr(dx,-.09,.07,.30,1)
        cen=m('MULTIPLY',m('MULTIPLY',s.mr(wob,.074,.112,1,0),s.mr(R_,.0675,.0715)),m('MULTIPLY',side,m('MULTIPLY',s.mr(b,.34,.62,.25,1),s.mr(s2,.36,.62,.35,1))))
        gut=m('MULTIPLY',m('MULTIPLY',s.mr(R_,.1855,.1905),m('MULTIPLY',s.mr(R_,.2055,.2085,1,0),s.mr(d1,.21,.215,.55,1))),m('MULTIPLY',s.mr(Z,1.755,1.757),m('MULTIPLY',s.mr(b,.36,.62,.15,.95),s.mr(a,.36,.62,.4,1))))
        D=m('MAXIMUM',m('MULTIPLY',cen,.62),m('MULTIPLY',gut,.62));c=s.mix(D,c,s.mix(s.mr(b,.4,.7),sr('73634b'),sr('5b4d37')))
        top=m('MULTIPLY',s.mr(R_,.190,.200,1,0),s.mr(R_,.070,.085));front=s.mr(m('ADD',Y,AF[1][1]),-.16,.02,1,0);w1=m('MULTIPLY',m('MULTIPLY',s.mr(s1,.46,.68),s.mr(m('ADD',R_,m('MULTIPLY',m('SUBTRACT',s2,.5),.16)),.150,.180,1,0)),s.mr(a,.40,.58,.25,1))
        pool=m('MULTIPLY',m('MULTIPLY',m('MULTIPLY',s.mr(d1,.085,.12),rear),front),s.mr(m('ADD',m('MULTIPLY',s1,.55),m('MULTIPLY',nz(7,(4,4,1)),.45)),.51,.60));oil=m('MULTIPLY',top,m('MAXIMUM',m('MULTIPLY',w1,m('ADD',.10,m('MULTIPLY',rear,.16))),m('MULTIPLY',pool,.95)));c=s.mix(m('MULTIPLY',oil,.62),c,sr('100e0b'))
        dry=m('MULTIPLY',m('MULTIPLY',top,s.mr(s2,.60,.68)),m('MULTIPLY',s.mr(b,.4,.6),.10));c=s.mix(dry,c,sr('75654d'))      # a few dried drips
        sp=m('MULTIPLY',s.mr(g,.725,.745),s.mr(b,.40,.62,.10,1));c=s.mix(m('MULTIPLY',sp,.8),c,sr('a39372'))
        r=m('ADD',m('SUBTRACT',r,m('ADD',m('MULTIPLY',oil,.15),m('MULTIPLY',m('MULTIPLY',rear,top),.05))),m('ADD',m('MULTIPLY',D,.42),m('MULTIPLY',dry,.5)),clamp=True)
        bp=bs.inputs['Normal'].links[0].from_node;h0=bp.inputs['Height'].links[0].from_socket;s.t.links.new(m('ADD',h0,m('MULTIPLY',m('MULTIPLY',rear,top),m('ADD',m('MULTIPLY',nz(105,(3,9,3),3),.00075),m('MULTIPLY',nz(44,(8,2,3),2),.0007)))),bp.inputs['Height'])      # the paint of the rear lid has shrunk into coarse grains (04/10)
    elif k=='breath':
        e=m('SQRT',m('ADD',m('POWER',m('ABSOLUTE',m('SUBTRACT',X,.440)),2),m('POWER',m('ABSOLUTE',m('SUBTRACT',Y,1.352)),2)));o=m('MULTIPLY',s.mr(m('ADD',e,m('MULTIPLY',m('SUBTRACT',nz(38,(3,3,3)),.5),.05)),.022,.031,1,0),.80);c=s.mix(o,c,sr('24221f'));r=m('SUBTRACT',r,m('MULTIPLY',o,.10))
    else:       # heat-bleached grey patches, a purplish tint towards the hot rear end
        a=s.mr(nz(6.5,(2,1,5)),.50,.66);b=s.mr(nz(21,(1,8,2),7),.52,.70);c=s.mix(m('MULTIPLY',a,.45),c,sr('857d74'));c=s.mix(m('MULTIPLY',b,.35),c,sr('3d332d'));c=s.mix(m('MULTIPLY',s.mr(Y,1.35,1.75),.22),c,sr('6f5f59'))
    s.t.links.new(c,bs.inputs['Base Color']);s.t.links.new(r,bs.inputs['Roughness']);mats2.SOCK[k]=(s,c,r,me,out)
def materials(M):
    for k,q in EXTRA.items():
        if k not in M: M[k]=mats2.coat(k,*q['a'],**q['k']);local(k)
    return M
def build(M):
    materials(M);return {'engine':engine(M),'bay':bay(M),'fan':fan(M)}
