"""Sparse structural bundle. Local coordinates (s,y,d) = (-x,y,-z)."""
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.optimize import least_squares
from pathlib import Path
base=Path('.work/sfm')
priors={}
def par(key,value,sigma):
    priors[key]=[value,sigma]
def geometry(x):
    def v(key,value,sigma):
        par(key,value,sigma)
        return x.get(key,value)
    W=v('W',6.5,1.5)
    L=v('L',14,3)
    Y=v('Y',2.8,.6)
    tilt=v('tilt',0,.08)
    slope=v('slope',0,.08)
    beam=v('beamZ',10.55,.5)
    step=v('rearStep',.22,.1)
    def ceiling(s,d):return Y+tilt*s/W+slope*d/L-(step if d>beam else 0)
    P={}
    for key,s,d in [('A',0,0),('B',W,0),('C',W,L),('D',0,L)]:
        P[key]=s,ceiling(s,d),d
        P[key.lower()]=s,0,d
    for key,dist in [('I',4.6),('J',9.3)]:
        d=v(key,dist,1.5)
        P[key]=W,ceiling(W,d),d
        P[key.lower()]=W,0,d
    post=v('post',1.9,.5)
    width=v('postWidth',.4,.12)
    depth=v('postDepth',.06,.04)
    for key,s in [('K',post+width/2),('N',post-width/2)]:
        P[key]=s,ceiling(s,L),L-depth
        P[key.lower()]=s,0,L-depth
    py=v('notice',1.8,.5)
    P['P']=post,py,L-depth
    for key,s,y in [('Pl',1,1),('Pr',-1,1),('pl',1,-1),('pr',-1,-1)]:
        P[key]=post+.1485*s,py+.105*y,L-depth
    door=v('door',1,.2)
    jamb=v('jamb',.13,.1)
    head=v('head',2.12,.22)
    for key,s in [('E',jamb),('F',door+jamb),('U',v('U',3.7,.6)),('V',v('V',5,.7))]:
        P[key]=s,head,0
        P[key.lower()]=s,0,0
        P['t'+key]=s,ceiling(s,0),0
    for index,s,d in [('A',.2,.55),('B',W-.45,.28),('C',W-1,.28),('D',.2,.6)]:
        front=index in 'AB'
        ds=v('speaker'+index,d,.3)
        ss=v('ss'+index,s if index in 'AD' else W-s,.25)
        if index in 'BC':ss=W-ss
        dd=ds if front else L-ds
        P['s'+index]=ss,ceiling(ss,dd)-v('speakerDrop',.22,.08),dd
    for key,d in [('Q',3.2),('R',10)]:
        s=v(key+'x',3,.8)
        z=v(key+'z',d,1.4)
        P[key]=s,ceiling(s,z)-v(key+'drop',.55,.2),z
        P['t'+key]=s,ceiling(s,z),z
    db=v('boardStart',4.5,1)
    wb=v('boardWidth',4,.8)
    yb=v('boardY',.85,.2)
    hb=v('boardHeight',1,.2)
    for key,d in [('G',db),('M',db+wb/2),('H',db+wb)]:
        P[key]=.035,yb+hb,d
        P[key.lower()]=.035,yb,d
    for key,d in [('X',3),('Z',9.7)]:
        pos=v('ac'+key,d,1.5)
        w=v('acWidth',1.1,.2)
        drop=v('acDrop',.34,.13)
        h=v('acH',.32,.08)
        proj=v('acDepth',.25,.07)
        for side,k in [('l',1),('r',-1)]:
            z=pos+w*k/2
            for level,l in [('t',1),('b',-1)]:
                P[key+side+level]=proj,ceiling(0,z)-drop+h*l/2,z
        P[key]=proj,ceiling(0,pos)-drop,pos
    for key,d in enumerate([1,3,4,5,6,7,8,9,10,11,12,13.4]):
        P['o'+str(key)]=.008,v('outletY',.36,.08),v('o'+str(key),d,.75)
    P['S']=.19,v('shelfY',.82,.15),v('shelfZ',8.55,1.)
    P['box']=.22,v('boxY',1,.25),L-v('boxZ',.4,.25)
    P['sw']=.04,v('switchY',1.1,.2),v('switchZ',.3,.2)
    P['sign']=.004,v('signY',1.5,.2),v('signZ',.6,.3)
    P['beam']=0,ceiling(0,beam)-step,beam
    P['beamW']=W,P['beam'][1]+tilt,beam
    for i,dist in enumerate([.55,2.05,3.55,5.05,6.55,8.05,9.55,10.65,12.65]):
        d=v('tray'+str(i),dist,1.2)
        y=Y+slope*d/L-(step if i>6 else 0)-v('drop'+str(i),.1,.05)
        P['L'+str(i)]=0,y,d
        P['W'+str(i)]=W,y+tilt,d
    for i in range(2,6):
        d=v('seam'+str(i),1.3+i*1.5,.4)
        P['s'+str(i)]=0,ceiling(0,d),d
        P['w'+str(i)]=W,ceiling(W,d),d
    return P

def matrix(angles):
    # yaw towards windows, pitch upwards, roll about the optical axis
    yaw,pitch,roll=np.radians(angles.T)
    a,b=np.sin(yaw),np.cos(yaw)
    r=np.stack([-b,0*a,a],1)
    f=np.stack([a,0*a,b],1)
    down=np.cross(f,r)
    return Rotation.from_euler('ZX',np.column_stack([roll,-pitch])).as_matrix() @ np.stack([r,down,f],1)
