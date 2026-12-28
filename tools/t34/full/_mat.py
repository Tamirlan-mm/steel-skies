# test pieces for mats34: a cast lump, a bent sheet, a wheel, a link, inside boxes   (pv.py _mat out/mat.jpg --cam ...)
from lib import *
def build(M):
    o=[];n=['green','greencast','greenworn','trackmetal','rubber','exhaust','white_in','grey_in','greyblue_in','gunsteel','castbare','wood','steelin','primer','black','brass','rust','leather','canvas','bare']
    for i,k in enumerate(n):
        x=.42*(2-i%5);z=1.5-.42*(i//5);b=boxo('b',Matrix.Translation(V(x,0,z))@Matrix.Rotation(.25,4,'Z'),(.30,.16,.30),M[k],.006,3);o.append(b)
        o.append(lathe('l',[(0,0),(0,.055),(.008,.063),(.035,.063),(.043,.055),(.043,0)],V(x+.02,.075,z+.02),Vector((0,-1,0)),M[k],40))
    return dict(hull=o)
