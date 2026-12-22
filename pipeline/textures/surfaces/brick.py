"""Brick wall. Bond, per-brick colour and stains come from the photos; ribs, pores, mortar grain are synthesised."""
from common import *
from lattice import imread,orange,SHAPE
VIEWS=[15,16,17,14,18,19,24]
TW=4096;TH=round(TW*B/W/4)*4;PPM=TW/W;S=TW/SHAPE[0]
# White balance: brick against the white wall in p15 and p16, and p17 against its ceiling.
BRICK=np.array([.530,.203,.094],'f');MORTAR=np.array([.112,.100,.064],'f')
def cells():
    """Level courses and every brick as (row,x0,x1), in ortho pixels. Rows hidden by desks extrapolate the bond."""
    g=json.loads((work/'lattice.json').read_text());h=SHAPE[1]
    t=np.linspace(.03,.97,40);y=np.array([np.polyval(l,t).mean() for l in g['line']])
    rows=[]
    J=[[j[0] for j in r] for r in g['joints']]
    p0,p1=g['pillar'];n=int(np.ceil((h-y[0])/g['course']))+1
    for r in range(len(J),n):
        d=np.random.default_rng(r).normal(0,1.2,len(J[r-2]));J.append([a+b for a,b in zip(J[r-2],d)])
    out=[]
    for r in range(n):
        top=y[r-1] if r else -20.;bot=y[r] if r<len(y) else y[-1]+(r-len(y)+1)*g['course']
        if top>=h:break
        js=sorted(J[r])
        for s0,s1 in ((-30,p0+30),(p1-30,SHAPE[0]+30)):
            e=[s0]+[j for j in js if s0<j<s1]+[s1]
            out+=[(r,a,b,top,bot) for a,b in zip(e,e[1:])]
        g.setdefault('y',[]).append((top,bot))
    return out,g
def observe(cs,g):
    """Per photo: divide out a smooth illumination field, then fuse ratios. Returns ratio image + per-brick table."""
    w,h=SHAPE[0]//2,SHAPE[1]//2;ims=[]
    yl=np.array(g['line'])
    for i in VIEWS:
        a=imread(work/f'reg{i}.png')
        # bring p15 frame to level courses
        X,Y=np.meshgrid(np.arange(w,dtype='f')*2+.5,np.arange(h,dtype='f')*2+.5)
        k=np.arange(len(yl));t=X[0]/SHAPE[0];L=np.stack([np.polyval(l,t) for l in yl]);lev=np.array([np.polyval(l,np.linspace(.03,.97,40)).mean() for l in yl])
        dy=np.stack([np.interp(Y[:,0],lev,(L[:,c]-lev)) for c in range(0,w,15)],1);dy=cv.resize(dy.astype('f'),(w,h))
        ims.append(cv.remap(cv.GaussianBlur(a,(0,0),.8),X,(Y+dy).astype('f'),cv.INTER_LINEAR))
    face=np.zeros((h,w),'uint8')
    for r,x0,x1,t,b in cs:cv.rectangle(face,(int(np.ceil((x0+7)/2)),int(np.ceil((t+7)/2))),(int((x1-7)/2),int((b-7)/2)),1,-1)
    hid=np.zeros((h,w),'uint8');p0,p1=[int(v/2) for v in g['pillar']];hid[:,p0-2:p1+3]=1
    num=np.zeros((h,w,3),'f');den=np.zeros((h,w),'f');T=np.full((len(cs),len(VIEWS),4),np.nan);cover=den.copy()
    for n,(i,a) in enumerate(zip(VIEWS,ims)):
        o=cv.erode(orange(a).astype('uint8'),np.ones((5,5),'uint8'));o[:, :26 if i!=16 else 0]=0
        ok=((o*face*(1-hid))>0)
        l=lin(a);f=a.astype('f');low=int(g['y'][15][0]/2)-4
        ok[low:]&=((f[...,0]-f[...,2])>.45*f[...,0])[low:]&(f[...,0]>105)[low:]  # chairs and desks reflect orange
        if i in(14,18,24):ok[low:]=False
        ok[int(545/2):int(750/2),int(2540/2):]=False  # equipment cabinet and what sits on it
        m1=ok.astype('f')
        sx=70
        den1=np.maximum(blur(m1,sx,45),1e-3);low=blur(l*m1[...,None],sx,45)/den1[...,None]
        ratio=np.clip(l/np.maximum(low,1e-3),.3,2.2)
        # glare lowers saturation: trust saturated pixels
        s=(l[...,0]-l[...,2])/np.maximum(l[...,0],.02);w8=np.clip((s-.62)/.25,.03,1)*{15:1,16:5,17:4}.get(i,.35)*m1*(den1>.03)
        num+=ratio*w8[...,None];den+=w8;cover=np.maximum(cover,m1)
        for q,(r,x0,x1,t,b) in enumerate(cs):
            sl=(slice(max(0,int(t/2)),max(1,int(b/2))),slice(max(0,int(x0/2)),max(1,int(x1/2))))
            k=w8[sl]>0
            area=max(1,face[sl].sum())
            if k.sum()>(.12 if r<15 else .3)*area and k.sum()>25:T[q,n,:3]=np.median(ratio[sl][k],0);T[q,n,3]=w8[sl][k].mean()*min(1,k.sum()/area)
    R=np.where(den[...,None]>0,num/np.maximum(den,1e-4)[...,None],0)
    ww=T[...,3];val=np.nansum(T[...,:3]*ww[...,None],1)/np.maximum(np.nansum(ww,1),1e-6)[:,None];seen=np.nansum(ww,1)>0
    return R,den>0,val,seen
