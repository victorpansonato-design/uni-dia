"""Floor: satin charcoal paint for the whole room, with the missing paint merged in."""
from common import *
from proof import uv
import wear
from scipy.ndimage import distance_transform_edt as edt,binary_dilation
TW=2048;TH=round(TW*L/W/4)*4;PPM=TW/W
# Paint is .12 of the bare concrete beside it (median of the chips in p11 and p25, same light).
PAINT=np.array([.0400,.0380,.0355],'f');CONCRETE=np.array([.330,.298,.248],'f')
# Outlines traced on the HD photos, in HD pixels. d: dark paint islands inside a bare area. o: opacity (1 bare, <1 scraped).
P=lambda s:np.array(s.split(),float).reshape(-1,2)
TRACE=[
 (11,1,'790 1737 805 1725 845 1722 855 1690 852 1675 880 1682 905 1690 945 1710 955 1725 958 1750 952 1770 975 1785 1020 1795 1050 1800 1085 1830 1110 1850 1135 1885 1150 1905 1180 1935 1240 1928 1245 1950 1235 1965 1205 1970 1195 1980 1160 1970 1165 1985 1140 1999 1110 1990 1090 1975 1060 1985 1020 1970 990 1972 950 1970 930 1965 905 1945 885 1935 890 1915 870 1895 865 1870 845 1875 860 1855 850 1840 853 1820 890 1800 885 1780 870 1772 830 1768 800 1760'),
 (11,-1,'943 1830 965 1835 985 1825 1005 1830 1000 1850 985 1858 975 1845 945 1842'),(11,-1,'930 1875 950 1865 975 1860 955 1885 945 1900 935 1893'),(11,-1,'1080 1920 1095 1905 1100 1915 1085 1928'),
 (11,1,'742 1690 800 1680 805 1695 760 1705 740 1700'),(11,1,'935 1655 985 1645 980 1652 940 1660'),(11,1,'928 1692 950 1690 975 1700 970 1708 945 1705'),(11,1,'1000 1697 1022 1683 1032 1705 1012 1706'),(11,1,'1258 1920 1290 1915 1285 1930 1265 1935'),(11,1,'806 1680 822 1679 822 1687 806 1689'),
 (25,1,'515 1460 535 1455 560 1448 582 1458 585 1478 575 1492 550 1490 525 1478'),(25,1,'470 1545 490 1530 500 1510 530 1505 550 1510 565 1530 568 1545 550 1550 530 1545 510 1548 490 1545'),
 (25,1,'475 1560 495 1553 508 1565 500 1577 480 1575'),(25,.4,'330 1560 350 1525 420 1515 450 1510 445 1530 420 1545 370 1555'),(25,1,'615 1545 640 1535 650 1510 662 1520 663 1535 645 1550'),(25,1,'460 1612 490 1620 510 1625 480 1630'),
 (25,1,'975 1755 995 1750 1012 1758 1010 1770 990 1770'),(25,.3,'330 1590 400 1570 425 1580 400 1600 345 1615'),(25,.3,'190 1770 230 1735 265 1750 250 1790 205 1800')]
# photo, x, y, radius x, radius y
CHIPS=[(11,765,1642,12,10),(11,905,1590,5,4),(11,910,1572,5,3),(11,755,1975,5,4),(11,812,1622,4,3),(11,722,1590,3,3),
 (25,345,1685,9,8),(25,580,1727,7,5),(25,595,1700,6,5),(25,612,1707,6,4),(25,638,1733,7,6),(25,690,1737,6,4),(25,708,1683,8,4),(25,232,1540,12,6),(25,588,1404,7,8),(25,805,1703,5,4),(25,950,1775,4,10),
 (25,955,1823,5,8),(25,968,1828,4,9),(25,980,1835,7,7),(25,993,1838,4,8),(25,1015,1840,5,9),(25,1084,1560,8,10),(25,1093,1603,6,6),(25,1070,1530,4,4),(25,1112,1605,4,10),(25,1145,1800,9,9),(25,1095,1515,4,6),
 (26,1235,1935,17,18),(26,1262,1945,13,17),(26,1200,1875,14,8),(26,1245,1818,7,8),(26,1140,1830,6,12),(26,1157,1895,7,7),(26,1372,1833,6,6),(26,1373,1865,6,10),(26,1378,1918,6,8),(26,1330,1805,5,4),(26,1305,1955,6,6),(26,1317,1970,7,11),(26,1345,1882,7,3),(26,1423,1915,4,4),(26,1438,1787,4,6),(26,1388,1742,6,5),
 (26,1072,1590,6,5),(26,1095,1615,6,12),(26,1095,1637,7,5),(26,1065,1630,8,4),(26,1075,1682,8,5),(26,1100,1675,7,8),(26,1070,1705,5,9),(26,1085,1715,4,9),(26,1172,1650,4,8)]
def ground(i,pts):
    s=hd[photo_id(i)]['scaleFromLow'];q=pts/s;u,v,ok=uv(i,'floor',q[:,0].astype('f'),q[:,1].astype('f'));return np.stack([u*TW,v*TH],-1)
