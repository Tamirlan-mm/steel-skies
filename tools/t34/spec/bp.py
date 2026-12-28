"""Pixels of the blueprint sheets -> vehicle metres (base agent's readings; +-1.5 px = +-7 mm). Pixels as SHOWN by the Read tool.
 side(x,y)->(F,z) sheet 03 | top(x,y)->(x,F) sheet 04 | front(x,y)->(x,z) sheet 05 | rear(x,y)->(x,z) sheet 06 | tside(x,y)->(F,z), ttop(x,y)->(x,F), sheet 02.
The scan is turned by about 0.36 deg and its scale differs from view to view (up to 3 %), so every view has its own scale, set by sizes known from the manual (8.100, 3.000, 2.450, 2.700)."""
def _m(o,sx,sy,r,x,y):
    dx,dy=x-o[0],y-o[1]; return (dx+r*dy)*sx,(r*dx-dy)*sy
def side(x,y):  a,b=_m((1162,792.3),4.7066e-3,4.7066e-3,.0063,x,y); return -a,b
def top(x,y):   a,b=_m((1164.3,466.3),4.6875e-3,4.637e-3,.0067,x,y); return -b,-a
def front(x,y): a,b=_m((611.3,728.6),4.650e-3,4.77e-3,.005,x,y); return a,b
def rear(x,y):  a,b=_m((599.5,729.5),4.620e-3,4.77e-3,.005,x,y); return -a,b
def tside(x,y): a,b=_m((577,539.7),3.62e-3,3.62e-3,.0063,x,y); return .480-a,1.634+b
def ttop(x,y):  a,b=_m((577,1109.7),3.427e-3,3.419e-3,.0056,x,y); return -b,.480-a
