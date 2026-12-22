"""Moot court lectern, turned hardwood gavel and graduation portrait station."""
from math import sin, cos, pi
import numpy as np

from room.context import fillet


def cloth(b, mat, rings):
    """Pleated, tapering closed garment surfaces. Rings run upwards from the hem."""
    pts = np.asarray(rings)
    count = pts.shape[1]
    across = np.roll(pts, -1, axis=1) - np.roll(pts, 1, axis=1)
    normal = np.cross(np.gradient(pts, axis=0), across)
    normal /= np.maximum(np.linalg.norm(normal, axis=2, keepdims=True), 1e-10)
    faces = [(k+j, k+(j+1)%count, k+count+(j+1)%count, k+count+j)
             for k in range(0, (len(pts)-1)*count, count) for j in range(count)]
    b.mesh(pts, normal, faces, mat)
    for row, sign in [(pts[0], -1), (pts[-1], 1)]:
        b.mesh(row, np.tile((0, sign, 0),(count,1)), [range(count)], mat)


def smooth(rows, count):
    """Rows of numbers resampled along a Catmull-Rom curve."""
    p = np.asarray(rows, float)
    p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    out = []
    for q in np.linspace(0,len(p)-3-1e-9,count):
        i, t = int(q)+1, q-int(q)
        out.append(.5*(2*p[i]+(p[i+1]-p[i-1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t**2+(3*p[i]-p[i-1]-3*p[i+1]+p[i+2])*t**3))
    return np.array(out)


def regalia(b, black, red, ivory, brass):
    x, z = 1.548, .443
    up = (0, 1, 0)
    b.lathe((x,0,z),up,[(0,0),(.254,0),(.254,.017),(.23,.04),(.064,.047),(.041,.076),(0,.076)],black,48)
    b.tube((x,.021,z),(x,.029,z),.252,brass,48)
    b.tube((x,.04,z),(x,1.888,z),.018,brass,20)
    # Academic gown on a tailored bust: soft pleats that deepen towards the hem, gathered under the sash and the yoke.
    a = np.linspace(0,2*pi,112,endpoint=False)

    def drape(y, w, depth, a, square=1.):
        k = np.interp(y,[.3,.7,1.03,1.14,1.3,1.5,1.62],[.026,.019,.008,.004,.007,.004,.001])
        fold = k*(np.sin(14*a+.7*np.sin(2*a+1.1))+.35*np.sin(5*a+.6*y))
        dy = .010*np.cos(3*a+.7)*max(0,.62-y)
        c, t = np.cos(a), np.sin(a)
        c, t = np.sign(c)*np.abs(c)**square, np.sign(t)*np.abs(t)**square
        return np.stack((x+(w+fold)*c, y+dy, z+(depth+fold)*t),axis=1)

    skirt = smooth([(.302,.268,.196),(.32,.270,.198),(.56,.250,.180),(.80,.228,.161),(1.00,.206,.144),(1.10,.196,.138)],8)
    bodice = smooth([(1.10,.196,.138),(1.20,.204,.143),(1.36,.216,.152),(1.50,.222,.146)],6)
    cloth(b, black, [drape(*row,a) for row in skirt])
    cloth(b, black, [drape(*row,np.linspace(0,2*pi,84,endpoint=False)) for row in bodice])
    yoke = smooth([(1.462,.236,.160),(1.468,.243,.166),(1.52,.247,.158),(1.575,.236,.139),(1.62,.196,.114),(1.655,.135,.092),(1.68,.088,.080)],9)
    cloth(b, black, [drape(y,w,h,a[::2],.90) for y,w,h in yoke])
    # Sash gathered in horizontal folds
    sash = [(y,.214+.0055*sin(q)-.004*t,.151+.0055*sin(q)-.003*t) for t in np.linspace(0,1,8)
            for y,q in [(1.050+.112*t,2*pi*2.5*t+.6)]]
    cloth(b, red, [drape(*row,a[::2]) for row in sash])
    n = 36
    t = np.linspace(0,2*pi,n,endpoint=False)
    for side in (-1,1):
        # Bell sleeve: sections follow the arm from inside the shoulder, puffed under the yoke and wide at the hand.
        path = smooth([(.150,1.560,-.004,.050,.070),(.205,1.553,-.002,.072,.092),(.252,1.488,.002,.083,.108),(.281,1.36,.008,.084,.112),
                       (.299,1.20,.018,.088,.120),(.309,1.05,.030,.097,.135),(.314,.905,.042,.108,.150)],15)
        ahead = np.gradient(path[:,:3],axis=0)
        ahead /= np.linalg.norm(ahead,axis=1,keepdims=True)
        rings = []
        for row,(du,dy,_) in zip(path,ahead):
            low = np.clip((1.56-row[1])/.65,0,1)
            fold = (.0035+.0145*low)*(np.sin(8*t+.5*np.sin(2*t)+side*.8)+.3*np.sin(3*t+4*low))
            across, front = (row[3]+fold)*np.cos(t), (row[4]+fold)*np.sin(t)
            hang = -.055*low**3*np.cos(t-2.4)                          # the mouth is longer at the back seam
            rings.append(np.stack((x+side*(row[0]-dy*across), row[1]+du*across+hang, z+row[2]+front),axis=1))
        rings = np.array(rings[::-1])
        cloth(b, black, rings)
        # deep red lining turned out at the cuff, with a gilt cord
        step = rings[1]-rings[0]
        centre = rings[0].mean(axis=0)
        cuff = [centre+(rings[0]-centre)*k+step*h for k,h in ((1.030,-.12),(1.042,.10),(1.040,.42),(1.022,.56))]
        cloth(b, red, cuff)
        b.sweep(centre+(rings[0]-centre)*1.036+step*.60,.0028,brass,4,closed=True,up=(0,1,0))
        # Stole with gold edging, extending over the chest and shoulders
        path = smooth([(.092,1.632,-.080),(.112,1.692,-.014),(.139,1.672,.078),(.139,1.60,.146),(.128,1.50,.178),
                       (.110,1.38,.178),(.088,1.25,.168),(.074,1.16,.150),(.070,1.09,.124)],15)
        path = [(x+side*u,y,z+d) for u,y,d in path]
        b.sweep(path,material=red,profile=[(-.005,-.042),(.005,-.042),(.005,.042),(-.005,.042)],up=(1,0,0))
        for sign in (-1,1):
            b.sweep([(u+sign*.0395,y,d+.0055) for u,y,d in path],.0024,brass,4)
    # Knot and the two falling ends of the sash
    b.lathe((x-.128,1.108,z+.128),(-.45,0,.9),[(0,0),(.030,.004),(.036,.016),(.026,.030),(0,.034)],red,20)
    for i in range(2):
        path = smooth([(-.132,1.098,.146),(-.142-.012*i,1.00,.168),(-.146-.034*i,.84,.186),(-.150-.050*i,.66+.05*i,.206),(-.156-.056*i,.52+.07*i,.222)],14)
        b.sweep([(x+u,y,z+d) for u,y,d in path],material=red,profile=[(-.004,-.027),(.004,-.027),(.004,.027),(-.004,.027)],up=(1,0,0))
    # Pleated white neck bands
    b.lathe((x,1.611,z),up,[(0,0),(.107,0),(.092,.098),(.077,.098),(.076,.055),(0,.055)],ivory,36)
    for i in range(-5,6):
        b.sweep([(x+.009*i,1.668,z+.094), (x+.011*i,1.581,z+.161),
                 (x+.014*i,1.461+.0017*i*i,z+.177)],material=ivory,
                profile=[(-.009,-.008),(.004,0),(-.009,.008)],up=(1,0,0))
    b.tube((x,1.626,z+.13), (x,1.626,z+.16), .022,brass,24,bevel=.003)
    # Mortarboard displayed on the same pole, with braided silk tassel
    a, r = np.radians([14, 35])
    tilt = np.array([[1,0,0], [0,cos(a),-sin(a)], [0,sin(a),cos(a)]])
    yaw = np.array([[cos(r),0,sin(r)], [0,1,0], [-sin(r),0,cos(r)]])
    pivot = np.array((x,1.922,z))
    axis = tilt[:,1]
    b.lathe(pivot-.11*axis,axis,[(0,0),(.091,0),(.1,.009),(.117,.105),(0,.105)],black,48)
    b.tube(pivot-.096*axis,pivot-.067*axis,.105,red,48)
    b.box(pivot,(.316,.016,.316),black,.003,rotation=tilt @ yaw)
    b.tube(pivot+.008*axis,pivot+.017*axis,.014,brass,16)
    b.sweep(fillet([(x,1.934,z), (x+.17,1.921,z+.062), (x+.178,1.769,z+.079)],.012),.004,brass)
    b.lathe((x+.178,1.664,z+.079),up,[(0,0),(.021,0),(.012,.067),(.008,.084),(.013,.096),(.007,.108),(0,.11)],brass,16)
    for i in range(14):
        a = i*2*pi/14
        b.tube((x+.178+.022*cos(a),1.659,z+.079+.022*sin(a)),(x+.178+.011*cos(a),1.731,z+.079+.011*sin(a)),.002,brass,6)


def build(s):
    b = s.batch("court")
    walnut = s.picture("walnut", "walnut.png", rough=.33)
    for node in walnut.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.extension = "REPEAT"
    black = s.paint("wool", "#0a0a0f", rough=.60, specular=.42)
    brass = s.paint("gilt", "#e2a747", rough=.26, metal=.65)
    red = s.paint("silk", "#5e0717", rough=.46, specular=.35)
    ivory = s.paint("ivory", "#efe7d6", rough=.51)
    cards = s.picture("roles", "cards.png")
    regalia(b, black, red, ivory, brass)

    b.box((.592,1.393,.132),(.954,.553,.068),black,.012)
    b.box((.592,1.393,.159),(.946,.547,.012),brass)
    s.screen("legal","video.png",(.592,1.393,.167),(.929,.523),glow=1.13)
    # Paneled walnut lectern with reed moulding, inset writing pad and gilt edges
    b.span((0.1454,0,.226),(1.0085,.085,.833),black,.01)
    b.span((0.1056,.085,.191),(1.0483,.149,.875),walnut,.012)
    b.span((0.138,.149,.216),(1.0159,.807,.84),walnut,.009)
    b.box((.577,.479,.844),(.571,.52,.017),black)
    for x in (0.2705,0.8835):
        b.box((x,.48,.856),(.015,.562,.014),brass)
    for y in (.198,.758):
        b.box((.577,y,.856),(.626,.015,.014),brass)
    for i in range(5):
        for x in (0.1566+.022*i,0.9974-.022*i):
            b.tube((x,.149,.844),(x,.806,.844),.011,walnut,10)
    b.span((0.0973,.805,.186),(1.0557,.862,.892),walnut,.009)
    b.span((.076,.863,.157),(1.077,.91,.927),walnut,.01)
    b.box((.577,.912,.566),(.911,.005,.619),black)
    for y in (.148,.804,.86):
        b.box((.577,y,.872 if y<.2 else .89), (.929,.007,.012),brass)
    # Scales in brass relief on the front of the lectern
    z = .864
    b.tube((.577,.322,z),(.577,.65,z),.008,brass,16)
    b.tube((.492,.322,z),(.662,.322,z),.009,brass,14)
    b.tube((.577,.637,z-.01),(.577,.637,z+.01),.021,brass,20)
    for side in (-1,1):
        x = .577+.169*side
        b.tube((.577,.61,z),(x,.564,z),.007,brass,12)
        for end in (-1,1):
            b.tube((x,.565,z),(x+end*.068,.441,z),.0035,brass,8)
        b.lathe((x,.396,z), (0,1,0), [(0,0),(.043,.011),(.063,.03),(.071,.045),(0,.045)],brass,24)
    # Sound block and brass-banded gavel at their real size: 13 cm across, head 10 cm, 27 cm overall
    x,z = .852,.600
    b.lathe((x,.915,z),(0,1,0),[(0,0),(.062,0),(.065,.003),(.065,.011),(.059,.015),(.057,.021),
            (.061,.026),(.061,.030),(.057,.034),(0,.034)],walnut,44)
    b.tube((x,.9295,z),(x,.9325,z),.0605,brass,44)
    center = np.array((x,.9755,z))
    axis = np.array((.744,0,.668))
    axis /= np.linalg.norm(axis)
    handle = np.array((-.668,-.190,.744))
    handle /= np.linalg.norm(handle)
    profile = [(0,-.051),(.021,-.051),(.0262,-.048),(.0262,-.040),(.022,-.036),
               (.0205,-.031),(.0252,-.027),(.0252,-.021),(.022,-.018),(.022,0)]
    b.lathe(center,axis,profile+[(r,-t) for r,t in reversed(profile[:-1])],walnut,36)
    b.tube(center-axis*.016,center+axis*.016,.0226,brass,36,bevel=.001)
    for t in [-.044,-.024,.024,.044]:
        b.tube(center+axis*(t-.0012),center+axis*(t+.0012),.0265,brass,32)
    b.lathe(center,handle,[(0,.018),(.0105,.018),(.0125,.034),(.0088,.043),(.0066,.060),
            (.0066,.116),(.0098,.127),(.0098,.133),(.0084,.137),(.0120,.156),(.0125,.180),
            (.0102,.203),(.0125,.213),(.0122,.219),(.0085,.223),(0,.225)],walnut,24)
    for t,r in [(.027,.0125),(.0395,.011),(.129,.0103),(.212,.0130)]:
        b.tube(center+handle*t, center+handle*(t+.0032), r, brass,20)
    # Slotted card rack. Three UV regions share one print sheet.
    b.box((.457,.941,.416),(.55,.053,.088),walnut,.009)
    b.box((.457,.948,.461),(.534,.006,.005),brass)
    for i in range(3):
        x = .283+.174*i
        b.box((x,1.05,.411),(.153,.21,.01),ivory,rotation=(-12,0,0),skip="+z")
        lo, hi = (i+.002)/3,(i+.998)/3
        angle = pi/15
        pts = [(x+.0765*u,1.05+.105*v*cos(angle)+.005*sin(angle),.411+.005*cos(angle)-.105*v*sin(angle))
               for u,v in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        b.quad(*pts,cards,[(lo,92/582),(hi,92/582),(hi,1),(lo,1)])

    # Brass perimeter and camera sign mark the portrait position for visitors.
    b.box((1.556,.002,1.03),(.706,.004,.399),black)
    frame = fillet([(1.22,.005,.844),(1.892,.005,.844),(1.892,.005,1.216),(1.22,.005,1.216)],
                   .034,closed=True)
    b.sweep(frame,.004,brass,8,closed=True)
    b.box((1.556,.0045,1.03),(.62,.001,.188),black,skip="+y")
    b.quad((1.246,.005,1.124),(1.866,.005,1.124),(1.866,.005,.936),(1.246,.005,.936),
           cards,[(0,0),(.56,0),(.56,90/582),(0,90/582)])

    s.add(b)
    s.lamp((1.207,2.073,1.18),(1.572,1.38,.421),power=12,color="#ffebd4",angle=65)
    s.lamp((1.94,1.952,.202),(1.532,1.388,.434),power=11,color="#ffc66f",angle=74)
    s.lamp((.515,.627,1.289),(.577,.455,.855),power=8,color="#ffdfbf",angle=110)
    s.lamp((1.655,1.022,1.215),(1.556,.01,1.03),power=14,color="#ffe6c9",angle=56)
