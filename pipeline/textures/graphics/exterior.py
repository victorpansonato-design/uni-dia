"""Metric projection of cleaned exterior plates. Run from project root."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="2"
import json
from pathlib import Path
import cv2 as cv
import numpy as np
from scipy.spatial.transform import Rotation
from sources import photo,low,FIT
import corridor

cv.setNumThreads(3)
work, out = Path(".work/graficos"), Path("assets/exterior")
for folder in work, out:
    folder.mkdir(parents=True,exist_ok=True)
cams={int(c["id"][1:]): c for c in json.loads(Path("data/cameras.json").read_text("utf8"))}
m=json.loads(Path("data/measurements.json").read_text("utf8"))["values"]
W,I,J,L,H=[m[x] for x in ("W","I","J","L","Y")]


def camera(n):
    c=cams[n]
    f,u,v,a,b=c["params"]
    return (np.array(c["position"]),Rotation.from_quat(c["quaternion"]).as_matrix(),
        np.array([[f,0,u],[0,f,v],[0,0,1.]]),np.array([a,b,0.,0.,0.]))


def ray(n,x,y):
    pos,r,k,d=camera(n)
    xy=cv.undistortPoints(np.float64([[[x,y]]]),k,d).ravel()
    return pos,r@np.array([xy[0],-xy[1],-1.])


def hit(n,x,y,axis,plane):
    p,v=ray(n,x,y)
    return p+v*(plane-p[axis])/v[axis]


def warp(n,axis,distance,left,top,width,height,ppm):
    # U+ in texture is -Z on the window wall, -X in the corridor.
    p,r,k,d=camera(n)
    rows,columns=round(height*ppm),round(width*ppm)
    y,x=np.mgrid[:rows,:columns].astype(np.float32)/ppm
    world=[-W-distance,top-y,-left-x] if axis==0 else [-left-x,top-y,distance]
    a,b,c=[sum((world[i]-p[i].item())*float(r[i,j]) for i in range(3)) for j in range(3)]
    denom=np.maximum(-c,0.01)
    a,b=a/denom,-b/denom
    t=np.minimum(a*a+b*b,1.25 if k[0,0]>700 else 2.6)
    f=float(k[0,0])*(1+float(d[0])*t+float(d[1])*t*t)
    img,scale=photo(n)
    return cv.remap(img,np.float32((a*f+float(k[0,2]))*scale),np.float32((b*f+float(k[1,2]))*scale),cv.INTER_CUBIC)


def triangulate(picks):
    normal=np.zeros((3,3))
    rhs=np.zeros(3)
    for pick in picks:
        p,v=ray(*pick)
        mat=np.eye(3)-np.outer(v,v)/np.dot(v,v)
        normal+=mat
        rhs+=mat@p
    return np.linalg.solve(normal,rhs)


# Working coordinates at 100 px/m. Explicit masks are on the rectified plates,
# not on the source JPEGs. Gaps are filled before compositing to avoid halos.
def remove(img,polygons,lines):
    if len(lines)>1:
        for line in lines:
            img=remove(img,[],[line])
        return img
    original=img
    (x,y,x2,y2,w),=lines
    a,b=max(0,min(x,x2)-w*2),max(0,min(y,y2)-w*2)
    img=img[b:max(y,y2)+2*w,a:max(x,x2)+2*w]
    lines=[(x-a,y-b,x2-a,y2-b,w)]
    if x2-x>3*w and w>=18:
        # Remove broad occlusions as a seam. Redistribute missing height
        # across neighboring rows so poles and fa?ades don't smear into bands.
        a0,b0=x-a,y-b
        xx,yy=np.meshgrid(np.arange(img.shape[1]),np.arange(img.shape[0]))
        delta=yy-b0-(xx-a0)*(y2-y)/(x2-x)
        amt=np.maximum(1-abs(delta)/(1.9*w),0)**1.4
        off=(.54*w+1)*amt
        up=cv.remap(img,np.float32(xx),np.float32(yy-off),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        down=cv.remap(img,np.float32(xx),np.float32(yy+off),cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
        ratio=np.clip(.5+.16*delta,0,1)[:,:,None]
        img[:]=up*(1-ratio)+down*ratio
        return original
    mask=np.zeros(img.shape[:2],np.uint8)
    for points in polygons:
        cv.fillPoly(mask,[np.int32(points).reshape(-1,2)],255)
    for x,y,x2,y2,w in lines:
        cv.line(mask,(x,y),(x2,y2),255,w)
    # Interpolate along the shorter span, keeping continuous supports vertical.
    yy,xx=np.nonzero(mask)
    values=[]
    weights=[]
    for axis in [0,1]:
        coords=np.indices(mask.shape,dtype=np.int32)[axis]
        lo=np.maximum.accumulate(np.where(mask,-1,coords),axis=axis)[yy,xx]
        hi=np.flip(np.minimum.accumulate(np.flip(np.where(mask,mask.shape[axis],coords),axis),axis=axis),axis)[yy,xx]
        lo=lo.clip(0,mask.shape[axis]-1)
        hi=hi.clip(0,mask.shape[axis]-1)
        delta=np.maximum(hi-lo,1)
        ratio=(((xx if axis else yy)-lo)/delta)[:,None]
        def sample(v):
            return img[yy,v] if axis else img[v,xx]
        values.append(sample(lo)*(1-ratio)+sample(hi)*ratio)
        weights.append(1/delta[:,None]**4.)
    img[yy,xx]=(values[0]*weights[0]+values[1]*weights[1])/(weights[0]+weights[1])
    if w>7:
        y0,y1=max(0,yy.min()-w),yy.max()+w
        x0,x1=max(0,xx.min()-w),xx.max()+w
        s=img[y0:y1,x0:x1]
        blend=cv.GaussianBlur(mask[y0:y1,x0:x1],(0,0),w*.14)[:,:,None]/255.
        smooth=cv.GaussianBlur(s,(0,0),sigmaX=w*.046,sigmaY=w*.13)
        s[:]=s*(1-blend)+smooth*blend
    return original


def contrast(img,offset,gain):
    return np.clip((img.astype(np.float32)-offset)*gain,0,255)


def patch(canvas,source,crop,dest=None,fade=(0,0,0,0)):
    u,v,r,b=crop
    x,y,s,t=dest or crop
    tile=cv.resize(source[v:b,u:r],(s-x,t-y),interpolation=cv.INTER_CUBIC)
    j,i=np.mgrid[:t-y,:s-x]
    a=np.ones_like(i,np.float32)
    for dist,size in zip([i,j,s-x-i-1,t-y-j-1],fade):
        if size:
            a=np.minimum(a,dist/size)
    canvas[y:t,x:s]=canvas[y:t,x:s]*(1-a[:,:,None])+tile*a[:,:,None]


def glass(n):
    return warp(n,0,3.4*FIT,-3*FIT,4.2*FIT,21*FIT,5.6*FIT,100/FIT)


# Plate coordinates below are at 100 px per fit unit; S is the working size, close to what p36 and p37 resolve.
S=3
RANGE={36:(1440,2100),39:(690,1475),26:(100,712),37:(180,432)}          # plate columns read from each photo
ROWS={36:(126,428),39:(126,386),26:(102,372),37:(118,426)}              # rows with view, between head rail and desks


def lin(s):
    s=np.asarray(s,np.float32)/255
    return np.where(s<=.04045,s/12.92,((s+.055)/1.055)**2.4).astype(np.float32)


def srgb(l):
    l=np.clip(l,0,1)
    return (np.where(l<=.0031308,l*12.92,1.055*l**(1/2.4)-.055)*255).astype(np.float32)


def seen(n):
    """Photo on the backdrop plane, in linear light, with the weave of the shade smoothed."""
    a,b=RANGE[n]
    img=warp(n,0,3.4*FIT,(-3+a/100)*FIT,4.2*FIT,(b-a)/100*FIT,5.6*FIT,100*S/FIT)
    return lin(cv.addWeighted(cv.fastNlMeansDenoisingColored(img,None,5,9,5,15),.65,cv.GaussianBlur(img,(0,0),1.1),.35,0))


def unveil(img,n,columns,q=2.5,window=130,fixed=None,white=.86,dark=.035):
    """Takes the cloth out. Per channel, seen = transmission * outside + veil: the deepest shade in the neighbourhood
    (under wagons, trunks, awning) gives the veil, the brightest cloud or wall of the photo the transmission."""
    a=RANGE[n][0];y0,y1=[v*S for v in ROWS[n]]
    small=img[y0:y1:4,::4]
    at=np.arange(columns[0]+20,columns[1],40)
    clear=lambda l,r:small[:,max(0,int((l-a)*S/4)):int((r-a)*S/4)].reshape(-1,3)
    low=np.array([np.percentile(clear(max(columns[0],x-window),min(columns[1],x+window)),q,0) for x in at])
    low=np.stack([np.convolve(np.pad(low[:,c],2,'edge'),np.array([1,2,3,2,1])/9,'valid') for c in range(3)],1)
    high=np.percentile(clear(*columns),98.7,0)
    if fixed:low,high=np.repeat(lin(fixed[0][::-1])[None],len(at),0),lin(fixed[1][::-1])
    u=np.arange(img.shape[1])/S+a
    veil=np.stack([np.interp(u,at,low[:,c]) for c in range(3)],1)[None].astype(np.float32)
    out=(img-veil)/(high-veil)*(white-dark)+dark
    out=np.where(out>.75,.75+.25*(1-np.exp(-(out-.75)/.25)),out)     # shoulder for clouds and pavement
    return np.where(out<.03,.03*np.exp((out-.03)/.03),out).astype(np.float32)


def close(img,x0,x1,top,bottom,split=.5,reach=1.3,feather=(0,0)):
    """Rows hidden by a bar: the picture above and below is drawn out to meet, softly, at `split`. top/bottom are (left, right) heights."""
    x0,x1=[int(v*S) for v in (x0,x1)]
    x0,x1=max(0,x0),min(img.shape[1],x1)
    t=np.linspace(0,1,x1-x0,dtype=np.float32)[None]
    a,b=[(p[0]*(1-t)+p[1]*t)*S for p in (top,bottom)]
    h=b-a;d=.2*h
    y=np.arange(img.shape[0],dtype=np.float32)[:,None]
    mid,up,down=a+h*split,a-h*reach*min(1,split/(1-split)),b+h*reach*min(1,(1-split)/split)
    xx=np.float32(np.broadcast_to(np.arange(x0,x1,dtype=np.float32)[None],(img.shape[0],x1-x0)))
    over=np.where(y>up,up+(y-up)*(a-up)/(mid+d-up),y);under=np.where(y<down,down-(down-y)*(down-b)/(down-mid+d),y)
    A,B=[cv.remap(img,xx,np.float32(m_),cv.INTER_LINEAR) for m_ in (over,under)]
    w=np.clip((y-mid+d)/(2*d),0,1);w=(w*w*(3-2*w))[...,None]
    fill=A*(1-w)+B*w
    x=np.arange(x1-x0);f=np.ones(x1-x0,np.float32)
    if feather[0]:f*=np.clip(x/(feather[0]*S),0,1)
    if feather[1]:f*=np.clip((x1-x0-1-x)/(feather[1]*S),0,1)
    f=f[None,:,None]
    img[:,x0:x1]=img[:,x0:x1]*(1-f)+fill*f


def slit(img,x_top,x_bottom,y0,y1,width):
    """Columns hidden by a cord or a gap between shades: both sides are folded in and cross-faded."""
    y=np.arange(int(y0*S),int(y1*S))
    c=(x_top+(x_bottom-x_top)*(y/S-y0)/(y1-y0))*S
    n=int(np.ceil(width*S/2));old=img[y].copy();rows=np.arange(len(y));last=img.shape[1]-1
    for k in range(-n,n+1):
        t=(k+n)/(2*n);t=t*t*(3-2*t)
        at=lambda v:np.clip(np.floor(c+v+.5).astype(int),0,last)
        img[y,at(k)]=old[rows,at(-2*n-1-k)]*(1-t)+old[rows,at(2*n+1-k)]*t


def erase(img,boxes,o):
    """Small fittings of the window (glass clamps, specks), painted over from their surroundings."""
    for x,y,w,h in boxes:
        a,b,c,d=[int(v*S) for v in (max(0,x-o-9),x-o+w+9,y-9,y+h+9)]
        tile=np.uint8(srgb(img[c:d,a:b]));mask=np.zeros(tile.shape[:2],np.uint8);mask[9*S:(9+h)*S,int((x-o)*S)-a:int((x-o+w)*S)-a]=255
        img[c:d,a:b]=np.where(mask[...,None]>0,lin(cv.inpaint(tile,mask,4*S,cv.INPAINT_TELEA)),img[c:d,a:b])


def lay(pano,img,x0,fade,y0=0,y1=560,edge=(0,0)):
    """Places a picture at plate column x0, fading in on the left and right over `fade` columns."""
    X=int(x0*S);h,w=img.shape[:2]
    x=np.arange(w,dtype=np.float32);y=np.arange(h,dtype=np.float32)[:,None]
    a=np.ones((h,w),np.float32)
    if fade[0]:a*=np.clip(x/(fade[0]*S),0,1)
    if fade[1]:a*=np.clip((w-1-x)/(fade[1]*S),0,1)
    if y0:a*=np.clip((y-y0*S)/(edge[0]*S),0,1)
    if y1<560:a*=np.clip((y1*S-y)/(edge[1]*S),0,1)
    a=(a*a*(3-2*a))[...,None]
    lo,hi=max(0,X),min(pano.shape[1],X+w)
    pano[:,lo:hi]=pano[:,lo:hi]*(1-a[:,lo-X:hi-X])+img[:,lo-X:hi-X]*a[:,lo-X:hi-X]


def fold(img,x0,x1,pivot,span,y0=0,y1=560):
    """Columns with no view take their neighbours, folded at `pivot` (going back and forth within `span` columns)."""
    a,b=[int(v*S) for v in (x0,x1)];X=np.arange(a,b);d=np.abs(X-pivot*S);n=abs(span)*S
    d=n-np.abs(d%(2*n)-n)
    src=np.clip(np.round(pivot*S+np.sign(span)*d).astype(int),0,img.shape[1]-1)
    c,d=int(y0*S),int(y1*S);f=np.ones((d-c,1,1),np.float32)
    if y0:f[:5*S,0,0]=np.linspace(0,1,5*S)
    img[c:d,a:b]=img[c:d,a:b]*(1-f)+img[c:d][:,src]*f


def windows():
    pano=np.zeros((560*S,2100*S,3),np.float32)
    # J2, from p39: gaps between shades and cords bridged, window transom and vinyl bands closed.
    img=seen(39);o=690
    for x,x2,y,y2,w in ((1050.5,1050.5,90,404,22),(1240,1238,90,396,15),(927,925,196,392,5),(975,975,150,286,5),(1116,1116,116,180,5),(1185,1185,200,306,5),(1251,1251,116,180,5)):slit(img,x-o,x2-o,y,y2,w)
    erase(img,((830,141,24,14),(966,138,22,16),(1104,137,24,15),(1238,135,26,16)),o)
    close(img,0,1390-o,(181,172),(202,198));close(img,0,1390-o,(326,315),(352,347),.45)
    # the lower left corner is outside the photo
    y=np.arange(img.shape[0]);X=np.arange(img.shape[1])
    edge=(np.interp(y/S,[0,215,240,415],[706,706,708,776])-o)*S
    near=np.stack([img[k,int(e):int(e)+80*S].mean(0) for k,e in zip(y,edge)])
    calm=np.stack([np.convolve(np.pad(near[:,c],18,'edge'),np.ones(37)/37,'valid') for c in range(3)],1)[:,None]
    f=np.clip((X[None]-edge[:,None])/(8*S),0,1)[...,None];img=img*f+calm*(1-f)
    img=np.float32(unveil(img,39,(712,1370),12,110))
    # p36 stands closer and shows the wagons 20 rows lower: p39 is sheared to meet it
    drop=np.interp(X/S+o,[1180,1372],[0,20])[None]*S
    mid=cv.remap(img,np.float32(np.broadcast_to(X[None],img.shape[:2])),np.float32(y[:,None]-drop),cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    # J3, from p36
    img=seen(36);o=1440
    for x,x2,y,y2,w in ((1785,1782,90,460,15),(1462,1462,104,176,5),(1465,1466,188,345,5),(1608.5,1608.5,108,178,5),(1612.5,1617,192,440,5),(1763,1763,112,182,5),
                        (1768,1771,196,440,5),(1925.5,1926,124,186,5),(1929.5,1935,202,470,5)):slit(img,x-o,x2-o,y,y2,w)
    erase(img,((1450,127,24,15),(1588,130,33,17),(1590,103,20,15),(1749,132,29,17),(1911,123,29,29),(1884,140,8,10),(1507,122,6,8)),o)
    close(img,0,2100-o,(172,190),(193,208))
    close(img,0,2100-o,(337,364),(364,393),.5)
    # vinyl logo: the red wagon runs on to its corner at 1631, the dark one beyond it down to its frame
    close(img,1631-o,1822-o,(318,320),(379,384),.72,.7,(0,8))
    fold(img,1566-o,1631-o,1566-o,-38,316,380)
    fold(img,2018-o,2100-o,2018-o,-90)
    k=int((2018-o)*S);soft=cv.GaussianBlur(img[:,k:],(0,0),sigmaX=5*S,sigmaY=2*S);f=np.clip(np.arange(soft.shape[1])/(14*S),0,1)[None,:,None];img[:,k:]=img[:,k:]*(1-f)+soft*f
    # window frame and pier between the two photos: the dark wagon runs on behind them
    img=unveil(img,36,(1464,2016),9,100)
    left=np.zeros((img.shape[0],100*S,3),np.float32);pivot=1470-o
    img=np.hstack([left,img]);X=np.arange((100+pivot)*S);src=(100+pivot)*S+((100+pivot)*S-X)*.5
    plain=np.round((100+pivot)*S-((100+pivot)*S-X)*.07).astype(int)     # plain end of the wagon; the trees above it are folded
    f=np.clip((np.arange(img.shape[0])/S-243)/5,0,1)[:,None,None]
    img[:,X]=img[:,np.round(src).astype(int)]*(1-f)+img[:,plain]*f;right=img
    # J1: p26 for the right part
    img=seen(26);o=100
    for x,x2,y,y2,w in ((269.5,271,86,410,25),(287.5,286,86,284,5),(287,286,332,400,5),(424.5,423,90,284,6),(423,422,326,378,6),(561,560,90,378,5),(638,638,90,150,4)):slit(img,x-o,x2-o,y,y2,w)
    close(img,0,712-o,(150,154),(174,178));close(img,0,712-o,(297,299),(322,323),.5)
    close(img,248-o,492-o,(277,277),(330,334),.72,.7,(6,24))           # logo; the dark car's roof is assumed level with its visible flank
    town=unveil(img,26,(108,694),4,300)
    # and p37 for the slope, the arches and the steps, set on p26's geometry (arches, kerb and lawn edge matched)
    img=seen(37);o=180
    for x,x2,y,y2,w in ((209,202,112,470,5),(352,346,112,470,5)):slit(img,x-o,x2-o,y,y2,w)
    close(img,196-o,212-o,(374,374),(386,386));close(img,340-o,354-o,(369,369),(378,378))
    close(img,0,432-o,(181,180),(201,200));close(img,390-o,432-o,(338,338),(364,364));close(img,0,398-o,(314,314),(373,373),.3,.7,(0,4))
    fold(img,424-o,432-o,424-o,-20,300,460)
    img=unveil(img,37,(190,422),fixed=((138,138,130),(232,224,214)))   # asphalt taken as neutral: this view has no black nor white
    s,sy=.85,1.05
    at=lambda x:200+s*(x-420)
    h,w=560*S,int((at(404)-at(190))*S);x,y=np.meshgrid(np.arange(w,dtype=np.float32),np.arange(h,dtype=np.float32))
    slope=cv.remap(img,(x/s+(190-o)*S),((y/S-152)/sy+165)*S,cv.INTER_LINEAR,borderMode=cv.BORDER_REPLICATE)
    lay(pano,town,100,(0,0));lay(pano,slope,at(190),(0,30))
    fold(pano,0,at(190)+2,at(190)+2,40)
    fold(pano,692,712,692,-20)
    lay(pano,mid,700-10,(24,0));lay(pano,right[:,24*S:],1364,(20,0))
    return finish(pano)


# Last clear row above the desks, and first below the shade's head rail, along the plate.
FLOOR=[(0,424),(146,424),(160,372),(470,372),(500,372),(600,374),(700,396),(860,396),(900,392),(1010,392),(1230,388),(1270,392),(1370,400),(1440,408),(1500,412),(1600,424),(1830,436),(1990,440),(2100,430)]
HEAD=[(0,116),(180,116),(200,104),(700,104),(715,128),(1370,128),(1440,122),(1870,122),(1880,130),(1975,130),(1985,122),(2100,122)]


def finish(pano):
    h,w=pano.shape[:2]
    x=np.arange(w)/S;y=np.arange(h,dtype=np.float32)[:,None]/S
    floor=np.interp(x,*zip(*FLOOR))[None];head=np.interp(x,*zip(*HEAD))[None]
    cols=np.arange(w)
    def band(row,size):
        rows=[(np.clip((row[0]+d)*S,0,h-1)).astype(int) for d in np.linspace(*size,8)]
        return np.mean([pano[r,cols] for r in rows],0)[None]
    rng=np.random.default_rng(301)
    # ground: the colour of the last visible rows, evened out, with a fine grain. Nothing is drawn on it.
    low=band(floor,(-14,-2));near=cv.GaussianBlur(low,(0,0),sigmaX=26*S);wide=cv.GaussianBlur(low,(0,0),sigmaX=130*S)
    t=np.clip((y-floor)/90,0,1)[...,None];ground=near*(1-t)+wide*t
    grain=cv.GaussianBlur(rng.normal(0,1,(h,w)).astype(np.float32),(0,0),1.1)*.07+cv.resize(rng.normal(0,1,(h//24,w//24)).astype(np.float32),(w,h),interpolation=cv.INTER_CUBIC)*.02
    ground=ground*np.exp(grain)[...,None]
    f=np.clip((y-floor+10)/14,0,1)[...,None];f=f*f*(3-2*f)
    pano=pano*(1-f)+ground*f
    # above the head rail: sky, canopy or awning go on in the tone of the first visible rows
    high=band(head,(3,14));near=cv.GaussianBlur(high,(0,0),sigmaX=16*S);wide=cv.GaussianBlur(high,(0,0),sigmaX=45*S)
    t=np.clip((head-y)/60,0,1)[...,None];top=near*(1-t)+wide*t
    f=np.clip((head+8-y)/12,0,1)[...,None];f=f*f*(3-2*f)
    return srgb(pano*(1-f)+top*f)


def main():
    """Rewrites J1..J3 only; the corridor entry of the index is left as it is (see corridor.py)."""
    pano=np.uint8(np.clip(windows(),0,255))
    index=out/"index.json";result=json.loads(index.read_text("utf8"))
    result["assumptions"]=("Uma foto por região: p37 e p26 (J1), p39 (J2), p36 (J3), sem média entre fotos. Tela removida por canal em luz linear: "
        "o véu vem do ponto mais escuro da vizinhança e o ganho da nuvem ou parede mais clara; o nível absoluto é estimado. "
        "Suposição, por não aparecer em foto: tudo acima do trilho da persiana e abaixo da linha das carteiras (cor contínua, sem objeto), "
        "faixas atrás da travessa e do vinil (continuação do que se vê acima e abaixo), teto do carro escuro atrás do logotipo em J1, "
        "canto inferior esquerdo de J2, trecho atrás do pilar entre J2 e J3 e o fim direito de J3 (repetição do vizinho). "
        "Piso, tela e adesivos internos não fazem parte do fundo.")
    for key,l,r,sources in [("J1",0,I,[37,26,39]),("J2",I,J,[26,39,36]),("J3",J,L,[39,36])]:
        start,end=round(l/FIT*100),round(r/FIT*100)+600      # plate pixels, 100 per fit unit
        tile=pano[:,start*S:end*S]
        if tile.shape[1]<(end-start)*S:tile=cv.copyMakeBorder(tile,0,0,0,(end-start)*S-tile.shape[1],cv.BORDER_REFLECT)
        temporary=out/(key+".tmp.png");cv.imwrite(str(temporary),tile);os.replace(temporary,out/(key+".png"))
        result["planes"][key].update(file=key+".png",plane="x",normal=[1,0,0],right=[0,0,-1],
            centerM=[round(-W-3.4*FIT,5),round(1.4*FIT,5),round((3-(start+end)/200)*FIT,5)],
            sizeM=[round((end-start)/100*FIT,4),round(5.6*FIT,4)],
            glassZRangeM=[-l,-r],estimated=True,photos=[f"p{i:02}" for i in sources],
            confidence="média" if key=="J3" else "baixa",marginM=round(3*FIT,4))
    temporary=out/"index.tmp.json";temporary.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf8");os.replace(temporary,index)


if __name__=="__main__":
    main()
