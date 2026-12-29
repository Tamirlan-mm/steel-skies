"""Atlas layout for the baked sets.  Blender's packer left 95 % of the picture empty (tens of thousands of small islands, one fat margin for all).
Here every island gets as many pixels as it can be seen: outside by how much of the sky dome of camera positions sees it, inside by the distance to the nearest
crew eye that has a free line of sight.  Then a tight shelf packing, and the density is raised until the atlas is full."""
import numpy as np,time
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
CREW=dict(commander=(.33,-.10,2.47),gunner=(.40,.58,2.18),loader=(-.462,.50,2.29),driver=(.25,1.58,1.38),radio=(-.50,1.60,1.36));AX=.5      # spec/inside.md, section 3
def _jit(L,r=.14):
    o=np.array([(0,0,0),(r,0,0),(-r,0,0),(0,r,0),(0,-r,0),(0,0,r),(0,0,-r)]);return np.concatenate([np.array(p)+o for p in L])
def _turn(L,n=12):
    P=np.array(L);R=[]
    for k in range(n):
        a=2*np.pi*k/n;x,f=P[:,0],P[:,1]-AX;R.append(np.stack([x*np.cos(a)-f*np.sin(a),x*np.sin(a)+f*np.cos(a)+AX,P[:,2]],1))
    return np.concatenate(R)
T_=[CREW[k] for k in('commander','gunner','loader')];H_=[CREW[k] for k in('driver','radio')]
EYES=dict(turin=_jit(T_),cab=np.concatenate([_turn(T_),_jit(H_),np.array([(.0,1.0,1.9)])]),liner=np.concatenate([_turn(T_),_jit(H_)]),
    engine=np.array([(x,f,z) for x in(-.55,0,.55) for f in(-.7,-1.2,-1.9,-2.4) for z in(2.35,3.1)]))
def _scene(P):
    from embreex import rtcore_scene as rs;from embreex.mesh_construction import TriangleMesh
    s=rs.EmbreeScene();TriangleMesh(s,P.astype('f4'));return s
def seen(P,N,name,inside):
    """weight per triangle: P (n,3,3) corners in Blender space, N normals"""
    s=_scene(P);n=len(P);bc=np.array([(1/3,1/3,1/3),(.62,.19,.19),(.19,.62,.19),(.19,.19,.62)]);w=np.zeros(n,'f4')
    if inside:
        E=EYES[name]*np.array([1,-1,1]);far=P[:,0,0]>8
        for b in bc:
            c=np.einsum('k,nkj->nj',b,P)
            for e in E:
                d=e-c;L=np.linalg.norm(d,axis=1);d/=L[:,None];k=np.nonzero((d*N).sum(1)>.02)[0]
                if not len(k): continue
                o=(c[k]+N[k]*.0015).astype('f4');h=s.run(o,d[k].astype('f4'),query='DISTANCE');ok=h>=L[k]-.03;w[k[ok]]=np.maximum(w[k[ok]],np.minimum(2.2,.7/L[k[ok]]))
        dm=np.min([np.linalg.norm(P.mean(1)-e,axis=1) for e in E],0);w=np.maximum(w,.20*np.minimum(1,.7/dm));w[far]=.8       # parts drawn many times stand aside: seen from about a metre
        return w
    m=20;i=np.arange(m)+.5;ph=np.arccos(1-1.04*i/m);th=np.pi*(1+5**.5)*i;D=np.stack([np.cos(th)*np.sin(ph),np.sin(th)*np.sin(ph),np.cos(ph)],1).astype('f4');e=np.zeros(n,'f4')      # camera directions: the upper half, just below level included
    for b in bc[:3]:
        c=(np.einsum('k,nkj->nj',b,P)+N*.0015).astype('f4')
        for d in D:
            k=np.nonzero(N@d>.03)[0];h=s.run(c[k],np.broadcast_to(d,(len(k),3)).copy(),query='DISTANCE');e[k[h>50]]+=1
    w=.20+.80*np.clip(e/(3*m*.16),0,1)**.5
    if name=='cup': return over_the_rim(P,N,w*.42)
    # the undersides of the crew's lids and the openings round them: seen from a seat, half a metre away
    c=P.mean(1)*np.array([1,-1,1]);Z=lambda x,f,r,z0,z1:(np.hypot(c[:,0]-x,c[:,1]-f)<r)&(c[:,2]>z0)&(c[:,2]<z1)
    for k,m_ in dict(turret=[('commander',Z(.371,.082,.33,2.55,2.72)),('loader',Z(-.436,.14,.28,2.40,2.50))],hull=[('driver',(abs(c[:,0]-.272)<.36)&(c[:,1]>1.40)&(c[:,1]<2.05)&(c[:,2]>1.05)&(c[:,2]<1.60))]).get(name,[]):
        i=np.nonzero(m_)[0];q=np.array(CREW[k])*np.array([1,-1,1])-P.mean(1)[i];L=np.linalg.norm(q,axis=1);w[i]=np.maximum(w[i],np.where((q*N[i]).sum(1)>.02*L,np.minimum(1.6,.6/L),0))
    return w
