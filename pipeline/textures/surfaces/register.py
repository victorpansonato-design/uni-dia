"""Registers every rectified brick photo onto p15 with a smooth (cubic) displacement field, so joints coincide."""
from survey import *
SHAPE=(2700,1100)
VIEWS=[15,16,17,14,18,19,24]
def rectify(i,plane='brick',shape=SHAPE):
    im=photo(i);w,h=shape
    return np.vstack([sample(im,i,plane,w,h,y,min(y+100,h))[0] for y in range(0,h,100)])
def edges(a):
    """Joint map: dark thin lines against the local median, contrast normalised."""
    g=cv.cvtColor(a,cv.COLOR_RGB2LAB)[:,:,0].astype('f')
    lo=cv.GaussianBlur(g,(0,0),1.6);d=cv.GaussianBlur(g,(0,0),14)-lo
    s=np.sqrt(cv.GaussianBlur(d*d,(0,0),40))+1.5
    return np.clip(d/s,-1,3).astype('f')
def basis(x,y):
    x=x/SHAPE[0]*2-1;y=y/SHAPE[1]*2-1
    return np.stack([x**a*y**b for a in range(4) for b in range(4-a)],-1)
def field(ref,mov,ok,half=75,search=26,guess=None):
    """Block matching. Returns polynomial coefficients for (dx,dy) and the rms residual."""
    P,D,S=[],[],[]
    h,w=ref.shape
    for y in range(half,820-half,38):
        for x in range(half,w-half,75):
            if ok[y-half:y+half,x-half:x+half].mean()<.97:continue
            gx,gy=(0,0) if guess is None else (basis(np.array([x*1.]),np.array([y*1.]))@guess)[0]
            X,Y=int(round(x+gx)),int(round(y+gy))
            y0,y1,x0,x1=Y-half-search,Y+half+search,X-half-search,X+half+search
            if y0<0:y0=0
            if x0<0 or x1>w or y1>h:continue
            win=mov[y0:y1,x0:x1]
            if win.shape[0]<2*half+4:continue
            r=cv.matchTemplate(win,ref[y-half:y+half,x-half:x+half],cv.TM_CCOEFF_NORMED)
            _,s,_,p=cv.minMaxLoc(r)
            if s<.3 or p[0] in(0,r.shape[1]-1):continue
            P.append((x,y));D.append((x0+p[0]+half-x,y0+p[1]+half-y));S.append(s)
    P,D,S=np.array(P,'f'),np.array(D,'f'),np.array(S)
    A=basis(P[:,0],P[:,1]);k=np.ones(len(P),bool)
    for _ in range(8):
        W2=(S*k)[:,None]
        c=np.linalg.lstsq(np.vstack([A*W2,.02*np.eye(A.shape[1])]),np.vstack([D*W2,np.zeros((A.shape[1],2))]),rcond=None)[0]
        e=np.linalg.norm(A@c-D,axis=1);k=e<max(3,2.2*np.median(e))
    return c,np.sqrt((e[k]**2).mean()),k.sum(),len(k)
def warp(a,c):
    h,w=a.shape[:2];o=np.empty_like(a)
    for y0 in range(0,h,100):
        yy,xx=np.mgrid[y0:min(y0+100,h),0:w].astype('f')
        d=(basis(xx,yy)@c).astype('f')
        o[y0:y0+100]=cv.remap(a,xx+d[...,0],yy+d[...,1],cv.INTER_LINEAR)
    return o