def detail(g):
    """Fine marks (kiln knots, drips, scratches) from the two sharpest photos, at texture resolution."""
    yl=np.array(g['line']);t0=np.linspace(.03,.97,40);lev=np.array([np.polyval(l,t0).mean() for l in yl])
    out=np.ones((TH,TW,3),'f');have=np.zeros((TH,TW),'f')
    for i in (17,16):
        a=imread(work/f'reg{i}.png');xs=(np.arange(TW,dtype='f')+.5)/S-.5;t=xs/SHAPE[0]
        L=np.stack([np.polyval(l,t) for l in yl])-lev[:,None];ys=(np.arange(TH,dtype='f')+.5)/S-.5
        fr=np.interp(ys,lev,np.arange(len(lev)));k=np.minimum(fr.astype(int),len(lev)-2);fr=(fr-k)[:,None]
        for y0 in range(0,TH,166):
            q0=slice(y0,min(TH,y0+166));q=slice(max(0,y0-150),min(TH,y0+316));dy=(L[k[q]]*(1-fr[q])+L[k[q]+1]*fr[q]).astype('f')
            b=cv.remap(a,np.broadcast_to(xs,dy.shape).copy(),(ys[q,None]+dy).astype('f'),cv.INTER_CUBIC)
            ok=(orange(b)&(b.max(2)>60)).astype('f');l=lin(b);n=np.maximum(blur(ok,75,48),.02);lo=blur(l*ok[...,None],75,48)/n[...,None];d=l/np.maximum(lo,.02)
            ok[blur(cv.erode((b.max(2)>25).astype('f'),np.ones((3,3))),12)<.97]=0  # outside the photo frame
            ok=cv.erode(ok,np.ones((5,5)));ok[ys[q]>lev[15]-6]=0;ok[np.ix_(ys[q]>535,xs>2560)]=0;ok[np.ix_(ys[q]>585,xs>2520)]=0;ok[:,xs<118]=0
            t_=slice(q0.start-q.start,q0.stop-q.start);d,ok=d[t_],ok[t_];out[q0]=np.where(ok[...,None]>0,d,out[q0]);have[q0]=np.maximum(have[q0],ok)
    return np.clip(out,.3,1.8),blur(cv.erode(have,np.ones((9,9))),3)
