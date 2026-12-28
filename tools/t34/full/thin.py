"""Light meshes by accuracy instead of a triangle budget: every object is welded and thinned with meshoptimizer until its surface moves by more than `err` metres (no cracks, no torn tubes)"""
import os,json,subprocess,tempfile,numpy as np,bpy,bmesh
HERE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def thin(objs,errs,angle=.62):
    P=[];I=[];J=[];vo=io=0
    for o,e in zip(objs,errs):
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.remove_doubles(bm,verts=bm.verts[:],dist=1e-6);bmesh.ops.dissolve_degenerate(bm,edges=bm.edges[:],dist=1e-7);bm.to_mesh(o.data);bm.free();me=o.data;me.calc_loop_triangles()
        p=np.empty(len(me.vertices)*3,'f4');me.vertices.foreach_get('co',p);t=np.empty(len(me.loop_triangles)*3,'i4');me.loop_triangles.foreach_get('vertices',t);s=max(abs(x) for x in o.matrix_world.to_scale())
        P.append(p);I.append(t.astype('u4'));J.append({'vo':vo,'vn':len(p)//3,'io':io,'in':len(t),'err':float(e/max(s,1e-9))});vo+=len(p)//3;io+=len(t)
    d=tempfile.mkdtemp();f=d+'/t';np.concatenate(P).astype('<f4').tofile(f+'.p');np.concatenate(I).astype('<u4').tofile(f+'.i');json.dump(J,open(f+'.json','w'));subprocess.run(['node',HERE+'/tools_js/thin.mjs',f],check=True);O=np.fromfile(f+'.o','<u4');N=np.fromfile(f+'.n','<u4');k=0
    for o,p,n in zip(objs,P,N):
        t=O[k:k+n].astype('i4');k+=int(n);u,inv=np.unique(t,return_inverse=True);me=bpy.data.meshes.new(o.data.name)
        if n:
            q=p.reshape(-1,3)[u];me.vertices.add(len(q));me.vertices.foreach_set('co',q.ravel());me.loops.add(len(t));me.loops.foreach_set('vertex_index',inv.ravel().astype('i4'));me.polygons.add(len(t)//3);me.polygons.foreach_set('loop_start',np.arange(0,len(t),3,dtype='i4'));me.polygons.foreach_set('loop_total',np.full(len(t)//3,3,'i4'));me.update(calc_edges=True);me.polygons.foreach_set('use_smooth',np.ones(len(t)//3,bool))
            bm=bmesh.new();bm.from_mesh(me)
            for e in bm.edges: e.smooth=len(e.link_faces)==2 and e.calc_face_angle(3)<angle
            bm.to_mesh(me);bm.free()
        o.data=me
    for x in os.listdir(d): os.remove(d+'/'+x)
    os.rmdir(d);return int(N.sum()//3)
