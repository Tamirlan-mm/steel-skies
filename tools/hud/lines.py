# Lines out of what plan.py saw, and the pictures the battle's display is drawn with (godot/ui/battle):
# plan_<tank>.png, red the hull, green the turret, blue the turret's shape; plan_<tank>_s.png the same for a corner
# of the screen; <tank>_<kind>.png the rounds; <tank>_<kind>_l.png their outlines.
#   python lines.py <work folder>        needs numpy, scipy, skimage, PIL
import sys,os
import numpy as np
from PIL import Image
from scipy import ndimage as nd
from skimage.morphology import remove_small_objects, skeletonize
S=sys.argv[-1]+'/'; O=os.path.dirname(os.path.abspath(__file__))+'/../../godot/ui/battle/'
def lines(name,thick=2.2,z0=.035,n0=.55,small=40):
    a=np.load(S+name+'.npy'); m=a[...,3]>.5
    m=nd.binary_closing(m,iterations=2)
    z=np.where(a[...,3]>.5,a[...,2],99.); n=a[...,:2]*m[...,None]
    z=nd.median_filter(z,3); n=np.stack([nd.median_filter(n[...,i],3) for i in (0,1)],-1)
    e=np.zeros(m.shape,bool); out=np.zeros(m.shape,bool)
    for ax in (0,1):
        d=np.abs(np.diff(z,axis=ax,append=z.take([-1],ax))); e|=d>z0
        dn=np.linalg.norm(np.diff(n,axis=ax,append=n.take([-1],ax)),axis=-1); e|=dn>n0
    rim=m^nd.binary_erosion(m,iterations=2)
    e=nd.binary_closing(e,iterations=1); e=remove_small_objects(e,max_size=small)
    sk=skeletonize(e)
    sk=remove_small_objects(sk,max_size=small//2,connectivity=2)
    d1=nd.distance_transform_edt(~sk); d2=nd.distance_transform_edt(~rim)
    fine=np.clip(thick/2+.5-d1,0,1); bold=np.clip(thick+.3-d2,0,1)
    return m,np.maximum(fine*.8,bold)

def rgb(t,k,**how):
    m,h=lines(f'{t}_hull',**how); n,u=lines(f'{t}_turret',**how)
    a=Image.fromarray((np.stack([h,u,n],-1)*255).round().astype(np.uint8)); w,l=a.size
    return a if k==1 else a.resize((round(w*k),round(l*k)),Image.LANCZOS)
BANDS={'tiger_ap':[.262,.283,.300,.31,.332,.982],'tiger_he':[.32,.335,.352,.375,.40,.985],'t34_ap':[.215,.262,.30,.983],'t34_he':[.063,.30,.326,.362,.985]}
def cut(t):
    a=Image.open(S+t+'_rounds.png')
    for k,(x0,x1) in zip(('ap','he'),((60,225),(260,425)) if t=='tiger' else ((70,220),(270,420))):
        c=a.crop((x0,0,x1,1000)); c=c.crop(c.getbbox())
        if t=='tiger': c=c.transpose(Image.ROTATE_180)
        b=np.pad(np.array(c)[...,3]>100,8); e=b^nd.binary_erosion(b,iterations=5); h=b.shape[0]-16
        for y in BANDS[f'{t}_{k}']:
            y=int(8+y*h); x=np.where(b[y])[0]
            if len(x): e[y-1:y+2,x.min():x.max()]=True
        l=np.zeros(b.shape+(4,),np.uint8); l[...,:3]=255; l[...,3]=nd.gaussian_filter(e*255.,.8).clip(0,255)
        c.save(O+f'{t}_{k}.png',optimize=True); Image.fromarray(l).resize((l.shape[1]//2,l.shape[0]//2),Image.LANCZOS).save(O+f'{t}_{k}_l.png',optimize=True)
if __name__=='__main__':
    os.makedirs(O,exist_ok=True)
    for t in ('tiger','t34'):
        rgb(t,1).save(O+f'plan_{t}.png',optimize=True)
        rgb(t,.4,thick=6,z0=.09,n0=.9,small=260).save(O+f'plan_{t}_s.png',optimize=True)
        cut(t)