def over_the_rim(P,N,w):
    """the cupola and the lids as the man sees them who stands in the hatch: weight 1 at half a metre. The lid he looks at stands open,
    so his eye is swung back into the frame of the shut one"""
    c=P.mean(1).copy();far=c[:,2];lids=[(far>30)&(far<44.5),far>44.5];c[lids[0],2]-=40;c[lids[1],2]-=44      # bake2.py sets the lids that high aside, one after the other
    L_=[(.371,.070,(2.86,3.022,3.20),(.116,2.692),98.),(-.436,.140,(2.70,2.792,2.95),(.444,2.484),105.)]      # x, F and heights of the eyes; hinge F,z; how far it opens (view/t34_view.gd: OUT, LIDS)
    for k,(x,f,H,(hf,hz),deg) in enumerate(L_):
        a=np.radians(deg);E=[]
        for h in H:
            for dx,df in((0,0),(.08,0),(-.08,0),(0,-.06)): E.append((x+dx,f+df,h))
        for e in E:
            y,q=e[1]-hf,e[2]-hz;back=(e[0],hf+y*np.cos(a)-q*np.sin(a),hz+y*np.sin(a)+q*np.cos(a))
            for eye,on in((back,lids[k]),(e,~lids[0]&~lids[1])):
                i=np.nonzero(on)[0];d=np.array(eye)*np.array([1,-1,1])-c[i];r=np.linalg.norm(d,axis=1);ok=(d*N[i]).sum(1)>.03*r;w[i[ok]]=np.maximum(w[i[ok]],np.clip(.5/np.maximum(r[ok],.05),0,2.8))
    for k in('commander','loader'):                                            # and from his seat, with the lid shut over him
        d=np.array(CREW[k])*np.array([1,-1,1])-c;r=np.linalg.norm(d,axis=1);ok=(d*N).sum(1)>.05*r;w[ok]=np.maximum(w[ok],np.clip(.28/r[ok],0,1.2))
    return w
def shelves(w,h,R):
    """next-fit by falling height -> total height, x, y"""
    x=np.empty(len(w),'i4');y=np.empty(len(w),'i4');cx=cy=0;ch=int(h[0]) if len(h) else 0
    for i,(a,b) in enumerate(zip(w.tolist(),h.tolist())):
        if cx+a>R: cy+=ch;cx=0;ch=b
        x[i]=cx;y[i]=cy;cx+=a
    return cy+ch,x,y
