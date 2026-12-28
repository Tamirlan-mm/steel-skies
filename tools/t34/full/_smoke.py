from lib import *
import spec as S
def build(M): return dict(running=[lathe('w',[(-.1,0),(-.1,S.WHEEL_R),(.1,S.WHEEL_R),(.1,0)],V(1.225,F,S.WHEEL_Z),Vector((1,0,0)),M['rubber'],48) for F in S.WHEEL_F],hull=[boxo('h',Matrix.Translation(V(0,0,1.0)),(1.9,5.5,.9),M['green'],.01)])
