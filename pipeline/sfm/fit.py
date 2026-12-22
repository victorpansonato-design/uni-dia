"""Optimize shared targets and poses. Image coordinates in marks are at the annotated preview width."""
from geometry import *
import sys
import cv2
cv2.setNumThreads(1)
def observations():
    data=[]
    for path in ('marks.txt','marks2.txt'):
        for line in Path(__file__).with_name(path).read_text().splitlines():
            if line.startswith('#') or not line.strip(): continue
            i,w,s,y,d,yaw,pitch,f,*obs=line.split()
            assert int(i)==len(data)+1 and len(obs)%3==0
            data.append(([float(k) for k in (s,y,d,yaw,pitch,0,f)],[(k,float(u)*960/int(w),float(v)*960/int(w)) for k,u,v in zip(obs[::3],obs[1::3],obs[2::3])]))
    for line in Path(__file__).with_name('ceiling.txt').read_text().splitlines():
        if line.startswith('#'): continue
        i,*tokens=line.split()
        while tokens:
            k=tokens.pop(0)
            if k.isdigit(): k='L'+k+'-W'+k
            elif k=='b':k='beam-beamW'
            elif k.startswith('s'):k+='-w'+k[1:]
            for _ in range(2 if '-' in k else 1):
                data[int(i)-1][1].append((k,float(tokens.pop(0)),float(tokens.pop(0))))
    return data
data=observations()
pose=np.array([row[0] for row in data])
pose[:,6]=np.where(pose[:,6]>700,906.,509.)
pts=geometry({})
names=list(pts)
keys=list(priors)
values,sig=np.array(list(priors.values())).T
initial=np.r_[pose.ravel(),values]
psig=np.tile([1.,.35,1.5,22,22,7,5.],(40,1))
psig[pose[:,6]>700,6]=25
sigma=np.r_[psig.ravel(),sig]
def split(x):
    return x[:280].reshape(-1,7),dict(zip(keys,x[280:]))
def prepare():
    global tags,ix,ka,kb,uv,ia,ib,unc
    tags=[(i,k,u,v) for i,(_,obs) in enumerate(data) for k,u,v in obs]
    ix=np.array([i for i,*_ in tags])
    ka=np.array([names.index(k.split('-')[0]) for _,k,*_ in tags])
    kb=np.array([names.index(k.split('-')[-1]) for _,k,*_ in tags])
    uv=np.array([[u-480,v-640] for _,_,u,v in tags])
    ia=ka==kb
    ib=~ia
    unc=np.array([6 if k.startswith('s') or k in ('S','box','Q','R','tQ','tR','X','Z') else 3 for _,k,*_ in tags])
prepare()
def errors(x):
    cameras,dim=split(x)
    f=cameras[ix,6]
    mat=matrix(cameras[:,3:6])
    points=np.array(list(geometry(dim).values()))
    def view(ids):
        return (mat[ix]@(points[ids]-cameras[ix,:3])[...,None])[...,0]
    a=view(ka)
    b=view(kb)
    residual=a[:,:2]*f[:,None]/np.maximum(a[:,2:],.1)-uv
    n=np.cross(a[ib],b[ib])
    residual[ib,0]=(n[:,:2]*uv[ib]).sum(1)+n[:,2]*f[ib]
    residual[ib,0]/=np.maximum(np.linalg.norm(n[:,:2],axis=1),1e-8)
    residual[ib,1]=0
    return residual
def jacobian(x):
    # Camera blocks have disjoint residual rows
    jac=np.zeros((len(tags),2,len(x)))
    e=errors(x)
    for j in range(7):
        y=x.copy()
        y[j:280:7]+=1e-6
        jac[np.arange(len(tags)),:,ix*7+j]=(errors(y)-e)*1e6
    for j in range(280,len(x)):
        y=x.copy()
        y[j]+=1e-6
        jac[:,:,j]=(errors(y)-e)*1e6
    return np.vstack([(jac/unc[:,None,None]).reshape(-1,len(x)),np.diag(1/sigma)])
