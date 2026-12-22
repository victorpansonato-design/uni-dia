"""Repeating surfaces: blind, shade, olive, corridor-floor, corridor-brick, floor-detail, wall-detail."""
from common import *
import sys
def dark(n,s,r,k=1):
    """Sparse periodic specks."""
    a=np.zeros((s,s),'f');rr=np.random.default_rng(r)
    for _ in range(n):
        x,y=rr.integers(0,s,2);q=rr.lognormal(.1,.45)*k;R=int(q*3)+2;g=np.arange(-R,R+1);b=np.exp(-(g[:,None]**2+g[None]**2)/q**2)*rr.uniform(.4,1)
        a[np.ix_((y+g)%s,(x+g)%s)]=np.maximum(a[np.ix_((y+g)%s,(x+g)%s)],b)
    return a
def fabric(name,color,size,openness,trans,rough):
    """Sunscreen fabric: plain weave with a slub that shows up close (p25) and as streaks from afar (p37)."""
    s=1024;ppm=s/size;per=8;t=np.arange(s,dtype='f');r=np.random.default_rng(len(name))
    warp=np.abs(np.sin(np.pi*(t[None]+.5)/per)).repeat(s,0);weft=np.abs(np.sin(np.pi*(t[:,None]+.5)/per)).repeat(s,1)
    over=((np.floor(t/per)[None]+np.floor(t/per)[:,None])%2)
    n=lambda a,b:noise(s,s,a,b,r,True)
    sx=n(1.2,130)*.5+n(5,300)*.5;sy=n(130,1.2)*.65+n(300,4)*.6   # slub along each thread
    W1=np.clip(warp*(1+.10*sx),0,1.2);W2=np.clip(weft*(1+.10*sy),0,1.2)
    thr=np.maximum(np.clip((W1-.42)/.18,0,1),np.clip((W2-.42)/.18,0,1))   # 1 yarn, 0 hole
    hole=1-thr;hole*=openness/hole.mean();hole=np.clip(hole,0,1)
    h=np.where(over>0,W1+.35*W2,W2+.35*W1)*1.1e-4
    shade_=.90+.10*np.where(over>0,W1,W2)+.022*sx+.030*sy+.008*n(1,1)
    col=np.array(color,'f')*np.clip(shade_,.6,1.2)[...,None]
    tr=np.clip(trans*(1+.16*sy+.10*sx)*(.75+.35*thr),0,1)
    write(name,col,rough+.03*sy,h,ppm,True,{'opacity':np.clip(1-hole,0,1)*255,'transmission':np.clip(tr,0,1)*255})
    return {'openness':round(float(hole.mean()),3),'transmission':round(float(tr.mean()),3)}
def olive():
    s=1024;size=1.0;r=np.random.default_rng(31);n=lambda a,b=None:noise(s,s,a,b,r,True)
    streak=n(2.5,160)*.6+n(9,300)*.5   # brush and trowel lines run down the pier (p16)
    col=np.array([.262,.243,.158],'f')*np.exp(.030*streak+.035*n(70)+.014*n(1.2)-.55*dark(26,s,4,1.1)*.6)[...,None]
    write('olive',col,.52+.03*streak+.02*n(30),(n(2.2)*1.6e-5+streak*2.6e-5+n(24)*6e-5),s/size,True)
def painted(name,color,size,seed,rough,lum):
    s=1024;r=np.random.default_rng(seed);n=lambda a,b=None:noise(s,s,a,b,r,True)
    return s,r,n
def floor_detail():
    s=1024;size=.6;r=np.random.default_rng(12);n=lambda a,b=None:noise(s,s,a,b,r,True)
    pit=dark(240,s,6,1.0);grit=n(1.4)*.5+n(3.2)*.6+n(8)*.45
    a=np.zeros((s*2,s*2),'u1')
    for _ in range(170):
        x,y=r.uniform(0,2*s,2);l=r.lognormal(4,.6);t=r.uniform(0,np.pi*2);cv.line(a,(int(x),int(y)),(int(x+l*np.cos(t)),int(y+l*np.sin(t))),int(r.uniform(30,150)),1,cv.LINE_AA)
    sc=np.maximum.reduce([np.roll(cv.resize(a,(s,s),interpolation=cv.INTER_AREA),(0,0),(0,1))]).astype('f')/255
    # neutral multiplier: linear mean .5, multiply by 2
    m_=np.exp(.035*grit-.30*pit+.22*sc);m_=.5*m_/m_.mean()
    write('floor-detail',np.repeat(m_[...,None],3,2),np.clip(.5+.055*grit+.25*sc+.2*pit,0,1),grit*2.2e-5-pit*1.6e-4-sc*3e-5,s/size,True)