def bare():
    """Mask of missing paint, outlines rasterised at 2x inside their own window and given a chipped edge."""
    k=2;out=np.zeros((TH,TW),'f');r=np.random.default_rng(3)
    def poly(pts,val):
        x0,y0=np.maximum(np.floor(pts.min(0))-10,0).astype(int);x1,y1=np.minimum(np.ceil(pts.max(0))+10,[TW,TH]).astype(int)
        if x1-x0<4 or y1-y0<4:return
        w,h=(x1-x0)*k,(y1-y0)*k;q=np.zeros((h,w),'u1');cv.fillPoly(q,[np.round((pts-[x0,y0])*k).astype('i4')],1)
        amp=float(min(1,min(w,h)/60));n=[noise(w,h,9,r=r)*3.2*amp+noise(w,h,3,r=r)*1.6*amp for _ in 'xy'];Y,X=np.mgrid[0:h,0:w].astype('f')
        q=cv.resize(cv.remap(q.astype('f'),X+n[0],Y+n[1],cv.INTER_LINEAR),(x1-x0,y1-y0),interpolation=cv.INTER_AREA);s=(slice(y0,y1),slice(x0,x1))
        out[s]=np.maximum(out[s],q*val) if val>0 else out[s]*(1-q)
    for i,o,t in TRACE:
        g=ground(i,P(t));poly(np.clip(g,np.median(g,0)-500,np.median(g,0)+500),o)
    for i,x,y,a,b in CHIPS:
        t=np.linspace(0,2*np.pi,11,endpoint=False);q=r.uniform(.62,1.2,11);poly(ground(i,np.stack([x+a*q*np.cos(t),y+b*q*np.sin(t)],-1)),1)
    return out
def observed():
    f=np.load(work/'marks-floor.npz');D=f['d'].astype('f');q=f['q']>0
    if D.shape[:2]!=(TH,TW):D=cv.resize(D,(TW,TH));q=cv.resize(q.astype('u1'),(TW,TH))>0
    dist=edt(q).astype('f');edge=np.clip((dist-12)/30,0,1)
    big=np.abs(D).max(2)>.75;big=cv.dilate(big.astype('u1'),np.ones((9,9)))>0
    near=big&(dist<70);D[near]=0  # castors and table legs left at the mask border
    d=D.mean(2);fine=d-blur(d,10);edge[near]=0
    # objects standing on the floor, never part of it
    z=lambda a:int((1-a/L)*TH);x=lambda a:int((1-a/W)*TW)
    u=m['brickWidth'];edge[z(m['outletNearBin']+1.5*u):z(m['outletNearBin']-1.9*u),x(2.5*u):]=0
    edge[z(m['shelfZ']+2.6*u):z(m['shelfZ']-.5*u),x(1.75*u):]=0
    return fine*edge,edge,dist
