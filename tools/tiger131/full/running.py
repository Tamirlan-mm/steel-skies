"""Running gear: wheels, sprocket, idler, track link, swing arms (each modelled ONCE at the origin, axis along x, outer side towards +x)
and 'running' = what stands still on the hull side. Castings are signed distance fields meshed with marching cubes (cached in full/cache_running/)."""
from lib import *
import spec as S,mats,mats2,hashlib,inspect
from skimage.measure import marching_cubes
from scipy.ndimage import zoom as _zoom
TX=1.311                                     # centre plane of the horn system: x origin of link, sprocket and idler
ROW=[(a+b)/2 for _,_,a,b,_ in S.WHEEL_ROWS]  # tyre centre planes: row1 row2 row3 row4out row4in row5
WX={'wheel_1':ROW[0],'wheel_2':ROW[1],'wheel_3':ROW[2],'wheel_4':(ROW[3]+ROW[4])/2,'wheel_5':ROW[5]}
ROLL={'wheel_1':.400,'wheel_2':.400,'wheel_3':.400,'wheel_4':.400,'wheel_5':.400,'sprocket':20*S.TRACK_PITCH/(2*math.pi),'idler':.3755}   # v/R: pin line radius for sprocket and idler
X_=Vector((1,0,0));O_=Vector((0,0,0))
# ------------------------------------------------------------------ distance field tools (metres, Blender local axes)
smin=lambda a,b,k:(lambda h:b*(1-h)+a*h-k*h*(1-h))(np.clip(.5+.5*(b-a)/k,0,1))
smax=lambda a,b,k:-smin(-a,-b,k)
def rb(P,lo,hi,r=0):
    """rounded box from corner to corner"""
    q=[np.abs(v-(a+b)/2)-((b-a)/2-r) for v,a,b in zip(P,lo,hi)];o=np.sqrt(sum(np.maximum(v,0)**2 for v in q));m=q[0]
    for v in q[1:]: m=np.maximum(m,v)
    return o+np.minimum(m,0)-r
def poly2(A,B,P,r=0):
    """exact signed distance to a polygon in the plane of two broadcast arrays, corners rounded by r (polygon is given at full size)"""
    P=np.array(P,float);n=len(P);A,B=np.broadcast_arrays(A,B);d=np.full(A.shape,1e9,np.float32);s=np.ones(A.shape,np.float32)
    if r:                                    # shrink first, grow after
        ar=sum(P[i][0]*P[(i+1)%n][1]-P[(i+1)%n][0]*P[i][1] for i in range(n));P=P if ar>0 else P[::-1];Q=[]
        for i in range(n):
            a,b,c=P[i-1],P[i],P[(i+1)%n];u=(b-a)/np.linalg.norm(b-a);v=(c-b)/np.linalg.norm(c-b);n1=np.array([-u[1],u[0]]);n2=np.array([-v[1],v[0]]);k=n1+n2;Q.append(b+k*r/(k@n1))
        P=np.array(Q)
    for i in range(n):
        a,b=P[i],P[i-1];e=b-a;wx,wy=A-a[0],B-a[1];t=np.clip((wx*e[0]+wy*e[1])/(e@e),0,1);d=np.minimum(d,(wx-e[0]*t)**2+(wy-e[1]*t)**2)
        c1,c2,c3=B>=a[1],B<b[1],e[0]*wy>e[1]*wx;s=np.where((c1&c2&c3)|(~c1&~c2&~c3),-s,s)
    return s*np.sqrt(d)-r
def lump(shape,h,scale,seed,amp):
    rng=np.random.default_rng(seed);n=[max(4,int(np.ceil(s*h/scale))+3) for s in shape];z=_zoom(rng.standard_normal(n).astype(np.float32),[s/k for s,k in zip(shape,n)],order=3,grid_mode=True,mode='nearest');return amp*z[:shape[0],:shape[1],:shape[2]]
def cast(name,fn,lo,hi,h,mat,maxtris=0,smooth=180):
    """mesh of fn(x,y,z)<0; cached by the source text of fn"""
    key=hashlib.md5((inspect.getsource(fn)+inspect.getsource(poly2)+inspect.getsource(lump)+repr((lo,hi,h,maxtris))).encode()).hexdigest()[:10];os.makedirs('full/cache_running',exist_ok=True);f=f'full/cache_running/{name}_{key}.npz'
    if not os.path.exists(f):
        ax=[np.arange(a,b+h,h,dtype=np.float32) for a,b in zip(lo,hi)];P=np.meshgrid(*ax,indexing='ij',sparse=True);vol=np.array(np.broadcast_to(fn(*P,h),[len(a) for a in ax]),np.float32)
        for a in range(3):
            for e in(0,-1): vol[tuple(e if i==a else slice(None) for i in range(3))]=np.maximum(vol[tuple(e if i==a else slice(None) for i in range(3))],h*.5)
        v,t,_,_=marching_cubes(vol,0,spacing=(h,)*3);v=v+np.array(lo);q=v[t];vs=np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum()
        if vs<0: t=t[:,::-1]
        if maxtris and len(t)>maxtris:          # thinned once, then kept
            me=bpy.data.meshes.new(name);me.from_pydata(v.tolist(),[],t.tolist());me.update();q=link(bpy.data.objects.new(name,me),mat);m=q.modifiers.new('d','DECIMATE');m.ratio=maxtris/len(t);apply(q,m);me=q.data
            me.calc_loop_triangles();v=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',v);v=v.reshape(-1,3);t=np.empty(len(me.loop_triangles)*3,'i4');me.loop_triangles.foreach_get('vertices',t);t=t.reshape(-1,3);bpy.data.objects.remove(q,do_unlink=True)
        np.savez_compressed(f+f'.{os.getpid()}.npz',v=v.astype('f4'),t=t.astype('i4'));os.replace(f+f'.{os.getpid()}.npz',f)
    d=np.load(f);me=bpy.data.meshes.new(name);n=len(d['t']);me.vertices.add(len(d['v']));me.vertices.foreach_set('co',d['v'].ravel());me.loops.add(3*n);me.loops.foreach_set('vertex_index',d['t'].ravel());me.polygons.add(n);me.polygons.foreach_set('loop_start',np.arange(0,3*n,3,dtype='i4'));me.polygons.foreach_set('loop_total',np.full(n,3,'i4'));me.update();me.validate()
    o=link(bpy.data.objects.new(name,me),mat);sm(o,smooth);return o
def shell(name,loops,mat,smooth=32,closed=True,caps=False):
    """skin through a list of equally long closed loops"""
    bm=bmesh.new();R=[[bm.verts.new(p) for p in L] for L in loops];n=len(loops[0])
    for A,B in list(zip(R,R[1:]))+([(R[-1],R[0])] if closed else []):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    if caps: bm.faces.new(R[0]);bm.faces.new(R[-1])
    bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,smooth)
at=lambda x,r,a:Vector((x,r*math.cos(a),r*math.sin(a)))       # point on a wheel: angle from local +y towards +z
def lo(objs,r):
    for o in objs: o['lo']=r
    return objs
def hexnut(name,p,out,mat,af=.030,h=.016,dome=.008,washer=.0,rot=0,seg=20):
    """hexagon with chamfered corners and a domed or pointed top, standing on p"""
    p=Vector(p);a=Vector(out).normalized();u=a.orthogonal().normalized() if abs(a.x)<.9 else Vector((0,1,0));w=a.cross(u);R=af/math.sqrt(3);bm=bmesh.new();n=36 if af>.0225 else 24;L=[]
    def ring(z,f): L.append([bm.verts.new(p+a*z+(u*math.cos(t)+w*math.sin(t))*f(t-rot)) for t in(2*math.pi*k/n for k in range(n))])
    hx=lambda t:(af/2)/math.cos((t+math.pi/6)%(math.pi/3)-math.pi/6)
    if washer: ring(0,lambda t:washer);ring(.0022,lambda t:washer);ring(.003,lambda t:washer-.0012)
    ring(.0025 if washer else 0,hx);ring(h*.80,hx);ring(h*.93,lambda t:min(hx(t),af*.525));ring(h,lambda t:af*.46);b=af*.25
    ring(h+dome*.06,lambda t:b);ring(h+dome*.55,lambda t:b*.94);ring(h+dome*.85,lambda t:b*.68);ring(h+dome,lambda t:b*.25)
    for A,B in zip(L,L[1:]):
        for k in range(n): bm.faces.new((A[k],A[(k+1)%n],B[(k+1)%n],B[k]))
    bm.faces.new(L[0]);bm.faces.new(L[-1]);bmesh.ops.recalc_face_normals(bm,faces=bm.faces);return obj(name,bm,mat,28)
