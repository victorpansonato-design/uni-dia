"""Register the largest connected component using a robust similarity."""
from fit import *
import pycolmap as p
def align(x):
    cams,dim=split(x)
    r=p.Reconstruction(base/'refine/0')
    ims={int(a.name[7:9])-1:a for a in r.images.values() if a.name.startswith('photo')}
    ids=sorted(ims)
    xyz=np.array([ims[i].projection_center() for i in ids])
    m=np.array([ims[i].cam_from_world().rotation.matrix() for i in ids])
    mat=matrix(cams[:,3:6])
    rot=(mat[8].T@ims[8].cam_from_world().rotation.matrix())
    target=cams[ids,:3]
    pos=xyz@rot.T
    scale=np.sum((pos-pos.mean(0))*(target-target.mean(0)))/np.sum((pos-pos.mean(0))**2)
    def convert(params):
        rr=Rotation.from_rotvec(params[:3]).as_matrix()@rot
        return (xyz@rr.T)*params[3]+params[4:],m@rr.T
    def resid(params):
        pos,ms=convert(params)
        return np.r_[((pos-target)/[.3,.14,.3]).ravel(),Rotation.from_matrix(ms@mat[ids].transpose(0,2,1)).as_rotvec().ravel()/.023]
    fit=least_squares(resid,np.r_[np.zeros(3),scale,(target-scale*pos).mean(0)],loss='soft_l1')
    ps,ms=convert(fit.x)
    prior=cams.copy()
    for i,mm,cc in zip(ids,ms,ps):
        prior[i,:3]=cc
        prior[i,3:6]=np.degrees([np.arctan2(mm[2,0],mm[2,2]),np.arcsin(mm[2,1]),np.arctan2(mm[0,1],-mm[1,1])])
        prior[i,6]=ims[i].camera.focal_length
    return ids,prior
if __name__=='__main__':
    ids,prior=align(np.load(base/'solution.npy'))
    for i in ids:print(i+1,prior[i].round(2))
    np.savez(base/'prior.npz',ids=ids,prior=prior)
