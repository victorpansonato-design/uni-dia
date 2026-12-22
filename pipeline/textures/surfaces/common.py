"""Shared helpers for the synthesis stage. Images are float32 linear RGB unless named srgb."""
from survey import *
rng=np.random.default_rng(71)
def lin(s):
    s=np.asarray(s,'f')/255;return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4).astype('f')
def srgb(l):
    l=np.clip(l,0,1);return (np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)*255).astype('f')
def blur(a,sx,sy=None):
    """Gaussian blur; wide ones run on a reduced copy (same result within rounding, tens of times faster)."""
    sy=sy or sx;h,w=a.shape[:2];fx,fy=[max(1,min(int(s/4),n//8)) for s,n in ((sx,w),(sy,h))]
    if fx*fy>=4:
        b=cv.resize(a.astype('f'),(max(1,round(w/fx)),max(1,round(h/fy))),interpolation=cv.INTER_AREA)
        b=cv.GaussianBlur(b,(0,0),sx/fx,sigmaY=sy/fy,borderType=cv.BORDER_REFLECT);return cv.resize(b,(w,h),interpolation=cv.INTER_LINEAR)
    return cv.GaussianBlur(a,(0,0),sx,sigmaY=sy or sx,borderType=cv.BORDER_REFLECT)
def noise(w,h,sx,sy=None,r=rng,wrap=False):
    """Unit-variance smooth noise with correlation length sx,sy in pixels."""
    sy=sy or sx;kx,ky=max(1,sx/1.5),max(1,sy/1.5);gw,gh=max(4,round(w/kx)),max(4,round(h/ky))
    n=r.standard_normal((gh,gw)).astype('f')
    if wrap:
        n=np.pad(n,4,mode='wrap');b=cv.GaussianBlur(n,(0,0),1.2)
        X=(np.arange(w,dtype='f')+.5)*gw/w-.5+4;Y=(np.arange(h,dtype='f')+.5)*gh/h-.5+4
        o=cv.remap(b,np.tile(X,(h,1)).astype('f'),np.tile(Y[:,None],(1,w)).astype('f'),cv.INTER_CUBIC)
    else:o=cv.resize(cv.GaussianBlur(n,(0,0),1.2,borderType=cv.BORDER_REFLECT),(w,h),interpolation=cv.INTER_CUBIC)
    return ((o-o.mean())/max(float(o.std()),1e-6)).astype('f')
def normal(height,ppm,wrap=False):
    """Tangent-space normal, OpenGL convention (+Y up the texture). height in metres."""
    b=cv.BORDER_WRAP if wrap else cv.BORDER_REFLECT_101
    p=cv.copyMakeBorder(height.astype('f'),1,1,1,1,b)
    dx=(p[1:-1,2:]-p[1:-1,:-2])*.5*ppm;dy=(p[2:,1:-1]-p[:-2,1:-1])*.5*ppm
    k=1/np.sqrt(dx*dx+dy*dy+1)
    return np.stack([(-dx*k*.5+.5)*255,(dy*k*.5+.5)*255,(k*.5+.5)*255],-1).astype('f')
def halve(a):return cv.resize(a,(a.shape[1]//2,a.shape[0]//2),interpolation=cv.INTER_AREA)
def halve_normal(n):
    """Averages slopes, not vectors, so the relief keeps its strength."""
    v=n/255*2-1;s=halve(v[...,:2]/np.maximum(v[...,2:],.05));k=1/np.sqrt((s**2).sum(2)+1)
    return np.stack([(s[...,0]*k*.5+.5)*255,(s[...,1]*k*.5+.5)*255,(k*.5+.5)*255],-1)
def write(name,basecolor=None,rough=None,height=None,ppm=None,wrap=False,extra=None,hrange=None,half=False):
    """half: roughness and normal at half the size of the colour, for the pictures of a whole plane."""
    d=assets/name;d.mkdir(parents=True,exist_ok=True);D=rng.random(1)[0]
    def dither(a):return a+(rng.random(a.shape[:2],dtype='f')[...,None] if a.ndim==3 else rng.random(a.shape,dtype='f'))-.5
    if basecolor is not None:save(d/'basecolor.png',dither(srgb(basecolor)))
    if rough is not None:save(d/'roughness.png',dither((halve(np.clip(rough,0,1).astype('f')) if half else np.clip(rough,0,1))*255))
    if height is not None:
        n=normal(height,ppm,wrap);save(d/'normal.png',dither(halve_normal(n) if half else n))
    if hrange is not None:
        a,b=hrange;save(d/'height.png',np.clip((height-a)/(b-a),0,1)*255)
    for k,v in (extra or {}).items():save(d/f'{k}.png',v)
def lab(s):return cv.cvtColor((np.asarray(s,'f')/255).reshape(-1,1,3),cv.COLOR_RGB2LAB).reshape(-1,3)
def de(a,b):
    """CIEDE2000 between sRGB (0-255) arrays."""
    A,B=lab(a),lab(b);L1,a1,b1=A.T;L2,a2,b2=B.T
    C=(np.hypot(a1,b1)+np.hypot(a2,b2))/2;G=.5*(1-np.sqrt(C**7/(C**7+25.**7)));a1=a1*(1+G);a2=a2*(1+G)
    c1,c2=np.hypot(a1,b1),np.hypot(a2,b2);h1,h2=np.degrees(np.arctan2(b1,a1))%360,np.degrees(np.arctan2(b2,a2))%360
    dL,dC=L2-L1,c2-c1;dh=(h2-h1+180)%360-180;dH=2*np.sqrt(c1*c2)*np.sin(np.radians(dh/2))
    Lm,Cm=(L1+L2)/2,(c1+c2)/2;hm=(h1+dh/2)%360
    T=1-.17*np.cos(np.radians(hm-30))+.24*np.cos(np.radians(2*hm))+.32*np.cos(np.radians(3*hm+6))-.2*np.cos(np.radians(4*hm-63))
    Sl=1+.015*(Lm-50)**2/np.sqrt(20+(Lm-50)**2);Sc=1+.045*Cm;Sh=1+.015*Cm*T
    Rt=-2*np.sqrt(Cm**7/(Cm**7+25.**7))*np.sin(np.radians(60*np.exp(-((hm-275)/25)**2)))
    return np.sqrt((dL/Sl)**2+(dC/Sc)**2+(dH/Sh)**2+Rt*dC/Sc*dH/Sh)
