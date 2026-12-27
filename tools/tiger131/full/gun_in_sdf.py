"""Castings of full/gun_in.py -> full/gun_in_npz/*.npz.   usage: venv/bin/python full/gun_in_sdf.py <breech|wedge> <voxel> <target tris>
Gun frame: x left, s ahead of the breech rear face, h above the bore."""
import sys,os,time,types
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)));os.chdir(ROOT)
m_=types.ModuleType('s0');exec(open('sdf.py').read().split('\nAZ=')[0],m_.__dict__);globals().update({k:v for k,v in m_.__dict__.items() if not k.startswith('__')})
def two(a,b,r):
    """intersection of two half spaces with a round edge of radius r"""
    p,q=np.maximum(a+r,0),np.maximum(b+r,0);return np.sqrt(p*p+q*q)+np.minimum(np.maximum(a+r,b+r),0)-r
def skin(d,h,seed,k=1.):
    sh=d.shape;return d+noise(sh,h,.12,seed,.0007*k)+noise(sh,h,.030,seed+1,.0003*k)+noise(sh,h,.010,seed+2,.00012*k)
def breech(h):
    ax,(X,S,H)=grid((-.232,-.010,-.190),(.185,.665,.200),h);r0=np.sqrt(X**2+H**2)
    top=H-(.159-np.clip(.254-S,0,.3)*.085)
    prof=two(top,-S,.066);prof=np.maximum(prof,S-.407)
    # right side has a big worked radius along the bare panel, the others only a small one
    rr=np.where(S<.300,.024,.010).astype(np.float32);side=two(prof,-.155-X,1e-4*0+.022);side=np.where(S<.302,side,two(prof,-.155-X,.008))
    d=two(side,X-.155,.007);d=two(d,-.159-H,.007)
    # panel: worked 1.2 mm lower than the painted front part
    d=np.maximum(d,-np.maximum(np.maximum(X+.1538,S-.304),-1.-S))
    # round body in front, blended into the block, thread collar, tube
    body=lathe_sd(r0,S,[(.33,.150),(.41,.1535),(.47,.1535),(.55,.1480),(.572,.1455),(.576,.139),(.612,.1385),(.616,.1185),(.664,.1180)]);d=smin(d,body,.004)
    # raised plate for the travel lock and its nose
    d=smin(d,box(X,S,H,(0,.352,.160),(.070,.063,.0075),.002),.0015);d=smin(d,box(X,S,H,(0,.415,.165),(.030,.034,.0195),.002),.0015)
    # right lug: fork for the buffer rod
    lug=box(X,S,H,(-.2130,.4020,-.0030),(.0780,.0560,.0545),.004);rx=np.sqrt((X+.232)**2+(H+.003)**2)
    lug=smax(lug,-np.minimum(rx-.0285,np.maximum(np.abs(H+.003)-.0215,X+.232)),.002);lug=smax(lug,-np.maximum(rx-.0475,S-.3530),.002)      # slot open to the right for the buffer rod, seat of the nut
    d=smin(d,lug,.034)
    d=smin(d,box(X,S,H,(-.166,.368,.092),(.016,.034,.034),.010),.022)            # swelling round the lock pin
    d=smin(d,box(X,S,H,(.150,.372,-.028),(.030,.034,.043),.006),.012);d=smin(d,box(X,S,H,(.160,.368,.112),(.012,.026,.026),.010),.018)
    # lip under the right rear corner
    d=smin(d,box(X,S,H,(-.128,.060,-.160),(.036,.058,.0155),.006),.006)
    # loading opening: round trough and the open channel above it, both flared at the rear
    fl=.0085*np.exp(-np.maximum(S,0)/.0085);cc=np.sqrt(X**2+(H+.0035)**2)-(.0820+fl);ch=np.maximum(np.abs(X)-(.0625+fl),-.0035-H);ope=smin(cc,ch,.004);d=smax(d,-np.maximum(ope,S-.246),.0015)
    # slot for the falling wedge, right through; two guide grooves
    sl=np.maximum(np.abs(X)-.0735,np.abs(S-.168)-.0772);sl=np.minimum(sl,np.maximum(np.abs(X)-.0812,np.abs(S-.1480)-.0575));d=smax(d,-sl,.0012)
    # chamber with its bevel, two holes in the front face of the slot
    d=smax(d,-np.maximum(r0-.0575-np.clip(.256-S,0,.012)*.9,.235-S),.001)
    for x,s_ in((-.106,.055),(.104,.060)): d=np.maximum(d,-np.maximum(np.sqrt((X-x)**2+(S-s_)**2)-.004,.12-H)) if 0 else d
    d=skin(d,h,3,.7);save_('breech',d,ax,h)
def wedge(h):
    """falling block, drawn CLOSED as in the photos of 131; its top is a trough that dips forward"""
    ax,(X,S,H)=grid((-.086,.086,-.160),(.086,.252,.126),h)
    d=box(X,S,H,(0,.168,-.016),(.0722,.0758,.134),.0022);d=smin(d,box(X,S,H,(0,.1480,-.016),(.0798,.0558,.134),.0022),.0008)
    bot=.082-(S-.097)*.243;d=smax(d,-(np.sqrt(X**2+(H-bot-.092)**2)-.092)*.97,.0022)
    for q in(-1,1): d=smax(d,-np.maximum(np.maximum(np.abs(X-q*.0655)-.0085,.2325-S),H-.036),.001)       # grooves for the extractor arms
    d=smax(d,-np.maximum(np.sqrt(X**2+H**2)-.030,.2405-S),.0008)                                            # seat of the striker plate
    d=skin(d,h,8,.35);save_('wedge',d,ax,h)
def save_(k,d,ax,h):
    import bpy
    v,f,n,_=marching_cubes(d,0,spacing=(h,h,h));v=v+np.array([a[0] for a in ax]);n0=len(f);bpy.ops.wm.read_factory_settings(use_empty=True);me=bpy.data.meshes.new(k);me.from_pydata(v.tolist(),[],f.tolist());me.update();o=bpy.data.objects.new(k,me);bpy.context.scene.collection.objects.link(o);bpy.context.view_layer.objects.active=o
    if TT<n0:
        m=o.modifiers.new('d','DECIMATE');m.ratio=TT/n0;bpy.ops.object.modifier_apply(modifier='d')
    me=o.data;me.calc_loop_triangles();V_=np.zeros(len(me.vertices)*3,np.float32);me.vertices.foreach_get('co',V_);F_=np.zeros(len(me.loop_triangles)*3,np.int32);me.loop_triangles.foreach_get('vertices',F_)
    np.savez_compressed(f'full/gun_in_npz/{k}_tmp.npz',v=V_.reshape(-1,3),f=F_.reshape(-1,3));os.replace(f'full/gun_in_npz/{k}_tmp.npz',f'full/gun_in_npz/{k}.npz');print(k,'tris',n0,'->',len(F_)//3,flush=True)
if __name__=='__main__': TT=int(sys.argv[3]);t=time.time();globals()[sys.argv[1]](float(sys.argv[2]));print(round(time.time()-t,1),'s')
