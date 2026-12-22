"""Two-person podcast set with suspended broadcast microphones."""
from math import cos, sin, pi
import numpy as np

from room.context import fillet, unit


def build(s):
    b, light = s.batch("Studio"), s.batch("Recording")
    metal = s.paint("champagne", "#d7a66e", rough=.27, metal=.77)
    black = s.paint("anodized", "#20202e", rough=.28, metal=.38)
    cloth = s.paint("foam", "#323042", rough=.95, specular=.23)
    leather = s.paint("oxblood", "#922447", rough=.47)
    wood = s.picture("walnut", "walnut.png", rough=.34)
    pink = s.paint("tally", "#ff3378", glow=3)
    y, z = (0, 1, 0), (0, 0, 1)
    mid = s.width / 2

    # Illuminated recording plaque and absorbers behind the seats.
    b.box((mid, 1.535, .107), (.612, .177, .071), black, .012)
    b.box((mid, 1.535, .14), (.602, .166, .014), metal)
    s.screen("live", "live.png", (mid, 1.535, .148), (.586, .147), glow=2.3)
    for side in (-1, 1):
        for i in range(7):
            u = mid + side * (.756 + i*.034)
            h = .54 + .19 * cos(i*1.33)
            b.box((u, 1.47, .094), (.024, h, .047), black, .005)
            b.box((u, 1.47, .118), (.009, h-.018, .003), metal)
        light.box((mid + side*.723, 1.47, .101), (.008, .46, .008), pink)

    # Walnut desk against the left side, which leaves a 0.70 m way in on the right. Brass reveal, fluted twin pedestals.
    half = .60
    desk = .075 + half
    lower = .093                                         # stool dropped from bar height: room for the legs under the top
    def slab(height, thickness, inset, mat, batch=b):
        loop = fillet([(-half+inset,-.274+inset),(half-inset,-.274+inset),
                       (half-inset,.274-inset),(-half+inset,.274-inset)], .144-inset, 8, True)
        start = len(batch.uvs)
        batch.sweep([(desk,height-thickness,.908),(desk,height,.908)], material=mat,
                profile=loop, up=(0,0,1))
        if mat == wood:
            for uv in b.uvs[start:]:
                uv[:] = (uv - uv.min(0)) / np.maximum(uv.max(0)-uv.min(0), .001)
    slab(.828, .044, 0, wood)
    slab(.784, .007, .009, metal)
    slab(.777, .004, .012, pink, light)
    slab(.773, .022, .023, black)
    for side in (-1, 1):
        u, foot = desk + side*.395, .985                    # towards the visitor, clear of the knees
        b.lathe((u,0,foot), y, [(0,0),(.19,0),(.19,.017),(.176,.026),(.119,.042),
                              (.118,.719),(.16,.734),(.16,.751),(0,.751)], black, 40)
        for i in range(26):
            a = 2*pi*i/26
            b.tube((u+.12*cos(a),.046,foot+.12*sin(a)),(u+.12*cos(a),.721,foot+.12*sin(a)),
                   .009, metal if i%3==0 else cloth, 8)
        for h in (.04,.714):
            b.tube((u,h,foot),(u,h+.015,foot),.133,metal,36)

        # Upholstered swivel stool, gas lift and foot ring.
        u = desk + side*.355
        seat = (u,0,.351)
        b.lathe(seat,y,[(0,0),(.205,0),(.206,.014),(.191,.023),(.05,.047),
                        (.043,.059),(.043,.316),(.034,.33),(0,.33)],black,32)
        b.lathe(seat,y,[(0,.311),(.037,.311),(.037,.332),(.027,.337),(.027,.486-lower),
                        (.116,.502-lower),(.117,.52-lower),(0,.52-lower)],metal,32)
        b.lathe(seat,y,[(r,h-lower) for r,h in
                        ((0,.513),(.178,.513),(.209,.535),(.218,.56),(.218,.59),
                         (.208,.604),(.166,.612),(0,.613))],leather,40)
        for h, r, tube in ((.586-lower,.217,.0035),(.197,.161,.009)):
            b.sweep([(u+r*cos(a),h,.351+r*sin(a)) for a in np.arange(40)*pi/20],
                    tube,metal,6,closed=True)
        for a in np.arange(3)*pi*2/3:
            b.tube((u,.197,.351),(u+.16*cos(a),.197,.351+.16*sin(a)),.009,metal,8)
        back = [(u+.201*sin(a),.348-.199*cos(a)) for a in np.linspace(-1.27,1.27,23)]
        for dx in (-.126,.126):
            b.tube((u+dx,.514-lower,.226),(u+dx,.795,.173),.014,metal,12)
        b.sweep([(x,.77,d) for x,d in back],material=leather,up=y,
                profile=fillet([(-.029,-.139),(.029,-.139),(.029,.139),(-.029,.139)],.021,3,True),
                smooth=True)
        b.sweep([(x,.907,d) for x,d in back],.004,metal)

        # Articulated double rails, pivots, spring and a loop of XLR cable.
        def p(x,h,d):
            return np.array((desk + side*x,h,d))
        # The windscreen stops a hand short of the guest's mouth.
        base = p(.150,1.112,.745)
        axis = unit((side*.60,.10,-.66))
        pivot = base + axis*.061
        a, elbow, end = p(.492,.91,.755), p(.585,1.36,.75), pivot+[0,.108,0]
        b.tube(p(.492,.828,.755),p(.492,.85,.755),.046,black,22)
        b.tube(p(.492,.848,.755),a,.018,metal)
        for node in (a,elbow,end):
            for r,l,mat in ((.033,.021,black),(.022,.024,metal),(.009,.027,metal)):
                b.tube(node-np.array(z)*l,node+np.array(z)*l,r,mat,20,bevel=.002)
        for start,stop in ((a,elbow),(elbow,end)):
            perp = unit(np.cross(stop-start,z))
            for delta in (-.014,.014):
                b.sweep([start+perp*delta,stop+perp*delta],material=black,up=z,
                        profile=[(-.006,-.009),(.006,-.009),(.006,.009),(-.006,.009)])
            b.tube(start, stop, .004, metal,8)
        # Dynamic mic with spun body, grille band, rounded windscreen and yoke.
        b.lathe(base,axis,[(0,0),(.031,0),(.037,.009),(.039,.083),(.036,.111),(0,.111)],black,28)
        b.lathe(base,axis,[(0,.097),( .051,.097),(.054,.107),(.055,.184),(.052,.203),
                           (.047,.216),(.032,.222),(0,.225)],cloth,32)
        for k in (.018,.073,.088,.093):
            b.tube(base+axis*k,base+axis*(k+.003),.04,metal,24)
        b.tube(end,pivot+[0,.066,0],.013,metal,16)
        cross = unit(np.cross(axis,y))*side
        b.sweep(fillet([pivot-cross*.054,pivot-cross*.054+[0,.067,0],
                        pivot+cross*.054+[0,.067,0],pivot+cross*.054],.018,5),.008,black,10)
        b.tube(pivot-cross*.063,pivot+cross*.063,.015,metal,18)
        for sign in (-1,1):
            b.tube(pivot+sign*cross*.063,pivot+sign*cross*.066,.007,black,12)
        # Fluted plug and strain relief emerging along the mic axis.
        b.lathe(base,-axis,[(0,0),(.016,0),(.016,.005),(.01,.009),
                            (.01,.031),(.007,.037),(0,.037)],metal,16)
        b.sweep(fillet([a,elbow+[0,.044,.036],end+[0,.032,.032],
                        p(.12,1.218,.785),p(.075,1.112,.80),base-.033*axis],.043,5),.004,black)
        for k in range(5):
            b.tube(base+axis*(.035+.006*k),base+axis*(.038+.006*k),.04,cloth,24)
        # Tension spring along the lower arm.
        v = unit(elbow-a)
        coil = a+.063*v+[0,0,.017]
        b.sweep([coil + .215*t*v + .007*(np.array(z)*cos(44*pi*t)+
                 np.cross(v,z)*sin(44*pi*t)) for t in np.linspace(0,1,155)],.0016,metal,5)

        # Monitoring headphones on compact desktop stands.
        x, d = desk + side*.462, .991
        b.tube((x,.828,d),(x,.841,d),.085,black,24)
        b.tube((x,.841,d),(x,1.057,d),.009,metal,12)
        b.tube((x,1.051,d-.036),(x,1.051,d+.036),.015,black)
        def arc(r,h):
            return [(x+r*cos(t),.957+h*sin(t),d) for t in np.linspace(-.26,pi+.26,22)]
        b.sweep(arc(.099,.124), material=black, up=z,
                profile=[(-.01,-.017),(.01,-.017),(.01,.017),(-.01,.017)])
        b.sweep(arc(.106,.131),.003,metal)
        for j in (-1,1):
            b.lathe((x,.929,d),(j,0,0),[(0,.076),(.026,.076),(.028,.056),(.033,.05),(.043,.051),
                    (.049,.058),(.051,.075),(.046,.081),(0,.081)],cloth,24)
            b.lathe((x,.929,d),(j,0,0),[(0,.08),(.048,.08),(.045,.102),(.034,.112),
                    (0,.112)],black,24)
            b.tube((x+j*.092,.929,d),(x+j*.097,.929,d),.046,metal,24)
        b.sweep(fillet([(x-.084,.899,d),(x-.08,.844,d-.044),
                        (x,.834,d-.066),(x,.834,d),(x,.834,1.105),(desk+side*.23,.834,1.126),
                        (desk+side*.161,.857,1.02)],.061,6),.003,black)

    # Sound console with faders, illuminated pads, encoders and level meters.
    b.box((desk,.852,.959),(.343,.048,.294),black,.009)
    for i in range(6):
        u = desk - .135 + i*.054
        b.box((u,.877,1.013),(.006,.003,.084),cloth)
        b.box((u,.884,1.002+.021*sin(i*2)),(.029,.014,.023),metal)
        for j in range(3):
            d = .851+j*.036
            b.tube((u,.876,d),(u,.896,d),.012,metal if j==1 else cloth,12)
        light.box((u,.88,1.078),(.036,.006,.026),pink)
        for j in range(4+i%3):
            light.box((u+.016,.878,1.045-j*.009),(.011,.003,.004),pink)

    # Vlogging camera on a tabletop tripod, pointing back towards the guests.
    cam = np.array((desk,.982,.759))
    for a in np.arange(3)*2*pi/3:
        b.tube(cam, (desk+.083*sin(a),.83,.759+.065*cos(a)),.006,black,10)
    b.box(cam+[0,.046,0],(.135,.091,.049),black,.009)
    b.lathe(cam+[0,.046,-.021],(0,0,-1),[(0,0),(.038,0),(.04,.063),
            (.035,.077),(.03,.077),(.028,.069),(0,.069)],black,24)
    b.box(cam+[0,.046,.026],(.092,.059,.004),cloth)
    for i in range(3):
        b.tube(cam+[.055,.025+i*.013,.024],cam+[.055,.025+i*.013,.029],.004,metal,12)
    for i in (-1,1):
        for j in (-1,1):
            light.box(cam+[i*.032,.046+j*.023,.029],(.009,.0014,.001),pink)
            light.box(cam+[i*.036,.046+j*.02,.029],(.0014,.007,.001),pink)
    light.box(cam+[.054,.072,.027],(.011,.006,.005),pink)
    s.add(b)
    s.add(light, lightmap=False, emissive=True, reflect=True)
    for sign in (-1,1):
        u = desk + sign*.41
        s.lamp((u,1.16,.48),(u,1.69,.07),8,s.accent,angle=77)
        s.lamp((u,.719,1.145),(u,.268,.853),7,"#ffaad6",angle=76,size=.084)
        s.lamp((u,.72,.663),(u,.21,.284),5,"#927aff",angle=75,size=.066)
        s.lamp((u,1.867,1.25),(u,1.125,.744),14,"#ebedff",angle=46,size=.13)
    s.lamp((desk,2.08,.88),(desk,1.22,.67),21,"#ffdfbc",angle=63)