# ------------------------------------------------------------------ paint that belongs to these parts only
def paints(M):
    mats2.coat('toothiron','6b5445','857160',cast=.9,wear=1.1,primer='8a6c52',bare='8f887e',dust=.0,dirt=.7,dirtc='43372d',rough=(.6,.8),metal=.3,spot=.4,streak=0);M['toothiron']=m=bpy.data.materials['toothiron'];sr=srgb if 'srgb' in globals() else mats.srgb
    # teeth: rust and black grease in blotches, bright where the pins roll in the gullets (01/13)
    s,col,ro,me,out=mats.SOCK['toothiron'];b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];xyz=s.n('SeparateXYZ',i={0:co});R=s.m('SQRT',s.m('ADD',s.m('MULTIPLY',xyz.outputs[1],xyz.outputs[1]),s.m('MULTIPLY',xyz.outputs[2],xyz.outputs[2])));n1,n2,n3=s.noise(co,26,6,.68),s.noise(co,11,4,.6),s.noise(co,90,4,.7)
    g_=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',n1,.6),s.m('MULTIPLY',n2,.4)),.50,.40),s.mr(n3,.30,.55,.55,1));col=s.mix(s.m('MULTIPLY',g_,.72),col,sr('2f2720'));pl=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',n1,.55),s.m('MULTIPLY',n3,.45)),.53,.62),s.mr(R,.385,.405));col=s.mix(s.m('MULTIPLY',pl,.60),col,sr('a08f7c'))
    K=s.t.links.new;K(col,b.inputs['Base Color']);mats.SOCK['toothiron']=(s,col,ro,me,out)
    mats2.coat('pinsteel','766d63','7d7266',cast=.3,wear=1.2,primer='8a6c52',bare='a8a299',dust=.0,dirt=.6,dirtc='54463a',rough=(.45,.65),metal=.5,spot=.3,streak=0);M['pinsteel']=bpy.data.materials['pinsteel']
    mats2.coat('idlerpaint','63533a','4f4433',cast=.8,wear=1.0,primer='584434',bare='857d72',dust=.0,dirt=.95,dirtc='32281d',rough=(.6,.85),spot=.5,streak=0);M['idlerpaint']=bpy.data.materials['idlerpaint']      # ribs and webs under old mud
    mats2.coat('idlercap','85735a','665740',cast=.3,wear=1.2,primer='6a4f3c',bare='8d867b',dust=.0,dirt=.9,dirtc='3f3223',rough=(.50,.70),spot=.9,streak=0,grain=2.2);M['idlercap']=bpy.data.materials['idlercap']
    sr=srgb if 'srgb' in globals() else mats.srgb
    # wheels: plain sand paint, radial wipe marks, dried mud in the corners, paint rubbed off the lip
    mats.paint('wheelpaint',.05,steel=True,gloss=.10);s,col,ro,me,out=mats.SOCK['wheelpaint'];m=bpy.data.materials['wheelpaint'];b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    co=s.n('TexCoord').outputs['Object'];xyz=s.n('SeparateXYZ',i={0:co});y,z=xyz.outputs[1],xyz.outputs[2];R=s.m('SQRT',s.m('ADD',s.m('MULTIPLY',y,y),s.m('MULTIPLY',z,z)));A=s.m('ARCTAN2',z,y)
    pol=s.n('CombineXYZ',i={0:s.m('MULTIPLY',s.m('SINE',A),6),1:s.m('MULTIPLY',s.m('COSINE',A),6),2:s.m('MULTIPLY',R,2.2)}).outputs[0];wipe=s.noise(co,4.6,4,.55);fin=s.noise(co,60,5,.65);mid=s.noise(co,9,4,.6)
    x_=s.m('ABSOLUTE',xyz.outputs[0]);dish=s.m('MULTIPLY',s.mr(R,.16,.19),s.mr(R,.342,.336));col=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(wipe,.50,.72),dish),.10),col,sr('b7a27a'));col=s.mix(s.m('MULTIPLY',s.m('MULTIPLY',s.mr(wipe,.46,.30),dish),.09),col,sr('6b5b3c'))
    scr=[s.mr(s.noise(s.n('Mapping',vector_type='TEXTURE',i={0:co,'Rotation':(a,0,0),'Scale':(1/30,1/q,1/170)}).outputs[0],1,3,.62),t,t+.03) for a,q,t in((.5,9,.705),(1.75,13,.710),(2.6,7,.708))];scr=s.m('MULTIPLY',s.m('MAXIMUM',s.m('MAXIMUM',scr[0],scr[1]),scr[2]),s.m('MULTIPLY',s.mr(mid,.42,.60),dish))
    col=s.mix(s.m('MULTIPLY',scr,.24),col,sr('c4b187'))                          # fine scratches in all directions
    sm_=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(s.noise(co,17,4,.7),.60,.69),s.mr(R,.275,.330)),s.mr(R,.340,.332));col=s.mix(s.m('MULTIPLY',sm_,.32),col,sr('5d5a52'))      # rubber smears near the rim
    run=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(s.noise(co,24,4,.62),.50,.66),s.mr(R,.060,.074)),s.m('MULTIPLY',s.mr(s.m('ADD',R,s.m('MULTIPLY',mid,.06)),.158,.095),s.m('GREATER_THAN',x_,-1)));col=s.mix(s.m('MULTIPLY',run,.62),col,sr('4a3520'))      # grease and rust that crept out of the bore
    mud=s.m('MULTIPLY',s.m('MAXIMUM',s.m('MULTIPLY',s.mr(R,.146,.158),s.mr(R,.186,.166)),s.m('MULTIPLY',s.mr(R,.308,.330),s.mr(R,.345,.338))),s.mr(s.m('ADD',s.m('MULTIPLY',mid,.6),s.m('MULTIPLY',fin,.4)),.44,.62));col=s.mix(s.m('MULTIPLY',mud,.62),col,sr('8d7657'))
    rub=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(R,.3345,.3375),s.mr(R,.3425,.3410)),s.mr(s.m('ADD',s.m('MULTIPLY',wipe,.5),s.m('MULTIPLY',fin,.5)),.54,.62));col=s.mix(s.m('MULTIPLY',rub,.55),col,sr('9a958c'))
    well=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(R,.0700,.0665),s.mr(x_,.030,.075)),s.mr(mid,.30,.60,.72,1));deep=s.m('MAXIMUM',s.mr(R,.026,.021),s.mr(x_,.085,.135));bore=s.m('MULTIPLY',well,s.m('MULTIPLY',s.m('LESS_THAN',R,.069),s.m('LESS_THAN',x_,.165)));col=s.mix(s.m('MULTIPLY',bore,.80),col,s.mix(s.mr(fin,.35,.65),s.mix(deep,sr('2c2013'),sr('0f0b07')),s.mix(deep,sr('50391f'),sr('19120b'))))      # old grease and dirt down the hub
    mud=s.m('MAXIMUM',mud,bore)
    ro=s.m('ADD',ro,s.m('SUBTRACT',s.m('MULTIPLY',mud,.25),s.m('MULTIPLY',rub,.12)),clamp=True);me=s.m('MAXIMUM',me,s.m('MULTIPLY',rub,.35));K=s.t.links.new;K(col,b.inputs['Base Color']);K(ro,b.inputs['Roughness']);K(me,b.inputs['Metallic']);mats.SOCK['wheelpaint']=(s,col,ro,me,out);M['wheelpaint']=m
    # idler cap: worn paint, blotches of pale dust and dark grease (01/09, 01/10)
    s,col,ro,me,out=mats.SOCK['idlercap'];m=bpy.data.materials['idlercap'];b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];n1,n2,n3=s.noise(co,16,6,.68),s.noise(co,7,4,.6),s.noise(co,75,5,.7)
    pal=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',n1,.65),s.m('MULTIPLY',n3,.35)),.50,.60),s.mr(n2,.36,.62,.25,1));col=s.mix(s.m('MULTIPLY',pal,.55),col,sr('a79b88'));dk=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',n1,.55),s.m('MULTIPLY',n2,.45)),.47,.38),s.mr(n3,.30,.60,.5,1));col=s.mix(s.m('MULTIPLY',dk,.60),col,sr('463a2a'))
    ro=s.m('ADD',ro,s.m('MULTIPLY',pal,.12),clamp=True);K=s.t.links.new;K(col,b.inputs['Base Color']);K(ro,b.inputs['Roughness']);mats.SOCK['idlercap']=(s,col,ro,me,out)
    # tyres: blue-black walls with scuffs that run round, pale dusty tread
    mats2.coat('tyre','353636','424342',cast=.35,wear=.7,primer='6d675d',bare='7b766c',dust=.0,dirt=.35,dirtc='5d5243',rough=(.62,.82),streak=0)
    s,col,ro,me,out=mats.SOCK['tyre'];m=bpy.data.materials['tyre'];b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];xyz=s.n('SeparateXYZ',i={0:co});y,z=xyz.outputs[1],xyz.outputs[2];R=s.m('SQRT',s.m('ADD',s.m('MULTIPLY',y,y),s.m('MULTIPLY',z,z)));A=s.m('ARCTAN2',z,y)
    fin=s.noise(co,60,5,.65);mid=s.noise(co,10,4,.6);ringn=s.noise(s.n('CombineXYZ',i={0:s.m('MULTIPLY',s.m('SINE',A),2.2),1:s.m('MULTIPLY',s.m('COSINE',A),2.2),2:s.m('MULTIPLY',R,30)}).outputs[0],4.5,5,.75)
    tread=s.m('MULTIPLY',s.mr(s.m('ADD',R,s.m('MULTIPLY',s.m('SUBTRACT',mid,.5),.005)),.3930,.3962),s.mr(fin,.25,.60,.55,1));col=s.mix(s.m('MULTIPLY',tread,.72),col,s.mix(s.mr(mid,.35,.65),sr('847d70'),sr('6f6a62')))
    scuff=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(ringn,.52,.74),s.mr(mid,.42,.66)),s.m('SUBTRACT',1,tread));col=s.mix(s.m('MULTIPLY',scuff,.26),col,sr('7a7b79'));foot=s.m('MULTIPLY',s.mr(R,.3500,.3440),s.mr(mid,.40,.62));col=s.mix(s.m('MULTIPLY',foot,.55),col,sr('7d6a4c'))
    wall=s.m('SUBTRACT',1,tread);cuts=[s.mr(s.noise(s.n('Mapping',vector_type='TEXTURE',i={0:co,'Rotation':(a,0,0),'Scale':(1/60,1/q,1/190)}).outputs[0],1,3,.62),t,t+.022) for a,q,t in((.35,26,.690),(1.15,38,.695),(1.95,24,.695),(2.75,42,.690))]      # cuts and scuffs a few cm long, every direction
    cut=s.m('MAXIMUM',s.m('MAXIMUM',cuts[0],cuts[1]),s.m('MAXIMUM',cuts[2],cuts[3]));cut=s.m('MULTIPLY',s.m('MULTIPLY',cut,wall),s.mr(mid,.40,.58,.15,1));col=s.mix(s.m('MULTIPLY',cut,.42),col,sr('8f8e88'))
    spot=s.m('MULTIPLY',s.mr(s.noise(co,46,3,.6),.665,.70),wall);col=s.mix(s.m('MULTIPLY',spot,.55),col,sr('17171a'))                              # torn-out bits
    film=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(R,.372,.394),wall),s.mr(mid,.30,.62));col=s.mix(s.m('MULTIPLY',film,.34),col,sr('82796b'))                 # dust at the edge of the tread
    bu=[n for n in m.node_tree.nodes if n.type=='BUMP'][0];h0=bu.inputs['Height'].links[0].from_socket;s.t.links.new(s.m('ADD',h0,s.m('ADD',s.m('MULTIPLY',cut,-.0009),s.m('MULTIPLY',spot,-.0016))),bu.inputs['Height'])
    K=s.t.links.new;K(col,b.inputs['Base Color']);mats.SOCK['tyre']=(s,col,ro,me,out);M['tyre']=m
    # sprocket: the wheel's paint outside, brown dirt deep between the spokes
    mats.paint('sprocketpaint',.35,steel=True,gloss=.10);s,col,ro,me,out=mats.SOCK['sprocketpaint'];m=bpy.data.materials['sprocketpaint'];b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0];co=s.n('TexCoord').outputs['Object'];xyz=s.n('SeparateXYZ',i={0:co});R=s.m('SQRT',s.m('ADD',s.m('MULTIPLY',xyz.outputs[1],xyz.outputs[1]),s.m('MULTIPLY',xyz.outputs[2],xyz.outputs[2])));mid=s.noise(co,9,4,.6);fin=s.noise(co,60,5,.65)
    deep=s.m('MULTIPLY',s.mr(s.m('ADD',xyz.outputs[0],s.m('MULTIPLY',mid,.05)),.232,.185),s.m('MULTIPLY',s.mr(R,.165,.175),s.mr(fin,.25,.60,.70,1)));col=s.mix(s.m('MULTIPLY',deep,.86),col,s.mix(s.mr(mid,.38,.62),sr('4a3a29'),sr('63503a')))
    rimd=s.m('MULTIPLY',s.mr(R,.3700,.3790),s.mr(fin,.35,.60,.3,1));col=s.mix(s.m('MULTIPLY',rimd,.5),col,sr('7d6a50'));ro=s.m('ADD',ro,s.m('MULTIPLY',deep,.22),clamp=True);K=s.t.links.new;K(col,b.inputs['Base Color']);K(ro,b.inputs['Roughness']);mats.SOCK['sprocketpaint']=(s,col,ro,me,out);M['sprocketpaint']=m
    # track casting: polished ground pads, rust in their notches, pale dust in the pockets, rubbed running face
    mats2.coat('trackcast','665a4d','74675a',cast=.55,wear=1.35,primer='9a8a78',bare='aca69d',dust=.0,dirt=.95,dirtc='3a3029',rough=(.60,.8),metal=.2,spot=.35,streak=0,grain=.25)
    s,col,ro,me,out=mats.SOCK['trackcast'];m=bpy.data.materials['trackcast'];b=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    co=s.n('TexCoord').outputs['Object'];xyz=s.n('SeparateXYZ',i={0:co});x,y,z=xyz.outputs;H=s.m('SUBTRACT',.022,z);fin=s.noise(co,70,5,.65);mid=s.noise(co,14,4,.6);N_=s.n('SeparateXYZ',i={0:s.n('NewGeometry').outputs['Normal']}).outputs
    scr=s.noise(s.n('Mapping',i={0:co,'Rotation':(0,0,.25),'Scale':(30,420,60)}).outputs[0],1,4,.7)
    dustp=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(H,.004,.012),s.mr(H,.060,.020)),s.mr(mid,.35,.65,.35,1));col=s.mix(s.m('MULTIPLY',dustp,.12),col,sr('9c8b77'))
    big=s.noise(co,5.5,4,.6);u=s.m('SUBTRACT',.2625,x);un=s.m('ADD',u,s.m('ADD',s.m('MULTIPLY',s.m('SUBTRACT',fin,.5),.020),s.m('MULTIPLY',s.m('SUBTRACT',mid,.5),.018)));strip=lambda a,b,k:s.m('MULTIPLY',s.m('MULTIPLY',s.mr(un,a-.002,a+.004),s.mr(un,b+.002,b-.004)),k)
    nt=s.m('MAXIMUM',s.m('MAXIMUM',strip(.152,.198,.62),strip(.331,.377,.95)),strip(.484,.530,.75))      # the three notches keep their rust, each a different amount, with ragged ends
    blot=s.m('MULTIPLY',s.mr(s.m('ADD',s.m('MULTIPLY',mid,.55),s.m('MULTIPLY',fin,.45)),.47,.60),s.mr(H,-.10,.01,.30,1));col=s.mix(s.m('MULTIPLY',blot,.34),col,sr('4d4239'))
    pale=s.m('MULTIPLY',s.mr(H,.050,.075),s.mr(s.m('ADD',s.m('MULTIPLY',big,.45),s.m('ADD',s.m('MULTIPLY',mid,.33),s.m('MULTIPLY',fin,.22))),.44,.57));col=s.mix(s.m('MULTIPLY',pale,.46),col,sr('ad9a83'))                                        # dried mud on the sides of the bar
    rust=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(H,.080,.092),s.mr(mid,.30,.55,.45,1)),s.m('ADD',.22,s.m('MULTIPLY',nt,.62)));col=s.mix(s.m('MULTIPLY',rust,.68),col,s.mix(s.mr(fin,.35,.65),sr('87603f'),sr('b0855c')))
    hol=s.m('MULTIPLY',s.m('MULTIPLY',s.m('MAXIMUM',s.mr(H,.047,.032),s.m('MULTIPLY',s.mr(H,.074,.046),s.m('MULTIPLY',s.mr(y,.040,.046),s.mr(y,.106,.101)))),s.mr(H,.003,.009)),s.m('MULTIPLY',s.mr(u,.700,.670),s.mr(fin,.30,.62,1,.62)));col=s.mix(s.m('MULTIPLY',hol,.90),col,s.mix(s.mr(big,.40,.62),sr('2a221b'),sr('4c3024')))          # the pockets stay dark: old dirt in some, rust in others
    slot=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(s.m('ABSOLUTE',s.m('SUBTRACT',y,.017)),.0068,.0050),s.mr(u,.640,.650)),s.m('MULTIPLY',s.mr(H,.052,.056),s.mr(H,.091,.087)));col=s.mix(s.m('MULTIPLY',slot,.70),col,sr('3a2c20'))
    crest=s.m('MULTIPLY',s.mr(s.n('NewGeometry').outputs['Pointiness'],.508,.565),s.mr(fin,.30,.55,.35,1));col=s.mix(s.m('MULTIPLY',crest,.74),col,sr('bfb4a4'))                                   # rubbed ribs and corners
    pn=s.m('ADD',s.m('MULTIPLY',fin,.32),s.m('ADD',s.m('MULTIPLY',mid,.38),s.m('MULTIPLY',big,.30)));pad=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(H,.0915,.0970),s.m('SUBTRACT',1,s.m('MULTIPLY',nt,.85))),s.mr(pn,.445,.495));col=s.mix(s.m('MULTIPLY',pad,.85),col,s.mix(s.mr(scr,.32,.68),sr('989591'),sr('d6d3ce')))
    face=s.m('MULTIPLY',s.m('MULTIPLY',s.mr(s.m('ABSOLUTE',H),.0022,.0010),1),s.mr(mid,.30,.55,.25,1));col=s.mix(s.m('MULTIPLY',face,.6),col,sr('8f8a80'));hornw=s.m('MULTIPLY',s.mr(H,-.066,-.090),s.mr(fin,.42,.58));col=s.mix(s.m('MULTIPLY',hornw,.6),col,sr('8b857c'))
    ro=s.m('SUBTRACT',ro,s.m('ADD',s.m('MULTIPLY',pad,.32),s.m('ADD',s.m('MULTIPLY',crest,.12),s.m('MULTIPLY',face,.12))),clamp=True);me=s.m('MAXIMUM',me,s.m('MAXIMUM',s.m('MULTIPLY',pad,.75),s.m('MULTIPLY',face,.35)));K=s.t.links.new;K(col,b.inputs['Base Color']);K(ro,b.inputs['Roughness']);K(me,b.inputs['Metallic']);mats.SOCK['trackcast']=(s,col,ro,me,out);M['trackcast']=m