def outline(D,W,bw,bh,pad,res,pt,lt,order,ts,cell=8,big=64):
    '''place islands at density D: silhouettes on a grid of `cell` px by FFT collision, large first -> scale, x, y, quarter turn (or None if they do not fit)'''
    from PIL import Image,ImageDraw,ImageFilter;from scipy import fft
    K=len(W);f=np.minimum(D*W,(res-2*pad-2)/np.maximum(bw,1e-9));w,h=bw*f,bh*f;g=res//cell;q=4;O=np.zeros((g,g),'f4');F=fft.rfft2(O);X=np.zeros(K);Y=np.zeros(K);tilt=np.zeros(K,bool);B=np.nonzero(w>big)[0];S_=np.nonzero(w<=big)[0]
    def put(ms):
        nonlocal F
        best=None
        for t,m in enumerate(ms):
            a,b=m.shape
            if a>g or b>g: continue
            z=np.zeros((g,g),'f4');z[:a,:b]=m;C=fft.irfft2(F*np.conj(fft.rfft2(z)),s=(g,g))[:g-a+1,:g-b+1]<.5;r=np.nonzero(C.any(1))[0]
            if len(r): y=r[0];x=int(np.argmax(C[y]));c=(y+a,x,t,y,m)
            else: continue
            if best is None or c[:2]<best[:2]: best=c
        if best is None: return None
        _,x,t,y,m=best;O[y:y+m.shape[0],x:x+m.shape[1]]+=m;F=fft.rfft2(O);return x,y,t
    if (w[B]*h[B]).sum()*.45>res*res: return None
    for i in B[np.argsort(-(w[B]*h[B]),kind='stable')]:
        W_,H_=int(np.ceil((w[i]+2*pad+1)/cell)),int(np.ceil((h[i]+2*pad+1)/cell));im=Image.new('1',(W_*q,H_*q));d=ImageDraw.Draw(im);k=q/cell;p=(pt[lt[order[ts[i]:ts[i+1]]]]*f[i]+pad+.5)*k
        for t in p.reshape(-1,6).tolist(): d.polygon(t,fill=1,outline=1)
        a=np.asarray(im.convert('L').filter(ImageFilter.MaxFilter(2*max(1,int(np.ceil(pad*k)))+1)))>0;m=a.reshape(H_,q,W_,q).any((1,3)).astype('f4');r=put([m,np.rot90(m,-1).copy()])
        if r is None: return None
        X[i],Y[i],tilt[i]=r[0]*cell,r[1]*cell,bool(r[2])
        if r[2]: X[i]+=H_*cell-(h[i]+2*pad+1)      # a quarter turn mirrors the spare edge of the last cell to the other side
    sp=np.where(w[S_]<6,max(1,pad-1),pad);pw=np.maximum(np.ceil(w[S_]),1).astype('i4')+2*pad+1-(pad-sp);ph=np.maximum(np.ceil(h[S_]),1).astype('i4')+2*pad+1-(pad-sp);o=np.lexsort((-pw,-ph));R=256;Hh,x,y=shelves(pw[o],ph[o],R);rows=np.unique(y);end=np.r_[rows[1:],Hh];i0=0
    while i0<len(rows):
        i1=i0
        while i1+1<len(rows) and end[i1+1]-rows[i0]<=128: i1+=1
        r=put([np.ones((int(np.ceil((end[i1]-rows[i0])/cell)),R//cell),'f4')])
        if r is None: return None
        k=(y>=rows[i0])&(y<=rows[i1]);j=S_[o[k]];X[j]=r[0]*cell+x[k];Y[j]=r[1]*cell+y[k]-rows[i0];i0=i1+1
    return f,X,Y,tilt
def repack(o,res,name,inside,pad=None,dmax=2400,log=print):
    t0=time.time();me=o.data;me.calc_loop_triangles();n=len(me.loop_triangles);g=lambda c,a,k,ty:(lambda b:(c.foreach_get(a,b),b)[1])(np.empty(len(c)*k,ty)).reshape(-1,k) if k>1 else (lambda b:(c.foreach_get(a,b),b)[1])(np.empty(len(c),ty))
    lt=g(me.loop_triangles,'loops',3,'i4');lv=g(me.loops,'vertex_index',1,'i4');co=g(me.vertices,'co',3,'f4').astype('f8');uv=g(me.uv_layers[0].data,'uv',2,'f4').astype('f8');P=co[lv[lt]];c=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]);A=np.linalg.norm(c,axis=1);N=c/np.maximum(A,1e-20)[:,None];A=A/2
    # islands: triangles that share a corner (same vertex, same uv)
    key=np.unique(np.concatenate([lv[:,None].astype('i8'),np.round(uv*4e6).astype('i8')],1),axis=0,return_inverse=True)[1].ravel();m=key.max()+1;G=coo_matrix((np.ones(3*n),(np.repeat(np.arange(n),3),n+key[lt].ravel())),shape=(n+m,n+m));lab=connected_components(G,False)[1];isl=np.unique(lab[:n],return_inverse=True)[1].ravel();K=isl.max()+1
    loop_i=np.full(len(lv),-1);loop_i[lt.ravel()]=np.repeat(isl,3);used=loop_i>=0
    q=uv[lt];e1,e2=q[:,1]-q[:,0],q[:,2]-q[:,0];Au=abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2;a3=np.bincount(isl,A,K);au=np.bincount(isl,Au,K);sc=np.sqrt(a3/np.maximum(au,1e-18));sc[au<1e-14]=0
    w=seen(P,N,name,inside);W=(np.bincount(isl,A*w**4,K)/np.maximum(np.bincount(isl,A,K),1e-18))**.25;log(f'uv islands {K}, seen {time.time()-t0:.0f} s, weight p10/50/90 {np.percentile(W,[10,50,90]).round(2)}')
    # each island in metres, turned to its smallest box, long side across
    od=np.argsort(loop_i[used],kind='stable');L=np.nonzero(used)[0][od];li=loop_i[L];st=np.r_[0,np.nonzero(np.diff(li))[0]+1];M=uv[L]*sc[li][:,None];best=np.full(K,np.inf);bx=np.zeros((len(L),2));bw=np.zeros(K);bh=np.zeros(K)
    for a in np.radians(np.arange(0,90,6)):
        r=np.stack([M[:,0]*np.cos(a)-M[:,1]*np.sin(a),M[:,0]*np.sin(a)+M[:,1]*np.cos(a)],1);lo=np.minimum.reduceat(r,st);s=np.maximum.reduceat(r,st)-lo;b=s[:,0]*s[:,1]+1e-9*s.sum(1);k=b<best-1e-15;best[k]=b[k];kk=k[li];bx[kk]=(r-lo[li])[kk];bw[k]=s[k,0];bh[k]=s[k,1]
    tall=bh>bw;kk=tall[li];bx[kk]=np.stack([bx[kk][:,1],bw[li[kk]]-bx[kk][:,0]],1);bw,bh=np.where(tall,bh,bw),np.where(tall,bw,bh)
    pad=pad or max(1,round(res/4096*(3 if inside else 2)))
    def lay(D):
        f=D*W;f=np.minimum(f,(res-2*pad-1)/np.maximum(bw,1e-9));pw=np.maximum(np.ceil(bw*f),1).astype('i4')+2*pad;ph=np.maximum(np.ceil(bh*f),1).astype('i4')+2*pad;o=np.lexsort((-pw,-ph));H,x,y=shelves(pw[o],ph[o],res);X=np.empty(K,'i4');Y=np.empty(K,'i4');X[o]=x;Y[o]=y;return H,f,X,Y,pw,ph
    lo,hi=5.,float(dmax)
    if lay(hi)[0]<=res: lo=hi
    else:
        for _ in range(16):
            D=(lo*hi)**.5
            if lay(D)[0]<=res: lo=D
            else: hi=D
    H,f,X,Y,pw,ph=lay(lo);sh=lo;tilt=np.zeros(K,bool);ti=isl;tq=None
    # second pass: big islands by their real outline (plates have big holes), small ones in blocks as filler
    pt=np.zeros((len(lv),2));pt[L]=bx;order=np.argsort(ti,kind='stable');ts=np.r_[np.searchsorted(ti[order],np.arange(K)),n];good=None;a_,b_=sh,sh*1.5
    for step in range(6):
        D=sh*1.12 if step==0 else (a_*b_)**.5
        r=outline(D,W,bw,bh,pad,res,pt,lt,order,ts)
        if r is None: b_=D
        else: a_=D;good=r
        if b_/a_<1.02: break
    if good is not None:
        f,X,Y,tilt=good;lo=a_
    p=bx*f[li][:,None];k=tilt[li];p[k]=np.stack([(bh*f)[li[k]]-p[k][:,1],p[k][:,0]],1);off=np.stack([X,Y],1)+pad+.5;new=np.zeros_like(uv);new[L]=(p+off[li])/res
    me.uv_layers[0].data.foreach_set('uv',new.astype('f4').ravel());me.update();log(f'uv packed: {lo*np.percentile(W,90):.0f} px/m on well seen faces, {lo:.0f} x weight (rows only: {sh:.0f}), fill {float((a3*f*f).sum())/res**2:.2f}, {time.time()-t0:.0f} s')
