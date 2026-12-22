"""Real marks on floor and wall: per photo, divides out local light; fuses by sharpest view. Output: log-ratio detail + weight."""
from masks import *
import sys
RES={'floor':(2048,None),'wall':(4096,None),'ceiling':(1536,None)}
def size(plane):
    w,l=(W,L) if plane!='wall' else (L,H);t=RES[plane][0];return t,round(t*l/w/4)*4
def run(plane,ids):
    w,h=size(plane);sig={'floor':26,'wall':34,'ceiling':30}[plane]
    for i in ids:
        im=photo(i);cu=(np.arange(256,dtype='f')[None]+.5)/256;cv_=(np.arange(256,dtype='f')[:,None]+.5)/256
        x,y,_=project(i,plane,cu,cv_);st=np.zeros((1280,960),'u1')
        for line in views[plane][i]:cv.fillPoly(st,[np.array(line.split(),int).reshape(-1,2)*2],1)
        hit=cv.dilate(cv.remap(st,x,y,cv.INTER_NEAREST),np.ones((5,5),'u1'));ry,rx=np.nonzero(hit)
        if not len(ry):continue
        X0,X1=max(0,int(rx.min()*w/256)-80),min(w,int((rx.max()+1)*w/256)+80);Y0,Y1=max(0,int(ry.min()*h/256)-80),min(h,int((ry.max()+1)*h/256)+80)
        D=np.zeros((h,w,3),'f2');Q=np.zeros((h,w),'f2');A=np.zeros((h,w,3),'u1');pad=3*sig
        for y0 in range(Y0,Y1,400):
            ye=min(Y1,y0+400);a,b=max(0,y0-pad),min(h,ye+pad)
            u=(np.arange(X0,X1,dtype='f')[None]+.5)/w;v=(np.arange(a,b,dtype='f')[:,None]+.5)/h
            x,y,wt=project(i,plane,u,v);sc=hd[photo_id(i)]['scaleFromLow'];rgb=cv.remap(im,x*sc,y*sc,cv.INTER_LINEAR)
            ok=(cv.remap(st,x,y,cv.INTER_NEAREST)>0)&(x>1)&(x<958)&(y>1)&(y<1278)
            if plane=='wall':
                for z in [m['o'+str(j)] for j in range(12)]+[m['outletNearBin']]:
                    ok&=(np.abs((1-u)*L-z)>m['outletPlateSize'][0]*.85)|(np.abs((1-v)*H-m['outletY'])>m['outletPlateSize'][1]*.9)
            if plane=='ceiling':
                for j in range(9):ok&=np.abs((1-v)*L-m[f'tray{j}'])>bw*.62
                ok&=np.abs((1-v)*L-m['beamZ'])>bw*.4
            if not ok.any():continue
            m1=cv.erode(ok.astype('f'),np.ones((5,5)));l=np.log(np.maximum(rgb.astype('f')/255,.02))*2.2
            n=cv.GaussianBlur(m1,(0,0),sig);lo=cv.GaussianBlur(l*m1[...,None],(0,0),sig)/np.maximum(n,1e-3)[...,None]
            d=(l-lo)*m1[...,None];s=slice(y0-a,ye-a);e=(slice(y0,ye),slice(X0,X1))
            # trust falls towards the mask border and with stretched pixels
            D[e]=d[s];Q[e]=(wt*m1*np.clip(n*1.6-.5,0,1))[s];A[e]=(rgb*(m1[...,None]>0)).astype('u1')[s]
        q=(slice(Y0,Y1),slice(X0,X1));np.savez(work/f'marks-{plane}{i}.npz',d=D[q],q=Q[q],a=A[q],o=[Y0,X0]);print(plane,i,float((Q>0).mean()),flush=True)
def fuse(plane):
    w,h=size(plane);best=np.zeros((h,w),'f');N=np.zeros((h,w),'f');D=np.zeros((h,w,3),'f');A=np.zeros((h,w,3),'u1')
    def seen():
        for i in views[plane]:
            p=work/f'marks-{plane}{i}.npz'
            if not p.exists():continue
            f=np.load(p);q=f['q'].astype('f');o=f['o']  # weight ramps to the mask border, where the local mean is one-sided
            q*=np.clip(cv.distanceTransform(np.pad((q>0).astype('u1'),1),cv.DIST_L2,5)[1:-1,1:-1]/90,.02,1)**1.5
            yield f,q,(slice(o[0],o[0]+q.shape[0]),slice(o[1],o[1]+q.shape[1]))
    for f,q,b in seen():best[b]=np.maximum(best[b],q)
    for f,q,b in seen():  # nearly a switch: a wide blend would show the same mark twice
        t=np.where(q>0,q/np.maximum(best[b],1e-9),0)**30;D[b]+=f['d']*t[...,None];N[b]+=t;k=(q>0)&(q>=best[b]);A[b][k]=f['a'][k]
    D/=np.maximum(N,1e-9)[...,None]
    np.savez(work/f'marks-{plane}.npz',d=D.astype('f2'),q=best.astype('f2'),a=A)
    save(work/f'marks-{plane}.png',np.clip(128+D*110,0,255)*(best[...,None]>0));save(work/f'marks-{plane}-raw.png',A)
    print(plane,'coverage',float((best>0).mean()))
if __name__=='__main__':
    p=sys.argv[1]
    if sys.argv[2]=='fuse':fuse(p)
    else:run(p,[int(x) for x in sys.argv[2:]])