def local(ref,mov,ok,c):
    """Residual displacement on a grid after the polynomial, median filtered and smoothed. Fixes what a cubic cannot follow."""
    h,w=ref.shape;half,search,st=58,23,30;gy,gx=np.arange(half,820-half,st),np.arange(half,w-half,st)
    m_=warp(mov,c);K=warp(ok.astype('f'),c)
    d=np.zeros((len(gy),len(gx),2),'f');q=np.zeros(d.shape[:2],'f')
    for a,y in enumerate(gy):
        for b,x in enumerate(gx):
            y0,y1,x0,x1=max(0,y-half-search),y+half+search,max(0,x-half-search),min(w,x+half+search)
            if K[y0:y1,x0:x1].mean()<.98:continue
            r=cv.matchTemplate(m_[y0:y1,x0:x1],ref[y-half:y+half,x-half:x+half],cv.TM_CCOEFF_NORMED);_,v,_,p=cv.minMaxLoc(r)
            if v>.3 and 0<p[0]<r.shape[1]-1 and 0<p[1]<r.shape[0]-1:d[a,b]=(x0+p[0]+half-x,y0+p[1]+half-y);q[a,b]=v
    e=d.copy()
    for a in range(len(gy)):
        for b in range(len(gx)):
            if np.linalg.norm(d[a,b])>7:q[a,b]=0;continue  # the polynomial is already within a few pixels
            s=(slice(max(0,a-2),a+3),slice(max(0,b-2),b+3));k=q[s]>0
            if k.sum()<4:q[a,b]*=0;continue
            md=np.median(d[s][k],0)
            if q[a,b] and np.linalg.norm(d[a,b]-md)>3:e[a,b]=md
    k=q>0;n=np.maximum(cv.GaussianBlur(q,(0,0),1.3),1e-4);f=cv.GaussianBlur(e*q[...,None],(0,0),1.3)/n[...,None]
    if not k.all():
        from scipy.ndimage import distance_transform_edt as edt
        idx=edt(~k,return_distances=False,return_indices=True);f=f[idx[0],idx[1]]
    ax=np.interp(np.arange(w),gx,np.arange(len(gx))).astype('f');ay=np.interp(np.arange(h),gy,np.arange(len(gy))).astype('f')
    F=cv.remap(f.astype('f'),np.tile(ax,(h,1)),np.tile(ay[:,None],(1,w)),cv.INTER_LINEAR)
    return F,float(np.linalg.norm(e[k],axis=1).max()) if k.any() else 0,float(np.linalg.norm((e-f)[k],axis=1).mean()) if k.any() else 0
def warp2(a,c,F):
    h,w=a.shape[:2];o=np.empty_like(a)
    for y0 in range(0,h,100):
        yy,xx=np.mgrid[y0:min(y0+100,h),0:w].astype('f');u=xx+F[y0:y0+100,:,0];v=yy+F[y0:y0+100,:,1];d=(basis(u,v)@c).astype('f')
        o[y0:y0+100]=cv.remap(a,u+d[...,0],v+d[...,1],cv.INTER_LINEAR)
    return o
def one(i):
    ref=cv.cvtColor(cv.imread(str(work/'reg15.png')),cv.COLOR_BGR2RGB);E=edges(ref);a=rectify(i);ok=a.max(2)>25;M=edges(a)
    c,*_=field(E,M,ok)
    if i in (17,19,24):
        # one end of the wall drifts beyond the search radius: grow the fit from the end that locks
        order=range(800,2701,150) if i!=19 else range(1900,-1,-150);c=None
        for lim in order:
            k=ok.copy()
            if i!=19:k[:,lim:]=False
            else:k[:,:lim]=False
            try:c,r,n,t=field(E,M,k,half=60,search=22,guess=c)
            except (IndexError,ValueError,np.linalg.LinAlgError):continue
            print(i,lim,round(float(r),2),n,t,flush=True)
    c,r,n,t=field(E,M,ok,half=60,search=14,guess=c)
    F,mx,res=local(E,M,ok,c);save(work/f'reg{i}.png',warp2(a,c,F));print(i,'poly rms',round(float(r),2),n,'/',t,'local max',round(mx,1),'residual',round(res,2),flush=True)
if __name__=='__main__':
    import sys
    if sys.argv[1:]==['ref']:save(work/'reg15.png',rectify(15))
    else:
        for i in sys.argv[1:]:one(int(i))