# ------------------------------------------------------------------ track link Kgs 63/725/130
# local x = inboard, y = towards the next link, z = into the loop; origin = this link's own pin. (u,v,h) in mm: u from the inner end, v = y, h below the running face
LUG_B=[(66,130),(212.5,308),(390,455.5),(553,641.5)];LUG_A=[(0,62),(133.5,209),(311.5,386.5),(459,549.5),(645,691)]
def link_sd(X,Y,Z,hh):
    u=262.5-X*1000;v=Y*1000;h=22-Z*1000;W=lambda a,b,r=0:rb((u,v,h),(a[0],a[1],a[2]),(b[0],b[1],b[2]),r)
    # floor plate with the ribs that leave the pockets open
    q=np.clip((76-v)/33,0,1);hc=47+33*(1-np.sqrt(1-np.minimum(q,.985)**2))                # crest of the ribs: sweeps up into the bar in an arc
    d=smax(np.maximum(np.maximum(41-u,u-642),np.maximum(24-v,v-105.5)),np.maximum((h-hc)*.78,-h),3);d=smin(d,W((62,24,0),(725,105.5,10.5),3),4)
    pk=[([(69,44),(127,44),(114,99),(80,99)],10),([(147,50),(196,50),(203,91),(139,91)],10),([(211,46),(309,46),(291,108),(228,108)],10),([(320,50),(371,50),(379,91),(312,91)],10),([(389,46),(454,46),(444,99),(400,99)],10),([(555,46),(624,46),(613,99),(566,99)],10)]
    for P,f in pk: P=[(a-(7 if b<60 else 0),b) for a,b in P];d=smax(d,-smax(poly2(u,v,P,7.5)-3.6-np.clip(h-f,0,40)*.085,f-h,5),1.8)
    d=smax(d,-W((30,20,15),(64,97,80),4),4)                                              # inner end: thin ledge only
    # outer web: edge flanges and the slanted rib
    d=smin(d,smax(np.maximum(poly2(u,h,[(636,0),(722,0),(722,14),(636,50)],4),96-v),v-105.5,3),4);d=smin(d,W((717,24,0),(725,105,15),3),4)
    d=smin(d,smax(poly2(u,v,[(669,30),(680,30),(700,100),(689,100)],1),np.maximum(-h,(h-np.clip(50-(u-665)*.75,14,50))*.8),4),4)
    # lugs that reach into the next link, square in plan, round about its pin
    for a,b in LUG_B: d=smin(d,smax(W((a,88,0),(b,153.5,52),3),poly2(v,h,[(60,0),(153.5,0),(153.5,52),(60,52)],17),2),3.5)
    # grouser bar: section times the rounded ground line
    e=np.sqrt(np.clip(1-np.clip((80-u)/80,0,1)**2,0,1))*43+57;e2=np.sqrt(np.clip(1-np.clip((u-617)/75,0,1)**2,0,1))*43+57;gl=np.minimum(e,e2)
    bar=smax(poly2(v,h,[(-15,8),(-15,50),(-3.5,100),(35.5,100),(43,48),(43,8)],4.5),(h-gl)*np.where((u<80)|(u>617),.72,1),3.5);bar=smax(bar,np.maximum(-u,u-691),4);d=smin(d,bar,3.5)
    # eyes on this link's own pin
    r=np.sqrt(v**2+(h-22)**2)
    for i,(a,b) in enumerate(LUG_A):
        c=smax(smax(np.maximum(r-23.2,-h),np.maximum(a-u,u-b),4),h-54,6);q=W((a,-6,2),(b,40,54),6);d=smin(d,smin(c,q,6),5)
    d=smin(d,smax(smax(r-30.5,np.maximum(-u,u-26-np.clip((-h)*-.6,-7,7)),4),-9.5-h,3),7)                 # big inner eye, 9 mm proud
    d=smin(d,smax(W((0,-22,-9),(26,42,60),6),np.sqrt((v-10)**2+(h-26)**2)-38,6),6)
    d=smin(d,smax(smax(r-31,np.abs(u-503.5)-(15+np.clip(h+9,0,60)*.9),5),-h-9,3),6)                       # saddle over the hook eye
    # room for the lugs of the previous link and its tooth
    for a,b in LUG_B: d=smax(d,-W((a-3.2,-60,-20),(b+3.2,26.5,55.5),5),3)
    d=smax(d,-W((694.5,-60,-20),(760,24,120),3),3)
    # sprocket window and the U-shaped bridge
    d=smax(d,-W((479,27,-30),(526,140,64),6),4)
    U=smax(smax(poly2(u,h,[(459,0),(549.5,0),(549.5,87),(459,87)],30),-poly2(u,h,[(479.5,-40),(525.5,-40),(525.5,62),(479.5,62)],14),5),np.abs(v-75)-16.5,8);d=smin(d,np.maximum(U,3-h),4)
    # notches in the ground face, slot in the outer foot, recess of the inner pin end
    for a,b in((152,198),(331,377),(484,530)): d=smax(d,-np.maximum(poly2(u,h,[(a,102),(a+6,95),(b-6,95),(b,102),(b,130),(a,130)],0),np.maximum(-40-v,v-70)),2.5)
    us=617+75*np.sqrt(np.clip(1-(np.clip(h-57,0,43)/43)**2,0,1));d=smax(d,-smax(np.sqrt(np.maximum(np.abs(h-71.5)-12.5,0)**2+(v-17)**2)-6.6,(us-15-u)*.8,3),3)   # runs down the outer foot, closed at both ends
    d=smax(d,-np.maximum(r-19,u-5),2)
    # guide horns
    for u0,sd in((147,1),(373.5,2)):
        t=np.interp(h,[-101,-94,-80,0],[4.5,6.6,7.8,12.8]);k=np.clip(-h,0,100);w0=-11+k*.185;w1=99-k*.165
        side=(np.abs(u-u0-k*.02)-t)*.99;pr=smax(np.maximum(w0-v,v-w1)*.95,-100-h,36);ho=smax(side,pr,4.5);ho=np.maximum(ho,h-12);d=smin(d,ho,9)
        d=np.maximum(d,-np.maximum(np.sqrt(np.maximum(np.abs(v-46)-8,0)**2+np.maximum(np.abs(h+20.5)-1,0)**2)-10.5,np.abs(u-u0)-22))
    # the casting is never clean
    flat=np.clip(np.abs(h-99)/2,.25,1)*(1-.62*np.clip((v-40)/4,0,1)*np.clip((108-v)/3,0,1)*np.clip((h-12)/8,0,1));      # thin ribs keep clean edges
    d=d+(lump(d.shape,hh,.075,1,.50)+lump(d.shape,hh,.020,2,.38)+lump(d.shape,hh,.0075,3,.24))*flat
    d=d+(np.clip(lump(d.shape,hh,.0055,4,1.)-.95,0,1.5)*.8)*flat;ch=lump(d.shape,hh,.011,7,1.);d=d+np.clip(ch-1.1,0,2)*1.1*np.clip((np.abs(v-16)-14)/3,0,1)*np.clip((h-93)/4,0,1)  # chipped pad edges
    return d/1000