def build():
    cs,g=cells();f=np.load(work/'brick-observed.npz');R,ok,val,seen,D,have=[f[k] for k in ('R','ok','val','seen','D','have')];D=D.astype('f');R=R.astype('f')
    r2=np.random.default_rng(5)
    pool=val[seen&np.array([c[0]<15 for c in cs])];val[~seen]=pool[r2.integers(0,len(pool),(~seen).sum())]
    med=np.median(val,0)
    for q,(r,x0,x1,t,b) in enumerate(cs):
        if x1<150:val[q]=med+(val[q]-med)*.45  # blind light spills over the window end
        if r>=15:val[q]=np.clip(val[q],np.percentile(pool,10,0),np.percentile(pool,92,0))
    val=np.clip(val,.62,1.45)/med
    # Rib strength per brick, ranked among its neighbours, from the column profile of the two sharp photos.
    st=np.zeros(len(cs));glare=np.zeros(len(cs));cen=np.array([((x0+x1)/2,(t+b)/2) for _,x0,x1,t,b in cs])
    for q,(r,x0,x1,t,b) in enumerate(cs):
        a0,a1,b0,b1=[int(v*S) for v in (x0+8,x1-8,t+8,b-8)];a0,b0=max(a0,0),max(b0,0)
        if a1-a0<40 or b1-b0<10 or have[b0:b1,a0:a1].mean()<.8:st[q]=np.nan;continue
        e=np.log(np.maximum(D[b0:b1,a0:a1],.05));pr=e.mean((0,2));st[q]=(pr-blur(pr[None].astype('f'),14,.1)[0]).std()
        glare[q]=np.clip((np.exp(-((cen[q][0]-2290)/330)**2-((cen[q][1]-270)/170)**2)),0,1)
    ribrank=np.random.default_rng(8).random(len(cs))
    for q in np.nonzero(~np.isnan(st))[0]:
        nb=(np.abs(cen-cen[q])<[420,170]).all(1)&~np.isnan(st);ribrank[q]=(st[nb]<st[q]).mean()
    # The ratio image also carries local stains: residual against its own brick, softly cropped.
    h,w=TH,TW;facef=np.zeros((h,w),'f');base=np.zeros((h,w,3),'f');height=np.zeros((h,w),'f');rough=np.zeros((h,w),'f')
    obs=cv.resize(R.astype('f'),(w,h),interpolation=cv.INTER_CUBIC);oks=cv.erode(cv.resize(ok.astype('f'),(w,h)),np.ones((5,5)))>.9
    wob=noise(w,h,60)*.5+noise(w,h,9)*.35;wob2=noise(w,h,60)*.5+noise(w,h,9)*.35
    grain=noise(w,h,1.0)*.6+noise(w,h,3,2.5)*.5;blotch=noise(w,h,45,22);fine=noise(w,h,1.0,7)
    jj=m['brickJoint']*PPM/2*.86
    # Marks fade towards the border of the area seen, except between bricks, so no brick shows a straight cut.
    zone=np.pad(cv.morphologyEx((have>.5).astype('u1'),cv.MORPH_CLOSE,np.ones((41,41),'u1')),1,mode='edge');zone[:,0]=0
    ramp=np.clip(cv.distanceTransform(zone,cv.DIST_L2,5)[1:-1,1:-1]/24,0,1);ramp*=np.clip((np.arange(w,dtype='f')/S-118)/130,.0,1)[None]  # window frame shadow on the left
    for q,(r,x0,x1,t,b) in enumerate(cs):
        x0,x1,t,b=[v*S for v in (x0,x1,t,b)]
        X0,X1,Y0,Y1=max(0,int(x0)-2),min(w,int(x1)+3),max(0,int(t)-2),min(h,int(b)+3)
        if X1<=X0 or Y1<=Y0:continue
        sl=(slice(Y0,Y1),slice(X0,X1));xx=np.arange(X0,X1,dtype='f')[None];yy=np.arange(Y0,Y1,dtype='f')[:,None]
        ang=r2.normal(0,.0028);cx,cy=(x0+x1)/2,(t+b)/2
        ux=xx-cx-(yy-cy)*ang+wob[sl];uy=yy-cy+(xx-cx)*ang+wob2[sl]
        jx=jj+r2.normal(0,.35);jy=jj+r2.normal(0,.35)
        dx=(x1-x0)/2-jx-np.abs(ux);dy=(b-t)/2-jy-np.abs(uy)
        rc=2.6;inside=np.where((dx<rc)&(dy<rc),rc-np.hypot(np.minimum(dx-rc,0),np.minimum(dy-rc,0)),np.minimum(dx,dy))
        f=np.clip(inside/1.3+.5,0,1)
        c=np.broadcast_to(val[q],(Y1-Y0,X1-X0,3)).copy()
        # Observed marks: knots, smoke stains, drips and scratches, with the contrast of the photo.
        hv=have[sl]*np.clip((inside-3)/4,0,1);amp=float(r2.uniform(.08,.22));rk=ribrank[q]
        if (hv>.5).mean()>.3:
            k=hv>.5;e=np.log(np.maximum(D[sl]/np.maximum(np.median(D[sl][k],0),.05),.05))
            # remove what is left of the light gradient inside the brick
            A=np.stack([np.ones(k.sum()),ux[k]/100,uy[k]/50],-1);co=np.linalg.lstsq(A,e[k],rcond=None)[0];e-=.8*(ux[...,None]/100*co[1]+uy[...,None]/50*co[2])
            glint=np.clip((e[...,2]-e[...,0])*2.2,0,1)*(e[...,0]>0)  # whitening is varnish glare, not pigment
            e=np.where(e<0,e*1.55,e*(1-.85*glint[...,None])*.95);e*=np.clip(1-.55*glare[q],.3,1)
            c*=np.exp(np.clip(blur(e.astype('f'),.7),-1.3,.5))*(hv*ramp[sl])[...,None]+(1-(hv*ramp[sl])[...,None])
        elif r<15 and oks[sl].mean()>.3:
            o=oks[sl]&(inside>3);d=np.where(o[...,None],obs[sl]/np.maximum(np.median(obs[sl][o],0),.05),1).astype('f');c*=np.clip(blur(d,1.2),.5,1.5)**.9
        else:
            # hidden brick: few and faint smoke stains
            if r2.random()<.12:
                a,e0=r2.uniform(x0,x1),r2.uniform(t,b);sm=np.exp(-((xx-a)/(28*S))**2-((yy-e0)/(9*S))**2)*(.7+.3*blotch[sl]);c*=np.exp(-.18*np.clip(sm,0,1))[...,None]
        if rk>.74:amp=float(.85+2.2*(rk-.74))   # one brick in four shows strong ribs
        n=r2.integers(9,11);P=(100.5*S-2*jj)/n;ph=r2.uniform(0,2*np.pi)
        rib=np.cos((ux+cx-x0)/P*2*np.pi+ph+.6*noise(X1-X0,1,40,1,r2))*.5+.5
        rib=rib**1.6*amp*(.75+.25*np.clip(noise(X1-X0,Y1-Y0,14,60,r2),-1,2))
        tint=1+(rib-.35)*.075+fine[sl]*.010*amp+grain[sl]*.014+blotch[sl]*.014
        c=c*tint[...,None]
        # thin glazed rim where varnish gathers on the arris
        rim=np.exp(-((inside-1.8)/1.1)**2)*(.5+.5*np.clip(wob[sl],-1,1));c*=1+.10*rim[...,None]
        # iron specks
        dots=np.zeros_like(f)
        for _ in range(r2.poisson(.6*(x1-x0)/(100*S)*(.5 if (have[sl]>.5).mean()>.3 else 2.2))):
            a,e,s=r2.uniform(X0,X1),r2.uniform(Y0,Y1),abs(r2.normal(0,.9))+.8
            dots=np.maximum(dots,np.exp(-(((xx-a)/s)**2+((yy-e)/(s*r2.uniform(.8,1.8)))**2))*r2.uniform(.3,.85))
        c*=1-dots[...,None]*np.array([.62,.72,.70],'f')
        tx,ty=r2.normal(0,.0065,2)  # every face catches the light at its own angle
        hz=(tx*ux+ty*uy)/PPM+rib*.00026-.00025*(1-np.clip(inside/6,0,1))**2+grain[sl]*8e-6+blotch[sl]*4e-5
        k=f>facef[sl]
        base[sl]=np.where(k[...,None],c*BRICK*f[...,None],base[sl]);height[sl]=np.where(k,hz,height[sl])
        rough[sl]=np.where(k,.27+.035*blotch[sl]+.02*grain[sl]+.10*np.clip(1.15-val[q].mean(),0,.4)+.35*dots+.07*rib,rough[sl]);facef[sl]=np.maximum(facef[sl],f)
    mg=noise(w,h,1.3)*.55+noise(w,h,3.5)*.5;ml=noise(w,h,160,40)
    # observed mortar tone varies slowly; no photo resolves its grain
    mort=MORTAR*(1+.13*mg+.09*ml)[...,None]
    base+=mort*(1-facef)[...,None]
    height=height*facef+(1-facef)*(-.0045+mg*.0004)
    rough=np.where(facef>0,rough,0)*facef+(1-facef)*(.86+.05*mg)
    clear=blur(facef,.6)
    write('brick',base,rough,height,PPM,half=True,extra={'clearcoat':np.clip(clear,0,1)*255})
    save(work/'brick-mask.png',facef*255)
    a=cv.resize(seen_map(cs,seen),(1350,round(1350*TH/TW)),interpolation=cv.INTER_NEAREST);save(work/'brick-bricks-seen.png',a)
    st={'bricks':len(cs),'bricksObserved':int(seen.sum()),'courses':int(max(c[0] for c in cs)+1),'width':TW,'height':TH,'pxPerM':PPM}
    (work/'brick-stats.json').write_text(json.dumps(st));print(st)
def seen_map(cs,seen):
    a=np.zeros((SHAPE[1],SHAPE[0]),'uint8')
    for (r,x0,x1,t,b),s in zip(cs,seen):cv.rectangle(a,(int(x0)+4,int(t)+4),(int(x1)-4,int(b)-4),255 if s else 70,-1)
    return a
def look():
    cs,g=cells();R,ok,val,seen=observe(cs,g);D,have=detail(g)
    np.savez(work/'brick-observed.npz',R=R.astype('f2'),ok=ok,val=val,seen=seen,D=D.astype('f2'),have=have)
if __name__=='__main__':
    import sys
    (look if sys.argv[1:]==['look'] else build)()
