# preview render from the reference photo's camera: shot1.py t|w <scale> <samples>
from scene import *
reset();M=mats.make();o,w=tank(M);camera();light('hdr/farmland.hdr',sun=7.0,env=.75)
# stand-in hull roof and side so bounce light and occlusion are right
hull=boxo('hull',Matrix.Translation(V(0,0,1.60)),(3.12,5.2,.40),M['rolled'],0);
g=boxo('ground',Matrix.Translation(V(0,0,-.05)),(120,120,.1),None,0);gm=bpy.data.materials.new('g');gm.use_nodes=True;gm.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value=(.36,.31,.26,1);gm.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1;g.data.materials.append(gm);g.visible_camera=False
tris=sum(len(x.data.polygons) for x in o+w);print('polys',tris)
cycles(float(sys.argv[2]),int(sys.argv[3]),border=(540,280,1640,660) if sys.argv[1]=='t' else (180,840,760,1190));shot('out/%s.png'%sys.argv[1])
