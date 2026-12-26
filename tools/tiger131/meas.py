import json,numpy as np
from cam import *
p=json.load(open('cam.json'))[:7]
c,r,u,fw,f=cam(p)
def ray(x,y): d=fw+r*(x-W/2)/f-u*(y-H/2)/f; return d
def hit(px,axis,val):
    d=ray(*px);t=(val-c[axis])/d[axis];return np.round(c+d*t,3)