def quilt(fine,edge,dist):
    r=np.random.default_rng(9);s=230;ok=(edge>.98)&(cv.dilate((np.abs(fine)>.22).astype('u1'),np.ones((5,5)))==0)
    cov=cv.boxFilter(ok.astype('f'),-1,(s,s))
    ys,xs=np.nonzero(cov[s//2:TH-s//2:9,s//2:TW-s//2:9]>.90);src=np.where(ok,fine,0);print('quilt sources',len(ys))
    t=np.linspace(-1,1,s,dtype='f');win=(np.cos(t*np.pi/2)**1.0)[:,None]*np.cos(t*np.pi/2)[None]
    S=np.zeros((TH+2*s,TW+2*s),'f');N=np.zeros_like(S)
    for y in range(s//4,TH+s,s//2):
        for x in range(s//4,TW+s,s//2):
            k=r.integers(len(ys));a,b=ys[k]*9,xs[k]*9;p=src[a:a+s,b:b+s]
            p=np.rot90(p,r.integers(4))[::r.choice([-1,1])]
            y0,x0=y+r.integers(-20,20),x+r.integers(-20,20);y0,x0=min(y0,TH+s),min(x0,TW+s)
            S[y0:y0+s,x0:x0+s]+=p*win;N[y0:y0+s,x0:x0+s]+=win**2
    return (S/np.sqrt(np.maximum(N,.05)))[s:s+TH,s:s+TW]
def scratches(n,r,lo,hi):
    a=np.zeros((TH*2,TW*2),'u1')
    for _ in range(n):
        x,y=r.uniform(0,TW*2),r.uniform(0,TH*2);l=r.lognormal(np.log(90),.7);t=r.uniform(0,np.pi*2);c=r.normal(0,.9)
        s=np.linspace(0,1,24);an=t+c*s;pts=np.stack([x+np.cumsum(np.cos(an))*l/24,y+np.cumsum(np.sin(an))*l/24],-1)
        cv.polylines(a,[np.round(pts*8).astype('i4')],False,int(255*r.uniform(lo,hi)),1,cv.LINE_AA,3)
    return cv.resize(a,(TW,TH),interpolation=cv.INTER_AREA).astype('f')/255
def build():
    fine,edge,dist=observed();q=quilt(fine,edge,dist);r=np.random.default_rng(21)
    D=fine+(1-edge)*q
    zrow=lambda z:(1-z/L)*TH
    Y=np.arange(TH,dtype='f')[:,None]
    # saw-cut joints below the window piers; seen in p07, p12, p13 and p32
    jx=np.arange(TW,dtype='f')[None];cut=np.zeros((TH,TW),'f');lip=cut.copy()
    for z in (m['J'],m['I']):
        d=np.abs(Y-zrow(z)-.4*np.sin(jx/330));cut+=np.exp(-(d/.75)**2);lip+=np.exp(-((d-1.6)/.8)**2)*np.clip(.5+.5*noise(TW,1,35,1,r),0,1)
    # filled seam seen in p30, p34 and p11 from the white wall to the bare patch; continuation to the glass is an assumption
    sx=np.array([0,900,1300,1560,1700,1860,2047]);sz=np.array([2318,2312,2322,2408,2400,2356,2342])*TH/4456
    line=np.interp(jx[0],sx,sz)+noise(TW,1,60,1,r)[0]*2.2;hw=5.5+2.6*noise(TW,1,30,1,r)[0]
    wob=noise(TW,TH,7,r=r)*2.0;sd=hw-np.abs(Y-line+wob);seam=np.clip(sd/2+.5,0,1);rim=np.exp(-(sd/1.5)**2)
    unseen=1-np.clip(edge*1.2,0,1)
    # p28 and p30 show an even charcoal: nothing wider than half a metre is invented, in colour, roughness or relief
    low=noise(TW,TH,18,r=r)*.012;gr=noise(TW,TH,.8,r=r)*.020
    sc=scratches(330,r,.10,.42)*(.25+.75*unseen)+scratches(1500,r,.03,.12)
    col=PAINT*np.exp(np.clip(D,-.9,1.0)*1.15+low+gr+sc*.55-cut*.55+lip*.5+(rim*.16-seam*.05)*(.35+.65*unseen))[...,None]
    col*=1+np.stack([low*.25,low*0,-low*.35],-1)
    height=noise(TW,TH,26,r=r)*3.2e-5+noise(TW,TH,2.2,r=r)*9e-6-cut*9e-4+(seam*1.6e-4+rim*6e-5)+np.clip(D,-.4,.4)*5e-5-sc*4e-5
    scuff=blur(np.abs(D),2.2)
    rough=.315+noise(TW,TH,16,r=r)*.010+gr*.6+np.clip(scuff,0,.35)*.55+sc*.25+cut*.35+seam*.05
    # whatever still varies more slowly than half a metre leaves too; sharp real marks stay as they are
    wide=PPM*.25;flat=lambda a:blur(np.clip(a,*np.percentile(a[::8,::8],[2,98])),wide)
    lc=np.log(col);lc-=np.stack([(q:=flat(lc[...,k]))-np.median(q) for k in range(3)],-1);col=np.exp(lc);q=flat(rough);rough-=q-np.median(q)
    # missing paint, merged by its mask
    seenM,seenC,seen=wear.observed(TW,TH);M=bare();M=np.clip(M+(noise(TW,TH,2.5,r=r)*.10)*((M>.05)&(M<.95)),0,1);M=M*(1-seen)+seenM*seen
    # every small chip photographed on the open strip counts as missing paint too
    chip=np.clip((fine-.55)/.35,0,1)*(edge>.6);M=np.maximum(M,cv.GaussianBlur(chip,(0,0),.6))
    e=edt(M>.5).astype('f');rimc=np.exp(-(e/5)**2)
    c=CONCRETE*np.exp(noise(TW,TH,30,r=r)*.10+noise(TW,TH,7,r=r)*.07+noise(TW,TH,1.2,r=r)*.07+rimc*.28)[...,None]
    c=c*(1-seen[...,None])+CONCRETE*seenC*seen[...,None]
    col2=c;h2=noise(TW,TH,2,r=r)*4e-5+noise(TW,TH,9,r=r)*5e-5
    a=M[...,None];rough=np.clip(rough,.2,.8)*(1-M)+(.80+noise(TW,TH,8,r=r)*.04-rimc*.06)*M
    save(work/'floor-unworn.png',srgb(col));save(work/'floor-wear-mask.png',M*255);col=col*(1-a)+col2*a
    write('floor',col,rough,height*(1-M)+h2*M-3.5e-4*blur(M,.9),PPM,half=True)
    save(work/'wear-seen.png',seen*255)
    save(work/'floor-with-wear.png',srgb(col))
    st={'width':TW,'height':TH,'pxPerM':PPM,'observedFraction':float((edge>.5).mean()),'wearFraction':float((M>.5).mean()),'wearSeenFraction':float((seen[M>.5]>.5).mean())};(work/'floor-stats.json').write_text(json.dumps(st));print(st)
if __name__=='__main__':build()