def track_link(M):
    T=M['trackcast'];b=cast('link',link_sd,(-.468,-.040,-.084),(.268,.160,.128),.0016,T,125000);n=ntris([b]);b['lo']=1290/n;out=[b];r=M['pinsteel']
    pin=lathe('pin',[(-.4470,0),(-.4470,.0131),(-.4462,.0139),(-.4432,.0166),(-.4400,.0171),(-.4350,.0171),(-.4345,.0140),(-.262,.0140),(0,.0140),(.2640,.0140),(.2665,.0122),(.2665,0)],O_,X_,r,28,28);out.append(pin)
    out.append(lathe('pinring',[(-.4365,.0140),(-.4365,.0182),(-.4355,.0192),(-.4300,.0192),(-.4300,.0140)],O_,X_,r,28,28,True))       # collar that keeps the outer end
    out.append(lathe('pinlock',[(.2565,.0142),(.2625,.0148),(.2650,.0165),(.2650,.0182),(.2630,.0195),(.2560,.0195)],O_,X_,r,28,40,True))    # retaining ring in the inner eye
    for o in out[1:]: o['lo']=70/ntris([o])
    return out
# ------------------------------------------------------------------ road wheels
NA=320
def nick(o,axis_r,seed,amp=.0016,smear=.0009):
    """worn rubber: shoulders with torn-out bits, tread slightly wavy"""
    rng=np.random.default_rng(seed);cuts=[(rng.uniform(0,2*math.pi),rng.choice([-1,1]),rng.uniform(.006,.022),rng.uniform(.0015,.0052)) for _ in range(46)];xs=[v.co.x for v in o.data.vertices];x0=(min(xs)+max(xs))/2;hw=(max(xs)-min(xs))/2
    for v in o.data.vertices:
        r=math.hypot(v.co.y,v.co.z);a=math.atan2(v.co.z,v.co.y);k=max(0,(r-.36)/.04);p=Vector((v.co.x*26,v.co.y*26+seed,v.co.z*26));d=noise.noise(p)*amp*k+noise.noise(p*.17)*smear*k
        if r>.383:
            for c,sd,w,dp in cuts:
                q=abs((a-c+math.pi)%(2*math.pi)-math.pi)*r/w
                if q<1 and (v.co.x-x0)*sd>hw*.42: d-=dp*(1-q*q)*(.6+.8*noise.noise(p*5))
        s=(r+d)/r;v.co.y*=s;v.co.z*=s
    o.data.update();return o
