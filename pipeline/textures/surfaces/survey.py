"""Projection into distorted photographs and metric coordinates. All RGB arrays are sRGB."""
import os
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):
    os.environ[k]='1'
import json
import time
from pathlib import Path
import numpy as np
import cv2 as cv
from scipy.spatial.transform import Rotation
cv.setNumThreads(2)
work=Path('.work/superficies')
work.mkdir(exist_ok=True,parents=True)
assets=Path('assets/surfaces')
def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def photo_id(i):return f'p{i:02d}'
hd=read('reference/photos-hd/index.json')
cams={int(c['id'][1:]):c for c in read('data/cameras.json')}
spec=read('data/room.spec.json')['room']
m={k:v['value'] for k,v in read('data/measurements.json')['measurements'].items()}
W,L,H=[m.get(k,spec[key]) for k,key in zip('WLY',['width','length','height'])]
B=m['height.brickWhite']-m['brickBeamHeight']
bw,bh,joint=[m['brick'+k] for k in ('Width','Height','Joint')]
def photo(i):
    key=photo_id(i)
    assert hd[key]['scaleFromLow']*cams[i]['width']==hd[key]['width']
    return cv.cvtColor(cv.imread('reference/photos-hd/'+key+'.jpg'),cv.COLOR_BGR2RGB)
def byte(a):return np.clip(a+.5,0,255).astype('uint8') if a.dtype!=np.uint8 else a
def save(path,a):
    a=byte(a)
    path=Path(path);part=path.with_name('.part-'+path.name)  # others read these files at any time
    assert cv.imwrite(str(part),cv.cvtColor(a,cv.COLOR_RGB2BGR) if a.ndim==3 else a)
    for _ in range(50):
        try:return os.replace(part,path)
        except PermissionError:time.sleep(.2)
    raise PermissionError(path)
def small(a,w):
    return cv.resize(a,(w,round(a.shape[0]*w/a.shape[1])),interpolation=cv.INTER_AREA)
def rot(i):return (Rotation.from_quat(cams[i]['quaternion']).as_matrix()@[ [1,0,0],[0,-1,0],[0,0,-1] ]).astype('f')
def xyz(name,u,v):
    if name=='brick':return W*(u-1),B*(1-v),-L
    if name=='floor':return W*(u-1),0,L*(v-1)
    if name=='ceiling':
        return W*(u-1),H+m['tilt']*(1-u)+m['slope']*(1-v)-m['rearStep']*(L*(1-v)>m['beamZ']),L*(v-1)
    if name=='wall':return 0,H*(1-v),L*(u-1)
def project(i,name,u,v):
    f,cx,cy,k1,k2=cams[i]['params']
    p=cams[i]['position']
    d=[a-b for a,b in zip(xyz(name,u,v),p)]
    a,b,z=(sum(t*s for t,s in zip(d,col)) for col in rot(i).T)
    x,y=a/np.maximum(.001,z),b/np.maximum(.001,z)
    r2=np.minimum(3,x*x+y*y)
    lens=f*(1+k1*r2+k2*r2**2)
    valid=(z>0)&(r2<(1.18 if f>700 else 2.7))
    depth=np.sqrt(sum(q*q for q in d))
    incidence=np.abs(d[{'floor':1,'wall':0,'brick':2,'ceiling':1}[name]])/depth
    weight=incidence**2*f/depth/(cams[i]['reprojErrorPx']+2)
    return np.where(valid,cx+x*lens,-1).astype('f'),(cy+y*lens).astype('f'),weight.astype('f')
def sample(im,i,name,w,h,y0=0,y1=None):
    u=(np.arange(w,dtype='f')[None,:]+.5)/w
    v=(np.arange(y0,y1 or h,dtype='f')[:,None]+.5)/h
    x,y,weight=project(i,name,u,v)
    scale=hd[photo_id(i)]['scaleFromLow']
    return cv.remap(im,x*scale,y*scale,cv.INTER_LINEAR),x,y,weight

