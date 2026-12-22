"""White wall and ceiling: matte paint. Real marks from the photos where they were seen, sparse synthesis elsewhere."""
from common import *
from proof import uv
from scipy.ndimage import distance_transform_edt as edt
import sys
def observed(plane,TW,TH,cut,hp):
    f=np.load(work/f'marks-{plane}.npz');D=f['d'].astype('f');q=f['q']>0
    if D.shape[:2]!=(TH,TW):D=cv.resize(D,(TW,TH));q=cv.resize(q.astype('u1'),(TW,TH))>0
    dist=edt(np.pad(q,1))[1:-1,1:-1].astype('f');edge=np.clip((dist-10)/30,0,1)
    near=(cv.dilate((np.abs(D).max(2)>cut).astype('u1'),np.ones((11,11)))>0)&(dist<60);edge[near]=0;edge=cv.erode(edge,np.ones((5,5)));edge=blur(edge,3)
    d=D-np.stack([blur(D[...,c],hp) for c in range(3)],-1);return d*edge[...,None],edge
def put(i,plane,pts,TW,TH):
    s=hd[photo_id(i)]['scaleFromLow'];q=np.array(pts,'f')/s;u,v,_=uv(i,plane,q[:,0],q[:,1]);return np.stack([u*TW,v*TH],-1)
def ring(i,plane,x,y,a,b,TW,TH):
    t=np.linspace(0,2*np.pi,40,endpoint=False);return put(i,plane,np.stack([x+a*np.cos(t),y+b*np.sin(t)],-1),TW,TH)
def wall():
    TW=4096;TH=round(TW*H/L/4)*4;ppm=TW/L;r=np.random.default_rng(41);n=lambda a,b=None:noise(TW,TH,a,b,r)
    d,edge=observed('wall',TW,TH,.42,38);un=1-edge
    y=(1-(np.arange(TH,dtype='f')+.5)/TH)[:,None]*H
    d*=np.clip((.60-y/H)/.08,0,1)[...,None]  # above, only shadows of the air conditioners and speakers were left
    # hidden parts get marks like the seen ones: mostly under the board, chair and hand height
    a=np.zeros((TH,TW),'u1')
    for _ in range(420):
        h=r.beta(1.6,3.4)*.425*H;x=r.uniform(0,TW);yy=(1-h/H)*TH;l=r.lognormal(np.log(.028*ppm),.7);t=r.normal(0,.35)+(np.pi/2 if r.random()<.2 else 0)
        cv.line(a,(int(x*8),int(yy*8)),(int((x+l*np.cos(t))*8),int((yy+l*np.sin(t))*8)),int(r.uniform(18,95)),1,cv.LINE_AA,3)
    syn=blur(a.astype('f')/255,.6)*un
    grime=np.exp(-(y/(.054*H))**2)*(.5+.5*np.clip(n(60,14),-1,2))*.030+np.exp(-((y-.211*H)/(.102*H))**2)*np.clip(n(150,40),0,2)*.010
    st=n(1.5,2.2)*.5+n(3.5,5)*.4
    col=np.array([.800,.782,.752],'f')*np.exp(np.clip(np.where(d<0,d*1.45,d),-.9,.10)-(syn*.55+grime+.008*n(220,90)+.0035*st)[...,None])
    write('wall',col,np.clip(.60+.018*st+.03*n(120,60)-.10*np.clip(-d.mean(2),0,.4),.3,.9),st*2.4e-5+n(12,30)*4e-5+n(90)*2.2e-4,ppm,half=True)
    (work/'wall-stats.json').write_text(json.dumps({'width':TW,'height':TH,'pxPerM':ppm,'observedFraction':float((edge>.5).mean())}))
