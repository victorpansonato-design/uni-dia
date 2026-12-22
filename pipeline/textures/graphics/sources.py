"""Local JPEGs, keeping all coordinates and calibration in the 960 px system."""
from pathlib import Path
import cv2 as cv
import json

folder=Path("reference/photos-hd")
catalog=json.loads((folder/"index.json").read_text("utf8")) if (folder/"index.json").exists() else {}


def photo(n):
    name=f"p{n:02}"
    if name in catalog:
        return cv.imread(str(folder/(name+".jpg"))), catalog[name]["scaleFromLow"]
    return cv.imread(f"reference/photos/{name}.jpg"),1.


def low(n):
    image,_=photo(n)
    return cv.resize(image,(960,1280),interpolation=cv.INTER_AREA)


cameras={c["id"]:c for c in json.loads(Path("data/cameras.json").read_text("utf8"))}


def project(n,points):
    """World metres (..., 3) to pixels in the 960 px system, COLMAP RADIAL model."""
    import numpy as np
    camera=cameras[f"p{n:02}"]
    f,cx,cy,k1,k2=camera["params"]
    x,y,z,w=camera["quaternion"]
    rotation=np.array([[1-2*(y*y+z*z),2*(x*y-z*w),2*(x*z+y*w)],
                       [2*(x*y+z*w),1-2*(x*x+z*z),2*(y*z-x*w)],
                       [2*(x*z-y*w),2*(y*z+x*w),1-2*(x*x+y*y)]])
    local=(np.asarray(points,float)-camera["position"])@rotation
    u,v=local[...,0]/-local[...,2],-local[...,1]/-local[...,2]
    r=u*u+v*v
    d=1+k1*r+k2*r*r
    return np.stack([f*u*d+cx,f*v*d+cy],-1)


_measured=json.loads(Path("data/measurements.json").read_text("utf8"))
# Hand traces were made in the fit frame, before the absolute scale: world = FIT * fit.
FIT=_measured["scale"]["factor"] if _measured["scale"]["applied"] else 1.


def ray(n,u,v):
    """Camera centre and world direction through a pixel of the 960 px system."""
    import numpy as np
    camera=cameras[f"p{n:02}"]
    f,cx,cy,k1,k2=camera["params"]
    a,b=(u-cx)/f,(v-cy)/f
    x,y=a,b
    for _ in range(20):
        r=x*x+y*y
        d=1+k1*r+k2*r*r
        x,y=a/d,b/d
    origin=np.array(camera["position"])
    qx,qy,qz,qw=camera["quaternion"]
    rotation=np.array([[1-2*(qy*qy+qz*qz),2*(qx*qy-qz*qw),2*(qx*qz+qy*qw)],
                       [2*(qx*qy+qz*qw),1-2*(qx*qx+qz*qz),2*(qy*qz-qx*qw)],
                       [2*(qx*qz-qy*qw),2*(qy*qz+qx*qw),1-2*(qx*qx+qy*qy)]])
    return origin,rotation@np.array([x,-y,-1.])


def on_plane(n,pixel,axis,value):
    origin,direction=ray(n,*pixel)
    return origin+direction*(value-origin[axis])/direction[axis]


def span(n,quad,axis,value):
    """Width and height in metres of a photo quad (clockwise from upper left) lying on a plane."""
    import numpy as np
    p=[on_plane(n,pixel,axis,value) for pixel in np.reshape(quad,(4,2))]
    return [float(np.linalg.norm(p[1]-p[0])+np.linalg.norm(p[2]-p[3]))/2,
            float(np.linalg.norm(p[3]-p[0])+np.linalg.norm(p[2]-p[1]))/2]
