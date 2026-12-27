"""Assemble the baked light meshes again (from <prefix>.npz/.json) in Blender, or as plain triangle soup for ray casting."""
from lib import *;import json
def load(prefix): return json.load(open(prefix+'.json')),np.load(prefix+'.npz')
def instances(J,g): return [Matrix([m[k*4:k*4+4] for k in range(4)]) for m in J['layout'][g]] if g in J['layout'] else [None]
def soup(prefixes,skip=()):
    """(vertices Nx3, triangles Mx3) of everything in place, Blender space"""
    VV=[];TT=[];k=0
    for p in prefixes:
        J,Z=load(p)
        for g in J['groups']:
            if g in skip: continue
            v=Z[g+'|p'];t=Z[g+'|i'].reshape(-1,3).astype('i8')
            for M in instances(J,g):
                w=v if M is None else v@np.array(M.to_3x3()).T+np.array(M.translation);VV.append(w);TT.append(t+k);k+=len(w)
    return np.concatenate(VV),np.concatenate(TT)
def pane(s):
    """thick armoured glass as light meets it: straight through, a little of it lost to the green"""
    m=bpy.data.materials.get('pane_'+s)
    if m is None:
        m=bpy.data.materials.new('pane_'+s);m.use_nodes=True;t=m.node_tree;t.nodes.clear();o=t.nodes.new('ShaderNodeOutputMaterial');q=t.nodes.new('ShaderNodeBsdfTransparent');q.inputs[0].default_value=(.86,.93,.85,1);t.links.new(q.outputs[0],o.inputs[0])
    return m
def meshes(prefix,tex=None,skip=(),bump=None):
    """Blender objects with uv, original normals and (optionally) the baked colour picture shrunk to `tex` px. Returns {group:[objects]}"""
    J,Z=load(prefix);mt=bpy.data.materials.new('m_'+J['set']);mt.use_nodes=True;nt=mt.node_tree;b=nt.nodes['Principled BSDF']
    if tex:
        from PIL import Image as I;I.MAX_IMAGE_PIXELS=None
        for k,cs in(('color','sRGB'),('orm','Non-Color')):
            f=f'{prefix}_{k}_s{tex}.png'
            if not os.path.exists(f) or os.path.getmtime(f)<os.path.getmtime(f'{prefix}_{k}.png'): I.open(f'{prefix}_{k}.png').convert('RGB').resize((tex,tex),I.LANCZOS).save(f+'.%d.png'%os.getpid());os.replace(f+'.%d.png'%os.getpid(),f)
            n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(os.path.abspath(f));n.image.colorspace_settings.name=cs
            if k=='color': nt.links.new(n.outputs[0],b.inputs['Base Color'])
            else: s=nt.nodes.new('ShaderNodeSeparateColor');nt.links.new(n.outputs[0],s.inputs[0]);nt.links.new(s.outputs[1],b.inputs['Roughness']);nt.links.new(s.outputs[2],b.inputs['Metallic'])
    if bump:      # the set being lit keeps its relief, so that welds and dents show in the baked light too
        f=f'{prefix}_normal_s{bump}.png';I.open(f'{prefix}_normal.png').convert('RGB').resize((bump,bump),I.LANCZOS).save(f);n=nt.nodes.new('ShaderNodeTexImage');n.image=bpy.data.images.load(os.path.abspath(f));n.image.colorspace_settings.name='Non-Color';q=nt.nodes.new('ShaderNodeNormalMap');nt.links.new(n.outputs[0],q.inputs['Color']);nt.links.new(q.outputs[0],b.inputs['Normal'])
    R={}
    for g in J['groups']:
        if g in skip: continue
        v=Z[g+'|p'];t=Z[g+'|i'].astype('i4');u=Z[g+'|u'];n=Z[g+'|n'];me=bpy.data.meshes.new(g);me.vertices.add(len(v));me.vertices.foreach_set('co',v.ravel());me.loops.add(len(t));me.loops.foreach_set('vertex_index',t);k=len(t)//3
        me.polygons.add(k);me.polygons.foreach_set('loop_start',np.arange(k)*3);me.polygons.foreach_set('loop_total',np.full(k,3));me.uv_layers.new(name='UVMap');me.uv_layers[0].data.foreach_set('uv',u[t].ravel());se=J.get('see',{}).get(g,0);me.materials.append(mt)
        if se: me.materials.append(pane(J['set']));me.polygons.foreach_set('material_index',np.concatenate([np.zeros(k-se,'i4'),np.ones(se,'i4')]))
        me.update();me.validate();me.normals_split_custom_set_from_vertices(n.tolist()) if len(me.loops)==len(t) else None;L=[]
        for M in instances(J,g): o=bpy.data.objects.new(g,me);bpy.context.scene.collection.objects.link(o);L.append(o);o.matrix_world=M or Matrix()
        R[g]=L
    return R,mt
