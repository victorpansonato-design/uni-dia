"""Professor por um minuto. A working-scale wheel, sand timer and tabletop games."""
import math
import numpy as np
from room.context import fillet


def build(s):
    mid = s.width/2
    b = s.batch("Play")
    glass = s.batch("Hourglass")
    leds = s.batch("Apron")
    counter = s.paint("limestone","#857b6b",rough=.73,specular=.24)
    dark = s.paint("marine","#142442",rough=.33)
    gold = s.paint("gold","#e9a252",metal=.63,rough=.26)
    red = s.paint("lacquer","#ed3842",rough=.31)
    art = s.picture("illustration","wheel.png",rough=.49)
    silica = s.paint("silica","#dff4ff",alpha=.38,rough=.05)
    light = s.paint("ruby",s.accent,glow=3)
    y,z = (0,1,0),(0,0,1)

    # Printed wheel, alphabet stickers and flat colours share one atlas.
    def patch(x,h,d,w,height,left,top,size):
        u,v,r = left/1280,1-top/1280,size/1280
        a,c = w/2,height/2
        b.quad((x-a,h-c,d),(x+a,h-c,d),(x+a,h+c,d),(x-a,h+c,d),art,
               [(u,v-r),(u+r,v-r),(u+r,v),(u,v)])
    def color(index,fn,*args,**kwargs):
        first = len(b.uvs)
        fn(*args,material=art,**kwargs)
        for uv in b.uvs[first:]:
            uv[:] = (.9,1-(index+.5)/10)

    # Low island, stacked layers and coloured flutes like pencil shafts.
    def slab(h,t,w,d,mat,batch=b):
        loop = fillet([(-w,-d),(w,-d),(w,d),(-w,d)],.125,9,True)
        batch.sweep([(mid,h-t,.66),(mid,h,.66)],material=mat,profile=loop,up=z)
    slab(.085,.085,.816,.305,dark)
    slab(.098,.013,.811,.309,light,leds)
    slab(.724,.626,.851,.334,dark)
    for j in range(29):
        u = mid + (j-14)*.051
        ht = .44+.129*math.cos(j*.45)
        color((0,1,2,3,6)[j%5],b.tube,(u,.104,1),(u,.104+ht,1),.022,sides=12)
        color(4,b.lathe,(u,.104+ht,1),y,[(0,0),(.022,0),(.006,.058),(0,.058)],sides=12)
        b.lathe((u,.162+ht,1),y,[(0,0),(.006,0),(0,.016)],dark,12)
    slab(.749,.025,.903,.376,red)
    slab(.758,.009,.914,.388,light,leds)
    slab(.806,.048,.925,.4,counter)

    # Ball-bearing axle in a painted upright with an independent clicker.
    level, radius = 1.275,.408
    b.box((mid,.829,.526),(.57,.046,.285),dark,.01)
    b.box((mid,.854,.526),(.547,.012,.257),gold)
    b.box((mid,1.309,.435),(.101,.916,.089),red,.016)
    b.box((mid,1.72,.568),(.096,.071,.265),dark,.012)
    b.tube((mid,level,.433),(mid,level,.68),.052,gold,24)
    b.lathe((mid,level,.517),z,[(0,0),(radius-.01,0),(radius,.01),
                               (radius,.061),(radius-.009,.068),(0,.068)],dark,96)
    # A solid rim surrounding a UV-mapped circular label.
    b.lathe((mid,level,.579),z,[(.385,0),(.406,0),(.406,.015),
                                (.399,.021),(.385,.021),(.385,0)],gold,96)
    angles = np.arange(96) * math.tau/96
    circle = np.array([np.cos(angles),np.sin(angles)]).T
    b.mesh([(mid+.388*x,level+.388*h,.586) for x,h in circle],[z]*len(circle),
           [range(len(circle))],art, (.4,.6)+circle*.398)
    for i in range(1,16,2):
        a = i*math.pi/8
        u,h = mid+.366*math.sin(a),level+.366*math.cos(a)
        color(4,b.lathe,(u,h,.584),z,[(0,0),(.012,0),(.012,.031),(.015,.035),
                             (.015,.042),(.01,.047),(0,.047)],sides=12)
        b.tube((u,h,.63),(u,h,.634),.007,gold,10)
    color(4,b.lathe,(mid,level,.587),z,[(0,0),(.083,0),(.083,.02),(.075,.03),(0,.03)],sides=40)
    b.lathe((mid,level,.616),z,[(0,0),(.059,0),(.058,.017),(.05,.029),
                               (.034,.035),(0,.036)],red,40)
    b.tube((mid,level,.652),(mid,level,.657),.016,gold,22)
    b.box((mid,level,.657),(.017,.003,.002),dark,rotation=(0,0,33))
    b.sweep([(mid,1.713,.635),(mid,1.713,.683)], material=red,
            profile=[(-.047,.035),(0,-.106),(.047,.035)],up=y)
    b.tube((mid,1.718,.678),(mid,1.718,.692),.018,gold,18)

    # Five rows of sliding painted beads on a brass abacus.
    x,d = .339,.647
    for side in (-1,1):
        u = x+side*.201
        b.box((u,.995,d),(.033,.374,.053),red,.007)
        b.box((u,.824,d),(.056,.036,.19),dark,.006)
        b.tube((u,1.161,d+.026),(u,1.161,d+.03),.008,gold,10)
    b.box((x,1.164,d),(.398,.029,.042),red,.005)
    for j,count in enumerate((6,3,7,4,2)):
        h = .874+j*.058
        b.tube((x-.194,h,d),(x+.194,h,d),.0045,gold,10)
        for i in range(10):
            u = x-.16+i*.026+(.086 if i>=count else 0)
            color([2,0,3,1,6][j], b.lathe,(u,h,d),(1,0,0),
                  [(0,-.012),(.016,-.012),(.024,-.007),(.025,.006),
                   (.018,.012),(0,.012)],sides=12)
    # Large letter blocks. Stickers are inset in rounded edges.
    for i,(x,j,d) in enumerate(((1.566,0,.674),(1.722,0,.674),(1.878,0,.674),
                                (1.644,1,.674),(1.8,1,.674))):
        h = .881+j*.15
        color(4,b.box,(x,h,d),(.15,.15,.15),bevel=.011)
        patch(x,h,d+.0755,.128,.128,i*256+1,1025,254)

    # One-minute hourglass with pear-shaped bulbs, stream and loose sand.
    x,d = 1.409,.92
    for h in (.806,1.095):
        b.lathe((x,h,d),y,[(0,0),(.085,0),(.09,.004),(.09,.016),(.084,.02),(0,.02)],dark,40)
        b.tube((x,h+.009,d),(x,h+.014,d),.091,gold,40)
    for a in np.arange(3)*math.tau/3:
        u,v = x+.075*math.sin(a),d+.075*math.cos(a)
        b.lathe((u,.826,v),y,[(0,0),(.009,0),(.009,.019),(.005,.025),
                              (.005,.244),(.009,.25),(.009,.269),(0,.269)],gold,12)
    profile = [(0,0),(.045,0),(.058,.01),(.063,.033),(.061,.058),(.051,.082),
               (.019,.112),(.008,.125),(.006,.1345)]
    glass.lathe((x,.826,d),y,profile+[(r,.269-h) for r,h in reversed(profile[:-1])],silica,40)
    # Catch lights on the rolled shoulders of both bulbs, using the atlas ivory.
    for sign in (-1,1):
        shoulder = .9605 + sign*.1015
        color(4,b.lathe,(x,shoulder,d),y,[(.062,-.0014),(.064,-.0012),
              (.064,.0012),(.062,.0014),(.062,-.0014)],sides=32)
    for h in (.83,1.085):
        b.tube((x,h,d),(x,h+.006,d),.057,gold,32)
    color(1,b.lathe,(x,.826,d),y,[(0,0),(.044,0),(.055,.012),(.059,.027),
                                   (.018,.047),(0,.05)],sides=32)
    color(1,b.lathe,(x,.826,d),y,[(0,.045),(.0016,.045),(.0016,.139),(.006,.147),
                                   (.017,.158),(.049,.188),(.056,.206),(0,.206)],sides=32)
    s.add(b)
    s.add(leds,lightmap=False,emissive=True,reflect=True)
    s.add(glass,lightmap=False,reflect=True)
    for u in (.42,1.025,1.63):
        s.lamp((u,.726,1.036),(u,.32,1),4,"#fff1d9",angle=92,size=.088)