def tyre(name,M,x,seed,side=1):
    """solid tyre around the plane x: 95 wide in the clamp, 70 on the tread, sloping walls"""
    pr=[(-.0470,.3400),(-.0480,.3435),(-.0478,.3480),(-.0462,.3560),(-.0425,.3700),(-.0385,.3840),(-.0362,.3910),(-.0340,.3950),(-.0305,.3982),(-.0255,.3997),(-.0130,.4000),(0,.4001),(.0130,.4000),(.0255,.3997),(.0305,.3982),(.0340,.3950),(.0362,.3910),(.0385,.3840),(.0425,.3700),(.0462,.3560),(.0478,.3480),(.0480,.3435),(.0470,.3400),(.0,.3300)]
    return nick(lathe(name,pr,Vector((x,0,0)),X_,M['tyre'],NA,40,True),0,seed)
def lettering(M,x,seed):
    """CONTINENTAL, raised on the outer wall, reads clockwise with the feet towards the hub"""
    out=[];t='CONTINENTAL';R=.3725
    for i,c in enumerate(t):
        a=math.radians(178)-i*.0152/R;u=Vector((0,math.cos(a),math.sin(a)));no=(X_*.93+u*.30).normalized();up=(u-no*u.dot(no)).normalized();F_=frame(at(x+.0424,R,a)-no*.0002,no,up);o=text('letters',c,F_,.0165,M['tyre'],.0020);out.append(o)
    a=math.radians(20)
    for i,c in enumerate('800/95-D'):
        b=a-i*.0150/R;u=Vector((0,math.cos(b),math.sin(b)));no=(X_*.93+u*.30).normalized();up=(u-no*u.dot(no)).normalized();out.append(text('letters',c,frame(at(x+.0424,R,b)-no*.0002,no,up),.014,M['tyre'],.0018))
    return lo(out,0)
def dishface(name,M,xl,hub,seed,s=1):
    """pilot's dish: lip plane xl, cone 57 mm deep, weld ring, hub plate, six bolts with their lock tabs. hub: 'open' socket or 'shut' (greasing cone). s=-1 dishes towards -x"""
    P=M['wheelpaint'];ax=X_*-s;c=Vector((xl,0,0));out=[]
    prof=[(.0000,.3415),(-.0014,.3405),(-.0020,.3390),(-.0020,.3345),(-.0006,.3328),(.0040,.3315),(.0085,.3296),(.012,.3268),(.022,.3000),(.031,.2690),(.040,.2350),(.0515,.1900),(.0570,.1665),(.0580,.1620),(.0590,.1580),(.0600,.1565),(.0605,.1555),(.0605,.1395),(.0590,.1385),(.0550,.1375),(.0538,.1360),(.0538,.0878),(.0585,.0868),(.0585,.0850),(.0500,.0845),(.0485,.0835),(.0482,.0815),(.0482,.0770),(.0492,.0752)]
    prof+=[(.0520,.0725),(.080,.0688),(.120,.0600),(.2000,.0530),(.2035,.0500),(.2035,.0300),(.1990,.0285),(.1990,.0)] if hub=='open' else [(.0520,.0745),(.0800,.0700),(.0815,.0690),(.0815,.0500),(.0830,.0485),(.0905,.0440),(.0925,.0400),(.0925,.0245),(.0940,.0225),(.1200,.0215),(.1200,.0)]
    prof+=[(.2090,0),(.2090,.0580),(.1400,.0590),(.1390,.095),] if hub=='open' else [(.1260,0),(.1260,.095)];prof+=[(.0765,.105),(.0765,.3380),(.0700,.3415)]
    o=lathe(name+'disc',prof,c,ax,P,NA,24)
    for v in o.data.vertices:                      # turned by hand a thousand times: rim dinged, dish a little uneven
        r=math.hypot(v.co.y,v.co.z);k=max(0,(r-.17)/.17)
        if k>0: v.co.x+=noise.noise(Vector((v.co.y*7,v.co.z*7,seed)))*.0010*k-(max(0,noise.noise(Vector((v.co.y*30,v.co.z*30,seed+5)))-.34)*.012*(r>.330))*s
    o.data.update();out.append(o)
    out.append(weld('hubring',[at(xl-s*.0600,.1690,2*math.pi*k/90) for k in range(90)],.0075,P,seed,True,.0016,True))
    for k in range(6):
        a=math.radians(60*k);p=at(xl-s*.0538,.1105,a);out.append(hexnut(name+'nut',p+X_*s*.0024,X_*s,P,.0305,.0165,.0075,0,a+math.pi/6*(k%2)+.1*math.sin(5*k+seed)))
    for k in range(3):                             # one flat lock tab holds two bolts, corners bent up against the hexagons
        L=[]
        for t in np.linspace(math.radians(120*k-11),math.radians(120*k+71),24): L.append(t)
        pts=[(.1275 if min(abs(t-L[0]),abs(t-L[-1]))>.05 else .121,t) for t in L]+[(.0955 if min(abs(t-L[0]),abs(t-L[-1]))>.05 else .101,t) for t in L[::-1]];out.append(shell(name+'tab',[[at(xl-s*.0545,r,t) for r,t in pts],[at(xl-s*.0514,r,t) for r,t in pts]],P,30,False,True))
        for e,t in((0,math.radians(120*k-9.4)),(1,math.radians(120*k+69.4))): u=at(0,1,t);w=X_.cross(u);Mx=Matrix((w,u,X_)).transposed().to_4x4();Mx.translation=at(xl-s*.0480,.1105,t);out.append(boxo(name+'lug',Mx@Matrix.Rotation(.12*(1 if e else -1),4,'Y'),(.0026,.021,.0085),P,.0008,1))
    if hub=='shut': out+=[lathe(name+'nipple',[(0,0),(0,.0052),(.007,.0050),(.0085,.0030),(.0115,.0046),(.0150,.0038),(.0165,0)],Vector((xl-s*.1195,0,0)),X_*s,M['toolsteel'],16,40)]
    return out
def clamp(name,M,x,s,seed,n=12):
    """flat side: clamp flange that holds the tyre, ring of bolts on radius 0.300, hub flange. x = plane of the flat disc, s = direction it faces"""
    P=M['wheelpaint'];out=[lathe(name+'flange',[(-.010,.3440),(.006,.3440),(.0150,.3400),(.0205,.3330),(.0215,.3270),(.0205,.3220),(.0165,.3190),(.0110,.3160),(.0095,.3120),(.0095,.2800),(.0080,.2780),(-.004,.2780),(-.010,.30)],Vector((x,0,0)),X_*s,P,160,32,True)]
    for k in range(n):
        a=2*math.pi*(k+.25)/n;out.append(hexnut(name+'cb',at(x+s*.0090,.3000,a),X_*s,P,.0220,.0105,.0035,.0145,a+k))
        a+=math.radians(15);out.append(lathe(name+'cr',[(0,0),(0,.0068),(.0022,.0062),(.0034,.0040),(.0038,0)],at(x+s*.0093,.3000,a),X_*s,P,14,60))
    return out
def tubeflange(name,M,prof,x,seg=72): return lathe(name,prof,Vector((x,0,0)),X_,M['wheelpaint'],seg,32,True)
def wheel_single(name,M,hub,seed,letters=False):
    """rows 1, 2, 3: x=0 is the tyre centre plane, lip 47 mm outside it"""
    out=[tyre(name+'tyre',M,0,seed)]+dishface(name,M,.047,hub,seed)+clamp(name+'b',M,-.0315,-1,seed)
    if letters: out+=lettering(M,0,seed)
    return out
def wheel_1(M):
    o=wheel_single('w1',M,'open',1,True);k=ROW[0]                     # outer hub: tube 150 with a flange, two sides cut flat
    o.append(tubeflange('w1tube',M,[(1.703-k,.113),(1.686-k,.113),(1.684-k,.111),(1.684-k,.080),(1.676-k,.0755),(1.450-k,.0755),(1.440-k,.084),(1.4385-k,.111),(1.4185-k,.111),(1.4185-k,.060),(1.703-k,.060)],0))
    for i in range(6): a=math.radians(60*i+30);o.append(hexnut('w1n',at(1.684-k,.095,a),-X_,M['wheelpaint'],.024,.012,.006,.0))
    return o
def wheel_2(M):
    o=wheel_single('w2',M,'shut',2,True);k=ROW[1];o.append(tubeflange('w2tube',M,[(1.590-k,.129),(1.572-k,.129),(1.570-k,.127),(1.568-k,.112),(1.500-k,.110),(1.486-k,.1085),(1.486-k,.08),(1.590-k,.08)],0));return o
def wheel_3(M):
    o=wheel_single('w3',M,'shut',3,True);k=ROW[2];o.append(tubeflange('w3tube',M,[(1.460-k,.129),(1.442-k,.129),(1.440-k,.127),(1.437-k,.108),(1.180-k,.105),(1.168-k,.125),(1.1665-k,.129),(1.1665-k,.08),(1.460-k,.08)],0));return o
