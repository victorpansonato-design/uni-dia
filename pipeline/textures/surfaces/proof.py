"""Reprojects a delivered texture into photo cameras and compares it with the photo.
usage: proof.py <plane> <texture folder> <photo:x0,y0,x1,y1>...   (crop in low-res photo pixels)"""
from common import *
def rays(i,xs,ys):
    f,cx,cy,k1,k2=cams[i]['params'];x=(xs-cx)/f;y=(ys-cy)/f;a,b=x.copy(),y.copy()
    for _ in range(12):
        r=a*a+b*b;q=1+k1*r+k2*r*r;a,b=x/q,y/q
    return np.stack([a,b,np.ones_like(a)],-1)@rot(i).T
def uv(i,plane,xs,ys):
    d=rays(i,xs,ys);p=np.array(cams[i]['position'],'f')
    if plane=='brick':t=(-L-p[2])/d[...,2]
    elif plane=='floor':t=-p[1]/d[...,1]
    elif plane=='wall':t=-p[0]/d[...,0]
    elif plane=='ceiling':
        t=(H-p[1])/d[...,1]
        for _ in range(6):
            q=p+t[...,None]*d;h=H+m['tilt']*(-q[...,0]/W)+m['slope']*(-q[...,2]/L)-m['rearStep']*(-q[...,2]>m['beamZ']);t=(h-p[1])/d[...,1]
    q=p+t[...,None]*d;X,Y,Z=q[...,0],q[...,1],q[...,2]
    u,v={'brick':(1+X/W,1-Y/B),'floor':(1+X/W,1+Z/L),'ceiling':(1+X/W,1+Z/L),'wall':(1+Z/L,1-Y/H)}[plane]
    return u,v,(t>0)&(u>=0)&(u<=1)&(v>=0)&(v<=1)
def view(i,plane,tex,box):
    s=hd[photo_id(i)]['scaleFromLow'];x0,y0,x1,y1=box
    ph=photo(i)[round(y0*s):round(y1*s),round(x0*s):round(x1*s)]
    h,w=ph.shape[:2];ys,xs=np.mgrid[0:h,0:w].astype('f');u,v,ok=uv(i,plane,xs/s+x0,ys/s+y0)
    H_,W_=tex.shape[:2];r=cv.remap(tex,(u*W_-.5).astype('f'),(v*H_-.5).astype('f'),cv.INTER_AREA if False else cv.INTER_LINEAR);r[~ok]=0
    return ph,r,ok,u,v
def compare(ph,r,ok,keep,block=64):
    """CIEDE2000 on block means. First with one gain per channel (exposure), then also dividing out smooth light in luminance."""
    k=ok&keep;P,T=lin(ph),lin(r);g=np.median(P[k],0)/np.median(T[k],0);T=T*g;r2=srgb(T)
    K=k.astype('f');n=np.maximum(blur(K,90),1e-3);Yw=np.array([.2126,.7152,.0722],'f');lum=(blur((P@Yw)*K,90)/n)/np.maximum(blur((T@Yw)*K,90)/n,1e-4);r3=srgb(T*lum[...,None])
    E,F=[],[]
    if name_small(k):block=24
    for y in range(0,ph.shape[0]-block,block):
        for x in range(0,ph.shape[1]-block,block):
            q=k[y:y+block,x:x+block]
            if q.mean()>.5:
                a=ph[y:y+block,x:x+block][q].mean(0)[None]
                E.append(float(de(a,r2[y:y+block,x:x+block][q].mean(0)[None])[0]));F.append(float(de(a,r3[y:y+block,x:x+block][q].mean(0)[None])[0]))
    return r3 if len(F) else r2,np.array(E),np.array(F),g
def name_small(k):return k.mean()<.2  # small visible areas are compared in finer blocks
def handmask(i,plane,box,shape):
    from masks import views
    st=np.zeros((1280,960),'u1')
    for line in views[plane].get(i,[]):cv.fillPoly(st,[np.array(line.split(),int).reshape(-1,2)*2],1)
    x0,y0,x1,y1=box;return cv.resize(st[y0:y1,x0:x1],shape[1::-1],interpolation=cv.INTER_NEAREST)>0
if __name__=='__main__':
    import sys
    from lattice import orange,imread
    plane,name=sys.argv[1:3];tex=imread(work/f'{name}.png' if (work/f'{name}.png').exists() else assets/name/'basecolor.png');out={}
    # average the texture to the photo's own resolution first
    for spec_ in sys.argv[3:]:
        i,b=spec_.split(':');i=int(i);ph,r,ok,u,v=view(i,plane,cv.GaussianBlur(tex,(0,0),1.2),[int(x) for x in b.split(',')])
        f=ph.astype('f');keep=cv.remap(cv.imread(str(work/'wear-seen.png'),0),(u*tex.shape[1]-.5).astype('f'),(v*tex.shape[0]-.5).astype('f'),cv.INTER_LINEAR)>200 if name=='floor-with-wear' else orange(ph) if plane=='brick' else handmask(i,plane,[int(x) for x in b.split(',')],ph.shape)
        r2,E,F,g=compare(ph,r,ok,keep)
        out[i]={'deltaE00_exposure':round(float(E.mean()),2),'deltaE00_lightRemoved':round(float(F.mean()),2),'p90':round(float(np.percentile(F,90)),2),'blocks':len(E),'gain':g.round(3).tolist()}
        half=r2.copy();n=max(60,ph.shape[1]//8)
        for x in range(0,ph.shape[1],2*n):half[:,x:x+n]=ph[:,x:x+n]
        save(work/f'proof-{name}-p{i:02d}.jpg',np.hstack([ph,byte(r2),byte(half)]))
    print(name,out);(work/f'proof-{name}.json').write_text(json.dumps(out))
