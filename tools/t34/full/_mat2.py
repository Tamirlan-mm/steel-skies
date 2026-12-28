# close look at the outside paints: a cast lump, a bent guard, a plate with bolts, a tyre, a link, a pipe
from lib import *;import random
def build(M):
    o=[];b=boxo
    o.append(b('p',Matrix.Translation(V(.0,0,1.25))@Matrix.Rotation(-.7,4,'X'),(1.0,.03,.62),M['green'],.003,2))
    n=Matrix.Translation(V(0,0,1.25))@Matrix.Rotation(-.7,4,'X')
    for i in range(6): o.append(lathe('bolt',[(0,0),(0,.021),(.014,.021),(.017,.018),(.017,0)],(n@Vector((-.42+.16*i,-.014,-.24))),(n.to_3x3()@Vector((0,-1,0))),M['greenworn'],6,smooth=20))
    o.append(b('ed',Matrix.Translation(V(.62,.1,1.12)),(.20,.45,.012),M['greenworn'],.002,2));o.append(b('ed',Matrix.Translation(V(.62,.32,1.02))@Matrix.Rotation(.0,4,'X'),(.20,.012,.21),M['greenworn'],.002,2))
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=64,v_segments=32,radius=.24);o.append(obj('cast',bm,M['greencast'],180));o[-1].matrix_world=Matrix.Translation(V(-.72,.05,1.2));bpy.context.view_layer.update();o[-1].data.transform(o[-1].matrix_world);o[-1].matrix_world=Matrix()
    o.append(lathe('tyre',[(-.07,.17),(-.07,.27),(-.055,.29),(.055,.29),(.07,.27),(.07,.17)],V(-.45,.35,.55),Vector((-.3,-1,.1)),M['rubber'],64,closed=True));o.append(lathe('disc',[(-.05,0),(-.05,.05),(-.02,.06),(.03,.10),(.03,.15),(-.06,.17),(-.075,.17),(-.075,.16),(.05,.14),(.05,0)],V(-.45,.35,.55),Vector((-.3,-1,.1))*-1,M['green'],64))
    for i in range(3): o.append(b('ln',Matrix.Translation(V(.05+.18*i,.3,.42)),(.165,.35,.03),M['trackmetal'],.006,2));o.append(b('ln',Matrix.Translation(V(.05+.18*i,.3,.46)),(.03,.30,.05),M['trackmetal'],.006,2))
    o.append(lathe('ex',[(0,.045),(0,.05),(.25,.05),(.25,.045)],V(.35,.25,.75),Vector((0,-1,.2)),M['exhaust'],40,closed=True));o.append(b('g',Matrix.Translation(V(.62,.25,.70)),(.05,.3,.05),M['gunsteel'],.004,2));o.append(b('wd',Matrix.Translation(V(.72,.25,.70)),(.05,.3,.05),M['wood'],.008,2))
    return dict(hull=o)