def wheel_4(M):
    P=M['wheelpaint'];k=WX['wheel_4'];o=[tyre('w4t1',M,ROW[3]-k,4),tyre('w4t2',M,ROW[4]-k,5)]
    fo,fi=1.391-k,1.231-k                                            # flat faces of the welded drum
    o.append(lathe('w4drum',[(fi,.100),(fi,.3380),(fi+.004,.3420),(fi+.056,.3420),(fi+.064,.3465),(fo-.064,.3465),(fo-.056,.3420),(fo-.004,.3420),(fo,.3380),(fo,.100)],O_,X_,P,200,32,True))
    o+=clamp('w4a',M,fo,1,4,16)+clamp('w4b',M,fi,-1,5,16)
    o.append(lathe('w4rim',[(fo-.052,.341),(fo-.054,.352),(-.004,.352),(.004,.352),(fi+.054,.352),(fi+.052,.341)],O_,X_,P,120,32,True))
    o.append(tubeflange('w4hub',M,[(fi+.004,.128),(1.224-k,.128),(1.2175-k,.114),(1.2165-k,.096),(1.110-k,.0935),(1.100-k,.098),(1.0900-k,.098),(1.0885-k,.095),(1.0885-k,.05),(1.4165-k,.05),(1.4165-k,.126),(1.4145-k,.128),(1.3985-k,.128),(fo-.004,.112)],0))
    for i in range(6): a=math.radians(60*i);o.append(hexnut('w4n',at(1.3985-k-.0005,.112,a),-X_,P,.024,.0065,.0))
    for i in range(8): a=math.radians(45*i);o.append(hexnut('w4m',at(1.2245-k,.116,a),-X_,P,.018,.010,.003))
    o.append(weld('w4s',[at(fo+.0005,.128,2*math.pi*i/80) for i in range(80)],.007,P,3,True,None,True));return o
def wheel_5(M):
    """innermost wheel: the dish looks at the hull"""
    P=M['wheelpaint'];o=[tyre('w5tyre',M,0,6)]+dishface('w5',M,-.047,'shut',6,-1)+clamp('w5b',M,.0315,1,6);return o
# ------------------------------------------------------------------ drive sprocket (x = 0 is the track centre plane)
XR=S.SPROCKET_RING_X[0]-TX                                           # +-0.243
def toothloop(x,inset,seed):
    """gaps at 0, 18, 36 ... degrees, teeth between them: blunt trapezoids with round feet, each worn a little differently"""
    P=[];n=S.SPROCKET_TEETH;rng=np.random.default_rng(seed);j=[(rng.uniform(-.0012,.0012),rng.uniform(-.0022,.0010),rng.uniform(-.0012,.0012)) for _ in range(n)]
    for t in range(n):
        for i in range(30):
            w=(i/30-.5)*2*math.pi/n;s=w*.412-j[t][0];a0=max(0,abs(s)-j[t][2]*(1 if s>0 else -1));r=float(np.interp(a0,[0,.0120,.0175,.0215,.0242,.0270,.0298,.0338,.0390,.0460,.0700],[.4275,.4273,.4260,.4228,.4175,.4040,.3960,.3910,.3882,.3868,.3862]))
            if r>.405: r+=j[t][1]
            P.append(at(x,r-inset,2*math.pi*(t+.5)/n+w))
    return P
def ringrow(name,M,x,s,mat,r=S.SPROCKET_RING_BOLTS[1]):
    o=[]
    for k in range(20):
        a=2*math.pi*(k+.5)/20;o.append(hexnut(name,at(x,r,a),X_*s,mat,.0290,.0125,.0,.0185,a+.35*math.sin(9*k)));o.append(lathe(name+'e',[(.010,0),(.010,.0098),(.0185,.0095),(.0200,.0083),(.0205,0)],at(x,r,a),X_*s,mat,18,40))
    return o
def toothring(name,M,xc,s,seed):
    """toothed ring; s = side the nuts sit on"""
    t=.0145;L=[]
    def circ(r,x): return [at(x,r,math.atan2(p.z,p.y)) for p in base]
    rag=lambda x:[at(x,.3790+.0022*noise.noise(p*55+Vector((x*90+seed,0,0))),math.atan2(p.z,p.y)) for p in base]      # paint ends here, a little ragged
    base=toothloop(0,0,seed);L=[circ(.337,-t),circ(.360,-t),rag(-t),toothloop(-t,.0045,seed),toothloop(-t+.0012,.0016,seed),toothloop(-t+.0045,0,seed),toothloop(t-.0045,0,seed),toothloop(t-.0012,.0016,seed),toothloop(t,.0045,seed),rag(t),circ(.360,t),circ(.3380,t),circ(.337,t-.0010)]
    o=shell(name,[[p+X_*xc for p in l] for l in L],M['sprocketpaint'],36);o.data.materials.append(M['toothiron'])
    for f in o.data.polygons:
        c=f.center;r=math.hypot(c.y,c.z)
        if r>.3795 or (abs(c.x-xc)<t-.003 and r>.37): f.material_index=1
    for v in o.data.vertices: v.co.x+=noise.noise(v.co*30)*.0006
    return [o]
def spider_sd(X,Y,Z,hh):
    """outer disc of the sprocket: ten spokes that spread inboard into deep webs"""
    r=np.sqrt(Y*Y+Z*Z)+1e-6;a=np.arctan2(Z,Y);f=np.interp(r,[0,.150,.172,.205,.290,.302,.322,.332],[.186,.186,.188,.206,.2495,.2530,.2548,.2562]).astype(np.float32);dp=np.clip(f-X,0,.2)
    p=2*np.pi/10;b=(a+p/2)%p-p/2                                    # angle to the nearest spoke (spokes at 0, 36 ... degrees)
    back=np.interp(r,[0,.150,.19,.30,.320,.40],[.085,.085,.095,.180,.198,.198]).astype(np.float32);d=smax(np.maximum((X-f)*.92,back-X),r-.3392,.0012)
    d=smin(d,smax(np.maximum(np.maximum(X-.2285,.2020-X),.3240-r),r-.3795,.003),.004)     # seat of the toothed ring
    w=.0130+dp*(.12+np.clip((.292-r)/.12,0,1)*.13);o=smax(smax(w-r*np.sin(np.abs(b)),(.1735+dp*.27)-r,.021),r-(.2985-dp*.06),.027)
    d=smax(d,-o,.007);d=smin(d,smax(np.maximum(X-.1880,.080-X),r-.1690,.006),.010)
    d=smax(d,-np.maximum(np.sqrt((r-.1625)**2+(X-.1890)**2)-.0045,0*X-1),.002)                            # dark groove round the cap
    return d+lump(d.shape,hh,.07,11,.0006)+lump(d.shape,hh,.018,12,.00028)
def sprocket(M):
    P=M['sprocketpaint'];o=[cast('spider',spider_sd,(.072,-.392,-.392),(.262,.392,.392),.0029,P,95000)]
    o+=toothring('ring_o',M,XR,1,1)+ringrow('rn_o',M,XR+.0143,1,P)
    # bell between the discs, inner toothed ring with its own nuts
    o.append(lathe('bell',[(.095,.100),(.095,.166),(.090,.1705),(.080,.176),(.060,.187),(.015,.208),(-.040,.238),(-.095,.272),(-.150,.304),(-.186,.322),(-.196,.3265),(-.2005,.3330),(-.2015,.3780),(-.2030,.3795),(-.2280,.3795),(-.2280,.3375),(-.2540,.3365),(-.2540,.2600),(-.2440,.2500),(-.200,.235),(-.200,.100)],O_,X_,P,200,34,True))
    o+=toothring('ring_i',M,-XR,-1,2)+ringrow('rn_i',M,-.2015,1,P)
    # cap: turned dome with five bolts in round recesses, one in the middle, one filler plug
    prof=[(.172,0),(.172,.1590),(.1880,.1590),(.1895,.1583),(.2085,.1482),(.2125,.1455),(.2140,.1430),(.2150,.1380),(.2190,.1200),(.2235,.0950),(.2270,.0650),(.2288,.0300),(.2292,0)];Q=[]
    for (a,ra),(b,rb_) in zip(prof,prof[1:]):
        n=max(1,int(abs(rb_-ra)/.0040)) if a>.2135 else 1
        for i in range(n): t=i/n;Q.append((a+(b-a)*t+(.00022*math.sin(i*2.4+a*900) if a>.2135 and i else 0),ra+(rb_-ra)*t))
    Q.append(prof[-1]);c=lathe('cap',Q,O_,X_,P,160,30);B=[math.radians(72*k) for k in range(5)];xb=.2060
    cb=[(at(0,.115,a),.0375,xb) for a in B]+[(at(0,.077,math.pi),.0150,.2150)]
    for p,r,x in cb: boolean(c,lathe('c',[(x,0),(x,r),(.27,r+.0005),(.27,0)],p,X_,None,48))
    bevel(c,.0014,2,40);sm(c,30);o.append(c)
    def big(p,x,rot,dn=.0085):
        R=.0545/2;q=[];h=hexnut('hb',p+X_*(x-dn),X_,P,.0540,.0215,.0,0,rot);cone=lathe('hbc',[(.0195,0),(.0195,.0252),(.0208,.0243),(.0222,.0200),(.0233,.0140),(.0240,.0080),(.0243,.0030),(.0244,0)],p+X_*(x-dn),X_,P,36,50)
        for t in(rot+3.6,): u=at(0,1,t);Mx=Matrix((X_.cross(u),u,X_)).transposed().to_4x4();Mx.translation=p+X_*(x+.0075)+u*(.0295);q.append(boxo('tabl',Mx@Matrix.Rotation(-.15,4,'X'),(.017,.0024,.011),P,.001,1))
        return [h,cone,lathe('hbw',[(-.001,0),(-.001,.0345),(.0022,.0345),(.0028,.0335),(.0028,0)],p+X_*x,X_,P,40)]+q
    for k,a in enumerate(B): o+=big(at(0,.115,a),xb,a+.4*math.sin(7*k+1))
    o+=big(O_.copy(),.2285,.25,.0140);o+=[lathe('plugw',[(0,0),(0,.0125),(.0030,.0118),(.0035,.0085),(.0030,.0080),(.0030,0)],at(.2155,.077,math.pi),X_,M['exhaust'],28),lathe('plug',[(.0025,0),(.0025,.0062),(.0085,.0060),(.0098,.0048),(.0100,0)],at(.2155,.077,math.pi),X_,M['bare'],20)]
    return o