def ceiling():
    TW=1536;TH=round(TW*L/W/4)*4;ppm=TW/W;r=np.random.default_rng(43);n=lambda a,b=None:noise(TW,TH,a,b,r)
    d,edge=observed('ceiling',TW,TH,.40,7);Y=np.arange(TH,dtype='f')[:,None]
    dark_=np.zeros((TH,TW),'f');dirt=dark_.copy();skim=dark_.copy();keep=np.ones((TH,TW),'f')
    seams=m['frontSeams']+[m[f'seam{k}'] for k in (2,3,4,5)]
    for z in seams:
        # The joints are 25 mm beads: lit on one side, dark on the other, and the sides swap between p23 and p38. The bead itself is
        # geometry (pipeline/blender/room/ceiling.py); here stay only its dirty edges and the filler around it.
        bead=z!=m['frontSeams'][2]  # this one hardly shows in p25, p26 and p38
        c=(1-z/L)*TH+noise(TW,1,240,1,r)*.7+noise(TW,1,30,1,r)*.25;e=Y-c
        w1=np.clip(.62+.38*noise(TW,1,28,1,r),.15,1.2)
        dark_+=np.exp(-(e/.85)**2)*w1*.18*(not bead);dirt+=sum(np.exp(-((e-q)/1.3)**2) for q in (-3.2,3.2))*w1*bead
        # old filler and paint skim along the joint, broken edges
        f=n(13,5)+.55*n(3.5);on=np.clip(noise(TW,1,130,1,r)+.15,0,1);skim+=np.clip((f-.35)*2.2,0,1)*np.exp(-(e/(9+4*noise(TW,1,60,1,r)))**2)*on
        keep*=1-np.exp(-(e/42)**4)
    def poly(pts,val,soft,grain=True):
        a=np.zeros((TH,TW),'f');cv.fillPoly(a,[np.round(pts).astype('i4')],1);a=blur(a,soft)
        return a*(np.clip(.35+n(9,4)+.5*n(2.5),0,1) if grain else 1)*val
    # traced: repair above the first projector (p37), flaked skim bands (p23)
    rep=poly(put(37,'ceiling',[(640,140),(860,170),(1200,260),(1480,350),(1490,405),(1180,315),(850,232),(640,172)],TW,TH),1.4,1.5);skim+=rep
    for q in ([(490,40),(505,40),(545,170),(585,320),(570,330),(530,190)],[(780,312),(930,318),(925,336),(790,330)],[(300,200),(318,205),(333,240),(320,246)]):skim+=poly(put(23,'ceiling',q,TW,TH),1.2,1.2)
    col_=np.exp(.012*n(170)+.008*n(40)+.006*n(1.2)-.34*dark_-.045*dirt-.028*np.clip(skim,0,1.4)-.045*np.clip(rep,0,1))
    holes=dark_*0
    for x,y in ((582,93),(598,95),(616,98)):
        p=put(11,'ceiling',[(x,y)],TW,TH)[0];holes+=np.exp(-((np.arange(TW)[None]-p[0])**2+(Y-p[1])**2)/1.3**2)
    for _ in range(26):holes+=np.exp(-((np.arange(TW,dtype='f')[None]-r.uniform(0,TW))**2+(Y-r.uniform(0,TH))**2)/r.uniform(.6,1.0)**2)*r.uniform(.3,.8)
    # dark specks (old fixings, torn paint) and small lumps traced on p38
    for x,y in ((506,330),(506,337),(702,303),(356,623),(354,612),(435,556),(566,658),(560,664),(667,720),(670,712),(674,709),(762,741),(776,820),(645,777),(235,602),(1033,845)):
        p=put(38,'ceiling',[(x,y)],TW,TH)[0];holes+=np.exp(-((np.arange(TW)[None]-p[0])**2+(Y-p[1])**2)/.62**2)*.95
    lump=dark_*0
    for x,y in ((964,56),(1100,157),(115,175)):
        p=put(38,'ceiling',[(x,y)],TW,TH)[0];lump+=np.exp(-((np.arange(TW)[None]-p[0])**2+(Y-p[1])**2)/1.8**2)
    lid=np.zeros((TH,TW),'f');cv.polylines(lid,[np.round(ring(16,'ceiling',973,219,33,11,TW,TH)*8).astype('i4')],True,1,1,cv.LINE_AA,3)
    st=np.zeros((TH,TW),'f');cv.fillPoly(st,[np.round(ring(17,'ceiling',958,385,35,9,TW,TH)).astype('i4')],1);st=blur(st,5)*(.6+.4*np.clip(n(12),-1,1))
    col_*=np.exp(-1.5*np.clip(holes,0,1)-.10*lid-.05*st)
    col=np.array([.775,.765,.735],'f')*col_[...,None]*np.exp(np.clip(d*keep[...,None],-.35,.10)*.8)*(1-np.array([0,.012,.03],'f')*st[...,None])
    h=n(3.2)*1.6e-5+n(60)*2e-4-dark_*6e-4+np.clip(skim,0,1.4)*2.6e-4-holes*1e-3-lid*3e-4+lump*9e-4
    write('ceiling',col,.70+.02*n(25)+.05*np.clip(skim,0,1),h.astype('f'),ppm,half=True)
    (work/'ceiling-stats.json').write_text(json.dumps({'width':TW,'height':TH,'pxPerM':ppm,'observedFraction':float((edge>.5).mean()),'seams':len(seams)}))
if __name__=='__main__':
    for k in sys.argv[1:] or ['wall','ceiling']:globals()[k]()