def loss(x):return np.r_[(errors(x)/unc[:,None]).ravel(),(x-initial)/sigma]
def report(x):
    cams,dim=split(x)
    err=np.linalg.norm(errors(x),axis=1)
    for i,c in enumerate(cams):
        print('%02d'%(i+1),np.round(c,2),round(err[ix==i].mean(),1),' '.join('%s:%.1f'%(tags[j][1],err[j]) for j in np.argsort(-err) if ix[j]==i and err[j]>6))
    print({k:round(float(v),4) for k,v in dim.items()})
def fit():
    x=initial.copy()
    if 'guided' in sys.argv:
        loaded=np.load(base/'prior.npz')
        ids=loaded['ids']
        prior=loaded['prior']
        x[:280]=prior.ravel()
        for k,val in dict(W=6.42,L=14,Y=2.92,I=4.55,J=9.53,post=1.83,notice=1.89,
             boardStart=4.84,boardWidth=4.19,Qx=4.48,Qz=3.37,Rx=4.53,Rz=10.36).items():
            x[280+keys.index(k)]=val
        seed=x[:280].reshape(-1,7)
        seed[ids]=prior[ids]
        seed[:,6]=[898 if i in (2,4,6,7,16,17,31,33,34,35,36,37) else 508 for i in range(1,41)]
        seed[24,3]=196
        initial[:280].reshape(-1,7)[ids]=prior[ids]
        initial[:280].reshape(-1,7)[:,6]=seed[:,6]
        sigma[:280].reshape(-1,7)[ids]=[.13,.12,.28,.8,.9,.9,4]
        sigma[:280].reshape(-1,7)[:,6]=np.where(seed[:,6]<700,1.8,10)
        sigma[:280].reshape(-1,7)[[10,35],:6]*=5
        initial[24*7+3]=196
        if 'polish' in sys.argv:
            old=np.load(base/'ceiling.npy')
            x[:280]=old[:280]
            for j in (7,11,12,18,22,32,36,37):
                seed[j-1]=prior[j-1]
            for j,k in enumerate(keys):
                if k.startswith(('o','seam','drop')):continue
                # Early work file lacked the last socket parameter.
                x[280+j]=old[280+j-(len(old)==len(x)-1 and j>keys.index('o11'))]
            seed[21]=[2.38,1.36,12.58,184,-10,.4,508]
            seed[36]=[2.76,1.9,4.9,130,6,-2,899]
            sigma[:280].reshape(-1,7)[:,6]=np.where(seed[:,6]<700,1.5,6)
            sigma[:280].reshape(-1,7)[31,:6]=[.06,.06,.12,1,1,1]
        initial[19*7]=5.9
        sigma[19*7]=.25
        initial[20*7]=5.9
        sigma[20*7]=.25
        sigma[280+keys.index('slope')]=.03
        sigma[280+keys.index('tilt')]=.03
        for j,(i,key,*_) in enumerate(tags):
            if key in ('beamW','beam'):unc[j]=6
            if i==12 and key=='sC':unc[j]=100
            if key.startswith('L'):unc[j]=5
            if key.startswith('o'):unc[j]=4
            if key in ('A','B','C','D','I','J'):unc[j]=6
    for scale in ([2,1.1] if 'polish' in sys.argv else [6,1.5]):
        res=least_squares(loss,x,jac=jacobian,loss='soft_l1',f_scale=scale,x_scale='jac',max_nfev=35,ftol=1e-6,verbose=1)
        x=res.x
        np.save(base/('polish.npy' if 'polish' in sys.argv else 'ceiling.npy' if 'guided' in sys.argv else 'solution.npy'),x)
    report(x)
    if 'guided' in sys.argv:
        from overlay import overlay
        overlay(x,False,True)
if __name__=='__main__':fit()