# ------------------------------------------------------------------ idler
def idler_sd(X,Y,Z,hh):
    r=np.sqrt(Y*Y+Z*Z)+1e-6;a=np.arctan2(Z,Y);p=2*np.pi/10;b=(a+p/2)%p-p/2;arc=np.abs(r*np.sin(b))
    rim=smax(np.maximum(r-.3530,.3160-r),np.abs(X+.001)-.0890,.006);rim=smin(rim,smax(np.abs(r-.3300)-.0215,np.abs(X-.079)-.0100,.005),.006)
    web_x=np.interp(r,[0,.10,.14,.30,.32],[.110,.110,.100,.022,.015]).astype(np.float32);web=smax(np.abs(X-web_x)*.90-.0085,r-.3300,.004)
    slot=smax(smax(np.abs(r-.3055)-.0085,.0190-arc,.008),0*X-1,.001);web=smax(web,-slot,.003);d=smin(rim,web,.012)
    top=np.interp(r,[0,.12,.15,.300,.326],[.150,.150,.148,.080,.078]).astype(np.float32);bot=np.interp(r,[0,.12,.300,.326],[-.120,-.115,-.075,-.080]).astype(np.float32)
    w=np.where(X>web_x,.0068+np.clip(.30-r,0,.2)*.02,.0085+np.clip(.30-r,0,.2)*.07);rib=smax(smax(arc-w,np.maximum(X-top,bot-X),.005),r-.330,.004);d=smin(d,rib,.010)
    hub=smax(np.maximum(r-np.interp(X,[-.16,.05,.15,.176],[.118,.138,.1475,.1520]).astype(np.float32),np.maximum(X-.1765,-.150-X)),.02-r,.008);d=smin(d,hub,.014)
    return d+lump(d.shape,hh,.08,21,.0009)+lump(d.shape,hh,.018,22,.00035)
def idler(M):
    P=M['idlerpaint'];T=M['toothiron'];o=[cast('idlercast',idler_sd,(-.160,-.362,-.362),(.182,.362,.362),.0034,P,85000)];xc=S.IDLER_CAP_BOLTS[2]-TX
    tr=o[0];tr.data.materials.append(T)                                # tread and lip are bare, worn by the links
    for f in tr.data.polygons:
        c=f.center;r=math.hypot(c.y,c.z)
        if r>.3470+.006*noise.noise(c*45): f.material_index=1
    o.append(lathe('icap',[(.170,0),(.170,.1555),(.1745,.1580),(xc-.0030,.1580),(xc,.1552),(xc+.0003,.1240),(xc+.0014,.1212),(xc+.0050,.1160),(xc+.0170,.0850),(xc+.0290,.0530),(xc+.0385,.0270),(xc+.0428,.0130),(xc+.0444,.0050),(xc+.0447,0)],O_,X_,M['idlercap'],128,24))
    for k in range(6): a=2*math.pi*k/6;o.append(hexnut('ib',at(xc-.0005,.1417,a),X_,M['idlercap'],.0190,.0110,.0025,.0135,a+k))
    o.append(lathe('ihub',[(-.145,.040),(-.145,.120),(-.1900,.1160),(-.1960,.1130),(-.1975,.1090),(-.1975,.0780),(-.1960,.0760),(-.1900,.0750),(-.1900,.040)],O_,X_,P,96,30,True))
    for k in range(8): a=2*math.pi*k/8+.2;o.append(lathe('ir',[(0,0),(0,.0105),(.0045,.0098),(.0082,.0062),(.0092,0)],at(-.1973,.0940,a),-X_,P,18,60))
    return o
# ------------------------------------------------------------------ swing arm: origin on the torsion bar axis at the hull face, wheel end ahead (+F = -y) and 102 mm down
AW=(-S.ARM_REACH,-S.ARM_DROP)
def arm_sd(X,Y,Z,hh):
    wy,wz=-.370,-.102;L=.3838;ux,uz=wy/L,wz/L;t=np.clip((Y*ux+Z*uz)/L,0,1);pu=Y*ux+Z*uz;pv=-Y*uz+Z*ux;r0=np.sqrt(Y*Y+Z*Z);r1=np.sqrt((Y-wy)**2+(Z-wz)**2)
    d=smax(r0-np.interp(X,[.004,.030,.10],[.098,.086,.074]).astype(np.float32),np.maximum(X-.090,.004-X),.012)
    d=smin(d,smax(r1-np.interp(X,[.02,.06,.118],[.066,.072,.078]).astype(np.float32),np.maximum(X-.1180,.034-X),.012),.020)
    hw=.050-.010*np.sin(np.pi*t)-.004*t;xc=.050+.022*t;q0=np.abs(pv+.006*np.sin(np.pi*t))-(hw-.018);q1=np.abs(X-xc)-(.036-.018);bar=np.sqrt(np.maximum(q0,0)**2+np.maximum(q1,0)**2)+np.minimum(np.maximum(q0,q1),0)-.018
    bar=np.maximum(bar,np.maximum(-pu,pu-L));d=smin(d,bar,.030)
    return d+lump(d.shape,hh,.06,31,.0007)+lump(d.shape,hh,.015,32,.0004)
def arm(M,seed):
    P=M['cast'];y,z=AW;o=[cast('armcast',arm_sd,(-.004,-.460,-.200),(.130,.110,.110),.0036,P,26000)]
    o.append(lathe('armsleeve',[(-.004,.106),(.0100,.106),(.0140,.1025),(.0150,.099),(.0150,.040),(-.004,.040)],O_,X_,P,72,32,True))
    o.append(lathe('armcap',[(.080,0),(.080,.0520),(.0945,.0520),(.0975,.0490),(.0985,.0440),(.0985,.0180),(.0955,.0160),(.0955,0)],O_,X_,P,48,32))
    for k in range(6): o.append(hexnut('armb',at(.0980,.0345,2*math.pi*k/6+.3+seed),X_,P,.0130,.0070,.0015))
    o.append(lathe('axle',[(.090,0),(.090,.0480),(.128,.0480),(.128,.0425),(.240,.0425),(.242,.0400),(.242,0)],Vector((0,y,z)),X_,M['steel'],48,32))
    o.append(hexnut('oil',Vector((.050,.0,.0865)),(0,0,1),P,.0170,.0080,.002,.0120));return o
# ------------------------------------------------------------------ what stands still
HS=.960
def thin(o,k):
    """fewer triangles in a long weld"""
    m=o.modifiers.new('d','DECIMATE');m.ratio=k;apply(o,m);sm(o,40);return o
