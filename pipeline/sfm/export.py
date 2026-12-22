"""Last camera-only refinement and export to three.js."""
from fit import *
from overlay import overlay
import json

def camera_fit(x):
    cameras,dim=split(x)
    points=geometry(dim)
    # p33 is probably the centre fastener of the left panel (the wall is repetitive).
    G,H=points['g'],points['h']
    points['mount']=G[0],G[1]+.045,G[2]+.75*(H[2]-G[2])
    points['left']=.008,dim['outletY']+.055,dim['o6']+.055
    points['right']=.008,dim['outletY']-.055,dim['o6']-.055
    points['bottomW']=dim['W'],points['beamW'][1],dim['L']
    out=[]
    for i,row in enumerate(cameras):
        obs=list(data[i][1])
        if i==32:obs.extend([('mount',349,419),('left',405,818),('right',495,897)])
        if i==35:obs.extend([('beamW-bottomW',432,612),('beamW-bottomW',887,665)])
        # Fixed radial coefficients recovered in the component facing the brick wall.
        normal=i+1 in (2,4,6,7,11,16,17,31,32,33,34,35,36,37)
        k1,k2=(.10432126,-.14565952) if normal else (-.00056527,-.00044239)
        f0=893.501 if normal else 507.729
        seed=row.copy()
        if i==6:seed[:6]=[.57,1.38,2.47,.8,-7.9,-.45]
        seed[-1]=f0
        if i==35:seed[-1]=row[-1]
        pts=np.array([points[k.split('-')[0]] for k,_,_ in obs])
        end=np.array([points[k.split('-')[-1]] for k,_,_ in obs])
        uv0=np.array([[u-480,v-640] for _,u,v in obs])
        mask=np.array(['-' in k for k,_,_ in obs])
        fprior=18 if normal else 3
        if i in (10,31,35,36):fprior=300
        weight=np.array([2 if k in ('box','S','X','Z','sA','sB','sC','sD') or k.startswith('L') else 1 for k,_,_ in obs])
        if i==36:weight[:]=1
        def residual(q):
            f=q[6]
            m=matrix(q[None,3:6])[0]
            a=(pts-q[:3])@m.T
            b=(end-q[:3])@m.T
            pred=a[:,:2]/np.maximum(a[:,2:],.05)
            rr=np.minimum((pred**2).sum(1),1.5)
            e=pred*(f*(1+k1*rr+k2*rr**2))[:,None]-uv0
            n=np.cross(a[mask],b[mask])
            rr=(uv0[mask]**2).sum(1)/(f*f)
            e[mask,0]=((n[:,:2]*uv0[mask]).sum(1)+n[:,2]*f*(1+k1*rr+k2*rr**2))/np.maximum(np.linalg.norm(n[:,:2],axis=1),1e-8)
            e[mask,1]=0
            return e
        def func(q):
            return np.r_[(residual(q)/weight[:,None]).ravel(),(q-seed)/[.06,.04,.07,.65,.65,.5,fprior/4]]
        if i in (10,31,35,36):
            def func(q):
                return np.r_[(residual(q)/weight[:,None]).ravel(),(q-seed)/[.22,.1,.22,2,2,2,fprior/4]]
        q=least_squares(func,seed,loss='soft_l1',f_scale=4,max_nfev=80,x_scale='jac').x
        cameras[i]=q
        err=np.linalg.norm(residual(q),axis=1)
        avg=err.mean()
        print('%02d'%(i+1),q.round(2),round(avg,2),[(k,round(float(e),1)) for (k,*_),e in zip(obs,err) if e>20])
        cc=np.diag([-1,1,-1])@matrix(q[None,3:6])[0].T@np.diag([1,-1,-1])
        quat=Rotation.from_matrix(cc).as_quat()
        confidence='low' if i+1 in (11,33,36,37) or avg>12 else ('medium' if avg>6 or len(obs)<10 else 'high')
        out.append(dict(id=f'p{i+1:02d}',width=960,height=1280,model='RADIAL',params=[round(q[6],5),480,640,k1,k2],
            position=(q[:3]*[-1,1,-1]).round(6).tolist(),quaternion=quat.round(9).tolist(),vfov=round(float(np.degrees(2*np.arctan(640/q[6]))),5),
            reprojErrorPx=round(float(avg),3),controlCount=len(obs),medianErrorPx=round(float(np.median(err)),3),confidence=confidence))
    return out
if __name__=='__main__':
    x=np.load(base/'polish.npy')
    out=camera_fit(x)
    np.save(base/'final.npy',x)
    (base/'camera-fit.json').write_text(json.dumps(out,indent=2))
    print('mean',np.mean([a['reprojErrorPx'] for a in out]),'median',np.median([a['reprojErrorPx'] for a in out]))
    from sample import samples
    samples(x)
    overlay(x,False,True)
