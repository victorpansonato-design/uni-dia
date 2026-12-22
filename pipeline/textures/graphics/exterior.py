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


def windows():
    pano=np.zeros((560,2100,3),np.float32)
    # J1. Arches, steps, lawn and retaining wall come from p37. The light
    # strip, the frame, shade cords and the blue vinyl are excluded.
    hill=remove(glass(37),[],[(188,191,445,191,23),(209,118,204,315,2),(352,118,348,315,2)])
    hill=contrast(hill,115,1.96)
    patch(pano,hill,(190,119,429,309),(0,50,425,291))
    patch(pano,hill,(190,220,335,304),(0,215,418,292),(0,50,45,0))
    front=remove(glass(26),[],[(276,161,696,166,26),(423,94,422,383,3),(561,95,561,378,2)])
    front=contrast(front,162,2.75)
    patch(pano,front,(300,100,682,282),(300,50,700,285),(97,0,0,0))
    patch(pano,front,(35,329,248,374),(0,270,424,342),(0,15,0,0))
    # p01 shows cars via reflection. Use the clearer unoccluded part
    # mirrored, blending at the hedge, with p04 parking and p26 behind it.
    reflection=cv.flip(low(1),1)
    reflection=remove(reflection,[],[(764,588,763,666,2),(875,590,875,664,2)])
    cars=contrast(reflection,133,2.1)
    patch(pano,cars,(778,604,896,663),(0,191,428,330),(0,38,22,3))
    patch(pano,cars,(803,657,892,675),(88,313,411,358),(11,9,24,8))
    # Complete the partly hidden wheel from the same vehicle.
    patch(pano,cars,(801,660,824,676),(0,318,76,360),(0,7,8,5))
    patch(pano,front,(355,337,668,375),(395,316,730,371),(32,0,0,0))
    # Restore parking pavement and markings below the front row.
    road=remove(low(37),[],[(830,1061,837,1210,3)])
    road=contrast(road,126,2.15)
    patch(pano,road,(650,1083,957,1180),(0,338,816,449),(0,28,0,0))
    trees=remove(glass(4),[],[(304,168,562,160,25),(302,313,571,311,36),
                                (432,92,440,361,3),(503,91,506,361,3)])
    trees=contrast(trees,146,2.5)
    patch(pano,trees,(307,104,565,367),(367,50,813,375),(69,0,0,29))
    leafy=contrast(glass(3),152,2.55)
    patch(pano,leafy,(312,111,555,166),(356,55,759,126),(52,19,42,14))
    posts=remove(glass(8),[],[(571,301,790,300,30),(656,150,656,364,3)])
    posts=contrast(posts,150,2.48)
    patch(pano,posts,(576,170,779,360),(500,133,761,370),(51,27,45,15))
    # J2. Preserve diagonal steel struts and darker floor, interpolate
    # through the two slits and two blue horizontal bands.
    mid=remove(glass(39),[],[(1050,105,1053,392,22),(1238,110,1234,395,13),
                (686,192,1399,186,24),(718,342,1395,327,39),
                (740,141,741,360,3),(816,120,814,369,2),(923,119,922,355,2),
                (1116,120,1115,338,3),(1181,115,1184,343,2),
                (838,149,847,149,10),(1109,146,1121,146,10),(1243,146,1255,146,12)])
    mid=contrast(mid,82,1.64)
    patch(pano,mid,(740,127,1392,392),(719,50,1423,403),(76,0,0,0))
    second=remove(glass(11),[],[(1060,74,1060,354,16),(1248,83,1237,349,12),
                        (740,158,1410,147,24),(765,305,1396,292,33)])
    second=contrast(second,119,2.05)
    patch(pano,second,(1067,179,1370,348),(1052,174,1420,404),(82,45,35,31))
    # J3. Substitute the red/white face and the lower rail from a different
    # viewing angle. The foreground aisle is under the awning in both images.
    rear=remove(glass(36),[],[(1782,110,1782,449,16),(1604,114,1601,418,2),
             (1924,122,1933,457,5),(1450,182,2056,198,23),
             (1754,147,1767,147,19),(1917,150,1931,150,19),(1596,137,1610,137,11),
             (1460,350,2054,377,36)])
    rear=contrast(rear,85,1.67)
    patch(pano,rear,(1456,133,2044,316),(1384,50,2100,327),(35,0,0,0))
    patch(pano,rear,(1456,370,1560,408),(1384,326,1511,406),(34,0,0,0))
    patch(pano,rear,(1456,297,2044,316),(1384,308,2100,372),(34,10,0,0))
    patch(pano,rear,(1456,399,2044,425),(1384,358,2100,440),(34,13,0,0))
    patch(pano,rear,(1818,313,2044,441),(1825,294,2100,436),(15,15,0,0))
    patch(pano,rear,(1840,387,1966,442),(1825,387,2005,457),(15,11,23,0))
    other=remove(glass(39),[],[(1455,331,1658,323,42)])
    other=contrast(other,84,1.65)
    patch(pano,other,(1479,245,1628,385),(1411,212,1606,396),(30,34,9,9))
    # Repeat the visible end of the inclined brace through its occlusion.
    for offset in (0,10):
        cv.line(pano,(901+offset,235),(815+offset,383),(111,123,133),2,cv.LINE_AA)
    # Fill margin with local ground and sky tones. Do not reflect any cars,
    # buildings or foreground objects in the overscan.
    # Reconstruct the ground from a clear strip under the awning. Match
    # the color of the shadow and let it continue below the photographic patch.
    y,x=np.mgrid[:560,:2100]
    rng=np.random.default_rng(301)
    texture=road[1100:1143,658:802]
    tex=cv.resize(texture,(2100,560))
    noise=cv.resize(rng.normal(0,1,(230,810)).astype(np.float32),(2100,560))
    base=np.array([80,87,93])+(tex-tex.mean(axis=(0,1)))*.32
    base+=noise[:,:,None]*3
    sun=np.clip((866-x-.5*(y-400))/28,0,1)
    sun+=np.clip((y-433-.18*(x-1710))/18,0,1)*np.clip((x-1450)/120,0,1)
    base+=np.clip(sun,0,1)[:,:,None]*np.array([65,91,105])
    boundary=np.interp(x,[0,703,755,815,1390,1430,1795,1820,1925,1945,1990,2010,2100],
                        [455,443,389,401,400,404,409,434,456,432,432,432,432])
    fade=np.clip((y-boundary+37)/36,0,1)[:,:,None]
    pano[:]=pano*(1-fade)+base*fade
    # Smoothly continue clear margin above the visible aperture.
    ceiling=cv.GaussianBlur(pano[50:95],(0,0),sigmaX=42,sigmaY=17).mean(axis=0)
    a=np.clip((y-5)/76,0,1)[:,:,None]**2
    pano[:50]=pano[50]
    pano[:]=pano*a+ceiling*(1-a)
    # The parked car continues off the front end of the reconstructed wall.
    # Its whole visible silhouette stays inside the margin when seen head-on.
    extend(pano)
    return pano