def wall_detail():
    s=1024;size=.5;r=np.random.default_rng(14);n=lambda a,b=None:noise(s,s,a,b,r,True)
    st=n(5,8)*.8+n(2.4,3.2)*.45+n(16,40)*.35   # roller stipple, slightly longer along the stroke
    m_=np.exp(.010*st);m_=.5*m_/m_.mean()
    write('wall-detail',np.repeat(m_[...,None],3,2),.5+.02*st,st*2.8e-5,s/size,True)
def corridor_floor():
    s=1024;size=2.0;r=np.random.default_rng(16);n=lambda a,b=None:noise(s,s,a,b,r,True)
    scuff=np.clip(n(4,60)*n(60)*.5,0,1.5)
    col=np.array([.092,.086,.077],'f')*np.exp(.05*n(120)+.04*n(30)+.03*n(5)+.02*n(1)+.10*scuff+.30*dark(50,s,8,.8))[...,None]
    write('corridor-floor',col,.44+.03*n(60)+.05*scuff,n(40)*6e-5+n(3)*2.4e-5,s/size,True)
def corridor_brick():
    """Same bond as the room wall in a darker, redder batch (p31, p35). Synthetic colour spread, 8 x 16 courses."""
    nx,ny=8,16;s=(1536,round(1536*ny*bh/(nx*bw)/4)*4);w,h=s;size=(nx*bw,ny*bh);ppm=w/size[0];r=np.random.default_rng(18)
    n=lambda a,b=None:noise(w,h,a,b,r,True);X,Y=np.meshgrid(np.arange(w,dtype='f')+.5,np.arange(h,dtype='f')+.5)
    row=np.floor(Y/h*ny).astype(int);xx=(X/w*nx+.5*(row%2))%nx;cx=np.floor(xx).astype(int);fx=(xx-cx-.5)*bw*ppm;fy=((Y/h*ny)%1-.5)*bh*ppm
    wob=n(9)*.5;j=joint*.43*ppm;d=np.minimum(bw*ppm/2-j-np.abs(fx+wob),bh*ppm/2-j-np.abs(fy+wob));f=np.clip(d/1.2+.5,0,1)
    v=np.exp(r.normal(0,.13,(ny,nx,1))+r.normal(0,.035,(ny,nx,3)))[row,cx];tx,ty=r.normal(0,.006,(2,ny,nx))
    ribs=(np.cos(fx/(bw*ppm/9.5)*2*np.pi+r.uniform(0,6,(ny,nx))[row,cx])*.5+.5)*(r.random((ny,nx))[row,cx]>.72)
    c=np.array([.400,.118,.050],'f')*v*(1+.03*n(20)+.015*n(1)+.05*(ribs-.4))[...,None];mt=np.array([.105,.088,.058],'f')*(1+.12*n(1.6))[...,None]
    col=(c*f[...,None]+mt*(1-f[...,None])).astype('f')
    hh=((tx[row,cx]*fx+ty[row,cx]*fy)/ppm+ribs*2e-4)*f-(1-f)*(.0045+n(1.4)*3e-4)
    write('corridor-brick',col,.30*f+.86*(1-f)+.03*n(20)*f,hh.astype('f'),ppm,True)
    return {'size':size}
if __name__=='__main__':
    todo=sys.argv[1:] or ['blind','shade','olive','floor-detail','wall-detail','corridor-floor','corridor-brick'];meta={}
    for t in todo:
        if t=='blind':meta[t]=fabric('blind',[.64,.61,.56],.16,.10,.30,.82)
        elif t=='shade':meta[t]=fabric('shade',[.47,.47,.48],.16,.045,.10,.50)
        else:meta[t]=globals()[t.replace('-','_')]() or {}
        print(t,meta[t],flush=True)
    p=work/'tiles.json';o=json.loads(p.read_text()) if p.exists() else {};o.update(meta);p.write_text(json.dumps(o))
