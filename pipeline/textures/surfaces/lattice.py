"""Extracts the real bond of the brick wall: course lines and every head joint, in ortho pixels (2700x1100)."""
from register import *
from scipy.signal import find_peaks
def imread(p):return cv.cvtColor(cv.imread(str(p)),cv.COLOR_BGR2RGB)
def orange(a):
    f=a.astype('f');return (f[...,0]>60)&(f[...,0]-f[...,2]>45)&(f[...,0]-f[...,1]>24)
def composite():
    E=np.zeros(SHAPE[::-1],'f');N=E.copy()
    for i in VIEWS:
        a=imread(work/f'reg{i}.png')
        sat=cv.boxFilter(orange(a).astype('f'),-1,(61,61))
        w=np.where((a.max(2)>25),np.clip(sat*1.6-.5,0,1),0)*{15:1.3,16:1.6,17:1.6}.get(i,.7)
        E+=edges(a)*w;N+=w
    return np.where(N>.2,E/np.maximum(N,.2),0),N
def fit():
    E,N=composite();w,h=SHAPE
    np.save(work/'edge.npy',E.astype('f2'))
    # Course lines: phase and pitch first, then a line per course.
    prof=E.sum(1)/np.maximum((N>.2).sum(1),200)
    ys=np.arange(h);best=max(((sum(np.interp(a+p*k,ys,prof) for k in range(15)),a,p) for p in np.arange(48,51.5,.05) for a in np.arange(30,55,.5)))
    a0,p0=best[1:]
    xs=np.arange(50,w-50,60);C=[]
    for k in range(16):
        yk=a0+p0*k;P=[]
        for x in xs:
            blk=N[int(yk),x-30:x+30].mean()
            if blk<.3:continue
            s=E[max(0,int(yk)-9):int(yk)+10,x-40:x+40].mean(1);j=int(s.argmax())
            if s[j]>.5:P.append((x,max(0,int(yk)-9)+j,s[j]))
        P=np.array(P)
        if len(P)>12:
            for _ in range(4):
                q=np.polyfit(P[:,0]/w,P[:,1],2 if len(P)>25 else 1,w=P[:,2]);e=np.abs(np.polyval(q,P[:,0]/w)-P[:,1]);P=P[e<max(1.5,2.5*np.median(e))]
            C.append((k,q[-3] if len(q)>2 else 0,q[-2],q[-1]))
    C=np.array(C);K=np.arange(23);co=[]
    for j in (1,2,3):
        q=np.polyfit(C[:,0],C[:,j],1 if j==3 else 1);co.append(np.polyval(q,K))
        print('coef',j,q.round(3),'rms',np.sqrt(((np.polyval(q,C[:,0])-C[:,j])**2).mean()).round(2))
    line=np.stack(co,1)
    for r in C:line[int(r[0])]=r[1:]
    yl=lambda k,x:np.polyval(line[k],x/w)
    # Head joints. row r lies between line r-1 (above) and r.
    R={}
    pil=[(1-(m['post']+m['postWidth']/2)/W)*w,(1-(m['post']-m['postWidth']/2)/W)*w]
    for r in range(17):
        xx=np.arange(w);bot=yl(r,xx);top=yl(r-1,xx) if r else bot-p0
        sig=np.zeros(w,'f')
        for t in np.linspace(.22,.78,18):sig+=E[np.clip((top*(1-t)+bot*t).round().astype(int),0,h-1),xx]/18
        sig=cv.GaussianBlur(sig[None],(0,0),1.5)[0];R[r]=sig
    pit=max((sum(max(sum(np.interp(np.arange(o,w,p),np.arange(w),R[r]) for r in range(q,14,2)).mean() for o in np.arange(0,p,2)) for q in (0,1)),p) for p in np.arange(97,105,.1))[1]
    # The pillar splits the wall in two sections; each one has its own phase.
    joints=[]
    for r in range(17):
        sig=R[r];J=[]
        for s0,s1 in ((26,pil[0]-6),(pil[1]+6,w-3)):
            n=np.arange(-1,28)
            if r<16:o=max((np.interp(g:=s0+o+pit*n,np.arange(w),sig)[(g>s0+8)&(g<s1-8)].mean()-.004*0,o) for o in np.arange(0,pit,1))[1]
            else:o=prev[s0]
            if r==14:prev={**(prev if s0>26 else {}),s0:o}
            X=s0+o+pit*n;X=X[(X>s0+8)&(X<s1-8)]
            F=[]
            for _ in range(2):
                off=np.interp(X,[f[0] for f in F],[f[1] for f in F]) if len(F)>2 else 0*X
                F=[];T=[]
                for x,d in zip(X,off):
                    lo,hi=int(max(0,x+d-13)),int(min(w,x+d+14));z=sig[lo:hi]-.02*np.abs(np.arange(lo,hi)-x-d);j=int(z.argmax())
                    if sig[lo+j]>.4 and r<16:F.append((x,lo+j-x))
                    T.append((float(lo+j) if sig[lo+j]>.4 and r<16 else float(x+d),float(sig[lo+j])))
            J+=T
            print(r,int(s0),'phase',round(o,1),'found',sum(s>.4 for _,s in T),'/',len(T),end=' | ')
        joints.append(J);print()
    print('course pitch',p0,'px',p0/1100*B,'m; brick pitch',pit,'px',pit/2700*W,'m')
    out={'line':line.tolist(),'pitch':pit,'course':p0,'pillar':pil,'joints':[[[round(float(x),1),round(s,2)] for x,s in J] for J in joints]}
    (work/'lattice.json').write_text(json.dumps(out));return out
if __name__=='__main__':
    o=fit();a=imread(work/'reg15.png').copy();xx=np.arange(SHAPE[0])
    for k in range(23):
        y=np.polyval(o['line'][k],xx/SHAPE[0])
        cv.polylines(a,[np.stack([xx,y],1).round().astype('int32')],False,(0,255,255) if k<16 else (255,0,255),1)
        if k<17:
            for x,s in o['joints'][k]:
                b=np.polyval(o['line'][k],x/SHAPE[0]);t=np.polyval(o['line'][k-1],x/SHAPE[0]) if k else b-o['course']
                cv.line(a,(round(x),round(t)+6),(round(x),round(b)-6),(0,255,0) if s>.4 else (255,0,0),1)
    save(work/'lattice.png',a)