def extend(pano):
    for i in range(pano.shape[1]):
        col=pano[:,i]
        good=np.where(col.max(axis=1)>1)[0]
        col[:good[0]]=col[good[0]]
        col[good[-1]+1:]=col[good[-1]]
    for j in range(2):
        top=pano[:100] if not j else pano[485:][::-1]
        factor=np.linspace(1,0,len(top))[:,None,None]
        top[:]=top*(1-factor)+cv.GaussianBlur(top,(0,0),sigmaX=32,sigmaY=12)*factor
    cv.imwrite(str(work/"unified.png"),np.uint8(np.clip(pano,0,255)))


def main():
    pano=windows()
    pano=cv.GaussianBlur(np.uint8(np.clip(pano,0,255)),(0,0),1.35)
    result=dict(units="m",coordinates="AGENTS.md",up=[0,1,0],colorSpace="sRGB",
        source=["data/measurements.json","data/cameras.json"],
        relativeLuminance=dict(sky=1.,sunlitFloor=.62,shadedFloor=.12,
            note="Sugestão em luz linear antes da tela. Céu claro normalizado a 1, sem calibração fotométrica."),
        method=f"Plano comum de compromisso a {3.4*FIT:.2f} m da vidraça para manter continuidade entre vãos. Aproxima a cobertura próxima e limita a extrapolação. Carros e arcadas distantes não têm paralaxe própria. Coordenadas horizontais crescem rumo ao tijolo. Recortar por vão ou limitar os planos à área central, sem desenhar duas faces coplanares.",
        assumptions="Contraste e ganho locais estimados. Margens altas, chão sob as cadeiras, juntas e trechos atrás do vinil reconstruídos. Encaixes locais para compensar profundidades diferentes. Piso, tela e adesivos internos não fazem parte do fundo.",
        planes={})
    for key,l,r,sources,primary,proof_span in [
        ("J1",0,I,[37,26,1,3,4,8,39],26,(20,692)),
        ("J2",I,J,[39,11,4,36],39,(705,1390)),
        ("J3",J,L,[36,39,11],36,(1450,2045))]:
        start,end=round(l/FIT*100),round(r/FIT*100)+600      # plate pixels, 100 per fit unit
        tile=pano[:,start:end]
        cv.imwrite(str(out/(key+".png")),cv.resize(tile,None,fx=2,fy=2,interpolation=cv.INTER_CUBIC))
        result["planes"][key]=dict(file=key+".png",plane="x",normal=[1,0,0],right=[0,0,-1],
            centerM=[round(-W-3.4*FIT,5),round(1.4*FIT,5),round((3-(start+end)/200)*FIT,5)],
            sizeM=[round((end-start)/100*FIT,4),round(5.6*FIT,4)],
            glassZRangeM=[-l,-r],estimated=True,photos=[f"p{i:02}" for i in sources],
            confidence="baixa",marginM=round(3*FIT,4))
        # Compare both on the same rectified vertical plane. Approximate the
        # shade with a diffuse veil plus a fine weave, never baked into output.
        x1,x2=proof_span
        a=glass(primary)[85:455,x1:x2]
        clear=pano[85:455,x1:x2]
        t=np.indices(clear.shape[:2])
        weave=((t[0]%3==0)*1.5+(t[1]%3==0)*2.5-1.5)[:,:,None]
        gain,veil={"J1":(.36,155),"J2":(.54,95),"J3":(.52,93)}[key]
        screen=np.uint8(np.clip(cv.GaussianBlur(clear,(0,0),1.7)*gain+veil+weave,0,255))
        cv.imwrite(str(work/(key+".png")),np.vstack([a,clear,screen]))
    result["planes"]["corridor"]=corridor.build()
    (out/"index.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n","utf8")


if __name__=="__main__":
    main()
