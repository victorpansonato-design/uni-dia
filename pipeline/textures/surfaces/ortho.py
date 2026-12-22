"""Masked rectification. Weighted median by luminance preserves chroma and rejects outliers."""
from masks import *
shapes={'brick':(2700,1100),'floor':(1024,2048),'wall':(3072,640),'ceiling':(768,1536)}
# Midtones from the inventory samples and adjacent diffuse patches in the HD photos.
inv={o['id']:o['colorSrgb']['rgb'] for o in read('data/inventory.json') if o['colorSrgb']}
target={'floor':np.array(inv['floor'])*[1,1,1.05],'brick':np.array(inv['brickwork'])*[.89,.87,.83],
        'wall':np.array(inv['white-wall'])*[1,1.01,1.04],'ceiling':np.array(inv['ceiling-panels'])*1.24}
def blur(a,r):
    return cv.boxFilter(a,-1,(2*r+1,2*r+1),normalize=True)
def strip(im,i,plane,w,h,y0,y1):
    rgb,x,y,weight=sample(im,i,plane,w,h,y0,y1)
    u=(np.arange(w,dtype='f')[None,:]+.5)/w
    v=(np.arange(y0,y1,dtype='f')[:,None]+.5)/h
    ok=mask(i,plane,x,y,rgb,u,v)
    if plane=='brick':
        # penalize glare, warm veiling light at left edge, and far side views
        weight*=np.clip((rgb[:,:,0].astype('f')-rgb[:,:,2]-10)/90,.04,1)
        if i in [13,24,7]:weight*=.47
        if i==19:weight*=.3
    return rgb,weight*ok
def rectify(name):
    w,h=shapes[name]
    cache=[]
    gains={}
    for i in views[name]:
        im=photo(i)
        a=np.lib.format.open_memmap(work/f'{name}{i}.npy',mode='w+',dtype='uint8',shape=(h,w,4))
        for y0 in range(0,h,96):
            y1=min(y0+96,h)
            rgb,wt=strip(im,i,name,w,h,y0,y1)
            a[y0:y1,:,:3]=rgb
            a[y0:y1,:,3]=np.where(wt>0,np.clip(wt*1.35,1,255),0)
        sub=a[::3,::3]
        pixels=sub[:,:,:3][sub[:,:,3]>0]
        if not len(pixels):raise ValueError((name,i))
        if name=='brick':
            sat=pixels[:,0].astype('f')-pixels[:,2]
            pixels=pixels[sat>np.percentile(sat,34)]
        med=np.median(pixels,axis=0)
        gains[i]=target[name]/med
        cache.append(a)
    out=np.zeros((h,w,3),'uint8')
    count=np.zeros((h,w),'uint8')
    for y0 in range(0,h,40):
        sl=slice(y0,y0+40)
        arr=np.stack([a[sl] for a in cache])
        valid=arr[:,:,:,3].max(axis=0)>0
        count[sl]=(arr[:,:,:,3]>0).sum(axis=0)
        vals=arr[:,valid,:3].astype('f')
        vals*=np.array(list(gains.values()))[:,None,:]
        wt=arr[:,valid,3].astype('f')
        indices=vals[:,:,1].argsort(axis=0)
        acc=np.take_along_axis(wt,indices,axis=0).cumsum(axis=0)
        idx=(acc>=acc[-1]*.5).argmax(axis=0)
        col=np.arange(len(idx))
        out[sl][valid]=byte(vals[indices[idx,col],col])
    print(name,'coverage',round((count>0).mean(),3),flush=True)
    save(work/f'{name}-ortho.png',out)
    save(work/f'{name}-count.png',count)
    save(work/f'{name}-coverage.png',(count>0)*255)
    # Remove low frequency illumination via normalized convolution (holes carry no weight).
    r={'brick':102,'floor':27,'wall':20,'ceiling':23}[name]
    valid=(count>0).astype('f')
    low=blur(blur(out.astype('f'),r),r)/np.maximum(blur(blur(valid,r),r)[:,:,None],.001)
    delta=(out-low)*np.clip(target[name]/np.maximum(low,20),.65,1.4)
    albedo=np.where(valid[:,:,None]>0,target[name]+delta,0)
    save(work/f'{name}-delit.png',albedo)
    save(work/f'{name}-preview.jpg',small(out,min(1350,w if name in ('brick','wall') else 450)))
    (work/f'{name}-wb.json').write_text(json.dumps({i:g.tolist() for i,g in gains.items()},indent=2))
if __name__=='__main__':
    import sys
    for key in sys.argv[1:] or views:rectify(key)

