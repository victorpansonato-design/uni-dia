"""Missing paint as photographed: outline and concrete colour of the large patches, taken from rectified p11 and p25.
Polygons are in rectified texture pixels at S times the floor texture, relative to each window (see .work/superficies/patch*.png)."""
from common import *
S=2
P=lambda s:np.array(s.split(),float).reshape(-1,2)
# photo, window x0 y0 x1 y1 as fractions of the 2048 x 4456 texture they were drawn on, include, exclude (furniture), full (opaque) or scraped
WINDOWS=[(11,(1258,2194,1509,2384),
  ['110 215 150 180 205 195 235 150 270 122 330 105 375 40 435 60 435 170 395 255 372 300 270 304 215 285 200 240 165 290 130 292 118 270 118 245 100 225','114 130 150 130 150 170 114 170','124 78 160 78 160 116 124 116','62 232 96 232 96 312 62 312','2 248 32 248 32 282 2 282','62 80 84 80 84 140 62 140'],
  ['0 0 120 0 205 58 242 80 242 107 190 102 160 78 60 38 48 60 45 158 85 172 90 204 0 206','0 172 148 236 143 252 0 198','72 206 286 54 286 0 312 0 314 58 300 78 92 224 74 222','222 0 445 142 436 166 222 14','296 66 390 0 442 0 352 108 378 126 380 152 344 158 318 128 298 104'],True),
 (25,(32,2386,556,2625),['672 316 812 320 800 380 785 400 762 404 690 388','650 205 710 205 713 145 765 140 771 178 790 183 787 268 722 272 692 262 676 236 650 234','533 238 602 238 602 338 588 342 560 335 533 300','662 78 752 78 752 103 662 103','68 20 142 20 142 82 126 82 122 45 68 42','68 88 104 88 110 113 68 113'],['550 284 590 284 604 345 574 345 556 325'],True),
 (25,(32,2386,556,2625),['832 128 942 128 975 172 930 206 880 236 838 208'],[],False)]
def observed(TW,TH):
    """Per floor pixel: amount of missing paint, concrete colour ratio to its own median, and where this was seen."""
    M=np.zeros((TH,TW),'f');C=np.ones((TH,TW,3),'f');V=np.zeros((TH,TW),'f');kx,ky=TW/2048,TH/4456;ref={}
    for i,(x0,y0,x1,y1),inc,exc,full in WINDOWS:
        w,h=(x1-x0)*S,(y1-y0)*S;u=(x0+(np.arange(w,dtype='f')[None]+.5)/S)/2048;v=(y0+(np.arange(h,dtype='f')[:,None]+.5)/S)/4456
        x,y,_=project(i,'floor',u,v);s=hd[photo_id(i)]['scaleFromLow'];a=lin(cv.remap(photo(i),x*s,y*s,cv.INTER_LINEAR))
        val=np.zeros((h,w),'u1');[cv.fillPoly(val,[P(q).astype('i4')],1) for q in inc];[cv.fillPoly(val,[P(q).astype('i4')],0) for q in exc]
        val[(x<2)|(x>957)|(y<2)|(y>1277)]=0;k=val>0;lum=a@np.array([.2126,.7152,.0722],'f')
        lo=np.percentile(lum[k],12)
        if full:hi=np.percentile(lum[k],88);ref[i]=hi
        else:hi=ref[i]
        t=(lum-lo)/(hi-lo);q=np.clip((t-.17)/.33,0,1) if full else np.clip(t*.9,0,1)
        q=q*q*(3-2*q) if full else q;solid=(q>.9)&k
        # slow light gradient over the patch: a plane in log luminance, fitted on concrete only
        ys,xs=np.nonzero(solid);A=np.stack([xs/w,ys/h,np.ones(len(xs))],-1);co=np.linalg.lstsq(A,np.log(lum[solid]),rcond=None)[0]
        Y,X=np.mgrid[0:h,0:w].astype('f');g=np.exp(co[0]*(X/w)+co[1]*(Y/h)+co[2]).astype('f')
        r=a/g[...,None];r/=np.median(r[solid],0);W_=solid.astype('f');n=cv.GaussianBlur(W_,(0,0),3)
        fill=cv.GaussianBlur(r*W_[...,None],(0,0),3)/np.maximum(n,1e-3)[...,None];r=np.where(solid[...,None],r,np.where(n[...,None]>.02,fill,1))
        soft=cv.GaussianBlur(cv.erode(val,np.ones((5,5))).astype('f'),(0,0),1.5)
        X0,Y0,X1,Y1=round(x0*kx),round(y0*ky),round(x1*kx),round(y1*ky);z=lambda a:cv.resize(a,(X1-X0,Y1-Y0),interpolation=cv.INTER_AREA);b=(slice(Y0,Y1),slice(X0,X1))
        e=z(soft);M[b]=M[b]*(1-e)+z(q)*e;C[b]=C[b]*(1-e[...,None])+z(np.clip(r,.4,2))*e[...,None];V[b]=np.maximum(V[b],e)
    return M,C,V
