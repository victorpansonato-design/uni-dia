"""CEO simulator. Upright arcade cabinet, three illuminated mechanical selectors."""
import math
from room.context import fillet


def build(s):
    b = s.batch("Arcade")
    lights = s.batch("Select")
    ink = s.paint("midnight", "#152137", rough=.31, metal=.27)
    teal = s.paint("enamel", "#087363", rough=.3, metal=.32)
    brass = s.paint("bronze", "#efaf59", rough=.26, metal=.73)
    green, amber, blue = [s.paint(name, color, glow=2) for name, color in
                          (("jade","#26f3aa"),("amber","#ff9933"),("blue","#688dff"))]
    m = s.width / 2
    front = (0,0,1)
    up = (0,1,0)

    # Layered plinth. Rounded front corners continue up to the control deck.
    def deck(w, d, center, bottom, top, radius, mat, batch=b):
        outline = fillet([(-w/2,-d/2),(w/2,-d/2),(w/2,d/2),(-w/2,d/2)], radius, 7, True)
        batch.sweep([(m,bottom,center),(m,top,center)],material=mat,profile=outline,up=front)
    deck(1.53,.75,.636,0,.057,.108,ink)
    deck(1.46,.69,.636,.057,.066,.091,green,lights)
    deck(1.48,.70,.636,.066,.112,.098,brass)
    deck(1.42,.68,.634,.112,.756,.095,teal)
    deck(1.485,.722,.65,.756,.79,.078,ink)
    deck(1.57,.83,.699,.79,.832,.082,brass)
    deck(1.59,.85,.699,.832,.844,.091,green,lights)
    deck(1.62,.87,.699,.844,.909,.099,ink)
    deck(1.57,.83,.699,.909,.919,.092,teal)

    # Marquetry on the apron: stylised rising bars, embossed coin, milled ribs.
    for side in (-1,1):
        for j in range(11):
            u = m + side*(.34+j*.025)
            b.box((u,.432,.982),(.016,.635,.022),ink,.003)
            b.box((u,.432,.994),(.008,.632,.003),brass)
    c = (m,.438,.967)
    b.lathe(c,front,[(0,0),(.245,0),(.251,.018),(.251,.046),(.244,.057),
                    (.223,.057),(.215,.045),(0,.045)],brass,72)
    b.tube((m,.438,1.011),(m,.438,1.018),.215,ink,72)
    for i in range(60):
        a = i*math.pi/30
        b.tube((m+.186*math.sin(a),.438+.186*math.cos(a),1.016),
               (m+.186*math.sin(a),.438+.186*math.cos(a),1.024),.004,brass,8)
    for i,h in enumerate((.067,.114,.188)):
        b.box((m-.075+i*.075,.349+h/2,1.034),(.059,h,.036),brass,.006)
    arrow = [(m+u,h,1.052) for u,h in ((-.114,.467),(-.064,.505),(-.011,.502),
                                      (.102,.575),(.095,.531))]
    lights.sweep(arrow,.009,green,10)
    lights.tube(arrow[-2],(m+.055,.582,1.052),.009,green,10)

    # Deep display surround with side outriggers, vertical LED returns and vents.
    b.box((m,1.314,.421),(1.536,.79,.225),ink,.029)
    b.box((m,1.319,.534),(1.363,.764,.039),brass,.009)
    b.box((m,1.319,.553),(1.347,.75,.016),ink)
    s.screen("ceo","game.png",(m,1.319,.562),(1.302,.732),glow=1.28)
    for side in (-1,1):
        x = m + side*.739
        b.box((x,1.319,.535),(.094,.8,.12),teal,.017)
        lights.box((x+side*.032,1.315,.595),(.008,.741,.006),green)
        for i in range(17):
            b.box((x-side*.006,1.19+.016*i,.596),(.038,.006,.004),ink)
        for h in (1.069,1.569):
            b.tube((x,h,.589),(x,h,.601),.016,ink,18)
            b.tube((x,h,.599),(x,h,.603),.008,brass,14)
        for i in range(4):
            u = x-side*(.008+i*.016)
            b.box((u,1.721,.479),(.008,.005,.124),brass)
    b.box((m,1.723,.451),(1.558,.026,.297),ink,.006)
    b.box((m,1.741,.451),(1.541,.012,.28),brass)
    lights.box((m,1.715,.6),(1.423,.006,.006),green)

    # Matching A, B and C inputs at hand height. Inlaid glyphs on button caps.
    for i,mat in enumerate((green,amber,blue)):
        u, d = m+(i-1)*.316,.914
        b.lathe((u,.919,d),up,[(0,0),(.126,0),(.126,.012),(.12,.019),(.098,.019),
                                (.094,.026),(.093,.034),(0,.034)],ink,52)
        b.lathe((u,.919,d),up,[(.101,.019),(.109,.019),(.109,.024),(.101,.024),
                                (.101,.019)],brass,52)
        lights.lathe((u,.946,d),up,[(0,0),(.084,0),(.084,.026),(.077,.032),(0,.032)],mat,48)
        def stroke(points):
            b.sweep([(u+x*.039,.979,d+z*.039) for x,z in points],.007,ink,10)
        if i == 0:
            stroke([(-.85,1),(0,-1),(.85,1)])
            stroke([(-.57,.33),(.57,.33)])
        elif i == 1:
            stroke([(-.65,1),(-.65,-1),(.19,-1),(.52,-.9),(.65,-.52),
                    (.52,-.19),(.19,0),(.55,.11),(.72,.51),(.52,.89),(.16,1),(-.65,1)])
            stroke([(-.65,0),(.21,0)])
        else:
            stroke([(.91*math.cos(a),math.sin(a)) for a in
                    [.72+j*(math.tau-1.44)/17 for j in range(18)]])
        for j in range(3):
            lights.box((u,.921,.721-j*.027),(.135-j*.026,.004,.009),mat)
    # Two speaker grilles on the console.
    for side in (-1,1):
        x = m+side*.612
        b.tube((x,.918,.856),(x,.927,.856),.104,brass,48)
        b.tube((x,.927,.856),(x,.931,.856),.098,ink,48)
        for j in range(-6,7):
            b.box((x,.932,.856+.014*j),(2*math.sqrt(.093**2-(j*.014)**2),.004,.006),teal)
    s.add(b)
    s.add(lights,lightmap=False,emissive=True,reflect=True)
    for side in (-1,1):
        x = m + side*.641
        s.lamp((x,.782,1.098),(x,.25,.957),8,"#40ffbd",size=.09,angle=89)
    s.lamp((m,.773,1.098),(m,.49,1),6,"#ffdda4",size=.105,angle=105)