def static_side(M,bars,other,lead):
    """left-hand x; bars = own arm pivots, other = far ends of the opposite arms' bars, lead = +1 when the wheel is ahead of the pivot"""
    P=M['cast'];R=M['rolled'];o=[];sf,sz=S.SPROCKET_F,S.SPROCKET_Z;hf,hz=S.FINAL_SHAFT_F,S.FINAL_SHAFT_Z
    # final drive drum: circle about the sprocket axis, tangents to the circle about the shaft
    def outline(R0,R1,n=96):
        dF,dz=hf-sf,hz-sz;D=math.hypot(dF,dz);th=math.atan2(dz,dF);be=math.acos((R0-R1)/D) if abs(R0-R1)<D else 0;a0=th+be;a1=th-be+2*math.pi;p=[(sf+R0*math.cos(t),sz+R0*math.sin(t)) for t in np.linspace(a0,a1,n)];k=n//4
        return p+[(hf+R1*math.cos(t),hz+R1*math.sin(t)) for t in np.linspace(th-be,th+be,k)]
    R0,R1=.384,.180;xo=1.0395;L=[]
    for x,e in((HS-.004,-.0),(xo-.0130,0),(xo-.0090,.0010),(xo-.0050,.0034),(xo-.0016,.0072),(xo,.0120)): L.append([V(x,f,z) for f,z in outline(R0-e,R1-e)])
    d=shell('drum',L,P,40,False,True);o.append(d)
    big=[math.degrees(math.atan2(hz-sz,hf-sf))];th=big[0];an=[th+38.5+0]+[th+38.5+22.5*k for k in range(1,13)]+[th-38.5]
    for a in an: a=math.radians(a);o.append(hexnut('fdb',V(xo-.0005,sf+.338*math.cos(a),sz+.338*math.sin(a)),(1,0,0),P,.024,.010,.003,.0165,a))
    for a in(th-58,th,th+58): a=math.radians(a);o.append(hexnut('fdb',V(xo-.0005,hf+.148*math.cos(a),hz+.148*math.sin(a)),(1,0,0),P,.024,.010,.003,.0165,a))
    o.append(thin(weld('drumw',[V(HS+.002,f,z) for f,z in outline(R0+.001,R1+.001,90)],.012,P,5,True,None,True),.22))
    # idler: bearing ring on the hull, crank, axle
    cf,cz=S.IDLER_CRANK_F,S.IDLER_CRANK_Z;af,az=S.IDLER_F,S.IDLER_Z;C=V(HS,cf,cz)
    o.append(lathe('icring',[(-.004,.085),(-.004,.168),(.004,.166),(.016,.156),(.030,.1495),(.0340,.1465),(.0350,.1430),(.0350,.085)],C,X_,P,96,32,True));o.append(thin(weld('icw',[C+at(.006,.1665,2*math.pi*k/90) for k in range(90)],.015,P,8,True,None,True),.4))
    for a in(60,120): o.append(boxo('iclug',Matrix.Translation(C+at(.036,.128,math.radians(a)))@Matrix.Rotation(math.radians(a-90),4,'X'),(.014,.022,.014),P,.003,2))
    d_=Vector((0,-(af-cf),az-cz));ld=d_.length;u=d_.normalized();w=Vector((0,-u.z,u.y));lp=[];th0,be=math.pi,math.acos((.112-.098)/ld);pol=[]
    for t in np.linspace(be,2*math.pi-be,44): pol.append((.112*math.cos(t),.112*math.sin(t)))
    for t in np.linspace(-be,be,30): pol.append((ld+.098*math.cos(t),.098*math.sin(t)))
    for x,k in((.0385,.95),(.0440,1.),(.0840,1.),(.0930,.975),(.0975,.92)): cx=ld*.5;lp.append([C+X_*x+u*(cx+(a-cx)*k)+w*(b*k) for a,b in pol])
    o.append(shell('crank',lp,P,40,False,True));o.append(lathe('cranksh',[(.0,0),(.0,.0880),(.0450,.0880),(.0450,0)],C,X_,M['steel'],56,32))
    A=V(HS,af,az);o.append(lathe('iaxle',[(.0900,0),(.0900,.0900),(.1080,.0900),(.1110,.0870),(.1110,.0700),(.2200,.0680),(.2200,0)],A,X_,P,64,32))
    # bump stops: first and last arm, cast bracket on three bolts with a rubber block hanging over the arm
    for pv in(bars[0],bars[-1]):
        c=pv+lead*.316;tri=[(-.036,.862),(-.022,.915),(.022,.915),(.036,.862),(.088,.800),(.090,.742),(-.090,.742),(-.088,.800)];fr=Matrix(((0,1,0,HS),(-1,0,0,-c),(0,0,1,0),(0,0,0,1)))
        b=prism('bsb',tri,-.004,.026,fr,P,0);bevel(b,.009,3,35);sm(b,40);o.append(b);bx=boxo('bsf',Matrix.Translation(V(HS+.052,c,.742)),(.112,.150,.040),P,0);bevel(bx,.008,3);sm(bx,40);o.append(bx)
        for e in(-.045,.045): o.append(prism('bsr',[(0,.742),(.088,.752),(.026,.820),(0,.850)],e-.007,e+.007,Matrix(((1,0,0,HS+.004),(0,-1,0,-c),(0,0,1,0),(0,0,0,1))),P,.004,2))
        rub=[];
        for z,k in((.728,1.0),(.718,1.0),(.690,.985),(.660,.90),(.6535,.86),(.651,.78)): rub.append([V(HS+.054+sx*.048*k*q,c+sy*.066*k*q2,z) for sx,sy,q,q2 in((1,-1,1,.86),(1,1,1,.86),(1,1,.84,1),(-1,1,.84,1),(-1,1,1,.86),(-1,-1,1,.86),(-1,-1,.84,1),(1,-1,.84,1))])
        r=shell('bsrub',rub,M['rubber'],35,False,True);o.append(r)
        for f,z in((0,.888),(.054,.771),(-.058,.771)): o.append(hexnut('bsbolt',V(HS+.0255,c+lead*f,z),(1,0,0),P,.036,.022,.0,.0245,f*30))
        o.append(lathe('sab',[(-.004,0),(-.004,.052),(.008,.052),(.0125,.048),(.0135,.040),(.0135,.026),(.0110,.024),(.0110,0)],V(HS,pv-lead*.100,.885),X_,P,48,32))      # flange of the shock absorber, which sits inside the hull
    # torsion bars of the other side end here: cap in a ring, held by a small plate
    for f in other:
        c=V(HS,f,S.TORSION_BAR_Z);o.append(lathe('tcap',[(-.004,0),(-.004,.0585),(.0050,.0585),(.0085,.0560),(.0092,.0520),(.0075,.0500),(.0060,.0480),(.0060,.0300),(.0085,.0280),(.0085,0)],c,X_,P,56,32))
        for k in range(3): o.append(hexnut('tcb',c+at(.0055,.0385,2*math.pi*k/3+f),X_,P,.0140,.0070,.0015))
    for f in bars: c=V(HS,f,S.TORSION_BAR_Z);o.append(lathe('tring',[(-.004,.09),(-.004,.1220),(.0040,.1200),(.0085,.1130),(.0085,.09)],c,X_,P,72,40,True))
    return o
def build(M):
    paints(M);l,r=S.TORSION_BARS_F_LEFT,S.TORSION_BARS_F_RIGHT
    G={'wheel_1':wheel_1(M),'wheel_2':wheel_2(M),'wheel_3':wheel_3(M),'wheel_4':wheel_4(M),'wheel_5':wheel_5(M),'sprocket':sprocket(M),'idler':idler(M),'link':track_link(M),'arm_l':arm(M,0),'arm_r':arm(M,1)}
    q=static_side(M,r,l,-1);G['running']=static_side(M,l,r,1)+mirrored(q)
    for o in q: bpy.data.objects.remove(o)          # only the mirrored copies are wanted
    return G
# ------------------------------------------------------------------ places
def place(side,x,F,z,turn=0):
    """matrix of a part modelled with its outer side towards +x: the right side is turned half round the vertical, never mirrored; turn in degrees about the axle"""
    return Matrix.Translation(V(side*x,F,z))@(Matrix.Rotation(math.pi,4,'Z') if side<0 else Matrix())@Matrix.Rotation(math.radians(turn),4,'X')
def pins(ph=.5):
    """TRACK_PINS_96 slid along the path by half a link: this is how the track of 131 stands on its sprocket in 01/09, 01/10 and 01/13"""
    P=np.array(S.TRACK_PINS_96);g=lambda k:np.roll(P,-k,0);t=ph;return [tuple(p) for p in .5*(2*P+(g(1)-g(-1))*t+(2*g(-1)-5*P+4*g(1)-g(2))*t*t+(3*P-g(-1)-3*g(1)+g(2))*t**3)]
def links():
    P=[V(0,f,z) for f,z in pins()];n=len(P);c=sum(P,Vector())/n;L=[]
    for s in(1,-1):
        for i in range(n):
            a,b=(P[i],P[(i+1)%n]) if s>0 else (P[(i+1)%n],P[i]);y=(b-a).normalized();z=Vector((-s,0,0)).cross(y);M=Matrix((Vector((-s,0,0)),y,z)).transposed().to_4x4();M.translation=a+Vector((s*TX,0,0));L.append(M)
    return L
def layout():
    st=S.WHEEL_STATIONS_F;G={};rng=np.random.default_rng(131);z=S.AXLE_Z
    first={('wheel_1',1):[0.,38,11,52],('wheel_1',-1):[27,3,44,16],('wheel_2',1):[40,17,33,5],('wheel_2',-1):[8,49,21,36]}
    for g,odd in(('wheel_1',1),('wheel_2',0),('wheel_3',0),('wheel_4',1),('wheel_5',0)):
        L=[]
        for s in(1,-1):
            for i,f in enumerate(st[0 if odd else 1::2]): t=first.get((g,s),[None]*4)[i];L.append(place(s,WX[g],f,z,(rng.uniform(0,360) if t is None else t+60*[0,2,5,3][i])))
        G[g]=L
    sf,sz=S.SPROCKET_F,S.SPROCKET_Z;ph=[math.degrees(math.atan2(z_-sz,-(f-sf)))%18 for f,z_ in pins()[1:6]];ph=math.degrees(np.angle(np.mean(np.exp(1j*np.radians(np.array(ph)*20)))))/20
    G['sprocket']=[place(1,TX,sf,sz,ph+214.8),place(-1,TX,sf,sz,-ph+36*2)];G['idler']=[place(1,TX,S.IDLER_F,S.IDLER_Z,90+14),place(-1,TX,S.IDLER_F,S.IDLER_Z,41)]
    G['link']=links();G['arm_l']=[place(1,HS,f,S.TORSION_BAR_Z) for f in S.TORSION_BARS_F_LEFT];G['arm_r']=[place(-1,HS,f,S.TORSION_BAR_Z) for f in S.TORSION_BARS_F_RIGHT];return G
