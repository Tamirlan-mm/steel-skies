"""python full/grain.py <out.webp>   seamless 25 cm patch of brushed paint: R height, G colour shift, B roughness shift"""
import sys,numpy as np
from PIL import Image
n=1024;r=np.random.default_rng(7);f=np.fft.fftfreq(n)*n;FX,FY=np.meshgrid(f,f);R=np.hypot(FX,FY)+1e-6
def band(lo,hi,p=0,seed=None):
    a=np.fft.ifft2(np.fft.fft2(r.standard_normal((n,n)))*np.exp(-(R/hi)**2)*(1-np.exp(-(R/lo)**2))*R**p).real;return a/a.std()
def spots(k,lo,hi,s=1):      # pits and grit, wrapped round the edges
    a=np.zeros((n,n))
    for _ in range(k):
        x,y=r.integers(0,n,2);q=r.uniform(lo,hi);m=int(q*2)+1;g=np.arange(-m,m+1);X,Y=np.meshgrid(g,g);b=np.clip(1-(X*X+Y*Y*r.uniform(.7,1.6))/(q*q),0,1);a[np.ix_((y+g)%n,(x+g)%n)]+=s*b*r.uniform(.4,1)
    return a
def scratch(k):
    a=np.zeros((n,n))
    for _ in range(k):
        x,y,t,L=r.uniform(0,n),r.uniform(0,n),r.uniform(0,np.pi),r.uniform(30,220);c=r.uniform(-.004,.004);d=r.uniform(.3,1)
        for i in np.arange(0,L,.5): a[int(y)%n,int(x)%n]=max(a[int(y)%n,int(x)%n],d*np.sin(np.pi*i/L));x+=.5*np.cos(t);y+=.5*np.sin(t);t+=c*.5
    return a
pit=spots(900,1.5,4.5);grit=spots(1500,1,3);sc=scratch(70);h=.55*band(40,190,-.5)+.30*band(6,40,-.4)-1.7*pit+1.5*grit-1.0*sc
c=.8*band(3,30,-.9)+.5*band(40,240,-.4)-.9*pit+1.1*sc;q=.8*band(4,60,-.7)+.5*band(80,300)+.8*pit-1.2*sc
Image.fromarray(np.stack([(np.clip(.5+v/v.std()*.14,0,1)*255) for v in(h,c,q)],-1).astype('u1')).save(sys.argv[1],quality=88,method=5)
